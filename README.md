# claude-economia-tokens

Configuração para gastar menos do limite de uso do Claude Code. A maior parte do gasto vem de sessões longas: cada turno reenvia o contexto inteiro. Este repositório ataca isso com regras fixas, uma skill de handoff e hooks que avisam na hora certa.

## Conteúdo

| Arquivo | Vai para | O que faz |
| --- | --- | --- |
| `claude/CLAUDE-economia.md` | bloco em `~/.claude/CLAUDE.md` | Regras curtas carregadas em toda sessão: leitura cirúrgica, sem polling, subagentes só com motivo, handoff ao fim da tarefa. |
| `claude/skills/economia-tokens/SKILL.md` | `~/.claude/skills/economia-tokens/` | `/economia-tokens`: grava handoff em `~/.claude/handoffs/`, sugere `/compact` ou audita o gasto. |
| `claude/hooks/economia-tokens.py` | `~/.claude/hooks/` | SessionStart avisa handoff recente do projeto; UserPromptSubmit sugere handoff + `/clear` com contexto ≥ 120k tokens ou ≥ 60 turnos (a cada 12 turnos). Falha em silêncio, nunca bloqueia. |
| `claude/settings-economia.json` | mesclado em `~/.claude/settings.json` | Autocompact em 50%, plugins pesados desligados no global (religue por projeto em `.claude/settings.local.json`) e registro dos hooks. |
| `caveman/keep-proxy.sh` | `~/.caveman/supervisor/` | Supervisor do proxy Caveman com `CAVEMAN_MODE=compress` e `CAVEMAN_CCR_MAX_BYTES=1GB`. Sem o modo explícito o proxy sobe em `record` e não comprime nada. |

## Instalar

```sh
./install.sh
```

O instalador copia os arquivos, acrescenta o bloco ao `CLAUDE.md` uma única vez e mescla o `settings.json` sem apagar o que já existe. Antes de alterar, faz backup com data. O supervisor do Caveman não é instalado automaticamente: copie `caveman/keep-proxy.sh` para `~/.caveman/supervisor/` e reinicie o proxy com as sessões fechadas.

## Conferir

- `caveman tools stats`: "Input reduction estimate" acima de 0%.
- `~/.caveman/run/8787.json`: `"mode": "compress"`.
- `caveman learn`: principais ralos de token.

## O que continua manual

Hook não executa `/clear`: quando o lembrete aparecer, rode `/economia-tokens` e depois `/clear`. Prefira Opus para implementar e evite modelos mais caros em tarefa comum. Times de agentes custam de 3 a 10 vezes mais.

Referência consultada: [soumatheusgomes/vibe-coding-toolkit](https://github.com/soumatheusgomes/vibe-coding-toolkit) (modelo de handoff e regra de custo de multiagentes).
