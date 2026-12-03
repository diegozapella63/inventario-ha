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


if __name__ == "__main__":
    unittest.main()
