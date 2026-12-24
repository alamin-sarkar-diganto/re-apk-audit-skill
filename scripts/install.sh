#!/usr/bin/env bash
# One-command installer for the re-apk-audit skill.
#
#   curl -fsSL https://raw.githubusercontent.com/alamin-sarkar-diganto/re-apk-audit-skill/main/scripts/install.sh | bash
#
# Options (env vars):
#   SKILLS_DIR=~/.muse/skills   where skills live (default shown)
#   SKILL_NAME=re-apk-audit      folder name inside SKILLS_DIR
#   REPO_URL=...                 override source repo (forks/testing)
set -euo pipefail

SKILLS_DIR="${SKILLS_DIR:-$HOME/.muse/skills}"
SKILL_NAME="${SKILL_NAME:-re-apk-audit}"
REPO_URL="${REPO_URL:-https://github.com/alamin-sarkar-diganto/re-apk-audit-skill.git}"
DEST="$SKILLS_DIR/$SKILL_NAME"

command -v git >/dev/null || { echo "error: git is required" >&2; exit 1; }
mkdir -p "$SKILLS_DIR"

if [ -d "$DEST/.git" ]; then
  echo "Updating existing install: $DEST"
  git -C "$DEST" pull --ff-only
else
  [ -e "$DEST" ] && { echo "error: $DEST exists and is not a git checkout; move it away first" >&2; exit 1; }
  echo "Installing re-apk-audit skill -> $DEST"
  git clone --depth 1 "$REPO_URL" "$DEST"
fi

[ -f "$DEST/SKILL.md" ] || { echo "error: SKILL.md missing in $DEST" >&2; exit 1; }
echo "OK: skill installed at $DEST"
echo "Try: python3 $DEST/scripts/inspect_apk.py <app.apk>"
