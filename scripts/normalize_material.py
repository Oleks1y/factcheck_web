from __future__ import annotations

"""Material normalization helpers for the factcheck_web skill."""

import base64
import re
from io import BytesIO
from typing import Any, Dict
from zipfile import ZipFile
import xml.etree.ElementTree as ET

try:
    import trafilatura
except ImportError:  # pragma: no cover - optional dependency
    trafilatura = None

try:
    import fitz  # PyMuPDF
except ImportError:  # pragma: no cover - optional dependency
    fitz = None

try:
    from docx import Document
except ImportError:  # pragma: no cover - optional dependency
    Document = None


MAX_BODY_SNIPPET = 16_384
HTML_TITLE_RE = re.compile(r"<title\s*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
HTML_BODY_RE = re.compile(r"<body[^>]*>(.*?)</body>", re.IGNORECASE | re.DOTALL)
PDF_TEXT_RE = re.compile(rb"\(([^()]*)\)")
PDF_PAGE_RE = re.compile(rb"/Type /Page\b")
WORD_NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
ARTICLE_BYLINE_RE = re.compile(r"\bby\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2}\b")
REPORT_SIGNAL_PATTERNS = (
    (re.compile(r"\bexecutive summary\b"), 2),
    (re.compile(r"\bmethodology\b"), 2),
    (re.compile(r"\bappendix\b"), 1),
    (re.compile(r"\breferences\b"), 1),
    (re.compile(r"\babout this report\b"), 2),
    (re.compile(r"\bsurvey sample\b"), 1),
)


def _strip_tags(value: str) -> str:
    value = re.sub(r"<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def _extract_html_title(raw_text: str) -> str | None:
    match = HTML_TITLE_RE.search(raw_text)
    if match:
        return match.group(1).strip()
    return None


def _extract_html_body(raw_text: str) -> str:
    if trafilatura:
        try:
            extracted = trafilatura.extract(raw_text, include_comments=False)
            if extracted:
                return extracted.strip()
        except Exception:
            pass
    body_fragment = raw_text
    match = HTML_BODY_RE.search(raw_text)
    if match:
        body_fragment = match.group(1)
    body_text = _strip_tags(body_fragment)
    return body_text[:MAX_BODY_SNIPPET]


def _extract_html_fields(raw_text: str) -> Dict[str, str]:
    warning = None
    if not trafilatura:
        warning = "html_fallback_parser"
    return {
        "title": _extract_html_title(raw_text),
        "body_text": _extract_html_body(raw_text),
        "normalization_warning": warning,
    }


def _extract_pdf_fields(raw_bytes: bytes) -> Dict[str, Any]:
    if fitz:
        try:
            document = fitz.open(stream=raw_bytes, filetype="pdf")
            pages = [page.get_text("text").strip() for page in document]
            body_text = "\n".join(filter(None, pages))
            page_count = document.page_count
            document.close()
            return {
                "body_text": body_text,
                "page_count": page_count,
                "normalization_warning": None,
                "normalization_error": None,
            }
        except Exception:
            pass

    text_chunks = []
    for match in PDF_TEXT_RE.findall(raw_bytes):
        try:
            candidate = match.decode("utf-8").strip()
        except UnicodeDecodeError:
            candidate = match.decode("latin1", errors="ignore").strip()
        if candidate:
            text_chunks.append(candidate)
    page_count = max(1, len(PDF_PAGE_RE.findall(raw_bytes)))
    body_text = "\n".join(text_chunks)
    if body_text:
        return {
            "body_text": body_text,
            "page_count": page_count,
            "normalization_warning": "pdf_fallback_parser",
            "normalization_error": None,
        }
    return {
        "body_text": "",
        "page_count": None,
        "normalization_warning": "pdf_fallback_parser",
        "normalization_error": "pdf_text_extraction_failed",
    }


def _extract_docx_fields(raw_bytes: bytes) -> Dict[str, Any]:
    if Document:
        try:
            doc = Document(BytesIO(raw_bytes))
            paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
            headings: list[str] = []
            for paragraph in doc.paragraphs:
                style = getattr(paragraph, "style", None)
                if style and "heading" in paragraph.style.name.lower():
                    candidate = paragraph.text.strip()
                    if candidate:
                        headings.append(candidate)
            return {
                "body_text": "\n".join(paragraphs),
                "headings": headings,
                "normalization_warning": None,
                "normalization_error": None,
            }
        except Exception:
            pass

    try:
        with ZipFile(BytesIO(raw_bytes)) as archive:
            document_xml = archive.read("word/document.xml")
        root = ET.fromstring(document_xml)
        paragraphs = []
        headings: list[str] = []
        for paragraph in root.findall(".//w:p", WORD_NS):
            style_value = ""
            style = paragraph.find("./w:pPr/w:pStyle", WORD_NS)
            if style is not None:
                style_value = style.attrib.get(f"{{{WORD_NS['w']}}}val", "")
            texts = [node.text or "" for node in paragraph.findall(".//w:t", WORD_NS)]
            candidate = "".join(texts).strip()
            if not candidate:
                continue
            paragraphs.append(candidate)
            if style_value.lower().startswith("heading"):
                headings.append(candidate)
        return {
            "body_text": "\n".join(paragraphs),
            "headings": headings,
            "normalization_warning": "docx_xml_fallback",
            "normalization_error": None,
        }
    except Exception:
        pass

    return {
        "body_text": "",
        "headings": [],
        "normalization_warning": "docx_xml_fallback",
        "normalization_error": "docx_text_extraction_failed",
    }


def _text_body(payload: Dict[str, Any]) -> str:
    return payload.get("raw_text", "") or ""


def _guess_document_type(
    *,
    source_kind: str,
    title: str | None,
    body_text: str,
    headings: list[str],
) -> str:
    article_score = 0
    report_score = 0

    combined_text = "\n".join(filter(None, [title or "", body_text, "\n".join(headings)]))
    lowered_text = combined_text.lower()

    if title:
        article_score += 1
    if ARTICLE_BYLINE_RE.search(combined_text):
        article_score += 2
    if "html" in source_kind:
        article_score += 1

    for pattern, score in REPORT_SIGNAL_PATTERNS:
        if pattern.search(lowered_text):
            report_score += score

    report_headings = {"executive summary", "methodology", "appendix", "references"}
    for heading in headings:
        if heading.strip().lower() in report_headings:
            report_score += 1

    if report_score > article_score:
        return "report"
    return "article"


def _raw_bytes(payload: Dict[str, Any]) -> bytes:
    if "raw_bytes" in payload and payload["raw_bytes"] is not None:
        return payload["raw_bytes"]
    encoded = payload.get("raw_bytes_base64")
    if encoded:
        return base64.b64decode(encoded.encode("ascii"), validate=True)
    return b""


def normalize_material(payload: Dict[str, Any]) -> Dict[str, Any]:
    source_kind = payload.get("source_kind", "")
    normalized: Dict[str, Any] = {
        "source_kind": source_kind,
        "source_location": payload.get("source_location"),
        "title": None,
        "author": None,
        "publisher": None,
        "published_date": None,
        "updated_date": None,
        "body_text": "",
        "citations": [],
        "document_type_guess": None,
        "page_count": None,
        "headings": [],
        "normalization_warning": None,
        "normalization_error": None,
    }

    if "html" in source_kind:
        html_fields = _extract_html_fields(payload.get("raw_text", ""))
        normalized["title"] = html_fields.get("title") or normalized["title"]
        normalized["body_text"] = html_fields.get("body_text", "")
        normalized["normalization_warning"] = html_fields.get("normalization_warning")
    elif "pdf" in source_kind:
        try:
            raw_bytes = _raw_bytes(payload)
        except Exception:
            normalized["normalization_error"] = "raw_bytes_base64_decode_failed"
            return normalized
        pdf_fields = _extract_pdf_fields(raw_bytes)
        normalized["body_text"] = pdf_fields.get("body_text", "")
        normalized["page_count"] = pdf_fields.get("page_count")
        normalized["normalization_warning"] = pdf_fields.get("normalization_warning")
        normalized["normalization_error"] = pdf_fields.get("normalization_error")
    elif "docx" in source_kind:
        try:
            raw_bytes = _raw_bytes(payload)
        except Exception:
            normalized["normalization_error"] = "raw_bytes_base64_decode_failed"
            return normalized
        docx_fields = _extract_docx_fields(raw_bytes)
        normalized["body_text"] = docx_fields.get("body_text", "")
        normalized["headings"] = docx_fields.get("headings", [])
        normalized["normalization_warning"] = docx_fields.get("normalization_warning")
        normalized["normalization_error"] = docx_fields.get("normalization_error")
    else:
        normalized["body_text"] = _text_body(payload)

    if normalized["normalization_error"] is None:
        normalized["document_type_guess"] = _guess_document_type(
            source_kind=source_kind,
            title=normalized["title"],
            body_text=normalized["body_text"],
            headings=normalized["headings"],
        )

    return normalized
