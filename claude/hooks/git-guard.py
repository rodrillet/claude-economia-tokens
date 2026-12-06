#!/usr/bin/env python3
"""PreToolUse guard for git workflow rules. Deterministic: runs before every
matching tool call, independent of what the model remembers.

- Worktrees are never created (git, EnterWorktree, Agent isolation, orca).
- New branches require explicit user confirmation ("ask").
- No direct push to main/master: every change goes through a PR.
- Commits follow Conventional Commits and carry a body.
- PRs have the required sections and reference an issue.

Fails open on unexpected errors so a bug here never bricks the session.
"""
import json, os, re, shlex, subprocess, sys

TYPES = "feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert"
HEADER = re.compile(rf"^({TYPES})(\([a-z0-9._/-]+\))?!?: \S.{{0,70}}$")
TRAILER = re.compile(r"^[A-Za-z-]+: .+$")
PR_SECTIONS = ("## Resumo", "## Mudanças", "## Como testar")
ISSUE_REF = re.compile(r"(#\d+|issues/\d+|Sem issue:)", re.I)
GIT = r"\bgit(?:\s+-C\s+(?:\"[^\"]*\"|'[^']*'|\S+))?\s+"


def decide(decision, reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": decision,
        "permissionDecisionReason": reason,
    }}))
    sys.exit(0)


def deny(reason):
    decide("deny", "[git-guard] " + reason)


def heredoc_bodies(cmd):
    return [m.group(2) for m in re.finditer(r"<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n(.*?)\n\s*\1\b", cmd, re.S)]


def option_values(cmd, *names):
    """Values of the given options, tolerating shell syntax shlex cannot parse."""
    try:
        tokens = shlex.split(cmd, posix=True)
    except ValueError:
        tokens = []
    out = []
    for i, tok in enumerate(tokens):
        for name in names:
            if tok == name and i + 1 < len(tokens):
                out.append(tokens[i + 1])
            elif name.startswith("--") and tok.startswith(name + "="):
                out.append(tok[len(name) + 1:])
    return out


def read_file(path, cwd):
    try:
        with open(os.path.join(cwd, os.path.expanduser(path))) as f:
            return f.read()
    except OSError:
        return ""


def current_branch(cwd):
    try:
        return subprocess.run(["git", "-C", cwd, "branch", "--show-current"],
                              capture_output=True, text=True, timeout=3).stdout.strip()
    except Exception:
        return ""


def check_commit(cmd, cwd):
    if re.search(r"--no-edit\b", cmd) or re.search(r"--(fixup|squash)\b", cmd):
        return
    bodies = heredoc_bodies(cmd)
    if bodies:
        msg = bodies[0]
    else:
        parts = option_values(cmd, "-m", "--message")
        files = option_values(cmd, "-F", "--file")
        msg = "\n\n".join(parts) if parts else (read_file(files[0], cwd) if files else "")
    msg = msg.strip()
    if not msg:
        deny("Commit sem mensagem legível. Use git commit -m \"$(cat <<'EOF' ... EOF)\" com título e corpo.")
    lines = msg.splitlines()
    if not HEADER.match(lines[0].strip()):
        deny(f"Título fora do padrão Conventional Commits: '{lines[0][:80]}'. "
             f"Use '<tipo>(<escopo>): <resumo no imperativo>' com até 72 caracteres; tipos: {TYPES.replace('|', ', ')}.")
    body = [l for l in lines[1:] if l.strip() and not TRAILER.match(l.strip())]
    if len(lines) < 3 or lines[1].strip() or not body:
        deny("Commit sem corpo. Depois do título, deixe uma linha em branco e explique o que mudou e por quê.")


def check_push(cmd, cwd):
    seg = re.split(r"&&|\|\||;|\||\n", re.split(GIT + r"push\b", cmd, 1)[1])[0]
    if re.search(r"(^|[\s:+])(main|master)(\s|$)", seg):
        deny("Push direto para main/master não é permitido. Suba a branch da feature e abra um PR.")
    try:
        args = [a for a in shlex.split(seg) if not a.startswith("-")]
    except ValueError:
        args = []
    if len(args) < 2 and current_branch(cwd) in ("main", "master"):
        deny("Você está na main/master: push daqui iria direto para a branch principal. Use a branch da feature e um PR.")


def check_pr(cmd, cwd):
    if re.search(r"--fill(-first|-verbose)?\b", cmd):
        deny("PR com --fill não é permitido. Escreva --title e --body com as seções obrigatórias.")
    title = (option_values(cmd, "--title", "-t") or [""])[0]
    if not title:
        m = re.search(r"--title[ =](['\"])(.*?)\1", cmd)
        title = m.group(2) if m else ""
    if not HEADER.match(title.strip()):
        deny(f"Título do PR fora do padrão Conventional Commits: '{title[:80]}'.")
    text = cmd + "\n" + "\n".join(read_file(p, cwd) for p in option_values(cmd, "--body-file", "-F"))
    missing = [s for s in PR_SECTIONS if s not in text]
    if missing:
        deny("Descrição do PR incompleta. Seções obrigatórias: " + ", ".join(PR_SECTIONS) +
             f". Faltando: {', '.join(missing)}.")
    if not ISSUE_REF.search(text):
        deny("PR sem issue. Referencie com 'Closes #N' (ou 'Refs #N'); se não houver issue, crie uma "
             "com gh issue create ou justifique com 'Sem issue: <motivo>'.")


def check_bash(cmd, cwd):
    if re.search(GIT + r"worktree\s+add\b", cmd) or re.search(r"\borca\s+worktree\s+(create|add|new)\b", cmd):
        deny("Criar worktree é proibido nesta máquina. Trabalhe no checkout do repositório.")
    if (re.search(GIT + r"(checkout|switch)\s+(.*\s)?-(b|B|c|C)\b", cmd)
            or re.search(GIT + r"switch\s+(.*\s)?--create\b", cmd)
            or re.search(GIT + r"branch\s+(?!-)[^\s;&|]+", cmd)):
        decide("ask", "[git-guard] Criação de branch nova: só com acordo do usuário. Confirme se foi combinado.")
    if re.search(GIT + r"commit\b", cmd):
        check_commit(cmd, cwd)
    if re.search(GIT + r"push\b", cmd):
        check_push(cmd, cwd)
    if re.search(r"\bgh\s+pr\s+create\b", cmd):
        check_pr(cmd, cwd)


def main():
    data = json.load(sys.stdin)
    tool, inp = data.get("tool_name", ""), data.get("tool_input") or {}
    cwd = data.get("cwd") or os.getcwd()
    if tool == "EnterWorktree":
        deny("Criar worktree é proibido nesta máquina. Trabalhe no checkout do repositório.")
    if tool == "Agent" and inp.get("isolation") == "worktree":
        deny("Subagente com isolation: worktree é proibido. Rode o subagente sem isolamento.")
    if tool == "Bash":
        check_bash(inp.get("command", ""), cwd)


try:
    main()
except SystemExit:
    raise
except Exception:
    pass
