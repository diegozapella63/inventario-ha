"""1.183.0 (o dono aprovou o «Manual e recall»): a busca com fonte, pelo Gemini com a busca do Google, para as respostas de
hoje virem com as fontes. A chave do Gemini fica no CorrerIA (a central: share/correria/central.json, sem segredo; o pedido
vai a ele com a chave do correria.json daqui). 1.186.0 (o dono: "pode tirar fora, ou usa do correria ou não usa"): saiu a
chave própria (o /data/gemini.key e o pedido direto ao Google). 1.188.0 (o dono, sobre a busca com fonte: «Sim, Claude ou
Gemini»): com o CorrerIA 1.138.0, o central.json lista em buscar.ia as IAs que buscam (o Claude com a busca na web, o
Gemini com a Busca do Google) e o pedido pode levar "ia"; sem a lista (o CorrerIA antigo), só o Gemini, sem o "ia".

Daqui só saem a marca, o modelo e a categoria do item: nunca o nome, os detalhes, o cômodo, o valor, quem cadastrou, o
número de série, o IMEI ou o telefone (pergunta() recebe só os três; limpo() tira o que parece um deles). A resposta fica
guardada por marca e modelo 30 dias (o cache em /data/busca.json, junto das conferências de recall: as de cada mês e os
recalls já vistos, recall_novo()).
"""
from __future__ import annotations

import http.client
import json
import re
import unicodedata
import urllib.error
import urllib.request
from datetime import datetime, timedelta

CACHE_DIAS = 30
CACHE_MAX = 400
ROTA_RE = re.compile(r"/api/[A-Za-z0-9/_-]{1,80}")
IAS = ("correria.claude", "correria.gemini")  # 1.188.0: as IAs da busca com fonte (o buscar.ia do central.json)
NOMES = {"correria.claude": "Claude", "correria.gemini": "Gemini"}
# a central desligada no CorrerIA (o 403 de lá) ou sem a busca no central.json: o que fazer, com o caminho da tela de lá
LIGAR_NO_CORRERIA = "No CorrerIA, ligue Dividir com os outros apps em Configurações › Integrações › Chaves para os apps."
# o que nunca sai daqui, nem guardado na marca ou no modelo: 7 dígitos ou mais (série, IMEI, telefone) e as palavras deles
NUM_LONGO = re.compile(r"\d(?:[\s.\-/]?\d){6,}")
PALAVRA_PROIBIDA = re.compile(r"\b(?:imei|n[uú]mero de s[eé]rie|serial|s/?n|tel(?:efone)?|cpf|cnpj)\b", re.I)


class Erro(Exception):
    """Um erro para a tela (status e a frase); espera: os segundos que o CorrerIA pediu (429)."""

    def __init__(self, status: int, msg: str, espera: int | None = None):
        super().__init__(msg)
        self.status, self.msg, self.espera = status, msg, espera


def limpo(v, n: int = 60) -> str:
    """A marca ou o modelo, numa linha; "" quando parece um número de série, um IMEI ou um telefone."""
    t = " ".join(str(v or "").split())[:n]
    return "" if NUM_LONGO.search(t) or PALAVRA_PROIBIDA.search(t) else t


def proibido(v) -> bool:
    """O texto escrito tem cara de número de série, IMEI ou telefone (a marca e o modelo recusam)."""
    t = " ".join(str(v or "").split())
    return bool(t) and not limpo(t, 10_000)


# 1.216.0 (a revisão da primeira versão; o AGENTS.md: «Nunca guarde IMEI, número de série ou telefone em nenhum lugar»): o que
# sai do nome, dos detalhes, da zona e da observação de um item: a palavra com o número que vem com ela, e os 15 dígitos que
# são um IMEI de verdade. Um número comprido sozinho fica: é o código de barras, o modelo ou a chave da nota.
_IMEI_NUM = (r"(?:\d{14,16}|\d{2}[ .\-/]\d{6}[ .\-/]\d{6}[ .\-/]\d{1,2}|\d{6}[ .\-/]\d{2}[ .\-/]\d{6}[ .\-/]\d{1,2}"
             r"|\d{8}[ .\-/]\d{6}[ .\-/]\d|\d{4}[ .\-]\d{4}[ .\-]\d{4}[ .\-]\d{3}|\d{5,})(?!\d)")  # junto ou em grupos, como na caixa
_COD = r"(?=[A-Z0-9\-]*\d)[A-Z0-9](?:[A-Z0-9]|-(?=[A-Z0-9])){%d,}(?![A-Z0-9])"  # letras e números, com pelo menos um número
_MEIO = r"[\s:=#.\-–]*"
_NUM = r"(?:n[º°o]?\.?|n[uú]m(?:ero|\.)?)"
_DDD = r"\(?0?[1-9]\d\)?[\s.\-]?"
_FONE = r"(?:9\d{4}|[2-5]\d{3})"
_FIM = r"(?![\dA-Za-z])"
_FONE_DDD = r"(?:\+?55[\s.\-]?)?" + _DDD + _FONE + r"[\s.\-]?\d{4}" + _FIM
_FONE_0800 = r"0[3-9]00[\s.\-]?\d{3}[\s.\-]?\d{3,4}" + _FIM
_TEL = r"(?:tel(?:efones?|s)?|fones?|whats(?:app)?|zap"
_IDS = (
    ("o IMEI", re.compile(r"\b(?:imei|meid)s?(?:\s*/\s*meid)?(?:\s*" + _NUM + r")?(?:\s*[12](?:\s*[/e]\s*[12])?(?!\d))?" + _MEIO + _IMEI_NUM, re.I)),
    ("o número de série", re.compile(
        r"(?:\b" + _NUM + r"\s*(?:de\s+)?s[ée]rie\b|\bs[ée]rie\s*n(?:[º°.]|o\b)\.?|\bserial\s+(?:number|num(?:ber)?\b\.?|n[º°.o]+)|\b[sn]/[sn]\b)"
        + _MEIO + _COD % 3
        + r"|\b(?:s[ée]rie|serial|sn|ns|n\.\s?s\.)\s*[:=#]\s*" + _COD % 4
        # sem os dois-pontos, só um código comprido: a «Série 8000» da TV e o «serial RS232» do cabo ficam
        + r"|\b(?:s[ée]rie|serial)\s+(?:\d{7,}|(?=(?:[A-Z]*\d){6})(?=\d*[A-Z])[A-Z0-9]{11,})(?![A-Z0-9])"
        + r"|\b(?:sn|ns)\s+(?:\d{8,}|(?=(?:[A-Z]*\d){3})(?=\d*[A-Z])[A-Z0-9]{8,})(?![A-Z0-9])", re.I)),
    ("o telefone", re.compile(
        r"\b" + _TEL + r")\b" + _MEIO + r"(?:" + _NUM + _MEIO + r")?(?:" + _FONE_0800 + "|" + _FONE_DDD + "|" + _FONE + r"-\d{4}" + _FIM + ")"
        + r"|\b" + _TEL + r"|contato|cel(?:ular)?)\s*[:=]\s*(?:" + _FONE_0800 + "|" + _FONE_DDD + r"|9?\d{8}" + _FIM + ")"
        + r"|\bcel(?:ular)?\b" + _MEIO + _DDD + r"9\d{4}[\s.\-]?\d{4}" + _FIM
        + r"|(?<![\d(])\(0?[1-9]\d\)\s?" + _FONE + r"[\s.\-]\d{4}" + _FIM
        + r"|(?<![\d+])\+55[\s.\-]?" + _DDD + _FONE + r"[\s.\-]?\d{4}" + _FIM, re.I)),
)
_QUINZE = re.compile(r"(?<!\d)(?<!\d[ .\-/])(?:\d{15}|\d{2}[ .\-/]\d{6}[ .\-/]\d{6}[ .\-/]\d|\d{6}[ .\-/]\d{2}[ .\-/]\d{6}[ .\-/]\d)(?![ .\-/]?\d)")
_FURO = "\x00"  # onde estava o que saiu
_SOBRA = r"[ \t,;:|/·•\-–]*"
_ROTULO = re.compile(r"\b(?:imei|meid)s?\s*[12]?" + _SOBRA + "(?=" + _FURO + ")|(?<=" + _FURO + ")" + _SOBRA
                     + r"[(\[]?\s*\b(?:imei|meid)s?\b\s*[12]?\s*[)\]]?", re.I)


def _luhn(d: str) -> bool:
    """A conta do último dígito do IMEI (a mesma dos cartões)."""
    return sum(n if i % 2 == 0 else (n * 2 - 9 if n > 4 else n * 2) for i, n in enumerate(map(int, reversed(d)))) % 10 == 0


def _fechar(linha: str) -> str:
    """Junta o texto em volta do que saiu, sem os separadores nem os parênteses que sobraram."""
    linha = _ROTULO.sub("", linha)
    linha = re.sub(f"[(\\[]{_SOBRA}{_FURO}(?:{_SOBRA}{_FURO})*{_SOBRA}[)\\]]", _FURO, linha)
    linha = re.sub(f"{_FURO}(?:(?:{_SOBRA}|\\s+e\\s+){_FURO})+", _FURO, linha)

    def junta(m):
        antes, depois, ponto = m.groups()
        if m.start() == 0:
            return ""
        if ponto or m.end() == len(linha) or linha[m.end()] in ")]":  # o ponto que já havia antes não se repete
            return "" if ponto and linha[m.start() - 1] in ".!?" else ponto
        return antes if antes.strip() else (depois if depois.strip() else " ")
    linha = re.sub(f"({_SOBRA}){_FURO}({_SOBRA})([.!?]?)", junta, linha)
    return re.sub(r"[ \t]{2,}", " ", linha).strip()


def sem_ids(texto) -> tuple[str, list]:
    """(o texto sem o IMEI, o número de série e o telefone, [o que saiu]); um texto sem nenhum deles volta igual."""
    s = "" if texto is None else str(texto)
    if not re.search(r"\d", s):
        return s, []
    saiu, out = [], []

    def quinze(m):
        if not _luhn(re.sub(r"\D", "", m.group())):
            return m.group()
        saiu.append("o IMEI")
        return _FURO
    for linha in s.split("\n"):
        nova = linha
        for nome, rx in _IDS:
            nova, n = rx.subn(_FURO, nova)
            saiu += [nome] * n
        nova = _QUINZE.sub(quinze, nova)
        nova = linha if nova == linha else _fechar(nova)
        if nova or not linha.strip():
            out.append(nova)
    return "\n".join(out), list(dict.fromkeys(saiu))


def fold(t) -> str:
    t = unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(re.findall(r"[a-z0-9]+", t))


def chave_de(marca, modelo) -> str:
    """A chave do cache: a mesma marca e o mesmo modelo, sem acento, maiúscula nem pontuação."""
    m = fold(modelo).replace(" ", "")  # AB-123, AB 123 e AB123 são o mesmo modelo
    return f"{fold(marca)}|{m}" if m else ""


def pergunta(marca, modelo, categoria, guarda: str = "") -> tuple[str, str]:
    """(a pergunta, as instruções): só a marca, o modelo e a categoria do item."""
    marca, modelo, categoria = limpo(marca), limpo(modelo), limpo(categoria, 40)
    p = f"Marca: {marca or 'não informada'}\nModelo: {modelo}\nCategoria: {categoria or 'não informada'}"
    instr = "\n".join(x for x in [
        guarda,
        "Procure na web, com a busca do Google, o manual oficial deste produto e se há recall dele no Brasil.",
        "- Manual: prefira o PDF no site do fabricante; senão, a página oficial de suporte ou de downloads do modelo. "
        "Nunca um site de terceiros que cobra ou pede cadastro.",
        "- Recall: os avisos de recall da Senacon (Ministério da Justiça, consumidor.gov.br e o portal de recalls), dos "
        "Procons e do site do fabricante no Brasil. Só conta o recall deste modelo (ou de um lote dele).",
        "Responda só com um JSON, sem texto antes ou depois:",
        '{"resumo": "", "manual": {"url": "", "titulo": ""}, "recall": {"ha": false, "resumo": "", "url": ""}}',
        "- resumo: até 3 frases curtas em português do Brasil, para quem tem o produto em casa.",
        "- manual.url: o endereço do manual que você abriu na busca (vazio se não achou). manual.titulo: o nome do arquivo ou da página.",
        "- recall.ha: true só com um aviso de recall deste modelo no Brasil; recall.resumo: o defeito e o que fazer; "
        "recall.url: o aviso.",
        "Não invente endereços: só os que apareceram na busca.",
    ] if x)
    return p, instr


def ler_json(texto) -> dict | None:
    """O primeiro objeto JSON do texto (com ou sem a cerca ```json)."""
    t = str(texto or "")
    i = t.find("{")
    while i >= 0:
        try:
            v, _ = json.JSONDecoder(strict=False).raw_decode(t[i:])
            if isinstance(v, dict):
                return v
        except ValueError:
            pass
        i = t.find("{", i + 1)
    return None


def _url(v) -> str:
    u = str(v or "").strip()
    return u if re.fullmatch(r"https?://[^\s<>\"']{4,600}", u) else ""


def _txt(v, n) -> str:
    return " ".join(str(v or "").split())[:n]


def site_de(url: str) -> str:
    m = re.match(r"https?://(?:www\.)?([^/:?#]+)", url or "")
    return m.group(1) if m else ""


def resposta(texto, dados=None, fontes=None) -> dict:
    """A resposta para a tela, sempre do mesmo jeito: {resumo, manual: {url, titulo} | None, recall: {ha: True | False |
    None, resumo, url}, fontes: [{titulo, url}]}. ha None: a resposta não disse."""
    d = dados if isinstance(dados, dict) else ler_json(texto) or {}
    man = d.get("manual") if isinstance(d.get("manual"), dict) else {}
    rec = d.get("recall") if isinstance(d.get("recall"), dict) else {}
    mu = _url(man.get("url"))
    ru = _url(rec.get("url"))
    ha = rec.get("ha") if isinstance(rec.get("ha"), bool) else None
    resumo = _txt(d.get("resumo"), 600) or ("" if d else _txt(texto, 600))
    vistos, fs = set(), []
    for f in (fontes if isinstance(fontes, list) else []):
        if not isinstance(f, dict):
            continue
        u = _url(f.get("url") or f.get("uri"))
        if u and u not in vistos:
            vistos.add(u)
            fs.append({"titulo": _txt(f.get("titulo") or f.get("title"), 120) or site_de(u), "url": u})
        if len(fs) >= 8:
            break
    return {"resumo": resumo,
            "manual": {"url": mu, "titulo": _txt(man.get("titulo"), 160) or site_de(mu)} if mu else None,
            "recall": {"ha": ha, "resumo": _txt(rec.get("resumo"), 400) if ha else "", "url": ru if ha else ""},
            "fontes": fs}


def links(r: dict) -> set[str]:
    """Os endereços que a resposta trouxe (o manual, o recall e as fontes): só um deles pode ser guardado no item."""
    out = {f["url"] for f in r.get("fontes") or [] if isinstance(f, dict) and f.get("url")}
    for k in ("manual", "recall"):
        if isinstance(r.get(k), dict) and r[k].get("url"):
            out.add(r[k]["url"])
    return out


# ---------------------------------------------------------------- a central do CorrerIA
def central(arq: str) -> dict | None:
    """O central.json do CorrerIA, quando ele oferece a busca ({urls, rota, modelo, ia?}); senão None. ia (1.188.0): as
    IAs que podem buscar (buscar.ia, só os dois ids, sem repetir); sem ela, o CorrerIA antigo (só o Gemini)."""
    try:
        with open(arq, encoding="utf-8") as f:
            info = json.load(f)
    except (OSError, ValueError):
        return None
    b = info.get("buscar") if isinstance(info, dict) else None
    if not isinstance(b, dict):
        return None
    rota = str(b.get("rota") or "")
    urls = [str(u).rstrip("/") for u in (info.get("url"), info.get("ip_url")) if isinstance(u, str) and re.match(r"https?://\S+$", u)]
    if not ROTA_RE.fullmatch(rota) or not urls:
        return None
    ias = list(dict.fromkeys(x for x in b["ia"] if x in IAS)) if isinstance(b.get("ia"), list) else []
    return {"urls": urls, "rota": rota, "modelo": _txt(b.get("modelo"), 60), **({"ia": ias} if ias else {})}


def ia_padrao(info: dict | None) -> str:
    """A IA que a central usa quando o pedido vai sem o "ia" (o contrato): o Gemini, quando ele pode buscar (e sempre no
    CorrerIA antigo); senão, a primeira da lista."""
    lista = (info or {}).get("ia") or []
    return "correria.gemini" if not lista or "correria.gemini" in lista else lista[0]


SEM_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _erro_central(e: urllib.error.HTTPError, ia: str = "correria.gemini") -> Erro:
    try:
        corpo = json.loads(e.read(20_000) or b"{}")
    except (ValueError, OSError):
        corpo = {}
    corpo = corpo if isinstance(corpo, dict) else {}
    if e.code == 401:
        return Erro(502, "O CorrerIA não reconheceu o InventarIA: desligue e ligue de novo o Usar com o CorrerIA, em Integrações.")
    if e.code == 403:
        return Erro(409, LIGAR_NO_CORRERIA)
    if e.code == 429:
        try:
            espera = max(1, min(3600, int(corpo.get("espera") or 60)))
        except (TypeError, ValueError):
            espera = 60
        return Erro(429, f"O CorrerIA pediu um tempo: tente de novo em {espera} segundos.", espera)
    if e.code == 503:  # 1.188.0: a IA que buscava (o Claude ou o Gemini)
        quem = "o Google" if ia == "correria.gemini" else "o " + NOMES.get(ia, "CorrerIA")
        return Erro(503, f"O CorrerIA está sem a chave do {NOMES.get(ia, 'Gemini')}, ou {quem} não respondeu. Tente de novo mais tarde.")
    return Erro(502, str(corpo.get("erro") or f"O CorrerIA respondeu {e.code}.")[:200])


def pela_central(info: dict, chave: str, perg: str, instr: str, timeout: float = 90, ia: str | None = None) -> dict:
    """POST <url><rota> (depois o ip_url), com a chave do correria.json: {texto, dados?, fontes, modelo}. ia (1.188.0): o
    Claude ou o Gemini escolhido, só com o buscar.ia do central.json (sem ela, a central usa o ia_padrao)."""
    corpo = json.dumps({"pergunta": perg, "instrucoes": instr, "formato": "json", **({"ia": ia} if ia else {})}, ensure_ascii=False).encode()
    for base in info["urls"]:
        req = urllib.request.Request(base + info["rota"], data=corpo, method="POST", headers={
            "Authorization": "Bearer " + chave, "X-App": "inventario", "Content-Type": "application/json"})
        try:
            with SEM_PROXY.open(req, timeout=timeout) as r:
                out = json.loads(r.read(2_000_000))
        except urllib.error.HTTPError as e:
            erro = _erro_central(e, ia or ia_padrao(info))
            e.close()
            raise erro from None
        except urllib.error.URLError:
            continue  # não chegou: o outro endereço pode dar
        except (OSError, http.client.HTTPException, ValueError):
            raise Erro(504, "O CorrerIA não respondeu a tempo. Tente de novo.") from None
        if not isinstance(out, dict):
            raise Erro(502, "O CorrerIA mandou uma resposta estranha.")
        return {"texto": str(out.get("texto") or ""), "dados": out.get("dados"), "fontes": out.get("fontes") or [],
                "modelo": _txt(out.get("modelo"), 60)}
    raise Erro(502, "O CorrerIA não respondeu. Confira se ele está ligado.")


# ---------------------------------------------------------------- o cache e as conferências do mês
def _quando(v) -> datetime | None:
    try:
        d = datetime.fromisoformat(str(v))
    except (TypeError, ValueError):
        return None
    return d.replace(tzinfo=None)


def do_cache(estado: dict, chave: str, agora: datetime, dias: float = CACHE_DIAS) -> dict | None:
    """A resposta guardada desta marca e modelo, se tem menos de 30 dias (ou de `dias`) ({em, r, fonte})."""
    e = (estado.get("cache") or {}).get(chave) if isinstance(estado, dict) else None
    q = _quando(e.get("em")) if isinstance(e, dict) else None
    if not q or agora.replace(tzinfo=None) - q > timedelta(days=dias) or not isinstance(e.get("r"), dict):
        return None
    return e


def guardar(estado: dict, chave: str, r: dict, fonte: str, agora: datetime, ia: str = "") -> dict:
    """A resposta de uma marca e modelo, com a hora; ia (1.188.0): quem buscou (a ficha diz se foi o Claude ou o Gemini)."""
    cache = estado.setdefault("cache", {})
    cache[chave] = {"em": agora.isoformat(timespec="seconds"), "r": r, "fonte": fonte, **({"ia": ia} if ia in IAS else {})}
    for velho in sorted(cache, key=lambda k: str((cache[k] or {}).get("em") or ""))[:-CACHE_MAX]:
        del cache[velho]
    return cache[chave]


PARTES = {"manual": None, "recall": {}}  # 1.190.0: as partes de uma resposta e o que fica no lugar de uma apagada


def limpar_parte(e, so: str) -> None:
    """1.190.0: o Limpar de uma aba (Manuais ou Recalls) apaga só essa parte da resposta e marca o limpo (o item volta para
    os que faltam; a ficha busca de novo)."""
    if isinstance(e, dict) and isinstance(e.get("r"), dict) and so in PARTES:
        e["r"][so] = PARTES[so]
        e["limpo"] = sorted(set(e.get("limpo") or []) | {so})


def falta(estado: dict, chave: str, agora: datetime) -> bool:
    """1.190.0: sem resposta guardada (ou velha), ou com uma parte apagada pelo Limpar."""
    e = do_cache(estado, chave, agora)
    return e is None or bool(e.get("limpo"))


def a_conferir(itens, estado: dict, agora: datetime, n: int, dias: float = CACHE_DIAS) -> list:
    """Os itens (um por marca e modelo) cuja resposta guardada passou de 30 dias (1.186.0: ou de `dias`, o A cada da
    conferência de recall), ou que nunca foram conferidos, o mais antigo primeiro: até n."""
    vistos, fila = set(), []
    for it in itens:
        k = chave_de(it.get("brand"), it.get("model"))
        if not k or k in vistos:
            continue
        vistos.add(k)
        if do_cache(estado, k, agora, dias) is None:
            e = (estado.get("cache") or {}).get(k)
            fila.append((str((e or {}).get("em") or ""), it))
    fila.sort(key=lambda x: x[0])
    return [it for _, it in fila[:max(0, n)]]


def recalls(itens, estado: dict) -> dict:
    """Os itens com um recall aberto na última resposta da marca e do modelo deles: {n, nomes}."""
    cache = estado.get("cache") or {}
    nomes = [str(it.get("name") or "") for it in itens
             if ((((cache.get(chave_de(it.get("brand"), it.get("model"))) or {}).get("r") or {}).get("recall")) or {}).get("ha") is True]
    return {"n": len(nomes), "nomes": nomes}


# ---------------------------------------------------------------- 1.186.0: o aviso de um recall novo
def assinatura(rec) -> str:
    """O mesmo recall: pelo endereço do aviso; sem ele, pelo resumo (sem acento, maiúscula nem pontuação). "" sem recall."""
    if not isinstance(rec, dict) or rec.get("ha") is not True:
        return ""
    return _url(rec.get("url")) or fold(rec.get("resumo"))[:160] or "recall"


def recall_novo(estado: dict, chave: str, antes, r: dict) -> str:
    """A assinatura do recall da resposta r quando ele é novo desde a última conferência: não estava na resposta de antes
    desta marca e modelo e nenhuma conferência o viu (recalls_vistos, os 10 últimos de cada um). Senão, "". Marca como visto:
    o mesmo recall nunca avisa duas vezes."""
    sig = assinatura((r or {}).get("recall"))
    if not sig:
        return ""
    todos = estado.setdefault("recalls_vistos", {})
    vistos = todos.get(chave) if isinstance(todos.get(chave), list) else []
    velho = assinatura(((antes or {}).get("r") or {}).get("recall")) if isinstance(antes, dict) else ""
    novo = sig != velho and sig not in vistos
    if sig not in vistos:
        vistos.append(sig)
    todos[chave] = vistos[-10:]
    return sig if novo else ""
