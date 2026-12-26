"""1.142.0: o app.js e o style.css lidos como texto.

- Os grupos são cartões (o dono: "colocar borda que tá sem na parte de consumíveis"; "nos consumíveis, nos bens, cômodos,
  itens dos cômodos"): o .zone com o fundo, a borda e os cantos dos cartões.
- A borda no foco (o dono: "quando clico em procurar e ele foca no campo, ele perde a borda"): o campo com o foco fica com a
  borda na cor do app, também no clique (antes, transparente).
- Fotos e IA (o dono: "essa informação da IA deve ficar dentro da sessão fotos"): o quadro da IA dentro do campo das fotos.
- O Selecionar no cômodo e o item à venda pelo CorrerIA (o tipo venda do NOVOS_JANELA).
"""
import os
import re
import unittest

WEB = os.path.join(os.path.dirname(__file__), "..", "..", "inventario", "app", "web")


def ler(nome):
    with open(os.path.join(WEB, nome), encoding="utf-8") as f:
        return f.read()


class Tela1142(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js, cls.css = ler("app.js"), ler("style.css")

    def regra(self, seletor):
        ms = re.findall(r"(?m)^" + re.escape(seletor) + r" \{([^}]*)\}", self.css)
        self.assertTrue(ms, seletor)
        return ms[-1]  # a última vale por cima das de antes

    def test_grupo_e_um_cartao(self):
        z = self.regra(".zone")
        for p in ("background: var(--surface)", "border: 1px solid var(--line)", "border-radius: var(--r-card)"):
            self.assertIn(p, z)
        # a regra nova vem depois da antiga (.zone { margin-top: 30px; }) e vale por cima dela
        self.assertGreater(self.css.index(".zone { margin-top: 14px"), self.css.index(".zone { margin-top: 30px"))
        self.assertIn(".zone > .ilist > li:last-child", self.css, "sem a linha do fim")

    def test_borda_na_cor_do_app_com_o_foco(self):
        self.assertIn("border-color: var(--focus)", self.regra(".input:focus, .select:focus, .textarea:focus"))
        self.assertNotRegex(self.css, r"\.input:focus[^{]*\{[^}]*border-color: transparent", "a borda não some no foco")

    def test_fotos_e_ia_num_campo_so(self):
        ed = self.js[self.js.index('${aiOn() ? "Fotos e IA" : "Fotos"}'):]
        campo = ed[:ed.index("</div>\n")]
        self.assertIn('data-slot="photos"', campo)
        self.assertIn('<div class="aibox" data-slot="ai"></div>', ed[:ed.index("</div>", ed.index('data-slot="ai"') + 30) + 6])

    def test_selecionar_no_comodo(self):
        zonas = self.js[self.js.index("function zonesHtml(id)"):self.js.index("const comodoOpcoes")]
        for s in ('SEL_TELA === "room" && SEL_ROOM === id', 'data-act="sel-start"', 'data-act="sel-all"', 'selBarra(n, plural(n, "item", "itens"), "sel-venda", "tag", "Pôr à venda")', "pick: sel.has(it.id)"):
            self.assertIn(s, zonas)
        self.assertIn('if (base.name === "room") { const z = $("#zones"); if (z) z.innerHTML = zonesHtml(base.id); return; }', self.js)
        self.assertIn('base.name === "room" && (base.id !== SEL_ROOM || base.conferir)', self.js, "outro cômodo (e o Conferir, 1.225.0) tira a seleção")
        self.assertIn("#zones .irow", self.js, "segurar o dedo numa linha do cômodo")

    def test_venda_pelo_correria(self):
        self.assertIn('venda: ["#/vendas", () => itensOn() || bensOn(), () => openVendaEscolher()]', self.js)
        self.assertIn('t === "venda" ? S.items.find((i) => i.sale && !aVenda.has(i.id))', self.js)


if __name__ == "__main__":
    unittest.main()
