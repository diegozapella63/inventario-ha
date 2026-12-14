"""1.183.0: o Manual e recall de ponta a ponta, no servidor de verdade, com a central do CorrerIA e o Gemini de mentira
(sem rede). Itens inventados."""
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from _boot import ServerCase

MANUAL = "https://marcax.example/manuais/ab123.pdf"
DADOS = {"resumo": "O manual do AB123 está no site da Marca X.", "manual": {"url": MANUAL, "titulo": "Manual AB123"}, "recall": {"ha": False}}


class Falso:
    def __init__(self):
        self.pedidos = []
        dono = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                corpo = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode("utf-8")
                dono.pedidos.append({"path": self.path, "auth": self.headers.get("Authorization"), "gkey": self.headers.get("x-goog-api-key"), "corpo": corpo})
                if self.path.startswith("/models/"):
                    out = {"candidates": [{"content": {"parts": [{"text": json.dumps(DADOS)}]},
                                           "groundingMetadata": {"groundingChunks": [{"web": {"uri": MANUAL, "title": "marcax.example"}}]}}]}
                else:
                    out = {"texto": json.dumps(DADOS), "dados": DADOS, "fontes": [{"titulo": "marcax.example", "url": MANUAL}], "modelo": "gemini-2.5-flash"}
                raw = json.dumps(out).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}"
        self.t = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self.t.start()

    def stop(self):
        self.srv.shutdown()
        self.srv.server_close()
        self.t.join(5)


class ManualERecall(ServerCase):
    def test_pela_central_e_pela_chave_propria(self):
        fake = Falso()
        self.addCleanup(fake.stop)
        pasta = tempfile.mkdtemp(prefix="inv-central-")
        self.addCleanup(shutil.rmtree, pasta, True)
        central = os.path.join(pasta, "central.json")
        with open(central, "w", encoding="utf-8") as f:
            json.dump({"versao": 1, "url": fake.url, "ip_url": None, "buscar": {"modelo": "gemini-2.5-flash", "rota": "/api/central/buscar"}}, f)
        app = self.fresh(env={"INV_CENTRAL": central, "INV_GEMINI_URL": fake.url})
        self.assertEqual(app.ok("GET", "api/data")["busca"]["modo"], "desligado", "sem o CorrerIA ligado aqui")
        app.ok("PUT", "api/settings", {"correria": True})
        self.assertEqual(app.ok("GET", "api/busca")["modo"], "correria", "ligado: pelo CorrerIA, sem escolher")
        it = app.ok("POST", "api/items", {"room": "cozinha", "name": "Geladeira Marca X modelo AB123", "cat": "utilidades", "brand": "Marca X",
                                          "model": "AB123", "details": "IMEI 111111111111111, série SN998877665544"})["item"]
        st, _, out = app.post("api/items", {"room": "sala", "name": "TV", "model": "111111111111111"})
        self.assertEqual(st, 400)
        out = app.ok("POST", "api/manual", {"item": it["id"]})
        self.assertEqual((out["r"]["manual"]["url"], out["cache"]), (MANUAL, False))
        with open(os.path.join(app.path("share"), "correria.json"), encoding="utf-8") as f:
            chave = json.load(f)["chave"]
        self.assertEqual(fake.pedidos[0]["auth"], "Bearer " + chave, "com a chave do correria.json")
        self.assertNotIn("111111111111111", json.dumps(fake.pedidos))
        self.assertNotIn("998877665544", json.dumps(fake.pedidos))
        self.assertTrue(app.ok("GET", f"api/manual?item={it['id']}")["cache"])
        res = app.ok("POST", "api/manual/guardar", {"item": it["id"], "url": MANUAL, "titulo": "Manual AB123"})
        self.assertEqual(res["item"]["manual"]["url"], MANUAL)
        # a chave própria: só o fim volta
        st, _, out = app.post("api/busca/chave", {"chave": "curta"})
        self.assertEqual(st, 400)
        k = "AIzaFalsaDeTeste_0123456789abcdefghijklm"
        info = app.ok("POST", "api/busca/chave", {"chave": k})
        self.assertEqual((info["modo"], info["chave"]), ("propria", "••••jklm"))
        if sys.platform != "win32":
            self.assertEqual(os.stat(os.path.join(app.path("data"), "gemini.key")).st_mode & 0o777, 0o600)
        out = app.ok("POST", "api/manual", {"item": it["id"], "de_novo": True})
        self.assertEqual((fake.pedidos[-1]["path"], fake.pedidos[-1]["gkey"], out["fonte"]), ("/models/gemini-2.5-flash:generateContent", k, "propria"))
        self.assertNotIn(k, json.dumps(app.ok("GET", "api/data")), "a chave não vai para a tela")
        app.ok("PUT", "api/settings", {"recall_mensal": True, "recall_max": 20})
        self.assertEqual((app.ok("GET", "api/busca")["recall_max"]), 20)
        self.assertEqual(app.ok("DELETE", "api/busca/chave")["modo"], "desligado")


if __name__ == "__main__":
    unittest.main()
