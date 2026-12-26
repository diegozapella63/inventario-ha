"""1.184.0: o central_ia.py sozinho (o mesmo arquivo do GerencIA; igual nos apps em Python, como o lib/correria.js dos apps
em Node), contra um CorrerIA de mentira em 127.0.0.1: o central.json, as opções, o corpo e os cabeçalhos, os anexos, o url
e depois o ip_url, o tempo esgotado, cada erro e a escolhida que saiu. 1.188.0 (o do GerencIA 1.173.0): o pesquisar.
Dados inventados."""
import base64
import json
import os
import tempfile
import time
import unittest

import _boot  # noqa: F401  (põe inventario/app no caminho e a pasta temporária dos testes)
import central_ia as C
from test_u_central import CorreriaFalso
from helpers import free_port

JPG = b"\xff\xd8\xff\xe0" + b"\1" * 300 + b"\xff\xd9"
B64 = "data:image/jpeg;base64," + base64.b64encode(JPG).decode()
LIDO = {"itens": [{"nome": "Cafeteira da Ana", "valor": 250}]}
USO = {"entrada": 1200, "saida": 300, "custo_usd": 0.0042}


def central(arq, url, ip_url=None, ia=("correria.claude", "correria.gemini"), rota="/api/central/gerar", gerar=None):
    os.makedirs(os.path.dirname(arq), exist_ok=True)
    nomes = {"correria.claude": "Claude (pelo CorrerIA)", "correria.gemini": "Gemini (pelo CorrerIA)"}
    with open(arq, "w", encoding="utf-8") as f:
        json.dump({"versao": 1, "url": url, "ip_url": ip_url, "gerar": gerar or {"rota": rota},
                   "ia": [{"id": i, "nome": nomes[i], "modelo": "modelo-" + i[9:]} for i in ia]}, f)
    return arq


def com_fala(arq, **mais):
    """O central.json do CorrerIA 1.164.0 com a chave do Gemini: ele também passa a fala para texto."""
    with open(arq, encoding="utf-8") as f:
        c = json.load(f)
    c["transcrever"] = {"id": "correria.gemini", "nome": "Gemini (pelo CorrerIA)", "modelo": "gemini-transcribe-1", "rota": "/api/central/transcrever", **mais}
    with open(arq, "w", encoding="utf-8") as f:
        json.dump(c, f)


class Lento(CorreriaFalso):
    """Responde depois de um tempo (o tempo esgotado do lado de cá)."""

    def __init__(self, segundos):
        super().__init__()
        self.responder = self.devagar
        self.segundos = segundos
        self.srv.handle_error = lambda *a: None  # quem pediu já desistiu: escrever a resposta falha, e tudo bem

    def devagar(self, corpo):
        time.sleep(self.segundos)
        return 200, {"data": "tarde"}, {}


class Modulo(unittest.TestCase):
    def setUp(self):
        self.arq = os.path.join(tempfile.mkdtemp(prefix="inv-central-"), "correria", "central.json")
        self.cr = CorreriaFalso()
        self.addCleanup(self.cr.fechar)
        self.cr.responder = lambda corpo: (200, {"data": LIDO, "ia": corpo["ia"], "modelo": "modelo-x", "uso": USO}, {})
        self.logs = []

    def gerar(self, ia="correria.claude", pedido=None, arquivos=(), timeout=5):
        return C.gerar(self.arq, ia, "chave-de-teste-1234", "inventario", pedido or {"task_name": "t", "instructions": "i"}, arquivos,
                       timeout=timeout, log=self.logs.append)

    def erro(self, resposta, **kw):
        self.cr.responder = resposta
        with self.assertRaises(C.Erro) as e:
            self.gerar(**kw)
        return e.exception.codigo, str(e.exception)

    def test_falar_pelo_gemini(self):
        """CorrerIA 1.164.0: o Gemini de lá na Fala para texto: o nome dele, o áudio em base64, o texto e cada erro."""
        pcm = b"\0\1" * 8000
        self.assertEqual((C.fala(None), C.fala(self.arq)), ("", ""), "a opção CorrerIA desligada; sem o arquivo")
        central(self.arq, self.cr.url)
        self.assertEqual(C.fala(self.arq), "", "o CorrerIA antigo, ou sem a chave do Gemini")
        for arq in (None, self.arq):
            with self.assertRaises(C.Erro) as e:
                C.transcrever(arq, "k", "app-x", pcm)
            self.assertEqual((e.exception.codigo, str(e.exception)), ("gone", C.saiu("correria.gemini")))
        com_fala(self.arq, rota="/x?y=1")
        self.assertEqual(C.fala(self.arq), "", "uma rota estranha não vale")
        com_fala(self.arq, nome=" ")
        self.assertEqual(C.fala(self.arq), "Gemini pelo CorrerIA", "o nome de reserva")
        com_fala(self.arq)
        self.assertEqual(C.fala(self.arq), "Gemini (pelo CorrerIA)")
        self.cr.responder = lambda corpo: (200, {"texto": " Comprar leite. ", "modelo": "gemini-transcribe-1", "uso": USO}, {})
        self.assertEqual(C.transcrever(self.arq, "chave-de-teste-1234", "app-x", pcm), {"texto": "Comprar leite.", "modelo": "gemini-transcribe-1", "uso": USO})
        rota, cab, corpo = self.cr.pedidos[-1]
        cab = {k.lower(): v for k, v in cab.items()}
        self.assertEqual((rota, cab["authorization"], cab["x-app"], list(corpo)), ("/api/central/transcrever", "Bearer chave-de-teste-1234", "app-x", ["audio"]))
        self.assertEqual(base64.b64decode(corpo["audio"]), pcm)
        for resposta, codigo, texto in (((503, {}, {}), "central_fora", "O Gemini pelo CorrerIA não respondeu. Tente de novo."),
                                        ((200, {"outro": 1}, {}), "formato", "O Gemini pelo CorrerIA não respondeu no formato esperado. Tente de novo."),
                                        ((429, {"espera": 120}, {}), "cota", "O limite do dia no CorrerIA acabou. Tente de novo em 2 min."),
                                        ((401, {}, {}), "central_negou", C.NEGOU)):
            self.cr.responder = lambda corpo, r=resposta: r
            with self.assertRaises(C.Erro) as e:
                C.transcrever(self.arq, "k", "app-x", pcm)
            self.assertEqual((e.exception.codigo, str(e.exception)), (codigo, texto))

    def test_o_arquivo_fica_ao_lado_da_pasta_do_app(self):
        self.assertEqual(C.arquivo("/share/inventario"), os.path.join("/share", "correria", "central.json"))
        self.assertEqual(C.arquivo("/share/inventario/"), os.path.join("/share", "correria", "central.json"))

    def test_ler_o_central_json(self):
        self.assertIsNone(C.ler(self.arq), "sem o arquivo: o CorrerIA sem chave nenhuma")
        os.makedirs(os.path.dirname(self.arq), exist_ok=True)
        for ruim in ("{", "[]", "3"):
            with open(self.arq, "w") as f:
                f.write(ruim)
            self.assertIsNone(C.ler(self.arq), ruim)
        central(self.arq, "http://correria:8099/", "http://10.0.0.5:8099")
        self.assertEqual(C.ler(self.arq), {"url": "http://correria:8099", "ip_url": "http://10.0.0.5:8099", "rota": "/api/central/gerar",
                                           "ia": [{"id": "correria.claude", "nome": "Claude (pelo CorrerIA)", "modelo": "modelo-claude"},
                                                  {"id": "correria.gemini", "nome": "Gemini (pelo CorrerIA)", "modelo": "modelo-gemini"}]})
        # só os dois ids, sem repetir; o nome de reserva; sem gerar, sem endereço ou com a rota estranha, nenhuma
        with open(self.arq, "w") as f:
            json.dump({"url": "http://x:1", "gerar": {"rota": "/g"}, "ia": [{"id": "correria.gemini", "nome": "  Gemini   lá "}, {"id": "correria.gemini"},
                                                                          {"id": "ai_task.outra"}, "x", {"id": "correria.claude", "nome": " ", "modelo": 3}]}, f)
        self.assertEqual(C.ler(self.arq)["ia"], [{"id": "correria.gemini", "nome": "Gemini lá", "modelo": ""},
                                                 {"id": "correria.claude", "nome": "Claude pelo CorrerIA", "modelo": ""}])
        for c in ({"url": "http://x:1", "ia": [{"id": "correria.claude"}]}, {"url": "ftp://x", "gerar": {"rota": "/g"}, "ia": [{"id": "correria.claude"}]},
                  {"url": "http://x:1", "gerar": {"rota": "/g?x=1"}, "ia": [{"id": "correria.claude"}]}, {"url": "http://x:1", "gerar": {"rota": "/g"}, "ia": {}}):
            with open(self.arq, "w") as f:
                json.dump(c, f)
            self.assertEqual(C.ler(self.arq)["ia"], [], c)
            self.assertEqual(C.opcoes(self.arq), [], c)

    def test_opcoes(self):
        self.assertEqual(C.opcoes(None), [], "a opção CorrerIA desligada no app")
        central(self.arq, self.cr.url, ia=("correria.gemini",))
        self.assertEqual(C.opcoes(self.arq), [{"id": "correria.gemini", "nome": "Gemini (pelo CorrerIA)", "imagens": True, "central": True,
                                               "modelo": "modelo-gemini"}])
        self.assertFalse(C.eh_central("ai_task.claude") or C.eh_central(None) or C.eh_central(["correria.claude"]))

    def test_espera_texto(self):
        for seg, txt in ((45, "45 s"), (44.2, "45 s"), (60, "1 min"), (700, "12 min"), (3600, "1 h"), (12000, "3 h 20 min"), ("90", "2 min"),
                         (0, ""), (-5, ""), (None, ""), ("depois", ""), (float("inf"), ""), (float("nan"), "")):
            self.assertEqual(C.espera_texto(seg), txt, seg)

    def test_o_corpo_e_os_cabecalhos(self):
        central(self.arq, self.cr.url)
        estrutura = {"itens": {"selector": {"object": {}}}}
        r = self.gerar("correria.gemini", {"task_name": "InventarIA: ler foto", "instructions": "Leia.", "structure": estrutura, "entity_id": "ignorado"})
        self.assertEqual(r, {"data": LIDO, "ia": "correria.gemini", "modelo": "modelo-x", "uso": USO})
        caminho, cab, corpo = self.cr.pedidos[-1][:3]
        self.assertEqual(caminho, "/api/central/gerar")
        self.assertEqual((cab["Authorization"], cab["X-App"]), ("Bearer chave-de-teste-1234", "inventario"))
        self.assertEqual(corpo, {"ia": "correria.gemini", "task_name": "InventarIA: ler foto", "instructions": "Leia.", "structure": estrutura},
                         "o mesmo pedido do ai_task.generate_data, sem o entity_id e sem anexos")
        self.assertFalse(any("chave-de-teste" in x for x in self.logs), "o log nunca tem a chave")
        self.cr.responder = lambda c: (200, {"data": "texto", "uso": {"entrada": "x", "saida": -3, "custo_usd": "0.5"}}, {})
        self.assertEqual(self.gerar(), {"data": "texto", "ia": "correria.claude", "modelo": "", "uso": {"entrada": 0, "saida": 0, "custo_usd": 0.5}})

    def test_1_188_0_pesquisar(self):
        """1.188.0 (o central_ia.py do GerencIA 1.173.0; o dono: «Sim, Claude ou Gemini»): o pesquisar só com o
        gerar.pesquisar true do central.json; o pedido leva "pesquisar": true e nenhum anexo (com eles, a central devolve
        400); sem o pesquisar no central.json (o CorrerIA antigo), é a escolhida que saiu e nada vai."""
        central(self.arq, self.cr.url)
        self.assertNotIn("pesquisar", C.ler(self.arq), "o CorrerIA antigo")
        self.assertEqual([x.get("pesquisar") for x in C.opcoes(self.arq)], [None, None])
        for p, esperado in ((True, {"pesquisar": True}), ("sim", {}), (1, {}), (False, {})):
            central(self.arq, self.cr.url, gerar={"rota": "/api/central/gerar", "pesquisar": p})
            self.assertEqual({k: v for k, v in C.ler(self.arq).items() if k == "pesquisar"}, esperado, p)
        central(self.arq, self.cr.url, gerar={"rota": "/api/central/gerar", "pesquisar": True})
        self.assertEqual([(x["id"], x.get("pesquisar")) for x in C.opcoes(self.arq)], [("correria.claude", True), ("correria.gemini", True)])
        estrutura = {"preco": {"selector": {"number": {}}}}
        r = C.gerar(self.arq, "correria.gemini", "chave-de-teste-1234", "inventario", {"task_name": "InventarIA: preço de mercado", "instructions": "Busque.",
                    "structure": estrutura}, [(JPG, "image/jpeg")], timeout=5, log=self.logs.append, pesquisar=True)
        self.assertEqual(r["data"], LIDO)
        self.assertEqual(self.cr.pedidos[-1][2], {"ia": "correria.gemini", "task_name": "InventarIA: preço de mercado", "instructions": "Busque.",
                                                  "structure": estrutura, "pesquisar": True}, "sem os anexos")
        self.gerar(arquivos=[(JPG, "image/jpeg")])
        self.assertEqual(("pesquisar" in self.cr.pedidos[-1][2], len(self.cr.pedidos[-1][2]["anexos"])), (False, 1), "sem pesquisar: como antes")
        central(self.arq, self.cr.url)
        n = len(self.cr.pedidos)
        with self.assertRaises(C.Erro) as e:
            C.gerar(self.arq, "correria.claude", "k", "inventario", {"instructions": "Busque."}, pesquisar=True)
        self.assertEqual((e.exception.codigo, str(e.exception)), ("gone", C.saiu("correria.claude")))
        self.assertEqual(len(self.cr.pedidos), n, "nada foi pedido")
        self.gerar()
        self.assertNotIn("pesquisar", self.cr.pedidos[-1][2], "o CorrerIA antigo, sem pesquisar: como antes")

    def test_o_mes_da_tabela_de_precos(self):
        # o precos_de do CorrerIA 1.141.0 passa quando é um mês
        central(self.arq, self.cr.url)
        for pd, esperado in (("2026-11", {"precos_de": "2026-11"}), ("2026-13", {}), ("novembro", {}), (202611, {}), (None, {})):
            self.cr.responder = lambda c, pd=pd: (200, {"data": "texto", "uso": {"custo_usd": 0.5, "precos_de": pd}}, {})
            self.assertEqual(self.gerar()["uso"], dict({"entrada": 0, "saida": 0, "custo_usd": 0.5}, **esperado), pd)

    def test_os_anexos_em_base64(self):
        central(self.arq, self.cr.url)
        pdf = b"%PDF-1.4 nota inventada"
        self.gerar(arquivos=[(JPG, "image/jpeg"), (pdf, "application/pdf", "  nota   da tv.pdf "), (B64, "image/png")])
        self.assertEqual(self.cr.pedidos[-1][2]["anexos"], [
            {"nome": "arquivo-1.jpg", "tipo": "image/jpeg", "base64": base64.b64encode(JPG).decode()},
            {"nome": "nota da tv.pdf", "tipo": "application/pdf", "base64": base64.b64encode(pdf).decode()},
            {"nome": "arquivo-3.png", "tipo": "image/png", "base64": base64.b64encode(JPG).decode()}])
        n = len(self.cr.pedidos)
        for arquivos in ([(JPG, "image/jpeg")] * 6, [(b"GIF", "image/bmp")], [("A" * (28 * 1024 * 1024), "image/jpeg")]):
            with self.assertRaises(C.Erro) as e:
                self.gerar(arquivos=arquivos)
            self.assertEqual((e.exception.codigo, str(e.exception)), ("invalid_format", C.LIMITE))
        self.assertEqual(len(self.cr.pedidos), n, "nada vai")
        self.assertEqual(C.anexos([(b"x", None)])[0]["tipo"], "image/jpeg", "sem o tipo: foto")

    def test_url_e_depois_o_ip_url(self):
        central(self.arq, f"http://127.0.0.1:{free_port()}", self.cr.url)
        self.assertEqual(self.gerar()["data"], LIDO, "o url não atende: vai pelo ip_url")
        central(self.arq, self.cr.url, self.cr.url)
        self.gerar()
        self.assertEqual(len(self.cr.pedidos), 2, "os dois iguais: uma vez só")

    def test_tempo_esgotado_nao_tenta_o_ip_url(self):
        lento = Lento(1.5)
        self.addCleanup(lento.fechar)
        central(self.arq, lento.url, self.cr.url)
        with self.assertRaises(C.Erro) as e:
            self.gerar(timeout=0.4)
        self.assertEqual((e.exception.codigo, str(e.exception)), ("central_fora", C.FORA))
        self.assertEqual(len(self.cr.pedidos), 0, "o CorrerIA pode já estar gerando: não pede de novo")
        self.assertIn("a central não respondeu", self.logs[-1])

    def test_a_resposta_cortada_nao_pede_de_novo(self):
        """1.226.0: a resposta que se corta no meio: o CorrerIA já gerou, e pelo outro endereço a casa pagava duas vezes. O erro
        cortado vale pelo código."""
        cortado = CorreriaFalso()
        self.addCleanup(cortado.fechar)
        cortado.responder = lambda c: (200, b'{"data": {', {"Content-Length": "5000"})
        central(self.arq, cortado.url, self.cr.url)
        with self.assertRaises(C.Erro) as e:
            self.gerar()
        self.assertEqual((e.exception.codigo, str(e.exception)), ("central_fora", C.FORA))
        self.assertEqual((len(cortado.pedidos), len(self.cr.pedidos)), (1, 0))
        cortado.responder = lambda c: (403, b'{"erro": "a cha', {"Content-Length": "5000"})
        with self.assertRaises(C.Erro) as e:
            self.gerar()
        self.assertEqual(e.exception.codigo, "central_negou")

    def test_ninguem_atende(self):
        central(self.arq, f"http://127.0.0.1:{free_port()}", f"http://127.0.0.1:{free_port()}")
        with self.assertRaises(C.Erro) as e:
            self.gerar()
        self.assertEqual(e.exception.codigo, "central_fora")

    def test_cada_erro(self):
        central(self.arq, self.cr.url)
        casos = [
            ((429, {"erro": "Limite do dia.", "espera": 12000}, {}), ("cota", "O limite do dia no CorrerIA acabou. Tente de novo em 3 h 20 min.")),
            ((429, {"erro": "Limite do dia."}, {"Retry-After": "45"}), ("cota", "O limite do dia no CorrerIA acabou. Tente de novo em 45 s.")),
            ((429, b"", {}), ("cota", "O limite do dia no CorrerIA acabou. Tente de novo mais tarde.")),
            ((403, {"erro": "Os apps não podem usar as chaves."}, {}), ("central_negou", C.NEGOU)),
            ((400, {"erro": "Anexo  grande demais."}, {}), ("central_recusou", "O CorrerIA recusou o pedido: Anexo grande demais.")),
            ((400, {}, {}), ("central_recusou", "O CorrerIA recusou o pedido.")),
            ((500, b"<html>", {}), ("central_fora", C.FORA)),
            ((200, b"nada de JSON", {}), ("formato", C.FORMATO)),
        ]
        for resp, esperado in casos:
            self.assertEqual(self.erro(lambda c, r=resp: r), esperado, resp)
        self.assertIn("respondeu 400 (Anexo grande demais)", "\n".join(self.logs), "o log diz o status e o erro do CorrerIA")

    def test_a_escolhida_saiu(self):
        msg = C.saiu("correria.claude")
        self.assertEqual(self.erro(lambda c: (200, {"data": 1}, {})), ("gone", msg), "sem o arquivo")
        with self.assertRaises(C.Erro) as e:
            C.gerar(None, "correria.gemini", "k", "inventario", {})
        self.assertEqual(str(e.exception), msg.replace("Claude", "Gemini"), "a opção CorrerIA desligada no app")
        self.assertEqual(self.cr.pedidos, [], "nada foi pedido")
        self.assertIn("O CorrerIA não está mais", C.saiu("outra"))


if __name__ == "__main__":
    unittest.main()
