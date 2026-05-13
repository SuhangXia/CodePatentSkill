from __future__ import annotations

import unittest

from repo_to_disclosure.diagram.diagram_planner import detect_diagram_domain, plan_figures
from repo_to_disclosure.models import Candidate, FileSummary, ScanBundle


class DiagramPlannerTests(unittest.TestCase):
    def test_plans_patent_style_point_cloud_figures(self) -> None:
        scan = ScanBundle(
            repo_root="/repo",
            module="src/entropy_model.py",
            files=[
                FileSummary(
                    "README.md",
                    "markdown",
                    1,
                    "abc",
                    "dynamic point cloud compression multi-scale temporal context entropy coding variable bitrate rendering",
                    "documentation",
                )
            ],
        )
        candidate = Candidate("CAND-001", "动态点云压缩", "Dynamic point cloud compression", "problem", "solution", "effect")
        self.assertEqual(detect_diagram_domain(scan, [candidate]), "point_cloud")
        specs = plan_figures(scan, [candidate], style="patent", redaction_level="high")
        self.assertGreaterEqual(len(specs), 3)
        self.assertEqual(specs[0].figure_type, "system_architecture")
        labels = [node.label for node in specs[0].nodes]
        self.assertIn("点云/渲染特征输入模块", labels)
        self.assertTrue(all(not label[:3].isdigit() for label in labels))
        self.assertTrue(all(spec.style == "patent" for spec in specs))
        self.assertNotIn("src/entropy_model.py", " ".join(sum((spec.source_files for spec in specs), [])))

    def test_plans_registration_figures_before_generic_rendering_signal(self) -> None:
        scan = ScanBundle(
            repo_root="/repo",
            module="modules/registration/marker_registration.cpp",
            files=[
                FileSummary(
                    "modules/registration/marker_registration.cpp",
                    "cpp",
                    1,
                    "abc",
                    "metal ball fiducial registration landmark rendering sphere",
                    "source_code",
                )
            ],
        )
        candidate = Candidate("CAND-001", "标记球影像配准", "Fiducial sphere registration", "problem", "solution", "effect")
        self.assertEqual(detect_diagram_domain(scan, [candidate]), "registration")
        specs = plan_figures(scan, [candidate], style="patent", redaction_level="high")
        labels = [node.label for node in specs[1].nodes]
        self.assertIn("输入CT/CBCT影像与标准标记球点集", labels)
        self.assertIn("landmark刚体配准求解变换矩阵", labels)


if __name__ == "__main__":
    unittest.main()
