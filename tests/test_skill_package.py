import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SkillPackageTests(unittest.TestCase):
    def test_required_paths_exist(self):
        required = [
            ROOT / "README.md",
            ROOT / "SKILL.md",
            ROOT / "agents" / "openai.yaml",
            ROOT / "references" / "claim-extraction-web.md",
            ROOT / "references" / "source-appraisal.md",
            ROOT / "references" / "report-appraisal.md",
            ROOT / "references" / "verification-methodology.md",
            ROOT / "scripts" / "fetch_material.py",
            ROOT / "scripts" / "normalize_material.py",
            ROOT / "scripts" / "extract_citations.py",
        ]
        missing = [str(p.relative_to(ROOT)) for p in required if not p.exists()]
        self.assertEqual([], missing)

    def test_metadata_contract(self):
        skill_text = (ROOT / "SKILL.md").read_text()
        self.assertRegex(skill_text, r"(?s)^---\s*name:\s*factcheck_web\s+description:\s*")
        self.assertIn("web URLs", skill_text)
        self.assertIn("local documents", skill_text)
        self.assertIn("source-backed verdicts", skill_text)
        self.assertIn("scaffold", skill_text.lower())
        lowered_skill = skill_text.lower()
        self.assertIn("article", lowered_skill)
        self.assertIn("report", lowered_skill)

        readme_text = (ROOT / "README.md").read_text().lower()
        self.assertIn("install", readme_text)
        self.assertIn("supported inputs", readme_text)
        self.assertIn("testing", readme_text)
        self.assertIn("current status", readme_text)
        self.assertIn("pending", readme_text)

        openai_text = (ROOT / "agents" / "openai.yaml").read_text()
        self.assertIn("interface:", openai_text)
        self.assertIn("$factcheck_web", openai_text)
        self.assertIn("scaffold", openai_text.lower())

    def test_package_progress_is_explicit(self):
        normalize_text = (ROOT / "scripts" / "normalize_material.py").read_text()
        self.assertIn("Material normalization helpers", normalize_text)

        citations_text = (ROOT / "scripts" / "extract_citations.py").read_text()
        self.assertIn("Citation extraction helpers", citations_text)

    def test_reference_docs_cover_core_methodology(self):
        claim_text = (ROOT / "references" / "claim-extraction-web.md").read_text().lower()
        self.assertIn("factual claims", claim_text)
        self.assertIn("numerical claims", claim_text)
        self.assertIn("causal claims", claim_text)

        source_text = (ROOT / "references" / "source-appraisal.md").read_text().lower()
        self.assertIn("author", source_text)
        self.assertIn("publisher", source_text)
        self.assertIn("primary source", source_text)

        report_text = (ROOT / "references" / "report-appraisal.md").read_text().lower()
        self.assertIn("methodology", report_text)
        self.assertIn("sponsor", report_text)
        self.assertIn("limitations", report_text)

        verification_text = (ROOT / "references" / "verification-methodology.md").read_text().lower()
        self.assertIn("adversarial search", verification_text)
        self.assertIn("primary sources", verification_text)
        self.assertIn("verdict", verification_text)
