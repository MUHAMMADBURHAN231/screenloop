# ScreenLoop — Demo Video Script (<3 min)

## 0:00–0:20 — Problem
"Recruiters screening 100 resumes for one role lose hours to manual review. Keyword filters miss career-switchers, while black-box AI creates another problem: recruiters cannot defend why someone was shortlisted. ScreenLoop is an auditable decision-support workbench—the recruiter always makes the final decision."

## 0:20–1:20 — Core Flow
1. Open ScreenLoop at localhost:3000
2. The Senior Technical Recruiter sample JD loads automatically
3. Click "Screen 15 sample resumes"
4. Watch the three-agent pipeline: Parser → Evaluator → Advocate
5. Results table appears with ranked candidates, scores, verdicts

Narration:
"The Parser structures each resume. The Evaluator checks every job requirement and must cite the original resume. The Advocate reviews the bottom half for false negatives. Before anything is ranked, the backend verifies requirement coverage, quote grounding, weight bounds, and score arithmetic."

Mode disclosure:
- **Live run:** "This run uses GPT-5.6 for all three agents."
- **Deterministic fallback:** "This is the bundled, resume-grounded sample replay. It demonstrates the complete workflow without making paid model calls."

## 1:20–1:50 — THE MOMENT (Advocate Rescue)
1. Click **Casey Rivera**
2. In deterministic sample mode, show score 16 → 80 and rank #13 → #4
3. Point to evidence chain: requirement → verified resume quote → met status → weight
4. Expand the original resume and complete Parser → Evaluator → Advocate → Re-score trace
5. "A title-based filter would have missed Casey. The Advocate found concrete hiring evidence, the Evaluator re-scored it, and the recruiter can inspect every step before accepting or overriding the result."

## 1:50–2:20 — Outreach + Export
1. Check shortlist boxes on top 3 candidates
2. Click "Draft outreach" — show a personalized draft referencing their background
3. Click "Export Markdown" — downloadable audit report

Narration:
"ScreenLoop drafts outreach but never sends it. The shortlist and full reasoning report remain reviewable and exportable."

## 2:20–2:50 — Codex + GPT-5.6 Credits
"Built with Codex in Cursor: Codex scaffolded the FastAPI and Next.js application, PDF extraction, progress streaming, validation layer, tests, and sample dataset. In live mode, GPT-5.6 powers all three agents with structured outputs. The non-trivial part is not generating text—it is producing evidence-linked decisions, challenging possible false negatives, and preserving an audit trail a human can verify."

[Show Codex screenshot / commit history]

## 2:50–3:00 — Close
"ScreenLoop is a working hackathon prototype for human-reviewed recruiting decisions: faster screening without surrendering accountability."

## Recording Notes
- Preferred judging run: configure `OPENAI_API_KEY` and record live GPT-5.6 behavior.
- Live scores may vary; narrate the evidence chain rather than promising fixed numbers.
- If deterministic sample mode is shown, state clearly that it is a grounded fallback and does not make GPT calls.
- Audio narration REQUIRED
- No copyrighted music
- Upload to YouTube (unlisted or public)
- Paste Codex /feedback session ID in Devpost form
