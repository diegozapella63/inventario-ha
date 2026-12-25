"""1.171.1, dois pedidos do dono no Relatório:

- com os prints do Relatório do ResolvIA e do CorrerIA: "veja o relatório do correria os campos se expandem na largura, já o
  resolvia, memoria, inventaria não, faz igual do correria que ficou top": as chaves e o Baixar PDF num cartão, na largura
  toda dele, sem o limite de 280 px;
- "não faz o mostrar fotos ficar oculto no inventaria, faz ele só ficar somente leitura": sem os itens e sem os
  consumíveis, o Mostrar fotos fica à vista, com a escolha guardada, e não muda."""
import os
import unittest

WEB = os.path.join(os.path.dirname(__file__), "..", "..", "inventario", "app", "web")


def ler(nome):
    with open(os.path.join(WEB, nome), encoding="utf-8") as f:
        return f.read()


class RelatorioNaLargura(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js, cls.css = ler("app.js"), ler("style.css")
        cls.rep = cls.js[cls.js.index("function viewReport()"):cls.js.index("// -- cômodos")]

    def test_num_cartao_sem_o_limite(self):
        # 1.217.6: o cartão é o do Filtros (o .alto-lista das listas), com as chaves; embaixo, fora dele, o Baixar PDF
        regra = lambda s: self.css[self.css.index("\n" + s + " {"):].split("}")[0]  # noqa: E731
        self.assertIn("background: var(--surface); border: 1px solid var(--line)", regra(".alto-lista"))
        for s in (".rep-tools", ".rep-fil", ".alto-lista"):
            self.assertNotIn("max-width", regra(s), s)
        self.assertIn("grid-template-columns: repeat(var(--n, 2), minmax(0, 1fr))", regra(".rep-fil"))
        self.assertLess(self.rep.index('<div class="rep-tools no-print">'), self.rep.index('<div class="alto-lista"><button type="button" class="filtros-h" id="rep-filtros-h"'))
        fil = self.rep[self.rep.index('swBtn("rep-fotos"'):]
        self.assertLess(fil.index("</div></div>\n"), fil.index('<a class="btn primary rep-pdf"'), "depois do cartão")
        # 1.215.0: até 1199 px, duas em cada linha; no celular, uma embaixo da outra (a chave com 50 × 30, com o ícone)
        self.assertIn("@media (max-width: 1199px) {\n  .rep-fil { grid-template-columns: repeat(2, minmax(0, 1fr)); }", self.css)
        self.assertIn("@media (max-width: 480px) { .rep-fil { grid-template-columns: minmax(0, 1fr); } }", self.css)
        self.assertNotIn(".rep-sw .switch {", self.css, "a chave do Relatório é a das Configurações")

    def test_mostrar_fotos_so_de_leitura(self):
        self.assertIn('swBtn("rep-fotos", "rep-photos", "image", "Mostrar fotos", withItems || withCons ? withPhotos : LS.get("reportPhotos", true), semFotos)', self.rep)
        self.assertNotIn('withItems || withCons ? swBtn("rep-fotos"', self.rep)
        self.assertIn('${leitura ? " disabled" : ""}', self.rep)
        self.assertIn('aria-disabled="true" title=', self.rep)
        self.assertIn("const nTools = 3 + (nc ? 1 : 0);", self.rep)
        self.assertIn(".rep-sw.so-leitura { opacity: .55; cursor: default; }", self.css)


if __name__ == "__main__":
    unittest.main()
