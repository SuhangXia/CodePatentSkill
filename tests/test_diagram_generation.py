from __future__ import annotations

import json
import shutil
import unittest
import uuid
from pathlib import Path

from repo_to_disclosure.diagram.figure_manifest import write_figure_outputs
from repo_to_disclosure.generator.mermaid_generator import generate_mermaid_flowchart
from repo_to_disclosure.models import Candidate, FileSummary, FunctionSummary, GitSummary, PythonAstSummary, ScanBundle


def sample_point_cloud_scan() -> ScanBundle:
    return ScanBundle(
        repo_root="/repo",
        module="src/entropy_model.py",
        files=[
            FileSummary(
                "README.md",
                "markdown",
                10,
                "abc",
                "multi-scale temporal context entropy coding variable bitrate rendering-oriented features",
                "documentation",
            ),
            FileSummary("src/entropy_model.py", "python", 20, "def", "class MultiScaleTemporalEntropyModel", "source_code"),
        ],
        ast_summaries=[
            PythonAstSummary(
                path="src/entropy_model.py",
                functions=[
                    FunctionSummary("encode_features", 1, "", True),
                    FunctionSummary("lambda_conditioned_rate_control", 2, "", True),
                ],
                algorithm_units=["MultiScaleTemporalEntropyModel", "encode_features", "lambda_conditioned_rate_control"],
            )
        ],
        git=GitSummary(is_git_repo=False),
    )


def sample_point_cloud_candidate() -> Candidate:
    return Candidate(
        id="CAND-001",
        title_zh="动态点云压缩方法",
        title_en="Dynamic point cloud compression",
        technical_problem="降低码率并提升渲染质量",
        technical_solution="多尺度时序上下文与熵编码",
        technical_effect="降低码率并提升重建质量",
        evidence_paths=["src/entropy_model.py"],
    )


class DiagramGenerationTests(unittest.TestCase):
    def test_mermaid_flowchart_is_technology_specific(self) -> None:
        text = generate_mermaid_flowchart(sample_point_cloud_scan(), [sample_point_cloud_candidate()])
        self.assertIn("```mermaid", text)
        self.assertIn("输入点云或渲染特征", text)
        self.assertIn("多尺度特征构建", text)
        self.assertIn("跨帧时序上下文读取", text)
        self.assertIn("λ 条件码率控制", text)
        self.assertIn("熵编码或熵解码", text)
        self.assertNotIn("src/entropy_model.py", text)

    def test_figure_files_manifest_and_captions_are_generated(self) -> None:
        tmp = Path(__file__).resolve().parents[1] / ".test_tmp" / uuid.uuid4().hex
        tmp.mkdir(parents=True)
        try:
            written = write_figure_outputs(tmp, sample_point_cloud_scan(), [sample_point_cloud_candidate()])
            self.assertIn("figures/fig1_system_architecture.mmd", written)
            self.assertIn("figures/fig2_algorithm_flow.mmd", written)
            self.assertIn("figures/fig3_core_module_structure.mmd", written)
            self.assertIn("figure_captions.md", written)
            self.assertIn("figure_manifest.json", written)
            self.assertIn("diagram_safety_report.md", written)
            flow = (tmp / "figures" / "fig2_algorithm_flow.mmd").read_text(encoding="utf-8")
            self.assertIn("```mermaid", flow)
            self.assertIn("flowchart TD", flow)
            self.assertIn("输入点云或渲染特征", flow)
            captions = (tmp / "figure_captions.md").read_text(encoding="utf-8")
            self.assertIn("图1为本发明实施例提供的系统整体架构示意图。", captions)
            manifest = json.loads((tmp / "figure_manifest.json").read_text(encoding="utf-8"))
            self.assertGreaterEqual(len(manifest["figures"]), 3)
            combined = flow + captions + json.dumps(manifest, ensure_ascii=False)
            self.assertNotIn("src/entropy_model.py", combined)
            self.assertNotIn("sk-abcdefghijklmnopqrstuvwxyz", combined)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()

