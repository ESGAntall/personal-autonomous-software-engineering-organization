"""Post-check changed paths. Cursor is not claimed to enforce ownership."""

from __future__ import annotations

import subprocess
from pathlib import Path


def classify_changes(owned_paths: list[str], changed_paths: list[str]) -> dict[str, object]:
    inside: list[str] = []
    outside: list[str] = []
    for changed in changed_paths:
        if any(_covers(owned, changed) for owned in owned_paths):
            inside.append(changed)
        else:
            outside.append(changed)
    return {
        "inside": inside,
        "outside": outside,
        "enforcedByCursor": False,
    }


def inspect_worktree(repo: Path, owned_paths: list[str]) -> dict[str, object]:
    """Read git status. This does not add, delete, commit, or push."""
    completed = subprocess.run(
        ["git", "status", "--porcelain", "-u", "--", "."],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        return {
            "inside": [],
            "outside": [],
            "enforcedByCursor": False,
            "gitError": "git status could not be read",
        }
    changed: list[str] = []
    for line in completed.stdout.splitlines():
        if len(line) < 4:
            continue
        raw = line[3:].strip()
        if " -> " in raw:
            raw = raw.split(" -> ", 1)[1]
        changed.append(raw.replace("\\", "/"))
    report = classify_changes(owned_paths, changed)
    report["gitError"] = ""
    return report


def _covers(owned: str, changed: str) -> bool:
    left = owned.replace("\\", "/").rstrip("/")
    right = changed.replace("\\", "/").rstrip("/")
    return right == left or right.startswith(left + "/")
