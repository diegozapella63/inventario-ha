"""Ferramentas do InventarIA para o CorrerIA (o WhatsApp e qualquer IA com MCP): ler o inventário e gravar
(cadastrar, editar, mover e apagar itens; criar cômodo). O CorrerIA lista (GET /api/integracao/ferramentas) e chama uma
(POST {nome, argumentos, pessoa, cliente}); aqui ficam a lista e as regras, e as gravações passam pelas mesmas funções da
tela (o Store do server.py: o número do item no cômodo, a data do valor, as versões automáticas). A tela vê a mudança pelo
/api/rev, como quando outro aparelho muda algo. Nada de fotos, backups, configurações ou chaves. Só biblioteca padrão.

Cada ferramenta: {nome, titulo, descricao, entrada (JSON Schema), grava, apaga}. chamar() recebe o próprio server.py
(srv), para não importar o servidor daqui, e devolve o texto para a IA; um argumento ruim levanta ErroFerramenta (400)."""
from __future__ import annotations

import base64
import os
import json
import re
from datetime import date, timedelta

MAX_LISTA = 200   # itens numa busca
PADRAO_LISTA = 50
MAX_LOTE = 30     # itens num cadastro
# 1.160.0 (o dono, com 4 fotos de 4 coisas: "Mandei 4 fotos como raios ele só fez um cadastro?"): as fotos de um item pelos
# números, na ordem em que vieram na mensagem
_FOTOS_NUM = {"type": "array", "maxItems": 6, "items": {"type": "integer", "minimum": 1, "maximum": 6},
              "description": "Quais fotos da mensagem são deste item, pelos números (1 é a primeira), como [2] ou [1, 3]. Sem ele: todas."}
MAX_MOVER = 60    # itens numa mudança de cômodo
MAX_RESUMO = 10   # os mais valiosos e os últimos cadastrados no resumo


class ErroFerramenta(ValueError):
    pass


# ---------------------------------------------------------------- a lista

def _obj(props, obrig=()):
    return {"type": "object", "properties": props, "required": list(obrig), "additionalProperties": False}


_ID = {"type": "string", "description": "O id do item (ex.: sal-003) ou o código que aparece na tela (ex.: SAL-003)."}
_COMODO = {"type": "string", "description": "O id, o código (ex.: SAL) ou o nome do cômodo; Bens para o que fica fora de casa."}
_IDS_CONF = {"type": "array", "items": {"type": "string"}, "description": "Os ids ou os códigos dos itens deste cômodo."}
_CATEGORIA = {"type": "string", "description": "O id ou o nome da categoria (veja inventario_resumo). Padrão: Outros."}
_VALOR = {"type": "number", "minimum": 0, "description": "Em reais: o valor de todas as unidades juntas."}
_QTD = {"type": "string", "description": "Ex.: 1, 2 ou 3 pares. Padrão: 1."}
# 1.82.0: um consumível não tem quantidade nem valor: tem a duração estimada
_DURACAO = {"type": "integer", "minimum": 0, "maximum": 3650,
            "description": "Só num consumível: quantos dias uma embalagem costuma durar (os atalhos da tela: 7, 15, 30, 90, 180, 365). 0 tira."}
_ZONA = {"type": "string", "description": "Parte do cômodo, como Estante ou Rack da TV (só com as zonas ligadas)."}
_DETALHES = {"type": "string", "description": "Marca, modelo, cor, tamanho e estado."}
_OBS = {"type": "string", "description": "Algo para lembrar sobre o item (até 200 caracteres)."}
_ITEM = {"type": "string", "description": "O id do item (sal-003) ou o código (SAL-003)."}
_FIPE = {"type": "string", "description": "Só num veículo (um bem do tipo Veículos): o código da Tabela FIPE e o ano-modelo, como «005340-6 2014» (vazio tira)."}
_GARANTIA = {"type": "string", "description": "Garantia até: a data em que a garantia acaba, AAAA-MM-DD (num item da casa ou num bem; vazio tira)."}
_PILHA = {"type": "string", "description": "A pilha ou a bateria que o item usa e quantas, como «CR2032», «2 AA» ou «Recarregável» (vazio tira). Não vale num consumível."}
_USADO = {"type": "string", "description": "Só num consumível, com Consumíveis por cômodo ligado (opcoes.consumiveis_por_comodo no resumo): "
                                           "o id ou o nome do cômodo onde é usado; mais de um, separados por ponto e vírgula (Cozinha; Lavanderia). Vazio tira."}
# 1.226.0, IN-R46: a validade e o lote da embalagem
_VALIDADE = {"type": "string", "description": "Só num consumível: a validade escrita na embalagem, AAAA-MM-DD (vazio tira)."}
_LOTE = {"type": "string", "description": "Só num consumível: o lote escrito na embalagem (vazio tira)."}

# O Vencimento por semana (o dono, no Agrupar por Vencimento dos Consumíveis: "ao agrupar por data ter a opção Essa Semana e Semana que vem"): os
# grupos do Vencimento da tela (o VENCE e o venceGrupo do app.js), pelo Dura até ou pela validade, o que vem antes (1.226.0: o
# fim_de do server.py); a semana vai de segunda a domingo
VENCE = (("acabou", "Já acabou"), ("esta_semana", "Esta semana"), ("semana_que_vem", "Semana que vem"), ("este_mes", "Este mês"),
         ("mes_que_vem", "Mês que vem"), ("depois", "Depois"), ("sem_duracao", "Sem duração"))


# 1.223.0, IN-R03, o que falta preencher: o Falta dos Filtros da tela Itens (o FALTA e o temNota do app.js, com a mesma conta).
# O app não guarda o que é cada anexo: a nota se conhece pelo nome do arquivo, e um nome que não diz nada vale como nota
FALTA = ("foto", "valor", "nota")
D_NOTA = r"\b(?:nota fiscal|cupom fiscal|nfc?-?e)\b"  # nos detalhes: o que a leitura de uma nota escreve (e o que escrevia antes)
E_NOTA = re.compile(r"\b(nota[a-z]*|nf[ce]{0,2}\d*|danfe\d*|cupo[mn]s?|recibos?|faturas?|comprovantes?|invoice)\b")
E_OUTRO = re.compile(r"\b(garantia|manual|manuais|certificado|seguro|apolice|etiqueta|contrato|escritura|laudo|guia)\b")


def notas_de(srv, it) -> list:
    """Os anexos do item que são nota (1.225.0: os que entram no Relatório para o seguro; o notasDe do app.js)."""
    anexos = [(x, re.sub(r"[^a-z0-9]+", " ", srv.fold(x.get("nome") or ""))) for x in it.get("anexos") or [] if isinstance(x, dict)]
    return [x for x, n in anexos if E_NOTA.search(n) or not E_OUTRO.search(n)]


def tem_nota(srv, it) -> bool:
    """O item tem a nota fiscal: veio da leitura de uma (os detalhes dizem) ou tem o anexo dela."""
    return bool(re.search(D_NOTA, re.sub("sem (?:a |o )?" + D_NOTA, "", srv.fold(it.get("details") or ""))) or notas_de(srv, it))


def falta_no(srv, it) -> set:
    """O que falta preencher num item da casa."""
    return {k for k, tem in (("foto", it.get("photos")), ("valor", _bruto(srv, it, None) > 0), ("nota", tem_nota(srv, it))) if not tem}


def vence_grupo(fim, hoje) -> str:
    """O grupo do Vencimento de um consumível que dura ou vale até fim (AAAA-MM-DD; vazio: sem duração), contado de hoje: o que já
    passou, esta semana (até o domingo, com o de hoje), a semana que vem, o resto do mês, o mês que vem e depois."""
    if not fim:
        return "sem_duracao"
    d = date.fromisoformat(fim)
    if d < hoje:
        return "acabou"
    domingo = hoje + timedelta(days=6 - hoje.weekday())
    if d <= domingo:
        return "esta_semana"
    if d <= domingo + timedelta(days=7):
        return "semana_que_vem"
    if (d.year, d.month) == (hoje.year, hoje.month):
        return "este_mes"
    prox = (hoje.replace(day=1) + timedelta(days=32)).replace(day=1)
    return "mes_que_vem" if (d.year, d.month) == (prox.year, prox.month) else "depois"


# 1.179.5 (o dono: «Revisar se as configurações de cada app ativam e desativam tudo relacionado a ela em todos os apps»;
# depois da revisão: «Sim, todos»): as descrições que dependem das chaves daqui. Com tudo ligado (TODOS), o texto de sempre
# (o da lista sem o servidor); com uma chave desligada, sem o que ela liga, como o toolList(on) do ResolvIA.
TODOS = {k: True for k in ("ia", "areas", "bens", "consumiveis", "patrimonio", "novidades", "zonas", "garantia", "consumiveis_por_comodo",
                           "agora", "resolvia", "gerencia", "apps", "pc", "valor_hoje", "anexos", "indicadores", "recalls", "mercado", "aparelhos")}


def _e(partes) -> str:
    """["a", "b", "c"] -> "a, b e c"."""
    return ", ".join(partes[:-1]) + (" e " if len(partes) > 1 else "") + partes[-1] if partes else ""


def _d_resumo(on) -> str:
    return ("Visão geral: o total, "
            + ("os cômodos (id, código, quantos itens e quanto valem" + ("; com as zonas ligadas, as zonas" if on["zonas"] else "") + "), " if on["areas"] else "")
            + ("os bens (casa, terreno, carro), " if on["bens"] else "")
            + ("os consumíveis (o que se gasta: pasta térmica, creme de massagem; sem quantidade e sem valor, com a duração "
               "estimada e as categorias deles, categorias_consumiveis), " if on["consumiveis"] else "")
            + "as categorias (id e nome), os itens mais valiosos e os últimos cadastrados. Comece por aqui: os ids servem nas outras ferramentas.")


def _d_agora(on) -> str:
    o_que = _e([x for x, tem in (("os consumíveis que acabaram, venceram, acabam ou vencem nesta semana (com na_lista, os que já estão na lista de compras do EconomIA)", on["consumiveis"]),
                                 ("as garantias que acabam nos próximos 30 dias", on["garantia"]),
                                 ("as notas fiscais lidas que ainda não foram lançadas (notas_por_lancar diz quantas são)", on["areas"] or on["consumiveis"]),
                                 ("as novidades dos equipamentos e dos apps que ninguém leu ainda (novidades_para_ler diz quantas são)", on["ia"] and on["novidades"])) if tem])
    return f"Em poucas linhas, o que precisa de atenção agora: {o_que}, os mais urgentes primeiro. Para os detalhes, use inventario_buscar_itens" \
        + (" e inventario_novidades." if on["ia"] and on["novidades"] else ".")


def _d_indicadores(on) -> str:
    """1.181.0: a fonte das análises do CorrerIA; só o que está ligado."""
    o_que = _e([x for x, k in (("os consumíveis que já acabaram e os que acabam nos próximos 14 dias, quantos foram comprados este "
                                "mês (contra a média), os amados e os odiados (e os odiados ainda em uso)", "consumiveis"),
                               ("as garantias que acabam nos próximos 30 e 90 dias", "garantia"),
                               ("os itens da casa de R$ 1 mil ou mais sem foto", "areas"),
                               ("o valor dos bens hoje e quanto eles perdem nos próximos 12 meses (a depreciação do GerencIA)", "valor_hoje"),
                               ("os itens com recall aberto (recalls, a conferência de recall pela busca com fonte)", "recalls"))
                if on[k]])
    return ("A fonte para os pedidos de análise, «como estamos», «o que piorou» e «o que melhorou» no inventário da casa, sem IA, "
            f"em JSON: os números que importam agora, cada um com o sinal (ruim, bom ou neutro): {o_que}; o mensal (os mesmos "
            "números nos últimos 12 meses; o de agora com parcial). Com graficos: true, também os números de cada gráfico da tela Gráficos, com a "
            "frase de cada um, para escrever a análise.")


def _d_buscar(on) -> str:
    z, c = on["zonas"], on["consumiveis"]
    return ("Busca itens por texto (todas as palavras, sem ligar para acentos, no nome, nos detalhes, na observação, no "
            "código, no cômodo, na categoria" + (" e na zona), cômodo, zona," if z else "), cômodo,") + " categoria e faixa de valor. "
            "Devolve quantos achou, a soma dos valores e os itens (id, código, nome, cômodo, " + ("zona, " if z else "") + "categoria, quantidade, valor"
            + ("; num consumível, no lugar da quantidade e do valor, quanto dura, até quando (dura_ate), a validade e para que serve" if c else "") + "). Sem filtros, todos."
            + (" Com acaba_em_dias, só os consumíveis que acabam ou vencem até daqui a N dias (os que já acabaram também), primeiro os que acabam antes; "
               "com vencimento, só os de um grupo (esta semana, semana que vem, este mês…); com acaba_de e acaba_ate, os de um período qualquer. Para achar pelo uso "
               "(o que temos para massagem?), busque só o começo da palavra do uso (massag acha massagem e massageador): ele vale no "
               "nome e nos detalhes, onde fica o que é e para que serve." if c else ""))


def _d_cadastrar(on) -> str:
    onde = [x for x, k in (("num cômodo", "areas"), ("em Bens: casa, terreno, carro", "bens"),
                           ("em Consumíveis: o que se gasta e se compra de novo, como pasta térmica e creme de massagem", "consumiveis")) if on[k]]
    return ("Cadastra um ou mais itens " + onde[0] + (" (ou " + "; ou ".join(onde[1:]) + ")" if len(onde) > 1 else "") + ". Cada item ganha o próximo código"
            + (" do cômodo (ex.: SAL-013)" if on["areas"] else "") + "."
            + (" Valor: o de todas as unidades juntas; sem valor, fica 0." if on["patrimonio"] else "")
            + (" Um consumível não tem valor nem quantidade: mande duracao_dias (quanto costuma durar), a categoria dos consumíveis (categorias_consumiveis do "
               "resumo) e, em detalhes, o que é e para que serve; a validade e o lote, se a embalagem mostra." if on["consumiveis"] else "")
            + " Com uma foto que a pessoa mandou na conversa, use cadastrar_por_foto.")


def _d_editar(on) -> str:
    z = on["zonas"]
    return ("Muda um item (só o que vier): nome, valor, quantidade, categoria, " + ("zona, " if z else "") + "detalhes ou observação"
            + ("; num consumível, duracao_dias, validade e lote no lugar do valor e da quantidade" if on["consumiveis"] else "") + ". Texto vazio "
            "apaga " + ("a zona, " if z else "") + "os detalhes ou a observação." + (" Emprestado a alguém: emprestado_para com o nome (vazio: devolvido)." if on["patrimonio"] else "")
            + " Para levar a outro cômodo, use inventario_mover_itens.")


def _d_mover(on) -> str:
    areas = [x for x, k in (("Bens", "bens"), ("Consumíveis", "consumiveis")) if on[k]]
    z = on["zonas"]
    return ("Leva um ou mais itens para outro cômodo" + (" (ou para " + " ou ".join(areas) + ")" if areas else "") + (", ou muda a zona deles" if z else "")
            + ". Num cômodo novo, o item ganha um código novo (o id continua o mesmo)" + (" e fica sem zona, se ela não vier" if z else "") + ".")


def _d_alterar(on) -> str:
    extra = [x for x, k in (("em consumíveis, também " + ("os cômodos onde são usados e " if on["consumiveis_por_comodo"] else "") + "a duração estimada", "consumiveis"),
                            ("em bens, o tipo" + (" e a garantia" if on["garantia"] else ""), "bens")) if on[k]]
    lados = [x for x, k in (("só itens da casa", "areas"), ("só consumíveis", "consumiveis"), ("só bens", "bens")) if on[k]]
    return ("Muda de uma vez a categoria de vários itens" + (" (ou, " + "; ".join(extra) + ")" if extra else "") + ", como o Alterar do Buscar › Selecionar"
            + (" e dos Bens › Selecionar" if on["bens"] else "") + (": todos do mesmo lado (" + ", ".join(lados[:-1]) + " ou " + lados[-1] + ")" if len(lados) > 1 else "")
            + ". Para levar a outro cômodo, use inventario_mover_itens.")


def _d_por_foto(on) -> str:
    return ("Cadastra itens a partir das fotos que a pessoa mandou na conversa (até 6), cada item com a foto dele. Use sempre "
            "que a pessoa manda fotos e pede para cadastrar, adicionar ou pôr no inventário" + (" ou nos consumíveis" if on["consumiveis"] else "") + ". Uma coisa só "
            "(ou a mesma coisa em vários ângulos): sem itens, com todas as fotos no item. Coisas diferentes (uma por foto): "
            "itens, um por coisa, cada um com fotos [o número da foto, na ordem em que vieram], o nome e o valor dele. Sem o "
            "nome, não mande nome: a IA do InventarIA lê a foto (o nome, o que é, a categoria); sem itens e sem o nome, ela lê "
            "cada foto e cadastra um item por coisa diferente."
            + (" Num consumível, comodo \"Consumíveis\" com duracao_dias (6 meses = 180)" + (" e, se for de um cômodo, usado_em" if on["consumiveis_por_comodo"] else "") + "."
               if on["consumiveis"] else ""))


def _d_ver(on) -> str:
    return ("Tudo de um item: nome, código, cômodo, " + ("zona, " if on["zonas"] else "") + "categoria, quantidade, valor (e o de cada unidade), detalhes, "
            "observação, quantas fotos tem, de onde veio, quando e por quem foi cadastrado e alterado, e desde quando vale "
            "o valor." + (" Num consumível arquivado, desde quando e o que entrou no lugar." if on["consumiveis"] else ""))


DESCRICOES = {"resumo": _d_resumo, "agora": _d_agora, "indicadores": _d_indicadores, "buscar_itens": _d_buscar, "cadastrar_itens": _d_cadastrar, "editar_item": _d_editar,
              "mover_itens": _d_mover, "alterar_itens": _d_alterar, "cadastrar_por_foto": _d_por_foto, "ver_item": _d_ver}


FERRAMENTAS = [
    {"nome": "resumo", "titulo": "Resumo do inventário", "grava": False,
     "descricao": _d_resumo(TODOS),
     "entrada": _obj({})},
    {"nome": "agora", "titulo": "O que vale agora", "grava": False,
     "descricao": _d_agora(TODOS),
     "entrada": _obj({})},
    # 1.181.0 (o estudo dos gráficos dos apps: o CorrerIA monta os gráficos da casa e analisa a pedido)
    {"nome": "indicadores", "titulo": "Indicadores e gráficos", "grava": False,
     "descricao": _d_indicadores(TODOS),
     "entrada": _obj({"graficos": {"type": "boolean", "description": "true: junta os números de cada gráfico (para uma análise)."}})},
    {"nome": "buscar_itens", "titulo": "Buscar itens", "grava": False,
     "descricao": _d_buscar(TODOS),
     "entrada": _obj({"texto": {"type": "string", "description": "Palavras ou o código (ex.: SAL-003)."},
                      "comodo": _COMODO, "zona": {"type": "string"}, "categoria": {"type": "string", "description": "O id ou o nome da categoria."},
                      "usado_em": {"type": "string", "description": "Só os consumíveis usados neste cômodo (o id ou o nome; com Consumíveis por cômodo ligado)."},
                      "valor_min": {"type": "number", "minimum": 0}, "valor_max": {"type": "number", "minimum": 0},
                      "sem_foto": {"type": "boolean", "description": "true: só os itens que ainda não têm foto (1.99.0)."},
                      "falta": {"type": "array", "items": {"type": "string", "enum": list(FALTA)}, "minItems": 1,
                                "description": "O que falta preencher (o Falta dos Filtros da tela Itens): só os itens da casa sem foto, sem valor "
                                               "ou sem nota (nem nota fiscal lida nem anexo dela). Com mais de um, os que têm qualquer uma das faltas."},
                      "a_venda": {"type": "boolean", "description": "true: só os itens marcados como À venda (1.115.0)."},
                      "emprestados": {"type": "boolean", "description": "true: só os emprestados, com quem está cada um e desde quando (1.224.0). "
                                                                        "O nome da pessoa também acha pelo texto."},
                      "arquivados": {"type": "boolean", "description": "true: só os consumíveis arquivados (os que foram substituídos ou que a pessoa deixou de usar; 1.157.0)."},
                      "gosto": {"type": "string", "enum": ["amei", "odiei"],
                                "description": "Só os consumíveis amados (amei) ou odiados (odiei), também os arquivados "
                                               "(arquivados false os deixa de fora); cada um traz a categoria e o porquê (1.178.0)."},
                      "garantia_em_dias": {"type": "integer", "minimum": 0, "maximum": 3650,
                                           "description": "Só os itens com a Garantia até que acaba de hoje até daqui a N dias (60 é os próximos dois meses), a que acaba antes primeiro (1.113.0)."},
                      "acaba_em_dias": {"type": "integer", "minimum": 0, "maximum": 3650,
                                        "description": "Só os consumíveis que acabam até daqui a N dias, pelo Dura até ou pela validade, o que vem antes (0: hoje; 7: esta semana). Os que já acabaram entram."},
                      "acaba_de": {"type": "string", "description": "AAAA-MM-DD. Só os consumíveis que acabam deste dia em diante, pelo Dura até ou pela validade (com acaba_ate, um período qualquer; 1.215.0)."},
                      "acaba_ate": {"type": "string", "description": "AAAA-MM-DD. Só os consumíveis que acabam até este dia, com ele (sozinho, os que já acabaram entram)."},
                      "vencimento": {"type": "string", "enum": [k for k, _ in VENCE],
                                     "description": "Só os consumíveis deste grupo do Agrupar por Vencimento da tela, pelo Dura até ou pela validade (a semana vai de "
                                                    "segunda a domingo): acabou, esta_semana (até domingo, com o de hoje), semana_que_vem, este_mes "
                                                    "(o resto do mês), mes_que_vem, depois ou sem_duracao. Cada consumível diz o dele em vencimento."},
                      "ordem": {"type": "string", "enum": ["codigo", "valor", "nome", "recentes", "acaba", "garantia"],
                                "description": "codigo: na ordem dos cômodos (padrão); valor: do maior para o menor; recentes: os últimos cadastrados primeiro; acaba: os consumíveis que acabam antes primeiro (padrão com acaba_em_dias, acaba_de, acaba_ate e vencimento)."},
                      "limite": {"type": "integer", "minimum": 1, "maximum": MAX_LISTA, "description": f"Padrão: {PADRAO_LISTA}."}})},
    # 1.98.0 (o dono: "pode criar ferramenta… o que precisar para melhorarmos o processo"; a Ronda da casa do CorrerIA 1.33.0
    # pergunta pelas novidades): só lê o que o app já conferiu e guardou; não procura na internet nem chama a IA
    {"nome": "novidades", "titulo": "Novidades dos equipamentos", "grava": False,
     "descricao": "As novidades já conferidas dos equipamentos da casa (atualização, lançamento, modelo novo, recall, fim de suporte), "
                  "cada uma com o item, o cômodo, o título, o resumo, a data e a fonte. Só lê o que o app já conferiu e guardou: não "
                  "procura na internet. Filtros: comodo e so_novas (as marcadas Nova: ainda não abertas na tela). conferido_em diz de "
                  "quando são. Só com as Novidades ligadas (opcoes.novidades no resumo).",
     "entrada": _obj({"comodo": _COMODO,
                      "so_novas": {"type": "boolean", "description": "true: só as marcadas Nova (ainda não abertas na tela)."},
                      "limite": {"type": "integer", "minimum": 1, "maximum": 30, "description": "Quantas no máximo (padrão 12)."}})},
    {"nome": "ver_item", "titulo": "Ver item", "grava": False,
     "descricao": _d_ver(TODOS),
     "entrada": _obj({"id": _ID}, ["id"])},
    # 1.93.0: o Digitalizar com IA de várias coisas numa foto, pelo CorrerIA (leitura: fica com as outras leituras)
    # 1.180.0: os anexos de um item (só os nomes); o conteúdo nunca sai por aqui
    {"nome": "anexos", "titulo": "Ver os anexos", "grava": False,
     "descricao": "Os anexos de um item da casa, de um bem ou de um vendido (a nota fiscal, a garantia, o manual, a escritura, o IPVA, "
                  "o seguro, o CRLV, o recibo da venda): só o nome, o tipo, o tamanho e a data de cada um. Não lê o que há nos arquivos "
                  "(a pessoa abre na ficha do item, e o Ler com a IA fica lá).",
     "entrada": _obj({"id": _ID}, ["id"])},
    {"nome": "ler_arquivo", "titulo": "Ler a foto", "grava": False, "anexo": ["image/jpeg", "image/png", "application/pdf"],
     "descricao": "Lê com a IA do InventarIA as fotos que a pessoa acabou de mandar na conversa e devolve as coisas que há em cada "
                  "uma (Foto 1, Foto 2…: o nome, a categoria e o que é cada coisa). Não cadastra nada. Depois, para cadastrar com as "
                  "fotos nos itens, use inventario_cadastrar_por_foto (com itens, um por coisa, cada um com fotos [o número da "
                  "foto]); sem as fotos, inventario_cadastrar_itens.",
     "entrada": _obj({"comodo": {"type": "string", "description": "O cômodo da foto, se a pessoa disse (ajuda a IA)."},
                      "consumiveis": {"type": "boolean", "description": "true quando a foto é de consumíveis (cremes, produtos de limpeza, "
                                      "comida: o que se gasta e se compra de novo): a leitura traz só eles, com a duração estimada, e diz os que já estão cadastrados."},
                      "dica": {"type": "string", "description": "O que a pessoa disse sobre a foto, se disse."}})},
    # 1.103.0 (o dono: "botão para avaliar com a IA… um parecer do consumível, qualidade, etc."): o Avaliar com IA da ficha
    {"nome": "avaliar", "titulo": "Avaliar consumível com IA", "grava": False,
     "descricao": "O parecer da IA do InventarIA sobre um consumível, pelas avaliações na web: a nota de 1 a 5, se vale a pena, os "
                  "pontos fortes e fracos, dicas para render mais, outras opções e o preço de hoje. Devolve o parecer guardado; sem "
                  "ele (ou com nova), avalia agora (demora até um minuto).",
     "entrada": _obj({"id": _ID, "nova": {"type": "boolean", "description": "Avaliar de novo, mesmo com um parecer guardado."}}, ["id"])},
    {"nome": "pareceres", "titulo": "Pareceres dos consumíveis", "grava": False,
     "descricao": "Os consumíveis com o parecer guardado do Avaliar com IA (a nota de 1 a 5, o resumo e quando foi avaliado) e os que "
                  "ainda não têm, como a tela Pesquisas da IA › Pareceres. Só lê o que já foi avaliado: para avaliar um, use avaliar. "
                  "Filtro: so_sem (só os que não têm parecer).",
     "entrada": _obj({"so_sem": {"type": "boolean", "description": "true: só os consumíveis sem parecer."}})},
    # 1.111.0 (o dono, às ferramentas que faltavam: "pode colocar todas"): os Recursos e o Avaliar vários das Pesquisas da IA
    {"nome": "recursos", "titulo": "Recursos dos eletrônicos", "grava": False,
     "descricao": "Os recursos já guardados dos eletrônicos (o que o aparelho faz e pouca gente usa: modos, atalhos, funções), como a "
                  "tela Pesquisas da IA › Recursos, e os que ainda não têm. O mesmo equipamento em vários cômodos aparece uma vez, com os "
                  "cômodos. Com id, os de um item (também de uma utilidade ou de um veículo). Só lê o que já foi buscado: para buscar, use "
                  "inventario_buscar_recursos.",
     "entrada": _obj({"id": _ID, "so_sem": {"type": "boolean", "description": "true: só os eletrônicos que ainda não têm os recursos."}})},
    {"nome": "fipe", "titulo": "Tabela FIPE", "grava": False,
     "descricao": "O valor de um veículo na Tabela FIPE deste mês (o preço médio de mercado): pelo id de um bem que tem o código "
                  "FIPE, ou pelo codigo e o ano. Diz também o valor gravado no bem; não muda nada (para usar o valor, "
                  "inventario_editar_item com valor).",
     "entrada": _obj({"id": _ITEM, "codigo": {"type": "string", "description": "O código FIPE, como 005340-6."},
                      "ano": {"type": "integer", "minimum": 1950, "maximum": 2100, "description": "O ano-modelo."}})},
    {"nome": "preco_mercado", "titulo": "Preço de mercado", "grava": False,
     "descricao": "Consulta o preço de mercado de um item da casa ou de um bem no Brasil (pelo SerpApi: Google Shopping, "
                  "Mercado Livre e Amazon; ou pela IA do InventarIA): devolve mínimo, mediano, máximo, resumo, fontes, os anúncios com a "
                  "condição de cada um (novo ou usado) e quando foi pesquisado. Devolve o já "
                  "guardado; sem ele (ou com nova: true), pesquisa na hora. Não muda o valor do item (para pôr à venda, use "
                  "inventario_por_a_venda).",
     "entrada": _obj({"id": _ID, "nova": {"type": "boolean", "description": "Pesquisar de novo, mesmo com um preço guardado."}}, ["id"])},
    {"nome": "cotas", "titulo": "Cotas das integrações", "grava": False,
     "descricao": "Quanto da cota gratuita das APIs configuradas no InventarIA já foi usado (Google Cloud Vision e SerpApi).",
     "entrada": _obj({})},
    {"nome": "tarefas_do_item", "titulo": "Tarefas do item", "grava": False,
     "descricao": "As tarefas abertas no ResolvIA ligadas a um item (a troca do filtro, o conserto), com a lista e o prazo, e as "
                  "listas onde dá para criar uma. Só com Usar equipamentos ligado no ResolvIA; um consumível não tem.",
     "entrada": _obj({"id": _ITEM}, ["id"])},
    # 1.115.0 (o dono: "criar nova aba na parte mais chamada vendas, e criar a possibilidade de marcar itens para venda")
    {"nome": "vendas", "titulo": "Vendas", "grava": False,
     "descricao": "O que está à venda (com o preço pedido e o valor gravado) e os últimos vendidos (com o valor, o dia e se o "
                  "recebimento já foi para o GerencIA), como a tela Mais › Vendas.",
     "entrada": _obj({})},
    {"nome": "apagados", "titulo": "Apagados", "grava": False,
     "descricao": "O que foi apagado nos últimos 30 dias (itens, bens, consumíveis, vendidos e cômodos), com o id, de onde saiu e o dia, "
                  "como a tela Mais › Configurações › Dados › Apagados. Para devolver um: inventario_trazer_de_volta.",
     "entrada": _obj({"busca": {"type": "string", "description": "Parte do nome. Sem ela, todos."}})},
    # 1.178.0 (o dono: "Amados e odiados… eu poder odiar uma marca um produto para nunca sugerir"): leitura, antes das gravações
    {"nome": "amados_e_odiados", "titulo": "Gostos", "grava": False,
     "descricao": "O que a tela Mais › Gostos mostra: os consumíveis amados e os odiados (também os arquivados), cada um "
                  "com a categoria e o porquê, e as marcas e os produtos amados e odiados (fora do inventário). Nunca sugira nem "
                  "recomende um odiado. Para comparar com os preços da lista de compras, o EconomIA recebe isso sozinho.",
     "entrada": _obj({}, [])},
    # 1.227.0, IN-N02: também o quadro Baterias fracas do CorrerIA lê daqui o tipo da pilha, pelo sensor
    {"nome": "pilhas", "titulo": "Pilhas dos aparelhos", "grava": False,
     "descricao": "A pilha de cada aparelho do Home Assistant (o tipo e quantas), quanto a bateria tem e se está fraca. Vem do campo Pilha "
                  "do item associado ao aparelho ou, sem ele, do complemento Battery Notes. Use para dizer qual pilha comprar.",
     "entrada": _obj({}, [])},
    {"nome": "opcoes", "titulo": "Opções do app", "grava": False,
     "descricao": "As opções de agora do InventarIA (Mais › Configurações): os tipos (itens da casa, bens, consumíveis), as zonas, os "
                  "consumíveis por cômodo, as novidades (e de quanto em quanto tempo, o aviso e quem recebe), a garantia (e o aviso da "
                  "que vence), os apps do celular, o Valor de hoje, os sensores e o backup sozinho. Mude com inventario_mudar_opcoes.",
     "entrada": _obj({})},
    {"nome": "buscar_recursos", "titulo": "Buscar os recursos com IA", "grava": True,
     "descricao": "Busca na internet, com a IA do InventarIA, os recursos dos eletrônicos: sem ids, os que ainda não têm (o Os que "
                  "faltam da tela); com ids, os escolhidos (o Escolher quais), também os que já têm, que são buscados de novo. O mesmo "
                  "equipamento em vários cômodos é uma busca só. Roda em segundo plano (cerca de um minuto por equipamento) e o que "
                  "achar fica guardado: depois, inventario_recursos mostra.",
     "entrada": _obj({"ids": {"type": "array", "minItems": 1, "maxItems": 200, "items": _ID, "description": "Os ids ou os códigos dos eletrônicos."}})},
    {"nome": "avaliar_varios", "titulo": "Avaliar vários consumíveis com IA", "grava": True,
     "descricao": "O Avaliar com IA de vários consumíveis de uma vez (o Avaliar consumíveis da tela Pesquisas da IA › Pareceres): sem "
                  "ids, os que ainda não têm parecer; com ids, os escolhidos (também os que já têm, que são avaliados de novo). Roda em "
                  "segundo plano (cerca de um minuto cada) e os pareceres ficam guardados: depois, inventario_pareceres mostra.",
     "entrada": _obj({"ids": {"type": "array", "minItems": 1, "maxItems": 200, "items": _ID, "description": "Os ids ou os códigos dos consumíveis."}})},
    {"nome": "cadastrar_itens", "titulo": "Cadastrar itens", "grava": True,
     "descricao": _d_cadastrar(TODOS),
     "entrada": _obj({"comodo": _COMODO,
                      "zona": {"type": "string", "description": "A zona de todos (só com as zonas ligadas; cada item pode ter a sua)."},
                      "itens": {"type": "array", "minItems": 1, "maxItems": MAX_LOTE,
                                "items": _obj({"nome": {"type": "string", "description": "Curto, como a pessoa diria."},
                                               "valor": _VALOR, "quantidade": _QTD, "categoria": _CATEGORIA, "duracao_dias": _DURACAO,
                                               "usado_em": _USADO, "detalhes": _DETALHES, "observacao": _OBS, "zona": _ZONA, "garantia_ate": _GARANTIA, "fipe": _FIPE,
                                               "validade": _VALIDADE, "lote": _LOTE}, ["nome"])}},
                     ["comodo", "itens"])},
    {"nome": "editar_item", "titulo": "Editar item", "grava": True,
     "descricao": _d_editar(TODOS),
     "entrada": _obj({"id": _ID, "nome": {"type": "string"}, "valor": _VALOR, "quantidade": _QTD, "categoria": _CATEGORIA,
                      "duracao_dias": _DURACAO, "usado_em": _USADO, "zona": _ZONA, "detalhes": _DETALHES, "observacao": _OBS, "garantia_ate": _GARANTIA, "fipe": _FIPE,
                      "validade": _VALIDADE, "lote": _LOTE,
                      "pilha": _PILHA,
                      "emprestado_para": {"type": "string", "description": "Com quem o item está (o nome da pessoa); vazio: devolvido. Não vale num consumível (1.224.0)."},
                      "emprestado_desde": {"type": "string", "description": "AAAA-MM-DD, até hoje. Sem ele, hoje."}}, ["id"])},
    {"nome": "mover_itens", "titulo": "Mover itens", "grava": True,
     "descricao": _d_mover(TODOS),
     "entrada": _obj({"ids": {"type": "array", "minItems": 1, "maxItems": MAX_MOVER, "items": _ID}, "comodo": _COMODO, "zona": _ZONA},
                     ["ids", "comodo"])},
    # 1.112.0 (o dono, às ferramentas que faltavam para o CorrerIA: "pode seguir neles"): o Alterar do Buscar › Selecionar
    {"nome": "alterar_itens", "titulo": "Alterar vários itens", "grava": True,
     "descricao": _d_alterar(TODOS),
     "entrada": _obj({"ids": {"type": "array", "minItems": 1, "maxItems": MAX_LISTA, "items": _ID}, "categoria": _CATEGORIA,
                      "usado_em": {"type": "string", "description": "Só em consumíveis: os cômodos onde são usados (vários com ponto e vírgula); vazio tira."},
                      # 1.140.0 (o dono: "na alteração em lote, poder estender ou diminuir a duração estimada")
                      "mais_dias": {"type": "integer", "minimum": -3650, "maximum": 3650,
                                    "description": "Só em consumíveis: soma dias à duração estimada de cada um, a partir da duração dele (7 estende uma "
                                                   "semana; -7 diminui). O Dura até anda junto. Fica entre 1 e 3650 dias; os sem duração ficam como estão."},
                      "tipo": {"type": "string", "enum": ["imovel", "veiculo", "outro"], "description": "Só em bens: o tipo (Imóvel, Veículo ou Outro)."},
                      "garantia": {"type": "string", "description": "Só em bens, com a garantia ligada: a Garantia até, AAAA-MM-DD; vazio tira."}},
                     ["ids"])},
    # 1.224.0 (IN-R45): o Juntar do Selecionar
    {"nome": "juntar_itens", "titulo": "Juntar itens iguais", "grava": True,
     "descricao": "Junta num só de 2 a 6 itens iguais, todos da casa, todos bens ou todos consumíveis. O que fica recebe dos outros as "
                  "fotos, os anexos e os campos que estavam vazios; a quantidade e o valor, como diz quantidade. Os outros vão para os apagados "
                  "por 30 dias. Sem fica, o mais completo.",
     "entrada": _obj({"ids": {"type": "array", "minItems": 2, "maxItems": 6, "items": _ID}, "fica": _ID,
                      "quantidade": {"type": "string", "enum": ["somar", "mesmo_item"],
                                     "description": "somar (o padrão): são unidades diferentes, como duas cadeiras iguais; a quantidade e o valor somam. "
                                                    "mesmo_item: a mesma coisa cadastrada mais de uma vez; ficam a quantidade e o valor do que fica. Em "
                                                    "dúvida, pergunte à pessoa. Em consumíveis não muda nada."}}, ["ids"])},
    {"nome": "conferir_novidades", "titulo": "Conferir novidades agora", "grava": True,
     "descricao": "Confere agora, na internet, com a IA do InventarIA, as novidades dos equipamentos (atualização, modelo novo, recall, fim "
                  "de suporte): sem id, de todos os que a IA acompanha (o Conferir novidades da tela); com id, de um item. o_que apps "
                  "confere os apps do celular e os do computador; tudo, os equipamentos e os apps. Roda em segundo plano (cerca de um "
                  "minuto por equipamento) e fica guardado: depois, inventario_novidades mostra (os do computador, "
                  "inventario_apps_computador). Só com as Novidades ligadas.",
     "entrada": _obj({"id": _ID, "o_que": {"type": "string", "enum": ["equipamentos", "apps", "tudo"],
                                           "description": "Sem id: equipamentos (padrão), apps (os do celular e os do computador) ou tudo."}})},
    # 1.113.0 (o dono, às ferramentas que faltavam para o CorrerIA: "pode seguir em todas"): as Tarefas no ResolvIA da ficha
    {"nome": "criar_tarefa_do_item", "titulo": "Criar tarefa do item", "grava": True,
     "descricao": "Cria no ResolvIA uma tarefa ligada a um item daqui (como o Nova tarefa da ficha): vai para a lista escolhida, com "
                  "o equipamento e o cômodo. Se já há uma aberta com esse nome na lista, o item entra nela. As listas estão em "
                  "inventario_tarefas_do_item.",
     "entrada": _obj({"id": _ITEM, "tarefa": {"type": "string", "description": "O nome da tarefa."},
                      "lista": {"type": "string", "description": "O nome ou o id (todo.…) da lista do ResolvIA; com uma lista só, não precisa."},
                      "prazo": {"type": "string", "description": "AAAA-MM-DD (opcional; só numa lista com prazo)."}}, ["id", "tarefa"])},
    # 1.156.0 (o dono: "e também poder ao lado da tarefa marcar como concluida"): o Concluir das Tarefas no ResolvIA da ficha
    {"nome": "concluir_tarefa_do_item", "titulo": "Concluir tarefa do item", "grava": True,
     "descricao": "Marca como concluída uma tarefa aberta no ResolvIA ligada a um item (como o ✓ das Tarefas da ficha). As tarefas "
                  "estão em inventario_tarefas_do_item. A repetição e os pontos seguem as regras do ResolvIA.",
     "entrada": _obj({"id": _ITEM, "tarefa": {"type": "string", "description": "O nome da tarefa (sem acento nem maiúscula também vale)."},
                      "lista": {"type": "string", "description": "O nome ou o id (todo.…) da lista, quando há tarefas com esse nome em mais de uma."}},
                     ["id", "tarefa"])},
    {"nome": "apagar_item", "titulo": "Apagar item", "grava": True, "apaga": True,
     "descricao": "Tira um item do inventário. Se foi engano, por 30 dias inventario_trazer_de_volta devolve com as fotos, os anexos e o resto.",
     "entrada": _obj({"id": _ID}, ["id"])},
    # 1.224.0 (IN-R42): o Trazer de volta de Dados › Apagados
    {"nome": "trazer_de_volta", "titulo": "Trazer de volta um apagado", "grava": True,
     "descricao": "Devolve algo apagado nos últimos 30 dias, como era: um item, um bem, um consumível, um vendido ou um cômodo, com as "
                  "fotos, os anexos, o gosto e as datas. Se o cômodo do item não existe mais, ele volta para o cômodo Sem cômodo.",
     "entrada": _obj({"id": {"type": "string", "description": "O id ou o nome, de inventario_apagados."}}, ["id"])},
    {"nome": "novo_comodo", "titulo": "Novo cômodo", "grava": True,
     "descricao": "Cria um cômodo, no fim da lista. codigo: de 1 a 4 letras ou números, o começo do código dos itens (ex.: GAR, "
                  "para GAR-001); sem ele, as 3 primeiras letras do nome.",
     "entrada": _obj({"nome": {"type": "string"}, "codigo": {"type": "string"}}, ["nome"])},
    # 1.101.0 (o dono, à lista do que a IA não fazia: "todas")
    {"nome": "comprei", "titulo": "Comprei (consumível)", "grava": True,
     "descricao": "Anota que um consumível foi comprado de novo (ou reposto): o Dura até volta a contar de hoje. Com duracao_dias, "
                  "a duração estimada muda também. A validade e o lote da embalagem antiga saem: mande os da nova, se a pessoa disser.",
     "entrada": _obj({"id": _ID, "duracao_dias": _DURACAO, "validade": _VALIDADE, "lote": _LOTE}, ["id"])},
    # 1.157.0 (o dono: "substitui o sabonete por este aqui, 60 dias de duração"; "o sabonete antigo vai para arquivados
    # (porque pode ser que eu compre ele no futuro)"): o Substituir e o Arquivar da ficha de um consumível
    {"nome": "substituir_consumivel", "titulo": "Substituir consumível", "grava": True,
     "descricao": "Troca um consumível em uso por outro (comprou outra marca, outro produto): o antigo vai para os arquivados "
                  "(sai da lista e do Agora; o parecer dele fica guardado) e o novo entra no lugar, com a duração contando de hoje. "
                  "novo: o nome do produto novo ou o id de um consumível que já existe; um arquivado com esse nome volta a ser "
                  "usado (a pessoa pode ir e voltar entre os produtos). Sem duracao_dias, o novo fica com a duração do antigo "
                  "(ou a dele, se já existia). Com uma foto na conversa, use inventario_substituir_por_foto.",
     "entrada": _obj({"antigo": {"type": "string", "description": "O id ou o código do consumível que sai (veja inventario_buscar_itens)."},
                      "novo": {"type": "string", "description": "O nome do produto que entra, ou o id de um consumível (também um arquivado)."},
                      "duracao_dias": _DURACAO}, ["antigo", "novo"])},
    {"nome": "substituir_por_foto", "titulo": "Substituir consumível pela foto", "grava": True, "anexo": ["image/jpeg"],
     "descricao": "Como inventario_substituir_consumivel, com a foto que a pessoa mandou na conversa: a foto fica no novo. "
                  "Sem o nome, a IA do InventarIA lê a foto. Se o produto da foto já está nos arquivados (o mesmo nome), ele "
                  "volta a ser usado no lugar do antigo.",
     "entrada": _obj({"antigo": {"type": "string", "description": "O id ou o código do consumível que sai."},
                      "nome": {"type": "string", "description": "Só se a pessoa disse o nome do novo; sem ele, a IA lê a foto."},
                      "duracao_dias": _DURACAO}, ["antigo"])},
    {"nome": "arquivar_consumivel", "titulo": "Arquivar consumível (ou voltar a usar)", "grava": True,
     "descricao": "Põe um consumível nos arquivados (deixou de usar, sem outro no lugar) ou, com voltar_a_usar, tira dos "
                  "arquivados. Vários de uma vez: ids no lugar do id. O parecer fica guardado. Os arquivados aparecem no "
                  "inventario_buscar_itens com arquivados true.",
     "entrada": _obj({"id": _ID, "ids": {"type": "array", "minItems": 1, "maxItems": 200, "items": _ID, "description": "Os ids ou os códigos dos consumíveis (vários de uma vez)."},
                      "voltar_a_usar": {"type": "boolean"}})},
    # 1.178.0 (o dono: "Nos consumíveis poder indicar com amei… e também poder registrar porque gostamos")
    {"nome": "gosto_consumivel", "titulo": "Amei ou Odiei (consumível)", "grava": True,
     "descricao": "Marca um consumível (em uso ou arquivado) como amado (gosto amei) ou odiado (odiei: o EconomIA não sugere mais), com o "
                  "porquê em por_que (o que a pessoa disse: não resseca a pele, cheiro forte demais), ou tira a marca (tirar). "
                  "Vários de uma vez: ids no lugar do id. Só o por_que, com o mesmo gosto, troca o porquê. Para ver os amados ou os "
                  "odiados, por categoria: amados_e_odiados (ou inventario_buscar_itens com gosto).",
     "entrada": _obj({"id": _ID, "ids": {"type": "array", "minItems": 1, "maxItems": 200, "items": _ID, "description": "Os ids ou os códigos dos consumíveis (vários de uma vez)."},
                      "gosto": {"type": "string", "enum": ["amei", "odiei", "tirar"]},
                      "por_que": {"type": "string", "maxLength": 300, "description": "Por que amam ou odeiam (opcional; vazio apaga o de antes)."}},
                     ["gosto"])},
    # 1.178.0 (o dono: "Amados e odiados… eu poder odiar uma marca um produto para nunca sugerir")
    {"nome": "odiar_marca", "titulo": "Odiar uma marca ou produto", "grava": True, "apaga": True,
     "descricao": "Põe uma marca ou um produto que não está no inventário nos odiados, com o porquê (o EconomIA nunca sugere uma "
                  "oferta com ele, e a IA também não), ou tira (tirar, pelo nome ou pelo id). O mesmo nome de novo só troca o "
                  "porquê. Um consumível do inventário se odeia com gosto_consumivel.",
     "entrada": _obj({"nome": {"type": "string", "maxLength": 80, "description": "A marca (Rex) ou o produto (Sabão Rex 1 kg)."},
                      "tipo": {"type": "string", "enum": ["marca", "produto"], "description": "marca (padrão) ou produto."},
                      "por_que": {"type": "string", "maxLength": 300, "description": "Por que odeiam (opcional)."},
                      "id": {"type": "string", "description": "O id de um odiado (para tirar)."},
                      "tirar": {"type": "boolean", "description": "true: tira dos odiados."}})},
    {"nome": "editar_comodo", "titulo": "Renomear ou apagar cômodo", "grava": True, "apaga": True,
     "descricao": "Muda o nome ou o código de um cômodo (o código novo muda o código dos itens dele), ou apaga um cômodo vazio "
                  "(com itens, mova ou apague os itens antes). Bens e Consumíveis não mudam por aqui.",
     "entrada": _obj({"comodo": _COMODO, "nome": {"type": "string"}, "codigo": {"type": "string", "description": "De 1 a 4 letras ou números."},
                      "apagar": {"type": "boolean"}}, ["comodo"])},
    {"nome": "categoria", "titulo": "Criar, mudar ou apagar categoria", "grava": True, "apaga": True,
     "descricao": "As categorias da casa (ou, com consumiveis, as dos consumíveis), como em Mais › Categorias: nova (nome e, se "
                  "quiser, cor), mudar (o nome com novo_nome e/ou a cor) ou apagar (os itens dela vão para Outros). Eletrônicos, "
                  "Utilidades e Veículos mudam só a cor; Outros não se apaga.",
     "entrada": _obj({"acao": {"type": "string", "enum": ["nova", "mudar", "apagar"]}, "nome": {"type": "string", "description": "O nome (ou o id) da categoria."},
                      "novo_nome": {"type": "string"}, "cor": {"type": "string", "enum": ["vermelho", "coral", "laranja", "ouro", "verde", "menta", "turquesa", "azul", "indigo", "lilas", "rosa", "grafite"]},
                      "consumiveis": {"type": "boolean"}}, ["acao", "nome"])},
    # 1.92.0 (o dono, numa ronda: mandou a foto de um consumível com "coloca 6 meses" e a foto foi para o GerencIA): a foto que a
    # pessoa mandou na conversa vira um item. `anexo` diz ao CorrerIA que esta ferramenta recebe o arquivo (ele manda em
    # `anexo`, fora dos argumentos). Sem o nome, a IA daqui lê a foto, como o Digitalizar com IA da tela.
    {"nome": "cadastrar_por_foto", "titulo": "Cadastrar pela foto", "grava": True, "anexo": ["image/jpeg"],
     "descricao": _d_por_foto(TODOS),
     "entrada": _obj({"comodo": _COMODO, "nome": {"type": "string", "description": "Só se a pessoa disse o nome; sem ele, a IA lê a foto."},
                      "valor": _VALOR, "categoria": _CATEGORIA, "duracao_dias": _DURACAO, "usado_em": _USADO, "detalhes": _DETALHES,
                      "zona": _ZONA, "fotos": _FOTOS_NUM,
                      "itens": {"type": "array", "minItems": 1, "maxItems": 6,
                                "description": "Coisas diferentes nas fotos: um por coisa, cada um com as fotos dele.",
                                "items": _obj({"fotos": _FOTOS_NUM, "nome": {"type": "string", "description": "Sem ele, a IA lê a primeira foto do item."},
                                               "valor": _VALOR, "categoria": _CATEGORIA, "duracao_dias": _DURACAO, "usado_em": _USADO,
                                               "detalhes": _DETALHES, "zona": _ZONA})}}, ["comodo"])},
    # 1.93.0 (o dono: "todos os apps que tenham as funções de PDF ou imagem ou foto funcionem no correria/rondas"): as outras
    # duas funções de foto da tela: a foto num item que já existe e o Digitalizar com IA de várias coisas numa foto só
    {"nome": "anexar_foto", "titulo": "Pôr a foto no item", "grava": True, "anexo": ["image/jpeg"],
     "descricao": "Guarda num item que já existe as fotos que a pessoa acabou de mandar na conversa (a nota, o estado, a "
                  "etiqueta). Ache o item antes, com inventario_buscar_itens. Só serve logo depois de a pessoa mandar a foto.",
     "entrada": _obj({"id": {"type": "string", "description": "O id ou o código do item (SAL-003)."},
                      "comodo": {"type": "string", "description": "Sem o id: a foto vai para as fotos deste cômodo (1.116.0)."}})},
    {"nome": "apagar_pesquisa", "titulo": "Apagar o que a IA buscou", "grava": True, "apaga": True,
     "descricao": "Apaga de um item o que a IA buscou na internet, como o Apagar da ficha: as novidades (não voltam nas próximas "
                  "conferências), os recursos (de um eletrônico; também nos outros cômodos com o mesmo equipamento) ou o parecer (de "
                  "um consumível). O item não muda, e dá para buscar de novo. Com todos: true (sem id), os recursos de todos os "
                  "eletrônicos ou os pareceres de todos os consumíveis, como o Apagar pesquisas da tela.",
     "entrada": _obj({"id": _ID, "o_que": {"type": "string", "enum": ["novidades", "recursos", "parecer"], "description": "O que apagar."},
                      "todos": {"type": "boolean", "description": "Os recursos ou os pareceres de todos (sem id). As novidades de todos se apagam na tela."}}, ["o_que"])},
    # 1.115.0: Vendas
    {"nome": "por_a_venda", "titulo": "Pôr à venda (ou tirar)", "grava": True,
     "descricao": "Marca itens da casa ou bens como À venda (com o preco pedido, opcional, e uma observacao), ou tira da venda "
                  "(tirar true). Vários de uma vez pelos ids; o preço só com um item. Com percentual (-20 é 20% abaixo, 20 é "
                  "20% acima), o preço de cada item sai do valor dele (o de hoje, com o Valor de hoje ligado), também com "
                  "vários. Um item só, sem preco nem percentual, vai pelo valor dele (como a tela sugere); um que já está à "
                  "venda fica com o preço que tem. Um consumível não vai à venda.",
     "entrada": _obj({"ids": {"type": "array", "minItems": 1, "maxItems": 200, "items": _ID}, "preco": {"type": "number", "minimum": 0},
                      "percentual": {"type": "number", "minimum": -99, "maximum": 500},
                      "observacao": {"type": "string"}, "tirar": {"type": "boolean"}}, ["ids"])},
    {"nome": "marcar_vendido", "titulo": "Marcar como vendido", "grava": True,
     "descricao": "O item foi vendido: sai do inventário e do patrimônio e fica nos Vendidos, com o valor e o dia (hoje, sem a "
                  "data). Antes de chamar, pergunte à pessoa se quer lançar o recebimento no GerencIA; se sim, mande "
                  "receber_no_gerencia true (o valor entra lá como recebimento já recebido, no dia da venda).",
     "entrada": _obj({"id": _ID, "valor": {"type": "number", "minimum": 0}, "data": {"type": "string", "description": "AAAA-MM-DD; sem ela, hoje."},
                      "receber_no_gerencia": {"type": "boolean"}}, ["id", "valor"])},
    {"nome": "desfazer_venda", "titulo": "Desfazer uma venda", "grava": True,
     "descricao": "Traz de volta ao inventário um item dos Vendidos (o id dele, que a ferramenta vendas mostra). O recebimento "
                  "que foi para o GerencIA não sai de lá.",
     "entrada": _obj({"id": {"type": "string", "description": "O id do item vendido."}}, ["id"])},
    # 1.116.0 (a auditoria da tela contra as ferramentas; o dono: "Segue"): o que só a tela fazia
    {"nome": "receber_venda", "titulo": "Lançar o recebimento de uma venda", "grava": True,
     "descricao": "Lança no GerencIA o recebimento de um item vendido que ainda não foi lançado (o Lançar no GerencIA dos Vendidos), "
                  "pelo valor e o dia da venda.",
     "entrada": _obj({"id": {"type": "string", "description": "O id do item vendido (de inventario_vendas)."}}, ["id"])},
    {"nome": "apagar_vendido", "titulo": "Apagar um vendido", "grava": True, "apaga": True,
     "descricao": "Tira um item da lista dos Vendidos (o Apagar dos Vendidos); por 30 dias, inventario_trazer_de_volta devolve. O recebimento "
                  "lançado no GerencIA não sai de lá.",
     "entrada": _obj({"id": {"type": "string", "description": "O id do item vendido (de inventario_vendas)."}}, ["id"])},
    {"nome": "duplicar_item", "titulo": "Duplicar item", "grava": True,
     "descricao": "Cria uma cópia de um item (o Duplicar da ficha): o mesmo nome, a categoria, o valor, a quantidade, os detalhes e as "
                  "fotos, no mesmo cômodo e na mesma zona, ou nos que vierem. Com vezes, várias cópias.",
     "entrada": _obj({"id": _ID, "nome": {"type": "string", "description": "O nome da cópia (padrão: o mesmo)."},
                      "comodo": {"type": "string"}, "zona": {"type": "string"}, "vezes": {"type": "integer", "minimum": 1, "maximum": 10}}, ["id"])},
    {"nome": "tirar_fotos", "titulo": "Tirar fotos de um item", "grava": True, "apaga": True,
     "descricao": "Tira fotos de um item: as de número tal (1 é a primeira) ou todas.",
     "entrada": _obj({"id": _ID, "quais": {"type": "array", "items": {"type": "integer", "minimum": 1}}, "todas": {"type": "boolean"}}, ["id"])},
    # 1.225.0, IN-R44
    {"nome": "conferir_comodo", "titulo": "Conferir cômodo", "grava": True,
     "descricao": "Confere os itens de um cômodo, como o Conferir da tela. Só com comodo, diz quando foi conferido, os itens que faltam "
                  "marcar e os que não achou. aqui e nao_achei marcam os itens (a conferência fica guardada: dá para parar e continuar "
                  "depois); sem_marca tira a marca. terminar fecha: se ainda há itens sem marca, o_resto diz o que vale para eles "
                  "(pergunte à pessoa). Num cômodo já conferido, de_novo começa outra conferência; sem ele, no mesmo dia as marcas corrigem a última, e depois só entra em aqui o item que não tinha achado. O que não achou pode mudar de cômodo (mover_itens), "
                  "ser vendido (marcar_vendido) ou apagado (apagar_item).",
     "entrada": _obj({"comodo": _COMODO, "aqui": _IDS_CONF, "nao_achei": _IDS_CONF, "sem_marca": _IDS_CONF,
                      "terminar": {"type": "boolean"}, "o_resto": {"type": "string", "enum": ["aqui", "nao_achei"]},
                      "de_novo": {"type": "boolean", "description": "Começa outra conferência, do zero, num cômodo já conferido. Só na primeira chamada: apaga as marcas da que está andando."}}, ["comodo"])},
    {"nome": "ordenar_comodos", "titulo": "Mudar a ordem dos cômodos", "grava": True,
     "descricao": "Põe um cômodo numa posição da lista (1 é o primeiro), como o Organizar de Cômodos. Bens e Consumíveis ficam sempre no fim.",
     "entrada": _obj({"comodo": {"type": "string"}, "posicao": {"type": "integer", "minimum": 1}}, ["comodo", "posicao"])},
    {"nome": "mudar_opcoes", "titulo": "Mudar opções", "grava": True,
     "descricao": "Muda opções de Mais › Configurações (só o que for mandado): itens_da_casa, bens, consumiveis (pelo menos um fica "
                  "ligado), zonas, consumiveis_por_comodo, novidades, apps_do_celular, apps_do_computador, valor_de_hoje (o do GerencIA), sensores, garantia (a Garantia até dos itens e dos bens), anexos (os arquivos dos itens e dos bens), aparelhos_do_home_assistant (associar os itens aos aparelhos), backup_sozinho (um por semana na pasta share; ficam os 10 últimos); das "
                  "novidades, conferir_a_cada (de 1 a 365 dias; 0 só quando pedir), avisar_no_celular, horario (HH:MM, de meia em meia hora) e aviso_para (as pessoas); "
                  "da garantia, avisar_garantia (uma mensagem no celular 30 dias antes de cada uma acabar), garantia_horario (HH:MM) e garantia_para (as pessoas).",
     "entrada": _obj({k: {"type": "boolean"} for k in ("itens_da_casa", "bens", "consumiveis", "zonas", "consumiveis_por_comodo", "novidades",
                                                       "apps_do_celular", "apps_do_computador", "valor_de_hoje", "sensores", "avisar_no_celular",
                                                       "garantia", "avisar_garantia", "anexos", "aparelhos_do_home_assistant", "backup_sozinho")} | {
                     "conferir_a_cada": {"type": "integer", "minimum": 0, "maximum": 365}, "horario": {"type": "string", "description": "HH:MM"},
                     "aviso_para": {"type": "array", "items": {"type": "string"}, "description": "Os nomes das pessoas da casa."},
                     "garantia_horario": {"type": "string", "description": "HH:MM"},
                     "garantia_para": {"type": "array", "items": {"type": "string"}, "description": "Os nomes das pessoas da casa."}})},
    {"nome": "apps_novidades", "titulo": "Apps do celular nas novidades", "grava": True, "apaga": True,
     "descricao": "Os apps do celular que as Novidades acompanham (Apps detectados): listar, renomear (o nome na tela e nos avisos; vazio volta ao de antes) ou apagar da lista.",
     "entrada": _obj({"acao": {"type": "string", "enum": ["listar", "renomear", "apagar"]}, "app": {"type": "string", "description": "O nome ou o pacote do app."},
                      "novo_nome": {"type": "string"}}, ["acao"])},
    # 1.176.0 (o dono: "quero aba com apps do computador, com opção de criar via correria no chat, pesquisar em lote"): a lista
    # dos apps do computador nas Novidades (Pesquisas da IA › Novidades › Apps do computador)
    {"nome": "apps_computador", "titulo": "Apps do computador nas novidades", "grava": True, "apaga": True,
     "descricao": "Os programas do computador que as Novidades acompanham (escritos pela pessoa, não vêm do celular): listar (com as "
                  "novidades já achadas de cada um), adicionar (nomes: um ou vários), renomear, apagar (sai com as novidades achadas) ou "
                  "conferir agora na internet (com app, um; com apps, os escolhidos; sem os dois, todos). A conferência roda em segundo "
                  "plano, cerca de um minuto por app; depois, listar mostra. Só com Apps do computador ligado (opcoes.apps_do_computador).",
     "entrada": _obj({"acao": {"type": "string", "enum": ["listar", "adicionar", "renomear", "apagar", "conferir"]},
                      "nomes": {"type": "array", "items": {"type": "string"}, "description": "No adicionar: os nomes dos programas, sem a versão."},
                      "app": {"type": "string", "description": "O nome ou o id (pc.…) do app."},
                      "apps": {"type": "array", "items": {"type": "string"}, "description": "No conferir: os nomes ou os ids dos escolhidos."},
                      "novo_nome": {"type": "string"}}, ["acao"])},
    {"nome": "fazer_backup", "titulo": "Fazer backup", "grava": True,
     "descricao": "Salva um backup do InventarIA (os cômodos, os itens e as fotos) na pasta share do Home Assistant (o Backup de Mais › "
                  "Configurações › Dados). Restaurar, importar e começar do zero, só pela tela.",
     "entrada": _obj({})},
]
# 1.117.0: o agora, para o Agora do CorrerIA
AGORA_MAX = 40  # 1.226.1: eram 8, e o CorrerIA, que mostra só o que é de cada quadro, dizia que não havia garantia vencendo. 1.226.2: de
# cada tipo (40 consumíveis acabando escondiam a garantia de novo)
AGORA_ACABA = 7
AGORA_GARANTIA = 30
AGORA_NOVAS = AGORA_NOTAS = 4  # 1.215.0: as linhas das novidades por ler e das notas por lançar, além das AGORA_MAX dos outros
POR_NOME = {f["nome"]: f for f in FERRAMENTAS}

# 1.179.5 (a revisão das configurações; o dono: «Sim, todos»): a lista segue as chaves daqui. PRECISA diz o que cada ferramenta
# pede ligado (tudo); sem isso, ela sai da lista e, chamada assim mesmo, diz por quê (a rede de segurança). As que ficam
# perdem os campos (PODA) e as frases (DESCRICOES) do que está desligado. SO_COM é o recurso do correria.json de que ela
# depende: o CorrerIA tira a de um app de antes, que ainda a mande.
PRECISA = {
    "novidades": ("ia", "novidades"), "conferir_novidades": ("ia", "novidades"), "apps_novidades": ("ia", "novidades", "apps"),
    "apps_computador": ("ia", "novidades", "pc"), "agora": ("agora",), "indicadores": ("indicadores",),
    "ler_arquivo": ("ia",), "apagar_pesquisa": ("ia",), "recursos": ("ia", "patrimonio"), "buscar_recursos": ("ia", "patrimonio"),
    "avaliar": ("ia", "consumiveis"), "pareceres": ("ia", "consumiveis"), "avaliar_varios": ("ia", "consumiveis"),
    "amados_e_odiados": ("consumiveis",), "comprei": ("consumiveis",), "substituir_consumivel": ("consumiveis",),
    "substituir_por_foto": ("consumiveis",), "arquivar_consumivel": ("consumiveis",), "gosto_consumivel": ("consumiveis",),
    "odiar_marca": ("consumiveis",), "fipe": ("bens",),
    "novo_comodo": ("areas",), "editar_comodo": ("areas",), "ordenar_comodos": ("areas",), "conferir_comodo": ("areas",),
    "vendas": ("patrimonio",), "por_a_venda": ("patrimonio",), "marcar_vendido": ("patrimonio",), "desfazer_venda": ("patrimonio",),
    "apagar_vendido": ("patrimonio",), "receber_venda": ("patrimonio", "gerencia"),
    "tarefas_do_item": ("resolvia",), "criar_tarefa_do_item": ("resolvia",), "concluir_tarefa_do_item": ("resolvia",),
    "anexos": ("anexos",), "pilhas": ("aparelhos",),
    "preco_mercado": ("patrimonio", "mercado"),
}
SO_COM = {**dict.fromkeys(("novidades", "conferir_novidades", "apps_novidades", "apps_computador"), "novidades"),
          **dict.fromkeys(("ler_arquivo", "apagar_pesquisa", "recursos", "buscar_recursos"), "ia"),
          **dict.fromkeys(("avaliar", "pareceres", "avaliar_varios", "amados_e_odiados", "comprei", "substituir_consumivel",
                           "substituir_por_foto", "arquivar_consumivel", "gosto_consumivel", "odiar_marca"), "consumiveis"),
          "fipe": "bens", **dict.fromkeys(("novo_comodo", "editar_comodo", "ordenar_comodos", "conferir_comodo"), "areas"), "anexos": "anexos", "pilhas": "aparelhos"}
GERENCIA_NAO_COMPARTILHA = "O GerencIA não está compartilhando: ligue em GerencIA › Integrações com outros apps."
DESLIGADO = {
    "ia": "A IA do InventarIA está desligada (Mais › Configurações › Integrações › Usar IA). Diga isso à pessoa.",
    "consumiveis": "Os consumíveis estão desligados (Mais › Configurações › Opções › Usar consumíveis). Diga isso à pessoa.",
    "novidades": "As Novidades estão desligadas no InventarIA (Mais › Configurações › Opções › Novidades).",
    "areas": "Os itens da casa estão desligados no InventarIA (Mais › Configurações › Opções › Usar itens da casa).",
    "bens": "Os bens estão desligados no InventarIA (Mais › Configurações › Opções › Usar bens).",
    "patrimonio": "Os itens da casa e os bens estão desligados no InventarIA (Mais › Configurações › Opções): as vendas são deles.",
    "agora": "Os itens da casa, os consumíveis, a garantia e as Novidades estão desligados no InventarIA (Mais › Configurações › Opções): não há o que mostrar agora.",
    "indicadores": "Os itens da casa, os consumíveis, a garantia, o Valor de hoje e a conferência de recall estão desligados no InventarIA (Mais › Configurações): não há indicadores.",
    "apps": "Os apps do celular estão desligados no InventarIA (Mais › Configurações › Opções › Novidades).",
    "pc": "Os apps do computador estão desligados no InventarIA (Mais › Configurações › Opções › Novidades).",
    "resolvia": "Ligue Usar equipamentos no ResolvIA (Mais › Configurações › Integrações › InventarIA) para ver e criar tarefas dos itens.",
    "gerencia": GERENCIA_NAO_COMPARTILHA,
    "anexos": "Os anexos estão desligados no InventarIA (Mais › Configurações › Opções › Anexos).",
    "aparelhos": "O InventarIA não está lendo os aparelhos do Home Assistant (Mais › Configurações › Integrações › Usar aparelhos do Home Assistant).",
    "mercado": "Ligue o SerpApi (Preço de mercado) ou a IA no InventarIA (Mais › Configurações › Integrações) para pesquisar preços de mercado.",
}
# os campos de cada chave: desligada, saem das ferramentas que ficam (o mudar_opcoes fica inteiro: é ele que liga)
PODA = (("consumiveis", {"duracao_dias", "usado_em", "arquivados", "gosto", "acaba_em_dias", "acaba_de", "acaba_ate", "vencimento", "mais_dias", "consumiveis", "validade", "lote"}),
        ("consumiveis_por_comodo", {"usado_em"}), ("garantia", {"garantia_ate", "garantia_em_dias", "garantia"}),
        ("bens", {"fipe"}), ("zonas", {"zona"}), ("areas", {"falta"}), ("patrimonio", {"emprestados", "emprestado_para", "emprestado_desde"}),
        ("aparelhos", {"pilha"}))
PODA_EM = {("bens", "alterar_itens"): {"tipo"}}
ORDEM_DE = {"acaba": "consumiveis", "garantia": "garantia"}  # as ordens do buscar_itens que dependem de uma chave


def ligados(srv) -> dict:
    """O que está ligado agora: as chaves daqui e os outros apps que compartilham (o ResolvIA, o GerencIA)."""
    itens, bens, cons = srv.itens_enabled(), srv.bens_enabled(), srv.consumiveis_enabled()
    gar = srv.garantia_enabled() and (itens or bens)
    return {"ia": srv.ai_enabled(), "areas": itens, "bens": bens, "consumiveis": cons, "patrimonio": itens or bens,
            "novidades": srv.news_enabled(), "zonas": srv.zones_enabled() and itens, "garantia": gar,
            "consumiveis_por_comodo": srv.cons_comodo_enabled(), "agora": itens or cons or gar or (srv.ai_enabled() and srv.news_enabled()), "resolvia": srv.resolvia_on(),
            "gerencia": srv.gerencia_recebe() is not None, "apps": srv.apps_enabled(), "pc": srv.pc_enabled(),
            "valor_hoje": srv.deprec_enabled(), "anexos": srv.anexos_enabled(), "recalls": srv.recall_ligado(), "aparelhos": srv.aparelhos_on(),
            "mercado": srv.ai_enabled() or srv.serpapi_mercado_on(),
            "indicadores": itens or cons or gar or (srv.deprec_enabled() and bens) or srv.recall_ligado()}  # 1.185.0: os valiosos, com os itens


def _podar(nome, entrada, on) -> dict:
    fora = set().union(*(campos for k, campos in PODA if not on[k]), *(c for (k, n), c in PODA_EM.items() if n == nome and not on[k]))
    if nome == "mudar_opcoes" or not fora and all(on[k] for k in ORDEM_DE.values()):
        return entrada

    def poda(sch):
        props = {}
        for k, v in sch["properties"].items():
            if k in fora:
                continue
            if v.get("type") == "array" and isinstance(v.get("items"), dict) and "properties" in v["items"]:
                v = dict(v, items=poda(v["items"]))
            if k == "ordem" and "enum" in v:
                v = dict(v, enum=[x for x in v["enum"] if on.get(ORDEM_DE.get(x, ""), True)])
            props[k] = v
        return dict(sch, properties=props, required=[r for r in sch.get("required", []) if r in props])
    return poda(entrada)


def lista(srv=None):
    """As ferramentas no formato do contrato. Com o servidor (srv), só as do que está ligado aqui, sem os campos e as frases
    do que está desligado; sem ele, todas (os testes e a documentação)."""
    on = ligados(srv) if srv is not None else None
    out = []
    for f in FERRAMENTAS:
        if on is not None and not all(on[k] for k in PRECISA.get(f["nome"], ())):
            continue
        g = dict(f, apaga=bool(f.get("apaga")))
        if f["nome"] in SO_COM:
            g["so_com"] = SO_COM[f["nome"]]
        if on is not None:
            if f["nome"] in DESCRICOES:
                g["descricao"] = DESCRICOES[f["nome"]](on)
            g["entrada"] = _podar(f["nome"], f["entrada"], on)
        out.append(g)
    return out


def desligada(srv, nome) -> str | None:
    """Por que a ferramenta está fora da lista agora (None: está ligada)."""
    on = ligados(srv)
    return next((DESLIGADO[k] for k in PRECISA.get(nome, ()) if not on[k]), None)


def instrucoes(srv) -> str:
    """Para a IA: o que é o app e por onde começar (com o que está ligado nesta casa)."""
    extras = [x for x, on in (("zonas (partes de um cômodo)", srv.zones_enabled() and srv.itens_enabled()), ("os bens (casa, terreno, carro)", srv.bens_enabled()),
                              ("os consumíveis (o que se gasta e se compra de novo, fora do patrimônio; os detalhes dizem o que é e para que serve)", srv.consumiveis_enabled())) if on]
    return ("InventarIA: o inventário da casa: " + ("cômodos, itens com valor, quantidade e categoria" if srv.itens_enabled() else "sem os itens da casa (desligados)")
            + (", " + " e ".join(extras) if extras else "")
            + (". Um consumível não tem quantidade nem valor: tem a categoria dos consumíveis e a duração estimada (duracao_dias)" if srv.consumiveis_enabled() else "")
            + (" e, com Consumíveis por cômodo ligado, o cômodo onde é usado (usado_em)" if srv.cons_comodo_enabled() else "")
            + ". Valores em reais, como número; o valor de um item é o de todas "
            "as unidades juntas. Comece por inventario_resumo: os ids dos cômodos e das categorias servem nas outras ferramentas; "
            "um item se acha com inventario_buscar_itens, pelo id (sal-003) ou pelo código (SAL-003). Antes de gravar, diga à "
            "pessoa o que vai ser feito, e não mude um valor que ela não pediu."
            + (" Valor de hoje ligado: o valor de cada item, as somas e os filtros são os de hoje, como na tela (o valor "
               "gravado perde a depreciação do GerencIA desde valor_desde); valor_gravado é o que a pessoa informou, e é o "
               "que inventario_editar_item muda." if _taxas(srv) else ""))


def _taxas(srv):
    """1.75.0: com o Valor de hoje ligado (a depreciação do GerencIA), as taxas de cada categoria; senão, None."""
    return srv.gerencia_taxas() if srv.deprec_enabled() else None


def _v(srv, it, taxas) -> float:
    """O valor do item como a tela mostra: o de hoje, com o Valor de hoje ligado; senão, o gravado."""
    return round(_bruto(srv, it, taxas), 2)


def _bruto(srv, it, taxas) -> float:
    """O mesmo, sem arredondar: as somas (do cômodo, da categoria, da busca) somam assim, como a tela (que soma os valores
    e arredonda só o total; antes, somar os já arredondados dava alguns centavos de diferença)."""
    if taxas:
        return srv.item_hoje(it, taxas)
    try:
        return float(it.get("value") or 0)
    except (TypeError, ValueError):
        return 0.0


# ---------------------------------------------------------------- ajudantes

def _json(v) -> str:
    return json.dumps(v, ensure_ascii=False, separators=(",", ":"))


def _num(v) -> float:
    try:
        return round(float(v or 0), 2)
    except (TypeError, ValueError):
        return 0.0


def _texto(srv, v, limite, campo, obrig=False, linhas=False) -> str:
    """Um texto pelas regras da tela (srv.text: obrigatório e tamanho); só os detalhes guardam as quebras de linha."""
    if isinstance(v, bool) or (v is not None and not isinstance(v, (str, int, float))):
        raise ErroFerramenta(f"{campo.capitalize()} precisa ser um texto.")
    t = srv.text(v, limite, campo, required=obrig)
    return t if linhas else " ".join(t.split())


def _valor(srv, v):
    if isinstance(v, bool):
        raise ErroFerramenta("Valor inválido: use um número, como 1200 ou 1200.50.")
    return srv.parse_value(v)


def _qtd(srv, v) -> str:
    if isinstance(v, bool):
        raise ErroFerramenta("Quantidade inválida: use um número ou um texto curto, como 2 ou 3 pares.")
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return _texto(srv, v, 30, "quantidade") or "1"


def _nomes_comodos(srv, rooms) -> str:
    nomes = [f"{r.get('name') or r['id']} ({r.get('code') or r['id']})" for r in sorted(rooms, key=lambda r: r.get("order", 0))]
    if srv.bens_enabled() and not any(r.get("kind") == "bens" for r in rooms):
        nomes.append("Bens (casa, terreno, carro)")
    if srv.consumiveis_enabled() and not any(r.get("kind") == "consumiveis" for r in rooms):
        nomes.append("Consumíveis (o que se gasta)")
    return ", ".join(nomes) or "nenhum (crie um com inventario_novo_comodo)"


def _achar_comodo(srv, v, criar_bens=False):
    """Pelo id, pelo código ou pelo nome (inteiro ou só um pedaço, se for um só). "Bens" é a área do que fica fora de casa:
    com criar_bens, é criada como na tela (o primeiro bem cria a área)."""
    rooms, _ = srv.visible_data()
    s = str(v if v is not None and not isinstance(v, (dict, list)) else "").strip()
    if not s:
        raise ErroFerramenta(f"Falta o cômodo. Os cômodos: {_nomes_comodos(srv, rooms)}.")
    f = srv.fold(s)
    r = (next((r for r in rooms if r["id"] == s), None) or next((r for r in rooms if srv.fold(r.get("code") or "") == f), None)
         or next((r for r in rooms if srv.fold(r.get("name") or "") == f), None))
    if not r:
        parte = [r for r in rooms if f and f in srv.fold(r.get("name") or "")]
        r = parte[0] if len(parte) == 1 else None
    if not r and f in ("bens", "bem", "fora de casa"):
        if not srv.bens_enabled():
            raise ErroFerramenta("Os bens estão desligados no InventarIA (Mais › Configurações › Opções › Usar bens).")
        r = srv.STORE.bens_room()
        if not r and criar_bens:
            return "@bens"  # quem grava cria a área depois de conferir o resto
    if not r and f in ("consumiveis", "consumivel", "consumo"):  # 1.78.0: a área do que se gasta
        if not srv.consumiveis_enabled():
            raise ErroFerramenta("Os consumíveis estão desligados no InventarIA (Mais › Configurações › Opções › Usar consumíveis).")
        r = srv.STORE.consumiveis_room()
        if not r and criar_bens:
            return "@consumiveis"
    if not r:
        raise ErroFerramenta(f"Cômodo não encontrado: {s}. Os cômodos: {_nomes_comodos(srv, rooms)}.")
    return r


def _eh_cons(srv, it) -> bool:
    return (srv.STORE.room(it.get("room")) or {}).get("kind") == "consumiveis"


def _duracao(srv, v) -> int:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0 or v > 3650 or int(v) != v:
        raise ErroFerramenta("duracao_dias: um número inteiro de dias, de 0 a 3650 (7, 15, 30, 90, 180 ou 365 são os atalhos da tela; qualquer outro número vale).")
    return int(v)


def _embalagem(srv, a) -> dict:
    """1.226.0, IN-R46: a validade e o lote que vieram, como o Store guarda; vazio tira."""
    try:
        return {k: limpa(a[k]) for k, limpa in (("validade", srv.clean_validade), ("lote", srv.clean_lote)) if k in a}
    except srv.ApiError as e:
        raise ErroFerramenta(e.msg) from None


def _sem_valor(x, n=""):
    """1.82.0: um consumível não tem valor nem quantidade (a IA lê o porquê e manda de novo, com a duração)."""
    v, q = x.get("valor"), str(x.get("quantidade") or "").strip()
    if (isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0) or q not in ("", "1"):
        raise ErroFerramenta(f"{n}Um consumível não tem valor nem quantidade: mande duracao_dias (quanto costuma durar), sem valor e sem quantidade.")


def _achar_categoria(srv, v, cons: bool = False, soltas: list | None = None) -> str:
    cats = srv.STORE.cons_cats() if cons else srv.STORE.cats()
    s = str(v if v is not None and not isinstance(v, (dict, list, bool)) else "").strip()
    if not s:
        return srv.CONS_OUTROS if cons else "outros"
    f = srv.fold(s)
    c = next((c for c in cats if c["id"] == s), None) or next((c for c in cats if srv.fold(c["name"]) == f), None)
    if not c:
        parte = [c for c in cats if f and (f in srv.fold(c["name"]) or f in c["id"])]
        c = parte[0] if len(parte) == 1 else None
    if not c and soltas is not None:
        # 1.94.0 (o dono, depois do Sim: "Não deu: Categoria não encontrada: Consumíveis", "toda hora isso de não achar"): uma
        # categoria que não existe não trava o cadastro: o item fica em Outros, como na tela quando ninguém escolhe. 1.226.1: e a
        # resposta diz qual (entra em soltas)
        soltas.append(" ".join(s.split())[:40])
        return srv.CONS_OUTROS if cons else "outros"
    if not c:
        todas = ", ".join(f"{c['name']} ({c['id']})" for c in cats)
        raise ErroFerramenta(f"Categoria não encontrada: {s}. As categorias{' dos consumíveis' if cons else ''}: {todas}.")
    return c["id"]


def _achar_item(srv, v, arquivados=False):
    s = str(v if v is not None and not isinstance(v, (dict, list, bool)) else "").strip()
    if not s:
        raise ErroFerramenta("Falta o id do item.")
    _, items = srv.visible_data(arquivados=arquivados)
    low = s.lower()
    it = (next((i for i in items if i.get("id") == s), None) or next((i for i in items if str(i.get("id") or "").lower() == low), None)
          or next((i for i in items if srv.STORE.tag(i).lower() == low), None)
          or next((i for i in items if any(j["id"].lower() == low for j in srv.juntar.clean_joined(i.get("joined")))), None))  # 1.224.0: o id de um que entrou nele
    if not it:
        raise ErroFerramenta(f"Item não encontrado: {s}. Busque o id com inventario_buscar_itens.")
    return it


def _de_antes(srv, it) -> list:
    """1.224.0: os nomes dos que o Juntar pôs neste item, sem o dele."""
    return [n for n in dict.fromkeys(j["name"] for j in srv.juntar.clean_joined(it.get("joined"))) if n and srv.fold(n) != srv.fold(it.get("name") or "")]


def _nome_comodo(srv, rid) -> str:
    return (srv.STORE.room(rid) or {}).get("name") or rid or ""


def _area(room) -> str:
    """"bens" ou "consumiveis" se o cômodo é uma área do sistema (ou o pedido de criar uma: "@bens"); senão ""."""
    if isinstance(room, str):
        return room[1:] if room.startswith("@") else ""
    return (room or {}).get("kind") or ""


def _criar_area(srv, room):
    return srv.STORE.create_room({"kind": room[1:]}) if isinstance(room, str) else room


def _zona_ok(srv, room, zona_dada: bool):
    if not zona_dada:
        return
    if not srv.zones_enabled():
        raise ErroFerramenta("As zonas estão desligadas no InventarIA (Mais › Configurações › Opções › Usar zonas). Mande sem a zona.")
    if _area(room):
        raise ErroFerramenta(("Um bem" if _area(room) == "bens" else "Um consumível") + " não tem zona. Mande sem a zona.")


def _linha(srv, it, cats=None, taxas=None) -> dict:
    """Um item numa lista: o que a IA precisa para falar dele e achá-lo de novo."""
    cats = cats if cats is not None else srv.STORE.cat_map()
    out = {"id": it["id"], "codigo": srv.STORE.tag(it), "nome": it.get("name") or "", "comodo": _nome_comodo(srv, it.get("room"))}
    if srv.zones_enabled() and it.get("zone"):
        out["zona"] = it["zone"]
    if _eh_cons(srv, it):  # 1.78.0: o que é e para que serve, para achar pelo uso; 1.82.0: a duração, sem quantidade e sem valor
        out["categoria"] = srv.STORE.cat_of(it)
        out["tipo"] = "consumível"
        if srv.used_in(it):  # 1.88.0: Consumíveis por cômodo
            out["usado_em"] = srv.used_in_text(it)
        if srv.clean_dur(it.get("dur")):
            out["duracao"], out["duracao_dias"] = srv.dur_text(it.get("dur")), srv.clean_dur(it.get("dur"))
            if srv.dur_until(it):  # 1.83.0: até quando dura
                out["dura_ate"] = srv.dur_until(it)
        if srv.validade_de(it):  # 1.226.0
            out["validade"] = srv.validade_de(it)
        out["vencimento"] = dict(VENCE)[vence_grupo(srv.fim_de(it), srv.news_today())]  # o grupo do Vencimento da tela
        d = " ".join(str(it.get("details") or "").split())
        if d:
            out["para_que_serve"] = d[:240]
        if it.get("archived"):  # 1.157.0
            out["arquivado_em"] = str(it["archived"])[:10]
        g = srv.clean_gosto(it.get("gosto"))
        if g:  # 1.178.0: o Amei ou o Odiei, com o porquê
            out["gosto"] = g["v"]
            if g.get("por"):
                out["por_que"] = g["por"]
        return out
    out["categoria"] = cats.get(it.get("cat"), cats.get("outros", "Outros"))
    if str(it.get("qty") or "1") != "1":
        out["quantidade"] = it.get("qty")
    if srv.warranty_days(it) is not None:  # 1.113.0: a Garantia até
        out["garantia_ate"], out["garantia_dias"] = it["warranty"], srv.warranty_days(it)
    if it.get("sale"):  # 1.115.0: à venda
        out["a_venda"] = True
        if it["sale"].get("price"):
            out["preco_pedido"] = _num(it["sale"]["price"])
        if it["sale"].get("note"):
            out["observacao_da_venda"] = it["sale"]["note"]
    if it.get("lentTo"):  # 1.224.0: com quem está
        out["emprestado_para"], out["emprestado_desde"] = it["lentTo"], it.get("lentAt") or ""
    out["valor"] = _v(srv, it, taxas)
    if taxas:
        out["valor_gravado"] = _num(it.get("value"))
    return out


def _frase(srv, it) -> str:
    """Uma linha para a resposta de uma gravação: Abajur (SAL-013, Sala de estar, R$ 120, id sal-013)."""
    bits = [srv.STORE.tag(it), _nome_comodo(srv, it.get("room"))]
    if srv.zones_enabled() and it.get("zone"):
        bits.append(f"zona {it['zone']}")
    if _eh_cons(srv, it):  # 1.82.0: a duração, sem quantidade e sem valor
        if srv.clean_dur(it.get("dur")):
            bits.append(f"dura {srv.dur_text(it.get('dur'))}" + (f", até {srv.dia_br(srv.dur_until(it))}" if srv.dur_until(it) else ""))
        if srv.validade_de(it):
            bits.append(f"validade {srv.dia_br(srv.validade_de(it))}")
        bits.append(f"id {it['id']}")
        return f"{it.get('name') or ''} ({', '.join(bits)})"
    if str(it.get("qty") or "1") != "1":
        bits.append(f"quantidade {it['qty']}")
    bits += [srv._money(it.get("value")), f"id {it['id']}"]
    return f"{it.get('name') or ''} ({', '.join(bits)})"


def _quem(pessoa, cliente) -> str | None:
    """Quem fez, como a tela guarda (Cadastrado por, Alterado por): a pessoa que conectou o Claude, ou o cliente."""
    nome = pessoa.get("nome") if isinstance(pessoa, dict) else None
    nome = " ".join(str(nome or "").split()) or " ".join(str(cliente or "").split())
    return nome[:60] or None


# ---------------------------------------------------------------- leitura

def _dias_txt(n: int, passado: str, futuro: str) -> str:
    """«acabou ontem», «acabou há 3 dias», «acaba hoje», «acaba amanhã», «acaba em 5 dias»."""
    if n < 0:
        return f"{passado} ontem" if n == -1 else f"{passado} há {-n} dias"
    return f"{futuro} hoje" if n == 0 else f"{futuro} amanhã" if n == 1 else f"{futuro} em {n} dias"


def _agora(srv) -> str:
    """1.117.0 (o dono, no CorrerIA: "colocar algumas coisas do tipo agora com os dados da tela cheia, para que o correria vire
    uma centralzinha de infos"): o que vale agora, em linhas curtas, para o Agora do CorrerIA: {linhas: [{texto, detalhe?,
    tom?: atrasado|hoje}], total}. Os consumíveis que acabaram ou acabam em AGORA_ACABA dias (o Dura até ou a validade) e as garantias
    que acabam em AGORA_GARANTIA dias; o que já passou primeiro, depois o de hoje, depois o resto pela data. 1.215.0: o que já
    está na lista de compras do EconomIA diz isso no detalhe e no na_lista; as notas fiscais por lançar (AGORA_NOTAS linhas) e as
    novidades que ninguém leu (AGORA_NOVAS), sem tirar o lugar dos outros: os recalls na frente de tudo, as notas e as outras
    novidades no fim; notas_por_lancar e novidades_para_ler dizem quantas são."""
    from datetime import date
    hoje = srv.news_today()
    na_lista = srv.lista_sabida(srv.consumiveis_acabando(AGORA_ACABA))
    itens = []
    for it in srv.visible_data()[1]:
        nome = " ".join(str(it.get("name") or "").split())[:90] or "(sem nome)"
        if _eh_cons(srv, it):
            fim = srv.fim_de(it)
            n = (date.fromisoformat(fim) - hoje).days if fim else None
            if n is not None and n <= AGORA_ACABA:
                tom = "atrasado" if n < 0 else "hoje" if n == 0 else ""
                na = it["id"] in na_lista
                itens.append((n, {"texto": nome, "detalhe": _dias_txt(n, *(("venceu", "vence") if srv.pela_validade(it) else ("acabou", "acaba"))) + (" · na lista de compras" if na else ""),
                                  **({"tom": tom} if tom else {}), "tipo": "consumivel", **({"na_lista": True} if na else {})}))
        else:
            n = srv.warranty_days(it)
            if n is not None and 0 <= n <= AGORA_GARANTIA:
                itens.append((n, {"texto": nome, "detalhe": "garantia " + _dias_txt(n, "acabou", "acaba"), **({"tom": "hoje"} if n == 0 else {}), "tipo": "garantia"}))
    itens.sort(key=lambda x: x[0])
    conta, cabem = {}, []
    for _, linha in itens:
        conta[linha["tipo"]] = conta.get(linha["tipo"], 0) + 1
        if conta[linha["tipo"]] <= AGORA_MAX:
            cabem.append(linha)
    notas = srv.notas_por_lancar()
    papel = [{"texto": n["emitente"][:90], "detalhe": " · ".join(x for x in (
        "confira no GerencIA se o gasto entrou" if n.get("gasto_duvida") else "falta lançar o gasto no GerencIA" if n.get("falta_gasto") else "nota por lançar", n["data"],
        f"{n['qtd_itens']} {'item' if n['qtd_itens'] == 1 else 'itens'}", f"R$ {n['total']:.2f}".replace(".", ",")) if x), "tipo": "nota"} for n in notas[:AGORA_NOTAS]]
    novas = srv.novas_por_ler()
    ler = [{"texto": n["nome"][:90], "detalhe": n["titulo"][:90] if n.get("recall") else f"novidade: {n['titulo'][:80]}",
            **({"tom": "atrasado"} if n.get("recall") else {}), "tipo": "recall" if n.get("recall") else "novidade"} for n in novas[:AGORA_NOVAS]]
    return _json({"linhas": [x for x in ler if x["tipo"] == "recall"] + cabem + papel + [x for x in ler if x["tipo"] == "novidade"],
                  "total": len(itens) + len(notas) + len(novas), **({"notas_por_lancar": len(notas)} if notas else {}),
                  **({"novidades_para_ler": len(novas)} if novas else {})})


def _resumo(srv) -> str:
    rooms, items = srv.visible_data(consumiveis=False)  # o patrimônio; os consumíveis vêm à parte, no fim
    consumiveis = [i for i in srv.visible_data()[1] if (srv.STORE.room(i.get("room")) or {}).get("kind") == "consumiveis"]
    cats = srv.STORE.cat_map()
    taxas = _taxas(srv)
    val = lambda i: _bruto(srv, i, taxas)  # noqa: E731
    zonas = srv.zones_enabled()
    por_comodo = {}
    for it in items:
        por_comodo.setdefault(it.get("room"), []).append(it)
    comodos, bens = [], None
    for r in sorted(rooms, key=lambda r: r.get("order", 0)):
        its = por_comodo.get(r["id"], [])
        c = {"id": r["id"], "codigo": r.get("code") or "", "nome": r.get("name") or r["id"], "itens": len(its),
             "valor": round(sum(val(i) for i in its), 2)}
        if r.get("kind") == "bens":
            grupos = {}
            for i in its:
                g = cats.get(i.get("cat")) if i.get("cat") in ("imoveis", "veiculos") else "Outros"
                grupos[g] = round(grupos.get(g, 0) + val(i), 2)
            bens = dict(c, por_tipo=grupos)
            continue
        if zonas:
            zs = []
            for i in sorted(its, key=lambda i: i.get("seq") or 0):
                z = " ".join(str(i.get("zone") or "").split())
                if z and z not in zs:
                    zs.append(z)
            c["zonas"] = zs
        comodos.append(dict(c, **_conferido(srv, r)))
    total = round(sum(val(i) for i in items), 2)
    out = {"total": total, "itens": len(items)}
    if taxas:
        out["valores"] = "de hoje, como na tela (Valor de hoje ligado: a depreciação do GerencIA)"
    if bens is not None:
        out["dentro_de_casa"] = round(sum(val(i) for i in items if i.get("room") != bens["id"]), 2)
    out["comodos"] = comodos
    if srv.bens_enabled():
        out["bens"] = bens or {"itens": 0, "valor": 0, "obs": "Ainda sem bens: o primeiro cadastrado com comodo Bens cria a área."}
    conta = {}
    for i in items:
        k = i.get("cat") if i.get("cat") in cats else "outros"
        n, v = conta.get(k, (0, 0.0))
        conta[k] = (n + 1, v + val(i))
    out["categorias"] = [{"id": k, "nome": v, "itens": conta.get(k, (0, 0))[0], "valor": round(conta.get(k, (0, 0.0))[1], 2)} for k, v in cats.items()]
    out["mais_valiosos"] = [_linha(srv, i, cats, taxas) for i in sorted(items, key=lambda i: -val(i))[:MAX_RESUMO]]
    out["ultimos_cadastrados"] = [dict(_linha(srv, i, cats, taxas), cadastrado_em=str(i.get("createdAt") or "")[:10])
                                  for i in sorted(items, key=lambda i: str(i.get("createdAt") or ""), reverse=True)[:MAX_RESUMO]]
    if srv.consumiveis_enabled():
        out["categorias_consumiveis"] = [{"id": c["id"], "nome": c["name"]} for c in srv.STORE.cons_cats()]
        out["consumiveis"] = {"itens": len(consumiveis), "obs": "O que se gasta e se compra de novo; fora do total, sem quantidade e sem valor: "
                                                                 "com a duração estimada (duracao_dias). Cadastre com comodo Consumíveis.",
                              "lista": [_linha(srv, i, cats, taxas) for i in sorted(consumiveis, key=lambda i: i.get("seq") or 0)[:MAX_RESUMO * 3]]}
    out["opcoes"] = {"zonas": zonas, "itens_da_casa": srv.itens_enabled(), "bens": srv.bens_enabled(), "consumiveis": srv.consumiveis_enabled(),
                     "consumiveis_por_comodo": srv.cons_comodo_enabled(), "novidades": srv.news_enabled(), "garantia": srv.garantia_enabled()}
    return _json(out)


def _usado_em(srv, v):
    """1.88.0: os ids dos cômodos onde o consumível é usado ([] tira). Só com Consumíveis por cômodo ligado.
    1.91.0: mais de um, separados por ponto e vírgula («Cozinha; Lavanderia») ou numa lista."""
    if not srv.cons_comodo_enabled():
        raise ErroFerramenta("usado_em: os Consumíveis por cômodo estão desligados no InventarIA (Mais › Configurações › Opções). Mande sem usado_em.")
    nomes = v if isinstance(v, list) else str(v or "").split(";")
    ids = []
    for nome in (str(x).strip() for x in nomes):
        if not nome:
            continue
        room = _achar_comodo(srv, nome)
        if isinstance(room, str) or _area(room):
            raise ErroFerramenta("usado_em: um cômodo da casa (não Bens nem Consumíveis).")
        if room["id"] not in ids:
            ids.append(room["id"])
    return ids


def _item_das_tarefas(srv, a):
    if not srv.resolvia_on():
        raise ErroFerramenta("Ligue Usar equipamentos no ResolvIA (Mais › Configurações › Integrações › InventarIA) para ver e criar tarefas dos itens.")
    with srv.STORE.lock:
        it = dict(_achar_item(srv, a.get("id")))
        if _eh_cons(srv, it):
            raise ErroFerramenta("Um consumível não tem tarefas no ResolvIA: vale num item da casa ou num bem.")
    return it


def _fipe(srv, a) -> str:
    """1.114.0: o valor na Tabela FIPE de agora, de um bem com o código ou de um código e ano; só lê."""
    it = None
    if a.get("id") not in (None, ""):
        with srv.STORE.lock:
            it = dict(_achar_item(srv, a["id"]))
        if not it.get("fipe"):
            raise ErroFerramenta("Esse item não tem o código da Tabela FIPE: mande codigo e ano, ou guarde com inventario_editar_item (fipe).")
        cod, ano = it["fipe"], int(it.get("fipeYear") or 0)
    else:
        cod, ano = srv.fipe.codigo(a.get("codigo")), srv.fipe.ano(a.get("ano"))
        if not cod or not ano:
            raise ErroFerramenta("Mande o id de um bem com o código FIPE, ou codigo (como 005340-6) e ano.")
    r = srv.fipe_de(cod, ano)
    out = {"codigo": r["codigo"], "ano": r["ano"], "veiculo": " ".join(x for x in (r["marca"], r["modelo"]) if x), "tabela_de": r["mes"]}
    if r["valor"]:
        out["valor_fipe"] = r["valor"]
        if r["combustivel"]:
            out["combustivel"] = r["combustivel"]
    else:
        out["aviso"] = f"O código não tem o ano {ano} na tabela."
        out["anos_do_codigo"] = r["anos"]
    if it:
        out["item"], out["id"], out["valor_gravado"] = it.get("name") or "", it["id"], it.get("value") or 0
        if r["valor"] and out["valor_gravado"]:
            out["diferenca"] = round(r["valor"] - out["valor_gravado"], 2)
    out["nota"] = "Referência de mercado da FIPE, pela BrasilAPI. O valor do bem só muda se a pessoa pedir."
    return _json(out)


def _tarefas_do_item(srv, a) -> str:
    """1.113.0: as Tarefas no ResolvIA da ficha do item (resolvia_tarefas) e as listas do Nova tarefa (resolvia_listas)."""
    it = _item_das_tarefas(srv, a)
    ts = srv.resolvia_tarefas(it["id"])
    return _json({"item": it.get("name") or "", "id": it["id"],
                  "tarefas": [{"tarefa": t["tarefa"], "lista": t["nome_lista"], **({"prazo": t["prazo"]} if t.get("prazo") else {}),
                               **({"iguais": t["iguais"]} if t.get("iguais") else {})} for t in ts],
                  "listas": [{"id": x["id"], "nome": x["nome"], "aceita_prazo": bool(x.get("prazo"))} for x in srv.resolvia_listas()]})


def _criar_tarefa_do_item(srv, a, quem) -> str:
    it = _item_das_tarefas(srv, a)
    listas = srv.resolvia_listas()
    v = " ".join(str(a.get("lista") or "").split())
    if v:
        n = srv.fold(v)
        achadas = [x for x in listas if x["id"] == v] or [x for x in listas if srv.fold(x["nome"]) == n] or [x for x in listas if n in srv.fold(x["nome"])]
    else:
        achadas = listas if len(listas) == 1 else []
    if len(achadas) != 1:
        raise ErroFerramenta(("Lista não encontrada" if v and not achadas else "Diga a lista") + ". As listas do ResolvIA: " + (", ".join(x["nome"] for x in listas) or "nenhuma") + ".")
    r = srv.resolvia_nova({"item": it["id"], "lista": achadas[0]["id"], "tarefa": a.get("tarefa"), "prazo": a.get("prazo") or ""}, quem)
    return (f"{'A tarefa já existia' if r['ja_existia'] else 'Tarefa criada'} em {r['nome_lista']}: {r['tarefa']}"
            + (f", para {srv.dia_br(a['prazo'])}" if a.get("prazo") and not r["ja_existia"] else "")
            + (f", ligada a {it.get('name')}." if r["ligada"] else f". O ResolvIA não respondeu: a ligação com {it.get('name')} {'e o prazo vão' if r.get('prazo_depois') else 'vai'} depois."))


def _concluir_tarefa_do_item(srv, a, quem) -> str:
    """1.156.0: o ✓ das Tarefas no ResolvIA da ficha (resolvia_concluir), achando a tarefa pelo nome (e a lista)."""
    it = _item_das_tarefas(srv, a)
    ts = srv.resolvia_tarefas(it["id"])
    n, v = srv.fold(" ".join(str(a.get("tarefa") or "").split())), " ".join(str(a.get("lista") or "").split())
    achadas = [t for t in ts if srv.fold(t["tarefa"]) == n] or [t for t in ts if n and n in srv.fold(t["tarefa"])]
    if v:
        lv = srv.fold(v)
        achadas = [t for t in achadas if t["lista"] == v or srv.fold(t["nome_lista"]) == lv]
    if len(achadas) != 1:
        abertas = "; ".join(f"{t['tarefa']} ({t['nome_lista']})" for t in ts) or "nenhuma"
        raise ErroFerramenta(("Diga a lista" if achadas else "Tarefa não encontrada") + ". As tarefas abertas do item: " + abertas + ".")
    t = achadas[0]
    r = srv.resolvia_concluir({"item": it["id"], "lista": t["lista"], "uid": t.get("uid") or "", "tarefa": t["tarefa"]}, quem)
    return f"Tarefa concluída em {r['nome_lista']}: {r['tarefa']} ({it.get('name')})."


GARANTIA_OFF = "A garantia está desligada. Para usar, ligue Controlar garantia em Mais › Configurações › Opções (ou mudar_opcoes com garantia)."


def _garantia(srv, v, cons=False) -> str:
    """1.113.0: a Garantia até (AAAA-MM-DD ou DD/MM/AAAA; vazio tira), só num item da casa ou num bem."""
    if not srv.garantia_enabled():  # 1.124.0: a opção Controlar garantia
        raise ErroFerramenta(GARANTIA_OFF)
    if cons:
        raise ErroFerramenta("Um consumível não tem garantia: garantia_ate vale num item da casa ou num bem.")
    try:
        return srv.clean_warranty(v)
    except srv.ApiError as e:
        raise ErroFerramenta("garantia_ate: uma data, AAAA-MM-DD (" + e.msg + ")") from None


def _dia(srv, v, campo: str) -> str:
    """1.215.0: um dia (AAAA-MM-DD ou DD/MM/AAAA) de um período; "" sem ele."""
    try:
        return srv.clean_warranty(v)
    except srv.ApiError:
        raise ErroFerramenta(f"{campo}: uma data, AAAA-MM-DD.") from None


def _buscar(srv, a) -> str:
    arq = a.get("arquivados")
    if arq not in (None, "", True, False):
        raise ErroFerramenta("arquivados é true ou false.")
    gosto = {"amei": "amei", "odiei": "odiei"}.get(a.get("gosto")) if a.get("gosto") not in (None, "") else None
    if a.get("gosto") not in (None, "") and not gosto:
        raise ErroFerramenta("gosto: amei ou odiei.")
    rooms, items = srv.visible_data(arquivados=arq is True or (gosto is not None and arq is None))  # 1.178.0: o amado arquivado também
    if gosto:
        items = [i for i in items if (srv.clean_gosto(i.get("gosto")) or {}).get("v") == gosto]
    if arq is True:  # 1.157.0: só os consumíveis arquivados
        items = [i for i in items if i.get("archived")]
    cats = srv.STORE.cat_map()
    room = _achar_comodo(srv, a["comodo"], criar_bens=True) if a.get("comodo") not in (None, "") else None
    if isinstance(room, str):  # a área (Bens ou Consumíveis) ainda não existe: nenhum
        room = {"id": None}
    cat = None
    if a.get("categoria") not in (None, ""):
        try:
            cat = _achar_categoria(srv, a["categoria"])
        except ErroFerramenta:
            if not srv.consumiveis_enabled():
                raise
            cat = _achar_categoria(srv, a["categoria"], cons=True)  # 1.82.0: uma categoria dos consumíveis
    vmin = _valor(srv, a["valor_min"]) if a.get("valor_min") not in (None, "") else None
    vmax = _valor(srv, a["valor_max"]) if a.get("valor_max") not in (None, "") else None
    sem_foto = a.get("sem_foto")
    if sem_foto not in (None, "", True, False):
        raise ErroFerramenta("sem_foto é true ou false.")
    falta = a.get("falta") if a.get("falta") not in (None, "", []) else None
    if falta is not None:
        falta = {falta} if isinstance(falta, str) else set(falta) if isinstance(falta, list) and all(isinstance(x, str) for x in falta) else {""}
        if falta - set(FALTA):
            raise ErroFerramenta("falta: foto, valor, nota (uma ou mais).")
        if not srv.itens_enabled():
            raise ErroFerramenta(DESLIGADO["areas"])
    acaba = a.get("acaba_em_dias")
    if acaba is not None and (isinstance(acaba, bool) or not isinstance(acaba, (int, float)) or acaba != int(acaba) or not 0 <= acaba <= 3650):
        raise ErroFerramenta("acaba_em_dias: de 0 a 3650 (7 é esta semana).")
    ate = (srv.news_today() + timedelta(days=int(acaba))).isoformat() if acaba is not None else None
    # 1.215.0 (o dono: "filtros por data também precisam de um Outro"): um período qualquer do Dura até, como o Outro da tela
    p_de, p_ate = (_dia(srv, a.get(k), k) for k in ("acaba_de", "acaba_ate"))
    if p_de and p_ate and p_de > p_ate:
        raise ErroFerramenta("acaba_de é depois de acaba_ate.")
    vence = a.get("vencimento")
    if vence not in (None, "") and vence not in dict(VENCE):
        raise ErroFerramenta("vencimento: " + ", ".join(k for k, _ in VENCE) + ".")
    gar = a.get("garantia_em_dias")
    if gar is not None and (isinstance(gar, bool) or not isinstance(gar, (int, float)) or gar != int(gar) or not 0 <= gar <= 3650):
        raise ErroFerramenta("garantia_em_dias: de 0 a 3650 (60 é os próximos dois meses).")
    if (gar is not None or a.get("ordem") == "garantia") and not srv.garantia_enabled():
        raise ErroFerramenta(GARANTIA_OFF)
    if vmin is not None and vmax is not None and vmax < vmin:
        raise ErroFerramenta("valor_max é menor que valor_min.")
    zonas = srv.zones_enabled()
    zona = srv.fold(" ".join(str(a.get("zona") or "").split())) if a.get("zona") not in (None, "") else None
    if zona is not None and not zonas:
        raise ErroFerramenta("As zonas estão desligadas no InventarIA. Busque sem a zona.")
    palavras = [srv.fold(w) for w in str(a.get("texto") or "").split()][:12]
    usado = (_usado_em(srv, a["usado_em"]) or None) if a.get("usado_em") not in (None, "") else None
    ordem = a.get("ordem") or ("acaba" if ate or vence or p_de or p_ate else "garantia" if gar is not None else "codigo")
    if ordem not in ("codigo", "valor", "nome", "recentes", "acaba", "garantia"):
        raise ErroFerramenta("ordem: codigo, valor, nome, recentes, acaba ou garantia.")
    lim = a.get("limite", PADRAO_LISTA)
    if isinstance(lim, bool) or not isinstance(lim, (int, float)) or not 1 <= int(lim) <= MAX_LISTA:
        raise ErroFerramenta(f"limite: de 1 a {MAX_LISTA}.")
    taxas = _taxas(srv)
    achados = []
    for it in items:
        if room and it.get("room") != room["id"]:
            continue
        if usado and not (_eh_cons(srv, it) and set(usado) & set(srv.STORE.home_rooms(it.get("usedIn")))):
            continue
        if cat and (cat.startswith("c-") != _eh_cons(srv, it) or
                    ((it.get("cat") if it.get("cat") in srv.STORE.cons_cat_map() else srv.CONS_OUTROS) if _eh_cons(srv, it)
                     else (it.get("cat") if it.get("cat") in cats else "outros")) != cat):
            continue
        v = _v(srv, it, taxas)
        if (vmin is not None and v < vmin) or (vmax is not None and v > vmax):
            continue
        if sem_foto and (it.get("photos") or []):
            continue
        if falta and ((srv.STORE.room(it.get("room")) or {}).get("kind") or not falta & falta_no(srv, it)):
            continue
        if a.get("a_venda") is True and not it.get("sale"):
            continue
        if a.get("emprestados") is True and (_eh_cons(srv, it) or not it.get("lentTo")):
            continue
        fim = srv.fim_de(it) if _eh_cons(srv, it) else ""  # 1.226.0: o Dura até ou a validade
        if ate and not (fim and fim <= ate):
            continue
        if (p_de or p_ate) and not (fim and (p_de or "") <= fim <= (p_ate or "9999")):
            continue
        if vence and not (_eh_cons(srv, it) and vence_grupo(fim, srv.news_today()) == vence):
            continue
        if gar is not None and not (not _eh_cons(srv, it) and srv.warranty_days(it) is not None and 0 <= srv.warranty_days(it) <= int(gar)):
            continue
        if zona is not None and zona not in srv.fold(it.get("zone") or ""):
            continue
        if palavras:  # como a busca da tela (matches no app.js), mais a observação
            onde = srv.fold(" ".join(str(x or "") for x in (it.get("name"), it.get("details"), it.get("zone") if zonas else "", it.get("flag"), it.get("lote"), it.get("lentTo"), *_de_antes(srv, it),
                                                            _nome_comodo(srv, it.get("room")), srv.STORE.tag(it), cats.get(it.get("cat"), ""))))
            if not all(w in onde for w in palavras):
                continue
        achados.append(it)
    order = {r["id"]: r.get("order", 0) for r in rooms}
    if ordem == "valor":
        achados.sort(key=lambda i: -_v(srv, i, taxas))
    elif ordem == "nome":
        achados.sort(key=lambda i: srv.fold(i.get("name") or ""))
    elif ordem == "recentes":
        achados.sort(key=lambda i: str(i.get("createdAt") or ""), reverse=True)
    elif ordem == "garantia":  # 1.113.0: a garantia que acaba antes primeiro; sem garantia, no fim
        achados.sort(key=lambda i: str(i.get("warranty") or "9999"))
    elif ordem == "acaba":  # 1.111.0: os que acabam antes primeiro; sem duração, no fim
        achados.sort(key=lambda i: (srv.fim_de(i) if _eh_cons(srv, i) else "") or "9999")
    else:
        achados.sort(key=lambda i: (order.get(i.get("room"), 999), i.get("seq") or 0))
    mostrar = achados[:int(lim)]
    fora = {r["id"] for r in rooms if r.get("kind") == "consumiveis"}  # os consumíveis não entram na soma (fora do patrimônio)
    return _json({"encontrados": len(achados), "mostrando": len(mostrar), "valor_total": round(sum(_bruto(srv, i, taxas) for i in achados if i.get("room") not in fora), 2),
                  "itens": [_linha(srv, i, cats, taxas) for i in mostrar]})


ORIGENS = {"foto": "catalogado por foto", "informado": "valor informado", "ia": "leitura por IA", "voz": "cadastro por voz",
           "manual": "cadastro manual", "correria": "pelo CorrerIA", "aparelhos": "do Home Assistant"}


NOVIDADE_TIPO = {"atualizacao": "atualização", "lancamento": "lançamento", "sucessor": "modelo novo", "recall": "recall",
                 "suporte": "fim de suporte", "outro": "outro"}


def _novidades(srv, a) -> str:
    """1.98.0: as novidades guardadas (o que a tela Novidades mostra), sem as que a pessoa apagou nem as de um item que não
    aparece (um tipo desligado). Não confere nada: lê o arquivo."""
    if not srv.news_enabled():
        raise ErroFerramenta("As Novidades estão desligadas no InventarIA (Mais › Configurações › Opções › Novidades).")
    rooms, items = srv.visible_data(consumiveis=False)
    room = _achar_comodo(srv, a["comodo"]) if a.get("comodo") not in (None, "") else None
    if isinstance(room, str):
        room = {"id": None}
    limite = a.get("limite")
    if limite in (None, ""):
        limite = 12
    if not isinstance(limite, int) or isinstance(limite, bool) or not 1 <= limite <= 30:
        raise ErroFerramenta("limite vai de 1 a 30.")
    so_novas = a.get("so_novas")
    if so_novas not in (None, "", True, False):
        raise ErroFerramenta("so_novas é true ou false.")
    d = srv.news_read()
    nomes = {r["id"]: r["name"] for r in rooms}
    saida, conferidos, quando = [], 0, ""
    for it in items:
        if room and it.get("room") != room["id"]:
            continue
        v = d["itens"].get(it["id"])
        news = v.get("news") if isinstance(v, dict) else None
        if not isinstance(news, dict):
            continue
        conferidos += 1
        quando = max(quando, str(v.get("at") or ""))
        fora = srv.news_fora(srv.news_group_ids(it["id"]))
        for n in news.get("novidades") or []:
            if not isinstance(n, dict) or fora.intersection(srv.news_keys(n)) or (so_novas and not n.get("nova")):
                continue
            saida.append({"item": it["name"], "id": it["id"], "comodo": nomes.get(it.get("room"), ""), "tipo": NOVIDADE_TIPO.get(n.get("tipo"), "outro"),
                          "titulo": n.get("titulo") or "", "resumo": n.get("resumo") or "", "data": n.get("data") or "", "fonte": n.get("fonte") or "",
                          **({"boato": True} if n.get("boato") else {}), **({"nova": True} if n.get("nova") else {})})
    saida.sort(key=lambda x: (not x.get("nova"), -int("".join(c for c in (x["data"] + "0000-00-00")[:10] if c.isdigit()) or 0), x["item"]))
    out = {"total": len(saida), "itens_conferidos": conferidos, "novidades": saida[:limite]}
    if quando:
        out["conferido_em"] = quando[:10]
    if not conferidos:
        out["aviso"] = "Nenhum equipamento teve as novidades conferidas ainda (na tela: Mais › Novidades › Conferir)."
    return _json(out)


def _ver(srv, a) -> str:
    it = _achar_item(srv, a.get("id"), arquivados=True)
    cats = srv.STORE.cat_map()
    room = srv.STORE.room(it.get("room")) or {}
    out = {"id": it["id"], "codigo": srv.STORE.tag(it), "nome": it.get("name") or "",
           "comodo": {"id": room.get("id") or it.get("room"), "codigo": room.get("code") or "", "nome": room.get("name") or it.get("room")}}
    if room.get("kind") == "bens":
        out["comodo"]["obs"] = "Bens: o que fica fora de casa"
    if room.get("kind") == "consumiveis":
        out["comodo"]["obs"] = "Consumíveis: o que se gasta e se compra de novo; fora do patrimônio"
    if srv.zones_enabled():
        out["zona"] = it.get("zone") or ""
    if room.get("kind") == "consumiveis":  # 1.82.0: a categoria dos consumíveis e a duração; sem quantidade e sem valor
        ccats = srv.STORE.cons_cat_map()
        cid = it.get("cat") if it.get("cat") in ccats else srv.CONS_OUTROS
        out["categoria"] = {"id": cid, "nome": ccats.get(cid, "Outros")}
        out["duracao_dias"], out["duracao"] = srv.clean_dur(it.get("dur")), srv.dur_text(it.get("dur")) or "sem duração"
        if srv.used_in(it):  # 1.88.0
            out["usado_em"] = srv.used_in_text(it)
        if srv.dur_until(it):
            out["dura_ate"] = srv.dur_until(it)
        out.update({k: v for k, v in (("validade", srv.validade_de(it)), ("lote", it.get("lote"))) if v})  # 1.226.0, IN-R46
        out["vencimento"] = dict(VENCE)[vence_grupo(srv.fim_de(it), srv.news_today())]  # o grupo do Vencimento da tela
        p = srv.par_of(it["id"])
        if p:  # 1.103.0: o parecer guardado do Avaliar com IA
            out["parecer"] = {"nota": p.get("nota"), "resumo": p.get("resumo"), "em": (p.get("at") or "")[:10]}
        if it.get("archived"):  # 1.157.0: nos arquivados, e o que entrou no lugar
            out["arquivado_em"] = str(it["archived"])[:10]
            nv = srv.STORE.item(it.get("replacedBy")) if it.get("replacedBy") else None
            if nv:
                out["substituido_por"] = {"id": nv["id"], "nome": nv.get("name") or ""}
    else:
        cid = it.get("cat") if it.get("cat") in cats else "outros"
        out["categoria"] = {"id": cid, "nome": cats.get(cid, "Outros")}
        out["quantidade"] = str(it.get("qty") or "1")
        taxas = _taxas(srv)
        out["valor"] = _v(srv, it, taxas)
        if taxas:
            out["valor_gravado"] = _num(it.get("value"))
        m = re.match(r"\s*(\d+)", out["quantidade"])
        n = int(m.group(1)) if m else 1
        if n > 1:
            out["valor_de_cada"] = round(out["valor"] / n, 2)
        out["valor_desde"] = str(it.get("valueAt") or it.get("createdAt") or "")[:10]
        if it.get("fipe"):  # 1.114.0: o código da Tabela FIPE (o valor de agora, pela inventario_fipe)
            out["fipe"] = f"{it['fipe']} {it.get('fipeYear') or ''}".strip()
        if srv.warranty_days(it) is not None:  # 1.113.0
            d = srv.warranty_days(it)
            out["garantia_ate"] = it["warranty"]
            out["garantia"] = "acabou" if d < 0 else "acaba hoje" if d == 0 else f"faltam {d} dias"
        if it.get("lentTo"):  # 1.224.0
            out["emprestado_para"], out["emprestado_desde"] = it["lentTo"], it.get("lentAt") or ""
        if srv.aparelhos_on() and srv.pilha_do_item(it):  # 1.227.0
            out["pilha"] = srv.aparelhos.pilha_txt(srv.pilha_do_item(it))
    rec = srv.rec_of(it["id"]) if srv.ai_enabled() else {}
    if rec.get("recursos"):  # 1.107.0: os recursos guardados (os de Pesquisas da IA › Recursos)
        out["recursos"] = [r.get("nome") for r in rec["recursos"] if r.get("nome")]
    out["detalhes"] = it.get("details") or ""
    out["observacao"] = it.get("flag") or ""
    out["fotos"] = len(it.get("photos") or [])
    if _de_antes(srv, it):  # 1.224.0
        out["recebeu"] = _de_antes(srv, it)
    out["origem"] = ORIGENS.get(it.get("source"), "cadastro manual")
    out["cadastrado"] = {"em": str(it.get("createdAt") or "")[:16].replace("T", " "), "por": it.get("createdBy") or ""}
    if it.get("updatedAt") and it.get("updatedAt") != it.get("createdAt"):
        out["alterado"] = {"em": str(it["updatedAt"])[:16].replace("T", " "), "por": it.get("updatedBy") or ""}
    return _json(out)


# ---------------------------------------------------------------- gravação

def _cadastrar(srv, a, quem, fotos=None) -> str:
    lote = a.get("itens")
    if not isinstance(lote, list) or not lote:
        raise ErroFerramenta("Mande os itens numa lista: itens: [{nome, valor, quantidade, categoria}].")
    if len(lote) > MAX_LOTE:
        raise ErroFerramenta(f"No máximo {MAX_LOTE} itens de cada vez.")
    room = _achar_comodo(srv, a.get("comodo"), criar_bens=True)
    # 1.91.0 (o dono, numa ronda: "Não deu: duracao_dias só vale num consumível". "Entendi nada"): itens com duracao_dias ou
    # usado_em são consumíveis, mesmo com o comodo de um cômodo da casa (a IA manda o cômodo da ronda): vão para os
    # Consumíveis e, com Consumíveis por cômodo, esse cômodo vira o usado_em de quem não disse outro.
    de_cons = lambda x: isinstance(x, dict) and (x.get("duracao_dias") not in (None, 0) or x.get("usado_em") not in (None, "") or x.get("validade") not in (None, ""))
    if not _area(room) and srv.consumiveis_enabled() and all(de_cons(x) for x in lote):
        if srv.cons_comodo_enabled():
            lote = [dict(x, usado_em=x.get("usado_em") or room.get("name")) for x in lote]
        room = _achar_comodo(srv, "Consumíveis", criar_bens=True)
    bem = bool(_area(room))
    cons = _area(room) == "consumiveis"
    zona_geral = _texto(srv, a.get("zona"), 120, "zona") if a.get("zona") not in (None, "") else ""
    _zona_ok(srv, room, bool(zona_geral))
    corpos, soltas = [], []
    for n, x in enumerate(lote, 1):
        if not isinstance(x, dict):
            raise ErroFerramenta(f"Item {n}: mande um objeto, como {{\"nome\": \"Abajur\", \"valor\": 120}}.")
        sobra = sorted(set(x) - set(POR_NOME["cadastrar_itens"]["entrada"]["properties"]["itens"]["items"]["properties"]))
        if sobra:
            raise ErroFerramenta(f"Item {n}: campo desconhecido: {', '.join(sobra)}. Valem: nome, valor, quantidade, categoria, duracao_dias, usado_em, detalhes, observacao, zona, garantia_ate, fipe, validade, lote.")
        try:
            if cons:
                _sem_valor(x)
            elif x.get("duracao_dias") not in (None, 0):
                raise ErroFerramenta("A duração só vale num consumível: mande comodo \"Consumíveis\" (com Usar consumíveis ligado no InventarIA).")
            if x.get("usado_em") not in (None, "") and not cons:
                raise ErroFerramenta("O cômodo onde é usado só vale num consumível: mande comodo \"Consumíveis\" (com Usar consumíveis ligado no InventarIA).")
            if (x.get("validade") or x.get("lote")) and not cons:
                raise ErroFerramenta("A validade e o lote só valem num consumível: mande comodo \"Consumíveis\" (com Usar consumíveis ligado no InventarIA).")
            zona = _texto(srv, x.get("zona"), 120, "zona") if x.get("zona") not in (None, "") else zona_geral
            _zona_ok(srv, room, x.get("zona") not in (None, ""))
            corpos.append({"name": _texto(srv, x.get("nome"), 200, "nome", obrig=True), "value": _valor(srv, x.get("valor")),
                           "qty": _qtd(srv, x.get("quantidade")), "cat": _achar_categoria(srv, x.get("categoria"), cons=cons, soltas=soltas),
                           **({"dur": _duracao(srv, x["duracao_dias"])} if cons and x.get("duracao_dias") is not None else {}),
                           **({"usedIn": _usado_em(srv, x["usado_em"])} if cons and x.get("usado_em") not in (None, "") else {}),
                           **(_embalagem(srv, x) if cons else {}),
                           "details": _texto(srv, x.get("detalhes"), 4000, "detalhes", linhas=True), "flag": _texto(srv, x.get("observacao"), 200, "observação"),
                           **({"warranty": _garantia(srv, x["garantia_ate"], cons)} if x.get("garantia_ate") not in (None, "") else {}),
                           **({"fipe": x["fipe"]} if x.get("fipe") not in (None, "") else {}),
                           "zone": "" if bem else zona, "source": "correria"})
        except (ErroFerramenta, srv.ApiError) as e:
            raise ErroFerramenta(f"Item {n}: {getattr(e, 'msg', None) or e}") from None
    room = _criar_area(srv, room)  # o primeiro bem (ou consumível) cria a área, como na tela
    for c in corpos:
        c["room"] = room["id"]
    if fotos and isinstance(fotos[0], list):  # 1.160.0: as fotos de cada item (cadastrar_por_foto com itens)
        for c, f in zip(corpos, fotos):
            if f:
                c["photos"] = list(f)
    elif fotos and len(corpos) == 1:  # 1.92.0: a foto da conversa (cadastrar_por_foto)
        corpos[0]["photos"] = list(fotos)
    _, items = srv.visible_data()
    iguais = {srv.fold(i.get("name") or ""): i for i in items if i.get("room") == room["id"]}
    tirei = srv.tirar_ids(corpos)  # 1.216.0: o IMEI, a série e o telefone não entram, e a IA conta para a pessoa
    novos = srv.STORE.create_items(corpos, quem)
    txt = (f"Cadastrado em {room.get('name')}: " if len(novos) == 1 else f"Cadastrados {len(novos)} itens em {room.get('name')}: ")
    txt += "; ".join(_frase(srv, it) for it in novos) + "." + (f" {tirei}" if tirei else "")
    if len(novos) > 1 and not cons:
        txt += f" Total: {srv._money(sum(_num(i.get('value')) for i in novos))}."
    if soltas:
        soltas = list(dict.fromkeys(soltas))
        txt += (f" A categoria {soltas[0]} não existe: ficou em Outros." if len(soltas) == 1 else f" As categorias {', '.join(soltas)} não existem: ficaram em Outros.")
    repetidos = [(it, iguais[srv.fold(it['name'])]) for it in novos if srv.fold(it["name"]) in iguais]
    if repetidos:
        txt += "\nAtenção: já havia " + "; ".join(f"{velho.get('name')} ({srv.STORE.tag(velho)}, id {velho['id']})" for _, velho in repetidos) \
               + f" em {room.get('name')}. Se foi engano, apague um deles."
    return txt


def _editar(srv, a, quem) -> str:
    it = _achar_item(srv, a.get("id"))
    room = srv.STORE.room(it.get("room")) or {}
    novo = {}
    cons = room.get("kind") == "consumiveis"
    if cons:  # 1.82.0
        _sem_valor(a)
        a = {k: v for k, v in a.items() if k not in ("valor", "quantidade")}
        if "duracao_dias" in a:
            novo["dur"] = _duracao(srv, a["duracao_dias"])
        if "usado_em" in a:
            novo["usedIn"] = _usado_em(srv, a["usado_em"])
        novo.update(_embalagem(srv, a))
    elif "validade" in a or "lote" in a:
        raise ErroFerramenta("validade e lote só valem num consumível.")
    elif "duracao_dias" in a:
        raise ErroFerramenta("duracao_dias só vale num consumível.")
    elif "usado_em" in a:
        raise ErroFerramenta("usado_em só vale num consumível.")
    if "garantia_ate" in a:  # 1.113.0: vazio tira
        novo["warranty"] = _garantia(srv, a["garantia_ate"], cons)
    if "emprestado_para" in a or "emprestado_desde" in a:  # 1.224.0: vazio, devolvido
        if cons:
            raise ErroFerramenta("emprestado_para só vale num item da casa ou num bem.")
        quem_tem = srv.clean_lent(a.get("emprestado_para") if "emprestado_para" in a else it.get("lentTo"))
        if not quem_tem and a.get("emprestado_desde"):
            raise ErroFerramenta("Diga com quem está em emprestado_para.")
        mesmo = srv.fold(quem_tem) == srv.fold(it.get("lentTo") or "")
        novo["lentTo"] = quem_tem
        novo["lentAt"] = (srv.clean_lent_at(a.get("emprestado_desde")) or (it.get("lentAt") if mesmo else "") or srv.news_today().isoformat()) if quem_tem else ""
    if "pilha" in a:  # 1.227.0: vazio tira
        if cons:
            raise ErroFerramenta("pilha só vale num item da casa ou num bem.")
        novo["pilha"] = srv.aparelhos.clean_pilha(a["pilha"])
    if "fipe" in a:  # 1.114.0: só num veículo; vazio tira
        if a["fipe"] not in (None, "") and (cons or (a.get("categoria") is None and it.get("cat") != "veiculos")):
            raise ErroFerramenta("fipe só vale num veículo (um bem do tipo Veículos).")
        novo["fipe"] = a["fipe"] or ""
    if "nome" in a:
        novo["name"] = _texto(srv, a["nome"], 200, "nome", obrig=True)
    if "valor" in a:
        if a["valor"] is None or a["valor"] == "":
            raise ErroFerramenta("Valor vazio: mande 0 para tirar o valor.")
        novo["value"] = _valor(srv, a["valor"])
    if "quantidade" in a:
        novo["qty"] = _qtd(srv, a["quantidade"])
    if "categoria" in a:
        if a["categoria"] in (None, ""):
            raise ErroFerramenta("Categoria vazia: mande Outros para tirar a categoria.")
        novo["cat"] = _achar_categoria(srv, a["categoria"], cons=cons)
    if "zona" in a:
        z = _texto(srv, a["zona"], 120, "zona")
        _zona_ok(srv, room, True)
        novo["zone"] = z
    if "detalhes" in a:
        novo["details"] = _texto(srv, a["detalhes"], 4000, "detalhes", linhas=True)
    if "observacao" in a:
        novo["flag"] = _texto(srv, a["observacao"], 200, "observação") or None
    tirei = srv.tirar_ids([novo], antes=it)  # 1.216.0
    if not novo:
        raise ErroFerramenta("Diga o que muda: nome, categoria, duracao_dias, validade, lote, detalhes ou observacao." if cons
                             else "Diga o que muda: nome, valor, quantidade, categoria, zona, detalhes ou observacao.")
    rotulo = {"usedIn": "usado em", "name": "nome", "value": "valor", "qty": "quantidade", "cat": "categoria", "zone": "zona", "details": "detalhes", "flag": "observação",
              "dur": "duração", "warranty": "garantia até", "fipe": "Tabela FIPE", "fipeYear": "ano da FIPE", "validade": "validade", "lote": "lote",
              "lentTo": "emprestado para", "lentAt": "emprestado desde", "pilha": "pilha"}
    cats = srv.STORE.cons_cat_map() if cons else srv.STORE.cat_map()

    def mostra(k, v):
        if k == "value":
            return srv._money(v)
        if k == "cat":
            return cats.get(v, "Outros")
        if k == "dur":
            return srv.dur_text(v) or "(sem)"
        if k in ("warranty", "validade"):
            return srv.dia_br(v) or "(sem)"
        if k == "lentTo":
            return v or "ninguém"
        if k == "pilha":
            return srv.aparelhos.pilha_txt(v) or "(sem)"
        if k == "lentAt":
            return srv.dia_br(v) or "(sem)"
        if k == "usedIn":
            return ", ".join(srv.STORE.room(r)["name"] for r in srv.STORE.home_rooms(v)) or "(nenhum)"
        if k == "details":
            v = " ".join(str(v or "").split())
            return f"\"{v[:80]}{'…' if len(v) > 80 else ''}\"" if v else "(vazio)"
        return f"\"{v}\"" if v not in (None, "") else "(vazio)"

    antes = {k: (it.get(k) if k != "cat" else (it.get("cat") if it.get("cat") in cats else (srv.CONS_OUTROS if cons else "outros"))) for k in novo}
    mudou = [k for k in novo if (antes[k] or None) != (novo[k] or None) and not (k == "value" and _num(antes[k]) == _num(novo[k]))]
    if not mudou:
        return f"Nada mudou: {_frase(srv, it)} já estava assim." + (f" {tirei}" if tirei else "")
    if "lentTo" in novo:  # os dois juntos: sem o desde, o servidor contaria de hoje
        mudou = [k for k in mudou if k != "lentAt" or novo["lentTo"]]  # devolvido: só o com quem estava
    feito = srv.STORE.update_item(it["id"], {k: novo[k] for k in (*mudou, *(("lentTo", "lentAt") if novo.get("lentTo") else ()))}, quem)
    partes = [f"{rotulo[k]}: {mostra(k, antes[k])} → {mostra(k, feito.get(k))}" for k in mudou]
    return f"Alterado: {_frase(srv, feito)}. " + "; ".join(partes) + "." + (f" {tirei}" if tirei else "")


def _mover(srv, a, quem) -> str:
    ids = a.get("ids")
    if isinstance(ids, str):
        ids = [ids]
    if not isinstance(ids, list) or not ids:
        raise ErroFerramenta("Mande os ids numa lista: ids: [\"sal-003\"].")
    if len(ids) > MAX_MOVER:
        raise ErroFerramenta(f"No máximo {MAX_MOVER} itens de cada vez.")
    itens, vistos = [], set()
    for v in ids:
        it = _achar_item(srv, v)
        if it["id"] not in vistos:
            vistos.add(it["id"])
            itens.append(it)
    room = _achar_comodo(srv, a.get("comodo"), criar_bens=True)
    zona_dada = a.get("zona") not in (None, "")
    zona = _texto(srv, a.get("zona"), 120, "zona") if zona_dada else ""
    _zona_ok(srv, room, zona_dada)
    room = _criar_area(srv, room)
    feitos, ficaram = [], []
    for it in itens:
        if it["room"] == room["id"] and (not zona_dada or (it.get("zone") or "") == zona):
            ficaram.append(it)
            continue
        de = srv.STORE.tag(it)
        # como o Mover da tela: num cômodo novo a zona antiga não vai junto (sem zonas, ou sem dizer a zona)
        corpo = {"room": room["id"], "zone": zona} if it["room"] != room["id"] else {"zone": zona}
        feito = srv.STORE.update_item(it["id"], corpo, quem)
        feitos.append((de, feito))
    partes = []
    if feitos:
        partes.append((f"Movido para {room.get('name')}: " if len(feitos) == 1 else f"Movidos {len(feitos)} itens para {room.get('name')}: ")
                      + "; ".join(f"{f.get('name')} ({de} → {srv.STORE.tag(f)}{', zona ' + f['zone'] if srv.zones_enabled() and f.get('zone') else ''}, id {f['id']})"
                                  for de, f in feitos) + ".")
    if ficaram:
        partes.append(f"Já estava{'m' if len(ficaram) > 1 else ''} lá: " + "; ".join(_frase(srv, it) for it in ficaram) + ".")
    return " ".join(partes)


def _juntar(srv, a, quem) -> str:
    """1.224.0: fala com o ResolvIA (as tarefas mudam de item), fora da trava do Store."""
    ids = a.get("ids")
    if not isinstance(ids, list):
        raise ErroFerramenta("Mande os ids numa lista, de 2 a 6.")
    como = str(a.get("quantidade") or "somar").strip().lower()
    if como not in ("somar", "mesmo_item"):
        raise ErroFerramenta("quantidade: somar ou mesmo_item.")
    ids = [_achar_item(srv, x, arquivados=True)["id"] for x in ids]
    r = srv.juntar_itens(_achar_item(srv, a["fica"], arquivados=True)["id"] if a.get("fica") not in (None, "") else "", ids, quem, como == "somar")
    n = len(r["saem"])
    return " ".join(x for x in (f"Juntado em {_frase(srv, r['item'])}.", f"D{'os outros' if n > 1 else 'o outro'}: {r['vem']}." if r["vem"] else "",
                                srv.juntar.nao_cabe(r["veio"]), *(_devolve(i["id"]) for i in r["saem"][:1] if n == 1),
                                *([f"Por 30 dias, inventario_trazer_de_volta devolve os outros ({', '.join(i['id'] for i in r['saem'])})."] if n > 1 else [])) if x)


def _apagar(srv, a, quem) -> str:
    it = _achar_item(srv, a.get("id"))
    frase = _frase(srv, it)
    srv.STORE.delete_item(it["id"])
    return f"Apagado: {frase}. {_devolve(it['id'])}"


def _devolve(iid) -> str:
    return f"Por 30 dias, inventario_trazer_de_volta com o id {iid} devolve com tudo."


def _apagados(srv, a) -> str:
    """1.224.0: Mais › Configurações › Dados › Apagados."""
    q = srv.fold(str(a.get("busca") or ""))
    tipo = lambda x: {"vendido": "vendido", "comodo": "cômodo"}.get(x["tipo"]) or {"bens": "bem", "consumiveis": "consumível"}.get(x["area"], "item")  # noqa: E731
    lista = [{"id": x["item"], "nome": x["nome"], "tipo": tipo(x), **({"de": x["comodo"]} if x["comodo"] else {}),
              "juntado_em" if x["junto"] else "apagado_em": x["em"][:10]} for x in srv.apagados_lista() if q in srv.fold(x["nome"])]
    return json.dumps({"apagados": lista, "total": len(lista)}, ensure_ascii=False)


def _trazer_de_volta(srv, a) -> str:
    alvo = str(a.get("id") or "").strip()
    if not alvo:
        raise ErroFerramenta("Falta o id (de inventario_apagados).")
    lista = srv.apagados_lista()
    acha = [x for x in lista if alvo.lower() in (x["item"].lower(), x["id"])] or [x for x in lista if srv.fold(x["nome"]) == srv.fold(alvo)]
    if not acha:
        raise ErroFerramenta(f"{alvo} não está nos Apagados dos últimos 30 dias. Veja os ids com inventario_apagados.")
    if len({x["item"] for x in acha}) > 1:
        raise ErroFerramenta(f"Há {len(acha)} apagados com esse nome. Mande o id de um: {', '.join(x['item'] for x in acha)}.")
    r = srv.trazer_de_volta(acha[0]["id"])  # do mesmo id, o último que saiu
    return f"De volta em {r['onde']}: {_frase(srv, r['item']) if r['tipo'] == 'item' else acha[0]['nome']}." + (f" {r['ligou']}" if r.get("ligou") else "")


def _novo_comodo(srv, a, quem) -> str:
    nome = _texto(srv, a.get("nome"), 60, "nome do cômodo", obrig=True)
    if srv.fold(nome) == "bens":
        raise ErroFerramenta("Bens é a área do que fica fora de casa: cadastre o bem com inventario_cadastrar_itens e comodo Bens.")
    if srv.fold(nome) in ("consumiveis", "consumivel"):
        raise ErroFerramenta("Consumíveis é a área do que se gasta: cadastre com inventario_cadastrar_itens e comodo Consumíveis.")
    if not srv.itens_enabled():
        raise ErroFerramenta("Os itens da casa estão desligados no InventarIA (Mais › Configurações › Opções › Usar itens da casa).")
    rooms, _ = srv.visible_data()
    igual = next((r for r in rooms if srv.fold(r.get("name") or "") == srv.fold(nome)), None)
    if igual:
        raise ErroFerramenta(f"Já existe o cômodo {igual.get('name')} ({igual.get('code')}, id {igual['id']}).")
    codigo = a.get("codigo")
    if codigo not in (None, ""):
        codigo = _texto(srv, codigo, 4, "código")
        if not srv.room_code(codigo):
            raise ErroFerramenta("O código precisa ter de 1 a 4 letras ou números.")
    else:  # como a tela sugere (suggestCode no app.js): as 3 primeiras letras do nome
        codigo = re.sub(r"[^a-z0-9]", "", srv.fold(nome))[:3].upper()
    r = srv.STORE.create_room({"name": nome, "code": codigo})
    pedido = srv.room_code(codigo)
    aviso = f" ({pedido} já era de outro cômodo)" if pedido and r["code"] != pedido else ""
    return f"Cômodo criado: {r['name']}, código {r['code']}{aviso}. Os itens vão ser {r['code']}-001, {r['code']}-002… id {r['id']}"


# ---------------------------------------------------------------- comprei, cômodos e categorias (1.101.0)

def _preco_mercado(srv, a) -> str:
    """Preço de mercado de um item da casa ou de um bem (SerpApi ou IA), fora da trava do Store."""
    with srv.STORE.lock:
        it = dict(_achar_item(srv, a.get("id")))
        cod = srv.STORE.tag(it)
    if _eh_cons(srv, it):
        raise ErroFerramenta(f"{it.get('name')} é um consumível: o Preço de mercado vale para itens da casa e bens.")
    m = {} if a.get("nova") is True else srv.merc_of(it["id"])
    novo = not m
    if novo:
        m = srv.pesquisar_mercado(it["id"])
    out = {"item": it.get("name"), "id": it["id"], "codigo": cod, "valor_gravado": _num(it.get("value")),
           "pesquisado_em": (m.get("at") or "")[:10], "novo": novo,
           **{k: m.get(k) for k in ("produto", "preco_min", "preco_medio", "preco_max", "resumo", "origem") if m.get(k) not in (None, "")}}
    if m.get("fontes"):
        fontes = [f for f in m["fontes"] if isinstance(f, dict) and f.get("url")]
        out["fontes"] = [f["url"] for f in fontes]
        if any(f.get("cond") for f in fontes):  # 1.226.0: os anúncios, na ordem das fontes, com a condição de cada um
            out["anuncios"] = [{"condicao": f.get("cond"), "preco": _num(f.get("preco")), "loja": f.get("loja"), "titulo": f.get("titulo")} for f in fontes]
    return _json(out)


def _cotas(srv) -> str:
    """Cotas das APIs configuradas no InventarIA (sem chaves)."""
    apis = []
    if srv.vision_chave():
        c = srv.vision_cota() or {"usadas": 0, "limite": srv.VISION_LIMITE_MES, "restam": srv.VISION_LIMITE_MES}
        apis.append({"nome": "Google Cloud Vision", "periodo": "mes", "usadas": c["usadas"], "limite": c["limite"], "restam": c["restam"], "real": False})
    if srv.serpapi_chave():
        c = None
        try:
            c = srv.serpapi_conta()
        except Exception:  # noqa: BLE001
            c = srv.serpapi_estado().get("cota")
        if isinstance(c, dict) and c.get("mes"):
            apis.append({"nome": "SerpApi", "periodo": "mes", "usadas": c.get("usadas", 0), "limite": c["mes"], "restam": c.get("restam", 0), "real": True})
        else:
            apis.append({"nome": "SerpApi", "periodo": "mes", "usadas": None, "limite": None, "restam": None, "real": True})
    if srv.si5_chave():
        c = srv.si5_cota() or {"usadas": 0, "limite": srv.SI5_LIMITE_DIA, "restam": srv.SI5_LIMITE_DIA}
        apis.append({"nome": "SI5 Global (códigos de barras)", "periodo": "dia", "usadas": c["usadas"], "limite": c["limite"], "restam": c["restam"], "real": False})
    return _json({"app": "InventarIA", "apis": apis})


def _avaliar(srv, a) -> str:
    """1.103.0: o parecer da IA sobre um consumível (o guardado, ou um novo pela busca na web), fora da trava do Store."""
    with srv.STORE.lock:
        it = _achar_item(srv, a.get("id"))
    if not _eh_cons(srv, it):
        raise ErroFerramenta(f"{it.get('name')} não é um consumível: o Avaliar com IA é dos consumíveis.")
    if not srv.ai_enabled():
        raise ErroFerramenta("A IA do InventarIA está desligada (Mais › Configurações › Integrações › Usar IA). Diga isso à pessoa.")
    p = {} if a.get("nova") is True else srv.par_of(it["id"])
    novo = not p
    if novo:
        p = srv.avaliar(it["id"])
    out = {"item": it.get("name"), "id": it["id"], "avaliado_em": (p.get("at") or "")[:10], "novo": novo,
           **{k: p.get(k) for k in ("produto", "nota", "resumo", "fortes", "fracos", "dicas", "alternativas", "preco") if p.get(k) not in (None, "", [])}}
    if p.get("fontes"):
        out["fontes"] = [f["url"] for f in p["fontes"]]
    return json.dumps(out, ensure_ascii=False)


def _pareceres(srv, a) -> str:
    """1.107.0: os pareceres guardados dos consumíveis (o que a tela Pesquisas da IA › Pareceres mostra), sem chamar a IA."""
    if not srv.ai_enabled():
        raise ErroFerramenta("A IA do InventarIA está desligada (Mais › Configurações › Integrações › Usar IA). Diga isso à pessoa.")
    if not srv.consumiveis_enabled():
        raise ErroFerramenta("Os consumíveis estão desligados (Mais › Configurações › Opções › Usar consumíveis). Diga isso à pessoa.")
    com, sem = [], []
    for it in srv.STORE.sorted_items():
        if not _eh_cons(srv, it):
            continue
        p = srv.par_of(it["id"])
        if p and (p.get("resumo") or p.get("fortes")):
            com.append({"id": it["id"], "item": it.get("name"), "nota": p.get("nota"), "resumo": p.get("resumo"), "avaliado_em": (p.get("at") or "")[:10],
                        **({"arquivado": True} if it.get("archived") else {})})  # 1.157.0: o parecer de um arquivado fica
        elif not it.get("archived"):
            sem.append({"id": it["id"], "item": it.get("name")})
    out = {"sem_parecer": sem} if a.get("so_sem") is True else {"com_parecer": sorted(com, key=lambda x: -(x["nota"] or 0)), "sem_parecer": sem}
    return json.dumps(out, ensure_ascii=False)


def _ia_ligada(srv):
    if not srv.ai_enabled():
        raise ErroFerramenta("A IA do InventarIA está desligada (Mais › Configurações › Integrações › Usar IA). Diga isso à pessoa.")


def _ids_itens(srv, v) -> list | None:
    """1.111.0: os ids (ou códigos) de uma lista, cada um conferido; sem a lista, None."""
    if v is None:
        return None
    if not isinstance(v, list) or not v:
        raise ErroFerramenta("ids: uma lista com os ids ou os códigos dos itens.")
    with srv.STORE.lock:
        return list(dict.fromkeys(_achar_item(srv, x)["id"] for x in v))


def _lote_andando(srv, kind) -> dict | None:
    return next((v for v in list(srv.WEB_JOBS.values()) if v.get("kind") == kind and v.get("stage") == "busy" and not v.get("cancelled")), None)


def _recursos(srv, a) -> str:
    """1.111.0: os recursos guardados (o que a tela Pesquisas da IA › Recursos mostra), sem chamar a IA."""
    _ia_ligada(srv)
    if a.get("id"):
        with srv.STORE.lock:
            it = _achar_item(srv, a["id"])
        if it.get("cat") not in srv.REC_CATS:
            raise ErroFerramenta(f"{it.get('name')} não é um eletrônico, uma utilidade nem um veículo: os recursos são deles.")
        r = srv.rec_of(it["id"])
        if not r:
            return json.dumps({"item": it.get("name"), "id": it["id"], "recursos": [],
                               "aviso": "Ainda sem os recursos guardados: inventario_buscar_recursos busca."}, ensure_ascii=False)
        return json.dumps({"item": it.get("name"), "id": it["id"], "buscado_em": (r.get("at") or "")[:10], "recursos": r["recursos"],
                           **({"fonte": r["fonte"]} if r.get("fonte") else {})}, ensure_ascii=False)
    grupos = {}
    with srv.STORE.lock:
        for it in srv.STORE.sorted_items():
            if it.get("cat") == srv.REC_LOTE_CAT:
                grupos.setdefault(srv.news_group_key(it), []).append(it)
    com, sem = [], []
    for ms in grupos.values():
        comodos = list(dict.fromkeys(_nome_comodo(srv, m.get("room")) for m in ms))
        base = {"id": ms[0]["id"], "item": ms[0].get("name"), "comodos": comodos}
        r = next((x for x in (srv.rec_of(m["id"]) for m in ms) if x), None)
        if r:
            com.append({**base, "recursos": [x["nome"] for x in r["recursos"]], "buscado_em": (r.get("at") or "")[:10]})
        else:
            sem.append(base)
    out = {"sem_recursos": sem} if a.get("so_sem") is True else {"com_recursos": com, "sem_recursos": sem}
    job = _lote_andando(srv, "lote")
    if job and job.get("so") == "recursos":
        out["buscando_agora"] = job.get("msg") or "Buscando os recursos."
    return json.dumps(out, ensure_ascii=False)


def _buscar_recursos(srv, a) -> str:
    """1.111.0: o Os que faltam (sem ids) e o Escolher quais (com ids) de Recursos, em segundo plano, pelo news_batch_start."""
    _ia_ligada(srv)
    ids = _ids_itens(srv, a.get("ids"))
    if ids is not None:
        fora = [srv.STORE.item(i).get("name") for i in ids if (srv.STORE.item(i) or {}).get("cat") != srv.REC_LOTE_CAT]
        if fora:
            raise ErroFerramenta(f"Não são eletrônicos: {', '.join(fora)}. Os recursos em lote são dos eletrônicos.")
        n = len(srv.rec_escolhidos(ids))
    else:
        n = len(json.loads(_recursos(srv, {"so_sem": True}))["sem_recursos"])
        if not n:
            raise ErroFerramenta("Todos os eletrônicos já têm os recursos. Para buscar de novo, mande os ids.")
    if _lote_andando(srv, "lote"):
        raise ErroFerramenta("Já tem uma conferência das Pesquisas da IA andando: espere terminar (Mais › Pesquisas da IA).")
    srv.news_batch_start(so="recursos", itens=ids)
    return json.dumps({"comecou": True, "equipamentos": n, "aviso": "Roda em segundo plano, cerca de um minuto por equipamento. "
                       "O que achar fica guardado: inventario_recursos mostra."}, ensure_ascii=False)


def _avaliar_varios(srv, a) -> str:
    """1.111.0: o Avaliar consumíveis de Pareceres (os sem parecer, ou os escolhidos), em segundo plano, pelo par_lote_start."""
    _ia_ligada(srv)
    if not srv.consumiveis_enabled():
        raise ErroFerramenta("Os consumíveis estão desligados (Mais › Configurações › Opções › Usar consumíveis). Diga isso à pessoa.")
    ids = _ids_itens(srv, a.get("ids"))
    if ids is not None:
        fora = [srv.STORE.item(i).get("name") for i in ids if not _eh_cons(srv, srv.STORE.item(i))]
        if fora:
            raise ErroFerramenta(f"Não são consumíveis: {', '.join(fora)}. O Avaliar com IA é dos consumíveis.")
        n = len(ids)
    else:
        n = len(json.loads(_pareceres(srv, {"so_sem": True}))["sem_parecer"])
        if not n:
            raise ErroFerramenta("Todos os consumíveis já têm parecer. Para avaliar de novo, mande os ids.")
    if _lote_andando(srv, "par-lote"):
        raise ErroFerramenta("Já tem uma avaliação de consumíveis andando: espere terminar (Mais › Pesquisas da IA › Pareceres).")
    srv.par_lote_start({"itens": ids} if ids is not None else {})
    return json.dumps({"comecou": True, "consumiveis": n, "aviso": "Roda em segundo plano, cerca de um minuto cada. "
                       "Os pareceres ficam guardados: inventario_pareceres mostra."}, ensure_ascii=False)


def _alterar_itens(srv, a, quem) -> str:
    """1.112.0: o Alterar do Buscar › Selecionar: a categoria (e, nos consumíveis, o usado_em) de vários, pelo update_items."""
    v = a.get("ids")
    if not isinstance(v, list) or not v:
        raise ErroFerramenta("ids: uma lista com os ids ou os códigos dos itens.")
    if a.get("categoria") in (None, "") and "usado_em" not in a and "mais_dias" not in a and a.get("tipo") in (None, "") and "garantia" not in a:
        raise ErroFerramenta("Diga o que muda: categoria, usado_em ou mais_dias (nos bens, tipo ou garantia).")
    its = list({i["id"]: i for i in (_achar_item(srv, x) for x in v)}.values())
    rooms = {r["id"]: r for r in srv.STORE.data["rooms"]}
    bens = [i for i in its if (rooms.get(i.get("room")) or {}).get("kind") == "bens"]
    if bens and len(bens) < len(its):
        raise ErroFerramenta("Uma seleção é de um lado só: mande só bens, só itens da casa ou só consumíveis.")
    if bens and "mais_dias" in a:
        raise ErroFerramenta("mais_dias é só dos consumíveis.")
    if bens:
        return _alterar_bens(srv, its, a, quem)
    if a.get("tipo") not in (None, "") or "garantia" in a:
        raise ErroFerramenta("tipo e garantia mudam só nos bens (Bens › Selecionar).")
    lados = {_eh_cons(srv, i) for i in its}
    if len(lados) > 1:
        raise ErroFerramenta("Uma seleção é de um lado só: mande só itens da casa ou só consumíveis.")
    cons = lados.pop()
    muda = {}
    if a.get("categoria") not in (None, ""):
        muda["cat"] = _achar_categoria(srv, a["categoria"], cons=cons)
    if "usado_em" in a:
        if not cons:
            raise ErroFerramenta("usado_em é só dos consumíveis.")
        muda["usedIn"] = _usado_em(srv, a["usado_em"])
    sem_dur = []
    if "mais_dias" in a:
        if not cons:
            raise ErroFerramenta("mais_dias é só dos consumíveis.")
        n = a["mais_dias"]
        if isinstance(n, str) and re.fullmatch(r"\s*[+-]?\d{1,4}\s*", n):
            n = int(n)
        if isinstance(n, bool) or not isinstance(n, (int, float)) or int(n) != n or not n or not -3650 <= n <= 3650:
            raise ErroFerramenta("mais_dias: um número inteiro de dias, como 7 para estender ou -7 para diminuir (de -3650 a 3650, sem o zero).")
        muda["durMais"] = int(n)
        sem_dur = [i.get("name") for i in its if not srv.clean_dur(i.get("dur"))]
    srv.STORE.update_items([dict(muda, id=i["id"]) for i in its], quem)
    o_que = " e ".join(([f"categoria {(srv.STORE.cons_cat_map() if cons else srv.STORE.cat_map()).get(muda['cat'], muda['cat'])}"] if "cat" in muda else [])
                       + ([("usados em " + ", ".join(rooms[r]["name"] for r in muda["usedIn"])) if muda["usedIn"] else "sem cômodo de uso"] if "usedIn" in muda else [])
                       + ([f"duração {muda['durMais']:+d} {'dia' if abs(muda['durMais']) == 1 else 'dias'}"] if "durMais" in muda else []))
    fim = f" Sem duração, ficaram como estavam: {', '.join(sem_dur)}." if sem_dur else ""
    return f"{len(its)} {'item alterado' if len(its) == 1 else 'itens alterados'} ({o_que}).{fim}"


TIPOS_BEM = {"imovel": ("imoveis", "Imóvel"), "veiculo": ("veiculos", "Veículo"), "outro": ("outros", "Outro")}


def _alterar_bens(srv, its, a, quem) -> str:
    """O Alterar dos Bens › Selecionar (o dono: "opção para selecionar vários e alterar as informações, deixar alterar o tipo a
    garantia"): o tipo (a categoria do bem; Outro mantém a categoria de um bem que já é Outro) e a Garantia até, pelo update_items."""
    if a.get("categoria") not in (None, "") or "usado_em" in a:
        raise ErroFerramenta("Nos bens muda o tipo (imovel, veiculo ou outro) e a garantia; a categoria de um bem é o tipo.")
    tipo = a.get("tipo")
    if tipo not in (None, "") and tipo not in TIPOS_BEM:
        raise ErroFerramenta("tipo: imovel, veiculo ou outro.")
    gar = _garantia(srv, a["garantia"]) if "garantia" in a else None
    muda = []
    for i in its:
        ch = {}
        if tipo:
            cat = TIPOS_BEM[tipo][0]
            if tipo == "outro" and i.get("cat") not in ("imoveis", "veiculos"):
                cat = i.get("cat")
            if cat != i.get("cat"):
                ch["cat"] = cat
        if gar is not None and gar != (i.get("warranty") or ""):
            ch["warranty"] = gar
        if ch:
            muda.append(dict(ch, id=i["id"]))
    if muda:
        srv.STORE.update_items(muda, quem)
    o_que = " e ".join(([f"tipo {TIPOS_BEM[tipo][1]}"] if tipo else []) + ([f"garantia até {gar[8:]}/{gar[5:7]}/{gar[:4]}" if gar else "sem garantia"] if gar is not None else []))
    return f"{len(its)} {'bem alterado' if len(its) == 1 else 'bens alterados'} ({o_que})."


def _conferir_novidades(srv, a) -> str:
    """1.112.0: o Conferir novidades da tela (os que a IA acompanha) ou o de um item (o da ficha), em segundo plano."""
    _ia_ligada(srv)
    if a.get("id"):
        with srv.STORE.lock:
            it = _achar_item(srv, a["id"])
        srv.news_job_start({"item": it["id"]})
        return json.dumps({"comecou": True, "item": it.get("name"), "aviso": "Roda em segundo plano, cerca de um minuto. Depois, inventario_novidades mostra."}, ensure_ascii=False)
    if _lote_andando(srv, "lote"):
        raise ErroFerramenta("Já tem uma conferência das Pesquisas da IA andando: espere terminar (Mais › Pesquisas da IA).")
    so = {None: "itens", "equipamentos": "itens", "apps": "apps", "tudo": ""}.get(a.get("o_que"))  # 1.176.0: os apps, os dois tipos
    if so is None:
        raise ErroFerramenta("o_que: equipamentos, apps ou tudo.")
    srv.news_batch_start(so=so)
    return json.dumps({"comecou": True, "aviso": "Roda em segundo plano, cerca de um minuto por equipamento ou app. O que achar fica guardado: "
                       "inventario_novidades mostra" + (" (os apps do computador, inventario_apps_computador)." if so != "itens" else ".")},
                      ensure_ascii=False)


def _apagar_pesquisa(srv, a) -> str:
    """1.107.0: Apagar as novidades, os recursos ou o parecer de um item (o Apagar da ficha), fora da trava do Store."""
    o_que = a.get("o_que")
    if o_que not in ("novidades", "recursos", "parecer"):
        raise ErroFerramenta("o_que: novidades, recursos ou parecer.")
    if a.get("todos") is True:  # 1.109.0: os de todos, como o Apagar pesquisas da tela
        if o_que == "novidades":
            raise ErroFerramenta("As novidades de todos se apagam em Mais › Pesquisas da IA › Novidades › Apagar pesquisas. Aqui, com todos, recursos ou parecer.")
        (srv.rec_clear if o_que == "recursos" else srv.par_clear)()
        return json.dumps({"apagado": o_que, "todos": True}, ensure_ascii=False)
    if not a.get("id"):
        raise ErroFerramenta("Diga o id do item (ou todos: true para os recursos ou os pareceres de todos).")
    with srv.STORE.lock:
        it = _achar_item(srv, a.get("id"))
    if o_que == "novidades":
        r = srv.news_of(it["id"])
        if not ((r.get("news") or {}).get("novidades")):
            raise ErroFerramenta(f"{it.get('name')} não tem novidades para apagar.")
        srv.news_dismiss(it["id"])
    elif o_que == "recursos":
        if not srv.rec_of(it["id"]):
            raise ErroFerramenta(f"{it.get('name')} não tem recursos guardados.")
        srv.rec_dismiss(it["id"])
    else:
        if not _eh_cons(srv, it):
            raise ErroFerramenta(f"{it.get('name')} não é um consumível: o parecer é dos consumíveis.")
        if not srv.par_of(it["id"]):
            raise ErroFerramenta(f"{it.get('name')} não tem parecer para apagar.")
        srv.par_dismiss(it["id"])
    return json.dumps({"item": it.get("name"), "id": it["id"], "apagado": o_que}, ensure_ascii=False)


def _comprei(srv, a, quem) -> str:
    it = _achar_item(srv, a.get("id"))
    if not _eh_cons(srv, it):
        raise ErroFerramenta(f"{it.get('name')} não é um consumível: o Comprei é dos consumíveis.")
    mud = {"_comprado": True}
    if a.get("duracao_dias") is not None:
        dias = _duracao(srv, a["duracao_dias"])
        if not dias:
            raise ErroFerramenta("duracao_dias: de 1 a 3650 dias.")
        mud["dur"] = dias
    elif not srv.clean_dur(it.get("dur")) and not srv.validade_de(it):
        raise ErroFerramenta(f"{it.get('name')} não tem duração estimada: mande duracao_dias (quanto costuma durar).")
    mud.update(_embalagem(srv, a))
    novo = srv.STORE.update_item(it["id"], mud, quem)
    return (f"Comprei anotado: {novo.get('name')} dura {srv.dur_text(novo.get('dur'))}, até {srv.dia_br(srv.dur_until(novo))}"
            if srv.dur_until(novo) else f"Comprei anotado: {novo.get('name')}") \
        + (f"; validade {srv.dia_br(srv.validade_de(novo))}" if srv.validade_de(novo) else "") + "."


# -- 1.157.0: Substituir e Arquivar (os consumíveis)
def _cons_por(srv, v):
    """Um consumível pelo id, pelo código ou pelo nome exato (sem acento nem maiúscula), também nos arquivados; o que está
    em uso primeiro. None se não há."""
    s = " ".join(str(v or "").split())
    if not s:
        return None
    _, items = srv.visible_data(arquivados=True)
    cons = [i for i in items if _eh_cons(srv, i)]
    low, nome = s.lower(), srv.fold(s)
    achados = [i for i in cons if i.get("id") == s or str(i.get("id") or "").lower() == low or srv.STORE.tag(i).lower() == low]
    achados = achados or srv.pelo_nome(cons, nome)
    return next((i for i in achados if not i.get("archived")), achados[0] if achados else None)


def _antigo(srv, v) -> dict:
    it = _achar_item(srv, v, arquivados=True)
    if not _eh_cons(srv, it):
        raise ErroFerramenta(f"{it.get('name')} não é um consumível: só os consumíveis são substituídos.")
    return it


def _substituiu(srv, out) -> str:
    v, n = out["antigo"], out["novo"]
    ate = srv.dia_br(srv.dur_until(n))
    dura = f", dura {srv.dur_text(n.get('dur'))}" + (f", até {ate}" if ate else "") if srv.clean_dur(n.get("dur")) else ""
    como = "voltou dos arquivados" if out["reativado"] else "cadastrado agora" if out["criado"] else "já estava cadastrado"
    return (f"Substituído: {v.get('name')} foi para os arquivados (o parecer dele fica guardado). No lugar, {n.get('name')} "
            f"({srv.STORE.tag(n)}, {como}{dura}).")


def _substituir(srv, a, quem) -> str:
    old = _antigo(srv, a.get("antigo"))
    corpo = {}
    if a.get("duracao_dias") not in (None, 0):
        corpo["dur"] = _duracao(srv, a["duracao_dias"])
    achado = _cons_por(srv, a.get("novo"))
    if achado:
        corpo["id"] = achado["id"]
    else:
        corpo["name"] = " ".join(str(a.get("novo") or "").split())
    return _substituiu(srv, srv.STORE.substitute(old["id"], corpo, quem))


def _substituir_por_foto(srv, a, quem, anexo, anexos=None) -> str:
    """A foto da conversa no consumível que entra; sem o nome, a IA daqui lê a foto (fora da trava do Store). 1.160.1: todas
    as fotos da mensagem são do que entra (a IA lê a primeira)."""
    with srv.STORE.lock:
        old = _antigo(srv, a.get("antigo"))
        if old.get("archived"):
            raise ErroFerramenta(f"{old.get('name')} já está nos arquivados.")
    dur = _duracao(srv, a["duracao_dias"]) if a.get("duracao_dias") not in (None, 0) else 0
    arquivos = _fotos_dos_anexos(srv, anexo, anexos, 6)
    nome, detalhes, cat = " ".join(str(a.get("nome") or "").split()), "", ""
    if not nome:
        def erro(msg):
            _sem_arquivos(srv, arquivos)
            return ErroFerramenta(msg)
        if not srv.ai_enabled():
            raise erro("A foto chegou, mas a IA do InventarIA está desligada e não dá para ler o que é. Pergunte o nome do produto e chame de novo com nome.")
        try:
            lidos = srv.ai_identify({"file": arquivos[0], "mode": "single", "consumivel": True}).get("items") or []
        except srv.ApiError as e:
            raise erro(f"Não consegui ler a foto ({e.msg}) Pergunte o nome do produto e chame de novo com nome.") from None
        if not lidos:
            raise erro("Não reconheci o produto na foto. Pergunte o nome e chame de novo com nome.")
        nome, detalhes, cat = lidos[0]["name"], lidos[0].get("details") or "", lidos[0].get("cat") or ""
    with srv.STORE.lock:
        achado = _cons_por(srv, nome)
        corpo = {"dur": dur} if dur else {}
        if achado:
            corpo["id"] = achado["id"]
            if not achado.get("photos"):  # o que já existia fica com as fotos só se não tinha nenhuma
                srv.STORE.update_item(achado["id"], {"photos": arquivos}, quem)
            else:
                _sem_arquivos(srv, arquivos)
        else:
            corpo.update({"name": nome, "details": detalhes, "photos": arquivos, "source": "ia"})
            if cat:
                corpo["cat"] = cat
        return _substituiu(srv, srv.STORE.substitute(old["id"], corpo, quem))


def _arquivar(srv, a, quem) -> str:
    voltar = a.get("voltar_a_usar") is True
    if a.get("ids") is not None:  # 1.174.0: vários de uma vez, como o Arquivar do Selecionar dos Consumíveis
        if not isinstance(a["ids"], list) or not a["ids"]:
            raise ErroFerramenta("ids: uma lista com os ids ou os códigos dos consumíveis.")
        its = list({i["id"]: i for i in (_antigo(srv, x) for x in a["ids"])}.values())
        mudam = [i for i in its if bool(i.get("archived")) == voltar]
        if mudam:
            srv.STORE.update_items([{"id": i["id"], "archived": not voltar} for i in mudam], quem)
        nomes = lambda xs: ", ".join(str(i.get("name") or "") for i in xs)
        ja = [i for i in its if i not in mudam]
        txt = (f"Voltaram a ser usados: {nomes(mudam)}." if voltar else f"Foram para os arquivados: {nomes(mudam)} (o parecer de cada um fica guardado).") if mudam else ""
        return " ".join(x for x in (txt, f"{'Já estavam em uso' if voltar else 'Já estavam nos arquivados'}: {nomes(ja)}." if ja else "") if x)
    it = _antigo(srv, a.get("id"))
    if voltar and not it.get("archived"):
        return f"{it.get('name')} já está em uso (não está nos arquivados)."
    if not voltar and it.get("archived"):
        return f"{it.get('name')} já está nos arquivados."
    novo = srv.STORE.archive_item(it["id"], not voltar, quem)
    return (f"{novo.get('name')} voltou a ser usado." if voltar
            else f"{novo.get('name')} foi para os arquivados (o parecer dele fica guardado; volta com voltar_a_usar).")


# -- 1.178.0: o Amei e o Odiei (o que o coração da linha e o Vocês gostaram? da ficha fazem)
def _gosto(srv, a, quem) -> str:
    g = {"amei": "amei", "odiei": "odiei", "tirar": ""}.get(a.get("gosto"))
    if g is None:
        raise ErroFerramenta("gosto: amei, odiei ou tirar.")
    if a.get("ids") is not None:
        if not isinstance(a["ids"], list) or not a["ids"]:
            raise ErroFerramenta("ids: uma lista com os ids ou os códigos dos consumíveis.")
        its = list({i["id"]: i for i in (_antigo(srv, x) for x in a["ids"])}.values())
    else:
        its = [_antigo(srv, a.get("id"))]
    corpo = {"gosto": g}
    if a.get("por_que") is not None and g:
        corpo["porque"] = " ".join(str(a["por_que"]).split())
    feitos = [srv.STORE.set_gosto(i["id"], corpo, quem) for i in its]
    nomes = ", ".join(str(i.get("name") or "") for i in feitos)
    if not g:
        return f"Sem o Amei e sem o Odiei: {nomes}."
    por = (feitos[0].get("gosto") or {}).get("por") if len(feitos) == 1 else corpo.get("porque")
    return (f"{'Amados' if g == 'amei' else 'Odiados (o EconomIA não sugere mais)'}: {nomes}" + (f" (por quê: {por})" if por else "") + "."
            + ("" if por or len(feitos) > 1 else " Se a pessoa disser por quê, guarde em por_que."))


# -- 1.178.0: as marcas e os produtos odiados (Mais › Amados e odiados)
def _cons_ligados(srv):
    if not srv.consumiveis_enabled():
        raise ErroFerramenta("Os consumíveis estão desligados (Mais › Configurações › Opções › Usar consumíveis). Diga isso à pessoa.")


def _amados_e_odiados(srv) -> str:
    _cons_ligados(srv)
    cats = {}
    for it in srv.STORE.sorted_items():
        g = srv.clean_gosto(it.get("gosto"))
        if not g or not _eh_cons(srv, it):
            continue
        linha = {"id": it["id"], "codigo": srv.STORE.tag(it), "nome": it.get("name") or "", "categoria": srv.STORE.cat_of(it)}
        if g.get("por"):
            linha["por_que"] = g["por"]
        if it.get("archived"):
            linha["arquivado"] = True
        cats.setdefault("amados" if g["v"] == "amei" else "odiados", []).append(linha)
    marcas = lambda lista: [{"id": o["id"], "tipo": o["tipo"], "nome": o["nome"], **({"por_que": o["por"]} if o.get("por") else {})}  # noqa: E731
                            for o in lista]
    # 1.179.3: e as marcas e os produtos amados de fora do inventário (marcados no Escolher a marca do EconomIA)
    return _json({"amados": cats.get("amados", []), "odiados": cats.get("odiados", []), "marcas_e_produtos_amados": marcas(srv.STORE.amados()),
                  "marcas_e_produtos_odiados": marcas(srv.STORE.odiados())})


def _pilhas(srv) -> str:
    """1.227.0: {aparelhos: [{id?, nome, comodo, pilha, bateria, fraca, sensores}]}: os que têm a pilha conhecida, a mais fraca antes. O item
    ligado manda no nome e na pilha; um aparelho sem item vem com a do Battery Notes, sem o id."""
    linhas = []
    for a in srv.aparelhos_ler():
        it = next((i for i in srv.STORE.data["items"] if set(i.get("ha") or []) & set(a["ids"])), None)
        p = (srv.pilha_do_item(it) if it else None) or a["pilha"]
        if p:
            n = a["bateria"]
            linhas.append((101 if n is None else n, {
                **({"id": it["id"]} if it else {}), "nome": (it or {}).get("name") or a["nome"],
                "comodo": ((srv.STORE.room(it["room"]) or {}).get("name") if it else a["area"]) or "", "pilha": srv.aparelhos.pilha_txt(p),
                **({"bateria": srv.aparelhos.bateria_txt(n), "fraca": n <= srv.aparelhos.FRACA, "sensores": a["sensores"]} if n is not None else {})}))
    return _json({"aparelhos": [x for _n, x in sorted(linhas, key=lambda x: (x[0], srv.fold(x[1]["nome"])))]})


def _odiar_marca(srv, a, quem) -> str:
    _cons_ligados(srv)
    tipo = a.get("tipo") or "marca"
    if tipo not in srv.TIPOS_ODIADO:
        raise ErroFerramenta("tipo: marca ou produto.")
    nome = " ".join(str(a.get("nome") or "").split())
    if a.get("tirar") is True:
        lista = srv.STORE.odiados()
        o = next((x for x in lista if a.get("id") and x["id"] == a["id"]), None) or next(
            (x for x in lista if nome and srv.fold(x["nome"]) == srv.fold(nome) and (not a.get("tipo") or x["tipo"] == tipo)), None)
        if not o:
            nomes = "; ".join(f"{x['nome']} ({x['tipo']}, id {x['id']})" for x in lista) or "nenhum"
            raise ErroFerramenta(f"Não achei esse nos odiados. Os odiados: {nomes}.")
        srv.STORE.remove_odiado(o["id"])
        return f"{o['nome']} saiu dos odiados: o EconomIA pode sugerir de novo."
    if not nome:
        raise ErroFerramenta("nome: a marca ou o produto que odeiam.")
    corpo = {"tipo": tipo, "nome": nome}
    if a.get("por_que") is not None:
        corpo["porque"] = a["por_que"]
    o = srv.STORE.add_odiado(corpo, quem)
    return (f"{'A marca' if o['tipo'] == 'marca' else 'O produto'} {o['nome']} está nos odiados" + (f" (por quê: {o['por']})" if o.get("por") else "")
            + ": o EconomIA não sugere mais." + ("" if o.get("por") else " Se a pessoa disser por quê, guarde em por_que."))


# -- 1.115.0: Vendas (o que a tela Mais › Vendas faz)
def _vendas(srv) -> str:
    _, items = srv.visible_data(consumiveis=False)
    taxas = _taxas(srv)
    venda = sorted((i for i in items if i.get("sale")), key=lambda i: str(i["sale"].get("at") or ""), reverse=True)
    vendidos = sorted(srv.STORE.sold(), key=lambda i: (i.get("soldAt") or "", i.get("soldTs") or ""), reverse=True)
    out = {"a_venda": [_linha(srv, i, None, taxas) for i in venda[:MAX_LISTA]], "total_a_venda": len(venda),
           "soma_pedida": round(sum(_num((i["sale"] or {}).get("price")) for i in venda), 2),
           "vendidos": [{"id": i["id"], "nome": i.get("name") or "", "valor_da_venda": _num(i.get("soldValue")), "vendido_em": i.get("soldAt"),
                         "valor_gravado": _num(i.get("value")), "comodo": i.get("soldRoom") or "",
                         "recebimento_no_gerencia": bool(i.get("soldReceived"))} for i in vendidos[:20]],
           "total_vendidos": len(vendidos), "soma_vendida": round(sum(_num(i.get("soldValue")) for i in vendidos), 2),
           "gerencia_recebe": srv.gerencia_recebe() is not None}
    return json.dumps(out, ensure_ascii=False)


def _por_a_venda(srv, a, quem) -> str:
    ids = a.get("ids")
    if not isinstance(ids, list) or not ids:
        raise ErroFerramenta("Falta: ids (os itens).")
    its = list({i["id"]: i for i in (_achar_item(srv, x) for x in ids)}.values())
    cons = [i for i in its if _eh_cons(srv, i)]
    if cons:
        raise ErroFerramenta(f"{cons[0].get('name')} é um consumível: não vai à venda.")
    tirar = a.get("tirar") is True
    if not tirar and len(its) > 1 and a.get("preco") is not None:
        raise ErroFerramenta("O preço vale para um item só: mande um id de cada vez, ou o percentual.")
    pct = a.get("percentual")
    if pct is not None and a.get("preco") is not None:
        raise ErroFerramenta("Mande o preco ou o percentual, não os dois.")
    if tirar:
        fora = [i for i in its if not i.get("sale")]
        if fora:
            raise ErroFerramenta(f"{fora[0].get('name')} não está à venda.")
        srv.STORE.update_items([{"id": i["id"], "sale": False} for i in its], quem)
        return "Fora da venda: " + ", ".join(i.get("name") or "" for i in its) + "."
    venda = {}
    if a.get("preco") is not None:
        venda["price"] = a["preco"]
    if a.get("observacao"):
        venda["note"] = a["observacao"]
    if pct is not None:
        # 1.129.0 (o dono: "Poder colocar um percentual, exemplo -20% ou 20%"): o preço de cada um pelo valor dele
        if not -99 <= float(pct) <= 500:
            raise ErroFerramenta("percentual: de -99 a 500 (-20 é 20% abaixo do valor).")
        taxas = _taxas(srv)
        todo = []
        for i in its:
            v = _v(srv, i, taxas)
            todo.append({"id": i["id"], "sale": {**venda, **({"price": round(v * (1 + float(pct) / 100), 2)} if v > 0 else {})}})
        novos = srv.STORE.update_items(todo, quem)
        linhas = [f"{n.get('name')}: " + (f"R$ {_num((n.get('sale') or {}).get('price')):.2f}".replace(".", ",") if (n.get("sale") or {}).get("price") else "sem preço (sem valor)") for n in novos]
        return f"À venda ({'+' if float(pct) > 0 else ''}{_num(pct):g}% sobre o valor): " + "; ".join(linhas) + "."
    if len(its) == 1:
        # 1.138.2 (o dono, no Pôr à venda: "sugerir o valor atual do item"): sem o preço, o que ainda não está à venda vai pelo
        # valor dele (o de hoje, com o Valor de hoje ligado), como a janela da tela sugere; o que já está fica com o preço dele
        v = _v(srv, its[0], _taxas(srv)) if "price" not in venda and not its[0].get("sale") else 0
        if v > 0:
            venda["price"] = v
        novo = srv.STORE.update_item(its[0]["id"], {"sale": venda or True}, quem)
        preco = (novo.get("sale") or {}).get("price")
        return f"À venda: {_frase(srv, novo)}" + (f", pedindo R$ {_num(preco):.2f}".replace(".", ",") if preco else "") + "."
    srv.STORE.update_items([{"id": i["id"], "sale": venda or True} for i in its], quem)
    return f"{len(its)} itens à venda: " + ", ".join(i.get("name") or "" for i in its) + "."


def _marcar_vendido(srv, a, quem) -> str:
    with srv.STORE.lock:
        it = _achar_item(srv, a.get("id"))
    if a.get("valor") is None:
        raise ErroFerramenta("Falta: valor (por quanto foi vendido).")
    r = srv.vender(it["id"], a.get("valor"), a.get("data"), quem, receber=a.get("receber_no_gerencia") is True)
    v = r["sold"]
    txt = f"Vendido: {v.get('name')} por " + f"R$ {_num(v.get('soldValue')):.2f}".replace(".", ",") + f", em {srv.dia_br(v.get('soldAt'))}. Saiu do inventário (id nos vendidos: {v['id']})."
    if r["recebido"]:
        txt += " O recebimento foi lançado no GerencIA."
    elif r["erro_gerencia"]:
        txt += " O recebimento não foi para o GerencIA: " + r["erro_gerencia"]
    elif srv.gerencia_recebe() is not None and v.get("soldValue"):
        txt += " O recebimento não foi lançado no GerencIA (dá para lançar na tela Vendas)."
    return txt


def _vendido(srv, a) -> dict:
    alvo = str(a.get("id") or "").strip()
    vend = srv.STORE.sold_item(alvo) or next((i for i in srv.STORE.sold() if srv.fold(i.get("name") or "") == srv.fold(alvo)), None)
    if not vend:
        raise ErroFerramenta("Esse item não está nos vendidos. A ferramenta vendas mostra os ids.")
    return vend


def _receber_venda(srv, a) -> str:
    """O Lançar no GerencIA dos Vendidos (o r_sold_receber): o recebimento pelo valor e o dia da venda."""
    vend = _vendido(srv, a)
    if vend.get("soldReceived"):
        raise ErroFerramenta(f"O recebimento de {vend.get('name')} já foi lançado no GerencIA.")
    if not srv.gerencia_recebe():
        raise ErroFerramenta(GERENCIA_NAO_COMPARTILHA)
    srv.receber_vendido(vend["id"])  # a revisão: a mesma reserva da tela, uma vez só
    return f"Recebimento lançado no GerencIA: {vend.get('name')} ({srv._money(vend.get('soldValue') or 0)})."


def _apagar_vendido(srv, a, quem) -> str:
    vend = _vendido(srv, a)
    srv.STORE.delete_sold(vend["id"])
    return f"Tirado dos Vendidos: {vend.get('name')}." + (" O recebimento lançado no GerencIA continua lá." if vend.get("soldReceived") else "") + f" {_devolve(vend['id'])}"


COPIA = ("zone", "name", "details", "cat", "qty", "value", "photos", "photoSrc", "flag", "dur", "usedIn", "warranty", "fipe", "fipeYear", "pilha", "source")


def _duplicar_item(srv, a, quem) -> str:
    """O Duplicar da ficha (o openEditor com dup do app.js): os mesmos campos, num item novo."""
    it = _achar_item(srv, a.get("id"))
    room = srv.STORE.room(it["room"])
    if a.get("comodo") not in (None, ""):
        room = _achar_comodo(srv, a.get("comodo"))
        if isinstance(room, str):
            raise ErroFerramenta(room)
        if (room.get("kind") == "consumiveis") != (srv.STORE.room(it["room"]).get("kind") == "consumiveis"):
            raise ErroFerramenta("Um consumível se duplica nos Consumíveis, e um item da casa num cômodo da casa.")
    vezes = a.get("vezes") if isinstance(a.get("vezes"), int) and not isinstance(a.get("vezes"), bool) else 1
    if not 1 <= vezes <= 10:
        raise ErroFerramenta("vezes: de 1 a 10.")
    corpo = {k: it[k] for k in COPIA if it.get(k) not in (None, "", [])}
    corpo["room"] = room["id"]
    if a.get("nome") not in (None, ""):
        corpo["name"] = a["nome"]
    if a.get("zona") is not None:
        corpo["zone"] = a["zona"]
    elif room["id"] != it["room"]:
        corpo.pop("zone", None)
    feitos = srv.STORE.create_items([dict(corpo) for _ in range(vezes)], quem)
    return (f"{'Cópia criada' if vezes == 1 else f'{vezes} cópias criadas'} de {it.get('name')}: "
            + ", ".join(_frase(srv, x) for x in feitos) + ".")


def _tirar_fotos(srv, a, quem) -> str:
    it = _achar_item(srv, a.get("id"))
    fotos = list(it.get("photos") or [])
    if not fotos:
        raise ErroFerramenta(f"{it.get('name')} não tem fotos.")
    if a.get("todas") is True:
        fica = []
    else:
        quais = sorted({int(n) for n in a.get("quais") or [] if isinstance(n, int) and not isinstance(n, bool)})
        if not quais:
            raise ErroFerramenta(f"Diga quais (os números, de 1 a {len(fotos)}) ou todas true.")
        fora = [n for n in quais if not 1 <= n <= len(fotos)]
        if fora:
            raise ErroFerramenta(f"{it.get('name')} tem {'1 foto' if len(fotos) == 1 else f'{len(fotos)} fotos'}: a {fora[0]} não existe.")
        fica = [f for k, f in enumerate(fotos) if k + 1 not in quais]
    srv.STORE.update_item(it["id"], {"photos": fica}, quem)
    t = len(fotos) - len(fica)
    return f"{'1 foto tirada' if t == 1 else f'{t} fotos tiradas'} de {it.get('name')} ({srv.STORE.tag(it)})" + (f"; {'fica 1' if len(fica) == 1 else f'ficam {len(fica)}'}." if fica else ".")


def _ordenar_comodos(srv, a, quem) -> str:
    """O Organizar de Cômodos (a alça de arrastar da tela, o reorder_rooms): as áreas do app ficam no fim."""
    room = _achar_comodo(srv, a.get("comodo"))
    if isinstance(room, str) or _area(room):
        raise ErroFerramenta("Bens e Consumíveis ficam sempre no fim: só os cômodos da casa mudam de lugar.")
    casa = [r for r in sorted(srv.STORE.data["rooms"], key=lambda r: r.get("order", 0)) if not r.get("kind")]
    pos = a.get("posicao")
    if not isinstance(pos, int) or isinstance(pos, bool) or pos < 1:
        raise ErroFerramenta("posicao: 1 é o primeiro.")
    pos = min(pos, len(casa))
    ids = [r["id"] for r in casa if r["id"] != room["id"]]
    ids.insert(pos - 1, room["id"])
    srv.STORE.reorder_rooms(ids + [r["id"] for r in srv.STORE.data["rooms"] if r.get("kind")])
    nomes = [next(r.get("name") for r in srv.STORE.data["rooms"] if r["id"] == i) for i in ids]
    return f"{room.get('name')} agora é o {pos}º. A ordem: " + ", ".join(nomes) + "."


def _conferido(srv, room) -> dict:
    """1.225.0, IN-R44: como está a conferência de um cômodo, para o resumo e o conferir_comodo: quando foi a última, quantos já
    têm marca na que está andando e os que não achou."""
    e = srv.conferencia.estado(room.get("conf"), srv.conferencia.do_comodo(srv.STORE.data["items"], room["id"]))
    out = {"conferido_em": e["conferido_em"][:10]} if e["conferido_em"] else {}
    if e["andando"]:
        out["conferindo"] = f"{len(e['aqui']) + len(e['nao'])} de {e['total']}"
    if e["nao"]:
        out["nao_achou"] = len(e["nao"])
    return out


def _conferir_comodo(srv, a, quem) -> str:
    room = _achar_comodo(srv, a.get("comodo"))
    if isinstance(room, str) or _area(room):
        raise ErroFerramenta("Só os cômodos da casa se conferem: Bens e Consumíveis não.")
    daqui = set(srv.conferencia.do_comodo(srv.STORE.data["items"], room["id"]))
    marcas = {}
    for campo, v in (("aqui", "aqui"), ("nao_achei", "nao"), ("sem_marca", "")):
        ids = a.get(campo) or []
        if not isinstance(ids, list):
            raise ErroFerramenta(f"{campo}: uma lista de ids.")
        for i in ids:
            it = _achar_item(srv, i)
            if it["id"] not in daqui:
                raise ErroFerramenta(f"{it.get('name')} está emprestado: não entra na conferência." if it.get("lentTo") and it["room"] == room["id"]
                                     else f"{it.get('name')} não está em {room.get('name')}: está em {_nome_comodo(srv, it['room'])}.")
            if it["id"] in marcas:
                raise ErroFerramenta(f"{it.get('name')} veio duas vezes: mande cada item numa lista só.")
            marcas[it["id"]] = v
    velha = room.get("conf") or {}
    fim = velha.get("fim")
    if fim and a.get("de_novo") is not True:  # a de hoje ainda se corrige; na de outro dia, só o Achei
        de_hoje = fim[:10] == srv.now_iso()[:10]
        if a.get("terminar") is True or any(not (v and de_hoje or v == "aqui" and i in velha["nao"]) for i, v in marcas.items()):
            raise ErroFerramenta(f"A última conferência deste cômodo terminou em {fim[8:10]}/{fim[5:7]}/{fim[:4]}. Para conferir outra vez, mande de_novo na primeira chamada. "
                                 "Se a pessoa achou um item que faltava, mande só ele, em aqui.")
    if a.get("de_novo") is True or marcas or a.get("terminar") is True:
        room = srv.STORE.conferir_room(room["id"], {"de_novo": a.get("de_novo") is True, **({"marcas": marcas} if marcas else {}),
                                                    "terminar": a.get("terminar") is True, "resto": {"nao_achei": "nao"}.get(a.get("o_resto"), a.get("o_resto"))})
    e = srv.conferencia.estado(room.get("conf"), srv.conferencia.do_comodo(srv.STORE.data["items"], room["id"]))
    nomes = lambda ids: [{"id": i, "codigo": srv.STORE.tag(srv.STORE.item(i)), "nome": srv.STORE.item(i).get("name")} for i in ids]  # noqa: E731
    return _json({"comodo": room.get("name"), "itens": e["total"], **_conferido(srv, room), "nao_achou": nomes(e["nao"]), "faltam": nomes(e["falta"])})


OPCOES = (("itens_da_casa", "itens"), ("bens", "bens"), ("consumiveis", "consumiveis"), ("zonas", "zones"),
          ("consumiveis_por_comodo", "cons_comodo"), ("novidades", "news"), ("apps_do_celular", "news_apps"), ("apps_do_computador", "news_pc"),
          ("valor_de_hoje", "deprec"), ("sensores", "ha_sensors"), ("avisar_no_celular", "news_aviso"), ("garantia", "garantia"),
          ("avisar_garantia", "garantia_aviso"), ("anexos", "anexos"), ("aparelhos_do_home_assistant", "aparelhos"),
          ("backup_sozinho", "backup_auto"))


def _opcoes(srv, a) -> str:
    st = srv.STORE.settings
    try:
        pessoas = srv.news_people()
    except Exception:  # noqa: BLE001  o Home Assistant fora do ar: sem os nomes
        pessoas = []
    nome = lambda pid: next((p["name"] for p in pessoas if p["id"] == pid), pid)  # noqa: E731
    out = {k: st.get(s) is True for k, s in OPCOES}
    out.update({"itens_da_casa": srv.itens_enabled(), "bens": srv.bens_enabled(), "consumiveis": srv.consumiveis_enabled(), "zonas": srv.zones_enabled(),
                "garantia": srv.garantia_enabled(), "novidades": srv.news_enabled(), "avisar_no_celular": srv.news_aviso(), "backup_sozinho": srv.backup_auto(),
                "conferir_a_cada": srv.news_every(), "horario": srv.news_hora(),
                "aviso_para": [nome(p) for p in st.get("news_para") or []] or "todas as pessoas",
                "garantia_horario": srv.garantia_hora(), "garantia_para": [nome(p) for p in srv.garantia_para()], "usar_ia": srv.ai_enabled()})
    return json.dumps(out, ensure_ascii=False)


def _mudar_opcoes(srv, a) -> str:
    corpo, mud = {}, []
    for k, s in OPCOES:
        if k in a:
            if not isinstance(a[k], bool):
                raise ErroFerramenta(f"{k}: true ou false.")
            corpo[s] = a[k]
            mud.append(f"{k.replace('_', ' ')} {'ligado' if a[k] else 'desligado'}")
    if "conferir_a_cada" in a:
        cada = srv.inteiro_de(a["conferir_a_cada"], 0, srv.CADA_MAX)
        if cada is None:
            raise ErroFerramenta(f"conferir_a_cada: de 1 a {srv.CADA_MAX} dias (0: só quando pedir).")
        corpo["news_every"] = cada
        mud.append("conferir as novidades " + ("só quando pedir" if not cada else "todo dia" if cada == 1 else f"a cada {cada} dias"))
    for k, s, frase in (("horario", "news_hora", "às {}"), ("garantia_horario", "garantia_hora", "o aviso da garantia às {}")):
        if k in a:
            h = str(a[k] or "").strip()
            if not re.fullmatch(r"([01]\d|2[0-3]):(00|30)", h):
                raise ErroFerramenta(f"{k}: HH:MM, de meia em meia hora (como 09:30).")
            corpo[s] = h
            mud.append(frase.format(h))
    for k, s, frase in (("aviso_para", "news_para", "o aviso vai para "), ("garantia_para", "garantia_para", "o aviso da garantia vai para ")):
        if k in a:
            if not isinstance(a[k], list):
                raise ErroFerramenta(f"{k}: a lista das pessoas.")
            pessoas = srv.news_people()
            ids = []
            for v in a[k]:
                n = srv.fold(str(v or ""))
                p = next((p for p in pessoas if srv.fold(p["name"]) == n), None) or next((p for p in pessoas if n and srv.fold(p["name"]).split(" ")[0] == n), None)
                if not p:
                    raise ErroFerramenta(f"{k}: {v} não é uma pessoa da casa. As pessoas: {', '.join(p['name'] for p in pessoas) or 'nenhuma'}.")
                if p["id"] not in ids:
                    ids.append(p["id"])
            corpo[s] = ids
            mud.append(frase + (", ".join(next(p["name"] for p in pessoas if p["id"] == i) for i in ids) or "ninguém"))
    if corpo.get("garantia_aviso") and not corpo.get("garantia_para", srv.garantia_para()):
        mud.append("falta dizer quem recebe o aviso da garantia (garantia_para)")
    if not mud:
        raise ErroFerramenta("Nada a mudar: mande ao menos uma opção. As de agora estão em inventario_opcoes.")
    srv.aplicar_ajustes(corpo)
    return "Opções mudadas: " + "; ".join(mud) + "."


def _apps_novidades(srv, a) -> str:
    srv.need_apps_on()
    apps = srv.apps_read()["apps"]
    n = srv.news_read()
    nomes = {p: srv.app_name(p, apps, n.get("apps_triagem"), n.get("apps_nomes")) for p in apps}
    if a.get("acao") == "listar":
        return ("Apps acompanhados: " + "; ".join(f"{v} ({p})" for p, v in sorted(nomes.items(), key=lambda x: srv.fold(x[1])))) if nomes else "Nenhum app acompanhado ainda."
    v = str(a.get("app") or "").strip()
    pkg = v if v in apps else next((p for p, nm in nomes.items() if srv.fold(nm) == srv.fold(v)), None)
    if not pkg:
        raise ErroFerramenta(f"App não encontrado: {v or '(vazio)'}. Os apps: {', '.join(sorted(nomes.values())) or 'nenhum'}.")
    if a.get("acao") == "apagar":
        srv.app_remove(pkg)
        return f"App tirado das novidades: {nomes[pkg]}. Volta se for usado de novo no celular."
    if a.get("acao") != "renomear":
        raise ErroFerramenta("acao: listar, renomear ou apagar.")
    srv.app_rename({"pacote": pkg, "nome": a.get("novo_nome") or ""})
    novo = " ".join(str(a.get("novo_nome") or "").split())
    return f"{nomes[pkg]} agora se chama {novo}." if novo else f"{nomes[pkg]} volta ao nome de antes."


def _apps_computador(srv, a) -> str:
    """1.176.0: os apps do computador pelo CorrerIA: o Novo app, o Renomear, o Apagar e o Conferir da tela."""
    srv.need_pc_on()
    acao = a.get("acao")
    if acao == "adicionar":
        nomes = a.get("nomes")
        if isinstance(nomes, str):
            nomes = [nomes]
        if not isinstance(nomes, list) or not nomes:
            raise ErroFerramenta("nomes: a lista dos programas para adicionar.")
        limpos = [srv.pc_nome(v) for v in nomes]
        ids = srv._pc_add(limpos, "manual")
        pcs = srv.pc_read()["apps"]
        novos = [pcs[i]["nome"] for i in ids]
        ja = [n for n in limpos if srv.fold(n) not in {srv.fold(x) for x in novos}]
        return ((f"Adicionado: {', '.join(novos)}." if novos else "Nada novo.") + (f" Já estavam na lista: {', '.join(dict.fromkeys(ja))}." if ja else ""))
    lista = srv.pc_overview()["lista"]
    if acao == "listar":
        if not lista:
            return "Nenhum app do computador ainda (adicionar põe na lista)."
        out = []
        for x in lista:
            r = x.get("res") or {}
            nov = (r.get("news") or {}).get("novidades") or []
            out.append({"id": x["pacote"], "nome": x["nome"], "conferido_em": (r.get("at") or "")[:10] or None,
                        "novidades": [{k: n.get(k) or "" for k in ("titulo", "resumo", "data", "fonte")} for n in nov[:5]]})
        return json.dumps({"total": len(out), "apps": out}, ensure_ascii=False)
    if acao not in ("renomear", "apagar", "conferir"):
        raise ErroFerramenta("acao: listar, adicionar, renomear, apagar ou conferir.")

    def achar(v):
        v = str(v or "").strip()
        a_ = next((x for x in lista if x["pacote"] == v or srv.fold(x["nome"]) == srv.fold(v)), None)
        if not a_:
            raise ErroFerramenta(f"App não encontrado: {v or '(vazio)'}. Os apps: {', '.join(x['nome'] for x in lista) or 'nenhum'}.")
        return a_
    if acao == "conferir":
        if _lote_andando(srv, "lote"):
            raise ErroFerramenta("Já tem uma conferência das Pesquisas da IA andando: espere terminar (Mais › Pesquisas da IA).")
        if a.get("app"):
            x = achar(a["app"])
            srv.app_news_job_start({"pacote": x["pacote"]})
            return f"Conferindo {x['nome']} em segundo plano, cerca de um minuto. Depois, listar mostra."
        if not lista:
            raise ErroFerramenta("Nenhum app do computador para conferir: adicione antes.")
        esc = [achar(v) for v in a["apps"]] if isinstance(a.get("apps"), list) and a["apps"] else None
        srv.news_batch_start(so="pc", itens=[x["pacote"] for x in esc] if esc else None)
        n = len(esc) if esc else len(lista)
        return f"Conferindo {n} {'app' if n == 1 else 'apps'} do computador em segundo plano, cerca de um minuto cada. Depois, listar mostra."
    x = achar(a.get("app"))
    if acao == "apagar":
        srv.pc_remove(x["pacote"])
        return f"App tirado da lista: {x['nome']}, com as novidades achadas."
    srv.pc_rename(x["pacote"], {"nome": a.get("novo_nome")})
    return f"{x['nome']} agora se chama {' '.join(str(a.get('novo_nome')).split())}."


def _fazer_backup(srv, a) -> str:
    b = srv.create_backup()
    return f"Backup salvo em share/inventario/{b.get('name') if isinstance(b, dict) else b}."


def _desfazer_venda(srv, a, quem) -> str:
    alvo = str(a.get("id") or "").strip()
    vend = srv.STORE.sold_item(alvo) or next((i for i in srv.STORE.sold() if srv.fold(i.get("name") or "") == srv.fold(alvo)), None)
    if not vend:
        raise ErroFerramenta("Esse item não está nos vendidos. A ferramenta vendas mostra os ids.")
    it = srv.STORE.unsell_item(vend["id"])
    return f"De volta ao inventário: {_frase(srv, it)}." + (" O recebimento lançado no GerencIA continua lá." if vend.get("soldReceived") else "")


def _editar_comodo(srv, a, quem) -> str:
    room = _achar_comodo(srv, a.get("comodo"))
    if room.get("kind"):
        raise ErroFerramenta(f"{room.get('name')} é uma área do app: não se renomeia nem se apaga.")
    if a.get("apagar") is True:
        n = sum(1 for i in srv.STORE.data["items"] if i.get("room") == room["id"])
        if n:
            raise ErroFerramenta(f"{room['name']} tem {n} {'item' if n == 1 else 'itens'}: mova (inventario_mover_itens) ou apague antes.")
        srv.STORE.delete_room(room["id"])
        return f"Cômodo apagado: {room['name']}. {_devolve(room['id'])}"
    mud = {}
    if a.get("nome") not in (None, ""):
        nome = _texto(srv, a.get("nome"), 60, "nome do cômodo", obrig=True)
        if any(srv.fold(r.get("name") or "") == srv.fold(nome) and r["id"] != room["id"] for r in srv.STORE.data["rooms"]):
            raise ErroFerramenta(f"Já existe o cômodo {nome}.")
        mud["name"] = nome
    if a.get("codigo") not in (None, ""):
        mud["code"] = _texto(srv, a.get("codigo"), 4, "código")
    if not mud:
        raise ErroFerramenta("Diga o que muda: nome ou codigo (ou apagar).")
    antes = dict(room)
    r = srv.STORE.update_room(room["id"], mud)
    partes = ([f"nome {antes['name']} → {r['name']}"] if r["name"] != antes["name"] else []) + \
             ([f"código {antes['code']} → {r['code']} (os itens viram {r['code']}-001…)"] if r["code"] != antes["code"] else [])
    return "Cômodo mudado: " + ("; ".join(partes) or "nada mudou") + "."


def _categoria(srv, a, quem) -> str:
    cons = a.get("consumiveis") is True
    if cons and not srv.consumiveis_enabled():
        raise ErroFerramenta("Os consumíveis estão desligados no InventarIA (Mais › Configurações › Opções › Usar consumíveis).")
    acao, de = a.get("acao"), " dos consumíveis" if cons else ""
    if acao == "nova":
        corpo = {"name": a.get("nome"), **({"kind": "consumiveis"} if cons else {}), **({"cor": a["cor"]} if a.get("cor") else {})}
        c = srv.STORE.create_cat(corpo)
        return f"Categoria{de} criada: {c['name']} ({c.get('cor')}). id {c['id']}"
    cid = _achar_categoria(srv, a.get("nome"), cons)
    velho = (srv.STORE.cons_cat_map() if cons else srv.STORE.cat_map()).get(cid, cid)
    if acao == "apagar":
        n = srv.STORE.delete_cat(cid)
        return f"Categoria apagada: {velho}." + (f" {n} {'item foi' if n == 1 else 'itens foram'} para Outros." if n else "")
    corpo = {**({"name": a["novo_nome"]} if str(a.get("novo_nome") or "").strip() else {}), **({"cor": a["cor"]} if a.get("cor") else {})}
    if not corpo:
        raise ErroFerramenta("Diga o que muda: novo_nome e/ou cor.")
    c = srv.STORE.update_cat(cid, corpo)
    return f"Categoria mudada: {velho}" + (f" → {c['name']}" if c["name"] != velho else "") + f" ({c.get('cor')})."


# ---------------------------------------------------------------- chamar

def conferir_argumentos(nome, argumentos) -> dict:
    """Os argumentos de uma ferramenta: um objeto só com os campos dela (a IA lê o erro e tenta de novo)."""
    f = POR_NOME.get(str(nome or ""))
    if not f:
        raise LookupError(f"Ferramenta desconhecida: {nome}.")
    if argumentos is None:
        argumentos = {}
    if not isinstance(argumentos, dict):
        raise ErroFerramenta("argumentos precisa ser um objeto, como {\"id\": \"sal-003\"}.")
    campos = f["entrada"]["properties"]
    sobra = sorted(set(argumentos) - set(campos))
    if sobra:
        raise ErroFerramenta(f"Argumento desconhecido: {', '.join(sobra)}. Valem: {', '.join(campos) or 'nenhum'}.")
    falta = [k for k in f["entrada"]["required"] if argumentos.get(k) in (None, "", [])]
    if falta:
        raise ErroFerramenta(f"Falta: {', '.join(falta)}.")
    return argumentos


_CAMPOS_FOTO = ("nome", "valor", "categoria", "duracao_dias", "usado_em", "detalhes", "zona")


def _vieram(anexo, anexos) -> list:
    """As fotos da mensagem, na ordem em que vieram (anexos, até 6; ou só o anexo)."""
    return [x for x in (anexos if isinstance(anexos, list) and anexos else [anexo]) if isinstance(x, dict)][:6]


def _numeros(v, n, onde) -> list | None:
    """1.160.0: as fotos de um item pelos números (1 a n); None sem eles."""
    if v in (None, []):
        return None
    if isinstance(v, int) and not isinstance(v, bool):
        v = [v]
    if not isinstance(v, list) or not v or not all(isinstance(x, int) and not isinstance(x, bool) for x in v):
        raise ErroFerramenta(f"{onde}fotos é uma lista com os números das fotos, como [1] ou [2, 3].")
    fora = [x for x in v if not 1 <= x <= n]
    if fora:
        raise ErroFerramenta(f"{onde}não há a foto {fora[0]}: " + ("veio 1 foto." if n == 1 else f"vieram {n} fotos, de 1 a {n}."))
    return list(dict.fromkeys(v))


_SEM_PESO = {"de", "da", "do", "das", "dos", "com", "para", "e", "a", "o", "em", "no", "na"}


def _mesma_coisa(srv, x, y) -> bool:
    """1.160.0: dois nomes lidos de duas fotos são a mesma coisa (o mesmo nome, ou todas as palavras de um, pelo menos duas,
    estão no outro: «Ventilador Brisa 30» e «Ventilador de mesa Brisa 30 Turbo»)."""
    a = set(re.findall(r"[a-z0-9]+", srv.fold(x))) - _SEM_PESO
    b = set(re.findall(r"[a-z0-9]+", srv.fold(y))) - _SEM_PESO
    if a == b:
        return True
    menor, maior = sorted((a, b), key=len)
    return len(menor) >= 2 and menor <= maior


def _ler_fotos(srv, arquivos, corpo) -> list:
    """1.160.0: cada foto lida pela IA daqui, ao mesmo tempo (o CorrerIA espera 150 s): [itens lidos de cada uma]."""
    from concurrent.futures import ThreadPoolExecutor

    def ler(arquivo):
        try:
            return srv.ai_identify(dict(corpo, file=arquivo) if isinstance(arquivo, str) else dict(corpo, _arquivo=arquivo)).get("items") or []
        except srv.ApiError as e:
            return e
    if len(arquivos) == 1:
        return [ler(arquivos[0])]
    with ThreadPoolExecutor(max_workers=min(6, len(arquivos))) as ex:
        return list(ex.map(ler, arquivos))


def _sem_arquivos(srv, arquivos):
    for arquivo in arquivos:
        if not isinstance(arquivo, str):  # um PNG ou um PDF (1.180.0): não foi guardado
            continue
        for pasta in (srv.PHOTOS_DIR, srv.THUMBS_DIR):
            try:
                os.unlink(os.path.join(pasta, arquivo))
            except OSError:
                pass


def _por_foto(srv, a, quem, anexo, anexos=None) -> str:
    """As fotos da conversa viram itens: guarda as fotos, lê com a IA daqui o que falta (fora da trava do Store: a leitura
    demora) e cadastra pelas regras do cadastrar_itens, com as fotos nos itens. 1.158.0: todas as fotos da mensagem. 1.160.0:
    itens, cada um com as fotos dele (fotos: os números); sem itens nem nome e com várias fotos, a IA lê cada uma e as fotos
    da mesma coisa ficam juntas, num item; coisas diferentes viram itens diferentes."""
    cons = a.get("duracao_dias") not in (None, 0) or a.get("usado_em") not in (None, "") or srv.fold(str(a.get("comodo") or "")) in ("consumiveis", "consumivel")
    vieram = _vieram(anexo, anexos)
    if not vieram:
        _foto_do_anexo(srv, None)
    n = len(vieram)
    lote = a.get("itens")
    pedidos = []  # (os campos do item, os números das fotos dele)
    if lote not in (None, []):
        if not isinstance(lote, list):
            raise ErroFerramenta("itens é uma lista: [{fotos: [1], nome, valor}, …], um por coisa.")
        if [k for k in ("nome", "valor", "fotos") if a.get(k) not in (None, "", [])]:
            raise ErroFerramenta("Com itens, o nome, o valor e as fotos vão dentro de cada item.")
        for k, x in enumerate(lote, 1):
            if not isinstance(x, dict):
                raise ErroFerramenta(f"Item {k}: mande um objeto, como {{\"fotos\": [1], \"nome\": \"Abajur\"}}.")
            sobra = sorted(set(x) - set(_CAMPOS_FOTO) - {"fotos"})
            if sobra:
                raise ErroFerramenta(f"Item {k}: campo desconhecido: {', '.join(sobra)}. Valem: fotos, {', '.join(_CAMPOS_FOTO)}.")
            nums = _numeros(x.get("fotos"), n, f"Item {k}: ")
            if nums is None:
                if len(lote) != n:
                    raise ErroFerramenta(f"Item {k}: diga as fotos dele, como fotos: [1] (vieram {n} fotos para {len(lote)} itens).")
                nums = [k]
            pedidos.append(({c: x[c] for c in _CAMPOS_FOTO if x.get(c) not in (None, "")}, nums))
        geral = {c: a[c] for c in ("categoria", "duracao_dias", "usado_em", "detalhes", "zona") if a.get(c) not in (None, "")}
        pedidos = [(dict(geral, **item), nums) for item, nums in pedidos]
    else:
        item = {c: a[c] for c in _CAMPOS_FOTO if a.get(c) not in (None, "")}
        pedidos = [(item, _numeros(a.get("fotos"), n, "") or list(range(1, n + 1)))]
    usadas = sorted({x for _, nums in pedidos for x in nums})
    guardadas = {x: _foto_do_anexo(srv, vieram[x - 1]) for x in usadas}
    separar = len(pedidos) == 1 and not pedidos[0][0].get("nome") and len(pedidos[0][1]) > 1
    sem_nome = [k for k, (item, _) in enumerate(pedidos) if not item.get("nome")]
    if sem_nome and not srv.ai_enabled():
        _sem_arquivos(srv, guardadas.values())
        raise ErroFerramenta("As fotos chegaram, mas a IA do InventarIA está desligada e não dá para ler o que é. Pergunte o nome e chame de novo com nome.")
    corpo = {"mode": "single", "consumivel": cons}
    if separar:  # cada foto lida; as da mesma coisa ficam juntas
        nums = pedidos[0][1]
        lidas = _ler_fotos(srv, [guardadas[x] for x in nums], corpo)
        grupos = []  # [lido, números]
        for x, lido in zip(nums, lidas):
            if isinstance(lido, Exception) or not lido:
                continue
            g = next((g for g in grupos if _mesma_coisa(srv, g[0]["name"], lido[0]["name"])), None)
            if g:
                g[1].append(x)
            else:
                grupos.append([lido[0], [x]])
        if not grupos:
            _sem_arquivos(srv, guardadas.values())
            raise ErroFerramenta("Não reconheci nada nas fotos. Pergunte o que é e chame de novo com nome.")
        if len(grupos) > 1 and [c for c in ("valor", "categoria", "detalhes") if pedidos[0][0].get(c) not in (None, "")]:
            _sem_arquivos(srv, guardadas.values())
            raise ErroFerramenta(f"As {len(nums)} fotos são de {len(grupos)} coisas diferentes: "
                                 + "; ".join(f"{'foto' if len(g[1]) == 1 else 'fotos'} {', '.join(map(str, g[1]))}: {g[0]['name']}" for g in grupos)
                                 + ". Chame de novo com itens, um por coisa, cada um com fotos, nome e o valor dele.")
        sem_leitura = [x for x, lido in zip(nums, lidas) if isinstance(lido, Exception) or not lido]
        base = {c: v for c, v in pedidos[0][0].items() if c not in ("nome", "valor", "categoria", "detalhes")}
        pedidos = []
        for lido, gnums in grupos:
            item = dict(base, nome=lido["name"])
            item.setdefault("detalhes", lido.get("details") or "")
            if lido.get("cat"):
                item.setdefault("categoria", lido["cat"])
            pedidos.append((item, gnums))
        if len(grupos) == 1:
            pedidos[0][0].update({c: v for c, v in a.items() if c in ("valor", "categoria", "detalhes") and v not in (None, "")})
            pedidos[0] = (pedidos[0][0], nums)
            sem_leitura = []
    else:
        sem_leitura = []
        if sem_nome:
            lidas = _ler_fotos(srv, [guardadas[pedidos[k][1][0]] for k in sem_nome], corpo)
            for k, lido in zip(sem_nome, lidas):
                if isinstance(lido, Exception):
                    _sem_arquivos(srv, guardadas.values())
                    raise ErroFerramenta(f"Não consegui ler a foto {pedidos[k][1][0]} ({lido.msg}) Pergunte o nome do item e chame de novo com nome.")
                if not lido:
                    _sem_arquivos(srv, guardadas.values())
                    raise ErroFerramenta(f"Não reconheci nada na foto {pedidos[k][1][0]}. Pergunte o nome do item e chame de novo com nome.")
                item = pedidos[k][0]
                item["nome"] = lido[0]["name"]
                item.setdefault("detalhes", lido[0].get("details") or "")
                if lido[0].get("cat"):
                    item.setdefault("categoria", lido[0]["cat"])
    um_lote = {"comodo": a.get("comodo"), "itens": [item for item, _ in pedidos]}
    fotos = [[guardadas[x] for x in nums] for _, nums in pedidos]
    try:
        with srv.STORE.lock:
            txt = _cadastrar(srv, um_lote, quem, fotos=fotos if len(pedidos) > 1 else fotos[0])
    except ErroFerramenta:
        _sem_arquivos(srv, guardadas.values())
        raise
    sobram = [x for x in guardadas if not any(x in nums for _, nums in pedidos)]
    _sem_arquivos(srv, [guardadas[x] for x in sobram])
    if sem_leitura:
        txt += f"\nNão reconheci {'a foto' if len(sem_leitura) == 1 else 'as fotos'} {', '.join(map(str, sem_leitura))}: pergunte à pessoa o que é."
    return txt


def _foto_do_anexo(srv, anexo) -> str:
    """Guarda a foto que veio do CorrerIA e devolve o nome do arquivo."""
    b64 = anexo.get("b64") if isinstance(anexo, dict) and isinstance(anexo.get("b64"), str) else ""
    b64 = b64.split(",", 1)[1] if b64.startswith("data:") and "," in b64 else b64
    if not b64:
        raise ErroFerramenta("Não chegou nenhuma foto. Peça para a pessoa mandar a foto de novo, com o pedido junto.")
    return srv.save_photo({"full": b64})["file"]


# 1.158.0 (o dono, no CorrerIA: "mandei imagens mas não salvou as imagens"): todas as fotos da mensagem, até o que cabe
MAX_FOTOS_ITEM = 12


def _fotos_dos_anexos(srv, anexo, anexos, cabem) -> list:
    """As fotos que vieram do CorrerIA (anexos, todas; ou só o anexo), guardadas: os nomes dos arquivos, até `cabem`."""
    lista = [x for x in (anexos if isinstance(anexos, list) and anexos else [anexo]) if isinstance(x, dict)][:6]
    if not lista:
        return [_foto_do_anexo(srv, None)]
    return [_foto_do_anexo(srv, x) for x in lista[:max(1, cabem)]]


def _anexar_foto(srv, a, quem, anexo, anexos=None) -> str:
    """1.93.0: a foto da conversa num item que já existe (como o Adicionar foto da ficha); 1.116.0: ou num cômodo (comodo,
    sem o id), como o Adicionar foto do Editar cômodo. 1.158.0: todas as fotos da mensagem."""
    if not str(a.get("id") or "").strip():
        if not str(a.get("comodo") or "").strip():
            raise ErroFerramenta("Diga o item (id) ou o cômodo (comodo).")
        with srv.STORE.lock:
            room = _achar_comodo(srv, a.get("comodo"))
            if isinstance(room, str) or _area(room):
                raise ErroFerramenta("A foto vai para um cômodo da casa, não para uma área do app.")
            arquivos = _fotos_dos_anexos(srv, anexo, anexos, 6)
            for arquivo in arquivos:
                room = srv.STORE.add_room_photo(room["id"], {"file": arquivo})
            n = len(room.get("photos") or [])
            return (f"{'Foto guardada' if len(arquivos) == 1 else f'{len(arquivos)} fotos guardadas'} no cômodo {room.get('name')}: "
                    f"agora {'tem 1 foto' if n == 1 else f'tem {n} fotos'}.")
    with srv.STORE.lock:
        it = _achar_item(srv, a.get("id"))
        antes = list(it.get("photos") or [])
        if len(antes) >= MAX_FOTOS_ITEM:
            raise ErroFerramenta(f"{it.get('name')} já tem {MAX_FOTOS_ITEM} fotos, o máximo. Tire uma pela tela do InventarIA antes.")
        vieram = len([x for x in (anexos if isinstance(anexos, list) and anexos else [anexo]) if isinstance(x, dict)][:6])
        arquivos = _fotos_dos_anexos(srv, anexo, anexos, MAX_FOTOS_ITEM - len(antes))
        fotos = antes + arquivos
        srv.STORE.update_item(it["id"], {"photos": fotos}, quem)
        sobra = vieram - len(arquivos)
        return (f"{'Foto guardada' if len(arquivos) == 1 else f'{len(arquivos)} fotos guardadas'} em {it.get('name')} ({srv.STORE.tag(it)}): "
                f"agora {'tem 1 foto' if len(fotos) == 1 else f'tem {len(fotos)} fotos'}."
                + (f" {sobra} não {'coube' if sobra == 1 else 'couberam'} (até {MAX_FOTOS_ITEM} por item)." if sobra > 0 else ""))


def _arquivo_do_anexo(srv, anexo):
    """1.180.0: uma foto JPG é guardada como as outras (o nome); um PNG ou um PDF vai para a IA como veio: (bytes, tipo)."""
    b64 = anexo.get("b64") if isinstance(anexo, dict) and isinstance(anexo.get("b64"), str) else ""
    b64 = b64.split(",", 1)[1] if b64.startswith("data:") and "," in b64 else b64
    try:
        dado = base64.b64decode(b64[:96], validate=False) if b64 else b""
    except (ValueError, TypeError):
        dado = b""
    tipo = srv.tipo_do_arquivo(dado)
    if tipo in ("", "image/jpeg", "image/webp"):
        return _foto_do_anexo(srv, anexo)
    try:
        dado = base64.b64decode(b64, validate=True)
    except (ValueError, TypeError):
        raise ErroFerramenta("O arquivo chegou estragado. Peça para a pessoa mandar de novo.") from None
    if len(dado) > srv.ANEXO_MAX:
        raise ErroFerramenta("O arquivo passa de 15 MB: peça uma foto ou um PDF menor.")
    return (dado, tipo)


def _anexos(srv, a) -> str:
    """1.180.0: os anexos de um item, de um bem ou de um vendido: o nome, o tipo, o tamanho e a data (nunca o conteúdo)."""
    s = str(a.get("id") or "").strip()
    vend = next((v for v in srv.STORE.sold() if s and str(v.get("id") or "").lower() == s.lower()), None)
    it = vend or _achar_item(srv, s)
    if _eh_cons(srv, it) and not vend:
        raise ErroFerramenta(f"{it.get('name')} é um consumível: consumíveis não têm anexos.")
    tipos = {"application/pdf": "PDF", "image/jpeg": "foto JPG", "image/png": "foto PNG", "image/webp": "foto WebP"}
    lista = [{"nome": x["nome"], "tipo": tipos[x["tipo"]], "tamanho_kb": max(1, round(x["tam"] / 1024)), "em": x["em"][:10]}
             for x in srv.clean_anexos(it.get("anexos"))]
    return json.dumps({"id": it["id"], "nome": it.get("name") or "", "vendido": bool(vend), "total": len(lista), "anexos": lista,
                       **({} if lista else {"obs": "Este item não tem anexos. A pessoa põe pela ficha do item, em Anexos."})},
                      ensure_ascii=False)


def _ler_arquivo(srv, a, anexo, anexos=None) -> str:
    """1.93.0: o Digitalizar com IA de várias coisas numa foto, pelo CorrerIA: a IA daqui lê e devolve o que há; nada é
    cadastrado e a foto não fica guardada. 1.160.0: cada foto da mensagem, com o número dela (Foto 1, Foto 2…)."""
    if not srv.ai_enabled():
        raise ErroFerramenta("A IA do InventarIA está desligada (Mais › Configurações › Integrações › Usar IA): não dá para ler a foto. Diga isso à pessoa.")
    vieram = _vieram(anexo, anexos)
    if not vieram:
        _foto_do_anexo(srv, None)
    corpo = {"mode": "multi", "hint": " ".join(str(a.get("dica") or "").split())[:300]}
    cons = a.get("consumiveis") is True or srv.fold(str(a.get("comodo") or "")) in ("consumiveis", "consumivel")
    if cons and not srv.consumiveis_enabled():
        raise ErroFerramenta("Os consumíveis estão desligados no InventarIA (Mais › Configurações › Opções › Usar consumíveis). Diga isso à pessoa.")
    if cons:
        corpo["consumivel"] = True
    elif a.get("comodo") not in (None, ""):
        room = _achar_comodo(srv, a.get("comodo"))
        if not isinstance(room, str) and not _area(room):
            corpo["room"] = room["id"]
    arquivos = [_arquivo_do_anexo(srv, x) for x in vieram]
    try:
        lidas = _ler_fotos(srv, arquivos, corpo)
    finally:
        _sem_arquivos(srv, arquivos)
    erros = [x for x in lidas if isinstance(x, Exception)]
    if len(erros) == len(lidas):
        raise ErroFerramenta(f"O InventarIA não conseguiu ler {'a foto' if len(lidas) == 1 else 'as fotos'} ({erros[0].msg}) Diga isso à pessoa, sem inventar o que há nelas.")
    if cons:  # 1.94.0: só os consumíveis, com a duração estimada e os que já existem (pelo nome, sem acento nem maiúsculas)
        ccats = srv.STORE.cons_cat_map()
        with srv.STORE.lock:
            area = next((r["id"] for r in srv.STORE.data["rooms"] if r.get("kind") == "consumiveis"), None)
            tem = {srv.fold(i["name"]): i["name"] for i in srv.STORE.data["items"] if area and i["room"] == area}

        def linha(it):
            extra = "; ".join(x for x in (ccats.get(it.get("cat")), " ".join(str(it.get("details") or "").split())[:160],
                                          f"duração estimada: {it['dur']} dias" if it.get("dur") else "") if x)
            ja = tem.get(srv.fold(it["name"]))
            return f"- {it['name']}" + (f" ({extra})" if extra else "") + (f" [já está nos consumíveis: {ja}]" if ja else "")
        quais, conta = "consumível", "consumíveis"
        fim = ("\nNada foi cadastrado. São todos consumíveis: não pergunte se são bens nem peça valor. Mostre a lista à pessoa e proponha "
               "cadastrar no cômodo «Consumíveis» os que ainda não estão cadastrados (com as fotos, inventario_cadastrar_por_foto "
               "com itens e as fotos de cada um; sem elas, inventario_cadastrar_itens), com duracao_dias (a que a pessoa disse; "
               "sem ela, a estimada, dizendo que é estimada), a categoria e os detalhes daqui.")
    else:
        cats = srv.STORE.cat_map()

        def linha(it):
            extra = "; ".join(x for x in (cats.get(it.get("cat")), " ".join(str(it.get("details") or "").split())[:160]) if x)
            return f"- {it['name']}" + (f" ({extra})" if extra else "") + (f" [parece já estar cadastrado: {it['existing']}]" if it.get("existing") else "")
        quais, conta = "item", "itens"
        fim = ("\nNada foi cadastrado. Mostre à pessoa e cadastre os que ela quiser (o valor é ela quem diz): com as fotos, "
               "inventario_cadastrar_por_foto com itens, um por coisa, cada um com fotos [o número da foto]; sem as fotos, "
               "inventario_cadastrar_itens.")
    if len(lidas) == 1:
        lidos = lidas[0]
        if not lidos:
            return "A IA do InventarIA leu a foto e não reconheceu nenhum item nela. Diga isso à pessoa e pergunte o que ela quer fazer."
        return (f"Na foto (lida pela IA do InventarIA) {f'há 1 {quais}' if len(lidos) == 1 else f'há {len(lidos)} {conta}'}:\n"
                + "\n".join(linha(it) for it in lidos) + fim)
    partes = []
    for k, lidos in enumerate(lidas, 1):
        if isinstance(lidos, Exception):
            partes.append(f"Foto {k}: não consegui ler ({lidos.msg})")
        elif not lidos:
            partes.append(f"Foto {k}: nada reconhecido.")
        else:
            partes.append(f"Foto {k}:\n" + "\n".join(linha(it) for it in lidos))
    return (f"As {len(lidas)} fotos (lidas pela IA do InventarIA, cada uma com o número dela, na ordem em que vieram):\n"
            + "\n".join(partes) + "\nA mesma coisa em duas fotos é um item só, com as duas fotos." + fim)


def chamar(srv, nome, argumentos, pessoa=None, cliente=None, anexo=None, anexos=None) -> str:
    """Roda a ferramenta (as de gravar mudam o inventário pelo Store, que grava, sobe a rev e faz a versão automática)."""
    a = conferir_argumentos(nome, argumentos)
    fora = desligada(srv, nome)  # 1.179.5: a que saiu da lista (uma chave desligada) diz por quê
    if fora:
        raise ErroFerramenta(fora)
    quem = _quem(pessoa, cliente)
    if nome == "avaliar":  # 1.103.0: a IA pesquisa na web, fora da trava do Store
        try:
            return _avaliar(srv, a)
        except srv.ApiError as e:
            raise ErroFerramenta(e.msg) from None
    if nome in ("pareceres", "apagar_pesquisa", "recursos", "buscar_recursos", "avaliar_varios", "conferir_novidades"):  # 1.107.0: cada arquivo tem a trava dele
        try:
            return {"pareceres": _pareceres, "apagar_pesquisa": _apagar_pesquisa, "recursos": _recursos,
                    "buscar_recursos": _buscar_recursos, "avaliar_varios": _avaliar_varios,
                    "conferir_novidades": _conferir_novidades}[nome](srv, a)
        except srv.ApiError as e:
            raise ErroFerramenta(e.msg) from None
    if nome in ("receber_venda", "opcoes", "mudar_opcoes", "apps_novidades", "apps_computador", "fazer_backup"):  # 1.116.0: fora da trava do Store
        try:
            return {"receber_venda": _receber_venda, "opcoes": _opcoes, "mudar_opcoes": _mudar_opcoes, "apps_novidades": _apps_novidades,
                    "apps_computador": _apps_computador, "fazer_backup": _fazer_backup}[nome](srv, a)
        except srv.ApiError as e:
            raise ErroFerramenta(e.msg) from None
    if nome == "agora":  # 1.215.0: quem já está na lista de compras do EconomIA, perguntado fora da trava do Store
        srv.lista_por_tras(srv.consumiveis_acabando(AGORA_ACABA), espera=2)
    if nome == "indicadores":  # 1.181.0: as contas do graficos.py (as da tela Gráficos); lê a taxa do GerencIA, fora da trava do Store
        return _json(srv.indicadores(a.get("graficos") is True))
    if nome == "marcar_vendido":  # 1.115.0: pode falar com o GerencIA, fora da trava do Store
        try:
            return _marcar_vendido(srv, a, quem)
        except srv.ApiError as e:
            raise ErroFerramenta(e.msg) from None
    if nome in ("trazer_de_volta", "juntar_itens"):  # 1.224.0: pode ligar uma opção ou falar com o ResolvIA, fora da trava do Store
        try:
            return _trazer_de_volta(srv, a) if nome == "trazer_de_volta" else _juntar(srv, a, quem)
        except srv.ApiError as e:
            raise ErroFerramenta(e.msg) from None
    if nome == "fipe":  # 1.114.0: consulta a internet, fora da trava do Store
        try:
            return _fipe(srv, a)
        except srv.ApiError as e:
            raise ErroFerramenta(e.msg) from None
    if nome == "preco_mercado":
        try:
            return _preco_mercado(srv, a)
        except srv.ApiError as e:
            raise ErroFerramenta(e.msg) from None
    if nome == "cotas":
        return _cotas(srv)
    if nome in ("tarefas_do_item", "criar_tarefa_do_item", "concluir_tarefa_do_item"):  # 1.113.0: falam com o Home Assistant, fora da trava do Store
        try:
            if nome == "concluir_tarefa_do_item":
                return _concluir_tarefa_do_item(srv, a, quem)
            return _tarefas_do_item(srv, a) if nome == "tarefas_do_item" else _criar_tarefa_do_item(srv, a, quem)
        except srv.ApiError as e:
            raise ErroFerramenta(e.msg) from None
    if nome in ("cadastrar_por_foto", "anexar_foto", "ler_arquivo", "substituir_por_foto"):  # as que recebem a foto (a leitura por IA fica fora da trava do Store)
        try:
            if nome == "substituir_por_foto":
                return _substituir_por_foto(srv, a, quem, anexo, anexos)
            if nome == "cadastrar_por_foto":
                return _por_foto(srv, a, quem, anexo, anexos)
            return _anexar_foto(srv, a, quem, anexo, anexos) if nome == "anexar_foto" else _ler_arquivo(srv, a, anexo, anexos)
        except srv.ApiError as e:
            raise ErroFerramenta(e.msg) from None
    try:
        with srv.STORE.lock:
            if nome == "resumo":
                return _resumo(srv)
            if nome == "agora":
                return _agora(srv)
            if nome == "buscar_itens":
                return _buscar(srv, a)
            if nome == "ver_item":
                return _ver(srv, a)
            if nome == "anexos":
                return _anexos(srv, a)
            if nome == "novidades":
                return _novidades(srv, a)
            if nome == "vendas":
                return _vendas(srv)
            if nome == "amados_e_odiados":
                return _amados_e_odiados(srv)
            if nome == "pilhas":
                return _pilhas(srv)
            if nome == "apagados":
                return _apagados(srv, a)
            faz = {"cadastrar_itens": _cadastrar, "editar_item": _editar, "mover_itens": _mover, "apagar_item": _apagar,
                   "alterar_itens": _alterar_itens, "novo_comodo": _novo_comodo, "comprei": _comprei, "substituir_consumivel": _substituir, "arquivar_consumivel": _arquivar, "gosto_consumivel": _gosto, "odiar_marca": _odiar_marca, "editar_comodo": _editar_comodo, "categoria": _categoria,
                   "por_a_venda": _por_a_venda, "desfazer_venda": _desfazer_venda, "apagar_vendido": _apagar_vendido,
                   "duplicar_item": _duplicar_item, "tirar_fotos": _tirar_fotos, "ordenar_comodos": _ordenar_comodos, "conferir_comodo": _conferir_comodo}[nome]
            return faz(srv, a, quem)
    except srv.ApiError as e:  # as regras do Store (nome obrigatório, valor, cômodo que não existe…) viram 400 para a IA
        raise ErroFerramenta(e.msg) from None
