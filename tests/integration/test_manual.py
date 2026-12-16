"""1.183.0: o Manual e recall de ponta a ponta, no servidor de verdade, com a central do CorrerIA de mentira (sem rede).
1.186.0: sem a chave própria (as rotas saíram; ao iniciar, a escolha dela e o gemini.key migram). 1.188.0: a IA da busca (o
Claude ou o Gemini pelo CorrerIA). Itens inventados."""
import json
import os
import shutil
import tempfile
import threading
import time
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
                dono.pedidos.append({"path": self.path, "auth": self.headers.get("Authorization"), "corpo": corpo})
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
    def central(self, fake, ia=None):
        pasta = tempfile.mkdtemp(prefix="inv-central-")
        self.addCleanup(shutil.rmtree, pasta, True)
        central = os.path.join(pasta, "central.json")
        with open(central, "w", encoding="utf-8") as f:
            json.dump({"versao": 1, "url": fake.url, "ip_url": None, "buscar": {"modelo": "gemini-2.5-flash", "rota": "/api/central/buscar", **({"ia": ia} if ia else {})}}, f)
        return central

    def test_a_ia_da_busca(self):
        """1.188.0 (o dono: «Sim, Claude ou Gemini»): com o buscar.ia, a escolha vai nos ajustes do servidor e no pedido."""
        fake = Falso()
        self.addCleanup(fake.stop)
        app = self.fresh(env={"INV_CENTRAL": self.central(fake, ["correria.claude", "correria.gemini"])})
        app.ok("PUT", "api/settings", {"correria": True})
        b = app.ok("GET", "api/busca")
        self.assertEqual(([x["nome"] for x in b["ias"]], b["ia"]), (["Claude pelo CorrerIA", "Gemini pelo CorrerIA"], "correria.gemini"))
        # 1.190.0: a busca usa a IA Para pesquisar na internet (o busca_ia saiu)
        self.assertNotIn("busca_ia", app.ok("PUT", "api/settings", {"busca_ia": "correria.claude"}))
        app.ok("PUT", "api/settings", {"ai_search": "correria.claude"})
        it = app.ok("POST", "api/items", {"room": "cozinha", "name": "Geladeira Marca X modelo AB123", "cat": "utilidades", "brand": "Marca X", "model": "AB123"})["item"]
        out = app.ok("POST", "api/manual", {"item": it["id"]})
        self.assertEqual((json.loads(fake.pedidos[-1]["corpo"])["ia"], out["ia"]), ("correria.claude", "correria.claude"))
        self.assertEqual(app.ok("GET", f"api/manual?item={it['id']}")["ia"], "correria.claude", "a ficha diz quem buscou")

    def test_recalls_e_manuais(self):
        """1.189.0 (o dono: «Ter aqui também os recalls e manuais com opção de buscar apagar, buscar os que faltam.. enfim
        igual as outras abas»): as rotas das Pesquisas da IA › Recalls e Manuais."""
        fake = Falso()
        self.addCleanup(fake.stop)
        app = self.fresh(env={"INV_CENTRAL": self.central(fake)})
        self.assertEqual(app.request("GET", "api/manual/todos")[0], 409, "a busca com fonte desligada")
        app.ok("PUT", "api/settings", {"correria": True})
        it = app.ok("POST", "api/items", {"room": "cozinha", "name": "Geladeira Marca Y modelo ZZ9", "cat": "utilidades", "brand": "Marca Y", "model": "ZZ9"})["item"]
        ov = app.ok("GET", "api/manual/todos")
        self.assertIsNone(ov["itens"][it["id"]])
        jid = app.ok("POST", "api/manual/lote", {"itens": [it["id"]]})["id"]
        for _ in range(200):
            st = app.ok("GET", f"api/manual/{jid}")
            if st["stage"] != "busy":
                break
            time.sleep(0.05)
        self.assertEqual((st["stage"], st["summary"]["buscados"]), ("done", 1))
        app.ok("DELETE", f"api/manual/{jid}")
        self.assertEqual(app.ok("GET", "api/manual/todos")["itens"][it["id"]]["manual"]["url"], MANUAL)
        app.ok("DELETE", f"api/manual?item={it['id']}")
        self.assertIsNone(app.ok("GET", "api/manual/todos")["itens"][it["id"]], "Apagar")
        app.ok("POST", "api/manual", {"item": it["id"]})
        app.ok("DELETE", "api/manual?todos=1")
        self.assertIsNone(app.ok("GET", "api/manual/todos")["itens"][it["id"]], "Limpar")
        # 1.190.0: o Limpar de cada aba apaga só o dela; o item volta para os que faltam e a ficha busca de novo
        app.ok("POST", "api/manual", {"item": it["id"]})
        app.ok("DELETE", "api/manual?todos=1&so=recall")
        x = app.ok("GET", "api/manual/todos")["itens"][it["id"]]
        self.assertEqual((x["manual"]["url"], x["recall"]), (MANUAL, {}), "o Limpar dos Recalls deixa o manual")
        self.assertIsNone(app.ok("GET", f"api/manual?item={it['id']}")["r"], "a ficha busca de novo")
        app.ok("DELETE", "api/manual?todos=1&so=manual")
        self.assertIsNone(app.ok("GET", "api/manual/todos")["itens"][it["id"]]["manual"], "o Limpar dos Manuais")

    def test_pela_central(self):
        fake = Falso()
        self.addCleanup(fake.stop)
        app = self.fresh(env={"INV_CENTRAL": self.central(fake)})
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
        # 1.186.0: a chave própria saiu; a conferência de recall com o componente da família
        for metodo in ("POST", "DELETE"):
            self.assertEqual(app.request(metodo, "api/busca/chave", {"chave": "AIzaFalsaDeTeste_0123456789abcdefghijklm"})[0], 404, metodo)
        self.assertEqual(app.put("api/settings", {"busca": "propria"})[0], 400)
        info = app.ok("PUT", "api/settings", {"recall_every": 15, "recall_hora": "08:30", "recall_aviso": True, "recall_para": ["person.pessoa_de_teste"], "recall_max": 20})
        self.assertEqual((info["recall_every"], info["recall_hora"]), (15, "08:30"))
        b = app.ok("GET", "api/busca")
        self.assertEqual((b["recall_every"], b["recall_hora"], b["recall_aviso"], b["recall_para"], b["recall_max"]), (15, "08:30", True, ["person.pessoa_de_teste"], 20))
        self.assertNotIn("chave", b)
        st, _, out = app.post("api/recall/notify-test", {"who": "eu"})
        self.assertEqual(st, 400, "sem o Home Assistant, ninguém é pessoa da casa")
        app.ok("PUT", "api/settings", {"busca": "desligado"})
        self.assertEqual(app.ok("GET", "api/busca")["modo"], "desligado")

    def test_ao_iniciar_a_chave_propria_sai(self):
        """1.186.0: quem usava a Chave própria passa ao Pelo CorrerIA (com a central) ou fica desligado; o gemini.key some; o
        Conferir recalls todo mês vira a conferência a cada 30 dias, às 10:00."""
        fake = Falso()
        self.addCleanup(fake.stop)
        central = self.central(fake)
        for com_central, esperado in ((True, "correria"), (False, "desligado")):
            raiz = tempfile.mkdtemp(prefix="inventaria-")
            os.makedirs(os.path.join(raiz, "data"))
            with open(os.path.join(raiz, "data", "settings.json"), "w", encoding="utf-8") as f:
                json.dump({"busca": "propria", "recall_mensal": True, "recall_max": 20, "correria": com_central}, f)
            with open(os.path.join(raiz, "data", "gemini.key"), "w", encoding="utf-8") as f:
                f.write("AIzaFalsaDeTeste_0123456789abcdefghijklm")
            app = self.fresh(env={"INV_CENTRAL": central}, root=raiz)
            b = app.ok("GET", "api/busca")
            self.assertEqual((b["escolha"], b["recall_every"], b["recall_hora"], b["recall_max"]), (esperado, 30, "10:00", 20), esperado)
            self.assertFalse(os.path.exists(os.path.join(raiz, "data", "gemini.key")), "a chave própria foi apagada")
            with open(os.path.join(raiz, "data", "settings.json"), encoding="utf-8") as f:
                s = json.load(f)
            self.assertEqual((s["busca"], "recall_mensal" in s), (esperado, False))


if __name__ == "__main__":
    unittest.main()
