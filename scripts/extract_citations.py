from __future__ import annotations

"""Citation extraction helpers for the factcheck_web skill."""

import json
import re
import sys
from typing import List, TypedDict


class Citation(TypedDict):
    kind: str
    value: str


URL_RE = re.compile(r"https?://[^\s<>\"]+")
DOI_RE = re.compile(r"\b(?:doi:\s*)?(10\.\d{4,9}/[-._;()/:A-Z0-9]+)\b", re.IGNORECASE)
NUMBERED_REFERENCE_RE = re.compile(r"(?m)^\s*(?:\[\d+\]|\d+[.)])\s+(.+?)\s*$")
TRAILING_PUNCTUATION = ".,;:"


def _clean_url(value: str) -> str:
    return value.rstrip(TRAILING_PUNCTUATION)


def _clean_doi(value: str) -> str:
    return value.rstrip(TRAILING_PUNCTUATION)


def _collect_matches(text: str) -> List[tuple[int, str, str]]:
    matches: List[tuple[int, str, str]] = []

    for match in URL_RE.finditer(text):
        value = _clean_url(match.group(0))
        if value:
            matches.append((match.start(), "url", value))

    for match in DOI_RE.finditer(text):
        value = _clean_doi(match.group(1))
        if value:
            matches.append((match.start(1), "doi", value))

    for match in NUMBERED_REFERENCE_RE.finditer(text):
        value = match.group(1).strip()
        if value:
            matches.append((match.start(1), "numbered_reference", value))

    matches.sort(key=lambda item: item[0])
    return matches


def extract_citations(text: str) -> List[Citation]:
    seen: set[tuple[str, str]] = set()
    citations: List[Citation] = []

    for _, kind, value in _collect_matches(text):
        key = (kind, value)
        if key in seen:
            continue
        seen.add(key)
        citations.append({"kind": kind, "value": value})

    return citations


if __name__ == "__main__":  # pragma: no cover - CLI is not exercised by tests
    if len(sys.argv) > 1:
        input_text = " ".join(sys.argv[1:])
    else:
        input_text = sys.stdin.read()
    print(json.dumps(extract_citations(input_text), indent=2))
