"""Run the checker. Exit 0 when the tree is valid. Exit 1 when it is not."""

import argparse
import json
import sys
from pathlib import Path

from checker.validate import check_control_tree


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate orchestration control records.")
    parser.add_argument("root", help="Path to a control directory")
    parser.add_argument("--project-id", required=True, help="Active project id")
    args = parser.parse_args(argv)
    report = check_control_tree(Path(args.root), args.project_id)
    json.dump(report.as_dict(), sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0 if report.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
