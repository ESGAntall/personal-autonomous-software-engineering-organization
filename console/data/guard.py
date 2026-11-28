"""Path and identifier checks for the local console."""

import re
from pathlib import Path

PROJECT_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,80}$")
PRIVATE_KEY = re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")
EXCLUDED_DIR_NAMES = {"project-template", "template", "templates"}
SENSITIVE_NAMES = {
    ".env",
    ".env.local",
    "credentials.json",
    "id_rsa",
    "id_dsa",
    "id_ecdsa",
    "id_ed25519",
}


class GuardError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def repository_root() -> Path:
    """Directory that contains this console package."""
    return Path(__file__).resolve().parents[2]


def contains_secret(value: object) -> bool:
    if isinstance(value, str):
        return PRIVATE_KEY.search(value) is not None
    if isinstance(value, list):
        return any(contains_secret(item) for item in value)
    if isinstance(value, dict):
        return any(contains_secret(item) for item in value.values()) or any(
            contains_secret(key) for key in value
        )
    return False


def safe_project_id(project_id: str) -> str:
    if not isinstance(project_id, str) or not PROJECT_ID.fullmatch(project_id):
        raise GuardError("invalid-project-id", "project id is not allowed")
    if project_id.lower() in EXCLUDED_DIR_NAMES or project_id.lower().endswith("-template"):
        raise GuardError("invalid-project-id", "project id is not allowed")
    return project_id


def is_excluded_dir(name: str) -> bool:
    lowered = name.lower()
    return (
        name.startswith(".")
        or lowered in EXCLUDED_DIR_NAMES
        or lowered.endswith("-template")
        or lowered in {"__pycache__", "node_modules"}
    )


def is_sensitive_file(path: Path) -> bool:
    name = path.name.lower()
    return (
        name in SENSITIVE_NAMES
        or name.startswith(".env")
        or name.endswith((".pem", ".key", ".p12", ".pfx"))
        or "secret" in name
        or "credential" in name
    )


def inside(root: Path, candidate: Path) -> Path:
    """Resolve candidate and reject anything outside root. Symlinks are rejected."""
    root_resolved = root.resolve()
    if candidate.is_symlink():
        raise GuardError("path-rejected", "symlinked path is not readable")
    try:
        resolved = candidate.resolve()
    except OSError as error:
        raise GuardError("path-rejected", "path is not readable") from error
    if not resolved.is_relative_to(root_resolved):
        raise GuardError("path-rejected", "path is outside the repository")
    return resolved
