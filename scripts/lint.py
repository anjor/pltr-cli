#!/usr/bin/env python3
"""Run CI's lint-and-format checks, in CI's order (the job runs this script).

    uv run python scripts/lint.py

Stops at the first failing step and exits with its status.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable

STEPS = [
    ("ruff format --check", [PY, "-m", "ruff", "format", "--check", "."]),
    ("SDK calls match the installed SDK (#185)", [PY, "scripts/check_sdk_calls.py"]),
    (
        "generated API commands are up to date (#186)",
        [PY, "scripts/generate_api_commands.py", "--check"],
    ),
    ("SDK method coverage (#186)", [PY, "scripts/coverage.py"]),
    (
        "curated commands' SDK metadata matches their calls (#188)",
        [PY, "scripts/check_command_metadata.py"],
    ),
    (
        "generated agent skill reference is up to date (#188)",
        [PY, "scripts/generate_skill_reference.py", "--check"],
    ),
]


def main() -> int:
    for name, argv in STEPS:
        print(f"==> {name}", flush=True)
        code = subprocess.run(argv, cwd=REPO_ROOT).returncode
        if code != 0:
            print(f"lint: FAILED at step: {name} (exit {code})", file=sys.stderr)
            return code
    print(f"lint: all {len(STEPS)} steps passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
