# Mudanças

## 1.228.1

- **Código de barras**: a busca do nome e da foto do produto usa a versão nova do Open Food Facts e das bases irmãs (higiene, casa e pets). Um pedido só procura nas quatro, e o produto aparece mais rápido.

## 1.228.0

- **A nota fiscal marca a lista de compras**: depois do **Adicionar**, a janela mostra os itens da lista do EconomIA que estão na nota. Confira e toque em **Marcar como comprados**: o EconomIA guarda o preço, a loja e o dia, e a Reposição recomeça.
- Quando o nome da nota deixa dúvida, a janela mostra os itens da lista que podem ser, e você escolhe. O **Desfazer** volta tudo.
- Precisa do EconomIA 1.158.0 ou mais novo, com **Consumíveis do InventarIA** ligado em **Mais › Configurações › Opções › Reposição**, lá.

## 1.227.0

- **Aparelhos do Home Assistant**: em **Mais › Configurações › Integrações**, ligue **Usar aparelhos do Home Assistant** e toque em **Escolher aparelhos**. Marque os que quer trazer: cada um vira um item, com a marca, o modelo e o cômodo. Nada entra sozinho.
- **Associar**: um aparelho que já está no inventário se liga ao item que você escolher. O **Desassociar** desfaz.
- **Pilha**: no Editar de um item, o tipo da pilha e quantas ele usa. Aparece na ficha. Com o complemento Battery Notes no Home Assistant, o tipo vem de lá.
- **Pilhas fracas** no Agora: os itens com a bateria em 20% ou menos, com o tipo da pilha. O carrinho põe a pilha na lista de compras do EconomIA.
- **Baterias fracas** do CorrerIA (1.171.0 ou mais novo): o quadro mostra a pilha de cada aparelho.

## 1.226.4

- **Novo cômodo**, **Vendido** e **Nota fiscal**: se você mudou algo e tocou no X ou fora da janela, o app pergunta antes de fechar. Antes, o que estava escrito se perdia.

## 1.226.3

- **Juntar** com **Somar**: o valor de hoje do que fica é a soma dos valores de hoje. Antes, com datas diferentes, valia a data de um só, e o patrimônio mudava, também no GerencIA.
- **Nota fiscal**: se o app para no meio do lançamento do gasto, a nota continua em **Pendentes de lançamento** e pede para conferir no GerencIA. Antes, o gasto se perdia sem aviso.
- **Adicionar** do CorrerIA: a categoria nova diz **Salvo no InventarIA**. Antes, a janela fechava sem dizer nada.

## 1.226.2

- **Desfazer a compra no EconomIA**: a validade e o lote da embalagem antiga voltam também quando o InventarIA foi fechado depois da compra.
- **Tarefas no ResolvIA**: o que alguém muda por lá depois, como o prazo, o cômodo ou os itens da tarefa, fica como está. Antes, com o ResolvIA fechado na hora de criar a tarefa, este app mandava a ligação de novo por cima, e insistia sem parar quando o ResolvIA não aceitava.
- **Tarefa com 10 itens**: é o limite do ResolvIA, e o app avisa ao tentar pôr mais um.
- **Tarefas na ficha**: aparecem também depois de uma lista apagada no Home Assistant. Antes, a ficha dizia que o ResolvIA não respondeu.
- **Carrinho dos consumíveis**: se alguém já comprou ou tirou o item da lista pelo EconomIA, o toque só desmarca. Antes, punha o item de volta.
- **Nome corrigido no mesmo dia**: um erro de digitação não fica guardado como um nome antigo do consumível.
- **Nota fiscal em dois celulares**: a mesma nota aberta nos dois entra uma vez só, com o gasto.
- **Catalogar itens com IA** pelo CorrerIA: com a IA fora do ar, a janela diz o motivo. Antes, fechava sozinha.
- **CorrerIA**: o quadro **Garantias** mostra as que vencem mesmo com mais de 40 consumíveis acabando.

## 1.226.1

- **Compra no EconomIA com o InventarIA fechado**: ela chega quando o app volta e conta do dia em que foi feita. Precisa do EconomIA 1.153.6.
- **Desfazer a compra no EconomIA**: o consumível volta como estava aqui, com a duração, o **Dura até**, a validade e o lote. Antes, a compra que alguém tinha anotado aqui pouco antes se perdia.
- **Nova tarefa com o ResolvIA fechado**: a tarefa já aparece na ficha com o prazo, e a ligação com o item vai para o ResolvIA quando ele volta. Antes, ela se perdia, e o app dizia que estava ligada.
- **Tarefas no ResolvIA**: o prazo das listas que não aceitam data aparece na ficha. Antes, a tarefa vinha sem o dia.
- **Carrinho dos consumíveis**: já abre certo em todos, e não só nos que estão acabando. Se alguém já tinha posto o item na lista, o toque não tira mais. O **Desfazer** devolve o item à lista como era.
- **Catalogar itens com IA** pelo **Adicionar** do CorrerIA: a janela abre. Antes, fechava sozinha.
- **CorrerIA**: o quadro **Garantias** mostra a garantia que vence também quando há muitos consumíveis acabando.
- **Lançar no GerencIA**: a mesma nota tocada em dois celulares ao mesmo tempo entra uma vez só.
- **Conversa**: ao cadastrar numa categoria que não existe, a resposta diz que o item ficou em Outros.
- **Vendido pela Conversa**: a resposta traz o nome do item como você escreveu. Antes, o ponto de «Ar 12.000 BTUs» virava vírgula.
- **Mudar o nome** e **Juntar**: o EconomIA e o MemorIA continuam achando o item. Precisa do EconomIA 1.153.6 e do MemorIA 1.129.7.

## 1.226.0

- **Imprimir etiqueta**: no cômodo, um PDF com o nome grande e um QR Code. Cole na caixa do depósito, aponte a câmera do celular e veja o que há dentro, sem abrir. Com as zonas ligadas, também uma etiqueta de cada zona.
- **Validade**: no consumível, a data da embalagem. No Agora e em **Consumíveis** aparecem «vence em 30/12», com quantos dias faltam, e «venceu em 20/12», junto do que está acabando.
- **Ler código de barras**: no consumível, aponte a câmera para a embalagem, e o app preenche o nome e a foto. O QR Code novo das embalagens traz também a validade e o lote.
- **Comprei hoje** e **Substituir**: a validade e o lote da embalagem antiga saem. O **Desfazer** devolve os dois.
- **Preço de mercado**: com o SerpApi, procura também no Mercado Livre, novos e usados. Cada anúncio mostra se é usado ou novo, o preço e a loja.
- **Preço de mercado**: peças soltas não entram mais na conta, e o aparelho vendido com o carregador ou a bateria entra. Um item que é ele mesmo um acessório, como um controle, também acha preço.
- **Preços de mercado**: com o SerpApi, buscar vários de uma vez não usa mais a IA. Se a internet cai, a busca para e diz por quê. Com a IA desligada, a tela fica em **Mais › Preços de mercado**.
- **Com a IA desligada**: o preço de mercado do SerpApi dava erro, e as fotos da internet e o **Identificar pela foto** só apareciam depois de abrir as **Integrações**. Corrigido.
- **SerpApi**: sem resultado no Google Shopping, a pesquisa segue nas outras lojas. Antes, parava.
- **Editar consumível**: se o consumível mudou noutro aparelho, o **Carregar a versão atual** traz também a duração e os cômodos onde é usado.
- **Substituir**: com um arquivado de volta, o **Desfazer** devolve também a duração, o dia em que ele tinha saído e o que ficou no lugar dele.
- **IA, Tabela FIPE, códigos de barras e SerpApi**: quando a internet cai no meio de uma resposta, a tela diz quem não respondeu.
- **Relatório em PDF**: cada consumível mostra até quando dura.
- **Conferir**: uma marca feita sem conexão que ficou no aparelho por mais de um dia não entra mais, e a tela avisa. Assim, ela não muda uma conferência que já terminou.
- **Importar**: um arquivo que cresce demais ao abrir não entra mais, e a tela diz o limite. Antes, ele podia encher a memória do Home Assistant.

## 1.225.0

- **Conferir um cômodo**: no cômodo, toque em **Conferir** e marque, item por item, **Está aqui** ou **Não achei**. Dá para parar no celular e continuar no computador, e marcar também onde o Wi-Fi não chega. No fim, cada um que você não achou tem **Mudar de lugar**, **Vendido** e **Apagar**. Pelo CorrerIA também.
- **Relatório para o seguro**: no **Filtros** do **Relatório**, escolha **Para o seguro** e a partir de que valor. Vêm os itens do mais caro para o mais barato, com a foto, a marca, o modelo e o valor; no fim, o total e as notas em foto. Um aviso diz quantos estão sem foto ou sem nota.
- **Juntar**: em **Quantidade**, escolha **Somar**, para unidades iguais, ou **É o mesmo item**, para o que foi cadastrado duas vezes.
- **Desfazer a compra no EconomIA**: se o item volta à lista no mesmo dia, o **Dura até** do consumível volta ao de antes.

## 1.224.0

- **Garantias vencendo**: no Agora, 30 dias antes, o nome do item e até quando vale a garantia. Um toque abre a ficha.
- **Avisar a garantia que vence**: um aviso no celular 30 dias antes, com todas as do dia numa mensagem só. Ligue em **Mais › Configurações › Opções › Garantia**.
- **Apagados**: em **Mais › Configurações › Dados**, o que saiu nos últimos 30 dias, com o **Trazer de volta**. As fotos, os anexos e o gosto voltam junto.
- **Juntar**: para o que foi cadastrado duas vezes. Em **Selecionar**, marque os iguais, toque em **Juntar** e escolha qual fica, com as fotos, os anexos e as informações dos outros. O **Desfazer** devolve tudo.
- **Emprestado para**: em **Editar item**, diga com quem está e desde quando. A linha ganha a etiqueta «com Beto», e a ficha, o **Devolvido**. No **Filtros** da tela **Itens**, o **Emprestados** mostra só esses.
- **Nota fiscal**: no celular, o campo do que você nunca vai controlar ocupa a largura toda, com o **Adicionar** embaixo.
- **Mover**: ao levar um item para os Consumíveis, ou de volta, o **Desfazer** devolve também o valor, a quantidade e a duração.
- **Editar item**: quando alguém muda o item ao mesmo tempo, **Carregar a versão atual** traz todos os campos.
- **Adicionar e abrir outro**: o próximo começa sem a marca e o modelo do anterior.
- **Carrinho**: só aparece quando o EconomIA aceita as compras do InventarIA.
- **Relatório**: com todos os cartões escondidos, o **Baixar PDF** fica desligado.
- **Pôr à venda** e **Alterar** vários: no tema escuro, os preços da lista aparecem separados por uma linha.

## 1.223.0

- **Consumíveis acabando**: no Agora, cada linha tem os botões da tela **Consumíveis**: a duração, o **Comprei hoje**, o **Substituir**, o carrinho, o coração e o lápis.
- **Comprei hoje**: um toque na linha, no Agora ou em **Consumíveis**, e a duração conta de hoje. O **Desfazer** volta como estava.
- **Falta**: no **Filtros** da tela **Itens**, os botões **Sem foto**, **Sem valor** e **Sem nota** mostram o que falta preencher. Pelo CorrerIA também.
- **Ignorar o NCM inteiro**: na nota, toque em **Ignorar** e escolha só este produto ou todos do mesmo NCM, nesta nota e nas próximas.
- **Ordem dos cartões no Relatório**: no fim do Relatório, mude a ordem dos cartões e esconda os que você não usa. O PDF sai igual à tela.
- **Novidades da versão**: em **Mais › Sobre**, o que mudou nesta versão e nas cinco de antes.
- **Criar backup sozinho**: vem ligado. Toda semana, um backup na pasta share. Com menos de 2 GB livres, ele espera. Para desligar, vá em **Mais › Configurações › Dados**.
- **Backups na pasta share**: ficam os 10 últimos que o app criou. Antes, ficavam todos. As cópias de antes de restaurar e os arquivos que você pôs na pasta continuam.
- **Salvar sempre à vista**: na **Nota fiscal** e na **Ordem dos cartões**, os botões também ficam presos no fim da janela e não somem ao rolar.
- **Avisos**: com uma janela aberta, o aviso aparece no alto e não cobre os botões.
- **Nomes compridos**: nas listas, o nome do item aparece inteiro.
- **Mudar a ordem**: ao arrastar até a borda, a lista para no fim e não some mais.
- **Celulares estreitos**: na **Duração**, o botão **+** não passa mais da borda.

## 1.222.3

- **Aparência**: num celular bem estreito, os botões do **Tema** têm folga dos dois lados do nome.

## 1.222.2

- Nos celulares mais estreitos, o nome **Sistema**, no **Tema**, ganhou o espaço que faltava até a borda.

## 1.222.1

- Nos celulares mais estreitos, o nome dos botões do **Tema** não encosta mais na borda.

## 1.222.0

- **Proteção**: o Home Assistant só deixa o app abrir as pastas dele, e nenhum outro programa roda dentro dele.
- **Toque**: no celular, ficou mais fácil acertar os botões e as linhas pequenas. A área do toque cresceu; o tamanho, não.
- **Letras**: o coral e o laranja no tema claro e o vermelho no tema escuro ficaram mais fáceis de ler.
- **Vendido**: num celular estreito, o nome do botão aparece inteiro.

## 1.221.0

- **Falar pelo Gemini**: com o CorrerIA ligado (1.164.0 ou mais novo) e a chave do Gemini lá, a **Fala para texto** (Mais ›
  Configurações › Integrações › Falar) tem mais uma opção, o **Gemini pelo CorrerIA**. Serve também para quem não tem fala para
  texto no Home Assistant. O áudio vai para o Google; no nível grátis, o Google usa o áudio para melhorar os produtos dele.

## 1.220.0

- **Instalar e atualizar**: o app chega montado, e o seu Home Assistant só baixa. Atualizar fica mais rápido, e a
  versão nova só aparece quando já dá para instalar.

## 1.219.0

- **Vamos começar**: o cartão da casa nova, no Agora, ficou igual nos 8 apps, com o **Criar o primeiro cômodo** em destaque.
- **Tecla /**: no computador, leva o cursor ao **Procurar** da tela; numa tela sem ele, abre o **Buscar**. A dica aparece no campo.

## 1.218.0

- **Menu do lado**: no computador, o botão ao lado do nome do app recolhe o menu, e a tela ganha a largura. Ficam os ícones, com o número vermelho no canto; passe o mouse para ver o nome da tela. O mesmo botão abre de novo, e o aparelho lembra.

## 1.217.6

- **Agora**: abrir a ficha de um equipamento não tira mais ele das **Novidades para ler**. A novidade conta como lida quando aparece na tela.
- **Relatório**: o **Mostrar itens**, o **Mostrar consumíveis** e o **Mostrar fotos** ficam no **Filtros**, que fecha pelo título. O **Baixar PDF** fica fora, sempre à vista.
- **Sobre**: o **Fechar tudo** fica no alto, como nas outras telas.
- **Gráficos**: agora só mostram. Saíram o toque nas linhas, o **Baixar** das garantias e o **Ver mês a mês**.
- **Câmera**: quando ela não abre, o aviso é curto e traz o **Escolher foto**.

## 1.217.5

- **Nota fiscal**, no celular: os botões de cada item ficam sempre com o mesmo tamanho de letra.

## 1.217.4

- **Nota fiscal**: ao conferir os itens, a foto e o preço ficam em cima dos botões, e o **Quando repor** tem o mesmo desenho e a mesma largura do **Consumível**, do **Item** e do **Ignorar**. No celular, tudo começa alinhado ao nome do item.

## 1.217.3

- **Aparência**: os cantos dos quadros, dos botões e dos campos e a chave de ligar têm a mesma medida nos 8 apps.

## 1.217.2

- **Nomes inteiros**: o cômodo, a loja e o equipamento de nome comprido aparecem inteiros no **Agora** e na barra do lado, em mais de uma linha.

## 1.217.1

- **Falar**: quando o Home Assistant não responde, como ao reiniciar, o cartão diz isso e volta sozinho. Antes, dizia que a casa não tinha fala para texto e mostrava os passos para instalar.
- **Procurar**: acha as palavras em qualquer ordem também em **Cômodos**, **Categorias**, **Pesquisas da IA**, **Apps detectados** e na barra do lado, como o **Buscar** já fazia. «visitas quarto» acha **Quarto de visitas**.
- **Botões de escolha**: a última, quando sobra sozinha numa linha, ocupa a linha toda. No celular estreito, a letra dos botões com ícone não fica mais miúda.

## 1.217.0

- **Dados**: **Importar**, **Versões anteriores**, **Ver backups** e **Começar do zero** aparecem só para quem administra o Home Assistant. Exportar e criar backup continuam para todos.
- **Cômodos no celular**: o nome do cômodo aparece inteiro. Quando falta lugar, o valor vai para baixo dele.

## 1.216.0

- **Dados**: se o arquivo do inventário estragar, o app volta à última versão que abre, e o **Agora** mostra a data da versão. O arquivo estragado fica guardado. Com o disco cheio, o app avisa ao salvar, e o que já estava guardado continua inteiro.
- **Erros**: o que a IA, a fala para texto e o Home Assistant recusam aparece em português, com o que fazer.
- **Sem conexão**: o cartão que não carregou diz «Sem conexão com o Home Assistant.» e tem o **Tentar de novo**. Quando a conexão volta, o cartão carrega sozinho.
- **IMEI, número de série e telefone**: o app tira esses números ao salvar e avisa, venham da nota fiscal, da IA, do CorrerIA ou da digitação.
- **Nota fiscal**: o consumível que a casa já tem vem com **Você já tem: renovar**, e não entra repetido. A nota que já entrou avisa a data, com os itens desmarcados. O gasto entra uma vez só no GerencIA.
- **Editar cômodo**: se outra pessoa mudou o cômodo enquanto você editava, o app avisa ao salvar, e você escolhe qual versão fica.
- **Importar backup**: o app liga o que veio no arquivo e estava desligado, como os consumíveis e a garantia, e avisa.
- **Buscar**: a lista responde na hora também com milhares de itens.
- **Procurar**: o campo é igual em todas as telas. Quando nada tem aquele nome, o **Limpar** fica embaixo da frase.
- **Agora no computador**: o **Procurar** e o **Fechar tudo** ficam em cima, numa linha inteira. A etiqueta e o **Resumo** ficam lado a lado, com a mesma altura.
- **Listas no celular**: **Filtros**, **Agrupar por** e **Ordenar por** começam fechados, com o escolhido ao lado do nome. Os nomes, os valores e os botões aparecem inteiros também nas telas estreitas.
- **Selecionar**: o círculo fica à esquerda da foto, e a linha marcada ganha um fundo.
- **Telas vazias**: cada uma diz o que cadastrar e traz o botão.
- **Relatório**: no celular, cada item é um bloco, com o nome inteiro. No PDF, todo valor aparece inteiro, e o subtotal vai junto com o último item.
- **Janelas**: os botões do fim têm o mesmo tamanho, com o ícone e o nome. **Mover** e **Identificar com IA** escolhem o cômodo e a categoria em botões. No computador, quem toca num campo assim que a janela abre continua nele.
- **Pesquisas da IA**: toda pesquisa tem **Buscar de novo**, **Apagar** e **Ver item**, com as fontes numa lista. Em **Apagar pesquisas**, cada botão diz o que apaga.
- **Gráficos**: a Depreciação dos bens agora se chama **Valor dos bens daqui a um ano**.
- **Exportar**: a linha **Tudo (ZIP)** avisa que as chaves das Integrações não vão junto.
- **Fotos**: a foto que nenhum item, cômodo ou versão usa sai sozinha depois de 30 dias.
- **Letras e cores**: os textos bem pequenos cresceram. Dá para ler os avisos amarelos no tema claro e o **Adicionar mais** da Conversa no tema escuro.

## 1.215.0

- **Agora**: o número vermelho ao lado do nome diz quantas coisas pedem uma ação sua. Ele soma os consumíveis acabando, as notas fiscais por lançar e as novidades para ler. Um cartão escondido na **Ordem dos cartões** não conta.
- **Agora › Consumíveis acabando**: fica antes dos Cômodos, com o que já acabou e o que acaba em até 5 dias. O carrinho põe o consumível na lista de compras do EconomIA, e a linha sai do Agora.
- **Agora › Pendentes de lançamento**: as notas fiscais que você leu e ainda não lançou. Um toque abre a nota, e o **X** dispensa, com o **Desfazer**.
- **Agora › Novidades para ler**: o que a pesquisa da IA achou e ninguém abriu ainda, com os recalls em cima. Um toque abre a novidade, e a linha sai.
- **Nota fiscal**: se os itens entraram e o GerencIA recusou o gasto, a nota continua pendente, e dá para lançar só o gasto.
- **Gostos**: cada linha tem o lápis ao lado da lixeira. Ele muda o nome, o tipo e o porquê, e também passa de amado para odiado. Num consumível, o lápis abre a ficha dele em **Vocês gostaram?**.
- **O nome vem primeiro** em toda janela que cria ou edita, e fica sempre aberto. No item, as fotos ficam logo embaixo.
- **Outro** em toda escolha de tempo: a cada quantos dias conferir as novidades e os recalls, o **Quando repor** da nota fiscal e o **Outro período** nos filtros dos Consumíveis, com o De e o Até. Essas escolhas viraram botões.
- **Opções**: as chaves do Catalogar e do Identificar com IA ficam num campo que fecha, no fim da janela.
- **Buscar › Filtros**: o Cômodo ocupa a largura toda, e a Categoria fica logo embaixo.
- **Configurações › Nota fiscal**: em telas grandes, a lista do **Nunca controlar** fica em duas colunas.
- **Botões**: os do Tipo do bem, do Tema e da Cor do app vão até a borda.
- **Botões no celular**: os do **Agrupar por**, do **Tema** e da **Nota fiscal** ficam com o ícone também nas telas estreitas. No **Relatório**, cada chave tem o tamanho de sempre, uma em cada linha.

## 1.214.1

- **Ícones**: cada coisa tem o mesmo ícone nos apps da casa, como o do **Relatório**, o das **Integrações** e o dos **Sensores no Home Assistant**.
- **PDF do Relatório**: as setas e os sinais de conta saem certos, e um emoji no nome não vira mais «?».
- **Listas de escolha**: a busca que não acha nada diz «Nada com esse nome. Tente outra palavra.», como nos outros apps.
- **Botões**: a seta de ir para o começo não cobre mais os botões do **Selecionar**, e nenhum nome encosta na borda do botão.
- O app precisa do **Home Assistant 2025.8** ou mais novo.

## 1.214.0

- **Nota fiscal**: ao lado do Consumível e do Item, o **Ignorar**. Ele põe o código de barras do produto, ou o nome quando não há código, no **Nunca controlar**, e o item vai para o grupo **Ignorados**, no fim da lista e fechado. Tocar em Consumível ou Item num ignorado tira o item do Nunca controlar.
- Tocar em Consumível ou Item não mexe mais a rolagem da lista.
- O **Nunca controlar** (Opções › Nota fiscal) aceita também o código de barras.
- Em telas largas, cada item da nota fica numa linha só: o nome, a foto com a quantidade e o valor, os botões e o Quando repor.

## 1.213.0

- Acabamento: os espaços de todas as telas vêm das medidas do padrão. O título «itens encontrados» do Catalogar com IA fica no tamanho dos títulos de grupo.

## 1.212.0

- **Nota fiscal**: cada consumível tem o **Quando repor** ao lado (de 1 semana a 1 ano). Ele já vem com a duração do consumível de mesmo nome, quando a casa tem um. Ao adicionar, vira a duração do consumível.
- **Nota fiscal**: o produto achado pelo código de barras mostra a foto dele, e a foto entra no item ao adicionar. A nota não traz foto: ela vem das bases abertas de produtos e da SI5 Global, quando o produto está lá.
- **Nunca controlar** (Configurações › Opções › **Nota fiscal**): escreva um pedaço do nome, como alface, ou o NCM do produto. O que casar vem desmarcado ao ler a nota, com o selo **Nunca controlar**.
- **Uso da IA** (Configurações › Integrações): no computador, o cartão ocupa a largura toda. O histórico fica à esquerda, e os **Últimos pedidos** à direita, já abertos.

## 1.211.1

- **Conversa**: o campo e os botões com a altura dos outros apps.

## 1.211.0

- **Cartões fechados**: todos com a mesma altura, a mesma dos outros apps, com o título no meio.
- **Vendas**: sem o ⋯. No celular, o **Vendido**, o **Alterar venda** e o **Tirar da venda** ficam embaixo do item, com o ícone e o nome.
- **Nota fiscal**: o Voltar do celular fecha a janela e fica no app. Antes, a janela aberta pelo **Adicionar** fazia o Voltar sair do app. O mesmo vale para o **Adicionar item**, o **Adicionar bem** e o **Adicionar consumível**.
- **Nota fiscal › Itens da nota**: o **Marcar todos**, o **Desmarcar todos** e os outros botões ficam em duas colunas iguais, como nos outros apps.
- **Anexos**: no celular, os botões de cada arquivo também ficam em duas colunas iguais.
- **Consumível › Ajuste rápido**: os botões dizem «30 dias» e «7 dias». O sinal fica só no ícone.
- **Pôr na lista de compras**: com a janela «em qual lista?» aberta, sem o aviso por cima. A lista marcada já mostra onde o item está.
- **Preço de mercado**: sem resultado, o app diz «Nenhum preço encontrado para este item. Tente com a marca e o modelo no nome.», sem a mensagem em inglês.
- **Códigos de barras**: o produto achado fica 150 dias guardado no app, e cada uso do mesmo código conta os 150 dias de novo. Antes, eram 90 dias.
- **Abas com ícone também no celular**: as abas das Pesquisas da IA e de Configurações.
- Sem o «(opcional)» nos campos.
- Na ficha do item, a **Quantidade** não encosta mais no valor.
- **Botões de escolha no celular**: quando quatro ou mais opções não cabem numa linha, elas vão para duas colunas, com o ícone e a letra de sempre. Antes, a letra diminuía e o ícone sumia.

## 1.210.1

- **Buscar**: nos Filtros, um botão com o nome em duas linhas (como «Todos os cômodos» num celular) fica da mesma altura que os outros.

## 1.210.0

- **Cor das pessoas**: em **Quem recebe** (Novidades e Conferir recalls), cada pessoa aparece na cor que tem na CronologIA, com o pontinho no botão e, escolhida, o fundo clarinho nessa cor. Quem não está na CronologIA fica como antes.

## 1.209.0

- **Cor do cômodo**: no **Novo cômodo** e no **Editar cômodo**, o campo **Cor**, com as 12 cores das categorias. Cada cômodo já vem com uma.
- O pontinho na cor do cômodo aparece ao lado do nome na barra lateral, no Agora, em Cômodos, no alto do cômodo e na linha de cada item.
- Ao escolher o cômodo de um item, no **Filtros** do Buscar, no Catalogar e na **Nota fiscal**, o botão do cômodo tem o pontinho e, escolhido, o fundo clarinho na cor dele. Agrupado por cômodo, o ícone de cada grupo também.
- A cor do app continua no resto da tela. Os outros apps da família recebem a cor de cada cômodo.

## 1.208.1

- **Caixas de seleção**: o nome de cada grupo de opções (por exemplo, os grupos de contas e cartões) aparece sem letras maiúsculas, no mesmo tamanho dos títulos dos campos dos outros apps.

## 1.208.0

- **Botões de escolha**, em todo o app: a mesma letra, a mesma borda e os mesmos cantos no Filtros, no Agrupar por, na Nota fiscal e nas janelas. O marcado fica sempre cheio na cor do app; antes, em alguns lugares, ficava clarinho.
- **Marcar itens**: as fotos do cômodo, os itens achados no Catalogar, os apps lidos pela IA e o que usar de um anexo têm o círculo das listas, no lugar da caixinha quadrada.
- **Campos**: o nome do campo um pouco mais longe do campo, a borda um pouco mais forte e, nos filtros e na Nota fiscal, a letra do tamanho dos outros campos.
- **Filtros**: o nome de cada grupo com o ícone do tamanho e da cor dos outros títulos.
- **Integrações**: os títulos e as cotas sem as letras maiúsculas.

## 1.207.0

- **Gráficos**: o cartão novo **Uso da IA**, como o do CorrerIA. Em cima, o custo do mês com a previsão até o fim do mês, os tokens com quantos pedidos e o custo de hoje com o dos 7 dias. Embaixo, o **Custo por tipo**, o **Claude e Gemini** e o **Tokens por tipo**, com o nome inteiro de cada tipo. Só aparece com custo no mês, e entra na **Ordem dos cartões**.
- **Uso da IA › Agrupar por › IA**: o custo dos dias antes da 1.206.0 vai para o Claude ou o Gemini quando o dia usou só uma das duas. Antes, tudo aparecia como **IA não anotada**.
- **Buscar** e **Itens**: a ordem saiu dos **Filtros** e ganhou o seu bloco, **Ordenar por**, logo abaixo do **Agrupar por**. Um toque no título fecha o bloco e mostra a ordem escolhida ao lado; o aparelho lembra.
- **Nota fiscal**: o campo das **Parcelas** ficou igual aos outros campos do app e fica ao lado do **Outro**, com o valor de cada parcela embaixo.
- **Uso da IA**: o tipo **Conversar** agora se chama **Conversa por chat**, aqui e no Uso da IA do CorrerIA, como nos outros apps.
- **Uso da IA**: o nome de cada quadro (Hoje, 7 dias, Este mês) aparece como se escreve, sem as letras maiúsculas, e vai para a linha de baixo quando não cabe.

## 1.206.0

- **Uso da IA do CorrerIA**: cada pedido do InventarIA aparece lá com o mesmo nome do Uso da IA daqui, como **InventarIA: Recursos dos equipamentos** e **InventarIA: Identificar item pela foto**.
- **Buscar › Filtros**: cada opção ganhou o seu ícone (o tipo, o cômodo e a ordem), e cada categoria mostra a cor dela; a categoria marcada fica com o fundo na cor dela.
- **Cadastro**: a categoria marcada fica na cor dela, não na cor do app.
- **Nota fiscal**: as Parcelas ganharam o **Outro**, para escrever quantas parcelas (até 120). Embaixo aparece o valor de cada uma.
- **Nota fiscal**: no **Cartão de crédito**, a Conta mostra só as contas com cartão de crédito no GerencIA; no **À vista / PIX / Débito**, só as que aceitam débito.
- **Nota fiscal**: o check dos itens ficou igual ao do Selecionar das listas, um círculo na cor do app.
- **Nota fiscal**: cada item mostra **Consumível** e **Item** lado a lado; toque no que ele é. Antes era um botão só, e não ficava claro que tocar trocava.
- **Uso da IA**: o custo ganhou o **Agrupar por**, como no CorrerIA: **Tipo e IA**, **Tipo** ou **IA**. Cada linha diz quantos pedidos foram.
- **Uso da IA**: saiu a lista **Em 7 dias**, e as notas de onde ver o consumo ficam recolhidas em **Onde ver o consumo e o saldo**.

## 1.205.0

- **Nota fiscal**: a janela ficou larga no computador, como as outras de adicionar.
- **Nota fiscal**: no Lançar gasto no GerencIA, a **Conta / banco** e a **Categoria** mostram a cor de cada uma, como no GerencIA; a marcada fica com o fundo na cor.
- **Nota fiscal**, **Preencher também** e **Guardar esta foto**: a caixa de marcar virou a chave, a mesma das Configurações.
- **Uso da IA**: cada linha do custo diz que é do InventarIA («InventarIA: Recursos dos equipamentos») e todo pedido à IA tem um nome que diz o que é, como **Anexos de itens**, **Anexos de bens** e **Leitura de NFC-e/NF-e**. As novidades e a escolha dos apps contam à parte das dos equipamentos, e ler a foto do consumível conta à parte do Digitalizar com IA.
- **Uso da IA**: saiu a frase «A lista é deste mês. O CorrerIA estima o custo…» embaixo do custo.

## 1.204.0

- **Nota fiscal**: na revisão dos itens, o **Cômodo para os itens da casa** agora é um botão por cômodo, como no resto do app. O Cômodo, os **Itens da nota** e, no Lançar gasto no GerencIA, a Conta / banco, a Categoria e as Parcelas abrem e fecham pelo título, com o **Abrir tudo** e o **Fechar tudo** no alto da janela.

## 1.203.0

- **Gostos**: a janela Amar marca ou produto ganhou, antes do Tipo, a escolha **Amei** ou **Odiei**. O título, a dica e o exemplo seguem a escolha.
- **Adicionar do CorrerIA**: no lugar de Item amado e Item odiado, um só **Gostos**. Entram também **Categoria** e **Catalogar itens com IA** (com a IA ligada).
- **Pôr na lista** (com mais de uma lista no EconomIA): já põe na lista padrão e abre o **Em qual lista?** com ela marcada. Tocar em outra lista põe lá também. Vale na ficha e no carrinho da linha do consumível.
- **Filtros**: Tipo, Cômodo, Categoria e Ordem agora são botões, como os outros campos do app, em vez de caixas de seleção.
- **Nota fiscal › Lançar gasto no GerencIA**: Conta / banco, Categoria e Parcelas agora são botões.
- Saiu a frase «Também dá para arrastar ou colar com Ctrl+V.» do Catalogar e das fotos do item. Arrastar e colar continuam funcionando.

## 1.202.2

- **Padrão de faixa de alerta e alerta retrátil (`PADROES.md`)**: **Pendentes de lançamento** (na tela de Nota fiscal) agora usa o alerta retrátil com contagem em pílula, e os avisos/erros de formulário (`.nfce-alert`, `.formerr`) seguem o mesmo visual da família.
- **Nota fiscal (rolagem única no celular e computador)**: removida a rolagem interna travada da lista de itens (`.nfce-lista`) e das pendentes para que o topo da nota role junto com a tela inteira, sem cabeçalho fixo comendo espaço no celular.

## 1.202.1

- **Nota fiscal aberta direto por QR Code / chave (`?novo=cupom&nfce=...`)**: ao abrir a janela de **Nota fiscal** com o link do QR Code ou a chave de 44 dígitos (por exemplo, bipando no **Pedir algo…** da Tela cheia do CorrerIA), a nota já começa a carregar automaticamente (ou abre direto da revisão se já estiver no backup).

## 1.202.0

- **Integração de códigos de barras (EAN) para o EconomIA**: nova rota autenticada `GET /api/integracao/ean/<codigo>` que reutiliza a base local de EANs já lidos no InventarIA (`ean_cache.json`), as bases Open Facts (Food, Beauty, Products e Pet Food) e a chave da **SI5 Global** configurada aqui — sem precisar cadastrar a chave de novo no EconomIA.

## 1.201.1

- **Nota fiscal (reaproveitamento imediato da base local de EAN e IA)**:
  - Ao ler ou reabrir uma nota, os produtos cujo EAN **já existe na sua base local** (`ean_cache.json`) já vêm preenchidos automaticamente — sem fazer nenhuma consulta externa nem gastar cota.
  - Ao clicar em **Completar nomes (EAN / IA)**, os resultados (tanto EAN quanto IA) passam a ficar salvos também no backup daquela nota (`nfce_cache.json`), então fechar e reabrir depois traz tudo já preenchido sem pesquisar de novo.

## 1.201.0

- **Nota fiscal › Pendentes de lançamento**: a tela inicial agora lista as notas já salvas no backup interno que ainda faltam lançar no InventarIA — basta tocar para abrir direto na revisão (sem reconsultar a SEFAZ) ou clicar no `×` para dispensar; removido o texto de instrução redundante do topo.
- **SI5 Global (30 consultas/dia)**: limite diário atualizado para **30 consultas/dia** (plano gratuito oficial) e busca otimizada para consultar primeiro as bases abertas ilimitadas (**Open Food / Beauty / Products / Pet Facts**) e só gastar a cota da SI5 Global nos itens não encontrados.
- **Gráficos › Cotas das integrações**: corrigida a cor da barra de progresso (`var(--tag)` no lugar de `--accent`), que aparecia invisível.

## 1.200.1

- **Nota fiscal em etapas separadas**: a tela de revisão agora fica limpa só com os itens; ao clicar em **Prosseguir**, abre uma etapa dedicada para definir a parte financeira (**Lançar gasto no GerencIA**), com botões de forma de pagamento na cor do app e **Voltar** (no título e no mouse) retornando para os itens.

## 1.200.0

- **Nota fiscal integrada ao GerencIA**:
  - Leitura automática do meio de pagamento e da bandeira do cartão tanto no XML quanto na tela detalhada da NFC-e / NF-e.
  - Na tela de revisão da nota (quando o **GerencIA** estiver conectado ao **CorrerIA**), novo bloco **Lançar gasto no GerencIA** (ligado por padrão) com descrição, valor, forma de pagamento (**À vista / PIX / Débito** ou **Cartão de crédito** com parcelas), conta/banco e categoria reais do GerencIA.
  - Proteção contra duplicidade: o backup interno da chave de 44 dígitos registra quando a nota já foi lançada no GerencIA e traz o interruptor desligado com o selo **Já lançado** se você reabrir o mesmo cupom.

## 1.199.5

- **Nota fiscal**: botão principal renomeado de **Abrir no Chrome virtual** para **Abrir NFC-e/NF-e**.

## 1.199.4

- **Nota fiscal (backup pela chave, Voltar no título e botões na largura inteira)**:
  - Backup interno por chave de acesso (44 dígitos) em `nfce_cache.json`: uma nota já lida abre direto na revisão/EAN ao colar a mesma chave ou QR Code novamente, sem abrir o Chrome virtual nem reconsultar a SEFAZ.
  - Botão **Voltar** movido para o cabeçalho (no padrão dos apps), deixando **Ler nota aberta** na largura inteira; botão **Voltar** do mouse/navegador agora volta para a etapa inicial do modal em vez de fechar a tela toda.
  - Adicionado `data-sc-grade` nos botões da tela inicial para que **Ler QR / código de barras** e **Importar XML / HTML** dividam 100% da largura (50/50) sem o `semcorte.js` criar uma 3ª coluna vazia.

## 1.199.3

- **Nota fiscal (EAN / IA sob demanda)**: ao ler a nota (Chrome virtual ou XML/HTML), os nomes não são mais substituídos automaticamente pelo EAN — a consulta nas bases de código de barras (SI5 Global / Open Facts) e na IA agora só roda quando você clica em **Completar nomes**, analisando apenas os itens marcados.

## 1.199.2

- **Tela Nota fiscal (NF-e / NFC-e)**:
  - Corrigida a largura do conteúdo dentro do modal (eliminando a faixa vazia à direita no cabeçalho e no Chrome virtual) e removida a margem sobrando dos textos de ajuda.
  - Removido o botão **Já abri a nota no Chrome virtual**, aplicados os tokens visuais e o botão principal verde (`btn primary`) do InventarIA e padronizados todos os botões e campos na altura (`50 px`) e largura da tela — incluindo o campo da chave ao lado de **Copiar chave** e a lista de itens da revisão (mesma largura e altura nos botões **Item** / **Consumível**, todos alinhados na mesma reta).
  - Ao fechar ou sair da tela do Chrome virtual, restaura automaticamente a janela do Chrome virtual (saindo da tela cheia da nota e fechando as abas temporárias da SEFAZ).
  - Corrigido o cancelamento ao escolher arquivo em **Importar XML / HTML** (antes, cancelar o seletor de arquivos disparava `cancel` até o `<dialog>` e fechava o modal inteiro).

## 1.199.1

- **NFC-e detalhada (SC e portais XSLT) com códigos de barras**:
  - Normalização de códigos **GTIN-14** com zero à esquerda (`0789…` / `0762…`, padrão enviado pela SEFAZ) para **EAN-13**, permitindo identificar os produtos nas bases de código de barras.
  - Detecção correta do modelo (`65` NFC-e vs `55` NF-e) e do estabelecimento (sem confundir com o destinatário) ao ler a tela **NFC-e detalhada**, mantendo itens de supermercado como consumíveis por padrão e corrigindo tags vazias (`<br>`, `<input>`, `<link>`) no parser HTML.
  - Busca de EAN ajustada (menor concorrência, nova tentativa automática em limite temporário `429`/`503` e cache de 24 h para não encontrados) para não perder itens em compras grandes.

## 1.199.0

- **Códigos de barras nas notas fiscais (SI5 Global + Open Products/Pet Facts)**:
  - Adicionadas as bases abertas **Open Products Facts** (limpeza, casa e bens) e **Open Pet Food Facts** (ração e pet) sem precisar de chave, junto com Open Food Facts e Open Beauty Facts.
  - Nova integração opcional **SI5 Global (códigos de barras)** em **Configurações › Integrações** (catálogo brasileiro com nome completo, marca e categoria; até 100 consultas grátis por dia), com faixa colorida de uso diário, presença em **Gráficos › Cotas das integrações** e na ferramenta `cotas` do **CorrerIA**.
  - Corrigida a atualização ao vivo da faixa de uso após clicar em **Testar** em **Google Cloud Vision** e **SerpApi**.

## 1.198.2

- **Textos (revisão `IN1–IN8`)**: textos mais curtos, sem jargões (`DANFE`, `EAN`, `captcha`, `SEFAZ`) e sem explicações redundantes nas telas de **Nota fiscal**, **Google Cloud Vision**, **SerpApi**, **Gráficos › Cotas das integrações** e **Identificar com IA**.

## 1.198.1

- **Ficha do item › Manual e recall**: quando há apenas um botão na seção (como **Manual e recall** antes de guardar o link), ele agora ocupa a largura inteira em vez de metade da linha.

## 1.198.0

- **Identificar com IA**: agora também identifica e preenche automaticamente **Marca** e **Modelo** do item (editáveis na revisão antes de tocar em **Atualizar item**, com suporte a **Desfazer**), facilitando **Manual e recall** e **Preço de mercado**.

## 1.197.1

- **Pôr à venda › Preço de mercado**: os botões **Usar este preço** e **Buscar de novo** (e **Buscar preço de mercado**) agora ocupam a largura inteira da janela.

## 1.197.0

- **Gráficos › Cotas das integrações**: o quadro de cotas saiu de **Configurações › Integrações** e foi para a aba **Gráficos**, no mesmo visual de barras do CorrerIA (com suporte à **Ordem dos cartões**).
- **Configurações › Integrações (Google Cloud Vision e SerpApi)**: faixa colorida de uso no padrão do CorrerIA (`Usado neste mês · restam X`), ícones corrigidos (`Chave` e `Fotos da internet`), texto corrido sem quebras indevidas em **Preço de mercado (usados)**, alinhamento do bloco **Onde o SerpApi é usado no InventarIA** e espaçamento padronizado dos botões.
- **Nota / Cupom fiscal (NF-e / NFC-e)**: suporte completo para **NF-e (modelo 55)** além de NFC-e — leitura de código de barras (Code-128 / ITF) do DANFE pela câmera, abertura direta no Portal Nacional da NF-e com botão **Copiar chave**, parser do HTML da aba **Produtos e Serviços** (incluindo EAN comercial) e sugestão inteligente de **Item** para NF-e (e **Consumível** para alimentos/limpeza/higiene/pet).
- **Preço de mercado (Google Shopping / SerpApi)**: filtro por aderência ao modelo/marca do item, exclusão de acessórios e extremos altos/baixos (IQR) e estimativa realista de usado (~70% do preço mediano de novo) quando o Google Shopping só retorna anúncios novos, explicando claramente a faixa de novo no resumo.

## 1.196.0

- **Cupom fiscal (NFC-e / NF-e)** movido do CorrerIA para o **InventarIA**: agora disponível em **+ Adicionar › Cupom fiscal (NFC-e)** e também no **+ Adicionar › InventarIA** do CorrerIA.
  - Leia o QR Code pela câmera, cole o link ou chave de 44 dígitos para abrir no **Chrome virtual** (via CorrerIA), resolva a verificação da SEFAZ na sua frente e toque em **Ler cupom aberto**, ou importe o arquivo **XML / HTML**.
  - **Identificação automática por código EAN (grátis)**: quando a nota traz código EAN/GTIN (como no XML), o InventarIA consulta automaticamente **Open Food Facts** e **Open Beauty Facts** (com cache local) para trazer o nome completo, marca, peso/volume e categoria.
  - **Completar nomes (EAN / IA)**: na revisão dos itens, também é possível expandir nomes abreviados de cupom HTML sem EAN usando a IA ligada no InventarIA.
  - Envia os itens conferidos direto para **Consumíveis** e/ou para o cômodo escolhido.

## 1.195.0

- **Identificar com IA (Google Cloud Vision)**: com a IA ligada, o Cloud Vision não substitui mais a resposta da IA por etiquetas cruas em inglês — passa a enviar pistas auxiliares (logos e páginas parecidas) para a IA conferir na foto e devolver nome, detalhes e categoria em português; com a IA desligada, continua funcionando como fallback.
- **Preço de mercado**: campo de valor editável em R$ ao lado de **Usar este valor** (já preenchido com a média encontrada) para digitar e aplicar qualquer valor que quiser no item, e correção na pontuação do resumo do Google Shopping Brasil.
- **SerpApi em Configurações › Integrações**: indica claramente onde o SerpApi (Google Shopping Brasil, Amazon e Google Imagens) é usado no InventarIA (**Preço de mercado (usados)** e **Fotos da internet**), com o aviso de que desligado volta para a IA.
- **Catalogar itens com IA**: removido o botão `<` (voltar) largo do rodapé da tela de revisão dos itens encontrados.
- **Substituir › Colar mensagem**: removida a frase de ajuda acima do campo de mensagem.
- **Amados e Odiados**: os cartões **Marcas** e **Produtos** agora só aparecem quando houver alguma marca ou produto neles (como já acontecia em **Amados**), sem mostrar «Nenhuma marca odiada» nem «Nenhum produto odiado» quando você já tem um item odiado na aba.
- **Editar item › Marca e modelo**: novo botão **Buscar manual e recall** direto dentro da edição do item (salva marca/modelo se alterados e já abre a busca).

## 1.194.1

- **Adicionar pelo CorrerIA**: «Marca ou produto amado» e «Marca ou produto odiado» agora se chamam **Item amado** e **Item odiado**.

## 1.194.0

- **Google Cloud Vision**: identifica marca e modelo pela foto do item antes de chamar a IA (1.000 fotos/mês grátis, enviando só a foto em base64), inclusive com **Usar IA** desligado.
- **SerpApi (Fotos da internet e Preço de mercado)**: busca fotos limpas pelo Google Imagens e preços reais no Google Shopping e na Amazon Brasil (250 buscas/mês grátis), funcionando também com a IA desligada.
- **Pôr à venda**: nova seção **Preço de mercado** na própria janela, com **Buscar preço de mercado** e **Usar este preço**.
- **Cotas das integrações**: quadro no topo de **Integrações** com o consumo mensal do SerpApi (saldo real da conta) e do Google Cloud Vision.
- **CorrerIA**: novas ferramentas `preco_mercado` e `cotas` para consultar preço de mercado de um item e cotas das integrações pelo chat.

## 1.193.2

- **Pesquisas da IA**: o **Os que faltam** fica de contorno, na cor normal, como o **Todos**.

## 1.193.1

- **Caixas de seleção**: a mesma dos outros apps da família, que mostra a foto de cada opção quando ela tem uma.

## 1.193.0

- **Agora**: o botão **Ordem dos cartões** no fim da tela, como nos Gráficos. Arraste para mudar a ordem dos cartões de baixo, desligue os que não quer ver e use **Voltar à ordem de sempre**.
- **Pesquisas da IA**: no computador, o **Todos**, o **Os que faltam** e o **Limpar** ocupam a largura toda do cartão, como no celular.

## 1.192.0

- **Sensores no Home Assistant**: dois sensores novos, para painéis e automações:
  - **Consumíveis que já acabaram**, com os que acabam esta semana e o próximo a acabar (com **Usar consumíveis**);
  - **Garantias que acabam em 30 dias** (com **Controlar garantia**).
- Os dois não dependem da IA: o cartão **Sensores no Home Assistant** aparece também com a IA desligada.
- Quando o Home Assistant reinicia, os sensores voltam em até 5 minutos.

## 1.191.1

- **Pesquisas da IA**: no computador, o **Todos** e o **Os que faltam** ficam da largura do **Limpar**, em todas as abas.
- **Novidades**: antes da primeira conferência, a lista diz «Toque em Os que faltam», o nome do botão de hoje.

## 1.191.0

- **Pesquisas da IA**: as seis abas têm só dois botões, do mesmo tamanho:
  - **Todos** pesquisa todos de novo;
  - **Os que faltam** pesquisa só os que ainda não têm a resposta.
  - O **Escolher quais** saiu de todas as abas.
  - Nas **Novidades** e nos **Recursos**, o **Todos** é novo.
- **Apps do computador**: saíram o **Conferir todos** e o **Escolher quais**, porque as Novidades já conferem os apps. O **Novo app** ficou na cor normal.
- **Apps do celular**: ganhou o **Novo app** e o **Encontrar com IA**, como os apps do computador.
- A aba **Amados e odiados** agora se chama **Gostos**.
- **Ficha do item**: o **Adicionar foto** ficou na cor normal.
- **Consumíveis**: o «acabou em» volta para a linha de cima, sozinho à direita, e os botões ficam embaixo, em todas as larguras.
- **Gráficos › Depreciação**: os anos do eixo não ficam mais um em cima do outro.
- **Relatório**: os cartões dos gráficos e do valor têm a borda, e os que ficam lado a lado têm a mesma altura.
- **Editar cômodo**: o **Escolher fotos** fica ao lado do campo **Código**.

## 1.190.0

- **Toda escolha em botões tem o ícone**, como os outros botões: a **Duração estimada** (no consumível e no **Substituir**), os ajustes rápidos da duração, o **No lugar dele**, o **Percentual sobre o valor** do **Pôr à venda**, as listas do **Pôr na lista de compras** e as escolhas do **Alterar** de vários itens (o **Manter**, o cômodo, a zona, o **À venda**, a duração).
- **Fotos**: o **Usar foto** e o **Usar 2 fotos** não perdem mais o ícone ao escolher as fotos.
- **Substituir**: embaixo do nome, saiu a frase «Vai para os arquivados. A avaliação dele fica guardada.».
- **Ficha do item**: o **Identificar com IA**, embaixo das fotos, fica na cor normal dos botões, sem o fundo laranja.
- **Gráficos** e **Relatório**: o **Valiosos sem foto ou nota** passa a ser **Valiosos sem foto**: só a foto conta, com ou sem os **Anexos**. Cada linha mostra o item, o cômodo e o valor.
- **Gráficos** e **Relatório**: saiu o **Amados × odiados**, também do PDF. Os amados e os odiados continuam em **Mais › Amados e odiados**.
- **Itens** e **Bens**: na linha, o **Pôr à venda** fica só com o ícone, também no computador. Num item à venda, no computador, o **Vendido**, o **Alterar venda** e o **Tirar da venda** ficam direto na linha, só com o ícone, sem abrir o ⋯.
- **Pesquisas da IA › Manuais** e **Recalls**: o **Limpar** de cada aba apaga só o dela: **Limpar manuais** nos Manuais e **Limpar recalls** nos Recalls. O item limpo volta para **Os que faltam**.
- **Configurações › Integrações › Manual e recall**: saiu a caixa **IA da busca**. A busca usa a IA de **Para pesquisar na internet**, em **Configurações › IA**, como as outras pesquisas do app.

## 1.189.2

- **Compras no EconomIA**, na janela de um consumível: o **Em qual lista?** não fica mais colado nas listas, e cada lista é um botão como os outros da janela, com a borda, o mesmo tamanho e o texto legível. A caixa fica à mesma distância dos botões que a lista de cima.

## 1.189.1

- **Relatório**: a tela, a linha do Mais e o PDF se chamam só **Relatório**, como na barra lateral (antes, **Relatório do inventário**).

## 1.189.0

- **Pesquisas da IA**: as abas **Recalls** e **Manuais**, como a dos Preços de mercado, com a busca com fonte ligada. Cada uma lista os itens com marca e modelo e mostra o recall ou o manual de cada um.
- **Os que faltam** busca os itens ainda não buscados; **Escolher quais** busca os marcados. Um toque num item abre a resposta, com **Guardar o link do manual**, **Buscar de novo** e **Apagar**.
- **Limpar manuais e recalls** apaga o que a busca achou. O link guardado na ficha fica.

## 1.188.0

- **Para pesquisar na internet** (Configurações › Integrações › IA): com o CorrerIA 1.138.0 ou mais novo, a caixa mostra também o **Claude pelo CorrerIA** e o **Gemini pelo CorrerIA**. Eles pesquisam as fotos da internet, as novidades, os recursos, o parecer e o preço de mercado, sem ligar nada no Home Assistant.
- **Igual à de conversar**: com a de conversar pelo CorrerIA, as pesquisas na internet também vão por ela.
- **Manual e recall**: escolha a **IA da busca** embaixo de **Usar a busca com fonte**: **Claude pelo CorrerIA** ou **Gemini pelo CorrerIA**. A ficha diz qual IA buscou.
- Com um CorrerIA de antes, nada muda: a busca é pelo Gemini, e a caixa de pesquisar só mostra as IAs do Home Assistant. A frase embaixo dela diz para atualizar o CorrerIA.

## 1.187.0

- **Gráficos › Ordem dos cartões**: o botão fica no fim da própria tela, como no ResolvIA. Arraste um cartão pela alça para mudar a ordem; vale para todos da casa, no celular e no computador.
- **Ordem dos cartões**: cada cartão tem a chave **Mostrar**. Desligado, ele sai dos Gráficos e fica apagado na janela.
- **Voltar à ordem de sempre**: volta a ordem de antes, sem ligar de novo os cartões desligados. Na ordem de sempre, fica apagado.
- **Uso da IA**: a nota do custo diz o mês dos preços que o CorrerIA usou («com os preços de novembro de 2026»).

## 1.186.0

- **Uso da IA**: os **Últimos pedidos** ficam no fim do cartão, depois das notas, iguais aos do CorrerIA (a seta e o relógio). Abertos, continuam abertos quando você toca num dia.
- **Uso da IA**: com a IA pelo CorrerIA, só a nota do CorrerIA. A nota do Gemini, do Claude ou da OpenAI aparece só para a IA que o app usa pelo Home Assistant.
- **Uso da IA** com as palavras novas: «chamada» virou «pedido» e «cota» virou «limite» («1 recusado pelo limite»). O sensor da IA nas **Sensores no Home Assistant** também.
- **Falar**: no computador, a janela é pequena (até 440 px), no meio, também o **Transcrevendo…** depois dela; a de conferir os itens fica com a largura de sempre. No celular, nada muda.
- **F3**: com a Conversa aberta, o F3 fecha a Conversa.
- As listas dentro de um cartão (**Arquivados**, **Vendidos**, **Apps detectados**, **Seus apps**…) com o mesmo jeito dos **Últimos pedidos**, na cor do app.
- Textos mais curtos em Configurações: Uso da IA, Memória da IA, Falar, Usar IA, CorrerIA, Sensores no Home Assistant, Versões anteriores e Começar do zero. Saíram a nota «O consumo exato fica no painel do provedor da IA» e, na Nova tarefa no ResolvIA, o aviso «Guardado no ResolvIA: a lista não aceita data.».
- **IA** e **Falar** (Configurações › Integrações): **Para conversar**, **Para ler fotos e PDFs**, **Para pesquisar na internet** e **Fala para texto** com o nome em cima e a caixa embaixo, na largura toda, como nos outros apps. Embaixo da de pesquisar fica uma linha só; os passos de cada IA estão na Documentação.
- **Manual e recall** (o cartão que se chamava **Busca com fonte (Gemini)**): a chave **Usar a busca com fonte** no lugar das três escolhas. A busca é só pelo CorrerIA; sem ele, a chave fica desligada e diz o que ligar. A chave própria do Gemini não é mais usada: ao atualizar, quem a usava passa ao CorrerIA (ou fica com a busca desligada) e ela é apagada.
- **Conferir recalls sozinho** no lugar do **Conferir recalls todo mês**, como nas Novidades: **Horário**, **A cada** e **Até**; com **Avisar no celular**, **Quem recebe** e **Testar no meu celular**. O aviso vem só para recall novo, com o nome do item, e abre a ficha; o item que as Novidades já avisaram não recebe outro. Quem tinha o de todo mês ligado passa a cada 30 dias, às 10:00.
- **Quem recebe**: no celular, o nome de quem está **sem celular** aparece inteiro.
- **Adicionar**: o botão laranja do alto se chama sempre **Adicionar**, em todas as telas, e faz o mesmo de antes (em Cômodos, cria um cômodo; em Categorias, uma categoria; em Vendas, põe à venda). Passando o mouse, ele diz o que cria.
- **Amados e odiados**: as marcas e os produtos em dois cartões, **Marcas** e **Produtos**, cada um com o ícone e quantos são («1 odiada», «2 odiados»), nos Amados e nos Odiados. A linha mostra o nome, «pelo EconomIA» quando veio de lá e o porquê.
- **Amados e odiados**: o **Amar marca ou produto**, como o Odiar: na aba Amados, o **Adicionar** do alto (no celular, o **+**) pede o tipo, o nome e o porquê.
- **Amados e odiados**: a lista vazia de marcas ou de produtos só diz que está vazia; o **Odiar marca ou produto** fica no **Adicionar** do alto (no celular, o **+**).
- **Amados e odiados**: a linha de um consumível amado ou odiado sem a coluna do estoque, com a lixeira para tirar dos amados ou dos odiados (com o **Desfazer**). Tocar na linha ainda abre a ficha.
- **Adicionar pelo CorrerIA**: também **Marca ou produto amado** e **Marca ou produto odiado** (com os consumíveis ligados), que abrem o Amar e o Odiar daqui.
- **Editar** um item: o **Digitalizar com IA** fica só ao adicionar um item novo.
- **Anexos**: saiu o aviso «O arquivo pode ter o número de série; o app não lê nem guarda esse número.», da ficha e do **Editar**.
- **Anexos**: numa janela larga, os botões de cada anexo ficam à direita, na linha do nome; numa média, em duas colunas embaixo do nome; no celular, como antes.
- **Adicionar arquivo**, **Nova tarefa** e **Nova folha**: na cor de um botão normal, com o **+**, na largura da seção.
- **Foto grande** (o visor das fotos do cômodo e do item): no tema claro e no escuro, com as cores do resto do app.
- **Uso da IA** na ordem do CorrerIA: os números e o gráfico; **Em 7 dias**, com os tipos de uso; com pedidos pelo CorrerIA, **Custo pelo CorrerIA**, com o custo de hoje, dos 7 dias e do mês e a lista do mês por tipo (o valor e os tokens); as notas; e, no fim, os **Últimos pedidos**. Menos de 1 centavo aparece como «US$ 0».
- Textos revistos, iguais aos dos outros apps: os erros de **Importar** e de backup dizem o que houve e o que fazer; também os do microfone, da câmera, do Whisper, da IA pelo CorrerIA e do limite da IA («O limite da IA acabou por agora»). Os caminhos usam › (Mais › Configurações › Opções).
- **IA**: «Usa a IA do Home Assistant ou o Claude e o Gemini pelo CorrerIA.» Os passos para ligar uma IA no Home Assistant e o da busca na internet, mais curtos.
- **Novidades**, **Apps do celular**, **Apps do computador**, **Buscar recursos** e **Avaliar consumíveis**: frases mais curtas embaixo das chaves e dos botões.
- **Sobre**: o CorrerIA diz «Pergunte e peça a qualquer app, na Conversa ou no WhatsApp.»
- O **InventarIA** no rodapé do Mais com o «IA» na cor do app, como no alto.
- Textos iguais aos dos outros apps: as notas do **Uso da IA** («Gemini: veja o consumo e o limite…»), «Nenhum pedido.», a frase de **Criar sensores**, os passos de **Como configurar** da IA, e as listas vazias de **Ver backups** e **Versões anteriores**.

## 1.185.1

- A **Memória da IA** não perde frase quando vários apps gravam ao mesmo tempo no Windows. A vez de gravar que outro app acabava de soltar dava «Acesso negado», e o app gravava sem esperar a vez; agora ele espera (até 30 segundos, com vários apps na fila) e, se outro app está lendo o arquivo naquele instante, tenta de novo.
- As imagens do README mostram as telas de agora (o Agora com o Resumo, a sala com o Agrupar por e o Catalogar itens com IA com o Adicionar e abrir outro).

## 1.185.0

- Novo gráfico **Valiosos sem foto ou nota** (Mais › Gráficos, no Relatório e no PDF): os itens da casa de R$ 1 mil ou mais que ainda estão sem foto ou sem a nota fiscal anexada, o mais caro primeiro, com o que falta em cada um. Tocar na linha abre o item. Sem os **Anexos**, ele vira **Valiosos sem foto**.
- A planilha do **Exportar** (CSV) ganhou as colunas **Marca** e **Modelo**, logo depois do **Item**.
- A imagem dos gráficos no README mostra a tela de agora, com uma casa de exemplo.

## 1.184.0

- **Claude e Gemini pelo CorrerIA** nas escolhas da IA: com **Usar com o CorrerIA** ligado aqui e as chaves no CorrerIA, as caixas **Para conversar** e **Para ler fotos e PDFs** (Mais › Configurações › Integrações › IA) mostram **Claude pelo CorrerIA** e **Gemini pelo CorrerIA**, ao lado das IAs do Home Assistant. As chaves ficam só no CorrerIA; o InventarIA nunca recebe nenhuma.
- A caixa **Para pesquisar na internet** não mostra os dois: pelo CorrerIA, a IA não busca na web. Com a de conversar pelo CorrerIA e a de pesquisar em **Igual à de conversar**, a busca diz para escolher uma IA de pesquisar.
- Se a escolhida sair do CorrerIA (ou a opção for desligada), ela continua na caixa, só com o nome, e o alto do cartão diz por quê. O app nunca troca por outra IA sozinho.
- **Uso da IA**: as chamadas pelo CorrerIA aparecem como **Claude pelo CorrerIA** ou **Gemini pelo CorrerIA**, com os tokens de verdade e o custo estimado, e o rodapé diz que o consumo e o limite ficam no CorrerIA.

## 1.183.1

- Em Mais › Configurações › Integrações, o cartão **Busca com fonte (Gemini)** fica depois do **Uso da IA**, e os cartões da IA (IA, Memória da IA, Falar, Uso da IA) voltam a ficar juntos.

## 1.183.0

- **Manual e recall** na ficha de um item da casa ou de um bem com marca e modelo (o campo novo **Marca e modelo** do Editar): o Gemini, com a busca do Google, acha o manual oficial e os recalls desse modelo no Brasil e mostra uma resposta curta, com as fontes. **Guardar o link do manual** grava o link na ficha, só com o seu toque.
- Em Mais › Configurações › Integrações, o cartão **Busca com fonte (Gemini)**: **Pelo CorrerIA** (a chave do Gemini fica nele), **Chave própria** (com os passos para criar a chave; aqui aparece só o fim dela) ou **Desligado**.
- Só a marca, o modelo e a categoria saem do app: nunca o número de série, o IMEI, o telefone, o cômodo, o valor ou quem cadastrou. A marca e o modelo não aceitam número de série nem IMEI.
- A resposta de cada marca e modelo fica guardada 30 dias, e cada busca conta no **Uso da IA**.
- **Conferir recalls todo mês** (desligado de início): o app confere os itens com marca e modelo, até o limite do mês que você escolher, e o CorrerIA fica sabendo quantos itens têm recall aberto.

## 1.182.0

- **Gráficos** mostra primeiro o que pede uma ação (o que acaba, as garantias, os amados × odiados e a depreciação) e, depois do patrimônio mês a mês, um bloco **Onde está o valor**, fechado de início, com os cômodos, as categorias, os itens mais valiosos e os bens. Toque no título para abrir; o aparelho lembra.
- Saiu o gráfico **Faixas de valor**, que só contava.
- O **Relatório** e o PDF seguem a mesma ordem, com o **Onde está o valor** aberto.
- O CorrerIA recebe mais números do InventarIA: as garantias que acabam nos próximos 30 dias e quantos consumíveis foram comprados este mês, contra a média dos meses de antes. O mês a mês agora vem das datas dos itens (o fim da garantia, a data da compra), com os últimos 12 meses desde o primeiro dia; o registro de cada mês fica só para o que não tem data.

## 1.181.0

- **Gráficos** começa pelo que pede uma ação, e cada gráfico diz numa frase se a notícia é boa (em verde) ou ruim (em vermelho):
  - **O que acaba e quando**: os consumíveis que já acabaram, os que acabam esta semana, na semana que vem, este mês e depois.
  - **Garantias vencendo**: as que acabam nos próximos 90 dias, com o **Baixar** da nota fiscal ou do certificado, quando o item tem anexo.
  - **Amados × odiados**: por categoria, o que vocês amam e o que odeiam, também o que foi marcado no EconomIA; avisa quando um odiado ainda está em uso.
  - **Depreciação dos bens** (com o **Valor de hoje**): quanto os bens valiam, valem e vão valer daqui a um ano.
- Saiu o **Categorias dos consumíveis**, que só contava.
- O **Relatório** e o PDF mostram os mesmos gráficos, com as mesmas frases.
- O CorrerIA pode perguntar ao InventarIA os números que importam (o que acaba, as garantias, os odiados em uso, os bens) para os gráficos da casa e as análises da Conversa; o app guarda esses números mês a mês.

## 1.180.0

- **Anexos** (ligue em Mais › Configurações › Opções › **Anexos**): a ficha de um item da casa ou de um bem guarda a nota fiscal, o certificado de garantia, o manual, a escritura, o IPVA ou o seguro, em PDF ou foto (até 6 por item, de até 15 MB cada). No celular, o **Tirar foto** fotografa o documento.
- Cada anexo tem **Baixar**, **Apagar** e, com a IA ligada, **Ler com a IA**: a IA sugere a data da compra, o valor, a loja e o fim da garantia, e você escolhe o que usar. Ela nunca lê nem guarda o número de série.
- Com o CorrerIA conectado ao Gemini Notebook, **Mandar ao Gemini Notebook** leva o arquivo para o seu notebook.
- Em **Vendas**, cada vendido guarda o recibo da venda.
- Os anexos entram no backup e no ZIP do Exportar; apagar um item guarda os anexos dele por 30 dias, para o Desfazer.
- O cartão **MemorIA** das Integrações diz por quê quando o MemorIA não compartilha, em vez de sumir.

## 1.179.5

- O que depende de outro app diz por quê quando ele não compartilha, em vez de sumir: o cartão **GerencIA** das Integrações mostra «O GerencIA não está compartilhando: ligue em GerencIA › Integrações com outros apps.» no lugar da chave do **Valor de hoje**; a janela do **Vendido** diz o mesmo no lugar da pergunta do recebimento; e a ficha de um consumível mostra, em **Compras no EconomIA**, «O EconomIA não está compartilhando: ligue em EconomIA › Opções › Reposição › Consumíveis do InventarIA.»
- O CorrerIA só vê as ferramentas do que está ligado aqui: sem os consumíveis, nada de consumíveis; sem a IA, nada de ler foto, recursos e pareceres; sem as Novidades, nada delas; sem os bens, nada da Tabela FIPE; sem os itens da casa, nada de cômodos; sem as zonas ou a garantia, os campos delas somem. E ele fica sabendo o que está ligado (os consumíveis, os bens, os itens da casa, as novidades, o Valor de hoje, as Compras no EconomIA, a IA, as zonas e a garantia).
- Com **Usar bens** desligado, o app não consulta mais a Tabela FIPE.

## 1.179.4

- Em **Opções › Seus apps**, o **Ver novidades** de cada app tem agora o mesmo tamanho do **Novo app** de baixo, nas mesmas bordas; o **Renomear** e o **Apagar** dividem a outra metade.
- Na janela das **Novidades** de um app do computador, o **Buscar de novo**, sozinho no pé, ocupa a largura toda.

## 1.179.3

- O **Escolher a marca** do EconomIA (1.110.0 ou mais novo) marca ali mesmo o que vocês amam e o que odeiam, e grava aqui: um consumível com o mesmo nome ganha o **Amei** ou o **Odiei** dele; os outros produtos e marcas entram em **Mais › Amados e odiados**, nas **Marcas e produtos** dos **Amados** (novo) ou dos **Odiados**, com «pelo EconomIA». A lixeira tira, com o **Desfazer**. Só vão o nome e a marcação.

## 1.179.2

- A foto de cada consumível também aparece na **Reposição** do EconomIA (a partir do EconomIA 1.109.0).

## 1.179.1

- O **App do computador** saiu do **Adicionar** do CorrerIA (pela conversa com a IA, os apps do computador continuam).
- O **Adicionar e abrir outro** também na **Nova tarefa** do ResolvIA (a da ficha do item) e no **Catalogar** e no **Falar**: adiciona os marcados e volta para a foto (ou para o microfone), no mesmo cômodo. O **Outra foto** e o **Falar de novo** ficam só com o ícone.

## 1.179.0

- O **Adicionar e abrir outro** também no **Novo cômodo**, na **Nova categoria**, no **Odiar uma marca ou produto**, no **Novo app** e na janela que o CorrerIA abre: cada um adicionado avisa o CorrerIA, e a janela fica aberta, limpa, para o próximo.
- Com o **Agrupar por Nenhum** (no Buscar, no cômodo, nos Bens e nas Vendas), a lista fica num cartão só, que fecha, com o **Abrir tudo** e o **Fechar tudo**.
- Os botões não perdem mais o ícone no celular estreito: o nome quebra a linha antes. Numa fileira em que um botão quebra a linha, os outros não perdem mais o ícone e a palavra à toa.
- Em **Amados e odiados**, o **Amados** e o **Odiados** são abas, iguais às das Configurações.

## 1.178.0

- Nos **Consumíveis**, o **Amei** e o **Odiei**: o coração na linha marca o que vocês amam; na ficha, **Vocês gostaram?** tem o **Amei** e o **Odiei** e pergunta o porquê. Outro toque tira, com o **Desfazer**. O filtro ganhou **Amados** e **Odiados**.
- **Mais › Amados e odiados**: os consumíveis amados e os odiados por categoria, também os arquivados, cada um com o porquê. Nos **Odiados**, também as **marcas e os produtos** que vocês odeiam e não estão no inventário: o EconomIA nunca sugere uma oferta com eles, e a IA também não.
- No **Substituir**, o porquê do amado ou do odiado aparece antes da troca, e os arquivados amados têm o coração.
- Pelo CorrerIA: marcar um consumível como amado ou odiado, odiar uma marca ou um produto e ver os amados e os odiados.

## 1.177.0

- No **Novo item** (e no novo bem e consumível), o **Adicionar e abrir outro**, com contorno, ao lado do **Adicionar**: adiciona e deixa a janela aberta, limpa, para o próximo, no mesmo cômodo, na mesma zona e na mesma categoria.

## 1.176.3

- No computador, com os cartões das **Configurações** fechados, as linhas ficam juntas: antes sobrava um vão grande entre elas.

## 1.176.2

- No aviso das novidades, saiu o «Escolha quem recebe» embaixo das pessoas: os botões já dizem.

## 1.176.1

- Nos **Consumíveis**, a data da linha («até 20/12») tem uma linha embaixo: um toque nela abre a duração.

## 1.176.0

- **Apps do computador** nas Novidades: em Mais › Pesquisas da IA › Novidades, o cartão **Apps do computador**, ao lado dos Apps do celular. Adicione com **Novo app** (escreva o nome) ou **Encontrar com IA** (prints da tela ou nomes colados). **Conferir todos** confere todos; **Escolher quais**, só os marcados.
- Liga em Mais › Configurações › Opções › Novidades › **Usar os apps do computador** (desligado de início). Embaixo da chave, **Seus apps**, com Ver novidades, Renomear e Apagar de cada um.
- **Todas as novidades** e **Só apps** valem para os apps do celular e do computador.
- No CorrerIA, o **Adicionar** tem **App do computador**, e a IA lista, adiciona, renomeia, apaga e confere esses apps.

## 1.175.1

- O **Ir para o começo** fica bem no fim da tela, ou logo acima da barra de baixo do app. Antes ficava mais alto, com um vão embaixo.

## 1.175.0

- **Configurações em duas colunas** no computador: os cartões de cada aba ficam lado a lado, em linhas de dois. Os dois de cada linha têm a altura do maior e terminam juntos. Procurando, um cartão sozinho usa a largura toda. No celular, nada muda.
- **Relatório em PDF** com os ícones da tela: cada número tem o ícone num quadrado na cor do app, e cada gráfico começa com o ícone dele, como no Relatório do app.

## 1.174.3

- O **Abrir tudo** e o **Fechar tudo** aparecem sempre que a tela ou a janela tem algo que fecha, também com um cartão, grupo ou campo só. Antes, com um só, o botão ficava escondido.

## 1.174.2

- **Consumíveis**: a data («acabou em…», «até…») fica na linha do nome, à direita, e o quanto dura logo abaixo, na linha do código. Os botões ficam embaixo dos dois, no celular e nas duas colunas do computador.
- **Substituir**: o nome do consumível fica no título da janela, como na janela da duração.

## 1.174.1

- **Janelas**: o **Abrir tudo** e o **Fechar tudo** ficam no cabeçalho, ao lado do X, e saiu a linha fina que vinha logo embaixo dele (eram duas linhas seguidas no alto). No celular, só o ícone.

## 1.174.0

- **Tarefas no ResolvIA** (ficha de um item): uma manutenção ou rotina que vem da **CronologIA** abre o **Editar** da própria CronologIA, numa janela por cima (CronologIA 1.183.0 ou mais nova). Salvar ali atualiza a ficha; sem a CronologIA, abre o Editar do ResolvIA como antes.
- **Vendas › Selecionar**: o **Tirar da venda** tira vários itens da venda de uma vez, com o **Desfazer**.
- **Consumíveis › Selecionar**: o **Arquivar** arquiva vários consumíveis de uma vez, com o **Desfazer**.
- **Categoria** (a janela de uma categoria): as cores ocupam a largura da janela, com 4, 6 ou 12 por linha conforme o espaço, sem o vazio no fim.

## 1.173.0

- **Escolhas das janelas no computador**: o Cômodo, a Categoria, os Cômodos onde é usado, a Duração estimada e as escolhas do Alterar ficam com quantos botões couberem em cada linha, do mesmo tamanho, como nos outros apps. No celular, as duas colunas de sempre.
- **Substituir**: o **Outra** da Duração estimada fica na mesma linha, ao lado do **1 ano**.
- **Consumíveis**: a data fica **vermelha** quando acabou, **amarela** quando acaba esta semana e **azul** quando acaba este mês, na linha e na ficha. Na linha em duas partes, a data e os botões (−, +, Substituir, lista de compras, Editar) ficam à direita, a data em cima dos botões.
- **Bens**: a ficha mostra também as **Anotações no MemorIA**, como a dos itens da casa.
- **Nova tarefa** e **Nova folha** (as janelas do ResolvIA e do MemorIA): no computador, com a largura das outras janelas de adicionar; e a janela fica com a altura do que tem dentro, sem o espaço vazio embaixo.
- **Digitalizar com IA** em http: saiu a frase embaixo dos botões; o próprio botão já diz **Precisa de https**.

## 1.172.1

- Na ficha de um item, o **Apagar** saiu do pé: ele fica no **Editar**.
- No computador, o Tab para uma vez só em cada campo de escolhas, também nas cores e na **Duração estimada**, e vai para o que vem depois; as setas andam entre as opções.
- O Tab não para mais no ‹ Voltar de uma janela, no **Ver mais**, nos links das fontes de uma pesquisa nem nos rótulos da ficha (Cômodo, Categoria).
- No celular estreito, a linha de um consumível com o carrinho do EconomIA não passa mais da largura da tela: ali o lápis sai (o **Editar** fica na ficha).

## 1.172.0

- **Consumíveis**: na linha, o **−** fica ao lado do **+**, e a data e o tempo ficam à esquerda do **−**.
- No computador largo (1200 px ou mais), as listas ficam em **duas colunas**, com a linha fina entre elas: Itens, Buscar (também agrupado por cômodo), Bens, Consumíveis, Vendas e os itens de cada cômodo. Numa coluna estreita, os botões da venda vão para o **⋯** e o consumível usa duas linhas, como no celular.
- No fim de cada linha, o **lápis** abre o **Editar** do item, sem passar pela ficha. No celular estreito, ele fica só nos consumíveis; nos outros, a ficha tem o Editar.
- **Relatório** e **Gráficos**: os números do alto ficam em cartões separados, cada um com o seu ícone, como nos outros apps. Nos Gráficos, o **Com foto** mostra num anel quantos itens têm foto («12/20»), como os **Remédios de hoje** da CronologIA.
- No computador, as janelas de adicionar e de editar (o item, o cômodo, a categoria, o Alterar) ficam bem mais largas, até 1280 px, com mais espaço para os campos e os botões.
- No computador, os botões de uma escolha ficam numa linha só quando cabem, todos do mesmo tamanho.

## 1.171.1

- **Relatório**: as chaves e o **Baixar PDF** ficam num cartão e ocupam a largura toda, como no CorrerIA.
- Com o **Mostrar itens** desligado, o **Mostrar fotos** fica à vista, só de leitura, em vez de sumir.

## 1.171.0

- **Novidades** (dos equipamentos e dos apps): buscar de novo não marca mais como **Nova** o que você já tinha lido. A IA escreve o título de outro jeito a cada busca ou cita outra página do mesmo site, e a mesma novidade voltava como nova. Agora o app reconhece a mesma novidade e lembra até onde você já leu: a que é de antes da mais recente que você já viu não vem como Nova. A que você ainda não abriu continua Nova até abrir.
- No computador, os **Gráficos** ficam na barra lateral, logo acima do **Relatório** (e saem do Mais, como o Relatório).

## 1.170.0

- Na tela **Itens**, cada item tem o **Pôr à venda** na linha, como nos Bens e nos cômodos. Um item à venda mostra o **Vendido**, o **Alterar venda** e o **Tirar da venda** (no celular, no ⋯), e o Tirar da venda tem o **Desfazer**.

## 1.169.0

- **Mais › Categorias**: a **Nova categoria** saiu do fim das listas (aparece só numa lista vazia). O **+** da barra de baixo, a **Nova categoria** do alto no computador e o **F2** criam; com as categorias de itens e as dos consumíveis, a janela pergunta o **Tipo**: **Itens** ou **Consumíveis**.
- **Consumíveis**: o carrinho da linha também tira da lista de compras. Na lista, ele fica marcado e diz **Tirar da lista de compras**; o toque tira, com o **Desfazer**.
- Na janela da duração de um consumível, a **Duração estimada** fica dentro do **Como ajustar** e fecha com ele. Fechado, ele diz o modo e até quando.
- Na ficha, os rótulos (Cômodo, Categoria, Origem; Lista de compras, Última compra, Reposição) ficam sem a linha entre eles. A linha fica só entre um assunto e outro.
- Na ficha, **Anotações no MemorIA** ganhou a **Nova folha**: abre a folha nova do próprio MemorIA (1.98.0 ou mais novo), já no bloco do item. Sem bloco, o MemorIA cria um com o nome do item antes.
- **Apps detectados**: o texto, o **Encontrar apps com IA**, o **Procurar** e a lista ficam à mesma distância.
- No computador: o **F1** põe o cursor no **Procurar**, o **F3** abre a Conversa, o **Ctrl+>** abre tudo, o **Ctrl+<** fecha tudo e o **F6** faz o que o botão diz. O clique numa aba já põe o cursor no **Procurar** dela.

## 1.168.17

- No Agora do celular, o Resumo e os Cômodos ficam à mesma distância dos outros cartões.
- Na barra lateral, passar o mouse num cômodo só muda o fundo.
- O **Agrupar por** e o **‹** do alto têm a altura dos outros botões.
- Os botões verdes (como o **Criar backup**) e os laranja (como o **Adicionar**) ficaram um pouco mais escuros: o texto branco lê melhor.
- O contorno que mostra onde está o teclado (Tab) aparece bem em qualquer fundo, e os textos pequenos em cinza e a versão no pé das Configurações ficaram mais escuros.
- No computador, o título de cada tela ficou menor.
- Integrações: o Google AI Studio avisa que o site é em inglês.

## 1.168.16

- **Versões anteriores**: ficam as 3 automáticas e as 3 de antes (de importar, restaurar ou começar do zero) mais recentes. Antes, meia hora de uso tirava a cópia de antes de importar.

## 1.168.15

- O tema e a cor do app ficam depois de recarregar a página. Antes, ao voltar ao app, a tela podia abrir no tema claro e na cor de início.

## 1.168.14

- O número de um item não volta mais depois do **Começar do zero**, de apagar um cômodo ou de restaurar uma versão. Antes, um item novo podia ganhar o número de um antigo e herdar as tarefas do ResolvIA e as novidades dele.
- **Lançar no GerencIA**: dois toques juntos lançam a receita uma vez só. Se o GerencIA não responde depois de receber, o app avisa para conferir lá antes de lançar de novo.
- Importar ou restaurar um arquivo com algo estranho (a ordem dos cômodos, as fotos, dois itens com o mesmo número) não dá mais erro: o arquivo é conferido antes. Se a gravação falha, fica o inventário de antes.
- No **Alterar** de vários, levar um item para os consumíveis tira a garantia e a FIPE, e trocar um veículo de tipo tira a FIPE.
- Dois toques juntos em **Avaliar vários**, **Os que faltam** ou **Conferir** começam uma busca só.
- Com dois aparelhos abertos, uma mudança feita no outro no mesmo instante aparece aqui também.
- A cópia «antes de apagar tudo» das **Versões anteriores** é sempre feita.
- A Memória da IA não grava por cima de um arquivo que não abriu: avisa, e as frases dele ficam.
- Um erro inesperado mostra «Erro interno. Tente de novo.», sem os detalhes técnicos.

## 1.168.13

- O botão de voltar ao começo agora se chama **Ir para o começo**. Ficou um pouco maior e sem transparência, como a barra fina do alto. Ele some com uma janela, a Conversa ou uma confirmação aberta. O toque leva ao começo e põe o foco no título da tela.
- Os cartões não entram mais esmaecidos ao rolar. Um campo errado volta a ficar vermelho só depois do **Salvar**.
- O termo procurado fica marcado só nos resultados, sem pegar a barra lateral nem o alto da tela.
- Com leitor de tela, o aviso de um campo errado é lido junto com o campo, uma vez só.
- Por dentro: o servidor ficou mais protegido, a gravação dos dados ficou mais segura se faltar luz e saiu o código que nenhuma tela usava.

## 1.168.12

- Por dentro: o servidor aguenta melhor conexões ruins e pedidos com defeito.

## 1.168.11

- O botão **Voltar ao topo** fica atrás das janelas abertas.
- Tocar fora de uma janela com mudanças não salvas sempre pergunta se você quer salvar, também nos navegadores mais antigos.

## 1.168.10

- Depois de rolar, aparece embaixo, à direita, o botão redondo **Voltar ao topo**, com a seta para cima. No alto, uma barra fina mostra quanto a tela já rolou.

## 1.168.9

- No celular, o arrastar dos consumíveis saiu.

## 1.168.8

- As fotos pequenas só carregam quando aparecem na tela, e a foto em destaque vem primeiro.
- No celular, o arrastar dos consumíveis ficou alinhado.

## 1.168.7

- No celular, arrastar um consumível para o lado mostra o **Substituir** e o botão da lista de compras.
- O termo procurado fica marcado na tela, e os cartões entram com um leve esmaecido ao rolar.
- Com leitor de tela, o aviso de um campo errado é lido em voz alta.

## 1.168.6

- Nada muda na tela. Por dentro: o app pede ao navegador para seguir o tamanho de letra do celular, onde ele já sabe fazer isso.

## 1.168.5

- Enquanto as **Pesquisas da IA** carregam, barras cinzas ocupam o lugar. Os títulos quebram a linha de um jeito mais equilibrado.

## 1.168.4

- O PDF do **Relatório** com consumíveis dava erro e agora sai. No celular bem estreito, a barra do **Relatório** e os botões dos consumíveis cabem na tela.
- No **Relatório**, a tabela de consumíveis começa escondida: a chave **Mostrar consumíveis** mostra.
- As fotos chegam com o espaço certo, e a tela não pula enquanto carregam. Um campo preenchido errado fica com a borda vermelha quando você sai dele.
- Por dentro: o servidor manda menos dados e ganhou mais proteção.

## 1.168.3

- Listas longas de itens e consumíveis mais leves ao rolar, fotos priorizadas no detalhe e janelas com fechamento suave sem rolar o fundo.
- Campos de busca e caixas de seleção mais seguros no teclado do celular.

## 1.168.2

- **Janelas de Duração e Substituir padronizadas**: a janela de duração do consumível agora segue o mesmo formulário padrão das outras janelas (`.form` com seções dobráveis e **Abrir/Fechar tudo**, ícones nos títulos, chips de 50 px no ajuste rápido, campos **Quanto / Unidade** no padrão do editor, seletor **Total / Ainda dura / Data final** com ícones e botão **Salvar** com ícone); no **Substituir**, o bloco **Outra** duração também recebe ícones e espaçamento padrão.

## 1.168.1

- **Consumíveis no celular**: em telas pequenas (até 680 px), a linha do consumível fica em duas linhas — em cima a foto, o nome inteiro e a etiqueta; embaixo os botões (**−**, data/duração, **+**, **Substituir** e **lista de compras**), sem cortar nem sobrepor o texto.

## 1.168.0

- **Consumíveis**: invertida a ordem visual da duração — a data (**até DD/MM** ou **acabou em DD/MM**) aparece em destaque em negrito e o tempo estimado (*2 semanas*, *20 dias*, etc.) abaixo.
- **Substituir consumível**: adicionada a opção **Outra** para informar uma duração customizada (número + dias/semanas/meses/anos), também preenchida automaticamente quando a IA sugerir um prazo fora dos atalhos.
- **Janelas**: restaurada a linha fina à esquerda do **Abrir tudo / Fechar tudo** no topo das janelas, conforme o padrão.

## 1.167.0

- **Consumíveis**: botão **Substituir** na linha agora mostra apenas o ícone (sem texto) e, ao lado dele (com o EconomIA ligado), novo botão de carrinho para pôr o consumível direto na lista de compras (com **Desfazer** e escolha da lista quando houver mais de uma).
- **Ficha do item**: linha fina separadora entre cada seção de tema (*Venda*, *Tarefas no ResolvIA*, *Anotações no MemorIA*, *Compras no EconomIA*, *Parecer da IA*, *Preço de mercado*, *Recursos* e *Novidades*).

## 1.166.0

- **Identificar com IA na ficha do item**: com a IA ligada e o item tendo foto, o botão **Identificar com IA** analisa a(s) imagem(ns) do item para reconhecer o produto/modelo (ou padrão OEM no Brasil), explicar suas características e dica de uso, e sugerir **Nome**, **Detalhes**, **Categoria** e **Valor/Duração** atualizados para conferir, editar e aplicar (com **Desfazer**). Também permite refinar com uma pergunta ou dica.
- **Escolher quais (Pesquisas da IA)**: adicionado o campo **Procurar** nas janelas de escolha (*Escolher itens*, *Escolher eletrônicos* e *Escolher consumíveis*).
- **Relatório**: o resumo e o gráfico de **Consumíveis** ficam sempre visíveis quando há consumíveis; a chave **Mostrar consumíveis** controla apenas a tabela de consumíveis no final (igual a **Mostrar itens**).
- **Duração do consumível**: removido o botão **Substituir** de dentro da janela de duração; adicionados os modos **Ainda dura…** (*"Ainda dura quanto tempo?"*, que soma o tempo já decorrido) e **Acaba em…** (calendário no padrão do app, calculando a duração exata pela data final); botões de duração alinhados em grade na largura toda (também no **Substituir**) e salvamento apenas ao tocar em **Salvar** no rodapé.
- **Cadastro/edição de item**: removido o quadro de dica *"Com uma foto, a IA preenche os campos."* da área de fotos.

## 1.165.0

- **Preço de mercado (usados no Brasil)**: com a IA ligada, a ficha de cada item da casa e bem ganha a seção **Preço de mercado** para pesquisar na internet o preço médio de venda de usados no Brasil, com faixa de valores, resumo, fontes e o botão **Usar este valor** (com Desfazer, como na Tabela FIPE).
- **Pesquisas da IA › Preços de mercado**: nova aba para pesquisar o preço médio de mercado de todos os itens das categorias fixas (**Eletrônicos**, **Utilidades** e **Veículos**), pesquisar os que faltam ou escolher quais, ver o resultado e limpar.
- **Catalogar itens com IA dentro do Adicionar item**: o botão **Adicionar item** do alto abre o menu **Adicionar** (que já traz **Adicionar item**, **Catalogar itens com IA** e **Falar os itens**), liberando espaço no cabeçalho.
- **Agora**: a etiqueta principal expande para preencher toda a coluna da tela no computador.
- **Relatório**: chaves de ligar/desligar no padrão das Configurações (**Mostrar itens**, **Mostrar consumíveis** e **Mostrar fotos**), com inclusão de **Consumíveis** no resumo, no gráfico por categoria, na tabela e no PDF.
- **Consumíveis**: botão **Substituir** direto na linha; tocar no período abre o editor flexível de duração (saltos de ±7 e ±30 dias, durações prontas e campo livre de número + unidade); na seção **Compras no EconomIA**, botões **Tirar da lista** e **Tirar reposição**; no **Substituir**, o bloco **Trazer de mensagem ou foto** retrai pelo título (habilitando **Fechar tudo / Abrir tudo**).
- **Janelas**: linha fina divisora separando os campos fixos (como **Nome**) dos campos dobráveis, seguindo o padrão do GerencIA.

## 1.164.0

- **O texto dos botões nunca é cortado**: com a letra do celular maior ou a tela estreita, os botões da fileira perdem o ícone; se o nome ainda não cabe, ele vai para a linha de baixo e, se preciso, a letra diminui um pouco.
- **Temas «de vidro»**: com um tema do Home Assistant em que o cartão é meio transparente, as janelas ficam sólidas e não deixam mais ver a tela de trás.
- Nas janelas, a linha do **Abrir tudo** logo embaixo do título não fica mais dobrada com a linha do título.

## 1.163.0

- **Conversa**: o **Ctrl+V** com uma foto ou um PDF copiado anexa como o clipe, até 6 por mensagem. O texto colado continua indo para a caixa.

## 1.162.0

Nas caixas de seleção com 8 opções ou mais, a janela tem o **Procurar** no alto. Ele filtra enquanto você escreve, sem acento nem maiúscula, e diz quando nada casa; o X limpa e a lista volta inteira. A janela não muda de altura. No celular, o teclado só abre quando você toca no campo. No computador, é só começar a escrever com a janela aberta, e o Enter escolhe a primeira opção que sobrou.

## 1.161.0

- No **Substituir** de um consumível, com a IA ligada, o **Trazer de mensagem ou foto**: cole a mensagem (do WhatsApp, por exemplo), escolha fotos ou um PDF, ou digitalize com a câmera. A IA preenche o nome do novo, a duração, a categoria e o que ele é; você confere e toca em Substituir.
- As fotos escolhidas viram as fotos do novo consumível. O X tira uma delas.

## 1.160.1

- Substituir um consumível pela foto, pelo CorrerIA, guarda todas as fotos que você mandou, não só uma.

## 1.160.0

- Pelo CorrerIA, várias fotos de coisas diferentes viram itens diferentes, cada um com a sua foto e o seu valor. Antes, as fotos iam todas para o primeiro item.
- A mesma coisa em várias fotos (outros ângulos) continua num item só, com todas as fotos.
- O Ler a foto do CorrerIA diz o que há em cada foto.

## 1.159.0

- **Conversa: várias de uma vez**: escolha várias fotos e vários arquivos de uma vez, até 6, fotos e PDFs juntos. A câmera fica aberta para tirar outra; **Pronto** fecha. **Adicionar mais**, embaixo dos arquivos, abre o mesmo de novo.
- **Falar junto com a foto**: com um arquivo e a caixa vazia, o **Falar** fica ao lado do **Enviar**, e o que você fala vai junto com os arquivos.
- No app do Home Assistant no Android, a galeria entrega um arquivo por vez: escolha um e toque em **Adicionar mais**.

## 1.158.0

- **Várias fotos pelo CorrerIA**: «põe a foto no item» e «cadastra pela foto» guardam todas as fotos que você mandou de uma vez, não só a última (até 12 por item). Se não couberem todas, o app diz quantas ficaram de fora.

## 1.157.2

- No celular, os quadros do Resumo do Agora (Itens da casa, Bens, Consumíveis) não cortam mais o nome: quando não cabe, ele vai a duas linhas.
- O Relatório tem um título principal só, para quem usa leitor de tela.

## 1.157.1

- O botão verde das janelas que criam diz **Adicionar**: o item, o bem e o consumível novos (também o duplicado), a **Nova categoria**, o **Novo cômodo** e a **Nova tarefa** no ResolvIA. Numa coisa que já existe, **Salvar** (antes, «Salvar alterações»).

## 1.157.0

- **Substituir um consumível**: na ficha, o **Substituir** troca o consumível por outro (comprou outra marca, outro produto). Escreva o nome do novo ou escolha um dos arquivados, e a duração (ou a mesma). O antigo vai para os **arquivados** e o novo entra no lugar, com o Dura até contando de hoje. Dá para ir e voltar entre os produtos quantas vezes quiser.
- **Arquivar**: o consumível que você deixou de usar sai da lista, do Agora e dos outros apps, sem ser apagado. Os arquivados ficam no fim dos Consumíveis, em **Arquivados (N)**, e no Buscar, no tipo **Consumíveis arquivados**. Na ficha de um arquivado, o **Voltar a usar**.
- O parecer da IA de um arquivado fica guardado: nas Pesquisas da IA › Pareceres, ele aparece em **Arquivados (N)**, no fim. A avaliação dos que faltam não pega os arquivados.
- Pelo CorrerIA: mande a foto e diga «substitui o sabonete por este aqui, 60 dias». A foto fica no novo. Também dá para arquivar, voltar a usar e buscar os arquivados.
- **Anotações do MemorIA com o papel do bloco**: a folha na ficha do item segue o que o bloco tem no MemorIA: pautado, quadriculado, pontilhado ou liso, e a letra à mão ou normal (com o MemorIA 1.89.0 ou mais novo).

## 1.156.0

- **Tarefas no ResolvIA**, na ficha do item: o ✓ ao lado de cada tarefa conclui a tarefa ali mesmo. Tocar no nome abre a janela da tarefa no próprio ResolvIA (2.140.0 ou mais novo), para mudar o que quiser.
- **Anotações no MemorIA**: a última folha de cada bloco aparece inteira, como uma folha de caderno, com as pautas e a margem na cor do bloco. Uma folha longa mostra o começo e o **Ler tudo** abre o resto (MemorIA 1.88.0 ou mais novo).
- **Gráficos**: os números do alto ficam no cartão **Resumo**, que fecha como os outros. O **Fechar tudo** fica logo abaixo do título.
- Pelo CorrerIA: concluir uma tarefa de um item.

## 1.155.0

- Aba nova **Itens**: a busca só com os itens da casa, com os filtros de cômodo e categoria, sem o filtro do tipo. Ela fica no lugar de **Cômodos**, que vai para o **Mais**. No computador, a barra lateral tem Itens, Bens e Consumíveis.
- **Consumíveis**: o cartão do alto ganhou **Filtros**: **Vence esta semana**, **Vence este mês** e **Vence mês que vem**. A lista, a contagem e o Selecionar seguem o filtro, e o aparelho lembra.
- O **Relatório do inventário** mostra o título no alto, com o ícone, como as outras telas.
- No computador, Itens, Bens, Consumíveis e o Relatório, abertos pela barra lateral, não mostram mais o **‹ Mais**.

## 1.154.0

- **Mais › Pesquisas da IA**: o **Procurar** do alto procura nas listas de todas as abas, não só na aberta, e mostra só o que casa (o equipamento, o eletrônico, o consumível ou o app), não o cartão inteiro. As buscas de dentro de cada lista saíram.

## 1.153.0

- **Anotações no MemorIA**: com o MemorIA 1.86.0 e **Usar equipamentos** ligado lá, ligue aqui **Mais › Configurações › Integrações › MemorIA › Anotações na ficha**. A ficha de cada item da casa mostra os blocos do MemorIA ligados a ele, com o título e o começo da última folha; um toque abre o bloco no MemorIA.

## 1.152.0

- Na ficha de um item, **Nova tarefa** (Tarefas no ResolvIA) abre a própria janela **Novo item** do ResolvIA, já com o item escolhido: a lista, o prazo, o Repetir, Quem faz e os pontos de lá. O X, o toque fora e o Voltar do celular fecham. Precisa do ResolvIA 2.139.0, aberto uma vez depois de atualizar; antes disso, abre a janela daqui, como sempre.

## 1.151.2

- Na janela **Vendido** (e nas outras com um texto no alto), o texto fica com o mesmo vão dos campos.
- Nas escolhas com ícone (Hoje, Ontem, Lançar, a Garantia até), o ícone não fica mais colado no nome.

## 1.151.1

- A ficha do item não mostra mais o **Cadastrado** e o **Alterado**.

## 1.151.0

- **Bens** ganhou o **Agrupar por**: Tipo (Imóveis, Veículos, Outros), Garantia (acabou, acaba em breve, na garantia, sem garantia) e Nenhum.
- Na janela do item, o quadro da IA ficou com o mesmo vão das fotos acima dele.

## 1.150.6

- Na janela do item, o vão depois de **Valores** ficou igual ao dos outros campos (sobrava uma linha vazia embaixo do Valor total).

## 1.150.5

- As janelas não têm mais o **Cancelar** no pé: o X, o toque fora da janela e o Voltar do celular já fecham. O botão que grava (Salvar, Pôr à venda, Aplicar, Mover…) fica na largura da janela.

## 1.150.4

- Em **Vendas**, o resumo diz a soma com os centavos («1 item à venda · R$ 19,74»), sem o «pedidos».
- O preço que você pede por um item se chama **Preço de venda** (era «preço pedido»): na linha, na janela Pôr à venda e no Alterar.

## 1.150.3

- Nas janelas da categoria, do item e do cômodo, o **Apagar** é só a lixeira, à esquerda, e o **Salvar** ocupa o resto da largura, como nos outros apps.
- Na janela da categoria, a **Cor** fecha pelo título (fechada, diz a cor escolhida) e há o **Abrir tudo**.
- **Mais › Pesquisas da IA** tem o **Procurar** no alto, com o **Abrir tudo** ao lado; procurando, aparecem os cartões das três abas.

## 1.150.2

- Os grupos fechados (no Buscar, nos cômodos, nos Bens, nos Consumíveis e nas Vendas) têm o mesmo respiro em cima e embaixo do título.

## 1.150.1

- Nas Configurações, o **Abrir tudo** e o **Fechar tudo** ficam à vista também numa aba com um cartão só: eles valem para os cartões de todas as abas.

## 1.150.0

- Embaixo do título de toda tela (e do cômodo), uma linha divisória, como nos outros apps.
- O Relatório com 18 px entre os blocos, como as outras telas, e uma linha fina entre um cômodo e outro.

## 1.149.1

- Em Mais, as linhas das Vendas e das Categorias dizem para que serve cada tela, como as outras linhas.

## 1.149.0

- Os espaços entre as partes de cada tela ficaram iguais: 18 px entre um bloco e outro (o título, a busca, o cartão dos Filtros e do Agrupar por, as abas, os cartões e os grupos), no celular e no computador.
- A linha da contagem com o Selecionar e a do Abrir tudo ficam com o mesmo espaço em cima e embaixo.

## 1.148.0

- Na Agora, o **Fechar tudo** (ou **Abrir tudo**) fica ao lado do Procurar. Os destaques de cima (Mais valioso, Maior cômodo, Último cadastro, Fotos) e os quadros dos tipos ficam num cartão só, o **Resumo**, que fecha num toque no título, como os outros.
- No Buscar, no cômodo, nos Bens, nos Consumíveis e nas Vendas, o **Fechar tudo** dos grupos fica ao lado do Procurar.
- As abas das Configurações ficam iguais às do CorrerIA: o mesmo fundo, a mesma altura e a escolhida um tom acima.
- No Buscar, o campo tinha dois X para limpar. Ficou um só.

## 1.147.1

- No computador, os botões do alto (Conversar, Falar, Catalogar itens com IA, Adicionar item) têm todos a mesma altura e o nome com a mesma letra. Sem lugar para o nome, o botão redondo fica do mesmo tamanho.
- No computador, o **Sobre** usa a largura toda, como as outras telas.

## 1.147.0

- No computador, as telas usam a largura toda da janela, como no CorrerIA: os lados não sobram mais vazios. As janelas continuam do tamanho delas.

## 1.146.0

- No computador, os botões do alto (Conversar, Falar, Catalogar itens com IA…) ficam à direita do título e se ajustam à largura da janela e ao zoom: sem lugar, passam para a linha de baixo e ficam só com o ícone. Um título comprido quebra a linha em vez de ficar embaixo dos botões.

## 1.145.0

- O **Selecionar** volta para a direita da linha da contagem, como era, com o **Fechar tudo** logo à esquerda dele; a contagem e a soma ficam à esquerda. No Selecionar, a marca de cada item continua no canto esquerdo da foto.

## 1.144.0

- O **Selecionar** fica à esquerda da linha da contagem, com o **Fechar tudo** logo depois; a contagem e a soma vão para a direita. É o mesmo lugar em todos os apps: no Buscar, nos cômodos, nos Bens, nos Consumíveis e nas Vendas.

## 1.143.0

- Tocar no ícone ou no nome do app, no alto ou na barra lateral, leva ao **Agora**.
- As escolhas em botões (o Tema, o Agrupar por, o Tipo de um bem) têm a borda, como as outras escolhas; a marcada fica cheia na cor do app.
- As grades de escolhas vão até a borda do campo.

## 1.142.0

- **Selecionar dentro do cômodo**: antes dos itens, quantos são e quanto somam, o **Fechar tudo** e o **Selecionar**. Marque vários (ou segure o dedo num item) e toque em **Alterar**, a mesma janela do Buscar (cômodo, categoria, zona, à venda), ou em **Pôr à venda**.
- **Item à venda pelo CorrerIA**: o Adicionar do CorrerIA ganhou **Item à venda**, que abre o Pôr à venda daqui (a escolha do item e depois o preço).
- Na janela do item, o **Digitalizar com IA** fica dentro do campo das fotos, que com a IA ligada se chama **Fotos e IA** e fecha junto.
- Os grupos dos Consumíveis, dos Bens, das Vendas, do Buscar e dos itens de um cômodo são cartões, com a borda.
- Correção: o campo com o foco (o Procurar das Pesquisas da IA, por exemplo) perdia a borda ao ser clicado. Agora a borda fica na cor do app.

## 1.141.0

- **Adicionar pelo CorrerIA**: o Adicionar do CorrerIA abre a janela de cadastro do InventarIA por cima dele: **Item**, **Bem**, **Consumível** e **Cômodo**, só os que estão ligados aqui. Salvou, a janela fecha e o CorrerIA avisa. Precisa da opção **CorrerIA** ligada e de o InventarIA ter sido aberto uma vez depois de atualizar.
- Correção: o Voltar numa janela sem mudanças fecha a janela, e o Voltar seguinte volta para a tela de antes. Antes, era preciso tocar duas vezes.

## 1.140.3

- Correção: no **Pôr à venda**, o Enter no **Preço pedido** (ou no Outro percentual) salva, como nas outras janelas.

## 1.140.2

- Correção: no celular, o teclado não abre mais sozinho logo depois que uma janela abre. Havia um instante em que o app ainda conseguia pôr o cursor num campo sem você tocar nele.

## 1.140.1

- **Versões anteriores**: duas cópias no mesmo segundo (antes de restaurar e logo antes de começar do zero, por exemplo) ficam as duas. Antes, a segunda passava por cima da primeira, e a versão de antes sumia.
- **Vendido**, no celular: depois do aviso «Coloque o valor da venda», escrever o valor e tocar em **Outra data** abre o mês na hora. Antes, esse primeiro toque se perdia.

## 1.140.0

- Nos **Consumíveis**, o **−** e o **+** em volta da duração de cada um: cada toque tira ou põe um dia, e o **Dura até** anda junto. O app grava logo depois do último toque, com o **Desfazer**. No celular estreito, o **⋯** da linha abre o − e o + numa janela.
- Num **cômodo** e em **Bens**, o **Pôr à venda** na própria linha do item, com a janela de sempre.
- Num item à venda (no cômodo, em Bens e em **Vendas**), o **Vendido**, o **Alterar venda** e o **Tirar da venda** na linha. No celular, ficam no **⋯** da linha.
- Em **Vendas**, o **Selecionar** (ou segure o dedo numa linha): marque vários e toque em **Alterar** para mudar o preço pedido de todos pelo **Percentual sobre o valor**, como no Pôr à venda. **Como vão ficar**, no fim da janela, mostra o preço de cada um.
- Em **Consumíveis › Selecionar › Alterar**, a **Duração estimada**: some ou tire dias da duração de cada um (−30, −15, −7, +7, +15, +30 ou o número que você escrever). O Dura até anda junto, e um consumível sem duração fica como está.
- Nas janelas **Alterar** e no **Pôr à venda**, as escolhas ficam numa grade, todas do mesmo tamanho: o **Manter** na largura toda e, embaixo, a categoria, o cômodo e a zona em duas colunas, e os percentuais e os dias em três.
- O CorrerIA também estende ou diminui a duração de vários consumíveis de uma vez.

## 1.139.0

- **Relatório**: no alto, o **Mostrar itens**, ligado de início. Desligado, o relatório (e o PDF) fica com os números e os gráficos, sem a tabela de cada cômodo. O aparelho lembra.
- No computador, os gráficos do relatório e da tela **Gráficos** se encaixam: cada um entra na coluna mais curta, logo embaixo do anterior, sem o espaço vazio (os **Bens** cabem embaixo das **Faixas de valor**). No PDF também, e nenhum gráfico fica cortado entre duas páginas.
- **Consumíveis › Agrupar por › Vencimento**: o grupo **Semana que vem** (de segunda a domingo), depois do **Esta semana**. O **Este mês** fica com o resto do mês.
- O CorrerIA busca os consumíveis de um grupo do Vencimento (esta semana, semana que vem, este mês…) e diz o grupo de cada um.
- **Bens › Selecionar**: marque vários bens e toque em **Alterar** para mudar o **Tipo** (Imóvel, Veículo ou Outro) e a **Garantia até** de uma vez, com o **Desfazer**. Segurar o dedo num bem também começa. A linha de cima diz quantos bens há e quanto somam. O CorrerIA faz o mesmo.
- **Cômodos**: o **Procurar** no alto acha o cômodo pelo nome ou pelo código. O **Organizar** saiu: cada cômodo tem o lápis (**Editar cômodo**) e a alça, que você segura e arrasta para mudar a ordem. Procurando, a alça some.
- Dentro de um cômodo, o **Editar cômodo** saiu do alto: ele é o lápis da linha do cômodo, em **Cômodos**.

## 1.138.2

- No **Pôr à venda**, o **Preço pedido** já vem com o valor do item (o mesmo do «O valor do item»). Dá para trocar ou apagar: sem preço, o item continua à venda. Um item sem valor começa com o campo vazio, como antes.
- O CorrerIA faz o mesmo: pôr um item à venda sem dizer o preço pede o valor dele.

## 1.138.1

- No computador, o **Adicionar** do alto sabe onde está, como o **+** do celular: em **Categorias** cria uma categoria (**Nova categoria**), em **Cômodos** um cômodo e em **Vendas** põe um item à venda. Antes, em Categorias não havia como criar uma categoria com o mouse.
- Um link dos **Consumíveis** (o de uma ronda do CorrerIA) com os consumíveis desligados deixa a tela onde estava. Antes, abria o **Mais**.

## 1.138.0

- No computador, o contorno do foco aparece só quando você anda pelo teclado (o Tab e as setas): na cor do app, com os cantos do botão, e por dentro nas linhas das listas. Um clique ou um toque não deixa mais o contorno em volta do que você tocou.
- Passar o mouse não pinta mais nada: as linhas do Mais, as categorias, os botões, os campos e os cartões ficam como estão (só a barra lateral continua com o fundo claro).
- No alto da tela, o **Catalogar itens com IA** ficou na cor do app, como o Conversar e o Falar.
- Num cômodo, o **Adicionar item** e o **Catalogar itens com IA** ficam no alto da tela, como nas outras telas (e já usam o cômodo); embaixo do nome fica só o **Editar cômodo**. O **Agrupar por** vem logo embaixo do **Procurar**, antes das fotos do cômodo, e o **Fechar tudo** e o **Abrir tudo** dos grupos ficam à direita do **Procurar**.
- No **Agora**, o **Fechar tudo** e o **Abrir tudo** dos cartões (Cômodos, Bens, Consumíveis, Últimos cadastros).
- A janela de um item não tem mais o botão de conversa no alto.
- No **Catalogar itens com IA**, a **Zona** fica embaixo do **Cômodo** e fecha num toque no título, como os outros campos.
- A busca de foto na internet diz só **Procurar**, com a lupa dentro.

## 1.137.0

- Toda busca tem o mesmo jeito: o fundo cinza dos campos de busca, a lupa dentro e o X no fim. Dentro dela está escrito só **Procurar** (no Agora, no Buscar, num cômodo, na barra lateral, nas Configurações, nas listas, nas Pesquisas da IA e nas janelas).
- O que não pode ficar vazio tem a borda na cor do app: o nome de um item, de um cômodo, de uma categoria e de uma tarefa, e o valor de uma venda. Salvar sem ele deixa a borda vermelha até você escrever; no computador, o cursor vai para ele, e no celular o teclado não abre mais sozinho.
- No computador, o Tab não para mais no **Abrir tudo** e no **Fechar tudo**, no X das janelas (o Esc fecha), na alça de arrastar nem na lixeira de uma linha (os apps detectados, a Memória da IA e as fotos de um cômodo).

## 1.136.1

- No computador, a barra de rolagem ficou fina e discreta, sem as setas, na cor do tema.

## 1.136.0

- **Barra lateral** (no computador): o **Procurar** dos cômodos, sempre à vista. Ele acha o cômodo pelo nome, pelo código e pelos itens que estão nele.
- **Pesquisas da IA**: o **Abrir tudo** e o **Fechar tudo** ficam acima das abas e valem para os cartões de todas elas.
- **Buscar**, **Consumíveis** e **Vendas**: o **Abrir tudo** e o **Fechar tudo** dos grupos ficam na linha da contagem, ao lado do **Selecionar**.

## 1.135.1

- **Buscar**: o **Abrir tudo** e o **Fechar tudo** dos grupos ficam ao lado da busca.

## 1.135.0

- **Garantia até** segue o padrão das datas: **Sem garantia**, **Em 1 ano**, **Em 2 anos** ou **Outra data**, que abre o mês para tocar no dia. Antes, a data era escrita com os números.
- No mês de toda **Outra data** (a Garantia até, o Vendido e a Nova tarefa do ResolvIA), tocar no nome do mês mostra os meses do ano, com as setas do ano. Fica fácil chegar a uma garantia de dois anos.

## 1.134.0

- **Categorias**: o **Abrir tudo** e o **Fechar tudo** ficam ao lado do **Procurar categoria**, e a busca ganhou espaço embaixo do título.
- **Pesquisas da IA**: o **Abrir tudo** e o **Fechar tudo** dos cartões de cada aba, no alto, embaixo das abas.
- **Vendas**, **Bens** e **Consumíveis**: o **Abrir tudo** e o **Fechar tudo** dos grupos, ao lado da busca.
- O **Agrupar por** ocupa a largura toda do cartão, como no ResolvIA.
- **Catalogar itens com IA**: o **Cômodo** e a **Dica para a IA** fecham pelo título, com o **Abrir tudo** e o **Fechar tudo** no alto da janela.
- **Vendido**: o **Quando** segue o padrão dos apps. **Hoje**, **Ontem** e **Outra data** ficam em botões na largura da janela, e a **Outra data** abre o mês para tocar no dia (até amanhã). O **Lançar** e o **Não lançar** do GerencIA também viraram botões assim.
- **Gráficos**: o **Fechar tudo** fecha todos os cartões. Antes, o **Bens**, as **Categorias dos consumíveis** e o **Patrimônio mês a mês** ficavam abertos.

## 1.133.0

- Com a Conversa larga (um tablet ou uma janela grande), cada botão da barra dela mostra o nome ao lado do ícone: **Anexar**, **Perguntas prontas**, **Falar** e **Enviar**. No celular e na Conversa na lateral do computador, continua só o ícone.

## 1.132.0

- A ordem dos cômodos (Cômodos › Organizar) e a das fotos de um cômodo (Editar cômodo) mudam arrastando a alça de cada linha, no dedo ou no mouse. Saíram as setas de subir e descer.
- No Buscar, o **Filtros** e o **Agrupar por** ficam dentro de um cartão, com a borda e os cantos dos outros cartões. Nos Consumíveis, nas Vendas e no cômodo, o Agrupar por também.
- No Buscar, com um cômodo ou uma categoria nos filtros, o **+** abre o item novo já com eles. Com o tipo Consumíveis ou um tipo de bem, abre um consumível ou um bem.
- No computador, o **Mais** não repete o que já está na barra lateral (Cômodos, Bens, Consumíveis e Relatório).

## 1.131.1

- No computador, o botão do meio do mouse (ou Ctrl + clique) numa linha da barra lateral abre a tela numa aba nova também com o app aberto pela barra lateral do Home Assistant. Antes, ali, nada acontecia.

## 1.131.0

- Nas janelas com dois campos ou mais que fecham, o **Abrir tudo** e o **Fechar tudo** ficam logo abaixo do título, à direita, numa linha fina.
- Nas **Configurações**, o Abrir tudo e o Fechar tudo valem para os cartões de todas as abas, não só os da aba aberta.

## 1.130.0

- Nas **Configurações**, o **Abrir tudo** e o **Fechar tudo** ficam na linha da busca, à direita do campo. A busca diz só «Procurar», para caber.
- Onde não há busca ao lado, o Abrir tudo e o Fechar tudo ficam no fim de uma linha fina, e não soltos.
- Nos **Gráficos**, o **Abrir tudo** e o **Fechar tudo** dos cartões.
- Numa janela com mudanças sem salvar, o Voltar mostra a pergunta «Salvar as mudanças?». O Voltar de novo fecha a janela sem salvar.

## 1.129.0

- **Pôr à venda com percentual**: escolha −30%, −20%, −10%, +10%, +20% ou +30%, ou escreva outro (como -15 ou 15). O preço pedido sai do valor do item.
- **Vários itens à venda de uma vez**: em Buscar › Selecionar, o botão **Pôr à venda** fica ao lado do Alterar. Com um percentual, cada item ganha o preço pelo valor dele, e a janela mostra os preços antes de confirmar. Depois dá para desfazer.
- Em toda janela, cada campo fecha pelo título, também o Preço pedido, a Observação e os valores; o Nome do que se cria fica sempre aberto.
- O **Novo item** fica só com o **Salvar item**, na largura da janela (saiu o Salvar e adicionar outro).
- Pela IA: a ferramenta Pôr à venda aceita o percentual, também com vários itens.

## 1.128.1

- Na ficha de um item, o **Apagar** das Novidades fica em vermelho, como os outros; o das novidades de um app também.

## 1.128.0

- No Agora, os cartões Cômodos e Últimos cadastros fecham e abrem num toque no título, como os outros; o aparelho lembra.
- No computador, o botão do meio do mouse (ou Ctrl + clique) numa linha da barra lateral abre aquela tela numa aba nova, dentro do Home Assistant. O clique comum continua no app.

## 1.127.0

- **Abrir tudo e Fechar tudo** nas Configurações: um toque fecha ou abre todos os cartões.
- **Adicionar item**, **Adicionar bem**, **Adicionar consumível**, **Novo cômodo**, **Nova categoria**, **Adicionar foto**, **Nova tarefa**, **Adicionar na memória** e o **Adicionar** das perguntas prontas ficam em laranja, a cor de criar algo novo em todos os apps.
- Passar o mouse não pinta mais fundo nem borda nos botões e nas linhas.
- O **Agrupar por** do cômodo aparece também com um item só.
- No Buscar e no Pôr à venda, no computador, a seta para baixo vai da busca aos itens, as setas andam entre eles e o Tab pula a lista.
- Todo campo de busca tem o X no fim: aparece assim que você escreve e limpa num toque.

## 1.126.0

- Com **Usar consumíveis** ligado, a aba do meio da barra de baixo é **Consumíveis**. **Cômodos** vai para o Mais, no alto da lista, e o Agora continua mostrando os cômodos.
- No cômodo, o **Editar cômodo** ganhou o contorno, como os outros botões, e o **Filtrar neste cômodo** subiu para logo embaixo dele, na largura da tela.

## 1.125.0

- Mais › Consumíveis: o **Selecionar** fica ao lado de quantos são. Também dá para segurar o dedo num consumível. Marque vários (ou **Todos**) e toque em **Alterar** para mudar de uma vez a categoria e, com Consumíveis por cômodo ligado, os cômodos onde são usados. O aviso tem **Desfazer**.

## 1.124.0

- Mais › Configurações › Opções › **Garantia**: a chave **Controlar garantia** mostra ou esconde a **Garantia até** dos itens e dos bens. Desligada, a garantia some da ficha, do editor e da IA; a data gravada fica guardada. Numa instalação nova, começa desligada.

## 1.123.0

- Mais › Vendas: o **+** da barra de baixo põe um item à venda. Ele abre os itens da casa e os bens que não estão à venda, com um campo para procurar; tocar num abre o preço pedido e a observação. Com a lista vazia, o botão **Pôr à venda** faz o mesmo.
- Bens, Consumíveis, Vendas e Categorias têm um campo para procurar no alto. Ele filtra enquanto você escreve; o grupo fechado abre, e o que não tem nada some.

## 1.122.8

- Mais › Categorias: com as categorias de itens e as dos consumíveis na tela, a Nova categoria aparece no fim das duas.
- Pesquisas da IA › Novidades › Limpar: o Limpar novidades, o Só equipamentos e o Só apps ficam em vermelho, com a lixeira.

## 1.122.7

- No computador, o F2 abre o Adicionar e o F4 toca no Salvar (o botão verde) da janela aberta; sem janela, o F4 toca no botão verde do cartão onde você está. Passando o mouse, o botão mostra a tecla.

## 1.122.6

- No computador, os gráficos lado a lado ficam com a altura do maior. Um gráfico fechado continua só com o título.
- No computador, nas escolhas em botões (como Prazo, Onde e Cômodo), as setas para cima e para baixo vão para a linha de cima ou de baixo, na mesma coluna. Sem linha ali, vão para o campo de antes ou o seguinte.

## 1.122.5

- O botão da ação principal (Salvar, Adicionar, Criar backup) agora é verde, o mesmo em todos os apps. Assim ele não se confunde com uma escolha marcada, que fica na cor do app.

## 1.122.4

- Embaixo do Mais, a linha diz a versão e o que o app é. O texto técnico saiu, e embaixo das Configurações não aparece mais nada.

## 1.122.3

- Em **Configurações**, o campo **Procurar nas configurações** ficou mais afastado do título, com o mesmo espaço do campo do Buscar.

## 1.122.2

- No **Agora**, o botão **Novo cômodo** do fim da lista de cômodos saiu. Os cômodos são criados pelo **+** da aba **Cômodos**.
- Dentro de um cômodo, no celular, saíram o **Adicionar item** e o **Catalogar itens com IA** do alto. O **+** da barra faz os dois. No computador, eles continuam no alto.

## 1.122.1

- Em **Cômodos** e em **Mais › Categorias**, saíram os botões **Novo cômodo** e **Nova categoria** do fim da lista: o **+** da barra de baixo já cria. Eles só aparecem com a lista vazia. A lista das categorias dos consumíveis continua com o dela, porque ali o + cria uma categoria da casa.

## 1.122.0

- A linha embaixo do título das telas («38 itens e 9 fotos no inventário») saiu.
- **No computador** (tela de 1000 px ou mais):
  - O **Conversar** e o **Falar** do alto mostram o nome ao lado do ícone.
  - A **Conversa** abre na lateral direita, da altura da tela.
  - Os botões das Configurações (Criar backup, Escolher arquivo, Ver versões, Apagar tudo…) ficam numa linha embaixo do texto, à direita, todos do mesmo tamanho.
- **Teclado no computador**:
  - Na janela de um item, o Tab para uma vez em cada campo de escolha (Cômodo, Categoria).
  - As setas andam entre as opções, e o Enter ou o Espaço escolhe.
  - Os títulos que fecham e abrem ficam fora do Tab.

## 1.121.0

- **Configurações** e **Memória da IA** ganharam o campo de busca no alto. Ele filtra enquanto você escreve, sem se preocupar com acentos. Nas Configurações, procura nos cartões de todas as abas. O X limpa o campo.
- **Mudou e fechou sem salvar?** Agora o app pergunta: **Salvar as mudanças?**, com **Descartar** e **Salvar**. Vale no X, no Cancelar, fora da janela e no Voltar do celular. Isso acontece no item, no cômodo, na categoria, no Por à venda, no Alterar vários e no nome de um app. Sem mudança, a janela fecha direto.
- **Nova categoria** e **Novo cômodo** viraram um botão com contorno no fim da lista, como a Nova lista do ResolvIA.

## 1.120.6

- Na **Memória da IA**, o botão se chama **Adicionar na memória**, com o +, como em todos os apps.

## 1.120.5

- No **Agora**, Cômodos e os outros grupos ficaram em cartões, como as seções das outras telas. O **Novo cômodo** fica no fim da lista dos cômodos.
- **Cadastrados recentemente** virou **Últimos cadastros**: no celular estreito, o título não encosta mais no Ver todos.
- No **Buscar**, no celular, cada filtro fica numa linha e o nome não aparece mais cortado («Todos os cômodos»).
- O cartão **Onde ficam os dados** ganhou o ícone do banco de dados, como nos outros apps.

## 1.120.4

- Em Integrações, o **Verificar de novo** da IA e do Falar fica no fim do cartão, como nos outros apps.
- Em Opções, o **Usar zonas** diz o que faz: divide cada cômodo em partes, como Estante ou Rack da TV.
- O **Consumíveis por cômodo** tem a chave à direita do nome, como as outras.
- Os avisos de ligar e desligar ficaram mais curtos.

## 1.120.3

- O **Voltar** do celular durante a gravação, ou com o menu do clipe aberto, não sai mais do app no segundo toque: o primeiro para a gravação ou fecha o menu, e o segundo fecha a janela.
- Na Memória da IA, o botão de apagar uma frase ficou vermelho.

## 1.120.2

- Gravando, o **Voltar** do celular só para de gravar: a janela continua aberta.
- Com o menu do clipe aberto na Conversa, o **Voltar** fecha só o menu.
- O teclado só abre quando você toca num campo. Abrir uma janela, a Conversa ou um formulário não abre mais o teclado sozinho.
- No **Falar**, ouvindo, embaixo só o **Pronto**; o X e o Voltar fecham.

## 1.120.1

- **Nova conversa** não abre mais o teclado no celular.

## 1.120.0

- A cor de cada categoria aparece onde a categoria aparece: no grupo do **Agrupar por**, no pontinho da linha, nas barras dos Gráficos e nas do **Relatório do inventário** em PDF.
- O quadrado de cada grupo do **Agrupar por** ficou maior, como nos outros apps.
- Numa instalação nova, as **Novidades** começam desligadas e se ligam em Opções. Quem já usava continua como estava.
- Os títulos dos cartões com o mesmo tamanho dos outros apps; o Conversar e o Falar do alto com o mesmo espaço entre eles.
- O **Agrupar por** só aparece quando há duas escolhas ou mais.

## 1.119.0

- **Cômodos**: o **Novo cômodo** foi para o fim da lista, como a Nova categoria. Em cima fica só o **Organizar**.
- O **+** da barra de baixo sabe onde está: em **Cômodos**, cria um cômodo; em **Mais › Categorias**, uma categoria. Dentro de um cômodo, nos Bens e nos Consumíveis, continua como era.

## 1.118.0

- **Backup na pasta share**: **Criar backup** e **Ver backups** lado a lado. A lista dos backups abre numa janela, com o **Restaurar** de cada um.
- **Começar do zero** diz o que faz: apaga tudo, menos as configurações (os cômodos, os itens, os bens, os consumíveis e as vendas; as categorias e as opções ficam).
- Todo botão que apaga é vermelho, com o contorno: o **Apagar** das janelas e das vendas, o **Limpar** das Pesquisas da IA e o **Apagar** das confirmações. O **Cancelar** fica com contorno, e o **Restaurar** deixa de ser vermelho.
- Embaixo de cada chave, o que o recurso faz, sem o «Ligado» e o «Desligado».
- O CorrerIA aparece como os apps no WhatsApp e em qualquer IA com MCP, não só no Claude e no Gemini.

## 1.117.1

- **No Agora do CorrerIA** (1.53.0 ou mais novo), cada linha do InventarIA tem o ícone do que é: o consumível ou a garantia.

## 1.117.0

- **No Agora do CorrerIA** (1.52.0 ou mais novo): o InventarIA aparece em **Hoje nos apps**. Mostra os consumíveis que acabaram (em vermelho) ou acabam nesta semana, pelo Dura até, e as garantias que acabam nos próximos 30 dias.

## 1.116.1

- **Mais** num cartão, com a linha fina entre as linhas, como nos outros apps.
- O botão **Conversar**, no alto, é o balão redondo dos outros apps.
- Com o **Usar IA** desligado, o sensor das chamadas de IA sai da lista dos Sensores (e do Home Assistant).
- **Versões anteriores** com o ícone de restaurar, como nos outros apps.

## 1.116.0

- **Mais coisas da tela pela IA do CorrerIA** (no WhatsApp, no Claude, no Gemini e na Conversa de lá): lançar no GerencIA o recebimento de um **vendido** e tirar um item dos Vendidos, **duplicar** um item, **tirar fotos** de um item, pôr a foto da conversa num **cômodo**, mudar a **ordem dos cômodos**, ver e mudar as **opções** (os tipos, as zonas, os consumíveis por cômodo, as novidades com o aviso e quem recebe, os apps do celular, o Valor de hoje e os sensores), renomear ou tirar um **app das novidades** e **fazer um backup**. Ex.: "duplica a cadeira da sala três vezes", "põe a cozinha em primeiro", "confere as novidades a cada 15 dias".

## 1.115.0

- **Vendas** (em **Mais**): a lista do que está à venda, com o preço pedido e a soma, agrupada por cômodo ou categoria.
- **Pôr à venda**: na ficha de um item da casa ou de um bem, com o preço pedido e uma observação (os dois opcionais). Em **Buscar › Selecionar › Alterar** dá para pôr ou tirar vários de uma vez. Na lista, o item ganha a etiqueta **À venda**.
- **Vendido**: pede o valor e o dia. O item sai do inventário e do patrimônio e fica em **Vendidos**, recolhidos no fim da tela Vendas, com **Desfazer** (volta ao cômodo) e **Apagar**.
- **Recebimento no GerencIA**: com o GerencIA 1.102.0 ou mais novo, ao marcar como vendido o app pergunta se o valor deve ser lançado lá como recebido. Quem disse não pode lançar depois, pelos Vendidos.
- **Pelo CorrerIA**: "o que está à venda?", "põe a bicicleta à venda por 800", "vendi o sofá por 1.400" e "desfaz a venda do sofá". As mudanças só depois do seu sim.
- Um consumível não vai à venda.

## 1.114.0

- **Tabela FIPE**: num bem do tipo Veículo, o campo novo **Tabela FIPE** guarda o código e o ano do carro (como 005340-6 2014). A ficha passa a mostrar o valor da tabela do mês e o botão **Usar este valor**. O valor do bem só muda se você tocar nele (e dá para desfazer).
- Pelo CorrerIA: "quanto vale meu carro na FIPE?" compara o valor da tabela com o que está gravado.

## 1.113.0

- **Garantia até**: no item (da casa ou um bem), um campo novo para a data em que a garantia acaba. A ficha mostra até quando e, nos últimos 60 dias, quantos dias faltam. Um consumível não tem.
- **Pelo CorrerIA**: dá para informar e mudar a garantia de um item, perguntar "quais garantias vencem nos próximos dois meses?", ver as **tarefas do ResolvIA ligadas a um item** e **criar uma tarefa para o item** ("cria uma tarefa para trocar o filtro do purificador"). As mudanças só depois do Sim.

## 1.112.0

- **Pelo CorrerIA** (WhatsApp, Claude, Gemini e a Conversa de lá): agora dá para **mudar a categoria de vários itens de uma vez** (ou, nos consumíveis, os cômodos onde são usados), como o Alterar do Buscar › Selecionar, e pedir para **conferir as novidades** dos equipamentos na hora (de todos ou de um), em segundo plano.

## 1.111.0

- **Pelo CorrerIA** (WhatsApp, Claude, Gemini e a Conversa de lá): agora dá para pedir os **recursos** dos eletrônicos ("o que a TV faz que eu não uso?"), **buscar os recursos** dos que faltam ou dos escolhidos e **avaliar vários consumíveis** de uma vez, como em Mais › Pesquisas da IA. As buscas rodam em segundo plano e ficam guardadas, como na tela.
- Também pelo CorrerIA: os **consumíveis que acabam** nos próximos dias ("o que acaba esta semana?"), pelo Dura até.

## 1.110.3

- Nas janelas, um campo fechado **sem nada escolhido nem escrito** diz ao lado **Nenhum** (ou **Nenhuma**, **Sem categoria**), como nos outros apps.
- Um texto longo ao lado do título fechado (os **Detalhes**) não alarga mais a janela nem cria rolagem para o lado: o que não cabe termina em «…».
- **Catalogar itens com IA**: o **Cômodo** em botões (A IA escolhe e um por cômodo), como no Novo item.

## 1.110.2

- **Recursos**: **Os que faltam** e **Escolher quais** um embaixo do outro, como nos Pareceres (lado a lado, no celular estreito, o texto ficava cortado).

## 1.110.1

- **Recursos**: o botão **Buscar os que faltam** passou a se chamar **Os que faltam**, para caber ao lado do **Escolher quais** no celular.

## 1.110.0

- **Buscar › Filtros**: fechado, mostra ao lado o que está escolhido (o tipo, também o «Todos os tipos», o cômodo e a categoria), numa linha só, como nos outros apps.
- **Pesquisas da IA › Recursos › Escolher quais**, como nos Pareceres: os eletrônicos com uma caixa de marcar (vêm marcados os que ainda não têm os recursos) e a busca só dos marcados, também dos que já tinham.
- **Buscar › Agrupar por**: o **Nenhum** (a lista sem grupos, de início) fica por último, como nos outros apps.

## 1.109.0

- **Cômodo › Agrupar por**: **Zona** (com as zonas ligadas), **Categoria** ou **Nenhum**. Cada grupo mostra quantos itens e o valor, e fecha num toque no nome; o aparelho lembra.
- **Pesquisas da IA › Recursos** e **Pareceres**: o cartão **Limpar**, como o das Novidades, apaga os recursos de todos os eletrônicos ou os pareceres de todos os consumíveis (com a confirmação).
- O **Cancelar** e o **X** da janela **Escolher consumíveis** fecham, como o X das janelas do parecer e dos recursos (antes, só o Voltar fechava).
- Na janela de um bem, o **Tipo** (Imóvel, Veículo, Outro) volta ao jeito das outras escolhas: a barra com a altura dos outros campos e o escolhido na altura toda.
- O campo **Quantidade e valor** agora se chama **Valores**.
- As setas de abrir e fechar iguais em tudo: aberto, para baixo; fechado, para o lado (o **Filtros** do Buscar apontava para cima).

## 1.108.0

- **Buscar › Agrupar por**, no mesmo jeito dos Consumíveis, num bloco depois dos Filtros: **Nenhum**, **Cômodo**, **Categoria** (com um tipo escolhido que tenha categorias) e, em Todos os tipos, **Tipo**.
  - Por Cômodo, os consumíveis aparecem nos cômodos onde são usados, e os bens ficam à parte.
  - Cada grupo tem o ícone, o nome, quantos itens e a soma, e fecha num toque no título.
  - O Selecionar funciona com os grupos.
- O título **Agrupar por** fecha e abre o bloco, aqui e nos Consumíveis. Fechado, mostra ao lado o que está escolhido. O aparelho lembra a escolha, o bloco fechado e os grupos fechados.
- Os grupos dos **Bens** (Imóveis, Veículos, Outros) também fecham num toque no título.

## 1.107.0

- **Pesquisas da IA** (Mais), no lugar de Novidades: uma central do que a IA busca na internet, em abas.
  - **Novidades**: os equipamentos, os apps do celular, Conferir novidades e Limpar.
  - **Recursos**: os eletrônicos, com quantos recursos cada um tem, e **Buscar recursos › Buscar os que faltam** (antes, o Só eletrônicos das Novidades). Funciona também com as Novidades desligadas.
  - **Pareceres** (com os consumíveis): cada consumível com a nota do parecer, os avaliados primeiro. Um toque abre o parecer. **Avaliar consumíveis** avalia de uma vez **Os sem parecer** ou os que você marcar em **Escolher quais**, um por um, com o andamento e o **Parar**, que guarda os já avaliados.
- **Apagar** o que a IA buscou: além das novidades, os **Recursos** e o **Parecer da IA** têm o Apagar, na ficha do item (ao lado de Ver de novo e Avaliar de novo) e nas janelas das Pesquisas da IA. Os recursos saem também dos outros cômodos com o mesmo equipamento. Dá para buscar de novo quando quiser.
- O endereço de antes das Novidades (e o link do aviso no celular) continua abrindo as Novidades.

## 1.106.0

- **Buscar › Filtros**: cada tipo mostra só as categorias dele.
  - **Todos os tipos**: sem o filtro de categoria.
  - **Itens da casa**: as categorias dos itens, sem Imóveis e Veículos.
  - **Consumíveis**: as categorias dos consumíveis e, com **Consumíveis por cômodo** ligado, o filtro **Cômodo**, pelos cômodos onde cada um é usado.
  - **Bens**: sem categoria, como no cadastro.
- Trocar o tipo limpa a categoria escolhida. Com Todos os tipos e um cômodo, aparecem também os consumíveis usados nele.
- No cadastro de um item da casa, no **Alterar** em lote e no **Catalogar itens com IA**, Imóveis e Veículos saíram da escolha da categoria (são o tipo de um bem). Um item que já usa uma delas continua com ela.
- Na ficha de um bem, **Tipo** (Imóvel, Veículo ou Outro bem) no lugar de Categoria, com o toque levando à busca daquele tipo. Na ficha de um consumível, a categoria leva à busca dos consumíveis dela.

## 1.105.2

- As **perguntas prontas** da Conversa (e as **Mais perguntas** do **Editar perguntas**) ficaram gerais, para valer em qualquer casa: saíram as que citavam itens, valores, compromissos ou cômodos inventados, como «Onde está o liquidificador?» e «O que tem no quarto?». As perguntas que você já editou continuam como estão.

## 1.105.1

- **Quantidade** e **Valor total** retraem juntos, num bloco só: **Quantidade e valor** (fechado: **Quantidade e valor ·
  2 · R$ 1.234,50**). Um erro no valor com o bloco fechado abre o bloco.

## 1.105.0

- No item e no bem, **Quantidade**, **Valor total** e o **Tipo** (Imóvel, Veículo, Outro) também retraem pelo título,
  como nos outros apps. Retraídos, mostram o que está escrito ou escolhido (**Quantidade · 2**, **Valor total · R$
  1.234,50**, **Tipo · Imóvel**), e a quantidade e o valor ficam um embaixo do outro.
- A **Duração estimada** de um consumível, retraída, mostra a escolhida ao lado do título (**Duração estimada · 3
  meses**; na Outra, o número e a unidade, como **2 anos**).

## 1.104.0

- No **Adicionar item** (e nas outras janelas), um campo fechado mostra ao lado do título o que está escolhido ou
  escrito: **Cômodo · Escritório**, **Categoria · Decoração e arte**, **Fotos · 2 fotos**, como nos outros apps.
- Em **Mais › Sobre**, a linha do OdisseIA ficou mais curta.

## 1.103.0

- **Avaliar com IA** na ficha de um consumível: a seção **Parecer da IA** pesquisa as avaliações na internet e traz a nota
  (em estrelas, de 1 a 5), se vale a pena, o preço de hoje, os pontos fortes e fracos, dicas para render mais e outras opções,
  com as fontes. O parecer fica guardado na ficha até o consumível mudar de nome ou de detalhes; **Avaliar de novo** pergunta outra vez.
- Pela CorrerIA, a IA também pede o parecer de um consumível.

## 1.102.1

- **Consumíveis › Agrupar por** no padrão dos outros apps: o título em cima e, embaixo, Categoria, Vencimento e Cômodo
  lado a lado, do mesmo tamanho, num controle só.

## 1.102.0

- **Consumíveis › Agrupar por Vencimento**: cada consumível no grupo de quando acaba (pelo Dura até): **Já acabou** (em vermelho), **Esta semana** (até o domingo), **Este mês**, **Mês que vem**, **Depois** e **Sem duração**. Em cada grupo, o que acaba primeiro vem no alto. O Agrupar por agora aparece sempre (Categoria e Vencimento; Cômodo, com os Consumíveis por cômodo ligados), e o aparelho lembra a escolha.

## 1.101.0

- **Pelo CorrerIA**, a IA agora também:
  - anota o **Comprei** de um consumível (o Dura até volta a contar de hoje; dá para mudar a duração junto);
  - **renomeia** um cômodo, muda o **código** dele ou **apaga** um cômodo vazio;
  - **cria, muda (nome e cor) e apaga categorias**, da casa e dos consumíveis.
- Como toda mudança pelo CorrerIA, só depois do seu sim.

## 1.100.0

- **Categorias com cor**: cada categoria ganha uma cor da paleta (Outros fica em Grafite). A cor aparece em Mais › Categorias e na escolha da categoria do item, num pontinho ao lado do nome.
- **Mais › Categorias igual aos outros apps** (como no OdisseIA): uma linha por categoria, com o ícone na cor dela e quantos itens tem. Um toque abre a categoria, com o **Nome**, a **Cor** e o **Apagar**; no fim da lista, **Nova categoria**. Eletrônicos, Utilidades e Veículos (das novidades e dos recursos) mudam só a cor.
- **Observação** do item: agora é um campo como os outros, com o título do mesmo tamanho e a seta no canto. Começa fechada quando está vazia.
- **Mais › Sobre**: o OdisseIA agora fala também dos jogos.

## 1.99.1

- **Mais › Sobre**: o **OdisseIA** (os filmes e as séries da casa) entra na lista dos apps.

## 1.99.0

- **CorrerIA**: a IA do CorrerIA consegue achar os itens que ainda não têm foto (para a etapa **Itens: Sem foto** das rondas).

## 1.98.0

- **CorrerIA**: a IA do CorrerIA (na Conversa, no WhatsApp e nas rondas) agora lê as **Novidades** dos equipamentos que o app já conferiu: o item, o que é, a data e a fonte. Ela só lê o que está guardado, sem procurar na internet. Com as Novidades desligadas, nada vai.

## 1.97.3

- **Memória da IA**: o campo **O que lembrar** cresce com o texto, sem a barra de rolagem dentro dele.

## 1.97.2

- **Memória da IA**: dois apps gravando uma frase no mesmo instante não apagam mais a frase um do outro (cada um espera a sua vez).

## 1.97.1

- No item, o Cômodo e a Categoria continuam com nome para o leitor de tela.

## 1.97.0

- No **Novo item** e no **Editar item**, o **Cômodo** e a **Categoria** ficam direto na tela, um botão por opção, como nos outros apps: um toque escolhe, sem abrir a lista. Os dois fecham pelo título.

## 1.96.0

- **Memória da IA** (Mais › Configurações › Integrações, depois do IA): agora o cartão existe aqui. É uma memória só, da casa, compartilhada por todos os apps: o que você escreve aqui a IA lembra em toda conversa, em qualquer um deles, e o que foi escrito nos outros aparece aqui, com o nome do app.
- Funciona sem o CorrerIA: a memória fica na pasta share do Home Assistant, e não mais dentro dele.

## 1.95.0

- A **Memória da IA** do CorrerIA (Configurações › Integrações, lá) vale aqui também: o que a casa pediu para a IA lembrar entra na Conversa e na leitura por IA deste app, com a opção CorrerIA ligada.

## 1.94.0

- Pelo CorrerIA, a foto de vários **consumíveis** (os cremes do banheiro, a prateleira da despensa) é lida só pelos consumíveis: sem os móveis, as toalhas e os aparelhos, com a duração estimada de cada um e dizendo os que já estão cadastrados.
- Cadastrar pelo CorrerIA com uma categoria que não existe não dá mais erro depois do Sim: o item fica em **Outros**.

## 1.93.0

- **Mais fotos pelo CorrerIA**: além de cadastrar pela foto, agora dá para mandar uma foto e pedir para **guardá-la num item** que já existe, ou pedir para **ler várias coisas de uma foto** (uma estante, uma bancada): a IA do InventarIA diz o que há nela e você escolhe o que cadastrar. Precisa do CorrerIA 1.24.0.

## 1.92.0

- **Cadastrar pela foto, pelo CorrerIA**: mande a foto de um item ou de um consumível na conversa do CorrerIA (ou no meio de uma ronda) e peça para cadastrar. A IA do InventarIA lê a foto (o nome, o que é, a categoria) e a foto fica no item. Precisa do CorrerIA 1.23.0 e do Usar IA ligado aqui; sem a IA, diga o nome junto.

## 1.91.2

- **Cômodos onde é usado**: os botões voltaram a mostrar o nome de cada cômodo (na 1.91.1 saíram só com o ícone).

## 1.91.1

- **Cômodos onde é usado** no padrão dos outros apps: **Nenhum** e **Todos** em cima e um botão por cômodo, em duas colunas.

## 1.91.0

- **Consumíveis em mais de um cômodo**: no consumível, **Cômodos onde é usado** agora deixa marcar vários. A lista e a ficha mostram todos.
- **Consumíveis: agrupar e recolher**. Com Consumíveis por cômodo ligado, **Agrupar por** Categoria ou Cômodo (o de vários cômodos aparece em cada um). Cada grupo fecha e abre num toque no título, e o aparelho lembra.
- **Pelo CorrerIA**: um consumível dito com duração no meio de uma ronda é cadastrado nos Consumíveis, já com o cômodo da ronda. Antes dava "duracao_dias só vale num consumível".

## 1.90.0

- **Abrir pelas Rondas do CorrerIA**: o botão **Abrir no InventarIA** de uma ronda abre direto no cômodo da ronda, ou nos Consumíveis.

## 1.89.0

- **Selecionar vários consumíveis**: no Buscar, o **Selecionar** agora vale também para os consumíveis. Marque vários e mude de uma vez a **categoria** e o **cômodo onde são usados** (com Consumíveis por cômodo ligado), com o Desfazer. Uma seleção é de um lado só: itens da casa ou consumíveis.
- Numa lista só de consumíveis, a soma em reais não aparece mais (eles não têm valor).

## 1.88.0

- **Consumíveis por cômodo**: em **Mais › Configurações › Opções › Inventário**, embaixo de Usar consumíveis. Ligado, cada consumível pode dizer em que cômodo é usado (o campo **Cômodo onde é usado**, ao editar); a lista e a ficha mostram o cômodo. A Ronda da casa do CorrerIA passa a mostrar, em cada cômodo, os consumíveis de lá.
- **Editar cômodo no celular**: nas fotos, a Capa, o Subir e o Apagar ficam alinhados, na mesma linha e com a mesma altura; Tirar foto e Escolher fotos dividem a linha.

## 1.87.0

- **Consumíveis e EconomIA**: quando você toca em **Comprei hoje** no EconomIA (1.49.0), o **Dura até** do consumível volta a contar de hoje, e a duração que você disser lá vira a Duração estimada daqui.
- **Consumíveis**: a lista mostra até quando cada um dura; o que já passou da data aparece em vermelho, como **acabou**.

## 1.86.1

- **Conversa no celular**: o Enter do teclado vai para a próxima linha; quem envia é o botão. Com teclado de verdade, o Enter continua enviando.

## 1.86.0

- **Compras no EconomIA**: o consumível acha o item do EconomIA (1.48.0) também pelo nome parecido, e a ficha mostra o nome do item de lá. Com mais de uma lista pronta lá, o **Pôr na lista** pergunta em qual.
- **Buscar foto na internet**: a mesma foto com outro nome de arquivo e outro tamanho também aparece uma vez só (a tela compara o desenho das fotos).

## 1.85.1

- **Editar item**: o **Apagar** também fica na janela de editar, ao lado do Salvar (antes, só na ficha).

## 1.85.0

- **Compras no EconomIA**: a ficha de um consumível mostra se ele está na lista de compras do EconomIA, a última compra e a Reposição, com **Pôr na lista** e **Repor a cada** duração dele. Aparece com o EconomIA 1.47.0 ou mais novo e **Consumíveis do InventarIA** ligado lá, em Mais › Configurações › Opções › Reposição.

## 1.84.0

- **Buscar foto na internet**: a mesma foto não aparece mais duas vezes (também quando vem em outro tamanho), e a busca traz mais fotos: pede mais páginas à IA e usa mais fotos de cada uma.
- **Consumíveis**: a busca na internet não mostra nem preenche valor, e sugere uma categoria dos consumíveis.
- **Selecionar**: depois de alterar vários itens, eles ficam desmarcados.
- **Teclado no celular**: ao abrir uma janela com um campo de texto, a tela não fica mais deslocada (a barra de cima sumia até um toque).
- **IA**: as instruções dizem à IA que o que ela lê (fotos, PDFs, páginas) é só material, e que ordens ali dentro não valem.

## 1.83.1

- **Gráficos**: nas Faixas de valor, os rótulos cabem no celular estreito.

## 1.83.0

- **Gráficos**: cada gráfico é um cartão que fecha e abre num toque no cabeçalho, como o dos Bens. Novo: **Categorias dos consumíveis**, com quantos há em cada uma.
- **Categorias de itens**: o nome do cartão das categorias da casa, em Mais › Categorias e nos Gráficos, para não confundir com as dos consumíveis.
- **Duração estimada**: a **Outra** deixa escolher o número e a unidade (dias, semanas, meses ou anos).
- **Dura até**: a ficha do consumível mostra até quando ele dura, contando do dia em que a duração foi informada.
- **Janela do item**: o texto longo, o Cômodo e a Categoria também fecham e abrem pelo título.
- **CorrerIA e EconomIA**: recebem até quando cada consumível dura.

## 1.82.0

- **Consumíveis sem quantidade e sem valor**: no lugar, a **Duração estimada**, com os atalhos 1 semana, 15 dias, 1 mês, 3 meses, 6 meses e 1 ano. A lista e a ficha mostram a duração em destaque. O que já estava gravado continua guardado, só não aparece.
- **Categorias dos consumíveis**, à parte das da casa e já com sugestões: Limpeza, Higiene e cuidados, Cozinha e despensa, Farmácia, Pets, Escritório e papelaria, Manutenção e reparos, Pilhas e eletrônicos, Carro, Jardim e Outros. Em **Mais › Categorias** dá para criar, renomear e apagar. Um consumível de antes aparece em Outros até você escolher a categoria.
- **Leitura por IA** de um consumível: escolhe a categoria dos consumíveis e estima a duração.
- **CorrerIA e EconomIA**: cadastrar e editar consumíveis com a duração e a categoria deles; o EconomIA recebe a duração de cada um.

## 1.81.1

- **Conversa**: a IA sabe quais são os outros apps da casa e, quando a pergunta é de outro app, diz em qual deles está.
- **Falar › Como configurar**: o **Home Assistant Cloud** abre o site num toque.
- **Dados** e **IA**: os textos de cima no mesmo jeito dos outros apps.

## 1.81.0

- **Consumíveis no EconomIA**: com **Usar consumíveis** ligado, o EconomIA (1.46.0) pode escolher um consumível daqui para a **Reposição** dele (o que comprar de novo de tempos em tempos). Nada muda no inventário.

## 1.80.0

- **Buscar › Filtros**: os filtros ganharam o título **Filtros**, como nos outros apps; um toque nele fecha e abre, e o aparelho lembra.
- **Conversa**: as perguntas prontas ficam no meio da tela, uma por linha, como no CorrerIA.
- **Integrações › Falar**: os mesmos textos dos outros apps: **Pronto para ouvir** e quem transcreve, a **Fala para texto** com **Automático** (que diz qual é) e, sem fala para texto, **Como configurar**.
- Os mesmos textos dos outros apps em **Uso da IA** (as **Últimas chamadas** dizem quantas são) e em **CorrerIA**.

## 1.79.1

- **Agora**: o nome de cada quadro (Itens da casa, Bens, Consumíveis) cabe inteiro em qualquer celular. Em alguns, "Itens da casa" ficava cortado.

## 1.79.0

- **Uso da IA**: o rodapé mostra onde ver o consumo e o saldo de **cada IA em uso** (antes, só de uma). O do Gemini agora leva ao Google AI Studio, onde o consumo e os créditos ficam de verdade; o do Claude, ao Claude Console e ao saldo dos créditos.

## 1.78.0

- **Consumíveis** (pasta térmica, creme de massagem, pilhas): o que se gasta e se compra de novo ganha uma tela própria, por categoria, com a quantidade em destaque. Ligue em **Mais › Configurações › Opções › Usar consumíveis**. Sem cômodo nem zona; no lugar dos detalhes, **O que é e para que serve**. Com uma foto, a IA preenche. Não entram no patrimônio, nos gráficos, no relatório nem no GerencIA.
- **Usar itens da casa** (Opções): dá para desligar os cômodos e os itens da casa e ficar só com os bens ou os consumíveis. A aba **Cômodos** vira **Bens** (ou **Consumíveis**). Desligar não apaga nada, e pelo menos um dos três fica ligado.
- **Agora**: com mais de um tipo em uso, um quadro para cada (Itens da casa, Bens, Consumíveis), lado a lado, com a contagem e o total; um toque abre.
- **Adicionar (+)** pergunta o que é: item, bem ou consumível. **Buscar** filtra por **Tipo**. No computador, Bens e Consumíveis ficam na barra lateral.
- **Conversar**: ouvindo, o clipe dá lugar ao **Cancelar**: o microfone para e nada é enviado.
- **CorrerIA**: acha pelo uso ("o que temos para massagem?" traz o creme e o massageador) e cadastra consumíveis.

## 1.77.0

- **Conversa › Editar perguntas**: toque numa pergunta para mudar o texto dela. **Perguntas prontas** e **Mais perguntas** fecham e abrem num toque no título, com a seta no canto, e o aparelho lembra.

## 1.76.0

- **Conversar**: 6 perguntas prontas (as dos bens, das zonas e das novidades só com elas ligadas). Em **Editar perguntas**, embaixo, ficam **Mais perguntas (20)**: um toque põe a pergunta na sua lista.
- **Conversar**: a IA vê todos os itens de qualquer tela (antes, fora de um cômodo ou da busca, só os totais e os 10 mais valiosos), cada categoria com quantos itens e quanto valem, a observação e quem cadastrou cada item, e a tela Bens. Agora ela responde "quantos eletrônicos eu tenho?". E sabe quem está usando o app.

## 1.75.0

- **O fundo e os cartões seguem o tema do Home Assistant**, no claro e no escuro: o mesmo fundo do Home Assistant e dos outros apps da família (antes, cada app tinha o seu). Com um tema seu no Home Assistant, o app usa as cores dele; ao trocar o tema ou o modo no Home Assistant, o app muda junto.
- **Conversar**: a IA responde com todos os acentos (algumas IAs escreviam "voce" e "Alimentacao") e usa os mesmos valores da tela. Com o **Valor de hoje** ligado, recebe o valor de hoje (antes, o gravado, e as somas dela saíam um pouco maiores que as da tela), e os **Bens** vão à parte, não como um cômodo. Na **Buscar**, ela recebe os itens que a tela achou, com os filtros de cômodo e categoria (antes buscava de novo, só no nome e nos detalhes, e às vezes não achava nada). As ferramentas do **CorrerIA** também usam o valor de hoje, e as somas delas batem com as da tela até o centavo.

## 1.74.0

- **Recursos** dos eletrônicos (na ficha e em Novidades › Eletrônicos): agora sempre pesquisam na internet, no fabricante, no manual ou na ficha técnica de hoje, como as novidades. Antes a IA podia responder de memória. Se a IA escolhida não pesquisar, o app avisa como ligar a busca na web.

## 1.73.0

- **Mais › Novidades**: **Equipamentos** e **Eletrônicos** ganharam a busca no alto, como a dos apps (com mais de 6): **Buscar equipamento** e **Buscar eletrônico** filtram pelo nome, pelo código ou pelo cômodo, sem acento. Um deixado de fora pela IA que bate abre a lista dele.

## 1.72.0

- **Integrações › IA** (antes "IA do Home Assistant"): agora há uma IA para cada uso, como nos outros apps. **Para conversar** (a Conversa e o Falar), **Para ler fotos e PDFs** (ler fotos, catalogar e a Conversa com uma foto ou um PDF) e **Para pesquisar na internet** (as fotos da internet e as novidades). A de fotos e a de pesquisar começam **Igual à de conversar**. Assim uma IA mais barata conversa e uma mais caprichada lê as fotos e pesquisa.
- A Conversa não usa mais a IA de pesquisar: vai pela **Para conversar**. Se você tinha escolhido só a de pesquisar, escolha também a de conversar.

## 1.71.0

- **Apps do celular**: um app só por nome. Quando o mesmo app aparece com dois pacotes (o que a IA achou num print e o que o celular usa de verdade, por exemplo), os dois viram um. Fica o que o celular usa, levando o nome dado, a escolha e as novidades do outro, e o repetido não volta. **Encontrar apps com IA** também não adiciona um app com o nome de um que já está na lista.
- **Mais › Novidades › Apps do celular**: com mais de 6 apps, ganhou a busca (**Buscar app**), como em Apps detectados.

## 1.70.0

- **Novidades › Apps do celular**: **Apagar**, na janela das novidades de um app, apaga o que foi achado dele, como já dava nos equipamentos. Elas não voltam nas próximas conferências; o que sair de novo aparece.
- Muitos pedidos ao mesmo tempo (as fotos de um cômodo carregando, vários celulares abertos) não derrubam mais a conexão com o app.

## 1.69.0

- **Conversar › Clipe**: manda junto uma foto ou um PDF: **Tirar foto**, **Escolher fotos** (a galeria) ou **Escolher arquivo**. A IA olha o arquivo para responder ("o que diz esta etiqueta?").
- **Conversar › Perguntas prontas**: as ideias de pergunta viram suas. **Editar perguntas** tira (✕) e acrescenta as que você quiser; **Padrão** volta às de cada tela. Ficam guardadas no aparelho.
- **Conversar**: o botão ✨ ao lado da caixa abre as perguntas prontas a qualquer momento, não só na conversa vazia.
- **Conversar**: o microfone e o Enviar dividem o mesmo botão, como no WhatsApp: com a caixa vazia, o microfone; escrevendo, o Enviar.

## 1.68.0

- **Novidades vistas**: abrir as novidades de um equipamento ou de um app (a janela ou a ficha) mostra o **Nova** desta vez e depois deixa de marcar como nova: na lista, ele passa a dizer *3 novidades* e vai para baixo dos que ainda têm novas.
- **Conferir novidades › Só eletrônicos**: busca os recursos dos eletrônicos que ainda não têm (saiu o botão da seção Eletrônicos). **Todas as novidades** busca os recursos que faltam também; o Conferir sozinho, não. Os botões do Conferir e do Limpar ficam um por linha.
- **Apps detectados**: cada app ganha **Apagar** (com confirmação): sai da lista com o que foi achado dele; volta se for usado de novo no celular. **Renomear** e **Apagar** ficam só com o ícone, ao lado do **Ver novidades**, que não corta mais no celular.

## 1.67.0

- **Apps detectados**: com mais de 6 apps, o campo **Buscar app** acha um app pelo nome ou pelo pacote, sem ligar para acentos. Se o app estiver em **Inativos**, a lista abre; sem nenhum, diz que não achou.

## 1.66.0

- **Apps detectados** (Configurações › Opções): cada app ganha **Renomear**, ao lado do **Ver novidades**. O nome novo vale na lista, nas Novidades e na busca da IA (um nome mais claro ajuda a achar as novidades certas); apagar o nome volta ao de antes. Continua depois de **Limpar novidades**.

## 1.65.0

- **Novidades › Eletrônicos**: uma seção nova, depois de Apps do celular, com todos os eletrônicos e quantos recursos cada um tem (*3 recursos · hoje*, ou *Ainda não buscado*). **Buscar todos os recursos** busca de uma vez os que ainda não têm, com o andamento e **Parar**; o mesmo equipamento em vários cômodos é uma linha e uma busca só. Um toque abre os recursos, com **Ver de novo** e **Ver item**.

## 1.64.0

- **Novidades › Limpar**: além de **Limpar novidades** (tudo), os botões **Só equipamentos** e **Só apps**, como no Conferir. Cada um pede confirmação e não mexe no outro; dos apps, o que você escolheu acompanhar ou deixar de fora continua.
- **Limpar novidades** não traz mais as novidades de volta sozinho: o **Conferir sozinho** continua contando da última conferência, em vez de conferir tudo de novo logo depois de limpar. E uma busca que estava andando na hora de limpar não grava mais o que achou.

## 1.63.0

- **Novidades**: **Apagar** as novidades de um equipamento, na janela dele (ao lado do **Buscar de novo**) e na ficha do item, com confirmação. Somem dele (e do mesmo equipamento nos outros cômodos) e não voltam nas próximas conferências; o que sair de novo aparece. Na lista, ele passa a dizer *Nada novo* e vai para o fim. **Limpar novidades** começa tudo do zero, inclusive as apagadas.

## 1.62.0

- **Novidades**: dá para ver o que mudou desde a última consulta. Cada conferência compara com a anterior: o que não estava lá vem marcado **Nova** na janela do item, e na lista o equipamento diz *2 novas de 3*, com o número na cor do app, e sobe para o alto (logo depois de um recall). Os que só têm o que você já viu dizem *3 novidades*, com o número sem cor, e ficam embaixo. O resumo da conferência conta só os com novidades novas, como o aviso no celular. As marcações começam na próxima conferência de cada item; vale também para os apps do celular.
- **Configurações › Integrações** no celular estreito: a escolha da IA aparece inteira (*Padrão do Home Assistant*).

## 1.61.2

- **Novidades**: **Conferir novidades** fica logo acima do **Limpar**, depois dos equipamentos e dos apps.
- **Janelas**: cada campo com o ícone antes do título (Fotos, Nome, Detalhes, Tipo, Cômodo, Categoria, Quantidade, Valor…). As **Fotos** e, na **Nova tarefa**, a **Lista** e o **Prazo** fecham e abrem num toque no título; o aparelho lembra. Cada prazo ganhou o ícone.
- **Novo item e Novo bem**: **Salvar e adicionar outro** e **Salvar** lado a lado, do mesmo tamanho, no celular. No **Tipo**, os textos ficam no meio.

## 1.61.1

- **Sensores no Home Assistant** como no ResolvIA: a chave **Criar sensores** e, num quadro embaixo dela, cada sensor numa linha com o que mostra.

## 1.61.0

- **Contrair e expandir as seções**: em Mais e em Configurações, um toque no cabeçalho de uma seção fecha ou abre (a seta no canto mostra). O aparelho lembra as que ficaram fechadas para a próxima vez.
- **Apps do celular** ganhou uma seção própria em Configurações › Opções, logo depois de Novidades, com o Apps detectados embaixo da chave.

## 1.60.1

- **Cor do app**: as cores ficam sem o fundo em cada uma, direto no cartão.
- **Configurações**: a seta das abas acompanha a largura delas quando a fonte do app termina de carregar.

## 1.60.0

- **Seções em cartões**, como no GerencIA: em Mais e em Configurações, cada seção fica num cartão (fundo, borda e cantos arredondados), no lugar das linhas.
- **IA do Home Assistant**: o estado, o Verificar de novo e as escolhas de IA (para ler fotos e para buscar fotos) ficam num quadro embaixo de **Usar IA**.
- **Conversar** abre como uma janela que sobe de baixo (no computador, no meio da tela), igual à dos outros apps, sem ocupar a tela toda. Saiu o "Sobre o inventário" do pé; a linha só aparece quando a conversa é sobre um cômodo, um item, a busca ou as novidades.
- **Configurações**: quando as abas não cabem, a ponta de onde há mais some aos poucos, com uma seta.

## 1.59.1

- **Linhas**: volta uma linha fina no fim de cada seção principal (GerencIA, CorrerIA, IA do Home Assistant…). Entre as opções de uma seção continua sem linha.
- **Sub-opções num quadro**: o Horário e o A cada ficam num quadro recuado embaixo de **Conferir sozinho**, e o Quem recebe e o Testar no meu celular embaixo de **Avisar no celular**, como o Apps detectados.
- **Mais ícones**: o título de cada tela (Bens, Gráficos, Cômodos…), os grupos (Imóveis, Veículos, as zonas de um cômodo), o título de cada janela (Novo cômodo, Novo item, Mover item…) e o título da lista de cada caixa de seleção (Cômodo, Categoria, Ordenar…).
- **Novo item**: o aviso "Com uma foto, a IA preenche os campos." fica no espaço vazio ao lado dos botões das fotos, sem uma linha só para ele.

## 1.59.0

- **Encontrar apps com IA** (em Configurações › Opções › Apps detectados): mande prints da lista de apps do celular (ou cole os nomes), a IA lê e você marca quais entram. Eles ficam em Apps detectados, acompanhados, com "pela IA".
- **Ver novidades** de cada app agora ocupa a largura toda, embaixo do nome e da chave, como os outros botões.
- **Ícones em tudo**: cada seção tem o cabeçalho com ícone (agora também Conferir novidades, Limpar e Categorias), cada linha de opção tem um ícone antes do título (e os recolhidos também), e todo botão com texto tem ícone (Cancelar, Salvar, Aplicar…).
- **Menos linhas**: sem a linha entre as opções de uma seção nem a do fim das listas.
- Os nomes de cômodo e de categoria, a legenda das fotos e os nomes na conferência da IA aumentam puxando o canto, como os outros campos de texto.

## 1.58.0

- **Novidades**: três botões, **Todas as novidades**, **Só equipamentos** e **Só apps** (com Apps do celular ligado; sem os apps, fica o Conferir novidades).
- **Apps do celular** nas Novidades: os deixados de fora saíram daqui. Eles ficam em **Configurações › Opções › Apps detectados**.
- **Apps detectados** aparece como parte de **Apps do celular**: num quadro recuado, logo abaixo dela. Cada app tem o botão **Ver novidades** (no lugar da lupa), e os desligados vão para o fim, recolhidos em **Inativos (n)**.
- **Testar no meu celular** diz "Aviso enviado para o seu celular.", como nos outros apps, sem contar os aparelhos. O teste vai para todos os aparelhos com o app Home Assistant ligados a você (Configurações > Pessoas), mesmo que não estejam em Quem recebe.

## 1.57.0

- **Apps detectados**: cada app tem a sua chave. Desligada, o app fica fora da pesquisa das novidades, e a sua escolha vale sobre a da IA. Ligada num app que a IA deixou de fora, ele volta a ser conferido.
- **Buscar as novidades de um app só**: toque no nome dele (ou na lupa). Abre o que já foi achado ou, se ainda não foi conferido, busca na hora.
- O nome e o porquê de cada app (como "a IA deixou de fora") não são mais cortados.

## 1.56.1

- **Apps detectados**: em Mais > Configurações > Opções > Novidades, logo abaixo de **Apps do celular**, os apps que o sensor achou ficam recolhidos em **Apps detectados (n)**. Lá aparecem os celulares que têm o sensor ligado e, para cada app, de quem é o celular, quando foi usado e se é **Acompanhado**, **De fora** ou **Novo**. Sem nenhum app, ali mesmo aparece como ligar o sensor.

## 1.56.0

- **Novidades dos apps do celular**: ligue **Apps do celular** em Mais > Configurações > Opções > Novidades. O InventarIA junta os apps que vocês usam no celular, pelo sensor **Último app usado** do app Home Assistant, e a IA busca as novidades de cada um: recursos novos, mudanças, planos e preços, fim de recurso. Fica de fora o que é só de outro país ou só de teste fechado.
- Em **Mais > Novidades** aparece a seção **Apps do celular**, com de quem é o celular. A IA deixa de fora a tela inicial, as configurações e o teclado, recolhidos em **Deixados de fora (n)**. Tocar num app mostra o que foi achado, com **Buscar de novo** e **Deixar de fora**; um deixado de fora volta com **Acompanhar**.
- **Conferir novidades**, **Conferir sozinho** e o aviso no celular valem para os apps também ("Novidades em 2 itens e 1 app").

## 1.55.1

- **Recursos e Novidades na ficha** viram seções com título e ícone, como **Tarefas no ResolvIA**: antes de procurar, dizem o que vem ali (**Ver recursos** e **Buscar novidades**); antes, só aparecia o botão.

## 1.55.0

- **Sensor do recall**: com **Sensores no Home Assistant** e as **Novidades** ligados, o `binary_sensor.inventaria_recall` liga quando as Novidades acham um recall de um item, com o item, o cômodo e a fonte. A aba **Documentação** traz um exemplo de automação.

## 1.54.0

- **Recursos**: na ficha de um eletrônico, de uma utilidade ou de um veículo, o botão **Recursos** pede à IA o que o equipamento tem (funções, modos, conexões, ajustes), cada um com uma frase de para que serve. A lista fica guardada na ficha, com a fonte, até o item mudar; **Ver de novo** pergunta outra vez. Só com a IA ligada; entra no Uso da IA.
- **Utilidades e Veículos fixas**: como Eletrônicos, sempre estão em Mais › Categorias, sem Renomear nem Apagar.

## 1.53.0

- **Início agora se chama Agora** (a aba, a barra lateral e o título), com o ícone do relógio, como a primeira aba de todos os apps da família.
- **Campos que mostram o texto todo**: o **Nome** e o **Para lembrar** do item, a **Tarefa** da Nova tarefa e as dicas para a IA crescem com o texto (nada cortado) e aumentam puxando o canto; o Enter continua salvando.

## 1.52.0

- **Adicionar só com o +**: o botão do meio da barra de baixo fica só com o ícone, sem o texto embaixo, como em todos os apps da família.

## 1.51.0

- **Campos de texto** (como Detalhes): dá para aumentar puxando o canto, e o tamanho fica guardado no aparelho. Aberto de novo, o campo volta do tamanho que você deixou. O mesmo vale em todos os apps da família.
- **Botões no celular**: nas telas de Mais e de Configurações, os botões ficam na largura do cartão (como Nova categoria e Conferir novidades), igual nos outros apps. No computador, continuam com 280 px.
- **Digitalizar com IA** ocupa a largura toda, e, num item sem foto, **Adicionar foto** e **Buscar na internet** têm o mesmo tamanho.
- **Novidades**: **Limpar novidades** foi para o fim da tela.

## 1.50.0

- **Nova tarefa**: o prazo ganhou **Outra data**, que abre o mês para escolher qualquer dia (no visual do app, sem a janela do celular).
- **Novidades**: o resumo ("Conferido …: 39 de 87 com novidades") conta os equipamentos de agora. Um item apagado ou que saiu de Eletrônicos depois de conferir não entra mais na conta.

## 1.49.0

- **Nova tarefa** nas listas que não aceitam data (as da Alexa): agora pede o prazo também. Ele fica guardado no ResolvIA (2.59.0 ou mais novo), com o aviso "Guardado no ResolvIA: a lista não aceita data."

## 1.48.1

- **Tarefas no ResolvIA**: uma tarefa ligada a vários equipamentos aparecia repetida na ficha. Agora aparece uma vez só (com **n iguais na lista** quando a lista do Home Assistant tem mais de uma com o mesmo nome).
- **Nova tarefa** com o nome de uma que já está aberta na lista: não cria outra igual, liga este item a ela, junto dos equipamentos que já estavam. Antes, a nova tirava os equipamentos da que já existia.

## 1.48.0

- **Atalho no celular**, em **Mais › Configurações › Opções**: o caminho do InventarIA no Home Assistant, com **Copiar**, e como criar um ícone na tela inicial do celular que abre o app direto (no app do Home Assistant: Configurações › Aplicativo complementar › Gerenciar atalhos). O mesmo vale em todos os apps da família.
- **Tarefas no ResolvIA**, na ficha do item: fica acima das **Novidades**, e os botões das duas têm o mesmo tamanho.
- **Nova tarefa**: as listas aparecem todas na tela, em botões, como no ResolvIA (os mesmos nomes e cores, sem as desmarcadas lá; com o ResolvIA 2.57.0 ou mais novo). O prazo só aparece com **Controlar prazos** ligado no ResolvIA e numa lista que aceita prazo.

## 1.47.1

- **Avisos no celular**: o título fica "InventarIA · 🆕 Novidades" e o ícone pequeno é o do app. Como todos os apps chegam como Home Assistant, agora dá para ver de qual app é cada aviso. Vale para todos os apps da família.

## 1.47.0

- **Tarefas no ResolvIA**, na ficha de cada item: com **Usar equipamentos** ligado no ResolvIA (Mais › Configurações › Integrações › InventarIA, lá), a ficha mostra as tarefas abertas ligadas ao item e o botão **Nova tarefa**. Escreva o que fazer ("Trocar o filtro"), escolha a lista e o prazo (sem prazo, hoje, amanhã, em 7 ou em 30 dias) e toque em **Criar tarefa**. A tarefa entra na lista e já fica ligada ao item e ao cômodo no ResolvIA (e aparece também na CronologIA). A última lista escolhida fica lembrada.

## 1.46.0

- **Valor de hoje, com a depreciação do GerencIA**: em **Mais > Configurações > Integrações > GerencIA**, ligue **Valor de hoje** (vem desligado; o cartão aparece quando o GerencIA 1.55.0 ou mais novo está instalado). Os valores perdem, por ano, a taxa de cada categoria que está no GerencIA (eletrônicos 20%, móveis 10%, imóveis 0%…), desde a data em que o valor mudou. O Início mostra **Patrimônio hoje**, e os cômodos, a busca, os gráficos e o relatório (também o PDF) usam o valor de hoje. Na ficha, embaixo do valor de hoje, fica o valor que você informou, a data e a taxa. O valor gravado não muda.

## 1.45.1

- **Tema**: **Automático** agora se chama **Sistema** (segue o claro ou escuro do Home Assistant, como antes). O nome cabe ao lado do ícone e é o mesmo em todos os apps da família.
- **Backup na pasta share**: cada backup mostra a data e a hora em destaque e, embaixo, o tamanho e o nome do arquivo; o **Restaurar** fica ao lado, como no ResolvIA.

## 1.45.0

- **Uma altura só**: botões, campos, caixas de seleção, botões de escolha (as abas de Configurações, o Tema, o Tipo do bem) e as escolhas em botões têm a mesma altura, a mesma de todos os apps da família. O Tema ficou com o ícone ao lado do nome.

## 1.44.0

- **Mais › Configurações › Dados**: os botões no padrão dos outros apps da família: na largura do cartão no celular, da mesma altura, sem a linha com o título repetido em cima de cada um. **Apagar tudo** fica vermelho.

## 1.43.0

- **Opções › Novidades**: o aviso no celular igual ao dos outros apps da família. **Conferir sozinho** liga e desliga, com o **Horário** (sem AM/PM) e **A cada** 7, 15 ou 30 dias lado a lado; **Avisar no celular** liga o aviso; em **Quem recebe**, um botão para cada pessoa da casa (dá para escolher várias); **Testar no meu celular** fica embaixo, na largura toda. Quem já recebia o aviso continua recebendo.

## 1.42.0

O padrão da família de apps:

- **Configurações** abre em **Integrações**, com as abas na ordem Integrações › Dados › Aparência › Opções. Em Integrações, o **CorrerIA** vem primeiro, antes da IA do Home Assistant.
- **Dados › Começar do zero** (novo, no fim): apaga os cômodos, os bens e os itens depois de confirmar. Antes, o app guarda uma cópia em **Versões anteriores**; as categorias e as opções continuam. Na casa vazia, o botão que criava o primeiro cômodo agora se chama **Criar o primeiro cômodo**.
- **Aparência**: a **cor do app** vale para a casa toda (antes, só para o aparelho); na primeira vez, fica a que este aparelho já usava. As cores são as 12 da família: Vermelho, Coral, Laranja, Ouro, Verde, Menta, Turquesa, Azul, Índigo, Lilás, Rosa e Grafite. Uma cor que saiu vira a mais parecida (Amarelo: Ouro; Kraft: Coral; Cinza: Grafite). A **Cor do dia** é a mesma em todos os apps. O tema continua em cada aparelho.
- **Apagar** no lugar de Excluir (item, cômodo e categoria); **Escolher fotos** no lugar de Galeria e Enviar foto; **Digitalizar com IA** no lugar de Ler foto e Preencher com IA; **Criar backup** no lugar de Criar backup agora; **Apagar foto** no botão da lixeira das fotos do cômodo (antes dizia Tirar foto, o mesmo nome da câmera).
- **Opções › Novidades › Testar no meu celular**: o aviso de teste vai para o celular de quem está usando o app.

## 1.41.0

- **Zona** (no cadastro, no **Mover** e no **Catalogar itens com IA**): as sugestões das zonas do cômodo aparecem logo abaixo do campo, no visual do app, em vez da lista do celular. Até 6, as que combinam com o que você digita (sem precisar de acento); num campo que já tem uma zona, as outras. Tocar numa preenche o campo, e o teclado não fecha.
- As caixas de seleção fechadas ficam iguais aos outros campos: os filtros do **Buscar** com a mesma altura, e a seta na cor certa no tema escuro.
- **Mais › Novidades**: **Deixados de fora pela IA** continua aberto depois de conferir um deles, para conferir o próximo. Ao voltar à tela, começa recolhido.

## 1.40.0

- **Buscar › Selecionar** como no ResolvIA: embaixo, um botão só, **Alterar N itens**, abre uma janela com **Cômodo**, **Categoria** e **Zona** (com as zonas ligadas). Cada um começa em **Manter**; dá para mudar o cômodo e a categoria juntos. Na zona, as zonas do cômodo aparecem como opções, além de **Sem zona** e **Outra**. No alto, o **X** sai do Selecionar e **Todos** marca a lista inteira (de novo, **Nenhum**). O aviso diz quantos itens foram alterados e tem **Desfazer**.

## 1.39.4

- **Novidades**: a busca começa pela página de suporte do fabricante, nos downloads, onde ficam os arquivos de firmware e de atualização do sistema com a data, e procura também a página do mesmo modelo em outro país quando a do Brasil não mostra os arquivos. Se a busca ainda não achar, cole o endereço da página de suporte nos **Detalhes** do item: ela é aberta primeiro.

## 1.39.3

- **Mais › Novidades**: um item dos **Deixados de fora pela IA** que você conferiu sobe para a lista, com o que foi achado, e passa a entrar nas próximas conferências. Antes ele ficava embaixo, como se não tivesse sido conferido.

## 1.39.2

- **Mais › Novidades**: o mesmo eletrônico escrito de jeitos um pouco diferentes vira uma linha só e uma busca só, como "Amazon Echo Spot (2024) preto" e "Amazon Echo Spot 2024". A cor, os parênteses, palavras como "de" e "com" e a ordem das palavras não separam mais. O ano, a marca e o tamanho continuam separando.

## 1.39.1

- **Buscar**: segurar o dedo num item começa o **Selecionar** com ele marcado, como no ResolvIA.

## 1.39.0

- **Buscar › Selecionar**: muda vários itens de uma vez. Toque nos itens, ou em **Selecionar todos** para a lista inteira, e embaixo em **Cômodo**, **Categoria** ou **Zona** (com as zonas ligadas). O aviso tem **Desfazer**. Em outro cômodo, cada item ganha um código novo e fica sem zona. Os bens ficam de fora. O Voltar do celular ou **Cancelar** saem do Selecionar.
- **Mais › Novidades**: um item que deixa de ser eletrônico sai da lista na hora.

## 1.38.4

- Corrigido: no **Editar item** e no **Mover**, o **Cômodo** e a **Categoria** não mudavam. A janela das opções abria atrás da janela do item e não recebia o toque. Agora abre por cima, e o Voltar do celular fecha só ela.

## 1.38.3

- **Mais › Sobre**: a CorrerIA agora é descrita como o chat com todos os apps (pergunte e peça, também pelo WhatsApp).

## 1.38.2

- **Mais › Novidades**: a janela das novidades de um item ganha **Ver item**, que abre a ficha dele. O Voltar do celular volta para as Novidades. O **Fechar** saiu: o X no alto e o Voltar fecham.

## 1.38.1

- **Mais › Sobre**: a **CorrerIA** (o contato no WhatsApp) entra na lista dos apps.

## 1.38.0

- **Falar** não pergunta mais o cômodo: a IA conhece os cômodos da casa e põe cada item no seu, pelo que você falou ("na sala", "e na cozinha a batedeira") ou pelo objeto (a geladeira vai para a cozinha). Na hora de conferir, cada item mostra o cômodo; o que a IA não souber vem com **Qual cômodo?** para você escolher. O **Cômodo** do alto muda todos de uma vez.
- **Catalogar itens com IA**: fora de um cômodo, o **Cômodo** vem em **A IA escolhe**, e a IA reconhece o cômodo pela foto. Se não souber, você escolhe na hora de conferir.
- **+ Adicionar** na aba **Cômodos** e dentro de um cômodo mostra só o que é item: **Adicionar bem** fica no Início e nas outras telas.

## 1.37.0

- **Mais > Configurações > Integrações > CorrerIA**: nova chave **Usar com o CorrerIA**, desligada de início. Ligada, o InventarIA aparece no app **CorrerIA**, e o WhatsApp, o Claude e o Gemini passam a ler e mudar o inventário: o resumo da casa, buscar e ver itens, cadastrar, editar, mover e apagar itens e criar cômodos. Não depende do **Usar IA**, porque quem pensa é a IA de lá.
- Embaixo da chave aparece quem usou por último e quando, como "Claude usou hoje às 9:41".
- O que muda pelo CorrerIA aparece na tela sozinho. Na ficha, o item cadastrado assim mostra a origem **Pelo CorrerIA** e quem cadastrou.
- Nada de fotos, backups ou configurações pelo CorrerIA. As fotos continuam pela tela do app.

## 1.36.3

- **+ Adicionar**: **Adicionar bem** passa para o fim, porque é a única opção que mexe com bens. **Catalogar foto com IA** passa a se chamar **Catalogar itens com IA**, aqui, nos cômodos e no Uso da IA. Fica claro o que é item e o que é bem.
- Saíram textos que não precisavam estar ali: "Usada nas novidades" em Eletrônicos e "Vale para todos os aparelhos" em Categorias, Usar IA, Usar bens e Usar zonas.

## 1.36.2

- **Relatório › Baixar PDF** funciona no app do Home Assistant no celular: o PDF vai para a pasta Downloads (aparece nas notificações), com o aviso **Baixando o PDF…**.

## 1.36.1

- O **Relatório para seguro** passa a se chamar **Relatório do inventário**: no menu Mais, na tela e no PDF.

## 1.36.0

- **Relatório para seguro** no padrão dos relatórios dos apps (como o do ResolvIA e o do GerencIA): no alto, um cabeçalho com o ícone, o app, o título, quantos itens e cômodos e quando; depois os números, os gráficos da tela **Gráficos** (cômodos, categorias, faixas de valor, os itens mais valiosos e, com bens, os bens) e um cômodo depois do outro. No fim, a marca da **CorrerIA Code**, como no **Mais > Sobre**.
- **Baixar PDF** no lugar do Imprimir: o app do Home Assistant no celular não imprimia a página. O PDF é feito pelo app, com o mesmo relatório (com as fotos, ou sem elas com **Mostrar fotos** desmarcado), na cor do app e com o número de cada página.

## 1.35.0

- **Caixas de seleção** (os filtros da busca, cômodo e categoria do item, Mover, a IA usada, Fala para texto, Conferir sozinho, Avisar) abrem uma janela no visual do app, de baixo para cima, com as opções em linhas e a atual marcada na cor do app, no tema claro ou escuro, e não mais a janela padrão do celular, como nos outros apps da família. O Voltar do celular, o X ou tocar fora fecham só ela.

## 1.34.0

- **+ Adicionar**: nova opção **Adicionar bem**, logo depois de Adicionar item.
- **Mais > Configurações > Opções > Usar bens**: desligado, os bens somem de tudo:
  - do menu Mais, do Início, da busca, dos gráficos, do relatório e da conversa com a IA;
  - do ResolvIA, da CronologIA e do patrimônio do GerencIA.

  Desligar não apaga os bens. Ao ligar de novo, eles voltam como estavam.

## 1.33.1

- **Buscar**: os filtros não cortam mais o texto, como em "Todas as categorias". Em celulares estreitos a letra fica um pouco menor e, nos bem estreitos, vem um filtro por linha.

## 1.33.0

- **Buscar**: com bens cadastrados, o filtro **Tipo** vem antes do de cômodos: Itens da casa, Imóveis, Veículos ou Outros bens. Num tipo de bem, os filtros de cômodo e categoria saem, e **Bens** sai da lista de cômodos.
- **Mais > Bens**: sai o botão Adicionar bem do alto da lista. O **+ Adicionar** de baixo já adiciona um bem nessa tela.
- O botão **Novidades** da ficha só aparece nos **Eletrônicos**, como a lista de Novidades.
- **Mais > Gráficos**: os bens saem de Cômodos, Categorias, Faixas de valor e Itens mais valiosos, que agora mostram só o que está dentro de casa. Os bens ganham um gráfico só deles. O patrimônio do alto continua somando tudo e diz quanto está em bens.
- **Mais > Categorias**: **Eletrônicos** não se renomeia nem se exclui, porque é a categoria das novidades. Se tiver sido excluída antes, ela volta.

## 1.32.1

- **Novo bem** e **Editar bem**: sem **Cômodo** e sem **Categoria**. No lugar, só o **Tipo**: Imóvel, Veículo ou Outro. Um item que veio de um cômodo pelo **Mover** fica em Outro e guarda a categoria que tinha. O botão diz **Salvar bem**.

## 1.32.0

- **Opções > Novidades > Avisar**: agora você escolhe a **pessoa** (ou **Todos**), não o aparelho, como no ResolvIA e na CronologIA. O aviso vai para os celulares ligados a ela no Home Assistant (**Configurações > Pessoas**). Quem não tem celular ligado aparece como "sem celular". Saiu a opção Notificação do Home Assistant.

## 1.31.2

- **Falar** sem uma IA pronta no Home Assistant: **Adicionar > Falar os itens** e o painel **Falar** (Integrações) dizem que o app separa pelas vírgulas, em vez de "a IA separa os itens".

## 1.31.1

- **Opções > Novidades**: **Avisar** e **Testar** só aparecem com **Conferir sozinho** ligado. Com "Não", nada avisaria.
- **Mais**: o Relatório para seguro só diz "com fotos" quando **Mostrar fotos** está marcado.

## 1.31.0

- **Mais > Bens**: casa, apartamento, terreno, carro, moto, tudo o que tem valor e fica fora de casa.
  - **Adicionar bem** abre o cadastro de sempre.
  - A lista separa **Imóveis**, **Veículos** e **Outros**, cada um com o total. As categorias Imóveis e Veículos são novas.
  - Os bens entram no patrimônio do Início, que ganha uma lista **Bens**, nos gráficos e na busca. Ficam fora da lista de cômodos.
  - No **relatório para seguro**, os bens vêm numa seção à parte, no fim, com o total deles. O total da casa não muda.
  - **Mover** leva um item para Bens, e Desfazer traz de volta.
- No ResolvIA e na CronologIA, **Bens** aparece ao lado dos cômodos, e uma tarefa pode ser ligada a um bem. O GerencIA soma os bens no patrimônio: imóveis não perdem valor e veículos perdem 15% ao ano.
- No Início e em Cômodos, a parte de cada cômodo é a do que está dentro de casa.

## 1.30.0

- **Mais > Configurações > Opções > Novidades**:
  - **Usar novidades** liga e desliga o recurso. Desligadas, as novidades somem do menu Mais e da ficha do item.
  - **Conferir sozinho**: toda semana, a cada 15 dias ou todo mês, o app confere os eletrônicos sem você pedir.
  - **Avisar**: quando essa conferência acha algo novo, chega um aviso no celular escolhido (ou na notificação do Home Assistant): "Novidades em 3 itens. Toque para abrir." Tocar abre o InventarIA direto em Novidades. **Testar** manda um aviso na hora.
- Com **Usar IA** desligada, o **Falar** também some: o microfone no alto e "Falar os itens" em Adicionar. Sem IA e sem Falar, **Adicionar** abre direto o item novo.

## 1.29.0

- **Mais > Sobre**, a última linha do menu: quem faz o app (**CorrerIA Code**, desenvolvimento de softwares, e por que esse nome), os apps da família (CronologIA, ResolvIA, GerencIA, InventarIA, EconomIA e MemorIA), cada um com uma linha e o link para o GitHub, e o botão **Meu GitHub**. O InventarIA aparece marcado com a versão instalada.

## 1.28.1

- **Início** mais curto: Categorias e Mais valiosos saíram, porque já estão em Mais > Gráficos. Ficam a etiqueta do patrimônio, a busca, os destaques, os cômodos e os cadastrados recentemente.

## 1.28.0

- **Mais > Gráficos**: o patrimônio, os itens, o valor médio e quantos têm foto no alto; os cômodos e as categorias que mais valem, do maior para o menor, com o valor e a parte do total; as faixas de valor; os 10 itens mais valiosos; e o patrimônio mês a mês. Tocar numa linha abre o cômodo, a categoria ou o item. No computador, os gráficos ficam lado a lado.

## 1.27.0

- **Novidades**: o mesmo equipamento em vários cômodos (ou escrito no plural) agora é uma linha só, com uma busca só. O resultado aparece na ficha de cada um.
- **Recall** só quando o produto é chamado de volta (troca, conserto ou reembolso). Falha de segurança corrigida por atualização aparece como Atualização. Vale também para o que já estava guardado.
- Novidades com mais de 12 meses saem, também das já guardadas.

## 1.26.0

- **Mais** agora é um menu: **Novidades**, **Categorias**, **Relatório para seguro** e **Configurações**, cada um na sua tela, com o caminho de volta para Mais no alto.
- **Configurações** fica com as abas Dados, Integrações, Aparência e Opções (as zonas). Novidades e Categorias saíram de lá, e o Relatório saiu de Dados.
- Os endereços antigos (como Mais > Integrações) levam para o lugar novo.

## 1.25.0

- **Novidades na ficha do item**: o que já foi conferido aparece direto na ficha, embaixo dos dados, sem abrir outra janela e sem chamar a IA. **Novidades** (ou **Buscar de novo**) procura ali mesmo; fechar a ficha no meio da busca não perde o resultado.

## 1.24.0

- **Mais > Novidades**: só Eletrônicos, sem escolher categorias. A lista de categorias saiu; itens de outras categorias não entram, nem na lista (pela ficha, dá para conferir qualquer item).

## 1.23.0

- **Cor do dia**, em Mais > Aparência: a cor do app muda todo dia (a mesma o dia todo, em todos os aparelhos), sem o cinza. Vem ligada. Escolher uma cor desliga; ligar de novo volta à cor do dia.
- No celular estreito, as chaves de Mais ficam à direita, na linha do nome.

## 1.22.0

- **Novidades**: vêm só as 3 mais recentes de cada equipamento. As já guardadas também passam a mostrar só as 3.
- Recall só quando é oficial (do fabricante ou de um órgão como o Procon), para não marcar recall à toa.
- **Mais > Novidades**: de início, só Eletrônicos. A lista mostra só os itens das categorias marcadas.
- **Limpar novidades** (com confirmação): apaga o que foi encontrado e as escolhas da IA, para começar do zero.

## 1.21.1

- Um pedido torto (de um programa que não é o navegador) recebe a resposta de erro completa.

## 1.21.0

- **Conversar**: o balão ao lado do microfone abre uma conversa com a IA, em qualquer tela, sobre o que está nela ou outro assunto. A IA vê o item, o cômodo, a busca ou as novidades da tela e o resumo da casa, mas não muda o inventário. Dá para falar a pergunta.
- **Mais > Novidades**: confere as novidades de todos os equipamentos de uma vez. A IA escolhe, nas categorias marcadas, o que faz sentido (sem móveis, panelas, cestos), e o app confere um por um, com o andamento e Parar. O resultado fica guardado; o que já foi conferido na semana fica para a próxima.
- Cota da IA acabada e Home Assistant sem resposta: avisos em português, sem mandar configurar a IA de novo.
- Preencher com IA não troca mais os detalhes, o valor e a quantidade que você já escreveu.
- Tirar uma foto do cômodo que vem antes da capa não troca mais a capa.
- No Editar cômodo, as legendas das fotos ficam alinhadas.
- Abas de Mais com o nome inteiro; no celular estreito, a barra rola para o lado.
- Com uma janela aberta no computador, o fundo escurece inteiro, sem a faixa clara da barra de rolagem.
- Desfazer depois de excluir volta o item com as datas de antes (o GerencIA não recomeça a depreciação). Renomear ou mover um item também não muda a data do valor.
- O número de um item excluído não volta para outro item (o ResolvIA liga tarefas pelo número).
- O app abre mesmo com o inventário, uma versão anterior ou as configurações corrompidos (volta à última versão boa e guarda o arquivo estragado).
- Backups com espaço ou parênteses no nome (como "inventario (1).zip") aparecem na lista; backup com foto estragada dá aviso claro.
- Nome de usuário com acento aparece certo.
- **Mover** agora tem Desfazer: volta o cômodo, a zona e o código.
- Arquivo que não é foto e a 13ª foto de um item avisam, em vez de sumir calados.
- Busca: ao digitar, a ordem mostrada passa para Mais relevantes, como a lista; um link com cômodo que não existe mostra todos.
- Cadastro: trocar o cômodo não leva a zona do cômodo anterior.
- Detalhes compridos (um endereço, por exemplo) quebram a linha na ficha.
- Teclado: Enter cria o cômodo; depois de salvar, o foco volta para Adicionar item. Melhor leitura de tela nas fotos do cômodo.
- Vários erros raros que davam "Erro interno" agora dão um aviso claro.

## 1.20.0

- **Novidades** na ficha do item: a IA de busca procura o que saiu nos últimos 12 meses e o que já foi anunciado sobre o produto (atualizações de firmware ou software, modelo novo, lançamentos, recalls e fim de suporte), cada um com a data e o site da fonte. Boato vem marcado; recall fica em destaque. Com a IA desligada, o botão some.

## 1.19.1

- Relatório no celular estreito (320 px): a tabela cabe na tela, sem a página encolher.

## 1.19.0

- **Falar sem IA** entende valor por extenso: "dois mil reais", "três mil", "mil e duzentos reais" viram o valor do item. Quantidade por extenso ("duas luminárias") continua no nome. "Cafeteira por 499 reais" e "abajur que custou 2 mil" ficam só Cafeteira e Abajur.
- Valor digitado como "1.200" é mil e duzentos, como na tela (antes podia virar 1,2).
- Celular estreito (320 px): no cômodo, os botões Adicionar, Catalogar e Editar cabem sem a página encolher; no Editar cômodo, os botões de cada foto descem para baixo da legenda.
- Importar em Mais: ao terminar, abre o Início.
- Mais > Integrações aberta direto: o Falar não fica mais em "Verificando…".
- Adicionar vários itens de uma vez (Catalogar, Falar) e salvar Integrações: se algo está errado, nada fica pela metade.
- Testes automáticos de tudo (servidor, integração com o Home Assistant e as telas), rodando a cada mudança no GitHub.

## 1.18.1

- Catalogar foto com IA: o aviso "Parece já cadastrado" com um nome comprido quebra em duas linhas dentro do selo, em vez de passar por cima da borda.

## 1.18.0

- **Tirar foto** no app do Home Assistant para Android, como no ResolvIA: abre a câmera do próprio InventarIA, em tela cheia, com lanterna quando o celular tem. No cadastro do item e nas fotos do cômodo dá para tirar várias e tocar em Pronto; no Catalogar foto com IA, uma foto já volta para a leitura. No navegador do celular, continua a câmera do aparelho.
- Saiu o aviso "As fotos vêm da galeria: tire antes com a câmera".

## 1.17.0

- **Categorias** em Mais > Opções: renomeie, crie ou exclua as categorias da casa. Cada uma mostra quantos itens tem. Ao excluir, os itens vão para Outros, que não pode ser excluída.
- As categorias ficam no inventário: entram no backup, na exportação (JSON e planilha) e nas versões, valem para todos os aparelhos, e a IA passa a usar as novas ao ler fotos, ouvir e buscar na internet. O GerencIA e o ResolvIA recebem os nomes da casa.

## 1.16.0

- **Valores para o GerencIA**: a lista de itens para os outros apps (`/api/integracao/itens`, com a chave de `share/inventario`) agora traz também o valor de cada item e a data desse valor, e os nomes das categorias. O GerencIA soma os bens no patrimônio e deprecia por categoria a partir dessa data.
- O app guarda quando o valor de um item mudou (antes, só quando o item mudou).

## 1.15.0

- **Itens para os outros apps**: além dos cômodos, o ResolvIA (2.29.0 ou mais novo) pode ligar uma tarefa a um item daqui (um equipamento, um móvel…). A leitura é só da lista de itens (nome, cômodo, zona e categoria), em `/api/integracao/itens`, com a mesma chave de `share/inventario`.

## 1.14.0

- **Cômodos para os outros apps da família**: o ResolvIA pode ligar uma pendência a um cômodo daqui. O InventarIA grava `share/inventario/integracao.json` com o endereço dele na rede interna dos apps e uma chave (como o GerencIA), e responde só a leitura dos cômodos em `/api/integracao/comodos`, com essa chave. Nada mais fica aberto: a tela continua só pelo Home Assistant.

## 1.13.5

- Em Mais, os botões e as listas de escolha têm o mesmo tamanho e ficam alinhados: à esquerda no celular, à direita no computador.

## 1.13.4

- Menos texto: saíram as explicações do óbvio e os porquês que sobravam pelo app, como "o microfone aparece no alto de todas as telas", "toque na que mais parece com o seu item" e "você confere antes de salvar". Ficou só o que ajuda a decidir ou a resolver um problema.
- Os botões de Mais têm todos o mesmo tamanho, inclusive Verificar de novo, em Integrações, e Restaurar, nos backups.

## 1.13.3

- A busca do Início subiu para cima de Mais valioso: no celular, logo abaixo da etiqueta; no computador, no alto da coluna ao lado da etiqueta, com a largura da lista.

## 1.13.2

- Com **Usar IA** desligada, o painel do Falar mostra **Pronto para ouvir, sem IA** e explica que o próprio app separa os itens pelas vírgulas, sem chamar a IA. A descrição de Usar IA também diz que o Falar continua sem IA.

## 1.13.1

- Os botões das seções de Mais têm todos a mesma largura: Baixar CSV, Baixar JSON, Baixar ZIP, Abrir relatório, Criar backup, Escolher arquivo e Ver versões.

## 1.13.0

- **Falar** com escolha da fala para texto, como a escolha da IA para ler fotos: em Mais > Integrações > Falar, **Fala para texto** começa em **Padrão do Home Assistant** (a do assistente de voz preferido) e lista as que o Home Assistant tem (Home Assistant Cloud, Google AI, Whisper e outras). O app usa o português que cada uma aceita.
- O painel do Falar agora diz quem transcreve de fato. Antes mostrava o nome do assistente de voz (por exemplo, "Gemini"), o que parecia que o Falar estava preso a ele.
- Se a fala para texto escolhida sair do Home Assistant, o app volta para o padrão e avisa no painel.

## 1.12.1

- Com **Usar IA** desligada, nada do Buscar na internet passa: se a IA for desligada no meio de uma busca, as fotos e os dados do produto que ela achou não chegam ao item. O resto já respeitava a opção: sem IA, o botão Buscar na internet some da ficha e do editor, o app não chama a IA, e o Falar separa os itens pelas vírgulas.

## 1.12.0

- **Buscar na internet** traz também os dados do produto, na mesma chamada da IA (sem gastar outra): nome com marca e modelo, detalhes, categoria e valor estimado. A janela mostra o que vai para o item, já marcado em **Preencher também**; dá para desmarcar e ficar só com a foto.
- Os dados só preenchem o que está vazio. Num item novo, o nome também vem da IA (com Desfazer no aviso); num item que já existe, o nome e um valor já dado não mudam.
- **Usar só os dados, sem foto**, para quando nenhuma foto serve. Se a busca não acha fotos, os dados aparecem do mesmo jeito.
- A busca considera a quantidade do item para o valor.

## 1.11.0

- **Arrastar para o lado** troca de aba no celular, como no ResolvIA e no CronologIA: Início ⇄ Buscar ⇄ Cômodos ⇄ Mais, com a tela nova entrando pelo lado. Dentro de um cômodo, arrastar para a direita volta para Cômodos; no relatório, volta para Mais. Não vale começando na borda da tela (é o Voltar do celular), num campo, na fileira de fotos que rola para o lado ou com uma janela aberta.

## 1.10.2

- O **ícone do app** ao lado do nome, no alto da tela e na barra lateral do computador, como no ResolvIA e no CronologIA: a etiqueta com R$ e o fio, na cor escolhida em Aparência.

## 1.10.1

- **Sensores no Home Assistant**, em Mais > Integrações, agora são uma opção e vêm **desligados**. Ligada, o app cria o `sensor.inventaria_ia_hoje` (chamadas de IA de hoje). Desligada, o app não cria sensores e tira na hora o que já existia, inclusive o que as versões 1.9 e 1.10 criaram sem perguntar.

## 1.10.0

- **Falar**, como no ResolvIA e no CronologIA: o microfone no alto da tela, à direita (e em **Adicionar > Falar os itens**). Fale os itens e quanto valem; o Home Assistant transcreve com a fala para texto do Assist (Configurações > Assistentes de voz; com o Home Assistant Cloud já vem pronta) e a IA separa os itens com nome, categoria, quantidade e valor, para você conferir e adicionar. O valor que você falar vale mais que a estimativa. Dentro de um cômodo, os itens vão para ele. Sem IA, o app separa pelas vírgulas e pelo "e". Até 2 minutos por vez.
- **Mais > Integrações > Falar** mostra se o microfone está pronto e qual fala para texto ele usa. O Uso da IA conta também o Falar.
- **Versões anteriores**, como no ResolvIA: o botão **Ver versões** abre a lista, com a data, quantos itens cada versão tem e por que ela foi guardada (automática, antes de importar ou antes de restaurar), e o **Restaurar** de cada uma.
- O **Adicionar** não tem mais **Novo cômodo**: ele fica na aba Cômodos.

## 1.9.1

- No computador, abrir pelo menu uma tela que tem busca já deixa o cursor nela, pronto para digitar: Buscar, a busca do Início e o filtro do cômodo. No Início, é só começar a digitar para buscar. Ao abrir o app e no celular, nada muda.
- Com o cursor na busca vazia do Início, "/" continua abrindo o Buscar.

## 1.9.0

- **Uso da IA**, em Mais > Integrações, como no EconomIA: chamadas de hoje, dos últimos 7 dias e do mês, com tokens estimados; gráfico dos 7 dias (toque numa barra para ver o dia); tipo de uso (Preencher com IA, Catalogar foto, Buscar foto na internet); erros e cota excedida; e as últimas chamadas, com a IA, o tempo e os tokens.
- Sensor **sensor.inventaria_ia_hoje** no Home Assistant, com as chamadas de hoje e os detalhes nos atributos, para painel e automação.
- Atalho para o painel de consumo do provedor (Google Cloud Console, OpenAI ou Claude Console).

## 1.8.1

- Nova aba **Opções** em Mais, com **Usar zonas** (que saiu de Aparência). Aparência fica só com o tema e a cor do app.
- As abas de Mais acompanham o tamanho do nome, e em celular estreito a letra diminui um pouco para as quatro caberem inteiras.
- Versões anteriores: o app fica só com as 3 cópias automáticas mais recentes (antes eram 60). As mais antigas são apagadas quando o app inicia.

## 1.8.0

- **Usar IA**, em Mais > Integrações: desligada, o app esconde tudo o que usa IA (Catalogar foto com IA, Preencher com IA e Buscar na internet). Vem ligada.
- **Zonas** agora são opcionais e vêm desligadas. Ligue em Mais > Aparência para ter o campo Zona no cadastro, a zona na ficha, na busca e no relatório, e os itens de cada cômodo separados por zona. Desligadas, o cômodo mostra a lista na ordem dos códigos, e as zonas já gravadas continuam guardadas.
- Aparência com ícones nos títulos (Tema, Cor do app e Zonas) e nos botões do tema (Automático, Claro e Escuro).
- O valor do item é o que você quiser: saíram os textos de "valor de mercado de usado" do cadastro, do relatório e do Catalogar foto com IA.
- Visualizador de fotos: a foto não cobre mais o nome e o valor dos itens logo abaixo, e uma foto grande não empurra mais os botões de baixar e fechar para fora da tela.

## 1.7.4

- Ícones também nas quatro linhas abaixo da etiqueta do Início: Mais valioso, Maior cômodo, Último cadastro e Fotos, no mesmo quadradinho dos títulos.

## 1.7.3

- Ícones também nos títulos de Mais: Exportar, Backup na pasta share, Importar, Versões anteriores, Onde ficam os dados e IA do Home Assistant.
- A IA para buscar fotos na internet segue o mesmo padrão da IA para ler fotos: começa em **Padrão do Home Assistant** (a IA preferida definida lá), seguida das tarefas de IA e dos assistentes de conversa. A opção "A mesma de ler fotos" saiu.

## 1.7.2

- Ícones nos títulos do Início (Cômodos, Categorias, Mais valiosos e Cadastrados recentemente), num quadradinho no tom da cor do app.

## 1.7.1

- Exportar foi para dentro da aba Dados, como no CronologIA e no ResolvIA. Mais fica com três abas: Dados (abre primeiro, com Exportar no alto), Integrações e Aparência.

## 1.7.0

- Mais organizado em abas, como no CronologIA e no ResolvIA: **Exportar**, **Integrações**, **Dados** e **Aparência**. As abas ficam presas no alto ao rolar a página, e trocar de aba não enche o histórico: Voltar sai de Mais.
- A página "Dados e ajustes" passou a se chamar Mais, como a aba do celular, e a versão do app fica no rodapé.
- No tema escuro, a opção marcada (do tema e das abas) fica mais clara que o fundo, para dar para ver qual está ligada.

## 1.6.0

- Buscar foto na internet: num item sem foto, ou no editor do item, a IA do Home Assistant (com a busca na web ligada) procura o produto no fabricante e nas lojas, e o app mostra as fotos encontradas para você escolher. A foto fica marcada como ilustrativa, com o site de onde veio, na ficha do item e no relatório.
- Em Dados e ajustes, a seção agora se chama IA do Home Assistant e tem a escolha da IA para buscar fotos na internet (tarefa de IA ou assistente de conversa).
- O botão Adicionar fica inteiro dentro da barra de baixo.

## 1.5.0

- Nova aba **Cômodos** na barra de baixo, ao lado de Adicionar: todos os cômodos com foto, número de itens e valor. Toque num cômodo para abrir. Em **Organizar**, as setas mudam a ordem e o lápis edita nome, código e fotos. A lista de cômodos saiu de Dados e ajustes.
- Topo das telas como nos outros apps da casa: o nome InventarIA, com "IA" na cor do app, "Olá" com o nome do usuário do Home Assistant e o título grande da tela.
- Barra de baixo com 5 abas e o Adicionar no meio; o ícone da aba aberta fica na cor do app.
- Dentro de um cômodo, "Cômodos" no topo volta para a lista.
- O fio da etiqueta da tela inicial balança preso ao ilhós.

## 1.4.0

- Cor do app: em **Dados e ajustes > Aparência** (aba **Mais** no celular), escolha entre amarelo (o padrão), laranja, coral, rosa, lilás, azul, turquesa, verde, kraft e cinza. A cor muda a etiqueta, os botões principais e os destaques, e o texto continua legível em todas elas. Cada aparelho guarda a sua escolha.
- Os avisos continuam amarelos, qualquer que seja a cor escolhida.

## 1.3.0

- Importar backup dividido em partes (para celulares que não baixam arquivos grandes): no navegador dá para escolher todas as partes de uma vez; no app do Home Assistant, uma de cada vez. Partes só com fotos acrescentam as fotos sem mexer nos itens.
- Enquanto a foto grande não chega, o app mostra a miniatura.
- No app do Home Assistant para Android: a escolha de fotos pela galeria voltou a funcionar (um arquivo por vez) e o botão "Tirar foto", que lá abria a galeria, deu lugar a "Escolher foto".
- Fotos em HEIC mostram uma mensagem explicando como resolver, em vez de não fazer nada.
- Avisos e erros agora aparecem também com uma janela aberta (antes ficavam escondidos atrás do editor).
- Corrige o alinhamento dos campos Quantidade e Valor no editor.

## 1.2.0

- Novo nome: InventarIA.
- Corrige a leitura do texto da etiqueta amarela na tela de boas-vindas no modo escuro (o texto ficava claro sobre o amarelo).

## 1.1.0

- Importar backup `.zip` (com fotos) ou `.json` direto pelo app, inclusive pelo celular: o arquivo vai em partes, com barra de progresso, e dá para cancelar.
- Tela de boas-vindas quando o inventário está vazio, com "Importar backup" e "Começar do zero".
- A restauração encontra o `inventario.json` em qualquer pasta do `.zip`.
- Antes de importar, o app guarda uma cópia do inventário atual (quando existe um).

## 1.0.0

- Primeira versão: cômodos, zonas e itens com fotos e valores.
- Início com patrimônio total, cômodos, categorias, itens mais valiosos e cadastros recentes.
- Busca com filtros por cômodo e categoria e ordenação.
- Cadastro e edição de itens com várias fotos (câmera, galeria, arrastar ou colar).
- Leitura de fotos por IA pela ação `ai_task.generate_data` do Home Assistant: preencher um item ou catalogar vários itens de uma foto.
- Relatório para seguro (imprimir ou salvar em PDF).
- Exportação em CSV, JSON e ZIP com fotos; backup e restauração na pasta `share/inventario`; versões automáticas.
- Tema claro e escuro.
