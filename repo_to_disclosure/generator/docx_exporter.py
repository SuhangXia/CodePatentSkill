"""Markdown-to-DOCX exporter using only the Python standard library.

The disclosure markdown is the editable source of truth, but the Word file should
read like a Word document, not like raw Markdown.  This exporter intentionally
removes Markdown markers, skips Mermaid source blocks, renders formulas as
centered plain-text equations, and uses Word paragraph/run styles for headings,
lists, prompts, and emphasis.
"""

from __future__ import annotations

import re
from pathlib import Path
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile

from repo_to_disclosure.io_utils import ensure_dir
from repo_to_disclosure.text_repair import repair_mojibake


CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
  <Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>
  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
</Types>
"""

RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>
"""

DOCUMENT_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>
</Relationships>
"""

CORE_PROPS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
  xmlns:dc="http://purl.org/dc/elements/1.1/"
  xmlns:dcterms="http://purl.org/dc/terms/"
  xmlns:dcmitype="http://purl.org/dc/dcmitype/"
  xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dc:title>技术交底书</dc:title>
  <dc:creator>CodePatentSkill</dc:creator>
</cp:coreProperties>
"""

APP_PROPS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"
  xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">
  <Application>CodePatentSkill</Application>
</Properties>
"""

SETTINGS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:defaultTabStop w:val="420"/>
  <w:compat>
    <w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/>
  </w:compat>
</w:settings>
"""

STYLES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:docDefaults>
    <w:rPrDefault>
      <w:rPr>
        <w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:eastAsia="SimSun"/>
        <w:sz w:val="22"/>
        <w:szCs w:val="22"/>
      </w:rPr>
    </w:rPrDefault>
    <w:pPrDefault>
      <w:pPr>
        <w:spacing w:after="120" w:line="360" w:lineRule="auto"/>
      </w:pPr>
    </w:pPrDefault>
  </w:docDefaults>
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal">
    <w:name w:val="Normal"/>
    <w:qFormat/>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Title">
    <w:name w:val="Title"/>
    <w:basedOn w:val="Normal"/>
    <w:qFormat/>
    <w:pPr><w:jc w:val="center"/><w:spacing w:before="240" w:after="240"/></w:pPr>
    <w:rPr><w:b/><w:sz w:val="36"/><w:szCs w:val="36"/><w:rFonts w:eastAsia="SimHei"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading1">
    <w:name w:val="heading 1"/>
    <w:basedOn w:val="Normal"/>
    <w:next w:val="Normal"/>
    <w:qFormat/>
    <w:pPr><w:outlineLvl w:val="0"/><w:spacing w:before="240" w:after="160"/></w:pPr>
    <w:rPr><w:b/><w:sz w:val="30"/><w:szCs w:val="30"/><w:rFonts w:eastAsia="SimHei"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading2">
    <w:name w:val="heading 2"/>
    <w:basedOn w:val="Normal"/>
    <w:next w:val="Normal"/>
    <w:qFormat/>
    <w:pPr><w:outlineLvl w:val="1"/><w:spacing w:before="200" w:after="120"/></w:pPr>
    <w:rPr><w:b/><w:sz w:val="26"/><w:szCs w:val="26"/><w:rFonts w:eastAsia="SimHei"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading3">
    <w:name w:val="heading 3"/>
    <w:basedOn w:val="Normal"/>
    <w:next w:val="Normal"/>
    <w:qFormat/>
    <w:pPr><w:outlineLvl w:val="2"/><w:spacing w:before="160" w:after="80"/></w:pPr>
    <w:rPr><w:b/><w:sz w:val="24"/><w:szCs w:val="24"/><w:rFonts w:eastAsia="SimHei"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Formula">
    <w:name w:val="Formula"/>
    <w:basedOn w:val="Normal"/>
    <w:pPr><w:jc w:val="center"/><w:spacing w:before="80" w:after="80"/></w:pPr>
    <w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math" w:eastAsia="SimSun"/><w:sz w:val="22"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="CodeBlock">
    <w:name w:val="Code Block"/>
    <w:basedOn w:val="Normal"/>
    <w:pPr><w:spacing w:before="80" w:after="80"/><w:shd w:fill="F2F2F2"/></w:pPr>
    <w:rPr><w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:eastAsia="SimSun"/><w:sz w:val="20"/></w:rPr>
  </w:style>
</w:styles>
"""


def _text_xml(text: str) -> str:
    return f'<w:t xml:space="preserve">{escape(text)}</w:t>'


def _run(text: str, *, bold: bool = False, italic: bool = False, code: bool = False) -> str:
    if not text:
        return ""
    props: list[str] = []
    if bold:
        props.append("<w:b/>")
    if italic:
        props.append("<w:i/>")
    if code:
        props.append('<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:eastAsia="SimSun"/>')
        props.append("<w:sz w:val=\"20\"/>")
    prop_xml = f"<w:rPr>{''.join(props)}</w:rPr>" if props else ""
    return f"<w:r>{prop_xml}{_text_xml(text)}</w:r>"


def _paragraph(
    runs: list[str] | str,
    *,
    style: str | None = None,
    align: str | None = None,
    indent_left: int | None = None,
    shading: str | None = None,
) -> str:
    if isinstance(runs, str):
        run_xml = _run(runs)
    else:
        run_xml = "".join(runs)
    props: list[str] = []
    if style:
        props.append(f'<w:pStyle w:val="{style}"/>')
    if align:
        props.append(f'<w:jc w:val="{align}"/>')
    if indent_left is not None:
        props.append(f'<w:ind w:left="{indent_left}"/>')
    if shading:
        props.append(f'<w:shd w:fill="{shading}"/>')
    prop_xml = f"<w:pPr>{''.join(props)}</w:pPr>" if props else ""
    return f"<w:p>{prop_xml}{run_xml}</w:p>"


def _empty_paragraph() -> str:
    return "<w:p/>"


def _replace_links(text: str) -> str:
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda match: f"{match.group(1)}（{match.group(2)}）", text)


def _strip_inline_math_delimiters(text: str) -> str:
    text = re.sub(r"\\\((.*?)\\\)", r"\1", text)
    text = re.sub(r"\\\[(.*?)\\\]", r"\1", text)
    return text


def _clean_inline_formula_markup(text: str) -> str:
    cleaned = re.sub(r"\{\}\^\{([^{}]+)\}T_\{([^{}]+)\}", r"T(\1←\2)", text)
    cleaned = re.sub(r"\^\{([^{}]+)\}T_\{([^{}]+)\}", r"T(\1←\2)", cleaned)
    cleaned = re.sub(r"\\hat\{([^{}]+)\}", r"\1̂", cleaned)
    cleaned = re.sub(r"\\bar\{([^{}]+)\}", r"\1̄", cleaned)
    cleaned = re.sub(r"\\hat([A-Za-z])", r"\1̂", cleaned)
    cleaned = re.sub(r"\\bar([A-Za-z])", r"\1̄", cleaned)
    for source, target in FORMULA_REPLACEMENTS.items():
        cleaned = cleaned.replace(source, target)
    return cleaned.replace("\\", "")


def _inline_runs(text: str) -> list[str]:
    text = _clean_inline_formula_markup(_strip_inline_math_delimiters(_replace_links(text)))
    parts = re.split(r"(\*\*.+?\*\*|`.+?`)", text)
    runs: list[str] = []
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            runs.append(_run(part[2:-2], bold=True))
        elif part.startswith("`") and part.endswith("`"):
            runs.append(_run(part[1:-1], code=True))
        else:
            cleaned = part.replace("**", "").replace("__", "")
            runs.append(_run(cleaned))
    return runs


FORMULA_REPLACEMENTS = {
    r"\alpha": "α",
    r"\beta": "β",
    r"\gamma": "γ",
    r"\delta": "δ",
    r"\epsilon": "ε",
    r"\lambda": "λ",
    r"\mu": "μ",
    r"\Omega": "Ω",
    r"\omega": "ω",
    r"\sigma": "σ",
    r"\tau": "τ",
    r"\theta": "θ",
    r"\phi": "φ",
    r"\Delta": "Δ",
    r"\nabla": "∇",
    r"\sum": "Σ",
    r"\arg\min": "arg min",
    r"\min": "min",
    r"\max": "max",
    r"\le": "≤",
    r"\ge": "≥",
    r"\in": "∈",
    r"\mid": "|",
    r"\cdot": "·",
    r"\times": "×",
    r"\ldots": "…",
    r"\ldots": "…",
    r"\quad": "  ",
    r"\left": "",
    r"\right": "",
}


def _plain_formula(text: str) -> list[str]:
    formula = text.strip()
    formula = re.sub(r"\{\}\^\{([^{}]+)\}T_\{([^{}]+)\}", r"T(\1←\2)", formula)
    formula = re.sub(r"\^\{([^{}]+)\}T_\{([^{}]+)\}", r"T(\1←\2)", formula)
    formula = re.sub(r"\\hat\{([^{}]+)\}", r"\1̂", formula)
    formula = re.sub(r"\\bar\{([^{}]+)\}", r"\1̄", formula)
    formula = formula.replace(r"\begin{bmatrix}", "[")
    formula = formula.replace(r"\end{bmatrix}", "]")
    formula = formula.replace(r"\begin{matrix}", "[")
    formula = formula.replace(r"\end{matrix}", "]")
    formula = formula.replace("\\\\", " ; ")
    formula = formula.replace("&", "  ")
    formula = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", r"(\1)/(\2)", formula)
    formula = re.sub(r"\\sqrt\{([^{}]+)\}", r"sqrt(\1)", formula)
    formula = re.sub(r"\\mathbf\{([^{}]+)\}", r"\1", formula)
    formula = re.sub(r"\\mathrm\{([^{}]+)\}", r"\1", formula)
    formula = re.sub(r"\\hat([A-Za-z])", r"\1̂", formula)
    formula = re.sub(r"\\bar([A-Za-z])", r"\1̄", formula)
    for source, target in FORMULA_REPLACEMENTS.items():
        formula = formula.replace(source, target)
    formula = formula.replace("{", "").replace("}", "")
    formula = formula.replace("\\", "")
    formula = re.sub(r"\s+", " ", formula).strip()
    if not formula:
        return []
    parts = [part.strip() for part in formula.split(" ; ") if part.strip()]
    return parts or [formula]


def _table_line_to_text(line: str) -> str | None:
    cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
    if not cells:
        return None
    if all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
        return None
    return "    ".join(cells)


def _flush_code_block(paragraphs: list[str], lines: list[str], lang: str) -> None:
    if not lines:
        return
    if lang.strip().lower() in {"mermaid", "mmd"}:
        paragraphs.append(
            _paragraph(
                "（可编辑 Mermaid 附图源文件已另存为 figures 目录，Word 正文不嵌入源码。）",
                style="CodeBlock",
            )
        )
        return
    for code_line in lines:
        paragraphs.append(_paragraph(code_line, style="CodeBlock"))


def _document_xml(markdown: str) -> str:
    paragraphs: list[str] = []
    in_code_block = False
    code_lang = ""
    code_lines: list[str] = []
    in_math_block = False
    math_lines: list[str] = []

    for raw_line in markdown.splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()

        if stripped.startswith("```"):
            if not in_code_block:
                in_code_block = True
                code_lang = stripped[3:].strip()
                code_lines = []
            else:
                _flush_code_block(paragraphs, code_lines, code_lang)
                in_code_block = False
                code_lang = ""
                code_lines = []
            continue

        if in_code_block:
            code_lines.append(line)
            continue

        if stripped == "$$":
            if not in_math_block:
                in_math_block = True
                math_lines = []
            else:
                for formula_line in _plain_formula(" ".join(math_lines)):
                    paragraphs.append(_paragraph(formula_line, style="Formula", align="center"))
                in_math_block = False
                math_lines = []
            continue

        if in_math_block:
            math_lines.append(line)
            continue

        if not stripped:
            paragraphs.append(_empty_paragraph())
            continue

        if stripped.startswith("# "):
            paragraphs.append(_paragraph(_inline_runs(stripped[2:].strip()), style="Title"))
            continue
        if stripped.startswith("## "):
            paragraphs.append(_paragraph(_inline_runs(stripped[3:].strip()), style="Heading1"))
            continue
        if stripped.startswith("### "):
            paragraphs.append(_paragraph(_inline_runs(stripped[4:].strip()), style="Heading2"))
            continue
        if stripped.startswith("#### "):
            paragraphs.append(_paragraph(_inline_runs(stripped[5:].strip()), style="Heading3"))
            continue

        if re.fullmatch(r"-{3,}", stripped):
            paragraphs.append(_empty_paragraph())
            continue

        if stripped.startswith("!["):
            alt_match = re.match(r"!\[([^\]]*)\]\(([^)]*)\)", stripped)
            alt = alt_match.group(1).strip() if alt_match else "附图"
            paragraphs.append(_paragraph(f"图片占位：{alt}", style="CodeBlock"))
            continue

        if stripped.startswith("|") and "|" in stripped[1:]:
            table_text = _table_line_to_text(stripped)
            if table_text:
                paragraphs.append(_paragraph(table_text, indent_left=420))
            continue

        if stripped.startswith(">"):
            paragraphs.append(_paragraph(_inline_runs(stripped.lstrip(">").strip()), indent_left=420, shading="F7F7F7"))
            continue

        bullet_match = re.match(r"^[-*+]\s+(.*)$", stripped)
        if bullet_match:
            paragraphs.append(_paragraph([_run("• "), *_inline_runs(bullet_match.group(1).strip())], indent_left=420))
            continue

        number_match = re.match(r"^(\d+)[.)]\s+(.*)$", stripped)
        if number_match:
            paragraphs.append(
                _paragraph(
                    [_run(f"{number_match.group(1)}. "), *_inline_runs(number_match.group(2).strip())],
                    indent_left=420,
                )
            )
            continue

        if stripped.startswith("$$") and stripped.endswith("$$") and len(stripped) > 4:
            for formula_line in _plain_formula(stripped.strip("$").strip()):
                paragraphs.append(_paragraph(formula_line, style="Formula", align="center"))
            continue

        paragraphs.append(_paragraph(_inline_runs(stripped)))

    if in_code_block:
        _flush_code_block(paragraphs, code_lines, code_lang)
    if in_math_block:
        for formula_line in _plain_formula(" ".join(math_lines)):
            paragraphs.append(_paragraph(formula_line, style="Formula", align="center"))

    section = (
        '<w:sectPr>'
        '<w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="720" w:footer="720" w:gutter="0"/>'
        "</w:sectPr>"
    )
    body = "".join(paragraphs) + section
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{body}</w:body></w:document>"
    )


def export_docx(markdown: str, output_path: str | Path) -> Path:
    target = Path(output_path)
    ensure_dir(target.parent)
    markdown = repair_mojibake(markdown)
    with ZipFile(target, "w", ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", CONTENT_TYPES)
        archive.writestr("_rels/.rels", RELS)
        archive.writestr("docProps/core.xml", CORE_PROPS)
        archive.writestr("docProps/app.xml", APP_PROPS)
        archive.writestr("word/_rels/document.xml.rels", DOCUMENT_RELS)
        archive.writestr("word/document.xml", _document_xml(markdown))
        archive.writestr("word/styles.xml", STYLES)
        archive.writestr("word/settings.xml", SETTINGS)
    return target
