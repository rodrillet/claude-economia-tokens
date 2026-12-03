#!/usr/bin/env python3
"""Token-saving hooks: SessionStart flags recent handoffs; UserPromptSubmit nudges
handoff + /clear when a session gets expensive. Fails open (never blocks)."""
import json, os, re, sys, time, glob

HOME = os.path.expanduser("~")
STATE_DIR = os.path.join(HOME, ".claude", "hooks", ".economia-state")
HANDOFFS = os.path.join(HOME, ".claude", "handoffs")
CTX_LIMIT = 120_000      # tokens in the last request's context
TURN_LIMIT = 60          # user prompts in this session
REMIND_EVERY = 12        # prompts between reminders


def slug(path):
    return re.sub(r"[^a-z0-9]+", "-", os.path.basename(path.rstrip("/")).lower()).strip("-")


def emit(event, text):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}))


def last_context(transcript):
    """Context size of the latest assistant turn, reading only the file tail."""
    try:
        with open(transcript, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 2_000_000))
            lines = f.read().decode("utf-8", "ignore").splitlines()
    except OSError:
        return 0
    for line in reversed(lines):
        if '"usage"' not in line:
            continue
        try:
            u = json.loads(line).get("message", {}).get("usage") or {}
        except ValueError:
            continue
        total = sum(u.get(k, 0) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
        if total:
            return total
    return 0


def session_start(data):
    if data.get("source") not in ("startup", "clear"):
        return
    project = slug(data.get("cwd") or os.getcwd())
    cutoff = time.time() - 3 * 86400
    files = sorted(
        (p for p in glob.glob(os.path.join(HANDOFFS, project + "-*.md")) if os.path.getmtime(p) > cutoff),
        key=os.path.getmtime, reverse=True,
    )
    if files:
        emit("SessionStart", f"[economia-tokens] Handoff recente deste projeto: {files[0]}. "
             "Na primeira resposta, mencione-o em uma linha e ofereça retomar; só leia o arquivo se o usuário aceitar.")


def prompt_submit(data):
    sid = re.sub(r"[^A-Za-z0-9-]", "", data.get("session_id", "")) or "unknown"
    os.makedirs(STATE_DIR, exist_ok=True)
    path = os.path.join(STATE_DIR, sid + ".json")
    try:
        state = json.load(open(path))
    except (OSError, ValueError):
        state = {"turns": 0, "last": 0}
    state["turns"] += 1
    ctx = last_context(data.get("transcript_path", ""))
    due = state["turns"] - state["last"] >= REMIND_EVERY
    if due and (ctx >= CTX_LIMIT or state["turns"] >= TURN_LIMIT):
        state["last"] = state["turns"]
        emit("UserPromptSubmit", f"[economia-tokens] Sessão cara: ~{ctx // 1000}k tokens de contexto, {state['turns']} turnos. "
             "Responda ao pedido normalmente. Se a tarefa atual terminou ou o assunto mudou, feche com uma linha sugerindo "
             "`/economia-tokens` (handoff) e depois `/clear`; se a tarefa continua, sugira `/compact <foco>`.")
    json.dump(state, open(path, "w"))
    # drop state of sessions idle for over a week
    for old in glob.glob(os.path.join(STATE_DIR, "*.json")):
        if os.path.getmtime(old) < time.time() - 7 * 86400:
            os.remove(old)


try:
    data = json.load(sys.stdin)
    {"SessionStart": session_start, "UserPromptSubmit": prompt_submit}.get(data.get("hook_event_name"), lambda d: None)(data)
except Exception:
    pass
