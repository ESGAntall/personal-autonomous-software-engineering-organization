"""Reject private-key headers without copying the matched text into the report."""

import re
from typing import Any

from checker.constants import SECRET_RULE
from checker.report import Report

_PRIVATE_KEY = re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")


def scan_strings(value: Any, path: str, field_path: str, report: Report) -> None:
    if isinstance(value, str):
        if _PRIVATE_KEY.search(value):
            report.add(path, field_path or "$", SECRET_RULE, "secret pattern rejected")
        return
    if isinstance(value, list):
        for index, item in enumerate(value):
            scan_strings(item, path, f"{field_path}[{index}]", report)
        return
    if isinstance(value, dict):
        for key, item in value.items():
            child = f"{field_path}.{key}" if field_path else str(key)
            scan_strings(item, path, child, report)
