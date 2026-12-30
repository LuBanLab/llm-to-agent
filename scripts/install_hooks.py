#!/usr/bin/env python3
"""Enable repository-managed Git hooks (.githooks/pre-commit) for this local clone."""
from pathlib import Path
import stat
import subprocess
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
HOOKS_DIR = REPO_ROOT / ".githooks"
PRE_COMMIT = HOOKS_DIR / "pre-commit"


def main() -> int:
    if not PRE_COMMIT.is_file():
        print(f"[ERROR] 找不到钩子文件：{PRE_COMMIT}", file=sys.stderr)
        return 1
    mode = PRE_COMMIT.stat().st_mode
    PRE_COMMIT.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    subprocess.run(["git", "config", "core.hooksPath", ".githooks"], cwd=REPO_ROOT, check=True)
    active = subprocess.check_output(["git", "config", "--get", "core.hooksPath"], cwd=REPO_ROOT, text=True).strip()
    print(f"OK: core.hooksPath = {active} ({PRE_COMMIT.relative_to(REPO_ROOT)} 已启用)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
