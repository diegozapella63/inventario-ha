---
paths:
  - "**/config.yaml"
  - "**/CHANGELOG.md"
  - "HISTORICO.md"
  - "**/DOCS.md"
  - "README.md"
---

# Fechar uma versão (o resumo)

Carrega sozinha ao abrir a versão, o CHANGELOG, o DOCS ou o HISTORICO. O passo a passo, os comandos de teste de cada
app e o que falha só no Windows: a skill `fechar-versao`.

1. `git pull --rebase` antes do commit (outras sessões publicam; a versão pode colidir).
2. Teste para a mudança; cobertura mínima de 95%. Saída dos testes só pelo fim: `tests/run.sh 2>&1 | tail -n 60`.
3. Versão só no `config.yaml` (no GerencIA, `tools/versao.py`): correção = patch, novidade = minor.
4. `CHANGELOG.md`: a seção nova no topo, do ponto de vista de quem usa (leia só o topo). `DOCS.md` se muda o comportamento.
5. `HISTORICO.md`: um parágrafo no fim, `X.Y.Z (o dono: "o pedido"): o que mudou e os nomes`. Regra nova só do app:
   uma linha no `AGENTS.md`; para todos: no `PADROES.md`, nos 8.
6. Arquivos iguais: copie para os outros e rode `python3 tools/iguais.py`. Commit em português e push no ramo `pronto`, sem force
   (`git push origin HEAD:pronto`): o `main` anda sozinho quando a imagem do app está guardada.
