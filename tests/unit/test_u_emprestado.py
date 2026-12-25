"""1.224.0, IN-R04: Emprestado para (com quem o item está, desde quando), os últimos nomes, o que entra e sai do inventário com ele
e as ferramentas do CorrerIA. A casa é a de teste; as pessoas são inventadas. Hoje: 04/11/2026 (o INV_HOJE)."""
import csv
import io
import json
from datetime import date, timedelta
from unittest import mock

from _boot import UnitBase, server as S

import ferramentas as F

ANA = {"id": "person.ana", "nome": "Ana"}
HOJE = "2026-11-04"


class Base(UnitBase):
    def setUp(self):
        super().setUp()
        self.it = self.items_in("sala")[0]

    def empresta(self, quem, desde=None, it=None):
        return self.store.update_item((it or self.it)["id"], {"lentTo": quem, **({} if desde is None else {"lentAt": desde})}, "Ana")

    def quem(self, it=None):
        i = self.item((it or self.it)["id"])
        return i.get("lentTo"), i.get("lentAt")

    def consumivel(self, nome="Creme de exemplo"):
        self.store.settings["consumiveis"] = True
        area = self.store.create_room({"kind": "consumiveis"})
        return self.store.create_items([{"room": area["id"], "name": nome, "dur": 30}], "Ana")[0]


class OCampo(Base):
    def test_emprestar_e_devolver(self):
        self.empresta("  Beto   da  Silva ", "2026-10-20")
        self.assertEqual(self.quem(), ("Beto da Silva", "2026-10-20"), "o nome sem espaço sobrando")
        self.empresta("")
        self.assertEqual(self.quem(), (None, None), "devolvido: nada do empréstimo fica no item")
        self.assertNotIn("lentTo", self.item(self.it["id"]))

    def test_sem_o_dia_conta_de_hoje(self):
        self.empresta("Beto")
        self.assertEqual(self.quem(), ("Beto", HOJE))
        self.empresta("Beto", "01/11/2026")
        self.assertEqual(self.quem(), ("Beto", "2026-11-01"), "a data escrita como a gente escreve")
        self.empresta("beto")
        self.assertEqual(self.quem(), ("beto", "2026-11-01"), "a mesma pessoa: fica o dia que já valia")
        self.empresta("Carla")
        self.assertEqual(self.quem(), ("Carla", HOJE), "outra pessoa: de hoje")

    def test_so_o_dia(self):
        self.store.update_item(self.it["id"], {"lentAt": "2026-11-01"}, "Ana")
        self.assertEqual(self.quem(), (None, None), "sem ninguém, o dia não vale nada")
        self.empresta("Beto")
        self.store.update_item(self.it["id"], {"lentAt": "2026-11-02"}, "Ana")
        self.assertEqual(self.quem(), ("Beto", "2026-11-02"))

    def test_o_dia_que_nao_vale(self):
        self.empresta("Beto", "2026-11-01")
        for dia, frase in (("amanhã", "Emprestado desde: uma data, como 20/12/2026."), ("31/02/2026", "Emprestado desde: uma data, como 20/12/2026."),
                           ("1999-12-31", "Emprestado desde: um ano a partir de 2000."),
                           ((date.today() + timedelta(days=800)).isoformat(), "O dia do empréstimo não pode ser no futuro.")):
            with self.subTest(dia=dia), self.assertRaises(S.ApiError) as e:
                self.empresta("Carla", dia)
            self.assertEqual((e.exception.status, e.exception.msg), (400, frase))
        self.assertApiError(400, self.empresta, "x" * 61, msg_part="Emprestado para passou do limite de 60")
        self.assertEqual((self.quem(), self.store.data["lentNames"]), (("Beto", "2026-11-01"), ["Beto"]), "nada mudou, nem as sugestões")

    def test_o_resto_do_editar_nao_mexe(self):
        self.empresta("Beto", "2026-10-20")
        self.store.update_item(self.it["id"], {"name": "Outro nome", "value": 10}, "Ana")
        self.assertEqual(self.quem(), ("Beto", "2026-10-20"))

    def test_os_ultimos_nomes(self):
        for n in ("Beto", "Carla", "Ana", "beto"):
            self.empresta(n)
        self.empresta("")
        self.assertEqual(self.store.public()["lentNames"], ["beto", "Ana", "Carla"], "o mais novo primeiro, sem repetir, também depois de devolver")
        for n in range(12):
            self.empresta(f"Pessoa {n}")
        self.assertEqual(self.store.public()["lentNames"], [f"Pessoa {n}" for n in range(11, 3, -1)], "os oito últimos")
        self.store.data["lentNames"] = "estragado"
        self.assertEqual(self.store.public()["lentNames"], [])
        self.empresta("Davi")
        self.assertEqual(self.store.data["lentNames"], ["Davi"])

    def test_o_nome_sem_numero_de_ninguem(self):
        corpo = {"lentTo": "Beto, tel. 11 98765-4321"}
        self.assertEqual((S.tirar_ids([corpo], antes=self.it), corpo["lentTo"]), ("Tirei o telefone do Emprestado para.", "Beto"))
        self.empresta("Carla (11) 98765-4321")
        self.assertEqual(self.quem()[0], "Carla", "também quem chama o Store direto")
        with self.assertRaises(S.ApiError) as e:
            self.empresta("Tel. 11 98765-4321")
        self.assertEqual(e.exception.msg, "O Emprestado para só tinha o telefone. Escreva o nome.")

    def test_um_consumivel_nao_se_empresta(self):
        c = self.consumivel()
        self.empresta("Beto", it=c)
        self.assertEqual(self.quem(c), (None, None))
        self.empresta("Beto")
        self.store.update_item(self.it["id"], {"room": c["room"]}, "Ana")
        self.assertEqual(self.quem(), (None, None), "levado para os Consumíveis, sai como a garantia e a venda")
        self.empresta("Beto", it=self.items_in("sala")[0])
        outro = self.items_in("sala")[0]
        self.store.update_items([{"id": outro["id"], "room": c["room"]}], "Ana")
        self.assertEqual(self.quem(outro), (None, None), "no Alterar vários também")


class ODesfazerDoMover(Base):
    """O item levado para os Consumíveis perde o que não vale lá, e o Desfazer devolvia só o cômodo."""

    def leva(self, iid, room):
        era = dict(self.item(iid))
        foi = dict(self.store.update_item(iid, {"room": room, "zone": "", "_base": era["updatedAt"]}, "Ana"))
        volta = {"room": era["room"], "zone": era.get("zone") or "", "seq": era["seq"], "_base": foi["updatedAt"]}
        return era, foi, volta

    def igual(self, iid, era):
        sem = lambda i: {k: v for k, v in i.items() if k not in ("updatedAt", "updatedBy")}  # noqa: E731
        self.assertEqual(sem(self.item(iid)), sem(era))

    def test_da_casa_para_os_consumiveis(self):
        c = self.consumivel()
        iid = self.it["id"]
        self.store.update_item(iid, {"lentTo": "Beto", "lentAt": "2026-10-20", "sale": {"price": 50, "note": "com a capa"}, "warranty": "2027-01-10",
                                     "brand": "Marca X", "model": "AB123"}, "Ana")
        era, foi, volta = self.leva(iid, c["room"])
        self.assertFalse({"lentTo", "sale", "warranty", "brand"} & set(foi), "nos Consumíveis, nada disso vale")
        self.store.update_item(iid, volta, "Ana")
        self.igual(iid, era)

    def test_dos_consumiveis_para_a_casa(self):
        c = self.consumivel()
        self.store.set_gosto(c["id"], {"gosto": "amei"}, "Ana")
        era, foi, volta = self.leva(c["id"], "sala")
        self.assertNotIn("gosto", foi)
        self.store.update_item(c["id"], volta, "Ana")
        self.igual(c["id"], era)

    def test_so_o_desfazer(self):
        c = self.consumivel()
        iid = self.it["id"]
        self.empresta("Beto")
        era, foi, volta = self.leva(iid, c["room"])
        self.store.update_item(iid, {**volta, "name": "Outro nome"}, "Ana")
        self.assertEqual((self.item(iid)["name"], self.quem()), ("Outro nome", (None, None)), "uma edição de verdade não traz o de antes")
        self.empresta("Beto")
        era, foi, volta = self.leva(iid, c["room"])
        self.leva(c["id"], "sala")
        self.store.update_item(iid, volta, "Ana")
        self.assertEqual((self.item(iid)["room"], self.quem()), ("sala", (None, None)), "depois de outro Mover, só o cômodo volta")


class EntraESai(Base):
    def test_o_desfazer_do_apagar_e_os_apagados(self):
        self.empresta("Beto", "2026-10-20")
        fora = self.store.delete_item(self.it["id"])
        self.store.create_items([dict(fora)], "Ana", restore=True)
        self.assertEqual(self.quem(), ("Beto", "2026-10-20"))
        self.store.delete_item(self.it["id"])
        S.trazer_de_volta(S.apagados_lista()[0]["id"])
        self.assertEqual(self.quem(), ("Beto", "2026-10-20"))

    def test_vendido_e_desfeito(self):
        self.empresta("Beto", "2026-10-20")
        self.store.sell_item(self.it["id"], 100, "", "Ana")
        self.store.unsell_item(self.it["id"])
        self.assertEqual(self.quem(), ("Beto", "2026-10-20"))

    def test_a_copia_nasce_em_casa(self):
        self.empresta("Beto")
        F.chamar(S, "duplicar_item", {"id": self.it["id"]}, ANA, "Claude")
        copia = self.store.data["items"][-1]
        self.assertEqual((copia["name"], self.quem(copia)), (self.it["name"], (None, None)))

    def test_exportar_e_importar(self):
        self.empresta("Beto", "2026-10-20")
        d = json.loads(json.dumps(self.store.data))
        self.empresta("")
        self.store.replace_all(d, "import")
        self.assertEqual((self.quem(), self.store.data["lentNames"]), (("Beto", "2026-10-20"), ["Beto"]))

    def test_importar_o_que_alguem_mexeu_na_mao(self):
        for quem, desde, fica in ((["Beto"], HOJE, (None, None)), ("  ", HOJE, (None, None)), ("Beto", "ontem", ("Beto", HOJE)), ("Beto", "2999-01-01", ("Beto", HOJE)),
                                  ("B" * 90, "2026-10-20", ("B" * 60, "2026-10-20"))):
            d = json.loads(json.dumps(self.store.data))
            next(i for i in d["items"] if i["id"] == self.it["id"]).update(lentTo=quem, lentAt=desde)
            d["lentNames"] = ["Beto", 7, "", "  Ana  ", "ana"]
            with self.subTest(quem=quem, desde=desde):
                self.store.replace_all(d, "import")
                self.assertEqual((self.quem(), self.store.data["lentNames"]), (fica, ["Beto", "Ana"]))
        d["lentNames"] = {"a": 1}
        self.store.replace_all(d, "import")
        self.assertNotIn("lentNames", self.store.data)

    def test_comecar_do_zero(self):
        self.empresta("Beto")
        h = mock.Mock(read_body=lambda: {"confirm": True})
        S.r_erase(h, {})
        self.assertEqual(self.store.public()["lentNames"], [])

    def test_a_planilha(self):
        cab = lambda: next(csv.reader(io.StringIO(S.export_csv_bytes().decode("utf-8-sig")), delimiter=";"))  # noqa: E731
        antes = cab()
        self.assertNotIn("Emprestado para", antes, "sem uso, a planilha é a de sempre")
        self.empresta("Beto", "2026-10-20")
        self.assertEqual(cab(), [*antes, "Emprestado para", "Emprestado desde"])
        linhas = list(csv.DictReader(io.StringIO(S.export_csv_bytes().decode("utf-8-sig")), delimiter=";"))
        por = {x["Código"]: (x["Emprestado para"], x["Emprestado desde"]) for x in linhas}
        self.assertEqual(por.pop(self.store.tag(self.it)), ("Beto", "20/10/2026"))
        self.assertEqual(set(por.values()), {("", "")})
        self.assertIn("lentTo (emprestado para)", S.README_ZIP)

    def test_a_conversa_sabe_com_quem_esta(self):
        self.assertNotIn("Emprestados", S.chat_context({}))
        self.empresta("Beto", "2026-10-20")
        self.assertIn(f"Emprestados (1): {self.store.tag(self.it)} {self.it['name']} (com Beto desde 20/10/2026).", S.chat_context({}))
        self.assertEqual((S.emprestado_txt(None), S.emprestado_txt({})), ("", ""))


class NoCorrerIA(Base):
    def chamar(self, nome, args=None):
        return F.chamar(S, nome, args or {}, ANA, "Claude")

    def erro(self, nome, args, frase):
        with self.assertRaises(F.ErroFerramenta) as e:
            self.chamar(nome, args)
        self.assertEqual(str(e.exception), frase)

    def test_emprestar_trocar_e_devolver(self):
        iid = self.it["id"]
        r = self.chamar("editar_item", {"id": iid, "emprestado_para": "Beto", "emprestado_desde": "2026-10-20"})
        self.assertTrue(r.endswith("emprestado para: ninguém → Beto; emprestado desde: (sem) → 20/10/2026."), r)
        r = self.chamar("editar_item", {"id": iid, "emprestado_para": "Beto"})
        self.assertTrue(r.startswith("Nada mudou: "), r)
        r = self.chamar("editar_item", {"id": iid, "emprestado_desde": "2026-10-22"})
        self.assertTrue(r.endswith("emprestado desde: 20/10/2026 → 22/10/2026."), r)
        self.assertEqual(self.quem(), ("Beto", "2026-10-22"))
        r = self.chamar("editar_item", {"id": iid, "emprestado_para": "Carla"})
        self.assertTrue(r.endswith("emprestado para: Beto → Carla; emprestado desde: 22/10/2026 → 04/11/2026."), r)
        r = self.chamar("editar_item", {"id": iid, "emprestado_para": ""})
        self.assertTrue(r.endswith("emprestado para: Carla → ninguém."), r)
        self.assertEqual(self.quem(), (None, None))

    def test_ver_e_buscar(self):
        self.assertNotIn("emprestado_para", self.chamar("ver_item", {"id": self.it["id"]}))
        self.empresta("Beto", "2026-10-20")
        v = json.loads(self.chamar("ver_item", {"id": self.it["id"]}))
        self.assertEqual((v["emprestado_para"], v["emprestado_desde"]), ("Beto", "2026-10-20"))
        r = json.loads(self.chamar("buscar_itens", {"emprestados": True}))
        self.assertEqual([(i["id"], i["emprestado_para"], i["emprestado_desde"]) for i in r["itens"]], [(self.it["id"], "Beto", "2026-10-20")])
        self.assertIn(self.it["id"], [i["id"] for i in json.loads(self.chamar("buscar_itens", {"texto": "beto"}))["itens"]], "o nome também acha")
        todos = json.loads(self.chamar("buscar_itens", {}))["itens"]
        self.assertEqual([i["id"] for i in todos if "emprestado_para" in i], [self.it["id"]])

    def test_os_erros(self):
        iid = self.it["id"]
        self.erro("editar_item", {"id": iid, "emprestado_desde": "2026-10-20"}, "Diga com quem está em emprestado_para.")
        self.erro("editar_item", {"id": iid, "emprestado_para": "Beto", "emprestado_desde": "logo"}, "Emprestado desde: uma data, como 20/12/2026.")
        c = self.consumivel()
        self.erro("editar_item", {"id": c["id"], "emprestado_para": "Beto"}, "emprestado_para só vale num item da casa ou num bem.")

    def test_so_com_o_que_se_empresta_ligado(self):
        self.store.settings.update(itens=False, bens=False, consumiveis=True)
        fs = {f["nome"]: f for f in F.lista(S)}
        self.assertFalse({"emprestado_para", "emprestado_desde"} & set(fs["editar_item"]["entrada"]["properties"]))
        self.assertNotIn("emprestados", fs["buscar_itens"]["entrada"]["properties"])
        self.assertNotIn("Emprestado", fs["editar_item"]["descricao"])
        self.store.settings.update(itens=True)
        fs = {f["nome"]: f for f in F.lista(S)}
        self.assertLessEqual({"emprestado_para", "emprestado_desde"}, set(fs["editar_item"]["entrada"]["properties"]))


if __name__ == "__main__":
    import unittest
    unittest.main()
