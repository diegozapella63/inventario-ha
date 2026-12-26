"""1.226.0, IN-R46: a validade e o lote de um consumível: o que é gravado, a data que vale (o Dura até ou a validade, o que vem
antes: fim_de), o Comprei que tira os da embalagem antiga e o Desfazer, e onde a data aparece: o Agora, o sensor, os gráficos, a
planilha, o que o EconomIA lê e as ferramentas do CorrerIA. E o /api/ean, o produto de um código de barras lido."""
import csv
import io
import json
import os
import re
import unittest
import zlib
from datetime import date, timedelta
from unittest import mock

from _boot import UnitBase, server as S

import ferramentas as F
import graficos as G

ANA = {"id": "person.ana", "nome": "Ana"}
HOJE = "2026-12-10"  # uma quinta-feira: a semana vai até o domingo, 13
D = date.fromisoformat(HOJE)
EAN = "7890000000017"


def dia(n):
    return (D + timedelta(days=n)).isoformat()


class Pedido:
    """Um pedido de mentira para chamar as rotas direto."""
    def __init__(self, body=None):
        self.body, self.out, self.status = body or {}, None, None

    def read_body(self):
        return self.body

    def send_json(self, obj, status=200):
        self.out, self.status = obj, status

    def user(self):
        return "Ana"


class Base(UnitBase):
    def setUp(self):
        super().setUp()
        self.store.settings["consumiveis"] = True
        self.area = self.store.create_room({"kind": "consumiveis"})["id"]
        for p in (mock.patch.dict(os.environ, {"INV_HOJE": HOJE}), mock.patch.object(S, "now_iso", lambda: f"{HOJE}T09:00:00-03:00")):
            p.start()
            self.addCleanup(p.stop)

    def novo(self, nome="Leite", **mais):
        return self.store.create_items([{"room": self.area, "name": nome, **mais}], "Ana")[0]

    def muda(self, it, **body):
        return self.store.update_item(it["id"], body, "Ana")

    def json(self, nome, args=None):
        return json.loads(F.chamar(S, nome, args or {}, ANA, "Claude"))

    def erro(self, nome, args, parte):
        with self.assertRaises(F.ErroFerramenta) as cm:
            F.chamar(S, nome, args, ANA, "Claude")
        self.assertIn(parte, str(cm.exception))


class Contas(unittest.TestCase):
    def test_a_data_que_vale_e_a_que_vem_antes(self):
        dura = {"dur": 30, "durAt": "2026-12-01T08:00:00"}  # até 31/12
        casos = [({}, "", False), (dura, "2026-12-31", False), ({"validade": "2027-03-01"}, "2027-03-01", True),
                 ({**dura, "validade": "2027-03-01"}, "2026-12-31", False), ({**dura, "validade": "2026-12-15"}, "2026-12-15", True),
                 ({**dura, "validade": "2026-12-31"}, "2026-12-31", False), ({**dura, "validade": "amanhã"}, "2026-12-31", False), (None, "", False)]
        self.assertEqual([(S.fim_de(it), S.pela_validade(it)) for it, _f, _v in casos], [(f, v) for _i, f, v in casos])

    def test_o_que_entra(self):
        self.assertEqual([S.clean_validade(v) for v in ("2027-12-31", "31/12/2027", "", None)], ["2027-12-31", "2027-12-31", "", ""])
        for ruim in ("31/02/2027", "logo", "12/2027"):
            with self.assertRaises(S.ApiError) as cm:
                S.clean_validade(ruim)
            self.assertEqual((cm.exception.status, cm.exception.msg), (400, "Validade: uma data, como 31/12/2027."))
        self.assertEqual(S.clean_lote("  A12  B "), "A12 B")
        with self.assertRaises(S.ApiError):
            S.clean_lote("x" * 41)


class NoItem(Base):
    def test_so_no_consumivel(self):
        it = self.novo(validade="31/12/2026", lote=" A12 ", dur=30)
        self.assertEqual((it["validade"], it["lote"], it["valAt"]), ("2026-12-31", "A12", f"{HOJE}T09:00:00-03:00"))
        vaso = self.store.create_items([{"room": "sala", "name": "Vaso", "validade": "2026-12-31", "lote": "A"}], "Ana")[0]
        self.assertFalse({"validade", "lote", "valAt"} & set(vaso), "um item da casa não tem validade")
        self.assertFalse({"validade", "lote", "valAt"} & set(self.muda(vaso, validade="2026-12-31")))
        sem = self.novo("Sal")
        self.assertFalse({"validade", "lote", "valAt"} & set(sem), "sem validade, sem o campo")
        self.assertApiError(400, self.novo, "Mel", validade="logo", msg_part="Validade: uma data")

    def test_muda_tira_e_sai_dos_consumiveis(self):
        it = self.novo()
        n = self.muda(it, validade="2027-01-05", lote="B7")
        self.assertEqual((n["validade"], n["lote"], n["valAt"][:10]), ("2027-01-05", "B7", HOJE))
        self.store.item(it["id"])["valAt"] = "2026-11-01T08:00:00"
        self.assertEqual(self.muda(it, name="Leite integral")["valAt"], "2026-11-01T08:00:00", "nada mudou na embalagem: a data dela fica")
        self.assertNotIn("lote", self.muda(it, lote=""))
        self.assertFalse({"validade", "lote", "valAt"} & set(self.muda(it, validade="")))
        self.muda(it, validade="2027-01-05", lote="B7")
        self.assertFalse({"validade", "lote", "valAt"} & set(self.muda(it, room="sala")), "saiu dos consumíveis: perde a validade")

    def test_o_comprei_tira_os_da_embalagem_antiga(self):
        it = self.novo(dur=30, validade="2026-12-12", lote="A1")
        self.store.item(it["id"])["valAt"] = "2026-11-20T08:00:00"
        n = self.muda(it, _comprado=True)
        self.assertFalse({"validade", "lote", "valAt"} & set(n))
        self.assertEqual(S.fim_de(n), dia(30))
        # a pessoa leu o código da nova hoje e só depois tocou no Comprei hoje: a validade fica
        self.muda(it, validade="2027-02-01", lote="C3")
        n = self.muda(it, _comprado=True)
        self.assertEqual((n["validade"], n["lote"]), ("2027-02-01", "C3"))
        # a nova embalagem junto com o Comprei
        self.store.item(it["id"])["valAt"] = "2026-11-20T08:00:00"
        n = self.muda(it, _comprado=True, validade="2027-05-01")
        self.assertEqual((n["validade"], "lote" in n, n["valAt"][:10]), ("2027-05-01", False, HOJE))

    def test_a_compra_de_outro_dia_e_a_validade_que_ja_passou(self):
        """A Nota fiscal lida dois dias depois (_compra): o que foi gravado do dia da compra em diante é da embalagem nova."""
        it = self.novo(dur=30, validade="2027-10-31", lote="B2")
        for gravada, compra, fica in (("2026-12-09", "2026-12-08", True), ("2026-12-08", "08/12/2026", True), ("2026-12-07", "2026-12-08", False),
                                      ("2026-12-09", "", False), ("2026-12-09", "logo", False), (HOJE, "2026-12-31", True)):
            self.store.item(it["id"]).update(validade="2027-10-31", lote="B2", valAt=f"{gravada}T08:00:00")
            n = self.muda(it, _comprado=True, _compra=compra)
            self.assertEqual("validade" in n, fica, (gravada, compra))
        # gravada hoje, mas já vencida: é a da antiga, e o Comprei hoje tira
        self.muda(it, validade=dia(-1), lote="A9")
        self.assertFalse({"validade", "lote", "valAt"} & set(self.muda(it, _comprado=True)))
        self.muda(it, validade=HOJE)
        self.assertEqual(self.muda(it, _comprado=True)["validade"], HOJE, "vence hoje: não passou")

    def test_o_substituir_por_um_arquivado(self):
        velho, novo = self.novo(dur=30, validade="2026-12-12", lote="A1"), self.novo("Outro", dur=20)
        self.store.item(velho["id"])["valAt"] = "2026-11-20T08:00:00"
        self.store.archive_item(velho["id"], True, "Ana")
        n = self.store.substitute(novo["id"], {"id": velho["id"]}, "Ana")["novo"]  # comprado agora: outra embalagem
        self.assertFalse({"validade", "lote", "valAt"} & set(n))
        self.assertEqual(S.fim_de(n), dia(30))
        # a da embalagem nova, gravada hoje, fica
        self.muda(velho, validade="2027-02-01", lote="C3")
        self.store.archive_item(velho["id"], True, "Ana")
        self.store.archive_item(novo["id"], False, "Ana")
        n = self.store.substitute(novo["id"], {"id": velho["id"]}, "Ana")["novo"]
        self.assertEqual((n["validade"], n["lote"], n["valAt"][:10]), ("2027-02-01", "C3", HOJE))

    def test_o_desfazer_devolve(self):
        it = self.novo(dur=30, validade="2026-12-12", lote="A1")
        self.store.item(it["id"]).update(valAt="2026-11-20T08:00:00", durAt="2026-11-20T08:00:00")
        antes = {"id": it["id"], "dur": 30, "durAt": "2026-11-20T08:00:00", "validade": "2026-12-12", "lote": "A1", "valAt": "2026-11-20T08:00:00"}
        self.muda(it, _comprado=True)
        volta = self.store.update_items([antes], "Ana")[0]
        self.assertEqual({k: volta[k] for k in antes}, antes)
        self.assertFalse({"validade", "lote", "valAt"} & set(self.store.update_items([{"id": it["id"], "validade": "", "lote": ""}], "Ana")[0]))
        self.store.update_items([{"id": it["id"], "validade": "2027-01-01"}], "Ana")
        self.assertEqual(self.item(it["id"])["valAt"][:10], HOJE, "sem a data, a de hoje")
        self.assertFalse({"validade", "lote", "valAt"} & set(self.store.update_items([{"id": it["id"], "room": "sala"}], "Ana")[0]))

    def test_o_desfazer_do_apagar_e_um_arquivo_estragado(self):
        it = self.novo(dur=30, validade="2026-12-12", lote="A1")
        self.store.item(it["id"])["valAt"] = "2026-11-20T08:00:00"
        antes = dict(self.item(it["id"]))
        self.store.delete_item(it["id"])
        volta = self.store.create_items([antes], "Ana", restore=True)[0]
        self.assertEqual({k: volta.get(k) for k in ("validade", "lote", "valAt")}, {k: antes[k] for k in ("validade", "lote", "valAt")})
        ruim = self.store.create_items([{"room": self.area, "name": "Mel", "validade": "logo"}], "Ana", restore=True)[0]
        self.assertNotIn("validade", ruim, "uma data estragada num arquivo de antes não para o restaurar")


class ACompraNoEconomIA(Base):
    """A compra que vem do EconomIA e a desfeita lá no mesmo dia, também num consumível sem duração."""
    CHAVES = ("validade", "lote", "valAt", "dur", "durAt")

    def chama(self, rota, **body):
        h = Pedido(body)
        rota(h, {})
        return h.out

    def velha(self, nome="Protetor", **mais):
        it = self.novo(nome, validade=dia(-4), lote="P9", **mais)
        self.store.item(it["id"])["valAt"] = "2026-01-01T08:00:00"
        return it

    def como(self, it):
        return {k: v for k, v in self.item(it["id"]).items() if k in self.CHAVES and v}

    def test_sem_duracao(self):
        it = self.velha()
        antes = self.como(it)
        self.chama(S.r_integracao_comprado, nome="protetor")
        self.assertEqual(self.como(it), {})
        r = self.chama(S.r_integracao_desfazer, nome="Protetor", dura_ate="")
        self.assertEqual((r["ok"], r["dura_ate"], self.como(it)), (True, "", antes))
        self.assertFalse(self.chama(S.r_integracao_desfazer, nome="Protetor", dura_ate="")["ok"], "uma vez só")

    def test_com_a_duracao_escolhida_na_compra(self):
        it, sal = self.velha(), self.novo("Sal")
        antes = self.como(it)
        self.chama(S.r_integracao_comprado, nome="Protetor")
        self.chama(S.r_integracao_comprado, nome="Protetor", dias=30)  # o EconomIA avisa e, com a resposta de Quanto dura, avisa de novo
        self.assertEqual(self.como(it), {"dur": 30, "durAt": f"{HOJE}T09:00:00-03:00"})
        self.assertTrue(self.chama(S.r_integracao_desfazer, nome="Protetor", dura_ate="")["ok"])
        self.assertEqual(self.como(it), antes, "a validade volta, e a duração que a compra pôs sai")
        self.chama(S.r_integracao_comprado, nome="Sal", dias=15)
        self.assertTrue(self.chama(S.r_integracao_desfazer, nome="Sal", dura_ate="")["ok"])
        self.assertEqual(self.como(sal), {}, "sem validade, sai só a duração")

    def test_a_validade_da_embalagem_nova_fica(self):
        it = self.velha()
        self.chama(S.r_integracao_comprado, nome="Protetor")
        self.muda(it, validade=dia(300), lote="N1")
        self.assertTrue(self.chama(S.r_integracao_desfazer, nome="Protetor", dura_ate="")["ok"])
        self.assertEqual((self.item(it["id"])["validade"], self.item(it["id"])["lote"]), (dia(300), "N1"))

    def test_o_que_nao_se_desfaz(self):
        it, com = self.velha(), self.velha("Leite", dur=30)
        self.chama(S.r_integracao_comprado, nome="Protetor")
        S._guarda_compra(it["id"], dict(S._compras_do_economia()[it["id"]], dia=dia(-1)))
        r = self.chama(S.r_integracao_desfazer, nome="Protetor", dura_ate="")
        self.assertEqual((r["ok"], self.como(it)), (False, {}), "a compra de ontem")
        self.chama(S.r_integracao_comprado, nome="Leite")
        S.write_json_atomic(S.COMPRAS_ECO_ARQ, ["torto"])  # sem o que ele era (o arquivo estragado, ou uma compra de antes da 1.226.2)
        self.assertFalse(self.chama(S.r_integracao_desfazer, nome="Leite", dura_ate="")["ok"], "o que tem duração volta só com a data de antes")
        r = self.chama(S.r_integracao_desfazer, nome="Leite", dura_ate=dia(3))
        self.assertEqual((r["ok"], r["dura_ate"], self.item(com["id"]).get("lote")), (True, dia(3), None))
        for ruim in (None, "10/12/2026", 5):
            with self.assertRaises(S.ApiError):
                self.chama(S.r_integracao_desfazer, nome="Leite", dura_ate=ruim)


    def test_o_desfazer_que_esperou_o_app_abrir(self):
        """1.226.2: comprou no EconomIA, o InventarIA fechou e a pessoa desfez: o Desfazer chega depois de ele abrir de novo. O que o
        consumível era fica no disco: antes, a validade e o lote da embalagem antiga se perdiam."""
        it = self.velha()
        antes = self.como(it)
        self.chama(S.r_integracao_comprado, nome="Protetor")
        self.assertEqual(S.read_json(S.COMPRAS_ECO_ARQ)[it["id"]]["dia"], HOJE)
        with mock.patch.object(S, "now_iso", lambda: f"{dia(2)}T08:00:00-03:00"), mock.patch.object(S, "news_today", lambda: S.date.fromisoformat(dia(2))):
            self.assertFalse(self.chama(S.r_integracao_desfazer, nome="Protetor", dura_ate="")["ok"], "sem o dia, seria uma compra de hoje")
            r = self.chama(S.r_integracao_desfazer, nome="Protetor", dura_ate="", em=HOJE)
        self.assertEqual((r["ok"], self.como(it), S.read_json(S.COMPRAS_ECO_ARQ)), (True, antes, {}))
        self.chama(S.r_integracao_comprado, nome="Protetor")
        with mock.patch.object(S, "news_today", lambda: S.date.fromisoformat(dia(8))):
            self.assertEqual(S._compras_do_economia(), {}, "passados 7 dias, ela não se desfaz mais")
        with mock.patch.object(S, "write_json_atomic", side_effect=OSError("disco cheio")):
            S._guarda_compra(it["id"])  # a compra não falha por isso

    def test_a_mesma_compra_mandada_de_novo(self):
        """O EconomIA ficou sem a resposta e manda de novo: a validade nova que a Ana leu no meio fica, e o Desfazer ainda volta ao de antes."""
        it = self.velha(dur=40)
        antes = self.como(it)
        self.chama(S.r_integracao_comprado, nome="Protetor")
        self.chama(S.r_integracao_comprado, nome="Protetor")
        self.assertTrue(self.chama(S.r_integracao_desfazer, nome="Protetor", dura_ate=dia(9), se_chegou=True)["ok"])
        self.assertEqual(self.como(it), antes)
        self.chama(S.r_integracao_comprado, nome="Protetor")
        self.muda(it, validade=dia(300), lote="N1")
        self.assertEqual((self.chama(S.r_integracao_comprado, nome="Protetor")["duracao_dias"], self.item(it["id"])["lote"]), (40, "N1"))

    def test_o_desfazer_da_compra_que_talvez_nem_chegou(self):
        """1.226.2: se_chegou: só desfaz a compra do EconomIA; a que a Ana anotou aqui no mesmo dia fica."""
        it = self.velha(dur=40)
        self.muda(it, _comprado=True)
        ana = self.como(it)
        pedido = {"nome": "Protetor", "dura_ate": dia(3), "se_chegou": True}
        self.assertEqual((self.chama(S.r_integracao_desfazer, **pedido)["ok"], self.como(it)), (False, ana))
        with mock.patch.object(S, "now_iso", lambda: f"{HOJE}T18:00:00-03:00"):
            self.chama(S.r_integracao_comprado, nome="Protetor")
            self.assertNotEqual(self.como(it), ana)
            self.assertEqual((self.chama(S.r_integracao_desfazer, **pedido)["ok"], self.como(it)), (True, ana))

    def test_volta_ao_que_alguem_anotou_aqui_um_instante_antes(self):
        """1.226.1: o Dura até que o EconomIA manda é o da última leitura dele; a compra da Ana, anotada aqui depois, sumia."""
        it = self.velha(dur=40)
        self.store.item(it["id"])["durAt"] = f"{dia(-60)}T08:00:00"
        self.muda(it, _comprado=True, validade=dia(300), lote="N1")  # a Ana, no InventarIA
        ana = self.como(it)
        with mock.patch.object(S, "now_iso", lambda: f"{HOJE}T18:00:00-03:00"):
            self.chama(S.r_integracao_comprado, nome="Protetor", dias=60)
            self.assertEqual(self.item(it["id"])["dur"], 60)
            r = self.chama(S.r_integracao_desfazer, nome="Protetor", dura_ate=dia(-20))
        self.assertEqual((r["ok"], r["dura_ate"], self.como(it)), (True, dia(40), ana))

    def test_a_segunda_compra_do_dia_desfeita_deixa_a_primeira(self):
        it = self.novo("Leite", dur=30)
        self.store.item(it["id"])["durAt"] = f"{dia(-29)}T08:00:00"
        self.chama(S.r_integracao_comprado, nome="Leite")
        self.chama(S.r_integracao_comprado, nome="Leite")
        r = self.chama(S.r_integracao_desfazer, nome="Leite", dura_ate=dia(30))  # antes da segunda, já durava até lá
        self.assertEqual((r["ok"], r["dura_ate"]), (True, dia(30)))

    def test_a_duracao_mudada_aqui_depois_da_compra_fica(self):
        it = self.novo("Leite", dur=30)
        self.store.item(it["id"])["durAt"] = f"{dia(-29)}T08:00:00"
        self.chama(S.r_integracao_comprado, nome="Leite")
        self.muda(it, dur=45)
        r = self.chama(S.r_integracao_desfazer, nome="Leite", dura_ate=dia(1))
        self.assertEqual((r["ok"], r["dura_ate"], self.item(it["id"])["dur"]), (True, dia(1), 45), "volta só a data")

    def test_a_compra_que_chega_depois(self):
        """O EconomIA guarda a compra feita com o InventarIA fechado e a manda depois, com o dia dela."""
        it = self.velha("Leite", dur=30)
        self.store.item(it["id"]).update(durAt=f"{dia(-40)}T08:00:00")
        antes = self.como(it)
        r = self.chama(S.r_integracao_comprado, nome="Leite", em=dia(-2))
        self.assertEqual((r["dura_ate"], self.item(it["id"])["durAt"], self.item(it["id"]).get("lote")), (dia(28), dia(-2), None))
        self.assertEqual(self.chama(S.r_integracao_comprado, nome="Leite", dias=10, em=dia(-2))["dura_ate"], dia(8), "o Dura quanto tempo? dela")
        self.assertEqual(self.chama(S.r_integracao_desfazer, nome="Leite", dura_ate=dia(-10))["aviso"], "A duração não conta de hoje: ficou como estava.")
        r = self.chama(S.r_integracao_desfazer, nome="Leite", dura_ate=dia(-10), em=dia(-2))
        self.assertEqual((r["ok"], self.como(it)), (True, antes))
        self.assertEqual(self.chama(S.r_integracao_desfazer, nome="Leite", dura_ate=dia(-10), em=dia(-2))["aviso"], "A duração não conta desse dia: ficou como estava.")
        self.muda(it, _comprado=True)  # comprado hoje, aqui
        hoje = self.como(it)
        self.assertEqual((self.chama(S.r_integracao_comprado, nome="Leite", dias=5, em=dia(-2))["dura_ate"], self.como(it)), (dia(30), hoje), "a de hoje vale mais")
        for em in (HOJE, dia(3), "logo", None):
            self.store.item(it["id"])["durAt"] = f"{dia(-40)}T08:00:00"
            self.assertEqual(self.chama(S.r_integracao_comprado, nome="Leite", em=em)["dura_ate"], dia(30), "sem um dia de antes, conta de hoje")


class OndeAparece(Base):
    def setUp(self):
        super().setUp()
        self.leite = self.novo("Leite", dur=30, validade=dia(5))        # vence antes de acabar
        self.velho = self.novo("Protetor", validade=dia(-4), lote="P9")  # venceu, sem duração
        self.cafe = self.novo("Café", dur=20, validade=dia(300))         # acaba antes de vencer
        self.sal = self.novo("Sal")

    def test_o_agora_e_o_sensor(self):
        self.assertEqual([(x["name"], x["ate"]) for x in S.consumiveis_acabando(5)], [("Protetor", dia(-4)), ("Leite", dia(5))])
        at = S.consumiveis_state()
        self.assertEqual((at["state"], at["attributes"]["itens"]), (1, [{"nome": "Protetor", "comodo": "", "desde": dia(-4), "venceu": True}]))
        self.assertEqual((at["attributes"]["proximo"], at["attributes"]["proximo_em"]), ("Leite", dia(5)))
        self.novo("Pilhas", dur=5)
        self.store.data["items"][-1]["durAt"] = f"{dia(-10)}T08:00:00"
        self.assertEqual([x.get("venceu") for x in S.consumiveis_state()["attributes"]["itens"]], [None, True], "o que acabou não diz que venceu")

    def test_o_economia_le(self):
        h = Pedido()
        S.r_integracao_consumiveis(h, {})
        por = {c["nome"]: c for c in h.out["consumiveis"]}
        self.assertEqual((por["Leite"]["validade"], por["Leite"]["dura_ate"]), (dia(5), dia(30)), "o dura_ate não mudou")
        self.assertNotIn("validade", por["Sal"])

    def test_comprado_la_sem_duracao(self):
        h = Pedido({"nome": "protetor"})
        self.store.item(self.velho["id"])["valAt"] = "2026-01-01T08:00:00"
        S.r_integracao_comprado(h, {})
        self.assertNotIn("validade", self.item(self.velho["id"]), "a validade da embalagem antiga sai")
        with self.assertRaises(S.ApiError) as cm:
            S.r_integracao_comprado(Pedido({"nome": "Sal"}), {})
        self.assertIn("mande dias", cm.exception.msg)

    def test_a_planilha(self):
        ls = list(csv.reader(io.StringIO(S.export_csv_bytes().decode("utf-8-sig"), newline=""), delimiter=";"))
        self.assertEqual(ls[0][-2:], ["Validade", "Lote"])
        por = {x[3]: x[-2:] for x in ls[1:]}
        self.assertEqual((por["Protetor"], por["Sal"]), ([S.dia_br(dia(-4)), "P9"], ["", ""]))

    def test_o_relatorio_em_pdf(self):
        self.novo("Pilhas", dur=5)
        self.store.data["items"][-1]["durAt"] = f"{dia(-10)}T08:00:00"
        self.assertEqual([S.fim_txt(self.item(x["id"])) for x in (self.leite, self.velho, self.cafe, self.sal, self.store.data["items"][-1])],
                         ["vence em 15/12", "venceu em 06/12", "até 30/12", "", "acabou em 05/12"])
        self.assertEqual(S.fim_txt({"validade": dia(300)}), f"vence em {S.dia_br(dia(300))}", "com o ano, quando não é este")
        for fotos in ("0", "1"):
            h = mock.Mock()
            S.r_relatorio_pdf(h, {"consumiveis": ["1"], "fotos": [fotos], "itens": ["0"]})
            raw = h.send_bytes.call_args.args[1]
            txt = b"\n".join(zlib.decompress(m.group(1)) for m in re.finditer(rb"stream\n(.*?)\nendstream", raw, re.S)).decode("latin-1")
            for parte in ("vence em 15/12", "venceu em 06/12", "até 30/12", "acabou em 05/12"):
                self.assertIn(parte, txt, f"fotos={fotos}")

    def test_a_conversa_sabe(self):
        self.assertIn(f"validade {S.dia_br(dia(5))}", S.chat_context({}))


class NoGrafico(unittest.TestCase):
    def acaba(self, *cs):
        its = [{"name": n, "fim": f, "v": v} for n, f, v in cs]
        return G.acaba(its, D, lambda i: i["fim"], lambda i: i["v"])

    def test_as_frases(self):
        casos = [([("Leite", dia(-1), True)], "1 consumível já acabou ou venceu: hora de comprar de novo."),
                 ([("Leite", dia(-1), True), ("Pilhas", dia(-2), False)], "2 consumíveis já acabaram ou venceram: hora de comprar de novo."),
                 ([("Pilhas", dia(-2), False), ("Leite", dia(1), True)], "1 consumível já acabou: hora de comprar de novo."),
                 ([("Leite", dia(1), True)], "1 consumível acaba ou vence esta semana."),
                 ([("Leite", dia(1), True), ("Café", dia(2), False)], "2 consumíveis acabam ou vencem esta semana."),
                 ([("Café", dia(2), False)], "1 consumível acaba esta semana."),
                 ([("Leite", dia(20), True)], f"Nada acaba esta semana: o próximo, Leite, vence em {G.dm(D + timedelta(days=20))}."),
                 ([("Café", dia(20), False)], f"Nada acaba esta semana: o próximo, Café, dura até {G.dm(D + timedelta(days=20))}.")]
        self.assertEqual([self.acaba(*cs)["frase"] for cs, _f in casos], [f for _c, f in casos])
        self.assertEqual([self.acaba(*cs)["venceu"] for cs, _f in casos[:3]], [True, True, False])


class NasFerramentas(Base):
    def test_cadastrar_ver_editar_e_buscar(self):
        F.chamar(S, "cadastrar_itens", {"comodo": "Consumíveis", "itens": [{"nome": "Iogurte", "duracao_dias": 30, "validade": dia(3), "lote": "Y1"}, {"nome": "Sal"}]}, ANA, "Claude")
        it = next(i for i in self.items_in(self.area) if i["name"] == "Iogurte")
        v = self.json("ver_item", {"id": it["id"]})
        self.assertEqual((v["validade"], v["lote"], v["vencimento"]), (dia(3), "Y1", "Esta semana"))
        self.assertIn(f"validade: {S.dia_br(dia(3))} → {S.dia_br(dia(40))}", F.chamar(S, "editar_item", {"id": it["id"], "validade": dia(40)}, ANA, "Claude"))
        self.assertIn('lote: "Y1" → (vazio)', F.chamar(S, "editar_item", {"id": it["id"], "lote": ""}, ANA, "Claude"))
        self.muda(it, validade=dia(3), lote="Y1")
        nomes = lambda **a: [x["nome"] for x in self.json("buscar_itens", a)["itens"]]
        self.assertEqual((nomes(acaba_em_dias=5), nomes(vencimento="esta_semana"), nomes(acaba_de=dia(3), acaba_ate=dia(3)), nomes(texto="y1")), (["Iogurte"],) * 4)
        self.assertEqual((nomes(acaba_em_dias=2), nomes(vencimento="acabou")), ([], []))
        linha = self.json("buscar_itens", {"texto": "iogurte"})["itens"][0]
        self.assertEqual((linha["validade"], linha["dura_ate"]), (dia(3), dia(30)))
        self.assertIn(f"validade {S.dia_br(dia(3))}", F.chamar(S, "resumo", {}, ANA, "Claude") + F._frase(S, self.item(it["id"])))

    def test_os_erros(self):
        self.erro("cadastrar_itens", {"comodo": "sala", "itens": [{"nome": "Vaso", "lote": "A"}]}, "A validade e o lote só valem num consumível")
        self.erro("cadastrar_itens", {"comodo": "sala", "itens": [{"nome": "Vaso", "validade": dia(3)}, {"nome": "Mesa", "valor": 10}]}, "Item 1: A validade e o lote só valem num consumível")
        F.chamar(S, "cadastrar_itens", {"comodo": "sala", "itens": [{"nome": "Requeijão", "validade": dia(3)}]}, ANA, "Claude")
        self.assertEqual([i["name"] for i in self.items_in(self.area)], ["Requeijão"], "só com a validade, vai para os Consumíveis")
        self.erro("cadastrar_itens", {"comodo": "Consumíveis", "itens": [{"nome": "Mel", "validade": "logo"}]}, "Validade: uma data, como 31/12/2027.")
        self.erro("editar_item", {"id": "sal-001", "validade": dia(3)}, "validade e lote só valem num consumível.")

    def test_o_agora_e_o_comprei(self):
        it, velho = self.novo("Leite", dur=30, validade=dia(2)), self.novo("Protetor", validade=dia(-3))
        linhas = {x["texto"]: x["detalhe"] for x in self.json("agora")["linhas"]}
        self.assertEqual((linhas["Leite"], linhas["Protetor"]), ("vence em 2 dias", "venceu há 3 dias"))
        for x in (it, velho):
            self.store.item(x["id"])["valAt"] = "2026-01-01T08:00:00"
        self.assertEqual(F.chamar(S, "comprei", {"id": it["id"]}, ANA, "Claude").count("validade"), 0)
        self.assertNotIn("validade", self.item(it["id"]))
        self.assertIn(f"validade {S.dia_br(dia(90))}", F.chamar(S, "comprei", {"id": velho["id"], "validade": dia(90)}, ANA, "Claude"), "sem duração, com a validade nova")
        self.erro("comprei", {"id": self.novo("Sal")["id"]}, "duracao_dias")

    def test_sem_os_consumiveis_a_ferramenta_nao_fala_de_validade(self):
        self.assertIn('"validade"', json.dumps(F.lista(S), ensure_ascii=False))
        self.store.settings["consumiveis"] = False
        self.assertNotIn('"validade"', json.dumps(F.lista(S), ensure_ascii=False))


class CodigoDeBarras(UnitBase):
    def pede(self, cod, info, foto=False):
        h = Pedido()
        with mock.patch.object(S.nfce, "buscar_ean_com_cache", return_value=info) as busca, mock.patch.object(S.nfce, "foto_do_ean", return_value="f.jpg" if foto else ""):
            S.r_ean(h, cod, {})
        return h.out, busca

    def test_o_produto(self):
        out, busca = self.pede(EAN, {"nome": "Café moído 500 g", "categoria": "c-despensa"}, True)
        self.assertEqual(out, {"ean": EAN, "nome": "Café moído 500 g", "categoria": "c-despensa", "foto": True})
        self.assertIsNone(busca.call_args.kwargs["si5_fn"], "sem a chave da SI5, só as bases abertas")
        self.assertEqual(self.pede(EAN, None)[0], {"ean": EAN, "nome": "", "categoria": "", "foto": False})

    def test_o_numero_errado(self):
        with self.assertRaises(S.ApiError) as cm:
            S.r_ean(Pedido(), "7890000000018", {})
        self.assertEqual((cm.exception.status, cm.exception.msg), (400, "Este número não é um código de barras. Confira os dígitos."))


if __name__ == "__main__":
    unittest.main()
