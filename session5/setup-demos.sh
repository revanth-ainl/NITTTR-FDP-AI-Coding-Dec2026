#!/usr/bin/env bash
# Creates fresh Session 5 demo folders under ~/fdp-demo/session5/, each a Git repo with a first commit.
#   bash setup-demos.sh          # create (refuses if the folder already exists)
#   bash setup-demos.sh --reset  # delete ~/fdp-demo/session5 and recreate it
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
COURSE="$(dirname "$(dirname "$HERE")")"
LABSLOT="$COURSE/Session-3_Agents-SubAgents-Teams/demo-backups/labslot-built"
DEST="$HOME/fdp-demo/session5"

if [ -e "$DEST" ]; then
  if [ "${1:-}" = "--reset" ]; then rm -rf "$DEST"; else
    echo "$DEST already exists. Run with --reset to recreate it." >&2; exit 1; fi
fi
mkdir -p "$DEST"
commit() { (cd "$1" && git init -q && git add -A && git -c user.name="FDP Demo" -c user.email="demo@example.com" commit -qm "${2:-start}"); }

# 1. Skills: an empty project with the exam-paper-setter skill
mkdir -p "$DEST/skills-demo/.claude/skills"
cp -R "$HERE/skills/exam-paper-setter" "$DEST/skills-demo/.claude/skills/"
commit "$DEST/skills-demo"

# 2. Hooks: LabSlot (from Session 3) + guard and tests-gate hooks + a fake secret
cp -R "$LABSLOT" "$DEST/labslot-hooks"
rm -rf "$DEST/labslot-hooks/data"
cp -R "$HERE/hooks-kit/.claude/." "$DEST/labslot-hooks/.claude/"
printf 'DB_PASSWORD=fdp-demo-not-a-real-secret\n' > "$DEST/labslot-hooks/.env"   # git-ignored by LabSlot
commit "$DEST/labslot-hooks"

# 3. Hooks: same, with a planted bug (utilisation rounded to a whole number), for the tests gate
cp -R "$DEST/labslot-hooks" "$DEST/labslot-bug"
rm -rf "$DEST/labslot-bug/.git"
sed -i.bak 's/round(total \/ (seats \* len(PERIODS)) \* 100, 1)/round(total \/ (seats * len(PERIODS)) * 100)/' \
  "$DEST/labslot-bug/backend/server.py" && rm -f "$DEST/labslot-bug/backend/server.py.bak"
commit "$DEST/labslot-bug"

# 4. Plugins: our marketplace, and an empty project to try the plugin in
cp -R "$HERE/fdp-marketplace" "$DEST/fdp-marketplace"
mkdir -p "$DEST/plugin-try"
printf 'API_KEY=fdp-demo-not-a-real-key\n' > "$DEST/plugin-try/.env"
printf '.env\n' > "$DEST/plugin-try/.gitignore"
commit "$DEST/plugin-try"

echo "Ready in $DEST:"
for d in skills-demo labslot-hooks labslot-bug fdp-marketplace plugin-try; do echo "  $d"; done
