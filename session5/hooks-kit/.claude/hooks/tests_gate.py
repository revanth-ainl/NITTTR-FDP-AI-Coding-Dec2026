#!/usr/bin/env python3
"""Stop hook: Claude may not finish while the project's tests are failing.

Runs `python3 -m unittest discover tests`. If tests fail, exit code 2 sends the failure
back to Claude, which must keep working. stop_hook_active prevents an endless loop.
"""
import json
import os
import subprocess
import sys

data = json.load(sys.stdin)
if data.get("stop_hook_active"):
    sys.exit(0)  # already continuing because of this hook; don't block again

project = os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or os.getcwd()
if not os.path.isdir(os.path.join(project, "tests")):
    sys.exit(0)

run = subprocess.run([sys.executable, "-m", "unittest", "discover", "tests", "-q"],
                     cwd=project, capture_output=True, text=True, timeout=300)
if run.returncode != 0:
    tail = "\n".join((run.stdout + run.stderr).strip().splitlines()[-25:])
    print("Tests are failing, so you cannot stop yet. Find the root cause and fix it:\n" + tail, file=sys.stderr)
    sys.exit(2)
sys.exit(0)
