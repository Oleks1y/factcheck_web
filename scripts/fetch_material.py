from __future__ import annotations

"""Material ingestion helpers for factcheck_web Task 3."""

import base64
import mimetypes
from pathlib import Path
from typing import Any, Dict
import urllib.parse
import urllib.request


LOCAL_SOURCE_KINDS = {
    "txt": "local-txt",
    "md": "local-markdown",
    "html": "local-html",
    "htm": "local-html",
    "pdf": "local-pdf",
    "docx": "local-docx",
}

URL_SOURCE_KINDS = {
    "pdf": "url-pdf",
}

SUPPORTED_LOCAL_EXTENSIONS = set(LOCAL_SOURCE_KINDS.keys())
DEFAULT_TIMEOUT_SECONDS = 20
EXTENSION_DEFAULT_MIME = {
    "txt": "text/plain",
    "md": "text/markdown",
    "html": "text/html",
    "htm": "text/html",
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


def _b64(value: bytes) -> str:
    return base64.b64encode(value).decode("ascii")


def _build_payload(
    *,
    source_kind: str,
    mime_guess: str,
    source_location: str,
    raw_text: str | None = None,
    raw_bytes: bytes | None = None,
) -> Dict[str, Any]:
    payload: Dict[str, Any] = {
        "source_kind": source_kind,
        "mime_guess": mime_guess,
        "source_location": source_location,
    }
    if raw_text is not None:
        payload["raw_text"] = raw_text
    if raw_bytes is not None:
        payload["raw_bytes_base64"] = _b64(raw_bytes)
    return payload


def _unsupported_payload(source_location: str, extension: str) -> Dict[str, Any]:
    return {
        "error": {
            "type": "unsupported_extension",
            "extension": extension,
            "supported_extensions": sorted(SUPPORTED_LOCAL_EXTENSIONS),
        },
        "source_location": source_location,
    }


def _guess_mime(name: str, default: str) -> str:
    guess, _ = mimetypes.guess_type(name)
    return guess or default


def _resolve_local_source(source_location: str) -> Dict[str, Any]:
    path = Path(source_location)
    if not path.exists():
        raise FileNotFoundError(source_location)

    extension = path.suffix.lower().lstrip(".")
    if extension not in LOCAL_SOURCE_KINDS:
        return _unsupported_payload(source_location, extension)

    source_kind = LOCAL_SOURCE_KINDS[extension]
    mime_guess = _guess_mime(path.name, EXTENSION_DEFAULT_MIME.get(extension, "application/octet-stream"))

    if extension in {"txt", "md", "html", "htm"}:
        raw_text = path.read_text(encoding="utf-8", errors="replace")
        return _build_payload(
            source_kind=source_kind,
            mime_guess=mime_guess,
            source_location=str(path.resolve()),
            raw_text=raw_text,
        )

    raw_bytes = path.read_bytes()
    return _build_payload(
        source_kind=source_kind,
        mime_guess=mime_guess,
        source_location=str(path.resolve()),
        raw_bytes=raw_bytes,
    )


def _resolve_url_source(source_location: str) -> Dict[str, Any]:
    parsed = urllib.parse.urlparse(source_location)
    extension = Path(parsed.path).suffix.lower().lstrip(".")
    suffix_source_kind = URL_SOURCE_KINDS.get(extension)

    with urllib.request.urlopen(source_location, timeout=DEFAULT_TIMEOUT_SECONDS) as response:
        headers = response.info()
        mime_guess = (
            headers.get_content_type()
            if hasattr(headers, "get_content_type")
            else "application/octet-stream"
        )
        mime_guess = mime_guess or "application/octet-stream"
        if mime_guess == "application/pdf":
            source_kind = "url-pdf"
        elif mime_guess in {"text/html", "application/xhtml+xml"}:
            source_kind = "url-html"
        else:
            source_kind = suffix_source_kind or "url-binary"
        charset = (
            headers.get_content_charset()
            if hasattr(headers, "get_content_charset")
            else None
        )
        raw_bytes = response.read()

    if source_kind == "url-pdf":
        return _build_payload(
            source_kind=source_kind,
            mime_guess=mime_guess,
            source_location=source_location,
            raw_bytes=raw_bytes,
        )

    if source_kind == "url-html":
        encoding = charset or "utf-8"
        raw_text = raw_bytes.decode(encoding, errors="replace")
        return _build_payload(
            source_kind=source_kind,
            mime_guess=mime_guess,
            source_location=source_location,
            raw_text=raw_text,
        )

    return _build_payload(
        source_kind=source_kind,
        mime_guess=mime_guess,
        source_location=source_location,
        raw_bytes=raw_bytes,
    )


def fetch_material(source_location: str) -> Dict[str, Any]:
    parsed = urllib.parse.urlparse(source_location)
    if parsed.scheme in {"http", "https"}:
        return _resolve_url_source(source_location)
    return _resolve_local_source(source_location)


if __name__ == "__main__":  # pragma: no cover - CLI is not exercised by tests
    import json
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("Usage: fetch_material.py <local-path-or-url>")
    result = fetch_material(sys.argv[1])
    print(json.dumps(result, indent=2))
