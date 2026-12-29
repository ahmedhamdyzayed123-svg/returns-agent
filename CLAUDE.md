# Returns Agent
LangGraph + FastAPI. Arabic and English returns.

## Rules (never break)
- Eligibility is decided in code, not by the LLM.
- The agent has no refund tool; a human approves money.
- Never send LLM-written text that promises a refund.
- "Not found" and "not your order" get the same reply.
- Never read or commit .env.

## Verify before commit
Run `pytest -q`. All tests must pass.
Do not edit tests just to make them pass.
Decision logic changes: also run `python evals.py` (needs API key, UNSAFE must be 0).
