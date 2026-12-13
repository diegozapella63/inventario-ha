"""1.176.1 (o dono, com o print dos Consumíveis: "Faz o até a data ali ficar com uma linha embaixo para ficar claro que dá para
clicar nele"): a data da linha de um consumível (o .iv-btn, que abre a Duração) sublinhada, na cor dela; o quanto dura não."""
import os
import unittest

WEB = os.path.join(os.path.dirname(__file__), "..", "..", "inventario", "app", "web")


def ler(nome):
    with open(os.path.join(WEB, nome), encoding="utf-8") as f:
        return f.read()


class DataSublinhada(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.css, cls.js = ler("style.css"), ler("app.js")

    def test_a_data_tem_a_linha_embaixo(self):
        regra = self.css[self.css.index(".dur-li > .iv-btn .val { text-decoration"):]
        regra = regra[:regra.index("}")]
        self.assertIn("text-decoration: underline", regra)
        self.assertIn("text-decoration-color: currentColor", regra)  # o vermelho, o amarelo e a cor do mês ficam na linha também
        self.assertIn("text-underline-offset: 4px", regra)

    def test_so_a_data(self):
        self.assertNotIn(".iv-btn .qty { text-decoration", self.css)
        # a data é o botão que abre a Duração
        self.assertIn('class="iv-btn" data-act="linha-dur"', self.js)


if __name__ == "__main__":
    unittest.main()
