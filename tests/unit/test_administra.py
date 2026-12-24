"""administra.py (igual nos cinco apps em Python): só quem administra o Home Assistant importa, restaura e apaga tudo."""
import pathlib
import sys
import unittest

RAIZ = pathlib.Path(__file__).resolve().parents[2]
APP = next(p.parent for p in RAIZ.glob("*/app/administra.py"))
sys.path.insert(0, str(APP))
import administra as A  # noqa: E402

CASA = [{"id": "u-ana", "is_owner": True, "group_ids": ["system-admin"]},
        {"id": "u-carla", "is_owner": False, "group_ids": ["system-admin"]},
        {"id": "u-beto", "is_owner": False, "group_ids": ["system-users"]},
        {"id": "u-davi"}, "lixo"]


class SoQuemAdministra(unittest.TestCase):
    def setUp(self):
        self.pedidos = []

    def ws(self, comando):
        self.pedidos.append(comando)
        return CASA

    def caiu(self, comando):
        raise OSError("caiu")

    def test_o_dono_e_os_administradores_podem_e_os_outros_nao(self):
        self.assertIs(A.administra(self.ws, "u-ana"), True)
        self.assertIs(A.administra(self.ws, "u-carla"), True)
        self.assertIs(A.administra(self.ws, "u-beto"), False)
        self.assertIs(A.administra(self.ws, "u-davi"), False)
        self.assertIs(A.administra(self.ws, "u-que-saiu"), False)
        self.assertEqual(self.pedidos[0], {"type": "config/auth/list"})

    def test_sem_ninguem_identificado_so_no_modo_de_desenvolvimento(self):
        self.assertIs(A.administra(self.ws, ""), False)
        self.assertIs(A.administra(self.ws, None, dev=True), True)
        self.assertEqual(self.pedidos, [])
        self.assertIs(A.administra(self.ws, "u-beto", dev=True), False)

    def test_sem_a_resposta_ninguem_apaga_na_duvida(self):
        self.assertIsNone(A.administra(self.caiu, "u-ana"))
        self.assertIsNone(A.administra(lambda c: None, "u-ana"))
        self.assertEqual(A.recusa(self.caiu, "u-ana", "zerar"), (503, A.NAO_SEI))

    def test_a_recusa_diz_o_que_so_quem_administra_faz(self):
        self.assertIsNone(A.recusa(self.ws, "u-ana", "zerar"))
        for acao, frase in (("importar", "Só quem administra o Home Assistant importa dados."),
                            ("restaurar", "Só quem administra o Home Assistant restaura uma cópia."),
                            ("zerar", "Só quem administra o Home Assistant apaga tudo.")):
            self.assertEqual(A.recusa(self.ws, "u-beto", acao), (403, frase))


if __name__ == "__main__":
    unittest.main()
