"""1.180.0: os Anexos pelo HTTP, com o servidor de verdade: o arquivo cru no POST (o nome na ?nome=), o Baixar com o nome
de quem mandou, o Apagar, o tipo pelos primeiros bytes, o limite de 15 MB, a opção desligada, o .zip com a pasta anexos/,
o Ler com a IA simulada e o Mandar ao Gemini Notebook pela pasta de entrada. Documentos inventados."""
import io
import json
import os
import urllib.parse
import zipfile

from _boot import ServerCase

PDF = b"%PDF-1.4\n% garantia inventada\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
CRU = {"Content-Type": "application/octet-stream"}


class Anexos(ServerCase):
    server_kw = {"mock_ai": True}

    def setUp(self):
        self.app.ok("PUT", "api/settings", {"anexos": True, "ai": True})
        self.addCleanup(self.app.request, "PUT", "api/settings", {"anexos": False})

    def manda(self, iid="sal-001", dado=PDF, nome="Garantia da TV.pdf"):
        return self.app.request("POST", f"api/items/{iid}/anexos?nome={urllib.parse.quote(nome)}", raw=dado, headers=CRU)

    def test_guardar_baixar_apagar(self):
        st, _, out = self.manda()
        self.assertEqual(st, 201, out)
        a = out["item"]["anexos"][-1]
        self.addCleanup(self.app.request, "DELETE", f"api/items/sal-001/anexos/{a['file']}")
        self.assertEqual((a["nome"], a["tipo"], a["tam"]), ("Garantia da TV.pdf", "application/pdf", len(PDF)))
        st, h, corpo = self.app.get(f"api/items/sal-001/anexos/{a['file']}")
        self.assertEqual((st, corpo, h["Content-Type"]), (200, PDF, "application/pdf"))
        self.assertIn("attachment;", h["Content-Disposition"])
        self.assertIn("filename*=UTF-8''Garantia%20da%20TV.pdf", h["Content-Disposition"])
        self.assertEqual((h["Cache-Control"], h["X-Content-Type-Options"]), ("no-store", "nosniff"))
        item = next(i for i in self.app.data()["items"] if i["id"] == "sal-001")
        self.assertEqual(item["anexos"][-1]["file"], a["file"])
        st, _, out = self.app.delete(f"api/items/sal-001/anexos/{a['file']}")
        self.assertEqual(st, 200, out)
        self.assertEqual(self.app.get(f"api/items/sal-001/anexos/{a['file']}")[0], 404)
        self.assertEqual(self.app.delete(f"api/items/sal-001/anexos/{a['file']}")[0], 404)

    def test_recusas(self):
        st, _, out = self.manda(dado=b"PK\x03\x04 um docx inventado")
        self.assertEqual((st, out["error"]), (400, "Use um PDF ou uma foto em JPG, PNG ou WebP."))
        st, _, out = self.manda(dado=b"%PDF-" + b"0" * (15 * 1024 * 1024))
        self.assertEqual((st, out["error"]), (413, "Cada anexo vai até 15 MB."))
        st, _, out = self.manda(iid="nao-existe")
        self.assertEqual(st, 404)
        self.assertEqual(self.app.get("api/items/sal-001/anexos/../../data/settings.json")[0], 404)
        self.app.ok("PUT", "api/settings", {"anexos": False})
        st, _, out = self.manda()
        self.assertEqual(st, 409)
        self.assertIn("Anexos", out["error"])

    def test_o_zip_leva_a_pasta_anexos(self):
        a = self.manda(iid="sal-002", nome="Manual.pdf")[2]["item"]["anexos"][-1]
        self.addCleanup(self.app.request, "DELETE", f"api/items/sal-002/anexos/{a['file']}")
        st, _, corpo = self.app.get("api/export.zip")
        self.assertEqual(st, 200)
        z = zipfile.ZipFile(io.BytesIO(corpo))
        self.assertEqual(z.read(f"anexos/{a['file']}"), PDF)
        inv = json.loads(z.read("inventario.json"))
        self.assertEqual(next(i for i in inv["items"] if i["id"] == "sal-002")["anexos"][-1]["nome"], "Manual.pdf")

    def test_ler_com_a_ia_simulada(self):
        a = self.manda(nome="Nota.pdf")[2]["item"]["anexos"][-1]
        self.addCleanup(self.app.request, "DELETE", f"api/items/sal-001/anexos/{a['file']}")
        out = self.app.ok("POST", f"api/items/sal-001/anexos/{a['file']}/ler", {})
        self.assertEqual(set(out["sugestoes"]), {"comprado_em", "valor", "loja", "garantia_ate"})
        self.assertNotIn("111111111111111", json.dumps(out))

    def test_mandar_ao_notebook(self):
        a = self.manda(nome="IPVA.pdf")[2]["item"]["anexos"][-1]
        self.addCleanup(self.app.request, "DELETE", f"api/items/sal-001/anexos/{a['file']}")
        st, _, out = self.app.post(f"api/items/sal-001/anexos/{a['file']}/notebook", {})
        self.assertEqual(st, 409)
        self.assertEqual(self.app.ok("GET", "api/notebook"), {"conectado": False, "envios": {}})
        estado = self.app.path("correria", "notebook", "estado.json")  # share/correria fica ao lado de share/inventario
        os.makedirs(os.path.dirname(estado), exist_ok=True)
        with open(estado, "w", encoding="utf-8") as f:
            json.dump({"conectado": True}, f)
        self.addCleanup(os.unlink, estado)
        self.app.ok("PUT", "api/settings", {"correria": True})
        self.addCleanup(self.app.request, "PUT", "api/settings", {"correria": False})
        out = self.app.ok("POST", f"api/items/sal-001/anexos/{a['file']}/notebook", {})
        self.assertEqual(out["status"], {"estado": "fila"})
        entrada = self.app.path("share", "notebook", "entrada")
        self.assertEqual(sorted(os.listdir(entrada)), sorted([a["file"], a["file"][:-4] + ".json"]))
        self.assertEqual(self.app.ok("GET", "api/notebook")["envios"], {a["file"]: {"estado": "fila"}})
        self.assertTrue(self.app.data()["notebook"]["conectado"])
