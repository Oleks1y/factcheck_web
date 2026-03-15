"""Unit tests for the Task 3 fetch_material implementation."""

import base64
from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock, patch


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import fetch_material


FIXTURES = Path(__file__).resolve().parent / "fixtures"


class _FakeHeaders:
    def __init__(self, content_type, charset=None):
        self._content_type = content_type
        self._charset = charset

    def get_content_type(self):
        return self._content_type

    def get_content_charset(self):
        return self._charset


class FetchMaterialTests(unittest.TestCase):
    def test_local_txt_routing(self):
        payload = fetch_material.fetch_material(str(FIXTURES / "sample.txt"))
        self.assertEqual(payload["source_kind"], "local-txt")
        self.assertEqual(payload["mime_guess"], "text/plain")
        self.assertEqual(payload["raw_text"], "Hello text fixture\n")
        self.assertTrue(payload["source_location"].endswith("sample.txt"))

    def test_local_html_routing(self):
        payload = fetch_material.fetch_material(str(FIXTURES / "sample.html"))
        self.assertEqual(payload["source_kind"], "local-html")
        self.assertEqual(payload["mime_guess"], "text/html")
        self.assertIn("Factcheck HTML fixture", payload["raw_text"])

    def test_local_markdown_routing(self):
        payload = fetch_material.fetch_material(str(FIXTURES / "sample.md"))
        self.assertEqual(payload["source_kind"], "local-markdown")
        self.assertEqual(payload["mime_guess"], "text/markdown")
        self.assertIn("# Markdown fixture", payload["raw_text"])

    def test_local_pdf_routing(self):
        payload = fetch_material.fetch_material(str(FIXTURES / "sample.pdf"))
        self.assertEqual(payload["source_kind"], "local-pdf")
        self.assertEqual(payload["mime_guess"], "application/pdf")
        raw_bytes = base64.b64decode(payload["raw_bytes_base64"].encode("ascii"))
        expected = (FIXTURES / "sample.pdf").read_bytes()
        self.assertEqual(raw_bytes, expected)

    def test_local_docx_routing(self):
        payload = fetch_material.fetch_material(str(FIXTURES / "sample.docx"))
        self.assertEqual(payload["source_kind"], "local-docx")
        self.assertEqual(
            payload["mime_guess"],
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        raw_bytes = base64.b64decode(payload["raw_bytes_base64"].encode("ascii"))
        expected = (FIXTURES / "sample.docx").read_bytes()
        self.assertEqual(raw_bytes, expected)

    @patch("scripts.fetch_material.urllib.request.urlopen")
    def test_url_html_classification(self, mock_urlopen):
        html_text = "<html><body>Remote HTML</body></html>"
        mock_response = MagicMock()
        mock_response.read.return_value = html_text.encode("utf-8")
        mock_response.info.return_value = _FakeHeaders("text/html", "utf-8")
        mock_response.__enter__.return_value = mock_response
        mock_urlopen.return_value = mock_response

        payload = fetch_material.fetch_material("https://example.com/story")
        self.assertEqual(payload["source_kind"], "url-html")
        self.assertEqual(payload["mime_guess"], "text/html")
        self.assertEqual(payload["raw_text"], html_text)

    @patch("scripts.fetch_material.urllib.request.urlopen")
    def test_url_pdf_classification(self, mock_urlopen):
        pdf_bytes = b"%PDF-1.4 remote"
        mock_response = MagicMock()
        mock_response.read.return_value = pdf_bytes
        mock_response.info.return_value = _FakeHeaders("application/pdf")
        mock_response.__enter__.return_value = mock_response
        mock_urlopen.return_value = mock_response

        payload = fetch_material.fetch_material("https://example.com/report.pdf")
        self.assertEqual(payload["source_kind"], "url-pdf")
        self.assertEqual(payload["mime_guess"], "application/pdf")
        self.assertEqual(payload["raw_bytes_base64"], base64.b64encode(pdf_bytes).decode("ascii"))
        _, kwargs = mock_urlopen.call_args
        self.assertEqual(kwargs["timeout"], fetch_material.DEFAULT_TIMEOUT_SECONDS)

    @patch("scripts.fetch_material.urllib.request.urlopen")
    def test_url_pdf_classification_uses_content_type_without_suffix(self, mock_urlopen):
        pdf_bytes = b"%PDF-1.4 no suffix"
        mock_response = MagicMock()
        mock_response.read.return_value = pdf_bytes
        mock_response.info.return_value = _FakeHeaders("application/pdf")
        mock_response.__enter__.return_value = mock_response
        mock_urlopen.return_value = mock_response

        payload = fetch_material.fetch_material("https://example.com/download?id=123")
        self.assertEqual(payload["source_kind"], "url-pdf")
        self.assertEqual(payload["mime_guess"], "application/pdf")
        self.assertEqual(payload["raw_bytes_base64"], base64.b64encode(pdf_bytes).decode("ascii"))

    @patch("scripts.fetch_material.urllib.request.urlopen")
    def test_url_html_content_type_overrides_pdf_suffix(self, mock_urlopen):
        html_text = "<html><body>Login required</body></html>"
        mock_response = MagicMock()
        mock_response.read.return_value = html_text.encode("utf-8")
        mock_response.info.return_value = _FakeHeaders("text/html", "utf-8")
        mock_response.__enter__.return_value = mock_response
        mock_urlopen.return_value = mock_response

        payload = fetch_material.fetch_material("https://example.com/report.pdf")
        self.assertEqual(payload["source_kind"], "url-html")
        self.assertEqual(payload["mime_guess"], "text/html")
        self.assertEqual(payload["raw_text"], html_text)

    @patch("scripts.fetch_material.urllib.request.urlopen")
    def test_url_pdf_suffix_falls_back_when_content_type_is_generic(self, mock_urlopen):
        pdf_bytes = b"%PDF-1.4 generic content type"
        mock_response = MagicMock()
        mock_response.read.return_value = pdf_bytes
        mock_response.info.return_value = _FakeHeaders("application/octet-stream")
        mock_response.__enter__.return_value = mock_response
        mock_urlopen.return_value = mock_response

        payload = fetch_material.fetch_material("https://example.com/report.pdf")
        self.assertEqual(payload["source_kind"], "url-pdf")
        self.assertEqual(payload["mime_guess"], "application/octet-stream")
        self.assertEqual(payload["raw_bytes_base64"], base64.b64encode(pdf_bytes).decode("ascii"))

    @patch("scripts.fetch_material.urllib.request.urlopen")
    def test_url_generic_binary_without_suffix_stays_binary(self, mock_urlopen):
        binary_bytes = b"%PDF-1.4 maybe pdf, maybe generic binary"
        mock_response = MagicMock()
        mock_response.read.return_value = binary_bytes
        mock_response.info.return_value = _FakeHeaders("application/octet-stream")
        mock_response.__enter__.return_value = mock_response
        mock_urlopen.return_value = mock_response

        payload = fetch_material.fetch_material("https://example.com/download?id=123")
        self.assertEqual(payload["source_kind"], "url-binary")
        self.assertEqual(payload["mime_guess"], "application/octet-stream")
        self.assertEqual(payload["raw_bytes_base64"], base64.b64encode(binary_bytes).decode("ascii"))

    def test_unsupported_extension(self):
        payload = fetch_material.fetch_material(str(FIXTURES / "sample.unknown"))
        self.assertIn("error", payload)
        self.assertEqual(payload["error"]["type"], "unsupported_extension")
        self.assertEqual(payload["source_location"], str(FIXTURES / "sample.unknown"))
