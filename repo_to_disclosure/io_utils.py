"""Small filesystem helpers used across the package."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from repo_to_disclosure.text_repair import repair_mojibake


def ensure_dir(path: str | Path) -> Path:
    resolved = Path(path)
    resolved.mkdir(parents=True, exist_ok=True)
    return resolved


def read_bytes_limited(path: str | Path, max_bytes: int = 524_288) -> bytes:
    with Path(path).open("rb") as handle:
        return handle.read(max_bytes)


def read_text_limited(path: str | Path, max_bytes: int = 524_288) -> str:
    return read_bytes_limited(path, max_bytes=max_bytes).decode("utf-8", errors="replace")


def write_text(path: str | Path, text: str) -> Path:
    target = Path(path)
    ensure_dir(target.parent)
    target.write_text(repair_mojibake(text), encoding="utf-8", newline="\n")
    return target


def write_json(path: str | Path, data: Any) -> Path:
    target = Path(path)
    ensure_dir(target.parent)
    target.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return target


def short_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:12]


def to_posix_relative(path: str | Path, root: str | Path) -> str:
    try:
        rel = Path(path).resolve().relative_to(Path(root).resolve())
    except ValueError:
        rel = Path(path)
    return rel.as_posix()


def normalize_excerpt(text: str, limit: int = 1200) -> str:
    collapsed = "\n".join(line.rstrip() for line in text.replace("\r\n", "\n").splitlines())
    return collapsed[:limit]
