"""Novidades de todos os equipamentos (Mais > Novidades): só Eletrônicos, a escolha da IA, a conferência em lote e o que fica guardado.
1.191.0: o Todos (confere de novo também os conferidos há pouco; no Conferir sozinho, não vale)."""
import json
from datetime import datetime, timedelta
import threading
import time
import unittest
from unittest import mock

from _boot import UnitBase, server

TV, SOFA, GELADEIRA, FRUTEIRA = "sal-007", "sal-001", "coz-004", "coz-003"
AR, NOTEBOOK, CAIXA = "qua-005", "esc-001", "sal-010"  # eletrônicos: a IA simulada deixa a caixa de som de estante de fora


def novidade(titulo="Firmware novo", tipo="atualizacao"):
    return {"produto": "x", "novidades": [{"tipo": tipo, "titulo": titulo, "data": "2026-09", "fonte": "https://fab.exemplo/n"}]}


class Categorias(UnitBase):
    def test_so_eletronicos(self):
        self.assertEqual(server.news_cats(), ["eletronicos"])

    def test_nada_de_moveis_cozinha_ou_outras(self):
        for c in ("moveis", "decoracao", "texteis", "plantas", "livros", "vestuario", "cozinha", "utilidades", "saude", "outros"):
            self.assertNotIn(c, server.news_cats())

    def test_categoria_criada_com_nome_parecido_nao_entra(self):
        self.store.create_cat({"name": "Informática"})
        self.assertEqual(server.news_cats(), ["eletronicos"])

    def test_escolha_antiga_gravada_nao_vale_mais(self):
        self.store.settings["news_cats"] = ["cozinha", "utilidades"]
        self.assertEqual(server.news_cats(), ["eletronicos"])

    def test_eletronicos_sempre_existe(self):
        self.store.data["cats"] = [{"id": "moveis", "name": "Móveis"}, {"id": "outros", "name": "Outros"}]  # uma lista antiga, sem ela
        self.assertEqual(server.news_cats(), ["eletronicos"])


class Triagem(UnitBase):
    def test_instrucoes_listam_id_nome_detalhes_e_categoria(self):
        it = self.store.item(TV)
        p = server.triage_prompt([it])
        self.assertIn(f"{TV}: {it['name']}", p)
        self.assertIn("[Eletrônicos]", p)

    def test_instrucoes_deixam_de_fora_moveis_e_decoracao(self):
        p = server.triage_prompt([self.store.item(SOFA)])
        for t in ("móveis", "cama", "mesa", "decoração"):
            self.assertIn(t, p)

    def test_instrucoes_pedem_so_os_ids(self):
        self.assertIn('{"conferir": ["id", "id"]}', server.triage_prompt([self.store.item(TV)]))

    def test_simulada_escolhe_eletronicos_e_aparelhos(self):
        with mock.patch.object(server, "AI_MOCK", True):
            got = server.ai_triage([self.store.item(i) for i in (TV, SOFA, GELADEIRA)])
        self.assertEqual(got, {TV, GELADEIRA})

    def test_com_o_home_assistant_usa_a_resposta_da_ia(self):
        ha = self.fake_ha()
        ha.ai_reply = lambda kind, payload: json.dumps({"conferir": [TV, "id-que-nao-veio"]})
        self.assertEqual(server.ai_triage([self.store.item(TV), self.store.item(SOFA)]), {TV}, "id que não estava na lista não entra")
        self.assertEqual(ha.calls("POST", "/core/api/services/ai_task")[-1]["body"]["task_name"], "InventarIA: escolher equipamentos")

    def test_resposta_em_lista_tambem_vale(self):
        ha = self.fake_ha()
        ha.ai_reply = lambda kind, payload: json.dumps([TV])
        self.assertEqual(server.ai_triage([self.store.item(TV)]), {TV})

    def test_resposta_fora_do_formato_e_erro(self):
        ha = self.fake_ha()
        ha.ai_reply = lambda kind, payload: "não sei"
        self.assertApiError(502, server.ai_triage, [self.store.item(TV)])

    def test_muitos_itens_vao_em_blocos(self):
        ha = self.fake_ha()
        ha.ai_reply = lambda kind, payload: json.dumps({"conferir": []})
        with mock.patch.object(server, "TRIAGE_CHUNK", 10):
            server.ai_triage(self.store.data["items"][:25])
        self.assertEqual(len(ha.calls("POST", "/core/api/services/ai_task")), 3)

    def test_conta_no_uso_da_ia_como_triagem(self):
        with mock.patch.object(server, "AI_MOCK", True):
            server.ai_triage([self.store.item(TV)])
        self.assertEqual(server.usage_summary()["today"]["kinds"].get("triagem"), 1)


class Lote(UnitBase):
    def run_batch(self, timeout=30):
        jid = server.news_batch_start()["id"]
        t0 = time.time()
        while server.WEB_JOBS[jid]["stage"] == "busy":
            if time.time() - t0 > timeout:
                self.fail("a conferência não terminou")
            # o time.sleep está trocado (a IA simulada não espera): esperar assim não gira sem parar, o que tirava a vez da
            # conferência e estourava o tempo com a suíte inteira
            threading.Event().wait(0.05)
        return server.WEB_JOBS[jid]

    def setUp(self):
        super().setUp()
        p = mock.patch.object(server, "AI_MOCK", True)
        p.start()
        self.addCleanup(p.stop)
        p2 = mock.patch.object(server.time, "sleep", lambda s: None)  # a IA simulada não espera
        p2.start()
        self.addCleanup(p2.stop)

    def test_confere_so_o_que_a_ia_escolheu(self):
        job = self.run_batch()
        saved = server.news_read()["itens"]
        self.assertIn(TV, saved)
        self.assertIn(NOTEBOOK, saved)
        self.assertIn(AR, saved)
        self.assertNotIn(CAIXA, saved, "a IA deixou de fora")
        self.assertNotIn(SOFA, saved)
        self.assertEqual(job["summary"]["conferidos"], len(saved))

    def test_escolha_da_ia_fica_guardada(self):
        self.run_batch()
        tri = server.news_read()["triagem"]
        self.assertTrue(tri[TV]["conferir"])
        self.assertFalse(tri[CAIXA]["conferir"], "a caixa de som de estante fica de fora")
        self.assertNotIn(SOFA, tri, "sofá nem vai para a IA: não é eletrônico")
        self.assertNotIn(GELADEIRA, tri, "nem a geladeira (Cozinha e bar)")

    def test_escolha_antiga_de_categorias_nao_vale(self):
        self.store.settings["news_cats"] = ["cozinha"]
        self.run_batch()
        saved = server.news_read()["itens"]
        self.assertIn(TV, saved)
        self.assertNotIn(GELADEIRA, saved)

    def test_ia_desligada_recusa(self):
        self.store.settings["ai"] = False
        self.assertApiError(409, server.news_batch_start)

    def test_sem_home_assistant_recusa(self):
        with mock.patch.object(server, "AI_MOCK", False):
            self.assertApiError(503, server.news_batch_start)

    def test_segunda_vez_na_semana_nao_confere_de_novo(self):
        self.run_batch()
        job = self.run_batch()
        self.assertEqual(job["summary"]["conferidos"], 0)
        self.assertGreater(job["summary"]["em_dia"], 0)

    def test_segunda_vez_nao_pergunta_a_ia_de_novo_quem_escolher(self):
        self.run_batch()
        n = server.usage_summary()["today"]["kinds"].get("triagem")
        self.run_batch()
        self.assertEqual(server.usage_summary()["today"]["kinds"].get("triagem"), n)

    def test_item_mudado_volta_para_a_ia_escolher(self):
        self.run_batch()
        self.assertFalse(server.news_read()["triagem"][CAIXA]["conferir"])
        self.store.update_item(CAIXA, {"name": "Smart TV 32 polegadas"}, "Davi")
        self.run_batch()
        self.assertTrue(server.news_read()["triagem"][CAIXA]["conferir"])

    def test_conferido_ha_mais_de_uma_semana_entra_de_novo(self):
        self.run_batch()
        d = server.news_read()
        d["itens"][TV]["at"] = "2020-01-01T00:00:00-03:00"
        server.write_json_atomic(server.NEWS_FILE, d)
        job = self.run_batch()
        self.assertEqual(job["summary"]["conferidos"], 1)

    def test_mais_antigo_primeiro(self):
        self.run_batch()
        d = server.news_read()
        for iid in d["itens"]:
            d["itens"][iid]["at"] = "2020-02-01T00:00:00-03:00"
        d["itens"][NOTEBOOK]["at"] = "2020-01-01T00:00:00-03:00"
        server.write_json_atomic(server.NEWS_FILE, d)
        seen = []
        real = server.ai_find_news
        with mock.patch.object(server, "ai_find_news", lambda n, de, e: seen.append(n) or real(n, de, e)):
            self.run_batch()
        self.assertEqual(seen[0], self.store.item(NOTEBOOK)["name"])

    def test_cota_da_ia_para_e_o_que_foi_conferido_fica(self):
        calls = []

        def fake(name, details, entity):
            calls.append(name)
            if len(calls) == 3:
                raise server.ApiError(502, "Erro 429: quota excedida")
            return novidade()
        with mock.patch.object(server, "ai_find_news", fake):
            job = self.run_batch()
        self.assertEqual(job["stage"], "error")
        self.assertIn("ficou salvo", job["msg"])
        self.assertEqual(len(server.news_read()["itens"]), 2)
        self.assertEqual(len(calls), 3, "parou na cota")

    def test_sem_busca_na_web_para_tudo(self):
        with mock.patch.object(server, "ai_find_news", mock.Mock(side_effect=server.ApiError(502, "A IA não usou a busca na web."))) as m:
            job = self.run_batch()
        self.assertEqual(job["stage"], "error")
        self.assertEqual(m.call_count, 1)

    def test_erro_de_um_item_nao_para_os_outros(self):
        calls = []

        def fake(name, details, entity):
            calls.append(name)
            if len(calls) == 1:
                raise server.ApiError(500, "falhou")
            return novidade()
        with mock.patch.object(server, "ai_find_news", fake):
            job = self.run_batch()
        self.assertEqual(job["stage"], "done")
        self.assertEqual(job["summary"]["erros"], 1)
        self.assertEqual(job["summary"]["conferidos"], len(calls) - 1)

    def test_desligar_a_ia_no_meio_para(self):
        def fake(name, details, entity):
            self.store.settings["ai"] = False
            return novidade()
        with mock.patch.object(server, "ai_find_news", fake):
            job = self.run_batch()
        self.assertEqual(job["stage"], "error")
        self.assertEqual(len(server.news_read()["itens"]), 1)

    def test_parar_no_meio(self):
        def fake(name, details, entity):
            for j in server.WEB_JOBS.values():
                j["cancelled"] = True
            return novidade()
        with mock.patch.object(server, "ai_find_news", fake):
            job = self.run_batch()
        self.assertEqual(job["summary"]["conferidos"], 1)

    def test_uma_conferencia_por_vez(self):
        gate = []

        def slow(name, details, entity):
            while not gate:
                time.sleep(0.01)
            return novidade()
        with mock.patch.object(server, "ai_find_news", slow):
            a = server.news_batch_start()["id"]
            b = server.news_batch_start()["id"]
            gate.append(1)
            while server.WEB_JOBS[a]["stage"] == "busy":
                time.sleep(0.02)
        self.assertEqual(a, b)

    def test_progresso_diz_quantos_e_qual(self):
        seen = []

        def fake(name, details, entity):
            job = next(j for j in server.WEB_JOBS.values() if j.get("kind") == "lote")
            seen.append(dict(job["progress"]))
            return novidade()
        with mock.patch.object(server, "ai_find_news", fake), mock.patch.object(server, "rec_pending", lambda: []):  # (1.68.0: só as novidades)
            self.run_batch()
        self.assertEqual(seen[0]["feitos"], 0)
        self.assertEqual(seen[1]["feitos"], 1)
        self.assertTrue(seen[0]["atual"])
        self.assertEqual(seen[0]["total"], len(seen))

    def test_resumo_guardado_como_ultima(self):
        self.run_batch()
        u = server.news_read()["ultima"]
        self.assertTrue(u["at"])
        self.assertEqual(u["com_novidades"], u["conferidos"])


class Todos(UnitBase):
    """1.191.0 (o dono: "ou é todos, ou é os que faltam"): o Todos das Novidades manda {todos: true}; o job guarda e a
    conferência pega de novo também os conferidos há pouco. Sem ele, os da semana ficam; no Conferir sozinho, não vale."""
    def setUp(self):
        super().setUp()
        for p in (mock.patch.object(server, "AI_MOCK", True), mock.patch.object(server.time, "sleep", lambda s: None)):
            p.start()
            self.addCleanup(p.stop)

    def esperar(self, jid, timeout=30):
        t0 = time.time()
        while server.WEB_JOBS[jid]["stage"] == "busy":
            if time.time() - t0 > timeout:
                self.fail("a conferência não terminou")
            threading.Event().wait(0.05)
        return server.WEB_JOBS[jid]

    def run_batch(self, **kw):
        return self.esperar(server.news_batch_start(**kw)["id"])

    def tv_ha_pouco(self):
        """A TV conferida há uma hora: dentro da semana, fica para a próxima (sem o Todos)."""
        d = server.news_read()
        d["itens"][TV]["at"] = (datetime.now().astimezone().replace(microsecond=0) - timedelta(hours=1)).isoformat()
        server.write_json_atomic(server.NEWS_FILE, d)
        return d["itens"][TV]["at"]

    def test_o_job_guarda_todos(self):
        jid = server.news_batch_start(todos=True)["id"]
        self.assertIs(server.WEB_JOBS[jid].get("todos"), True)
        self.esperar(jid)
        jid = server.news_batch_start()["id"]
        self.assertNotIn("todos", server.WEB_JOBS[jid], "sem o Todos, o job não guarda nada")
        self.esperar(jid)

    def test_com_todos_o_conferido_ha_pouco_e_conferido_de_novo(self):
        primeira = self.run_batch()["summary"]["conferidos"]
        self.assertGreater(primeira, 0)
        antes = self.tv_ha_pouco()
        job = self.run_batch(todos=True)
        self.assertEqual((job["summary"]["conferidos"], job["summary"]["em_dia"]), (primeira, 0), "todos de novo, nenhum em dia")
        self.assertNotEqual(server.news_read()["itens"][TV]["at"], antes, "a TV, conferida há uma hora, conferida de novo")

    def test_sem_todos_o_conferido_ha_pouco_fica(self):
        self.run_batch()
        antes = self.tv_ha_pouco()
        job = self.run_batch()
        self.assertEqual(job["summary"]["conferidos"], 0)
        self.assertGreater(job["summary"]["em_dia"], 0)
        self.assertEqual(server.news_read()["itens"][TV]["at"], antes, "a TV fica como estava")

    def test_no_automatico_todos_nao_vale(self):
        self.run_batch()
        antes = self.tv_ha_pouco()
        jid = server.news_batch_start(auto=True, todos=True)["id"]
        self.assertNotIn("todos", server.WEB_JOBS[jid], "o Conferir sozinho não guarda o todos")
        job = self.esperar(jid)
        self.assertEqual(job["summary"]["conferidos"], 0, "nem confere de novo os de há pouco")
        self.assertEqual(server.news_read()["itens"][TV]["at"], antes)

    def test_a_rota_le_o_todos_do_corpo(self):
        class Pedido:
            def __init__(self, body):
                self.body, self.sent = body, None

            def read_body(self):
                return self.body

            def send_json(self, obj, status=200):
                self.sent = (status, obj)

        for body, quer in (({"so": "", "todos": True}, True), ({"so": ""}, False), ({"so": "", "todos": "sim"}, False), ({"todos": 1}, False)):
            h = Pedido(body)
            with mock.patch.object(server, "news_batch_start", return_value={"id": "x"}) as m:
                server.r_news_all(h, {})
            self.assertEqual(h.sent, (202, {"id": "x"}))
            self.assertIs(m.call_args.kwargs["todos"], quer, f"{body}: só o true de verdade vale")
            self.assertEqual(m.call_args.kwargs["so"], "")


class Limite(UnitBase):
    def test_guardadas_antes_do_limite_mostram_so_as_3_mais_recentes(self):
        velhas = {"produto": "TV", "novidades": [{"tipo": "outro", "titulo": f"n{i}", "data": f"2026-{12 - i:02d}", "fonte": f"https://s.exemplo/{i}"}
                                               for i in range(10)]}
        server.write_json_atomic(server.NEWS_FILE, {"itens": {TV: {"at": "2026-11-01T10:00:00-03:00", "news": velhas}}, "triagem": {}})
        got = server.news_overview()["itens"][TV]["news"]["novidades"]
        self.assertEqual([n["titulo"] for n in got], ["n0", "n1", "n2"])

    def test_guardada_estranha_nao_quebra(self):
        server.write_json_atomic(server.NEWS_FILE, {"itens": {TV: {"at": "x", "news": {"novidades": "nada"}}, SOFA: "lixo"}, "triagem": {}})
        self.assertIn(TV, server.news_overview()["itens"])


class Limpar(UnitBase):
    def guardar(self):
        server.news_save_result(TV, server.news_clean(novidade()))
        d = server.news_read()
        d["triagem"][TV] = {"sig": server.item_sig(self.store.item(TV)), "conferir": True}
        d["ultima"] = {"at": "2026-11-01T10:00:00-03:00", "conferidos": 1, "com_novidades": 1}
        server.write_json_atomic(server.NEWS_FILE, d)

    def test_apaga_novidades_escolhas_e_a_ultima(self):
        self.guardar()
        ov = server.news_clear()
        self.assertEqual((ov["itens"], ov["triagem"], ov["ultima"]), ({}, {}, None))
        self.assertEqual(server.news_overview()["itens"], {})

    def test_nao_muda_o_inventario(self):
        self.guardar()
        antes = json.dumps(self.store.public(), sort_keys=True)
        server.news_clear()
        self.assertEqual(json.dumps(self.store.public(), sort_keys=True), antes)

    def test_continua_so_eletronicos(self):
        server.news_clear()
        self.assertEqual(server.news_cats(), ["eletronicos"])

    def test_para_a_conferencia_em_andamento(self):
        job = {"stage": "busy", "msg": "", "kind": "lote", "at": time.time(), "results": []}
        server.WEB_JOBS["0123456789abcdef"] = job
        server.news_clear()
        self.assertTrue(job["cancelled"])
        self.assertNotIn("0123456789abcdef", server.WEB_JOBS)

    def test_busca_de_um_item_continua(self):
        job = {"stage": "busy", "msg": "", "kind": "novidades", "at": time.time(), "results": []}
        server.WEB_JOBS["0123456789abcdef"] = job
        server.news_clear()
        self.assertIn("0123456789abcdef", server.WEB_JOBS)

    def test_conferencia_limpa_no_meio_nao_grava_mais_nada(self):
        with mock.patch.object(server, "AI_MOCK", True), mock.patch.object(server.time, "sleep", lambda s: None):
            calls = []

            def fake(name, details, entity):
                calls.append(name)
                if len(calls) == 2:
                    server.news_clear()
                return novidade()
            with mock.patch.object(server, "ai_find_news", fake):
                jid = server.news_batch_start()["id"]
                job = server.WEB_JOBS[jid]
                t0 = time.time()
                while job["stage"] == "busy" and time.time() - t0 < 10:
                    time.sleep(0.02)
        self.assertEqual(len(calls), 2, "parou logo depois de limpar")
        d = server.news_read()
        self.assertEqual((d["itens"], d.get("ultima")), ({}, None), "nada gravado depois de limpar")

    def test_limpar_sem_nada_guardado(self):
        ov = server.news_clear()
        self.assertEqual(ov["itens"], {})

    def guardar_app(self, pkg="com.exemplo.casa"):
        server.app_news_save(pkg, server.news_clean(novidade()))
        d = server.news_read()
        d["apps_triagem"] = {pkg: {"conferir": True, "manual": True}, "com.exemplo.ia": {"conferir": True}}
        server.write_json_atomic(server.NEWS_FILE, d)

    def test_tudo_limpa_tambem_os_apps(self):
        """1.64.0: Limpar novidades apaga as dos apps; o Acompanhar e o Deixar de fora da pessoa ficam."""
        self.guardar(); self.guardar_app()
        server.news_clear()
        d = server.news_read()
        self.assertEqual((d["itens"], d["apps"], d["apps_triagem"]), ({}, {}, {"com.exemplo.casa": {"conferir": True, "manual": True}}))

    def test_so_equipamentos(self):
        self.guardar(); self.guardar_app()
        d0 = server.news_read()
        d0["apagadas"] = {TV: ["x"]}
        server.write_json_atomic(server.NEWS_FILE, d0)
        server.news_clear("itens")
        d = server.news_read()
        self.assertEqual((d["itens"], d["triagem"], d["apagadas"]), ({}, {}, {}), "os equipamentos e o que foi apagado deles")
        self.assertEqual(list(d["apps"]), ["com.exemplo.casa"], "os apps ficam")
        self.assertEqual(len(d["apps_triagem"]), 2, "e a escolha da IA dos apps também")
        self.assertEqual(d["ultima"]["at"], "2026-11-01T10:00:00-03:00", "a última conferência fica")

    def test_so_apps(self):
        self.guardar(); self.guardar_app()
        server.news_clear("apps")
        d = server.news_read()
        self.assertEqual((d["apps"], list(d["apps_triagem"])), ({}, ["com.exemplo.casa"]), "dos apps, só a escolha da pessoa fica")
        self.assertEqual(list(d["itens"]), [TV], "os equipamentos ficam")
        self.assertEqual(list(d["triagem"]), [TV])

    def test_so_um_lado_para_so_a_conferencia_que_mexe_nele(self):
        jobs = {k: {"stage": "busy", "msg": "", "kind": "lote", "so": so, "at": time.time(), "results": []}
                for k, so in (("a" * 16, ""), ("b" * 16, "itens"), ("c" * 16, "apps"))}
        server.WEB_JOBS.update(jobs)
        self.addCleanup(lambda: [server.WEB_JOBS.pop(k, None) for k in jobs])
        server.news_clear("apps")
        self.assertEqual([k for k in jobs if k in server.WEB_JOBS], ["b" * 16], "Só equipamentos continua")

    def test_so_invalido(self):
        with self.assertRaises(server.ApiError) as e:
            server.news_clear("tudo")
        self.assertEqual(e.exception.status, 400)

    def test_uma_busca_comecada_antes_nao_grava_depois_de_limpar(self):
        """1.64.0: a busca de um item ou de um app que estava andando quando a pessoa limpou não grava o que achou."""
        g_it, g_ap = server.NEWS_GEN["itens"], server.NEWS_GEN["apps"]
        server.news_clear("apps")
        server.app_news_save("com.exemplo.casa", server.news_clean(novidade()), g_ap)
        server.news_save_result(TV, server.news_clean(novidade()), g_it)
        d = server.news_read()
        self.assertEqual((d["apps"], list(d["itens"])), ({}, [TV]), "o app não grava; o item (outro lado) grava")
        server.news_clear("itens")
        server.news_save_result(TV, server.news_clean(novidade()), g_it)
        self.assertEqual(server.news_read()["itens"], {})

    def test_o_conferir_sozinho_conta_da_ultima_conferencia(self):
        """1.64.0: depois de limpar, o Conferir sozinho não busca tudo de novo na hora: conta da última conferência."""
        self.guardar()
        server.news_clear()
        d = server.news_read()
        self.assertEqual((d.get("ultima"), d["ultima_at"]), (None, "2026-11-01T10:00:00-03:00"))
        with mock.patch.object(server, "news_every", lambda: 7), mock.patch.object(server, "news_hora", lambda: "09:00"), \
                mock.patch.object(server, "news_enabled", lambda: True), mock.patch.object(server, "ai_enabled", lambda: True):
            antes = datetime(2026, 11, 8, 8, 0).timestamp()
            depois = datetime(2026, 11, 8, 9, 30).timestamp()
            self.assertEqual((server.news_auto_due(antes), server.news_auto_due(depois)), (False, True), "7 dias depois de 1/11, às 9:00")
        server.news_clear()
        self.assertEqual(server.news_read()["ultima_at"], "2026-11-01T10:00:00-03:00", "limpar de novo não perde a data")


class Grupo(UnitBase):
    """O mesmo equipamento em vários cômodos (ou escrito no plural) é uma linha só e uma busca só."""
    def key(self, name):
        return server.news_group_key({"name": name})

    def test_mesmo_modelo_singular_e_plural(self):
        self.assertEqual(self.key("Lâmpada inteligente Lumi LX20"), self.key("Lâmpadas inteligentes Lumi LX20"))
        self.assertEqual(self.key("Lâmpada inteligente LX20"), self.key("Lâmpada Wi-Fi colorida LX20"), "o código do modelo manda")

    def test_modelos_diferentes_nao_juntam(self):
        self.assertNotEqual(self.key("Lâmpada inteligente LX20"), self.key("Lâmpada inteligente LX25"))
        self.assertNotEqual(self.key("Câmera Wi-Fi K300"), self.key("Suporte para câmera K300"), "acessório não junta com o aparelho")

    def test_sem_codigo_junta_pelo_nome(self):
        self.assertEqual(self.key("Smart TV 55 polegadas"), self.key("Smart TV 55 polegadas"))
        self.assertEqual(self.key("Caixas de som Bluetooth"), self.key("Caixa de som Bluetooth"))
        self.assertNotEqual(self.key("Smart TV 55 polegadas"), self.key("Smart TV 43 polegadas"))

    def test_cor_e_ordem_nao_separam(self):
        self.assertEqual(self.key("Amazon Echo Spot (2024) preto"), self.key("Amazon Echo Spot 2024"), "a cor e os parênteses não contam")
        self.assertEqual(self.key("Echo Spot Amazon 2024 branco"), self.key("Amazon Echo Spot 2024"), "nem a ordem das palavras")
        self.assertEqual(self.key("Smart TV de 55 polegadas"), self.key("Smart TV 55 polegadas"), "nem as palavras de ligação")

    def test_o_que_muda_o_equipamento_ainda_separa(self):
        self.assertNotEqual(self.key("Amazon Echo Spot 2024"), self.key("Amazon Echo Spot 2017"), "outro ano, outro modelo")
        self.assertNotEqual(self.key("Smart TV 55 polegadas Samsung"), self.key("Smart TV 55 polegadas LG"), "outra marca")
        self.assertNotEqual(self.key("Caixa de som"), self.key("Caixa de som Bluetooth"))

    def test_nome_so_de_cor_fica_como_esta(self):
        self.assertEqual(self.key("Preto"), "preto")

    def test_nome_vazio(self):
        self.assertEqual(self.key(""), "")

    def add(self, room, name):
        return self.store.create_items([{"room": room, "name": name, "cat": "eletronicos"}], "Davi")[0]["id"]

    def test_ids_do_mesmo_grupo(self):
        a = self.add("sala", "Lâmpada inteligente Lumi LX20")
        b = self.add("quarto", "Lâmpadas inteligentes Lumi LX20")
        c = self.add("cozinha", "Lâmpada inteligente Lumi LX20")
        self.assertEqual(set(server.news_group_ids(b)), {a, b, c})
        self.assertEqual(server.news_group_ids(b)[0], b, "o próprio item primeiro")
        self.assertEqual(server.news_group_ids(TV), [TV], "a TV fica sozinha")
        self.assertEqual(server.news_group_ids("nao-existe"), ["nao-existe"])

    def test_buscar_pela_ficha_vale_para_todos_do_grupo(self):
        a = self.add("sala", "Lâmpada inteligente Lumi LX20")
        b = self.add("quarto", "Lâmpadas inteligentes Lumi LX20")
        with mock.patch.object(server, "AI_MOCK", True), mock.patch.object(server.time, "sleep", lambda s: None):
            jid = server.news_job_start({"item": a})["id"]
            while server.WEB_JOBS[jid]["stage"] == "busy":
                time.sleep(0.02)
        self.assertIn("news", server.news_of(b), "o outro cômodo ganha o mesmo resultado")

    def test_conferir_todos_busca_uma_vez_por_equipamento(self):
        ids = [self.add(r, n) for r, n in (("sala", "Lâmpada inteligente Lumi LX20"), ("quarto", "Lâmpadas inteligentes Lumi LX20"),
                                            ("cozinha", "Lâmpada inteligente Lumi LX20"))]
        seen = []
        with mock.patch.object(server, "AI_MOCK", True), mock.patch.object(server.time, "sleep", lambda s: None), \
                mock.patch.object(server, "ai_find_news", lambda n, de, e: seen.append(n) or novidade()):
            jid = server.news_batch_start()["id"]
            while server.WEB_JOBS[jid]["stage"] == "busy":
                time.sleep(0.02)
            job = server.WEB_JOBS[jid]
        self.assertEqual(seen.count("Lâmpada inteligente Lumi LX20"), 1, f"uma busca só para as três ({seen})")
        self.assertNotIn("Lâmpadas inteligentes Lumi LX20", seen, "com o nome mais curto")
        saved = server.news_read()["itens"]
        self.assertTrue(all(i in saved for i in ids), "e o resultado vale para as três")
        n = len({server.news_group_key(server.STORE.item(i)) for i in saved})
        self.assertEqual(job["summary"]["conferidos"], n, "conta equipamentos, não itens")

    def test_um_ja_conferido_na_semana_passa_para_os_outros(self):
        a = self.add("sala", "Lâmpada inteligente Lumi LX20")
        server.news_save_result(a, server.news_clean(novidade("Firmware do grupo")))
        b = self.add("quarto", "Lâmpadas inteligentes Lumi LX20")
        seen = []
        with mock.patch.object(server, "AI_MOCK", True), mock.patch.object(server.time, "sleep", lambda s: None), \
                mock.patch.object(server, "ai_find_news", lambda n, de, e: seen.append(n) or novidade()):
            jid = server.news_batch_start()["id"]
            while server.WEB_JOBS[jid]["stage"] == "busy":
                time.sleep(0.02)
        self.assertFalse(any("LX20" in x for x in seen), "sem gastar a IA de novo")
        self.assertEqual(server.news_of(b)["news"]["novidades"][0]["titulo"], "Firmware do grupo")

    def test_deixado_de_fora_conferido_pela_pessoa_passa_a_ser_conferido(self):
        a = self.add("sala", "Roteador Wi-Fi Exemplo AX10")
        with server.NEWS_LOCK:
            d = server.news_read()
            d["triagem"][a] = {"sig": server.item_sig(server.STORE.item(a)), "conferir": False}  # a IA deixou de fora
            d["itens"][a] = {"at": "2026-01-01T10:00:00", "sig": "", "news": server.news_clean(novidade("Antiga"))}  # e a pessoa conferiu
            server.write_json_atomic(server.NEWS_FILE, d)
        seen = []
        with mock.patch.object(server, "AI_MOCK", True), mock.patch.object(server.time, "sleep", lambda s: None), \
                mock.patch.object(server, "ai_triage", lambda its: set()), \
                mock.patch.object(server, "ai_find_news", lambda n, de, e: seen.append(n) or novidade()):
            jid = server.news_batch_start()["id"]
            while server.WEB_JOBS[jid]["stage"] == "busy":
                time.sleep(0.02)
        self.assertIn("Roteador Wi-Fi Exemplo AX10", seen, "conferido pela pessoa: entra nas próximas conferências")

    def test_o_mesmo_noutra_cor_e_uma_linha_so(self):
        a = self.add("sala", "Amazon Echo Spot (2024) preto")
        b = self.add("cozinha", "Amazon Echo Spot 2024")
        g = server.news_overview()["grupos"]
        self.assertEqual(g[a], g[b], "uma linha só nas Novidades")
        self.assertEqual(set(server.news_group_ids(a)), {a, b}, "e uma busca só para os dois")

    def test_visao_manda_os_grupos(self):
        a = self.add("sala", "Lâmpada inteligente Lumi LX20")
        b = self.add("quarto", "Lâmpadas inteligentes Lumi LX20")
        g = server.news_overview()["grupos"]
        self.assertEqual(g[a], g[b])
        self.assertNotEqual(g[a], g[TV])
        self.assertNotIn(SOFA, g, "só os eletrônicos (e os já conferidos)")

    def test_conversar_lista_o_equipamento_uma_vez(self):
        a = self.add("sala", "Lâmpada inteligente Lumi LX20")
        b = self.add("quarto", "Lâmpadas inteligentes Lumi LX20")
        for i in (a, b):
            server.news_save_result(i, server.news_clean(novidade("Firmware novo")))
        c = server.chat_context({"view": "news"})
        self.assertEqual(c.count("Firmware novo"), 1, c)


class DeUmItem(UnitBase):
    """O que a ficha do item mostra: o que já foi conferido dele."""
    def test_nunca_conferido_vem_vazio(self):
        self.assertEqual(server.news_of(TV), {})

    def test_conferido_vem_com_data_e_novidades(self):
        server.news_save_result(TV, server.news_clean(novidade()))
        r = server.news_of(TV)
        self.assertTrue(r["at"])
        self.assertEqual(r["news"]["novidades"][0]["titulo"], "Firmware novo")

    def test_so_as_3_mais_recentes(self):
        velhas = {"produto": "TV", "novidades": [{"tipo": "outro", "titulo": f"n{i}", "data": f"2026-{12 - i:02d}", "fonte": f"https://s.exemplo/{i}"}
                                               for i in range(6)]}
        server.write_json_atomic(server.NEWS_FILE, {"itens": {TV: {"at": "2026-11-01T10:00:00-03:00", "news": velhas}}, "triagem": {}})
        self.assertEqual(len(server.news_of(TV)["news"]["novidades"]), 3)

    def test_item_excluido_vem_vazio(self):
        server.news_save_result(TV, server.news_clean(novidade()))
        self.store.delete_item(TV)
        self.assertEqual(server.news_of(TV), {})

    def test_item_de_outra_categoria_tambem(self):
        server.news_save_result(GELADEIRA, server.news_clean(novidade()))
        self.assertIn("news", server.news_of(GELADEIRA), "a ficha mostra mesmo fora de Eletrônicos")

    def test_guardado_estranho_vem_vazio(self):
        server.write_json_atomic(server.NEWS_FILE, {"itens": {TV: {"at": "x", "news": "lixo"}}, "triagem": {}})
        self.assertEqual(server.news_of(TV), {})

    def test_depois_de_limpar_vem_vazio(self):
        server.news_save_result(TV, server.news_clean(novidade()))
        server.news_clear()
        self.assertEqual(server.news_of(TV), {})


class Visao(UnitBase):
    def test_vazia_no_comeco(self):
        ov = server.news_overview()
        self.assertEqual((ov["triagem"], ov["itens"], ov["ultima"], ov["job"]), ({}, {}, None, None))
        self.assertGreater(ov["pendentes"], 0)

    def test_pendentes_sao_os_das_categorias_sem_escolha(self):
        self.store.settings["news_cats"] = ["eletronicos"]
        n = sum(1 for i in self.store.data["items"] if i["cat"] == "eletronicos")
        self.assertEqual(server.news_overview()["pendentes"], n)

    def test_resultado_de_um_item_aparece(self):
        server.news_save_result(TV, novidade()["novidades"] and server.news_clean(novidade()))
        ov = server.news_overview()
        self.assertEqual(ov["itens"][TV]["news"]["novidades"][0]["titulo"], "Firmware novo")
        self.assertTrue(ov["itens"][TV]["at"])

    def test_item_excluido_sai(self):
        server.news_save_result(TV, server.news_clean(novidade()))
        self.store.delete_item(TV)
        self.assertNotIn(TV, server.news_overview()["itens"])

    def test_escolha_de_item_mudado_nao_vale(self):
        d = server.news_read()
        d["triagem"][SOFA] = {"sig": "outro", "conferir": True}
        server.write_json_atomic(server.NEWS_FILE, d)
        self.assertNotIn(SOFA, server.news_overview()["triagem"])

    def test_arquivo_corrompido_vale_vazio(self):
        with open(server.NEWS_FILE, "w") as f:
            f.write("{quebrado")
        self.assertEqual(server.news_overview()["itens"], {})

    def test_um_item_conferido_pela_ficha_fica_guardado(self):
        with mock.patch.object(server, "AI_MOCK", True), mock.patch.object(server.time, "sleep", lambda s: None):
            jid = server.news_job_start({"item": TV})["id"]
            while server.WEB_JOBS[jid]["stage"] == "busy":
                time.sleep(0.02)
        self.assertIn(TV, server.news_overview()["itens"])

    def test_conferencia_andando_aparece(self):
        server.WEB_JOBS["0123456789abcdef"] = {"stage": "busy", "msg": "Conferindo 1 de 3: TV", "kind": "lote", "progress": {"feitos": 0, "total": 3, "atual": "TV"},
                                               "at": time.time(), "results": []}
        job = server.news_overview()["job"]
        self.assertEqual((job["id"], job["progress"]["total"]), ("0123456789abcdef", 3))

    def test_novidades_nao_entram_no_inventario(self):
        server.news_save_result(TV, server.news_clean(novidade()))
        self.assertNotIn("novidades", json.dumps(self.store.public()))


class Configuracao(UnitBase):
    class Pedido:
        def __init__(self, body):
            self.body, self.sent = body, None

        def read_body(self):
            return self.body

        def send_json(self, obj, status=200):
            self.sent = (status, obj)

    def put(self, body):
        h = self.Pedido(body)
        server.r_settings_put(h, {})
        return h.sent

    def test_categorias_nao_se_escolhem_mais(self):
        st, out = self.put({"news_cats": ["cozinha"], "zones": True})
        self.assertEqual(st, 200)
        self.assertNotIn("news_cats", out, "o pedido antigo não grava nada")
        self.assertTrue(out["zones"], "e o resto do pedido vale")
        self.assertEqual(server.news_cats(), ["eletronicos"])


if __name__ == "__main__":
    unittest.main()
