# Padrões da família de apps

O que vale em todos os apps do Diego (pessoas ou IAs). Este arquivo é **igual nos 8 repositórios** (o `tools/iguais.py`
confere a cada push); o `AGENTS.md` de cada app diz o que vale só ali e como cada regra é feita ali (os nomes das
funções e dos arquivos); o `HISTORICO.md` dele, o que mudou em cada versão, com o pedido do dono.

Uma regra nova que o dono pede para todos ("igual aos outros apps", "vale em todos", "isso era nosso padrão") entra aqui,
é feita em todos os apps e este arquivo é copiado para os outros 7. Quando o dono pede "igual ao ResolvIA" ou "como no
OdisseIA", abra o código desse app e faça do mesmo jeito: os textos, os botões, a ordem, o comportamento.

## A família

| App | Pasta e repositório (`diegozapella63/…`) | O que é | Feito com |
|---|---|---|---|
| ResolvIA | `resolvia-ha` | listas de tarefas, pontos, repetição | Lit (`frontend/src`) e Node |
| CronologIA | `cronologia-ha` | calendário, rotinas, remédios, placar | Lit e Node |
| MemorIA | `memoria-ha` | blocos de anotação | Lit e Node |
| GerencIA | `gerencia-ha` | finanças | JavaScript puro e Python |
| InventarIA | `inventario-ha` | inventário da casa | JavaScript puro e Python |
| EconomIA | `economia-ha` | lista de compras e preços | uma página (`pagina/painel.html`, montada) e Python |
| OdisseIA | `odisseia` (no GitHub, `OdisseIA`) | filmes, séries, jogos e livros | JavaScript puro e Python |
| CorrerIA | `correria-ha` (no GitHub, `CorrerIA-ha`) | os apps no WhatsApp e em qualquer IA com MCP | JavaScript puro e Python |

O Home Assistant instala direto da branch `main`: o que está lá é o que a casa recebe.

## Conversa com o dono

- Em português, curto. Ao terminar: o que mudou, a versão, se está publicado e o caminho para atualizar:
  **Configurações › Aplicativos › Loja de aplicativos › ⋮ › Verificar atualizações › <app> › Atualizar**.
- Ele usa o app do Home Assistant no Android: pense no Voltar do celular, no teclado e na câmera.
- Toda mudança é pensada também para a IA e o CorrerIA: o que a tela faz, uma ferramenta faz. Quando ele pergunta quais
  ferramentas adicionar, diga quais (os nomes e o que cada uma faz), não só que dá.
- "Faz tudo", "pode fazer": tudo o que foi oferecido. Pode publicar antes de os testes do GitHub terminarem; depois, confira.
- Os prints que ele manda têm dados de verdade: nunca vão para teste, exemplo, captura ou commit.

## Toda mudança

1. `git pull --rebase` antes de começar: outras sessões também publicam.
2. Servidor só com o que já vem: biblioteca padrão do Python ou módulos do Node (o Lit fica em `frontend/vendor`).
3. O que o dono pede numa tela vale para os 8 apps (o dono: "sempre vale para todos"): procure o mesmo caso nos outros sete
   antes de terminar. Fica de fora só o app que não tem aquilo.
4. Teste para toda mudança e todo erro corrigido (o teste que pegaria o erro). **A cobertura mínima é 95% em tudo** (o
   dono: "o minimo para tudo deve ser 95%"): das linhas, dos caminhos e das funções, no servidor e na tela, em cada app;
   o GitHub reprova abaixo disso. Onde a ferramenta do app só mede as linhas (os apps em Python), as linhas.
   **A régua das telas** (`tests/regua.py`, igual nos 8; o teste de cada app diz as `TELAS`): abre cada tela com nomes de 60
   letras, em 320, 390 e 1280 px, nos dois temas, e reprova texto cortado, letra com menos de 4,5 de contraste, botão
   coberto ou com menos de 40 px para o dedo, número fora da barra, «R$» longe do número e erro sem botão. Tela nova entra
   nas `TELAS`; o que não dá para consertar entra em `aceitos`, com o motivo.
5. Versão num lugar só, o `config.yaml` (no GerencIA, o `tools/versao.py` escreve os três lugares). Correção = patch
   (1.2.3 → 1.2.4); novidade = minor (1.2.x → 1.3.0). O `config.yaml` diz também o Home Assistant mais velho em que o app
   funciona inteiro (`homeassistant: "2025.8.0"`, o primeiro em que a IA lê foto e PDF), igual nos 8 e na Instalação do
   `README.md`: num mais velho, a loja não oferece o app.
6. `CHANGELOG.md`: começa com `# Mudanças`; a seção nova no topo, em português, do ponto de vista de quem usa.
7. `DOCS.md` quando muda o comportamento; `README.md` (e as capturas, pelo `tools/` do app, com uma casa inventada)
   quando muda a lista do que o app tem; no fim do `HISTORICO.md`, um parágrafo da versão com o pedido do dono entre
   aspas e os nomes. Uma regra nova que vale só no app entra também no `AGENTS.md`, numa linha: ele diz o que vale hoje.
8. Commit em `main`, em português ("ResolvIA 2.94.0: …"), `git pull --rebase` e push no ramo **pronto**:
   `git push origin HEAD:pronto`. O GitHub roda todos os testes e a ação **Publicar** (`.github/workflows/publicar.yml`): monta
   a imagem do app para os dois processadores, liga cada uma como o Home Assistant liga (`.github/ligar.sh`), guarda no
   registro do GitHub (o `image:` do `config.yaml`) e só então leva o `main` até o commit. O Home Assistant lê o `main`: a
   versão nunca aparece antes de dar para instalar. Leva uns 5 minutos; depois, `git fetch` e veja se o `main` andou. Se não
   andou, a ação diz por quê: conserte e mande de novo. Uma versão já guardada não é montada outra vez: mudou o app, suba a
   versão.
9. Arquivos iguais (abaixo): mudou um, copie para os outros do grupo e publique todos.
10. **Navegadores e WebView do Home Assistant** (padrão web moderno): o piso da família é o **Baseline Widely Available**
   (Chrome/WebView do Android, Safari/WKWebView do iOS e Firefox). Recursos **Newly Available** ou recentes (como
   `content-visibility`, `field-sizing`, `@starting-style`, `closedby`, `popover`, `overscroll-behavior` no backdrop)
   entram só como melhoria progressiva ou protegidos por `@supports` / `CSS.supports` / detecção de recurso, sem quebrar
   a tela onde faltarem. Preferir APIs nativas (`<dialog>`, `replaceChildren()`, `toSorted()`, `structuredClone()`,
   `URLSearchParams`), declarar `<meta name="color-scheme" content="light dark">`, proteger ouvintes de `Enter` contra
   composição de teclado (`!e.isComposing && e.keyCode !== 229`) e usar `loading="lazy"` + `decoding="async"` em miniaturas.

## Dados e segredos

- Exemplos, testes e capturas sempre inventados (Ana, Beto, itens e valores fictícios): nunca dados do dono.
- Tokens, chaves e senhas só em `/data`, com permissão 600; nunca voltam para a tela (só o fim, ••••1234) nem vão ao GitHub.
- **Dados**, nesta ordem: Exportar › Backup na pasta share (os últimos 10) › Importar › Versões anteriores (cópias
  automáticas, também antes de importar, restaurar ou começar do zero) › Onde ficam os dados › Começar do zero. Restaurar,
  importar e começar do zero pedem confirmação. Como fica na tela: **A aba Dados**, abaixo.
- O que um app guarda para outros (a Memória da IA, o `integracao.json`) fica fora do Exportar e do Começar do zero.
- **A proteção do app** (`apparmor.txt`, ao lado do `config.yaml`): o Home Assistant só deixa o app abrir as pastas e rodar
  os programas que estão nesse arquivo. Pasta nova, arquivo de outro app na pasta share, programa novo ou conexão de outro
  tipo entra nele na mesma versão. Um arquivo errado impede o app de abrir: a ação **Publicar** liga a imagem com ele
  (`.github/ligar.sh`) e reprova o que ele barrar. Aqui, sem o Home Assistant, nada é barrado: o teste local não vê isso.
- **O arquivo dos dados estragado** (a revisão da primeira versão): um arquivo que existe e não abre nunca é trocado por um
  vazio. O app guarda uma cópia dele ao lado, com outro nome, volta sozinho à versão anterior mais nova que abre e avisa no
  alto do Agora (no CorrerIA, onde a casa vê primeiro), no cartão **Os dados não abriram**: «O arquivo dos dados estragou.
  Voltei à versão de 22/12/2026, 22:10. O que mudou depois dela se perdeu.», com **Ver versões** e **Entendi**. Sem nenhuma
  versão que abra, nada é gravado por cima até alguém restaurar, importar ou começar do zero; o cartão diz isso, com o
  **Ver backups**, e o Criar backup, o Exportar e o PDF do Relatório ficam desligados.
- **A mesma mudança vale uma vez só** (a revisão da primeira versão): a conexão pode cair depois de o app gravar e antes de a
  resposta chegar, e a pessoa toca em Salvar de novo; dois aparelhos podem confirmar a mesma coisa. Nos dois casos o app
  reconhece o que já foi feito e não repete. O que o outro aparelho mudou fica, e o que ele apagou não volta. Quando não dá
  para juntar, a janela mostra os valores de agora e diz «Os dados mudaram em outro aparelho. Confira e tente de novo.»

## A tela

**Navegação**
- Barra de baixo: **Agora** primeiro (onde o app abre, ícone do relógio; nunca Início), **Buscar** em 2º quando houver (no
  OdisseIA, **Mídias**; o dono: "BUscar renomear para Midias"),
  **Adicionar** no meio, só o ícone (o nome no `aria-label`; no EconomIA, a ação principal dele), **Mais** por último
  (três pontos). O CorrerIA não tem barra: abre na Conversa e os três pontos levam ao Mais.
- Celular primeiro: 390 px de referência e nada passa da largura em 320 px. Com 1000 px ou mais (fora da Tela cheia), a
  barra lateral da família no lugar da de baixo e as janelas no meio. Tema claro e escuro. Confira também com 1000 px: a
  barra lateral já está lá, e sobra menos lugar para a tela do que num tablet.
- **O número do Agora** (o dono: "vamos entender aquele numero que aparece no agora em vermelho por: tudo que eu preciso
  tomar alguma ação."): o número em vermelho ao lado do Agora, na barra lateral e na de baixo, é quanto do Agora espera uma
  ação da pessoa hoje: a soma do que os cartões mostram, uma linha = 1. Não conta o que já está encaminhado (o item que já
  está na lista de compras), o que é para depois, o que é só informação, o cartão escondido na Ordem dos cartões nem o
  recurso desligado. Sem nada a fazer, sem número; o que sai do cartão sai do número na mesma hora. O desenho é o
  `.side-badge` do ResolvIA (20 px de altura, 22 de largura no mínimo, 13 px, peso 600, o vermelho do atrasado, «99+» no
  máximo), e o nome lido é «Agora: 3 itens precisam de atenção». No CorrerIA, que não tem Agora, o mesmo número fica na
  **Conversa** (as respostas que a pessoa não leu) e nos **Roteiros** (os atrasados).
- **Tela grande** (1000 px ou mais; o dono, com o computador): cada seção continua um cartão; a barra lateral tem também
  as telas mais usadas do Mais (os Gráficos e o Relatório; no CorrerIA, as Rondas: a escolha da ronda); os cartões que se
  repetem numa tela (os do Agora e os gráficos) ficam em duas colunas, na ordem de sempre, em mosaico (o dono:
  "veja o espaço vazio do lado do energia agora… inteligente para saber como montar"; "os bens cabiam abaixo ali no lado
  esquerdo, pq ele foi para o final?"): cada cartão entra na coluna mais curta, sem buraco embaixo de um cartão baixo, e no
  fim o último de cada coluna estica até o mais comprido (o dono: "sempre respeitando quem é maior para deixar mais
  harmonioso"), com o conteúdo ancorado em cima: só a borda cresce (o dono, antes "para que entre as linhas os botões fiquem
  alinhados", depois: "não deve ficar ancorado embaixo, deve ficar anchorado em cima, só aumentando a borda mesmo"); um
  fechado fica só com o título; um cartão sozinho (a busca que deixou um) usa a largura toda. As rondas, os **Gráficos** do
  GerencIA (o dono: "cards desalinahdos, considerar igual dos outors apps") e os cartões de cada aba das **Configurações** (o
  dono: "amei a ideia de duas colunas nas config. faz em TODOS os apps na config.") ficam em linhas de dois, na ordem de
  sempre (o dono: "deixar os cards sempre alinhados igual fizemos no ronda lá e no agora onde os cards nunca ficam
  desalinhados entre si um do lado do outro, eles sempre 'encerram' junto seus cards"): os dois de uma linha começam e
  terminam juntos, com a altura do maior; um fechado fica só com o título; um cartão sozinho usa a largura toda. Quando só uma coluna tem cartões (nas férias, só os remédios), ela usa a largura toda,
  e a lista dela vai em duas colunas (o dono: "se a unica coisa disponivel é os remédios de hoje, coloca em 2 colunas
  dai"). Os itens de uma lista em duas colunas têm a linha fina em pé entre as colunas (o dono: "Faltou uma linha
  divisora entre as colunas").
- **Recolher a barra do lado** (o dono: "os menus dos 8 apps com opção de retrair o menu da direita quando aberto em tela
  grande"): o botão `.side-dobra` (40 px, `panel-left-close` e `panel-left-open`), ao lado do nome do app, recolhe a barra
  para 72 px, e a tela ganha a largura. Ficam o ícone do app e os das telas, cada um com o nome na dica (`title`), e o
  número vermelho no canto do ícone; as listas, o Procurar e a versão voltam com a barra aberta (no CorrerIA, fica também
  o Nova conversa). O aparelho lembra. O botão fica fora do Tab, como as setas.
- **A largura toda** (o dono, com o notebook: "quero que a tela inteira se adeque a tela do notebook, igual o correria
  faz"; "os outros ficam presos e sobram os lados"): no computador, as telas usam a largura da janela, sem um limite
  no meio que deixa sobrar os lados; o que cresce são as colunas (os cartões em mosaico, as listas em duas colunas). A
  Conversa continua com a largura dela; as janelas, como diz **Janelas largas**.
- **Janelas largas** (o dono: "acho que em telas maiores essas telas de adicionar de todos os apps poderiam ter largura
  pelo menos o dobro maior, até para ter mais espaço para os botões, isso vale para TODOS os APPS"): com 1000 px ou mais,
  as janelas de adicionar e de editar (as que têm campos) vão até 1280 px, sem passar da tela ao lado da barra lateral
  (`min(1280px, 100vw - a barra - 48px)`). As confirmações, as escolhas curtas, a Conversa e a câmera ficam com a largura
  delas. No celular, nada muda.
- **O alto das telas** (o dono: "os botões de chat e falar… deve ter a mesma característica"): à esquerda, o ícone do app,
  o nome com o IA na cor (21 px, condensado) e «· OLÁ, NOME» (12 px, em maiúsculas, cinza); à direita, o **Conversar**
  (o balão redondo, `message-circle`) e o **Falar** (o microfone): círculos de 44 px, o fundo na cor do app clarinha, o
  ícone de 22 px na cor do app, 8 px entre os dois; o Conversar só com o Usar IA ligado e o Falar só com uma fala para
  texto. O Falar abre o «adicionar falando» do app (o nome: «Falar: adicionar … falando»), não a Conversa. Embaixo, o
  título da tela (34 px, condensado, peso 700) com o ícone num quadrado. O ícone e o nome do app (no alto e na barra
  lateral) são um botão que leva à tela inicial (o Agora; no CorrerIA, a Conversa ou, sem a IA, os Gráficos; o dono:
  "quando eu clicar no ícone (vale para todos apps) ir para a janela inicial"). No computador, os dois vão com as ações
  da tela, à direita, com o nome ao lado do ícone (o dono: "em tela grande os botões lá de cima com labels e não só o
  ícone"), e o
  **Adicionar** vai junto, depois deles, à direita (o dono: "No resolvia em tela grande o adicionar fica no lado direito e
  no memória no lado esquerdo, deixa do lado direito também"); a barra lateral fica só com as telas. No
  computador, todos os botões do alto têm a mesma altura, 50 px, como os outros botões, e o nome com a mesma letra (14 px,
  peso 600); sem lugar para o nome, o botão fica redondo, também com 50 px (o dono: "os botoes tem tamanhos diferentes
  (altura diferente)"). O
  CorrerIA, que abre na Conversa, tem o mesmo alto, com os botões dele no lugar dos dois. Embaixo do título, nenhuma linha
  de status («47 pendentes em 3 listas», «Ao vivo»; o dono: "pode eliminar para sempre essa linha… ocupa espaço
  desnecessário, em todos os apps"): só o aviso de que a conexão caiu ou de um erro, enquanto ele vale.
  **A linha embaixo do título** (o dono, com o print da tela de uma lista do ResolvIA: "Gostei dessa linha abaixo do
  título principal… coloca esse divisor do título em todos os apps"): 6 px, com os cantos redondos, no cinza dos campos,
  na largura toda, 14 px abaixo do título e 18 px antes do primeiro bloco. Na tela de uma lista do ResolvIA, ela é a barra
  do que já foi resolvido, sem o texto («0 de 4 resolvidos»). Na Tela cheia, não.
- **O Adicionar sabe onde está** (o dono: "se eu clico em adicionar dentro da lista de compras ele deve já sugerir por
  padrão a lista de compras, os apps precisam ser inteligentes e saber definir algumas coisas padrões ao adicionar novo
  item com base na tela.. vale para todos os apps"): todo Adicionar (o + da barra de baixo, o Adicionar do alto no
  computador, o F2, o Falar e o Ler com IA) abre já com o que a tela diz: dentro de uma lista, a lista; num cômodo, o
  cômodo; numa categoria, num grupo ou num filtro, o que está escolhido nele; num bloco, o bloco. A pessoa ainda pode
  trocar. Fora de uma tela assim, abre como sempre. O texto da tela vazia diz o botão que está à vista (no computador
  não há o + embaixo).
- **O Adicionar do alto se chama Adicionar** (o dono: "em todos os apps o botão de adicionar lá do topo não pode ficar
  sendo renomeado, deve sempre se chamar Adicionar"): o texto à vista é sempre **Adicionar**, em toda tela; o que ele cria
  muda com a tela (a regra de cima), e só o nome para o leitor de tela diz o quê («Adicionar: nova lista»; o `title`, «Nova
  lista»). Abrindo o menu de tipos, os dois dizem «Adicionar». Os botões dentro da tela (o **Nova <coisa>** do fim da
  lista, o da tela vazia, o de uma seção da ficha) continuam com o nome do que criam. O modelo é o `botaoAdicionar` do
  CorrerIA.
- **Mais** é um menu: as funções do app (cada uma com a sua tela), depois **Configurações** (o ícone de ajustes, não a
  engrenagem) e por último **Sobre**. É um cartão com uma linha por tela: o ícone num quadrado, o nome, uma linha do que é
  e a seta; embaixo do cartão, o nome do app, a versão e o que ele é (a linha dele no Sobre), nada técnico (o dono:
  "Coloca a versão e objetivo e não coisas técnicas"); no nome, o «IA» na cor do app, como na marca do alto (o dono: "O
  nome resolvia lá embaixo deve ficar com ia colorido igual o correria, vale para todos os apps"); nas Configurações, nada embaixo. O relatório se chama só
  **Relatório**. No computador, com a barra lateral à vista, o Mais não repete as telas que já estão nela (o
  dono: "se as opções aparecem na barra lateral na tela, não faz sentido aparecer no mais, ajustar isto em todos os
  apps"): os Gráficos, o Relatório ou as Rondas saem do Mais e ficam só na barra; no celular, o Mais tem tudo.
- **Sobre**, o mesmo em todos (o `about.js`): o cartão da CorrerIA Code (o raio no quadrado inclinado, Correr**IA** Code,
  DESENVOLVIMENTO DE SOFTWARES e «Feito na correria, rodado pela IA.»), **Por que CorrerIA?**, **Os apps** (os 8, cada um
  com o ícone, o nome, o que é e o link; o deste com «Este app · vX») e o GitHub, com as letras do mesmo tamanho. Os três
  cartões, o **Novidades da versão**, o **Por que CorrerIA?** e o **Os apps**, fecham pelo título, com a seta, e o **Abrir
  tudo** fica no alto, como nas outras telas (o dono: "cade o botão de retrair igual os outros 'sobres'?").
- **Novidades da versão** (o dono, com as notas da versão dentro do app: "importante… isso vale para todos os apps?"): no
  **Sobre**, logo abaixo do cartão da CorrerIA Code, o cartão com o megafone (`megaphone`) mostra o que o `CHANGELOG.md` diz
  da versão que está rodando, com «Versão X» em cima. As cinco de antes ficam no fim do cartão, em **Versões anteriores**, uma
  linha que dobra, fechada. O texto vem do `CHANGELOG.md` que vai na imagem (o `lib/novidades.js`, igual nos três em Node, e o
  `novidades.py`, igual nos cinco em Python), nunca de uma cópia escrita na tela. Sem o arquivo, o cartão não aparece.
- O Voltar do celular fecha o que abriu por último (a janela, a Conversa, o menu do clipe, a seleção, uma confirmação,
  o outro horário espiado) e nunca sai do app sem querer: cada coisa aberta ocupa uma entrada no histórico. Gravando
  (o Falar, o microfone da Conversa), o Voltar só para de gravar (o dono: "se eu clico em voltar enquanto está
  gravando não deve sair do app, só deve parar de gravar"); com o menu do clipe aberto, fecha só o menu. A entrada de cada
  coisa aberta é posta no toque que a abriu, nunca depois de um Voltar: o Chrome pula a entrada posta sem um toque, e o
  Voltar seguinte sairia do app (o dono: "na primeira vez que eu clico em voltar até funciona, na segunda ele sai"). Uma janela
  aberta de dentro de outra volta para ela no Voltar, no X e no toque fora. O ‹ Mais e arrastar para a direita voltam ao
  menu. O Relatório é uma tela do app como as outras: o Voltar volta para a tela de onde saiu.
- **Ir para o começo** (o dono, sobre o botão e a barra da rolagem: "Manter e ajustar"): depois de rolar a tela, aparece
  embaixo, à direita, o botão redondo com a seta para cima (44 px, «Ir para o começo» no `aria-label`, a cor do cartão,
  sem transparência), bem no fim da tela: 16 px da borda (24 no computador) ou, com a barra de baixo do app, 12 px acima
  dela (o dono: "O voltar proctop sempre deve ficar bem no finalzinho"). O toque leva ao começo e põe o foco no título da tela. Ele some com uma janela, a Conversa ou uma
  confirmação aberta. Com o **Selecionar** aberto, fica acima da barra da seleção, sem tapar os botões dela. No alto, uma barra fina mostra quanto a tela já rolou. O `teclas.js` (igual em todos) faz os dois.
  Na Conversa com a IA, ao contrário (o dono: "não faz sentido a seta de subir em conversas com a IA… sempre vale para
  baixo se eu subi"): o **Ir para o fim**, com a seta para baixo, aparece quando a pessoa sobe e leva à última mensagem;
  fica logo acima da caixa de escrever.
- **Nada abre o teclado sozinho** (o dono: "tira de todos os apps essa merda de recurso de abrir automático o
  teclado"): no celular, o teclado só abre quando a pessoa toca no campo. Abrir uma aba, uma janela, a Conversa ou um
  formulário não põe o foco num campo; o foco que o app põe só vale se a pessoa já estava escrevendo (o `tecladoCalmo`
  segura isso em todos os apps; `data-escrever` marca uma área onde o toque é para escrever, como a folha do MemorIA).
- **Teclado no computador** (o dono: "fui tentando usar tab, mas o tab foca em expandir/retrair, quando nunca deveria… a
  seta para o lado não mexe… muda da tela atrás, focando nas opções da barra lateral"; o `teclas.js`, igual em todos):
  com uma janela aberta, o Tab fica dentro dela (da última para a primeira e o contrário) e o foco vai para a janela ao
  abrir; o Tab para uma vez em cada campo de escolhas (no escolhido, ou no primeiro) e vai para o que vem depois dele,
  também nas cores, nos rádios (a Duração estimada) e fora de uma janela (o dono: "o tab aqui deve ir para o proximo item
  (no caso o adicionar) e não para cada cor"; "o tab nesses campos deve ir para a proxima parte e não ir para a direita, a
  direita é o teclado seta para direita, esquerda, cima, baixo, isso vale para TODOS os APPS"); as setas andam entre as
  opções e o Enter ou o Espaço escolhe (num rádio, a seta já escolhe): para o lado, a opção do lado; para cima e para baixo, a da linha de cima ou de baixo, na
  mesma coluna (o dono: "tecla para cima e para baixo deveria de fato subir e descer a linha"), e sem linha ali, o campo
  de antes ou o seguinte; os títulos que fecham e abrem (seções, campos, grupos, Filtros, Agrupar por) ficam fora do
  Tab; também ficam fora o **Abrir tudo** e o **Fechar tudo** (o dono: "o tab nunca deve focar nestes caras, em todos os
  apps"), o X que fecha a janela (o dono: "e nem no X em todos apps, já que o ESC vai esse papel"), a alça de arrastar e
  a lixeira sozinha de uma linha (o dono: "nunca deve focar nesses botões de arrastar e soltar e esses de excluir nunca
  focar"), o ‹ Voltar do alto de uma janela (o dono: "tab nunca deve focar nesse botão de voltar"; o Esc faz o mesmo), o
  **Ver mais** de uma lista (o dono: "foco no tab nunca deve ir para esses ver mais aqui, em todos os apps"), os links das
  fontes de uma pesquisa e os rótulos de uma ficha que levam a outra tela (o dono: "tab focando nesses campos, não faz
  sentido"): `tabindex="-1"` neles (o Voltar e o Ver mais, o `teclas.js` põe sozinho); o mouse e o dedo continuam iguais, e o Esc fecha a janela; numa busca com a lista de resultados embaixo (o dono: "quando eu escrevo tipo balança e aperto para seta para
  baixo, deveria navegar entre os itens, o tab não pode navegar dentro deles e sim somente ir para a próxima"), a seta para
  baixo vai do campo ao primeiro resultado, as setas andam entre eles (para cima no primeiro, volta ao campo) e o Tab pula
  a lista. Com os resultados em vários cartões, a seta passa de um cartão para o outro. Numa linha com mais de um botão (o
  círculo, o lápis, a chave), as setas para cima e para baixo param no que abre o item, e as do lado andam entre os botões da
  linha. Numa tela sem o campo de busca, a lista é comum e o Tab passa por ela. O app marca cada cartão da lista com
  `data-resultados`, cada linha com `data-resultado` (não precisa em `li`, `tr` e `role="option"`) e, na linha em que o
  primeiro botão não é o que abre, esse botão com `data-abre`. Depois de a tela ser desenhada de novo, o foco volta para o mesmo botão. Atalhos (o dono: "se eu apertar f2 ele
  abrir o adicionar, f4 ele clica no salvar"): o **F2** é o Adicionar do meio (o + da barra); o **F4** toca no botão
  verde da janela aberta (o Salvar, o Adicionar) ou, sem janela, no do cartão onde está o foco. O **F1** põe o foco no
  **Procurar** da janela aberta ou, sem janela, no da tela (o dono: "F1 focar no campo 'PROCURAR' quando ele existir na
  tela ou aba que estou focado"); o **F3** abre a Conversa
  e, com ela aberta, fecha (o dono: "em todos os apps o F3 deve abrir a conversa"; "quando aperto f3 de novo ele não
  fecha a conversa, ajustar, para todos os apps"); o
  **Ctrl+>** é o **Abrir tudo**, o **Ctrl+<** é o **Fechar tudo** e o **F6** faz o que o botão diz (o dono: "o CTRL > e
  o CTRL < deve rapidamente acionar os botões de abrir tudo e fechar tudo, o F6 também"). Passando o mouse, o botão diz a
  tecla («Salvar (F4)»). No computador, o clique numa aba (a barra lateral, as abas das Configurações) põe o foco no
  **Procurar** da tela nova, quando ela tem um (o dono: "ao clicar nas abas com o campo procurar, já deve sempre estar
  focado no campo PROCURAR, em TODOS OS APPS"); no celular, nunca (abriria o teclado).
- **O contorno do foco só com o teclado** (o dono: "percebi que o foco em vários campos fica muito estranho"): o
  `:focus-visible` desenha o contorno só quando a pessoa anda pelo teclado; nunca no clique do mouse nem no toque, também
  quando o app põe o foco de volta depois de desenhar a tela (o mesmo botão, a linha). O `teclas.js` marca o jeito da
  última mexida no `data-foco` do `<html>` e do host do app: «teclado» com o Tab e as setas, «ponteiro» com o mouse e o
  dedo; o CSS só desenha com `data-foco="teclado"`. O contorno tem 2 px, na cor do app, com os cantos do próprio elemento
  (o `border-radius` dele); nas linhas de uma lista, por dentro (`outline-offset: -2px`), para não passar da borda do
  cartão. O campo de texto com o foco continua com a borda na cor do app.
- Os links `/app/<slug>/<caminho>` (dos avisos e das rondas do CorrerIA) chegam pelo painel do Home Assistant
  (`home-assistant/properties`) e abrem a tela do caminho, também com o app já aberto.
- **Aba nova pela barra lateral** (o dono: "Só pressionar Scroll do meio no menu lateral deveria abrir uma nova página, mas
  nada acontece"): no computador, o botão do meio do mouse (ou Ctrl + clique) numa linha da barra lateral abre aquela tela
  numa aba nova, dentro do Home Assistant, no mesmo painel em que o app está: `/<slug>/<caminho>` (o app aberto pela
  barra lateral do Home Assistant, o jeito de sempre) ou `/app/<slug>/<caminho>` (os links); o clique comum continua no
  app. Cada linha diz o caminho dela (`data-caminho`), o `abanova.js` (igual em todos) abre a aba e o app abre a tela
  pelo caminho.

**Configurações**: 4 abas, nesta ordem, **Integrações › Dados › Aparência › Opções**; abre em Integrações; nenhuma função
do app vira aba (o CorrerIA tem também WhatsApp e MCP).
- **Integrações**, nesta ordem: os outros apps da família › CorrerIA › **IA** › **Memória da IA** › **Falar** › **Uso da
  IA** › as integrações próprias do app › **Sensores**. O que depende de uma integração só aparece com ela ligada; o que
  depende da IA, com o Usar IA ligado.
- **Aparência**: o Tema vale no aparelho (começa em Sistema); a cor do app vale para a casa toda, numa paleta só de 12
  (Vermelho, Coral, Laranja, Ouro, Verde, Menta, Turquesa, Azul, Índigo, Lilás, Rosa, Grafite); a **Cor do dia** é a
  mesma em todos os apps (as 11 sem o Grafite, pelo número do dia). O fundo e os cartões são os do tema do Home Assistant
  (`hatema.js`); os cinzas (linhas, campos) saem do cartão misturado com o texto (`color-mix`), nunca uma cor fixa. As
  cores saem sem transparência (o dono, com o print de uma janela que deixava ver a tela de trás: "Os menus de adicionar
  ficam muito feios no celular, pq?"): num tema «de vidro», o cartão é a cor dele pintada sobre o fundo.
  Na tela, dois cartões: **Tema** («Cada aparelho guarda a sua escolha.»; Sistema, Claro e Escuro lado a lado, os três com
  o ícone ao lado do nome) e **Cor do app** («Vale para todos os aparelhos.»; a chave **Cor do dia**,
  «Muda a cor do app todo dia.», e as 12 etiquetas com o nome embaixo, **4 por linha**, a escolhida com o contorno e o ✓).

**A aba Dados** (o dono: "essa sessão inteira de dados é um padrão"; o modelo é o do ResolvIA): os cartões, nesta
ordem, cada um com o ícone, o título, a seta e uma frase do que faz embaixo do título.
- **Exportar** (`download`): uma linha por formato, com o ícone pequeno, o nome («Planilha (CSV)», «Dados completos
  (JSON)», «Tudo (ZIP)»), uma frase e o botão «Baixar CSV», «Baixar JSON» ou «Baixar ZIP», com contorno. Na linha Tudo, a
  frase termina com «As chaves das Integrações não vão junto.» (no CorrerIA vão: o dono, "pode colocar os segredos e
  conversas no backup").
- **Backup na pasta share** (`archive`): «Cópia completa em share/<app>. Os backups do Home Assistant também incluem o
  <App>.»; lado a lado, o **Criar backup**, cheio na cor do app, e o **Ver backups**, com contorno (o dono: "o restaurar
  backup deve estar dentro de um botão de backups, igual o ver versões"), que abre a janela **Backups**: uma linha por
  backup (os últimos 10), a data «às» hora em negrito («28/11/2026 às 15:37»), embaixo o tamanho e o nome do arquivo, e
  o **Restaurar** com contorno; sem nenhum, «Ainda não há backups». Embaixo dos botões, a chave **Criar backup sozinho**
  (`calendar-clock`), com «Um por semana. Ficam os 10 últimos.», ligada de início: o app olha ao abrir e de hora em hora, e
  cria um quando não há nenhum dos últimos 7 dias. É o mesmo arquivo do **Criar backup**. Ele nunca enche o disco: com
  menos de 2 GB livres na pasta share, espera, e embaixo dos botões aparece «O backup sozinho está parado: há menos de
  2 GB livres no Home Assistant. Libere espaço.» (o `sem_espaco` da lista dos backups). O botão continua valendo.
- **Apagados** (`rotate-ccw`), nos apps que guardam o que a pessoa apaga: «Os itens apagados ficam aqui por 30 dias.», com o
  nome das coisas do app; o **Ver apagados**, com contorno, abre a janela com uma linha por item (o nome, de onde saiu e o
  dia) e o **Trazer de volta**, que põe cada um no lugar, com as fotos, os anexos e o que era dele.
- **Importar** (`upload`): o que o arquivo traz e o que acontece; o **Escolher arquivo**, com contorno.
- **Versões anteriores** (`archive-restore`): «Uma cópia… a cada 10 minutos de uso e antes de importar, restaurar ou
  começar do zero. Ficam as 3 automáticas e as 3 de antes mais recentes.»: as automáticas nunca tiram a cópia de antes de
  uma mudança (a revisão completa de 9/12; o dono: "de acordo"); o **Ver versões**, com contorno, abre a janela
  **Versões anteriores**: uma
  linha por versão, a data «às» hora em negrito, embaixo o que ela tem e o porquê (automática, antes de importar, antes
  de restaurar, antes de começar do zero) e o **Restaurar** com contorno; sem nenhuma, «Ainda não há versões anteriores».
- **Onde ficam os dados** (`database`): só o texto, com os caminhos em código.
- **Começar do zero** (`trash`; o dono: "começar do zero é começar do zero mesmo, fora as configurações, o resto todo é
  resetado"): apaga tudo, menos as configurações. Também sai o que o app pôs no Home Assistant (as tarefas das listas, os
  compromissos e rotinas dos calendários), só das listas e calendários ligados nele; antes, a cópia em Versões anteriores
  leva isso junto, e restaurar cria de novo. O texto diz isso numa frase; o **Apagar tudo**, com o contorno e o texto em
  vermelho.
- Restaurar, Importar e Apagar tudo pedem a confirmação antes; depois, o aviso curto («Versão restaurada»).
- **Só quem administra** o Home Assistant importa, restaura e apaga tudo (a revisão da primeira versão; o dono: "sim para
  todos"). Para os outros, a tela não mostra o Importar, as Versões anteriores, o Começar do zero nem o Ver backups
  (`hass.user.is_admin`; sem saber quem é, aparecem), e o servidor confere antes de tudo (o `administra.py`, igual nos cinco
  em Python, e o `lib/administra.js`, igual nos três em Node: a lista dos usuários do Home Assistant). A recusa: «Só quem
  administra o Home Assistant importa dados.», «… restaura uma cópia.», «… apaga tudo.»; sem a resposta dele, «Não consegui
  conferir quem administra o Home Assistant. Espere um pouco e tente de novo.». Exportar e Criar backup são de todos.

**Seções e ícones**
- **Os mesmos cantos e a mesma chave nos 8 apps** (o dono: "Igualar nos 8"): o cartão tem 20 px de canto; o botão, a escolha
  e o campo, 12 px; a chave de ligar tem 50×30, com a bolinha branca de 24 px, no claro e no escuro. Cada app tem as duas
  medidas numa variável (`--r-card` e `--r-ctl`; no InventarIA, `--r-card` e `--r`; no ResolvIA, CronologIA e MemorIA,
  `--rv-r-card` e `--rv-r-ctl`): nunca um número novo.
- Cada seção principal é um cartão (fundo, borda, cantos arredondados), sem linha no fim. Entre as linhas de opções não
  há linha; nas listas de dados, a linha fina entre as entradas, sem a do fim. Os rótulos com o valor de uma ficha
  («Cômodo · Sala», «Origem · Cadastro manual», «Última compra · 28/10») também ficam sem a linha entre eles: a linha fina
  fica só entre um assunto e outro (o dono: "tirar as linhas exageradas entre esses labels ali, deve ficar somente entre as
  trocas de 'assuntos'").
- **Espaçamentos** (o dono: "espaçamentos devem ter um padrão"; "o espaçamento entre procurar e a parte de filtros também
  é um pouco diferente"; "A borda de baixo o espaçamento dos cards está fora do padrão, menor que a borda de cima"): entre
  dois blocos de uma tela, um vão só, 18 px: do título da tela para o primeiro bloco, da busca para o cartão do Filtros e do
  Agrupar por, das abas e de um cartão ou grupo para o seguinte, no celular e no computador. A linha sem cartão (a da
  contagem com o **Selecionar**, a do **Abrir tudo** sozinha, a do mês) tem 40 px e fica com 8 px em cima e embaixo: os
  botões dela já têm o respiro. Dentro de um cartão (o dono: "cade os padroes de espaçamento? tem mais casos assim?"): 18 px
  dos lados; o respiro de cima até o que se vê é igual ao de baixo (20 px nos cartões com cabeçalho), também com o cartão
  fechado; fechado, todo cartão com título tem a mesma altura nos 8 apps (o dono: "os cards devem ter uma altura padrão em
  TODOS os APPS"): 78 px por dentro (20 + o quadrado de 38 + 20), com o título no meio, também com a linha de baixo do
  título; o título de cada campo ou grupo fica a 7–8 px do que vem embaixo (o dono: "arrumar espaçamento desse cara que
  parece que está errado entre o label e os botões"); 18 px entre um campo e outro e antes do botão de baixo. Nenhum vão
  avulso: o vão vem da classe do papel, nunca de um `style="margin…px"` na marcação (o dono: "botoes fora do padrão com
  esppamento desnecessário").
- Toda seção começa com o cabeçalho: o ícone num quadrado de 38 px e o título em 23 px, condensado, peso 700. O título de cada tela, grupo e janela (e a lista de uma caixa de
  seleção) também tem o ícone; toda linha com título dentro de uma seção (uma chave, uma escolha, um campo, um
  recolhido) tem um ícone pequeno antes; todo botão com texto tem ícone.
- **O mesmo ícone para a mesma coisa** (a revisão da primeira versão: o Relatório tinha três desenhos nos 8 apps e o Ver
  backups, quatro): quem usa um app reconhece o outro pelo desenho. O nome entre crases é o do Lucide; o traço pode ser o do
  app, o desenho é este, no Mais, na barra lateral, no título da tela, no cartão e no botão:

  | O que é | O ícone |
  |---|---|
  | Relatório · Gráficos | a prancheta com linhas (`clipboard-list`) · as colunas com os dois eixos (`chart-column`) |
  | Outro (o número ou o período que a pessoa escreve) | o lápis (`pencil`) |
  | Configurações · Sobre | as duas réguas com as bolinhas (`settings-2`) · o «i» no círculo (`info`) |
  | Filtros, Ordem dos cartões, Personalizar · Agrupar por | as três réguas (`sliders-horizontal`) · as camadas (`layers`) |
  | Selecionar, Todos · Mostrar itens | a lista com marcas (`list-checks`) · a lista (`list`) |
  | Integrações · Aparência, Cor do app · Tema · Opções | os blocos (`blocks`) · a paleta (`palette`) · o círculo meio cheio (`contrast`) · a chave (`toggle-right`) |
  | Dados, Criar backup, Backup na pasta share · Onde ficam os dados | a caixa (`archive`) · o cilindro (`database`) |
  | Ver backups, Versões anteriores, Ver versões, Restaurar | a caixa com a seta (`archive-restore`) |
  | Exportar, Baixar · Importar, Escolher arquivo | a seta que desce na bandeja (`download`) · a que sobe (`upload`) |
  | IA, Usar IA, Memória da IA, Pesquisas da IA, Perguntas prontas | os brilhos (`sparkles`) |
  | Conversa · Falar | o balão (`message-circle`) · o microfone (`mic`) |
  | Testar no meu celular · Atalho no celular | o avião de papel (`send`) · o celular (`smartphone`) |
  | Sensores no Home Assistant · Cotas das integrações | a linha do batimento (`activity`) · o mostrador (`gauge`) |
  | Categorias · Apagar, Começar do zero · Procurar | a etiqueta (`tag`; no InventarIA, os quadrados: a etiqueta lá é o À venda) · a lixeira (`trash`) · a lupa (`search`) |
- **O título de um grupo dentro do cartão** (o dono, com o Período do caixa dos Gráficos do GerencIA: "titulos fora de
  padrão esse periodo do caixa horrivel"): todo título de um grupo de botões ou de um campo dentro de um cartão (o
  «Período do caixa», o «Vários de uma vez», o título de um campo da janela) é o ícone de 18 px na cor do app e o nome em
  14 px, peso 500, na cor secundária, em frase normal (só a primeira letra maiúscula), com 8 px entre os dois. Nunca em
  maiúsculas, com letras espaçadas, pequeno e cinza: maiúsculas só no «· OLÁ, NOME» do alto e nas marcas do relatório e do
  Sobre.
- **As medidas de cada papel** (o dono: "é raio de fonte que uma hora tá de um tamanho, do nada no botão de baixo de
  outro"): cada coisa da tela tem um papel, e o papel tem uma medida só, igual nos 8 apps: título da tela 34 px (700,
  condensado); título do cartão 23 px (700, condensado) com o ícone num quadrado de 38 px; título de uma janela 22 px e nome
  do app no alto 21 px (600, condensado); título de grupo de uma lista 20 px (600, condensado); nome ou valor em destaque
  de uma linha com figura e nome do app no fim do Mais 19 px (600, condensado); nome de uma linha do Mais 17 px (600, a
  letra comum); texto dentro de um campo 16 px; botão de ação, linha que dobra, nome de uma opção e linha de lista
  15 px; título de campo e botão de escolha 14 px; a frase embaixo de uma chave 13,5 px; a dica de um campo 13 px; nada
  com menos de 12 px, que no celular não se lê (só as marcas do Sobre e do Relatório e o número dentro de um anel). Nenhum
  outro tamanho (nada de meio pixel, `em` ou `rem` num texto comum), e um papel nunca aparece com dois tamanhos na mesma
  tela. A tabela inteira, com a altura, as bordas e os vãos, está na skill `padroes-tela`; um elemento novo usa a classe
  que o app já tem para aquele papel.
- Toda seção fecha e abre num toque no cabeçalho, com a seta no canto; o aparelho lembra as que ficaram fechadas.
  Fechada, a seção (e o grupo de uma lista) fica só com o cabeçalho, com o mesmo respiro em cima e embaixo dele (o dono:
  "A borda de baixo o espaçamento dos cards está fora do padrão, menor que a borda de cima"; "coloca como padrão isso e
  revisa todos os apps").
- O que só vale com uma chave ligada (o Horário e o A cada, o Quem recebe e o Testar, uma lista como Apps detectados)
  fica num quadro recuado logo abaixo dela.
- **O estado em cima do campo** (o dono: "esse ligado perdido lá embaixo e em amarelo, esses caras devem ficar no padrão
  acima da chave, igual no correria, revisa em todos os apps isso"): num cartão de integração com um token ou uma chave
  de acesso, a linha do estado (pronta, salva, o erro) fica logo abaixo do texto de cima, antes do primeiro campo, como no
  CorrerIA; nunca solta no fim do cartão nem em amarelo.
- **Faixa de alerta e alerta retrátil** (o dono, com o «Ainda sem preço» do EconomIA: "eu gostei dessa forma de alerta
  ali do ainda sem preço, fica legal para avisos… se encaixaria em tudo onde tem infos soltas"): avisos soltos, pendências
  curtas e listas de atenção usam uma faixa arredondada (`12 px`), com fundo âmbar suave (`--warn-soft` ou `12%` da cor de
  aviso sobre o cartão), borda fina (`32%` da cor de aviso), ícone de atenção (`18 px`) à esquerda e título em `14 px`
  (peso `650`). Quando há itens ou detalhes, a faixa é retrátil (`<details>`): fechada mostra o título e a contagem numa
  pílula arredondada à direita com seta que gira ao abrir; aberta lista os itens um por linha e as ações no rodapé. Erros
  usam o mesmo desenho em vermelho suave; andamento ativo usa o ícone girando.
- **Itens dentro de um campo** (o dono escolheu entre três desenhos: "gostei da opção A"): numa janela, o campo que junta
  várias opções (as Opções do Personalizar, por exemplo) mostra os itens no mesmo quadro recuado: um tom acima do cartão,
  a borda fina, os cantos arredondados, recuado até depois do ícone do título, e a linha fina entre um item e outro.
- **De início, o básico** (o dono: "por padrão o básico deve funcionar, qualquer coisa acima do básico precisa ser ativado
  mediante parâmetro"): o que vai além do básico do app (a Tela cheia, as Rondas, os sensores, os avisos, uma integração)
  começa desligado e liga por uma chave nas Opções; uma casa que já usava fica como estava na atualização.
- **Vamos começar** (o dono, com a página das ideias: "Os 8 juntos / Pode fazer essa sessão inteira"): a casa nova abre com
  um cartão só, igual nos 8 apps, no Agora (no CorrerIA, na Conversa): a bandeira, o título **Vamos começar**, uma frase, o
  passo certo primeiro e até três opções de contorno; a última é o **Importar backup**, só para quem administra. O passo
  certo é laranja quando cria (Nova, Adicionar) e verde quando conecta ou salva, um só por cartão. Os botões têm a mesma
  altura: um por linha no celular, na largura toda, e lado a lado no computador, quando cabem. O cartão não dobra e some
  quando entra o primeiro item; quem já usa o app não o vê num dia vazio. Os Gráficos e as listas vazias dizem o que falta
  numa frase, com o botão que resolve, como no InventarIA. No ResolvIA, no CronologIA e no MemorIA, é o `comeco.js`.
- **Opção desligada some de tudo** (o dono: "se eu nem controlo prazos não pode aparecer as opções de prazo no buscar,
  agrupar"): o que depende de uma opção desligada (Controlar prazos, Usar cômodos, Usar bens…) some também dos filtros,
  do Agrupar por, dos grupos, das etiquetas, dos campos das janelas, do Alterar e dos relatórios; ligada de novo, volta.
- **Abas** (as das Configurações e as de outras telas; o dono: "Padronizar em todos os apps da tela de config o padrão ali
  do correria"): uma barra só, como no CorrerIA: o fundo cinza, a borda fina e os cantos arredondados; as abas sem borda e
  a escolhida um tom acima, com a letra mais forte, sem a cor do app. Abas não são escolhas em botões: uma tela que mostra
  uma parte ou outra (os Amados e os Odiados) usa as abas (o dono: "se é uma aba o amados e odiados deixa no padrão das
  configs as abas"). As que não cabem na
  largura: a ponta de onde há mais some aos poucos, com uma seta. As quatro das Configurações cabem inteiras em 390 px: até
  600 px de largura, elas ficam só com o texto, em 13 px (é a única fileira que perde o ícone pelo CSS).
- **Inativos no fim, recolhidos**: o que está inativo, cancelado, arquivado ou ignorado de propósito fica numa seção no
  fim da lista, fechada, com o nome e a contagem (**Arquivados (3)**); abre num toque.
- **Os números do resumo** (o dono: "faltou uns icones nesses cards de resumo, de todos os apps"; "o mesmo vale para
  resumos dos relatórios, para todos os apps"): cada número do alto dos Gráficos e do Relatório é um cartão só dele: em
  cima, o ícone num quadrado de 30 px na cor do app (em vermelho no que está atrasado) e o nome; embaixo, o número grande;
  por último, a linha pequena em cinza, quando há. No PDF, o mesmo (o dono: "nos relatórios pdf não tem os icones, igual
  da tela mesmo, pq? isso vale para todos os apps"): cada número, cada gráfico e cada seção com o ícone da tela num
  quadrado, na cor do app (o atrasado em vermelho), pelo `pdf.py` ou pelo `lib/pdf.js`, iguais em cada grupo.
- **Quantos de quantos** (o dono, com a Rotina da casa do CronologIA: "deixa aquela mesma vibe ali do 3/5 do remédios…
  isso vale para todos esses cards que tem quantidade X de X, pode colocar nos padrões e revisar TODOS os APPS"): onde
  um cartão conta quantos de um total (os remédios e as rotinas de hoje, a etapa da ronda, as concluídas, os itens com
  foto, as rondas em dia), ele mostra o anel dos **Remédios de hoje** do CronologIA: um círculo de 44 px, o traço de
  fundo na cor das linhas e o feito na cor do app, «feitos/total» no meio (13 px, peso 700; 10 px com mais de 5 letras)
  e «N de M» para o leitor de tela; verde com tudo feito, vermelho com algo atrasado. Num cartão de número, o anel fica
  à direita do número, na mesma linha, e o nome e a linha de baixo usam a largura toda.

**Campos e botões**
- Uma altura só, 50 px: botões, campos, caixas de seleção e escolhas em botões (ficam de fora os botões só com ícone, as
  linhas das listas, as chaves e as cores).
- **A cor só no que importa** (o dono: "o certo é ter cor só na parte importante"): em cada cartão ou janela, um botão
  só cheio, o da ação principal (o **Criar backup**, o **Salvar**, o **Adicionar**); os outros com contorno, o texto na
  cor do texto. O cheio é verde, `#1a7f37` com o texto branco, o mesmo em todos os apps e fora da paleta (o dono: "esses
  botões de cores iguais quebram… pega um verde padrão que não tenha nas cores dos temas"): a escolha marcada fica na
  cor do app, e as duas não se confundem.
- **Nova e Adicionar em laranja** (o dono: "Botões de novo/adicionar xxxxx deve ter uma cor fixa entre os apps, pode ser
  cor laranja que não temos em nossos temas"): o botão das telas que começa uma coisa nova (**Nova lista**, **Novo
  cômodo**, **Nova categoria**, **Adicionar item**, **Adicionar na memória**, o Adicionar do alto no computador e, no
  CorrerIA, que não tem a barra, também no celular) é cheio,
  em `#c83c0a` com o texto branco, o mesmo em todos os apps (um laranja queimado, longe do Laranja e do Coral da
  paleta). O + da barra de baixo fica na cor do app; numa janela, o botão que grava (o Salvar, o Adicionar do pé) é o
  verde. O adicionar de dentro de um cartão ou de uma ficha (o **Novo app** das Novidades, o **Adicionar foto**) é de
  contorno, na cor normal (o dono: "o Novo app não deve ficar em vermelho, deixa na cor normal"; "adicionar foto tira de
  vermelho").
- **Passar o mouse não pinta nada** (o dono: "a borda dos botões quando passa com o mouse está estranha, bem em cima dos
  ícones… pode tirar"; "olha a borda quando passo com mouse… não definimos como padrão? revisar todos os apps"): nos
  botões, nas linhas, nos campos, nos cartões, nas caixas de seleção e nos dias do calendário, nem borda, nem contorno,
  nem fundo, nem sombra, nem outra cor ao passar o mouse; o cursor de mão basta, e o sublinhado de um link fica. Fica só
  o fundo claro das linhas da barra lateral. Um teste em cada app confere no CSS que nenhum `:hover` pinta.
- **Rolagem fina** (o dono: "esses scrolls dos apps são muito feios, não tem como melhorar?"): no computador, toda rolagem
  é fina, sem as setas, a barra na cor do texto bem clara e o fundo transparente, no claro e no escuro; no celular, a do
  aparelho. O que rola sem barra de propósito (as abas, a Tela cheia) continua sem ela.
- **O texto de um botão nunca é cortado** (o dono, com o print do Lançamentos e do Recebimento: "os textos nunca devem
  cortar nos botões, em todos os apps, coloca no padrão"): com a letra maior do celular ou a tela estreita, o nome vai
  primeiro para a linha de baixo, entre as palavras; se ainda não cabe, a letra da fileira diminui, até 80% e nunca a menos
  de 12 px; só então os botões da fileira perdem o ícone, todos juntos, e a letra volta ao maior tamanho que cabe sem ele
  (só aqui, para não partir uma palavra, ela passa dos 12 px); por último, a palavra quebra. Nunca «…» nem a letra comida pela borda.
  Encostar também é cortar: entre o nome e a borda ficam pelo menos 6 px de cada lado.
  **Todo botão com texto tem o ícone** (o dono: "Cadê os ícones no botão adicionar? Todo. Botões devem ter ícone"):
  nenhum CSS esconde o ícone de um botão por falta de lugar; só o `semcorte.js` tira, e só no fim. O `semcorte.js` (igual em todos) confere quando a tela muda e quando a largura muda.
  **Numa linha quando cabem** (o dono: "será que não valeria a pena, em telas maiores, onde esses botões cabem em uma
  linha só?… isso vale para todos os botões de todos os apps"): com 1000 px ou mais, uma grade de 2 a 8 botões vai para
  uma linha só, todos do mesmo tamanho, quando nenhum nome corta e nenhum botão fica mais alto; senão, fica a grade de
  sempre. O `semcorte.js` faz isso também (`data-sc-grade` deixa uma grade de fora).
- **Apagar sempre em vermelho** (o dono: "botões de apagar devem ser sempre assim nesse tom vermelho"): todo botão que
  apaga (Apagar, Apagar tudo, Apagar lista…) tem o contorno e o texto vermelhos, com a lixeira. Na confirmação, o
  **Apagar** é o único vermelho; o **Cancelar** fica com contorno. Uma lista que se apaga item por item (as conversas)
  tem também o **Apagar todas** no fim, com a confirmação (o dono: "botão de apagar todos").
- **O botão que põe também tira** (o dono: "botao de adicionar na lista de compras top, mas dai não deixa tirar pelo
  mesmo botão"): o botão de uma linha ou de uma ficha que põe a coisa numa lista (a lista de compras, os favoritos, a
  venda) fica marcado quando ela já está lá (`aria-pressed`, o nome «Tirar da …») e o mesmo toque tira, com o
  **Desfazer**. Nunca um aviso de que «já está».
- **Embaixo de uma chave**, uma frase do que o recurso faz (o dono: "em vez de escrever desligado, que é óbvio já que a
  chave está desligada, colocar o que o recurso faz"); nunca «Ligado» nem «Desligado».
- **O texto de cima diz para que serve** (o dono: "não é melhor dizer acima qual a função da opção?"; "não seria melhor
  explicar os beneficios de ativar as opções?… parece que elas se justificam"; o modelo é o ResolvIA): cada cartão e cada
  opção começa com uma frase do que a pessoa ganha («A IA mexe nas luzes… pelo Assist»), não do que o app é por dentro;
  num campo de escolhas, essa frase vai em cima, e embaixo dele nada (nenhuma dica que repete o campo).
- Numa janela, o botão do pé (o Salvar, o Adicionar) fica na largura da janela, também no computador (o dono: "deixa
  aquele botão de salvar assim preenchendo a largura da tela que já fica top"). O pé não tem o **Cancelar** (o dono:
  "Tirar o cancelar, se clicar fora ou clicar em voltar no celular já volta então não precisa"): o X, o toque fora e o
  Voltar fecham. O Cancelar fica só nas confirmações e no que para uma coisa em andamento (a leitura da IA, um envio).
  O verde diz **Adicionar** quando a janela cria uma coisa nova (também a cópia de um Duplicar e o que a IA leu) e
  **Salvar** quando muda uma que já existe (o dono: "os botões verdes de gravar, devem mostrar Adicionar, se de fato estou
  adicionando, se não deve mostrar SALVAR"); nunca «Criar …», «Cadastrar» nem «Salvar …» numa janela que cria.
- **Adicionar e abrir outro** (o dono, com o Novo investimento do GerencIA: "Esse adicionar e abrir outro é muito legal, faz
  para todos os apps"): numa janela que cria uma coisa nova (a tarefa, o evento, o item, o bloco, o investimento, o quadro,
  a ronda), o pé tem também o **Adicionar e abrir outro**, com contorno, à esquerda do **Adicionar** verde, os dois do mesmo
  tamanho. Ele adiciona e deixa a janela aberta, limpa, com o que costuma se repetir de um para o outro (a lista, o cômodo,
  o calendário, o dia, o tipo, o banco), e avisa «Adicionado. Pode adicionar o próximo.». A janela não fecha: nenhuma entrada
  nova no histórico, e o Voltar continua certo. Não aparece ao editar nem no Duplicar. Na janela que outro app abre (o
  Adicionar do CorrerIA) ele também aparece (o dono: "Cadê os adicionar e abrir outra? Tem um monte de lugar faltando"):
  avisa `adicionado` à página em volta, e a janela fica aberta, limpa; o **Adicionar** fecha como sempre. Vale em toda
  janela que cria (também a nova categoria, o novo cômodo, a nova pessoa). Onde já se adiciona um atrás do outro sem janela (a busca do
  OdisseIA, com o Quero ver e o Já vi em cada capa), não precisa. No lançamento do GerencIA, ele se chama **Adicionar e lançar outro**.
- Botões de ação na largura do cartão no celular (dois lado a lado dividem a linha); no computador, numa linha embaixo do
  texto, à direita, com 280 px cada (o dono: "Botões devem ter a mesma largura": os do quadro recuado também, alinhados
  pela direita com os do cartão) (o modelo é o **Adicionar na memória** do CorrerIA; o dono: "em nova linha mas à
  direita, gostei"). O botão de uma linha de opção (o **Baixar CSV**) fica à direita da linha, também com 280 px; o
  **Nova <coisa>** fica na largura do cartão. Botões lado a lado com o mesmo tamanho e alinhados; nada torto nem cortado.
- Nas janelas, cada campo fecha pelo título (o aparelho lembra); fechado, o escolhido ou escrito aparece ao lado do
  título («Onde · Casa», «Prazo · Sem prazo»), numa linha só, com «…» no fim; sem nada escolhido nem escrito, «Nenhum»
  («Nenhuma», «Ninguém», «Sem categoria»). O nome principal nunca fecha e é o primeiro campo da janela, antes das fotos (o
  dono, com o O que foi do CronologIA: "os nomes principais de algo nunca podem ser retraidos, pois eles são o minimo
  básico, revisar em todos os APPS"; com o Novo item do InventarIA: "deixar o nome por primeiro"): o Nome, o Título, o
  Item, a Tarefa, o O que foi, a Descrição de um lançamento, também quando se edita. Nas listas é igual: o nome de cada
  linha, cartão ou grupo (o item, o cômodo, a pessoa, o banco, a tarefa) sai inteiro e passa para a linha de baixo; «…»
  só no texto de apoio (a data, um trecho, o nome de um arquivo). O que vem logo abaixo
  de um campo e é dele (um aviso, os botões dele, o que muda com a escolha) fica dentro dele e fecha junto (o dono, com
  a Duração estimada embaixo do Como ajustar: "deve ficar dentro do como ajustar", "e ser retraivel por ele"); fechado,
  o campo diz o escolhido e o que ele dá («Total · até 11/12»). O título de cada campo da janela é igual em todos os
  apps (o dono: "padronizar a fonte"): 14 px, peso 500, na cor secundária, em frase normal, com o ícone de 18 px na cor
  do app, a 7–8 px do que vem embaixo (veja **O título de um grupo dentro do cartão**); as escolhas em botões também em
  14 px, peso 500 (600 na marcada).
- **As chaves de uma janela ficam em Opções** (o dono, com o Pular feriados solto entre os campos da rotina do CronologIA:
  "pular feriado deve ser retraivel, colocar em um retraivel Opções no final da tela"): na janela que cria ou edita, as
  chaves de sim ou não que não são de um campo ficam juntas no campo **Opções** (`toggle-right`), o último antes dos botões
  do pé, que fecha pelo título como os outros; fechado, «·» e o nome das ligadas («Opções · Pular feriados») ou «Nenhuma». A
  chave que muda um campo (o Dia todo, dentro do Quando) continua dentro dele.
- **Campo obrigatório** (o dono: "campos obrigatórios deve ter talvez uma borda diferente, isso vale para todos os apps";
  "o foco deve ir para o campo obrigatório quando rodado em desktop, no celular nunca ir para o campo automático, pois isso
  iria disparar o teclado do celular"): o campo que o Salvar recusa vazio (o nome, o título, o item, a descrição, o valor)
  tem `aria-required="true"` e a borda na cor do app, misturada com a cor de sempre da borda, com a mesma espessura. Salvar
  com ele vazio: o aviso de sempre e a borda vermelha, o vermelho do Apagar (`aria-invalid="true"`, que sai assim que a
  pessoa escreve); no computador (`(hover: hover) and (pointer: fine)`), o foco vai para ele, já à vista; no celular,
  nunca o foco (abriria o teclado): só a borda vermelha e, se ele está fora da tela, a rolagem até ele.
- **O Salvar sempre à vista** (o dono, com o do MemorIA: "Levar aos 7"): o pé da janela, com o **Salvar**, o **Adicionar** e
  a lixeira, fica preso no fim dela, com o fundo da janela, e o que rola passa por trás. O vão até o último campo continua
  18 px, e a linha em cima do pé só aparece enquanto há mais para baixo. O pé é o último da janela: nada embaixo dele, e o
  aviso de baixo nunca cobre os botões. Com a tela mais baixa que 420 px (o teclado aberto), ele rola com o resto. O
  `tests/pe.py`, igual nos 8, abre cada janela em 390, 320 e 1280 px e mede isso.
- **Mudanças sem salvar** (o dono: "se eu altero algo e clico em fechar ou voltar, deve perguntar se quero mesmo descartar
  sem salvar ou salvar as alterações"): numa janela com **Salvar**, mudou algo e tocou no X, fora da janela ou no Voltar: a pergunta «Salvar as mudanças?», com **Descartar** (vermelho) e **Salvar**. Tocar fora da pergunta continua
  editando; o Voltar de novo, com a pergunta aberta, fecha a janela sem salvar (o dono: "O voltar deve fechar a tela");
  sem mudança, fecha direto. No Voltar, o app volta para a entrada da janela com o `history.forward()`, que não cria
  entrada nova.
- **Mudar a ordem é arrastar e soltar** (o dono: "essa opção de subir e descer é muito ruim, nossos apps tem o padrão de
  arrastar e soltar para que eu possa rapidamente trocar as ordens, substituir em todos os apps"): toda lista que a pessoa
  ordena (os itens de uma lista, os cards do Agora, os cômodos, as fotos, as etapas de uma ronda, os quadros e o que vai
  neles) tem a alça (`grip-vertical`) na linha; segurar a alça e arrastar leva a linha, os outros abrem espaço (o da altura
  da linha levada), e soltar grava a ordem nova. Perto da borda, a tela ou a janela rola sozinha (o fim da janela é em cima dos
  botões presos), para a última linha chegar ao alto num gesto só. O que não aparece agora (sem dado, outro filtro) guarda o
  lugar. Vale no dedo e no mouse (pelo ponteiro). Nunca botões de subir, descer ou levar para o alto. O modelo é o dos itens de
  uma lista do ResolvIA (o `_dragStart`) e, numa janela, o `_cardDragStart`.
- **Ordem dos cartões** (o dono: "em todos os apps na parte de gráficos ter a opção de ordem dos cards"; "Tem que ficar na
  aba no botão lá debaixo"; "No resolvia também opção de inativar um card"; "E em todos os apps onde fizemos a ordem dos
  cards também deve ter o botão voltar ao original, o mesmo do resolvia"; "RELATORIOS DEIXAR TER ORDEM DOS CARTÕES EM TODOS
  OS APPS"): o Agora, os Gráficos e o Relatório têm o botão **Ordem dos cartões** no fim da aba, nunca nas Configurações. No
  Relatório ele muda os cartões de baixo do cabeçalho, e o PDF sai na mesma ordem e sem os escondidos. Ele abre a janela com uma linha por cartão: o ícone, o nome, a alça
  para arrastar e a chave **Mostrar**. Desligado, o cartão sai da aba e fica na janela, apagado. No fim da janela, sempre à
  vista, **Voltar à ordem de sempre**: volta só a ordem e, na ordem de sempre, fica apagado. Cada tela guarda a ordem dela,
  para todos da casa. O modelo é o do ResolvIA (o `_renderOrderSheet`).
- Escolhas curtas (categoria, cômodo, quem, onde, a cor) são botões direto na tela, não uma caixa de seleção.
- **Escolhas em botões** (o dono, com o print do O placar fecha: "colocar os botões no modelo padrão, isso tem que estar no
  nosso padroes.md, esse jeito sem borda não fica bom"; à pergunta, "Em todo lugar"): toda escolha em botões (as dos
  campos, o Tema, o Agrupar por, uma barra de duas ou três opções) é feita de botões com a borda, do mesmo tamanho, lado
  a lado; a marcada fica cheia na cor do app. Nunca a barra cinza com a escolhida em branco (essa é só das **Abas**). A grade estica até a borda do
  campo, sem vão no fim da linha (o dono: "deveriam ter as larguras padrões dos outros apps para ocupar a largura da
  tela"; "botões devem ocupar a largura inteira da tela."): a última escolha, quando sobra sozinha numa linha, ocupa a linha
  toda (o `semcorte.js` faz isso em toda grade de escolhas, com qualquer número de colunas). As pessoas (Quem participa, Quem faz, Quem recebe) ficam duas por linha, na largura do campo (o dono: "o quem
  participa… não fica com os botões na largura grande da tela?"); no computador, numa linha só quando cabem (veja
  **Numa linha quando cabem**).
- **Num filtro, tudo à vista** (o dono, com a caixa «Todas as listas marcadas»: "nao deveria ser assim a lsita, deveria
  aparecer todas na tela, conforme padrão"): cada opção de um filtro é um botão na tela, com a cor ou o ícone dela, e o
  **Todas** na frente. Nunca uma caixa fechada para abrir e procurar.
- **O Outro em toda escolha de tempo** (o dono, com O placar fecha e o Avisar de novo se não tomar do CronologIA: "todos
  esses casos deve ter uma opção 'Outros' para que a pessoa tenha a libverdade total de indicar a cada quantos dias ela quer
  fazer/ quantas horas"; e com o período dos Gráficos: "filtros por data também precisam de um Outro"): toda escolha de
  frequência, de prazo, de duração ou de período com as opções prontas termina no botão **Outro**, com o lápis. Marcado, ele
  abre logo abaixo, no mesmo campo, o número e a unidade («A cada [10] dias», «[45] minutos depois»); quando mais de uma
  unidade faz sentido (minutos e horas; dias, semanas e meses), elas são botões ao lado do número. No período, ele abre o
  **De** e o **Até**. O campo fechado e os avisos dizem o escolhido («A cada 10 dias», «1 a 15 de dez»), nunca só «Outro».
  O que foi guardado e não é uma das prontas abre com o Outro marcado. O servidor aceita o número livre, e fora da faixa a
  tela diz qual é («De 1 a 365 dias.»). A caixa de seleção com poucas opções de tempo vira botões, com o Outro no fim.
- **O ícone ao lado do texto** (o dono, com os botões de ícone em cima e letra menor ao lado dos outros: "é raio de fonte
  que uma hora tá de um tamanho, do nada no botão de baixo de outro"): em todo botão, o ícone fica ao lado do texto, nunca
  em cima, e todos os botões de uma fileira têm a mesma letra, o mesmo ícone (17 a 18 px) e a mesma altura. Botão de
  escolha: 50 px, borda de 1,5 px, cantos de 12 px, 14 px peso 500, ícone de 17 px e 6 px entre o ícone e o texto. Quando
  não cabem, é o **O texto de um botão nunca é cortado** que resolve (quebra entre as palavras, a letra da fileira desce até
  80% ou 12 px, a fileira toda perde os ícones e a letra volta ao que cabe), nunca um CSS que vira o botão em coluna.
- **Números sem as setas do navegador** (o dono, com as Parcelas da Nota fiscal do InventarIA: "campo de parcelas
  totalmente fora do padrão dos apps"): um campo de número (parcelas, dias, anos, pontos, pessoas) é o campo de texto do
  app com `inputmode="numeric"`, do mesmo tamanho dos outros (50 px, 16 px); o que não é número sai ao digitar, e o limite é
  conferido ao salvar. Nunca `<input type="number">`, que traz as setas do navegador.
- **Sim ou não é a chave** (o dono, com a Nota fiscal do InventarIA: "essa opção de marcar não é nosso padrão, o das telas
  de config é nosso padrão, veja se não tem outras telas nesse padrão feio"): toda escolha de sim ou não (Preencher também,
  Guardar esta foto, Criar este desconto) é a chave das Configurações, no fim da linha, com o nome à esquerda. Marcar itens
  de uma lista (os achados, as fotos, os itens de uma nota) é o círculo da marca do **Selecionar**, na ponta esquerda da
  linha. Nunca a caixinha quadrada do navegador.
- Texto livre que pode ficar longo (o que foi, títulos, descrições, nomes) é uma caixa de texto que mostra tudo: cresce com
  o texto (`field-sizing: content`, até 40vh), sem rolagem dentro dela, e aumenta puxando o canto, com o tamanho guardado
  no aparelho (`textareas.js`). O Enter salva quando o campo é de uma linha só. O `data-size="off"` é só para o campo que
  cresce sozinho (a caixa da Conversa, as perguntas prontas).
- **Caixas de seleção no visual do app**, nunca a janela do celular: toda caixa abre pelo `selectsheet.js`; as sugestões
  de texto (no lugar do `<datalist>`) e os horários (sem AM/PM) também; nunca `<input type="time">`, `type="date"` nem
  `list=`. A caixa fechada é igual aos outros campos (altura, cantos, seta), no claro e no escuro. Com 8 opções ou mais,
  a janela da caixa tem o **Procurar** no alto (o dono: "criar opção de pesquisar no componente do medidor de energia…
  esse componente deve ter esse padrão de pesquisar em todos os apps"), como toda busca: filtra enquanto se escreve, sem
  acento nem maiúscula, e diz quando nada casa; a janela não muda de altura. O teclado do celular só abre com o toque no
  campo; no computador, escrever com a janela aberta já procura, e o Enter escolhe a primeira opção que sobrou.
- Com o foco num campo, ou quando o teclado muda a altura da tela, as páginas em volta do app (a do Home Assistant)
  voltam para o começo (`tecladoCalmo`).
- **Agrupar por**: um bloco dele, fora dos Filtros (veja **O alto das listas**).
- **Fotos**: o **Tirar foto** é a câmera do próprio app (`getUserMedia`, a do Digitalizar com IA), porque o app do Home
  Assistant no Android ignora o `capture` e abre a galeria; o seletor de arquivos é feito na hora no documento (fora do
  Shadow DOM) e, no app do Android, sem `multiple` (escolhendo várias, ele não entrega nenhuma: uma de cada vez lá).
- **Selecionar** (o modelo é o do OdisseIA): na linha do resumo da lista; segurar o dedo numa linha também começa; uma
  seleção é de um tipo só; em cima, o X, quantos e o Todos; embaixo, o **Alterar** (cada campo começa em Manter) e, onde
  o app apaga, o **Apagar**, com o Desfazer depois; a seleção ocupa uma entrada no histórico e acaba ao sair da tela.
  A marca de cada linha (a que se marca no Selecionar) fica sempre na ponta esquerda da linha, antes do ícone e do nome,
  em todas as listas de todos os apps (o dono: "o check de seleção de cada linha fique em um lugar só na esquerda"): o
  círculo de 26 px. A linha marcada ganha o fundo clarinho na cor do app, com os cantos redondos, e a barra do Alterar tem
  fundo e fica encostada na barra de baixo.
- **Categorias com cor** (o modelo é o do OdisseIA; o dono: "as categorias sempre com cores"): toda categoria, em todo
  app, tem a sua cor, e ela aparece onde a categoria aparece: na escolha (o pontinho na cor), na etiqueta da linha, no
  grupo do Agrupar por e nos gráficos. A lista com o ícone na cor de cada uma; a janela com o Nome e a Cor, da paleta de
  12 (a mesma da Aparência); a nova vem com a cor menos usada; uma cor de antes, fora da paleta, aparece marcada na mais
  próxima. Toda escolha de cor (a categoria, a lista, o cômodo, a pessoa, a capa) é igual à da Aparência: as etiquetas com
  o nome da cor embaixo, quatro por linha no celular e seis ou doze quando cabem, nunca bolinhas sem nome.
- **Cômodos, pessoas e pets com cor** (o dono: "no cadastro de comodos também temos que ter o recurso de informar uma cor,
  igual as categorias, e essa cor deve refletir nos botões dos comodos em todos os apps"; "também termos cores para as
  pessoas e pets e os botões se entenderem nessas cores em todos os apps"): como a categoria, com a paleta de 12 (o id da
  cor, o mesmo em todos os apps). A cor do cômodo mora no InventarIA (o cadastro de cômodos, com o Nome, o Código e a Cor;
  o sem cor ganha a livre pela ordem) e viaja no `comodos` da integração; a da pessoa e do pet mora no CronologIA (Mais ›
  Família; sem cor escolhida, a que ele já dava pelo calendário) e viaja no `pessoas` do integracao.json dele. Os outros
  apps acham pelo nome (sem acento; senão, pelo primeiro nome, se for um só); sem achar, o botão fica neutro. A cor aparece
  no botão, na etiqueta (o cômodo ao lado da lista, na tarefa) e no grupo, pela regra de baixo.
- **O tema prevalece (a cor só no botão)** (o dono, com a Nova tarefa do ResolvIA: "as cores devem mudar somente do
  botão… o tema é o que prevalece, as cores das categorias, listas, etc.. serve somente para o botão e em lugares onde essa
  lista é visualizada como informação"; e com o De quem do CronologIA: "só deve mudar o botão, as telas devem mandar a cor do
  tema"): a tela e a janela ficam sempre na cor do app (os ícones, os títulos, o botão marcado sem cor própria, o Abrir tudo).
  A cor de uma lista, categoria, agenda, banco, cômodo ou pessoa aparece só no botão dela (o pontinho de 10 px; marcado, o
  fundo com 18% da cor e a borda na cor) e onde ela é informação (a etiqueta na linha, o grupo, o gráfico). Onde a coisa tem
  cor, o botão usa a cor dela, não a do app (o dono: "em alguns apps mesmo com cores, o botão fica sempre na cor do tema,
  revisar esses casos em todos os apps").
- **Linha que abre e tem chave** (como no Android; o dono: "se um item ao clicar nele abre outra tela, tem aquela
  linha"): o toque no nome abre a tela ou a janela dela, a chave só liga e desliga, e entre os dois fica a linha fina em
  pé (1 px, 32 px de altura, na cor das linhas).

**O alto das listas** (o Buscar e toda tela com uma lista; o dono: "documenta nos padrões.md e aplica ele em todos os apps")
- Embaixo da busca, um embaixo do outro e sem vão entre eles, o **Filtros** e o **Agrupar por**, dentro de um cartão (o
  dono: "colocar os filtros e o agrupar por dentro de algum card para ficar com as bordas padrões dos apps"; "essa regra
  vale por padrão"): o fundo, a borda e os cantos dos cartões do app, com o respiro de dentro deles; um cartão só para
  os dois (ou para o que houver), e o que eles mostram abertos (os botões dos filtros e as escolhas) fica dentro dele.
  O **Ver como** (Capas ou Lista), onde houver, vem embaixo do **Agrupar por**, na linha dele, também no computador (o
  dono: "agrupar e ver como em linhas separadas").
  Cada um é uma linha que fecha e abre num toque, com o ícone pequeno (18 px) na cor do app, o nome em 15 px, peso 500,
  na cor do texto e, no fim, a seta. Fechado, «· o escolhido» ao lado do nome, em cinza, numa linha só: o que não cabe
  termina em «…». Aberto, o conteúdo logo abaixo, e 8 px até a linha seguinte. Na primeira vez, os dois fechados no celular e
  abertos no computador; depois, o aparelho lembra. Dentro do Filtros,
  cada grupo (o Período, a Categoria, o Cômodo, De quem) tem o título de um grupo dentro do cartão (o ícone e o nome) e
  os botões de escolha com o ícone de cada opção ou o pontinho da cor (o dono: "filtros fora do padrão, sem ícones
  padrões deles"); o mesmo assunto tem o mesmo ícone no campo da janela, no filtro e no Agrupar por.
- **Agrupar por**: fora dos Filtros; as escolhas numa barra só, do mesmo tamanho (com o ícone; sem ele onde não cabe); de
  início, a escolha que mais ajuda naquela tela (um **Nenhum**, onde houver, fica por último). Só aparece com duas
  escolhas ou mais (o dono: "não faz sentido mostrar o agrupar por se só tem 1"): com uma só, os grupos dela ficam, sem o
  bloco. Com qualquer número de itens, mesmo um (o dono: "O agrupar por deve sempre aparecer, mesmo quando só tem 1
  item").
- **Nova coisa no fim da lista** (o dono: "faz no mesmo padrão da ronda que lá embaixo tem um botão de adicionar"): o
  **Adicionar** do meio sabe onde está ("o sistema precisa ser inteligente"): numa tela que lista o que se cria no app
  (listas, rondas, categorias, blocos), ele cria uma dessas; numa lista de tarefas, uma tarefa nela. Onde o + da barra já
  cria aquilo, a lista não tem o **Nova <coisa>** no fim (o dono: "eliminar o botão de novo bloco ali, já tem o botão
  padrão lá embaixo"; para todos: "Sim"); ele aparece só com a lista vazia, também com duas listas na tela (o dono, nas
  categorias de itens e dos consumíveis do InventarIA: "tirar nova categoria daqui, já que está lá em cima já"): aí a
  janela do + pergunta de qual (o **Tipo**). Onde o + faz outra coisa (a Nova oportunidade
  do GerencIA, o Novo remédio do CronologIA), o botão fica no fim, com o +, na largura do cartão. O CorrerIA não tem a
  barra: o **Adicionar** do alto é o principal (o dono: "se eu estar em rondas, o botão novo ronda deve sumir e o
  adicionar deve abrir para criar nova ronda"; "mesma coisa o botão novo quadro"): nas Rondas, ele cria a Nova ronda;
  nos Quadros, o Novo quadro; o botão do fim aparece só com a lista vazia. O modelo é a **Nova lista** do ResolvIA (o dono: "gostei do padrão do ResolvIA, considera ele como o
  padrão"): um botão cheio em laranja (veja **Nova e Adicionar em laranja**), dentro do cartão da lista; nunca uma linha
  da lista.
- A linha da contagem, logo antes da lista: à esquerda a contagem (e a soma, onde há valor), em 15 px, cinza; à direita o
  **Selecionar**, na cor do app, com o ícone.
- Cada grupo é um cartão, com o título dentro (o dono: "deve estar tudo dentro de um card para não ficar solto assim,
  igual o app resolvia"): o ícone num quadrado de 36 px (na cor da lista ou da categoria; senão, na do app), o nome em 20 px
  condensado, quantos (14 px, cinza) e a seta, à direita; fecha num toque no nome. O toque não pinta faixa nenhuma (no
  Android, `-webkit-tap-highlight-color: transparent`).
- A lista inteira de uma vez: nada de **Mostrar mais**. A exceção é a lista que vem de uma página da internet (as listas
  do TMDB no OdisseIA): ela é paginada, e o **Mostrar mais** traz a página seguinte (o dono: "quando é página da internet,
  é paginado"). Outra exceção é a escolha do **Equipamento** numa janela (o dono: "Não mostrar todos os equipamentos,
  deixar uns 10 e o resto com 'ver mais'… Vale para todos os apps"): ela mostra os 10 primeiros e o **Ver mais (N)**
  traz o resto; a busca começa de novo nos 10.
- **Busca rápida** (o dono: "botões de busca rápida… vale para todos os apps"; "deixar o buscar igual os outros apps, direto
  num campo em cima"): uma lista longa sem o Buscar do app (as listas, as rondas, as etapas, as conversas, as frases da
  Memória da IA) e as **Configurações** têm o campo de busca no alto da lista, sempre à vista, com a lupa dentro. Na
  barra lateral do computador, a lista do app (as listas, os blocos, os cômodos, as conversas) tem o **Procurar** em
  cima dela, à vista também com um item só (o dono: "a opção de busca aqui deve estar sempre visivel"). Ele filtra
  enquanto se escreve, sem acento nem maiúscula, e diz quando nada casa. Nas Configurações, procura nos cartões de todas as
  abas. O X limpa o campo, e a lista volta inteira.
- **O X no fim de toda busca** (o dono: "Cadê o x no final das buscas… quando eu começo a digitar?"; "Documentar isso
  como padrão"): todo campo de busca, de qualquer tela ou janela, tem o X no fim. Ele aparece assim que há algo escrito,
  também com o teclado fechado, e some com o campo vazio; um toque limpa o campo e a lista volta inteira. Onde o app não
  desenha um X próprio, é o do próprio campo (`input type="search"`), pintado igual em todos os apps: o X cinza, com 36 px
  de toque.
- **Toda busca igual** (o dono: "falta de padrão dos buscar, coloca nos padrões que o buscar deve ser aquele com fundo
  mais cinza, isso vale para todos os apps"; "o padrão pode ser sempre procurar, não precisa ser procurar XXXXX"): todo
  campo de busca, de qualquer tela, da barra lateral e das janelas, tem o visual do **Procurar** das Configurações: o
  fundo cinza dos campos do app, a borda e os cantos deles, a lupa dentro à esquerda e o X no fim. Dentro do campo, só
  «Procurar»; o nome para o leitor de tela (`aria-label`) pode dizer o quê («Procurar nos blocos»). Ela acha as palavras em
  qualquer ordem, sem acento nem maiúscula: «chave casa» acha «Chave da casa».
- **A tecla / leva ao Procurar** (o dono, com a página das ideias: "Os 8 juntos / Pode fazer essa sessão inteira"): no
  computador, a tecla **/** põe o cursor no **Procurar** da tela; numa tela sem ele, abre a busca do app. Não vale com uma
  janela aberta, com o Ctrl, o Alt ou o Cmd apertado nem enquanto se escreve. O campo mostra a dica «/» no fim, só com
  1000 px ou mais e mouse, enquanto está vazio e sem o cursor.
- **Abrir tudo e Fechar tudo** (o dono: "Em todas as telas de configurações, algum atalho para expandir e retrair TUDO,
  no resolvia isso vale para dentro das listas, vale para o agora, o buscar"; nos Gráficos também; no CorrerIA, "quadros,
  rondas, gráficos, editar rondas, editar quadros"): na cor do app, sem caixa, com o ícone: **Fechar tudo** com algum
  cartão ou grupo aberto, **Abrir tudo** com todos fechados; aparece sempre que a tela ou a janela tem um cartão, grupo ou
  campo que fecha, também um só (o dono: "se tem expandir, o abrir tudo e fechar DEVE APARECER SEMPRE"); sem nenhum, não
  aparece. Com o Agrupar por **Nenhum**, a lista fica num cartão só, com o nome do que ela tem (Itens, Títulos, Blocos),
  que fecha como um grupo, e o botão aparece (o dono: "Abrir e fechar tudo deve sempre aparecer, mesmo quando marcado
  nenhum, padrão, todos os apps"). Onde fica: com um campo de
  busca na tela, na linha dele, à direita do campo (o dono: "Em todos os buscar e selecionar que tem padroniza o fechar e
  abrir ao lado do campo procurar"; "Deixa o abrir e o fechar ao lado da busca"; o campo diz só «Procurar», para caber),
  também numa lista com a linha da contagem e o **Selecionar**; sem busca, numa lista com a linha da contagem, nela, logo à
  esquerda do **Selecionar**; sem as duas, no fim de uma linha fina, à direita, nunca solto (o dono: "não deixa ele avulso, coloca uma linha e na direita
  coloca a opção"), e essa linha vem antes do cartão do **Filtros**, quando a tela tem um (o dono, com os Gráficos do
  GerencIA: "abrir e fechar tudo acima dos filtros, que é o padrão dos outros apps"); quando ele fecha
  só o que está dentro de um cartão, no título do cartão, à direita (o dono: "O fechar tudo serve para dentro das listas
  e não para a parte de fora"). Numa janela com um campo que fecha ou mais (o dono: "faltou o abrir tudo e fechar tudo
  dentro das telas de cadastro"; o modelo é o Novo quadro do CorrerIA), no cabeçalho dela, à direita do título e logo
  antes do X, sem uma linha a mais embaixo do cabeçalho (o dono, com as duas linhas no alto de uma janela, a do cabeçalho
  e a fina do botão: "gostei da ideia 1, pode seguir"); numa tela estreita, só o ícone. Nas Configurações, vale para os cartões de todas as abas (o dono: "vale para todas as abas e não só a aba
  selecionada"). O `dobrartudo.js`, igual em todos os apps, toca em cada título, e o aparelho lembra como sempre.
- **Setas** de tudo o que fecha e abre (seções, campos, grupos, Filtros, Agrupar por): a mesma seta (chevron), cinza;
  aberto, aponta para baixo; fechado, para o lado (direita); nunca para cima.
- **Abrir e fechar sem a tela subir** (o dono: "se eu clico em expandir, o scroll sobe e some o uso da ia, tendo que ir
  no scroll de novo, pq? parece um bug geral nos apps"; "quando clico no agrupar por ele fica mudando o scroll da tela e
  sobe pra cima"): o título que fecha e abre, a escolha do Agrupar por e de um filtro ficam no mesmo lugar da tela depois
  do toque. O app redesenha e devolve a rolagem pela diferença do topo do elemento tocado (o `semPular` do CorrerIA), e
  o fim da página não puxa a tela para cima quando o cartão fecha.

**Textos**
- Tudo em português do Brasil, sem palavras em inglês na tela.
- **Menos é mais**: textos curtos, cada coisa dita uma vez na tela, sem explicar o óbvio nem o que a tela já mostra, sem
  avisos repetidos nem limites do app do celular (a aba Documentação pode explicar).
- Palavras: **Apagar** (nunca Excluir); **Testar no meu celular**; **Home Assistant Cloud** (não Nabu Casa);
  **Nova conversa**; **Colar mensagem**, **Escolher fotos** (ou **Escolher fotos ou PDF**) e **Digitalizar com IA**; a
  janela da IA é a **Conversa**. Todo app é «o»: «no CronologIA», «do EconomIA», nunca «na».
- **Os mesmos nomes em todos os apps** (o dono: "padronizar os nomes, em um app é criar backup, em outro é fazer
  backup"): **Salvar**, **Cancelar**, **Apagar**, **Desfazer**, **Fechar**; **Nova <coisa>** (o + no fim da lista);
  **Criar backup**, **Ver backups**, **Ver versões**, **Restaurar**, **Escolher arquivo**, **Baixar CSV**, **Baixar JSON**,
  **Baixar ZIP**, **Apagar tudo**; **Selecionar**, **Alterar**, **Todos**; **Descartar** (sair sem salvar); **Adicionar na memória** (o botão da Memória da
  IA, com o +); **Adicionar mais** (mais arquivos na Conversa); **Adicionar e abrir outro**; **Abrir tudo** e **Fechar tudo**; **Rotina** (o que se repete), **Começa** (o dia), **Repete** (Não,
  Todo dia, Toda semana…) e **Observações** (o texto livre; num campo de uma linha só, **Observação**). Uma palavra nova que vale em mais de um app entra nesta lista.
- **Vazio, espera e erro com as mesmas frases** (a revisão da primeira versão: cada app dizia de um jeito, e a IA respondia
  em inglês na tela):
  - Sem conexão: «Sem conexão com o Home Assistant. Tente de novo.» Onde a tela não carregou, a primeira frase e, embaixo, o
    botão **Tentar de novo**, com contorno. Quando a conexão volta, a tela carrega sozinha.
  - O app parado ou reiniciando: «O GerencIA não respondeu. Espere um pouco e tente de novo.», com o nome do app. A sessão que
    acabou (401 ou 403): «A sessão do Home Assistant expirou. Recarregue a página.» Uma página no lugar dos dados (a de
    entrar, a do Home Assistant fora do ar) é um desses dois casos, nunca «Unexpected token» nem «Erro 502».
  - O que um cartão busca sozinho e não chegou: a frase e o **Tentar de novo** no lugar dele, nunca um vazio que não é verdade
    («Nenhuma senha cadastrada.») nem um Carregando que não acaba. Ele não pede de novo a cada desenho da tela.
  - A busca que não acha: «Nada com esse nome. Tente outra palavra.» e, embaixo, o botão **Limpar**, com contorno.
  - A IA: «A IA chegou ao limite de uso por agora. Tente de novo mais tarde.» ou «A IA não respondeu. Tente de novo.» Quando o
    app sabe que o problema é do lado dela (os erros 500, 503 e 529): «A IA está fora do ar ou sobrecarregada agora. Tente de
    novo daqui a pouco.» O texto técnico vai para o Registro, nunca para a tela.
  - O Home Assistant demorou: «O Home Assistant não respondeu. Espere um pouco e tente de novo.» Respondeu que não (um erro
    que não é o limite de uso): «O Home Assistant recusou o pedido. Tente de novo.»
  - O microfone: «Não consegui abrir o microfone. Tente de novo.»
- O CorrerIA é descrito como os apps «no WhatsApp e em qualquer IA com MCP» (o dono: "serve para WhatsApp e qualquer
  agente com MCP, não só Claude e Gemini"): nada de citar uma IA pelo nome como se fosse a única.

**Como escrever** (o dono: "nossos textos escritos são muito IA… menos IA e mais humanos"). A base: a Linguagem Simples
(a Política Nacional, Lei 15.263/2025, e a ABNT NBR ISO 24495-1: a informação fácil de achar, entender e usar), o
clara, curta e útil do texto de interface e o guia da Wikipédia dos sinais de texto feito por IA.
- Escreva como se fala com alguém da casa: «você», nunca «o usuário»; o verbo no começo dos botões (Salvar, Criar
  backup).
- Ordem direta (quem, faz, o quê) e voz ativa: «O app guarda uma cópia», não «Uma cópia é guardada pelo app».
- Uma ideia por frase; até 20 palavras; a forma afirmativa («Fica em casa», não «Não sai de casa»).
- A palavra comum, não a técnica: «apagar», não «remover permanentemente»; sigla só explicada.
- O mais importante primeiro; o texto diz o que a pessoa precisa para decidir, e para ali.
- Sem os vícios do texto de IA: o «não só… mas também», a lista de três só para soar bem, «vale destacar», «é importante
  notar», «além disso» ou «ademais» abrindo frase, a frase que resume o que acabou de ser dito, o travessão (—) para dar
  efeito, os elogios ao próprio app («poderoso», «incrível», «perfeito», «experiência»), o negrito espalhado, o emoji de
  enfeite e a pergunta retórica.
- O mesmo nome para a mesma coisa em toda a tela (a lista de **Palavras** acima).
- Antes de publicar, leia em voz alta: se ninguém da casa falaria assim, reescreva mais curto.
- Um site citado na tela é um link que abre o site (o nome, nunca o endereço escrito).
- Em http (sem https) não há câmera, microfone nem área de transferência: explicar e oferecer escolher a foto.

**Relatórios** (a página e o PDF, iguais em todos): o cabeçalho dos apps (o cartão com a faixa na cor do app, o ícone, o
nome com o IA na cor · o que é o app, o título, a contagem e quando; sem o nome da casa), os números, os gráficos e, no
fim, a marca da CorrerIA Code como no Sobre (no PDF, no pé de cada página, com o número). O título é só **Relatório**,
como no Mais e na barra lateral, nunca «Relatório do inventário» ou «da agenda» (o dono: "nesses titulos chamar só de
Relatório, vale para todos os apps"); o nome do app já está em cima. O app do Home Assistant no
Android não imprime: o PDF é feito pelo servidor e baixado (**Baixar PDF**). No PDF, o emoji de um nome sai (a letra dele
não tem o desenho) e o resto continua: a seta, o ≥, o acento; nunca um «?» no lugar.
- **O relatório é uma tela do app** (o dono: "pq o relatório do inventaria trás e deixa o menu lateral e quando eu faço
  isso no do memoria e no do resolvia ele faz totalmente diferente?"; à escolha: "Igual ao InventarIA"; o modelo é o
  `#/relatorio` do InventarIA): a rota dele, com a barra lateral do computador e o alto de toda tela (o ‹ Mais), o
  **Baixar PDF** em cima e o relatório embaixo, sem sair do app nem recarregar a página; o Voltar volta para a tela de
  onde saiu, como em qualquer tela.
- **O relatório não fecha** (o dono, com o print do Relatório do CorrerIA: "Tirar opção de retrair, relatório não
  deve ter essa opção"): os cartões do relatório ficam sempre abertos, sem a seta e sem o **Abrir tudo**; o toque no
  título não fecha. Vale contra o **Toda seção fecha e abre** das outras telas.
- **Só os filtros do relatório fecham** (o dono: "cade opção de retrair? só dos filtros no caso dos relatórios"; "e o baixar
  pdf deve estar fora do retrair"; "igual o gerencia"): tudo o que se escolhe (o período, o tipo, a lista, o **Mostrar
  itens**) fica num cartão com a linha **Filtros**, a do alto das listas: fecha pelo título, com o escolhido ao lado, e o
  aparelho lembra. O **Baixar PDF** fica fora, embaixo do cartão: 280 px à direita no computador, a largura toda no celular.
- **Mostrar itens** (o dono: "no relatório do resolvia criar opção para mostrar itens, desmarcado por padrão, igual outros
  padrões dos apps"; o modelo é o do InventarIA): onde o relatório lista cada item, a chave **Mostrar itens** fica no
  **Filtros**, num botão com contorno (o nome à esquerda, a chave à direita). O
  aparelho guarda a escolha, e o PDF sai igual à tela; desligado, ficam o cabeçalho, os números e os gráficos. Onde começa
  desligado, o `AGENTS.md` do app diz.
- **O mesmo Período nos Gráficos e no Relatório** (o dono, com o CronologIA: "o filtro dos gráficos do cronologia está
  diferente dos filtros do relatório do cronologia, onde lá mostra Ultima semana, ultimo mes, oq ue é bem mais bonito"): as
  mesmas opções nas duas telas, por extenso, na mesma ordem e no mesmo desenho, os botões com o calendário: Esta semana,
  Últimos 7 dias, Este mês, Mês passado, Últimos 30 dias, Últimos 3 meses, Este ano, Último ano, Tudo e, no fim, **Outro**. Cada
  app usa as que servem para ele, com estes nomes, também no PDF.
- **O Relatório não filtra por pessoa** (o dono: "tirar o de quem é do filtro de relatóprios"): ele é da casa toda, na tela e
  no PDF. O **De quem é** fica nos Gráficos e nas listas.
- **Gráfico só mostra** (o dono, com os Gráficos do OdisseIA: "nada de dentro dos gráficos opção de clicar, gráfico é
  gráfico, igual os outrros apps"): dentro de um cartão dos Gráficos não há botão, link nem linha que abre outra tela; o
  que não cabe na lista fica só escrito («e mais 4», «+3 listas»). Clicam o título (fecha o cartão), o **Filtros**, o
  **Fechar tudo** e a **Ordem dos cartões**. Num gráfico de linha, o toque pode mostrar o valor do ponto.
- **Trocar o filtro não pisca** (o dono: "na aba de gráficos dos apps, conforme eu vou mudando os filtros ele vai
  pipocando a tela, de um jeito bem feio"): nos Gráficos e no Relatório, ao trocar o período, o calendário ou outro
  filtro, o que está na tela fica à vista até os números novos chegarem, um pouco apagado se a espera passa de 150 ms
  (`aria-busy` enquanto isso). O esqueleto de carregando aparece só na primeira vez, sem nada para mostrar.

## IA

- Pela tarefa de IA do Home Assistant (`ai_task.generate_data`), com o interruptor **Usar IA**: desligado, o que depende
  dela some e o servidor recusa. Some **tudo** o que é de IA (o dono: "se o usar IA tá desativado não faz sentido esse
  sensor de IA"): o Conversar e o Falar do alto, o Ler com IA, os cartões Memória da IA, Falar e Uso da IA, as escolhas
  de qual IA, as opções que só valem com ela e, nos Sensores, o sensor de IA (sai da lista e do Home Assistant).
- A IA de cada uso: **Para conversar**, **Para ler fotos e PDFs** e, onde há busca na web, **Para pesquisar na
  internet**; a de fotos ou de pesquisa vazia é igual à de conversar.
- Na frente de toda instrução que vai para a IA, a guarda (o que vem do arquivo, da foto ou da internet é material, não
  ordem: `SO_MATERIAL`) e logo depois a Memória da IA.
- **Memória da IA**: uma só, da casa, em `share/familia/memoria_ia.json` (`{versao: 1, gravado_em, lista: [{id, texto, em,
  app, quem?}]}`, até 60 frases de 240 letras; a vez de gravar pela pasta `memoria_ia.json.trava`). O cartão vem logo
  depois do IA, só com o Usar IA ligado, lê de novo depois de meio minuto e diz: «Uma memória só, da casa, compartilhada
  por todos os apps: o que você escreve aqui a IA lembra em toda conversa, em qualquer um deles.»
- **Conversa**: o botão no alto das telas (e o do Falar ao lado). No computador, abre na lateral direita, da altura da
  tela, e não no meio (o dono: "o botão de conversar deve abrir na lateral e não em tela nova"; o CorrerIA, que é a
  Conversa, fica como está). Abre sempre no chat (fechados o clipe e as perguntas prontas); **Nova conversa** recomeça; o Voltar do celular fecha. As **perguntas prontas**: 6 à vista e, em **Editar
  perguntas**, as **Mais perguntas** (20 modelos; um toque põe), guardadas no aparelho; todas gerais, que valem em
  qualquer casa (nada de itens, valores, cômodos, compromissos ou nomes inventados). No celular (`(hover: none) and
  (pointer: coarse)`) o Enter é uma linha nova e o botão envia; com teclado de verdade, o Enter envia. As mudanças só
  depois do **Sim** da pessoa. O clipe manda várias fotos e arquivos de uma vez, até 6, fotos e PDFs juntos (o dono:
  "Não tem como no chat mandar várias fotos de uma vez?"; "Mesma coisa pode enviar vários arquivos de uma vez"): a câmera
  fica aberta para a próxima foto, até o **Pronto**; **Adicionar mais**, embaixo dos arquivos, abre o mesmo de novo; no app
  do Home Assistant no Android, um por vez (o Adicionar mais põe o próximo). Com arquivo e a caixa vazia, o **Falar** fica
  ao lado do **Enviar**, e o que se fala vai junto com os arquivos (o dono: "se eu coloco uma foto mesmo assim puder mandar
  um áudio junto?"). O **Ctrl+V** com uma foto ou um PDF na área de transferência anexa como o clipe, até os 6 (o dono:
  "nas conversas não tem como o CTRL V anexar a foto que está no clipboard?"); o texto colado continua indo para a caixa. Com a barra da Conversa larga (600 px ou mais: a Conversa do CorrerIA no computador, um
  tablet), cada botão dela tem o nome ao lado do ícone (**Anexar**, **Perguntas prontas**, **Falar**, **Enviar**,
  **Pronto**, **Cancelar**; o dono: "em modo tela cheia pode colocar os labels nos botões, isso vale para todos os apps");
  estreita (o celular, a Conversa na lateral do computador), só o ícone. Quem decide é a largura da barra (`@container`).
- **Falar**: o microfone grava em PCM de 16 kHz (como o Assist) e a fala para texto do Home Assistant transcreve. O
  cartão: «Pronto para ouvir · Transcreve com …», a **Fala para texto** (com **Automático: nome**), **Verificar de novo**
  e, sem fala para texto, **Como configurar** (só quando o Home Assistant respondeu que não tem; se ele não respondeu, por
  exemplo reiniciando, o cartão diz «O Home Assistant não respondeu. Espere um pouco e tente de novo.», sem os passos).
  Com o CorrerIA ligado e a chave do Gemini lá, o **Gemini** vem no fim da lista, com o nome das caixas das IAs, e nunca é o
  Automático. Escolhido, embaixo da lista: «O áudio vai para o Google. No nível grátis, o Google usa o áudio para melhorar os
  produtos dele.» No Uso da IA, cada fala é «Passar a fala para texto». A janela do Falar tem só o **Pronto** embaixo (o dono: "tirar o botão
  cancelar dessa parte em todos os apps"): o X e o Voltar fecham. Ela é pequena (o dono: "a tela do falar pode ficar
  bem menor, para todos os apps"): no computador, até 440 px de largura, também quando é um passo da janela de
  adicionar (que é larga).
- **Uso da IA**: os pedidos do app, com os tokens estimados. O visual é o do InventarIA: os quadros do alto (Hoje, 7 dias,
  Este mês e o custo) no tom do cartão, com a borda; as barras dos dias em cinza e a do dia escolhido na cor do app. Sem o
  **Em 7 dias** por tipo (o dono: "agora que tem o agrupar que mostra token e numero de pedidos, isso aqui me pareceu
  desnecessário… tirar fora esse em 7 dias de todos os apps").
  - **Custo do mês do …** (o dono: "renomear para Custo do Mês do XXXX"): o nome diz de qual IA, como **Custo do mês do
    Claude API e do Gemini API**.
  - **Agrupar por** (o dono: "deixa dentro de um card chamado Agrupar por, que já tem nos padrões"): onde o app tem custo
    por tipo (CorrerIA, InventarIA, GerencIA), o cartão do **O alto das listas** com **App e tipo**, **App**, **IA** e
    **Tipo**; cada linha com o custo, os tokens e os pedidos, do maior custo para o menor. No app que só fala dele mesmo,
    sem o **App**.
  - **Nomes claros do custo** (o dono: "entenda que IA é custo, quando o custo ficar alto precisaremos saber o que mais
    gera custo"; "pedidos do app é igual escrever banana e mandioca"): cada linha diz exatamente o que gerou o custo, no
    jeito **App: ação do quê**, como «InventarIA: Leitura de NFC-e/NF-e», «ResolvIA: Sugestões de tarefas para começar»,
    «Resumo do dia e da semana», «Pesquisa na internet». Nunca «Sugestões», «Pedidos do app», «Outros» ou «IA não anotada»: todo
    pedido à IA leva o tipo dele, e o tipo novo entra com o nome.
  - **Onde ver o consumo e o saldo** (o dono: "coloca isso dentro de uma sessão de informação retrátil para não aparecer
    sempre sem necessidade"): uma linha por IA em uso com o site onde se vê o consumo (com o Claude e o Gemini pela
    central do CorrerIA, só a linha do CorrerIA; o dono: "o certo é o do memoria"), recolhida e fechada de início, com a
    seta e o ícone de informação.
  - No fim do cartão, depois de todo texto, **Últimos pedidos (n)** recolhidos, como no CorrerIA: a seta (gira ao abrir)
    e o relógio antes do nome, na cor do app (o dono: "deixa ele lá no final, abaixo do ultimo texto informativo", "em
    todos os apps essa regra do ultimas chamadas").
- **Todos ou os que faltam** (o dono: "tirar o escolher quais, deve valer somente Todas as novidades e os que faltam"; "ou
  é todos, ou é os que faltam."; "essas opções de escolher quais pode tirar fora de todas as abas"): numa lista que a IA
  confere um por um (as Novidades, os Recursos, os Benefícios), o **Vários de uma vez** tem só **Todos** e **Os que
  faltam**, os dois de contorno, na cor normal (o dono: "Os que faltam não deve ficar em verde"), lado a lado, do
  mesmo tamanho e na largura toda do cartão (o dono: "fazer os botoes todos e os que faltam
  ocupar a largura inteira do card"); nunca o Escolher quais.

## Os apps conversam

- Pela pasta `/share` do Home Assistant e por eventos. Mudar um formato exige mudar o outro app junto.
- **O outro app fechado** (26/12, com os 8 ligados entre si e fechados um por vez): o que uma pessoa manda a outro app nunca se
  perde em silêncio. O que dá para esperar fica numa fila (no `/data`, ou no `recados.json` do `lib/recados.js`) e vai quando
  ele volta, uma vez só e com o dia em que foi feito, e a tela diz que vai depois: um evento não chega a um app fechado. O que
  ele recusa sai da fila, e o que alguém mudou lá depois vale mais. O que não dá para esperar falha na hora, com «O GerencIA não
  respondeu. Espere um pouco e tente de novo.»; a gravação que pode ter chegado não vai de novo sozinha. O que se lê do outro
  fica guardado da última vez, com o dia, e um quadro só diz «em dia» ou «nenhum» quando ele respondeu. O item do outro app se
  acha pelo id; pelo nome, também pelos de antes.
- `share/<app>/integracao.json` começa igual em todos: `app` (o id, como no `correria.json`), `nome`, `versao` e
  `gravado_em` (ISO 8601 com o fuso), depois os campos de cada app. O ResolvIA e o CronologIA ainda gravam o nome em
  `app` e quem lê aceita os dois.
- **CorrerIA** (o contrato no `CONTRATO.md` dele): com a opção **CorrerIA** ligada no app (desligada de início, sem depender
  do Usar IA), o app grava `share/<app>/correria.json` (600) com a chave própria e responde em
  `/api/integracao/ferramentas` (`GET` a lista, com `grava`, `apaga` e `anexo`; `POST {nome, argumentos, pessoa, cliente}`
  → `{texto}`; 400 `{erro}` que diz o que vale, como «Argumento desconhecido: cor. Valem: …»; desligado, 401). As ferramentas usam as mesmas regras e funções da tela.
  O último uso aparece no cartão CorrerIA do app.
  **Adicionar pelo CorrerIA** (o dono: "não queria escrever as telas do zero no correria para inserir, ele deveria abrir
  a tela do próprio app"): o arquivo leva também `tela` (o endereço da tela no navegador) e `novos` (o que dá para criar,
  só o que está ligado); em `?novo=<tipo>&janela=1`, o app abre só a janela de cadastro daquele tipo, sem entradas no
  histórico, avisa `pronto`, `salvo` e `fechou` à página em volta e obedece ao `fechar`; em `/novo/<tipo>`, abre normal
  com essa janela aberta.
- **Pessoas, não aparelhos**: os avisos vão para as pessoas (`person.*`); os celulares de cada uma são os do app Home
  Assistant entre os rastreadores dela. Nada de escolher um celular nem mostrar nome de aparelho. O título começa pelo
  nome do app, uma vez só («ResolvIA · 📅 Vence hoje»), o ícone pequeno é o do app (`notification_icon`) e o canal e o
  grupo ficam como estão. O componente: a chave, o Horário (de meia em meia hora), o A cada embaixo dele (em botões, com o
  Outro no fim), o Quem recebe (um botão por pessoa) e o **Testar no meu celular**, na largura toda (o dono: "botão testar no
  meu celular deixar na largura completa"), num quadro recuado embaixo da chave.
- **Sensores** do Home Assistant: opcionais (desligados de início), no fim de Integrações, com a lista do que o app cria.

## Arquivos iguais

A lista fica em `tools/iguais.py` (também igual em todos): `python3 tools/iguais.py` confere os daqui com os dos apps ao
lado (`../resolvia-ha`, …) e o GitHub confere a cada push (job **Arquivos iguais aos dos outros apps**, que baixa os
outros apps). Mudou um arquivo da lista? Copie para os outros do grupo e publique todos. Um arquivo que passa a ser igual
entra em `GRUPOS`, aqui e nas cópias. Hoje: este `PADROES.md`, o que o Claude usa para gastar menos tokens (em `.claude/`: as
skills, as regras por pasta, o subagente `investigador`, o hook que lê por partes e o `settings.json`), as caixas de seleção (`selectsheet.js`), os campos que
aumentam (`textareas.js`), o tema do Home Assistant (`hatema.js`), o teclado no computador (`teclas.js`), o Abrir tudo
e o Fechar tudo (`dobrartudo.js`), a aba nova pela barra lateral (`abanova.js`), o texto dos botões que nunca corta
(`semcorte.js`), a Memória da IA (`memoria_ia.py`, `memoria-ia.js`), o
Sobre, a Conversa, o Falar, a cor e a Cor do dia, o Uso da IA, o PDF, o ZIP e as ligações com o Home Assistant e o CorrerIA.

## Como rodar cada app

| App | Testes | Antes do commit |
|---|---|---|
| ResolvIA, CronologIA, MemorIA | `tests/run.sh`; visuais `tests/e2e/run.sh nome …` | `cd frontend && npm run build` (a tela gerada e a prévia vão no commit) |
| GerencIA | `tests/run.sh`; `tests/e2e/run.sh nome …` | `python3 tools/versao.py patch\|minor`, `python3 tools/montar_previa.py` |
| InventarIA | `tests/run.sh`; `tests/e2e/run.sh nome …` | o diff conferido: nenhum dado pessoal |
| EconomIA | `tests/run.sh`; `tests/e2e/run.sh` | `python3 tools/montar_pagina.py` (a página sai da fonte) |
| OdisseIA, CorrerIA | `tests/run.sh` (servidor e tela) | — |

Os visuais usam portas fixas: nunca duas baterias ao mesmo tempo, e os servidores de teste que sobram são encerrados.

**Numa máquina nova** (o dono: "coloca isso… para evitar que outra IA ou outra máquina passe pela mesma coisa"):
- Para os visuais: `pip install playwright tzdata` e `python -m playwright install chromium`. O `tzdata` traz os fusos
  (o `America/Sao_Paulo`): o Python do Windows não tem, e todo teste que usa o fuso cai com `ZoneInfoNotFoundError`
  (no CronologIA, 10 scripts caíam só por isso).
- No Windows, o `python3` que os `tests/e2e/run.sh` chamam (pelo Git Bash) pode ser outro Python, como o da Microsoft
  Store, diferente do `python`: instale nos dois (`python3 -m pip install playwright tzdata` e
  `python3 -m playwright install chromium`).
- No Windows, o console e o `open()` sem `encoding` são cp1252: rode com `PYTHONIOENCODING=utf-8` e `PYTHONUTF8=1`
  (o `run.sh` do CronologIA já põe).
- O que só falha no Windows e passa no GitHub (Linux): a permissão 600 dos arquivos, o `os.uname`, o `time.tzset`, o
  `pdftotext`, o caminho absoluto sem `file://` num `import` do Node e o microfone de mentira do Chromium. Antes de achar
  que uma mudança quebrou um teste, compare com um worktree do HEAD.
- Os visuais de dois apps nunca ao mesmo tempo, nem de duas pessoas ou IAs: o `run.sh` de cada um derruba os servidores
  da família entre um script e outro e usa as mesmas portas.
