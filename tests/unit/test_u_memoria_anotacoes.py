"""1.153.0, as anotações do MemorIA na ficha de um item (o dono: "E com opção de ativar no inventaria eu poder ver
anotações associadas ao equipamento direto por aqui"): o share/memoria/integracao.json (o MEMORIA_APP_ARQ, INV_MEMORIA
nos testes) só vale com a chave, o endereço e a rota das anotações; a opção memoria (desligada de início); o pedido ao
MemorIA (um MemorIA de mentira) com a chave; o que volta é limpo antes de ir para a tela; a rota /api/memoria/anotacoes
só com a opção ligada e fora dos consumíveis. Blocos e textos inventados."""
import json
import os
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

from _boot import UnitBase, server as S


class Memoria(BaseHTTPRequestHandler):
    pedidos, status, resposta = [], 200, {}

    def log_message(self, *a):
        pass

    def do_GET(self):
        type(self).pedidos.append((self.path, self.headers.get("Authorization"), self.headers.get("X-App")))
        dado = json.dumps(type(self).resposta).encode()
        self.send_response(type(self).status)
        self.send_header("Content-Length", str(len(dado)))
        self.end_headers()
        self.wfile.write(dado)


class Resposta:
    def __init__(self):
        self.json = None

    def send_json(self, obj, *a, **k):
        self.json = obj


class Anotacoes(UnitBase):
    def setUp(self):
        super().setUp()
        self.arq = os.path.join(tempfile.mkdtemp(prefix="inv-mem-"), "integracao.json")
        p = mock.patch.object(S, "MEMORIA_APP_ARQ", self.arq)
        p.start()
        self.addCleanup(p.stop)
        Memoria.pedidos, Memoria.status, Memoria.resposta = [], 200, {"ligado": True, "anotacoes": []}
        self.it = next(i for i in self.store.data["items"] if not self.store.is_cons(i["room"]))

    def memoria(self, servidor=True, **mais):
        url = "http://127.0.0.1:9"
        if servidor:
            srv = ThreadingHTTPServer(("127.0.0.1", 0), Memoria)
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            self.addCleanup(lambda: (srv.shutdown(), srv.server_close()))
            url = f"http://127.0.0.1:{srv.server_address[1]}"
        with open(self.arq, "w", encoding="utf-8") as f:
            json.dump({"app": "memoria", "nome": "MemorIA", "url": url, "chave": "chave-de-teste",
                       "anotacoes": "/api/integracao/anotacoes", "painel": "/app/memoria_dev", **mais}, f)

    def rota(self, iid):
        h = Resposta()
        S.r_memoria_anotacoes(h, {"item": [iid]})
        return h.json

    def test_o_arquivo_so_vale_completo(self):
        self.assertIsNone(S.memoria_info(), "sem o arquivo")
        with open(self.arq, "w", encoding="utf-8") as f:
            f.write("{quebrado")
        self.assertIsNone(S.memoria_info(), "um arquivo que não é JSON")
        self.memoria(servidor=False, anotacoes=None)
        self.assertIsNone(S.memoria_info(), "sem a rota das anotações: o MemorIA sem Usar equipamentos")
        self.memoria(servidor=False, chave="")
        self.assertIsNone(S.memoria_info(), "sem a chave")
        self.memoria(servidor=False, anotacoes="http://outro/api")
        self.assertIsNone(S.memoria_info(), "a rota tem de ser do próprio MemorIA (/api/…)")
        self.memoria(servidor=False)
        self.assertEqual(S.memoria_info()["anotacoes"], "/api/integracao/anotacoes")

    def test_a_opcao_comeca_desligada(self):
        self.memoria(servidor=False)
        self.assertFalse(S.memoria_on(), "de início, desligada (De início, o básico)")
        S.aplicar_ajustes({"memoria": True})
        self.assertTrue(S.memoria_on())
        self.assertApiError(400, S.aplicar_ajustes, {"memoria": "sim"}, msg_part="verdadeiro ou falso")
        os.remove(self.arq)
        self.assertFalse(S.memoria_on(), "ligada aqui, mas o MemorIA não oferece mais")

    def test_o_painel_so_no_formato_do_home_assistant(self):
        self.memoria(servidor=False)
        self.assertEqual(S.memoria_painel(), "/app/memoria_dev")
        for ruim in ("https://fora.example/app/x", "/app/../x", "/app/X Y", 7):
            self.memoria(servidor=False, painel=ruim)
            self.assertIsNone(S.memoria_painel(), ruim)

    def test_a_rota_pede_ao_memoria_com_a_chave_e_limpa(self):
        self.memoria()
        S.aplicar_ajustes({"memoria": True})
        Memoria.resposta = {"ligado": True, "anotacoes": [
            {"bloco_id": "b-1", "bloco": "  Manutenção   da casa ", "cor": "azul", "folhas": 3, "titulo": "Filtro",
             "trecho": "Trocar  a cada  6 meses", "texto": "Trocar a cada 6 meses\r\n\r\n  Ana  comprou  \n", "atualizada": "2026-11-20T10:00:00-03:00",
             "papel": "quadriculado", "letra": "normal"},
            {"bloco_id": "b 2 <script>", "bloco": "Fora"},
            {"bloco_id": "b-3", "cor": "#ff0000", "folhas": True, "papel": "papiro", "letra": "x", "atualizada": "ontem", "arquivado": True},
            "não é um bloco"]}
        out = self.rota(self.it["id"])
        path, chave, app = Memoria.pedidos[-1]
        self.assertEqual((path, chave, app), (f"/api/integracao/anotacoes?item={self.it['id']}", "Bearer chave-de-teste", "InventarIA"))
        self.assertTrue(out["ligado"])
        a, b = out["anotacoes"]
        self.assertEqual((a["bloco"], a["cor"], a["folhas"], a["trecho"], a["atualizada"], a["papel"], a["letra"], a["arquivado"]),
                         ("Manutenção da casa", "azul", 3, "Trocar a cada 6 meses", "2026-11-20", "quadriculado", "normal", False))
        self.assertEqual(a["texto"], "Trocar a cada 6 meses\n\nAna comprou", "as linhas ficam, sem os espaços sobrando")
        self.assertEqual((b["bloco_id"], b["bloco"], b["cor"], b["folhas"], b["papel"], b["letra"], b["atualizada"], b["arquivado"]),
                         ("b-3", "Bloco", "", 0, "pautado", "mao", "", True), "o id ruim sai; o resto vale o de sempre")

    def test_desligado_la_vem_vazio(self):
        self.memoria()
        S.aplicar_ajustes({"memoria": True})
        Memoria.resposta = {"ligado": False, "anotacoes": [{"bloco_id": "b-1", "bloco": "Não aparece"}]}
        self.assertEqual(self.rota(self.it["id"]), {"anotacoes": [], "ligado": False})

    def test_a_rota_so_com_a_opcao_e_fora_dos_consumiveis(self):
        self.memoria()
        self.assertApiError(404, self.rota, self.it["id"])  # a opção desligada
        S.aplicar_ajustes({"memoria": True})
        self.assertApiError(404, self.rota, "nao-existe")
        cons = next((i for i in self.store.data["items"] if self.store.is_cons(i["room"])), None)
        if cons:
            self.assertApiError(404, self.rota, cons["id"])
        self.assertEqual(Memoria.pedidos, [], "nada foi pedido ao MemorIA")

    def test_os_erros_do_memoria(self):
        self.assertApiError(409, S.memoria_pedir, self.it["id"], msg_part="Usar equipamentos")
        self.memoria()
        Memoria.status = 401
        self.assertApiError(409, S.memoria_pedir, self.it["id"], msg_part="gravar a chave de novo")
        Memoria.status = 500
        self.assertApiError(502, S.memoria_pedir, self.it["id"], msg_part="Atualize o MemorIA")
        self.memoria(servidor=False)
        self.assertApiError(502, S.memoria_pedir, self.it["id"], msg_part="não respondeu")
