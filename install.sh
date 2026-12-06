#!/bin/sh
# claude-economia-tokens: install, update or remove the token-saving setup in ~/.claude.
#
#   curl -fsSL https://raw.githubusercontent.com/rodrillet/claude-economia-tokens/main/install.sh | sh
#   curl -fsSL .../install.sh | sh -s -- --com-git-guard     # also install the git workflow guard
#   curl -fsSL .../install.sh | sh -s -- --desinstalar       # remove everything it installed
#
# Every file it changes in ~/.claude is backed up first (*.bak-<date>). Running it again updates.
set -e
REPO=https://github.com/rodrillet/claude-economia-tokens
MODE=install GUARD=0
for a in "$@"; do
  case "$a" in
    --com-git-guard) GUARD=1 ;;
    --desinstalar) MODE=uninstall ;;
    *) echo "Opção desconhecida: $a (use --com-git-guard ou --desinstalar)" >&2; exit 1 ;;
  esac
done
command -v python3 >/dev/null || { echo "Precisa de python3 no PATH." >&2; exit 1; }

C="$HOME/.claude"; STAMP=$(date +%Y%m%d-%H%M%S)
SKILL="$C/skills/economia-tokens"
backup() { [ -f "$1" ] && cp "$1" "$1.bak-$STAMP" || true; }

if [ "$MODE" = uninstall ]; then
  backup "$C/settings.json"; backup "$C/CLAUDE.md"
  python3 - "$C" <<'PY'
import json, os, re, sys
c = sys.argv[1]
s = os.path.join(c, "settings.json")
if os.path.exists(s):
    d = json.load(open(s))
    for ev, groups in list(d.get("hooks", {}).items()):
        for g in groups:
            g["hooks"] = [h for h in g.get("hooks", []) if not re.search(r"(economia-tokens|git-guard)\.py", h.get("command", ""))]
        d["hooks"][ev] = [g for g in groups if g["hooks"]]
        if not d["hooks"][ev]:
            del d["hooks"][ev]
    json.dump(d, open(s, "w"), indent=2, ensure_ascii=False)
m = os.path.join(c, "CLAUDE.md")
if os.path.exists(m):
    t = open(m).read()
    t = re.sub(r"\n?<!-- (economia-tokens|git-workflow) -->.*?<!-- /\1 -->\n?", "\n", t, flags=re.S)
    open(m, "w").write(t)
PY
  rm -rf "$SKILL" "$C/hooks/.economia-state"
  rm -f "$C/hooks/economia-tokens.py" "$C/hooks/git-guard.py"
  echo "Removido. Handoffs em $C/handoffs e backups *.bak-$STAMP foram mantidos."
  echo "Se quiser, apague CLAUDE_AUTOCOMPACT_PCT_OVERRIDE do bloco env de $C/settings.json."
  exit 0
fi

# Piped through curl there is no checkout next to the script: fetch one.
DIR=$(cd "$(dirname "$0")" 2>/dev/null && pwd)
if [ ! -f "$DIR/claude/settings-economia.json" ]; then
  command -v git >/dev/null || { echo "Precisa de git para baixar o repositório." >&2; exit 1; }
  DIR=$(mktemp -d); trap 'rm -rf "$DIR"' EXIT
  git clone -q --depth 1 "$REPO" "$DIR"
fi
cd "$DIR"

mkdir -p "$C/hooks" "$SKILL" "$C/handoffs"
cp claude/skills/economia-tokens/SKILL.md tools/medir-gasto.py "$SKILL/"
cp claude/hooks/economia-tokens.py "$C/hooks/" && chmod +x "$C/hooks/economia-tokens.py"
PATCHES=claude/settings-economia.json
if [ "$GUARD" = 1 ]; then
  cp claude/hooks/git-guard.py "$C/hooks/" && chmod +x "$C/hooks/git-guard.py"
  PATCHES="$PATCHES claude/settings-git-guard.json"
fi

touch "$C/CLAUDE.md"; backup "$C/CLAUDE.md"
add_block() { # $1 marker, $2 heading, $3 file
  grep -q "^$2" "$C/CLAUDE.md" || printf '\n<!-- %s -->\n%s\n<!-- /%s -->\n' "$1" "$(cat "$3")" "$1" >> "$C/CLAUDE.md"
}
add_block economia-tokens '## Economia de tokens' claude/CLAUDE-economia.md
[ "$GUARD" = 1 ] && add_block git-workflow '## Git e GitHub' claude/CLAUDE-git.md

backup "$C/settings.json"
python3 - "$C/settings.json" $PATCHES <<'PY'
import json, os, re, sys
target = sys.argv[1]
d = json.load(open(target)) if os.path.exists(target) else {}
for p in sys.argv[2:]:
    patch = json.load(open(p))
    for k, v in patch.get("env", {}).items():
        d.setdefault("env", {}).setdefault(k, v)  # never override a value the user already set
    for ev, groups in patch.get("hooks", {}).items():
        arr = d.setdefault("hooks", {}).setdefault(ev, [])
        script = re.search(r"[\w-]+\.py", groups[0]["hooks"][0]["command"]).group()
        if not any(script in h.get("command", "") for g in arr for h in g.get("hooks", [])):
            arr.extend(groups)
json.dump(d, open(target, "w"), indent=2, ensure_ascii=False)
PY
echo "Instalado. Abra uma sessão nova do Claude Code e rode /economia-tokens quando terminar uma tarefa."
