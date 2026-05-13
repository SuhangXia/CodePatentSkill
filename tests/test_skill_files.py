from __future__ import annotations

import unittest
from pathlib import Path


class SkillFilesTests(unittest.TestCase):
    def test_required_skill_files_exist(self) -> None:
        root = Path(__file__).resolve().parents[1]
        skill = root / "skills" / "CodePatentSkill"
        self.assertTrue((skill / "SKILL.md").exists())
        self.assertTrue((skill / "scripts" / "CodePatentSkill.py").exists())
        self.assertTrue((skill / "references" / "cn_disclosure_format.md").exists())
        self.assertTrue((skill / "references" / "patent_formula_style.md").exists())
        self.assertTrue((skill / "references" / "safety_policy.md").exists())
        self.assertTrue((skill / "references" / "usage_examples.md").exists())
        self.assertTrue((skill / "assets" / "README.md").exists())

        text = (skill / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("name: CodePatentSkill", text)
        self.assertIn("本地", text)
        self.assertIn("offline", text.lower())
        for trigger in (
            "技术交底书",
            "专利交底书",
            "invention disclosure",
            "patent disclosure",
            "code-to-disclosure",
            "CodePatentSkill",
            "code-to-patent",
            "patentable technical point extraction",
        ):
            self.assertIn(trigger, text)
        self.assertIn("not legal advice", text.lower())
        self.assertIn("no guarantee of patent grant", text.lower())


if __name__ == "__main__":
    unittest.main()
