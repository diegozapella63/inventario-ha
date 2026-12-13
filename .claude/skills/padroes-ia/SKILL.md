---
name: padroes-ia
description: Padrões de IA e da ligação entre os apps da família do Diego. Use antes de mexer na IA (Usar IA, Conversa, Falar, Memória da IA, Uso da IA, perguntas prontas), nas ferramentas do CorrerIA e do MCP, no integracao.json ou correria.json, nos avisos no celular, nos sensores do Home Assistant, em tokens e chaves, ou num arquivo que é igual em vários apps (tools/iguais.py).
---

# Padrões de IA e dos apps juntos

Quem manda é o `PADROES.md` na raiz do repositório (igual nos 8; da pasta de cima, `resolvia-ha/PADROES.md`). O
contrato do CorrerIA com os outros apps está no `CONTRATO.md` do CorrerIA (`CorrerIA-ha/CONTRATO.md`); o que cada app grava
para os outros, em **Como os apps conversam** do `AGENTS.md` de cada um.

## Como ler sem gastar

Ache a linha com `grep -n -F "**Conversa**" PADROES.md` e leia só a seção (`sed -n 'A,Bp'` ou o Read com offset e
limit). Um hook barra a leitura do arquivo inteiro.

| Assunto | Procure no PADROES.md |
|---|---|
| Usar IA, a IA de cada uso, a guarda | `## IA` |
| Memória da IA | `**Memória da IA**` |
| Conversa (lateral, perguntas prontas, clipe, Ctrl+V, Enter) | `**Conversa**` |
| Falar | `**Falar**` |
| Uso da IA | `**Uso da IA**` |
| integracao.json, CorrerIA, Adicionar pelo CorrerIA | `## Os apps conversam`, `**CorrerIA**` |
| Avisos no celular | `**Pessoas, não aparelhos**` |
| Sensores do Home Assistant | `**Sensores**` |
| Tokens, chaves, senhas | `## Dados e segredos` |
| Arquivos iguais entre os apps | `## Arquivos iguais` |

## As regras curtas

Estão em `.claude/rules/padroes-ia.md`: carregam sozinhas quando um arquivo desta área é aberto. Se ainda não vieram, leia esse arquivo (é curto).

Tela: a skill `padroes-tela`. Ao terminar: a skill `fechar-versao`.
