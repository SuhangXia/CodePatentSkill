"""Git metadata scanner that degrades cleanly outside git repositories."""

from __future__ import annotations

import subprocess
from pathlib import Path

from repo_to_disclosure.models import GitSummary


def _git(args: list[str], cwd: Path) -> tuple[int, str]:
    try:
        completed = subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (FileNotFoundError, subprocess.SubprocessError, OSError):
        return 1, ""
    return completed.returncode, completed.stdout.strip()


def scan_git(repo_root: str | Path) -> GitSummary:
    root = Path(repo_root).resolve()
    code, inside = _git(["rev-parse", "--is-inside-work-tree"], root)
    if code != 0 or inside.lower() != "true":
        return GitSummary(is_git_repo=False)
    code, top_level = _git(["rev-parse", "--show-toplevel"], root)
    if code != 0:
        return GitSummary(is_git_repo=False)
    try:
        git_root = Path(top_level).resolve()
    except OSError:
        return GitSummary(is_git_repo=False)
    if git_root != root:
        return GitSummary(is_git_repo=False)

    _, branch = _git(["rev-parse", "--abbrev-ref", "HEAD"], root)
    _, commit = _git(["rev-parse", "--short", "HEAD"], root)
    _, status = _git(["status", "--porcelain"], root)
    _, diff = _git(["diff", "--stat", "--", "."], root)

    changed_files: list[str] = []
    for line in status.splitlines():
        if len(line) < 4:
            continue
        path = line[3:].strip()
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        changed_files.append(path.replace("\\", "/"))

    return GitSummary(
        is_git_repo=True,
        current_branch=branch,
        latest_commit=commit,
        changed_files=sorted(changed_files),
        diff_summary=diff,
    )
