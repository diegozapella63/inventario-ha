---
name: fechar-versao
description: Como fechar uma mudança num app da família do Diego - testes (o comando de cada app, sem gastar tokens com a saída), cobertura de 95%, versão no config.yaml, CHANGELOG, DOCS, README, HISTORICO.md, arquivos iguais, commit e push. Use ao terminar qualquer mudança, antes do commit, ou quando um teste falha só no Windows.
---

# Fechar uma versão

O checklist completo do app está no `AGENTS.md` dele; o da família, em `## Toda mudança` do `PADROES.md`.

1. `git pull --rebase` antes de começar e de novo antes do commit: outras sessões publicam (e a versão pode colidir;
   aí suba para a próxima).
2. Teste para toda mudança e para todo erro corrigido. Cobertura mínima de 95% (linhas, caminhos e funções; nos apps em
   Python, as linhas).
3. Rode os testes mostrando só o fim, que traz o resumo e as falhas: `tests/run.sh 2>&1 | tail -n 60`. Falhou? Procure
   as falhas na saída guardada (`tests/run.sh > /tmp/t.log 2>&1; grep -n -B2 -A12 "✖\|FAIL\|Error" /tmp/t.log | head -80`),
   não a saída inteira.

   | App | Testes | Antes do commit |
   |---|---|---|
   | ResolvIA, CronologIA, MemorIA | `tests/run.sh`; visuais `tests/e2e/run.sh nome …` | `cd frontend && npm run build` (a tela gerada e a prévia vão no commit) |
   | GerencIA | `tests/run.sh`; `tests/e2e/run.sh nome …` | `python3 tools/versao.py patch\|minor`, `python3 tools/montar_previa.py` |
   | InventarIA | `tests/run.sh`; `tests/e2e/run.sh nome …` | o diff conferido: nenhum dado pessoal |
   | EconomIA | `tests/run.sh`; `tests/e2e/run.sh` | `python3 tools/montar_pagina.py` (a página sai da fonte) |
   | OdisseIA, CorrerIA | `tests/run.sh` (servidor e tela) | — |

   Visuais: só os ligados à mudança, e nunca dois apps ao mesmo tempo (as mesmas portas).
4. Versão só no `config.yaml` (no GerencIA, o `tools/versao.py`). Correção = patch (1.2.3 → 1.2.4); novidade = minor.
5. `CHANGELOG.md`: a seção nova no topo, em português, do ponto de vista de quem usa (leia só o topo, umas 40 linhas).
   `DOCS.md` quando muda o comportamento; `README.md` e as capturas quando muda a lista do que o app tem.
6. `HISTORICO.md`: um parágrafo no fim, `X.Y.Z (o dono: "o pedido"): o que mudou, com os nomes das funções e dos
   arquivos`. Regra nova que vale só no app: uma linha também no `AGENTS.md`. Regra para todos: no `PADROES.md`, nos 8.
7. Arquivos iguais (a lista no `tools/iguais.py`): mudou um, copie para os outros e rode `python3 tools/iguais.py`.
   Mudou a tela: `python3 tools/estilo.py` (os padrões de tela; o GitHub reprova um caso novo, e a base só desce).
8. Commit em `main`, em português ("ResolvIA 2.94.0: …"), e push no ramo `pronto`, sem force: `git push origin HEAD:pronto`.
   O GitHub roda todos os testes, monta a imagem do app, confere que ela liga e só então leva o `main` até o commit (uns 5
   minutos). Confira com `git fetch` e `git status -sb` (sem «ahead»); se o `main` não andou, a ação **Publicar** diz por quê.
9. Ao dono, curto: o que mudou, a versão, se está publicado e o caminho **Configurações › Aplicativos › Loja de
   aplicativos › ⋮ › Verificar atualizações › <app> › Atualizar**.

## Falha só no Windows

Antes de achar que a mudança quebrou um teste, compare com um worktree do HEAD. Falham só aqui e passam no GitHub: a
permissão 600, `os.uname`, `time.tzset`, `pdftotext`, caminho absoluto sem `file://` num `import` do Node e o microfone
de mentira do Chromium. Rode com `PYTHONIOENCODING=utf-8 PYTHONUTF8=1`. Os visuais precisam de `playwright` e `tzdata`
no `python` e no `python3` que o Git Bash chama (detalhes: **Numa máquina nova** no `PADROES.md`).
