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
Before ranking, the backend verifies that evidence quotes occur in the original resume, every JD requirement is covered, weights are bounded, and score arithmetic is reproducible.

## The Killer Demo Moment
In the deterministic sample, Casey Rivera starts at 16/100 and rank #13 because non-standard titles hide relevant hiring work. The Advocate surfaces exact resume evidence; the verified re-score is 80 and rank #4. Live GPT-5.6 scores vary, but the evidence and score validation rules do not.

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
# The sample JD loads automatically → click "Screen 15 sample resumes"
```
