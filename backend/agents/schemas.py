"""Agent JSON schemas for structured outputs."""

REQUIREMENTS_SCHEMA = {
    "type": "object",
    "properties": {
        "requirements": {
            "type": "array",
            "items": {"type": "string"},
        },
    },
    "required": ["requirements"],
    "additionalProperties": False,
}

PARSER_SCHEMA = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "roles": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "company": {"type": "string"},
                    "duration": {"type": "string"},
                    "highlights": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["title", "company", "duration", "highlights"],
                "additionalProperties": False,
            },
        },
        "skills": {"type": "array", "items": {"type": "string"}},
        "education": {"type": "string"},
        "years_exp": {"type": "number"},
        "gaps": {"type": "array", "items": {"type": "string"}},
        "raw_flags": {"type": "array", "items": {"type": "string"}},
    },
    "required": [
        "name",
        "roles",
        "skills",
        "education",
        "years_exp",
        "gaps",
        "raw_flags",
    ],
    "additionalProperties": False,
}

EVALUATOR_SCHEMA = {
    "type": "object",
    "properties": {
        "requirements": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "requirement": {"type": "string"},
                    "met": {"type": "string", "enum": ["yes", "partial", "no"]},
                    "evidence_quote": {"type": "string"},
                    "weight": {"type": "number", "minimum": 0.5, "maximum": 2.0},
                    "note": {"type": "string"},
                },
                "required": ["requirement", "met", "evidence_quote", "weight", "note"],
                "additionalProperties": False,
            },
        },
        "score_0_100": {"type": "integer", "minimum": 0, "maximum": 100},
        "verdict_line": {"type": "string"},
        "red_flags": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["requirements", "score_0_100", "verdict_line", "red_flags"],
    "additionalProperties": False,
}

ADVOCATE_SCHEMA = {
    "type": "object",
    "properties": {
        "case_for": {"type": "string"},
        "strength": {"type": "string", "enum": ["weak", "moderate", "strong"]},
        "overlooked_evidence": {"type": "array", "items": {"type": "string"}},
        "recommend_second_look": {"type": "boolean"},
    },
    "required": ["case_for", "strength", "overlooked_evidence", "recommend_second_look"],
    "additionalProperties": False,
}

OUTREACH_SCHEMA = {
    "type": "object",
    "properties": {
        "subject": {"type": "string"},
        "body": {"type": "string"},
    },
    "required": ["subject", "body"],
    "additionalProperties": False,
}
