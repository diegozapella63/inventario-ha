"""1.192.0 (a revisão _revisao/sensores.md; o dono: «pode seguir em todas sim»): os sensores que não dependem da IA,
sensor.inventaria_consumiveis_acabaram (SE-IN1) e sensor.inventaria_garantias_30_dias (SE-IN2) (consumiveis_state,
garantias_state, publish_mais_sensores, remove_mais_sensores), e a volta dos sensores depois de o Home Assistant reiniciar
(SE-VA2: sensores_mandados, sumiu_do_home_assistant, sensores_volta, usage_sensor_loop), com o Home Assistant simulado.
Hoje é 2026-11-04, uma quarta (INV_HOJE)."""
import unittest
from unittest import mock

from _boot import UnitBase, helpers, server as S


class Base(UnitBase):
    def setUp(self):
        super().setUp()
        self.ha = self.fake_ha()
        self.store.settings.update(ha_sensors=True)

    def consumivel(self, iid, nome, dur, desde, **mais):
        """Um consumível que dura `dur` dias contados de `desde` (AAAA-MM-DD)."""
        room = self.store.create_room({"kind": "consumiveis"})
        it = {"id": iid, "room": room["id"], "name": nome, "qty": "1", "value": 0, "cat": "c-outros", "photos": [], "dur": dur,
              "durAt": desde + "T10:00:00-03:00", "createdAt": "2026-01-02T10:00:00-03:00", **mais}
        self.store.data["items"].append(it)
        return it

    def liga_consumiveis(self):
        self.store.settings.update(consumiveis=True)
        self.consumivel("con-001", "Filtro de água", 30, "2026-10-01")  # acabou em 31/10
        self.consumivel("con-002", "Pilha AA", 30, "2026-09-01")  # acabou em 01/10: a mais antiga primeiro
        self.consumivel("con-003", "Detergente", 30, "2026-10-06")  # acaba em 05/11, esta semana (até o domingo, 08/11)
        self.consumivel("con-004", "Sabão em pó", 30, "2026-11-01")  # acaba em 01/12
        self.consumivel("con-005", "Esponja", 7, "2026-09-01", archived=True)  # arquivado: fica de fora
        self.consumivel("con-006", "Vela", 0, "2026-09-01")  # sem duração: fica de fora

    def garantia(self, iid, ate):
        self.store.item(iid)["warranty"] = ate

    def posts(self, ent):
        return self.ha.calls("POST", "/core/api/states/" + ent)


class Consumiveis(Base):
    def test_os_que_ja_acabaram_esta_semana_e_o_proximo(self):
        self.liga_consumiveis()
        st = S.consumiveis_state()
        a = st["attributes"]
        self.assertEqual(st["state"], 2)
        self.assertEqual(a["itens"], [{"nome": "Pilha AA", "comodo": "", "desde": "2026-10-01"},
                                      {"nome": "Filtro de água", "comodo": "", "desde": "2026-10-31"}])
        self.assertEqual((a["esta_semana"], a["proximo"], a["proximo_em"]), (["Detergente"], "Detergente", "2026-11-05"))
        self.assertEqual((a["friendly_name"], a["unit_of_measurement"], a["state_class"], a["icon"]),
                         ("InventarIA: consumíveis que já acabaram", "consumíveis", "measurement", "mdi:cart-remove"))

    def test_a_mesma_conta_dos_graficos(self):
        self.liga_consumiveis()
        ind = {i["id"]: i["valor"] for i in S.indicadores()["itens"]}
        self.assertEqual(ind["consumiveis_acabaram"], S.consumiveis_state()["state"], "o nome e o número do indicadores")

    def test_o_comodo_com_consumiveis_por_comodo(self):
        self.liga_consumiveis()
        self.store.item("con-001")["usedIn"] = ["cozinha", "lavanderia"]
        self.assertEqual(S.consumiveis_state()["attributes"]["itens"][1]["comodo"], "", "sem Consumíveis por cômodo, sem o cômodo")
        self.store.settings["cons_comodo"] = True
        self.assertEqual(S.consumiveis_state()["attributes"]["itens"][1]["comodo"], "Cozinha, Lavanderia")

    def test_nada_acabou_nem_vai_acabar(self):
        self.store.settings.update(consumiveis=True)
        self.consumivel("con-001", "Filtro de água", 365, "2026-11-01")
        a = S.consumiveis_state()["attributes"]
        self.assertEqual((S.consumiveis_state()["state"], a["itens"], a["esta_semana"], a["icon"]), (0, [], [], "mdi:cart-check"))
        self.assertEqual((a["proximo"], a["proximo_em"]), ("Filtro de água", "2027-11-01"))
        self.store.item("con-001")["dur"] = 0
        a = S.consumiveis_state()["attributes"]
        self.assertEqual((a["proximo"], a["proximo_em"]), (None, None), "sem duração, sem o próximo")

    def test_ate_30_itens(self):
        self.store.settings.update(consumiveis=True)
        for n in range(35):
            self.consumivel(f"con-{n:03d}", f"Pilha {n:02d}", 7, "2026-09-01")
        st = S.consumiveis_state()
        self.assertEqual((st["state"], len(st["attributes"]["itens"])), (35, 30))

    def test_sem_usar_consumiveis_nao_tem(self):
        self.assertIsNone(S.consumiveis_state())


class Garantias(Base):
    def test_as_que_acabam_em_30_dias(self):
        self.garantia("sal-007", "2026-11-20")  # 16 dias
        self.garantia("coz-004", "2026-11-04")  # hoje: 0 dia, entra
        self.garantia("esc-001", "2026-12-04")  # 30 dias: entra
        self.garantia("qua-005", "2026-12-05")  # 31 dias: fora
        self.garantia("lav-001", "2026-11-03")  # já acabou: fora
        st = S.garantias_state()
        self.assertEqual(st["state"], 3)
        self.assertEqual(st["attributes"]["itens"], [
            {"nome": "Geladeira frost free inox", "comodo": "Cozinha", "ate": "2026-11-04", "dias": 0},
            {"nome": "Smart TV 55 polegadas", "comodo": "Sala de estar", "ate": "2026-11-20", "dias": 16},
            {"nome": "Notebook 14 polegadas", "comodo": "Escritório", "ate": "2026-12-04", "dias": 30}])
        a = st["attributes"]
        self.assertEqual((a["friendly_name"], a["unit_of_measurement"], a["state_class"], a["icon"]),
                         ("InventarIA: garantias que acabam em 30 dias", "garantias", "measurement", "mdi:shield-alert-outline"))
        ind = {i["id"]: i["valor"] for i in S.indicadores()["itens"]}
        self.assertEqual(ind["garantias_30_dias"], 3, "o nome e o número do indicadores")

    def test_sem_nenhuma(self):
        st = S.garantias_state()
        self.assertEqual((st["state"], st["attributes"]["itens"], st["attributes"]["icon"]), (0, [], "mdi:shield-check-outline"))

    def test_sem_controlar_garantia_ou_sem_itens_e_bens_nao_tem(self):
        self.store.settings["garantia"] = False
        self.assertIsNone(S.garantias_state())
        self.store.settings.update(garantia=True, itens=False, bens=False, consumiveis=True)
        self.assertIsNone(S.garantias_state())


class Publicar(Base):
    def test_manda_os_dois_sem_depender_da_ia(self):
        self.store.settings.update(ai=False)
        self.liga_consumiveis()
        S.publish_mais_sensores()
        self.assertEqual(self.ha.state(S.CONS_SENSOR)["state"], "2")
        self.assertEqual(self.ha.state(S.GAR_SENSOR)["state"], "0")

    def test_so_manda_de_novo_quando_muda_ou_depois_de_15_minutos(self):
        S.publish_mais_sensores()
        S.publish_mais_sensores()
        self.assertEqual(len(self.posts(S.GAR_SENSOR)), 1)
        self.garantia("sal-007", "2026-11-20")
        S.publish_mais_sensores()
        self.assertEqual(len(self.posts(S.GAR_SENSOR)), 2)
        S._mais_sensores[S.GAR_SENSOR]["at"] -= 901
        S.publish_mais_sensores()
        self.assertEqual(len(self.posts(S.GAR_SENSOR)), 3)
        S.publish_mais_sensores(force=True)
        self.assertEqual(len(self.posts(S.GAR_SENSOR)), 4, "com force, sempre")

    def test_o_recurso_desligado_tira_o_sensor(self):
        self.liga_consumiveis()
        S.publish_mais_sensores()
        self.store.settings["consumiveis"] = False
        S.publish_mais_sensores()
        self.assertIsNone(self.ha.state(S.CONS_SENSOR))
        self.assertIsNone(S._mais_sensores[S.CONS_SENSOR]["sig"])
        n = len(self.ha.calls("DELETE"))
        S.publish_mais_sensores()
        self.assertEqual(len(self.ha.calls("DELETE")), n, "já tirado: não pede de novo")
        S.publish_mais_sensores(force=True)
        self.assertEqual(len(self.ha.calls("DELETE")), n + 1, "com force, pede de novo (o que ficou de antes)")

    def test_desligados_ou_simulado_nao_publicam(self):
        self.store.settings["ha_sensors"] = False
        S.publish_mais_sensores()
        self.store.settings["ha_sensors"] = True
        with mock.patch.object(S, "AI_MOCK", True):
            S.publish_mais_sensores()
            S.remove_mais_sensores()
        self.assertEqual(self.ha.calls(), [])

    def test_home_assistant_fora_do_ar_tenta_de_novo(self):
        with mock.patch.object(S, "HA_API", f"http://127.0.0.1:{helpers.free_port()}/core/api"):
            S.publish_mais_sensores()
        self.assertIsNone(S._mais_sensores[S.GAR_SENSOR]["sig"])
        S.publish_mais_sensores()
        self.assertEqual(len(self.posts(S.GAR_SENSOR)), 1)
        with mock.patch.object(S, "HA_API", f"http://127.0.0.1:{helpers.free_port()}/core/api"):
            S.publish_mais_sensores(force=True)
        self.assertIsNone(S._mais_sensores[S.GAR_SENSOR]["sig"], "o que já tinha ido e falhou: tenta na próxima volta")

    def test_publicar_e_tirar_todos(self):
        self.liga_consumiveis()
        S.publish_sensors()
        for ent in (S.USAGE_SENSOR, S.RECALL_SENSOR, S.CONS_SENSOR, S.GAR_SENSOR):
            self.assertIsNotNone(self.ha.state(ent), ent)
        self.assertEqual(S.sensores_mandados(), sorted([S.USAGE_SENSOR, S.RECALL_SENSOR, S.CONS_SENSOR, S.GAR_SENSOR]))
        self.store.settings["ai"] = False
        S.publish_sensors()
        self.assertEqual((self.ha.state(S.USAGE_SENSOR), self.ha.state(S.RECALL_SENSOR)), (None, None), "sem a IA, os dois dela saem")
        self.assertIsNotNone(self.ha.state(S.CONS_SENSOR))
        S.remove_sensors()
        self.assertEqual([self.ha.state(e) for e in (S.CONS_SENSOR, S.GAR_SENSOR)], [None, None])
        self.assertEqual(S.sensores_mandados(), [])


class Volta(Base):
    """A volta de cada minuto (sensores_volta) e a SE-VA2."""

    def test_manda_os_sensores_e_volta_depois_do_reinicio(self):
        self.liga_consumiveis()
        S.sensores_volta(agora=1000.0)
        self.assertIsNotNone(self.ha.state(S.CONS_SENSOR))
        self.assertIsNotNone(self.ha.state(S.USAGE_SENSOR))
        self.ha.states = [s for s in self.ha.states if "inventaria" not in s["entity_id"]]  # o Home Assistant reiniciou
        S.sensores_volta(agora=1100.0)  # antes dos 5 minutos: nem pergunta
        self.assertIsNone(self.ha.state(S.GAR_SENSOR))
        self.assertEqual(self.ha.calls("GET", "/core/api/states/" + S.RECALL_SENSOR), [])
        S.sensores_volta(agora=1400.0)
        self.assertEqual(len(self.ha.calls("GET", "/core/api/states/" + S.RECALL_SENSOR)), 1, "pergunta pelo primeiro, em ordem alfabética")
        for ent in (S.USAGE_SENSOR, S.RECALL_SENSOR, S.CONS_SENSOR, S.GAR_SENSOR):
            self.assertIsNotNone(self.ha.state(ent), f"{ent} volta na hora")

    def test_o_sensor_que_existe_ou_o_home_assistant_fora_do_ar_nao_manda_de_novo(self):
        S.sensores_volta(agora=1000.0)
        n = len(self.posts(S.GAR_SENSOR))
        S.sensores_volta(agora=1400.0)
        self.assertEqual(len(self.posts(S.GAR_SENSOR)), n, "o sensor existe: nada muda")
        self.assertFalse(S.sumiu_do_home_assistant(S.GAR_SENSOR))
        with mock.patch.object(S, "HA_API", f"http://127.0.0.1:{helpers.free_port()}/core/api"):
            self.assertFalse(S.sumiu_do_home_assistant(S.GAR_SENSOR), "fora do ar não é sumido")
        self.assertTrue(S.sumiu_do_home_assistant("sensor.inventaria_que_nao_existe"))

    def test_sem_a_opcao_tira_uma_vez(self):
        S.sensores_volta(agora=1000.0)
        self.store.settings["ha_sensors"] = False
        S.sensores_volta(agora=1060.0)
        self.assertIsNone(self.ha.state(S.GAR_SENSOR))
        n = len(self.ha.calls("DELETE"))
        S.sensores_volta(agora=1120.0)
        self.assertEqual(len(self.ha.calls("DELETE")), n, "uma vez só")
        self.store.settings["ha_sensors"] = True
        S.sensores_volta(agora=1180.0)
        self.assertIsNotNone(self.ha.state(S.GAR_SENSOR), "ligada de novo, volta")

    def test_sem_a_ia_tira_os_dois_dela_uma_vez(self):
        S.sensores_volta(agora=1000.0)
        self.store.settings["ai"] = False
        S.sensores_volta(agora=1060.0)
        self.assertEqual((self.ha.state(S.USAGE_SENSOR), self.ha.state(S.RECALL_SENSOR)), (None, None))
        self.assertIsNotNone(self.ha.state(S.GAR_SENSOR), "o das garantias fica")
        n = len(self.ha.calls("DELETE"))
        S.sensores_volta(agora=1120.0)
        self.assertEqual(len(self.ha.calls("DELETE")), n, "uma vez só")

    def test_novidades_desligadas_tiram_o_do_recall(self):
        S.sensores_volta(agora=1000.0)
        self.store.settings["news"] = False
        S.sensores_volta(agora=1060.0)
        self.assertIsNone(self.ha.state(S.RECALL_SENSOR))
        self.assertIsNotNone(self.ha.state(S.USAGE_SENSOR))

    def test_sem_home_assistant_nao_faz_nada(self):
        with mock.patch.object(S, "SUPERVISOR_TOKEN", None):
            S.sensores_volta(agora=1000.0)
        self.assertEqual(self.ha.calls(), [])

    def test_o_laco_chama_a_volta_e_segue_depois_de_um_erro(self):
        class Parar(BaseException):
            pass
        with mock.patch.object(S.time, "sleep", side_effect=[None, None, Parar()]), \
                mock.patch.object(S, "sensores_volta", side_effect=[RuntimeError("falhou"), None]) as volta:
            with self.assertRaises(Parar):
                S.usage_sensor_loop()
        self.assertEqual(volta.call_count, 2, "o erro de uma volta não para o laço")


if __name__ == "__main__":
    unittest.main()
