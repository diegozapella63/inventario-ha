"""1.157.2, achados dos testes de tela do GitHub: o Relatório com um título h1 só (desde a 1.155.0 a tela tem o .page-title
no alto, e o cabeçalho do relatório também era h1) e, no celular, o nome dos quadros do Resumo do Agora em duas linhas em
vez de cortar («Itens da casa», com a fonte do GitHub). O app.js e o style.css lidos como texto."""
import os
import re
import unittest

WEB = os.path.join(os.path.dirname(__file__), "..", "..", "inventario", "app", "web")


def ler(nome):
    with open(os.path.join(WEB, nome), encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n")


class Tela11572(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js, cls.css = ler("app.js"), ler("style.css")

    def test_o_relatorio_com_um_h1_so(self):
        self.assertIn('<h2 class="rtit">Relatório</h2>', self.js)  # 1.189.1 (o dono: «Relatório de inventário chama somente de Relatório»)
        self.assertNotRegex(self.js, r"<h1>Relatório</h1>")
        self.assertNotIn("Relatório do inventário", self.js, "o mesmo nome em todo lugar")
        self.assertRegex(self.css, r"\.report \.rtit \{ margin: 4px 0; font: 700 30px/1\.05 var\(--font-c\); \}", "a mesma letra de antes")
        self.assertNotIn(".report h1 {", self.css)

    def test_os_quadros_do_resumo_no_celular_quebram_o_nome(self):
        # 1.216.0: pela largura do Resumo (no computador ele também fica estreito, ao lado da etiqueta), e as linhas dos três
        # quadros na mesma altura (o subgrid)
        self.assertIn(".home-resumo { container: resumo / inline-size; }", self.css)
        m = re.search(r"@container resumo \(max-width: 400px\) \{ a\.tipo \{[^}]*\} a\.tipo b \{ ([^}]*) \} \}", self.css)
        self.assertTrue(m, "a regra dos quadros no Resumo estreito")
        for parte in ("white-space: normal", "overflow-wrap: anywhere"):
            self.assertIn(parte, m.group(1))
        self.assertRegex(self.css, r"a\.tipo \{[^}]*grid-template-rows: subgrid; grid-row: span 5;")


if __name__ == "__main__":
    unittest.main()
