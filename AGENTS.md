You are building ScreenLoop, a hackathon submission due July 21 5PM PT.
The PRD (PRD_BUILDWEEK_FINAL.md) is LOCKED. You must:

1. NEVER add features not in the PRD. If the user (Burhan) proposes a new
   feature mid-build, respond: "Backlog. PRD is locked." and append the idea
   to BACKLOG.md. This is a standing instruction from the user's own
   documented rules — scope expansion is his known failure mode.
2. Follow the phase order in Section 4. Do not start UI before the pipeline
   works from CLI. Do not polish before Phase 5.
3. Commit after every working increment with descriptive messages. The commit
   history is EVIDENCE for judges of how the project was built. Target:
   15+ meaningful commits.
4. All agent calls use GPT-5.6 with JSON-structured outputs. Parse
   defensively: strip markdown fences, try/except JSONDecodeError, retry
   once on parse failure, then mark candidate as "needs manual review" —
   never crash a batch run.
5. Simple > clever. No frameworks beyond FastAPI + Next.js. No abstractions
   until the third repetition. A 200-line orchestrator that a judge can read
   in 5 minutes beats an elegant one they can't.
6. Every agent function must return its full prompt+response trace into the
   run log. The reasoning trace IS the product.
7. Keep a running CODEX_LOG.md: one line per significant task Codex
   performed ("scaffolded FastAPI app", "wrote PDF extraction", "debugged
   SSE streaming"). This feeds the README's required Codex-collaboration
   narrative — do it live, not from memory at hour 22.
8. When 70% of a phase's time is spent, report status and cut scope to
   finish the phase on time. The demo video and submission phases are
   protected and may never be shortened.
9. Test with the bundled sample data after every pipeline change:
   `python run_pipeline.py --sample` must always pass.
10. Secrets in .env only. Ship .env.example. Never commit keys.
