# Devpost Submission — ScreenLoop Pitch

## Tagline
Auditable AI hiring decisions — every resume score backed by an inspectable evidence chain.

## The Problem
I run outreach to recruiting agencies. They tell me the same story: 20–40 minutes per role skimming resumes, ATS keyword filters that reject career-switchers, and zero trust in black-box AI ranking because they can't explain a shortlist to a client.

## The Insight
Explainability is the adoption blocker, not accuracy. Recruiters don't need a magic score — they need evidence they can defend.

## What ScreenLoop Does
Upload a JD + resume batch. Three GPT-5.6 agents work in sequence:
1. **Parser** — structured profile extraction
2. **Evaluator** — requirement-by-requirement scoring with resume quotes
3. **Advocate** — argues the best case for bottom-half candidates (false-negative rescue)

Every decision is a first-class, inspectable object. One click drafts personalized outreach. Export the full audit trail as JSON or Markdown.

## The Killer Demo Moment
Jordan Blake scores 42/100 on keywords. The Advocate finds 7 years of talent ops experience buried in non-standard formatting. Re-score: 78. Rank jumps from bottom half to #4. That's the 15 seconds judges remember.

## Built With
- **Codex (Cursor)**: scaffolding, PDF layer, SSE progress, sample data, test harness
- **GPT-5.6**: all three agent brains with structured JSON outputs
- **FastAPI + Next.js**: no agent frameworks — orchestration you can read in 5 minutes

## What's Next
Pilot with 2 recruiting agencies already in my outreach pipeline. ScreenLoop becomes the wedge product for agency technical recruiting workflows.

## Try It
```bash
cp .env.example .env  # add OPENAI_API_KEY
./run.ps1
# Load sample JD → Load 15 sample resumes & screen
```
