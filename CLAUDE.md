# Instruções

As instruções deste repositório (para pessoas e IAs) estão em AGENTS.md:

@AGENTS.md

Os padrões da família (iguais em todos os apps) estão em PADROES.md, que não carrega sozinho. As regras curtas de
tela, de IA e de fechar versão carregam sozinhas ao abrir um arquivo da área (`.claude/rules`). Para o detalhe, a skill
do assunto diz qual seção ler: `padroes-tela` (telas, botões, campos, listas, textos, relatórios), `padroes-ia` (IA,
Conversa, CorrerIA, o que um app grava para outro) e, ao terminar, `fechar-versao`. O que mudou em cada versão está no
HISTORICO.md (consulte com grep).

Para gastar menos tokens:
- Procure antes de ler (`grep -n`) e leia em blocos de 100 a 300 linhas (offset e limit, ou `sed -n 'A,Bp'`); não
  releia o que não mudou. Um hook barra a leitura inteira dos arquivos grandes (o PADROES.md, o HISTORICO.md, o
  CHANGELOG.md, o DOCS.md, o código de mais de 40 KB) e dos gerados pelo build.
- Os gerados (a tela montada, a prévia, o vendor) ficam fora das buscas pelo `.ignore`: leia e mude a fonte.
- Saídas curtas: `git status -s`, `git log --oneline -n 5`, os testes só pelo fim (`tests/run.sh 2>&1 | tail -n 60`);
  se falhou, procure as falhas, não leia tudo. Junte as mudanças e rode os testes uma vez, não a cada ajuste.
- Leitura larga (mais de 2 arquivos, outro app): o subagente `investigador`, um por vez, que devolve só a conclusão.
- Conversa longa: ao fechar uma etapa, proponha seguir numa sessão nova, com um resumo do que falta.
