from typing import Optional, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt, Command
from . import db
from .calling import calling_agent
from .detail import detail_agent
from .decision import decision_agent

class State(TypedDict, total=False):
    visit: dict
    script: dict
    transcript: list
    response: str
    detail: Optional[dict]
    error: Optional[str]
    unanswered: bool
    action: str
    needs_human: bool
    reason: str
    human_note: str

def human_handoff(state):
    note = interrupt({"visit_id": state["visit"]["id"], "customer": state["visit"]["name"],
                      "reason": state["reason"]})   # graph pauses here until a person replies
    return {"human_note": note}

def build():
    g = StateGraph(State)
    g.add_node("calling", calling_agent)
    g.add_node("detail", detail_agent)
    g.add_node("decision", decision_agent)
    g.add_node("human", human_handoff)
    g.add_edge(START, "calling")
    g.add_conditional_edges("calling",
        lambda s: "detail" if s["response"] in ("confirm", "reschedule") else "decision",
        ["detail", "decision"])
    g.add_edge("detail", "decision")
    g.add_conditional_edges("decision", lambda s: "human" if s["needs_human"] else END, ["human", END])
    g.add_edge("human", END)
    return g.compile(checkpointer=InMemorySaver())

GRAPH = build()

def run_visit(visit_id, script, review=False):
    config = {"configurable": {"thread_id": f"visit-{visit_id}-{id(script)}"},
              "run_name": f"visit-{visit_id}"}
    result = GRAPH.invoke({"visit": db.get_visit(visit_id), "script": script}, config)
    if "__interrupt__" in result:
        info = result["__interrupt__"][0].value
        note = input(f"HUMAN REVIEW {info}\nYour note: ") if review else "queued for human"
        result = GRAPH.invoke(Command(resume=note), config)
    return result
