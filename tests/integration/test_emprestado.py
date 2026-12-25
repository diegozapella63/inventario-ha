"""1.224.0 (IN-R04), pelo HTTP com o servidor de verdade: o Emprestado para gravado pela tela, os últimos nomes que o /api/data devolve,
o que volta depois de reiniciar, e o backup completo com ele. Dados inventados; hoje é 04/11/2026."""
import io
import json
import unittest
import zipfile

from _boot import AppServer


class Emprestado(unittest.TestCase):
    def item(self, app, iid="sal-001"):
        return next(i for i in app.data()["items"] if i["id"] == iid)

    def test_emprestar_reiniciar_exportar_e_devolver(self):
        app = AppServer()
        root, porta = app.root, app.port
        try:
            self.assertEqual(app.data()["lentNames"], [])
            r = app.ok("PUT", "api/items/sal-001", {"lentTo": "Beto (tel. 11 98765-4321)", "lentAt": "2026-10-20", "_base": self.item(app)["updatedAt"]})
            self.assertEqual((r["item"]["lentAt"], r["tirei"]), ("2026-10-20", "Tirei o telefone do Emprestado para."))
            self.assertNotIn("98765", r["item"]["lentTo"])
            app.ok("PUT", "api/items/sal-001", {"lentTo": "Beto", "lentAt": "2026-10-20"})
            app.stop(clean=False)
            app = AppServer(root=root, port=porta)
            self.assertEqual((self.item(app)["lentTo"], self.item(app)["lentAt"], app.data()["lentNames"][0]), ("Beto", "2026-10-20", "Beto"))
            st, _, corpo = app.get("api/export.zip")
            self.assertEqual(st, 200)
            with zipfile.ZipFile(io.BytesIO(corpo)) as z:
                d = json.loads(z.read("inventario.json"))
                planilha = z.read("inventario.csv").decode("utf-8-sig")
            self.assertEqual(next(i for i in d["items"] if i["id"] == "sal-001")["lentTo"], "Beto")
            self.assertTrue(planilha.splitlines()[0].endswith("Emprestado para;Emprestado desde"))
            st, _, out = app.put("api/items/sal-001", {"lentTo": "Beto", "lentAt": "20/13/2026"})
            self.assertEqual((st, out["error"]), (400, "Emprestado desde: uma data, como 20/12/2026."))
            app.ok("PUT", "api/items/sal-001", {"lentTo": ""})
            self.assertNotIn("lentTo", self.item(app))
            self.assertEqual(app.data()["lentNames"][0], "Beto", "o nome fica de sugestão")
        finally:
            app.stop()


if __name__ == "__main__":
    unittest.main()
