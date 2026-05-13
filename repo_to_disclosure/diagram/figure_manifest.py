"""Write figure source files, captions, manifest, and safety report."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Any

from repo_to_disclosure.diagram.diagram_planner import plan_figures
from repo_to_disclosure.diagram.diagram_safety import inspect_diagram_texts, render_diagram_safety_report
from repo_to_disclosure.diagram.figure_caption_generator import render_figure_captions
from repo_to_disclosure.diagram.figure_prompt_generator import render_figure_prompts
from repo_to_disclosure.diagram.graphviz_renderer import render_dot
from repo_to_disclosure.diagram.mermaid_renderer import render_mermaid
from repo_to_disclosure.diagram.models import FigureOutputResult, FigureSpec
from repo_to_disclosure.diagram.svg_renderer import render_svg
from repo_to_disclosure.io_utils import ensure_dir, write_json, write_text
from repo_to_disclosure.models import Candidate, ScanBundle


SUPPORTED_FORMATS = {"mmd", "svg", "png", "dot"}


def normalize_formats(values: list[str] | None) -> list[str]:
    if not values:
        return ["mmd"]
    formats: list[str] = []
    for value in values:
        for item in value.split(","):
            cleaned = item.strip().lower()
            if cleaned in SUPPORTED_FORMATS and cleaned not in formats:
                formats.append(cleaned)
    return formats or ["mmd"]


def _relative(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def _try_render_with_local_tool(svg_path: Path, target_path: Path) -> bool:
    inkscape = shutil.which("inkscape")
    if inkscape:
        completed = subprocess.run(
            [inkscape, str(svg_path), "--export-filename", str(target_path)],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        return completed.returncode == 0 and target_path.exists()
    if target_path.suffix.lower() == ".png":
        magick = shutil.which("magick")
        if magick:
            completed = subprocess.run(
                [magick, str(svg_path), str(target_path)],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            return completed.returncode == 0 and target_path.exists()
    return False


def _write_format_files(root: Path, figures_dir: Path, spec: FigureSpec, formats: list[str]) -> dict[str, str | None]:
    files: dict[str, str | None] = {"mermaid": None, "svg": None, "png": None, "dot": None}
    if "mmd" in formats:
        path = write_text(figures_dir / f"{spec.filename_stem}.mmd", render_mermaid(spec, fenced=True))
        files["mermaid"] = _relative(path, root)
    if "svg" in formats or "png" in formats:
        svg_path = write_text(figures_dir / f"{spec.filename_stem}.svg", render_svg(spec))
        files["svg"] = _relative(svg_path, root)
        if "png" in formats:
            png_path = figures_dir / f"{spec.filename_stem}.png"
            if _try_render_with_local_tool(svg_path, png_path):
                files["png"] = _relative(png_path, root)
    if "dot" in formats:
        path = write_text(figures_dir / f"{spec.filename_stem}.dot", render_dot(spec))
        files["dot"] = _relative(path, root)
    return files


def build_manifest_payload(
    specs: list[FigureSpec],
    files_by_id: dict[str, dict[str, str | None]],
    *,
    style: str,
    safety_status_by_id: dict[str, str] | None = None,
) -> dict[str, Any]:
    safety_status_by_id = safety_status_by_id or {}
    return {
        "figures": [
            {
                "id": spec.figure_id,
                "title_zh": spec.title_zh,
                "type": spec.figure_type,
                "style": style,
                "source_files": spec.source_files,
                "source_evidence": spec.source_evidence,
                "sensitivity": spec.sensitivity,
                "redaction_level": spec.redaction_level,
                "insert_after_section": spec.insert_after_section,
                "files": {
                    "mermaid": files_by_id.get(spec.figure_id, {}).get("mermaid"),
                    "svg": files_by_id.get(spec.figure_id, {}).get("svg"),
                    "png": files_by_id.get(spec.figure_id, {}).get("png"),
                    "dot": files_by_id.get(spec.figure_id, {}).get("dot"),
                },
                "safety_status": safety_status_by_id.get(spec.figure_id, "PASS"),
                "notes_zh": spec.notes_zh,
            }
            for spec in specs
        ]
    }


def generate_figure_outputs(
    output_dir: str | Path,
    scan: ScanBundle,
    candidates: list[Candidate],
    *,
    style: str = "patent",
    formats: list[str] | None = None,
    redaction_level: str = "medium",
) -> FigureOutputResult:
    root = Path(output_dir)
    figures_dir = ensure_dir(root / "figures")
    normalized_formats = normalize_formats(formats)
    specs = plan_figures(scan, candidates, style=style, redaction_level=redaction_level)

    written: list[str] = []
    generated_texts: dict[str, str] = {}
    files_by_id: dict[str, dict[str, str | None]] = {}
    for spec in specs:
        files = _write_format_files(root, figures_dir, spec, normalized_formats)
        files_by_id[spec.figure_id] = files
        for rel_path in files.values():
            if rel_path:
                written.append(rel_path)
                suffix = Path(rel_path).suffix.lower()
                if suffix in {".mmd", ".svg", ".dot"}:
                    generated_texts[rel_path] = (root / rel_path).read_text(encoding="utf-8")

    captions = render_figure_captions(specs)
    captions_path = write_text(root / "figure_captions.md", captions)
    written.append(captions_path.name)
    generated_texts[captions_path.name] = captions

    prompts = render_figure_prompts(specs)
    prompts_path = write_text(root / "figure_prompts.md", prompts)
    written.append(prompts_path.name)
    generated_texts[prompts_path.name] = prompts

    safety_report = inspect_diagram_texts(generated_texts, specs, redaction_level=redaction_level)
    safety_markdown = render_diagram_safety_report(safety_report)
    safety_path = write_text(root / "diagram_safety_report.md", safety_markdown)
    written.append(safety_path.name)

    status_by_id = {spec.figure_id: "PASS" for spec in specs}
    for finding in safety_report.findings:
        if finding.severity == "high" and finding.figure_id in status_by_id:
            status_by_id[finding.figure_id] = "REVIEW_NEEDED"
    manifest = build_manifest_payload(specs, files_by_id, style=style, safety_status_by_id=status_by_id)
    manifest_path = write_json(root / "figure_manifest.json", manifest)
    written.append(manifest_path.name)
    figures_manifest_path = write_json(figures_dir / "figure_manifest.json", manifest)
    written.append(f"figures/{figures_manifest_path.name}")

    return FigureOutputResult(
        written_files=written,
        specs=specs,
        captions_markdown=captions,
        prompts_markdown=prompts,
        manifest=manifest,
        safety_report_markdown=safety_markdown,
        safety_report=safety_report,
    )


def write_figure_outputs(output_dir: str | Path, scan: ScanBundle, candidates: list[Candidate]) -> list[str]:
    return generate_figure_outputs(output_dir, scan, candidates).written_files
