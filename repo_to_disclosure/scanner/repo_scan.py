"""Safe repository walking and file summarization."""

from __future__ import annotations

import os
from pathlib import Path

from repo_to_disclosure.io_utils import normalize_excerpt, short_sha256, to_posix_relative
from repo_to_disclosure.models import FileSummary


IGNORE_DIRS = {
    ".git",
    "__pycache__",
    ".venv",
    "venv",
    "node_modules",
    "dist",
    "build",
    ".mypy_cache",
    ".pytest_cache",
    "outputs",
}

ROOT_DOC_NAMES = {
    "README.md",
    "README.txt",
    "AGENTS.md",
    "DESIGN.md",
    "DESIGN.txt",
    "ARCHITECTURE.md",
}

DOC_DIRS = {"docs", "doc", "design", "designs", "architecture", "specs"}
EXPERIMENT_DIRS = {
    "log",
    "logs",
    "experiment",
    "experiments",
    "result",
    "results",
    "eval",
    "evaluation",
    "benchmark",
    "benchmarks",
    "ablation",
    "ablations",
}

ALLOWED_EXTENSIONS = {
    ".py",
    ".cpp",
    ".cxx",
    ".cc",
    ".c",
    ".h",
    ".hpp",
    ".md",
    ".txt",
    ".yaml",
    ".yml",
    ".json",
    ".toml",
    ".csv",
    ".ui",
}

LANGUAGE_BY_EXTENSION = {
    ".py": "python",
    ".cpp": "cpp",
    ".cxx": "cpp",
    ".cc": "cpp",
    ".c": "c",
    ".h": "cpp_header",
    ".hpp": "cpp_header",
    ".md": "markdown",
    ".txt": "text",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".json": "json",
    ".toml": "toml",
    ".csv": "csv",
    ".ui": "qt_ui",
}


def is_binary_bytes(data: bytes) -> bool:
    if b"\x00" in data:
        return True
    try:
        data[:4096].decode("utf-8")
    except UnicodeDecodeError:
        return True
    return False


def should_ignore(path: Path) -> bool:
    return any(part in IGNORE_DIRS for part in path.parts)


def detect_purpose(path: Path) -> str:
    lower_parts = [part.lower() for part in path.parts]
    name = path.name.lower()
    suffix = path.suffix.lower()
    joined = "/".join(lower_parts)

    if name.startswith("readme") or "design" in name or "doc" in joined:
        return "documentation"
    if "test" in lower_parts or name.startswith("test_"):
        return "test"
    if suffix in {".yaml", ".yml", ".json", ".toml"}:
        return "configuration"
    if suffix == ".csv" or any(token in joined for token in ("log", "logs", "ablation", "benchmark", "experiment")):
        return "experiment_log"
    if suffix in {".py", ".cpp", ".cxx", ".cc", ".c", ".h", ".hpp"}:
        return "source_code"
    if suffix == ".ui":
        return "ui_definition"
    return "project_text"


def _add_existing_root(paths: list[Path], candidate: Path) -> None:
    if candidate.exists():
        paths.append(candidate)


def _module_context_roots(root: Path, module_path: Path) -> list[Path]:
    """Return focused scan roots for a target module plus project context."""
    roots: list[Path] = [module_path if module_path.is_dir() else module_path.parent]

    root_doc_names = {name.lower() for name in ROOT_DOC_NAMES}
    for child in sorted(root.iterdir(), key=lambda item: item.name.lower()):
        if child.is_file() and child.name.lower() in root_doc_names:
            roots.append(child)

    for child in sorted(root.iterdir(), key=lambda item: item.name.lower()):
        if child.name in IGNORE_DIRS or not child.is_dir():
            continue
        lower_name = child.name.lower()
        if lower_name in DOC_DIRS or lower_name in EXPERIMENT_DIRS:
            roots.append(child)

    return roots


def scan_repository(
    repo_root: str | Path,
    module: str | Path | None = None,
    max_file_size: int = 524_288,
) -> list[FileSummary]:
    """Walk a repository and summarize safe text files.

    The module argument is retained in the public interface so callers can record
    the user's target module, while this scanner still collects project context
    such as README and experiment logs from the repository.
    """
    root = Path(repo_root).resolve()
    scan_roots: list[Path] = [root]
    if module is not None:
        module_path = Path(module)
        if not module_path.is_absolute():
            module_path = root / module_path
        module_path = module_path.resolve()
        if module_path.exists():
            scan_roots = _module_context_roots(root, module_path)
    summaries: list[FileSummary] = []
    seen_paths: set[str] = set()

    for scan_root in scan_roots:
        if scan_root.is_file():
            walk_items = [(str(scan_root.parent), [], [scan_root.name])]
        else:
            walk_items = os.walk(scan_root)
        for dirpath, dirnames, filenames in walk_items:
            current = Path(dirpath)
            dirnames[:] = sorted(d for d in dirnames if d not in IGNORE_DIRS)
            for filename in sorted(filenames):
                path = current / filename
                rel_path = Path(to_posix_relative(path, root))
                rel_posix = rel_path.as_posix()
                if rel_posix in seen_paths:
                    continue
                seen_paths.add(rel_posix)
                if should_ignore(rel_path) or path.suffix.lower() not in ALLOWED_EXTENSIONS:
                    continue
                try:
                    size = path.stat().st_size
                except OSError:
                    continue
                if size > max_file_size:
                    continue
                try:
                    data = path.read_bytes()
                except OSError:
                    continue
                if is_binary_bytes(data):
                    continue
                text = data.decode("utf-8", errors="replace")
                summaries.append(
                    FileSummary(
                        path=rel_posix,
                        language=LANGUAGE_BY_EXTENSION.get(path.suffix.lower(), "text"),
                        size=size,
                        sha256=short_sha256(data),
                        excerpt=normalize_excerpt(text),
                        purpose=detect_purpose(rel_path),
                    )
                )

    return sorted(summaries, key=lambda item: item.path)
