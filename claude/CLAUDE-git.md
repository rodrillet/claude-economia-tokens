## Git e GitHub (o hook git-guard bloqueia o que fugir disto)
- Nunca crie worktree: trabalhe no checkout do repositório.
- Branch nova só com acordo explícito do usuário: proponha o nome (`<tipo>/<assunto-curto>`) e espere o ok.
- Toda mudança vira commit + PR no repositório em que se está trabalhando; nunca push na main/master.
- Commit em Conventional Commits: `<tipo>(<escopo>): <resumo>` com até 72 caracteres, linha em branco e corpo dizendo o que mudou e por quê.
- PR com título no mesmo padrão e corpo com `## Resumo`, `## Mudanças`, `## Como testar` e `Closes #N` (ou `Sem issue: <motivo>`).
- Issues guardam o progresso: antes de trabalho não trivial, procure (`gh issue list --search`) ou crie a issue; bug ou pendência achada fora do escopo vira issue em vez de desvio; comente avanços relevantes e feche pelo PR.
