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

Set `OPENAI_API_KEY` and ScreenLoop uses **`gpt-5.6-sol`** (configurable via `OPENAI_MODEL`) for JD requirement extraction plus all three screening agents with schema-constrained JSON outputs.

### Deterministic sample mode

Without an API key, ScreenLoop runs a clearly labelled, resume-grounded sample replay. It makes no paid model calls and provides a reliable way to inspect the complete workflow.

## Quickstart

Requirements:

- Python 3.11+
- Node.js 20+
- npm

```bash
git clone https://github.com/MUHAMMADBURHAN231/screenloop.git
cd screenloop

python -m pip install -r backend/requirements.txt
cd frontend
npm install
cd ..
```

Optional live-mode configuration:

```powershell
Copy-Item .env.example .env
# Add OPENAI_API_KEY to .env only for a live GPT-5.6 run.
# Default model is gpt-5.6-sol (account-verified Chat Completions + json_schema ID).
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

### Judge quick path

No API key or paid call is required:

1. Run `.\run.ps1`.
2. Open `http://localhost:3000`.
3. Click **Screen 15 sample resumes**.
4. Open **Casey Rivera** to inspect the grounded 16 → 80 re-score and full trace.
5. Select candidates and export the Markdown audit report.

Detailed cross-platform testing instructions are in [docs/JUDGE_TESTING.md](docs/JUDGE_TESTING.md).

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

Verified locally on July 21, 2026:

- 19 backend tests passing
- Live model ID confirmed: `gpt-5.6-sol` (structured JSON)
- One-line JD extraction returns multiple structured requirements
- 15 candidates ranked in the deterministic sample pipeline
- 3 grounded Advocate rescues (Casey Rivera, Jordan Blake, Morgan Lee)
- Next.js type-check and production build passing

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

The build was completed during the July 13–21 submission period. Dated Git commits and [CODEX_LOG.md](CODEX_LOG.md) distinguish the hackathon implementation work; the repository did not contain a pre-existing ScreenLoop product.

**GPT-5.6**

- Extracts discrete screening requirements from the job description (with heuristic fallback).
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

ScreenLoop is a hackathon prototype for decision support, not an autonomous hiring system or a claim of legal or fairness compliance. It has no authentication or database, never sends outreach, and does not support scanned-PDF OCR. It has been evaluated with synthetic data, not validated for bias or production hiring.

In live mode, uploaded resume text and prompts are sent to the OpenAI API for processing. Use only synthetic data or resumes you are authorized to process, follow applicable OpenAI terms and privacy obligations, and do not publish generated run logs. In deterministic mode, no model API call is made. In both modes, run logs are stored locally in `backend/runs/` and can contain resume text and prompts.

All bundled candidates are synthetic.

## Third-party software

ScreenLoop uses the open-source packages declared in `backend/requirements.txt` and `frontend/package.json`. Exact frontend versions, integrity hashes, and package license metadata are recorded in `frontend/package-lock.json`. The project contains no third-party images, fonts, music, or copied resume data.

Before judging, see [docs/SUBMISSION_CHECKLIST.md](docs/SUBMISSION_CHECKLIST.md) for the required external Devpost, video, repository-access, and Codex session steps.

## License

[MIT](LICENSE)
