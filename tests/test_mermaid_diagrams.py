from __future__ import annotations

import unittest

from repo_to_disclosure.diagram.diagram_planner import plan_figures
from repo_to_disclosure.diagram.mermaid_renderer import render_mermaid
from repo_to_disclosure.models import Candidate, FileSummary, ScanBundle


class MermaidDiagramTests(unittest.TestCase):
    def test_mermaid_files_are_fenced_and_clean(self) -> None:
        scan = ScanBundle(
            repo_root="/repo",
            module="src/entropy_model.py",
            files=[FileSummary("README.md", "markdown", 1, "abc", "point cloud entropy coding rendering", "documentation")],
        )
        candidate = Candidate("CAND-001", "动态点云压缩", "Dynamic point cloud compression", "problem", "solution", "effect")
        spec = plan_figures(scan, [candidate], redaction_level="high")[1]
        text = render_mermaid(spec, fenced=True)
        self.assertTrue(text.startswith("```mermaid"))
        self.assertIn("flowchart TD", text)
        self.assertIn("输入点云或渲染特征", text)
        self.assertNotIn("src/entropy_model.py", text)


if __name__ == "__main__":
    unittest.main()
