"""1.140.2 (o dono: "pode fazer todos aqui"; o achado da cobertura): o tecladoCalmo tirava o foco que o navegador põe sozinho
num campo, e esse blur contava como «a pessoa saiu de um campo», abrindo por 1 s o foco do app (o teclado no celular).
O comportamento tem o teste no tests/teclado.test.mjs dos apps em Lit (o mesmo código); aqui, a linha do focusout."""
import os
import unittest

ARQ = os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..', '..', 'inventario', 'app', 'web', 'app.js'])


class TecladoCalmo(unittest.TestCase):
    def test_o_foco_que_o_navegador_pos_e_saiu_nao_abre_o_prazo_de_1_s(self):
        with open(ARQ, encoding="utf-8") as f:
            s = f.read()
        self.assertIn("if (t === escrevendo) saiu = Date.now(); escrevendo = null;", s)
        self.assertNotIn("escrevendo = null; saiu = Date.now();", s, "a saída de qualquer campo abria o prazo")


if __name__ == "__main__":
    unittest.main()
