"""1.227.0 (IN-N01 e IN-N02): os aparelhos que o Home Assistant conhece e a pilha de cada item.

O dono: «só dos aparelhos tem que ficar lá na configuração isso, não deve ser nada automatico e sim com opção do que trazer...
Também permitir associar daí um item do home assistant com um item do inventario já cadastrado». Nada entra sozinho: a pessoa
marca o que traz ou liga o aparelho a um item que já existe.

Aqui ficam as contas, sem rede: os registros do Home Assistant (aparelhos, entidades, cômodos) e os estados viram uma lista só. O
server.py lê, guarda e responde. O número de série, o MAC e os outros identificadores do registro nunca saem daqui: o item guarda
só o id que o Home Assistant deu ao aparelho (ha) e a pilha ({tipo, n})."""
import re

POR_ITEM = 8  # quantos aparelhos do Home Assistant cabem num item (a mesma TV aparece uma vez por integração)
FRACA = 20  # a bateria fraca, em %: a mesma conta do quadro Baterias fracas do CorrerIA
TIPO_MAX, N_MAX = 20, 20
RECARREGAVEL = "Recarregável"
ID_RE = re.compile(r"[A-Za-z0-9_-]{1,64}")
SEM_ESTADO = ("", "unknown", "unavailable", "none")
_VEZES = re.compile(r"^\s*(\d{1,2})\s*[x×]\s*(.+)$", re.I)


def fold(s) -> str:
    import unicodedata
    t = unicodedata.normalize("NFD", str(s or ""))
    return " ".join("".join(c for c in t if not unicodedata.combining(c)).lower().split())


def clean_ha(v) -> list[str]:
    """Os ids dos aparelhos ligados a um item, sem repetir."""
    return list(dict.fromkeys(x for x in (v if isinstance(v, list) else []) if isinstance(x, str) and ID_RE.fullmatch(x)))[:POR_ITEM]


def clean_pilha(v) -> dict | None:
    """A pilha de um item: {tipo, n}. Também o texto que a pessoa diz ao CorrerIA («2 AA», «CR2032»). Sem tipo, None."""
    if isinstance(v, str):
        m = re.match(r"^\s*(\d{1,2})\s*(?:[x×]\s*|\s)(\S.*)$", v, re.I)
        v = {"tipo": m.group(2), "n": m.group(1)} if m else {"tipo": v}
    if not isinstance(v, dict):
        return None
    tipo = " ".join(str(v.get("tipo") or "").split())[:TIPO_MAX].strip()
    if not tipo:
        return None
    if fold(tipo) in ("recarregavel", "rechargeable", "bateria interna"):
        return {"tipo": RECARREGAVEL, "n": 1}
    try:
        n = int(v.get("n") or 1)
    except (TypeError, ValueError):
        n = 1
    # cr2032 e aa viram CR2032 e AA; um nome comprido fica como a pessoa escreveu
    return {"tipo": tipo.upper() if re.fullmatch(r"[A-Za-z]{0,3}\d{0,5}[A-Za-z]{0,2}", tipo) else tipo, "n": min(max(n, 1), N_MAX)}


def pilha_txt(p) -> str:
    """«CR2032», «2 AA»; sem pilha, ""."""
    return "" if not p else p["tipo"] if p["n"] == 1 else f"{p['n']} {p['tipo']}"


def compra_de(p) -> dict | None:
    """O que vai para a lista de compras: {id, name}. A recarregável não se compra."""
    if not p or p["tipo"] == RECARREGAVEL:
        return None
    return {"id": "pilha:" + (re.sub(r"[^a-z0-9]+", "-", fold(p["tipo"])).strip("-") or "outra"), "name": f"Pilha {p['tipo']}"}


def _das_notas(estado) -> dict | None:
    """O tipo que o complemento Battery Notes sabe (o sensor …_battery_type dele)."""
    a, st = estado.get("attributes") or {}, str(estado.get("state") or "").strip()
    tipo, n = a.get("battery_type"), a.get("battery_quantity")
    if not tipo and fold(st) not in SEM_ESTADO:
        m = _VEZES.match(st)
        tipo, n = (m.group(2), m.group(1)) if m else (st, n)
    return clean_pilha({"tipo": tipo, "n": n}) if tipo and fold(tipo) not in (*SEM_ESTADO, "manual") else None


def _bateria(entidade, estado) -> int | None:
    """Quanto a bateria tem, de 0 a 100; -1 quando o aparelho só diz que está fraca, 100 quando diz que está boa. None: não é uma."""
    a, st = estado.get("attributes") or {}, str(estado.get("state") or "")
    if a.get("device_class") != "battery" or st in SEM_ESTADO:
        return None
    if entidade.startswith("binary_sensor."):
        return -1 if st == "on" else 100
    if not entidade.startswith("sensor.") or str(a.get("unit_of_measurement") or "") != "%":
        return None
    try:
        return min(max(round(float(st)), 0), 100)
    except (ValueError, OverflowError):
        return None


def montar(devs, ents, areas, estados, limpa=lambda s: s) -> list[dict]:
    """Os aparelhos da casa, um por linha: [{ids, nome, marca, modelo, area, bateria, pilha, sensores}], pelo cômodo e pelo nome. O mesmo
    nome no mesmo cômodo é um aparelho só (uma TV aparece uma vez por integração). Ficam de fora os serviços (o Sol, o Backup),
    os desligados, os sem nome e os sem nenhuma entidade ligada. limpa: tira o que o app nunca guarda (a série, o IMEI)."""
    dic = lambda xs: [x for x in (xs if isinstance(xs, list) else []) if isinstance(x, dict)]  # noqa: E731
    sala = {a.get("area_id"): " ".join(str(a.get("name") or "").split()) for a in dic(areas)}
    est = {s.get("entity_id"): s for s in dic(estados)}
    por_dev = {}
    for e in dic(ents):
        if e.get("device_id") and not e.get("disabled_by"):
            por_dev.setdefault(e["device_id"], []).append(e)
    juntos = {}
    for d in dic(devs):
        did, nome = d.get("id"), limpa(" ".join(str(d.get("name_by_user") or d.get("name") or "").split()))[:200]
        if not isinstance(did, str) or not ID_RE.fullmatch(did) or not nome or d.get("disabled_by") or d.get("entry_type") == "service" or did not in por_dev:
            continue
        area = sala.get(d.get("area_id")) or next((sala[e["area_id"]] for e in por_dev[did] if sala.get(e.get("area_id"))), "")
        x = juntos.setdefault((fold(area), fold(nome)), {"ids": [], "nome": nome, "marca": "", "modelo": "", "area": area, "bateria": None, "pilha": None, "sensores": []})
        x["ids"].append(did)
        marca, modelo = (limpa(" ".join(str(d.get(k) or "").split()))[:60] for k in ("manufacturer", "model"))
        if marca and (not x["marca"] or (not x["modelo"] and modelo)):
            x["marca"], x["modelo"] = marca, modelo
        elif modelo and not x["modelo"] and not marca:
            x["modelo"] = modelo
        for e in por_dev[did]:
            eid = str(e.get("entity_id") or "")
            s = est.get(eid)
            if not s:
                continue
            if e.get("platform") == "battery_notes" and (eid.endswith("_battery_type") or str(e.get("unique_id") or "").endswith("_battery_type")):
                x["pilha"] = x["pilha"] or _das_notas(s)
                continue
            n = _bateria(eid, s)
            if n is not None:
                x["sensores"].append(eid)
                x["bateria"] = n if x["bateria"] is None else min(x["bateria"], n)
    return sorted(({**x, "ids": x["ids"][:POR_ITEM]} for x in juntos.values()), key=lambda x: (not x["area"], fold(x["area"]), fold(x["nome"])))


def bateria_txt(n) -> str:
    return "" if n is None else "fraca" if n < 0 else f"{n}%"
