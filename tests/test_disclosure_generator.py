from __future__ import annotations

import unittest

from repo_to_disclosure.generator.disclosure_generator import generate_disclosure
from repo_to_disclosure.invention.candidate_extractor import extract_candidates
from repo_to_disclosure.models import FileSummary, GitSummary, ScanBundle, SecurityReport


class DisclosureGeneratorTests(unittest.TestCase):
    def test_generates_required_sections_and_fallback_candidate(self) -> None:
        scan = ScanBundle(
            repo_root="/repo",
            module="src",
            files=[FileSummary("src/secret_model.py", "python", 20, "abc", "def model(): pass", "source_code")],
            git=GitSummary(is_git_repo=False),
        )
        candidates = extract_candidates(scan)
        self.assertEqual(len(candidates), 1)
        result = generate_disclosure(scan, candidates, SecurityReport(), version="conservative", redaction_level="high")
        text = result.disclosure_markdown
        for index in range(1, 15):
            self.assertIn(f"## {index}.", text)
        self.assertIn("# 技术交底书", text)
        self.assertIn("## 基本信息（请填写）", text)
        self.assertIn("**发明人（按顺序填写）**：小明、小王、____________________________", text)
        self.assertNotIn("**第一发明人**", text)
        self.assertNotIn("**其他发明人**", text)
        self.assertIn("**联系人**：____________________________", text)
        self.assertIn("**联系方式**：____________________________", text)
        self.assertIn("**联系电话**：____________________________", text)
        self.assertIn("**电子邮箱**：____________________________", text)
        self.assertNotIn("src/secret_model.py", text)
        self.assertIn("CAND-001", result.source_trace_map["candidates"])
        self.assertIn("候选发明点", result.invention_points_markdown)
        self.assertIn("发明人需要补充的问题", result.reviewer_questions_markdown)

    def test_tcp_disclosure_contains_coordinate_formulas(self) -> None:
        scan = ScanBundle(
            repo_root="/repo",
            module="modules/tcp_calibration",
            files=[
                FileSummary(
                    "modules/tcp_calibration/src/tcp_calibration.cpp",
                    "cpp",
                    100,
                    "abc",
                    "SetTCPToFlange CalculateFlangeToTCP probe flange drill robot TCP calibration",
                    "source_code",
                )
            ],
            git=GitSummary(is_git_repo=False),
        )
        candidates = extract_candidates(scan)
        result = generate_disclosure(scan, candidates, SecurityReport(), version="detailed", redaction_level="medium")
        text = result.disclosure_markdown
        self.assertIn("坐标系及计算公式", text)
        self.assertIn(r"{}^{Flange}T_{TCP}", text)
        self.assertIn(r"e_{TCP}", text)
        self.assertIn("S2：将机器人当前 TCP 复位为法兰坐标系", text)

    def test_tcp_signal_takes_priority_over_marker_registration_noise(self) -> None:
        scan = ScanBundle(
            repo_root="/repo",
            module="modules/tcp_calibration",
            files=[
                FileSummary(
                    "modules/tcp_calibration/src/tcp_calibration.cpp",
                    "cpp",
                    100,
                    "abc",
                    "SetTCPToFlange CalculateFlangeToTCP robot flange probe TCP calibration marker landmark metal ball registration",
                    "source_code",
                )
            ],
            git=GitSummary(is_git_repo=False),
        )
        candidates = extract_candidates(scan)
        result = generate_disclosure(scan, candidates, SecurityReport(), version="detailed", redaction_level="medium")
        text = result.disclosure_markdown
        self.assertIn("TCP", text)
        self.assertIn(r"{}^{Flange}T_{TCP}", text)
        self.assertNotIn(r"{}^{Ref}T_{Img}", text)

    def test_fiducial_registration_disclosure_contains_formulas(self) -> None:
        scan = ScanBundle(
            repo_root="/repo",
            module="modules/image_registration/src",
            files=[
                FileSummary(
                    "modules/image_registration/src/fiducial_registration.cpp",
                    "cpp",
                    100,
                    "abc",
                    "reference_marker_points image_marker_points fit_sphere vtkConnectivityFilter SortPointSetBasedOnGeometry reference_to_image landmark image registration",
                    "source_code",
                )
            ],
            git=GitSummary(is_git_repo=False),
        )
        candidates = extract_candidates(scan)
        result = generate_disclosure(scan, candidates, SecurityReport(), version="detailed", redaction_level="medium")
        text = result.disclosure_markdown
        self.assertIn("标记球影像配准方法", text)
        self.assertIn("球面最小二乘拟合", text)
        self.assertIn(r"\tau_k", text)
        self.assertIn(r"{}^{Ref}T_{Img}", text)
        self.assertIn(r"E_{avg}", text)

    def test_pose_planning_disclosure_contains_optimization_formula(self) -> None:
        scan = ScanBundle(
            repo_root="/repo",
            module="modules/navigation/src/pose_planning.cpp",
            files=[
                FileSummary(
                    "modules/navigation/src/pose_planning.cpp",
                    "cpp",
                    100,
                    "abc",
                    "optimal pose precompute trajectory planning collision reachable puncture robot navigation",
                    "source_code",
                )
            ],
            git=GitSummary(is_git_repo=False),
        )
        candidates = extract_candidates(scan)
        result = generate_disclosure(scan, candidates, SecurityReport(), version="detailed", redaction_level="medium")
        text = result.disclosure_markdown
        self.assertIn(r"J(X_i)", text)
        self.assertIn(r"X^*=\arg\min", text)
        self.assertIn("最优位姿", text)


if __name__ == "__main__":
    unittest.main()
