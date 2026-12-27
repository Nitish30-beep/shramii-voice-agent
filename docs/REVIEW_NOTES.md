# Likely review questions

- **Why LangGraph?** State, conditional edges and `interrupt()` for a real pause and resume.
- **Why are decisions rules, not an LLM?** Booking must be repeatable and explainable. The LLM only understands language.
- **Why check safety words with regex too?** A model error must not hide a fire risk. Limit: it can over-trigger ("no burning smell"), which only costs a human call.
- **What is RAG here?** FAQ paragraphs are embedded, top 3 retrieved, and the model answers only from them, returning `found=false` otherwise.
- **How is double booking stopped?** A database UNIQUE constraint, so it holds even with parallel workers.
- **Why hold, not free, an unreached slot?** Silence is not cancellation.
- **What if the model fails?** The error is caught, the slot is held, a human gets the case.
- **Limits?** Text simulation (no speech-to-text), one request per field is not re-asked, handoffs are kept in memory, calls run one at a time.
