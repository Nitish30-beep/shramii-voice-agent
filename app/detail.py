"""Agent 2: collect details, extract JSON, answer questions from the FAQ."""
from .config import QUESTIONS, SAFETY_MSG
from . import db, llm

def detail_agent(state):
    visit, transcript = state["visit"], list(state["transcript"])
    pending, replies = list(state["script"].get("replies", [])), []
    i = 0
    while pending:
        if i < len(QUESTIONS):
            transcript.append(f"AGENT: {QUESTIONS[i]}")
        reply = pending.pop(0)
        replies.append(reply)
        transcript.append(f"CUSTOMER: {reply}")
        i += 1
        if llm.DNC.search(reply):
            transcript.append("AGENT: Understood. We will not call you again.")
            break
        if llm.URGENT.search(reply):
            transcript.append(f"AGENT: {SAFETY_MSG}")
            break
    out = {"transcript": transcript, "detail": None, "error": None, "unanswered": False}
    if not replies:
        out["error"] = "no details given"
        return out
    try:
        d = llm.extract(replies, visit["slot"] or "none")
        out["detail"] = d.model_dump()
        db.log("extractions", {"visit_id": visit["id"], "replies": replies, "json": out["detail"]})
        if d.question and not d.urgent and not d.do_not_call:
            a = llm.answer_question(d.question)
            out["unanswered"] = not a.found
            transcript.append("AGENT: " + (a.answer if a.found else
                              "I do not have that information. A team member will get back to you."))
    except Exception as e:   # model/API failure must never lose a customer
        out["error"] = f"model call failed: {type(e).__name__}"
        if any(llm.URGENT.search(r) for r in replies):
            out["detail"] = llm.Detail(urgent=True).model_dump()
        elif any(llm.DNC.search(r) for r in replies):
            out["detail"] = llm.Detail(do_not_call=True).model_dump()
    return out
