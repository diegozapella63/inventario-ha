"""InventarIA 1.186.0 (o dono, com o print do visor de fotos: "esta tela não deveria respeitar o tema claro escuro igual os
outros apps?"; o PADROES.md, «Aparência»: o fundo e os cartões vêm do tema do Home Assistant, os cinzas por color-mix do
cartão e do texto, nunca cor fixa). O visor de fotos (o openViewer) só com as variáveis do tema: nenhuma cor hex nas regras
.viewer do style.css nem no HTML dele no app.js."""
import re
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
CSS = (RAIZ / "inventario/app/web/style.css").read_text(encoding="utf-8")
JS = (RAIZ / "inventario/app/web/app.js").read_text(encoding="utf-8")
HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")


def regras(css):
    """(seletor, corpo) de cada regra, também as de dentro de um @media."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return re.findall(r"([^{}]+)\{([^{}]*)\}", css)


class TestVisorComOTema(unittest.TestCase):
    def test_as_regras_do_visor_sem_cor_fixa(self):
        vis = [(s.strip(), c) for s, c in regras(CSS) if "viewer" in s or ".vside" in s or ".vlist" in s]
        self.assertGreater(len(vis), 10, "as regras do visor")
        for sel, corpo in vis:
            with self.subTest(sel=sel):
                self.assertNotRegex(corpo, HEX)
                self.assertNotRegex(corpo, r"rgba?\(\s*255")
        self.assertRegex(CSS, r"dialog\.viewer \{[^}]*background: var\(--paper\); color: var\(--ink\)", "o fundo da página atrás da foto")
        self.assertRegex(CSS, r"\.viewer \.vside \{ background: var\(--surface\); border-left: 1px solid var\(--line\)", "o painel como um cartão, com a linha de sempre")
        self.assertNotIn(".viewer .btn", [s for s, _ in vis], "os botões como no resto do app")

    def test_o_html_do_visor_sem_cor_fixa(self):
        ini = JS.index("function openViewer(")
        fim = JS.index("const step = (d)", ini)
        self.assertNotRegex(JS[ini:fim], HEX)
        self.assertNotIn('style="', JS[ini:fim])


if __name__ == "__main__":
    unittest.main()
