"""Os cabeçalhos de segurança das respostas, iguais nos apps em Python (tools/iguais.py confere as cópias).

CABECALHOS vai em toda resposta. A página (text/html) leva também a csp(corpo, ...): só os scripts do próprio app
rodam. Um <script> escrito dentro da página e um onclick="..." entram pelo hash do texto deles, calculado aqui a cada
página; um script que alguém conseguisse pôr na página não tem o hash e não roda.
"""
import base64
import hashlib
import html
import re
from functools import lru_cache

CABECALHOS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "same-origin",
    "Permissions-Policy": "geolocation=(), payment=(), usb=(), camera=(self), microphone=(self)",
    "Cross-Origin-Resource-Policy": "same-origin",
}

# <script> sem src (os de dados, como application/json, não rodam e ficam de fora) e os atributos on...="..."
_SCRIPT = re.compile(rb"<script\b([^>]*)>(.*?)</script\s*>", re.I | re.S)
_SRC = re.compile(rb"\bsrc\s*=", re.I)
_TIPO = re.compile(rb"""\btype\s*=\s*["']?([^"'\s>]+)""", re.I)
_RODA = (b"text/javascript", b"application/javascript", b"module")
_ATRIBUTO = re.compile(rb"""\son[a-z]+\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I)


def _h(texto):
    # O navegador lê a página com as quebras de linha em \n (o \r\n de um arquivo do Windows também)
    texto = texto.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return "'sha256-" + base64.b64encode(hashlib.sha256(texto).digest()).decode() + "'"


@lru_cache(maxsize=8)
def _hashes(corpo):
    scripts, atributos = [], []
    for m in _SCRIPT.finditer(corpo):
        tipo = _TIPO.search(m.group(1))
        if _SRC.search(m.group(1)) or (tipo and tipo.group(1).lower() not in _RODA):
            continue
        h = _h(m.group(2))
        if h not in scripts:
            scripts.append(h)
    for m in _ATRIBUTO.finditer(corpo):
        valor = m.group(1) if m.group(1) is not None else m.group(2)
        h = _h(html.unescape(valor.decode("utf-8", "replace")).encode("utf-8"))
        if h not in atributos:
            atributos.append(h)
    return tuple(scripts), tuple(atributos)


def csp(corpo=b"", img="", connect=""):
    """A Content-Security-Policy da página `corpo` (bytes). `img` e `connect` somam origens (o OdisseIA: https:)."""
    scripts, atributos = _hashes(bytes(corpo or b""))
    script_src = " ".join(["'self'", *scripts, *(("'unsafe-hashes'", *atributos) if atributos else ())])
    return (f"default-src 'self'; script-src {script_src}; style-src 'self' 'unsafe-inline'; "
            f"img-src 'self' blob: data:{(' ' + img) if img else ''}; font-src 'self' data:; media-src 'self' blob:; "
            f"connect-src 'self' blob: data:{(' ' + connect) if connect else ''}; frame-ancestors 'self'; "
            "object-src 'none'; base-uri 'none'; form-action 'self'")
