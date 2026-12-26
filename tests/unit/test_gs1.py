"""O código novo das embalagens (gs1.js, igual no InventarIA e no EconomIA): os casos ficam no gs1.test.mjs, ao lado, rodado pelo Node."""
import os
import shutil
import subprocess
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))


@unittest.skipUnless(shutil.which("node"), "sem o Node")
class Gs1(unittest.TestCase):
    def test_gs1_pelo_node(self):
        r = subprocess.run(["node", "--test", os.path.join(AQUI, "gs1.test.mjs")],
                           capture_output=True, text=True, encoding="utf-8", timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
