from __future__ import annotations

import io
import re
from pathlib import Path

from pypdf import PdfReader


def extract_text_from_bytes(filename: str, content: bytes) -> str:
    lower = filename.lower()
    if lower.endswith(".txt"):
        return content.decode("utf-8", errors="replace").strip()
    if lower.endswith(".pdf"):
        return extract_pdf_text(content)
    raise ValueError(f"Unsupported file type: {filename}. Use PDF or TXT.")


def extract_pdf_text(content: bytes) -> str:
    reader = PdfReader(io.BytesIO(content))
    parts: list[str] = []
    for page in reader.pages:
        text = page.extract_text() or ""
        parts.append(text)
    result = "\n".join(parts).strip()
    if not result:
        raise ValueError("PDF contains no extractable text (scanned PDFs not supported).")
    return result


def extract_text_from_path(path: Path) -> str:
    return extract_text_from_bytes(path.name, path.read_bytes())


def extract_requirements_heuristic(jd_text: str) -> list[str]:
    """Extract bullet requirements from JD text heuristically (fallback only)."""
    requirements: list[str] = []
    in_req_section = False

    for line in jd_text.splitlines():
        stripped = line.strip()
        lower = stripped.lower()
        if any(
            kw in lower
            for kw in ("requirements", "qualifications", "must have", "what we're looking for")
        ):
            in_req_section = True
            continue
        if in_req_section and stripped and stripped.startswith("#"):
            break
        if re.match(r"^(?:[-•*]\s+|\d+[.)]\s+)", stripped):
            req = re.sub(r"^(?:[-•*]\s+|\d+[.)]\s+)", "", stripped).strip()
            if len(req) > 10:
                requirements.append(req)

    if not requirements:
        for line in jd_text.splitlines():
            stripped = line.strip()
            if stripped.startswith(("-", "•")) and len(stripped) > 15:
                requirements.append(stripped.lstrip("-• ").strip())

    if not requirements:
        requirements = [
            line.strip()
            for line in jd_text.splitlines()
            if len(line.strip()) > 20 and not line.strip().startswith("#")
        ][:8]

    return requirements[:12]


# Backward-compatible alias used by older call sites / tests during transition.
extract_requirements_from_jd = extract_requirements_heuristic
