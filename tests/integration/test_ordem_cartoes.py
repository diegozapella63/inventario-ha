"""1.187.0: Gráficos › Ordem dos cartões pelo HTTP: o /api/data leva a ordem e os escondidos (de início, vazios: a ordem de
sempre, todos à vista), o PUT /api/settings grava (os mesmos em todo aparelho) e tira o que não é cartão; um pedido ruim é 400."""
import unittest

from _boot import ServerCase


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


if __name__ == "__main__":
    unittest.main()
