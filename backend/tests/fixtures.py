from __future__ import annotations

import json
import re
from typing import Any

from backend.models import AdvocateStrength, CandidateResult, MetStatus


# Deterministic sample requirements — independent of JD prose formatting.
SAMPLE_REQUIREMENTS = [
    "5+ years of full-cycle technical recruiting experience in SaaS or technology companies",
    "Proven track record filling senior engineering roles (Staff+ level) within 45-day SLA",
    "Experience with Greenhouse or Lever ATS and sourcing tools (LinkedIn Recruiter, Gem)",
    "Strong Boolean search skills and ability to evaluate technical resumes without engineering support",
    "Experience building diverse pipelines and running structured debriefs with hiring managers",
    "Excellent written communication for candidate outreach and hiring manager updates",
    "Bachelor's degree or equivalent practical experience",
]


def get_mock_requirements() -> list[str]:
    return list(SAMPLE_REQUIREMENTS)


def get_mock_requirements_response(
    requirements: list[str] | None = None,
) -> tuple[dict[str, Any], str]:
    data = {"requirements": list(requirements or SAMPLE_REQUIREMENTS)}
    return data, json.dumps(data)


def _line(raw_text: str, *needles: str) -> str:
    for line in raw_text.splitlines():
        stripped = line.strip()
        if stripped and any(needle.casefold() in stripped.casefold() for needle in needles):
            return stripped
    return "Not found"


def _parser(candidate: CandidateResult, name: str, level: int):
    raw_text = candidate.raw_text
    role_line = _line(raw_text, " — ", " | ")
    role_parts = re.split(r"\s+[—|]\s+", role_line, maxsplit=1)
    roles = []
    if role_line != "Not found":
        roles.append(
            {
                "title": role_parts[0],
                "company": role_parts[1] if len(role_parts) > 1 else "",
                "duration": "",
                "highlights": [],
            }
        )
    skills = [
        skill
        for skill in ("Greenhouse", "Lever", "LinkedIn Recruiter", "Gem", "Boolean Search")
        if skill.casefold() in raw_text.casefold()
    ]
    years_match = re.search(r"(\d+)\s+years", raw_text, re.IGNORECASE)
    education = _line(raw_text, "education")
    data = {
        "name": name,
        "roles": roles,
        "skills": skills,
        "education": "" if education == "Not found" else education,
        "years_exp": float(years_match.group(1)) if years_match else float(max(level, 0)),
        "gaps": [],
        "raw_flags": ["Non-standard formatting"] if level == 1 else [],
    }
    return data, json.dumps(data)


def _requirement_config(requirement: str) -> tuple[tuple[str, ...], int, float]:
    lowered = requirement.casefold()
    if "full-cycle" in lowered or "years" in lowered:
        return (
            ("full-cycle", "years agency recruiting", "years technical recruiting", "equivalent experience"),
            3,
            2.0,
        )
    if "senior engineering" in lowered or "staff+" in lowered:
        return (
            ("staff+", "senior engineering", "senior roles", "senior engineers", "technical interviews"),
            4,
            1.75,
        )
    if any(word in lowered for word in ("greenhouse", "lever", "ats", "sourcing tools")):
        return (("greenhouse", "lever", "ats"), 3, 1.5)
    if "boolean" in lowered:
        return (("boolean",), 3, 1.25)
    if "diverse" in lowered or "debrief" in lowered:
        return (("diverse", "structured debrief", "debrief", "underrepresented"), 3, 1.0)
    if "written communication" in lowered or "candidate outreach" in lowered:
        return (("written communication", "candidate outreach", "candidate communication"), 2, 1.0)
    if "degree" in lowered or "education" in lowered:
        return (("education", "b.s.", "b.a.", "m.s.", "ms computer"), 1, 0.75)
    return ((), 5, 1.0)


def _evaluator(
    verdict: str,
    requirements: list[str],
    raw_text: str,
    level: int,
    red_flags: list[str] | None = None,
    status_overrides: dict[str, MetStatus] | None = None,
):
    rows = []
    for requirement in requirements:
        needles, threshold, weight = _requirement_config(requirement)
        evidence = _line(raw_text, *needles) if needles else "Not found"
        if evidence == "Not found":
            met = MetStatus.NO
        elif level >= threshold:
            met = MetStatus.YES
        elif level >= max(1, threshold - 2):
            met = MetStatus.PARTIAL
        else:
            met = MetStatus.NO
        if evidence != "Not found" and status_overrides and requirement in status_overrides:
            met = status_overrides[requirement]
        rows.append(
            {
                "requirement": requirement,
                "met": met.value,
                "evidence_quote": evidence,
                "weight": weight,
                "note": (
                    "Grounded resume evidence supports this assessment."
                    if evidence != "Not found"
                    else "No direct evidence was found in the resume."
                ),
            }
        )
    data = {
        "requirements": rows,
        "score_0_100": 0,
        "verdict_line": verdict,
        "red_flags": red_flags or [],
    }
    return data, json.dumps(data)


def _advocate(strength: str, case: str, recommend: bool, evidence: list[str]):
    data = {
        "case_for": case,
        "strength": strength,
        "overlooked_evidence": evidence,
        "recommend_second_look": recommend,
    }
    return data, json.dumps(data)


def get_mock_handlers(
    candidates: list[CandidateResult], requirements: list[str]
) -> dict[str, dict[str, Any]]:
    """Deterministic mock responses for CLI/tests without API calls."""
    handlers: dict[str, Any] = {
        "__requirements__": get_mock_requirements_response(requirements),
    }

    profiles = {
        "01_sarah_chen": ("Sarah Chen", 5, "Strong SaaS recruiter with proven Staff+ placements."),
        "02_marcus_williams": ("Marcus Williams", 5, "Solid agency background and pipeline ownership."),
        "03_priya_patel": ("Priya Patel", 4, "Strong technical screening and Greenhouse experience."),
        "04_james_okonkwo": ("James Okonkwo", 4, "Experienced RPO recruiter with diverse pipelines."),
        "05_emily_rodriguez": ("Emily Rodriguez", 4, "Agency recruiter with senior placements."),
        "06_david_kim": ("David Kim", 3, "Meets several core technical recruiting requirements."),
        "07_lisa_thompson": ("Lisa Thompson", 3, "Relevant recruiter with lighter senior-level evidence."),
        "08_alex_martinez": ("Alex Martinez", 4, "Generalist recruiter with limited SaaS depth."),
        "09_jordan_blake": ("Jordan Blake", 1, "Non-standard titles hide relevant talent work."),
        "10_morgan_lee": ("Morgan Lee", 1, "Career switcher whose engineering background needs review."),
        "11_casey_rivera": ("Casey Rivera", 1, "Non-traditional talent path needs a second look."),
        "12_taylor_brooks": ("Taylor Brooks", 2, "Junior recruiter below the senior threshold."),
        "13_chris_anderson": ("Chris Anderson", 1, "General HR background with limited technical evidence."),
        "14_jamie_foster": ("Jamie Foster", 1, "Coordinator experience without full-cycle ownership."),
        "15_riley_morgan": ("Riley Morgan", 0, "Entry-level profile without senior recruiting evidence."),
    }

    advocate_bait = {"09_jordan_blake", "10_morgan_lee", "11_casey_rivera"}

    for candidate in candidates:
        cid = candidate.candidate_id
        if cid not in profiles:
            continue
        name, level, verdict = profiles[cid]
        handlers[cid] = {
            "parser": _parser(candidate, name, level),
            "evaluator": _evaluator(
                verdict,
                requirements,
                candidate.raw_text,
                level,
                ["Keyword gaps"] if cid in advocate_bait else [],
                (
                    {
                        requirement: (
                            MetStatus.PARTIAL
                            if "degree" in requirement.casefold()
                            else MetStatus.NO
                        )
                        for requirement in requirements
                        if any(
                            keyword in requirement.casefold()
                            for keyword in ("full-cycle", "greenhouse", "lever", "degree")
                        )
                    }
                    if cid == "11_casey_rivera"
                    else None
                ),
            ),
        }

        if cid in advocate_bait:
            evidence_map = {
                "09_jordan_blake": (
                    "ran all hiring for 40 person engineering org",
                    "wrote boolean search playbooks used by recruiting team",
                    'placed 8 senior engineers through internal mobility (not counted as "recruiting" in title)',
                ),
                "10_morgan_lee": (
                    "Built hiring process for 60-person distributed eng team",
                    "Internal mobility: moved 6 engineers to senior/staff roles",
                    "Conducted 200+ technical interviews",
                ),
                "11_casey_rivera": (
                    "Designed and ran technical hiring program",
                    "Created Boolean search templates",
                    "Achieved 42-day average fill time",
                ),
            }
            evidence = [
                _line(candidate.raw_text, needle) for needle in evidence_map[cid]
            ]
            handlers[cid]["advocate"] = _advocate(
                AdvocateStrength.STRONG.value,
                f"{name} is a false negative: concrete hiring work is hidden by "
                "non-standard titles and formatting.",
                True,
                evidence,
            )
            handlers[cid]["rescore"] = _evaluator(
                "Strong fit after grounded Advocate review.",
                requirements,
                candidate.raw_text,
                3 if cid == "11_casey_rivera" else 4,
            )
        else:
            handlers[cid]["advocate"] = _advocate(
                AdvocateStrength.WEAK.value,
                f"{name} does not present a compelling case for reconsideration.",
                False,
                [],
            )

    return handlers
