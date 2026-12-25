---
name: padroes-tela
description: Padrões de interface da família de apps do Diego (ResolvIA, CronologIA, MemorIA, GerencIA, InventarIA, EconomIA, OdisseIA, CorrerIA), com as medidas exatas de cada papel (título, botão, escolha, campo, chave, cartão, espaço) e a conferência antes de terminar. Use antes de criar ou mudar qualquer tela, janela, cartão, botão, campo, escolha, filtro, lista, aba, menu, Configurações, aba Dados, relatório, PDF, gráfico, CSS, classe, tamanho de letra, espaçamento ou texto da interface; e quando o dono pedir "igual aos outros apps", "no padrão", "vale para todos" ou mandar um print de tela.
---

# Padrões de tela

Quem manda é o `PADROES.md` (igual nos 8). Aqui estão as **medidas** de cada papel, o que é **proibido** e a
**conferência** antes de terminar. As classes e os tokens de cada app, a referência de cada papel e a régua para o teste
de tela estão em `medidas.md`, nesta pasta: leia antes de escrever CSS.

O dono não aguenta mais apontar o óbvio por print ("toda hora eu te mando para revisar padrões ÓBVIOS"; "é raio de fonte
que uma hora tá de um tamanho, do nada no botão de baixo de outro"). A regra de ouro: **todo elemento novo tem um papel
da tabela e usa a classe que o app já tem para esse papel.** Nada de CSS novo, tamanho novo ou vão novo para um papel que
já existe.

## As medidas (iguais nos 8 apps)

Cor secundária, cinza, cor do app e borda forte: o token de cada app está em `medidas.md`.

| Papel | Medida |
|---|---|
| Título da tela | 700 34px/1.02, fonte condensada, cor do texto, ícone num quadrado; linha de 6 px 14 px abaixo; 18 px até o 1º bloco |
| Título do cartão | quadrado de 38 px (cantos 11, fundo da cor do app clarinha, ícone 20–21 px) + 700 23px/1.1 condensada; 12 px entre os dois; 12–14 px até o conteúdo |
| Título de um grupo da lista | quadrado de 36 px + 600 20px/1.2 condensada; quantos em 14 px cinza; a seta |
| Título de uma janela | o ícone num quadrado de 32 px + 600 22px/1.2 condensada; o X à direita |
| Nome do app | no alto, 600 21px/1 condensada; no fim do Mais, 600 19px/1.3 condensada; o IA na cor do app |
| Linha do Mais | 76 px; o ícone num quadrado; o nome em 600 17px, a letra comum; embaixo, uma linha cinza do que é; a seta |
| **Título de campo ou de grupo dentro do cartão** («Período do caixa», «Vários de uma vez», o título de um campo da janela) | ícone 18 px na cor do app + **500 14px/1.3 na cor secundária**, frase normal (só a 1ª maiúscula), 8 px entre ícone e nome; **7–8 px até os botões ou o campo** |
| Linha que dobra (Filtros, Agrupar por, Ordenar por) | 40 px; ícone 18 px na cor do app; 500 15px/1.2 na cor do texto; «· o escolhido» em cinza, numa linha, com «…»; a seta de 18 px, cinza, à direita; aberta, 8 px até a linha seguinte |
| Opção das Configurações | o nome em 600 15px, cor do texto, ícone 18 px; a frase de baixo em 400 13.5px/1.4, cinza, 2 px abaixo, alinhada ao nome (26 px com ícone); a chave no fim da linha |
| Dica embaixo de um campo (quando há) | 400 13px/1.45, cinza, ícone 17 px |
| **Botão de escolha** | **50 px**; borda **1.5 px** na cor da borda forte; cantos 12; **500 14px/1.2** na cor secundária; ícone **17 px ao lado** do texto, 6 px de vão; grade de colunas iguais, 8 px entre eles, até a borda do campo. Marcado: fundo e borda na cor do app, texto `on-accent`, 600. Com cor própria (categoria, lista, banco, cômodo): o pontinho de 10 px no lugar do ícone e, marcado, o fundo com 18% da cor e a borda na cor |
| Botão de ação (contorno) | 50 px; borda 1.5 px; cantos 12; 500 15px/1.2 na cor do texto; ícone 18 px ao lado, 8–9 px de vão; laterais 18 px. Celular: largura do cartão (dois dividem a linha). Computador: 280 px, à direita |
| Botão principal | o mesmo, cheio de verde `#1a7f37` (`--acao`), texto branco, 600; um só por cartão ou janela |
| Nova / Adicionar da tela | o mesmo, cheio de laranja `#c83c0a` (`--nova`), texto branco, 600 |
| Apagar | contorno: borda 1.5 px no vermelho a 55%, texto vermelho, a lixeira |
| **Campo** (texto, número, busca, caixa de seleção fechada) | **50 px**; borda 1.5 px na cor da borda forte; cantos 12; 12px 14px por dentro; **400 16px/1.4** (menos de 16 o iPhone dá zoom); fundo `--bg` do app; seta da caixa à direita |
| Sim ou não | a chave das Configurações do app (`.sw` ou `.switch`): 50×30, a bolinha branca de 24 px, no fim da linha, o nome à esquerda |
| Marcar itens de uma lista | o círculo de 26 px (borda 2 px) na ponta esquerda da linha |
| Cartão | borda 1 px na cor das linhas; cantos 20; 18 px dos lados; **o respiro de cima até o conteúdo é igual ao de baixo** (20 px nos de cabeçalho); 18 px até o cartão seguinte |
| Cartão fechado | **78 px por dentro em todos os apps** (20 + o quadrado de 38 + 20), o título no meio, também com a linha de baixo do título; a regra fica no `.dobra.fechada` de cada app, nunca um respiro por cartão |
| Dentro do cartão | 18 px entre um campo e outro e antes do botão de baixo; nenhuma linha entre as opções |
| Ícones | 18 px nos títulos de campo, nas linhas que dobram e nas opções; 17–18 px dentro dos botões (todos iguais na fileira); 22 px soltos |

**A escala das letras** (cada uma tem o seu papel): 34 título da tela · 23 título do cartão · 22 título da janela ·
21 nome do app no alto · 20 título de grupo · 19 nome ou valor em destaque de uma linha com figura, nome do app no fim do
Mais · 17 nome de uma linha do Mais · 16 texto no campo e corpo · 15 botão de ação, linha que dobra, nome da opção, linha
da lista, contagem · 14 título de campo, botão de escolha · 13.5 frase de baixo da chave · 13 dica de campo, o «3/5» do
anel · 12 o «OLÁ, NOME» do alto e a barra de baixo; nada menor (só as marcas do Sobre e do Relatório e o número de dentro
de um anel). Peso: 400 corpo e campo, 500 títulos de campo e botões, 600 marcado e nome de opção, 700 títulos de tela e
cartão.
O número de destaque (o custo do mês, o placar, o tempo, sempre com `font-variant-numeric: tabular-nums`) é o único que
sai da escala.

## Proibido (cada um já custou um print do dono)

1. **Título de grupo em MAIÚSCULAS espaçadas, pequeno e cinza** (`text-transform: uppercase` + `letter-spacing`): "titulos
   fora de padrão esse periodo do caixa horrivel". O título de grupo é o da tabela. Maiúsculas só no «· OLÁ, NOME» do alto e
   nas marcas do relatório e do Sobre.
2. **Ícone em cima do texto** num botão de escolha, com a letra menor, ao lado de botões com o ícone ao lado. Sem lugar, quem
   resolve é o `semcorte.js`: o texto quebra entre as palavras, a letra da fileira desce até 80% (nunca a menos de 12 px), e só
   então a fileira toda perde os ícones (e a letra volta ao maior tamanho que cabe).
3. **Tamanho de letra avulso**: meio pixel (12.5, 14.5, 15.5, 11.5), `em`, `rem`, `clamp` num texto comum, um tamanho fora
   da escala ou o mesmo papel com dois tamanhos na mesma tela ("Observação parece que tá com fonte maior fora do padrão").
4. **`style="…px"` na marcação** (margem, padding, gap, fonte): o vão vem da classe do papel ("Os espaçamentos não estão no
   padrão, você não arrumou em todos os apps?").
5. **`<input type="number">`** (as setas do navegador): o campo é de texto, `inputmode="numeric"`, o que não é número sai ao
   digitar, com a classe dos outros campos ("campo de parcelas totalmente fora do padrão dos apps").
6. **A caixinha quadrada do navegador** (`type="checkbox"` sem a chave do app): sim ou não é a chave das Configurações; marcar
   itens é o círculo à esquerda ("essa opção de marcar não é nosso padrão, o das telas de config é nosso padrão").
7. **Poucas opções numa lista ou numa caixa de seleção**: são botões de escolha ("trazer em forma de botões mesmo").
8. **Escolha fora do desenho**: sem borda, a barra cinza com a escolhida em branco (só nas Abas), pílula (cantos 999), a
   marcada clarinha num lugar e cheia em outro, ou pintada na cor do texto.
9. **Botões de tamanhos diferentes** na mesma fileira ou na mesma tela, na altura, na letra ou na largura ("botoes com
   tamanhos divergentes"; "Botão Ver novidades maior que o de baixo").
10. **Vão errado**: o título colado nos botões ("espaçamento… errado entre o label e os botões"), vão sobrando entre botões
    ("botoes fora do padrão com esppamento desnecessário"), o fim do cartão colado na borda ou diferente do topo ("A borda de
    baixo o espaçamento dos cards está fora do padrão, menor que a borda de cima").
11. **Filtro sem os ícones**: cada grupo com o ícone e o nome; cada botão com o ícone da opção ou o pontinho da cor ("filtros
    fora do padrão, sem ícones padrões deles"). O mesmo assunto tem o mesmo ícone no campo, no filtro e no Agrupar por, e a
    mesma coisa, o mesmo ícone nos 8 apps: a tabela do **O mesmo ícone para a mesma coisa**, no `PADROES.md`.
12. **A cor de uma lista, categoria, agenda ou cômodo pintando a tela ou a janela**: a tela fica na cor do app; a cor da coisa
    vai só no botão dela e na etiqueta ("o tema é o que prevalece… serve somente para o botão").
13. **Uma classe nova para um papel que já tem classe** (um `.meu-titulo` com 13px…). Use a do app; se ela não serve, conserte
    a dela em todos os lugares.

## Conferir antes de terminar (toda mudança de tela)

1. Cada elemento novo tem um papel da tabela e a classe desse papel no app (`medidas.md` › Classes).
2. `python3 tools/estilo.py` (igual nos 8; o GitHub roda e reprova): letra fora da escala, maiúsculas num título, campo
   de número com as setas, a caixinha do navegador e `style="…px"` novos. Ele diz o arquivo, a linha e o conserto.
   Corrija o caso novo; a base (`tools/estilo-base.json`) só desce (`--base` depois de corrigir um antigo) e só sobe com
   o sim do dono. `--lista` mostra os antigos. O que ele não vê, procure no diff:
   `git -C <app> diff -U0 | grep -n -E '^\+.*(letter-spacing|flex-direction: *column)'`
3. No teste de tela do app (o arquivo da tela, nunca a bateria inteira sem o lock), a **régua** de `medidas.md`: o
   elemento novo contra a referência do mesmo papel (letra, peso, altura, padding, borda, cantos, vão, ícone) devolve `[]`.
4. Os **vãos**, medidos no mesmo teste: título → botões 7–8 px; cartão em cima = embaixo (±2 px); campo → campo 18 px; entre
   cartões 18 px.
5. Com 390 px e com 320 px: nada passa da largura, nenhum texto de botão corta nem encosta na borda (a **largura** de
   `medidas.md`) e o nome de cada linha sai inteiro, na linha de baixo quando não cabe (nunca «…»). Com 1000 px, o
   notebook com a barra lateral à vista: a grade numa linha só quando cabe, nenhuma fileira
   espremida e os Filtros abertos sem empurrar a lista para fora da tela.
6. Janela nova: entra na lista do teste do pé de cada app (o `tests/pe.py`), que mede em 390, 320 e 1280 px se o **Salvar** fica
   à vista e se nada fica por baixo dele.
7. No claro e no escuro. Ao lado da tela de referência, com os olhos: se parece diferente, está diferente.
8. Regra nova que o dono pede para todos: entra no `PADROES.md`, é feita nos 8 apps e na tabela daqui.

## Onde está cada assunto no PADROES.md

Ache a linha com `grep -n -F "**Abas**" PADROES.md` e leia só a seção (`sed -n '272,280p'`); um hook barra o arquivo
inteiro. Veja como este app já faz (`grep -n` no código e no `HISTORICO.md`). "Igual ao ResolvIA": abra o código dele.

| Assunto | Procure por |
|---|---|
| Barra de baixo, celular e computador, Tela cheia, duas colunas | `**Navegação**`, `**O número do Agora**`, `**Tela grande**`, `**A largura toda**`, `**Janelas largas**` |
| O alto das telas (ícone, olá, Conversa, Falar) | `**O alto das telas**` |
| Adicionar | `**O Adicionar sabe onde está**`, `**Adicionar e abrir outro**`, `**Nova coisa no fim da lista**` |
| Mais, Sobre, Configurações, Integrações, Aparência | `**Mais**`, `**Sobre**`, `**Novidades da versão**`, `**Configurações**`, `**Integrações**`, `**Aparência**` |
| Dados (exportar, backup, importar, versões, começar do zero) | `**A aba Dados**`, `## Dados e segredos` |
| Voltar do celular, ir para o começo, aba nova | `O Voltar do celular fecha`, `**Ir para o começo**`, `**Aba nova pela barra lateral**` |
| Teclado, Tab, setas, foco | `**Nada abre o teclado sozinho**`, `**Teclado no computador**`, `**O contorno do foco só com o teclado**` |
| Cartões, ícones, linhas, espaçamentos, alertas | `**Seções e ícones**`, `**O mesmo ícone para a mesma coisa**`, `**Espaçamentos**`, `**Itens dentro de um campo**`, `**Faixa de alerta e alerta retrátil**` |
| Abas | `**Abas**` |
| Botões (cores, ícone, texto cortado, apagar) | `**Campos e botões**`, `**A cor só no que importa**`, `**Nova e Adicionar em laranja**`, `**O texto de um botão nunca é cortado**`, `**Apagar sempre em vermelho**`, `**O botão que põe também tira**`, `**Passar o mouse não pinta nada**`, `**Rolagem fina**` |
| Campos e escolhas | `**Campo obrigatório**`, `**Escolhas em botões**`, `**O Outro em toda escolha de tempo**`, `**Caixas de seleção no visual do app**`, `**Embaixo de uma chave**`, `**O texto de cima diz para que serve**`, `**Linha que abre e tem chave**` |
| Janelas (salvar, descartar, fechar, o nome, as chaves) | `**O Salvar sempre à vista**`, `**Mudanças sem salvar**`, `**Adicionar e abrir outro**`, `O nome principal nunca fecha`, `**As chaves de uma janela ficam em Opções**` |
| Listas: filtros, Agrupar por, Selecionar, ordem | `**O alto das listas**`, `**Agrupar por**`, `**Selecionar**`, `**Mudar a ordem é arrastar e soltar**`, `**Ordem dos cartões**`, `**Inativos no fim, recolhidos**`, `**Categorias com cor**` |
| Buscas | `**Busca rápida**`, `**O X no fim de toda busca**`, `**Toda busca igual**`, `**A tecla / leva ao Procurar**` |
| Abrir tudo e Fechar tudo, setas | `**Abrir tudo e Fechar tudo**`, `**Setas**` |
| Resumos e contagens | `**Os números do resumo**`, `**Quantos de quantos**` |
| Casa nova, opções ligadas e desligadas | `**Vamos começar**`, `**De início, o básico**`, `**Opção desligada some de tudo**` |
| Fotos | `**Fotos**` |
| Textos e nomes | `**Textos**`, `**Menos é mais**`, `**Os mesmos nomes em todos os apps**`, `**Vazio, espera e erro com as mesmas frases**`, `**Como escrever**` (e a skill `textos`) |
| Relatórios, PDF, gráficos | `**Relatórios**`, `**O relatório é uma tela do app**`, `**Mostrar itens**`, `**O mesmo Período nos Gráficos e no Relatório**`, `**O Relatório não filtra por pessoa**`, `**Trocar o filtro não pisca**` |

IA, Conversa, Falar, CorrerIA e o que um app grava para outro: a skill `padroes-ia`. As regras curtas carregam sozinhas
(`.claude/rules/padroes-tela.md`). Exemplos, testes e capturas com dados inventados (Ana, Beto). Ao terminar: a skill
`fechar-versao`.
