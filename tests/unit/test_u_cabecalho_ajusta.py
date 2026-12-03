"""1.146.0 (o dono: "deixar o cabeçalho dos outros apps igual do correria, onde ele se adequa ao tamanho da tela, do zoom"):
no computador, o alto é uma grade como o do CorrerIA: o Olá e o título à esquerda, os botões à direita, que quebram a
linha e, sem lugar para os nomes (a janela estreita, o zoom), ficam só com o ícone. A coluna dos botões guarda o lugar
deles só com o ícone, e um título comprido quebra em vez de ficar embaixo deles. No celular, a caixa não existe.
"""
import os
import re
import unittest

WEB = os.path.join(os.path.dirname(__file__), "..", "..", "inventario", "app", "web")


def ler(nome):
    with open(os.path.join(WEB, nome), encoding="utf-8") as f:
        return re.sub(r"\s+", " ", f.read())


class CabecalhoAjusta(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js, cls.css = ler("app.js"), ler("style.css")

    def test_os_botoes_numa_caixa(self):
        self.assertEqual(self.js.count('<div class="top-acts">'), 1)
        self.assertIn(".mh-row > .top-acts { display: contents; }", self.css)

    def test_a_grade_com_o_minimo_dos_botoes(self):
        self.assertRegex(self.css, r"\.topbar \{ display: grid; grid-template-columns: minmax\(0, max-content\) minmax\(300px, 1fr\);")
        self.assertIn(".topbar > .mh-row { display: contents; }", self.css)

    def test_os_botoes_quebram_a_linha_e_medem_a_largura(self):
        self.assertRegex(self.css, r"\.topbar \.mh-row > \.top-acts \{ grid-column: 2; grid-row: 1 / span 3;[^}]*flex-wrap: wrap; justify-content: flex-end;[^}]*min-width: 0; container-type: inline-size; \}")

    def test_sem_lugar_so_o_icone(self):
        self.assertRegex(self.css, r"@container \(max-width: 420px\) \{[^@]*\.mh-row \.top-acts \.cat-lbl \{ display: none; \}")
        self.assertRegex(self.js, r'aria-label="Catalogar itens com IA" title="Catalogar itens com IA">\$\{ic\("scan"\)\}<span class="cat-lbl">Catalogar itens com IA</span>')


if __name__ == "__main__":
    unittest.main()
