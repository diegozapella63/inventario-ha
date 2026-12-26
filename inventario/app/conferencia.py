"""A conferência de um cômodo (IN-R44, 1.225.0): em cada item, Está aqui ou Não achei. Fica no próprio cômodo, em room["conf"], para
parar e continuar depois, também noutro aparelho ou com duas pessoas ao mesmo tempo:

    andando:    {"desde": quando começou, "aqui": [ids], "nao": [ids], "antes": o fim da última}
    terminada:  {"fim": quando terminou, "n": quantos estavam aqui, "nao": [ids dos que não achou]}

As contas olham só os itens que estão no cômodo agora (os do_comodo): o que mudou de lugar, foi vendido, apagado ou emprestado no
meio não conta, e o que voltou conta de novo, com a marca que tinha."""
import re

MARCAS = ("aqui", "nao")
ISO = re.compile(r"\d{4}-\d{2}-\d{2}(?:T[0-9:.+-]{0,30})?")


def do_comodo(items, rid):
    """Os ids dos itens que se conferem num cômodo: os que estão nele, sem os emprestados (estão com outra pessoa)."""
    return [i["id"] for i in items if i.get("room") == rid and not i.get("lentTo") and not i.get("archived")]


def _ids(v):
    return list(dict.fromkeys(x for x in v if isinstance(x, str) and x)) if isinstance(v, list) else []


def limpa(conf):
    """A conferência que vem de um arquivo (um backup, um .json): só o que o app grava, ou None."""
    if not isinstance(conf, dict):
        return None
    q = {k: conf[k] if isinstance(conf.get(k), str) and ISO.fullmatch(conf[k]) else "" for k in ("desde", "antes", "fim")}
    aqui, n = _ids(conf.get("aqui")), conf.get("n")
    nao = [i for i in _ids(conf.get("nao")) if i not in aqui]
    if q["fim"]:
        return {"fim": q["fim"], "n": n if isinstance(n, int) and not isinstance(n, bool) and n >= 0 else 0, "nao": nao}
    if q["desde"]:
        return {"desde": q["desde"], "aqui": aqui, "nao": nao, **({"antes": q["antes"]} if q["antes"] else {})}
    return None


def estado(conf, ids):
    """{andando, conferido_em, total, aqui, nao, falta}, com os itens de agora (ids, na ordem da lista). Sem marca nenhuma, a
    conferência ainda não andou: vale a data da última."""
    conf = conf or {}
    aqui, nao = set(conf.get("aqui") or ()), set(conf.get("nao") or ())
    e = {"total": len(ids), "aqui": [i for i in ids if i in aqui], "nao": [i for i in ids if i in nao],
         "falta": [] if conf.get("fim") else [i for i in ids if i not in aqui and i not in nao]}
    return {"andando": not conf.get("fim") and bool(e["aqui"] or e["nao"]), "conferido_em": conf.get("fim") or conf.get("antes") or "", **e}


def nova(conf, agora):
    """Uma conferência do começo; a data da última continua até esta terminar."""
    antes = (conf or {}).get("fim") or (conf or {}).get("antes")
    return {"desde": agora, "aqui": [], "nao": [], **({"antes": antes} if antes else {})}


def marca(conf, ids, marcas, agora):
    """marcas: {id: "aqui", "nao" ou "" (nenhum dos dois)}. A primeira marca começa a conferência. O que saiu do cômodo no meio não
    conta. Depois de terminada, a marca corrige o que ficou: o Achei de um que não tinha achado, ou o contrário."""
    if not isinstance(marcas, dict) or not marcas or not all(v in (*MARCAS, "") for v in marcas.values()):
        raise ValueError("Marque os itens com Está aqui ou Não achei.")
    marcas = {i: v for i, v in marcas.items() if i in ids}
    if not marcas:
        raise ValueError("Este item não está mais neste cômodo.")
    if conf and conf.get("fim"):
        marcas = {i: v for i, v in marcas.items() if v}  # tirar uma marca não muda uma que terminou; as outras da fila valem
        if not marcas:
            raise ValueError("Esta conferência já terminou. Toque em Conferir de novo para começar outra.")
        achei = [i for i in conf["nao"] if marcas.get(i) == "aqui"]
        falta = [i for i, v in marcas.items() if v == "nao" and i not in conf["nao"]]
        return {**conf, "n": max(0, conf["n"] + len(achei) - len(falta)), "nao": [i for i in conf["nao"] if i not in achei] + falta}
    conf = conf or nova(None, agora)
    return {**conf, **{k: [i for i in conf[k] if i not in marcas] + [i for i, v in marcas.items() if v == k] for k in MARCAS}}


def termina(conf, ids, agora, resto=""):
    """Fecha a conferência. resto: o que vale para os que ficaram sem marca, "aqui" ou "nao"; sem ele, precisa estar tudo marcado.
    A que outro aparelho já terminou fica como está."""
    conf = conf or nova(None, agora)
    if conf.get("fim"):
        return conf
    aqui, nao = ([i for i in ids if i in conf[k]] for k in MARCAS)
    falta = [i for i in ids if i not in aqui and i not in nao]
    if falta and resto not in MARCAS:
        n = len(falta)
        raise ValueError(f"{'Falta' if n == 1 else 'Faltam'} {n} {'item' if n == 1 else 'itens'} para conferir.")
    return {"fim": agora, "n": len(aqui) + (len(falta) if resto == "aqui" else 0), "nao": nao + (falta if resto == "nao" else [])}
