# ScreenLoop — Demo Video Script (target 2:45)

## 0:00–0:15 — Problem
"Recruiters screening 100 resumes for one role lose hours to manual review. Keyword filters miss career-switchers, while black-box AI creates another problem: recruiters cannot defend why someone was shortlisted. ScreenLoop is an auditable decision-support workbench—the recruiter always makes the final decision."

## 0:15–1:05 — Core Flow
1. Open ScreenLoop at localhost:3000
2. The Senior Technical Recruiter sample JD loads automatically with extracted requirements
3. (Optional live demo) Paste a one-line JD and click **Re-extract from JD** to show GPT-5.6 splitting compound requirements
4. Click "Screen 15 sample resumes"
5. Watch the three-agent pipeline: Parser → Evaluator → Advocate
6. Results table appears with ranked candidates, scores, verdicts

Narration:
"The job description is first broken into discrete requirements. The Parser structures each resume. The Evaluator checks every requirement and must cite the original resume. The Advocate reviews the bottom half for false negatives. Before anything is ranked, the backend verifies requirement coverage, quote grounding, weight bounds, and score arithmetic."

Mode disclosure:
- **Live run:** "This run uses GPT-5.6 (`gpt-5.6-sol`) for requirement extraction and all three agents."
- **Deterministic fallback:** "This is the bundled, resume-grounded sample replay. It demonstrates the complete workflow without making paid model calls."

## 1:05–1:35 — THE MOMENT (Advocate Rescue)
1. Click **Casey Rivera**
2. In deterministic sample mode, show score 16 → 80 and rank #13 → #4
3. Point to evidence chain: requirement → verified resume quote → met status → weight
4. Expand the original resume and complete Parser → Evaluator → Advocate → Re-score trace
5. "A title-based filter would have missed Casey. The Advocate found concrete hiring evidence, the Evaluator re-scored it, and the recruiter can inspect every step before accepting or overriding the result."

## 1:35–2:00 — Outreach + Export
1. Check shortlist boxes on top 3 candidates
2. Click "Draft outreach" — show a personalized draft referencing their background
3. Click "Export Markdown" — downloadable audit report

Narration:
"ScreenLoop drafts outreach but never sends it. The shortlist and full reasoning report remain reviewable and exportable."

## 2:00–2:35 — Codex + GPT-5.6 Credits
"Built with Codex in Cursor: Codex scaffolded the FastAPI and Next.js application, PDF extraction, progress streaming, validation layer, tests, and sample dataset. In live mode, GPT-5.6 powers all three agents with structured outputs. The non-trivial part is not generating text—it is producing evidence-linked decisions, challenging possible false negatives, and preserving an audit trail a human can verify."

[Show `CODEX_LOG.md`, dated commit history, and the readable orchestration code. Do not show third-party logos.]

## 2:35–2:45 — Close
"ScreenLoop is a working hackathon prototype for human-reviewed recruiting decisions: faster screening without surrendering accountability."

## Recording Notes
- Preferred judging run: configure `OPENAI_API_KEY` and record live GPT-5.6 behavior.
- Live scores may vary; narrate the evidence chain rather than promising fixed numbers.
- If deterministic sample mode is shown, state clearly that it is a grounded fallback and does not make GPT calls.
- Audio narration REQUIRED
- No copyrighted music
- Use only screen recording and assets you own or are authorized to show
- Upload to YouTube as Public; verify playback without login
- Keep the final edit below 3:00; target 2:45–2:55
- Paste Codex /feedback session ID in Devpost form
