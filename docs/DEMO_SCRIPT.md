# ScreenLoop — Demo Video Script (<3 min)

## 0:00–0:20 — Problem
"Recruiters screening 100 resumes for one role burn 20–40 minutes per batch. ATS keyword filters reject great candidates on formatting and pass keyword-stuffers. Black-box AI ranking creates liability — recruiters can't explain WHY someone scored what they scored."

## 0:20–1:20 — Core Flow
1. Open ScreenLoop at localhost:3000
2. Click "Load sample JD" — Senior Technical Recruiter role
3. Click "Load 15 sample resumes & screen"
4. Watch the three-agent pipeline: Parser → Evaluator → Advocate
5. Results table appears with ranked candidates, scores, verdicts

## 1:20–1:50 — THE MOMENT (Advocate Rescue)
1. Click **Jordan Blake** (or Morgan Lee / Casey Rivera)
2. Show audit panel: score jumped 42 → 78
3. Point to evidence chain: requirement → resume quote → met status → weight
4. Read advocate case: "career switcher with 7 years equivalent talent ops experience"
5. "Keyword filters killed this candidate. The Advocate argued them back in."

## 1:50–2:20 — Outreach + Export
1. Check shortlist boxes on top 3 candidates
2. Click "Draft outreach" — show personalized email referencing their background
3. Click "Export Markdown" — downloadable audit report

## 2:20–2:50 — Codex + GPT-5.6 Credits
"Built with Codex in Cursor — Codex scaffolded the FastAPI pipeline, PDF extraction, SSE progress layer, and 15 synthetic resumes. GPT-5.6 powers all three agents with structured reasoning outputs. The Advocate re-scoring loop is where the model does non-trivial work — it has to evaluate overlooked evidence fairly."

[Show Codex screenshot / commit history]

## Recording Notes
- Audio narration REQUIRED
- No copyrighted music
- Upload to YouTube (unlisted or public)
- Paste Codex /feedback session ID in Devpost form
