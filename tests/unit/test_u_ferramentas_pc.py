"""1.176.0: os apps do computador pelo CorrerIA (o dono: "com opção de criar via correria no chat, pesquisar em lote"): a
ferramenta apps_computador (listar com as novidades, adicionar, renomear, apagar, conferir um, os escolhidos e todos), a
opção apps_do_computador e o conferir_novidades com os apps. Apps inventados."""
import json
import threading
import time
from unittest import mock

from _boot import server as S
from test_u_vendas import Base

import ferramentas as F


class AppsComputador(Base):
    def setUp(self):
        super().setUp()
        for p in (mock.patch.object(S, "AI_MOCK", True), mock.patch.object(S.time, "sleep", lambda s: None)):
            p.start()
            self.addCleanup(p.stop)

    def espera(self):
        t0, ev = time.time(), threading.Event()
        while any(j.get("stage") == "busy" for j in list(S.WEB_JOBS.values())):
            if time.time() - t0 > 60:
                self.fail("a conferência não terminou")
            ev.wait(0.05)

    def test_desligada(self):
        self.erro("apps_computador", {"acao": "listar"}, "Os apps do computador estão desligados")

    def test_a_opcao(self):
        self.assertIs(json.loads(self.chamar("opcoes"))["apps_do_computador"], False)
        self.assertIn("apps do computador ligado", self.chamar("mudar_opcoes", {"apps_do_computador": True}))
        self.assertIs(self.store.settings["news_pc"], True)
        self.assertIs(json.loads(self.chamar("opcoes"))["apps_do_computador"], True)

    def test_listar_adicionar_renomear_apagar(self):
        self.store.settings["news_pc"] = True
        self.assertEqual(self.chamar("apps_computador", {"acao": "listar"}), "Nenhum app do computador ainda (adicionar põe na lista).")
        self.assertEqual(self.chamar("apps_computador", {"acao": "adicionar", "nomes": ["Editor Fácil", " Planilha  Lua "]}),
                         "Adicionado: Editor Fácil, Planilha Lua.")
        self.assertEqual(self.chamar("apps_computador", {"acao": "adicionar", "nomes": "editor facil"}),
                         "Nada novo. Já estavam na lista: editor facil.")
        self.assertEqual(self.chamar("apps_computador", {"acao": "adicionar", "nomes": ["Navegador Exemplo", "Planilha Lua"]}),
                         "Adicionado: Navegador Exemplo. Já estavam na lista: Planilha Lua.")
        self.erro("apps_computador", {"acao": "adicionar"}, "nomes: a lista")
        self.erro("apps_computador", {"acao": "adicionar", "nomes": [""]}, "Escreva o nome do app.")
        o = json.loads(self.chamar("apps_computador", {"acao": "listar"}))
        self.assertEqual([(a["id"], a["nome"], a["conferido_em"], a["novidades"]) for a in o["apps"]],
                         [("pc.editor_facil", "Editor Fácil", None, []), ("pc.navegador_exemplo", "Navegador Exemplo", None, []),
                          ("pc.planilha_lua", "Planilha Lua", None, [])])
        self.assertEqual(self.chamar("apps_computador", {"acao": "renomear", "app": "navegador exemplo", "novo_nome": "Navegador  Rápido"}),
                         "Navegador Exemplo agora se chama Navegador Rápido.")
        self.erro("apps_computador", {"acao": "renomear", "app": "pc.editor_facil", "novo_nome": "Planilha Lua"}, "já está na lista")
        self.assertEqual(self.chamar("apps_computador", {"acao": "apagar", "app": "pc.editor_facil"}),
                         "App tirado da lista: Editor Fácil, com as novidades achadas.")
        self.erro("apps_computador", {"acao": "apagar", "app": "Nada"}, "App não encontrado: Nada. Os apps: Navegador Rápido, Planilha Lua.")
        self.erro("apps_computador", {"acao": "apagar"}, "App não encontrado: (vazio)")
        self.erro("apps_computador", {"acao": "trocar"}, "listar, adicionar, renomear, apagar ou conferir")

    def test_conferir(self):
        self.store.settings["news_pc"] = True
        self.erro("apps_computador", {"acao": "conferir"}, "Nenhum app do computador para conferir")
        self.chamar("apps_computador", {"acao": "adicionar", "nomes": ["Editor Fácil", "Planilha Lua", "Navegador Exemplo"]})
        self.assertIn("Conferindo Editor Fácil em segundo plano", self.chamar("apps_computador", {"acao": "conferir", "app": "editor fácil"}))
        self.espera()
        self.assertIn("Conferindo 1 app do computador", self.chamar("apps_computador", {"acao": "conferir", "apps": ["Planilha Lua"]}))
        self.espera()
        o = {a["id"]: a for a in json.loads(self.chamar("apps_computador", {"acao": "listar"}))["apps"]}
        self.assertTrue(o["pc.editor_facil"]["conferido_em"] and o["pc.editor_facil"]["novidades"], "conferido, com as novidades")
        self.assertTrue(o["pc.planilha_lua"]["novidades"])
        self.assertIsNone(o["pc.navegador_exemplo"]["conferido_em"], "o não escolhido fica")
        self.assertEqual(set(o["pc.editor_facil"]["novidades"][0]), {"titulo", "resumo", "data", "fonte"})
        self.assertIn("Conferindo 3 apps do computador", self.chamar("apps_computador", {"acao": "conferir"}))
        self.erro("apps_computador", {"acao": "conferir"}, "Já tem uma conferência")
        self.espera()

    def test_conferir_novidades_com_os_apps(self):
        self.store.settings["news_pc"] = True
        self.chamar("apps_computador", {"acao": "adicionar", "nomes": ["Editor Fácil"]})
        t = json.loads(self.chamar("conferir_novidades", {"o_que": "apps"}))
        self.assertTrue(t["comecou"])
        self.assertIn("inventario_apps_computador", t["aviso"])
        self.espera()
        self.assertIn("pc.editor_facil", S.news_read()["apps"], "o Só apps confere os do computador")
        self.assertNotIn("apps_computador", json.loads(self.chamar("conferir_novidades", {"o_que": "equipamentos"}))["aviso"])
        self.espera()
        self.erro("conferir_novidades", {"o_que": "nada"}, "equipamentos, apps ou tudo")
        self.assertTrue(json.loads(self.chamar("conferir_novidades", {"o_que": "tudo"}))["comecou"])
        self.espera()
