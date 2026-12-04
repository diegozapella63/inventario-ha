"""InventarIA 1.147.0 (o dono: "quero que a tela inteira se adeque a tela do notebook, igual o correria faz"; "os outros ficam presos e sobram os lados"): no computador, a tela na largura toda ao lado da barra lateral, como a Conversa do
CorrerIA; nada de largura máxima.
"""
import re
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
RAIZ = RAIZ.parent
CSS = re.sub(r"\s+", " ", (RAIZ / "inventario/app/web/style.css").read_text(encoding="utf-8"))


class LarguraToda(unittest.TestCase):
    def test_a_tela_na_largura_toda(self):
        self.assertIn("@media (min-width: 1000px) { .view, .topbar { max-width: none; } }", CSS)

    def test_o_sobre_na_largura_toda(self):
        """1.147.1 (o dono: "deve ocupar a tela inteira, em todos os apps"): o Sobre sem os 760 px no computador."""
        self.assertIn("@media (min-width: 1000px) { .about { max-width: none; } }", CSS)

    def test_os_botoes_do_alto_com_a_mesma_altura(self):
        """1.147.1 (o dono: "os botoes tem tamanhos diferentes (altura diferente)"): 50 px, a mesma letra."""
        i = CSS.rindex("@media (min-width: 1000px) { .mh-row .top-acts > .mic-top, .mh-row .top-acts > .chat-top { height: 50px; min-width: 50px; font-size: 14px; font-weight: 600; line-height: 1; }")
        self.assertNotRegex(CSS[i:], r"\.top-acts > \.(mic|chat)-top[^{]*\{[^}]*height: 4\d")


if __name__ == "__main__":
    unittest.main()
