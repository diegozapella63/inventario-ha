# InventarIA para Home Assistant

![InventarIA](inventario/logo.png)

Um App do Home Assistant para fazer o **inventário da casa**: cômodos, itens, **fotos e valores**, com **relatório em PDF** e **leitura de fotos por IA**, pela integração de IA que você já usa no Home Assistant.

<p align="center">
  <img src="docs/inicio.png" width="24%" alt="Agora com a etiqueta do patrimônio e os destaques">
  <img src="docs/graficos.png" width="24%" alt="Gráficos com o patrimônio e o valor de cada cômodo">
  <img src="docs/comodo.png" width="24%" alt="Sala de estar com fotos e itens por zona">
  <img src="docs/ia.png" width="24%" alt="Itens que a IA encontrou na foto de uma estante">
</p>

[![Adicionar o repositório ao Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fdiegozapella63%2Finventario-ha)

## Instalação

Precisa do Home Assistant 2025.8 ou mais novo.

1. Toque no botão acima. Se preferir, no Home Assistant abra **Configurações → Aplicativos → Loja de aplicativos**, toque no menu **⋮ → Repositórios** e cole:
   ```
   https://github.com/diegozapella63/inventario-ha
   ```
2. Procure **InventarIA** na loja, toque em **Instalar** e depois em **Iniciar**.
3. Ative **Mostrar na barra lateral**.
4. Abra o InventarIA e crie o primeiro cômodo, ou importe o seu backup (`.zip`).

O Home Assistant baixa o app já montado. As atualizações aparecem sozinhas, com o botão **Atualizar**.

## O que tem

- **Agora** (a primeira aba) com o que pede uma ação sua (os consumíveis acabando, as notas fiscais por lançar e as novidades para ler) e quantas são, no número ao lado do nome; as garantias que vencem nos próximos 30 dias; e com a etiqueta do patrimônio, a busca, o item mais valioso, o maior cômodo, os últimos cadastros e a parte de cada cômodo no total.
- **Cômodos** com foto, número de itens e valor. Em **Organizar**, segure a alça e arraste para mudar a ordem. Cada foto do cômodo mostra os itens que estão nela. Se quiser, ligue as **zonas** para separar os itens de cada cômodo (sofá, estante, bancada), com o subtotal de cada uma. **Imprimir etiqueta** faz um PDF com o nome e um QR Code para colar na caixa ou na porta: aponte a câmera e veja o que há ali.
- **Cadastro de itens** com várias fotos (câmera, galeria, arrastar ou colar), quantidade e valor, e **categorias** que você renomeia, cria ou apaga. Na ficha do item, **Duplicar**, **Mover** e **Apagar**, com Desfazer. Com o **Controlar garantia** ligado, a ficha mostra a **Garantia até** e, nos últimos 60 dias, quantos dias faltam; se você ligar, um aviso no celular 30 dias antes.
- **Emprestado para**: com quem está cada item emprestado e desde quando, na linha e na ficha, com o **Devolvido** e o filtro **Emprestados**.
- **Aparelhos do Home Assistant** (se você ligar): escolha as TVs, as lâmpadas e os sensores que entram no inventário, com a marca, o modelo e o cômodo, ou ligue cada um a um item que já existe. Com a pilha de cada item, o Agora mostra as fracas e põe a certa na lista de compras.
- **Leitura de fotos por IA**: a IA preenche um item a partir da foto, ou lista tudo o que aparece numa foto de prateleira, e você confere antes de salvar. Funciona com Anthropic Claude, OpenAI, Google Gemini ou um modelo local no Ollama, pela ação `ai_task.generate_data` do Home Assistant, ou com o Claude e o Gemini do [CorrerIA](https://github.com/diegozapella63/correria-ha), com as chaves só lá. Quem não quiser IA desliga numa chave e os botões somem.
- **Falar**: o microfone no alto da tela. Fale os itens e quanto valem; o Home Assistant transcreve com a fala para texto que você escolher (ou a do Assist) e a IA separa os itens para você conferir.
- **Uso da IA**: chamadas de hoje, da semana e do mês, gráfico por dia, últimas chamadas com tokens estimados e, se você ligar, o sensor `sensor.inventaria_ia_hoje` no Home Assistant (e o `binary_sensor.inventaria_recall`, que liga com um recall nas Novidades).
- **Sensores no Home Assistant** (se você ligar): os consumíveis que já acabaram ou venceram (`sensor.inventaria_consumiveis_acabaram`) e as garantias que acabam em 30 dias (`sensor.inventaria_garantias_30_dias`), para um aviso ao chegar no mercado ou um painel.
- **Fotos da internet**: num item sem foto, a IA procura o produto no fabricante e nas lojas e o app mostra as fotos para você escolher. A foto fica marcada como ilustrativa, com o site de onde veio. Na mesma busca, a IA traz nome, detalhes, categoria e valor para preencher o item.
- **Recursos** de cada eletrônico, utilidade ou veículo: a IA diz o que o equipamento tem (funções, modos, conexões), com a fonte; os de todos os eletrônicos de uma vez em **Pesquisas da IA › Recursos**.
- **Novidades** de cada item ou de todos os eletrônicos de uma vez (a IA escolhe quais): atualizações, lançamentos, modelo novo, recalls e fim de suporte, com a fonte de cada um. Pode conferir sozinho, a cada quantos dias e no horário que você escolher, e avisar no celular das pessoas da casa que você escolher quando achar algo novo. Se você ligar, também as novidades dos apps que vocês usam no celular (pelo sensor Último app usado do app Home Assistant) e dos apps do computador (a lista que você escreve ou que a IA lê de um print).
- **Conversar** com a IA a qualquer momento, ao lado do microfone, sobre o que está na tela ou qualquer outro assunto. A **Memória da IA** é uma só, da casa, compartilhada por todos os apps da família.
- **Buscar** por nome, marca ou detalhe, sem se importar com acentos, com filtros por cômodo e categoria, e **Selecionar** para alterar o cômodo, a categoria e a zona de vários itens de uma vez, ou **Juntar** os que foram cadastrados duas vezes.
- **Manual e recall** de um item com marca e modelo: o Claude ou o Gemini do CorrerIA, com a busca na web, acha o manual oficial e os recalls no Brasil, com as fontes; **Guardar o link do manual** grava na ficha. Os de todos os itens de uma vez em **Pesquisas da IA › Recalls** e **Manuais**. Só a marca, o modelo e a categoria saem do app.
- **Bens** fora de casa (casa, terreno, carro), separados em Imóveis, Veículos e Outros: contam no patrimônio e vêm à parte no relatório. Num veículo, a **Tabela FIPE** mostra o valor do mês, e **Usar este valor** atualiza o bem.
- **Consumíveis** (pasta térmica, creme de massagem, pilhas): o que se gasta, com as categorias deles, a duração estimada, a **validade** (também lida do código de barras da embalagem) e o cômodo onde é usado, fora do patrimônio, agrupados por categoria, cômodo ou **vencimento** (esta semana, este mês, mês que vem). **Avaliar com IA** traz um parecer de cada um (de vários de uma vez em **Pesquisas da IA › Pareceres**), a ficha mostra as compras no [EconomIA](https://github.com/diegozapella63/economia-ha), e a **Nota fiscal** marca na lista de lá o que foi comprado, com o preço. **Gostos**: o coração no que vocês amam, o Odiei, o porquê de cada um e as marcas e os produtos amados e odiados, em cartões separados (os odiados o EconomIA nunca sugere), também pelo **Adicionar** do CorrerIA e pelo **Escolher a marca** do EconomIA. Os itens da casa, os bens e os consumíveis têm cada um a sua chave.
- **Anexos** (se você ligar): a nota fiscal, o certificado de garantia, o manual, a escritura ou o IPVA de cada item e de cada bem, em PDF ou foto, com o Baixar; com a IA, o app sugere a data da compra, o valor, a loja e a garantia lidos do arquivo (nunca o número de série); com o CorrerIA, manda o arquivo ao Gemini Notebook.
- **Vendas**: ponha um item à venda, com o preço pedido ou um percentual sobre o valor (também vários de uma vez). Vendido, o item sai do inventário e fica nos Vendidos, com o Desfazer. Com o GerencIA, o valor pode ser lançado lá como recebido.
- **Relatório** por cômodo, com fotos e gráficos, na ordem que você escolher, ou **Para o seguro**: os itens a partir de um valor, com a foto, a marca, o modelo, o total e as notas fiscais. Os dois para baixar em PDF.
- **Conferir um cômodo**: item por item, **Está aqui** ou **Não achei**, para parar num aparelho e continuar noutro; no fim, o que fazer com cada um que você não achou.
- **Gráficos** que levam a uma ação, cada um dizendo se a notícia é boa ou ruim: o que acaba e quando, as garantias que vencem nos próximos 90 dias (com a nota fiscal anexada), os itens valiosos ainda sem foto e o valor dos bens daqui a um ano; depois, o patrimônio mês a mês e, em **Onde está o valor**, os cômodos, as categorias, os itens que mais valem e os bens.
- **Exportar** em CSV, JSON ou ZIP com fotos, **backup** na pasta `share/inventario` (o app cria um por semana), versões automáticas a cada 10 minutos de uso, os **Apagados** dos últimos 30 dias, com o **Trazer de volta**, e **Começar do zero** (com uma cópia antes).
- **Importar backup** pelo celular, inclusive dividido em partes.
- **Nos outros apps da casa**: o [ResolvIA](https://github.com/diegozapella63/resolvia-ha) liga tarefas a cômodos e itens daqui (e o [CronologIA](https://github.com/diegozapella63/cronologia-ha) mostra nas tarefas), e o [GerencIA](https://github.com/diegozapella63/gerencia-ha) soma os itens no patrimônio, como bens. Eles só leem: nada muda aqui. Com o **Valor de hoje** ligado, cada item perde por ano a taxa da categoria dele no GerencIA.
- **Pelo WhatsApp e por qualquer IA com MCP**, com o [CorrerIA](https://github.com/diegozapella63/correria-ha) (se você ligar): ver o resumo, buscar, cadastrar (também por foto), editar, mover, juntar, apagar itens, trazer de volta um apagado e conferir um cômodo, com as mesmas regras da tela; e, nas **Rondas** de lá, os itens e os consumíveis de cada cômodo. Os consumíveis que acabam e as garantias que vencem aparecem nos **Gráficos** do CorrerIA.
- **Celular e computador**: no celular, arrastar para o lado troca de aba; no computador, barra lateral com os cômodos e atalhos de teclado.
- **Tema claro e escuro** (em cada aparelho) e **cor do app** (para a casa toda), com as 12 cores da família: vermelho, coral, laranja, ouro, verde, menta, turquesa, azul, índigo, lilás, rosa ou grafite, ou a **Cor do dia**, que muda todo dia e é a mesma em todos os apps.
- **Sobre** (no fim do menu Mais): quem faz o app e os outros apps da família, cada um com o link para o GitHub.

Mais detalhes em [inventario/DOCS.md](inventario/DOCS.md).

## Seus dados

Os itens e as fotos ficam só no seu Home Assistant, em arquivos abertos (JSON e JPG), e entram nos backups do Home Assistant. Este repositório tem apenas o código do app. As imagens acima são de uma casa de exemplo, com ilustrações no lugar das fotos.

## Estrutura

```
repository.yaml               repositório de apps
inventario/                   o app (config, Dockerfile, ícone, documentação)
inventario/app/server.py      servidor (só biblioteca padrão do Python)
inventario/app/web/           interface (HTML, CSS e JavaScript, sem etapa de build)
tests/                        testes unitários, de integração e visuais, com uma casa inventada
dev/run.sh                    o app no computador, com a casa de teste
preview/, tools/              prévia numa página só, imagens do README e ícone
docs/                         imagens deste README
```

## Desenvolvimento

```bash
dev/run.sh                    # abre em http://127.0.0.1:8099, com a casa de teste e a IA simulada
dev/run.sh --vazio            # como numa instalação nova
tests/run.sh                  # testes unitários e de integração (só Python)
tests/e2e/run.sh              # testes visuais (Playwright)
```

Os testes rodam a cada mudança, na aba **Actions**. Como trabalhar no projeto (checklist de cada mudança, versão, testes e como os apps conversam): [AGENTS.md](AGENTS.md).

## Créditos

Fontes [Barlow](https://fonts.google.com/specimen/Barlow) e [Barlow Condensed](https://fonts.google.com/specimen/Barlow+Condensed) (SIL Open Font License). Ícones e ilustrações feitos para o app.
