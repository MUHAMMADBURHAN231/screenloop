# ScreenLoop

### Auditable multi-agent resume screening

**OpenAI Build Week · Work & Productivity**

ScreenLoop screens a batch of resumes against a job description using three specialized agents, then exposes the evidence behind every result. It is designed as decision support: the recruiter reviews, overrides, and owns the final shortlist.

## Why it is different

Most AI screeners return a score. ScreenLoop returns an inspectable decision:

`job requirement → resume quote → met status → weight → verified score → final rank`

- **Parser** extracts a structured candidate profile.
- **Evaluator** scores every job requirement with verbatim resume evidence.
- **Advocate** challenges the bottom half of the ranking to surface false negatives.
- Strong Advocate cases are re-scored, preserving both the before and after result.
- The backend validates evidence grounding, requirement coverage, weight bounds, and score arithmetic before ranking.

In the bundled sample, Casey Rivera moves from **16 → 80** and **rank #13 → #4** after the Advocate surfaces relevant experience hidden behind non-standard job titles.

## What recruiters can do

- Paste a job description or use the bundled sample.
- Upload multiple PDF/TXT resumes or load 15 synthetic candidates.
- Watch Parser, Evaluator, and Advocate progress live.
- Inspect original resumes, prompts, raw outputs, parsed outputs, and errors.
- Review evidence requirement by requirement.
- Shortlist candidates and draft personalized outreach.
- Export the shortlist and audit trail as JSON or Markdown.

## Two execution modes

### Live GPT-5.6 mode

Set `OPENAI_API_KEY` and ScreenLoop uses GPT-5.6 for all three agents with schema-constrained JSON outputs.

### Deterministic sample mode

Without an API key, ScreenLoop runs a clearly labelled, resume-grounded sample replay. It makes no paid model calls and provides a reliable way to inspect the complete workflow.

## Quickstart

Requirements:

- Python 3.11+
- Node.js 20+
- npm

```bash
git clone https://github.com/YOUR_USERNAME/screenloop.git
cd screenloop

python -m pip install -r backend/requirements.txt
cd frontend
npm install
cd ..
```

Optional live-mode configuration:

```powershell
Copy-Item .env.example .env
# Add OPENAI_API_KEY to .env
```

Windows PowerShell:

```powershell
.\run.ps1
```

Manual startup:

```bash
# Terminal 1 — repository root
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2
cd frontend
npm run dev
```

Open **http://localhost:3000** and click **Screen 15 sample resumes**.

## CLI

```bash
# Deterministic sample; no API key or paid call
python backend/run_pipeline.py --sample --mock

# Live GPT-5.6 run
python backend/run_pipeline.py --sample
```

## Architecture

```text
Next.js workbench
      │
      ├── SSE progress + polling fallback
      ▼
FastAPI orchestrator
      │
      ├── Parser ────── structured profile
      ├── Evaluator ─── grounded requirement scores
      └── Advocate ──── false-negative review
                            │
                            └── strong case → verified re-score
      │
      ▼
Local JSON run log with complete prompts, outputs, evidence, and errors
```

The orchestrator is plain Python rather than an agent framework so the handoffs remain easy to read, test, and audit.

## Verification

```bash
python -m pytest backend/tests -q
python backend/run_pipeline.py --sample --mock

cd frontend
npx tsc --noEmit
npm run build
```

Current verified baseline:

- 11 backend tests passing
- 15 candidates ranked in the sample pipeline
- 3 grounded Advocate rescues
- Next.js type-check and production build passing
- Backend and frontend HTTP smoke tests passing

## Project structure

```text
backend/
  agents/             Parser, Evaluator, Advocate contracts and prompts
  tests/              Pipeline, grounding, failure, and API tests
  main.py             FastAPI endpoints and progress stream
  orchestrator.py     Three-agent workflow and re-score loop
frontend/
  src/app/            Recruiter workbench and audit panel
sample_data/
  jd/                 Bundled job description
  resumes/            15 synthetic resumes
docs/
  DEMO_SCRIPT.md      Sub-three-minute presentation script
  DEVPOST.md          Submission pitch draft
```

## How Codex and GPT-5.6 contributed

**Codex in Cursor**

- Scaffolded the FastAPI and Next.js application.
- Built PDF/TXT extraction, SSE progress, polling fallback, and exports.
- Generated the synthetic sample dataset and test harness.
- Added evidence validation, deterministic scoring, failure isolation, and complete trace rendering.
- Diagnosed Windows shell, Next.js build contention, and malformed fixture issues.

**GPT-5.6**

- Structures raw resumes in live mode.
- Evaluates candidates requirement by requirement.
- Challenges potential false negatives through the Advocate.
- Produces schema-constrained outputs that ScreenLoop validates before ranking.

**Human decisions**

- Use no agent framework so orchestration remains inspectable.
- Add the Advocate as a deliberate false-negative check.
- Require verbatim evidence for every assessment.
- Keep the recruiter—not the model—as the final decision-maker.

## Scope and privacy

ScreenLoop is a hackathon prototype, not an autonomous hiring system. It has no authentication or database, never sends outreach, and does not support scanned-PDF OCR. Run logs are stored locally in `backend/runs/` and can contain resume text and prompts; do not publish those files.

All bundled candidates are synthetic.

## License

[MIT](LICENSE)
