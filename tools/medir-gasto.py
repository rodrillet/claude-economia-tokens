#!/usr/bin/env python3
"""Compare Claude Code token usage before and after a date, from local transcripts.

    python3 medir-gasto.py 2026-12-03            # cut at that day, last 30 days before it
    python3 medir-gasto.py 2026-12-03T11:00 --dias 60

Reads only ~/.claude/projects/*/*.jsonl on this machine and prints aggregates.
Nothing leaves the computer. Counts main sessions (subagent transcripts are skipped).
"""
import argparse, datetime as dt, glob, json, os

TOKEN_KEYS = ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")


def parse_session(path):
    """(start, user prompts, [(context tokens, output tokens)]) for one transcript."""
    seen, reqs, prompts, start = set(), [], 0, None
    for line in open(path, errors="ignore"):
        if '"timestamp"' not in line:
            continue
        try:
            d = json.loads(line)
            t = dt.datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00")).astimezone().replace(tzinfo=None)
        except (ValueError, KeyError, TypeError):
            continue
        start = start or t
        m = d.get("message") or {}
        if d.get("type") == "user" and not d.get("isSidechain") and isinstance(m.get("content"), str):
            prompts += 1
        u = m.get("usage")
        if d.get("type") == "assistant" and u and m.get("id") not in seen:
            seen.add(m.get("id"))  # streamed replies repeat the same message id
            reqs.append((sum(u.get(k) or 0 for k in TOKEN_KEYS), u.get("output_tokens") or 0))
    return start, prompts, reqs


def summary(sessions):
    if not sessions:
        return None
    reqs = [r for s in sessions for r in s[2]]
    prompts = sum(s[1] for s in sessions)
    ctx = sum(c for c, _ in reqs)
    return {
        "sessões": len(sessions),
        "pedidos por sessão": f"{prompts / len(sessions):.1f}",
        "contexto médio por requisição": f"{ctx / len(reqs) / 1000:.0f}k",
        "tokens por pedido": f"{ctx / prompts / 1e6:.2f}M",
        "tokens por sessão": f"{ctx / len(sessions) / 1e6:.1f}M",
        "sessões que passaram de 120k": f"{100 * sum(max(c for c, _ in s[2]) > 120_000 for s in sessions) / len(sessions):.0f}%",
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("corte", help="data da instalação, AAAA-MM-DD ou AAAA-MM-DDTHH:MM (hora local)")
    ap.add_argument("--dias", type=int, default=30, help="janela antes do corte (padrão 30)")
    a = ap.parse_args()
    cut = dt.datetime.fromisoformat(a.corte)
    since = cut - dt.timedelta(days=a.dias)
    before, after = [], []
    for p in glob.glob(os.path.expanduser("~/.claude/projects/*/*.jsonl")):
        if os.path.getmtime(p) < since.timestamp():
            continue
        try:
            start, prompts, reqs = parse_session(p)
        except OSError:
            continue
        if start and start >= since and prompts and reqs:
            (before if start < cut else after).append((start, prompts, reqs))
    b, d = summary(before), summary(after)
    if not b or not d:
        print("Sem sessões suficientes dos dois lados do corte.")
        return
    width = max(map(len, b))
    print(f"{'':{width}}  {'antes':>10}  {'depois':>10}")
    for k in b:
        print(f"{k:{width}}  {b[k]:>10}  {d[k]:>10}")
    print("\nOlhe principalmente o contexto médio por requisição e os tokens por pedido.")
    print("Períodos curtos ou com tipos de trabalho diferentes distorcem a comparação.")


if __name__ == "__main__":
    main()
