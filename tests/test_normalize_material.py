import base64
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import normalize_material


FIXTURES = Path(__file__).resolve().parent / "fixtures"
REQUIRED_KEYS = {
    "source_kind",
    "source_location",
    "title",
    "author",
    "publisher",
    "published_date",
    "updated_date",
    "body_text",
    "citations",
    "document_type_guess",
}


class NormalizeMaterialTests(unittest.TestCase):
    def _base_payload(self, source_kind, mime_guess, raw_text=None, raw_bytes=None, source_location=None):
        if source_location is None:
            source_location = FIXTURES / "sample.txt"
        payload = {
            "source_kind": source_kind,
            "source_location": str(source_location),
            "mime_guess": mime_guess,
        }
        if raw_text is not None:
            payload["raw_text"] = raw_text
        if raw_bytes is not None:
            payload["raw_bytes_base64"] = base64.b64encode(raw_bytes).decode("ascii")
        return payload

    def test_html_extraction_returns_title_and_body(self):
        html_text = (FIXTURES / "sample.html").read_text(encoding="utf-8")
        payload = self._base_payload("local-html", "text/html", raw_text=html_text, source_location=FIXTURES / "sample.html")

        normalized = normalize_material.normalize_material(payload)

        self.assertEqual(normalized["title"], "Sample")
        self.assertIn("Factcheck HTML fixture", normalized["body_text"])
        self.assertEqual(normalized["document_type_guess"], "article")
        self.assertEqual(normalized["source_kind"], payload["source_kind"])
        self.assertTrue(REQUIRED_KEYS.issubset(normalized.keys()))
        self.assertIn("normalization_error", normalized)
        self.assertIsNone(normalized["normalization_error"])

    def test_pdf_extraction_returns_text_and_page_count(self):
        payload = self._base_payload("local-pdf", "application/pdf", raw_bytes=(FIXTURES / "sample.pdf").read_bytes(), source_location=FIXTURES / "sample.pdf")

        normalized = normalize_material.normalize_material(payload)

        self.assertIn("Sample PDF body", normalized["body_text"])
        self.assertEqual(normalized.get("page_count"), 1)
        self.assertTrue(REQUIRED_KEYS.issubset(normalized.keys()))
        self.assertIn("normalization_error", normalized)
        self.assertIsNone(normalized["normalization_error"])

    def test_docx_extraction_returns_text_and_headings(self):
        payload = self._base_payload("local-docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", raw_bytes=(FIXTURES / "sample.docx").read_bytes(), source_location=FIXTURES / "sample.docx")

        normalized = normalize_material.normalize_material(payload)

        self.assertIn("Document Heading", normalized["body_text"])
        self.assertIn("Document paragraph text.", normalized["body_text"])
        self.assertEqual(normalized.get("headings"), ["Document Heading"])
        self.assertTrue(REQUIRED_KEYS.issubset(normalized.keys()))
        self.assertIn("normalization_error", normalized)
        self.assertIsNone(normalized["normalization_error"])

    def test_text_files_return_raw_body(self):
        raw_text = (FIXTURES / "sample.txt").read_text(encoding="utf-8")
        payload = self._base_payload("local-txt", "text/plain", raw_text=raw_text, source_location=FIXTURES / "sample.txt")

        normalized = normalize_material.normalize_material(payload)

        self.assertEqual(normalized["body_text"], raw_text)
        self.assertTrue(REQUIRED_KEYS.issubset(normalized.keys()))
        self.assertIn("normalization_error", normalized)
        self.assertIsNone(normalized["normalization_error"])

    def test_markdown_files_return_raw_body(self):
        raw_text = (FIXTURES / "sample.md").read_text(encoding="utf-8")
        payload = self._base_payload("local-markdown", "text/markdown", raw_text=raw_text, source_location=FIXTURES / "sample.md")

        normalized = normalize_material.normalize_material(payload)

        self.assertEqual(normalized["body_text"], raw_text)
        self.assertTrue(REQUIRED_KEYS.issubset(normalized.keys()))
        self.assertIn("normalization_error", normalized)
        self.assertIsNone(normalized["normalization_error"])

    def test_article_like_material_is_classified_as_article(self):
        html_text = """
        <html>
          <head><title>City Council Approves Transit Budget</title></head>
          <body>
            <p>By Jane Reporter</p>
            <p>The city council approved a new transit budget on Monday after a late-night vote.</p>
          </body>
        </html>
        """
        payload = self._base_payload("local-html", "text/html", raw_text=html_text, source_location=FIXTURES / "article.html")

        normalized = normalize_material.normalize_material(payload)

        self.assertEqual(normalized["document_type_guess"], "article")

    def test_report_like_material_is_classified_as_report(self):
        raw_text = (
            "# Executive Summary\n"
            "This report reviews national air quality indicators.\n\n"
            "## Methodology\n"
            "We analyzed a 2024 survey sample and administrative records.\n\n"
            "## Appendix\n"
            "Additional tables are included below.\n"
        )
        payload = self._base_payload("local-markdown", "text/markdown", raw_text=raw_text, source_location=FIXTURES / "report.md")

        normalized = normalize_material.normalize_material(payload)

        self.assertEqual(normalized["document_type_guess"], "report")

    def test_invalid_pdf_sets_normalization_error(self):
        payload = self._base_payload("local-pdf", "application/pdf", raw_bytes=b"not a real pdf", source_location=FIXTURES / "broken.pdf")

        normalized = normalize_material.normalize_material(payload)

        self.assertEqual(normalized["body_text"], "")
        self.assertIsNotNone(normalized["normalization_error"])
        self.assertIsNone(normalized["document_type_guess"])

    def test_invalid_docx_sets_normalization_error(self):
        payload = self._base_payload(
            "local-docx",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            raw_bytes=b"not a real docx",
            source_location=FIXTURES / "broken.docx",
        )

        normalized = normalize_material.normalize_material(payload)

        self.assertEqual(normalized["body_text"], "")
        self.assertIsNotNone(normalized["normalization_error"])
        self.assertIsNone(normalized["document_type_guess"])

    def test_invalid_raw_bytes_base64_sets_normalization_error(self):
        payload = {
            "source_kind": "local-pdf",
            "source_location": str(FIXTURES / "broken.pdf"),
            "mime_guess": "application/pdf",
            "raw_bytes_base64": "!!!not-base64!!!",
        }

        normalized = normalize_material.normalize_material(payload)

        self.assertEqual(normalized["body_text"], "")
        self.assertEqual(normalized["normalization_error"], "raw_bytes_base64_decode_failed")
        self.assertIsNone(normalized["document_type_guess"])

    def test_permissive_base64_edge_cases_are_rejected(self):
        for invalid_base64 in ("____", "AA A="):
            with self.subTest(raw_bytes_base64=invalid_base64):
                payload = {
                    "source_kind": "local-pdf",
                    "source_location": str(FIXTURES / "broken.pdf"),
                    "mime_guess": "application/pdf",
                    "raw_bytes_base64": invalid_base64,
                }

                normalized = normalize_material.normalize_material(payload)

                self.assertEqual(normalized["body_text"], "")
                self.assertEqual(normalized["normalization_error"], "raw_bytes_base64_decode_failed")

    def test_normalization_emits_shared_representation_keys(self):
        raw_text = (FIXTURES / "sample.html").read_text(encoding="utf-8")
        payload = self._base_payload("local-html", "text/html", raw_text=raw_text, source_location=FIXTURES / "sample.html")
        normalized = normalize_material.normalize_material(payload)

        self.assertTrue(REQUIRED_KEYS.issubset(normalized.keys()))
