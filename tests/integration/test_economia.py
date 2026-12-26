"""1.85.0, pelo HTTP: Compras no EconomIA na ficha de um consumível. Um EconomIA de mentira (o contrato do 1.47.0: o
arquivo share/economia/integracao.json com url, chave e compras, e GET/POST /api/integracao/compras) responde pelo nome;
daqui só vai o nome (e, no Repor, a duração). Sem o arquivo, com os consumíveis desligados ou num item da casa, nada.
Dados inventados."""
import json
import os
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from _boot import AppServer

CHAVE = "chave-do-economia-" + "x" * 24


class EconomiaFalso(BaseHTTPRequestHandler):
    pedidos = []
    recusa = None  # (status, corpo)
    nomes = None  # 1.215.0: quem está na lista de compras, pelo nome (None: o do estado, igual para todos)
    de_uma_vez = False  # 1.226.1: responde por todos os nomes num pedido só (o EconomIA 1.153.6); um de antes recusa
    estado = {"na_lista": False, "vezes": 2, "ultima": "2026-10-28", "compras": ["2026-10-28", "2026-09-01", "ruim"], "reposicao": None}

    def log_message(self, *a):
        pass

    def _responde(self, corpo_pedido=None):
        u = urlsplit(self.path)
        if (corpo_pedido or {}).get("acao") == "na_lista":
            na = type(self).nomes if type(self).nomes is not None else set(corpo_pedido["nomes"]) if type(self).estado.get("na_lista") else set()
            st, out = (200, {"na_lista": [n for n in corpo_pedido["nomes"] if n in na]}) if type(self).de_uma_vez else (400, {"erro": 'Falta "nome": o nome do produto.'})
            return self._manda(*(type(self).recusa or (st, out)))
        type(self).pedidos.append({"metodo": self.command, "caminho": u.path, "q": parse_qs(u.query), "corpo": corpo_pedido,
                                   "chave": self.headers.get("Authorization"), "app": self.headers.get("X-App")})
        st, out = (200, dict(type(self).estado, versao="1.47.0", nome="x"))
        if self.headers.get("Authorization") != "Bearer " + CHAVE:
            st, out = 401, {"erro": "Chave inválida"}
        elif type(self).recusa:
            st, out = type(self).recusa
        elif corpo_pedido:
            if corpo_pedido.get("acao") == "lista" and type(self).estado.get("listas") and not corpo_pedido.get("lista"):
                st, out = 400, {"erro": "Diga em qual lista pôr (lista): " + ", ".join(str(x) for x in type(self).estado["listas"]) + "."}
            elif corpo_pedido.get("acao") == "lista":
                type(self).estado = dict(type(self).estado, na_lista=True)
                out = dict(type(self).estado, texto="Pus Creme de mãos na lista.")
            elif corpo_pedido.get("acao") == "tirar_lista":  # 1.169.0: o carrinho da linha também tira
                type(self).estado = dict(type(self).estado, na_lista=False)
                out = dict(type(self).estado, texto="Tirei Creme de mãos da lista.")
            else:
                type(self).estado = dict(type(self).estado, reposicao={"cada": 6, "unidade": "mes", "texto": "a cada 6 meses", "proxima": "2027-05-02", "na_hora": False})
                out = dict(type(self).estado, texto="Pus Creme de mãos na Reposição.")
        if type(self).nomes is not None and st == 200:
            nome, acao = (parse_qs(u.query).get("nome") or [(corpo_pedido or {}).get("nome")])[0], (corpo_pedido or {}).get("acao")
            if acao == "lista":
                type(self).nomes.add(nome)
            elif acao == "tirar_lista":
                type(self).nomes.discard(nome)
            out["na_lista"] = nome in type(self).nomes
        self._manda(st, out)

    def _manda(self, st, out):
        dados = json.dumps(out).encode()
        self.send_response(st)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def do_GET(self):
        self._responde()

    def do_POST(self):
        self._responde(json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}"))


class ComprasNoEconomia(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.eco = ThreadingHTTPServer(("127.0.0.1", 0), EconomiaFalso)
        threading.Thread(target=cls.eco.serve_forever, daemon=True).start()
        cls.pasta = tempfile.mkdtemp(prefix="inv-economia-")
        cls.arq = os.path.join(cls.pasta, "integracao.json")
        cls.app = AppServer(env={"INV_ECONOMIA": cls.arq})
        cls.app.ok("PUT", "api/settings", {"consumiveis": True})
        cls.app.ok("POST", "api/rooms", {"kind": "consumiveis"})
        cls.creme = cls.app.ok("POST", "api/items", {"room": "consumiveis", "name": "Creme de mãos", "dur": 180})["item"]
        cls.sabao = cls.app.ok("POST", "api/items", {"room": "consumiveis", "name": "Sabão"})["item"]

    @classmethod
    def tearDownClass(cls):
        cls.app.stop()
        cls.eco.shutdown()
        cls.eco.server_close()

    def grava(self, **kw):
        corpo = {"app": "economia", "nome": "EconomIA", "versao": "1.47.0", "url": f"http://127.0.0.1:{self.eco.server_address[1]}", "ip_url": None,
                 "chave": CHAVE, "compras": "/api/integracao/compras"}
        corpo.update(kw)
        with open(self.arq, "w", encoding="utf-8") as f:
            json.dump(corpo, f)

    def setUp(self):
        EconomiaFalso.pedidos.clear()
        EconomiaFalso.recusa = None
        EconomiaFalso.estado = {"na_lista": False, "vezes": 2, "ultima": "2026-10-28", "compras": ["2026-10-28", "2026-09-01", "ruim"], "reposicao": None}
        self.grava()

    def test_sem_o_arquivo_nada_aparece(self):
        os.remove(self.arq)
        self.assertIs(self.app.data()["economia"], False)
        self.assertEqual(self.app.get(f"api/economia/compras?item={self.creme['id']}")[0], 404)
        self.grava(chave="")
        self.assertIs(self.app.data()["economia"], False, "um arquivo sem a chave não vale")
        self.grava(compras="http://outro.test/")
        self.assertIs(self.app.data()["economia"], False, "a rota tem de ser um caminho do próprio EconomIA")

    def test_so_o_cronologia_ligado_la(self):
        """1.224.0: o EconomIA 1.151.0 diz no arquivo de quais apps aceita compras; sem o InventarIA, nada aparece aqui."""
        self.grava(versao="1.151.0", compras_de=["CronologIA"])
        d = self.app.data()
        self.assertEqual((d["economia"], d["motivos"]["compras"]), (False, "O EconomIA não está compartilhando: ligue em EconomIA › Opções › Reposição › Consumíveis do InventarIA."))
        self.assertEqual(self.app.get(f"api/economia/compras?item={self.creme['id']}")[0], 404)
        self.assertEqual(EconomiaFalso.pedidos, [], "nem pergunta")
        self.grava(versao="1.151.0", compras_de=["InventarIA", "CronologIA"])
        d = self.app.data()
        self.assertEqual((d["economia"], "compras" in d["motivos"]), (True, False))
        self.assertEqual(self.app.ok("GET", f"api/economia/compras?item={self.creme['id']}")["compras"]["vezes"], 2)

    def test_as_compras_de_um_consumivel_pelo_nome(self):
        self.assertIs(self.app.data()["economia"], True)
        c = self.app.ok("GET", f"api/economia/compras?item={self.creme['id']}")["compras"]
        self.assertEqual(c, {"na_lista": False, "vezes": 2, "ultima": "2026-10-28", "compras": ["2026-10-28", "2026-09-01"], "reposicao": None, "item": "", "listas": [], "lista_padrao": "", "texto": ""})
        p = EconomiaFalso.pedidos[-1]
        self.assertEqual((p["metodo"], p["caminho"], p["q"], p["chave"], p["app"]),
                         ("GET", "/api/integracao/compras", {"nome": ["Creme de mãos"]}, "Bearer " + CHAVE, "InventarIA"))
        casa = next(i for i in self.app.data()["items"] if i["room"] != "consumiveis")
        self.assertEqual(self.app.get(f"api/economia/compras?item={casa['id']}")[0], 404, "só os consumíveis")
        self.assertEqual(self.app.get("api/economia/compras?item=nao-existe")[0], 404)

    def test_por_na_lista_e_repor_pela_duracao(self):
        c = self.app.ok("POST", "api/economia/compras", {"item": self.creme["id"], "acao": "lista"})["compras"]
        self.assertEqual((c["na_lista"], c["texto"]), (True, "Pus Creme de mãos na lista."))
        self.assertEqual(EconomiaFalso.pedidos[-1]["corpo"], {"nome": "Creme de mãos", "acao": "lista"}, "só o nome vai")
        c = self.app.ok("POST", "api/economia/compras", {"item": self.creme["id"], "acao": "repor"})["compras"]
        self.assertEqual(c["reposicao"], {"texto": "a cada 6 meses", "proxima": "2027-05-02", "na_hora": False})
        self.assertEqual(EconomiaFalso.pedidos[-1]["corpo"], {"nome": "Creme de mãos", "acao": "repor", "dias": 180})
        st, _, out = self.app.post("api/economia/compras", {"item": self.sabao["id"], "acao": "repor"})
        self.assertEqual((st, out["error"] if "error" in out else out.get("erro")), (400, "Informe a Duração estimada do consumível para repor de tempos em tempos."))
        self.assertEqual(self.app.post("api/economia/compras", {"item": self.creme["id"], "acao": "apagar"})[0], 400)

    def test_o_item_parecido_e_as_listas_prontas(self):
        """1.86.0 (EconomIA 1.48.0): o nome do item de lá que casou, e as listas prontas, para o Pôr na lista perguntar."""
        EconomiaFalso.estado = dict(EconomiaFalso.estado, item="  Creme de mãos   Nivea 50 g ", listas=["Mercado", " Farmácia ", 7, "", "x" * 90])
        c = self.app.ok("GET", f"api/economia/compras?item={self.creme['id']}")["compras"]
        self.assertEqual((c["item"], c["listas"]), ("Creme de mãos Nivea 50 g", ["Mercado", "Farmácia", "x" * 60]), "o que vem de lá é limpo")
        # 1.203.0 (EconomIA 1.132.0): a lista padrão, limpa; outra coisa que não texto, nada
        EconomiaFalso.estado = dict(EconomiaFalso.estado, lista_padrao="  Mercado   da semana ")
        self.assertEqual(self.app.ok("GET", f"api/economia/compras?item={self.creme['id']}")["compras"]["lista_padrao"], "Mercado da semana")
        EconomiaFalso.estado = dict(EconomiaFalso.estado, lista_padrao=7)
        self.assertEqual(self.app.ok("GET", f"api/economia/compras?item={self.creme['id']}")["compras"]["lista_padrao"], "")
        EconomiaFalso.estado = {k: v for k, v in EconomiaFalso.estado.items() if k != "lista_padrao"}
        st, _, out = self.app.post("api/economia/compras", {"item": self.creme["id"], "acao": "lista"})
        self.assertEqual(st, 400, "sem a lista, o EconomIA pede")
        c = self.app.ok("POST", "api/economia/compras", {"item": self.creme["id"], "acao": "lista", "lista": "  Farmácia "})["compras"]
        self.assertIs(c["na_lista"], True)
        self.assertEqual(EconomiaFalso.pedidos[-1]["corpo"], {"nome": "Creme de mãos", "acao": "lista", "lista": "Farmácia"})
        self.app.ok("POST", "api/economia/compras", {"item": self.creme["id"], "acao": "repor", "lista": "Mercado"})
        self.assertNotIn("lista", EconomiaFalso.pedidos[-1]["corpo"], "a lista só vai no Pôr na lista")

    def test_quem_ja_esta_na_lista_de_compras(self):
        """1.215.0 (o dono: "o item deve sumir do agora se ele acaba daqui 5 dias, mas já está na lista de compras do economia"): o
        Agora pergunta ao EconomIA só pelos que acabaram ou acabam em até 5 dias (o hoje dos testes é 04/11/2026), e o carrinho
        muda a resposta na hora. Sem o EconomIA, ninguém some e nada dá erro."""
        ids = {}
        for nome, quando in (("Esponja", "2026-10-20"), ("Papel toalha", "2026-10-29"), ("Vela", "2026-11-03")):
            it = self.app.ok("POST", "api/items", {"room": "consumiveis", "name": nome, "dur": 10, "durAt": quando + "T08:00:00", "_restore": True})["item"]
            self.addCleanup(lambda i=it["id"]: self.app.delete(f"api/items/{i}"))
            self.assertEqual(it["durAt"][:10], quando)
            ids[nome] = it["id"]
        EconomiaFalso.nomes = {"Papel toalha", "Vela"}
        self.addCleanup(setattr, EconomiaFalso, "nomes", None)
        na = lambda: [i for i in self.app.ok("GET", "api/economia/na-lista")["na_lista"] if i in ids.values()]  # noqa: E731  (o creme é dos outros testes)
        self.assertEqual(na(), [ids["Papel toalha"]])
        perguntou = sorted(p["q"]["nome"][0] for p in EconomiaFalso.pedidos)
        self.assertEqual(perguntou, ["Esponja", "Papel toalha"], "a Vela acaba em 9 dias: nem pergunta")
        self.assertEqual({p["metodo"] for p in EconomiaFalso.pedidos}, {"GET"})
        # de novo: responde do que lembra
        EconomiaFalso.pedidos.clear()
        self.app.ok("GET", "api/economia/na-lista")
        self.assertEqual(EconomiaFalso.pedidos, [])
        # o carrinho da linha põe e tira, e a resposta muda na hora
        self.app.ok("POST", "api/economia/compras", {"item": ids["Esponja"], "acao": "lista"})
        self.assertEqual(na(), sorted([ids["Esponja"], ids["Papel toalha"]]))
        self.app.ok("POST", "api/economia/compras", {"item": ids["Papel toalha"], "acao": "tirar_lista"})
        self.assertEqual(na(), [ids["Esponja"]])
        self.assertFalse(self.app.ok("GET", "api/economia/na-lista")["na_lista_todos"], "da Vela, um EconomIA de antes não diz")
        # 1.226.1: o EconomIA 1.153.6 responde por todos de uma vez: também a Vela, que não está acabando
        EconomiaFalso.de_uma_vez = True
        self.addCleanup(setattr, EconomiaFalso, "de_uma_vez", False)
        r = self.app.ok("GET", "api/economia/na-lista")
        self.assertEqual((r["na_lista_todos"], sorted(i for i in r["na_lista"] if i in ids.values())), (True, sorted([ids["Esponja"], ids["Vela"]])))
        d = self.app.data()
        self.assertEqual((d["na_lista"], d["na_lista_todos"]), (r["na_lista"], True), "a tela já abre sabendo")
        # e o Desfazer do Tirar pede o item como era
        self.app.ok("POST", "api/economia/compras", {"item": ids["Vela"], "acao": "lista", "desfazer": True, "lista": ""})
        self.assertEqual(EconomiaFalso.pedidos[-1]["corpo"], {"nome": "Vela", "acao": "lista", "desfazer": True})
        # sem o arquivo do EconomIA: ninguém está na lista, sem erro
        os.remove(self.arq)
        self.assertEqual(self.app.ok("GET", "api/economia/na-lista"), {"na_lista": [], "na_lista_todos": False})

    def test_o_economia_recusa_ou_some(self):
        EconomiaFalso.recusa = (400, {"erro": "Diga em qual lista pôr (lista): Mercado, Farmácia."})
        st, _, out = self.app.post("api/economia/compras", {"item": self.creme["id"], "acao": "lista"})
        self.assertEqual((st, out.get("error") or out.get("erro")), (400, "Diga em qual lista pôr (lista): Mercado, Farmácia."), "o que o EconomIA diz chega à tela")
        EconomiaFalso.recusa = (401, {"erro": "x"})
        st, _, out = self.app.get(f"api/economia/compras?item={self.creme['id']}")
        self.assertEqual(st, 409)
        self.assertIn("Consumíveis do InventarIA", out.get("error") or out.get("erro"))
        EconomiaFalso.recusa = (500, {})
        self.assertEqual(self.app.get(f"api/economia/compras?item={self.creme['id']}")[0], 502)
        self.grava(url="http://127.0.0.1:9", ip_url=f"http://127.0.0.1:{self.eco.server_address[1]}")
        EconomiaFalso.recusa = None
        self.assertEqual(self.app.ok("GET", f"api/economia/compras?item={self.creme['id']}")["compras"]["vezes"], 2, "sem o nome, vale o IP")
        self.grava(url="http://127.0.0.1:9")
        self.assertEqual(self.app.get(f"api/economia/compras?item={self.creme['id']}")[0], 502)
        self.app.ok("PUT", "api/settings", {"consumiveis": False})
        self.assertIs(self.app.data()["economia"], False, "com os consumíveis desligados, nada")
        self.app.ok("PUT", "api/settings", {"consumiveis": True})


if __name__ == "__main__":
    unittest.main()
