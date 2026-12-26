"""A central do CorrerIA nos apps em Python: o Claude e o Gemini de lá nas caixas de seleção das IAs, sem a chave sair do
CorrerIA (o dono: «tem que ter como configurar os dois [Claude e Gemini] e em todos os apps… lá nas caixas de seleção das
IAs»; «só no correria»). O contrato é a «Central do CorrerIA (v1)» do CONTRATO.md do CorrerIA; os ids, os textos e os
erros são os do lib/correria.js dos apps em Node.

Igual nos apps em Python (tools/iguais.py): nada aqui é de um app só. O app diz onde está o arquivo (arquivo(share do
app)), se a opção CorrerIA está ligada nele, a chave do correria.json dele e o id dele. Só biblioteca padrão.

GerencIA 1.173.0 (o dono: «no inventaria não deveria aparecer no para pesquisar na internet o Claude pelo Correria?»; «Sim,
Claude ou Gemini»): o pesquisar do CorrerIA 1.138.0. Com o central.json dizendo "gerar": {"pesquisar": true}, o ler() e
cada entrada do opcoes() levam pesquisar: True (sem ele, o CorrerIA antigo, nada muda); gerar(..., pesquisar=True) pede a
IA de pesquisar na internet (o Claude com a busca na web, o Gemini com a Busca do Google) e vai sem anexos (com eles, a
central devolve 400); sem o pesquisar no central.json, é a escolhida que saiu (Erro gone). Qual pedido é uma pesquisa e
quais caixas mostram o quê ficam no app.

CorrerIA 1.164.0 (o dono, com a lista de ideias: «Os 8 juntos / Pode fazer essa sessão inteira»): Falar pelo Gemini. Com o
central.json dizendo "transcrever": {"rota", "nome"} (a chave do Gemini está lá), o fala() é o nome dele para a lista da Fala
para texto e o transcrever() passa o áudio para texto.

  opcoes(arq)                                    as entradas das caixas de seleção: [{id, nome, imagens, central, modelo,
                                                 pesquisar?}]
  gerar(arq, ia, chave, app, pedido, arquivos, pesquisar=False)
                                                 o pedido do ai_task.generate_data -> {data, ia, modelo, uso}
  fala(arq)                                      o nome do Gemini na Fala para texto ("" sem ele)
  transcrever(arq, chave, app, pcm)              o áudio (PCM de 16 kHz, 16 bits, mono) -> {texto, modelo, uso}
"""
import base64
import http.client
import json
import math
import os
import re
import socket
import urllib.error
import urllib.request

# os ids das caixas de seleção e os nomes no Uso da IA (iguais nos 8 apps)
IAS = {"correria.claude": "Claude pelo CorrerIA", "correria.gemini": "Gemini pelo CorrerIA"}
GEMINI = "correria.gemini"
# o que vai num pedido: até 5 arquivos, 20 MB ao todo, fotos e PDFs
MAX_ANEXOS = 5
MAX_BYTES = 20 * 1024 * 1024
TIPOS = ("image/jpeg", "image/png", "image/webp", "image/gif", "application/pdf")
TEMPO = 120  # segundos: a IA pode levar um tempo para ler um PDF
LIMITE = "Pelo CorrerIA vão até 5 arquivos de cada vez (fotos e PDFs), 20 MB ao todo."
_FORA, _FORMATO = "{} pelo CorrerIA não respondeu. Tente de novo.", "{} pelo CorrerIA não respondeu no formato esperado. Tente de novo."
FORA, FORMATO = _FORA.format("A IA"), _FORMATO.format("A IA")
NEGOU = "O CorrerIA não deixou: confira Chaves para os apps no CorrerIA."
_SEM_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # a central fica dentro do Home Assistant


class Erro(Exception):
    """codigo: gone (a escolhida saiu do central.json ou a opção CorrerIA foi desligada), cota (429), central_negou
    (401 e 403), central_recusou (400), central_fora (502, 503, outro status, sem resposta, tempo esgotado), formato
    (200 sem data) e invalid_format (os anexos)."""

    def __init__(self, codigo, msg):
        super().__init__(msg)
        self.codigo = codigo


def eh_central(ident):
    return isinstance(ident, str) and ident in IAS


def arquivo(share_app):
    """share/correria/central.json, ao lado da pasta share do app (share/<app>)."""
    return os.path.join(os.path.dirname(str(share_app).rstrip("/\\")), "correria", "central.json")


def saiu(ident):
    """A escolhida não está mais no central.json (a chave saiu do CorrerIA, ou a opção CorrerIA foi desligada aqui)."""
    return f"O {IAS.get(ident, 'CorrerIA')} não está mais disponível. Ligue em Mais › Configurações › Integrações › CorrerIA e confira as Chaves para os apps no CorrerIA."


def espera_texto(segundos):
    """45 s, 12 min, 3 h 20 min: quanto falta para o CorrerIA aceitar de novo (o espera de um 429, em segundos)."""
    try:
        n = math.ceil(float(segundos))
    except (TypeError, ValueError, OverflowError):
        return ""
    if n <= 0:
        return ""
    if n < 60:
        return f"{n} s"
    if n < 3600:
        return f"{math.ceil(n / 60)} min"
    m = (n % 3600) // 60
    return f"{n // 3600} h" + (f" {m} min" if m else "")


def _url(u):
    return u.rstrip("/") if isinstance(u, str) and re.fullmatch(r"https?://\S+", u, re.I) else ""


def _rota(x):
    r = x.get("rota") if isinstance(x, dict) else None
    return r if isinstance(r, str) and re.fullmatch(r"/[A-Za-z0-9/_-]*", r) else ""


def _nome(x, ident):
    return " ".join(x["nome"].split())[:60] if isinstance(x.get("nome"), str) and x["nome"].strip() else IAS[ident]


def ler(arq):
    """O central.json conferido: {url, ip_url, rota, ia: [{id, nome, modelo}], pesquisar?: True, fala?: {rota, nome}} (ia
    vazia sem gerar ou sem endereço; pesquisar, GerencIA 1.173.0: o gerar aceita o pesquisar; fala: o Gemini do CorrerIA
    passa a fala para texto), ou None (sem o arquivo: o CorrerIA sem chave nenhuma, ou não instalado)."""
    try:
        with open(arq, encoding="utf-8") as f:
            c = json.load(f)
    except (OSError, ValueError, TypeError):
        return None
    if not isinstance(c, dict):
        return None
    url, ip_url = _url(c.get("url")), _url(c.get("ip_url"))
    g = c.get("gerar") if isinstance(c.get("gerar"), dict) else {}
    rota, t = _rota(g), c.get("transcrever")
    ia = []
    for x in c.get("ia") if isinstance(c.get("ia"), list) and rota and (url or ip_url) else []:
        if not isinstance(x, dict) or not eh_central(x.get("id")) or any(y["id"] == x["id"] for y in ia):
            continue
        ia.append({"id": x["id"], "nome": _nome(x, x["id"]), "modelo": x["modelo"][:80] if isinstance(x.get("modelo"), str) else ""})
    return {"url": url, "ip_url": ip_url, "rota": rota, "ia": ia, **({"pesquisar": True} if g.get("pesquisar") is True else {}),
            **({"fala": {"rota": _rota(t), "nome": _nome(t, GEMINI)}} if _rota(t) and (url or ip_url) else {})}


def opcoes(arq):
    """O Claude e o Gemini do CorrerIA para as caixas de seleção, ao lado das tarefas de IA do Home Assistant: só o que o
    central.json lista. Quem chama confere antes a opção CorrerIA do app (desligada: arq None, nada). pesquisar: True
    (GerencIA 1.173.0) quando o CorrerIA pesquisa na internet: a caixa de pesquisar do app também as mostra."""
    c = ler(arq) if arq else None
    p = {"pesquisar": True} if (c or {}).get("pesquisar") else {}
    return [{"id": x["id"], "nome": x["nome"], "imagens": True, "central": True, "modelo": x["modelo"], **p} for x in (c or {}).get("ia", [])]


def anexos(arquivos):
    """Os arquivos de um pedido, [(conteúdo, mime)] ou [(conteúdo, mime, nome)] (o conteúdo em bytes ou em base64, com ou
    sem o começo data:…;base64,), como a central recebe: [{nome, tipo, base64}], conferidos."""
    lista = list(arquivos or [])
    if len(lista) > MAX_ANEXOS:
        raise Erro("invalid_format", LIMITE)
    saida, total = [], 0
    for i, a in enumerate(lista):
        conteudo = a[0]
        tipo = str(a[1] if len(a) > 1 and a[1] else "image/jpeg").lower()
        if tipo not in TIPOS:
            raise Erro("invalid_format", LIMITE)
        if isinstance(conteudo, (bytes, bytearray)):
            b64, total = base64.b64encode(bytes(conteudo)).decode("ascii"), total + len(conteudo)
        else:
            b64 = re.sub(r"\s+", "", re.sub(r"^data:[^,]*,", "", str(conteudo or "")))
            total += len(b64) * 3 // 4
        ext = "pdf" if tipo == "application/pdf" else tipo[6:].replace("jpeg", "jpg")
        nome = " ".join(str(a[2] if len(a) > 2 and a[2] else "").split())[:80] or f"arquivo-{i + 1}.{ext}"
        saida.append({"nome": nome, "tipo": tipo, "base64": b64})
    if total > MAX_BYTES:
        raise Erro("invalid_format", LIMITE)
    return saida


def _numero(v):
    try:
        n = float(v)
    except (TypeError, ValueError):
        return 0
    return n if math.isfinite(n) and n > 0 else 0


def _uso(u):
    """{entrada, saida, custo_usd} da resposta, em números (0 quando falta), e o precos_de (o mês da tabela de preços do
    CorrerIA 1.141.0, «2026-11») quando vem e vale."""
    u = u if isinstance(u, dict) else {}
    out = {"entrada": round(_numero(u.get("entrada"))), "saida": round(_numero(u.get("saida"))), "custo_usd": _numero(u.get("custo_usd"))}
    if isinstance(u.get("precos_de"), str) and re.fullmatch(r"20\d\d-(0[1-9]|1[0-2])", u["precos_de"]):
        out["precos_de"] = u["precos_de"]
    return out


def _tempo_esgotado(e):
    r = getattr(e, "reason", e)
    return isinstance(r, (TimeoutError, socket.timeout)) or "timed out" in str(r)


def gerar(arq, ia, chave, app, pedido, arquivos=(), timeout=TEMPO, log=None, pesquisar=False):
    """Um pedido à central -> {data, ia, modelo, uso: {entrada, saida, custo_usd}}. pedido: o mesmo do
    ai_task.generate_data ({task_name, instructions, structure?}); arquivos: os de anexos(). arq None: a opção CorrerIA
    desligada no app. pesquisar (GerencIA 1.173.0): a IA de pesquisar na internet, sem os arquivos; só com o pesquisar no
    central.json. Nunca outra IA no lugar da escolhida: o que falha é um Erro, com o texto para a pessoa."""
    c = ler(arq) if arq else None
    if not c or not any(x["id"] == ia for x in c["ia"]) or (pesquisar and not c.get("pesquisar")):
        raise Erro("gone", saiu(ia))
    corpo = {"ia": ia, "task_name": str(pedido.get("task_name") or ""), "instructions": str(pedido.get("instructions") or "")}
    if pedido.get("structure"):
        corpo["structure"] = pedido["structure"]
    if pesquisar:  # GerencIA 1.173.0: a busca na web do Claude ou a Busca do Google do Gemini; anexos não vão junto
        corpo["pesquisar"] = True
    lista = [] if pesquisar else anexos(arquivos)
    if lista:
        corpo["anexos"] = lista
    out = _pedir(c, c["rota"], corpo, chave, app, timeout, log)
    if "data" not in out:
        raise Erro("formato", FORMATO)
    return {"data": out["data"], "ia": out["ia"] if isinstance(out.get("ia"), str) else ia,
            "modelo": out["modelo"] if isinstance(out.get("modelo"), str) else "", "uso": _uso(out.get("uso"))}


def fala(arq):
    """O nome do Gemini do CorrerIA para a lista da Fala para texto, ou "" sem ele. Quem chama confere antes a opção
    CorrerIA do app (desligada: arq None)."""
    c = ler(arq) if arq else None
    return c["fala"]["nome"] if c and c.get("fala") else ""


def transcrever(arq, chave, app, pcm, timeout=TEMPO, log=None):
    """Falar pelo Gemini do CorrerIA: o áudio (PCM cru de 16 kHz, 16 bits, mono) em texto -> {texto, modelo, uso}, com o
    texto "" quando ele não entendeu nada. Os erros são os do gerar()."""
    c = ler(arq) if arq else None
    if not c or not c.get("fala"):
        raise Erro("gone", saiu(GEMINI))
    out = _pedir(c, c["fala"]["rota"], {"audio": base64.b64encode(bytes(pcm)).decode("ascii")}, chave, app, timeout, log, "O Gemini")
    if not isinstance(out.get("texto"), str):
        raise Erro("formato", _FORMATO.format("O Gemini"))
    return {"texto": out["texto"].strip(), "modelo": out["modelo"] if isinstance(out.get("modelo"), str) else "", "uso": _uso(out.get("uso"))}


def _pedir(c, rota, corpo, chave, app, timeout, log, quem="A IA"):
    """POST <url><rota> (o ip_url só quando o url não atende; num tempo esgotado, não: o CorrerIA pode já estar gerando) ->
    o que veio com o 200, um dicionário. O log diz o status e o erro do CorrerIA, nunca a chave."""
    dados = json.dumps(corpo, ensure_ascii=False).encode("utf-8")
    cab = {"Authorization": "Bearer " + str(chave or ""), "X-App": str(app), "Content-Type": "application/json"}
    status, resp, depois, falha = None, b"", None, None
    for base in dict.fromkeys(b for b in (c["url"], c["ip_url"]) if b):
        try:
            with _SEM_PROXY.open(urllib.request.Request(base + rota, data=dados, method="POST", headers=cab), timeout=timeout) as r:
                status, resp = r.status, r.read()
            break
        except urllib.error.HTTPError as e:
            status, depois = e.code, e.headers.get("Retry-After")
            try:
                resp = e.read()
            except (http.client.HTTPException, OSError):
                resp = b""  # a explicação veio cortada: fica só o código
            break
        except (urllib.error.URLError, http.client.HTTPException, OSError) as e:
            falha = e
            if _tempo_esgotado(e) or isinstance(e, http.client.IncompleteRead):
                break  # já foi pedido (ou respondido, e a resposta veio cortada): pelo outro endereço, não
    if status is None:
        if log:
            log(f"CorrerIA: a central não respondeu ({falha})")
        raise Erro("central_fora", _FORA.format(quem))
    try:
        out = json.loads(resp.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        out = None
    out = out if isinstance(out, dict) else {}
    if status == 200:
        return out
    erro = re.sub(r"[.!]+$", "", " ".join(out["erro"].split()))[:200] if isinstance(out.get("erro"), str) else ""
    if log:
        log(f"CorrerIA: a central respondeu {status}" + (f" ({erro})" if erro else ""))
    if status == 429:
        quando = espera_texto(out["espera"] if out.get("espera") is not None else depois)
        raise Erro("cota", f"O limite do dia no CorrerIA acabou. Tente de novo {'em ' + quando if quando else 'mais tarde'}.")
    if status in (401, 403):
        raise Erro("central_negou", NEGOU)
    if status == 400:
        raise Erro("central_recusou", f"O CorrerIA recusou o pedido{': ' + erro if erro else ''}.")
    raise Erro("central_fora", _FORA.format(quem))
