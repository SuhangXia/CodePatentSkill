from __future__ import annotations

import unittest
import shutil
import uuid
from pathlib import Path
from zipfile import ZipFile

from repo_to_disclosure.generator.docx_exporter import export_docx


TEST_TMP_PARENT = Path(__file__).resolve().parents[1] / ".test_tmp"


class DocxExporterTests(unittest.TestCase):
    def test_docx_export_removes_markdown_syntax_and_mermaid_source(self) -> None:
        markdown = """# 技术交底书

## 1. 技术名称
**发明名称**：一种测试方法

- 第一项内容

设方向向量为 \\hat{d}，并满足：

$$
r(s)=o+s\\hat{d}, \\quad s\\in[0,1]
$$

```mermaid
flowchart TD
    A[输入] --> B[输出]
```
"""
        tmp = TEST_TMP_PARENT / uuid.uuid4().hex
        try:
            target = export_docx(markdown, tmp / "disclosure.docx")
            with ZipFile(target) as archive:
                xml = archive.read("word/document.xml").decode("utf-8")
                self.assertIn("word/styles.xml", archive.namelist())
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

        self.assertIn('w:pStyle w:val="Title"', xml)
        self.assertIn('w:pStyle w:val="Heading1"', xml)
        self.assertIn('w:pStyle w:val="Formula"', xml)
        self.assertIn("d̂", xml)
        self.assertNotIn("```", xml)
        self.assertNotIn("**", xml)
        self.assertNotIn("flowchart TD", xml)
        self.assertNotIn("鈥", xml)
        self.assertNotIn("\\hat", xml)


if __name__ == "__main__":
    unittest.main()
