# CODEX_LOG — ScreenLoop build collaboration log

One line per significant Codex/Cursor task. Feeds README "How Codex and GPT-5.6 built this."

- Scaffolded FastAPI backend with health endpoint and CORS for Next.js frontend
- Created shared Pydantic contracts for Parser, Evaluator, Advocate agent outputs
- Built defensive OpenAI structured-output client with timeout, backoff, parse retry
- Implemented three-agent orchestrator with trace accumulation and JSON persistence
- Wrote PDF/TXT extraction layer with pypdf
- Added SSE progress streaming with heartbeat and polling-compatible status API
- Generated 15 synthetic resumes + 1 JD including 3 advocate-bait candidates
- Built Next.js single-page workbench with pipeline view, audit panel, outreach modal
- Added CLI `run_pipeline.py --sample` and pytest suite with mocked agent responses
- Wrote Makefile/run scripts for one-command local launch
- Replaced shared demo fixtures with candidate-specific, verbatim resume evidence
- Added server-owned weighted scoring and evidence/requirement validation
- Hardened concurrent agent execution, terminal failures, and unranked manual-review states
- Exposed original resumes and complete Parser/Evaluator/Advocate/Re-score traces in the audit panel
