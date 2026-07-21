# Devpost Submission — ScreenLoop Pitch

## Tagline
Auditable AI hiring decisions — every resume score backed by an inspectable evidence chain.

## The Problem
Recruiters must review large resume batches while being able to explain a shortlist to candidates, hiring managers, and clients. Keyword filters can miss career-switchers, while black-box AI scores are difficult to inspect or challenge.

## The Insight
Explainability is one adoption blocker. Recruiters do not need another unexplained score; they need evidence they can inspect and a workflow that keeps the final decision human-owned.

## What ScreenLoop Does
Upload a JD + resume batch. GPT-5.6 first extracts discrete screening requirements from the job description (heuristic fallback if the model call fails). Then three GPT-5.6 agents work in sequence:
1. **Parser** — structured profile extraction
2. **Evaluator** — requirement-by-requirement scoring with resume quotes
3. **Advocate** — argues the best case for bottom-half candidates (false-negative rescue)

Every decision is a first-class, inspectable object. One click drafts personalized outreach. Export the full audit trail as JSON or Markdown.
Before ranking, the backend verifies that evidence quotes occur in the original resume, every JD requirement is covered, weights are bounded, and score arithmetic is reproducible.

ScreenLoop runs in two clearly disclosed modes. Live mode uses **`gpt-5.6-sol`** for requirement extraction and all three agents. The bundled deterministic mode makes no model call and gives judges a free, repeatable way to test the complete orchestration, validation, and UI flow.

## The Killer Demo Moment
In the deterministic sample, Casey Rivera starts at 16/100 and rank #13 because non-standard titles hide relevant hiring work. The Advocate surfaces exact resume evidence; the verified re-score is 80 and rank #4. Live GPT-5.6 scores vary, but the evidence and score validation rules do not.

## Built With
- **Codex in Cursor**: scaffolding, PDF layer, SSE progress, sample data, test harness, validation, reliability hardening, and audit UI
- **GPT-5.6 (`gpt-5.6-sol`)**: requirement extraction + all three agent brains with structured JSON outputs
- **FastAPI + Next.js**: no agent frameworks — orchestration you can read in 5 minutes

## Human Decisions
I chose plain Python orchestration so every handoff remains readable, added the Advocate specifically to challenge potential false negatives, required verbatim evidence for every assessment, and kept shortlist ownership with the recruiter.

## Limitations
ScreenLoop is a hackathon decision-support prototype, not an autonomous hiring system or a claim of legal or fairness compliance. It uses synthetic demo data, has not been bias-validated, and does not send outreach. Live mode sends uploaded resume text to the OpenAI API; users must have authorization to process that data.

## Try It
```powershell
git clone https://github.com/MUHAMMADBURHAN231/screenloop.git
cd screenloop
.\run.ps1
# Open http://localhost:3000 and click "Screen 15 sample resumes"
```

No API key is required for the deterministic judge path. Full testing instructions are in `docs/JUDGE_TESTING.md`.
