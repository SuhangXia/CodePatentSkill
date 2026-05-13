from __future__ import annotations

import shutil
import unittest
import uuid
import zipfile
from pathlib import Path

from repo_to_disclosure.corpus.style_corpus import discover_code_algorithms, discover_patent_samples, run_style_alignment


TEST_TMP_PARENT = Path(__file__).resolve().parents[1] / ".test_tmp"


def _write_docx(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        "<w:body><w:p><w:r><w:t>"
        + text
        + "</w:t></w:r></w:p></w:body></w:document>"
    )
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("word/document.xml", xml)


class StyleCorpusTests(unittest.TestCase):
    def test_aligns_patent_sample_to_code_module(self) -> None:
        root = TEST_TMP_PARENT / uuid.uuid4().hex
        try:
            repo = root / "repo"
            code = repo / "modules" / "registration" / "src" / "marker_registration.cpp"
            code.parent.mkdir(parents=True, exist_ok=True)
            code.write_text(
                """
class MarkerRegistrationModule {
  void ExtractSphericalMarkers();
  void FitSphereAndRigidRegistration();
};
void MarkerRegistrationModule::ExtractSphericalMarkers() {
  vtkLandmarkTransform* transform = nullptr;
}
""",
                encoding="utf-8",
            )
            patent_dir = root / "patents"
            _write_docx(
                patent_dir / "一种医学影像标记球空间配准方法.docx",
                "发明名称：一种基于医学影像标记球的空间配准方法。通过标记球、候选区域、球心拟合、landmark 和刚体配准完成影像注册。",
            )

            samples = discover_patent_samples([patent_dir])
            algorithms = discover_code_algorithms(repo)
            self.assertEqual(len(samples), 1)
            self.assertTrue(algorithms)
            payload = run_style_alignment(repo, [patent_dir], root / "out")
            self.assertEqual(payload["sample_count"], 1)
            report = (root / "out" / "patent_code_alignment.md").read_text(encoding="utf-8")
            self.assertIn("标记球", report)
            self.assertIn("marker_registration.cpp", report)
        finally:
            shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
