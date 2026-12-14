# Instruções para quem for mexer neste repositório (pessoas ou IAs)

> Leia também o `PADROES.md`: os padrões da família, iguais em todos os apps. Este arquivo diz o que é só deste app e como cada padrão é feito aqui. O que mudou em cada versão (o pedido do dono e os nomes das funções) está no `HISTORICO.md`: procure nele (grep) antes de mexer numa parte; a versão nova entra no fim dele.

InventarIA é um app (add-on) do Home Assistant para o inventário da casa: cômodos (com zonas), itens com fotos, valores e categorias, relatório em PDF, leitura de fotos por IA, fotos da internet, novidades dos produtos, Conversar (chat com a IA) e Falar. Faz parte de uma família de apps do mesmo dono, que conversam entre si pelo Home Assistant:

| App | Repositório | O que é |
|---|---|---|
| InventarIA | `diegozapella63/inventario-ha` (este) | inventário da casa: cômodos e itens com valor |
| ResolvIA | `diegozapella63/resolvia-ha` | listas de tarefas; liga uma tarefa a um cômodo ou a um item daqui |
| CronologIA | `diegozapella63/cronologia-ha` | calendário, rotinas, remédios, placar (recebe cômodos e itens pelo ResolvIA) |
| GerencIA | `diegozapella63/gerencia-ha` | finanças; soma os itens daqui no patrimônio ("Bens da casa"), depreciados por categoria |

O Home Assistant instala direto do GitHub (`repository.yaml` + `inventario/config.yaml`), a partir da branch `main`: o que está em `main` é o que os usuários recebem.

## Estrutura

```
inventario/config.yaml        versão e opções do app
inventario/CHANGELOG.md       o que mudou em cada versão (o HA mostra ao atualizar)
inventario/DOCS.md            manual do usuário (aba Documentação no HA)
inventario/app/server.py      servidor HTTP (Python, só biblioteca padrão): dados, fotos, IA, backups, integração
inventario/app/web/           a tela: index.html, app.js (JavaScript puro, sem build), style.css, fontes
inventario/app/relatorio.py   o Relatório do inventário em PDF (Baixar PDF): os números, os gráficos e os cômodos
inventario/app/ferramentas.py as ferramentas do CorrerIA (WhatsApp, Claude e Gemini): a lista e as regras; grava pelo Store do server.py
inventario/app/pdf.py         PDF feito à mão (Helvetica, A4, fotos JPG): o mesmo arquivo do GerencIA; ao mudar, copie para lá
inventario/app/web/selectsheet.js  as caixas de seleção no visual do app: arquivo igual em todos os apps (no ResolvIA e
                              no CronologIA, frontend/src/selectsheet.js); ao mudar, copie para os outros
inventario/app/web/textareas.js    os campos de texto aberto aumentam puxando o canto e guardam o tamanho no aparelho:
                              arquivo igual em todos os apps (data-size="off" deixa um campo de fora, como a conversa)
inventario/seed/              ponto de partida vazio (LEIA-ME); nunca coloque dados reais aqui
tests/                        testes unitários, de integração e visuais (veja tests/README.md)
tests/fixtures/casa/          a casa de teste, inventada: usada pelos testes, pela prévia e pelo dev/run.sh
dev/run.sh                    sobe o app no computador com a casa de teste e a IA simulada
preview/preview.js            o servidor imitado em memória da prévia (mesma tela, sem servidor)
tools/build_preview.py        monta a prévia numa página só (casa de teste, ou outra pasta)
tools/demo.py, shots_readme.py  casa de exemplo e as capturas do README (docs/)
tools/make_logo.py            desenha icon.png e logo.png
.github/workflows/testes.yml  roda os testes a cada push (aba Actions)
docs/                         capturas de tela do README (de uma casa de exemplo)
```

Os dados ficam em `/data` (JSON e as fotos em JPG), backups em `/share/inventario` e versões automáticas a cada 10 minutos de uso.

## Rodar no computador

```
dev/run.sh              # http://127.0.0.1:8099, casa de teste, IA simulada
dev/run.sh --vazio      # como numa instalação nova
dev/run.sh --limpar     # volta ao começo
```

À mão: `cd inventario/app` e `INV_DEV=1 INV_DATA=/tmp/i/data INV_SEED=../../tests/fixtures/casa INV_WEB=./web INV_SHARE=/tmp/i/share INV_MEDIA=/tmp/i/media INV_AI_MOCK=1 python3 server.py`. `INV_PORT` muda a porta; `INV_URL_INTERNA` é o endereço que os outros apps usam. Outras variáveis (para testes): `INV_HA_API`/`INV_HA_WS`/`SUPERVISOR_TOKEN` apontam para outro Home Assistant (o `tests/fake_ha.py`), `INV_MOCK_SEARCH` é um JSON com a resposta da busca na internet, `INV_WEB_ALLOW_LOCAL=1` deixa baixar fotos de 127.0.0.1, `INV_ALLOW` libera IPs fora do Ingress, `INV_HOJE` (AAAA-MM-DD) fixa o "hoje" das novidades (os testes usam 2026-11-04, para as datas de exemplo não envelhecerem), `INV_MOCK_NEWS` é um JSON com a resposta das novidades e `INV_NEWS_TICK` (segundos; 1800 de início) é de quanto em quanto tempo o servidor olha se está na hora de conferir as novidades sozinho.

## Testes

```
tests/run.sh                        # unitários e integração (só Python, ~40 s)
tests/e2e/run.sh                    # visuais (pip install playwright; python -m playwright install chromium)
E2E_JOBS=4 tests/e2e/run.sh e2e_itens e2e_telas   # só alguns, quatro de cada vez
E2E_JOBS=4 tools/cobertura.py       # tudo, com a cobertura de cada arquivo do servidor e do app.js (cada um acima de 95% das linhas)
```

Tudo roda no GitHub a cada push (workflow **Testes**; as capturas ficam no artefato da execução). Detalhes e a lista do que cada teste cobre: `tests/README.md`. Mudou o comportamento, ajuste ou crie o teste; achou um erro, escreva o teste que o pega antes de corrigir; tela ou janela nova entra em `tests/e2e/e2e_telas.py` (confere 320 px a computador, claro e escuro).

## Checklist de toda mudança

1. `git pull --rebase` antes de começar: outras sessões (pessoas ou IAs) também publicam aqui.
2. Implementar. Servidor: só biblioteca padrão do Python (roda em `python:3.12-alpine`). Tela: `inventario/app/web/app.js`, sem build. A prévia usa a mesma tela: se a mudança depende do servidor, imite em `preview/preview.js`.
3. Testar: `tests/run.sh` e os visuais que tocam a parte mudada (ou todos). Olhar as capturas no celular de 390 px e no computador, no tema claro e no escuro. Se mexer nas rotas `/api/integracao/*`, rode os testes do GerencIA e do ResolvIA que usam o InventarIA (`tests/e2e/run.sh bens_e2e bens_graf cats_inv` no `gerencia-ha`; `npm test` no `resolvia-ha`).
4. Subir a versão num lugar só: `inventario/config.yaml` (`version:`). O `server.py` lê de lá (`VERSION`; na imagem, o Dockerfile copia o config.yaml para /app), e a prévia também. Correção = patch (1.18.0 → 1.18.1); novidade = minor (1.18.x → 1.19.0).
5. `inventario/CHANGELOG.md`: nova seção no topo, em português, do ponto de vista de quem usa.
6. `inventario/DOCS.md` quando muda o comportamento ou aparece algo novo; `README.md` quando muda a lista do que o app tem.
7. Antes de publicar, olhe o diff procurando dados pessoais (veja **Dados do dono**).
8. Commit em `main` com mensagem em português ("InventarIA 1.19.0: ..."), `git pull --rebase` e push. Confira na aba Actions que os testes passaram.

O `config.yaml` tem o `url` do repositório. O `panel_admin` fica no padrão do Home Assistant (o painel só para administradores): o inventário tem os valores da casa, backups, importar (que troca tudo) e Começar do zero; abrir para todos é decisão do dono.

## Dados do dono

Este repositório é público e tem **só código**. O inventário real (itens, valores, fotos, cômodos da casa do dono) nunca entra aqui: nem em testes, nem em exemplos, nem em capturas, nem em mensagens de commit. Exemplos e capturas usam a casa inventada (`tests/fixtures/casa`, `tools/demo.py`). Nunca guarde IMEI, número de série ou telefone em nenhum lugar. Valores que o dono informou para os itens dele são dele: nada (script, migração, IA) muda um valor que já está gravado sem ele pedir. Antes de cada push, `git diff --cached` e uma busca por nomes, valores e números que não sejam da casa de teste.

## Arquivos iguais em todos os apps

A lista fica em `tools/iguais.py` e as regras, em **Arquivos iguais** e **Os apps conversam** do `PADROES.md`.

## Como os apps conversam

- Este app grava `share/inventario/integracao.json` (`url`, `ip_url`, `chave`) e responde, só para leitura e com `Authorization: Bearer <chave>`:
  - `GET /api/integracao/comodos` → `{versao, comodos: [{id, nome, codigo, itens, tipo?}]}` (`tipo: "bens"` na área Bens, sempre a última; os consumíveis nunca vão)
  - `GET /api/integracao/itens` → `{versao, itens: [{id, nome, comodo, zona, categoria, valor, valor_em}], categorias: {id: nome}}` (até 2000 itens)
  - `GET /api/integracao/consumiveis` (1.81.0) → `{versao, ligado, consumiveis: [{id, nome, categoria, duracao_dias, duracao, dura_ate, para_que_serve}]}` (1.82.0: sem `quantidade`; `duracao_dias` 0 = sem duração) (até 500; só com **Usar consumíveis** ligado; sem valor): o **EconomIA** escolhe um deles para a Reposição; 1.178.0: também `gostos` (`[{nome, categoria, gosto: amei | odiei, porque?, arquivado?}]`, os arquivados juntos) e `odiados` (`[{tipo: marca | produto, nome, porque?}]`), que o EconomIA 1.105.0 usa na lista de compras; 1.179.2: `foto: true` no consumível que tem foto; 1.179.3: `amados` (`[{tipo, nome, porque?}]`, as marcas e os produtos amados no Escolher a marca do EconomIA)
  - `POST /api/integracao/consumiveis/comprado` (1.87.0) `{nome, dias?}` → `{versao, id, nome, duracao_dias, duracao, dura_ate}`: o Comprei hoje do EconomIA 1.49.0. O `durAt` do consumível com esse nome (sem acento nem maiúsculas) vira agora (`_comprado` no `update_item`) e, com `dias` (1 a 3650), a duração muda; 404 sem o consumível, 400 sem duração nem dias. Com o `/api/integracao/gostos`, as únicas rotas de `/api/integracao` que gravam, e só isso (`updatedBy`: EconomIA)
  - `POST /api/integracao/gostos` (1.179.3) `{nome, tipo?: produto | marca, gosto: amei | odiei | "", porque?, at?, by?}` → `{versao, nome, tipo, gosto, antes, mudou}`: o Amar e o Odiar do **Escolher a marca** do EconomIA 1.110.0 (`Store.gosto_de_fora`): o consumível com o nome recebe o Amei ou o Odiei; senão, a marca ou o produto entra em `data["amados"]` ou nos odiados (e sai da outra lista); o mesmo de novo não grava; `by`: EconomIA; 409 com Usar consumíveis desligado
  - `GET /api/integracao/consumiveis/<id>/foto` (1.179.2) → a miniatura da capa (`photos[0]`, a de `thumbs/` ou, sem ela, a foto; só JPEG; `capa_miniatura`) de um consumível, para a linha da Reposição do EconomIA 1.109.0 (que guarda e mostra pela rota dele; o navegador nunca chega aqui). Só leitura, com a chave; 404 sem foto, fora dos consumíveis ou com Usar consumíveis desligado
- Quem lê: o **ResolvIA** (cômodos e equipamentos das tarefas) e o **GerencIA** (bens da casa, pelo `valor` e pela data `valor_em`, que muda quando o valor muda). Mudar esse formato exige mudar os outros apps junto.
- **InventarIA → ResolvIA** (Tarefas no ResolvIA, 1.47.0): com **Usar equipamentos** ligado no ResolvIA (o `share/resolvia/integracao.json` dele com `equipamentos`; `INV_RESOLVIA` aponta para outro arquivo nos testes), a ficha do item mostra as tarefas abertas ligadas a ele (`GET /api/resolvia/tarefas?item=`: `equipamentos.tarefas` de lá, `{todo.x: {taskKey: id ou [ids]}}`, cruzado com `todo.get_items` das listas que têm tarefa do item) e cria uma (`POST /api/resolvia/tarefa {item, lista, tarefa, prazo?}`): `todo.add_item` na lista (as listas: `GET /api/resolvia/listas`, os `todo.*` que aceitam tarefa nova) e o evento `resolvia_comodo` `{entity_id, tarefa, equipamento: o id do item, comodo, origem: "InventarIA"}`, o mesmo que a CronologIA manda no Novo › Tarefa. Nada muda no ResolvIA. `task_key` é a `taskKey` de lá.
- **CronologIA → InventarIA** (1.174.0): o `share/cronologia/integracao.json` (`CRONOLOGIA_ARQ`; `INV_CRONOLOGIA` nos testes; o `app` é o id ou o nome) leva a `tela` (o `/api/hassio_ingress/<token>` de lá, `cronologia_tela`) e o `espelho` (`{todo.x: {uid: {cal, ev}}}`: as manutenções e as rotinas que ela leva às listas do ResolvIA, com o calendário e o evento de lá; CronologIA 1.183.0), lidos pelo `cronologia_info` (de novo quando o arquivo muda) e pelo `cronologia_espelho` (nada com as Tarefas do ResolvIA desligadas lá ou sem a tela). O `resolvia_tarefas` põe o `cal` e o `ev` na tarefa que é de lá, e o `/api/data` leva o `cronologia_tela`. Na ficha, o `abrirTarefa(it, t)` abre o `<tela>/?editar=<cal>|<ev>&janela=1` pelo `janelaDoApp` (o `pronto`, o `salvo` e o `fechou`; o `fechar` no X, no toque fora e no Voltar); com o `erro` (o evento não achado), o Editar do ResolvIA (`openNovoResolvia`) ou, sem ele, o aviso «A CronologIA não abriu. Tente de novo.».
- **InventarIA → EconomIA** (Compras no EconomIA, 1.85.0): com **Consumíveis do InventarIA** ligado em Opções › Reposição do EconomIA 1.47.0, ele grava `share/economia/integracao.json` (`url`, `ip_url`, `chave`, `compras`: a rota; `INV_ECONOMIA` aponta para outro arquivo nos testes). Com o arquivo e **Usar consumíveis** ligado (`economia_on()`, `economia` no `/api/data`), a ficha de um consumível mostra **Compras no EconomIA** (`GET /api/economia/compras?item=` → `{compras: {na_lista, vezes, ultima, compras, reposicao: {texto, proxima, na_hora} ou null, texto}}`, que pergunta ao EconomIA pelo nome: `GET <url><compras>?nome=`) e os botões **Pôr na lista** e **Repor a cada…** (`POST /api/economia/compras {item, acao: lista | repor}` → `POST` lá com `{nome, acao, dias?}`, a duração do consumível). Daqui só vai o nome (e a duração); nada fica guardado aqui; o que vem de lá é limpo em `economia_compras` antes de ir para a tela. Um erro 400 de lá chega à tela com o texto dele; 401 vira o aviso de ligar a chave lá. Testes: `tests/integration/test_economia.py` (um EconomIA de mentira) e `tests/e2e/e2e_economia.py`. 1.86.0 (EconomIA 1.48.0): `compras.item` (o item de lá que casou pelo nome parecido; a tela mostra quando o nome é outro) e `compras.listas` (as listas prontas de lá, com mais de uma: o Pôr na lista abre **Em qual lista?**, `.clistas`, e manda `lista`). Mudar esse formato exige mudar o EconomIA junto.
- **GerencIA → InventarIA** (Valor de hoje, 1.46.0): o GerencIA grava em `share/gerencia/integracao.json` a `depreciacao` (`{categoria: % ao ano}`, as taxas de Mais › Invest de lá; negativa valoriza; sem Bens da casa lá, não vem). Com **Mais > Configurações > Integrações > GerencIA > Valor de hoje** ligado (`settings.deprec`, desligado de início; o cartão só aparece com o arquivo), a tela (`valorHoje`/`vl` no app.js, `D.vh`) e o relatório em PDF (`item_hoje` no server.py) mostram o valor perdendo a taxa por ano, composta, desde o `valueAt`: a mesma conta do `bens.valor_hoje` do GerencIA. O valor gravado, a ficha ao editar e o `/api/integracao/itens` continuam com o valor gravado. `INV_GERENCIA` aponta para outro arquivo (testes).
- **CorrerIA → InventarIA** (o contrato é o mesmo para todos os apps da família; ver o CONTRATO.md do CorrerIA): com **Mais > Configurações > Integrações > CorrerIA** ligado (`settings.correria`, desligado de início, sem depender do Usar IA), este app grava `share/inventario/correria.json` (`app: "inventario"`, `nome`, `assunto`, `url`, `ip_url`, `chave`, `versao`, `ferramentas`, `gravado_em`; 1.179.5: `recursos`, o que está ligado aqui, `correria_recursos`, com a tabela no DOCS.md; 600, atômico; chave própria em `/data/correria.key`, separada da de `integracao.json`); desligado, o arquivo some e a rota responde 401 (`{"erro"}`; chave comparada em tempo constante). `GET /api/integracao/ferramentas` → `{versao, instrucoes, ferramentas: [{nome, titulo, descricao, entrada (JSON Schema), grava, apaga}]}`; `POST` `{nome, argumentos, pessoa, cliente}` → `{texto}` (400 `{erro}` dizendo o que vale; 404 ferramenta desconhecida). As ferramentas (`ferramentas.py`): a lista toda no `ferramentas.py` (`resumo`, `buscar_itens`, `ver_item` pelo id ou pelo código SAL-003, `cadastrar_itens`, `cadastrar_por_foto`, `fazer_backup`, `mudar_opcoes`…); gravam pelo `Store` (o número do item, `valueAt`, versões automáticas, `createdBy`/`updatedBy` = a pessoa), com `source: "correria"` (a ficha diz **Pelo CorrerIA**), e respeitam Usar zonas e Usar bens (`visible_data()`); 1.179.5: o GET leva só as do que está ligado (`lista(srv)`: `PRECISA`, `PODA`, `DESCRICOES`, `SO_COM`), e o `chamar` recusa a desligada dizendo por quê. Ficam só na tela: a foto da internet, o Usar IA, a opção CorrerIA, o Testar no meu celular, restaurar, importar e Começar do zero. 1.181.0: a `indicadores` (só leitura) dá os números que importam, com o sinal, o `mensal` do `/data/indicadores.json` e, com `graficos: true`, os de cada gráfico. O último uso (`{app: o cliente, em, nome}`) fica em `/data/correria_uso.json` e vai para a tela em `/api/data` e `/api/rev` (`correria_uso`). Testes: `tests/unit/test_u_ferramentas.py`, `tests/integration/test_correria.py` e `tests/e2e/e2e_correria.py`.

## Como o dono gosta (interface)

- Botões e campos têm uma altura só (`--altura`, 50 px, no fim do style.css). Só deste app: as linhas compactas da conferência da IA têm 38 px e o Restaurar de cada backup (`openBackups`) fica ao lado da data, do tamanho do texto, como no ResolvIA.
- **Mais** (`#/mais`): uma linha e uma tela para cada coisa que não cabe na barra (Bens `#/bens`, Vendas `#/vendas`, Gráficos `#/graficos`, Pesquisas da IA `#/pesquisas`, Categorias `#/categorias`, Relatório `#/relatorio`, Amados e odiados `#/amados`), **Configurações** (`#/config`, abas: Integrações, Dados, Aparência, Opções) e **Sobre** (`#/sobre`, o `about.js` do CronologIA, só muda o app marcado). No computador, o que já está na barra lateral sai do Mais (`NA_LATERAL`).
- **Usar IA** (Integrações): desligada, o servidor recusa as rotas de IA (409) e o `/api/voice`, e uma busca que começou com a IA ligada e terminou desligada não entrega o resultado. Com a IA ligada mas sem uma IA no Home Assistant que responda, o app separa os itens sozinho (`splitSpoken` no app.js). As **Novidades** têm a sua chave (Opções).
- **Bens** (`#/bens`, primeira linha do Mais) é o que fica fora de casa (casa, terreno, carro): um "cômodo" do sistema com `kind: "bens"` (código BEN), criado com o primeiro bem (`POST /api/rooms {kind: "bens"}`, que também acrescenta Imóveis e Veículos numa lista de categorias editada), sempre depois dos cômodos. Na tela, `D.rooms` são só os cômodos, `D.bens`/`D.bensItems` a área, `D.items` os itens que contam; `D.total` (patrimônio) soma tudo e `D.houseTotal` só a casa (o relatório e a parte de cada cômodo). **Usar bens** (Opções, `settings.bens`, ligado de início) desligado esconde a área e os bens de tudo, da tela (`derive`) aos outros apps e à IA (`visible_data()` no server.py), sem apagar.
- **Três tipos, cada um com a sua chave** (1.78.0; Opções › Inventário, `#p-tipos`): **Usar itens da casa** (`settings.itens`, ligado de início: os cômodos e o que há neles), **Usar bens** e **Usar consumíveis** (`settings.consumiveis`, desligado de início). Pelo menos um ligado (o servidor responde 409; a única chave ligada fica presa, com o porquê); desligar não apaga. `visible_data()` no server.py e `derive()` no app.js escondem o tipo desligado; `visible_data(consumiveis=False)` é o patrimônio (os outros apps, o relatório). **Consumíveis** (`#/consumiveis`, `viewCons`) é outra área do sistema (`kind: "consumiveis"`, código CON, `AREAS` no server.py, sempre depois dos Bens), criada com o primeiro (`POST /api/rooms {kind: "consumiveis"}`): sem cômodo nem zona, com a categoria, a quantidade em destaque e os detalhes como **O que é e para que serve** (a leitura por IA manda `consumivel: true`, e o `ai_prompt` pede o uso e o preço de novo); fora do patrimônio (`D.pat`, `D.total`), dos gráficos, do relatório, das novidades e do `/api/integracao/*`; na Conversa e nas ferramentas do CorrerIA, à parte, com `para_que_serve`. Na tela: `D.cons`/`D.consItems`, `isCons`/`isArea`, `mainTab()` (com os consumíveis ligados, `consOn()`, a 3ª aba é **Consumíveis** e os Cômodos vão para o Mais; sem eles, a 3ª é Cômodos), os quadros do Agora (`.tipos`, com os consumíveis ligados ou mais de um tipo em uso) e a lateral com os três.
- **Consumíveis sem quantidade e sem valor** (1.82.0, a pedido do dono): no lugar, a **Duração estimada** (`it.dur`, em dias; os atalhos em `DURACOES` no server.py e `DURS` no app.js: 7, 15, 30, 90, 180, 365; `clean_dur`, `dur_text`) e as **categorias dos consumíveis**, à parte das da casa (`data.consCats`, ids com `c-`, `CONS_CATS` com as sugestões, `c-outros` sempre existe; `cons_cats()`, `cat_of(it)`; `POST /api/cats {kind: "consumiveis"}`; na tela `CCATS`/`CCAT` e a seção `#p-cats-cons`). O Store zera `qty`/`value` de um consumível novo e ignora os dois ao editar; o que estava gravado antes fica guardado, sem aparecer; um de antes com categoria da casa aparece em Outros. Mudar um item de lado (casa ↔ consumíveis) leva a categoria para Outros de lá. Nas ferramentas do CorrerIA: `duracao_dias`, `categorias_consumiveis` no resumo, e valor ou quantidade num consumível é erro que diz o que mandar.
- Valores livres: o valor é o que a pessoa quiser. Com a IA ligada, a ficha mostra o preço de mercado (`item-merc`, 1.165.0) e a FIPE, mas o valor só muda pelo **Usar este valor** (com Desfazer).
- Avisos: `news_people`/`tracker_devices`/`tracker_phones` no server.py (a mesma regra do `avisos.py` do GerencIA e do `lib/phones.js`; o `avisos.py` não é cópia igual: tem partes só do GerencIA). O aviso das novidades segue o componente da família (o modelo é o do GerencIA): `news_every` (0, 7, 15 ou 30), `news_hora`, `news_aviso`, `news_para` (lista de `person.*`) e o Testar no meu celular (`{who: "eu"}`). O jeito antigo (`news_notify`: `todos` ou uma pessoa) ainda vale para quem não mudou nada.
- Os links `/app/<app>/<caminho>` dos avisos chegam por `home-assistant/subscribe-properties` e `home-assistant/properties` (no fim do app.js, `haOpen`): `/novidades`, `/comodo/<nome>`, `/consumiveis`, `/novo/<tipo>` e as rotas das telas.
- Relatório: a página (`viewReport`) e o PDF (`relatorio.py`, feito pelo servidor; **Baixar PDF**) seguem o PADROES.md; o PDF leva os mesmos ícones da tela (`ICONES`, `IC_NUMERO`, `IC_GRAFICO`) e o `pdf.py` é o mesmo do GerencIA.
- **Inativos no fim, recolhidos** (PADROES.md). Aqui: **Deixados de fora pela IA (N)** em Mais › Pesquisas da IA (`<details class="news-out">` no fim da lista, no `renderNews`; aberto, fica aberto enquanto a tela está aberta), os arquivados dos consumíveis (`details.news-out.arquivados`) e os vendidos (`.vendidos`).
- **Caixas de seleção**: pelo `selectsheet.js` (PADROES.md). Aqui: `data-sug="<id do datalist>"` no campo (a lista `.sug-box` logo abaixo dele, como no GerencIA), nunca `list=`; a caixa fechada é `.select` (a seta `--sel-arrow` na cor do `--muted` de cada tema).

**Padrão da família**: as regras de todos os apps estão no `PADROES.md` (igual nos 8 repositórios; leia antes de mexer). Como cada uma é feita aqui:
- Contrair e expandir: `foldPanels`/`toggleFold` (a chave é o id da seção, `fechadas` no localStorage).
- Integrações: `settings.ai_chat` (`chat_entity`: a Conversa sem arquivo, o Falar e as triagens; vazia, a preferida do Home Assistant), `settings.ai_entity` (`photo_entity`: fotos, catalogar, apps e a Conversa com arquivo) e `settings.ai_search` (`search_entity`: fotos da internet e novidades; pode ser um assistente de conversa); as duas vazias são a `chat_entity()`.

Aqui: o cartão **Falar** (`renderVoicePanel`; só aqui, sem uma IA que responda, a linha diz que o app separa os itens pelas vírgulas), o **Uso da IA** e o **CorrerIA**; no Buscar, o título **Filtros** (`.filtros-h`, `search-filtros`, `inv:busca-filtros-fechado`) fecha e abre os filtros; as perguntas prontas da Conversa ficam em `.chat-ideas`. Configurações em `ALL_TABS` (o `#/config` é Integrações; os Dados em `#/config/dados`); a cor do app em `settings.accent` e `settings.accent_daily` no servidor (`ACCENTS` no app.js e no server.py; o aparelho guarda só a cópia que o index.html pinta antes de carregar; uma cor de antes da paleta vira a mais próxima, `nearestAccent`); **Começar do zero** é `POST /api/erase {confirm: true}` (uma versão antes, "antes de apagar tudo"; as categorias, as opções e as fotos no disco ficam); o Testar no meu celular manda `{who: "eu"}` (a pessoa cujo `user_id` é o `X-Remote-User-Id` do Ingress). Há a chave do MemorIA em Integrações (`settings.memoria`, desligada de início) e o Colar mensagem no Substituir; a integração com o ResolvIA, o GerencIA e o CronologIA é automática.

## Regras deste app

O que o dono pediu e ainda vale só aqui (entre parênteses, a versão de origem; o detalhe no `HISTORICO.md`):

- **Vendas** (`#/vendas`): o item da casa ou o bem vendido sai do cômodo para `data["sold"]` e fica fora do patrimônio, do relatório, das novidades, do `visible_data()` e do `/api/integracao/*`; dá para Desfazer (volta ao cômodo) e apagar; um consumível nunca vende (1.115.0)
- **Vendido** com o GerencIA ligado: a escolha **Lançar** ou **Não lançar** o recebimento é obrigatória; a venda vale mesmo se o GerencIA falhar, e o recebimento nunca é lançado duas vezes (1.115.0, 1.168.14)
- O preço na venda se chama **Preço de venda**, nunca «pedido»; o campo já vem com o valor do item (o de hoje, com o Valor de hoje ligado) e há o **Percentual sobre o valor**, também em lote (1.129.0, 1.138.2, 1.150.4)
- **Consumível arquivado** (Substituir ou Arquivar): fica só em **Consumíveis › Arquivados** e no filtro Arquivados do **Buscar**; sai dos outros apps, dos sensores, do CorrerIA e do EconomIA; o parecer fica, o substituto pode ser um arquivado (que volta a ficar ativo) (1.157.0)
- **Pesquisas da IA** (Mais): toda pesquisa guardada (Novidades, Recursos, Pareceres, Preços de mercado) tem como apagar, dentro da ficha e no **Limpar** (vermelho); o **Procurar** da tela vale para as abas todas (1.107.0, 1.109.0, 1.154.0)
- A novidade que a pessoa já viu e que continua a última não volta como **Nova** (equipamentos e apps) (1.171.0)
- A IA (Conversa, parecer, ferramentas) nunca sugere uma marca ou um produto de **Amados e odiados › Odiados** (1.178.0)
- O **agora** do CorrerIA (ferramenta de leitura) é lido a cada minuto e não conta como uso do app (1.117.0)
- **Anexos** (Opções › Anexos, desligado de início; só com os itens da casa ou os bens): PDF ou foto em `/data/anexos/<24 hex>.<ext>` (600), o nome que a pessoa vê em `item.anexos` (`{file, nome, tipo, tam, em, nb?}`); o tipo pelos primeiros bytes, até 15 MB cada e 6 por item; o arquivo vai cru no `POST /api/items/<id>/anexos?nome=` (o Ingress corta cada pedido em 16 MB: nada de base64). O Ler com a IA só sugere a data da compra, o valor, a loja e a garantia (nunca série, IMEI, telefone, documento, cartão ou boleto; o `anexo_sugestoes` limpa), e só muda o item com o **Usar**, com Desfazer. O Mandar ao Gemini Notebook só com a opção CorrerIA ligada aqui e o `share/correria/notebook/estado.json` dizendo conectado: o arquivo e um `<slug>.json` vão para `share/inventario/notebook/entrada/`. Apagar um item solta os anexos (ficam 30 dias, para o Desfazer e as Versões anteriores; o `anexos_varrer` tira depois); o CSV, os sensores, a Conversa e os outros apps nunca recebem o conteúdo; o CorrerIA, só os nomes (`anexos`) (1.180.0)
- O que depende de outro app diz por quê quando ele não compartilha, nunca some calado: o GerencIA, o EconomIA e o MemorIA (`motivos()`) (1.179.5, 1.180.0)
- **Adicionar pelo CorrerIA** só oferece o que está ligado: item, bem, consumível, cômodo e item à venda; os apps do computador não entram (1.141.0, 1.142.0, 1.179.1)
- As ferramentas do CorrerIA ficam sem o que só a tela faz: escolher a foto da internet, o Usar IA e a IA de cada uso, a opção CorrerIA, o Testar no meu celular, restaurar, importar e Começar do zero (1.116.0)
- Fotos pela conversa do CorrerIA: uma coisa diferente por item, cada um com as suas fotos (até 12; no cômodo, 6); valor, categoria ou detalhes são só da pessoa, a IA não inventa (1.158.0, 1.160.0)
- O número de um item (SAL-003) nunca volta, nem depois de apagar o item ou o cômodo (`lastSeqs`) (1.168.14)
- Instalação nova: **Novidades** e **Garantia** começam desligadas; uma casa que já usava fica como estava; Garantia desligada some da ficha, da linha, do `agora` e das ferramentas (1.120.0, 1.124.0)
- **FIPE** (só bem do tipo Veículo) e **Preços de mercado** (só Eletrônicos, Utilidades e Veículos, com a IA ligada) nunca mudam o valor sozinhos: só o **Usar este valor**, com Desfazer (1.114.0, 1.165.0)
- **Apps do computador** (cartão ao lado dos Apps do celular, chave `news_pc`, desligada de início): o Conferir novidades olha os dois tipos (1.176.0)
- Consumíveis no **Agrupar por vencimento**: Já acabou em vermelho, Esta semana em amarelo, Este mês em outra cor (1.102.0, 1.139.0, 1.173.0)
- No **Buscar**, a categoria e o cômodo mudam com o tipo marcado: itens da casa, consumíveis (cômodo só com Consumíveis por cômodo), bens sem filtro; sem categoria para mostrar, o campo some (1.106.0)
- **Gráficos**: só os que levam a uma ação, cada um com a frase que diz se a notícia é boa ou ruim (na cor do sinal); contagem parada não entra. As contas no `graficos.py` (o app.js espelha; o Relatório e o PDF mostram os mesmos; a ferramenta `indicadores` do CorrerIA lê delas) (1.181.0). O que só reparte o valor (cômodos, categorias, mais valiosos, bens) fica no fim, em «Onde está o valor», fechado na tela (`data-recolhida`) e aberto no Relatório e no PDF; no `mensal` do `indicadores`, o que tem data sai das datas dos itens (`graficos.DATADOS`) e o log só guarda o resto (1.182.0)
- **Relatório**: **Mostrar itens** ligado de início; o **Mostrar fotos** fica sempre à vista, só de leitura quando não há itens nem consumíveis (1.139.0, 1.171.1)

## Conversa com o dono

Respostas curtas, em português. Ao terminar uma mudança: o que mudou, a versão e se está publicado, e o caminho para atualizar no Home Assistant: **Configurações > Aplicativos > Loja de aplicativos > ⋮ > Verificar atualizações > InventarIA > Atualizar**.
