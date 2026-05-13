from __future__ import annotations

import shutil
import unittest
import uuid
from contextlib import contextmanager
from pathlib import Path

from repo_to_disclosure.scanner.ast_scan import scan_python_files
from repo_to_disclosure.scanner.diff_scan import scan_git
from repo_to_disclosure.scanner.experiment_log_scan import scan_experiment_logs
from repo_to_disclosure.scanner.repo_scan import scan_repository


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


class RepoScanTests(unittest.TestCase):
    def test_repo_scan_ignores_and_ast_experiment_detection(self) -> None:
        with workspace_tmp() as root:
            (root / "src").mkdir()
            (root / ".git").mkdir()
            (root / "outputs").mkdir()
            (root / "logs").mkdir()
            (root / "README.md").write_text("Improves compression quality.\n", encoding="utf-8")
            (root / "src" / "entropy_model.py").write_text(
                "import math\nclass EntropyModel:\n    def decode_entropy(self):\n        return math.e\n",
                encoding="utf-8",
            )
            (root / ".git" / "hidden.py").write_text("print('skip')\n", encoding="utf-8")
            (root / "outputs" / "old.md").write_text("skip\n", encoding="utf-8")
            (root / "image.bin").write_bytes(b"\x00\x01\x02")
            (root / "large.md").write_text("x" * 600_000, encoding="utf-8")
            (root / "logs" / "ablation.csv").write_text("run,bpp,PSNR\nbase,0.4,31.0\nnew,0.3,32.0\n", encoding="utf-8")

            files = scan_repository(root)
            paths = {item.path for item in files}
            self.assertIn("README.md", paths)
            self.assertIn("src/entropy_model.py", paths)
            self.assertIn("logs/ablation.csv", paths)
            self.assertNotIn(".git/hidden.py", paths)
            self.assertNotIn("outputs/old.md", paths)
            self.assertNotIn("large.md", paths)

            ast = scan_python_files(files, root)
            self.assertEqual(ast[0].algorithm_units, ["EntropyModel", "decode_entropy"])
            experiments = scan_experiment_logs(files, root)
            self.assertEqual({metric.name for metric in experiments[0].metrics}, {"PSNR", "bpp"})

    def test_module_file_scan_includes_sibling_experiment_logs(self) -> None:
        with workspace_tmp() as root:
            (root / "src").mkdir()
            (root / "logs").mkdir()
            (root / "README.md").write_text("Dynamic point cloud compression design.\n", encoding="utf-8")
            (root / "src" / "entropy_model.py").write_text(
                "class MultiScaleTemporalEntropyModel:\n    pass\n",
                encoding="utf-8",
            )
            (root / "logs" / "ablation.csv").write_text(
                "method,bpp,psnr,lpips,fps\nbaseline,0.35,29.5,0.038,8.0\nours,0.25,32.0,0.026,11.3\n",
                encoding="utf-8",
            )

            files = scan_repository(root, root / "src" / "entropy_model.py")
            paths = {item.path for item in files}
            self.assertIn("README.md", paths)
            self.assertIn("src/entropy_model.py", paths)
            self.assertIn("logs/ablation.csv", paths)
            experiments = scan_experiment_logs(files, root)
            metric_names = {metric.name.lower() for experiment in experiments for metric in experiment.metrics}
            self.assertTrue({"bpp", "psnr", "lpips", "fps"}.issubset(metric_names))

    def test_git_scan_non_repo(self) -> None:
        with workspace_tmp() as tmp:
            summary = scan_git(tmp)
            self.assertFalse(summary.is_git_repo)
            self.assertEqual(summary.changed_files, [])


if __name__ == "__main__":
    unittest.main()
