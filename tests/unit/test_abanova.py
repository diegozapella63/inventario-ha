"""A tela numa aba nova pelo botão do meio do mouse (abanova.js, igual em todos os apps da família): os casos ficam no
abanova.test.mjs, ao lado, o mesmo dos apps em Node, rodado pelo Node. O dono ("fizemos o recurso de com o clique do
scroll abrir nova janela, não está funcionando"): pela barra lateral do Home Assistant o painel é /<slug>."""
import os
import shutil
import subprocess
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))


@unittest.skipUnless(shutil.which("node"), "sem o Node")
class AbaNova(unittest.TestCase):
    def test_abanova_pelo_node(self):
        r = subprocess.run(["node", "--test", os.path.join(AQUI, "abanova.test.mjs")],
                           capture_output=True, text=True, encoding="utf-8", timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
