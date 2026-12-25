#!/usr/bin/env bash
# One-command installer for the re-apk-audit skill.
#
# INSPECT BEFORE YOU RUN: piping a remote script straight into a shell
# executes whatever the server (or a compromised mirror) sends, with your
# privileges.  The safer flow is to download, read, then run a pinned ref:
#
#   curl -fsSL https://raw.githubusercontent.com/alamin-sarkar-diganto/re-apk-audit-skill/main/scripts/install.sh -o install.sh
#   less install.sh          # read it
#   REPO_REF=v1.0.0 bash install.sh    # pin a tag/commit you trust
#
# The one-liner below works too, but only use it if you accept that risk:
#   curl -fsSL https://raw.githubusercontent.com/alamin-sarkar-diganto/re-apk-audit-skill/main/scripts/install.sh | bash
#
# Options (env vars):
#   SKILLS_DIR=~/.muse/skills   where skills live (default shown)
#   SKILL_NAME=re-apk-audit      folder name inside SKILLS_DIR
#                                (letters, digits, '.', '_', '-' only)
#   REPO_URL=...                 override source repo (forks/testing)
#   REPO_REF=main                branch, tag or commit SHA to install
#                                (default: main; pin a tag/SHA for a
#                                reproducible, reviewed install)
set -euo pipefail

SKILL_NAME="${SKILL_NAME:-re-apk-audit}"
REPO_URL="${REPO_URL:-https://github.com/alamin-sarkar-diganto/re-apk-audit-skill.git}"
REPO_REF="${REPO_REF:-main}"

if [ -z "${SKILLS_DIR:-}" ]; then
  [ -n "${HOME:-}" ] || { echo "error: set SKILLS_DIR (HOME is unset)" >&2; exit 1; }
  SKILLS_DIR="$HOME/.muse/skills"
fi

# --- validate inputs before touching the filesystem or git ---
# SKILL_NAME becomes a path component: strict charset, no traversal.
if ! [[ "$SKILL_NAME" =~ ^[A-Za-z0-9._-]+$ ]] \
   || [[ "$SKILL_NAME" == *".."* ]] \
   || [ "$SKILL_NAME" = "." ] || [ "$SKILL_NAME" = ".." ]; then
  echo "error: invalid SKILL_NAME '$SKILL_NAME' (allowed: A-Za-z0-9._-, no '..' or '/')" >&2
  exit 1
fi
# REPO_REF is passed to git fetch: branch/tag/SHA charset, no option or
# refspec tricks (no leading '-', no '..', no ':', no trailing '/').
if ! [[ "$REPO_REF" =~ ^[A-Za-z0-9][A-Za-z0-9._/-]*$ ]] \
   || [[ "$REPO_REF" == *".."* ]] || [[ "$REPO_REF" == */ ]] \
   || [[ "$REPO_REF" == *//* ]]; then
  echo "error: invalid REPO_REF '$REPO_REF'" >&2
  exit 1
fi
case "$REPO_URL" in
  -*|"") echo "error: invalid REPO_URL '$REPO_URL'" >&2; exit 1 ;;
esac
case "$SKILLS_DIR" in
  /) echo "error: SKILLS_DIR must not be /" >&2; exit 1 ;;
esac

command -v git >/dev/null || { echo "error: git is required" >&2; exit 1; }
mkdir -p "$SKILLS_DIR"
# Canonicalise so the containment check below cannot be fooled by
# symlinks or '..' inside SKILLS_DIR itself.
SKILLS_DIR="$(cd "$SKILLS_DIR" && pwd -P)"
DEST="$SKILLS_DIR/$SKILL_NAME"
case "$DEST" in
  "$SKILLS_DIR"/*) ;;
  *) echo "error: destination $DEST escapes $SKILLS_DIR" >&2; exit 1 ;;
esac
# A pre-existing symlink at DEST could point outside SKILLS_DIR.
if [ -L "$DEST" ]; then
  echo "error: $DEST is a symlink; refusing to install through it" >&2
  exit 1
fi

fetch_ref() {
  # Fetch exactly the pinned ref (branch, tag or SHA), shallow.
  git -C "$DEST" fetch --depth 1 origin "$REPO_REF"
}

if [ -d "$DEST/.git" ]; then
  if [ -n "$(git -C "$DEST" status --porcelain)" ]; then
    echo "error: $DEST has local changes; commit/stash or remove it first" >&2
    exit 1
  fi
  echo "Updating existing install: $DEST (ref: $REPO_REF)"
  # Point origin at the requested repo in case REPO_URL changed.
  git -C "$DEST" remote set-url origin "$REPO_URL" 2>/dev/null \
    || git -C "$DEST" remote add origin "$REPO_URL"
  fetch_ref
  git -C "$DEST" checkout -q --detach FETCH_HEAD
else
  [ -e "$DEST" ] && { echo "error: $DEST exists and is not a git checkout; move it away first" >&2; exit 1; }
  echo "Installing re-apk-audit skill -> $DEST (ref: $REPO_REF)"
  mkdir -p "$DEST"
  # On any failure below, remove the partial checkout we just created
  # (DEST is validated above to be inside SKILLS_DIR).
  if ! { git -C "$DEST" init -q \
      && git -C "$DEST" remote add origin "$REPO_URL" \
      && fetch_ref \
      && git -C "$DEST" checkout -q --detach FETCH_HEAD; }; then
    rm -rf "$DEST"
    echo "error: install failed (repo: $REPO_URL, ref: $REPO_REF); partial checkout removed" >&2
    exit 1
  fi
fi

[ -f "$DEST/SKILL.md" ] || { echo "error: SKILL.md missing in $DEST" >&2; exit 1; }
echo "OK: skill installed at $DEST @ $(git -C "$DEST" rev-parse --short HEAD) (ref: $REPO_REF)"
echo "Try: python3 $DEST/scripts/inspect_apk.py <app.apk>"
