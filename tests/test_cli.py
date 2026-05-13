from __future__ import annotations

import json
import os
import shutil
import unittest
import uuid
from contextlib import contextmanager
from pathlib import Path
from zipfile import ZipFile

from repo_to_disclosure.cli import main


TEST_TMP_PARENT = Path(__file__).resolve().parents[1] / ".test_tmp"


@contextmanager
def workspace_tmp():
    TEST_TMP_PARENT.mkdir(exist_ok=True)
    path = TEST_TMP_PARENT / uuid.uuid4().hex
    path.mkdir(parents=True, exist_ok=False)
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)


def make_sample_repo(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "src").mkdir()
    (root / "logs").mkdir()
    (root / "README.md").write_text(
        "Adaptive entropy model to reduce bitrate and improve reconstruction quality.\n",
        encoding="utf-8",
    )
    (root / "src" / "entropy_model.py").write_text(
        '''
class EntropyModel:
    """Adaptive entropy model."""

    def encode_entropy(self, values):
        return values
'''.strip(),
        encoding="utf-8",
    )
    (root / "logs" / "ablation.csv").write_text(
        "run,bpp,PSNR,latency\nbaseline,0.42,31.2,18.5\nadaptive,0.35,32.1,14.8\n",
        encoding="utf-8",
    )
    return root


def only_project_dir(output: Path) -> Path:
    projects = [item for item in output.iterdir() if item.is_dir()]
    assert len(projects) == 1, projects
    return projects[0]


class CliTests(unittest.TestCase):
    def test_run_hybrid_docx_outputs(self) -> None:
        with workspace_tmp() as tmp:
            repo = make_sample_repo(tmp / "repo")
            output = tmp / "out"
            code = main(
                [
                    "run",
                    "--repo",
                    str(repo),
                    "--module",
                    "src/entropy_model.py",
                    "--mode",
                    "hybrid",
                    "--version",
                    "standard",
                    "--redaction",
                    "high",
                    "--word",
                    "--output",
                    str(output),
                ]
            )
            self.assertEqual(code, 0)
            project = only_project_dir(output)
            expected = {
                "invention_points.md",
                "invention_disclosure_standard.md",
                "secret_risk_report.md",
                "redaction_log.json",
                "source_trace_map.json",
                "reviewer_questions.md",
                "mermaid_flowchart.md",
                "figure_captions.md",
                "figure_prompts.md",
                "figure_manifest.json",
                "diagram_safety_report.md",
                "prior_art_query_plan.md",
                "scan_report.json",
                "disclosure.docx",
                "project_memory.json",
                "project_memory.md",
                "project_edit_log.md",
            }
            self.assertTrue(expected.issubset({item.name for item in project.iterdir()}))
            self.assertTrue((output / "projects_index.json").exists())
            self.assertTrue((project / "figures" / "fig1_system_architecture.mmd").exists())
            self.assertTrue((project / "figures" / "fig2_algorithm_flow.mmd").exists())
            self.assertTrue((project / "figures" / "fig3_core_module_structure.mmd").exists())
            disclosure = (project / "invention_disclosure_standard.md").read_text(encoding="utf-8")
            self.assertIn("English image-generation prompt", disclosure)
            self.assertIn("中文配图说明", disclosure)
            with ZipFile(project / "disclosure.docx") as archive:
                self.assertIn("word/document.xml", archive.namelist())
            log = json.loads((project / "redaction_log.json").read_text(encoding="utf-8"))
            self.assertFalse(log["raw_secret_values_stored"])
            memory = json.loads((project / "project_memory.json").read_text(encoding="utf-8"))
            self.assertEqual(memory["project_id"], project.name)

    def test_diagrams_command_outputs_only_figure_package(self) -> None:
        with workspace_tmp() as tmp:
            repo = make_sample_repo(tmp / "repo")
            output = tmp / "diagrams"
            code = main(
                [
                    "diagrams",
                    "--repo",
                    str(repo),
                    "--module",
                    "src/entropy_model.py",
                    "--style",
                    "patent",
                    "--format",
                    "mmd,svg,dot",
                    "--output",
                    str(output),
                ]
            )
            self.assertEqual(code, 0)
            self.assertTrue((output / "figures" / "fig1_system_architecture.mmd").exists())
            self.assertTrue((output / "figures" / "fig1_system_architecture.svg").exists())
            self.assertTrue((output / "figures" / "fig3_core_module_structure.dot").exists())
            self.assertTrue((output / "figure_captions.md").exists())
            self.assertTrue((output / "figure_manifest.json").exists())
            self.assertTrue((output / "diagram_safety_report.md").exists())
            self.assertFalse((output / "invention_points.md").exists())

    def test_scan_security_and_query_plan_commands(self) -> None:
        with workspace_tmp() as tmp:
            repo = make_sample_repo(tmp / "repo")
            for command in ("scan", "security-check", "query-plan"):
                output = tmp / command
                code = main(["query-plan" if command == "query-plan" else command, "--repo", str(repo), "--module", "src", "--output", str(output)])
                self.assertEqual(code, 0)
            self.assertTrue((tmp / "scan" / "scan_report.json").exists())
            self.assertTrue((tmp / "security-check" / "secret_risk_report.md").exists())
            self.assertTrue((tmp / "query-plan" / "prior_art_query_plan.md").exists())

    def test_online_mode_stops_without_allow_external(self) -> None:
        with workspace_tmp() as tmp:
            repo = make_sample_repo(tmp / "repo")
            output = tmp / "online"
            code = main(["run", "--repo", str(repo), "--module", "src", "--mode", "online", "--output", str(output)])
            self.assertEqual(code, 0)
            project = only_project_dir(output)
            self.assertTrue((project / "prior_art_query_plan.md").exists())

    def test_online_mode_graceful_missing_key(self) -> None:
        old_value = os.environ.pop("OPENAI_API_KEY", None)
        try:
            with workspace_tmp() as tmp:
                repo = make_sample_repo(tmp / "repo")
                output = tmp / "online_key"
                code = main(
                    [
                        "run",
                        "--repo",
                        str(repo),
                        "--module",
                        "src",
                        "--mode",
                        "online",
                        "--provider",
                        "openai",
                        "--allow-external",
                        "--output",
                        str(output),
                    ]
                )
                self.assertEqual(code, 2)
                project = only_project_dir(output)
                self.assertTrue((project / "invention_disclosure_standard.md").exists())
        finally:
            if old_value is not None:
                os.environ["OPENAI_API_KEY"] = old_value


if __name__ == "__main__":
    unittest.main()
