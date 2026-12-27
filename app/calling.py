"""Agent 1: IVR call. Script keys: '1','2','3', any other = wrong key, '' = no answer."""
from .config import MENU, REPLIES, MAX_ATTEMPTS
from . import db

CHOICES = {"1": "confirm", "2": "cancel", "3": "reschedule"}

def calling_agent(state):
    visit, keys = state["visit"], state["script"]["keys"]
    transcript, result = [], "no_answer"
    if visit["do_not_call"]:
        return {"response": "do_not_call", "transcript": []}
    for attempt in range(1, MAX_ATTEMPTS + 1):
        key = keys[min(attempt, len(keys)) - 1]   # last input repeats
        if key:
            transcript += [f"AGENT: {MENU}", f"CUSTOMER presses {key}"]
        result = CHOICES.get(key, "wrong_key" if key else "no_answer")
        db.pg().execute("INSERT INTO call_responses (visit_id,attempt,key_pressed,result) VALUES (%s,%s,%s,%s)",
                        (visit["id"], attempt, key or None, result))
        transcript.append(f"AGENT: {REPLIES[result]}")
        if key in CHOICES:
            break
    return {"response": result, "transcript": transcript}
