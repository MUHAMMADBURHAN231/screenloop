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
- Audited the repository against official submission rules and added judge testing, privacy, provenance, and final-submission guidance
- Verified live Chat Completions access for `gpt-5.6-sol` and set it as the default model ID
- Replaced regex-only JD requirement extraction with traced GPT-5.6 structured outputs plus heuristic fallback
- Hardened live Evaluator/Advocate grounding: bullet-prefix alignment, contiguous quote repair, paraphrase demotion
- Locked demo-mode JD controls and forced canonical sample requirements at the API boundary

## Dated build evidence

- 2026-07-20 `c0766c5` — implemented the three-agent FastAPI pipeline and CLI
- 2026-07-20 `12614b6` and `0696b25` — built the Next.js workbench and audit experience
- 2026-07-20 `a51f2d9` — added README, demo script, and submission pitch
- 2026-07-21 `d3cbb20` — integrated and hardened the complete ScreenLoop submission

The required Codex `/feedback` Session ID is submitted directly in Devpost and is not replaced by these Git commit identifiers.
