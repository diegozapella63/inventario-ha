"""1.184.0: o Claude e o Gemini do CorrerIA nas caixas de seleção das IAs (central_ia.py, o mesmo arquivo do GerencIA, e o
caminho único do server.py, o ia_gerar), contra um CorrerIA de mentira em 127.0.0.1 (sem rede): as caixas com e sem o
central.json e a opção CorrerIA, o corpo e os cabeçalhos, cada uso da IA (ler foto, identificar, Conversa com e sem
arquivo, Falar, prints dos apps, triagem, ler o consumível), a escolhida que saiu (nunca outra no lugar), a de pesquisar
(não busca na web), os erros e o Uso da IA com os tokens de verdade e o custo. 1.188.0: a de pesquisar pelo CorrerIA que
pesquisa (o gerar.pesquisar do central.json): cada busca na internet com o "pesquisar" e sem anexos; com o CorrerIA antigo,
como antes. Dados inventados."""
import base64
import json
import os
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

from _boot import UnitBase, helpers, server as S
import central_ia as C  # noqa: E402  (o _boot põe inventario/app no caminho)

USO = {"entrada": 1200, "saida": 300, "custo_usd": 0.0042}
LIDO = {"items": [{"name": "Luminária de mesa", "details": "Luminária articulada preta.", "cat": "moveis", "qty": "1", "value": 120,
                   "zone": "", "existing": "", "confidence": "alta"}]}
SAIU = "O Claude pelo CorrerIA não está mais disponível. Ligue em Mais › Configurações › Integrações › CorrerIA e confira as Chaves para os apps no CorrerIA."


class CorreriaFalso:
    """O CorrerIA de mentira: responder(corpo) -> (status, json ou bytes, cabeçalhos); guarda os pedidos (caminho,
    cabeçalhos, corpo) em .pedidos."""

    def __init__(self):
        self.responder = lambda corpo: (200, {"data": LIDO, "ia": corpo["ia"], "modelo": "modelo-x", "uso": USO}, {})
        self.pedidos = []
        dono = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                corpo = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
                dono.pedidos.append((self.path, dict(self.headers), corpo))
                status, resp, cab = dono.responder(corpo)
                dados = resp if isinstance(resp, bytes) else json.dumps(resp).encode()
                self.send_response(status)
                for k, v in dict({"Content-Type": "application/json"}, **cab).items():
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(dados)))
                self.end_headers()
                self.wfile.write(dados)

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.srv.daemon_threads = True
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}"
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def fechar(self):
        self.srv.shutdown()
        self.srv.server_close()


def central(arq, url, ia=("correria.claude", "correria.gemini"), pesquisar=False):
    """O central.json como o CorrerIA grava (os nomes de lá: o app mostra o nome de todos os apps). pesquisar: o do CorrerIA
    1.138.0 (o gerar.pesquisar); sem ele, o CorrerIA antigo."""
    os.makedirs(os.path.dirname(arq), exist_ok=True)
    nomes = {"correria.claude": "Claude (pelo CorrerIA)", "correria.gemini": "Gemini (pelo CorrerIA)"}
    with open(arq, "w", encoding="utf-8") as f:
        json.dump({"versao": 1, "url": url, "ip_url": None, "gerar": {"rota": "/api/central/gerar", **({"pesquisar": True} if pesquisar else {})},
                   "ia": [{"id": i, "nome": nomes[i], "modelo": "modelo-" + i[9:]} for i in ia]}, f)
    return arq


def com_fala(arq, **mais):
    """O central.json do CorrerIA 1.164.0 com a chave do Gemini: ele também passa a fala para texto."""
    with open(arq, encoding="utf-8") as f:
        c = json.load(f)
    c["transcrever"] = {"id": "correria.gemini", "nome": "Gemini (pelo CorrerIA)", "modelo": "gemini-transcribe-1", "rota": "/api/central/transcrever", **mais}
    with open(arq, "w", encoding="utf-8") as f:
        json.dump(c, f)


class ComCorreria(UnitBase):
    """O server.py com um Home Assistant de mentira (com uma tarefa de IA) e o CorrerIA de mentira; a opção CorrerIA ligada."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._ha = helpers.FakeHA(media_root=S.MEDIA_ROOT)
        cls.addClassCleanup(cls._ha.stop)
        cls.cr = CorreriaFalso()
        cls.addClassCleanup(cls.cr.fechar)

    def setUp(self):
        super().setUp()
        ha = self.ha = self._ha
        with ha.lock:
            ha.requests.clear()
        ha.ai_error = None
        ha.ai_reply = lambda kind, payload: json.dumps(LIDO)
        self.cr.pedidos.clear()
        self.cr.responder = lambda corpo: (200, {"data": LIDO, "ia": corpo["ia"], "modelo": "modelo-x", "uso": USO}, {})
        self.arq = central(os.path.join(S.SHARE_DIR, "..", "correria-teste", "central.json"), self.cr.url)
        for alvo, v in (("SUPERVISOR_TOKEN", ha.token), ("HA_API", ha.api), ("HA_WS", ha.ws), ("CENTRAL_ARQ", self.arq)):
            p = mock.patch.object(S, alvo, v)
            p.start()
            self.addCleanup(p.stop)
        self.store.settings["correria"] = True

    def ajustar(self, **kw):
        self.store.settings.update(kw)

    def pedidos_ha(self):
        return self.ha.calls("POST", "/core/api/services/ai_task/generate_data")

    def pasta_media(self):
        d = os.path.join(S.MEDIA_ROOT, S.AI_TMP_REL)
        return os.listdir(d) if os.path.isdir(d) else []


class FalarPeloGemini(ComCorreria):
    def setUp(self):
        super().setUp()
        S._voice_cache["at"] = 0.0
        self.addCleanup(S._voice_cache.update, at=0.0)

    def test_1_221_0_a_opcao_o_texto_e_os_erros(self):
        """O Gemini do CorrerIA na Fala para texto: mais uma opção da lista, só para quem a escolhe; o áudio vai ao CorrerIA, e
        os tokens e o custo ficam no Uso da IA."""
        pcm, casa = b"\0\1" * 8000, ["stt.faster_whisper", "stt.home_assistant_cloud"]
        ids = lambda: [e["id"] for e in S.voice_status()["engines"]]  # noqa: E731
        self.assertEqual(ids(), casa, "o CorrerIA sem a chave do Gemini")
        com_fala(self.arq)
        self.assertEqual(S.voice_status()["engines"][2:], [{"id": "correria.gemini", "name": "Gemini pelo CorrerIA"}], "no fim, com o nome das caixas das IAs")
        self.assertEqual(S.voice_status()["engine"], "stt.home_assistant_cloud", "o automático nunca é o Gemini")
        with self.assertRaises(S.ApiError):
            S.aplicar_ajustes({"voice_stt": "correria.claude"})
        S.aplicar_ajustes({"voice_stt": "correria.gemini"})
        st = S.voice_status()
        self.assertEqual((st["ready"], st["engine"], st["name"], st["selected"], st["missing"], ids()),
                         (True, "correria.gemini", "Gemini pelo CorrerIA", "correria.gemini", False, casa + ["correria.gemini"]))
        self.cr.responder = lambda corpo: (200, {"texto": "Sofá cinza.", "uso": USO}, {})
        self.assertEqual(S.voice_text(pcm), {"text": "Sofá cinza.", "engine": "correria.gemini", "name": "Gemini pelo CorrerIA"})
        rota, _, corpo = self.cr.pedidos[-1]
        self.assertEqual((rota, base64.b64decode(corpo["audio"])), ("/api/central/transcrever", pcm))
        c = S.usage_summary()["recent"][0]
        self.assertEqual((c["kind"], c["entity"], c["tokens"], c["custo_usd"], c["result"]), ("voz", "correria.gemini", 1500, 0.0042, "ok"))
        for resposta, status, texto, fim in (((200, {"texto": " ", "uso": USO}, {}), 422, "Não entendi. Tente de novo, mais perto do microfone.", "ok"),
                                             ((429, {"espera": 120}, {}), 429, "O limite do dia no CorrerIA acabou. Tente de novo em 2 min.", "cota"),
                                             ((503, {}, {}), 502, "O Gemini pelo CorrerIA não respondeu. Tente de novo.", "erro")):
            self.cr.responder = lambda corpo, r=resposta: r
            with self.assertRaises(S.ApiError) as e:
                S.voice_text(pcm)
            self.assertEqual((e.exception.status, e.exception.msg, S.usage_summary()["recent"][0]["result"]), (status, texto, fim))
        self.ajustar(correria=False)
        st = S.voice_status()
        self.assertEqual((st["engine"], st["selected"], st["missing"], ids()), ("stt.home_assistant_cloud", "correria.gemini", True, casa),
                         "a que saiu: o automático, e a tela diz")

    def test_sem_fala_para_texto_no_home_assistant(self):
        com_fala(self.arq)
        with mock.patch.object(S, "stt_entities", return_value=[]), mock.patch.object(S, "ha_ws", return_value={}):
            st = S.voice_status()
            self.assertEqual((st["ready"], [e["id"] for e in st["engines"]]), (False, ["correria.gemini"]), "dá para escolher o Gemini")
            self.ajustar(voice_stt="correria.gemini")
            self.assertTrue(S.voice_status()["ready"])


class Caixas(ComCorreria):
    def test_com_e_sem_o_central_json_e_a_opcao(self):
        nomes = lambda: [(e["id"], e["name"], e.get("central", False)) for e in S.ai_status()["entities"]]  # noqa: E731
        ha = [(e["id"], e["name"], False) for e in S.ai_entities()[0]]
        self.assertEqual(nomes(), ha + [("correria.claude", "Claude pelo CorrerIA", True), ("correria.gemini", "Gemini pelo CorrerIA", True)],
                         "as do Home Assistant e, no fim, as do CorrerIA, com o nome de todos os apps (curto, cabe no celular)")
        self.assertTrue(all(e["attachments"] for e in S.ai_centrais()), "o Claude e o Gemini leem fotos e PDFs")
        os.remove(self.arq)
        self.assertEqual(nomes(), ha, "sem o central.json")
        central(self.arq, self.cr.url, ia=("correria.gemini",))
        self.assertEqual(nomes()[len(ha):], [("correria.gemini", "Gemini pelo CorrerIA", True)], "só o que o central.json lista")
        self.ajustar(correria=False)
        self.assertEqual(nomes(), ha, "a opção CorrerIA desligada: nada do CorrerIA")
        self.assertEqual(S.ai_centrais(), [])
        with mock.patch.object(S, "AI_MOCK", True):
            self.ajustar(correria=True)
            self.assertEqual([e["id"] for e in S.ai_status()["entities"]], ["ai_task.simulado", "correria.gemini"], "com a IA simulada (os visuais)")

    def test_sem_escolher_vale_a_padrao_do_home_assistant(self):
        self.ha.states = [s for s in self.ha.states if not s["entity_id"].startswith("ai_task.")]
        st = S.ai_status()
        self.assertEqual((st["ready"], st["reason"]), (False, "no_entity"), "o CorrerIA só quando escolhido")
        self.ajustar(ai_chat="correria.claude")
        st = S.ai_status()
        self.assertEqual((st["ready"], st["reason"], st["chat"], st["gone"]), (True, None, "correria.claude", ""))
        with mock.patch.object(S, "ha_request", side_effect=S.ApiError(504, "O Home Assistant não respondeu.")):
            st = S.ai_status()
            self.assertEqual((st["reason"], [e["id"] for e in st["entities"]]), ("error", ["correria.claude", "correria.gemini"]),
                             "o Home Assistant fora: as do CorrerIA continuam na caixa")

    def test_o_que_cada_caixa_aceita(self):
        # 1.188.0: também a de pesquisar (pelo CorrerIA que pesquisa); 1.190.0: o busca_ia saiu (a busca usa a de pesquisar)
        S.aplicar_ajustes({"ai_chat": "correria.claude", "ai_entity": "correria.gemini", "ai_search": "correria.claude", "busca_ia": "correria.gemini"})
        self.assertEqual([self.store.settings[k] for k in ("ai_chat", "ai_entity", "ai_search")], ["correria.claude", "correria.gemini", "correria.claude"])
        self.assertNotIn("busca_ia", self.store.settings, "não grava mais")
        for k, v in (("ai_search", "correria.outra"), ("ai_chat", "correria.outra"), ("ai_entity", "correria.claude.x")):
            self.assertApiError(400, S.aplicar_ajustes, {k: v}, msg_part="Entidade de IA inválida")

    def test_a_escolhida_que_saiu_nunca_vira_outra(self):
        self.ajustar(ai_chat="correria.claude")
        os.remove(self.arq)
        st = S.ai_status()
        self.assertEqual((st["ready"], st["reason"], st["chat"], st["gone"], st["missing"]), (False, "gone", "correria.claude", SAIU, ""),
                         "fica escolhida e o cartão diz por quê")
        self.assertEqual(S.chat_entity(), "correria.claude")
        e = self.assertApiError(409, S.ai_chat, {"messages": [{"role": "user", "text": "oi"}]}, None)
        self.assertEqual(e.msg, SAIU)
        self.assertEqual((self.pedidos_ha(), self.cr.pedidos), ([], []), "nem o Home Assistant nem o CorrerIA")
        # a opção desligada aqui: o mesmo
        central(self.arq, self.cr.url)
        self.ajustar(correria=False)
        self.assertEqual(S.ai_status()["gone"], SAIU)
        self.assertApiError(409, S.ai_from_speech, {"text": "uma cadeira"}, msg_part="não está mais disponível")
        self.assertEqual((self.pedidos_ha(), self.cr.pedidos), ([], []))
        # a de fotos pelo Home Assistant continua pronta; o cartão ainda diz da de conversar
        self.ajustar(ai_entity="ai_task.google_ai_task")
        st = S.ai_status()
        self.assertEqual((st["ready"], st["reason"], st["gone"]), (True, None, SAIU))
        # a do Home Assistant que saiu: como antes (vale a de conversar e o cartão diz)
        self.ajustar(correria=True, ai_chat="", ai_entity="ai_task.que_saiu")
        st = S.ai_status()
        self.assertEqual((st["missing"], st["selected"], st["gone"]), ("ai_task.que_saiu", "", ""))

    def test_com_o_correria_antigo_a_de_pesquisar_nao_vai_pelo_correria(self):
        """O CorrerIA sem o pesquisar no central.json: a de pesquisar vazia com a de conversar pelo CorrerIA para (1.188.0: o
        texto diz para atualizar o CorrerIA)."""
        self.ajustar(ai_chat="correria.claude")
        e = self.assertApiError(409, S.search_entity)
        self.assertEqual(e.msg, "Para o Claude pelo CorrerIA pesquisar na internet, atualize o CorrerIA. Ou escolha a IA Para pesquisar "
                                "na internet em Mais › Configurações › Integrações.")
        self.ajustar(ai_search="conversation.google_generative_ai")
        self.assertEqual(S.search_entity(), "conversation.google_generative_ai")


# o que a central de mentira devolve a cada busca na internet (pelo nome da tarefa)
RESPOSTAS = {"InventarIA: Buscar foto na internet": {"paginas": ["https://loja.example/cafeteira-ab12"]},
             "InventarIA: Novidades dos equipamentos": {"produto": "Cafeteira Marca X AB12", "novidades": []},
             "InventarIA: Novidades dos apps": {"produto": "App de exemplo", "novidades": []},
             "InventarIA: Recursos dos equipamentos": {"recursos": [{"nome": "Timer", "detalhe": "Desliga sozinha."}]},
             "InventarIA: Avaliar item com IA": {"nota": 4, "resumo": "Boa para o dia a dia."},
             "InventarIA: Preço de mercado do item": {"preco_medio": 980, "preco_min": 850, "preco_max": 1100, "resumo": "A média dos anúncios."}}
PESQUISAS = list(RESPOSTAS)


class Pesquisar(ComCorreria):
    """1.188.0 (o dono: «no inventaria não deveria aparecer no para pesquisar na internet o Claude pelo Correria?»; «Sim,
    Claude ou Gemini»): com o CorrerIA que pesquisa, o Claude e o Gemini de lá também na caixa de pesquisar, e cada busca na
    internet vai com o "pesquisar" e sem anexos; com o CorrerIA antigo, como antes."""

    def setUp(self):
        super().setUp()
        central(self.arq, self.cr.url, pesquisar=True)
        self.cr.responder = lambda c: (200, {"data": RESPOSTAS.get(c["task_name"], LIDO), "ia": c["ia"], "modelo": "modelo-x", "uso": USO}, {})
        self.it = self.store.create_items([{"room": "sala", "name": "Cafeteira Marca X AB12", "cat": "eletronicos"}], "Ana")[0]

    def buscas(self, entity):
        """Cada uso da IA de pesquisar: as fotos da internet, as novidades de um equipamento e de um app, os recursos, o parecer
        e o preço de mercado."""
        S.ai_find_pages("Cafeteira", "", entity)
        S.ai_find_news("Cafeteira", "", entity)
        S.ai_find_app_news("App de exemplo", "com.exemplo.app", entity)
        S.ai_find_rec("Cafeteira", "", entity)
        S.ai_find_par(self.it, entity)
        S.ai_find_merc(self.it, entity)

    def test_a_caixa_de_pesquisar_so_com_o_correria_que_pesquisa(self):
        pesq = lambda: [(e["id"], e.get("pesquisar")) for e in S.ai_status()["entities"] if e.get("central")]  # noqa: E731
        self.assertEqual(pesq(), [("correria.claude", True), ("correria.gemini", True)])
        central(self.arq, self.cr.url)
        self.assertEqual(pesq(), [("correria.claude", None), ("correria.gemini", None)], "o CorrerIA antigo")
        self.ajustar(ai_search="correria.gemini")
        st = S.ai_status()
        self.assertEqual((st["ready"], st["search"], st["gone"]), (True, "correria.gemini", C.saiu("correria.gemini")),
                         "a escolhida que perdeu o pesquisar é a que saiu: fica escolhida e o cartão diz por quê")
        central(self.arq, self.cr.url, pesquisar=True)
        self.assertEqual(S.ai_status()["gone"], "")
        self.ajustar(ai_search="", ai_chat="correria.gemini")
        central(self.arq, self.cr.url)
        self.assertEqual(S.ai_status()["gone"], "", "para conversar, o mesmo Gemini continua valendo")

    def test_cada_pesquisa_vai_com_o_pesquisar(self):
        self.ajustar(ai_search="correria.claude")
        self.assertEqual(S.search_entity(), "correria.claude")
        self.buscas(S.search_entity())
        self.assertEqual([(c["task_name"], c["ia"], c.get("pesquisar"), "anexos" in c) for _, _, c in self.cr.pedidos],
                         [(t, "correria.claude", True, False) for t in PESQUISAS])
        self.assertEqual(self.pedidos_ha(), [], "nada pelo Home Assistant")
        self.assertEqual(S.usage_summary()["today"]["entities"], {"correria.claude": 6}, "no Uso da IA, com o Claude")
        # a de conversar pelo CorrerIA (o Falar, a Conversa): sem o pesquisar
        self.ajustar(ai_chat="correria.gemini")
        S.ai_from_speech({"text": "uma luminária"})
        S.ai_chat({"messages": [{"role": "user", "text": "oi"}]}, None)
        self.assertEqual([c.get("pesquisar") for _, _, c in self.cr.pedidos[-2:]], [None, None])
        # a vazia é a de conversar: pelo CorrerIA que pesquisa, com o pesquisar
        self.ajustar(ai_search="")
        self.assertEqual(S.search_entity(), "correria.gemini")
        S.ai_find_merc(self.it, S.search_entity())
        self.assertEqual((self.cr.pedidos[-1][2]["ia"], self.cr.pedidos[-1][2].get("pesquisar")), ("correria.gemini", True))
        # pelo Home Assistant, como antes
        self.ajustar(ai_search="ai_task.google_ai_task")
        self.ha.ai_reply = lambda kind, payload: json.dumps(RESPOSTAS["InventarIA: Preço de mercado do item"])
        n = len(self.cr.pedidos)
        S.ai_find_merc(self.it, S.search_entity())
        self.assertEqual(len(self.cr.pedidos), n)
        self.assertEqual((self.pedidos_ha()[-1]["body"]["entity_id"], "pesquisar" in self.pedidos_ha()[-1]["body"]), ("ai_task.google_ai_task", False))

    def test_com_o_correria_antigo_como_antes(self):
        central(self.arq, self.cr.url)
        self.ajustar(ai_search="correria.claude")
        self.assertEqual(S.search_entity(), "correria.claude", "a escolhida fica escolhida")
        for buscar in (lambda: S.ai_find_merc(self.it, S.search_entity()), lambda: S.ai_find_pages("Cafeteira", "", S.search_entity())):
            e = self.assertApiError(409, buscar)
            self.assertEqual(e.msg, SAIU)
        self.assertEqual((self.cr.pedidos, self.pedidos_ha()), ([], []), "nada vai, nem outra IA no lugar")
        self.ajustar(ai_search="", ai_chat="correria.claude")
        self.assertApiError(409, S.search_entity, msg_part="atualize o CorrerIA")
        self.ajustar(correria=False, ai_search="correria.claude")
        central(self.arq, self.cr.url, pesquisar=True)
        self.assertApiError(409, S.ai_find_merc, self.it, S.search_entity(), msg_part="não está mais disponível")
        self.assertEqual(self.cr.pedidos, [], "a opção CorrerIA desligada aqui: a escolhida saiu")

    def test_a_ia_simulada_so_faz_as_vezes_do_home_assistant(self):
        with mock.patch.object(S, "AI_MOCK", True), mock.patch.object(S.time, "sleep", lambda s: None):
            self.ajustar(ai_search="correria.gemini")
            self.buscas(S.search_entity())
            self.assertEqual(len(self.cr.pedidos), len(PESQUISAS), "o Gemini do CorrerIA vai de verdade à central")
            self.ajustar(ai_search="")
            S.ai_find_merc(self.it, S.search_entity())
            S.ai_find_app_news("App de exemplo", "com.exemplo.app", S.search_entity())
            self.assertEqual(len(self.cr.pedidos), len(PESQUISAS), "a simulada responde as outras")

    def test_sem_a_busca_na_web_tente_de_novo(self):
        """Pelo CorrerIA, a busca vai ligada no pedido: o erro não manda ligar a busca no Home Assistant."""
        self.ajustar(ai_search="correria.claude")
        self.cr.responder = lambda c: (200, {"data": {"erro": "sem_busca"}, "uso": USO}, {})
        for buscar in (lambda e: S.ai_find_pages("Cafeteira", "", e), lambda e: S.ai_find_news("Cafeteira", "", e),
                       lambda e: S.ai_find_rec("Cafeteira", "", e), lambda e: S.ai_find_par(self.it, e), lambda e: S.ai_find_merc(self.it, e)):
            e = self.assertApiError(502, buscar, S.search_entity())
            self.assertEqual(e.msg, "A IA não usou a busca na web. Tente de novo.")
        self.cr.responder = lambda c: (200, {"data": "Não achei nada.", "uso": USO}, {})
        for buscar in (lambda e: S.ai_find_pages("Cafeteira", "", e), lambda e: S.ai_find_news("Cafeteira", "", e)):
            self.assertEqual(self.assertApiError(502, buscar, S.search_entity()).msg, "A IA respondeu sem usar a busca na web. Tente de novo.")
        self.assertIn("Enable web search", S.como_buscar("ai_task.google_ai_task"), "pelo Home Assistant, como ligar a busca lá")


class PeloCorreria(ComCorreria):
    def test_o_nome_de_cada_uso_e_o_da_tela(self):
        """1.206.0 (o dono: "precisa ser claro o que é, estamos falando de custos"): o pedido ao CorrerIA vai com o nome
        do Uso da IA daqui, e os dois nomes são os mesmos do USAGE_KIND da tela."""
        import re
        js = open(os.path.join(os.path.dirname(S.__file__), "web", "app.js"), encoding="utf-8").read()
        bloco = re.search(r"const USAGE_KIND = \{(.*?)\};", js, re.S).group(1)
        tela = dict(re.findall(r'(\w+): "([^"]+)"', bloco))
        self.assertEqual(S.NOME_DO_USO, tela)

    def test_a_conversa_pelo_claude(self):
        self.ajustar(ai_chat="correria.claude")
        self.cr.responder = lambda c: (200, {"data": "A sala tem 6 itens.", "uso": USO}, {})
        r = S.ai_chat({"messages": [{"role": "user", "text": "quantos itens na sala?"}]}, "Ana")
        self.assertEqual((r["reply"], r["entity"]), ("A sala tem 6 itens.", "correria.claude"))
        caminho, cab, corpo = self.cr.pedidos[-1]
        self.assertEqual(caminho, "/api/central/gerar")
        self.assertEqual((cab["Authorization"], cab["X-App"]), ("Bearer " + S.CORRERIA.chave(), "inventario"), "a chave do correria.json daqui")
        self.assertEqual((corpo["ia"], corpo["task_name"], "anexos" in corpo), ("correria.claude", "InventarIA: Conversa por chat", False))
        self.assertTrue(corpo["instructions"].startswith(S.IA_SO_MATERIAL), "a guarda na frente, como sempre")
        self.assertIn("quantos itens na sala?", corpo["instructions"])
        self.assertEqual(self.pedidos_ha(), [], "o Home Assistant não é chamado")

    def test_a_conversa_com_arquivos_vai_pela_de_fotos_em_base64(self):
        self.ajustar(ai_chat="ai_task.google_ai_task", ai_entity="correria.gemini")
        jpg = base64.b64encode(helpers.jpeg()).decode()
        self.cr.responder = lambda c: (200, {"data": {"resposta": "É uma televisão."}}, {})
        r = S.ai_chat({"messages": [{"role": "user", "text": "o que é?"}], "anexos": [{"nome": "nota da Ana.jpg", "b64": jpg}]}, None)
        self.assertEqual((r["reply"], r["entity"]), ("É uma televisão.", "correria.gemini"))
        a = self.cr.pedidos[-1][2]["anexos"]
        self.assertEqual(a, [{"nome": "arquivo-1.jpg", "tipo": "image/jpeg", "base64": jpg}], "o nome do arquivo não vai")
        self.assertEqual(self.pasta_media(), [], "nada na pasta media")
        # mais de 5: o limite do CorrerIA, dito antes de ir
        n = len(self.cr.pedidos)
        e = self.assertApiError(400, S.ai_chat, {"messages": [{"role": "user", "text": "e estas?"}], "anexos": [{"b64": jpg}] * 6}, None)
        self.assertEqual(e.msg, C.LIMITE)
        self.assertEqual(len(self.cr.pedidos), n)
        # sem arquivo, a de conversar, pelo Home Assistant
        self.ha.ai_reply = lambda kind, payload: "Pelo Home Assistant."
        self.assertEqual(S.ai_chat({"messages": [{"role": "user", "text": "oi"}]}, None)["reply"], "Pelo Home Assistant.")
        self.assertEqual(len(self.pedidos_ha()), 1)

    def test_ler_a_foto_e_identificar(self):
        self.ajustar(ai_entity="correria.gemini")
        r = S.ai_identify({"file": "sala-1.jpg", "mode": "single", "room": "sala"})
        self.assertEqual((r["items"][0]["name"], r["entity"]), ("Luminária de mesa", "correria.gemini"))
        corpo = self.cr.pedidos[-1][2]
        with open(os.path.join(S.PHOTOS_DIR, "sala-1.jpg"), "rb") as f:
            self.assertEqual(corpo["anexos"], [{"nome": "arquivo-1.jpg", "tipo": "image/jpeg", "base64": base64.b64encode(f.read()).decode()}])
        self.assertEqual(corpo["task_name"], "InventarIA: Digitalizar com IA")
        # o identificar: as fotos do item (até 4)
        it = next(i for i in self.store.data["items"] if len([f for f in (i.get("photos") or []) if S.photo_exists(f)]) >= 1)
        self.cr.responder = lambda c: (200, {"data": {"name": "Sofá retrátil", "details": "Sofá de tecido.", "cat": "moveis", "value": 900}, "uso": USO}, {})
        r = S.ai_identificar_item({"item": it["id"]})
        self.assertEqual((r["item"]["name"], r["entity"]), ("Sofá retrátil", "correria.gemini"))
        self.assertEqual(self.cr.pedidos[-1][2]["task_name"], "InventarIA: Identificar item pela foto")
        self.assertEqual((self.pedidos_ha(), self.pasta_media()), ([], []))
        # sem a pasta media, o CorrerIA continua lendo (a pasta é só da tarefa de IA do Home Assistant)
        with mock.patch.object(S, "MEDIA_ROOT", os.path.join(S.MEDIA_ROOT, "nao-existe")):
            self.assertEqual(S.ai_identify({"file": "sala-1.jpg", "mode": "single"})["entity"], "correria.gemini")
            self.ajustar(ai_entity="ai_task.google_ai_task")
            self.assertApiError(500, S.ai_identify, {"file": "sala-1.jpg", "mode": "single"}, msg_part="pasta de mídia")
            self.assertApiError(500, S.ai_identificar_item, {"item": it["id"]}, msg_part="pasta de mídia")

    def test_falar_triagem_prints_e_o_consumivel(self):
        self.ajustar(ai_chat="correria.claude")
        r = S.ai_from_speech({"text": "uma luminária de mesa de cento e vinte reais"})
        self.assertEqual(r["items"][0]["name"], "Luminária de mesa")
        self.assertEqual(self.cr.pedidos[-1][2]["task_name"], "InventarIA: Falar os itens")
        # a triagem das novidades (sem busca na web): pela de conversar
        part = [{"id": i["id"], "name": i["name"], "details": ""} for i in self.store.data["items"][:3]]
        self.cr.responder = lambda c: (200, {"data": {"conferir": [part[0]["id"]]}}, {})
        self.assertEqual(S.ai_triage(part), {part[0]["id"]})
        # os prints dos apps: pela de ler fotos (vazia: a de conversar)
        self.store.settings.update(news=True, news_apps=True)
        png = base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"\0" * 40).decode()
        self.cr.responder = lambda c: (200, {"data": {"apps": [{"nome": "Mapa Fácil", "pacote": "ia.mapa_facil"}]}}, {})
        got = S.apps_ler({"fotos": [png], "texto": "e o Mapa Fácil"})["apps"]
        self.assertEqual([x["nome"] for x in got], ["Mapa Fácil"])
        self.assertEqual([a["tipo"] for a in self.cr.pedidos[-1][2]["anexos"]], ["image/png"])
        # o Substituir de um consumível lê a mensagem colada
        self.store.settings["consumiveis"] = True
        self.cr.responder = lambda c: (200, {"data": {"items": [{"name": "Pasta térmica 4 g", "details": "Pasta para o processador.", "cat": "c-outros", "dur": 365}]}}, {})
        self.assertEqual(S.ai_ler_consumivel({"texto": "chegou a pasta térmica"})["item"]["name"], "Pasta térmica 4 g")
        self.assertEqual(self.cr.pedidos[-1][2]["task_name"], "InventarIA: Ler foto do consumível")
        self.assertEqual(self.pedidos_ha(), [])

    def test_a_ia_simulada_so_faz_as_vezes_do_home_assistant(self):
        with mock.patch.object(S, "AI_MOCK", True), mock.patch.object(S.time, "sleep", lambda s: None):
            self.ajustar(ai_chat="correria.claude")
            self.cr.responder = lambda c: (200, {"data": "Do CorrerIA de mentira."}, {})
            self.assertEqual(S.ai_chat({"messages": [{"role": "user", "text": "oi"}]}, None)["reply"], "Do CorrerIA de mentira.")
            self.ajustar(ai_chat="")
            self.assertEqual(S.ai_chat({"messages": [{"role": "user", "text": "oi"}]}, None)["reply"], S.MOCK_CHAT)
        self.assertEqual(len(self.cr.pedidos), 1)

    def test_os_erros_com_o_texto_para_a_pessoa(self):
        self.ajustar(ai_chat="correria.claude")
        casos = [((429, {"erro": "Limite.", "espera": 700}, {}), 429, "O limite do dia no CorrerIA acabou. Tente de novo em 12 min."),
                 ((401, {"erro": "A chave não confere."}, {}), 502, C.NEGOU),
                 ((400, {"erro": "Pedido estranho."}, {}), 502, "O CorrerIA recusou o pedido: Pedido estranho."),
                 ((503, {"erro": "Sem a chave."}, {}), 502, C.FORA),
                 ((200, {"texto": "sem data"}, {}), 502, C.FORMATO)]
        for resp, status, msg in casos:
            self.cr.responder = lambda c, r=resp: r
            e = self.assertApiError(status, S.ai_chat, {"messages": [{"role": "user", "text": "oi"}]}, None)
            self.assertEqual(e.msg, msg, resp)
        self.assertEqual(self.pedidos_ha(), [], "nunca outra IA no lugar")


class UsoDaIA(ComCorreria):
    def test_os_tokens_de_verdade_e_o_custo(self):
        self.ajustar(ai_chat="correria.claude")
        S.ai_from_speech({"text": "uma luminária"})
        c = S.usage_summary()["recent"][0]
        self.assertEqual((c["kind"], c["entity"], c["tokens"], c["custo_usd"], c["result"]), ("fala", "correria.claude", 1500, 0.0042, "ok"))
        u = S.usage_summary()
        self.assertEqual((u["today"]["custo_usd"], u["week"]["custo_usd"], u["month"]["custo_usd"]), (0.0042, 0.0042, 0.0042))
        self.assertEqual(u["today"]["entities"], {"correria.claude": 1})
        # o limite do dia conta como sem cota, com o texto
        self.cr.responder = lambda c: (429, {"erro": "Limite.", "espera": 45}, {})
        self.assertApiError(429, S.ai_from_speech, {"text": "x"}, msg_part="Tente de novo em 45 s")
        c = S.usage_summary()["recent"][0]
        self.assertEqual((c["result"], "custo_usd" in c), ("cota", False))
        self.assertEqual(S.usage_summary()["today"]["quota"], 1)
        # pelo Home Assistant, os tokens continuam estimados e sem custo
        self.ajustar(ai_chat="")
        S.ai_from_speech({"text": "uma cadeira"})
        c = S.usage_summary()["recent"][0]
        self.assertEqual((c["entity"], "custo_usd" in c), ("padrão do Home Assistant", False))
        self.assertEqual(S.usage_summary()["today"]["custo_usd"], 0.0042)


class CaminhoUnico(unittest.TestCase):
    def test_toda_chamada_a_ia_passa_pelo_ia_gerar(self):
        """Um lugar só chama o ai_task.generate_data, monta os anexos da pasta media e chama a central do CorrerIA."""
        app = os.path.dirname(S.__file__)
        with open(os.path.join(app, "server.py"), encoding="utf-8") as f:
            fonte = f.read()
        self.assertEqual(fonte.count('"/services/ai_task/generate_data'), 1)
        self.assertEqual(fonte.count("media-source://media_source/local/"), 1)
        self.assertEqual(fonte.count("central_ia.gerar("), 1)
        i = fonte.index("def ia_gerar(")
        self.assertTrue(i < fonte.index('"/services/ai_task/generate_data') < fonte.index("\ndef ", i + 10), "dentro do ia_gerar")
        for nome in os.listdir(app):
            if nome.endswith(".py") and nome != "server.py":
                with open(os.path.join(app, nome), encoding="utf-8") as f:
                    outro = f.read()
                self.assertFalse("/services/ai_task/" in outro or "media_source/local" in outro, nome)

    def test_o_central_ia_e_o_dos_outros_apps(self):
        """O mesmo arquivo do GerencIA (tools/iguais.py confere byte a byte): aqui, os nomes e os textos que a tela usa."""
        self.assertEqual(C.IAS, {"correria.claude": "Claude pelo CorrerIA", "correria.gemini": "Gemini pelo CorrerIA"})
        self.assertEqual(C.arquivo("/share/inventario"), os.path.join("/share", "correria", "central.json"))
        with open(os.path.join(helpers.WEB, "app.js"), encoding="utf-8") as f:
            js = f.read()
        self.assertIn('const IA_CENTRAL = { "correria.claude": "Claude pelo CorrerIA", "correria.gemini": "Gemini pelo CorrerIA" };', js)


if __name__ == "__main__":
    unittest.main()
