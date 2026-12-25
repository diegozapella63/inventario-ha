"""1.187.0: Gráficos › Ordem dos cartões pelo HTTP: o /api/data leva a ordem e os escondidos (de início, vazios: a ordem de
sempre, todos à vista), o PUT /api/settings grava (os mesmos em todo aparelho) e tira o que não é cartão; um pedido ruim é 400.
1.223.0: a do Relatório, que o Baixar PDF segue."""
import unittest

from _boot import ServerCase
from test_relatorio_itens import textos


class OrdemDosCartoes(ServerCase):
    def ajustes(self):
        s = self.app.data()["settings"]
        return s["graficos_ordem"], s["graficos_ocultos"]

    def test_de_inicio_a_ordem_de_sempre(self):
        self.assertEqual(self.fresh().data()["settings"]["graficos_ordem"], [])
        self.assertEqual(self.fresh().data()["settings"]["graficos_ocultos"], [])

    def test_gravar_e_ler_de_novo(self):
        self.app.ok("PUT", "api/settings", {"graficos_ordem": ["valor", "x", "kpis", "valor"], "graficos_ocultos": ["valiosos", "gostos", "y"]})
        self.assertEqual(self.ajustes(), (["valor", "kpis"], ["valiosos"]), "os mesmos noutro aparelho, sem o que não é cartão (1.190.0: nem o gostos)")
        self.app.ok("PUT", "api/settings", {"graficos_ordem": []})
        self.assertEqual(self.ajustes(), ([], ["valiosos"]), "a ordem de sempre não muda os escondidos")
        self.app.ok("PUT", "api/settings", {"graficos_ocultos": []})
        self.assertEqual(self.ajustes(), ([], []))

    def test_pedido_ruim(self):
        for ruim in ({"graficos_ordem": "valor"}, {"graficos_ocultos": {"valor": True}}):
            st, _, out = self.app.request("PUT", "api/settings", ruim)
            self.assertEqual((st, out.get("error")), (400, "Pedido inválido."), ruim)

    def test_o_pdf_segue_a_ordem_do_relatorio(self):
        app = self.fresh()
        pdf = lambda: textos(app.get("api/relatorio.pdf?fotos=0&itens=1")[2])  # noqa: E731
        numeros, sala, valor = "(Patrim\xf4nio) Tj", "(SAL-001) Tj", "(Onde est\xe1 o valor) Tj"
        t = pdf()
        self.assertLess(t.index(numeros), t.index(valor))
        self.assertLess(t.index(valor), t.index(sala))
        app.ok("PUT", "api/settings", {"relatorio_ordem": ["comodos", "kpis"], "relatorio_ocultos": ["valor", "y"]})
        s = app.data()["settings"]
        self.assertEqual((s["relatorio_ordem"], s["relatorio_ocultos"], s["graficos_ordem"], s["agora_ocultos"]), (["comodos", "kpis"], ["valor"], [], []))
        t = pdf()
        self.assertLess(t.index(sala), t.index(numeros))
        self.assertNotIn(valor, t, "o escondido não sai no PDF")
        app.ok("PUT", "api/settings", {"relatorio_ocultos": ["kpis", "acaba", "garantias", "valiosos", "deprec", "valor", "comodos", "bens", "cons"]})
        self.assertIn("(Todos os cart\xf5es est\xe3o escondidos. Mostre algum em Ordem dos cart\xf5es.) Tj", pdf())


if __name__ == "__main__":
    unittest.main()
