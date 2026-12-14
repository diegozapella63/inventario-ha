"""1.183.0 (o dono aprovou o «Manual e recall»): a busca com fonte, pelo Gemini com a busca do Google, para as respostas de
hoje virem com as fontes. A chave do Gemini vem do CorrerIA (a central: share/correria/central.json, sem segredo; o pedido
vai a ele com a chave do correria.json daqui) ou é a chave própria (/data/gemini.key, 600; na tela, só ••••1234).

Daqui só saem a marca, o modelo e a categoria do item: nunca o nome, os detalhes, o cômodo, o valor, quem cadastrou, o
número de série, o IMEI ou o telefone (pergunta() recebe só os três; limpo() tira o que parece um deles). A resposta fica
guardada por marca e modelo 30 dias (o cache em /data/busca.json, junto das conferências de recall de cada mês).
"""
from __future__ import annotations

import json
import re
import unicodedata
import urllib.error
import urllib.request
from datetime import datetime, timedelta

MODELO_PADRAO = "gemini-2.5-flash"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta"
CACHE_DIAS = 30
CACHE_MAX = 400
ROTA_RE = re.compile(r"/api/[A-Za-z0-9/_-]{1,80}")
MODELO_RE = re.compile(r"[A-Za-z0-9._-]{1,60}")
CHAVE_RE = re.compile(r"[A-Za-z0-9_-]{30,100}")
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
    """O central.json do CorrerIA, quando ele oferece a busca ({urls, rota, modelo}); senão None."""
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
    return {"urls": urls, "rota": rota, "modelo": _txt(b.get("modelo"), 60)}


SEM_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _erro_central(e: urllib.error.HTTPError) -> Erro:
    try:
        corpo = json.loads(e.read(20_000) or b"{}")
    except (ValueError, OSError):
        corpo = {}
    corpo = corpo if isinstance(corpo, dict) else {}
    if e.code == 401:
        return Erro(502, "O CorrerIA não reconheceu o InventarIA: desligue e ligue de novo o Usar com o CorrerIA, em Integrações.")
    if e.code == 403:
        return Erro(409, "A central do Gemini está desligada no CorrerIA: ligue lá, em Configurações, ou use a chave própria.")
    if e.code == 429:
        try:
            espera = max(1, min(3600, int(corpo.get("espera") or 60)))
        except (TypeError, ValueError):
            espera = 60
        return Erro(429, f"O CorrerIA pediu um tempo: tente de novo em {espera} segundos.", espera)
    if e.code == 503:
        return Erro(503, "O CorrerIA está sem a chave do Gemini, ou o Google não respondeu. Tente de novo mais tarde.")
    return Erro(502, str(corpo.get("erro") or f"O CorrerIA respondeu {e.code}.")[:200])


def pela_central(info: dict, chave: str, perg: str, instr: str, timeout: float = 90) -> dict:
    """POST <url><rota> (depois o ip_url), com a chave do correria.json: {texto, dados?, fontes, modelo}."""
    corpo = json.dumps({"pergunta": perg, "instrucoes": instr, "formato": "json"}, ensure_ascii=False).encode()
    for base in info["urls"]:
        req = urllib.request.Request(base + info["rota"], data=corpo, method="POST", headers={
            "Authorization": "Bearer " + chave, "X-App": "inventario", "Content-Type": "application/json"})
        try:
            with SEM_PROXY.open(req, timeout=timeout) as r:
                out = json.loads(r.read(2_000_000))
        except urllib.error.HTTPError as e:
            erro = _erro_central(e)
            e.close()
            raise erro from None
        except urllib.error.URLError:
            continue  # não chegou: o outro endereço pode dar
        except (OSError, ValueError):
            raise Erro(504, "O CorrerIA não respondeu a tempo. Tente de novo.") from None
        if not isinstance(out, dict):
            raise Erro(502, "O CorrerIA mandou uma resposta estranha.")
        return {"texto": str(out.get("texto") or ""), "dados": out.get("dados"), "fontes": out.get("fontes") or [],
                "modelo": _txt(out.get("modelo"), 60)}
    raise Erro(502, "O CorrerIA não respondeu. Confira se ele está ligado.")


# ---------------------------------------------------------------- a chave própria
def pelo_gemini(chave: str, modelo: str, perg: str, instr: str, base: str = GEMINI_URL, timeout: float = 90) -> dict:
    """models/<modelo>:generateContent com a busca do Google; as fontes do groundingMetadata. A chave vai no cabeçalho,
    nunca no endereço."""
    modelo = modelo if MODELO_RE.fullmatch(modelo or "") else MODELO_PADRAO
    corpo = {"systemInstruction": {"parts": [{"text": instr}]},
             "contents": [{"role": "user", "parts": [{"text": perg}]}],
             "tools": [{"google_search": {}}]}
    req = urllib.request.Request(f"{base.rstrip('/')}/models/{modelo}:generateContent", method="POST",
                                 data=json.dumps(corpo, ensure_ascii=False).encode(),
                                 headers={"x-goog-api-key": chave, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            out = json.loads(r.read(4_000_000))
    except urllib.error.HTTPError as e:
        e.close()
        if e.code in (400, 401, 403):
            raise Erro(502, "O Google recusou a chave do Gemini: confira a chave em Integrações (aistudio.google.com/apikey).") from None
        if e.code == 429:
            raise Erro(429, "A cota grátis do Gemini acabou por agora. Tente de novo mais tarde.") from None
        raise Erro(502, f"O Google respondeu {e.code}. Tente de novo mais tarde.") from None
    except (OSError, ValueError):
        raise Erro(504, "O Google não respondeu. Tente de novo.") from None
    cand = ((out or {}).get("candidates") or [{}])[0] if isinstance(out, dict) else {}
    cand = cand if isinstance(cand, dict) else {}
    partes = ((cand.get("content") or {}).get("parts") or []) if isinstance(cand.get("content"), dict) else []
    texto = "".join(str(p.get("text") or "") for p in partes if isinstance(p, dict))
    chunks = (cand.get("groundingMetadata") or {}).get("groundingChunks") if isinstance(cand.get("groundingMetadata"), dict) else None
    fontes = [{"titulo": (c.get("web") or {}).get("title"), "url": (c.get("web") or {}).get("uri")}
              for c in (chunks or []) if isinstance(c, dict) and isinstance(c.get("web"), dict)]
    if not texto.strip():
        raise Erro(502, "O Gemini não respondeu desta vez. Tente de novo.")
    return {"texto": texto, "dados": None, "fontes": fontes, "modelo": modelo}


# ---------------------------------------------------------------- o cache e as conferências do mês
def _quando(v) -> datetime | None:
    try:
        d = datetime.fromisoformat(str(v))
    except (TypeError, ValueError):
        return None
    return d.replace(tzinfo=None)


def do_cache(estado: dict, chave: str, agora: datetime) -> dict | None:
    """A resposta guardada desta marca e modelo, se tem menos de 30 dias ({em, r, fonte})."""
    e = (estado.get("cache") or {}).get(chave) if isinstance(estado, dict) else None
    q = _quando(e.get("em")) if isinstance(e, dict) else None
    if not q or agora.replace(tzinfo=None) - q > timedelta(days=CACHE_DIAS) or not isinstance(e.get("r"), dict):
        return None
    return e


def guardar(estado: dict, chave: str, r: dict, fonte: str, agora: datetime) -> dict:
    cache = estado.setdefault("cache", {})
    cache[chave] = {"em": agora.isoformat(timespec="seconds"), "r": r, "fonte": fonte}
    for velho in sorted(cache, key=lambda k: str((cache[k] or {}).get("em") or ""))[:-CACHE_MAX]:
        del cache[velho]
    return cache[chave]


def a_conferir(itens, estado: dict, agora: datetime, n: int) -> list:
    """Os itens (um por marca e modelo) cuja resposta guardada passou de 30 dias, ou que nunca foram conferidos, o mais
    antigo primeiro: até n."""
    vistos, fila = set(), []
    for it in itens:
        k = chave_de(it.get("brand"), it.get("model"))
        if not k or k in vistos:
            continue
        vistos.add(k)
        if do_cache(estado, k, agora) is None:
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
