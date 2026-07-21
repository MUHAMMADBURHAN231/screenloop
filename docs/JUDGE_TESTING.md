# Judge Testing Instructions

ScreenLoop is a local web application in the **Work & Productivity** category. The deterministic sample is free, requires no account or API key, and exercises the complete UI and orchestration path with 15 synthetic resumes.

## Requirements

- Python 3.11+
- Node.js 20+
- npm

## Windows quick start

```powershell
git clone https://github.com/MUHAMMADBURHAN231/screenloop.git
cd screenloop
.\run.ps1
```

Open `http://localhost:3000`, then click **Screen 15 sample resumes**.

## macOS or Linux

```bash
git clone https://github.com/MUHAMMADBURHAN231/screenloop.git
cd screenloop
python -m pip install -r backend/requirements.txt
(cd frontend && npm install)
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

In a second terminal:

```bash
cd screenloop/frontend
npm run dev
```

Open `http://localhost:3000`, then click **Screen 15 sample resumes**.

## What to verify

1. Fifteen candidates complete and receive a rank.
2. Open **Casey Rivera** and inspect the 16 → 80, rank #13 → #4 Advocate rescue.
3. Expand the original resume and Parser, Evaluator, Advocate, and Re-score traces.
4. Confirm each assessment links a job requirement to a verbatim resume quote.
5. Select candidates, draft outreach, and export the Markdown or JSON audit report.

Expected deterministic baseline: 15 ranked candidates and 3 grounded Advocate rescues.

## Optional live GPT-5.6 run

Create `.env` from `.env.example`, set your own `OPENAI_API_KEY`, keep `OPENAI_MODEL=gpt-5.6-sol` (or another GPT-5.6 variant your account can call), restart the backend, and repeat the flow. Live results can vary. The uploaded resume text and prompts are sent to the OpenAI API, so use only synthetic data or data you are authorized to process.

The deterministic sample demonstrates the workflow, validation, failure handling, and interface; it does not claim to be a live model inference.

## Verification commands

```bash
python -m pytest backend/tests -q
python backend/run_pipeline.py --sample --mock
cd frontend
npx tsc --noEmit
npm run build
```

No login is required. The bundled sample data is synthetic. The application never sends outreach.
