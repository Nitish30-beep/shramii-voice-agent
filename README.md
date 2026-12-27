# Repair visit voice agent (text simulation)

LangGraph + LangChain + RAG + PostgreSQL + MongoDB + LangSmith. All data is mock.

## Setup (Python 3.10+, Docker)
    python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env        # add GOOGLE_API_KEY (Google AI Studio) and LANGSMITH_API_KEY
    docker compose up -d

## Run
    python main.py              # whole day: calls, waiting list, schedule (resets the database)
    python main.py --case 6     # one test case
    python main.py --chat 1     # type as the customer, Hindi or English
    python main.py --review     # type notes at human handoffs
    python tests/run_cases.py   # 8 cases + double booking check

## LangSmith traces
1. Success: `python main.py --case 7`
2. Failure: `MODEL=no-such-model python main.py --case 4` (PowerShell: set `$env:MODEL="no-such-model"` first, remove it after)

Open the project in LangSmith, open each run and use Share. In the failed one the model call errors, and the graph still holds the slot and hands off.

## Why each database
- **PostgreSQL:** customers, visits, technicians, waiting list, call responses, schedule. Related, fixed-shape data that needs transactions and the unique slot constraint.
- **MongoDB:** transcripts, extracted JSON, decision logs. Variable-length documents that change shape as prompts change and are read whole.

Schema: `sql/schema.sql`. Schedule query: `sql/schedule_by_technician.sql`.
Human cases: `db.decisions.find({sent_to_human: true})`.

## Rules and assumptions
- 3 technicians x 4 slots = 12 places; 10 booked.
- Slots are freed only on cancel, "not home" or another day. Unreached or unclear visits are held.
- Waiting-list customers are called and must confirm before booking.
- Each visit is booked to the first free technician; travel distance is ignored.

`data/train.jsonl` holds 10 fine-tuning samples (no training done).
Docs: `docs/flow.md`, `docs/integration.md`, `docs/REVIEW_NOTES.md`.
## Traces
- Success: visit-7 ka link
- Failed: visit-4 ka link