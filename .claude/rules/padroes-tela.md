---
paths:
  - "frontend/src/**"
  - "*/app/www/**"
  - "*/app/web/**"
  - "*/pagina/**"
  - "**/*.css"
---

# Regras de tela da família (as que mais escapam)

Carrega sozinha quando um arquivo desta área é aberto. O detalhe de cada uma está no `PADROES.md`; a skill `padroes-tela` diz qual seção ler.

1. Tudo em português do Brasil. Textos curtos, cada coisa dita uma vez, sem explicar o óbvio. **Apagar**, nunca Excluir.
2. Celular primeiro: 390 px, e nada passa da largura em 320 px. Com 1000 px ou mais, a barra lateral, as janelas no
   meio e os cartões que se repetem em duas colunas, em mosaico.
3. O Voltar do celular fecha o que abriu por último (a janela, a Conversa, a seleção, a confirmação) antes de mudar de tela.
4. Todo botão com texto tem o ícone. O texto nunca é cortado: primeiro quebra entre as palavras, depois a letra diminui
   até 80% ou 12 px, só então a fileira perde os ícones. Nunca «…». O nome de cada linha de uma lista também sai inteiro:
   passa para a linha de baixo.
5. Um botão cheio por cartão ou janela, o da ação principal: verde `#1a7f37`. Nova e Adicionar das telas: laranja
   `#c83c0a`. Apagar: contorno e texto vermelhos, com a lixeira. Os outros, com contorno.
6. Botões lado a lado com o mesmo tamanho e alinhados. Escolhas em botões com a borda, a marcada cheia na cor do app;
   a barra cinza é só das **Abas**.
7. Janela que cria uma coisa nova: **Adicionar e abrir outro** (contorno) à esquerda do **Adicionar** verde, do mesmo tamanho.
8. Janela com **Salvar**, mudou algo e fechou (X, fora ou Voltar): «Salvar as mudanças?», com **Descartar** (vermelho) e **Salvar**.
9. Caixas de seleção pelo `selectsheet.js`, no visual do app; nunca `type="date"`, `type="time"` nem `list=`.
10. Campo fechado mostra o escolhido ao lado do título («Prazo · Sem prazo»); sem nada, «Nenhum».
11. Nada abre o teclado sozinho. Com uma janela aberta, o Tab fica nela. O contorno do foco só aparece com o teclado.
12. Tela ou janela com cartões ou grupos que abrem: **Abrir tudo** e **Fechar tudo** na cor do app (o `dobrartudo.js`).
13. Toda busca tem o X no fim assim que há algo escrito, e todas as buscas são iguais.
14. **Agrupar por** fora dos Filtros. Inativos no fim, recolhidos. Mudar a ordem é arrastar e soltar.
15. Espaçamentos fixos: 18 px entre dois blocos; a linha sem cartão tem 40 px.
16. Passar o mouse não pinta nada. Rolagem fina no computador.
17. Opção desligada some de tudo (filtros, Agrupar por, campos, relatórios); de início, só o básico ligado.
18. O relatório é uma tela do app, igual em todos; o Voltar volta para a tela de onde saiu.
19. Exemplos, testes e capturas com dados inventados (Ana, Beto). Os prints do dono têm dados de verdade: nunca vão
    para teste, exemplo, captura ou commit.
20. Cada papel tem uma medida só (título de grupo 500 14px na cor secundária, botão de escolha 50 px e 14 px com o ícone ao
    lado, campo 50 px e 16 px, cartão com o mesmo respiro em cima e embaixo): a tabela e a régua do teste estão na skill
    `padroes-tela`. Nunca maiúsculas espaçadas num título, `type="number"`, a caixinha do navegador nem `style="…px"`: o
    `tools/estilo.py` confere, e o GitHub reprova o caso novo.
