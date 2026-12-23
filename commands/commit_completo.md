---
description: Stage dos arquivos, gera descrição via /descricao_commit e faz o commit (com confirmação). Com '+ push', dispensa a confirmação e faz commit e push. Aborta se .alerta.txt estiver preenchido e staged.
---

Execute os passos abaixo, em ordem, sem pular etapas:

**Modo `+ push`:** vale somente quando o usuário escrever `+ push` na mensagem que aciona este comando. Nesse modo, a mensagem de commit gerada já está aceita: siga até o fim, com commit e push, sem pedir confirmação. A regra dura do `.alerta.txt` (passo 2) continua valendo e aborta tudo, inclusive o push. O `+ push` vale só para aquela execução e não faz parte da descrição do commit.

1. **Stage dos arquivos**
   - Rode `git status` para ver o que está modificado.
   - Rode `git add -A` (ou, se o usuário tiver indicado arquivos específicos na mensagem, use `git add <arquivos>`).

2. **Regra dura — `.alerta.txt` (obrigatória, não pular)**
   - Após o stage, verifique se `.alerta.txt` está no índice:
     - `git diff --staged --name-only -- .alerta.txt`
   - Se o arquivo **estiver no stage** e **preenchido** (conteúdo com texto além de espaços em branco / linhas vazias):
     - **Cancele imediatamente** o restante deste comando.
     - **Não** gere descrição, **não** peça confirmação e **não** execute `git commit`.
     - Notifique o usuário de forma explícita: o commit foi abortado porque `.alerta.txt` está preenchido e staged; esvazie o arquivo (ou retire-o do stage) e rode o comando de novo.
   - Se o arquivo não existir, estiver vazio/só whitespace, ou não estiver no stage: prossiga.

2.1. **Alerta — ocorrência de hotfix (não bloqueia)**
   - Só se aplica quando o repositório tem a pasta `docs/project_docs/ocorrencias/` e o branch atual (`git branch --show-current`) começa com `hotfix/`.
   - Procure o branch nas ocorrências, incluindo arquivos staged ainda não commitados:
     - `rg -lF "<branch>" docs/project_docs/ocorrencias/`
   - Sem resultado: avise o usuário de forma explícita, **antes** de mostrar a mensagem de commit: "Nenhuma ocorrência em `docs/project_docs/ocorrencias/` referencia `<branch>`. Todo hotfix deve ter ocorrência (convencoes.md seção 9). Use `/registrar-ocorrencia`." Depois prossiga normalmente.
   - Com resultado: liste os arquivos encontrados e o **Status** de cada um. Se o status for `Aberta`, lembre que causa raiz, correção, arquivos e rollback devem estar preenchidos antes do merge na `master`. Prossiga.

3. **Gerar a descrição do commit**
   - Siga exatamente as instruções do comando `/descricao_commit` (arquivo `~/CursorRulesSkills/commands/descricao_commit.md`) para gerar a descrição executiva com base no `git diff --staged` atual.
   - Não invente informação que não esteja no diff.

4. **Confirmação obrigatória (exceto no modo `+ push`)**
   - No modo `+ push`: mostre a mensagem completa, não pergunte nada e vá direto para o passo 5. Os itens abaixo valem só para o modo normal.
   - Mostre ao usuário a mensagem de commit completa (título + corpo) gerada no passo anterior.
   - Pergunte explicitamente: "Posso commitar com essa mensagem?"
   - **NÃO execute `git commit` até receber uma confirmação clara do usuário** (ex: "sim", "pode", "confirmado").
   - Se o usuário pedir ajustes na mensagem, refaça o texto e pergunte novamente antes de prosseguir.

5. **Commit**
   - Somente após confirmação (ou direto, no modo `+ push`), rode:
```bash
     git commit -m "<título gerado>" -m "<corpo gerado>"
```

6. **Push (somente no modo `+ push`)**
   - Só execute se o commit do passo 5 tiver sido criado com sucesso.
   - Envie apenas o branch atual: `git push`. Se ele ainda não tiver upstream, use `git push -u origin <branch atual>`.
   - **Nunca** use `--force` nem faça pull, merge ou rebase por conta própria. Se o push for rejeitado, pare, mostre o erro e informe que o commit ficou só no repositório local.

7. **Confirmação final**
   - Rode `git log -1 --stat` e mostre o resumo do commit criado.
   - No modo `+ push`, informe também o remoto e o branch enviados, ou que o push falhou.