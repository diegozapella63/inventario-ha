"""1.228.0 (a ideia aprovada EC-N01, A nota fiscal marca a lista e o preço pago): o api/nfce/lista leva ao EconomIA só o que ele
precisa de cada linha da nota, confere o que volta e esquece quem estava na lista. Loja, produtos e valores inventados."""
import unittest
from unittest import mock

from _boot import UnitBase, server as S


class Pedido:
    def __init__(self, corpo):
        self.corpo, self.saiu = corpo, None

    def read_body(self):
        return self.corpo

    def send_json(self, x, *_a, **_k):
        self.saiu = x


class NotaNaLista(UnitBase):
    def setUp(self):
        super().setUp()
        self.info, self.foi, self.volta = {"nota": True}, [], {}
        for alvo, novo in (("economia_on", lambda: True), ("economia_info", lambda: self.info), ("economia_pedir", self.economia)):
            p = mock.patch.object(S, alvo, novo)
            p.start()
            self.addCleanup(p.stop)

    def economia(self, metodo, query="", body=None, prazo=8):
        self.assertEqual((metodo, prazo), ("POST", S.NOTA_PRAZO))
        self.foi.append(body)
        if isinstance(self.volta, Exception):
            raise self.volta
        return self.volta

    def pede(self, corpo):
        h = Pedido(corpo)
        S.r_nfce_lista(h, {})
        return h.saiu

    def test_so_com_o_economia_que_recebe_a_nota(self):
        self.assertIs(S.economia_nota_on(), True)
        for info in ({}, None, {"nota": False}, {"nota": "sim"}):
            self.info = info
            self.assertIs(S.economia_nota_on(), False, info)
        with self.assertRaises(S.ApiError) as e:
            self.pede({"acao": "ver", "itens": []})
        self.assertEqual((e.exception.status, self.foi), (409, []))
        self.info = {"nota": True}
        with mock.patch.object(S, "economia_on", lambda: False):
            self.assertIs(S.economia_nota_on(), False, "a opção do InventarIA desligada")

    def test_ver_manda_o_necessario_e_confere_o_que_volta(self):
        self.volta = {"certos": [{"produto": " Leite  integral ", "linhas": [0, 1, 7, -1, True, "0"]}, {"produto": "Café", "linhas": [9]}, {"produto": "", "linhas": [0]}, "x", {"produto": "Pão", "linhas": None}],
                      "duvidas": [{"linha": 1, "opcoes": ["Leite", "", "Café", "Pão", "Sal", "Mel"]}, {"linha": 8, "opcoes": ["Leite"]}, {"linha": 0, "opcoes": []}, {"opcoes": ["Leite"]}, None]}
        r = self.pede({"acao": "ver", "data": "03/11/2026", "itens": [
            {"nome": "Leite Integral Aurora 1L", "nome_original": "LEITE INTEGRAL AURORA 1L", "un": "UN", "ean": "123", "valor": 4.99}, "x", {"nome": "Leite Lume"}]})
        self.assertEqual(self.foi, [{"acao": "nota_ver", "data": "2026-11-03", "itens": [
            {"nome": "Leite Integral Aurora 1L", "original": "LEITE INTEGRAL AURORA 1L", "un": "UN"}, {"nome": "Leite Lume", "original": "", "un": ""}]}])
        self.assertEqual(r, {"certos": [{"produto": "Leite integral", "linhas": [0, 1]}], "duvidas": [{"linha": 1, "opcoes": ["Leite", "Café", "Pão"]}]})
        self.volta = {"certos": None}
        self.assertEqual(self.pede({"acao": "ver", "itens": [{"nome": "Sal"}]}), {"certos": [], "duvidas": []})
        self.pede({"acao": "ver", "itens": [{"nome": "Sal"}] * 300})
        self.assertEqual(len(self.foi[-1]["itens"]), 200)

    def test_comprei_e_desfazer(self):
        with S._LISTA_LOCK:
            S._lista["con-1"] = ("Leite", 1.0, True)
        self.volta = {"marcados": ["Leite integral", "Café"], "id": "abc123"}
        r = self.pede({"acao": "comprei", "data": "2026-11-03", "loja": "Loja  da Praça", "total": 28.88,
                       "itens": [{"produto": "Leite integral", "valor": 9.98, "qtd": 2, "linha": 0}, {"produto": "Café", "valor": 18.9, "qtd": 1}]})
        self.assertEqual(r, {"ok": True, "marcados": 2, "id": "abc123"})
        self.assertEqual(self.foi[-1], {"acao": "nota_comprei", "data": "2026-11-03", "loja": "Loja da Praça", "total": 28.88,
                                        "itens": [{"produto": "Leite integral", "valor": 9.98, "qtd": 2}, {"produto": "Café", "valor": 18.9, "qtd": 1}]})
        self.assertEqual(S._lista, {}, "o carrinho dos consumíveis pergunta de novo")
        self.volta = {"ok": True}
        self.assertEqual(self.pede({"acao": "desfazer", "id": "abc123"}), {"ok": True, "marcados": 0, "id": ""})
        self.assertEqual(self.foi[-1], {"acao": "nota_desfazer", "id": "abc123"})

    def test_o_que_nao_serve(self):
        for corpo in (None, {}, {"acao": "apagar"}):
            with self.assertRaises(S.ApiError) as e:
                self.pede(corpo)
            self.assertEqual(e.exception.status, 400)
        self.volta = S.ApiError(400, "Estes itens não estão mais na lista do EconomIA.")
        with self.assertRaises(S.ApiError) as e:
            self.pede({"acao": "comprei", "itens": [{"produto": "Sal"}]})
        self.assertIn("não estão mais", str(e.exception))


if __name__ == "__main__":
    unittest.main()
