"""Atomic JSON for intake, analysis, and plan files. Task files stay on the control store."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from checker.report import Report
from checker.secrets import scan_strings
from store.errors import StoreError
from store.persistence import atomic_write_text

RECORD_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,80}$")


def require_id(value: object, field_name: str) -> str:
    if not isinstance(value, str) or RECORD_ID.fullmatch(value) is None:
        raise StoreError.single(field_name, "schema-type", "id is not a safe record name")
    return value


def require_text(value: object, field_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise StoreError.single(field_name, "schema-required", "required field is missing")
    return value


def write_record(path: Path, record: dict[str, Any]) -> dict[str, Any]:
    report = Report()
    scan_strings(record, str(path), "", report)
    if not report.ok:
        raise StoreError(report)
    text = json.dumps(record, indent=2, ensure_ascii=False) + "\n"
    try:
        atomic_write_text(path, text)
    except OSError as error:
        raise StoreError.single("$", "io", "record could not be written") from error
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise StoreError.single("$", "json-parse", "JSON parse failed") from error
    if loaded != record:
        raise StoreError.single("$", "read-back", "the record read back did not match the write")
    return loaded


def read_record(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise StoreError.single(path.name, "record-missing", "record was not found")
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise StoreError.single(path.name, "json-parse", "JSON parse failed") from error
    if not isinstance(loaded, dict):
        raise StoreError.single(path.name, "schema-type", "record must be a JSON object")
    return loaded
