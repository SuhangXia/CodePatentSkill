from __future__ import annotations

import unittest

from repo_to_disclosure.diagram.diagram_planner import plan_figures
from repo_to_disclosure.diagram.diagram_safety import inspect_diagram_texts, render_diagram_safety_report
from repo_to_disclosure.models import Candidate, FileSummary, ScanBundle


class DiagramSafetyTests(unittest.TestCase):
    def test_detects_sensitive_diagram_text(self) -> None:
        scan = ScanBundle(
            repo_root="/repo",
            module="src/entropy_model.py",
            files=[FileSummary("README.md", "markdown", 1, "abc", "point cloud entropy coding rendering", "documentation")],
        )
        candidate = Candidate("CAND-001", "动态点云压缩", "Dynamic point cloud compression", "problem", "solution", "effect")
        specs = plan_figures(scan, [candidate], redaction_level="high")
        report = inspect_diagram_texts(
            {
                "figures/fig1_system_architecture.mmd": "flowchart LR\nA[sk-abcdefghijklmnopqrstuvwxyz] --> B[C:\\Users\\demo\\secret]\n"
            },
            specs,
            redaction_level="high",
        )
        self.assertEqual(report.conclusion, "REVIEW_NEEDED")
        categories = {finding.category for finding in report.findings}
        self.assertIn("api_key", categories)
        self.assertIn("absolute_path", categories)
        rendered = render_diagram_safety_report(report)
        self.assertIn("# 附图安全检查报告", rendered)
        self.assertIn("REVIEW_NEEDED", rendered)
        self.assertNotIn("sk-abcdefghijklmnopqrstuvwxyz", rendered)


if __name__ == "__main__":
    unittest.main()

