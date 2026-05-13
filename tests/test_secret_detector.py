from __future__ import annotations

import unittest

from repo_to_disclosure.models import FileSummary
from repo_to_disclosure.security.secret_detector import build_security_report, detect_secrets, detect_text


class SecretDetectorTests(unittest.TestCase):
    def test_detects_secret_categories_and_sanitizes_excerpts(self) -> None:
        text = "\n".join(
            [
                "token = 'sk-abcdefghijklmnopqrstuvwxyz'",
                "contact engineer@example.com",
                "path C:\\Users\\alice\\secret\\model.py",
                "dataset /datasets/private/train",
                "customer AcmeCorp requires NDA",
                "submitted under review anonymous rebuttal",
                "def MyInternalSecretModel(): pass",
                "PSNR: 31.2",
                "```python",
                *[f"print({i})" for i in range(13)],
                "```",
            ]
        )
        findings = detect_text(text, "README.md")
        categories = {finding.category for finding in findings}
        self.assertIn("api_key", categories)
        self.assertIn("email", categories)
        self.assertIn("absolute_path", categories)
        self.assertIn("dataset_path", categories)
        self.assertIn("customer_name", categories)
        self.assertIn("unpublished_paper", categories)
        self.assertIn("sensitive_identifier", categories)
        self.assertIn("benchmark_metric", categories)
        self.assertIn("source_code_block", categories)
        excerpts = " ".join(finding.excerpt for finding in findings)
        self.assertNotIn("sk-abcdefghijklmnopqrstuvwxyz", excerpts)

    def test_build_security_report_recommends_conservative_for_high(self) -> None:
        file_summary = FileSummary("config.txt", "text", 10, "abc", "hf_abcdefghijklmnop", "configuration")
        report = build_security_report(detect_secrets([file_summary]))
        self.assertEqual(report.recommended_disclosure_version, "conservative")
        self.assertEqual(report.counts_by_category["api_key"], 1)


if __name__ == "__main__":
    unittest.main()
