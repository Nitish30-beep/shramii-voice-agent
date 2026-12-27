"""python main.py            full day: 10 calls, then waiting list
   python main.py --review   a person types a note at each handoff
   python main.py --case 4   one test case
   python main.py --chat 1   you play the customer"""
import argparse, json, os
from app import db
from app.config import ROOT, QUESTIONS
from app.graph import run_visit

def show(result):
    print(f"\n=== {result['visit']['name']} ===")
    print("\n".join(result["transcript"]))
    if result.get("detail"):
        print("JSON:", json.dumps(result["detail"], ensure_ascii=False))
    print(f"DECISION: {result['action']} | human={result['needs_human']} | {result['reason']}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--review", action="store_true")
    ap.add_argument("--case", type=int)
    ap.add_argument("--chat", type=int, metavar="VISIT_ID")
    args = ap.parse_args()
    data = json.loads((ROOT / "data/mock.json").read_text())
    db.reset()
    if args.case:
        c = data["cases"][args.case - 1]
        show(run_visit(c["visit"], c, args.review))
        return
    if args.chat:
        print("Agent: Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.")
        key = input("Key (Enter = no answer): ").strip()
        replies = []
        if key in ("1", "3"):
            replies = [input(q + "\n> ") for q in QUESTIONS]
            extra = input("Anything else or any question? (Enter to skip)\n> ")
            replies += [extra] if extra else []
        show(run_visit(args.chat, {"keys": [key], "replies": replies}, args.review))
        return

    for visit_id in range(1, len(data["visits"]) + 1):
        show(run_visit(visit_id, data["scripts"][visit_id - 1], args.review))
    waiting = db.pg().execute("SELECT visit_id FROM waiting_list ORDER BY position").fetchall()
    for row, script in zip(waiting, data["waitlist_scripts"]):
        if not db.open_slots():
            break   # no free slot: do not disturb the rest of the list
        show(run_visit(row["visit_id"], script, args.review))

    print("\n=== TOMORROW'S SCHEDULE (PostgreSQL) ===")
    for r in db.schedule():
        print(" | ".join(str(x) for x in r.values()))
    print("\n=== SENT TO HUMAN (MongoDB: db.decisions.find({sent_to_human: true})) ===")
    for d in db.mongo().decisions.find({"sent_to_human": True}, {"_id": 0}).sort("priority", -1):
        print(d["priority"], "|", d["customer"], "|", d["reason"])
    print("\n=== ONE SAVED DOCUMENT ===")
    print(db.mongo().extractions.find_one({}, {"_id": 0}))

if __name__ == "__main__":
    main()
