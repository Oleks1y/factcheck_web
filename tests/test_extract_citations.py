from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import extract_citations


class ExtractCitationsTests(unittest.TestCase):
    def test_inline_urls_are_extracted_without_trailing_punctuation(self):
        text = (
            "Primary source: https://example.com/report. "
            "Background: https://news.example.org/story?ref=abc,"
        )

        citations = extract_citations.extract_citations(text)

        self.assertEqual(
            citations,
            [
                {"kind": "url", "value": "https://example.com/report"},
                {"kind": "url", "value": "https://news.example.org/story?ref=abc"},
            ],
        )

    def test_numbered_references_are_extracted(self):
        text = (
            "References\n"
            "1. World Health Organization. Air pollution update.\n"
            "2) OECD. Climate Outlook 2025.\n"
        )

        citations = extract_citations.extract_citations(text)

        self.assertEqual(
            citations,
            [
                {"kind": "numbered_reference", "value": "World Health Organization. Air pollution update."},
                {"kind": "numbered_reference", "value": "OECD. Climate Outlook 2025."},
            ],
        )

    def test_doi_like_patterns_are_extracted(self):
        text = "See doi:10.1038/s41586-020-2649-2 and also 10.1126/science.aba2424 for details."

        citations = extract_citations.extract_citations(text)

        self.assertEqual(
            citations,
            [
                {"kind": "doi", "value": "10.1038/s41586-020-2649-2"},
                {"kind": "doi", "value": "10.1126/science.aba2424"},
            ],
        )

    def test_duplicate_citations_are_deduplicated_by_kind_and_value(self):
        text = (
            "Repeated link https://example.com/report and again https://example.com/report.\n"
            "Repeated DOI 10.1038/s41586-020-2649-2 and 10.1038/s41586-020-2649-2.\n"
            "References\n"
            "1. OECD. Climate Outlook 2025.\n"
            "1. OECD. Climate Outlook 2025.\n"
        )

        citations = extract_citations.extract_citations(text)

        self.assertEqual(
            citations,
            [
                {"kind": "url", "value": "https://example.com/report"},
                {"kind": "doi", "value": "10.1038/s41586-020-2649-2"},
                {"kind": "numbered_reference", "value": "OECD. Climate Outlook 2025."},
            ],
        )

    def test_numbered_lists_outside_reference_sections_are_not_treated_as_citations(self):
        text = (
            "How to prepare the sample:\n"
            "1. Wash hands thoroughly.\n"
            "2. Label the container.\n"
        )

        citations = extract_citations.extract_citations(text)

        self.assertEqual(citations, [])


if __name__ == "__main__":
    unittest.main()
