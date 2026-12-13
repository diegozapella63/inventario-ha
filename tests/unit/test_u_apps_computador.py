"""Apps do computador (1.176.0; o dono: "quero aba com apps do computador, com opção de criar via correria no chat,
pesquisar em lote, adicionar através de ia, adicionar manualmente, o conferir novidades dos apps deve olhar tanto dos apps
do celular quanto dos apps do computador"): a lista (o Novo app e o Encontrar com IA), o Renomear e o Apagar, a conferência
de um, de todos e dos escolhidos, o Só apps com os dois tipos e o Limpar. Apps inventados."""
import base64
import json
import threading
import time
from unittest import mock

from _boot import UnitBase, server

PNG = base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"\0" * 32).decode()


class Base(UnitBase):
    def setUp(self):
        super().setUp()
        self.store.settings["news_pc"] = True
        for p in (mock.patch.object(server, "AI_MOCK", True), mock.patch.object(server.time, "sleep", lambda s: None)):
            p.start()
            self.addCleanup(p.stop)

    def novo(self, nome):
        return server.pc_novo({"nome": nome})

    def espera(self, jid):
        t0, ev = time.time(), threading.Event()
        while server.WEB_JOBS[jid]["stage"] == "busy":
            if time.time() - t0 > 60:
                self.fail("a conferência não terminou")
            ev.wait(0.05)
        return server.WEB_JOBS[jid]


class Lista(Base):
    def test_desligada_de_inicio_e_sem_a_ia(self):
        self.store.settings.pop("news_pc")
        self.assertFalse(server.pc_enabled())
        self.assertIsNone(server.news_overview()["pc"])
        self.assertApiError(409, self.novo, "Editor Fácil", msg_part="Os apps do computador estão desligados")
        self.store.settings["news_pc"] = True
        self.store.settings["ai"] = False
        self.assertFalse(server.pc_enabled(), "sem o Usar IA, nada")

    def test_novo_app(self):
        r = self.novo("  Editor   Fácil ")
        self.assertEqual((r["id"], r["nome"]), ("pc.editor_facil", "Editor Fácil"), "sem os espaços sobrando; o id sem acento")
        lista = r["pc"]["lista"]
        self.assertEqual([(a["pacote"], a["nome"], a["pc"], a["conferir"], a["res"]) for a in lista],
                         [("pc.editor_facil", "Editor Fácil", True, True, None)])
        self.assertNotIn("ia", lista[0], "escrito pela pessoa")
        self.assertApiError(409, self.novo, "EDITOR facil", msg_part="já está na lista")
        self.assertApiError(400, self.novo, "   ", msg_part="Escreva o nome")
        self.assertApiError(400, server.pc_novo, {"nome": 5}, msg_part="Escreva o nome")
        self.assertApiError(400, self.novo, "x" * 61, msg_part="até 60")
        with open(server.APPS_PC_FILE, encoding="utf-8") as f:
            guardado = json.load(f)["apps"]["pc.editor_facil"]
        self.assertEqual((guardado["origem"], guardado["nome"]), ("manual", "Editor Fácil"))

    def test_o_mesmo_comeco_ganha_um_numero(self):
        self.novo("Editor Fácil")
        self.assertEqual(self.novo("Editor: fácil!")["id"], "pc.editor_facil_2", "outro nome que vira o mesmo id")
        self.assertEqual(self.novo("Editor fácil?")["id"], "pc.editor_facil_3")
        self.assertEqual(server._pc_id("!!!", ()), "pc.app", "sem letras, app")

    def test_ate_200(self):
        with mock.patch.object(server, "PC_MAX", 2):
            self.novo("Um")
            self.novo("Dois")
            self.assertApiError(400, self.novo, "Três", msg_part="até 2 apps do computador")

    def test_le_so_o_que_vale(self):
        with open(server.APPS_PC_FILE, "w", encoding="utf-8") as f:
            json.dump({"apps": {"pc.bom": {"nome": "Bom"}, "pc.vazio": {"nome": " "}, "com.celular": {"nome": "Do celular"},
                                "pc.lista": [], "pc.x y": {"nome": "Espaço"}}}, f)
        self.assertEqual(list(server.pc_read()["apps"]), ["pc.bom"])
        with open(server.APPS_PC_FILE, "w", encoding="utf-8") as f:
            json.dump([1, 2], f)
        self.assertEqual(server.pc_read(), {"apps": {}}, "um arquivo estranho vira a lista vazia")

    def test_renomear_e_apagar(self):
        self.novo("Editor Fácil")
        self.novo("Planilha Lua")
        ov = server.app_rename({"pacote": "pc.editor_facil", "nome": "Editor Rápido"})
        self.assertEqual([a["nome"] for a in ov["pc"]["lista"]], ["Editor Rápido", "Planilha Lua"])
        self.assertApiError(409, server.app_rename, {"pacote": "pc.editor_facil", "nome": "planilha lua"}, msg_part="já está na lista")
        self.assertApiError(404, server.app_rename, {"pacote": "pc.nao_tem", "nome": "X"})
        self.assertApiError(400, server.app_rename, {"pacote": "pc.editor_facil", "nome": ""})
        with server.NEWS_LOCK:
            d = server.news_read()
            d["apps"]["pc.editor_facil"] = {"at": server.now_iso(), "news": {"novidades": []}}
            d["apps_apagadas"]["pc.editor_facil"] = ["x"]
            server.write_json_atomic(server.NEWS_FILE, d)
        ov = server.app_remove("pc.editor_facil")
        self.assertEqual([a["nome"] for a in ov["pc"]["lista"]], ["Planilha Lua"])
        d = server.news_read()
        self.assertNotIn("pc.editor_facil", d["apps"], "as novidades saem junto")
        self.assertNotIn("pc.editor_facil", d["apps_apagadas"])
        self.assertApiError(404, server.app_remove, "pc.editor_facil")
        self.assertApiError(400, server.app_choice, {"pacote": "pc.planilha_lua", "acompanhar": False}, msg_part="apague ele")
        self.store.settings["news_pc"] = False
        self.assertApiError(409, server.app_remove, "pc.planilha_lua")
        self.assertApiError(409, server.app_rename, {"pacote": "pc.planilha_lua", "nome": "Y"})


class Encontrar(Base):
    def test_simulada_marca_o_que_ja_esta(self):
        self.novo("Editor Fácil")
        got = server.pc_ler({"texto": "Planilha Lua"})["apps"]
        self.assertEqual([(x["nome"], x["id"], x["ja"], x["sistema"]) for x in got], [
            ("Editor Fácil", "pc.editor_facil", True, False), ("Planilha Lua", "pc.planilha_lua", False, False),
            ("Navegador Exemplo", "pc.navegador_exemplo", False, False), ("Atualizador do sistema", "pc.atualizador_do_sistema", False, True)])

    def test_adicionar(self):
        self.novo("Editor Fácil")
        r = server.pc_adicionar({"apps": [{"nome": "Planilha Lua"}, {"nome": "editor fácil"}, {"nome": ""}, "lixo", {"nome": "Planilha  lua"}]})
        self.assertEqual(r["adicionados"], 1, "o que já estava e o repetido ficam de fora")
        lua = next(a for a in r["pc"]["lista"] if a["pacote"] == "pc.planilha_lua")
        self.assertIs(lua["ia"], True, "pela IA")
        self.assertApiError(400, server.pc_adicionar, {"apps": []}, msg_part="Escolha os apps")
        self.assertApiError(400, server.pc_adicionar, {"apps": "Planilha"}, msg_part="Escolha os apps")

    def test_validacoes(self):
        self.assertApiError(400, server.pc_ler, {}, msg_part="Escolha os prints")
        self.store.settings["news_pc"] = False
        self.assertApiError(409, server.pc_ler, {"texto": "x"})
        self.assertApiError(409, server.pc_adicionar, {"apps": [{"nome": "x"}]})

    def test_com_o_home_assistant(self):
        ha = self.fake_ha()
        with mock.patch.object(server, "AI_MOCK", False):
            ha.ai_reply = lambda kind, payload: json.dumps({"apps": [
                {"nome": "Editor  Fácil", "sistema": False}, {"nome": "editor fácil"}, {"nome": ""}, "lixo",
                {"nome": "Driver de vídeo", "sistema": True}, {"nome": "x" * 80}]})
            got = server.pc_ler({"fotos": [PNG], "texto": "e o Editor Fácil"})["apps"]
            self.assertEqual([(x["nome"], x["sistema"]) for x in got], [("Editor Fácil", False), ("Driver de vídeo", True), ("x" * 60, False)],
                             "sem repetir, sem nome vazio, o nome cortado em 60")
            b = ha.calls("POST", "/core/api/services/ai_task")[-1]["body"]
            self.assertEqual(b["task_name"], "InventarIA: encontrar apps do computador")
            self.assertIn("e o Editor Fácil", b["instructions"])
            self.assertIn("prints da lista de programas instalados", b["instructions"])
            ha.ai_reply = lambda kind, payload: json.dumps([{"nome": "Planilha Lua"}])
            self.assertEqual([x["nome"] for x in server.pc_ler({"texto": "Planilha Lua"})["apps"]], ["Planilha Lua"], "uma lista solta também vale")
        self.assertIn("No texto abaixo", server.pc_find_prompt("Planilha", 0))
        self.assertNotIn("Texto:", server.pc_find_prompt("", 1))

    def test_o_prompt_das_novidades(self):
        p = server.app_news_prompt("Editor Fácil", "pc.editor_facil")
        self.assertIn("Programa: Editor Fácil (no computador", p)
        self.assertNotIn("Google Play", p)


class Conferir(Base):
    def test_um_app(self):
        self.novo("Editor Fácil")
        jid = server.app_news_job_start({"pacote": "pc.editor_facil"})["id"]
        self.espera(jid)
        a = server.news_overview()["pc"]["lista"][0]
        self.assertTrue(a["res"] and a["res"]["news"], "conferido, com as novidades")
        self.assertApiError(404, server.app_news_job_start, {"pacote": "pc.nao_tem"})
        self.store.settings["news_pc"] = False
        self.assertApiError(409, server.app_news_job_start, {"pacote": "pc.editor_facil"})

    def test_todos_e_os_escolhidos(self):
        for n in ("Editor Fácil", "Planilha Lua", "Navegador Exemplo"):
            self.novo(n)
        job = self.espera(server.news_batch_start(so="pc")["id"])
        self.assertEqual(job["summary"]["conferidos"], 3, "só os do computador")
        d = server.news_read()
        self.assertEqual(sorted(d["apps"]), ["pc.editor_facil", "pc.navegador_exemplo", "pc.planilha_lua"])
        self.assertEqual(d["itens"], {}, "nenhum equipamento")
        job = self.espera(server.news_batch_start(so="pc")["id"])
        self.assertEqual(job["summary"]["conferidos"], 0, "conferidos há pouco: em dia")
        job = self.espera(server.news_batch_start(so="pc", itens=["pc.planilha_lua", "pc.planilha_lua", "pc.nao_tem"])["id"])
        self.assertEqual(job["summary"]["conferidos"], 1, "os escolhidos, também os conferidos há pouco")
        self.assertApiError(400, server.news_batch_start, so="pc", itens=["pc.nao_tem"], msg_part="pelo menos um app")
        self.assertApiError(400, server.news_batch_start, so="pc", itens="pc.planilha_lua", msg_part="Mande os ids dos apps")
        self.assertApiError(400, server.news_batch_start, so="apps", itens=["pc.planilha_lua"], msg_part="Escolher quais vale só")
        self.store.settings["news_pc"] = False
        self.assertApiError(409, server.news_batch_start, so="pc", msg_part="Ligue Apps do computador")
        self.assertApiError(409, server.news_batch_start, so="apps", msg_part="Ligue Apps do celular ou Apps do computador")

    def test_so_apps_e_todas_com_os_do_computador(self):
        self.novo("Editor Fácil")
        job = self.espera(server.news_batch_start(so="apps")["id"])
        self.assertEqual(job["summary"]["conferidos"], 1, "o Só apps com só os do computador ligados")
        self.assertIn("pc.editor_facil", server.news_read()["apps"])
        server.news_clear(so="apps")
        self.assertEqual(server.news_read()["apps"], {}, "o Limpar só apps limpa os do computador")
        self.assertIsNone(server.news_overview()["pc"]["lista"][0]["res"])
        job = self.espera(server.news_batch_start()["id"])
        self.assertIn("pc.editor_facil", server.news_read()["apps"], "o Todas de uma vez também")

    def test_limpar_cancela_a_conferencia_dos_do_computador(self):
        self.novo("Editor Fácil")
        with server.WEB_LOCK:
            server.WEB_JOBS["x"] = {"kind": "lote", "so": "pc", "stage": "busy", "at": time.time()}
        server.news_clear(so="apps")
        self.assertNotIn("x", server.WEB_JOBS)

    def test_adicionar_pelo_correria(self):
        tipos = [n[0] for n in server.NOVOS]
        self.assertIn("app_pc", tipos)
        app_pc = next(n for n in server.NOVOS if n[0] == "app_pc")
        self.assertEqual(app_pc[1:3], ("App do computador", "monitor"))
        self.assertTrue(app_pc[3]())
        self.store.settings["news_pc"] = False
        self.assertFalse(app_pc[3]())
