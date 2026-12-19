"""As cores das pessoas e dos pets da casa: o mesmo arquivo no InventarIA, no OdisseIA, no GerencIA, no EconomIA e no
CorrerIA (o grupo no tools/iguais.py; ao mudar, copie para os outros). Só biblioteca padrão do Python.

A CronologIA grava no share/cronologia/integracao.json o campo `pessoas`: [{nome, pet, cor}], todas as pessoas e os pets
da casa, cada um com uma das 12 cores da paleta da família. Os outros apps leem por aqui e pintam o botão da pessoa (o
pontinho e, marcado, o fundo clarinho na cor). A pessoa é achada pelo nome: primeiro o nome inteiro, sem acento nem
maiúsculas; senão, o primeiro nome, quando só uma pessoa da lista tem esse primeiro nome. Sem o arquivo, sem o campo ou
sem a pessoa, nenhuma cor (o botão fica como os outros).
"""
from __future__ import annotations

import json
import os
import unicodedata

# a paleta da família, na ordem (igual em todos os apps)
CORES = ("vermelho", "coral", "laranja", "ouro", "verde", "menta", "turquesa", "azul", "indigo", "lilas", "rosa", "grafite")

_lido = {"arq": None, "mtime": None, "pessoas": []}


def dobra(s) -> str:
    """O nome sem acento, em minúsculas e com um espaço só entre as palavras."""
    t = unicodedata.normalize("NFD", str(s or ""))
    return " ".join("".join(c for c in t if not unicodedata.combining(c)).lower().split())


def ler(arq: str) -> list[dict]:
    """As pessoas e os pets da CronologIA, [{nome, pet, cor}] (lido de novo quando o arquivo muda); [] sem o arquivo, de
    outro app ou sem o campo. Só entram os que têm nome e uma cor da paleta."""
    try:
        st = os.stat(arq)
    except (OSError, TypeError, ValueError):
        return []
    mt = (st.st_mtime_ns, st.st_size)  # a hora e o tamanho: gravado de novo no mesmo instante, o tamanho quase sempre muda
    if _lido["arq"] == arq and _lido["mtime"] == mt:
        return [dict(p) for p in _lido["pessoas"]]
    try:
        with open(arq, encoding="utf-8") as f:
            info = json.load(f)
    except (OSError, ValueError):
        info = None
    out = []
    if isinstance(info, dict) and info.get("app") in ("cronologia", "CronologIA") and isinstance(info.get("pessoas"), list):
        for p in info["pessoas"][:300]:
            nome = " ".join(p["nome"].split())[:80] if isinstance(p, dict) and isinstance(p.get("nome"), str) else ""
            if nome and p.get("cor") in CORES:
                out.append({"nome": nome, "pet": p.get("pet") is True, "cor": p["cor"]})
    _lido.update(arq=arq, mtime=mt, pessoas=out)
    return [dict(p) for p in out]


def cor_de(nome, pessoas: list[dict]) -> str:
    """A cor da pessoa com esse nome: o nome inteiro (sem acento nem maiúsculas) ou, senão, o primeiro nome quando só uma
    pessoa da lista o tem. "" sem ninguém."""
    n = dobra(nome)
    if not n:
        return ""
    for p in pessoas:
        if dobra(p.get("nome")) == n:
            return p.get("cor") if p.get("cor") in CORES else ""
    primeiro = n.split()[0]
    achou = [p for p in pessoas if dobra(p.get("nome")).split()[:1] == [primeiro]]
    return achou[0].get("cor") if len(achou) == 1 and achou[0].get("cor") in CORES else ""


def cores_de(nomes, pessoas: list[dict]) -> dict:
    """{nome: cor} de cada nome que tem cor (os sem cor ficam de fora)."""
    out = {}
    for nome in nomes or []:
        c = cor_de(nome, pessoas)
        if c:
            out[str(nome)] = c
    return out
