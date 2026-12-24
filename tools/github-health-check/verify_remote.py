#!/usr/bin/env python3
"""
Checks that the health check reads owner and repo from the origin remote.

  python3 tools/github-health-check/verify_remote.py

Makes throwaway git repos in a temp dir. No network. Exits 1 on a failure.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check import GitHubHealthCheck  # noqa: E402

CASES = [
    ("https://github.com/example/my-kit.git", "my-kit"),
    ("https://github.com/example/my-kit", "my-kit"),
    ("git@github.com:example/digit.git", "digit"),
    ("https://github.com/example/plain.git", "plain"),
]

failed = 0
for url, repo in CASES:
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["git", "init", "-q", tmp], check=True)
        subprocess.run(["git", "-C", tmp, "remote", "add", "origin", url], check=True)
        got = GitHubHealthCheck(token="unused", repo_path=tmp)._get_repo_info()
    ok = got == {"owner": "example", "repo": repo}
    failed += not ok
    print(f"  {'ok  ' if ok else 'FAIL'} {url} -> {got}")

print(f"\n{len(CASES)} checks, {failed} failed")
sys.exit(1 if failed else 0)
