"""1.224.0 (IN-R42), pelo HTTP com o servidor de verdade: os Apagados (GET /api/apagados, POST /api/apagados/volta), o que cada
apagar guarda, o reinício do app sem perder a lista e o Começar do zero, que a esvazia. Dados inventados."""
import json
import os
import unittest

from _boot import AppServer, ServerCase

SUMIU = "Este item não está mais nos Apagados. Atualize a página."


class Apagados(ServerCase):
    def lista(self, app=None):
        return (app or self.app).ok("GET", "api/apagados")["apagados"]

    def item(self, iid, app=None):
        return next((i for i in (app or self.app).data()["items"] if i["id"] == iid), None)

    def erro(self, body, status, msg, app=None):
        st, _, out = (app or self.app).post("api/apagados/volta", body)
        self.assertEqual((st, out.get("error")), (status, msg), body)

    def test_apagar_e_trazer_de_volta(self):
        app = self.fresh()
        self.assertEqual(self.lista(app), [])
        foto = self.upload_photo(app)
        it = app.ok("PUT", "api/items/sal-001", {"photos": [*self.item("sal-001", app)["photos"], foto], "_base": self.item("sal-001", app)["updatedAt"]})["item"]
        app.ok("DELETE", "api/items/sal-001")
        self.assertIsNone(self.item("sal-001", app))
        x, = self.lista(app)
        self.assertEqual((x["tipo"], x["item"], x["nome"], x["comodo"], x["area"], x["junto"]), ("item", "sal-001", it["name"], "Sala de estar", "", False))
        self.assertRegex(x["em"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}$")
        self.assertNotIn("dado", x, "a lista não leva o item inteiro")
        self.assertEqual(app.get("photos/" + foto)[0], 200, "a foto continua no disco")
        rev = app.ok("GET", "api/rev")["rev"]
        out = app.ok("POST", "api/apagados/volta", {"id": x["id"]})
        self.assertEqual((out["tipo"], out["onde"], out["item"]), ("item", "Sala de estar", it))
        self.assertGreater(out["rev"], rev, "as outras telas abertas ficam sabendo")
        self.assertEqual((self.item("sal-001", app), self.lista(app)), (it, []))
        self.erro({"id": x["id"]}, 404, SUMIU, app)
        for corpo in ({}, {"id": 5}, {"id": "../x"}):
            self.erro(corpo, 404, SUMIU, app)

    def test_o_desfazer_da_tela_tira_da_lista(self):
        app = self.fresh()
        it = self.item("coz-001", app)
        app.ok("DELETE", "api/items/coz-001")
        self.assertEqual(len(self.lista(app)), 1)
        app.ok("POST", "api/items", {**it, "_restore": True})
        self.assertEqual(self.lista(app), [])
        self.assertEqual({**self.item("coz-001", app), "valueAt": None}, {**it, "valueAt": None})  # (o Desfazer escreve a data do valor que a casa de teste não tem)
        novo = app.ok("POST", "api/items", {"room": "sala", "name": "Vaso"})["item"]
        app.ok("DELETE", f"api/items/{novo['id']}?desfazer=1")
        self.assertEqual(self.lista(app), [], "o que o Desfazer apaga não vai para a lista")

    def test_reiniciar_nao_perde_e_o_comecar_do_zero_esvazia(self):
        app = AppServer()
        root, porta = app.root, app.port
        try:
            it = self.item("sal-002", app)
            app.ok("DELETE", "api/items/sal-002")
            antes = self.lista(app)
            app.stop(clean=False)
            app = AppServer(root=root, port=porta)
            self.assertEqual(self.lista(app), antes, "a lista fica em /data")
            self.assertEqual(app.ok("POST", "api/apagados/volta", {"id": antes[0]["id"]})["item"], it)
            app.ok("DELETE", "api/items/sal-003")
            app.ok("POST", "api/erase", {"confirm": True})
            self.assertEqual((self.lista(app), app.data()["items"]), ([], []), "o Começar do zero apaga também os Apagados")
            with open(app.path("data", "apagados.json"), encoding="utf-8") as f:
                self.assertNotIn("sal-003", f.read())
        finally:
            app.stop()

    def test_fora_do_exportar_e_do_backup(self):
        app = self.fresh()
        nome = self.item("var-001", app)["name"]
        app.ok("DELETE", "api/items/var-001")
        self.assertNotIn(nome, json.dumps(app.ok("GET", "api/export.json"), ensure_ascii=False))
        self.assertNotIn(nome, json.dumps(app.data(), ensure_ascii=False), "nem nos dados que a tela carrega")
        self.assertTrue(os.path.exists(app.path("data", "apagados.json")))


if __name__ == "__main__":
    unittest.main()
