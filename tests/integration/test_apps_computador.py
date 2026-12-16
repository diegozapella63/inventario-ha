"""Apps do computador pelo HTTP (1.176.0): a opção (desligada de início), o Novo app, o Encontrar com IA (ler e
adicionar), o Renomear, a conferência só deles e o Apagar. Apps inventados."""
import time
import unittest

from _boot import AppServer

DESLIGADOS = "Os apps do computador estão desligados. Para usar, ligue em Mais › Configurações › Opções."


class Computador(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = AppServer(mock_ai=True)

    @classmethod
    def tearDownClass(cls):
        cls.app.stop()

    def erro(self, method, path, body, status, msg):
        st, _, out = self.app.request(method, path, body)
        self.assertEqual((st, out.get("error") if isinstance(out, dict) else out), (status, msg), (method, path, body))

    def test_1_desligada_de_inicio(self):
        self.assertIs(self.app.data()["settings"]["news_pc"], False)
        self.assertIsNone(self.app.ok("GET", "api/news")["pc"])
        self.erro("POST", "api/news/pc", {"nome": "Editor Fácil"}, 409, DESLIGADOS)
        self.erro("POST", "api/news/pc/ler", {"texto": "Editor Fácil"}, 409, DESLIGADOS)
        self.erro("POST", "api/news/pc/adicionar", {"apps": [{"nome": "Editor Fácil"}]}, 409, DESLIGADOS)

    def test_2_ligada(self):
        self.app.ok("PUT", "api/settings", {"news_pc": True})
        self.addCleanup(self.app.ok, "PUT", "api/settings", {"news_pc": False})
        r = self.app.ok("POST", "api/news/pc", {"nome": "Editor Fácil"})
        self.assertEqual((r["id"], r["nome"]), ("pc.editor_facil", "Editor Fácil"))
        self.erro("POST", "api/news/pc", {"nome": "editor facil"}, 409, "Esse app já está na lista.")
        self.erro("POST", "api/news/pc", {"nome": ""}, 400, "Escreva o nome do app.")
        lidos = self.app.ok("POST", "api/news/pc/ler", {"texto": "Planilha Lua"})["apps"]
        self.assertEqual([x["nome"] for x in lidos if not x["ja"]], ["Planilha Lua", "Navegador Exemplo", "Atualizador do sistema"])
        r = self.app.ok("POST", "api/news/pc/adicionar", {"apps": [x for x in lidos if not x["ja"] and not x["sistema"]]})
        self.assertEqual(r["adicionados"], 2)
        self.assertEqual([a["nome"] for a in r["pc"]["lista"]], ["Editor Fácil", "Navegador Exemplo", "Planilha Lua"])
        ov = self.app.ok("PUT", "api/news/app/nome", {"pacote": "pc.navegador_exemplo", "nome": "Navegador Rápido"})
        self.assertIn("Navegador Rápido", [a["nome"] for a in ov["pc"]["lista"]])
        jid = self.app.ok("POST", "api/news/all", {"so": "pc", "itens": ["pc.planilha_lua"]})["id"]
        t0 = time.time()
        while True:
            st = self.app.ok("GET", f"api/news/{jid}")
            if st["stage"] != "busy" or time.time() - t0 > 60:
                break
            time.sleep(0.2)
        self.assertEqual(st["summary"]["conferidos"], 1, "só o escolhido")
        lua = next(a for a in self.app.ok("GET", "api/news")["pc"]["lista"] if a["pacote"] == "pc.planilha_lua")
        self.assertTrue(lua["res"])
        ov = self.app.ok("DELETE", "api/news/app?pacote=pc.planilha_lua")
        self.assertNotIn("pc.planilha_lua", [a["pacote"] for a in ov["pc"]["lista"]])


if __name__ == "__main__":
    unittest.main()
