#!/bin/sh
# Installs the token-saving setup into ~/.claude, backing up what it changes.
set -e
cd "$(dirname "$0")"
C="$HOME/.claude"; STAMP=$(date +%Y%m%d-%H%M%S)
mkdir -p "$C/hooks" "$C/skills/economia-tokens" "$C/handoffs"
cp claude/hooks/economia-tokens.py "$C/hooks/" && chmod +x "$C/hooks/economia-tokens.py"
cp claude/skills/economia-tokens/SKILL.md "$C/skills/economia-tokens/"

touch "$C/CLAUDE.md"
if ! grep -q '^## Economia de tokens' "$C/CLAUDE.md"; then
  cp "$C/CLAUDE.md" "$C/CLAUDE.md.bak-$STAMP"
  printf '\n<!-- economia-tokens -->\n%s\n<!-- /economia-tokens -->\n' "$(cat claude/CLAUDE-economia.md)" >> "$C/CLAUDE.md"
fi

[ -f "$C/settings.json" ] && cp "$C/settings.json" "$C/settings.json.bak-$STAMP"
/usr/bin/python3 - "$C/settings.json" claude/settings-economia.json <<'PY'
import json, os, sys
target, patch = sys.argv[1], json.load(open(sys.argv[2]))
d = json.load(open(target)) if os.path.exists(target) else {}
d.setdefault("env", {}).update(patch["env"])
for k, v in patch["enabledPlugins"].items():
    d.setdefault("enabledPlugins", {}).setdefault(k, v)
for ev, groups in patch["hooks"].items():
    arr = d.setdefault("hooks", {}).setdefault(ev, [])
    cmd = groups[0]["hooks"][0]["command"]
    if not any(cmd in h.get("command", "") for g in arr for h in g.get("hooks", [])):
        arr.extend(groups)
json.dump(d, open(target, "w"), indent=2, ensure_ascii=False)
PY
echo "Instalado. Abra uma sessão nova do Claude Code."
