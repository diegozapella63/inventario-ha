"""1.181.0 (o dono: «gráficos que realmente importam, que tragam coisas boas ou ruins»; «Gostei de todas as sugestões, faça
todas»): as contas dos gráficos que levam a uma ação. As mesmas da tela Gráficos (o app.js espelha, conferido no
e2e_graficos_acao), do relatório em PDF e da ferramenta indicadores do CorrerIA. Cada gráfico traz a frase que diz se a notícia é
boa ou ruim (sinal: bom, ruim ou neutro).

- O que acaba e quando: os consumíveis pelo Dura até (os grupos do Vencimento).
- Garantias vencendo: as que acabam nos próximos 90 dias, com o anexo do item, quando há.
- Amados e odiados: os consumíveis marcados (também os arquivados e os marcados pelo EconomIA) e as marcas e os produtos; desde a
  1.190.0, só nos números do indicadores (o gráfico saiu da tela, do Relatório e do PDF).
- Valor dos bens daqui a um ano: o valor dos bens de 11 meses atrás a daqui a 12 meses, com o Valor de hoje (a taxa do GerencIA).

Também o registro do log dos indicadores (/data/indicadores.json, gravado pelo server.py): um por mês, 36 meses, para o
mensal do indicadores.

1.182.0 (o estudo dos dados para o CorrerIA; o dono: «pode fazer o 1, 2, 3, 4, 5, 6»): no indicadores, as garantias que acabam
em 30 dias (garantias_30_dias) e os consumíveis comprados este mês (consumo_mes, contra a média dos 3 meses de antes; o
InventarIA não guarda o preço de um consumível desde a 1.82.0, então a conta é de quantos); o mensal dos 12 meses tira das
datas dos itens o que tem data (DATADOS: a garantia de cada um e o dia do valor dos bens), e o log fica para o resto.

1.185.0 (o dono: o gráfico «valiosos sem foto ou nota»): os itens da casa de R$ 1 mil ou mais (VALIOSO, pelo valor de hoje,
como nos outros gráficos) sem foto ou, com os Anexos, sem nenhum anexo (a nota fiscal); no indicadores,
valiosos_sem_foto_ou_nota.

1.190.0 (o dono: «aqui deve ser valiosos sem foto, esquece esse de NOTA»; do Amados × odiados: «popde tirar fora esse nos
gráfricos e relatório»): os valiosos só pela foto (o id do indicadores passa a valiosos_sem_foto), e o Amados × odiados sai
dos gráficos (GRAF_CARTOES), do PDF e do graficos: true."""
from __future__ import annotations

import calendar
from datetime import date, timedelta

from relatorio import CARTOES as REL_CARTOES, brl, parte, plural

GAR_JANELA = 90  # as garantias que acabam nos próximos 90 dias
GAR_LOGO = 30  # 1.182.0: as que acabam nos próximos 30 dias (o garantias_30_dias)
ACABA_DIAS = 14  # o que acaba nos próximos 14 dias (o do CorrerIA)
VENCE = (("acabou", "Já acabou"), ("esta_semana", "Esta semana"), ("semana_que_vem", "Semana que vem"),
         ("este_mes", "Este mês"), ("mes_que_vem", "Mês que vem"), ("depois", "Depois"))
MES_C = ("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")
LOG_MESES = 36
MENSAL = 12
VALIOSO = 1000  # 1.185.0: um item valioso, de R$ 1 mil ou mais (o valor de hoje)
CONSUMO_MESES = 3  # 1.182.0: a média do consumo_mes, dos 3 meses fechados de antes (como o Orçamento × realizado do CorrerIA)
# 1.182.0: os números do mensal que saem das datas dos itens, nos 12 meses (o log só começa na instalação)
DATADOS = frozenset({"garantias_30_dias", "garantias_90_dias", "bens_valor_hoje", "bens_12_meses"})


def _dia(s):
    try:
        return date.fromisoformat(str(s or "")[:10])
    except ValueError:
        return None


def dm(d) -> str:
    return f"{d.day:02d}/{d.month:02d}"


def mes_mais(hoje, k) -> date:
    """O mesmo dia, k meses depois (antes, com k negativo); o dia 31 num mês de 30 vira o 30."""
    y, m = divmod(hoje.month - 1 + k, 12)
    ano, mes = hoje.year + y, m + 1
    return date(ano, mes, min(hoje.day, calendar.monthrange(ano, mes)[1]))


def fim_mes(d) -> date:
    return date(d.year, d.month, calendar.monthrange(d.year, d.month)[1])


def meses_antes(hoje, n=MENSAL - 1) -> list:
    """1.182.0: os n meses antes do de hoje, do mais antigo ao mais novo: [(AAAA-MM, o último dia dele)]."""
    um = date(hoje.year, hoje.month, 1)
    return [(m.isoformat()[:7], fim_mes(m)) for k in range(-n, 0) for m in [mes_mais(um, k)]]


def vence_grupo(fim, hoje) -> str:
    import ferramentas  # o grupo do Vencimento é o do buscar_itens (vence_grupo), o mesmo do venceGrupo do app.js
    return ferramentas.vence_grupo(fim, hoje)


def acaba(cons, hoje, dur_ate, vence=lambda it: False):
    """cons: os consumíveis em uso; dur_ate(it): até quando dura ou vale (AAAA-MM-DD; vazio sem nenhum dos dois); vence(it)
    (1.226.0): a data é a da validade. None sem nenhum com data."""
    com = sorted(((it, f) for it in cons for f in [dur_ate(it)] if f), key=lambda x: (x[1], x[0].get("name") or ""))
    if not com:
        return None
    grupos = [{"id": k, "nome": nome, "itens": [it.get("name") or "" for it, f in com if vence_grupo(f, hoje) == k]} for k, nome in VENCE]
    for g in grupos:
        g["n"] = len(g["itens"])
    acabou, semana = grupos[0]["n"], grupos[1]["n"]
    ate = (hoje + timedelta(days=ACABA_DIAS)).isoformat()
    em14 = [it.get("name") or "" for it, f in com if hoje.isoformat() <= f <= ate]
    prox = next(((it, f) for it, f in com if f >= hoje.isoformat()), None)
    passou, chega = (any(vence(it) for it, f in com if vence_grupo(f, hoje) == k) for k in ("acabou", "esta_semana"))
    if acabou:
        frase, sinal = plural(acabou, f"consumível já acabou{' ou venceu' if passou else ''}", f"consumíveis já acabaram{' ou venceram' if passou else ''}") \
            + ": hora de comprar de novo.", "ruim"
    elif semana:
        frase, sinal = plural(semana, f"consumível acaba{' ou vence' if chega else ''}", f"consumíveis acabam{' ou vencem' if chega else ''}") + " esta semana.", "ruim"
    elif prox:
        frase, sinal = f"Nada acaba esta semana: o próximo, {prox[0].get('name') or ''}, {'vence em' if vence(prox[0]) else 'dura até'} {dm(_dia(prox[1]))}.", "bom"
    else:
        frase, sinal = "Nada acaba esta semana.", "bom"
    return {"grupos": grupos, "acabou": acabou, "semana": semana, "em14": em14, "total": len(com), "sem": len(cons) - len(com),
            "venceu": passou, "frase": frase, "sinal": sinal}


def garantias(items, hoje, dias_de, anexo_de=lambda it: None):
    """items: os itens da casa e os bens; dias_de(it): quantos dias faltam (None sem garantia); anexo_de(it): o primeiro anexo
    ({file, nome}) ou None. None sem nenhuma garantia."""
    com = [(it, n) for it in items for n in [dias_de(it)] if n is not None]
    if not com:
        return None
    prox = sorted(((it, n) for it, n in com if 0 <= n <= GAR_JANELA), key=lambda x: (x[1], x[0].get("name") or ""))
    linhas = [{"id": it.get("id"), "nome": it.get("name") or "", "ate": str(it.get("warranty"))[:10], "dias": n,
               **({"anexo": a} if (a := anexo_de(it)) else {})} for it, n in prox]
    if linhas:
        p = linhas[0]
        quando = "hoje" if p["dias"] == 0 else f"em {dm(_dia(p['ate']))}"
        um = len(linhas) == 1
        frase = (f"{plural(len(linhas), 'garantia acaba', 'garantias acabam')} nos próximos {GAR_JANELA} dias"
                 f"{': ' if um else '; a primeira, '}{p['nome']}, {quando}.")
        sinal = "ruim"
    else:
        frase, sinal = f"Nenhuma garantia acaba nos próximos {GAR_JANELA} dias.", "bom"
    # 1.182.0: no fim de cada um dos 11 meses de antes, quantas acabavam em 30 e em 90 dias (pela data de cada garantia)
    mensal = {ym: {"garantias_30_dias": sum(1 for _it, n in com if 0 <= n + (hoje - fim).days <= GAR_LOGO),
                   "garantias_90_dias": sum(1 for _it, n in com if 0 <= n + (hoje - fim).days <= GAR_JANELA)}
              for ym, fim in meses_antes(hoje)}
    return {"linhas": linhas, "total": len(com), "com_anexo": sum(1 for x in linhas if "anexo" in x), "frase": frase, "sinal": sinal,
            "mensal": mensal}


def valiosos(items, valor_de, sala_de=lambda it: ""):
    """items: os itens da casa (sem os bens nem os consumíveis); valor_de(it): o valor de hoje; sala_de(it): o nome do cômodo.
    As linhas: os de R$ 1 mil ou mais sem foto, o mais caro primeiro. None sem nenhum item de R$ 1 mil ou mais."""
    caros = sorted(((it, v) for it in items for v in [valor_de(it)] if v >= VALIOSO), key=lambda x: (-x[1], x[0].get("name") or ""))
    if not caros:
        return None
    linhas = []
    for it, v in caros:
        if not it.get("photos"):
            linhas.append({"id": it.get("id"), "nome": it.get("name") or "", "v": round(v, 2), "sala": sala_de(it)})
    soma = sum(x["v"] for x in linhas)
    if len(linhas) == 1:
        p = linhas[0]
        frase, sinal = f"{p['nome']}, de {brl(p['v'], False)}, está sem foto.", "ruim"
    elif linhas:
        frase = (f"{plural(len(linhas), 'item', 'itens')} de R$ 1 mil ou mais estão sem foto, {brl(soma, False)} ao todo; "
                 f"o mais caro, {linhas[0]['nome']}.")
        sinal = "ruim"
    else:
        um = len(caros) == 1
        frase = "O item de R$ 1 mil ou mais tem foto." if um else f"Os {plural(len(caros), 'item', 'itens')} de R$ 1 mil ou mais têm foto."
        sinal = "bom"
    return {"linhas": linhas, "total": len(caros), "soma": round(soma, 2), "frase": frase, "sinal": sinal}


def _gosto(it):
    g = it.get("gosto")
    return g.get("v") if isinstance(g, dict) and g.get("v") in ("amei", "odiei") else None


def gostos(cons, amados, odiados, cats):
    """cons: os consumíveis, também os arquivados; amados e odiados: as marcas e os produtos de fora do inventário; cats:
    {id: nome} das categorias dos consumíveis. None sem nada marcado."""
    am = [it for it in cons if _gosto(it) == "amei"]
    od = [it for it in cons if _gosto(it) == "odiei"]
    if not (am or od or amados or odiados):
        return None
    em_uso = [it for it in od if not it.get("archived")]
    eco = sum(1 for it in am + od if it["gosto"].get("by") == "EconomIA") + sum(1 for o in amados + odiados if o.get("by") == "EconomIA")
    por = {}
    for it, k in [(x, "a") for x in am] + [(x, "o") for x in od]:
        c = it.get("cat") if it.get("cat") in cats else "c-outros"
        por.setdefault(c, {"nome": cats.get(c, "Outros"), "a": 0, "o": 0})[k] += 1
    linhas = sorted(por.values(), key=lambda x: (-(x["a"] + x["o"]), x["nome"]))
    # 1.186.0 (o dono: "separar aba e produto em 2 cards"): as marcas e depois os produtos, cada um na sua linha (só com algum)
    for tipo, nome in (("marca", "Marcas"), ("produto", "Produtos")):
        a, o = (sum(1 for x in lista if (x.get("tipo") if x.get("tipo") in ("marca", "produto") else "marca") == tipo) for lista in (amados, odiados))
        if a or o:
            linhas.append({"nome": nome, "a": a, "o": o})
    na, no = len(am) + len(amados), len(od) + len(odiados)
    if len(em_uso) == 1:
        frase, sinal = f"{em_uso[0].get('name') or ''} é odiado e ainda está em uso: troque no Substituir.", "ruim"
    elif em_uso:
        frase, sinal = f"{len(em_uso)} odiados ainda estão em uso: troque no Substituir.", "ruim"
    else:
        frase, sinal = f"Nada do que vocês odeiam está em uso: {plural(na, 'amado', 'amados')} e {plural(no, 'odiado', 'odiados')}.", "bom"
    return {"linhas": linhas, "amados": na, "odiados": no, "em_uso": [it.get("name") or "" for it in em_uso], "economia": eco,
            "frase": frase, "sinal": sinal}


def depreciacao(bens, taxa_de, hoje, valor_hoje):
    """bens: os bens (com valor e data); taxa_de(it): a perda por ano em %; valor_hoje(valor, valor_em, taxa, dia): a conta
    do server.py. A série vai de 11 meses atrás a daqui a 12 (24 pontos; o 12º é hoje); um bem conta do dia do valor dele.
    None sem nenhum bem com valor."""
    com = [(it, d0) for it in bens for d0 in [_dia(it.get("valueAt") or it.get("createdAt"))] if d0 and float(it.get("value") or 0) > 0]
    if not com:
        return None
    serie = []
    for k in range(-11, 13):
        d = mes_mais(hoje, k)
        v = sum(valor_hoje(float(it["value"]), it.get("valueAt") or it.get("createdAt"), taxa_de(it), d) for it, d0 in com if d >= d0)
        serie.append({"mes": d.isoformat()[:7], "rotulo": f"{MES_C[d.month - 1]}/{str(d.year)[2:]}", "v": round(v, 2), **({"previsao": True} if k > 0 else {})})
    agora, ano = serie[11]["v"], serie[23]["v"]
    dif = ano - agora
    if round(dif) < 0:
        frase, sinal = f"Os bens perdem {brl(-dif, False)} ({parte(-dif, agora)}) nos próximos 12 meses: de {brl(agora, False)} para {brl(ano, False)}.", "ruim"
    elif round(dif) > 0:
        frase, sinal = f"Os bens ganham {brl(dif, False)} ({parte(dif, agora)}) nos próximos 12 meses: de {brl(agora, False)} para {brl(ano, False)}.", "bom"
    else:
        frase, sinal = "Os bens não perdem valor nos próximos 12 meses.", "neutro"
    # 1.182.0: no fim de cada um dos 11 meses de antes, o valor dos bens que já eram da casa e quanto eles perdiam em 12 meses
    mensal = {}
    for ym, fim in meses_antes(hoje):
        tem = [it for it, d0 in com if fim >= d0]
        if tem:
            v = sum(valor_hoje(float(it["value"]), it.get("valueAt") or it.get("createdAt"), taxa_de(it), fim) for it in tem)
            v12 = sum(valor_hoje(float(it["value"]), it.get("valueAt") or it.get("createdAt"), taxa_de(it), mes_mais(fim, 12)) for it in tem)
            mensal[ym] = {"bens_valor_hoje": round(v), "bens_12_meses": round(v12 - v)}
    return {"serie": serie, "hoje": agora, "ano": ano, "dif": round(dif, 2), "n": len(com), "frase": frase, "sinal": sinal, "mensal": mensal}


def comprado_em(it):
    """1.182.0: o dia da última compra de um consumível: o dia de onde o Dura até conta (o cadastro, o Comprei, o Comprei hoje
    do EconomIA, o Substituir) ou, sem ele, o do cadastro. None sem data."""
    return _dia(it.get("durAt") or it.get("createdAt"))


def consumo(cons, hoje, comprado=comprado_em):
    """1.182.0: os consumíveis em uso comprados no mês de hoje (novos ou repostos), o mais recente primeiro. None sem nenhum
    consumível."""
    if not cons:
        return None
    um = date(hoje.year, hoje.month, 1)
    com = sorted(((d, it.get("name") or "") for it in cons for d in [comprado(it)] if d and um <= d <= hoje), key=lambda x: (-x[0].toordinal(), x[1]))
    return {"n": len(com), "nomes": [n for _d, n in com]}


# ---------------------------------------------------------------- o PDF: os mesmos gráficos, no formato do relatorio.py

def para_pdf(ctx) -> list:
    """Os gráficos novos no formato do relatorio.gerar_pdf (a frase embaixo do título; o sinal na cor dela); 1.223.0: com o id
    do cartão, para a Ordem dos cartões."""
    out = []
    a = ctx.get("acaba")
    if a:
        out.append({"id": "acaba", "titulo": "O que acaba e quando", "frase": a["frase"], "sinal": a["sinal"], "conta": True, "total": a["total"],
                    "linhas": [{"nome": g["nome"], "sub": ", ".join(g["itens"][:2]) + ("…" if g["n"] > 2 else ""), "v": g["n"]}
                               for g in a["grupos"] if g["n"]]})
    g = ctx.get("garantias")
    if g:
        out.append({"id": "garantias", "titulo": "Garantias vencendo", "frase": g["frase"], "sinal": g["sinal"], "total": GAR_JANELA, "mx": GAR_JANELA,
                    "linhas": [{"nome": x["nome"], "sub": "com anexo" if "anexo" in x else "", "v": x["dias"], "txt": dm(_dia(x["ate"])),
                                "pv": "hoje" if x["dias"] == 0 else plural(x["dias"], "dia", "dias")} for x in g["linhas"][:10]]})
    v = ctx.get("valiosos")
    if v:
        out.append({"id": "valiosos", "titulo": "Valiosos sem foto", "frase": v["frase"], "sinal": v["sinal"], "total": v["soma"],
                    "linhas": [{"nome": x["nome"], "sub": x["sala"], "v": x["v"], "pv": ""} for x in v["linhas"][:10]]})
    d = ctx.get("deprec")
    if d:
        out.append({"id": "deprec", "titulo": "Valor dos bens daqui a um ano", "frase": d["frase"], "sinal": d["sinal"], "serie": d["serie"]})
    return out


# ---------------------------------------------------------------- a ferramenta indicadores do CorrerIA

def _nomes(lista, n=3) -> str:
    lista = [" ".join(str(x).split())[:40] for x in lista]
    return ", ".join(lista[:n]) + (f" e mais {len(lista) - n}" if len(lista) > n else "")


def _gar_nomes(linhas) -> str:
    return "; ".join(f"{x['nome'][:40]} em {dm(_dia(x['ate']))}" for x in linhas[:3]) or "nenhuma"


def _um(v) -> str:
    return f"{v:.1f}".replace(".", ",").removesuffix(",0")


def itens(ctx) -> list:
    out = []
    a = ctx.get("acaba")
    if a:
        out.append({"id": "consumiveis_acabaram", "titulo": "Consumíveis que já acabaram" + (" ou venceram" if a["venceu"] else ""), "valor": a["acabou"], "unidade": "consumíveis",
                    "sinal": "ruim" if a["acabou"] else "bom", "detalhe": _nomes(a["grupos"][0]["itens"]) or "nenhum"})
        out.append({"id": "acabam_14_dias", "titulo": "Acabam nos próximos 14 dias", "valor": len(a["em14"]), "unidade": "consumíveis",
                    "sinal": "ruim" if a["em14"] else "bom", "detalhe": _nomes(a["em14"]) or "nenhum"})
    c = ctx.get("consumo")
    if c:  # 1.182.0: o sinal, contra a média dos meses de antes, vem no indicadores (_consumo_sinal), que tem o mensal
        out.append({"id": "consumo_mes", "titulo": "Consumíveis comprados este mês", "valor": c["n"], "unidade": "consumíveis", "sinal": "neutro",
                    "detalhe": _nomes(c["nomes"]) or "nenhum"})
    g = ctx.get("garantias")
    if g:
        g30 = [x for x in g["linhas"] if x["dias"] <= GAR_LOGO]
        out.append({"id": "garantias_30_dias", "titulo": "Garantias que acabam em 30 dias", "valor": len(g30), "unidade": "garantias",
                    "sinal": "ruim" if g30 else "bom", "detalhe": _gar_nomes(g30)})
        out.append({"id": "garantias_90_dias", "titulo": "Garantias que acabam em 90 dias", "valor": len(g["linhas"]), "unidade": "garantias",
                    "sinal": g["sinal"], "detalhe": _gar_nomes(g["linhas"])})
    v = ctx.get("valiosos")
    if v:  # 1.185.0
        out.append({"id": "valiosos_sem_foto", "titulo": "Itens de R$ 1 mil ou mais sem foto",
                    "valor": len(v["linhas"]), "unidade": "itens", "sinal": v["sinal"],
                    "detalhe": _nomes([x["nome"] for x in v["linhas"]]) or f"os {v['total']} têm foto"})
    rc = ctx.get("recalls")  # 1.183.0: a conferência de recall do mês (busca.recalls)
    if rc:
        out.append({"id": "recalls", "titulo": "Itens com recall aberto", "valor": rc["n"], "unidade": "itens",
                    "sinal": "ruim" if rc["n"] else "bom", "detalhe": _nomes(rc["nomes"]) or "nenhum recall nos itens conferidos"})
    s = ctx.get("gostos")
    if s:
        out.append({"id": "odiados_em_uso", "titulo": "Odiados ainda em uso", "valor": len(s["em_uso"]), "unidade": "consumíveis",
                    "sinal": s["sinal"], "detalhe": _nomes(s["em_uso"]) or "nenhum"})
        out.append({"id": "amados", "titulo": "Amados", "valor": s["amados"], "unidade": "consumíveis, marcas e produtos", "sinal": "neutro",
                    "detalhe": f"{s['economia']} marcados pelo EconomIA" if s["economia"] else ""})
        out.append({"id": "odiados", "titulo": "Odiados", "valor": s["odiados"], "unidade": "consumíveis, marcas e produtos", "sinal": "neutro", "detalhe": ""})
    d = ctx.get("deprec")
    if d:
        out.append({"id": "bens_valor_hoje", "titulo": "Valor dos bens hoje", "valor": round(d["hoje"]), "unidade": "R$", "sinal": "neutro",
                    "detalhe": plural(d["n"], "bem", "bens")})
        out.append({"id": "bens_12_meses", "titulo": "Os bens nos próximos 12 meses", "valor": round(d["dif"]), "unidade": "R$", "sinal": d["sinal"],
                    "detalhe": d["frase"]})
    return out


def graficos_compactos(ctx) -> list:
    """Com graficos: true, os números de cada gráfico, compactos (até 24 pontos), para a Conversa do CorrerIA analisar."""
    out = []
    a = ctx.get("acaba")
    if a:
        out.append({"id": "o_que_acaba", "titulo": "O que acaba e quando", "pergunta": "Quantos consumíveis acabam em cada período?",
                    "sinal": a["sinal"], "frase": a["frase"], "serie": [{"rotulo": g["nome"], "n": g["n"]} for g in a["grupos"]]})
    g = ctx.get("garantias")
    if g:
        out.append({"id": "garantias_vencendo", "titulo": "Garantias vencendo", "pergunta": f"Que garantias acabam nos próximos {GAR_JANELA} dias?",
                    "sinal": g["sinal"], "frase": g["frase"],
                    "serie": [{"rotulo": x["nome"][:40], "dias": x["dias"], **({"anexo": True} if "anexo" in x else {})} for x in g["linhas"][:24]]})
    v = ctx.get("valiosos")
    if v:
        out.append({"id": "valiosos_sem_foto", "titulo": "Valiosos sem foto", "pergunta": "Que itens de R$ 1 mil ou mais estão sem foto?",
                    "sinal": v["sinal"], "frase": v["frase"], "serie": [{"rotulo": x["nome"][:40], "v": round(x["v"])} for x in v["linhas"][:24]]})
    d = ctx.get("deprec")
    if d:
        out.append({"id": "depreciacao", "titulo": "Valor dos bens daqui a um ano", "pergunta": "Quanto valem os bens mês a mês, com a previsão de 12 meses?",
                    "sinal": d["sinal"], "frase": d["frase"],
                    "serie": [{"mes": x["mes"], "v": round(x["v"]), **({"previsao": True} if x.get("previsao") else {})} for x in d["serie"]]})
    return out


def mensal(ctx, its, hoje, log=None) -> list:
    """1.182.0: os 12 meses, o de hoje por último, com parcial (os números de agora). Nos 11 de antes, o que tem data sai das
    datas dos itens (DATADOS: as garantias, o valor dos bens); o resto, do log (desde a instalação). Só os números do que
    está ligado agora (os de its); um mês sem nenhum fica de fora."""
    vivos = {x["id"]: x["valor"] for x in its if isinstance(x["valor"], (int, float))}
    meses = (log or {}).get("meses") if isinstance((log or {}).get("meses"), dict) else {}
    datados = {}
    for k in ("garantias", "deprec"):
        for ym, v in ((ctx.get(k) or {}).get("mensal") or {}).items():
            datados.setdefault(ym, {}).update(v)
    out = []
    for ym, _fim in meses_antes(hoje):
        reg = meses.get(ym) if isinstance(meses.get(ym), dict) else {}
        v = {k: n for k, n in reg.items() if k in vivos and k not in DATADOS and isinstance(n, (int, float)) and not isinstance(n, bool)}
        v.update({k: n for k, n in datados.get(ym, {}).items() if k in vivos})
        if v:
            out.append({"mes": ym, **v})
    if vivos:
        out.append({"mes": hoje.isoformat()[:7], "parcial": True, **vivos})
    return out


def _consumo_sinal(its, mens) -> None:
    """1.182.0: o consumo_mes contra a média dos meses fechados de antes (até 3): acima de 10% a mais, ruim; senão, bom; sem
    nenhum mês de antes no log, neutro."""
    x = next((x for x in its if x["id"] == "consumo_mes"), None)
    if not x:
        return
    base = [m["consumo_mes"] for m in mens if not m.get("parcial") and "consumo_mes" in m][-CONSUMO_MESES:]
    if not base:
        x["detalhe"] += "; ainda sem a média dos meses de antes"
        return
    media = sum(base) / len(base)
    x["sinal"] = "ruim" if x["valor"] > media * 1.1 else "bom"
    x["detalhe"] += f"; média de {_um(media)} por mês ({plural(len(base), 'mês', 'meses')} de antes)"


def indicadores(ctx, hoje, log=None, com_graficos=False) -> dict:
    """A ferramenta indicadores: {app, em, itens, mensal[, graficos]}; o mensal: os 12 meses (o mensal())."""
    its = itens(ctx)
    mens = mensal(ctx, its, hoje, log)
    _consumo_sinal(its, mens)
    out = {"app": "inventario", "em": hoje.isoformat(), "itens": its, "mensal": mens}
    if com_graficos:
        out["graficos"] = graficos_compactos(ctx)
    return out


# ---------------------------------------------------------------- o log (/data/indicadores.json)

def registrar(log, ctx, hoje) -> bool:
    """Guarda os números de hoje no mês de hoje (o último do mês fica); 36 meses. True se mudou. 1.182.0: só os que não têm
    data (os DATADOS saem das datas dos itens)."""
    if not isinstance(log.get("meses"), dict):
        log["meses"] = {}
    meses = log["meses"]
    novo = {x["id"]: x["valor"] for x in itens(ctx) if isinstance(x["valor"], (int, float)) and x["id"] not in DATADOS}
    ym, mudou = hoje.isoformat()[:7], False
    if novo and meses.get(ym) != novo:
        meses[ym] = novo
        mudou = True
    for velho in sorted(meses)[:-LOG_MESES]:
        del meses[velho]
        mudou = True
    return mudou



# ---------------------------------------------------------------- a Ordem dos cartões da tela Gráficos

# 1.187.0 (o dono: «falei para você fazer a ordem dos cards igual do resolvia que fica direto na aba lá embaixo num botão ordem
# dos cards»; «No resolvia também opção de inativar um card»): os cartões da tela Gráficos, na ordem de sempre (o GRAF_CARTOES do
# app.js; o id é o do cartão, sem o g-). A Ordem dos cartões guarda nos ajustes do servidor a ordem (graficos_ordem; vazia, a de
# sempre) e os escondidos (graficos_ocultos), os mesmos no celular e no computador. Um cartão novo entra aqui e no app.js.
GRAF_CARTOES = ("kpis", "acaba", "garantias", "valiosos", "deprec", "time", "valor", "cotas", "uso_ia")  # 1.190.0: o gostos saiu; 1.197.0: cotas das integrações nos Gráficos; 1.207.0: o Uso da IA
# 1.193.0 (o dono: «no agora do inventaria e gerencia, colocar ordem dos cards, igual tem no cronologia, resolvia»): os cartões
# do Agora que mudam de ordem (o AGORA_CARTOES do app.js), guardados em agora_ordem e agora_ocultos, com as mesmas funções.
# 1.215.0 (o dono: «os consumiveis acabando devem ficarantes do card de comodo»; «vamos entender aquele numero que aparece no agora
# em vermelho por: tudo que eu preciso tomar alguma ação»; «mostrar no agora as nfces pendentes de lançamento»): primeiro os três
# que pedem ação, os Consumíveis acabando, as notas Pendentes de lançamento e as Novidades para ler
# 1.224.0, IN-R01: as Garantias vencendo (as que acabam em até GAR_LOGO dias) logo depois deles: só informam
AGORA_CARTOES = ("cons", "pilhas", "notas", "novas", "garantias", "comodos", "bens", "recentes")
# 1.223.0 (o dono: «RELATORIOS DEIXAR TER ORDEM DOS CARTÕES EM TODOS OS APPS»): os do Relatório (o REL_CARTOES do app.js e do
# relatorio.py), em relatorio_ordem e relatorio_ocultos: a tela e o PDF. ORDENS: cada tela com a Ordem dos cartões
ORDENS = {"graficos": GRAF_CARTOES, "agora": AGORA_CARTOES, "relatorio": REL_CARTOES}


def ordem_agora(salva) -> list:
    """A ordem do Agora guardada. Uma de antes da 1.215.0 não tem o novas (a janela manda sempre a ordem inteira): nela os
    Consumíveis passam para antes dos Cômodos, se estavam depois, e as notas Pendentes de lançamento, as Novidades para ler e
    as Garantias vencendo entram logo depois deles. Com o novas, vale a ordem que a pessoa arrastou. Vazia (a de sempre),
    continua vazia."""
    velha = cartoes_graficos(salva, AGORA_CARTOES)
    if "novas" in velha and "pilhas" not in velha:  # 1.227.0: as Pilhas fracas entram logo depois dos Consumíveis acabando
        velha.insert(velha.index("cons") + 1 if "cons" in velha else 0, "pilhas")
    if not velha or "novas" in velha:
        return velha
    ordem = ordem_graficos(velha, ("comodos", "bens", "cons", "recentes"))  # a de sempre de antes, para um cartão que ela não tinha
    if ordem.index("cons") > ordem.index("comodos"):
        ordem.remove("cons")
        ordem.insert(ordem.index("comodos"), "cons")
    i = ordem.index("cons") + 1
    ordem[i:i] = ["pilhas", "notas", "novas", "garantias"]
    return ordem_para_guardar(ordem, AGORA_CARTOES)


def cartoes_graficos(lista, todos=GRAF_CARTOES) -> list:
    """Os ids guardados que existem, sem repetir (um desconhecido sai)."""
    return list(dict.fromkeys(x for x in lista if isinstance(x, str) and x in todos)) if isinstance(lista, list) else []


def ordem_graficos(salva, todos=GRAF_CARTOES) -> list:
    """A ordem guardada primeiro; um cartão que ela não tem (um novo) vai para o fim (o ordemGraficos do app.js)."""
    fica = cartoes_graficos(salva, todos)
    return fica + [x for x in todos if x not in fica]


def graficos_a_mostrar(ajustes, todos=GRAF_CARTOES, tela="graficos") -> list:
    """Os cartões da tela (Gráficos ou Relatório) na ordem da casa, sem os escondidos (um novo entra ligado; o graficosAMostrar
    do app.js)."""
    aj = ajustes if isinstance(ajustes, dict) else {}
    ocultos = set(cartoes_graficos(aj.get(f"{tela}_ocultos"), todos))
    return [x for x in ordem_graficos(aj.get(f"{tela}_ordem"), todos) if x not in ocultos]


def ordem_para_guardar(lista, todos=GRAF_CARTOES) -> list:
    """O que vai para o graficos_ordem: só os que existem; a ordem de sempre fica vazia (assim um cartão novo vai para o lugar
    dele na ordem de sempre, não para o fim)."""
    ordem = cartoes_graficos(lista, todos)
    return [] if ordem_graficos(ordem, todos) == list(todos) else ordem
