"""Agent 3: deterministic rules, so every choice is explainable and repeatable.

Slot policy: a slot is freed only when we KNOW the technician should not go.
Unreached or unclear customers are 'held' for a human, not given away.
"""
from . import db

def decide(state):
    """Returns (action, needs_human, reason, wanted_slot)."""
    r, d, v = state["response"], state.get("detail") or {}, state["visit"]
    if r == "do_not_call":
        return "hold", True, "Customer opted out earlier; contact without calling.", None
    if d.get("do_not_call"):
        return "hold", True, "Asked not to be called again; confirm by message.", None
    if r == "cancel":
        return "cancel", False, "Customer pressed 2; slot freed.", None
    if r in ("no_answer", "wrong_key"):
        return "hold", True, f"{r.replace('_', ' ')} after 3 attempts; slot held for follow-up.", None
    if d.get("urgent"):
        return "urgent", True, "Possible safety hazard reported; call back immediately.", None
    if state.get("error"):
        return "hold", True, f"Could not process details ({state['error']}).", None
    if d["not_home"]:
        return "release", True, "Says they will not be home; slot freed, confirm cancel or new date.", None
    if d["other_day"]:
        return "release", True, "Wants another day; slot freed, rebook on the platform.", None
    want = d["preferred_slot"]
    if not d["slot_certain"] or (r == "reschedule" and not want):
        return "hold", True, f"Time is unclear (guess: {want or 'none'}); needs a person to confirm.", None
    note = " Question not in FAQ, call back." if state.get("unanswered") else ""
    return "book", bool(note), "Confirmed by customer." + note, want or v["slot"]

def decision_agent(state):
    v = state["visit"]
    waitlist = v["status"] == "waitlisted"
    action, human, reason, want = decide(state)
    message = None
    if v["customer_id"] and (state.get("detail") or {}).get("do_not_call"):
        db.pg().execute("UPDATE customers SET do_not_call=TRUE WHERE id=%s", (v["customer_id"],))

    if action == "book":
        open_now = db.open_slots()
        want = want or (open_now[0] if open_now else None)
        if not (want and db.book(v["id"], want, "confirmed", reason)):
            human = True
            reason = f"Slot {want} is full; open slots: {', '.join(open_now) or 'none'}."
            message = f"Sorry, that slot is full. Open slots: {', '.join(open_now) or 'none'}. We will call you to fix one."
            if not waitlist:
                db.mark(v["id"], "held", reason)
    elif waitlist:
        # Never book a waiting-list customer without consent. Urgent ones get a free slot.
        free = db.open_slots()
        if action == "urgent" and free:
            db.book(v["id"], free[0], "urgent", reason)
    elif action in ("cancel", "release"):
        db.release(v["id"], "cancelled" if action == "cancel" else "needs_rebooking")
    else:
        db.mark(v["id"], "urgent" if action == "urgent" else "held", reason)

    transcript = state["transcript"] + ([f"AGENT: {message}"] if message else [])
    db.log("transcripts", {"visit_id": v["id"], "lines": transcript})
    db.log("decisions", {"visit_id": v["id"], "customer": v["name"], "action": action,
                         "reason": reason, "sent_to_human": human,
                         "priority": "urgent" if action == "urgent" else "normal"})
    return {"action": action, "needs_human": human, "reason": reason, "transcript": transcript}
