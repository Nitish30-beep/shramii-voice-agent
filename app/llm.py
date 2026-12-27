"""LangChain model calls. MODEL=offline swaps in simple rules so tests run without a key."""
import re
from functools import lru_cache
from typing import Literal, Optional
from pydantic import BaseModel, Field
from langchain_core.prompts import ChatPromptTemplate
from .config import ROOT, model_name

class Detail(BaseModel):
    problem: Optional[str] = Field(None, description="appliance problem, in English")
    landmark: Optional[str] = None
    preferred_slot: Optional[Literal["09-11", "11-13", "14-16", "16-18"]] = None
    slot_certain: bool = Field(True, description="false if vague, hesitant or unclear")
    other_day: bool = Field(False, description="wants a day other than tomorrow")
    not_home: bool = Field(False, description="says they will not be home tomorrow")
    urgent: bool = Field(False, description="safety risk: burning, smoke, spark, shock, gas, fire")
    do_not_call: bool = False
    question: Optional[str] = Field(None, description="question the customer asked us, if any")
    language: Literal["en", "hi", "mixed"] = "en"

class Answer(BaseModel):
    found: bool = Field(description="true only if the context directly answers the question")
    answer: str

# Safety and opt-out never depend on the model alone.
URGENT = re.compile(r"burn|smoke|spark|shock|fire|gas leak|jal(ne)? ki|dhua|dhuan|करंट|धुआ|जलने|आग", re.I)
DNC = re.compile(r"(do not|don't|dont|stop) call|call mat|phone mat|कॉल मत|फोन मत", re.I)

EXTRACT_PROMPT = ChatPromptTemplate.from_messages([
    ("system", "Extract repair visit details from a customer's Hindi or English replies. "
     "Visit slots: 09-11, 11-13, 14-16, 16-18. Never guess missing values. "
     "Words like 'maybe', 'sometime', 'shayad' mean slot_certain=false. "
     "If they say the current time is fine, leave preferred_slot null and slot_certain true."),
    ("human", "Current slot: {slot}\nConversation:\n{transcript}")])

ANSWER_PROMPT = ChatPromptTemplate.from_messages([
    ("system", "Answer only from the context, in the customer's language. If the context does not "
     "directly answer, set found=false. A visit charge or part price is NOT the total repair cost.\n"
     "Context:\n{context}"),
    ("human", "{question}")])

def _model():
    from langchain_google_genai import ChatGoogleGenerativeAI
    return ChatGoogleGenerativeAI(model=model_name(), temperature=0, max_retries=2, timeout=120)

def extract(replies: list[str], slot: str) -> Detail:
    if model_name() == "offline":
        d = _offline_extract(replies)
    else:
        transcript = "\n".join(f"- {r}" for r in replies)
        chain = EXTRACT_PROMPT | _model().with_structured_output(Detail)
        d = chain.invoke({"slot": slot, "transcript": transcript})
    text = " ".join(replies)
    d.urgent = d.urgent or bool(URGENT.search(text))
    d.do_not_call = d.do_not_call or bool(DNC.search(text))
    return d

def _offline_extract(replies):
    text = " ".join(replies).lower()
    when = (replies[2] if len(replies) > 2 else "").lower()
    patterns = {"09-11": r"9|morning|subah", "11-13": r"11|noon",
                "14-16": r"2 ?(to|-) ?4|14|after lunch|dopahar", "16-18": r"4 ?(to|-) ?6|16|evening|shaam"}
    slot = next((s for s, p in patterns.items() if re.search(p, when)), None)
    vague = bool(re.search(r"maybe|sometime|not sure|shayad|pata nahi", text))
    unclear = bool(when) and not slot and not re.search(r"same|fine|theek", when)
    return Detail(problem=replies[0] if replies else None,
                  landmark=replies[1] if len(replies) > 1 else None,
                  preferred_slot=slot, slot_certain=not (vague or unclear),
                  other_day=bool(re.search(r"next week|day after|parso", text)),
                  not_home=bool(re.search(r"not be home|won't be home|ghar (pe|par) nahi", text)),
                  question=next((r for r in replies if "?" in r and ("how" in r.lower() or "kitna" in r.lower())), None))

# ---------- RAG ----------
def _chunks():
    return [c.strip() for c in (ROOT / "data/faq.md").read_text().split("\n\n") if c.strip()]

@lru_cache
def _store():
    import os
    from langchain_core.vectorstores import InMemoryVectorStore
    from langchain_google_genai import GoogleGenerativeAIEmbeddings
    emb = GoogleGenerativeAIEmbeddings(model=os.getenv("EMBED_MODEL", "models/gemini-embedding-001"))
    return InMemoryVectorStore.from_texts(_chunks(), emb)

def answer_question(question: str) -> Answer:
    if model_name() == "offline":
        stop = {"how", "much", "will", "the", "is", "a", "do", "you", "what", "i", "it", "there", "any"}
        words = lambda t: set(re.findall(r"\w+", t.lower())) - stop
        q = words(question)
        best = max(_chunks(), key=lambda c: len(q & words(c)))
        found = bool(q) and len(q & words(best)) / len(q) >= 0.6
        return Answer(found=found, answer=best if found else "")
    context = "\n\n".join(d.page_content for d in _store().similarity_search(question, k=3))
    chain = ANSWER_PROMPT | _model().with_structured_output(Answer)
    return chain.invoke({"context": context, "question": question})
