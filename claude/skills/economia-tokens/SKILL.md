---
name: economia-tokens
description: Encerrar ou enxugar uma sessão para poupar o limite de uso. Use quando a tarefa terminar, o assunto mudar, a sessão ficar longa ou o usuário pedir para economizar tokens, fazer handoff, limpar ou compactar o contexto, ou conferir o gasto (/economia-tokens).
---

# Economia de tokens

Cada turno reenvia o contexto inteiro, então sessão longa é o maior gasto. Escolha o modo pelo pedido; sem pedido explícito, use **handoff**.

## Handoff (padrão)

1. Confira o estado real: `git status --short`, branch e o que rodou de verificação. Não presuma árvore limpa.
2. Escreva `~/.claude/handoffs/<projeto>-<AAAA-MM-DD>-<assunto>.md` (`<projeto>` = nome da pasta do projeto em minúsculas, com hífens no lugar de espaços e símbolos; o hook de início de sessão procura por esse prefixo), curto, sem segredos nem logs:
   - Objetivo e critério de pronto
   - Estado conferido (data, branch, mudanças locais)
   - Feito (arquivos e decisões)
   - Evidência (comandos e resultados; o que falhou ou não rodou)
   - Próximo passo mínimo, bloqueios e riscos
   - Recursos abertos (processos, portas, worktrees) e limpeza pendente
3. Decisão durável vai para a memória ou a documentação do projeto, não só para o handoff.
4. Responda só com o caminho do arquivo e esta instrução para o usuário: rodar `/clear` e, na sessão limpa, mandar `retome de <caminho>`.

Ao retomar: leia o handoff, reconfira arquivos, git e recursos vivos. O handoff é contexto, não prova de que algo ainda passa.

## Compactar (quando a tarefa continua)

Sugira `/compact <foco>` nomeando o que precisa sobreviver: objetivo, arquivos em jogo, decisões e próximo passo.

## Auditoria (quando pedirem para conferir o gasto)

- `/context` mostra o que ocupa o contexto agora (arquivos, ferramentas, MCPs, memória).
- `python3 ~/.claude/skills/economia-tokens/medir-gasto.py <data-da-instalação>` compara o gasto antes e depois, lendo só os transcripts locais.
- Com o proxy Caveman: `caveman tools stats` ("Input reduction estimate" acima de 0%), `~/.caveman/run/8787.json` com `mode` `compress` e `caveman learn` para os principais ralos.
- Relate os números observados. Não invente porcentagem de economia, e lembre que, na assinatura, o valor em dólar é só equivalente de API.
