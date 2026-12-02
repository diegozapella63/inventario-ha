"""1.140.0 (o dono: "na alteração em lote, poder estender ou diminuir a duração estimada"): a duração dos consumíveis no
update_items (o POST api/items/bulk do Alterar N consumíveis e do − e + da linha): o durMais soma ou tira dias da duração
de cada um, o Dura até anda junto (o dia de onde ela conta fica), entre 1 e 3650 dias, e os sem duração ficam como estão;
o dur com o durAt é o Desfazer, que volta tudo como era. A ferramenta alterar_itens do CorrerIA ganha o mesmo (mais_dias).
Consumíveis e datas inventados."""
import json
import unittest

from _boot import UnitBase, server as S

import ferramentas as F

ANA = {"id": "person.ana", "nome": "Ana"}


class Base(UnitBase):
    def setUp(self):
        super().setUp()
        self.store.settings["consumiveis"] = True
        self.area = self.store.create_room({"kind": "consumiveis"})

    def cons(self, nome, dur=0, desde="2026-11-20T09:00:00-03:00"):
        it = self.store.create_items([{"room": self.area["id"], "name": nome, **({"dur": dur} if dur else {})}], "Ana")[0]
        if desde is None:
            it.pop("durAt", None)
        elif dur:
            it["durAt"] = desde
        return it

    def lote(self, *mudancas):
        return self.store.update_items(list(mudancas), "Ana")

    def status(self, *mudancas):
        with self.assertRaises(S.ApiError) as cm:
            self.lote(*mudancas)
        return cm.exception.status, str(cm.exception)


class DurMais(Base):
    def test_soma_e_tira_dias_e_o_dura_ate_anda_junto(self):
        a, b = self.cons("Detergente Exemplo", 30), self.cons("Pasta Exemplo", 15)
        self.assertEqual(S.dur_until(a), "2026-12-20")
        self.lote({"id": a["id"], "durMais": 7}, {"id": b["id"], "durMais": -7})
        self.assertEqual((self.store.item(a["id"])["dur"], self.store.item(b["id"])["dur"]), (37, 8), "+7 e −7 a partir da duração de cada um")
        self.assertEqual(self.store.item(a["id"])["durAt"], "2026-11-20T09:00:00-03:00", "o dia de onde a duração conta fica")
        self.assertEqual((S.dur_until(self.store.item(a["id"])), S.dur_until(self.store.item(b["id"]))), ("2026-12-27", "2026-11-28"),
                         "o Dura até anda os mesmos dias")
        self.assertEqual(self.store.item(a["id"])["updatedBy"], "Ana")

    def test_fica_entre_1_e_3650_dias(self):
        a, b = self.cons("Filtro Exemplo", 10), self.cons("Pilhas Exemplo", 3640)
        self.lote({"id": a["id"], "durMais": -30}, {"id": b["id"], "durMais": 30})
        self.assertEqual((self.store.item(a["id"])["dur"], self.store.item(b["id"])["dur"]), (1, 3650), "nunca zera (zero é sem duração) nem passa de 10 anos")

    def test_sem_duracao_fica_como_esta(self):
        a = self.cons("Sabão Exemplo")
        antes = dict(a)
        self.lote({"id": a["id"], "durMais": 7})
        self.assertEqual(self.store.item(a["id"]).get("dur", 0), 0)
        self.assertNotIn("durAt", self.store.item(a["id"]))
        self.assertEqual(self.store.item(a["id"])["updatedAt"], antes["updatedAt"], "nada mudou: não grava como mudado")

    def test_o_numero_errado_diz_o_que_vale(self):
        a = self.cons("Esponja Exemplo", 30)
        for ruim in (True, "7", 1.5, 3651, -3651, None):
            st, txt = self.status({"id": a["id"], "durMais": ruim})
            self.assertEqual(st, 400, ruim)
            self.assertIn("durMais: um número inteiro de dias", txt)
        self.assertEqual(self.store.item(a["id"])["dur"], 30, "o lote inteiro fica como estava")
        self.lote({"id": a["id"], "durMais": 7.0})
        self.assertEqual(self.store.item(a["id"])["dur"], 37, "7.0 vale como 7")

    def test_num_item_da_casa_nada_muda(self):
        casa = next(i for i in self.store.data["items"] if not (self.store.room(i["room"]) or {}).get("kind"))
        self.lote({"id": casa["id"], "durMais": 7, "dur": 30})
        self.assertNotIn("dur", self.store.item(casa["id"]), "a duração é só dos consumíveis")


class Desfazer(Base):
    def test_dur_com_dur_at_volta_tudo_como_era(self):
        a = self.cons("Detergente Exemplo", 30)
        self.lote({"id": a["id"], "durMais": 15})
        self.lote({"id": a["id"], "dur": 30, "durAt": "2026-11-20T09:00:00-03:00"})
        it = self.store.item(a["id"])
        self.assertEqual((it["dur"], it["durAt"], S.dur_until(it)), (30, "2026-11-20T09:00:00-03:00", "2026-12-20"))

    def test_num_consumivel_de_antes_o_dura_ate_volta_a_contar_do_cadastro(self):
        a = self.cons("Ração Exemplo", 30, desde=None)
        self.assertNotIn("durAt", a)
        self.lote({"id": a["id"], "durMais": 5})
        self.assertNotIn("durAt", self.store.item(a["id"]), "o +5 não inventa o dia de onde conta")
        self.lote({"id": a["id"], "dur": 30, "durAt": ""})
        self.assertNotIn("durAt", self.store.item(a["id"]))
        self.assertEqual(self.store.item(a["id"])["dur"], 30)

    def test_dur_sem_dur_at_conta_de_hoje_e_dur_at_ruim_e_400(self):
        a = self.cons("Fita Exemplo", 30)
        self.lote({"id": a["id"], "dur": 45})
        self.assertEqual(self.store.item(a["id"])["dur"], 45)
        self.assertNotEqual(self.store.item(a["id"])["durAt"], "2026-11-20T09:00:00-03:00", "a duração nova conta de hoje, como no Editar")
        st, txt = self.status({"id": a["id"], "dur": 30, "durAt": "ontem"})
        self.assertEqual(st, 400)
        self.assertIn("durAt", txt)
        self.lote({"id": a["id"], "dur": 0, "durAt": ""})
        self.assertEqual(self.store.item(a["id"])["dur"], 0, "o Desfazer de um sem duração")


class Ferramenta(Base):
    def chamar(self, args):
        return F.chamar(S, "alterar_itens", args, ANA, "Claude")

    def erro(self, args, parte):
        with self.assertRaises(F.ErroFerramenta) as cm:
            self.chamar(args)
        self.assertIn(parte, str(cm.exception))

    def test_a_entrada_tem_o_mais_dias(self):
        campo = F.POR_NOME["alterar_itens"]["entrada"]["properties"]["mais_dias"]
        self.assertEqual((campo["type"], campo["minimum"], campo["maximum"]), ("integer", -3650, 3650))
        self.assertIn("duração estimada", F.POR_NOME["alterar_itens"]["descricao"])

    def test_estende_e_diminui_e_diz_os_sem_duracao(self):
        a, b, c = self.cons("Detergente Exemplo", 30), self.cons("Pasta Exemplo", 15), self.cons("Sabão Exemplo")
        txt = self.chamar({"ids": [a["id"], b["id"], c["id"]], "mais_dias": 7})
        self.assertEqual(txt, "3 itens alterados (duração +7 dias). Sem duração, ficaram como estavam: Sabão Exemplo.")
        self.assertEqual([self.store.item(x["id"]).get("dur", 0) for x in (a, b, c)], [37, 22, 0])
        self.assertEqual(self.chamar({"ids": [b["id"]], "mais_dias": "-1"}), "1 item alterado (duração -1 dia).")
        self.assertEqual(self.store.item(b["id"])["dur"], 21)
        self.assertEqual(self.store.item(b["id"])["durAt"], "2026-11-20T09:00:00-03:00", "o Dura até anda junto")
        self.assertEqual(self.store.item(b["id"])["updatedBy"], "Ana")

    def test_com_a_categoria_junto(self):
        a = self.cons("Detergente Exemplo", 30)
        txt = self.chamar({"ids": [a["id"]], "categoria": "Limpeza", "mais_dias": 15})
        self.assertEqual(txt, "1 item alterado (categoria Limpeza e duração +15 dias).")
        self.assertEqual((self.store.item(a["id"])["cat"], self.store.item(a["id"])["dur"]), ("c-limpeza", 45))

    def test_o_que_nao_vale(self):
        a = self.cons("Detergente Exemplo", 30)
        casa = next(i for i in self.store.data["items"] if not (self.store.room(i["room"]) or {}).get("kind"))
        self.erro({"ids": [casa["id"]], "mais_dias": 7}, "mais_dias é só dos consumíveis")
        for ruim in (0, True, 2.5, "sete", 4000):
            self.erro({"ids": [a["id"]], "mais_dias": ruim}, "mais_dias: um número inteiro de dias")
        self.erro({"ids": [a["id"]]}, "categoria, usado_em ou mais_dias")
        self.assertEqual(self.store.item(a["id"])["dur"], 30)


if __name__ == "__main__":
    unittest.main()
