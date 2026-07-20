# ScreenLoop — Explainable Multi-Agent Resume Screener

**OpenAI Build Week | Work & Productivity Track**

An AI recruiting workbench that screens resumes against a job description using three specialized agents — Parser, Evaluator, and Advocate — with a fully inspectable reasoning trace for every decision.

Recruiting agencies burn 20–40 minutes per role manually skimming resumes. Existing ATS keyword filters reject good candidates and pass bad ones. ScreenLoop's differentiator is **auditable AI hiring decisions**: every score is backed by evidence quotes, requirement weights, and agent handoff traces.

<!-- Add screenshot/GIF of audit panel after local demo run -->

## Quickstart

```bash
git clone <your-repo-url>
cd openai-devday
cp .env.example .env
# Add your OPENAI_API_KEY to .env

# Install
python -m pip install -r backend/requirements.txt
cd frontend && npm install && cd ..

# Run (Windows)
./run.ps1

# Or manually:
# Terminal 1: python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
# Terminal 2: cd frontend && npm run dev
```

Open **http://localhost:3000** → click **Load sample JD** → **Load 15 sample resumes & screen**.

### CLI (no UI)

```bash
python backend/run_pipeline.py --sample --mock   # no API key needed
python backend/run_pipeline.py --sample          # live GPT-5.6 calls
```

## Architecture

```
┌─────────────┐     ┌──────────────────────────────────────────┐
│  Next.js UI │────▶│  FastAPI Orchestrator                    │
│  (SSE poll) │     │                                          │
└─────────────┘     │  1. PARSER    → structured profile       │
                    │  2. EVALUATOR → evidence-linked scores   │
                    │  3. ADVOCATE  → false-negative rescue    │
                    │     └─ re-score if advocate strength=strong│
                    └──────────────────────────────────────────┘
                                        │
                                        ▼
                              /runs/*.json persistence
```

## How Codex and GPT-5.6 Built This

### Codex (Cursor Agent)
- Scaffolded FastAPI + Next.js monorepo with one-command `run.ps1`
- Built PDF/TXT extraction layer with `pypdf`
- Implemented SSE progress streaming with polling fallback
- Generated 15 synthetic resumes + 3 advocate-bait candidates
- Wrote pytest suite with mocked agent fixtures (no API cost in CI)
- Debugged Windows Unicode console output and advocate mock coverage for bottom-half candidates

### GPT-5.6
- Powers all three agent brains via structured JSON outputs
- **Parser**: extracts `{name, roles, skills, education, years_exp, gaps, raw_flags}`
- **Evaluator**: per-requirement `{met, evidence_quote, weight, note}` + `score_0_100`
- **Advocate**: argues for bottom-half candidates; strong cases trigger re-score with advocate brief attached
- Structured outputs make every decision machine-renderable in the audit panel

### Key Human Decisions (Burhan)
- No agent framework (plain Python orchestration) — reasoning trace stays visible
- Advocate agent concept — the demo's "killer moment"
- Evidence-quote requirement on every requirement score — explainability over black-box ranking

## Sample Data

Bundled in `sample_data/`:
- `jd/sample_jd.txt` — Senior Technical Recruiter role (agency flavor)
- `resumes/*.txt` — 15 synthetic candidates including 3 advocate-bait profiles (Jordan Blake, Morgan Lee, Casey Rivera)

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |
| GET | `/api/sample/jd` | Bundled sample JD |
| POST | `/api/runs` | Start screening (multipart) |
| GET | `/api/runs/{id}` | Run status + results |
| GET | `/api/runs/{id}/events` | SSE progress stream |
| POST | `/api/runs/{id}/outreach` | Draft outreach emails |
| GET | `/api/runs/{id}/export/json` | JSON report |
| GET | `/api/runs/{id}/export/markdown` | Markdown report |

## License

MIT — see [LICENSE](LICENSE).
