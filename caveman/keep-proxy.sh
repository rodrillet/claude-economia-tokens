#!/bin/zsh
# Keeps caveman-proxy listening on 127.0.0.1:8787 (Claude Code/Codex route through it).
export CAVEMAN_CCR_MAX_BYTES=1073741824
export CAVEMAN_MODE=compress
while true; do
  if ! /usr/sbin/lsof -nP -iTCP:8787 -sTCP:LISTEN -t >/dev/null 2>&1; then
    "$HOME/.caveman/bin/caveman-proxy" >>"$HOME/.caveman/supervisor/proxy.out" 2>&1
  fi
  sleep 5
done
