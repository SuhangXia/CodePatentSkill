from __future__ import annotations

import unittest

from repo_to_disclosure.models import Candidate, FileSummary, ScanBundle, SecurityReport
from repo_to_disclosure.search.query_plan import render_query_plan


class QueryPlanTests(unittest.TestCase):
    def test_query_plan_has_required_sections_and_sanitizes_sensitive_details(self) -> None:
        candidate = Candidate(
            id="CAND-001",
            title_zh="InternalSecretModel customer Acme PSNR: 31.2",
            title_en="Adaptive entropy model sk-abcdefghijklmnopqrstuvwxyz",
            technical_problem="problem",
            technical_solution="solution",
            technical_effect="effect",
            evidence_paths=["src/entropy_model.py"],
        )
        scan = ScanBundle(
            repo_root="/repo",
            module="src/entropy_model.py",
            files=[FileSummary("src/entropy_model.py", "python", 1, "abc", "dynamic point cloud entropy coding", "source_code")],
        )
        plan = render_query_plan(scan, [candidate], SecurityReport(), redaction_level="high")

        required_headings = [
            "# 查新检索计划",
            "## 允许外发的脱敏检索词",
            "### 中文检索词",
            "### English Search Queries",
            "## 不允许外发的信息",
            "## 检索维度",
            "## 可能的 IPC/CPC 方向",
            "## 人工审批提醒",
        ]
        for heading in required_headings:
            self.assertIn(heading, plan)

        self.assertIn("dynamic point cloud compression", plan)
        self.assertIn("本地启发式无法可靠判断 IPC/CPC", plan)
        self.assertIn("源代码", plan)
        self.assertIn("函数名", plan)
        self.assertIn("完整算法 pipeline", plan)

        forbidden = ["src/entropy_model.py", "sk-abcdefghijklmnopqrstuvwxyz", "Acme", "31.2", "/repo"]
        for item in forbidden:
            self.assertNotIn(item, plan)


if __name__ == "__main__":
    unittest.main()
