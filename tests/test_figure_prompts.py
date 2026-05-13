from __future__ import annotations

import unittest

from repo_to_disclosure.diagram.diagram_planner import plan_figures
from repo_to_disclosure.diagram.figure_prompt_generator import chinese_placement_note, english_drawing_prompt
from repo_to_disclosure.models import Candidate, FileSummary, ScanBundle


class FigurePromptTests(unittest.TestCase):
    def test_metal_ball_algorithm_prompt_is_research_visualization(self) -> None:
        scan = ScanBundle(
            repo_root="/repo",
            module="modules/registration/marker_registration.cpp",
            files=[
                FileSummary(
                    "modules/registration/marker_registration.cpp",
                    "cpp",
                    1,
                    "abc",
                    "metal ball fiducial registration landmark sphere fitting CT CBCT",
                    "source_code",
                )
            ],
        )
        candidate = Candidate("CAND-001", "标记球影像配准方法", "Fiducial sphere registration", "problem", "solution", "effect")
        specs = plan_figures(scan, [candidate], style="patent", redaction_level="high")
        algorithm_spec = [spec for spec in specs if spec.figure_type == "algorithm_flow"][0]

        zh = chinese_placement_note(algorithm_spec)
        prompt = english_drawing_prompt(algorithm_spec)

        self.assertIn("科研论文风格的算法可视化", zh)
        self.assertIn("球面拟合", zh)
        self.assertIn("残差", zh)
        self.assertIn("scientific algorithm visualization", prompt)
        self.assertIn("not just a block diagram", prompt)
        self.assertIn("CT/CBCT volume slice", prompt)
        self.assertIn("sphere fitting", prompt)
        self.assertIn("coordinate frames", prompt)
        self.assertIn("residual arrows", prompt)
        self.assertIn("Do not include source code", prompt)
        self.assertIn("Do not add patent part-number labels", prompt)

    def test_point_cloud_algorithm_prompt_mentions_registration_visual_elements(self) -> None:
        scan = ScanBundle(
            repo_root="/repo",
            module="src/entropy_model.py",
            files=[
                FileSummary(
                    "README.md",
                    "markdown",
                    1,
                    "abc",
                    "dynamic point cloud registration compression multi-scale temporal context entropy coding",
                    "documentation",
                )
            ],
        )
        candidate = Candidate("CAND-001", "点云配准与压缩方法", "Point cloud registration", "problem", "solution", "effect")
        specs = plan_figures(scan, [candidate], style="paper", redaction_level="high")
        algorithm_spec = [spec for spec in specs if spec.figure_type == "algorithm_flow"][0]
        prompt = english_drawing_prompt(algorithm_spec)

        self.assertIn("research-style registration visualization", prompt)
        self.assertIn("source and target point sets", prompt)
        self.assertIn("before-and-after alignment panels", prompt)
        self.assertIn("residual vectors", prompt)


if __name__ == "__main__":
    unittest.main()
