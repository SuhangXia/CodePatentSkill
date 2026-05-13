"""Create isolated disclosure project folders and local memory files."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from repo_to_disclosure.io_utils import ensure_dir, write_json, write_text
from repo_to_disclosure.models import Candidate, ScanBundle
from repo_to_disclosure.security.audit_log import current_timestamp
from repo_to_disclosure.text_repair import repair_mojibake


INDEX_FILE = "projects_index.json"
MEMORY_JSON = "project_memory.json"
MEMORY_MD = "project_memory.md"
EDIT_LOG = "project_edit_log.md"


@dataclass
class ProjectWorkspace:
    base_output_dir: Path
    project_dir: Path
    project_id: str
    project_name: str
    created_at: str


def _ascii_slug(value: str, fallback: str = "disclosure-project") -> str:
    value = repair_mojibake(value).strip().lower()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    value = value.strip("-")
    return (value or fallback)[:64].strip("-") or fallback


def _timestamp_slug(timestamp: str) -> str:
    cleaned = re.sub(r"[^0-9A-Za-z]+", "", timestamp)
    return cleaned[:15] or "localtime"


def _project_hash(scan: ScanBundle, project_name: str) -> str:
    raw = f"{scan.repo_root}|{scan.module}|{project_name}|{current_timestamp()}".encode("utf-8", errors="ignore")
    return hashlib.sha256(raw).hexdigest()[:8]


def _default_project_name(scan: ScanBundle, candidates: list[Candidate]) -> str:
    if candidates:
        title = repair_mojibake(candidates[0].title_en or candidates[0].title_zh)
        if title:
            return title
    module_name = Path(scan.module).stem
    return module_name or "invention disclosure"


def create_project_workspace(
    output_base: str | Path,
    scan: ScanBundle,
    candidates: list[Candidate],
    *,
    project_name: str | None = None,
) -> ProjectWorkspace:
    """Create a fresh isolated project folder under the requested output base."""
    base = ensure_dir(output_base)
    created_at = current_timestamp()
    name = repair_mojibake(project_name or _default_project_name(scan, candidates))
    slug = _ascii_slug(name)
    project_id = f"{_timestamp_slug(created_at)}-{slug}-{_project_hash(scan, name)}"
    project_dir = base / project_id
    counter = 2
    while project_dir.exists():
        project_dir = base / f"{project_id}-{counter:02d}"
        counter += 1
    ensure_dir(project_dir)
    return ProjectWorkspace(base, project_dir, project_dir.name, name, created_at)


def _memory_markdown(memory: dict[str, Any]) -> str:
    artifacts = memory.get("artifacts", [])
    candidates = memory.get("candidates", [])
    lines = [
        "# 项目记忆",
        "",
        "本文件供后续修改、续写和多 Agent 协作读取。不要把本文件或项目包直接外发给未授权第三方。",
        "",
        f"- 项目 ID：`{memory.get('project_id', '')}`",
        f"- 项目名称：{memory.get('project_name', '')}",
        f"- 创建时间：{memory.get('created_at', '')}",
        f"- 模式/版本：{memory.get('mode', '')} / {memory.get('version', '')}",
        f"- 脱敏级别：{memory.get('redaction_level', '')}",
        f"- 目标模块：`{memory.get('module', '')}`",
        "",
        "## 候选发明点",
    ]
    if not candidates:
        lines.append("- 暂无记录。")
    for item in candidates:
        lines.append(f"- `{item.get('id', '')}` {item.get('title_zh', '')} / {item.get('title_en', '')}")
    lines.extend(["", "## 主要产物"])
    for artifact in artifacts:
        lines.append(f"- `{artifact}`")
    lines.extend(
        [
            "",
            "## 后续修改建议",
            "- 优先修改 `invention_disclosure_*.md`，再重新导出 Word。",
            "- 修改附图时同步查看 `figure_prompts.md`、`figures/*.mmd` 和 `figure_manifest.json`。",
            "- 对外沟通前复核 `secret_risk_report.md`、`diagram_safety_report.md` 和 `prior_art_query_plan.md`。",
            "- 若要延续同一项目，请先读取本项目记忆文件，保持术语、图号、步骤编号和 notation 一致。",
            "",
        ]
    )
    return "\n".join(lines)


def _update_index(base_output_dir: Path, memory: dict[str, Any]) -> None:
    index_path = base_output_dir / INDEX_FILE
    if index_path.exists():
        try:
            index = json.loads(index_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            index = {"projects": []}
    else:
        index = {"projects": []}
    projects = [item for item in index.get("projects", []) if item.get("project_id") != memory["project_id"]]
    projects.append(
        {
            "project_id": memory["project_id"],
            "project_name": memory["project_name"],
            "created_at": memory["created_at"],
            "project_dir": memory["project_dir"],
            "mode": memory["mode"],
            "version": memory["version"],
            "module": memory["module"],
        }
    )
    index["projects"] = sorted(projects, key=lambda item: item.get("created_at", ""))
    write_json(index_path, index)


def write_project_memory(
    workspace: ProjectWorkspace,
    scan: ScanBundle,
    candidates: list[Candidate],
    *,
    mode: str,
    version: str,
    redaction_level: str,
    figure_style: str,
    figure_formats: list[str],
    artifacts: list[str],
    source_trace_map: dict[str, Any],
) -> dict[str, Any]:
    memory = {
        "schema_version": 1,
        "project_id": workspace.project_id,
        "project_name": workspace.project_name,
        "created_at": workspace.created_at,
        "updated_at": current_timestamp(),
        "project_dir": workspace.project_dir.as_posix(),
        "repo_root": scan.repo_root,
        "module": scan.module,
        "mode": mode,
        "version": version,
        "redaction_level": redaction_level,
        "figure_style": figure_style,
        "figure_formats": figure_formats,
        "artifacts": sorted(set(artifacts)),
        "candidates": [
            {
                "id": candidate.id,
                "title_zh": repair_mojibake(candidate.title_zh),
                "title_en": repair_mojibake(candidate.title_en),
                "confidence": candidate.confidence,
                "recommended_disclosure_level": candidate.recommended_disclosure_level,
            }
            for candidate in candidates
        ],
        "source_trace_map": source_trace_map,
        "confidentiality_note_zh": "本项目记忆用于本地续写和项目管理，可能包含本地路径和证据索引，不应直接外发。",
    }
    write_json(workspace.project_dir / MEMORY_JSON, memory)
    write_text(workspace.project_dir / MEMORY_MD, _memory_markdown(memory))
    write_text(
        workspace.project_dir / EDIT_LOG,
        "\n".join(
            [
                "# 项目修改日志",
                "",
                f"- {workspace.created_at} 创建项目包 `{workspace.project_id}`，生成 {version} 版技术交底书。",
                "",
            ]
        ),
    )
    _update_index(workspace.base_output_dir, memory)
    return memory


def load_project_index(output_base: str | Path) -> dict[str, Any]:
    index_path = Path(output_base) / INDEX_FILE
    if not index_path.exists():
        return {"projects": []}
    return json.loads(index_path.read_text(encoding="utf-8"))


def load_project_memory(project_dir: str | Path) -> dict[str, Any]:
    memory_path = Path(project_dir) / MEMORY_JSON
    if not memory_path.exists():
        raise FileNotFoundError(f"project memory not found: {memory_path}")
    return json.loads(memory_path.read_text(encoding="utf-8"))
