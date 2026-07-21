# OpenAI Build Week Submission Checklist

Use the official rules and the Devpost form as the final source of truth. This checklist covers the project-specific requirements but cannot verify entrant eligibility, ownership, conflicts of interest, or legal compliance.

Submission deadline: **July 21, 2026 at 5:00 PM Pacific Time**. Do not rely on a draft; confirm Devpost shows the entry as submitted before the deadline.

## Completed in this repository

- [x] Category selected: **Work & Productivity**
- [x] Working FastAPI + Next.js project using Codex and GPT-5.6
- [x] Deterministic, keyless test path with 15 synthetic resumes
- [x] English project description in `docs/DEVPOST.md`
- [x] README explains Codex collaboration, GPT-5.6 usage, and human decisions
- [x] Dated Git history and `CODEX_LOG.md` document work during the submission period
- [x] Judge testing instructions in `docs/JUDGE_TESTING.md`
- [x] Public-code license: MIT
- [x] No third-party media, copyrighted music, real resume data, or embedded secrets
- [x] Decision-support, synthetic-data, privacy, and fairness limitations disclosed

## Required external actions — not complete in the repository

- [ ] Confirm every entrant is eligible under Section 3 and, for a team, identify the authorized Representative.
- [ ] Confirm the project is original, owned by the entrant/team, and was not developed with prohibited financial or preferential support.
- [ ] Verify the repository is publicly accessible without login at `https://github.com/MUHAMMADBURHAN231/screenloop`, or share a private repository with both required judging email addresses.
- [ ] Record a narrated demonstration that is **under 3:00** and clearly shows the working product plus how Codex and GPT-5.6 were used.
- [ ] Use only media and trademarks you own or are authorized to include; safest option: screen recording, voice narration, and no music.
- [ ] Upload the video to YouTube as **Public**, not Private or Unlisted, and confirm it plays without login.
- [ ] Add the public YouTube URL to the Devpost submission.
- [ ] Run Codex `/feedback` on the primary build thread and paste the resulting Session ID into Devpost. Do not substitute a Cursor transcript ID.
- [ ] Paste the final English description from `docs/DEVPOST.md` and select **Work & Productivity**.
- [ ] Add the repository URL and judge testing instructions to Devpost.
- [ ] Provide free, unrestricted project access through the end of judging: **August 5, 2026 at 5:00 PM Pacific Time**.
- [ ] Preview every Devpost field and link, then submit before the deadline.
- [ ] Save evidence of successful submission, including the confirmation page and timestamp.

## Final video check

- [ ] Actual runtime is 2:45–2:55, leaving margin below three minutes.
- [ ] Audio is clear.
- [ ] The app is visibly running.
- [ ] The deterministic replay is labelled as deterministic if used.
- [ ] GPT-5.6 live-mode architecture is explained without implying the replay made model calls.
- [ ] Casey Rivera's grounded Advocate rescue and complete audit trace are visible.
- [ ] Codex collaboration and the key human product decisions are explained.
- [ ] No API keys, personal data, copyrighted music, or unauthorized third-party marks are visible.

## Final repository check

Run from the repository root:

```bash
python -m pytest backend/tests -q
python backend/run_pipeline.py --sample --mock
cd frontend
npx tsc --noEmit
npm run build
```

Then confirm:

- [ ] `.env`, `backend/runs/*.json`, build output, caches, and real resumes are not committed.
- [ ] README clone and startup instructions work from a clean directory.
- [ ] The latest submission commit is pushed to the repository linked in Devpost.
- [ ] No substantive submission edits are planned after the deadline.
