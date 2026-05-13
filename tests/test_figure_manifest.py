from __future__ import annotations

import json
import shutil
import unittest
import uuid
from pathlib import Path

from repo_to_disclosure.diagram.figure_manifest import generate_figure_outputs
from repo_to_disclosure.models import Candidate, FileSummary, ScanBundle


class FigureManifestTests(unittest.TestCase):
    def test_manifest_schema_and_optional_formats(self) -> None:
        tmp = Path(__file__).resolve().parents[1] / ".test_tmp" / uuid.uuid4().hex
        tmp.mkdir(parents=True)
        try:
            scan = ScanBundle(
                repo_root="/repo",
                module="src/entropy_model.py",
                files=[FileSummary("README.md", "markdown", 1, "abc", "point cloud entropy coding rendering", "documentation")],
            )
            candidate = Candidate("CAND-001", "动态点云压缩", "Dynamic point cloud compression", "problem", "solution", "effect")
            result = generate_figure_outputs(tmp, scan, [candidate], formats=["mmd,svg,dot"], redaction_level="high")
            manifest = result.manifest
            self.assertTrue((tmp / "figure_manifest.json").exists())
            self.assertTrue((tmp / "figure_prompts.md").exists())
            self.assertTrue((tmp / "figures" / "figure_manifest.json").exists())
            self.assertTrue((tmp / "figures" / "fig1_system_architecture.svg").exists())
            self.assertTrue((tmp / "figures" / "fig1_system_architecture.dot").exists())
            first = manifest["figures"][0]
            for key in (
                "id",
                "title_zh",
                "type",
                "style",
                "source_files",
                "source_evidence",
                "sensitivity",
                "redaction_level",
                "insert_after_section",
                "files",
                "notes_zh",
            ):
                self.assertIn(key, first)
            payload = json.dumps(manifest, ensure_ascii=False)
            self.assertNotIn("src/entropy_model.py", payload)
            self.assertNotIn("sk-abcdefghijklmnopqrstuvwxyz", payload)
            prompts = (tmp / "figure_prompts.md").read_text(encoding="utf-8")
            self.assertIn("English image-generation prompt", prompts)
            self.assertIn("Do not include source code", prompts)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
