#!/usr/bin/env python3
"""
Checks that --fix makes the folders it says it makes, whatever the repo path.

  python3 tools/structure-check/verify_fix.py

Works in a temp dir. No network. Exits 1 on a failure.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

CHECK = Path(__file__).resolve().parent / "check.py"
EXPECTED = ["_coordination", "_spin_up", "_work_efforts", "tools"]

failed = 0
NAMES = ["plain", "with space", "it's here"]
for name in NAMES:
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / name
        repo.mkdir()
        subprocess.run([sys.executable, str(CHECK), "--fix", "--quiet"],
                       cwd=repo, capture_output=True, text=True)
        made = sorted(p.name for p in repo.iterdir())
    ok = made == EXPECTED
    failed += not ok
    print(f"  {'ok  ' if ok else 'FAIL'} --fix in a folder named {name!r} made {made}")

print(f"\n{len(NAMES)} checks, {failed} failed")
sys.exit(1 if failed else 0)
