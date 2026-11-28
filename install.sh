#!/bin/sh
# Surgical pack & single-skill installer for https://github.com/mitchellbernstein/skills
# Examples:
#   curl -fsSL https://raw.githubusercontent.com/mitchellbernstein/skills/main/install.sh | sh -s -- pontus
#   curl -fsSL https://raw.githubusercontent.com/mitchellbernstein/skills/main/install.sh | sh -s -- bun-fast-ci instant-smooth-webapp
#   curl -fsSL https://raw.githubusercontent.com/mitchellbernstein/skills/main/install.sh | sh -s -- --agent codex astra
#   curl -fsSL https://raw.githubusercontent.com/mitchellbernstein/skills/main/install.sh | sh -s -- --list

set -eu

REPO_URL="${SKILLS_REPO_URL:-https://github.com/mitchellbernstein/skills.git}"
AGENT="agents"
DEST=""
LIST_ONLY=0
TARGETS=""

usage() {
  cat <<'EOF'
Usage: install.sh [options] <pack-or-skill> [<pack-or-skill> ...]

Packs:
  pontus      All 4 @pontusab Bun, fast CI, PageSpeed & smooth web app skills
  astra       All 3 OpenAI Astra autonomy/audit/delegation skills (Codex)
  shared      All canonical cross-harness skills in shared/
  cstack      All skills inside claude/cstack/skills/

Options:
  -a, --agent <name>   Target harness: agents (default: ~/.agents/skills),
                       claude (~/.claude/skills), codex (~/.codex/skills),
                       cursor (~/.cursor/skills), or antigravity-plugin
  -d, --dest <path>    Explicit destination directory (overrides --agent)
  -l, --list           List available packs and individual skills
  -h, --help           Show this help
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    -a|--agent)
      AGENT="$2"
      shift 2
      ;;
    -d|--dest)
      DEST="$2"
      shift 2
      ;;
    -l|--list)
      LIST_ONLY=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      TARGETS="$TARGETS $1"
      shift
      ;;
  esac
done

if [ "$LIST_ONLY" -eq 0 ] && [ -z "$TARGETS" ]; then
  usage
  exit 1
fi

if [ -z "$DEST" ]; then
  case "$AGENT" in
    agents|antigravity) DEST="${HOME}/.agents/skills" ;;
    claude|claude-code) DEST="${HOME}/.claude/skills" ;;
    codex)              DEST="${CODEX_HOME:-${HOME}/.codex}/skills" ;;
    cursor)             DEST="${HOME}/.cursor/skills" ;;
    antigravity-plugin) DEST="${HOME}/.gemini/config/plugins" ;;
    *)
      echo "Unknown --agent '$AGENT' (expected: agents, claude, codex, cursor, antigravity-plugin)" >&2
      exit 1
      ;;
  esac
fi

TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/mb-skills.XXXXXX")"
cleanup() { rm -rf "$TMP_DIR"; }
trap cleanup EXIT INT TERM

git clone --quiet --depth 1 --filter=blob:none --sparse "$REPO_URL" "$TMP_DIR/repo"

if [ "$LIST_ONLY" -eq 1 ]; then
  git -C "$TMP_DIR/repo" sparse-checkout set pontus/skills shared codex claude/cstack/skills >/dev/null 2>&1
  echo "Packs:"
  echo "  pontus   (pontus-kickoff, bun-fast-ci, instant-smooth-webapp, nextjs-pagespeed)"
  echo "  astra    (astra-autonomy, astra-instruction-audit, astra-delegation)"
  echo "  shared   (delegate-to-agent, delegate-to-pi, audit-email-deliverability, record-browser-proof, setup-xai-twilio-cloudflare-sip)"
  echo "  cstack   (103 skills from claude/cstack)"
  echo ""
  echo "Individual skills (pontus):"
  for d in "$TMP_DIR/repo"/pontus/skills/*; do [ -f "$d/SKILL.md" ] && echo "  $(basename "$d")"; done
  echo ""
  echo "Individual skills (shared & codex):"
  for d in "$TMP_DIR/repo"/shared/* "$TMP_DIR/repo"/codex/astra-*; do [ -f "$d/SKILL.md" ] && echo "  $(basename "$d")"; done
  exit 0
fi

# Resolve targets to sparse-checkout paths so we only fetch requested blobs
SPARSE_PATHS=""
for t in $TARGETS; do
  case "$t" in
    pontus)
      SPARSE_PATHS="$SPARSE_PATHS pontus"
      ;;
    astra)
      SPARSE_PATHS="$SPARSE_PATHS codex/astra-autonomy codex/astra-instruction-audit codex/astra-delegation"
      ;;
    shared)
      SPARSE_PATHS="$SPARSE_PATHS shared"
      ;;
    cstack)
      SPARSE_PATHS="$SPARSE_PATHS claude/cstack"
      ;;
    pontus-kickoff|bun-fast-ci|instant-smooth-webapp|nextjs-pagespeed)
      SPARSE_PATHS="$SPARSE_PATHS pontus/skills/$t"
      ;;
    astra-*)
      SPARSE_PATHS="$SPARSE_PATHS codex/$t"
      ;;
    *)
      # Check tree index without downloading blobs
      if git -C "$TMP_DIR/repo" ls-tree -d HEAD "pontus/skills/$t" | grep -q .; then
        SPARSE_PATHS="$SPARSE_PATHS pontus/skills/$t"
      elif git -C "$TMP_DIR/repo" ls-tree -d HEAD "shared/$t" | grep -q .; then
        SPARSE_PATHS="$SPARSE_PATHS shared/$t"
      elif git -C "$TMP_DIR/repo" ls-tree -d HEAD "codex/$t" | grep -q .; then
        SPARSE_PATHS="$SPARSE_PATHS codex/$t"
      elif git -C "$TMP_DIR/repo" ls-tree -d HEAD "claude/cstack/skills/$t" | grep -q .; then
        SPARSE_PATHS="$SPARSE_PATHS claude/cstack/skills/$t"
      else
        echo "Error: unknown pack or skill '$t'. Run with --list to see available options." >&2
        exit 1
      fi
      ;;
  esac
done

# shellcheck disable=SC2086
git -C "$TMP_DIR/repo" sparse-checkout set $SPARSE_PATHS
mkdir -p "$DEST"

install_skill_dir() {
  src="$1"
  name="$(basename "$src")"
  rm -rf "${DEST:?}/$name"
  cp -R "$src" "$DEST/$name"
  echo "Installed skill: $name -> $DEST/$name"
}

for t in $TARGETS; do
  case "$t" in
    pontus)
      if [ "$AGENT" = "antigravity-plugin" ]; then
        rm -rf "$DEST/pontus"
        cp -R "$TMP_DIR/repo/pontus" "$DEST/pontus"
        echo "Installed Antigravity plugin: pontus -> $DEST/pontus"
      else
        for d in "$TMP_DIR/repo"/pontus/skills/*; do
          [ -f "$d/SKILL.md" ] && install_skill_dir "$d"
        done
      fi
      ;;
    astra)
      for s in astra-autonomy astra-instruction-audit astra-delegation; do
        install_skill_dir "$TMP_DIR/repo/codex/$s"
      done
      ;;
    shared)
      for d in "$TMP_DIR/repo"/shared/*; do
        [ -f "$d/SKILL.md" ] && install_skill_dir "$d"
      done
      ;;
    cstack)
      for d in "$TMP_DIR/repo"/claude/cstack/skills/*; do
        [ -f "$d/SKILL.md" ] && install_skill_dir "$d"
      done
      ;;
    *)
      for candidate in \
        "$TMP_DIR/repo/pontus/skills/$t" \
        "$TMP_DIR/repo/shared/$t" \
        "$TMP_DIR/repo/codex/$t" \
        "$TMP_DIR/repo/claude/cstack/skills/$t"; do
        if [ -f "$candidate/SKILL.md" ]; then
          install_skill_dir "$candidate"
          break
        fi
      done
      ;;
  esac
done
