---
name: padroes-tela
description: Padrões de interface da família de apps do Diego (ResolvIA, CronologIA, MemorIA, GerencIA, InventarIA, EconomIA, OdisseIA, CorrerIA). Use antes de criar ou mudar tela, janela, botão, campo, busca, lista, aba, menu, Configurações, aba Dados, relatório, PDF, gráfico ou texto da interface; e quando o dono pedir "igual aos outros apps", "no padrão", "vale para todos" ou mandar um print de tela.
---

# Padrões de tela

Quem manda é o `PADROES.md` na raiz do repositório (igual nos 8; da pasta de cima, `resolvia-ha/PADROES.md`). Aqui
está onde procurar e o resumo das regras que mais escapam. O que vale só neste app: `AGENTS.md`; como foi feito: `HISTORICO.md`.

## Como ler sem gastar

1. Ache o assunto na tabela, a linha com `grep -n -F "**Abas**" PADROES.md` e leia só a seção (`sed -n '272,280p'`
   ou o Read com offset e limit). Um hook barra a leitura do arquivo inteiro.
2. Veja como este app já faz: `grep -n` no código e no `HISTORICO.md` pelo nome da tela ou da função.
3. "Igual ao ResolvIA", "como no OdisseIA": abra o código desse app e faça igual (textos, botões, ordem, comportamento).
4. Regra nova que o dono pede para todos: entra no `PADROES.md`, é feita em todos os apps e o arquivo vai para os 8.

## Onde está cada assunto no PADROES.md

| Assunto | Procure por |
|---|---|
| Barra de baixo, celular e computador, Tela cheia, duas colunas | `**Navegação**`, `**Tela grande**`, `**A largura toda**`, `**Janelas largas**` |
| O alto das telas (ícone, olá, Conversa, Falar) | `**O alto das telas**` |
| Adicionar | `**O Adicionar sabe onde está**`, `**Adicionar e abrir outro**`, `**Nova coisa no fim da lista**` |
| Mais, Sobre, Configurações, Integrações, Aparência | `**Mais**`, `**Sobre**`, `**Configurações**`, `**Integrações**`, `**Aparência**` |
| Dados (exportar, backup, importar, versões, começar do zero) | `**A aba Dados**`, `## Dados e segredos` |
| Voltar do celular, ir para o começo, aba nova | `O Voltar do celular fecha`, `**Ir para o começo**`, `**Aba nova pela barra lateral**` |
| Teclado, Tab, setas, foco | `**Nada abre o teclado sozinho**`, `**Teclado no computador**`, `**O contorno do foco só com o teclado**` |
| Cartões, linhas, espaçamentos | `**Seções e ícones**`, `**Espaçamentos**`, `**Itens dentro de um campo**` |
| Abas | `**Abas**` |
| Botões (cores, ícone, texto cortado, apagar) | `**Campos e botões**`, `**A cor só no que importa**`, `**Nova e Adicionar em laranja**`, `**O texto de um botão nunca é cortado**`, `**Apagar sempre em vermelho**`, `**O botão que põe também tira**`, `**Passar o mouse não pinta nada**`, `**Rolagem fina**` |
| Campos e escolhas | `**Campo obrigatório**`, `**Escolhas em botões**`, `**Caixas de seleção no visual do app**`, `**Embaixo de uma chave**`, `**O texto de cima diz para que serve**`, `**Linha que abre e tem chave**` |
| Janelas (salvar, descartar, fechar) | `**Mudanças sem salvar**`, `**Adicionar e abrir outro**` |
| Listas: filtros, Agrupar por, Selecionar, ordem | `**O alto das listas**`, `**Agrupar por**`, `**Selecionar**`, `**Mudar a ordem é arrastar e soltar**`, `**Inativos no fim, recolhidos**`, `**Categorias com cor**` |
| Buscas | `**Busca rápida**`, `**O X no fim de toda busca**`, `**Toda busca igual**` |
| Abrir tudo e Fechar tudo, setas | `**Abrir tudo e Fechar tudo**`, `**Setas**` |
| Resumos e contagens | `**Os números do resumo**`, `**Quantos de quantos**` |
| Opções ligadas e desligadas | `**De início, o básico**`, `**Opção desligada some de tudo**` |
| Fotos | `**Fotos**` |
| Textos e nomes | `**Textos**`, `**Menos é mais**`, `**Os mesmos nomes em todos os apps**`, `**Como escrever**` |
| Relatórios, PDF, gráficos | `**Relatórios**`, `**O relatório é uma tela do app**`, `**Mostrar itens**`, `**Trocar o filtro não pisca**` |

IA, Conversa, Falar, CorrerIA e o que um app grava para outro: a skill `padroes-ia`.

## As regras curtas

Estão em `.claude/rules/padroes-tela.md`: carregam sozinhas quando um arquivo desta área é aberto. Se ainda não vieram, leia esse arquivo (é curto).

Ao terminar: a skill `fechar-versao`.
