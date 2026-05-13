from __future__ import annotations

import unittest

from repo_to_disclosure.security.redactor import redact_text, redact_with_counts


class RedactorTests(unittest.TestCase):
    def test_redaction_levels(self) -> None:
        text = "sk-abcdefghijklmnopqrstuvwxyz C:\\Users\\alice\\repo customer Acme PSNR: 31.2 MyInternalSecretModel"
        low = redact_text(text, "low")
        self.assertIn("[REDACTED_API_KEY]", low)
        self.assertIn("C:\\Users\\alice\\repo", low)

        medium = redact_text(text, "medium")
        self.assertIn("[REDACTED_PATH]", medium)
        self.assertIn("[REDACTED_CUSTOMER]", medium)
        self.assertIn("PSNR: 31.2", medium)

        high, counts = redact_with_counts(text, "high")
        self.assertIn("PSNR: [REDACTED_METRIC]", high)
        self.assertIn("[REDACTED_IDENTIFIER]", high)
        self.assertGreaterEqual(counts["benchmark_metric"], 1)


if __name__ == "__main__":
    unittest.main()
