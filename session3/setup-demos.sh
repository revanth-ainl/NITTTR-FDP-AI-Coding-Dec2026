#!/usr/bin/env bash
# Creates fresh Session 3 demo folders under ~/fdp-demo/session3/, each a Git repo with a first commit.
#   bash setup-demos.sh          # create (refuses if the folder already exists)
#   bash setup-demos.sh --reset  # delete ~/fdp-demo/session3 and recreate it
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
DEST="$HOME/fdp-demo/session3"

for src in labslot-starter demo-backups/labslot-built agent-teams-kit/.claude/settings.json; do
  [ -e "$HERE/$src" ] || { echo "Missing $HERE/$src" >&2; exit 1; }
done

if [ -e "$DEST" ]; then
  if [ "${1:-}" = "--reset" ]; then rm -rf "$DEST"; else
    echo "$DEST already exists. Run with --reset to recreate it." >&2; exit 1; fi
fi
mkdir -p "$DEST"
commit() { (cd "$1" && find . -name .DS_Store -delete && git init -q && git add -A && git -c user.name="FDP Demo" -c user.email="demo@example.com" commit -qm "${2:-start}"); }

# 1. Main demo: planning files + sub-agents, no code yet
cp -R "$HERE/labslot-starter" "$DEST/labslot"
commit "$DEST/labslot"

# 2. Finished LabSlot (built by the sub-agents in the dry run), for reviews if the live build is slow
cp -R "$HERE/demo-backups/labslot-built" "$DEST/labslot-built"
rm -rf "$DEST/labslot-built/data"
commit "$DEST/labslot-built" "built by sub-agents"

# 3. Agent teams: finished LabSlot + the experimental setting, in its own folder
cp -R "$HERE/demo-backups/labslot-built" "$DEST/labslot-team"
rm -rf "$DEST/labslot-team/data"
cp "$HERE/agent-teams-kit/.claude/settings.json" "$DEST/labslot-team/.claude/settings.json"
commit "$DEST/labslot-team" "built by sub-agents + agent teams on"

echo "Ready in $DEST:"
for d in labslot labslot-built labslot-team; do echo "  $d"; done
