"""1.227.0, IN-N01 e IN-N02: os aparelhos do Home Assistant (escolher, associar a um item) e a pilha de cada item. A casa é a de
teste e os aparelhos são inventados; o Home Assistant é o de mentira."""
import json
from unittest import mock

from _boot import UnitBase, server as S

import aparelhos as A
import ferramentas as F
import juntar

ANA = {"id": "person.ana", "nome": "Ana"}


def ent(eid, dev, plataforma="zha", **k):
    return {"entity_id": eid, "device_id": dev, "platform": plataforma, "unique_id": eid, **k}


def bat(eid, valor, **k):
    return {"entity_id": eid, "state": str(valor), "attributes": {"device_class": "battery", "unit_of_measurement": "%", **k}}


AREAS = [{"area_id": "a-sala", "name": "Sala de estar"}, {"area_id": "a-var", "name": "Garagem"}]
DEVS = [
    {"id": "d-porta", "name": "Sensor da porta", "manufacturer": "Marca X", "model": "PX1", "area_id": "a-sala", "serial_number": "SN123456789"},
    {"id": "d-tv1", "name": "TV da sala", "name_by_user": "TV grande", "manufacturer": "Marca Y", "model": "", "area_id": "a-sala"},
    {"id": "d-tv2", "name": "TV Grande", "manufacturer": "Marca Y", "model": "TV55", "area_id": "a-sala"},
    {"id": "d-luz", "name": "Lâmpada", "manufacturer": "", "model": "L9", "area_id": None},
    {"id": "d-sol", "name": "Sol", "entry_type": "service"},
    {"id": "d-velho", "name": "Velho", "disabled_by": "user"},
    {"id": "d-vazio", "name": "Sem nada"},
    {"id": "d-anon", "name": ""},
    {"id": "x y", "name": "Id estranho"},
    {"id": "d-cel", "name": "Celular da Ana"},
]
ENTS = [
    ent("sensor.porta_bateria", "d-porta"), ent("sensor.porta_battery_type", "d-porta", "battery_notes"),
    ent("media_player.tv", "d-tv1"), ent("remote.tv", "d-tv2"), ent("light.lampada", "d-luz", area_id="a-var"),
    ent("sun.sun", "d-sol"), ent("sensor.velho", "d-velho"), ent("sensor.vazio", "d-vazio", disabled_by="user"),
    ent("sensor.anon", "d-anon"), ent("sensor.estranho", "x y"),
    ent("sensor.cel_battery_level", "d-cel", "mobile_app"), ent("binary_sensor.cel_fraca", "d-cel", "mobile_app"),
]
ESTADOS = [
    bat("sensor.porta_bateria", 12), {"entity_id": "sensor.porta_battery_type", "state": "2x CR2032", "attributes": {}},
    {"entity_id": "media_player.tv", "state": "on", "attributes": {}}, bat("sensor.cel_battery_level", 80),
    {"entity_id": "binary_sensor.cel_fraca", "state": "on", "attributes": {"device_class": "battery"}},
]


class AsContas(UnitBase):
    def test_a_pilha_escrita_ou_dita(self):
        for de, vira in (("cr2032", ("CR2032", 1)), ("2 aa", ("AA", 2)), ("3x AAA", ("AAA", 3)), ({"tipo": " Pilha  chata ", "n": "2"}, ("Pilha chata", 2)),
                         ({"tipo": "9v"}, ("9V", 1)), ("recarregavel", ("Recarregável", 1)), ({"tipo": "Recarregável", "n": 4}, ("Recarregável", 1)),
                         ({"tipo": "AA", "n": 99}, ("AA", 20)), ({"tipo": "AA", "n": "x"}, ("AA", 1)), ({"tipo": "AA", "n": -3}, ("AA", 1))):
            p = A.clean_pilha(de)
            self.assertEqual((p["tipo"], p["n"]), vira, de)
        for nada in (None, "", "  ", {}, {"tipo": ""}, 5, []):
            self.assertIsNone(A.clean_pilha(nada), nada)
        self.assertEqual([A.pilha_txt(A.clean_pilha(x)) for x in ("AA", "2 AA", "")], ["AA", "2 AA", ""])

    def test_o_que_se_compra(self):
        self.assertEqual(A.compra_de(A.clean_pilha("2 AA")), {"id": "pilha:aa", "name": "Pilha AA"})
        self.assertEqual(A.compra_de({"tipo": "Pilha chata (média)", "n": 1})["id"], "pilha:pilha-chata-media")
        self.assertIsNone(A.compra_de(A.clean_pilha("Recarregável")), "não há o que comprar")
        self.assertIsNone(A.compra_de(None))

    def test_o_battery_notes(self):
        notas = lambda st, **a: A._das_notas({"state": st, "attributes": a})  # noqa: E731
        self.assertEqual(notas("CR2032"), {"tipo": "CR2032", "n": 1})
        self.assertEqual(notas("2x AA"), {"tipo": "AA", "n": 2})
        self.assertEqual(notas("x", battery_type="AAA", battery_quantity=3), {"tipo": "AAA", "n": 3})
        self.assertEqual(notas("Rechargeable"), {"tipo": "Recarregável", "n": 1})
        for nada in ("unknown", "unavailable", "", "MANUAL"):
            self.assertIsNone(notas(nada), nada)

    def test_quanto_a_bateria_tem(self):
        self.assertEqual(A._bateria("sensor.x", bat("sensor.x", 12.4)), 12)
        self.assertEqual(A._bateria("sensor.x", bat("sensor.x", 140)), 100)
        self.assertIsNone(A._bateria("sensor.x", bat("sensor.x", "unavailable")))
        self.assertIsNone(A._bateria("sensor.x", bat("sensor.x", "boa")))
        self.assertIsNone(A._bateria("sensor.x", bat("sensor.x", 3, unit_of_measurement="V")), "a tensão não é a carga")
        self.assertIsNone(A._bateria("switch.x", bat("switch.x", 3)))
        bi = lambda st: A._bateria("binary_sensor.x", {"state": st, "attributes": {"device_class": "battery"}})  # noqa: E731
        self.assertEqual((bi("on"), bi("off")), (-1, 100))
        self.assertEqual([A.bateria_txt(n) for n in (None, -1, 12)], ["", "fraca", "12%"])

    def test_a_lista_dos_aparelhos(self):
        v = A.montar(DEVS, ENTS, AREAS, ESTADOS, lambda t: t.replace("Lâmpada", "Lâmpada do teto"))
        self.assertEqual([(a["nome"], a["area"]) for a in v], [("Lâmpada do teto", "Garagem"), ("Sensor da porta", "Sala de estar"), ("TV grande", "Sala de estar"), ("Celular da Ana", "")],
                         "pelo cômodo e pelo nome; sem o serviço, o desligado, o sem nome e o sem entidade; os sem cômodo, no fim")
        luz, porta, tv, cel = v
        self.assertEqual((porta["marca"], porta["modelo"], porta["bateria"], porta["pilha"], porta["sensores"]), ("Marca X", "PX1", 12, {"tipo": "CR2032", "n": 2}, ["sensor.porta_bateria"]))
        self.assertEqual((tv["ids"], tv["marca"], tv["modelo"]), (["d-tv1", "d-tv2"], "Marca Y", "TV55"), "a mesma TV de duas integrações é uma só")
        self.assertEqual((luz["marca"], luz["modelo"]), ("", "L9"), "o cômodo também vem da entidade")
        self.assertEqual(cel["bateria"], -1, "vale a pior")
        self.assertNotIn("SN123", json.dumps(v), "o número de série nunca sai")
        self.assertEqual(A.montar(None, "x", [1], {}), [])

    def test_os_ids_de_um_item(self):
        self.assertEqual(A.clean_ha(["a", "a", 3, "", "b c", "b"]), ["a", "b"])
        self.assertEqual(A.clean_ha("a"), [])
        self.assertEqual(len(A.clean_ha([f"d{i}" for i in range(30)])), A.POR_ITEM)


class Base(UnitBase):
    def setUp(self):
        super().setUp()
        self.ha = self.fake_ha()
        self.ha.areas, self.ha.devices, self.ha.registry = AREAS, json.loads(json.dumps(DEVS)), ENTS
        self.ha.states = [*self.ha.states, *json.loads(json.dumps(ESTADOS))]
        S._aparelhos.update(em=None, v=[])
        self.addCleanup(S._aparelhos.update, em=None, v=[])
        self.store.settings["aparelhos"] = True
        self.it, self.outro = self.items_in("sala")[:2]

    def poe(self, muda, it=None):
        return self.store.update_item((it or self.it)["id"], muda, "Ana")

    def rota(self, fn):
        h = mock.Mock()
        fn(h, {})
        return h.send_json.call_args[0][0]

    def bateria(self, valor, eid="sensor.porta_bateria"):
        next(s for s in self.ha.states if s["entity_id"] == eid)["state"] = str(valor)
        S._aparelhos["em"] = None


class NoItem(Base):
    def test_a_pilha_e_o_aparelho_gravam_e_saem(self):
        self.poe({"pilha": "2 aa", "ha": ["d-porta", "d-porta"]})
        i = self.item(self.it["id"])
        self.assertEqual((i["pilha"], i["ha"]), ({"tipo": "AA", "n": 2}, ["d-porta"]))
        self.poe({"name": "Outro nome"})
        self.assertEqual(self.item(self.it["id"])["pilha"], {"tipo": "AA", "n": 2}, "mudar outra coisa não mexe nela")
        self.poe({"pilha": None, "ha": []})
        self.assertFalse({"pilha", "ha"} & set(self.item(self.it["id"])))

    def test_um_aparelho_de_um_item_so(self):
        self.poe({"ha": ["d-porta"]})
        self.assertApiError(409, self.poe, {"ha": ["d-porta"]}, self.outro, msg_part=self.item(self.it["id"])["name"])
        self.assertApiError(409, self.store.create_items, [{"room": "sala", "name": "Sensor", "ha": ["d-porta"]}], "Ana")
        self.poe({"ha": ["d-porta", "d-luz"]})
        self.assertEqual(self.item(self.it["id"])["ha"], ["d-porta", "d-luz"], "o próprio item não conta")

    def test_trazer_com_a_marca_o_modelo_e_a_pilha(self):
        novo = self.store.create_items([{"room": "sala", "name": "Sensor da porta", "brand": "Marca X", "model": "PX1", "cat": "eletronicos",
                                         "ha": ["d-porta"], "pilha": {"tipo": "CR2032", "n": 1}, "source": "aparelhos"}], "Ana")[0]
        self.assertEqual((novo["ha"], novo["pilha"], novo["source"]), (["d-porta"], {"tipo": "CR2032", "n": 1}, "aparelhos"))
        self.assertEqual((novo["brand"], novo["model"]), ("Marca X", "PX1"))

    def test_um_consumivel_nao_tem(self):
        self.store.settings["consumiveis"] = True
        area = self.store.create_room({"kind": "consumiveis"})
        c = self.store.create_items([{"room": area["id"], "name": "Pilhas", "pilha": "AA", "ha": ["d-luz"]}], "Ana")[0]
        self.assertFalse({"pilha", "ha"} & set(c))
        self.poe({"pilha": "AA", "ha": ["d-luz"]}, c)
        self.assertFalse({"pilha", "ha"} & set(self.item(c["id"])))
        self.poe({"pilha": "AA", "ha": ["d-luz"]})
        self.poe({"room": area["id"]})
        self.assertFalse({"pilha", "ha"} & set(self.item(self.it["id"])), "o item que vira consumível perde os dois")

    def test_do_arquivo(self):
        ligados = set()
        a, b = {"ha": ["d1", 3], "pilha": {"tipo": "aa", "n": 2}}, {"ha": ["d1"], "pilha": 7}
        S._aparelho_do_arquivo(a, ligados), S._aparelho_do_arquivo(b, ligados)
        self.assertEqual((a, b), ({"ha": ["d1"], "pilha": {"tipo": "AA", "n": 2}}, {}))

    def test_juntar_leva_os_dois(self):
        self.poe({"ha": ["d-tv1"]})
        self.poe({"ha": ["d-luz"], "pilha": "AA"}, self.outro)
        novo, campos = juntar.junta(self.item(self.it["id"]), [self.item(self.outro["id"])])[:2]
        self.assertEqual((novo.get("ha"), novo.get("pilha")), (["d-tv1", "d-luz"], {"tipo": "AA", "n": 1}))
        self.assertTrue({"a pilha", "o aparelho do Home Assistant"} <= set(campos["campos"]), campos)


class AsRotas(Base):
    def test_a_janela(self):
        self.poe({"ha": ["d-porta"]})
        v = {a["nome"]: a for a in self.rota(S.r_aparelhos)["aparelhos"]}
        self.assertEqual((v["Sensor da porta"]["item"], v["Sensor da porta"]["comodo"]), (self.it["id"], "sala"))
        self.assertEqual((v["Lâmpada"]["item"], v["Lâmpada"]["comodo"], v["Lâmpada"]["area"]), ("", "", "Garagem"))
        self.assertFalse({"sensores", "bateria"} & set(v["Lâmpada"]))

    def test_desligada_ou_sem_o_home_assistant(self):
        self.store.settings["aparelhos"] = False
        self.assertApiError(409, S.r_aparelhos, mock.Mock(), {}, msg_part="Integrações")
        self.assertEqual((self.rota(S.r_pilhas), S.pilhas_de_comprar()), ({"pilhas": []}, []))
        self.store.settings["aparelhos"] = True
        self.poe({"ha": ["d-porta"]})
        with mock.patch.object(S, "ha_ws", side_effect=S.ApiError(502, "caiu")):
            self.assertApiError(502, S.r_aparelhos, mock.Mock(), {}, msg_part="Tente de novo")
            self.assertEqual(self.rota(S.r_pilhas), {"pilhas": []}, "o Agora fica sem o cartão, sem erro")
        with mock.patch.object(S, "SUPERVISOR_TOKEN", ""):
            self.assertApiError(503, S.r_aparelhos, mock.Mock(), {})

    def test_as_fracas(self):
        self.assertEqual(self.rota(S.r_pilhas), {"pilhas": []}, "sem item associado, nada")
        self.poe({"ha": ["d-porta"]})
        self.assertEqual(self.rota(S.r_pilhas)["pilhas"], [{"id": self.it["id"], "valor": "12%", "pilha": "2 CR2032", "compra": {"id": "pilha:cr2032", "name": "Pilha CR2032"}}],
                         "sem a pilha no item, a do Battery Notes")
        self.poe({"pilha": "CR2450"})
        self.assertEqual(self.rota(S.r_pilhas)["pilhas"][0]["pilha"], "CR2450", "a do item manda")
        self.poe({"pilha": "Recarregável"})
        self.assertEqual(self.rota(S.r_pilhas)["pilhas"], [], "não há o que comprar")
        self.poe({"pilha": None})
        self.bateria(21)
        self.assertEqual(self.rota(S.r_pilhas)["pilhas"], [], "acima de 20% não é fraca")
        self.poe({"ha": ["d-cel"], "pilha": "AA"}, self.outro)
        self.bateria(20)
        self.assertEqual([(p["id"], p["valor"]) for p in self.rota(S.r_pilhas)["pilhas"]], [(self.outro["id"], "fraca"), (self.it["id"], "20%")], "a mais fraca antes")

    def test_le_uma_vez_por_vez(self):
        self.poe({"ha": ["d-porta"]})
        with mock.patch.object(S, "ha_ws", wraps=S.ha_ws) as ws:
            S.aparelhos_ler(), S.aparelhos_ler()
            self.assertEqual(ws.call_count, 3, "a segunda vem da memória")
            S.aparelhos_ler(novo=True)
            self.assertEqual(ws.call_count, 6, "a janela lê de novo")

    def test_a_lista_de_compras(self):
        self.poe({"ha": ["d-porta"], "pilha": "CR2032"})
        with mock.patch.object(S, "economia_on", return_value=True):
            self.assertEqual(S.economia_consumivel("pilha:cr2032"), {"id": "pilha:cr2032", "name": "Pilha CR2032"})
            self.assertApiError(404, S.economia_consumivel, "pilha:aa")
        with mock.patch.object(S, "economia_on", return_value=False):
            self.assertApiError(404, S.economia_consumivel, "pilha:cr2032")
        self.assertIn({"id": "pilha:cr2032", "name": "Pilha CR2032"}, S.consumiveis_em_uso())


class AsFerramentas(Base):
    def chama(self, nome, args=None, quem=ANA):
        return F.chamar(S, nome, args or {}, quem)

    def test_pilhas(self):
        self.poe({"ha": ["d-luz"], "pilha": "AA"}, self.outro)
        v = json.loads(self.chama("pilhas"))["aparelhos"]
        self.assertEqual(v[0], {"nome": "Sensor da porta", "comodo": "Sala de estar", "pilha": "2 CR2032", "bateria": "12%", "fraca": True, "sensores": ["sensor.porta_bateria"]},
                         "um aparelho sem item, com a do Battery Notes")
        self.assertEqual((v[1]["id"], v[1]["pilha"], "bateria" in v[1]), (self.outro["id"], "AA", False))

    def test_editar_e_ver(self):
        self.chama("editar_item", {"id": self.it["id"], "pilha": "2 AAA"})
        self.assertEqual(self.item(self.it["id"])["pilha"], {"tipo": "AAA", "n": 2})
        self.assertEqual(json.loads(self.chama("ver_item", {"id": self.it["id"]}))["pilha"], "2 AAA")
        self.chama("editar_item", {"id": self.it["id"], "pilha": ""})
        self.assertNotIn("pilha", self.item(self.it["id"]))

    def test_desligada_some_da_lista(self):
        nomes = lambda: {f["nome"] for f in F.lista(S)}  # noqa: E731
        self.assertIn("pilhas", nomes())
        self.store.settings["aparelhos"] = False
        self.assertNotIn("pilhas", nomes())
        self.assertRaises(F.ErroFerramenta, self.chama, "pilhas")

    def test_ligar_pelo_correria(self):
        self.chama("mudar_opcoes", {"aparelhos_do_home_assistant": False})
        self.assertIs(self.store.settings["aparelhos"], False)


if __name__ == "__main__":
    import unittest
    unittest.main()
