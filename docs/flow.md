# Agent flow

```mermaid
flowchart TD
  S([Start: one visit]) --> C[Calling agent: IVR, up to 3 attempts]
  C -- "1 confirm / 3 reschedule" --> D[Detail agent: questions, JSON, FAQ RAG]
  C -- "2 / no answer / wrong key / opted out" --> X[Decision agent: rules + booking]
  D --> X
  X -- clear --> E([End])
  X -- "urgent / unclear / unreached / unknown question" --> H[Human handoff: interrupt]
  H --> E
```

After all 10 calls, the same graph runs for waiting-list customers while a slot is open.
