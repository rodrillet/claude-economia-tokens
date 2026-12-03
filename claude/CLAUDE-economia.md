## Economia de tokens (vale em toda sessão)
- Cada turno reenvia o contexto inteiro: menos turnos e menos saída de ferramenta valem mais que respostas curtas.
- Leia cirúrgico: `rg`/grep antes de abrir; leia só a faixa de linhas necessária. Nunca despeje arquivo grande, log, lockfile, build ou diff inteiro: use `head`, `tail`, `--stat`, `--oneline`, `-q`.
- Não releia arquivo já lido ou editado, não repita verificação já feita, agrupe chamadas independentes num só turno.
- Subagente, time ou workflow custa 3–10x: só para isolar saída ruidosa, paralelismo real ou especialização. Lookup de arquivo conhecido você faz direto.
- Sem polling: rode em background e espere a notificação; nada de checagem em loop curto.
- Não reimprima código, diff ou plano que o usuário já vê; final de tarefa em poucas linhas.
- Biblioteca desconhecida: consulte a documentação uma vez em vez de tentativa e erro.
- Tarefa concluída, assunto novo ou sessão longa (muitos turnos ou contexto acima de ~40%): sugira a skill `economia-tokens` (handoff + `/clear`).
