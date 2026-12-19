"""1.210.0: as cores das pessoas e dos pets (pessoas_cor.py, igual nos apps): o `pessoas` do integracao.json da
CronologIA, lido de novo quando o arquivo muda, e a pessoa achada pelo nome (inteiro, sem acento nem maiúsculas; senão, o
primeiro nome quando só uma pessoa o tem). Dados inventados."""
import json
import os
import tempfile
import time
import unittest

import _boot  # noqa: F401 (o app no caminho)
import pessoas_cor as P

LISTA = [{"nome": "Ana Souza", "pet": False, "cor": "rosa"}, {"nome": "Beto", "pet": False, "cor": "azul"},
         {"nome": "Rex", "pet": True, "cor": "ouro"}, {"nome": "Bia Lima", "pet": False, "cor": "verde"},
         {"nome": "Bia Rocha", "pet": False, "cor": "lilas"}]


class Ler(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.mkdtemp()
        self.arq = os.path.join(self.pasta, "integracao.json")
        P._lido.update(arq=None, mtime=None, pessoas=[])

    def tearDown(self):
        for n in os.listdir(self.pasta):
            os.unlink(os.path.join(self.pasta, n))
        os.rmdir(self.pasta)

    def grava(self, info):
        with open(self.arq, "w", encoding="utf-8") as f:
            json.dump(info, f)
        self.n = getattr(self, "n", 0) + 1  # cada gravação com outra hora: o disco pode guardar a hora em passos
        t = time.time() + self.n * 10
        os.utime(self.arq, (t, t))

    def test_sem_arquivo_nada(self):
        self.assertEqual(P.ler(self.arq), [])
        self.assertEqual(P.ler(None), [])

    def test_le_as_pessoas_e_os_pets(self):
        self.grava({"app": "cronologia", "pessoas": LISTA})
        self.assertEqual(P.ler(self.arq), LISTA)

    def test_o_nome_antigo_do_app_tambem_vale(self):
        self.grava({"app": "CronologIA", "pessoas": LISTA[:1]})
        self.assertEqual(P.ler(self.arq), LISTA[:1])

    def test_de_outro_app_ou_sem_o_campo_nada(self):
        for info in ({"app": "resolvia", "pessoas": LISTA}, {"app": "cronologia"}, {"app": "cronologia", "pessoas": "Ana"}, ["x"], "texto"):
            with self.subTest(info=info):
                P._lido.update(arq=None, mtime=None, pessoas=[])
                self.grava(info)
                self.assertEqual(P.ler(self.arq), [])

    def test_arquivo_quebrado_nada(self):
        with open(self.arq, "w", encoding="utf-8") as f:
            f.write("{quebrado")
        self.assertEqual(P.ler(self.arq), [])

    def test_so_entram_os_com_nome_e_cor_da_paleta(self):
        self.grava({"app": "cronologia", "pessoas": [{"nome": "  Ana   Souza ", "cor": "rosa", "pet": "sim"}, {"nome": "", "cor": "azul"},
                                                      {"nome": "Beto", "cor": "#ff0000"}, {"cor": "azul"}, "Carla", {"nome": 3, "cor": "azul"}]})
        self.assertEqual(P.ler(self.arq), [{"nome": "Ana Souza", "pet": False, "cor": "rosa"}])

    def test_le_de_novo_quando_o_arquivo_muda(self):
        self.grava({"app": "cronologia", "pessoas": LISTA[:1]})
        self.assertEqual(len(P.ler(self.arq)), 1)
        self.grava({"app": "cronologia", "pessoas": LISTA})
        self.assertEqual(len(P.ler(self.arq)), len(LISTA))

    def test_a_lista_devolvida_e_uma_copia(self):
        self.grava({"app": "cronologia", "pessoas": LISTA[:1]})
        P.ler(self.arq)[0]["cor"] = "verde"
        self.assertEqual(P.ler(self.arq)[0]["cor"], "rosa")


class CorDe(unittest.TestCase):
    def test_nome_inteiro_sem_acento_nem_maiusculas(self):
        self.assertEqual(P.cor_de("ANA  SOUZA", LISTA), "rosa")
        self.assertEqual(P.cor_de("Âna Souzá", LISTA), "rosa")

    def test_primeiro_nome_quando_so_um_tem(self):
        self.assertEqual(P.cor_de("Ana", LISTA), "rosa")
        self.assertEqual(P.cor_de("Beto Alves", LISTA), "azul")

    def test_primeiro_nome_de_dois_fica_sem_cor(self):
        self.assertEqual(P.cor_de("Bia", LISTA), "")
        self.assertEqual(P.cor_de("Bia Lima", LISTA), "verde")

    def test_o_pet_tambem(self):
        self.assertEqual(P.cor_de("rex", LISTA), "ouro")

    def test_sem_nome_ou_sem_ninguem_sem_cor(self):
        for n in ("", None, "   ", "Carla"):
            with self.subTest(n=n):
                self.assertEqual(P.cor_de(n, LISTA), "")
        self.assertEqual(P.cor_de("Ana", []), "")

    def test_cor_fora_da_paleta_na_lista_nao_vale(self):
        self.assertEqual(P.cor_de("Ana", [{"nome": "Ana", "cor": "roxo"}]), "")
        self.assertEqual(P.cor_de("Ana Lima", [{"nome": "Ana", "cor": "roxo"}]), "")

    def test_cores_de_varios_nomes(self):
        self.assertEqual(P.cores_de(["Ana", "Bia", "Rex", "Carla"], LISTA), {"Ana": "rosa", "Rex": "ouro"})
        self.assertEqual(P.cores_de(None, LISTA), {})


if __name__ == "__main__":
    unittest.main()
