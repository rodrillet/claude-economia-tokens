<p align="center">
  <img src="assets/banner.png" alt="claude-economia-tokens: gaste menos do limite do Claude Code" width="100%">
</p>

# claude-economia-tokens

Regras, uma skill e dois hooks para o **Claude Code** gastar menos do limite de uso. Instala com um comando, não muda o seu jeito de trabalhar e sai com outro comando.

*[English summary below.](#english)*

## Por que o limite acaba rápido

A cada mensagem, o Claude Code reenvia o contexto inteiro da sessão: arquivos lidos, saídas de comando, respostas anteriores. Um pedido seu vira, em média, mais de uma dezena de requisições, e cada uma carrega tudo o que veio antes. Sessão longa é o maior ralo, seguida de leitura de arquivo inteiro, log despejado na tela e subagente sem necessidade.

Este pacote ataca isso em três frentes:

1. **Regras fixas** no `~/.claude/CLAUDE.md`: ler só o trecho necessário, não repetir verificação, não fazer polling, subagente só quando compensa, resposta final curta.
2. **Skill `/economia-tokens`**: ao terminar uma tarefa, grava um handoff curto do estado real e você abre uma sessão limpa com `/clear` sem perder o fio.
3. **Hooks que avisam na hora certa**: quando a sessão fica cara, o Claude sugere o handoff; ao abrir uma sessão nova, ele avisa que existe um handoff recente daquele projeto.

## Resultado medido

Medi nos meus próprios transcripts com o script que vem no pacote ([`tools/medir-gasto.py`](tools/medir-gasto.py)), comparando quatro semanas antes da instalação com os dois primeiros dias depois:

| | antes (897 sessões) | depois (53 sessões) | |
| --- | ---: | ---: | ---: |
| Contexto médio por requisição | 395k tokens | 216k tokens | **−45%** |
| Tokens por pedido | 5,50 M | 4,24 M | **−23%** |
| Pedidos por sessão | 5,6 | 8,9 | +59% |
| Tokens por sessão | 30,7 M | 37,8 M | +23% |

Cada requisição ficou quase pela metade e cada pedido saiu cerca de um quarto mais barato. As sessões ficaram mais longas porque o trabalho rendeu mais por sessão, então o total por sessão subiu. A amostra do "depois" ainda é curta e o tipo de trabalho muda de semana para semana: trate os números como indício, não como promessa.

Um amigo instalou e relatou queda grande no consumo do limite (sem números medidos ainda). Meça o seu e conte numa [issue](../../issues): é assim que este pacote melhora.

## Instalar

Requisitos: Claude Code, `python3` e `git`. Funciona no macOS e no Linux (no Windows, pelo WSL).

```sh
curl -fsSL https://raw.githubusercontent.com/rodrillet/claude-economia-tokens/main/install.sh | sh
```

Depois, abra uma sessão nova do Claude Code. Para conferir, digite `/economia-tokens`: a skill deve aparecer.

O instalador:

- faz backup com data de tudo o que altera (`~/.claude/CLAUDE.md.bak-…`, `~/.claude/settings.json.bak-…`);
- acrescenta as regras ao `CLAUDE.md` uma única vez, entre marcadores;
- mescla o `settings.json` sem apagar nem sobrescrever o que você já tem;
- pode rodar de novo para atualizar.

Prefere ler antes de rodar? Clone e execute localmente:

```sh
git clone https://github.com/rodrillet/claude-economia-tokens && cd claude-economia-tokens && ./install.sh
```

## Uso no dia a dia

| Quando | O que fazer |
| --- | --- |
| Terminou uma tarefa ou mudou de assunto | `/economia-tokens` grava o handoff em `~/.claude/handoffs/`. Rode `/clear` e, na sessão limpa, mande `retome de <caminho>`. |
| A tarefa continua, mas a sessão pesou | `/compact <foco>`, nomeando o que precisa sobreviver. |
| Apareceu o aviso "Sessão cara" | É o hook: a sessão passou de ~120k tokens de contexto ou de 60 pedidos. Siga uma das linhas acima. |
| Abriu sessão nova num projeto | Se houver handoff dos últimos 3 dias, o Claude avisa e oferece retomar. |
| Quer saber quanto está gastando | `/economia-tokens auditoria`, ou rode o script de medição abaixo. |

## O que é instalado

| Arquivo no repositório | Vai para | O que faz |
| --- | --- | --- |
| `claude/CLAUDE-economia.md` | bloco em `~/.claude/CLAUDE.md` | As regras curtas carregadas em toda sessão. |
| `claude/skills/economia-tokens/SKILL.md` | `~/.claude/skills/economia-tokens/` | A skill: handoff (padrão), compactar ou auditar o gasto. |
| `tools/medir-gasto.py` | `~/.claude/skills/economia-tokens/` | Compara o gasto antes e depois de uma data, lendo só os transcripts locais. |
| `claude/hooks/economia-tokens.py` | `~/.claude/hooks/` | `SessionStart` avisa handoff recente; `UserPromptSubmit` sugere handoff quando a sessão fica cara (no máximo a cada 12 pedidos). Falha em silêncio e nunca bloqueia. |
| `claude/settings-economia.json` | mesclado em `~/.claude/settings.json` | Registra os hooks e define `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE=50` (compacta em 50% em vez de esperar o contexto lotar), se você ainda não tiver um valor. |

Nada sai do seu computador: os hooks e o script só leem arquivos locais e não fazem chamadas de rede.

## Medir o seu ganho

Use a data (e, se quiser, a hora) em que instalou:

```sh
python3 ~/.claude/skills/economia-tokens/medir-gasto.py 2026-12-03T11:00 --dias 30
```

Os dois números que importam são o **contexto médio por requisição** e os **tokens por pedido**. Deixe passar pelo menos uma semana de uso antes de comparar.

## Ajustar

- **Limites do aviso:** no topo de `~/.claude/hooks/economia-tokens.py` ficam `CTX_LIMIT` (120.000 tokens), `TURN_LIMIT` (60 pedidos) e `REMIND_EVERY` (12 pedidos entre avisos).
- **Autocompact:** troque `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE` no `env` do `~/.claude/settings.json`.
- **Regras:** edite o bloco entre `<!-- economia-tokens -->` no `~/.claude/CLAUDE.md`. Elas estão em português; o Claude segue igual se você traduzir.
- **Plugins e MCPs pesados:** cada um soma ferramentas ao contexto de toda sessão. Desligue no global e religue só no projeto que usa (`.claude/settings.local.json`). `/context` mostra quanto cada um ocupa.

## Extras opcionais

**git-guard.** Hook `PreToolUse` que impõe um fluxo de Git sem depender da memória do modelo: bloqueia worktree e push direto na main/master, exige commit em Conventional Commits com corpo e PR com `## Resumo`, `## Mudanças`, `## Como testar` e referência a uma issue; criar branch pede sua confirmação. Não economiza token, é disciplina de repositório, por isso não vem por padrão:

```sh
curl -fsSL https://raw.githubusercontent.com/rodrillet/claude-economia-tokens/main/install.sh | sh -s -- --com-git-guard
```

**Proxy Caveman.** Quem usa o proxy [Caveman](https://github.com/JuliusBrussee/caveman) para comprimir o contexto pode usar `caveman/keep-proxy.sh` como supervisor: ele sobe o proxy com `CAVEMAN_MODE=compress`, sem o qual o proxy só registra e não comprime nada. Copie para `~/.caveman/supervisor/` e reinicie o proxy com as sessões fechadas.

## Desinstalar

```sh
curl -fsSL https://raw.githubusercontent.com/rodrillet/claude-economia-tokens/main/install.sh | sh -s -- --desinstalar
```

Remove skill, hooks, registros no `settings.json` e blocos do `CLAUDE.md`. Mantém seus handoffs e os backups.

## Próximos passos e como contribuir

O pacote está validado no meu uso e no de um amigo, e ainda tem espaço para crescer. Ideias abertas:

- versão em inglês das regras e da skill;
- limites do aviso ajustados pelo tamanho da janela de contexto do modelo em uso;
- relatório de medição por projeto e por tipo de tarefa;
- instalador para PowerShell (Windows sem WSL).

Abra uma [issue](../../issues) com o seu resultado do `medir-gasto.py`, um ralo de token que o pacote não pega ou uma ideia. PRs são bem-vindos.

## English

**claude-economia-tokens** is a small set of rules, one skill and two hooks that make Claude Code burn less of your usage limit. Every message re-sends the whole session context, so long sessions are the main cost. The rules enforce surgical reads and no polling, the `/economia-tokens` skill writes a short handoff so you can `/clear` and resume in a fresh session, and the hooks nudge you when a session gets expensive and point to a recent handoff when you start a new one.

Install with `curl -fsSL https://raw.githubusercontent.com/rodrillet/claude-economia-tokens/main/install.sh | sh` (needs `python3` and `git`; macOS or Linux). Uninstall with the same command plus `-s -- --desinstalar`. On the author's machine, average context per request dropped 45% and tokens per prompt dropped 23% (897 sessions before vs. 53 after; short sample). The rules and messages are in Brazilian Portuguese; Claude follows them just as well, and an English version is on the roadmap.

## Licença

[MIT](LICENSE)
