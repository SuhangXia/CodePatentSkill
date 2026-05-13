from __future__ import annotations

import unittest

from repo_to_disclosure.generator.mermaid_generator import generate_mermaid_flowchart
from repo_to_disclosure.models import Candidate, ScanBundle


class MermaidGeneratorTests(unittest.TestCase):
    def test_mermaid_flowchart_shape(self) -> None:
        candidate = Candidate(
            id="CAND-001",
            title_zh="一种测试方法",
            title_en="Test method",
            technical_problem="problem",
            technical_solution="solution",
            technical_effect="effect",
        )
        text = generate_mermaid_flowchart(ScanBundle(repo_root="/repo", module="src"), [candidate])
        self.assertIn("```mermaid", text)
        self.assertIn("flowchart TD", text)
        self.assertIn("系统整体架构示意图", text)
        self.assertIn("核心模块结构示意图", text)


if __name__ == "__main__":
    unittest.main()
