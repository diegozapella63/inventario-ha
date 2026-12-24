# Testes do InventarIA

Três camadas, todas rodando a cada push no GitHub (aba Actions, workflow **Testes**):

| Camada | Onde | Como rodar | O que confere |
|---|---|---|---|
| Unitários | `tests/unit/test_*.py` | `tests/run.sh unit` | cada parte do servidor (`inventario/app/server.py`) importada direto, sem Home Assistant: valores, quantidades, códigos, itens e cômodos (vários de uma vez em `test_u_itens_em_lote.py`), categorias, armazenamento, fotos, backups e versões, importar e exportar, IA (prompts, respostas, uso, sensor, configurações; o cômodo que a IA escolhe em `test_u_ia_comodo.py`), Falar, fotos da internet, novidades (e os apps do celular, em `test_u_apps_celular.py`: o sensor Último app usado pelo registro e o histórico do Home Assistant, a escolha da IA, a busca e o aviso), Conversar, integração com os outros apps, as ferramentas do CorrerIA (`test_u_ferramentas.py`: cada leitura e gravação, os erros, zonas e bens, a chave e o arquivo próprios), os sensores dos consumíveis e das garantias e a volta deles depois de o Home Assistant reiniciar (`test_u_sensores_casa.py`) |
| Integração | `tests/integration/test_*.py` | `tests/run.sh integration` | o servidor de verdade (processo próprio, portas livres) pelo HTTP: todas as rotas, segurança (Ingress, chave da integração, chave do CorrerIA e `/api/integracao/ferramentas` em `test_correria.py`), envios cortados e em partes, concorrência, e a conversa com um Home Assistant de mentira (`fake_ha.py`: estados, `ai_task`, `conversation`, fala para texto, avisos no celular, WebSocket do Assist, o registro completo e o histórico do sensor Último app usado em `test_novidades_apps.py`) e uma loja de mentira (`fixtures/site`) |
| Visuais | `tests/e2e/e2e_*.py` | `tests/e2e/run.sh` | as telas no Chromium (Playwright), como celular de 320 e 384 px, tablet e computador, claro e escuro: clica, digita, confere o que aparece e grava capturas de tela |

`tests/run.sh` roda as duas primeiras (só Python 3.12 ou mais novo, sem instalar nada; uns 2 minutos). Os visuais precisam de `pip install playwright && python -m playwright install chromium`; `E2E_JOBS=4 tests/e2e/run.sh` roda quatro de cada vez (uns 10 minutos). As capturas ficam em `$E2E_TMP/shots` e a saída de cada teste em `$E2E_TMP/logs`; no GitHub, no artefato **capturas-e-saidas** de cada execução. Sem o `E2E_TMP`, o `run.sh` cria uma pasta nova e a apaga quando tudo passa; com alguma falha, ela fica e o caminho aparece no fim.

Os testes não deixam lixo na pasta temporária: o `helpers.py` põe tudo o que o `tempfile` cria (as pastas de cada teste, a do servidor de cada `AppServer`, os perfis do Chromium do Playwright e o que os processos filhos criam) numa pasta só do processo (`RAIZ_TEMP`), que sai no fim, também quando um teste falha; o `tests/run.sh` faz o mesmo com uma pasta da rodada, e o `e2e/run.sh`, com uma de cada script.

Um clique ou uma leitura que não acha o que procura desiste em 8 s (o `set_default_timeout(8000)` do contexto, no `page()` do `e2e/e2e_lib.py`; o padrão do Playwright é 30 s); as esperas com `timeout=` próprio ficam como estão, e um download espera até 30 s. No GitHub, os visuais rodam em 3 máquinas ao mesmo tempo, cada uma com o `E2E_JOBS=3`: `E2E_PARTE=k E2E_PARTES=n tests/e2e/run.sh` roda um script a cada n, a partir do k-ésimo.

## Cobertura

`tools/cobertura.py` roda as três camadas e mostra quanto do `server.py` (por camada e no total), dos outros arquivos do servidor (`ferramentas.py`, `relatorio.py`, `pdf.py`) e do `app.js` (pelos visuais) os testes executam (cada arquivo fica acima de 95% das linhas); `--sem-visuais` pula os visuais. Só biblioteca padrão: o servidor é medido com `sys.monitoring` (`cobertura/sitecustomize.py`, Python 3.12+) e a tela com a contagem do próprio Chromium (`E2E_COV` em `e2e/e2e_lib.py`). As linhas que nenhum teste roda ficam em `faltam-server.txt` e `faltam-app.txt`, na pasta que ele mostra no fim. Com `--minimo 95`, falha se algum arquivo do servidor ficar abaixo de 95% das linhas; o GitHub roda `tools/cobertura.py --sem-visuais --minimo 95` no job **Unitários e integração** (os unitários e os de integração já passam de 95% em cada arquivo).

`tools/cobertura_tela.py` mede a tela inteira (o `app.js` e os outros `.js` de `inventario/app/web`) pelos visuais, em linhas, caminhos e funções, como nos outros apps da família: roda o `tests/e2e/run.sh` (todos, ou os nomes que receber) com `COBERTURA_TELA=<pasta>`, e o `e2e_lib.py` importa o `tests/cobertura_tela.py` (igual nos apps em Python), que liga em cada página a contagem do V8 (colhida antes de cada `goto` e ao fechar: o `main()` do `e2e_lib.py` fecha cada página no fim, senão o que veio depois do último `goto` não contava). `--linhas` e `--funcoes` mostram o que falta; `--juntar PASTA` só junta o que já foi medido; `--minimo 95` falha abaixo de 95%.

## A casa de teste

`fixtures/casa/` é uma casa **inventada** (6 cômodos, 38 itens, 9 fotos ilustradas): é a casa de todos os testes, da prévia (`tools/build_preview.py`) e do `dev/run.sh`. Nunca use dados, fotos ou valores reais do dono aqui.

`fixtures/site/` é uma loja de mentira para a busca de fotos na internet: páginas com JSON-LD, `og:image`, `twitter:image`, redirecionamento, gzip, imagem pequena demais e página sem foto.

## Peças

- `helpers.py`: `AppServer` (sobe o `server.py` num diretório temporário, com ou sem a casa de teste, com a IA simulada ou um `FakeHA`), `FakeSite`, `search_answer()` e utilidades.
- `fake_ha.py`: o Home Assistant de mentira (API do Supervisor e WebSocket); guarda cada pedido para os testes conferirem.
- `unit/_boot.py`: importa o servidor uma vez, com pastas temporárias, e zera o estado entre os testes.
- `integration/_boot.py`: um servidor por classe de teste.
- `e2e/e2e_lib.py`: `Run` (conferências, capturas, app no ar, páginas como celular ou computador) e `main()`. Se um teste para no meio, grava `<nome>-parou-N.png` de cada página aberta.

## Os testes visuais

| Arquivo | O que cobre |
|---|---|
| `e2e_funcoes` | as contas puras da tela (valores, quantidades, Falar sem IA, dados da internet, categorias, datas das novidades, a Cor do dia da família e a cor mais próxima de uma cor antiga) |
| `e2e_inicio_busca` | Início em 4 tamanhos, busca sem acento, filtros, ordem, endereço da busca |
| `e2e_agora` | 1.215.0: o que pede ação no Agora (Consumíveis acabando, Pendentes de lançamento e Novidades para ler) e o número vermelho na barra lateral e na aba, em 4 larguras, claro e escuro: a ordem, o contraste, nada cortado; o carrinho, o X da nota (com o Desfazer), o gasto que faltou e abrir a novidade tiram a linha e baixam o número; o cartão escondido e as partes desligadas não contam; 99+, um só e nenhum |
| `e2e_icones_botoes` | 1.215.0: nenhum botão perde o ícone por um CSS (no Relatório, no Tema, no Agrupar por, nos Filtros e na Nota fiscal, em 320, 360 e 390 px, claro e escuro): só o `semcorte.js`, medindo; nada cortado, 50 px também com o nome em duas linhas; a chave do Relatório com 50 × 30, uma por linha no celular |
| `e2e_pedidos_1215` | 1.215.0: o Nunca controlar em duas colunas; o lápis dos Gostos (a janela, o mesmo registro, o Amei que vira Odiei, o nome repetido, o Desfazer); o Cômodo e a Categoria um embaixo do outro nos Filtros; os botões do Tipo, do Tema e da Cor até a borda; o nome por primeiro e as Opções no fim de cada janela |
| `e2e_busca_tipos` | com mais de um tipo: o link de uma categoria escolhe o tipo dela (da casa, dos consumíveis, Veículos dos bens), o Filtros fechado diz o tipo e a categoria, uma ordem desconhecida fica a do maior valor |
| `e2e_busca` | zonas na busca, muitos itens (900: as linhas conforme rola, sem botão), limpar, Voltar, ordem por relevância, filtros pelo endereço |
| `e2e_itens` | ficha, cadastro com foto, salvar e adicionar outro, editar, mover, duplicar, excluir e desfazer, conflito, rascunho, atalhos |
| `e2e_editor` | cada campo do cadastro: avisos, quantidades, valores, valor por unidade, detalhes longos, categoria nova, Cancelar |
| `e2e_fotos_item` | várias fotos, limite de 12, capa, tirar, colar, arrastar, arquivo que não é imagem, fotos do cômodo no cadastro |
| `e2e_ficha` | galeria, foto grande e setas, link do cômodo, foto da internet com o site, sem foto, celular e computador |
| `e2e_comodos` | lista, a ordem pela alça, novo, editar pelo lápis da lista (nome, código, foto), excluir, zonas, barra lateral |
| `e2e_fotos_comodo` | fotos do cômodo: adicionar, legenda, capa, subir, tirar; os itens de cada foto no visualizador; o mesmo cômodo mudado em dois aparelhos |
| `e2e_organizar` | a alça sempre na lista (sem o Organizar), ordem gravada, as setas na alça, Início, barra lateral, relatório e outro aparelho |
| `e2e_comodos_lista` | Mais › Cômodos: o Procurar (nome e código; a alça some), o lápis abre o Editar cômodo sem sair da lista, a linha abre o cômodo (sem o Editar cômodo no alto), arrastar grava a ordem, 320 px e computador |
| `e2e_pessoas_cor` | 1.210.0: no Quem recebe, a pessoa achada pelo nome no `pessoas` da CronologIA (o arquivo de mentira) com o pontinho na cor dela e, marcada, o fundo na cor; a sem cor com o ícone; a régua contra o botão sem cor; a cor do app igual, 390 e 1280 px, claro e escuro |
| `e2e_comodos_cor` | 1.209.0: a Cor no Novo cômodo e no Editar cômodo; o pontinho na cor do cômodo em Cômodos, no alto do cômodo, na linha do item e na barra lateral; o botão do cômodo no Novo item e no Filtros pela régua contra o da categoria, o fundo marcado na cor e a cor do app igual, 390 e 1280 px, claro e escuro |
| `e2e_bens_selecionar` | Bens › Selecionar: a linha da contagem, o Alterar com o Tipo e a Garantia até (Em 1 ano, Outra data no mês do app, Sem garantia), o Desfazer, o Todos, segurar o dedo, sem a Garantia ligada só o Tipo |
| `e2e_zonas` | zonas ligadas do começo ao fim: sugestões, a última zona do cômodo, subtotais, relatório, desligar |
| `e2e_desfazer` | Desfazer em excluir, mover, foto e dados da internet; avisos empilhados e com janela aberta |
| `e2e_salvar_pergunta` | «Salvar as mudanças?»: o Salvar grava e fecha (Editar item pelo Esc, Pôr à venda pelo X), o Voltar de novo fecha sem salvar, sem mudança fecha direto, o Enter no Valor da venda grava |
| `e2e_catalogar_falar` | Catalogar itens com IA de ponta a ponta (sem cômodo, a IA escolhe o da foto); Falar com microfone de mentira (cada item no seu cômodo; sem cômodo, nada é gravado); Adicionar nos cômodos sem Adicionar bem; IA desligada: sem Falar e Adicionar direto no item; microfone bloqueado |
| `e2e_preencher_ia` | Preencher com IA no cadastro: o que preenche, o que fica, sem foto, IA desligada |
| `e2e_ia_falhas` | a IA falhando (cota, fora do formato, erro, nada) no Catalogar, no Preencher e na busca; Home Assistant fora do ar |
| `e2e_falar_ha` | Falar com o Home Assistant de mentira: fala para texto escolhida, erros, áudio curto, idioma; sem uma IA que responda, o app separa (e o Adicionar e o painel Falar dizem isso); IA desligada, o Falar some e o servidor recusa |
| `e2e_camera` | câmera dentro do app no Android, várias fotos, Voltar, sem câmera, navegador do celular, computador |
| `e2e_internet` | Buscar na internet: fotos e dados do produto na ficha e no editor, Desfazer, sem fotos, sem busca, IA desligada |
| `e2e_novidades` | Novidades na própria ficha: só as 3 mais recentes, tipos, datas, fontes, boato, guardadas ao abrir de novo, Buscar de novo, fechar no meio, erro, IA desligada |
| `e2e_novidades_todos` | Novidades (no menu Mais): o mesmo equipamento em vários cômodos numa linha só, só Eletrônicos, sem escolher categorias, item de outra categoria fora da lista, conferir todos com a IA escolhendo, andamento, Parar, deixados de fora (no fim, recolhidos, com a contagem; abertos, ficam abertos enquanto a tela está aberta), Limpar com confirmação, aba some sem IA |
| `e2e_pareceres_lote` | Pesquisas da IA › Pareceres: as abas pelo toque (o endereço junto), o Parar no meio da avaliação de vários (os já avaliados ficam; os botões voltam), a janela de um consumível sem parecer (avalia na hora), o Avaliar de novo e o Ver item |
| `e2e_novidades_apps` | Novidades › Apps do celular: a opção em Opções (desligada de início), a seção em Mais > Novidades (os apps de exemplo sem Home Assistant), conferir todos com os apps, a janela de um app (o guardado, sem chamar a IA), Deixar de fora (vai para os deixados de fora, recolhidos) e Acompanhar (volta e busca), em 320 px e no computador; desligada, some |
| `e2e_novidades_ajustes` | Opções > Novidades com o aviso no celular da família: Usar novidades, Conferir sozinho com o Horário (sem AM/PM) e o A cada em botões, com o Outro (o número, a faixa e o que volta ao recarregar), Avisar no celular, Quem recebe (um botão por pessoa, do mesmo tamanho, lado a lado; ligar começa com quem está na tela; sem celular, diz onde ligar) e Testar no meu celular (o de quem está na tela; sem celular, inativo) na largura toda, embaixo, em 384 e 320 px e no computador; desligadas, somem do menu e da ficha; IA desligada, o painel some; o link do aviso abre o app em Novidades (mensagem do painel do Home Assistant) |
| `e2e_bens` | Mais > Bens: vazio, o primeiro bem cria a área (BEN, no fim), cadastro de um bem só com o Tipo (sem Cômodo nem Categoria), o filtro Tipo da busca, o gráfico só dos bens (os da casa sem eles), Adicionar bem no menu do +, Usar bens desligado (somem de tudo, sem apagar) e ligado de novo, Imóveis/Veículos/Outros com totais, patrimônio do Início, fora de Cômodos, ficha, busca, Mover e Desfazer, relatório à parte, gráficos, 320 px e computador |
| `e2e_conversar` | Conversar: botão ao lado do microfone, ideias, Enter, resposta formatada, da ficha, erro, ditar, computador, IA desligada |
| `e2e_graficos` | Mais > Gráficos: números do alto, mês a mês (tocar mostra o valor) e, no fim, Onde está o valor (fechado de início): cômodos e categorias do maior para o menor, itens mais valiosos, cada linha abre a sua tela, 320 px e computador |
| `e2e_mais` | o menu Mais (Bens, Gráficos, Novidades, Categorias, Relatório, Configurações, Sobre), Voltar, endereços antigos; Configurações: as abas na ordem da família (abre em Integrações), botões 280×44 alinhados, exportar CSV/JSON/ZIP, backup e restaurar, versões, importar; Dados na ordem da família e Começar do zero (pergunta antes, apaga tudo, a versão de antes traz de volta) |
| `e2e_sobre` | Mais > Sobre, a última linha do menu: CorrerIA Code, por que CorrerIA, os sete apps (cada um para o seu GitHub, com o IA em destaque e uma linha; o InventarIA com "Este app" e a versão), Meu GitHub, os 8 links abrindo fora, Voltar e ‹ Mais de volta ao menu, 320 e 390 px e computador, claro e escuro |
| `e2e_selecao` | as caixas de seleção (`web/selectsheet.js`, igual nos outros apps): tocar abre a janela do app (não a do celular), título, opções, a atual marcada, cores do app no claro e no escuro; escolher filtra a busca e grava a IA; Voltar, X e tocar fora fecham só ela; numa tela de Configurações, o Voltar seguinte é o do app; no computador, no meio e pelo teclado; a caixa fechada igual aos outros campos (altura, cantos, a seta na cor do tema, o texto inteiro) no Buscar, em Configurações, no Editar item, no Mover e no Catalogar, em 384 e 320 px, claro e escuro |
| `e2e_sugestoes` | as sugestões de zona no visual do app (sem `list=`, a lista do celular): no Editar item, no Mover e no Catalogar (a zona da foto e a de cada item lido), logo abaixo do campo e da largura dele, até 6, filtrando sem acento, as outras ao entrar num campo com zona; tocar preenche e grava, o foco fica no campo; sair do campo e Esc fecham só a lista; setas e Enter no computador; 384 e 320 px, claro e escuro |
| `e2e_selecionar` | Buscar › Selecionar como no ResolvIA: marcar vários, Todos e Nenhum, um Alterar com Cômodo, Categoria e Zona começando em Manter (a categoria e o cômodo juntos, código novo, zona nova ou sem zona), com Desfazer; o filtro tira da seleção o que sumiu; bens de fora; o Voltar e o X saem; celular estreito |
| `e2e_linha` | os botões na linha: nos Consumíveis, o − e o + de um dia (a linha muda na hora, grava uma vez, o Dura até anda junto, o Desfazer); com 320 px, o ⋯ com o − e o + numa janela, numa linha só; num cômodo e em Bens, o Pôr à venda; num item à venda, o ⋯ (celular) ou os três na linha (computador) com o Vendido, o Alterar venda e o Tirar da venda, as janelas de sempre; os valores alinhados no computador |
| `e2e_itens_venda` | 1.170.0: na tela Itens, o Pôr à venda na linha (celular e computador), o ⋯ de um item à venda com o Tirar da venda e o Desfazer; o Buscar continua só com os links |
| `e2e_vendas_sel` | Vendas › Selecionar (na linha da contagem, segurando o dedo, com os bens à venda, o Todos e o Nenhum) e o Alterar N itens: o Percentual sobre o valor em Manter, os atalhos e o Outro dão o preço de cada um pelo valor dele, o sem valor fica, o Como vão ficar por último e que fecha, o Desfazer; 384 e 320 px e computador |
| `e2e_vendas_pct` | o Pôr à venda com o Percentual sobre o valor (os prontos, o Outro, o recusado, o preço escrito à mão vale), o Tirar da venda com o Desfazer, o Vendido sem o GerencIA com a Outra data (e as recusas; o toque na data depois do aviso do valor), vários à venda pelo Selecionar com o Desfazer |
| `e2e_dur_lote` | Consumíveis › Selecionar › Alterar com a Duração estimada: começa em Manter, os atalhos e o número escrito somam ou tiram dias de cada um (o Dura até anda junto; nunca abaixo de 1 dia), o sem duração fica, o número errado não deixa aplicar, o Desfazer volta; 384 e 320 px |
| `e2e_selecao_janela` | As caixas de seleção dentro de uma janela (Editar item, Mover): a folha das opções abre por cima, muda o valor pelo toque e pelo clique; o Voltar e o Esc fecham só a folha |
| `e2e_backups` | lista de backups, restaurar um antigo, pasta share indisponível |
| `e2e_nfce_1216` | 1.216.0: a Nota fiscal que tira o IMEI do nome, renova o consumível que a casa já tem (o **Você já tem: renovar**), avisa que a nota já entrou e lança o gasto uma vez só; as escolhas com o fundo cheio, o nome num campo que cresce e nada cortado, em 7 larguras, claro e escuro |
| `e2e_dados_estragados` | 1.216.0: o arquivo dos dados estragado (o app volta à versão que abre, o cartão do Agora com o Ver versões e o Entendi) e nenhuma versão que abre (nada é gravado por cima, o Exportar e o Criar backup desligados com o porquê, o restaurar e o importar trazem tudo de volta), em 4 larguras, claro e escuro |
| `e2e_versoes` | versões anteriores: nenhuma, várias, os motivos, restaurar cada uma |
| `e2e_importar_partes` | backup em partes, só fotos, cancelar no meio, progresso |
| `e2e_correria` | Integrações > CorrerIA em 390 px e no computador, claro e escuro: desligado de início, sem depender do Usar IA, ligar grava `share/inventario/correria.json` e desligar apaga (e a rota responde 401), a chave alinhada com as outras, a linha do último uso ("Claude usou hoje às 9:41") que muda sozinha, e um item cadastrado pelo CorrerIA que aparece na busca sem recarregar, com a origem Pelo CorrerIA e quem cadastrou |
| `e2e_ajustes` | Integrações com o Home Assistant de mentira (IA, Falar, uso, sensores, Usar IA), Aparência (o tema no aparelho; a cor do app para a casa toda, gravada no servidor; as 12 cores da família; a Cor do dia: ligada de início, a cor de cada dia, a virada da meia-noite, escolher uma cor desliga; a primeira vez adota a cor do aparelho, e uma cor antiga vira a mais próxima; o index.html pinta antes do app.js), Opções (zonas), Categorias (tela própria) |
| `e2e_uso_ia` | painel Uso da IA: dias, barras, tipos, últimas chamadas, links do provedor |
| `e2e_relatorio` | o padrão dos relatórios dos apps: o cabeçalho (o app, o título, a contagem e quando), os números, os gráficos da tela Gráficos (as partes somam 100%), os cômodos na ordem da casa, as fotos liga/desliga (e o menu Mais só diz "com fotos" com elas ligadas), Baixar PDF (o arquivo do servidor, com as fotos ou sem, na cor do app; não abre a impressão), Mostrar fotos e Baixar PDF do mesmo tamanho, a marca da CorrerIA Code no fim, zonas e a impressão do navegador |
| `e2e_relatorio_itens` | o relatório e os Gráficos no computador: o Mostrar itens (ligado de início; desligado, sem as tabelas dos cômodos e sem o Mostrar fotos, na tela e no PDF, e o aparelho lembra), os três botões com 280 px e, no celular, as chaves lado a lado e o Baixar PDF embaixo; o mosaico (cada cartão na coluna mais curta, logo embaixo do anterior; as duas colunas terminam juntas; fechar um cartão refaz), no celular uma coluna |
| `e2e_navegacao` | abas, arrastar para o lado, Voltar, endereços que não existem, atualização vinda de outro aparelho |
| `e2e_teclado` | N, /, Esc, Ctrl+Enter, setas, Tab preso na janela, foco de volta, Enter nos formulários |
| `e2e_teclas` | o `teclas.js` no computador: da busca aos resultados com as setas (Home, End, para cima volta ao campo, o Tab e o Shift+Tab saem da lista, o Enter abre), o F2 abre o Adicionar (com uma janela aberta, nada), as setas para cima e para baixo nas escolhas do Cômodo (a linha de baixo, na mesma coluna; nas pontas, o campo de antes ou o seguinte), o F4 toca no Salvar e a dica «Salvar item (F4)» |
| `e2e_teclado_fora` | o teclado do celular: com o foco num campo de texto, a página em volta do app volta para o começo |
| `e2e_economia` | Compras no EconomIA na ficha do consumível (um EconomIA de mentira): as linhas, Pôr na lista e Repor |
| `e2e_memoria_anotacoes` | Anotações no MemorIA na ficha do item (um MemorIA de mentira): o cartão em Integrações desligado de início, os blocos ligados, a folha no papel do bloco e o item sem bloco |
| `e2e_acessibilidade` | nomes dos botões de ícone, aria-current, janelas com nome, imagens com alt, abas e chaves |
| `e2e_erros` | servidor fora do ar ao abrir, erro ao gravar sem perder o digitado, resposta lenta |
| `e2e_boasvindas` | primeiro uso: criar o primeiro cômodo e importar backup (e o que veio nele, ligado) |
| `e2e_tablet` | todas as telas no tablet, retrato e paisagem |
| `e2e_computador` | layout do computador em 1280 e 1920: barra lateral, botões do alto, janelas |
| `e2e_telas` | todas as telas e janelas em todos os tamanhos e temas: nada passa da largura, janelas cabem, botões não se sobrepõem nem cortam |
| `e2e_adicionar_topo` | o botão laranja do alto diz sempre «Adicionar» em cada tela (1280 px), com a ação, o aria-label e o title de cada uma; o + da barra com os mesmos nomes no celular |
| `e2e_visor_tema` | a foto grande (o visor das fotos do cômodo) com as cores do tema, claro e escuro, em 390 e 1280 px |
| `e2e_previa` | a prévia montada por `tools/build_preview.py` |
| `e2e_por_dentro` | o `Run.por_dentro` (o `window.INV_T`: as funções e as variáveis de dentro do `app.js`, só nos testes) e o `INV_FAKE` (a API trocada por dentro) |
| `e2e_cob_base`, `e2e_cob_moldura` | a cobertura da tela: o que quase nunca acontece nas funções de base, nas rotas, nos endereços, no alto das telas, nas janelas e nas sugestões |
| `e2e_cob_pesq`, `e2e_cob_vendas`, `e2e_cob_busca`, `e2e_cob_config` | a cobertura das Pesquisas da IA, das Vendas, do Buscar e das Configurações: os erros, as respostas velhas, os Desfazer que falham |
| `e2e_cob_ficha`, `e2e_cob_editor` | a cobertura da ficha (a câmera, as fotos da internet, os Recursos, as Novidades, a FIPE, as Compras, as Tarefas) e do editor (mover, o consumível e o bem novos, a leitura da IA, o conflito) |
| `e2e_cob_conversa`, `e2e_cob_catalogar` | a cobertura da Conversa (as perguntas prontas, os arquivos, o microfone, o Falar) e do Catalogar (a leitura velha, a revisão, o Adicionar, o Falar sem microfone e sem a IA) |
| `e2e_cob_iguais` | a cobertura dos arquivos iguais em todos os apps (`abanova.js`, `textareas.js`, `hatema.js`, `dobrartudo.js`, `selectsheet.js`, `teclas.js`): o app dentro de um painel de mentira e janelas novas onde cada um carrega do zero |
| `e2e_cob_comodos` | a cobertura da foto do cômodo (as setas, deslizar, a capa, a legenda, tirar do cômodo), do Novo e do Editar cômodo, do Adicionar de cada tela, dos backups, das versões e do Apagar tudo |
| `e2e_cob_soltos` | a cobertura dos toques, das chaves e das teclas que a tela trata num lugar só: o botão de um item que sumiu, a seleção que acabou, cada chave das Opções ligada e desligada, o servidor que não grava, as abas, o `/` e o N |
| `e2e_cob_importar` | a cobertura do Importar (o arquivo que não é backup, a conexão que oscila, cancelar e continuar, só fotos, trocar; o envio de mentira), da Nova tarefa no ResolvIA, do mês da Outra data, dos links do painel e das telas com dados que quase nunca aparecem |
| `e2e_cob_restos`, `e2e_cob_fim`, `e2e_cob_janelas` | a cobertura do resto: a casa sem cômodos, as áreas vazias, o Uso da IA quase vazio, a Tabela FIPE com erro, o movimento reduzido, o Falar sem número, a Conversa com a ficha aberta, as janelas sem histórico ou fechadas pelo navegador, o foco que não volta, apagar uma categoria com itens |

## Ao mudar o app

- Mudou o comportamento: ajuste o teste que confere aquilo, ou crie um. Achou um erro: escreva o teste que pega o erro antes de corrigir.
- Tela nova ou janela nova: inclua em `e2e_telas.py`.
- Conferências em português, dizendo o que se espera ("Desfazer volta tudo"), para a saída ler como uma lista do que o app faz.
