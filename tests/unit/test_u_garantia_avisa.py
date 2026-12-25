"""1.224.0, IN-R01: a garantia que vence: a lista dos 30 dias e o aviso no celular (Opções › Garantia), uma conferência por dia,
uma mensagem só com todas e a mesma nunca duas vezes, também depois de reiniciar."""
import json
import os
import unittest
from datetime import date, datetime
from unittest import mock

from _boot import UnitBase, server as S

import ferramentas as F

HOJE = date(2026, 11, 4)
PESSOAS = [{"id": "person.ana", "name": "Ana", "phones": ["mobile_app_cel_ana"], "user_id": "u1"},
           {"id": "person.beto", "name": "Beto", "phones": ["mobile_app_cel_beto"]}, {"id": "person.carla", "name": "Carla", "phones": []}]


class H:
    def __init__(self, headers=None):
        self.headers, self.out = headers or {}, None

    def send_json(self, obj, status=200):
        self.out = obj


class Base(UnitBase):
    def setUp(self):
        super().setUp()
        self.addCleanup(lambda: os.path.exists(S.GARANTIAS_ARQ) and os.remove(S.GARANTIAS_ARQ))
        self.store.settings.update(garantia=True, garantia_aviso=True, garantia_para=["person.ana"])
        self.enviados = []
        for alvo, novo in (("news_people", lambda: PESSOAS), ("SUPERVISOR_TOKEN", "x"), ("ingress_path", lambda: "/app/a1b2_inventario"),
                           ("ha_request", lambda m, p, body=None, **k: self.enviados.append((p.rsplit("/", 1)[1], body)))):
            q = mock.patch.object(S, alvo, novo)
            q.start()
            self.addCleanup(q.stop)

    def vence(self, iid, dia):
        self.item(iid)["warranty"] = dia
        return self.item(iid)

    def estado(self):
        with open(S.GARANTIAS_ARQ, encoding="utf-8") as f:
            return json.load(f)

    def msgs(self):
        return [b["message"] for _p, b in self.enviados]


class Lista(Base):
    def test_de_hoje_a_30_dias_a_que_acaba_primeiro_antes(self):
        a, b, c = self.vence("sal-001", "2026-12-04"), self.vence("sal-002", "2026-11-04"), self.vence("coz-001", "2026-11-20")
        self.vence("sal-003", "2026-12-05"), self.vence("sal-004", "2026-11-03"), self.vence("sal-005", "sem data")
        self.assertEqual([(n, it["id"]) for n, it in S.garantias_logo(HOJE)], [(0, b["id"]), (16, c["id"]), (30, a["id"])],
                         "31 dias, a que já acabou e a sem data ficam de fora")
        S.garantias_logo(HOJE)[0][1]["name"] = "Outro"
        self.assertNotEqual(b["name"], "Outro", "uma cópia: quem lê não muda o item")
        self.assertEqual([x["dias"] for x in S.garantias_state(HOJE)["attributes"]["itens"]], [0, 16, 30], "o sensor lê a mesma")
        self.store.settings["garantia"] = False
        self.assertEqual(S.garantias_logo(HOJE), [])


class Mensagem(Base):
    def test_uma_abre_a_ficha_e_varias_o_agora(self):
        um = lambda nome, dia, iid="x1": {"id": iid, "name": nome, "warranty": dia}  # noqa: E731
        n = S.garantia_notice([um("Geladeira", "2026-12-04")], HOJE)
        self.assertEqual((n["title"], n["message"], n["link"]),
                         ("InventarIA · 📅 Garantia", "Geladeira: a garantia acaba em 04/12/2026.", "/app/a1b2_inventario/i/x1"))
        self.assertEqual(S.garantia_notice([um("TV", "2026-11-04")], HOJE)["message"], "TV: a garantia acaba hoje.")
        self.assertEqual(S.garantia_notice([um("TV", "2026-11-05")], HOJE)["message"], "TV: a garantia acaba amanhã.")
        n = S.garantia_notice([um("Fone", "2026-12-04", "a"), um("Fone", "2026-12-04", "b"), um("TV", "2026-12-04", "c")], HOJE)
        self.assertEqual((n["message"], n["link"]), ("3 garantias acabam em 04/12/2026: Fone, Fone e TV.", "/app/a1b2_inventario/agora"),
                         "a mesma data uma vez só; dois itens com o mesmo nome são duas")
        n = S.garantia_notice([um("TV", "2026-11-04"), um("Fone", "2026-11-05", "b"), um("Mesa", "2026-12-04", "c")], HOJE)
        self.assertEqual(n["message"], "3 garantias acabam logo: TV hoje, Fone amanhã e Mesa em 04/12/2026.")
        n = S.garantia_notice([um(f"Item {i}", "2026-12-04", str(i)) for i in range(9)], HOJE)
        self.assertEqual(n["message"], "9 garantias acabam em 04/12/2026: Item 0, Item 1, Item 2, Item 3, Item 4, Item 5 e mais 3.")
        with mock.patch.object(S, "ingress_path", lambda: None):
            self.assertIsNone(S.garantia_notice([um("TV", "2026-11-04")], HOJE)["link"], "fora do Home Assistant, sem link")


class UmaVezPorDia(Base):
    def test_todas_do_dia_juntas_e_nunca_duas_vezes(self):
        a, b = self.vence("sal-001", "2026-12-04"), self.vence("coz-001", "2026-11-20")
        self.assertEqual(S.garantias_tick(datetime(2026, 11, 4, 9, 59)), 0, "antes do horário")
        self.assertEqual((self.enviados, os.path.exists(S.GARANTIAS_ARQ)), ([], False))
        self.assertEqual(S.garantias_tick(datetime(2026, 11, 4, 10, 0)), 2)
        self.assertEqual(len(self.enviados), 1, "uma mensagem só")
        quem, body = self.enviados[0]
        self.assertEqual((quem, body["message"]), ("mobile_app_cel_ana", f"2 garantias acabam logo: {b['name']} em 20/11/2026 e {a['name']} em 04/12/2026."))
        self.assertEqual((body["data"]["tag"], body["data"]["channel"], body["data"]["url"]), ("inventaria-garantias-2026-11-04", "Garantias", "/app/a1b2_inventario/agora"))
        self.assertEqual(self.estado(), {"dia": "2026-11-04", "avisadas": {b["id"]: "2026-11-20", a["id"]: "2026-12-04"}})
        self.vence("sal-002", "2026-11-30")
        self.assertEqual(S.garantias_tick(datetime(2026, 11, 4, 18, 0)), 0, "o mesmo dia: a cadastrada à tarde espera a mensagem de amanhã")
        # o dia seguinte, com o app reiniciado (o estado vem do arquivo): só a nova
        self.assertEqual(S.garantias_tick(datetime(2026, 11, 5, 10, 30)), 1)
        self.assertEqual(self.msgs()[1:], [f"{self.item('sal-002')['name']}: a garantia acaba em 30/11/2026."])
        self.assertEqual(self.enviados[-1][1]["data"]["url"], "/app/a1b2_inventario/i/sal-002")
        self.assertEqual(S.garantias_tick(datetime(2026, 11, 6, 10, 30)), 0)
        self.assertEqual(self.estado()["dia"], "2026-11-06", "o dia sem nada também conta como conferido")
        # outra data na ficha: avisa de novo; a que já acabou sai do arquivo
        self.vence("sal-001", "2026-12-10")
        self.assertEqual(S.garantias_tick(datetime(2026, 11, 21, 10, 0)), 1)
        self.assertEqual(self.estado()["avisadas"], {"sal-001": "2026-12-10", "sal-002": "2026-11-30"})
        self.assertEqual(len(self.enviados), 3)

    def test_o_horario_e_quem_recebe(self):
        self.vence("sal-001", "2026-12-04")
        S.aplicar_ajustes({"garantia_hora": "18:30", "garantia_para": ["person.beto", "person.ana", "person.beto", "person.carla"]})
        self.assertEqual(S.garantias_tick(datetime(2026, 11, 4, 18, 0)), 0)
        self.assertEqual(S.garantias_tick(datetime(2026, 11, 4, 18, 30)), 1)
        self.assertEqual([p for p, _b in self.enviados], ["mobile_app_cel_beto", "mobile_app_cel_ana"], "cada celular uma vez; quem não tem fica de fora")

    def test_sem_mandar_nada_e_marcado(self):
        self.vence("sal-001", "2026-12-04")
        with mock.patch.object(S, "ha_request", side_effect=S.ApiError(502, "O Home Assistant não respondeu.")):
            self.assertApiError(502, S.garantias_tick, datetime(2026, 11, 4, 10, 0))
        self.assertFalse(os.path.exists(S.GARANTIAS_ARQ))
        self.assertEqual(S.garantias_tick(datetime(2026, 11, 4, 10, 30)), 1, "o próximo tique manda")
        self.store.settings["garantia_para"] = ["person.carla"]
        self.assertApiError(400, S.garantias_tick, datetime(2026, 12, 4, 10, 0) if self.vence("sal-002", "2026-12-20") else None, msg_part="Ninguém escolhido tem celular")

    def test_desligado_sem_ninguem_ou_sem_os_dados(self):
        self.vence("sal-001", "2026-12-04")
        dez = datetime(2026, 11, 4, 10, 0)
        for muda in ({"garantia_aviso": False}, {"garantia_aviso": "sim"}, {"garantia": False}, {"garantia_para": []}, {"garantia_para": "person.ana"}):
            with self.subTest(muda=muda), mock.patch.dict(self.store.settings, muda):
                self.assertEqual(S.garantias_tick(dez), 0)
        with mock.patch.object(self.store, "ruim", True):
            self.assertEqual(S.garantias_tick(dez), 0, "sem os dados, ninguém é marcado como avisado")
        self.assertEqual((self.enviados, os.path.exists(S.GARANTIAS_ARQ)), ([], False))
        for lixo in ("[]", "{", '{"dia": 5, "avisadas": ["x"]}'):
            with self.subTest(lixo=lixo):
                self.enviados.clear()
                with open(S.GARANTIAS_ARQ, "w", encoding="utf-8") as f:
                    f.write(lixo)
                self.assertEqual(S.garantias_tick(dez), 1, "um arquivo estragado não cala o aviso")

    def test_o_laco_continua_depois_de_um_erro(self):
        with mock.patch.object(S, "garantias_tick", side_effect=[S.ApiError(400, "x"), RuntimeError("y"), KeyboardInterrupt]) as t, mock.patch.object(S.time, "sleep"):
            with self.assertRaises(KeyboardInterrupt):
                S.garantias_loop()
        self.assertEqual(t.call_count, 3)

    def test_o_hoje_dos_testes(self):
        self.vence("sal-001", "2026-12-04")
        self.store.settings["garantia_hora"] = "00:00"
        with mock.patch.dict(os.environ, {"INV_HOJE": "2026-11-04"}):
            self.assertEqual(S.garantias_tick(), 1)


class Ajustes(Base):
    def test_o_que_a_tela_grava(self):
        self.store.settings.clear()
        self.assertEqual((S.garantia_aviso(), S.garantia_hora(), S.garantia_para()), (False, "10:00", []), "desligado de início")
        S.aplicar_ajustes({"garantia_aviso": True, "garantia_hora": "08:30", "garantia_para": ["person.ana", "person.ana"]})
        self.assertEqual((S.garantia_aviso(), S.garantia_hora(), S.garantia_para()), (True, "08:30", ["person.ana"]))
        for ruim in ({"garantia_aviso": "sim"}, {"garantia_hora": "8h"}, {"garantia_hora": None}, {"garantia_para": "person.ana"}, {"garantia_para": ["todos"]}):
            with self.subTest(ruim=ruim):
                self.assertApiError(400, S.aplicar_ajustes, ruim)
        self.store.settings["garantia"] = False
        self.assertFalse(S.garantia_aviso(), "sem o Controlar garantia, nada avisa")

    def test_testar_no_meu_celular(self):
        h = H({"X-Remote-User-Id": "u1"})
        with mock.patch.dict(os.environ, {"INV_HOJE": "2026-11-04"}):
            S.r_garantias_notify_test(h, {})
        self.assertEqual(h.out, {"ok": True, "sent": 1})
        quem, body = self.enviados[0]
        self.assertEqual((quem, body["title"], body["message"], body["data"]["tag"]),
                         ("mobile_app_cel_ana", "InventarIA · 📅 Garantia (teste)", "Geladeira de exemplo: a garantia acaba em 04/12/2026.", "inventaria-garantias-teste"))
        self.assertFalse(os.path.exists(S.GARANTIAS_ARQ), "o teste não conta como o aviso do dia")
        self.assertApiError(400, S.r_garantias_notify_test, H(), {}, msg_part="não está ligada a uma pessoa")

    def test_pelo_correria(self):
        self.store.settings.clear()
        chamar = lambda nome, args=None: F.chamar(S, nome, args or {}, {"nome": "Ana"}, "Conversa")  # noqa: E731
        o = json.loads(chamar("opcoes"))
        self.assertEqual((o["avisar_garantia"], o["garantia_horario"], o["garantia_para"]), (False, "10:00", []))
        self.assertEqual(chamar("mudar_opcoes", {"avisar_garantia": True}),
                         "Opções mudadas: avisar garantia ligado; falta dizer quem recebe o aviso da garantia (garantia_para).")
        self.assertEqual(chamar("mudar_opcoes", {"garantia_para": ["ana", "Beto"], "garantia_horario": "18:30"}),
                         "Opções mudadas: o aviso da garantia às 18:30; o aviso da garantia vai para Ana, Beto.")
        o = json.loads(chamar("opcoes"))
        self.assertEqual((o["avisar_garantia"], o["garantia_horario"], o["garantia_para"]), (True, "18:30", ["Ana", "Beto"]))
        self.assertEqual(chamar("mudar_opcoes", {"avisar_garantia": True}), "Opções mudadas: avisar garantia ligado.", "já tem quem receba")
        for args, parte in (({"garantia_horario": "18:15"}, "de meia em meia hora"), ({"garantia_para": ["Caio"]}, "Caio não é uma pessoa da casa"),
                            ({"garantia_para": "Ana"}, "a lista das pessoas"), ({"avisar_garantia": "sim"}, "true ou false")):
            with self.subTest(args=args), self.assertRaises(F.ErroFerramenta) as cm:
                chamar("mudar_opcoes", args)
            self.assertIn(parte, str(cm.exception))


if __name__ == "__main__":
    unittest.main()
