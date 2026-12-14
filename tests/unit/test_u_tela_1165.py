"""1.165.0: ajustes de tela, relatório com consumíveis e chaves padrão, consumíveis (substituir na linha, duração flexível,
tirar da lista/reposição no EconomIA, retrair tudo no Substituir), etiqueta na largura toda e divisória de campos fixos."""
import os
import re
import sys
import unittest
import zlib
from unittest.mock import patch

APP = os.path.join(os.path.dirname(__file__), "..", "..", "inventario", "app")
WEB = os.path.join(APP, "web")
if APP not in sys.path:
    sys.path.insert(0, APP)

import relatorio  # noqa: E402
import server  # noqa: E402


def ler(nome):
    with open(os.path.join(WEB, nome), encoding="utf-8") as f:
        return f.read()


class Tela1165(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js, cls.css = ler("app.js"), ler("style.css")

    def test_etiqueta_expande_na_largura(self):
        bloco = self.css[self.css.index(".tag {"):self.css.index(".tag::before")]
        self.assertNotIn("max-width: 520px", bloco)
        self.assertIn("width: 100%", bloco)

    def test_relatorio_chaves_padrao_e_consumiveis(self):
        rep = self.js[self.js.index("function viewReport()"):self.js.index("// -- cômodos")]
        self.assertIn('class="btn rep-sw', rep)
        self.assertIn('<span class="switch"><input type="checkbox" role="switch"', rep)
        self.assertIn("Mostrar consumíveis", rep)
        self.assertIn('"rep-cons"', self.js)
        self.assertIn('k === "rep-cons"', self.js)
        self.assertIn('q.set("consumiveis", "1")', self.js)

    def test_consumiveis_substituir_na_linha_e_periodo_flexivel(self):
        row = self.js[self.js.index("if (cons) {"):self.js.index("const acts = it.sale")]
        self.assertIn('bt("item-substituir", "swap", "Substituir"', row)
        self.assertIn('class="iv-btn" data-act="linha-dur"', row)
        dur = self.js[self.js.index("function openLinhaDur(id)"):self.js.index("const durToques")]
        for salto in ('data-dur="-30"', 'data-dur="-7"', 'data-dur="7"', 'data-dur="30"', "data-dur-set", "data-dur-form", "data-dur-ok", 'data-dur-modo="falta"', 'data-dur-modo="data"', "data-dur-cal"):
            self.assertIn(salto, dur)
        self.assertNotIn("data-dur-subst", dur)

    def test_compras_economia_tirar_lista_e_reposicao(self):
        comp = self.js[self.js.index("function comprasHtml(it)"):self.js.index("function paintCompras(it)")]
        self.assertIn('data-acao="tirar_lista"', comp)
        self.assertIn("Tirar da lista", comp)
        self.assertIn('data-acao="tirar_repor"', comp)
        self.assertIn("Tirar reposição", comp)

    def test_substituir_retrair_tudo_e_divisoria_fixa(self):
        self.assertIn(":scope > .imp-tiles", self.js)
        self.assertIn("function linhasFixas(root)", self.js)
        self.assertIn(".dlg-b .form > .fixo-fim", self.css)


class RelatorioConsumiveis(unittest.TestCase):
    def test_dados_e_pdf_com_consumiveis(self):
        rooms = [{"id": "sala", "name": "Sala", "code": "SAL", "order": 0}]
        items = [{"id": "s1", "room": "sala", "seq": 1, "name": "Sofá Ana", "cat": "moveis", "value": 1200, "qty": "1"}]
        cats = {"moveis": "Móveis", "outros": "Outros"}
        cons_room = {"id": "cons", "name": "Consumíveis", "code": "CON", "kind": "consumiveis"}
        cons_items = [
            {"id": "c1", "room": "cons", "seq": 1, "name": "Detergente Beto", "cat": "c-limpeza", "dur": 30},
            {"id": "c2", "room": "cons", "seq": 2, "name": "Filtro de água", "cat": "c-despensa", "dur": 180},
        ]
        cons_cats = {"c-limpeza": "Limpeza", "c-despensa": "Cozinha e despensa", "c-outros": "Outros"}
        d = relatorio.dados(rooms, items, cats, consumiveis=cons_items, cons_room=cons_room, cons_cats=cons_cats)
        self.assertIn(("Consumíveis", "2"), d["numeros"])
        g = next((x for x in d["graficos"] if x["titulo"] == "Consumíveis"), None)
        self.assertIsNone(g, "1.181.0: o Consumíveis por categoria saiu (só contava)")
        sec = next((s for s in d["secoes"] if s.get("cons")), None)
        self.assertIsNotNone(sec)
        self.assertEqual([i["dur"] for i in sec["itens"]], ["1 mês", "6 meses"])
        raw = relatorio.gerar_pdf(d)
        self.assertTrue(raw.startswith(b"%PDF-"))
        txt = b"\n".join(zlib.decompress(m.group(1)) for m in re.finditer(rb"stream\n(.*?)\nendstream", raw, re.S))
        self.assertIn(b"Total dos consum", txt)
        self.assertIn(b"Detergente Beto", txt)

    def test_economia_fazer_aceita_tirar(self):
        class FakeHandler:
            def __init__(self, body):
                self._body = body
                self.sent = None

            def read_body(self):
                return self._body

            def send_json(self, obj):
                self.sent = obj

        fake_item = {"id": "c1", "name": "Detergente Beto", "dur": 30}
        with patch.object(server, "economia_consumivel", return_value=fake_item), \
             patch.object(server, "economia_pedir", return_value={"item": "Detergente Beto", "na_lista": False, "vezes": 0, "compras": [], "reposicao": None, "listas": [], "texto": "ok"}) as pedir:
            for acao in ("tirar_lista", "tirar_repor"):
                h = FakeHandler({"item": "c1", "acao": acao})
                server.r_economia_fazer(h, {})
                self.assertEqual(pedir.call_args[0][2]["acao"], acao)
                self.assertFalse(h.sent["compras"]["na_lista"])
            with self.assertRaises(server.ApiError):
                server.r_economia_fazer(FakeHandler({"item": "c1", "acao": "invalida"}), {})


if __name__ == "__main__":
    unittest.main()
