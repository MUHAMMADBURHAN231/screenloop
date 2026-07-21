from __future__ import annotations

import json

from backend.agents.prompts import OUTREACH_SYSTEM
from backend.agents.schemas import OUTREACH_SCHEMA
from backend.models import CandidateResult, OutreachDraft, ScreeningRun
from backend.openai_client import OpenAIClient, call_with_model
from pydantic import BaseModel


class OutreachContent(BaseModel):
    subject: str
    body: str


def draft_outreach(
    run: ScreeningRun,
    candidate: CandidateResult,
    *,
    client: OpenAIClient | None = None,
) -> OutreachDraft:
    name = candidate.parsed.name if candidate.parsed else candidate.filename
    user = f"""Job Description:
{run.job_description}

Candidate: {name}
Score: {candidate.final_score}/100
Verdict: {candidate.evaluation.verdict_line if candidate.evaluation else 'N/A'}
Top Skills: {', '.join(candidate.parsed.skills[:5]) if candidate.parsed else 'N/A'}

Draft a personalized outreach email to invite this candidate to a screening call."""

    content, _raw = call_with_model(
        OutreachContent,
        system=OUTREACH_SYSTEM,
        user=user,
        schema_name="outreach_draft",
        schema=OUTREACH_SCHEMA,
        client=client,
    )
    return OutreachDraft(
        candidate_id=candidate.candidate_id,
        candidate_name=name,
        subject=content.subject,
        body=content.body,
    )


def draft_outreach_template(run: ScreeningRun, candidate: CandidateResult) -> OutreachDraft:
    """Deterministic outreach draft for demo mode (no API key required)."""
    name = candidate.parsed.name if candidate.parsed else candidate.filename
    first_name = name.split()[0] if name else "there"
    role_line = "an open role"
    if run.job_description.strip():
        role_line = run.job_description.strip().splitlines()[0].lstrip("# ").strip()[:80]
    skills = ", ".join(candidate.parsed.skills[:3]) if candidate.parsed and candidate.parsed.skills else "your background"
    body = (
        f"Hi {first_name},\n\n"
        f"I came across your profile while hiring for {role_line}. "
        f"Your experience with {skills} stood out — you scored in our top group "
        f"({candidate.final_score}/100) against the role's requirements.\n\n"
        "Would you be open to a 20-minute intro call this week?\n\n"
        "Best,\nThe Recruiting Team"
    )
    return OutreachDraft(
        candidate_id=candidate.candidate_id,
        candidate_name=name,
        subject=f"Quick chat about {role_line}?",
        body=body,
    )


def export_json_report(run: ScreeningRun) -> str:
    return run.model_dump_json(indent=2)


def export_markdown_report(run: ScreeningRun) -> str:
    lines = [
        "# ScreenLoop Screening Report",
        "",
        f"**Run ID:** {run.run_id}",
        f"**Candidates:** {len(run.candidates)}",
        "",
        "## Job Description",
        "",
        run.job_description[:500] + ("..." if len(run.job_description) > 500 else ""),
        "",
        "## Ranked Shortlist",
        "",
        "| Rank | Name | Score | Verdict | Second Look |",
        "|------|------|-------|---------|-------------|",
    ]

    ranked = sorted(
        [c for c in run.candidates if c.rank],
        key=lambda c: c.rank or 999,
    )
    for c in ranked:
        name = c.parsed.name if c.parsed else c.filename
        verdict = c.evaluation.verdict_line if c.evaluation else "—"
        second = "Yes" if c.second_look else "—"
        lines.append(f"| {c.rank} | {name} | {c.final_score} | {verdict} | {second} |")

    lines.extend(["", "## Evidence Traces", ""])
    for c in ranked[:5]:
        name = c.parsed.name if c.parsed else c.filename
        lines.append(f"### {name} (Score: {c.final_score})")
        if c.evaluation:
            for req in c.evaluation.requirements:
                lines.append(
                    f"- **{req.requirement}** [{req.met.value}]: "
                    f'"{req.evidence_quote}" — {req.note}'
                )
        if c.advocate and c.second_look:
            lines.append(f"- **Advocate case:** {c.advocate.case_for}")
            if c.evaluation_before_rescore:
                lines.append(
                    f"- **Score change:** {c.evaluation_before_rescore.score_0_100} → {c.final_score}"
                )
        lines.append("")

    return "\n".join(lines)
