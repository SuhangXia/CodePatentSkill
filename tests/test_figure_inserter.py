from __future__ import annotations

import unittest

from repo_to_disclosure.diagram.diagram_planner import plan_figures
from repo_to_disclosure.diagram.figure_inserter import insert_figure_references
from repo_to_disclosure.models import Candidate, FileSummary, ScanBundle


class FigureInserterTests(unittest.TestCase):
    def test_inserts_captions_prompts_references_and_inline_mermaid(self) -> None:
        markdown = "\n".join(
            [
                "# 技术交底书",
                "",
                "## 6. 技术方案",
                "方案文本。",
                "",
                "## 8. 附图说明",
                "原附图说明。",
                "",
                "## 9. 具体实施方式",
                "实施文本。",
                "",
                "## 14. 保密与脱敏说明",
                "保密文本。",
            ]
        )
        scan = ScanBundle(
            repo_root="/repo",
            module="src/entropy_model.py",
            files=[FileSummary("README.md", "markdown", 1, "abc", "point cloud entropy coding rendering", "documentation")],
        )
        candidate = Candidate("CAND-001", "动态点云压缩", "Dynamic point cloud compression", "problem", "solution", "effect")
        specs = plan_figures(scan, [candidate], redaction_level="high")
        inserted = insert_figure_references(markdown, specs, redaction_level="high")

        self.assertIn("本方案的系统整体架构可参见图1。", inserted)
        self.assertIn("算法处理流程可参见图2，核心模块结构可参见图3。", inserted)
        self.assertIn("图1为本发明实施例提供的系统整体架构示意图。", inserted)
        self.assertIn("### 附图与绘图提示词", inserted)
        self.assertIn("中文配图说明", inserted)
        self.assertIn("English image-generation prompt", inserted)
        self.assertIn("Do not include source code", inserted)
        self.assertIn("```mermaid", inserted)
        self.assertIn("flowchart", inserted)
        self.assertIn("附图已按 high 脱敏等级生成", inserted)


if __name__ == "__main__":
    unittest.main()
