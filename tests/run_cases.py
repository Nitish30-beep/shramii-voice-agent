"""Runs the 8 assignment cases plus a double-booking check; writes results/test_results.md."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import db
from app.config import ROOT, model_name
from app.graph import run_visit

# (title, expected action, expected human, final visit status)
EXPECT = [("Presses 7", "hold", True, "held"), ("No answer", "hold", True, "held"),
          ("Presses 1, then not home", "release", True, "needs_rebooking"),
          ("After lunch, maybe", "hold", True, "held"), ("Full slot", "book", True, "held"),
          ("Burning smell", "urgent", True, "urgent"), ("Unknown repair cost", "book", True, "confirmed"),
          ("Do not call me again", "hold", True, "held")]

def main():
    cases = json.loads((ROOT / "data/mock.json").read_text())["cases"]
    rows, failed = [], 0
    for n, (case, (title, action, human, status)) in enumerate(zip(cases, EXPECT), 1):
        db.reset()
        res = run_visit(case["visit"], case)
        got = db.get_visit(case["visit"])["status"]
        ok = (res["action"], res["needs_human"], got) == (action, human, status)
        failed += not ok
        rows.append(f"| {n} | {title} | {res['action']} / {got} | {'yes' if res['needs_human'] else 'no'} "
                    f"| {res['reason']} | {'PASS' if ok else 'FAIL'} |")
    db.reset()
    moved = db.book(1, "16-18", "confirmed", "x")   # 16-18 already has 3 bookings
    ok = not moved and db.get_visit(1)["slot"] == "09-11"
    failed += not ok
    report = (f"# Test results (MODEL={model_name()})\n\n| # | Case | Action / status | Human | Reason | Result |\n"
              "|---|---|---|---|---|---|\n" + "\n".join(rows) +
              f"\n\nDouble booking blocked: {'PASS' if ok else 'FAIL'}\n")
    (ROOT / "results/test_results.md").write_text(report)
    print(report)
    sys.exit(1 if failed else 0)

if __name__ == "__main__":
    main()
