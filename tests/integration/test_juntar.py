"""1.224.0 (IN-R45), pelo HTTP com o servidor de verdade: o Juntar do Selecionar (GET e POST /api/items/juntar e o desfazer), o que
vai para os Apagados, o Trazer de volta, o reinício do app e o Comprei hoje do EconomIA pelo nome de antes. Dados inventados."""
import json
import unittest

from _boot import AppServer, ServerCase


class Juntar(ServerCase):
    def novo(self, app, **k):
        return app.ok("POST", "api/items", k)["item"]

    def item(self, app, iid):
        return next((i for i in app.data()["items"] if i["id"] == iid), None)

    def test_antes_juntar_e_desfazer(self):
        app = self.fresh()
        f1, f2 = self.upload_photo(app), self.upload_photo(app)
        a = self.novo(app, room="sala", name="Luminária de mesa", value=100, photos=[f1])["id"]
        b = self.novo(app, room="cozinha", name="Luminária", value=50, qty="2", details="Preta", photos=[f2])["id"]
        antes = app.data()["items"]
        p = app.ok("GET", f"api/items/juntar?ids={a},{b}")
        self.assertEqual(p, {"fica": b, "opcoes": {a: {"vem": "1 foto e os detalhes", "qtd": "3", "valor": 150, "fora": "", "mesmo": {"qtd": "1", "valor": 100}},
                                                   b: {"vem": "1 foto", "qtd": "3", "valor": 150, "fora": "", "mesmo": {"qtd": "2", "valor": 50}}}})
        rev = app.ok("GET", "api/rev")["rev"]
        r = app.ok("POST", "api/items/juntar", {"fica": a, "ids": [a, b]})
        self.assertEqual((r["item"]["id"], r["sairam"], r["item"]["photos"], r["item"]["joined"]), (a, [b], [f1, f2], [{"id": b, "name": "Luminária"}]))
        self.assertGreater(r["rev"], rev, "as outras telas abertas ficam sabendo")
        self.assertEqual((self.item(app, a), self.item(app, b)), (r["item"], None))
        self.assertEqual([(x["item"], x["junto"]) for x in app.ok("GET", "api/apagados")["apagados"]], [(b, True)])
        d = app.ok("POST", "api/items/juntar/desfazer", {"codigo": r["codigo"]})
        self.assertEqual({i["id"] for i in d["items"]}, {a, b})
        self.assertEqual((app.data()["items"], app.ok("GET", "api/apagados")["apagados"]), (antes, []))

    def test_o_mesmo_item(self):
        """1.225.0: É o mesmo item: a quantidade e o valor do que fica; só o mesmo escrito como sim muda a conta."""
        app = self.fresh()
        a = self.novo(app, room="sala", name="Luminária de mesa", value=100)["id"]
        b = self.novo(app, room="cozinha", name="Luminária", value=50, qty="2")["id"]
        antes = app.data()["items"]
        for corpo, qtd, valor in (({"mesmo": True}, "2", 50), ({}, "3", 150), ({"mesmo": False}, "3", 150), ({"mesmo": "x"}, "3", 150)):
            with self.subTest(corpo=corpo):
                r = app.ok("POST", "api/items/juntar", {"fica": b, "ids": [a, b], **corpo})
                self.assertEqual((r["item"]["qty"], r["item"]["value"], self.item(app, a)), (qtd, valor, None))
                app.ok("POST", "api/items/juntar/desfazer", {"codigo": r["codigo"]})
                self.assertEqual(app.data()["items"], antes)

    def test_o_que_nao_da(self):
        app = self.fresh()
        antes = app.data()["items"]
        for metodo, caminho, corpo, status, msg in (
                ("GET", "api/items/juntar", None, 400, "Escolha de 2 a 6 itens para juntar."), ("GET", "api/items/juntar?ids=sal-001", None, 400, "Escolha de 2 a 6 itens para juntar."),
                ("GET", "api/items/juntar?ids=sal-001,nao-ha", None, 404, "Um dos itens não existe mais. Atualize a página."),
                ("POST", "api/items/juntar", {}, 400, "Escolha de 2 a 6 itens para juntar."), ("POST", "api/items/juntar", {"ids": "sal-001"}, 400, "Escolha de 2 a 6 itens para juntar."),
                ("POST", "api/items/juntar", {"fica": "coz-001", "ids": ["sal-001", "sal-002"]}, 400, "O que fica precisa ser um dos escolhidos."),
                ("POST", "api/items/juntar/desfazer", {"codigo": "x"}, 404, "Não dá mais para desfazer. O que saiu está em Mais › Configurações › Dados › Apagados."),
                ("POST", "api/items/juntar/desfazer", {}, 404, "Não dá mais para desfazer. O que saiu está em Mais › Configurações › Dados › Apagados.")):
            with self.subTest(caminho=caminho, corpo=corpo):
                st, _, out = app.request(metodo, caminho, corpo)
                self.assertEqual((st, out.get("error")), (status, msg))
        self.assertEqual(app.data()["items"], antes)

    def test_depois_de_reiniciar(self):
        app = AppServer()
        self.addCleanup(lambda: app.stop())
        a, b = (self.novo(app, room="sala", name=n)["id"] for n in ("Vaso", "Vaso azul"))
        r = app.ok("POST", "api/items/juntar", {"fica": a, "ids": [a, b]})
        app.stop(clean=False)
        app = AppServer(root=app.root)
        self.addCleanup(lambda: app.stop())
        self.assertEqual(self.item(app, a)["joined"], [{"id": b, "name": "Vaso azul"}])
        st, _, out = app.post("api/items/juntar/desfazer", {"codigo": r["codigo"]})
        self.assertEqual(st, 404, "o Desfazer é dos segundos seguintes; depois, os Apagados")
        x, = app.ok("GET", "api/apagados")["apagados"]
        app.ok("POST", "api/apagados/volta", {"id": x["id"]})
        self.assertEqual((self.item(app, b)["name"], self.item(app, a).get("joined")), ("Vaso azul", None))

    def test_o_comprei_hoje_do_economia_pelo_nome_de_antes(self):
        app = self.fresh()
        app.ok("PUT", "api/settings", {"consumiveis": True})
        app.ok("POST", "api/rooms", {"kind": "consumiveis"})
        a, b = (self.novo(app, room="consumiveis", name=n, dur=30, durAt="2026-01-10", _restore=True)["id"] for n in ("Sabonete de lavanda", "Sabonete liq 250ml"))
        app.ok("POST", "api/items/juntar", {"fica": a, "ids": [a, b]})
        with open(app.path("share", "integracao.json"), encoding="utf-8") as f:
            chave = {"Authorization": "Bearer " + json.load(f)["chave"]}
        st, _, r = app.post("api/integracao/consumiveis/comprado", {"nome": "sabonete LIQ 250ml"}, headers=chave)
        self.assertEqual((st, r["id"], r["nome"]), (200, a, "Sabonete de lavanda"))
        self.assertNotEqual(self.item(app, a)["durAt"], "2026-01-10")


if __name__ == "__main__":
    unittest.main()
