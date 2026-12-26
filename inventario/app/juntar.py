"""1.224.0 (IN-R45): as contas do Juntar do Selecionar: de 2 a 6 itens do mesmo tipo (da casa, bens ou consumíveis), um fica
com o que os outros tinham: as fotos, os anexos, o que nele estava vazio, a quantidade com o valor (somam; ou, no mesmo item
cadastrado mais de uma vez, ficam os dele) e, num consumível, o gosto e a compra mais nova. A janela mostra antes o mesmo que o servidor grava. Aqui nada é lido nem gravado:
o Store.join_items (server.py) guarda, manda os outros para os Apagados e muda quem apontava para eles.

O que fica lembra quem entrou nele em joined: [{id, name, ean?}]. Por ele, a busca, a Nota fiscal e o Comprei hoje acham o item
pelo nome (ou pelo código de barras) de antes, e as tarefas do ResolvIA e as anotações do MemorIA dos outros aparecem na ficha."""
from __future__ import annotations

import copy
import math
import re
from datetime import date, datetime, time, timedelta

import aparelhos

MIN, MAX = 2, 6
FOTOS, ANEXOS = 12, 6  # o que cabe num item (o clean_photos e o ANEXOS_MAX do server.py)
LEMBRA = 30  # quantos o joined guarda
QTD_MAX = 30  # o texto da quantidade
MAIS_ANTIGO = date(2000, 1, 1)  # a data de um valor vai até aqui (o anexo_dia do server.py)
SEM_CAT = ("", "outros", "c-outros")
EAN = re.compile(r"\bEAN (\d{8,14})\b")  # como a Nota fiscal deixa nos detalhes
SAFE_ID = re.compile(r"[A-Za-z0-9._-]{1,80}")
CONTAM = ("details", "zone", "flag", "value", "warranty", "brand", "model", "manual", "pilha", "ha", "fipe", "sale", "lentTo", "dur", "validade", "usedIn", "gosto",
          "photos", "anexos")


def _igual(a, b) -> bool:
    return " ".join(str(a or "").lower().split()) == " ".join(str(b or "").lower().split())


def mais_completo(itens: list) -> dict:
    """O que já vem marcado: um em uso antes de um arquivado; o de mais campos preenchidos; depois, o de mais fotos e anexos e o de
    detalhes mais compridos. No empate, o primeiro."""
    return max(itens, key=lambda it: (not it.get("archived"), sum(bool(it.get(k)) for k in CONTAM) + ((it.get("cat") or "") not in SEM_CAT),
                                      len(it.get("photos") or []) + len(it.get("anexos") or []), len(str(it.get("details") or ""))))


def clean_joined(v) -> list:
    """O joined como o app o grava (de um .json importado também)."""
    out, vistos = [], set()
    for x in v if isinstance(v, list) else []:
        iid = x.get("id") if isinstance(x, dict) else None
        if not isinstance(iid, str) or not SAFE_ID.fullmatch(iid) or iid in vistos:
            continue
        vistos.add(iid)
        eans = [e for e in (x.get("ean") if isinstance(x.get("ean"), list) else []) if isinstance(e, str) and re.fullmatch(r"\d{8,14}", e)][:6]
        out.append({"id": iid, "name": " ".join(str(x.get("name") or "").split())[:200], **({"ean": eans} if eans else {})})
    return out[-LEMBRA:]


def clean_nomes(v, nome="", cabem: int = 5) -> list:
    """1.226.1: os nomes que um consumível já teve (o oldNames), sem repetir nem o de hoje; ficam os últimos."""
    hoje, por = " ".join(str(nome or "").split()), {}
    for x in v if isinstance(v, list) else []:
        n = " ".join(x.split())[:200] if isinstance(x, str) else ""
        if n and not _igual(n, hoje):
            por.pop(n.lower(), None)
            por[n.lower()] = n
    return list(por.values())[-cabem:]


def soma_qtd(textos: list) -> str:
    """«2» e «1»: «3». Com um texto no meio («1 jogo»), um ao lado do outro; não cabendo, a do que fica."""
    ts = [re.sub(r"^~\s*", "", str(t or "1").strip()) or "1" for t in textos]
    if all(re.fullmatch(r"\d{1,9}", t) for t in ts):
        return str(sum(map(int, ts)))
    junto = " + ".join(ts)
    return junto if len(junto) <= QTD_MAX else ts[0]


def junta(fica: dict, outros: list, cons: bool = False, soma: bool = True) -> tuple[dict, dict]:
    """(o item que fica, já com tudo; o que veio dos outros: {fotos, fotos_fora, anexos, anexos_fora, campos, qtd, valor}).
    A quantidade e o valor (o total) somam; sem soma (É o mesmo item, na janela), são os do que fica e, se ele não tem valor, vem
    o do primeiro que tem."""
    novo, campos = copy.deepcopy(fica), []

    def traz(nome, *ks, de=outros):
        """O campo vazio recebe o do primeiro que o tem, com os que andam com ele (o ano da FIPE, o dia do empréstimo)."""
        dono = None if novo.get(ks[0]) else next((o for o in de if o.get(ks[0])), None)
        if dono:
            novo.update({k: copy.deepcopy(dono[k]) for k in ks if dono.get(k) is not None})
            campos.append(nome if isinstance(nome, str) else nome(dono))

    if (novo.get("cat") or "") in SEM_CAT:
        dono = next((o for o in outros if (o.get("cat") or "") not in SEM_CAT), None)
        if dono:
            novo["cat"] = dono["cat"]
            campos.append("a categoria")
    traz("os detalhes", "details")
    traz("a observação", "flag")
    traz("a zona", "zone", de=[o for o in outros if o.get("room") == fica.get("room")])
    veio = {"campos": campos, "qtd": None, "valor": None}
    if cons:
        _consumivel(novo, fica, outros, campos, traz)
    else:
        # a marca e o modelo andam juntos: nunca o modelo de um aparelho de outra marca
        serve = lambda o: all(not novo.get(k) or not o.get(k) or _igual(novo[k], o[k]) for k in ("brand", "model"))  # noqa: E731
        traz("a marca", "brand", de=[o for o in outros if serve(o)])
        traz("o modelo", "model", de=[o for o in outros if serve(o)])
        traz("o manual", "manual", de=[o for o in outros if novo.get("brand") and all(_igual(novo.get(k), o.get(k)) for k in ("brand", "model"))])
        traz("a pilha", "pilha", de=[o for o in outros if serve(o)])
        ha = aparelhos.clean_ha([x for o in (fica, *outros) for x in o.get("ha") or []])  # 1.227.0: os aparelhos do Home Assistant dos dois
        if ha != (fica.get("ha") or []):
            novo["ha"] = ha
            campos.append("o aparelho do Home Assistant")
        if novo.get("cat") == "veiculos":
            traz("a Tabela FIPE", "fipe", "fipeYear", de=[o for o in outros if o.get("cat") == "veiculos"])
        traz("a garantia", "warranty")
        traz("o À venda", "sale")
        traz("o emprestado", "lentTo", "lentAt")
        todos = [fica, *outros]
        dono = next((x for x in todos if x.get("value")), None)  # de quem é o valor e o dia dele
        if soma:
            novo["qty"] = soma_qtd([x.get("qty") for x in todos])
            novo["value"] = round(sum(float(x.get("value") or 0) for x in todos), 2)
        elif dono:
            novo["value"] = dono["value"]
        if dono and dono is not fica and (dono.get("valueAt") or dono.get("createdAt")):
            novo["valueAt"] = dono.get("valueAt") or dono["createdAt"]
        veio["qtd"], veio["valor"] = str(novo.get("qty") or "1"), novo.get("value") or 0
        veio["anexos"], veio["anexos_fora"] = _arquivos(novo, outros, "anexos", ANEXOS, lambda a: a.get("file"))
    veio["fotos"], veio["fotos_fora"] = _arquivos(novo, outros, "photos", FOTOS, lambda f: f)
    src = {f: u for x in [*reversed(outros), fica] for f, u in (x.get("photoSrc") or {}).items() if f in (novo.get("photos") or [])}
    if src:
        novo["photoSrc"] = src
    lembra = [x for o in outros for x in [{"id": o["id"], "name": o.get("name") or "", "ean": list(dict.fromkeys(EAN.findall(str(o.get("details") or ""))))}, *(o.get("joined") or [])]]
    novo["joined"] = clean_joined([*(fica.get("joined") or []), *lembra])
    nomes = clean_nomes([n for x in (fica, *outros) for n in x.get("oldNames") or []], novo.get("name")) if cons else []
    if nomes:  # 1.226.1: e os nomes que os consumíveis já tiveram
        novo["oldNames"] = nomes
    return novo, veio


def dia_do_total(novo: dict, itens: list, taxa, valor_hoje, hoje: date) -> str:
    """1.226.3: com Somar, a data do valor (valueAt) que o novo recebe: a que faz o total valer hoje o que os itens valiam separados,
    cada um com a data e a taxa por ano da categoria dele. Vazio: a que ele já tem serve. taxa(item), em %; valor_hoje, o do server.py."""
    dia = lambda it: it.get("valueAt") or it.get("createdAt")  # noqa: E731
    antes = sum(valor_hoje(float(i.get("value") or 0), dia(i), taxa(i), hoje) for i in itens)
    erro = lambda d: abs(valor_hoje(novo["value"], d, taxa(novo), hoje) - antes)  # noqa: E731
    try:
        dias = math.log(antes / novo["value"]) / math.log(1 - taxa(novo) / 100) * 365.25
    except (ValueError, ZeroDivisionError):  # nenhum tem valor, ou a categoria não perde nada (ou perde tudo): a data não muda a conta
        return ""
    dias = min(max(dias, 0), (hoje - MAIS_ANTIGO).days)
    melhor = min((hoje - timedelta(days=n) for n in (math.floor(dias), math.ceil(dias))), key=erro)
    if erro(dia(novo)) < erro(melhor) + 0.005:
        return ""
    # ao meio-dia: a data à meia-noite é a de uma compra (o seguro.compra), e esta é uma conta
    return datetime.combine(melhor, time(12)).astimezone().isoformat(timespec="seconds")


def _arquivos(novo, outros, k, cabem, chave) -> tuple[int, int]:
    """As fotos (ou os anexos) dos outros depois das do que fica, sem repetir, até o que cabe: (vieram, ficaram de fora)."""
    lista = list(novo.get(k) or [])
    tem, mais = {chave(x) for x in lista}, []
    for x in (x for o in outros for x in o.get(k) or []):
        if chave(x) not in tem:
            tem.add(chave(x))
            mais.append(copy.deepcopy(x))
    cabe = mais[:max(0, cabem - len(lista))]
    if cabe:
        novo[k] = lista + cabe
    return len(cabe), len(mais) - len(cabe)


def _consumivel(novo, fica, outros, campos, traz) -> None:
    traz("a duração", "dur")
    # 1.226.0: a validade e o lote são da embalagem em uso (os do arquivado acabaram com ele): os da compra mais nova, de onde a duração
    # conta. Sem eles, os de outra embalagem em uso, a não ser que a data tenha passado antes dessa compra: a embalagem já acabou
    compra = lambda x: str(x.get("durAt") or x.get("createdAt") or "")  # noqa: E731
    em_uso = [x for x in (fica, *outros) if not x.get("archived")] or [fica]
    nova = max(em_uso, key=compra)
    acabou = lambda x: x is not nova and novo.get("dur") and "" < str(x.get("validade") or "") < compra(nova)[:10]  # noqa: E731
    dono = next((x for x in (nova, *em_uso) if (x.get("validade") or x.get("lote")) and not acabou(x)), {})
    if dono is not fica:
        for k in ("validade", "lote", "valAt"):
            novo.pop(k, None)
            if dono.get(k):
                novo[k] = dono[k]
        if dono:
            campos.append("a validade")
    usa = lambda x: x["usedIn"] if isinstance(x.get("usedIn"), list) else [x["usedIn"]] if x.get("usedIn") else []  # noqa: E731
    onde = list(dict.fromkeys(r for x in [fica, *outros] for r in usa(x)))
    if len(onde) > len(usa(fica)):
        novo["usedIn"] = onde
        campos.append("onde se usa")
    traz(lambda o: "o Amei" if (o["gosto"] or {}).get("v") == "amei" else "o Odiei", "gosto")
    # a compra mais nova: a duração conta dela
    quando = max(str(x.get("durAt") or x.get("createdAt") or "") for x in [fica, *outros])
    if novo.get("dur") and quando and quando != str(fica.get("durAt") or fica.get("createdAt") or ""):
        novo["durAt"] = quando
    saem = {o["id"] for o in outros}
    if novo.get("archived") and any(not o.get("archived") for o in outros):  # um deles está em uso
        novo.pop("archived", None), novo.pop("replacedBy", None)
    if novo.get("replacedBy") in saem:
        novo.pop("replacedBy")


def lista_e(xs: list) -> str:
    return " e ".join(x for x in (", ".join(xs[:-1]), *xs[-1:]) if x)


def frase(veio: dict, compras: bool = False, fora=()) -> str:
    """«3 fotos, 1 anexo, a garantia e as compras»; com mais de três campos, os três primeiros e quantos mais. fora: os nomes do que
    está desligado nas Opções (vem junto, sem aparecer)."""
    n, a = veio.get("fotos") or 0, veio.get("anexos") or 0
    campos = [c for c in veio["campos"] if c not in fora]
    mais = len(campos) - 3
    if mais > 1:
        campos = [*campos[:3], f"mais {mais} campos"]
    return lista_e([*([f"{n} foto{'s' * (n > 1)}"] if n else []), *([f"{a} anexo{'s' * (a > 1)}"] if a else []), *campos, *(["as compras"] if compras else [])])


def nao_cabe(veio: dict) -> str:
    """O que passou do limite do item: fica com o que sai, nos Apagados."""
    return " ".join(f"Cabem {cabem} {nome}: {veio[k]} {'fica' if veio[k] == 1 else 'ficam'} de fora."
                    for k, cabem, nome in (("fotos_fora", FOTOS, "fotos"), ("anexos_fora", ANEXOS, "anexos")) if veio.get(k))
