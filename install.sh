#!/usr/bin/env bash
# Opportunity Scout installer.
#
#   bash install.sh [project-folder]          install into one project (default: the current folder)
#   bash install.sh --personal                install for all projects (~/.claude); scout/ goes in the current folder
#   bash install.sh --uninstall [project-folder]
#   bash install.sh --uninstall --personal
#
# Kit files (the opportunity-scout skill, the scout* commands, the scout-* agents) are replaced
# on every install, so running a newer kit updates it. A kit folder you changed is backed up
# first, to .claude/opportunity-scout-backup/. Your files are never overwritten: scout/team.md,
# scout/event.md, scout/runs/ and your own settings. An existing .claude/settings.json gets the
# permissions the scout needs added, with a backup (settings.json.bak).
# Uninstall removes only the kit files and the permissions the installer added (rules you had
# before stay); scout/ is left alone.
# Works with bash 3.2+ (macOS) and needs no internet.
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RULES='["WebSearch", "WebFetch", "Bash(python3 .claude/skills/opportunity-scout/scripts/*)", "Edit(./scout/**)"]'

say()  { printf '%s\n' "$*"; }
fail() { printf 'Error: %s\n' "$*" >&2; exit 2; }

usage() { sed -n '2,15p' "$0" | sed 's/^# \{0,1\}//'; }

[ -f "$SRC/.claude/skills/opportunity-scout/SKILL.md" ] || fail "this script must stay inside the unzipped kit folder (could not find .claude/skills/opportunity-scout)."

# Names the kit owns, read from the kit itself (nothing else is ever touched).
kit_skills() { (cd "$SRC/.claude/skills" && for d in */; do printf '%s\n' "${d%/}"; done); }
kit_agents() { (cd "$SRC/.claude/agents" && for f in scout-*.md; do printf '%s\n' "$f"; done); }

BACKUP=""
backup_if_changed() { # src dst : keep a copy of dst if it differs from the kit (your own edits or files)
  local src="$1" dst="$2" rel
  [ -d "$dst" ] || return 0
  diff -rq -x __pycache__ -x '*.pyc' -x .DS_Store "$src" "$dst" >/dev/null 2>&1 && return 0
  [ -n "$BACKUP" ] || BACKUP="$(dirname "$(dirname "$dst")")/opportunity-scout-backup/$(date +%Y%m%d-%H%M%S)"
  rel="$(basename "$(dirname "$dst")")/$(basename "$dst")"
  mkdir -p "$BACKUP/$(dirname "$rel")"
  cp -Rp "$dst" "$BACKUP/$rel"
  say "  $rel differed from this kit (an older version or your own edits); the old copy is in $BACKUP/$rel"
}

backup_file() { # src dst : the same for one agent file
  local src="$1" dst="$2"
  [ -f "$dst" ] || return 0
  cmp -s "$src" "$dst" && return 0
  [ -n "$BACKUP" ] || BACKUP="$(dirname "$(dirname "$dst")")/opportunity-scout-backup/$(date +%Y%m%d-%H%M%S)"
  mkdir -p "$BACKUP/agents"
  cp -p "$dst" "$BACKUP/agents/"
  say "  agents/$(basename "$dst") differed from this kit; the old copy is in $BACKUP/agents/"
}

copy_dir() { # src dst : replace dst with a clean copy of src, without caches
  local src="$1" dst="$2"
  backup_if_changed "$src" "$dst"
  rm -rf "$dst"
  mkdir -p "$dst"
  (cd "$src" && find . -type f ! -path '*/__pycache__/*' ! -name '*.pyc' ! -name '.DS_Store' -print0) |
    while IFS= read -r -d '' f; do
      mkdir -p "$dst/$(dirname "$f")"
      cp -p "$src/$f" "$dst/$f"
    done
}

install_kit() { # base (.claude folder)
  local base="$1" n
  mkdir -p "$base/skills" "$base/agents"
  while IFS= read -r n; do copy_dir "$SRC/.claude/skills/$n" "$base/skills/$n"; done < <(kit_skills)
  while IFS= read -r n; do backup_file "$SRC/.claude/agents/$n" "$base/agents/$n"; cp -p "$SRC/.claude/agents/$n" "$base/agents/$n"; done < <(kit_agents)
}

remove_kit() { # base
  local base="$1" n
  while IFS= read -r n; do [ -n "$n" ] && backup_if_changed "$SRC/.claude/skills/$n" "$base/skills/$n" && rm -rf "${base:?}/skills/$n"; done < <(kit_skills)
  while IFS= read -r n; do [ -n "$n" ] && backup_file "$SRC/.claude/agents/$n" "$base/agents/$n" && rm -f "${base:?}/agents/$n"; done < <(kit_agents)
  rmdir "$base/skills" "$base/agents" 2>/dev/null || true
}

user_files() { # project folder: scout/ notes, never overwritten
  local dest="$1" f
  mkdir -p "$dest/scout/runs"
  for f in team.md event.md; do
    if [ -e "$dest/scout/$f" ]; then say "  kept your scout/$f"; else cp -p "$SRC/scout/$f" "$dest/scout/$f"; fi
  done
}

settings() { # add|remove  settings.json path
  local mode="$1" file="$2"
  if ! command -v python3 >/dev/null 2>&1; then
    [ "$mode" = add ] && [ ! -e "$file" ] && { mkdir -p "$(dirname "$file")"; cp -p "$SRC/.claude/settings.json" "$file"; return; }
    say "  python3 not found: add or remove these in $file -> permissions.allow by hand: $RULES"
    return
  fi
  python3 - "$mode" "$file" "$RULES" <<'PY'
import json, os, shutil, sys
mode, path, rules = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
# The installer remembers which rules it added, so uninstall never removes a rule you had before.
marker = os.path.join(os.path.dirname(path), "opportunity-scout-installed.json")


def save(data, backup):
    if backup and os.path.exists(path):
        shutil.copy2(path, path + backup)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
        f.write("\n")


def read_marker():
    try:
        with open(marker) as f:
            m = json.load(f)
        return [r for r in m.get("added_rules", []) if isinstance(r, str)] if isinstance(m, dict) else None
    except (OSError, ValueError):
        return None


if not os.path.exists(path):
    if mode == "add":
        os.makedirs(os.path.dirname(path), exist_ok=True)
        save({"permissions": {"allow": rules}}, None)
        with open(marker, "w") as f:
            json.dump({"added_rules": rules}, f, indent=2)
        print("  added .claude/settings.json with the scout's permissions")
    sys.exit(0)
try:
    with open(path) as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("unexpected layout")
    allow = data.setdefault("permissions", {}).setdefault("allow", [])
    if not isinstance(allow, list):
        raise ValueError("unexpected layout")
except Exception as e:
    print(f"  could not read {path} ({e}); left it unchanged. Add or remove by hand in permissions.allow: {json.dumps(rules)}")
    sys.exit(0)

if mode == "add":
    added = [r for r in rules if r not in allow]
    if added:
        data["permissions"]["allow"] = allow + added
        save(data, ".bak")
        print("  added the scout's permissions in .claude/settings.json (backup: settings.json.bak)")
    else:
        print("  settings already include the scout's permissions")
    before = read_marker() or []
    with open(marker, "w") as f:
        json.dump({"added_rules": before + [r for r in added if r not in before]}, f, indent=2)
    sys.exit(0)

ours = read_marker()
kept = []
if ours is None:  # installed by an older kit: only remove the rules that are clearly the scout's own
    ours = [r for r in rules if "scout" in r]
    kept = [r for r in rules if r not in ours and r in allow]
new = [r for r in allow if r not in ours]
if new != allow:
    data["permissions"]["allow"] = new
    save(data, ".before-uninstall.bak")
    print("  removed the scout's permissions from .claude/settings.json (backup: settings.json.before-uninstall.bak)")
else:
    print("  settings already free of the scout's permissions")
if kept:
    print("  kept " + ", ".join(kept) + " (they may be your own; remove them by hand if not)")
if os.path.exists(marker):
    os.remove(marker)
PY
}

check_python() {
  if ! command -v python3 >/dev/null 2>&1; then
    say "Warning: python3 was not found. Install Python 3.8 or newer, or the scout can only score by hand."
  elif ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)'; then
    say "Warning: $(python3 --version 2>&1) is too old; the scripts need Python 3.8 or newer."
  fi
}

project_dir() { # resolve and guard a project folder (created for an install, never for an uninstall)
  local d="${1:-.}"
  if [ ! -d "$d" ]; then
    [ "$UNINSTALL" = 1 ] && fail "folder not found: $d"
    mkdir -p "$d"
    say "Created the new folder $d" >&2
  fi
  d="$(cd "$d" && pwd)"
  [ "$d" = "$SRC" ] && fail "that is the kit folder itself. Give the path of your project, e.g.: bash install.sh ~/code/my-project"
  [ "$d" = "$HOME" ] && fail "that is your home folder. For all projects use: bash install.sh --personal (run it from a project folder)"
  printf '%s' "$d"
}

UNINSTALL=0; PERSONAL=0; TARGET=""
for a in "$@"; do
  case "$a" in
    --uninstall) UNINSTALL=1 ;;
    --personal) PERSONAL=1 ;;
    -h|--help) usage; exit 0 ;;
    -*) fail "unknown option $a (see: bash install.sh --help)" ;;
    *) [ -z "$TARGET" ] || fail "give one project folder only"; TARGET="$a" ;;
  esac
done
[ "$PERSONAL" = 1 ] && [ -n "$TARGET" ] && fail "--personal installs to ~/.claude; run it from your project folder without a path"

if [ "$UNINSTALL" = 1 ]; then
  if [ "$PERSONAL" = 1 ]; then
    remove_kit "$HOME/.claude"
    say "Removed Opportunity Scout from ~/.claude. If you added its allow rule to ~/.claude/settings.json, remove it there."
  else
    DEST="$(project_dir "$TARGET")"
    remove_kit "$DEST/.claude"
    settings remove "$DEST/.claude/settings.json"
    say "Removed Opportunity Scout from $DEST/.claude. Your scout/ folder (notes and results) was kept."
  fi
  exit 0
fi

if [ "$PERSONAL" = 1 ]; then
  DEST="$(pwd)"
  [ "$DEST" = "$SRC" ] && fail "run --personal from your project folder, not from the kit folder"
  say "Installing Opportunity Scout for all projects (~/.claude) ..."
  install_kit "$HOME/.claude"
  user_files "$DEST"
  check_python
  say ""
  say "Done. Skills and agents are in ~/.claude; your notes and results go in $DEST/scout."
  say "To stop a permission prompt on every script call, add these to ~/.claude/settings.json -> permissions.allow:"
  say "  \"WebSearch\", \"WebFetch\", \"Bash(python3 $HOME/.claude/skills/opportunity-scout/scripts/*)\", \"Edit(./scout/**)\""
else
  DEST="$(project_dir "$TARGET")"
  say "Installing Opportunity Scout into $DEST ..."
  install_kit "$DEST/.claude"
  user_files "$DEST"
  settings add "$DEST/.claude/settings.json"
  check_python
  say ""
  say "Done."
fi
say "Next: open the project in Claude Code (type 'claude' there), accept the folder trust prompt,"
say "then type /scout-setup once, and then /scout \"your idea\". Check: /agents lists 7 scout-* agents."
