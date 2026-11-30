"""InventarIA 1.136.1 (o dono: "esses scrolls dos apps são muito feios, não tem como melhorar?"; o PADROES.md, «Rolagem fina»).

No computador (o mouse), a rolagem fina, sem as setas, na cor do texto bem clara e sem mudar ao passar o mouse; no
celular, a do aparelho. Nenhum scrollbar-width fino fora do @supports: no Chrome 121 ou mais novo, ele passa por cima do
::-webkit-scrollbar e as setas voltam.
"""
import re
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
ARQUIVOS = ['inventario/app/web/style.css']
SUPPORTS = re.compile(r"@supports not selector\(::-webkit-scrollbar\)\s*\{\s*\*\s*\{[^}]*\}\s*\}")


class TestRolagem(unittest.TestCase):
    def test_a_rolagem_fina(self):
        for arq in ARQUIVOS:
            css = (RAIZ / arq).read_text(encoding="utf-8")
            with self.subTest(arq=arq):
                self.assertRegex(css, r"@media \(hover: ?hover\) and \(pointer: ?fine\)")
                self.assertRegex(css, r"\*::-webkit-scrollbar\s*\{\s*width:\s*10px;\s*height:\s*10px")
                self.assertRegex(css, r"\*::-webkit-scrollbar-thumb\s*\{[^}]*color-mix\(in srgb,\s*currentColor 22%")
                self.assertRegex(css, r"\*::-webkit-scrollbar-button\s*\{\s*display:\s*none")
                self.assertRegex(css, SUPPORTS)
                self.assertNotRegex(css, r"::-webkit-scrollbar-thumb:hover")

    def test_nenhum_scrollbar_width_fino_fora_do_supports(self):
        for arq in ARQUIVOS:
            fora = SUPPORTS.sub("", (RAIZ / arq).read_text(encoding="utf-8"))
            with self.subTest(arq=arq):
                self.assertNotRegex(fora, r"scrollbar-width:\s*(thin|auto)")
                self.assertNotRegex(fora, r"scrollbar-color:")


if __name__ == "__main__":
    unittest.main()
