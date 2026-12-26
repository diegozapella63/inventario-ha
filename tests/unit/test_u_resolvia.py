"""Tarefas no ResolvIA (1.47.0): só com Usar equipamentos ligado no ResolvIA (os equipamentos em
share/resolvia/integracao.json); as listas do Home Assistant que aceitam tarefa nova (e se aceitam prazo); a tarefa nova
entra na lista (todo.add_item) e o evento resolvia_comodo a liga ao item e ao cômodo; as tarefas abertas de cada item vêm
pela ligação do ResolvIA (o nome da tarefa como ele guarda) e pelas tarefas abertas da lista. Listas e tarefas inventadas."""
import json
import os
import tempfile
from unittest import mock

from _boot import UnitBase, server as S

LISTAS = [{"entity_id": "todo.casa", "state": "2", "attributes": {"friendly_name": "Casa", "supported_features": 1 | 16}},
          {"entity_id": "todo.mercado", "state": "0", "attributes": {"friendly_name": "Mercado", "supported_features": 1}},
          {"entity_id": "todo.so_leitura", "state": "0", "attributes": {"friendly_name": "Só leitura", "supported_features": 0}}]


class TarefasNoResolvia(UnitBase):
    def setUp(self):
        super().setUp()
        self.arq = os.path.join(tempfile.mkdtemp(prefix="inv-rv-"), "integracao.json")
        p = mock.patch.object(S, "RESOLVIA_ARQ", self.arq)
        p.start()
        self.addCleanup(p.stop)
        S._rv.update(mtime=None, info=None)
        self.fila = os.path.join(os.path.dirname(self.arq), "resolvia-ligar.json")
        for alvo, novo in (("LIGAR_ARQ", self.fila), ("LIGAR_ESPERA", 0.3)):
            p = mock.patch.object(S, alvo, novo)
            p.start()
            self.addCleanup(p.stop)
        self.it = next(i for i in self.store.data["items"] if i.get("room"))
        self.ha = self.fake_ha()
        self.ha.states += [dict(x) for x in LISTAS]
        self.ha.ao_evento = self.recebe

    def recebe(self, tipo, d):
        """O ResolvIA aberto: guarda o que veio no resolvia_comodo e publica na hora."""
        with open(self.arq, encoding="utf-8") as f:
            info = json.load(f)
        chave = S.task_key(d["tarefa"])
        info["equipamentos"]["tarefas"].setdefault(d["entity_id"], {})[chave] = d["equipamento"]
        if d.get("prazo"):
            info.setdefault("prazos_app", {}).setdefault(d["entity_id"], {})[chave] = d["prazo"]
        quando = os.path.getmtime(self.arq) + 1
        with open(self.arq, "w", encoding="utf-8") as f:
            json.dump(info, f)
        os.utime(self.arq, (quando, quando))

    def falta(self):
        return [(x["ev"]["entity_id"], x["chave"], x["ev"]["equipamento"]) for x in S._ligar_fila()]

    def resolvia(self, equipamentos=True, tarefas=None, quando=None, **mais):
        with open(self.arq, "w", encoding="utf-8") as f:
            json.dump({"app": "ResolvIA", "nome": "ResolvIA", **({"equipamentos": {"lista": [], "tarefas": tarefas or {}}} if equipamentos else {}), **mais}, f)
        os.utime(self.arq, (quando or 1000, quando or 1000))

    def test_so_com_os_equipamentos_ligados_la(self):
        self.assertFalse(S.resolvia_on(), "sem o ResolvIA")
        self.resolvia(equipamentos=False)
        self.assertFalse(S.resolvia_on(), "o ResolvIA sem Usar equipamentos")
        self.assertApiError(409, S.resolvia_nova, {"item": self.it["id"], "lista": "todo.casa", "tarefa": "Trocar o filtro"}, msg_part="Usar equipamentos")
        self.resolvia(quando=2000)
        self.assertTrue(S.resolvia_on())

    def test_as_listas_que_aceitam_tarefa(self):
        # um ResolvIA de antes da 2.57.0 (sem "listas"): as do Home Assistant que aceitam tarefa nova
        self.assertEqual(S.resolvia_listas(), [{"id": "todo.casa", "nome": "Casa", "cor": None, "prazo": True}, {"id": "todo.mercado", "nome": "Mercado", "cor": None, "prazo": False}])
        self.resolvia(sem_prazo=["todo.casa"])
        self.assertFalse(S.resolvia_listas()[0]["prazo"], "datas só como informação na lista: sem prazo")
        self.resolvia(prazos=False, quando=2000)
        self.assertEqual([x["prazo"] for x in S.resolvia_listas()], [False, False], "Controlar prazos desligado lá: sem prazo")

    def test_1_48_as_listas_como_o_resolvia_mostra(self):
        # o ResolvIA 2.57.0 publica as listas dele: os nomes e as cores de lá, na ordem de lá, sem as desmarcadas
        self.resolvia(listas=[{"id": "todo.mercado", "nome": "Compras  da casa", "cor": "#4ED3A6", "prazo": False},
                              {"id": "todo.casa", "nome": "Casa", "cor": "vermelho", "prazo": True}, {"id": "light.sala"}, "x"])
        self.assertEqual(S.resolvia_listas(), [{"id": "todo.mercado", "nome": "Compras da casa", "cor": "#4ED3A6", "prazo": False},
                                               {"id": "todo.casa", "nome": "Casa", "cor": None, "prazo": True}])
        self.assertEqual(self.ha.calls("GET", "/core/api/states"), [], "sem perguntar ao Home Assistant")
        self.resolvia(prazos=False, quando=2000, listas=[{"id": "todo.casa", "nome": "Casa", "cor": "#FF5A4F", "prazo": True}])
        self.assertEqual(S.resolvia_listas(), [{"id": "todo.casa", "nome": "Casa", "cor": "#FF5A4F", "prazo": False}], "Controlar prazos desligado lá")

    def test_1_48_so_as_listas_do_resolvia_e_o_prazo_so_com_controlar_prazos(self):
        base = {"item": self.it["id"], "lista": "todo.casa", "tarefa": "Trocar o filtro"}
        self.resolvia(listas=[{"id": "todo.casa", "nome": "Minha casa", "cor": "#FF5A4F", "prazo": True}])
        self.assertApiError(400, S.resolvia_nova, {**base, "lista": "todo.mercado"}, msg_part="Escolha uma lista")
        self.assertEqual(S.resolvia_nova(base)["nome_lista"], "Minha casa")
        self.resolvia(prazos=False, quando=2000, listas=[{"id": "todo.casa", "nome": "Minha casa", "cor": "#FF5A4F", "prazo": False}])
        self.assertApiError(400, S.resolvia_nova, {**base, "prazo": "2026-11-20"}, msg_part="Controlar prazos")
        self.assertEqual(self.ha.todo_items["todo.casa"], [{"summary": "Trocar o filtro", "uid": "u1", "status": "needs_action"}])

    def test_cria_e_liga_ao_item(self):
        self.resolvia()
        r = S.resolvia_nova({"item": self.it["id"], "lista": "todo.casa", "tarefa": "  Trocar   o filtro ", "prazo": "2026-11-20"}, "Ana")
        self.assertEqual((r["tarefa"], r["nome_lista"], r["ligada"]), ("Trocar o filtro", "Casa", True))
        self.assertEqual(self.ha.todo_items["todo.casa"], [{"summary": "Trocar o filtro", "uid": "u1", "status": "needs_action", "due": "2026-11-20"}])
        self.assertEqual(self.ha.events, [("resolvia_comodo", {"entity_id": "todo.casa", "tarefa": "Trocar o filtro", "equipamento": self.it["id"],
                                                               "origem": "InventarIA", "comodo": self.it["room"]})])

    def test_erros(self):
        self.resolvia()
        base = {"item": self.it["id"], "lista": "todo.casa", "tarefa": "Trocar o filtro"}
        self.assertApiError(404, S.resolvia_nova, {**base, "item": "nada"})
        self.assertApiError(400, S.resolvia_nova, {**base, "tarefa": "  "}, msg_part="nome")
        self.assertApiError(400, S.resolvia_nova, {**base, "lista": "todo.so_leitura"}, msg_part="lista")
        self.assertApiError(400, S.resolvia_nova, {**base, "prazo": "amanhã"}, msg_part="Prazo")
        self.assertApiError(400, S.resolvia_nova, {**base, "lista": "todo.mercado", "prazo": "2026-11-20"}, msg_part="não aceita prazo")
        self.assertEqual(self.ha.todo_items, {}, "nada foi criado")

    def test_sem_o_evento_a_tarefa_fica_sem_a_ligacao(self):
        self.resolvia()
        self.ha.events_status = 500
        r = S.resolvia_nova({"item": self.it["id"], "lista": "todo.mercado", "tarefa": "Comprar pilhas"})
        self.assertEqual((r["ligada"], len(self.ha.todo_items["todo.mercado"])), (False, 1))
        # 1.226.1: a ligação fica guardada, vale na ficha e vai quando o Home Assistant voltar
        self.assertEqual([t["tarefa"] for t in S.resolvia_tarefas(self.it["id"])], ["Comprar pilhas"])
        with self.assertRaises(S.ApiError):
            S.ligar_de_novo()
        self.ha.events_status = 200
        self.assertEqual((S.ligar_de_novo(), self.falta()), (0, []))
        self.assertEqual(S._do_resolvia("todo.mercado", "comprar pilhas"), ([self.it["id"]], ""))

    LISTA_APP = {"id": "todo.mercado", "nome": "Mercado", "cor": "#FF5A4F", "prazo": False, "prazo_app": True}

    def test_1_226_1_com_o_resolvia_fechado_o_item_e_o_prazo_vao_depois(self):
        outro = next(i for i in self.store.data["items"] if i.get("room") and i["id"] != self.it["id"])
        self.resolvia(listas=[self.LISTA_APP])
        self.ha.ao_evento = None  # fechado: o Home Assistant aceita o evento, e ninguém recebe
        nova = {"lista": "todo.mercado", "tarefa": "Lavar o carro"}
        r = S.resolvia_nova({**nova, "item": self.it["id"], "prazo": "2026-11-20"})
        self.assertEqual((r["ligada"], r["prazo_depois"]), (False, True))
        self.assertEqual([(t["tarefa"], t["prazo"]) for t in S.resolvia_tarefas(self.it["id"])], [("Lavar o carro", "2026-11-20")], "a ficha já mostra")
        r = S.resolvia_nova({**nova, "item": outro["id"]})
        self.assertEqual((r["ja_existia"], r["ligada"], "prazo_depois" in r), (True, False, False))
        self.assertEqual(self.falta(), [("todo.mercado", "lavar o carro", [self.it["id"], outro["id"]])], "o outro item entra junto")
        # enquanto o arquivo do ResolvIA não muda, tenta umas vezes e para
        antes = len(self.ha.events)
        for _ in range(S.LIGAR_VEZES + 3):
            self.assertEqual(S.ligar_de_novo(), 1)
        self.assertEqual(len(self.ha.events) - antes, S.LIGAR_VEZES)
        # ele abriu de novo e gravou o arquivo dele
        self.ha.ao_evento = self.recebe
        self.resolvia(quando=5000, listas=[self.LISTA_APP])
        self.assertEqual((S.ligar_de_novo(), self.falta()), (0, []))
        self.assertEqual(S._do_resolvia("todo.mercado", "lavar o carro"), ([self.it["id"], outro["id"]], "2026-11-20"))
        self.assertEqual([(t["tarefa"], t["prazo"]) for t in S.resolvia_tarefas(outro["id"])], [("Lavar o carro", "2026-11-20")], "agora, do arquivo dele")
        antes = len(self.ha.events)
        self.assertEqual((S.ligar_de_novo(), len(self.ha.events)), (0, antes), "nada mais a mandar")

    def test_1_226_1_o_prazo_de_uma_tarefa_ja_concluida_nao_vai(self):
        self.resolvia(listas=[self.LISTA_APP])
        self.ha.ao_evento = None
        S.resolvia_nova({"item": self.it["id"], "lista": "todo.mercado", "tarefa": "Lavar o carro", "prazo": "2026-11-20"})
        self.ha.todo_items["todo.mercado"][0]["status"] = "completed"
        self.ha.ao_evento = self.recebe
        self.assertEqual(S.ligar_de_novo(), 0)
        self.assertEqual(S._do_resolvia("todo.mercado", "lavar o carro"), ([self.it["id"]], ""), "a próxima com este nome não nasce com o prazo velho")

    def test_1_226_1_o_que_ficou_guardado_demais_sai(self):
        self.resolvia()
        ev = {"entity_id": "todo.casa", "tarefa": "Varrer", "equipamento": self.it["id"], "origem": "InventarIA"}
        S.write_json_atomic(self.fila, [{"ev": ev, "chave": "varrer", "em": "2020-01-01"}, "x", {"ev": {}, "chave": "y"}])
        self.assertEqual((S.ligar_de_novo(), self.ha.events, S.read_json(self.fila)), (0, [], []))
        S.write_json_atomic(self.fila, {"nada": 1})
        self.assertEqual(S._ligar_fila(), [])
        # sem o Usar equipamentos no ResolvIA, espera
        S.write_json_atomic(self.fila, [{"ev": ev, "chave": "varrer", "em": S.now_iso()[:10]}])
        self.resolvia(equipamentos=False, quando=2000)
        self.assertEqual((S.ligar_de_novo(), self.ha.events), (1, []))

    def test_1_226_1_o_comecar_do_zero_esquece_o_que_esperava(self):
        self.resolvia()
        self.ha.ao_evento = None
        S.resolvia_nova({"item": self.it["id"], "lista": "todo.mercado", "tarefa": "Lavar o carro"})
        self.assertEqual(len(self.falta()), 1)
        S.r_erase(mock.Mock(read_body=lambda: {"confirm": True}), {})
        self.assertEqual((self.falta(), S.ligar_de_novo()), ([], 0))

    def edita_la(self, chave, itens=None, prazo=None, lista="todo.mercado"):
        """Alguém mudou a tarefa no ResolvIA."""
        self.recebe("x", {"tarefa": chave, "entity_id": lista, "equipamento": S._do_resolvia(lista, chave)[0] if itens is None else itens, "prazo": prazo})

    def test_1_226_2_a_ligacao_que_o_resolvia_nao_aceita_nao_volta_para_sempre(self):
        """O ResolvIA recebe, regrava o arquivo e não guarda a ligação: a conta de vezes recomeçava a cada arquivo, por 30 dias."""
        self.resolvia()
        vezes = []

        def recusa(tipo, d):
            vezes.append(d["tarefa"])
            quando = os.path.getmtime(self.arq) + 1
            os.utime(self.arq, (quando, quando))
        self.ha.ao_evento = recusa
        r = S.resolvia_nova({"item": self.it["id"], "lista": "todo.casa", "tarefa": "Limpar os vidros"})
        self.assertFalse(r["ligada"])
        faltam = [S.ligar_de_novo() for _ in range(S.LIGAR_VEZES + 4)]
        self.assertEqual((faltam[0], faltam[-1], self.falta()), (1, 0, []))
        self.assertEqual(len(vezes), S.LIGAR_VEZES + 1, "a da criação e mais cinco")

    def test_1_226_2_o_que_mudaram_no_resolvia_depois_fica(self):
        outro, terceiro = [i["id"] for i in self.store.data["items"] if i.get("room") and i["id"] != self.it["id"]][:2]
        nova = {"lista": "todo.mercado", "tarefa": "Trocar o filtro", "item": self.it["id"], "prazo": "2026-12-30"}
        self.resolvia(listas=[self.LISTA_APP])
        self.ha.ao_evento = None  # fechado
        S.resolvia_nova(nova)
        self.edita_la("trocar o filtro", outro, "2027-01-15")  # ele abriu, e a pessoa escolheu outro item e outro dia
        self.assertEqual((S.resolvia_tarefas(self.it["id"]), [t["prazo"] for t in S.resolvia_tarefas(outro)]), ([], ["2027-01-15"]), "a ficha já diz o de lá")
        self.ha.ao_evento = self.recebe
        self.assertEqual((S.ligar_de_novo(), S._do_resolvia("todo.mercado", "trocar o filtro")), (0, ([outro], "2027-01-15")))
        # só o prazo mudou lá: o item vai, e o prazo fica o de lá
        self.ha.ao_evento = None
        S.resolvia_nova({**nova, "tarefa": "Lavar o carro"})
        self.recebe("x", {"tarefa": "lavar o carro", "entity_id": "todo.mercado", "equipamento": [], "prazo": "2027-02-01"})
        self.ha.ao_evento = self.recebe
        self.assertEqual((S.ligar_de_novo(), S._do_resolvia("todo.mercado", "lavar o carro")), (0, ([self.it["id"]], "2027-02-01")))
        self.assertNotIn("prazo", self.ha.events[-1][1])
        # o Juntar (a ligação de antes trocada por outra), e a pessoa muda a tarefa antes da volta seguinte
        self.ha.ao_evento = None
        self.assertFalse(S._ligar_tarefas([("todo.mercado", "lavar o carro", [outro])]))
        self.edita_la("lavar o carro", terceiro)
        self.ha.ao_evento = self.recebe
        self.assertEqual((S.ligar_de_novo(), S._do_resolvia("todo.mercado", "lavar o carro")[0]), (0, [terceiro]))
        # duas mudanças daqui seguidas: o que a primeira já pôs lá não é uma mudança de ninguém
        self.ha.ao_evento = None
        S._ligar_tarefas([("todo.mercado", "lavar o carro", [outro])])
        S._ligar_tarefas([("todo.mercado", "lavar o carro", [self.it["id"]])])
        self.edita_la("lavar o carro", outro)
        self.ha.ao_evento = self.recebe
        self.assertEqual((S.ligar_de_novo(), S._do_resolvia("todo.mercado", "lavar o carro")[0]), (0, [self.it["id"]]))

    def test_1_226_2_o_resolvia_abrindo_nao_conta_como_mudanca(self):
        """Nos primeiros segundos ele grava o arquivo sem os equipamentos: não é alguém que tirou o item."""
        self.resolvia(tarefas={"todo.casa": {"varrer": "velho"}})
        self.ha.ao_evento = None
        S._ligar_tarefas([("todo.casa", "varrer", [self.it["id"]])])
        self.resolvia(equipamentos=False, quando=2000)
        self.assertEqual((S.ligar_de_novo(), len(self.falta())), (1, 1))
        self.resolvia(tarefas={"todo.casa": {"varrer": "velho"}}, quando=3000)
        self.ha.ao_evento = self.recebe
        self.assertEqual((S.ligar_de_novo(), S._do_resolvia("todo.casa", "varrer")[0]), (0, [self.it["id"]]))

    def test_1_226_2_uma_lista_que_nao_responde_nao_segura_as_outras(self):
        self.resolvia(listas=[self.LISTA_APP, {"id": "todo.casa", "nome": "Casa", "prazo": True}])
        self.ha.ao_evento = None
        S.resolvia_nova({"item": self.it["id"], "lista": "todo.mercado", "tarefa": "Lavar o carro", "prazo": "2026-11-20"})
        S.resolvia_nova({"item": self.it["id"], "lista": "todo.casa", "tarefa": "Varrer"})
        self.ha.ao_evento = self.recebe
        de_verdade = S._abertas

        def abertas(eid):
            if eid == "todo.mercado":
                raise S.erro_tecnico(502, S.HA_RECUSOU, "500: x")
            return de_verdade(eid)
        with mock.patch.object(S, "_abertas", abertas):
            self.assertEqual((S.ligar_de_novo(), self.falta()), (1, [("todo.mercado", "lavar o carro", self.it["id"])]), "a da lista fora do ar espera")
            self.assertApiError(502, S.resolvia_tarefas, self.it["id"])
            self.ha.states = [x for x in self.ha.states if x["entity_id"] != "todo.mercado"]  # apagada no Home Assistant
            self.assertEqual([t["tarefa"] for t in S.resolvia_tarefas(self.it["id"])], ["Varrer"], "a ficha segue com as outras")
            self.assertEqual((S.ligar_de_novo(), self.falta()), (0, []))
        with mock.patch.object(S, "ha_request", side_effect=S.erro_tecnico(504, S.HA_MUDO, "sem rede")):
            self.assertFalse(S._sem_a_lista("todo.mercado"), "sem o Home Assistant, não se sabe")
        self.assertFalse(S._sem_a_lista("todo.casa"))

    def test_1_226_2_a_tarefa_nova_nao_herda_o_prazo_da_de_antes(self):
        self.resolvia(listas=[self.LISTA_APP])
        self.ha.ao_evento = None
        nova = {"item": self.it["id"], "lista": "todo.mercado", "tarefa": "Trocar o filtro"}
        S.resolvia_nova({**nova, "prazo": "2026-12-30"})
        self.ha.todo_items["todo.mercado"][0]["status"] = "completed"
        self.assertFalse(S.resolvia_nova(nova)["ja_existia"])
        self.assertEqual([t["prazo"] for t in S.resolvia_tarefas(self.it["id"])], [""])
        self.ha.ao_evento = self.recebe
        self.assertEqual((S.ligar_de_novo(), S._do_resolvia("todo.mercado", "trocar o filtro")), (0, ([self.it["id"]], "")))

    def test_1_226_2_o_limite_de_itens_de_uma_tarefa(self):
        dez = [f"x-{n:03d}" for n in range(10)]
        self.resolvia(tarefas={"todo.casa": {"limpar os vidros": dez, "varrer": [*dez[:9], self.it["id"]]}})
        self.ha.todo_items["todo.casa"] = [{"summary": n, "uid": n, "status": "needs_action"} for n in ("Limpar os vidros", "Varrer")]
        self.assertApiError(409, S.resolvia_nova, {"item": self.it["id"], "lista": "todo.casa", "tarefa": "limpar os vidros"}, msg_part="já tem 10 itens")
        self.assertEqual((self.falta(), self.ha.events), ([], []))
        self.assertTrue(S.resolvia_nova({"item": self.it["id"], "lista": "todo.casa", "tarefa": "Varrer"})["ligada"], "o item já é um dos dez")

    def test_1_226_1_o_laco_nao_para_com_um_erro(self):
        voltas = []

        def volta():
            voltas.append(1)
            if len(voltas) == 3:
                raise KeyboardInterrupt
            raise S.ApiError(502, "sem resposta")
        with mock.patch.object(S.time, "sleep", lambda s: self.assertEqual(s, S.LIGAR_CADA)), mock.patch.object(S, "ligar_de_novo", volta), \
                self.assertLogs(S.log, "INFO") as lg, self.assertRaises(KeyboardInterrupt):
            S.ligar_loop()
        self.assertEqual(len(lg.output), 2)

    def test_as_tarefas_abertas_do_item(self):
        iid = self.it["id"]
        self.ha.todo_items = {
            "todo.casa": [{"summary": "Trocar o Filtro", "uid": "a", "status": "needs_action", "due": "2026-11-20"},
                          {"summary": "Limpar a coifa", "uid": "b", "status": "needs_action"},
                          {"summary": "Revisão", "uid": "c", "status": "completed"},
                          {"summary": "Outra coisa", "uid": "d", "status": "needs_action"}],
            "todo.mercado": [{"summary": "Pilhas", "uid": "e", "status": "needs_action"}]}
        self.resolvia(tarefas={"todo.casa": {"trocar o filtro": iid, "limpar a coifa": [iid, "outro"], "revisao": iid, "outra coisa": "outro"},
                               "todo.mercado": {"pilhas": "outro"}, "sensor.x": {"a": iid}})
        self.assertEqual(S.resolvia_tarefas(iid), [
            {"lista": "todo.casa", "nome_lista": "Casa", "tarefa": "Trocar o Filtro", "prazo": "2026-11-20", "uid": "a"},
            {"lista": "todo.casa", "nome_lista": "Casa", "tarefa": "Limpar a coifa", "prazo": "", "uid": "b"}],
            "as abertas ligadas ao item, as com prazo primeiro; a concluída e as de outro item ficam fora")
        self.assertEqual(len(self.ha.calls("POST", "/core/api/services/todo/get_items")), 1, "só pergunta à lista que tem tarefa do item")
        # com as listas do ResolvIA: o nome de lá (uma lista desmarcada lá fica com o do Home Assistant)
        self.resolvia(quando=2000, listas=[{"id": "todo.casa", "nome": "Minha casa", "cor": "#FF5A4F", "prazo": True}],
                      tarefas={"todo.casa": {"trocar o filtro": iid}, "todo.mercado": {"pilhas": iid}})
        self.assertEqual({(t["lista"], t["nome_lista"]) for t in S.resolvia_tarefas(iid)}, {("todo.casa", "Minha casa"), ("todo.mercado", "Mercado")})

    def test_1_49_o_prazo_que_o_resolvia_guarda(self):
        # uma lista sem data (a da Alexa) com o prazo guardado no ResolvIA 2.59.0: o prazo vai no evento, não para o
        # Home Assistant (que recusa)
        self.resolvia(listas=[{"id": "todo.mercado", "nome": "Mercado", "cor": "#FF5A4F", "prazo": False, "prazo_app": True}])
        self.assertEqual(S.resolvia_listas(), [{"id": "todo.mercado", "nome": "Mercado", "cor": "#FF5A4F", "prazo": True, "app": True}])
        S.resolvia_nova({"item": self.it["id"], "lista": "todo.mercado", "tarefa": "Comprar pilhas", "prazo": "2026-11-20"})
        self.assertEqual(self.ha.todo_items["todo.mercado"], [{"summary": "Comprar pilhas", "uid": "u1", "status": "needs_action"}], "sem data no Home Assistant")
        self.assertEqual(self.ha.events[-1][1]["prazo"], "2026-11-20")
        # 1.226.1: e volta do ResolvIA (o prazos_app): a ficha mostrava a tarefa sem a data
        self.assertEqual([(t["tarefa"], t["prazo"]) for t in S.resolvia_tarefas(self.it["id"])], [("Comprar pilhas", "2026-11-20")])
        self.resolvia(quando=2000, prazos=False, listas=[{"id": "todo.mercado", "nome": "Mercado", "cor": "#FF5A4F", "prazo": False, "prazo_app": True}])
        self.assertEqual(S.resolvia_listas()[0]["prazo"], False, "Controlar prazos desligado lá")

    def test_1_48_1_a_mesma_tarefa_uma_vez_so(self):
        # no ResolvIA, as tarefas de mesmo nome numa lista são uma só (a taskKey): aparece uma vez, com quantas há
        iid = self.it["id"]
        self.ha.todo_items = {"todo.casa": [{"summary": "Limpar filtros", "uid": k, "status": "needs_action"} for k in "abc"]
                              + [{"summary": "limpar  Filtros", "uid": "d", "status": "needs_action", "due": "2026-11-20"}]}
        self.resolvia(tarefas={"todo.casa": {"limpar filtros": [iid, "outro", "mais_um"]}})
        self.assertEqual(S.resolvia_tarefas(iid), [{"lista": "todo.casa", "nome_lista": "Casa", "tarefa": "Limpar filtros", "prazo": "2026-11-20", "uid": "a", "iguais": 4}])

    def test_1_48_1_nova_com_o_nome_de_uma_aberta_liga_a_ela(self):
        # já há "Limpar filtros" aberta na lista, ligada a outros equipamentos: não cria outra igual; este item entra
        # junto dos outros (antes, a nova trocava os equipamentos da que já existia)
        outro = next(i for i in self.store.data["items"] if i.get("room") and i["id"] != self.it["id"] and i["room"] != self.it["room"])
        self.ha.todo_items = {"todo.casa": [{"summary": "Limpar filtros", "uid": "a", "status": "needs_action"}]}
        self.resolvia(tarefas={"todo.casa": {"limpar filtros": [outro["id"], "sumiu"]}})
        r = S.resolvia_nova({"item": self.it["id"], "lista": "todo.casa", "tarefa": "limpar filtros", "prazo": "2026-11-20"})
        self.assertEqual((r["tarefa"], r["ja_existia"], r["ligada"]), ("Limpar filtros", True, True))
        self.assertEqual(len(self.ha.todo_items["todo.casa"]), 1, "nada de tarefa repetida")
        self.assertEqual(self.ha.events, [("resolvia_comodo", {"entity_id": "todo.casa", "tarefa": "Limpar filtros", "equipamento": [outro["id"], "sumiu", self.it["id"]],
                                                               "origem": "InventarIA", "comodo": [outro["room"], self.it["room"]]})])
        # já ligada a este item: continua uma só, sem repetir o item
        self.resolvia(quando=2000, tarefas={"todo.casa": {"limpar filtros": [outro["id"], self.it["id"]]}})
        S.resolvia_nova({"item": self.it["id"], "lista": "todo.casa", "tarefa": "Limpar filtros"})
        self.assertEqual(self.ha.events[-1][1]["equipamento"], [outro["id"], self.it["id"]])
        self.assertEqual(len(self.ha.todo_items["todo.casa"]), 1)

    def test_o_nome_como_o_resolvia_guarda(self):
        self.assertEqual(S.task_key("  Trocar   o FILTRO da Cozinha  "), "trocar o filtro da cozinha")
        self.assertEqual(S.task_key("Revisão do ar-condicionado"), "revisao do ar-condicionado")

    def test_1_156_concluir(self):
        # o ✓ da ficha: marca a tarefa aberta como concluída no Home Assistant, pelo uid; sem ele, pelo nome
        iid = self.it["id"]
        self.assertApiError(409, S.resolvia_concluir, {"item": iid, "lista": "todo.casa", "uid": "a"}, msg_part="Usar equipamentos")
        self.ha.todo_items = {"todo.casa": [{"summary": "Trocar o filtro", "uid": "a", "status": "needs_action"},
                                            {"summary": "Limpar a coifa", "uid": "b", "status": "needs_action"}],
                              "todo.mercado": [{"summary": "Pilhas", "status": "needs_action"}]}
        self.resolvia(tarefas={"todo.casa": {"trocar o filtro": iid, "limpar a coifa": "outro"}, "todo.mercado": {"pilhas": iid}})
        self.assertApiError(404, S.resolvia_concluir, {"item": iid, "lista": "todo.casa", "uid": "b"}, msg_part="não está mais aberta")
        self.assertApiError(404, S.resolvia_concluir, {"item": iid, "lista": "todo.mercado", "uid": "a"}, msg_part="não está mais aberta")
        r = S.resolvia_concluir({"item": iid, "lista": "todo.casa", "uid": "a", "tarefa": "outro nome"}, "Ana")
        self.assertEqual(r, {"ok": True, "tarefa": "Trocar o filtro", "nome_lista": "Casa"})
        self.assertEqual(self.ha.calls("POST", "/core/api/services/todo/update_item")[-1]["body"], {"entity_id": "todo.casa", "item": "a", "status": "completed"})
        self.assertEqual(self.ha.todo_items["todo.casa"][0]["status"], "completed")
        S.resolvia_concluir({"item": iid, "lista": "todo.mercado", "tarefa": "Pilhas"})
        self.assertEqual(self.ha.calls("POST", "/core/api/services/todo/update_item")[-1]["body"]["item"], "Pilhas", "sem o uid, pelo nome")
        self.assertEqual(S.resolvia_tarefas(iid), [], "nenhuma aberta")
        self.assertApiError(404, S.resolvia_concluir, {"item": iid, "lista": "todo.casa", "uid": "a"})


class TarefaDaCronologia(UnitBase):
    """1.174.0 (o dono: "ele poderia abrir o editar lá do cronologia quando é isso aqui, tanto no resolvia quanto no
    inventaria"): uma manutenção ou rotina que a CronologIA leva ao ResolvIA vem com o calendário e o evento de lá (o
    espelho do share/cronologia/integracao.json, CronologIA 1.183.0), e o /api/data leva a tela dela. Tudo inventado."""
    TELA = "/api/hassio_ingress/CrTeste_12345"

    def setUp(self):
        super().setUp()
        pasta = tempfile.mkdtemp(prefix="inv-cr-")
        self.rv, self.cr = os.path.join(pasta, "resolvia.json"), os.path.join(pasta, "cronologia.json")
        for nome, arq in (("RESOLVIA_ARQ", self.rv), ("CRONOLOGIA_ARQ", self.cr)):
            p = mock.patch.object(S, nome, arq)
            p.start()
            self.addCleanup(p.stop)
        S._rv.update(mtime=None, info=None)
        S._cr.update(mtime=None, info=None)
        self.iid = next(i for i in self.store.data["items"] if i.get("room"))["id"]
        self.ha = self.fake_ha()
        self.ha.states += [dict(x) for x in LISTAS]
        self.ha.todo_items = {"todo.casa": [{"summary": "Trocar o filtro", "uid": "u-manut", "status": "needs_action"},
                                            {"summary": "Varrer a garagem", "uid": "u-rv", "status": "needs_action"}]}
        with open(self.rv, "w", encoding="utf-8") as f:
            json.dump({"app": "ResolvIA", "equipamentos": {"lista": [], "tarefas": {"todo.casa": {"trocar o filtro": self.iid, "varrer a garagem": self.iid}}}}, f)
        self.quando = 1000

    def cronologia(self, **mais):
        self.quando += 1000
        corpo = {"app": "CronologIA", "nome": "CronologIA", "tela": self.TELA,
                 "espelho": {"todo.casa": {"u-manut": {"pontos": 5, "tipo": "manutencao", "cal": "calendar.casa", "ev": "ev-123"}}}}
        corpo.update(mais)
        with open(self.cr, "w", encoding="utf-8") as f:
            json.dump(corpo, f)
        os.utime(self.cr, (self.quando, self.quando))

    def onde(self):
        return {t["tarefa"]: (t.get("cal"), t.get("ev")) for t in S.resolvia_tarefas(self.iid)}

    def test_sem_a_cronologia_nada_muda(self):
        self.assertIsNone(S.cronologia_tela())
        self.assertEqual(S.cronologia_espelho(), {})
        self.assertEqual(self.onde(), {"Trocar o filtro": (None, None), "Varrer a garagem": (None, None)})

    def test_a_tarefa_da_cronologia_com_o_evento_de_la(self):
        self.cronologia()
        self.assertEqual(S.cronologia_tela(), self.TELA)
        self.assertEqual(self.onde(), {"Trocar o filtro": ("calendar.casa", "ev-123"), "Varrer a garagem": (None, None)},
                         "só a que a CronologIA leva ao ResolvIA")
        self.cronologia(app="cronologia")
        self.assertEqual(S.cronologia_tela(), self.TELA, "o id, como a CronologIA vai gravar")

    def test_so_com_a_tela_e_as_tarefas_do_resolvia_ligadas_la(self):
        self.cronologia(resolvia=False)
        self.assertEqual(S.cronologia_espelho(), {}, "as Tarefas do ResolvIA desligadas na CronologIA")
        self.cronologia(tela=None)
        self.assertEqual(S.cronologia_espelho(), {}, "sem a tela, nada para abrir")
        for ruim in ("/app/cronologia", "/api/hassio_ingress/a b", "/api/hassio_ingress/curta", 12):
            self.cronologia(tela=ruim)
            self.assertIsNone(S.cronologia_tela(), ruim)
        self.cronologia(app="OutroApp")
        self.assertIsNone(S.cronologia_tela(), "outro app no arquivo")
        self.quando += 1000
        with open(self.cr, "w", encoding="utf-8") as f:
            f.write("{quebrado")
        os.utime(self.cr, (self.quando, self.quando))
        self.assertIsNone(S.cronologia_info(), "um arquivo que não abre")

    def test_o_espelho_so_com_o_que_vale(self):
        self.cronologia(espelho={"todo.casa": {"a": {"cal": "calendar.casa", "ev": "  ev-1  "}, "b": {"cal": "Calendar.X", "ev": "e"},
                                               "c": {"cal": "calendar.casa", "ev": " "}, "d": {"cal": "calendar.casa"}, "e": "x"},
                                 "sensor.x": {"f": {"cal": "calendar.casa", "ev": "e"}}, "todo.vazia": []})
        self.assertEqual(S.cronologia_espelho(), {"todo.casa": {"a": {"cal": "calendar.casa", "ev": "ev-1"}}})
        self.cronologia(espelho=["todo.casa"])
        self.assertEqual(S.cronologia_espelho(), {})

    def test_o_api_data_leva_a_tela(self):
        class H:
            out = None

            def user(self):
                return None

            def send_json(self, o):
                H.out = o
        S.r_data(H(), {})
        self.assertIsNone(H.out["cronologia_tela"])
        self.cronologia()
        S.r_data(H(), {})
        self.assertEqual(H.out["cronologia_tela"], self.TELA)
