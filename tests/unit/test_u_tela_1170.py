"""1.170.0 (o dono, na tela Itens: "botão de por a venda igual o bens ja faz"): a tela Itens desenha as linhas com os
botões da venda (o `acoes` do itemRow), também depois de uma seleção; o Buscar continua só com os links. O app.js lido
como texto."""
import os
import unittest

WEB = os.path.join(os.path.dirname(__file__), "..", "..", "inventario", "app", "web")


def ler(nome):
    with open(os.path.join(WEB, nome), encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n")


class Tela1170(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = ler("app.js")

    def test_a_tela_itens_com_os_botoes_da_venda(self):
        self.assertIn("function resultsHtml(q, itens = false) {", self.js)
        self.assertIn("${lista((it) => itemRow(it, { toks, acoes: itens, editar: true }))}${more}", self.js, "1.172.0: com o lápis")
        self.assertIn("${resultsHtml(q, itens)}</div>", self.js, "o viewSearch passa se é a tela Itens")
        self.assertIn('el.innerHTML = resultsHtml(base.q, base.name === "itens");', self.js, "e o selRender, ao sair da seleção")

    def test_os_botoes_da_venda_na_linha(self):
        self.assertIn('bt("venda-por", "tag", "Pôr à venda", " ia-venda")', self.js)
        self.assertIn('bt("venda-tirar", "close", "Tirar da venda"', self.js)


if __name__ == "__main__":
    unittest.main()
