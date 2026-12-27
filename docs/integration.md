# Integration design (no code)

```mermaid
flowchart LR
  BP[Booking platform] -- "visit.created / changed (webhook)" --> API[Agent API]
  API --> Q[(Job queue)] --> W[LangGraph workers]
  CRON[6 pm scheduler] --> Q
  W -- place call --> TEL[Twilio / Exotel]
  TEL -- "keypress, speech, status (webhook)" --> API
  W --> PG[(PostgreSQL)]
  W --> MG[(MongoDB)]
  W -- "PATCH visit, assignment" --> BP
  W -- urgent / unclear --> HD[Human desk]
  HD -- resolve --> API
  W -. traces .-> LS[LangSmith]
```

| API | Purpose |
|---|---|
| `GET /visits?date=` (platform) | Pull tomorrow's visits |
| `PATCH /visits/{id}` (platform) | Push status, slot, technician |
| `POST /webhooks/booking` (ours) | Booking created, changed, cancelled |
| `POST /webhooks/call` (ours) | Keypress, recording, call status |
| `POST /reviews/{visit_id}` (ours) | Human decision; resumes the paused graph |

**Tables:** PostgreSQL `customers, visits, technicians, waiting_list, call_responses, schedule`. Production adds `webhook_events(event_id UNIQUE)` and `outbox(id, payload, sent_at)`. MongoDB: `transcripts, extractions, decisions`. Graph checkpoints move to a PostgreSQL checkpointer so handoffs survive restarts.

| Failure | Handling |
|---|---|
| Duplicate webhook | Skip if `event_id` already stored; verify provider signature |
| No answer / busy | Retry after 15 and 45 minutes, then human |
| Telephony or model down | Retry with backoff; then hold the slot and send to human |
| Booking API down | Keep update in `outbox`, retry; dead-letter and alert |
| Two workers book one slot | `UNIQUE(technician_id, visit_date, slot)`; loser tries next technician |
| Booking changed during a call | Compare booking version before writing; else human |
| MongoDB down | Booking still commits; logs are queued and replayed |
| Privacy | Calling consent and do-not-call check before dialling; mask phones in logs |
