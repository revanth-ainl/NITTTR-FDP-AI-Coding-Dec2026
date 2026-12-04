#!/usr/bin/env python3
"""PreToolUse hook: protect secret files and human-owned files.

Blocks:
  - Read/Edit/Write on secret files: .env, .env.*, *.pem, *.key, id_rsa (but allows .env.example)
  - Bash commands that mention such a file (e.g. `cat .env`), so the shell can't be used to get round the guard
  - Edit/Write on any path listed in .claude/protected-paths.txt (one glob per line, relative to the project)
Exit code 2 blocks the tool call; the message on stderr is shown to Claude.
"""
import fnmatch
import json
import os
import re
import sys

data = json.load(sys.stdin)
tool_input = data.get("tool_input") or {}

if data.get("tool_name") == "Bash":
    command = tool_input.get("command", "")
    if re.search(r"(^|[\s/'\"=<>])\.env(?!\.example)(\.[\w-]+)?\b|\.pem\b|\.key\b|id_rsa|id_ed25519", command):
        print("Blocked: this command touches a secrets file. Ask the human if a value is needed.", file=sys.stderr)
        sys.exit(2)
    sys.exit(0)

path = tool_input.get("file_path") or ""
if not path:
    sys.exit(0)

project = os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or os.getcwd()
name = os.path.basename(path)
rel = os.path.relpath(path, project)

secret = (name == ".env" or (name.startswith(".env.") and name != ".env.example")
          or name.endswith((".pem", ".key")) or name in ("id_rsa", "id_ed25519"))
if secret:
    print(f"Blocked: {rel} holds secrets. Do not read or change it; ask the human if a value is needed.", file=sys.stderr)
    sys.exit(2)

if data.get("tool_name") in ("Edit", "Write"):
    listing = os.path.join(project, ".claude", "protected-paths.txt")
    if os.path.exists(listing):
        for line in open(listing, encoding="utf-8"):
            pattern = line.strip()
            if pattern and not pattern.startswith("#") and fnmatch.fnmatch(rel, pattern):
                print(f"Blocked: {rel} is owned by the human and protected. "
                      "Propose the change in planning/DECISIONS.md instead.", file=sys.stderr)
                sys.exit(2)
sys.exit(0)
