from __future__ import annotations

import json
from typing import Any

from backend.models import AdvocateStrength, CandidateResult, MetStatus


def _parser(name: str, skills: list[str], years: float, roles: list[dict], flags: list[str] | None = None):
    return (
        {
            "name": name,
            "roles": roles,
            "skills": skills,
            "education": "Bachelor's in relevant field",
            "years_exp": years,
            "gaps": [],
            "raw_flags": flags or [],
        },
        json.dumps({"name": name}),
    )


def _evaluator(score: int, verdict: str, requirements: list[dict], red_flags: list[str] | None = None):
    data = {
        "requirements": requirements,
        "score_0_100": score,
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


DEFAULT_REQUIREMENTS = [
    {
        "requirement": "5+ years full-cycle technical recruiting in SaaS",
        "met": MetStatus.YES.value,
        "evidence_quote": "6 years technical recruiting at CloudHire SaaS",
        "weight": 2.0,
        "note": "Exceeds minimum experience requirement.",
    },
    {
        "requirement": "Senior engineering placement track record",
        "met": MetStatus.YES.value,
        "evidence_quote": "Placed 12 Staff+ engineers in 2024",
        "weight": 1.5,
        "note": "Strong placement metrics documented.",
    },
    {
        "requirement": "ATS and sourcing tool proficiency",
        "met": MetStatus.YES.value,
        "evidence_quote": "Greenhouse, Lever, LinkedIn Recruiter",
        "weight": 1.0,
        "note": "All required tools listed.",
    },
]


def get_mock_handlers(candidates: list[CandidateResult]) -> dict[str, dict[str, Any]]:
    """Deterministic mock responses for CLI/tests without API calls."""
    handlers: dict[str, dict[str, Any]] = {}

    profiles = {
        "01_sarah_chen": ("Sarah Chen", 88, "Strong SaaS recruiter with proven Staff+ placements."),
        "02_marcus_williams": ("Marcus Williams", 82, "Solid agency background, excellent pipeline builder."),
        "03_priya_patel": ("Priya Patel", 79, "Good technical screening skills, Greenhouse expert."),
        "04_james_okonkwo": ("James Okonkwo", 76, "Experienced RPO recruiter, strong communication."),
        "05_emily_rodriguez": ("Emily Rodriguez", 74, "Agency veteran with diverse pipeline experience."),
        "06_david_kim": ("David Kim", 71, "Capable recruiter, meets most requirements."),
        "07_lisa_thompson": ("Lisa Thompson", 68, "Decent fit but lighter on Staff+ placements."),
        "08_alex_martinez": ("Alex Martinez", 65, "Generalist recruiter, limited SaaS depth."),
        # Advocate bait — great fit, bad keywords
        "09_jordan_blake": ("Jordan Blake", 42, "Unconventional background, weak keyword match."),
        "10_morgan_lee": ("Morgan Lee", 38, "Career switcher, formatting issues obscure experience."),
        "11_casey_rivera": ("Casey Rivera", 45, "Non-traditional path, strong hidden qualifications."),
        "12_taylor_brooks": ("Taylor Brooks", 52, "Junior-mid level, below senior threshold."),
        "13_chris_anderson": ("Chris Anderson", 48, "Limited SaaS experience, general HR background."),
        "14_jamie_foster": ("Jamie Foster", 44, "Coordinator background, aspiring recruiter."),
        "15_riley_morgan": ("Riley Morgan", 40, "Entry-level recruiting, needs development."),
    }

    advocate_bait = {"09_jordan_blake", "10_morgan_lee", "11_casey_rivera"}

    for candidate in candidates:
        cid = candidate.candidate_id
        if cid not in profiles:
            continue
        name, score, verdict = profiles[cid]
        handlers[cid] = {
            "parser": _parser(
                name,
                ["Technical Recruiting", "Greenhouse", "Boolean Search"],
                6.0 if score > 70 else 3.5,
                [{"title": "Technical Recruiter", "company": "TechCorp", "duration": "3 years", "highlights": ["Placed engineers"]}],
                ["Non-standard formatting"] if cid in advocate_bait else [],
            ),
            "evaluator": _evaluator(
                score,
                verdict,
                [
                    {**DEFAULT_REQUIREMENTS[0], "met": MetStatus.YES.value if score > 70 else MetStatus.NO.value},
                    {**DEFAULT_REQUIREMENTS[1], "met": MetStatus.YES.value if score > 65 else MetStatus.PARTIAL.value},
                    {**DEFAULT_REQUIREMENTS[2], "met": MetStatus.YES.value if score > 50 else MetStatus.NO.value},
                ],
                ["Keyword gaps"] if cid in advocate_bait else [],
            ),
        }

        if cid in advocate_bait:
            handlers[cid]["advocate"] = _advocate(
                AdvocateStrength.STRONG.value,
                f"{name} is a false negative — career switcher with 7 years equivalent recruiting "
                f"experience in talent operations that maps directly to this role.",
                True,
                [
                    "Led hiring for 40-person engineering org as Talent Ops Manager",
                    "Built Boolean search playbooks used by 5 recruiters",
                    "Placed 8 senior engineers through internal mobility program",
                ],
            )
            handlers[cid]["rescore"] = _evaluator(
                78,
                f"Strong fit after advocate review — overlooked talent ops experience.",
                [
                    {**DEFAULT_REQUIREMENTS[0], "met": MetStatus.YES.value, "note": "Talent ops counts as recruiting."},
                    {**DEFAULT_REQUIREMENTS[1], "met": MetStatus.PARTIAL.value, "note": "Internal mobility placements valid."},
                    DEFAULT_REQUIREMENTS[2],
                ],
            )
        elif score < 70:
            handlers[cid]["advocate"] = _advocate(
                AdvocateStrength.WEAK.value,
                f"{name} does not present a compelling case for reconsideration.",
                False,
                [],
            )

    return handlers
