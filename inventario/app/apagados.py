"""1.224.0 (IN-R42): os Apagados de Mais › Configurações › Dados: o que a pessoa apagou nos últimos 30 dias, inteiro, para o
Trazer de volta: os itens da casa, os bens, os consumíveis, os vendidos e os cômodos. Como o guardados.js do ResolvIA: em
/data/apagados.json, com permissão 600, no máximo 300; não vai no Exportar nem no backup da pasta share (o do Home Assistant
leva). Um erro ao ler ou gravar só vai para o registro: nunca segura nem derruba o pedido de apagar.

Cada um: {id, em (segundos), tipo, comodo (o nome de onde saiu), area (bens, consumiveis ou nada), dado (o registro do
inventario.json como estava)} e, no que saiu pelo Juntar, junto: true. As fotos e os anexos dele esperam no disco o mesmo
tempo (fotos_varrer e anexos_varrer, no server.py)."""
from __future__ import annotations

import copy
import json
import logging
import secrets
import threading
import time

GUARDA = 30 * 86400
MAX = 300
TIPOS = ("item", "vendido", "comodo")
log = logging.getLogger("inventario")


def _serve(x) -> bool:
    return (isinstance(x, dict) and isinstance(x.get("id"), str) and isinstance(x.get("em"), (int, float)) and not isinstance(x["em"], bool)
            and x.get("tipo") in TIPOS and isinstance(x.get("dado"), dict) and bool(x["dado"].get("id")) and bool(x["dado"].get("name")))


class Apagados:
    """ler(caminho, padrão) e gravar(caminho, valor): o read_json e o write_json_atomic do server.py."""

    def __init__(self, arq, ler, gravar):
        self.arq, self.ler, self.gravar = arq, ler, gravar
        self.lock = threading.RLock()
        self.itens: list[dict] = []  # o mais novo primeiro

    def abrir(self) -> None:
        with self.lock:
            try:
                lido = self.ler(self.arq, {})
            except (ValueError, OSError) as e:
                log.warning("Apagados: não consegui ler o %s: %s. A lista recomeça.", self.arq, e)
                lido = {}
            lista = lido.get("itens") if isinstance(lido, dict) else None
            agora = time.time()  # o relógio que andou para trás não guarda ninguém para sempre
            self.itens = [dict(x, em=min(x["em"], agora)) for x in (lista if isinstance(lista, list) else []) if _serve(x)]

    def _grava(self) -> None:
        try:
            self.gravar(self.arq, {"versao": 1, "itens": self.itens})
        except OSError as e:
            log.warning("Apagados: não consegui gravar o %s: %s", self.arq, e)

    def _ficam(self, ficam) -> None:
        if len(ficam) != len(self.itens):
            self.itens = ficam
            self._grava()

    # ------------------------------------------------------------ entra e sai
    def apagou(self, tipo: str, dados: list[dict], onde, junto: bool = False) -> None:
        """Os que saíram agora; onde(dado): o cômodo dele (ou None)."""
        if not dados:
            return
        em, novos = int(time.time()), []
        for d in dados:
            room = onde(d) or {}
            novos.append({"id": secrets.token_hex(6), "em": em, "tipo": tipo, "comodo": room.get("name") or "",
                          **({"area": room["kind"]} if room.get("kind") else {}), **({"junto": True} if junto else {}), "dado": copy.deepcopy(d)})
        with self.lock:
            self.itens = (novos + self.itens)[:MAX]
            self._grava()

    def voltou(self, dados) -> None:
        """Os que estão de novo no inventário (Desfazer, restaurar, importar) saem daqui: o mesmo id, nascido na mesma hora."""
        chaves = {(d.get("id"), d.get("createdAt")) for d in dados}
        with self.lock:
            self._ficam([x for x in self.itens if (x["dado"].get("id"), x["dado"].get("createdAt")) not in chaves])

    def tira(self, aid: str) -> None:
        with self.lock:
            self._ficam([x for x in self.itens if x["id"] != aid])

    def limpa(self, agora: float | None = None) -> None:
        """Os que fizeram 30 dias saem do arquivo."""
        with self.lock:
            self._ficam(self.fora(agora))

    def zerar(self) -> None:
        """Começar do zero."""
        with self.lock:
            self._ficam([])

    # ------------------------------------------------------------ consultas
    def fora(self, agora: float | None = None) -> list[dict]:
        """Os dos últimos 30 dias."""
        limite = (time.time() if agora is None else agora) - GUARDA
        with self.lock:
            return [x for x in self.itens if x["em"] > limite]

    def pega(self, aid) -> dict | None:
        return next((x for x in self.fora() if x["id"] == aid), None)

    def tem(self, iid) -> bool:
        """Um item com esse id está aqui: o que o app guarda pelo id (os recursos, o parecer, o preço) espera com ele."""
        return any(x["tipo"] == "item" and x["dado"]["id"] == iid for x in self.fora())

    def anexos(self, agora: float | None = None) -> set:
        """Os arquivos dos anexos de quem está aqui."""
        return {a["file"] for x in self.fora(agora) for a in x["dado"].get("anexos") or [] if isinstance(a, dict) and isinstance(a.get("file"), str)}

    def fotos(self, padrao) -> dict:
        """{foto: quando saiu}, também dos que já fizeram 30 dias; padrao: o da foto num .json (FOTO_NO_JSON)."""
        out: dict = {}
        with self.lock:
            for x in self.itens:
                for f in padrao.findall(json.dumps(x["dado"], ensure_ascii=False)):
                    out[f] = max(out.get(f, 0), int(x["em"]))
        return out
