"""1.224.0, IN-R45: o Juntar do Selecionar: as contas (juntar.py), o Store, o que o app guarda pelo id de cada item, as tarefas do
ResolvIA, os nomes de antes e as ferramentas do CorrerIA. Casa, itens e pessoas inventados. Hoje: 04/11/2026 (o INV_HOJE)."""
import copy
import json
import os
import tempfile
from datetime import timedelta
from unittest import mock

from _boot import UnitBase, helpers, server as S

import ferramentas as F
import juntar as J

ANA = {"id": "person.ana", "nome": "Ana"}


def item(iid, **k):
    return {"id": iid, "room": "sala", "seq": 1, "name": iid, "qty": "1", "value": 0, "photos": [], **k}


class AsContas(UnitBase):
    def test_o_mais_completo_ja_vem_marcado(self):
        vazio, cheio = item("a"), item("b", details="Preta, 127 V", warranty="2027-01-01")
        self.assertEqual(J.mais_completo([vazio, cheio])["id"], "b", "mais campos preenchidos")
        self.assertEqual(J.mais_completo([item("a", photos=["1.jpg"]), item("b", photos=["2.jpg", "3.jpg"])])["id"], "b", "os mesmos campos: mais fotos")
        self.assertEqual(J.mais_completo([item("a", details="Curto"), item("b", details="Um texto bem maior")])["id"], "b", "os mesmos: o texto maior")
        self.assertEqual(J.mais_completo([item("a"), item("b")])["id"], "a", "empate: o primeiro")
        self.assertEqual(J.mais_completo([item("a", cat="outros"), item("b", cat="cozinha")])["id"], "b", "Outros não conta como categoria")
        self.assertEqual(J.mais_completo([{**cheio, "archived": "2026-01-01"}, vazio])["id"], "a", "o que está em uso antes do arquivado")

    def test_a_quantidade_soma(self):
        for textos, da in ((["2", "1"], "3"), ([None, "", "1"], "3"), (["~2", "3"], "5"), (["1 jogo", "2"], "1 jogo + 2"),
                           (["1 jogo com 24 peças", "outro jogo com 12"], "1 jogo com 24 peças"), (["3"], "3")):
            self.assertEqual(J.soma_qtd(textos), da, textos)

    def test_quem_entrou_fica_limpo(self):
        self.assertEqual(J.clean_joined("x"), [])
        self.assertEqual(J.clean_joined([3, {}, {"id": "../x"}, {"id": 5}, {"id": "a", "name": "  Um   nome "}, {"id": "a", "name": "de novo"},
                                         {"id": "b", "name": None, "ean": ["7891234567895", "x", 3], "lixo": 1}, {"id": "c", "name": "C", "ean": "789"}]),
                         [{"id": "a", "name": "Um nome"}, {"id": "b", "name": "", "ean": ["7891234567895"]}, {"id": "c", "name": "C"}])
        self.assertEqual([j["id"] for j in J.clean_joined([{"id": f"x-{n}"} for n in range(J.LEMBRA + 2)])][0], "x-2", "os mais novos")

    def test_as_fotos_dos_outros_ate_doze(self):
        novo, veio = J.junta(item("a", photos=["1.jpg", "2.jpg"], photoSrc={"1.jpg": "https://loja.exemplo/a"}),
                             [item("b", photos=["2.jpg", "3.jpg"], photoSrc={"3.jpg": "https://loja.exemplo/b", "9.jpg": "https://loja.exemplo/x"}),
                              item("c", photos=[f"c{n}.jpg" for n in range(12)])])
        self.assertEqual(novo["photos"], ["1.jpg", "2.jpg", "3.jpg", *(f"c{n}.jpg" for n in range(9))], "as dele primeiro, sem repetir")
        self.assertEqual((veio["fotos"], veio["fotos_fora"]), (10, 3))
        self.assertEqual(novo["photoSrc"], {"1.jpg": "https://loja.exemplo/a", "3.jpg": "https://loja.exemplo/b"}, "de onde veio cada foto vai junto")
        self.assertEqual(J.nao_cabe(veio), "Cabem 12 fotos: 3 ficam de fora.")
        self.assertEqual(J.nao_cabe({"fotos_fora": 1, "anexos_fora": 2}), "Cabem 12 fotos: 1 fica de fora. Cabem 6 anexos: 2 ficam de fora.")
        self.assertEqual(J.nao_cabe({"fotos_fora": 0}), "")

    def test_os_anexos_ate_seis(self):
        an = lambda *ns: [{"file": f"{n}.pdf", "name": f"Nota {n}", "at": "2026-01-01"} for n in ns]  # noqa: E731
        novo, veio = J.junta(item("a", anexos=an(1, 2, 3, 4)), [item("b", anexos=an(4, 5)), item("c", anexos=an(6, 7))])
        self.assertEqual([x["file"] for x in novo["anexos"]], ["1.pdf", "2.pdf", "3.pdf", "4.pdf", "5.pdf", "6.pdf"])
        self.assertEqual((veio["anexos"], veio["anexos_fora"]), (2, 1))
        self.assertNotIn("anexos", J.junta(item("a"), [item("b")])[0], "sem anexo, sem o campo")

    def test_so_o_que_estava_vazio(self):
        a = item("a", details="Preta", brand="Marca Um", zone="Mesa", cat="outros")
        b = item("b", room="cozinha", details="Outro texto", flag="Trocar a borracha", zone="Pia", cat="cozinha", warranty="2027-03-01", brand="Marca Dois", model="X-20",
                 lentTo="Beto", lentAt="2026-10-20", sale={"price": 90, "at": "2026-10-01"})
        c = item("c", brand="marca um", model="Z-10", flag="Outra", manual="https://marca.exemplo/z10.pdf")
        antes = copy.deepcopy((a, b, c))
        novo, veio = J.junta(a, [b, c])
        self.assertEqual((a, b, c), antes, "a conta não mexe nos itens")
        self.assertEqual((novo["details"], novo["zone"], novo["brand"], novo["cat"]), ("Preta", "Mesa", "Marca Um", "cozinha"))
        self.assertEqual((novo["flag"], novo["warranty"], novo["lentTo"], novo["lentAt"], novo["sale"]),
                         ("Trocar a borracha", "2027-03-01", "Beto", "2026-10-20", {"price": 90, "at": "2026-10-01"}), "do primeiro que tem")
        self.assertEqual((novo["model"], novo["manual"]), ("Z-10", "https://marca.exemplo/z10.pdf"), "o modelo só do que é da mesma marca")
        self.assertEqual(veio["campos"], ["a categoria", "a observação", "o modelo", "o manual", "a garantia", "o À venda", "o emprestado"])
        self.assertEqual([j["id"] for j in novo["joined"]], ["b", "c"])
        self.assertEqual((novo["id"], novo["room"], novo["name"]), ("a", "sala", "a"))

    def test_a_zona_so_do_mesmo_comodo_e_a_fipe_so_de_veiculo(self):
        self.assertNotIn("zone", J.junta(item("a"), [item("b", room="cozinha", zone="Pia")])[0])
        self.assertEqual(J.junta(item("a"), [item("b", zone="Mesa")])[0]["zone"], "Mesa")
        carro = item("b", cat="veiculos", fipe="005340-6", fipeYear="2020")
        self.assertNotIn("fipe", J.junta(item("a", cat="eletronicos"), [carro])[0])
        novo, veio = J.junta(item("a"), [carro])
        self.assertEqual((novo["cat"], novo["fipe"], novo["fipeYear"], veio["campos"]), ("veiculos", "005340-6", "2020", ["a categoria", "a Tabela FIPE"]))

    def test_o_valor_e_o_total(self):
        novo, veio = J.junta(item("a", qty="2", value=200.5, valueAt="2026-01-01"), [item("b", value=99.4), item("c", qty="3")])
        self.assertEqual((novo["qty"], novo["value"], novo["valueAt"]), ("6", 299.9, "2026-01-01"))
        self.assertEqual((veio["qtd"], veio["valor"]), ("6", 299.9))
        novo, _v = J.junta(item("a"), [item("b", value=80, createdAt="2025-05-05T10:00:00-03:00")])
        self.assertEqual((novo["value"], novo["valueAt"]), (80, "2025-05-05T10:00:00-03:00"), "sem valor nenhum: o valor do outro, com a data dele")

    def test_o_mesmo_item_fica_com_os_dele(self):
        """1.225.0, É o mesmo item: cadastrado mais de uma vez, continua sendo um; a quantidade e o valor não somam."""
        a, b = item("a", qty="1", value=100, valueAt="2026-01-01"), item("b", qty="2", value=80, valueAt="2026-05-05", photos=["2.jpg"], details="Preta")
        novo, veio = J.junta(a, [b], soma=False)
        self.assertEqual((novo["qty"], novo["value"], novo["valueAt"], veio["qtd"], veio["valor"]), ("1", 100, "2026-01-01", "1", 100))
        self.assertEqual((novo["photos"], novo["details"], veio["campos"], veio["fotos"]), (["2.jpg"], "Preta", ["os detalhes"], 1), "o resto vem do mesmo jeito")
        novo, veio = J.junta(b, [a], soma=False)
        self.assertEqual((novo["qty"], novo["value"], novo["valueAt"], veio["qtd"], veio["valor"]), ("2", 80, "2026-05-05", "2", 80), "trocou o que fica")

    def test_o_mesmo_item_sem_valor_no_que_fica(self):
        a = item("a", qty="1 jogo")
        b, c = item("b", value=80, valueAt="2026-05-05", qty="2"), item("c", value=90, valueAt="2026-06-06")
        novo, veio = J.junta(a, [b, c], soma=False)
        self.assertEqual((novo["qty"], novo["value"], novo["valueAt"]), ("1 jogo", 80, "2026-05-05"), "o do primeiro que tem, com o dia dele; a quantidade escrita fica")
        self.assertEqual((veio["qtd"], veio["valor"]), ("1 jogo", 80))
        novo, _v = J.junta(a, [item("d"), item("e", value=70, createdAt="2025-05-05T10:00:00-03:00")], soma=False)
        self.assertEqual((novo["value"], novo["valueAt"]), (70, "2025-05-05T10:00:00-03:00"), "sem o dia do valor, o do cadastro")
        novo, veio = J.junta({"id": "a", "room": "sala", "name": "a"}, [item("b", qty="3")], soma=False)
        self.assertFalse(novo.keys() & {"qty", "value", "valueAt"}, "nenhum tem valor: nada muda")
        self.assertEqual((veio["qtd"], veio["valor"]), ("1", 0))
        self.assertEqual((J.junta(a, [b])[1]["qtd"], J.junta(a, [b])[1]["valor"]), ("1 jogo + 2", 80), "somando, o texto vai junto")

    def test_num_consumivel_a_escolha_nao_muda_nada(self):
        a, b = item("a", dur=30), item("b", dur=60, details="Neutro")
        self.assertEqual(J.junta(a, [b], cons=True), J.junta(a, [b], cons=True, soma=False))

    def test_num_consumivel(self):
        amei = {"v": "amei", "at": "2026-09-01", "by": "Ana"}
        a = item("a", dur=30, createdAt="2026-08-01T10:00:00-03:00", usedIn=["banheiro"])
        b = item("b", durAt="2026-10-15", dur=60, gosto=amei, usedIn=["cozinha", "banheiro"], details="Neutro. EAN 7891234567895.")
        novo, veio = J.junta(a, [b], cons=True)
        self.assertEqual((novo["dur"], novo["durAt"], novo["gosto"], novo["usedIn"]), (30, "2026-10-15", amei, ["banheiro", "cozinha"]), "a compra mais nova conta")
        self.assertEqual(novo["joined"], [{"id": "b", "name": "b", "ean": ["7891234567895"]}])
        self.assertEqual((veio["campos"], veio["qtd"], veio["valor"]), (["os detalhes", "onde se usa", "o Amei"], None, None))
        self.assertEqual(novo["qty"], "1", "consumível não tem quantidade")
        novo, veio = J.junta(item("a", durAt="2026-10-20", dur=30), [item("b", gosto={"v": "odiei"}, durAt="2026-10-01")], cons=True)
        self.assertEqual((novo["durAt"], veio["campos"]), ("2026-10-20", ["o Odiei"]), "a dele já é a mais nova")
        self.assertNotIn("durAt", J.junta(item("a"), [item("b", durAt="2026-10-01")], cons=True)[0], "sem duração, sem conta")

    def test_a_validade_da_embalagem_em_uso(self):
        """1.226.0: sem a validade no que fica, vem a do que sai, com o lote; a de um arquivado, não."""
        emb = {"validade": "2027-01-31", "lote": "L1", "valAt": "2026-10-01T10:00:00-03:00"}
        novo, veio = J.junta(item("a"), [item("b", archived="2026-09-01", validade="2026-08-01"), item("c", **emb)], cons=True)
        self.assertEqual(({k: novo.get(k) for k in emb}, veio["campos"]), (emb, ["a validade"]))
        novo, veio = J.junta(item("a", validade="2026-12-31"), [item("c", **emb)], cons=True)
        self.assertEqual((novo["validade"], novo.get("lote"), veio["campos"]), ("2026-12-31", None, []), "a dele fica")

    def test_a_validade_e_a_da_compra_mais_nova(self):
        """1.226.0: a data que conta e a validade são da mesma embalagem."""
        velho = item("a", dur=30, durAt="2026-11-20T10:00:00-03:00", validade="2026-12-20", lote="VELHO", valAt="2026-11-20T10:00:00-03:00")
        emb = {"validade": "2027-06-30", "lote": "NOVO", "valAt": "2026-12-23T10:00:00-03:00"}
        nova = item("b", dur=30, durAt="2026-12-23T10:00:00-03:00", **emb)
        novo, veio = J.junta(velho, [nova], cons=True)
        self.assertEqual(({k: novo.get(k) for k in emb}, novo["durAt"], veio["campos"]), (emb, nova["durAt"], ["a validade"]))
        novo, veio = J.junta(nova, [velho], cons=True)
        self.assertEqual(({k: novo.get(k) for k in emb}, veio["campos"]), (emb, []), "a que fica já é a mais nova")
        so_lote = {k: v for k, v in nova.items() if k != "validade"}
        novo, _v = J.junta(velho, [so_lote], cons=True)
        self.assertEqual((novo.get("validade"), novo["lote"]), (None, "NOVO"), "nunca a data de uma com o lote da outra")
        novo, _v = J.junta(velho, [item("b", dur=30, durAt="2026-12-23T10:00:00-03:00")], cons=True)
        self.assertFalse(novo.keys() & {"validade", "lote", "valAt"}, "a nova sem validade: a que passou antes da compra era da que acabou")
        novo, veio = J.junta({**velho, "validade": "2027-01-20"}, [item("b", dur=30, durAt="2026-12-23T10:00:00-03:00")], cons=True)
        self.assertEqual((novo["validade"], novo["lote"], veio["campos"]), ("2027-01-20", "VELHO", []), "a que vale continua")
        tres = [item("b", dur=30, durAt="2026-12-01T10:00:00-03:00", validade="2027-02-10"), so_lote]
        novo, veio = J.junta(velho, tres, cons=True)
        self.assertEqual((novo.get("validade"), novo["lote"], veio["campos"]), (None, "NOVO", ["a validade"]), "com três, a da mais nova, uma vez só")

    def test_a_validade_do_arquivado_acabou_com_ele(self):
        velho = item("a", archived="2026-11-01", validade="2026-10-20", lote="VELHO", valAt="2026-09-20T10:00:00-03:00")
        novo, veio = J.junta(velho, [item("b", dur=30, durAt="2026-12-01")], cons=True)
        self.assertFalse(novo.keys() & {"validade", "lote", "valAt", "archived"}, "o que está em uso não tem validade")
        novo, veio = J.junta(velho, [item("b", durAt="2026-12-01"), item("c", durAt="2026-11-10", validade="2027-01-10")], cons=True)
        self.assertEqual((novo["validade"], novo.get("lote"), veio["campos"]), ("2027-01-10", None, ["a validade"]), "a de outro em uso")
        novo, _v = J.junta(velho, [item("b", archived="2026-10-01", validade="2026-08-01")], cons=True)
        self.assertEqual(novo["validade"], "2026-10-20", "todos arquivados: como estava")

    def test_onde_se_usa_escrito_de_antes(self):
        self.assertEqual(J.junta(item("a", usedIn="banheiro"), [item("b", usedIn="cozinha")], cons=True)[0]["usedIn"], ["banheiro", "cozinha"])
        self.assertEqual(J.junta(item("a", usedIn="banheiro"), [item("b", usedIn="banheiro")], cons=True)[0]["usedIn"], "banheiro", "o mesmo: como estava")

    def test_o_arquivado_volta_a_ser_usado(self):
        velho = item("a", archived="2026-09-01", replacedBy="b", photos=["1.jpg"])
        novo, _v = J.junta(velho, [item("b")], cons=True)
        self.assertFalse(novo.keys() & {"archived", "replacedBy"})
        novo, _v = J.junta(velho, [item("b", archived="2026-10-01")], cons=True)
        self.assertEqual((novo.get("archived"), novo.get("replacedBy")), ("2026-09-01", None), "nos arquivados os dois: fica lá, sem apontar para quem saiu")

    def test_quem_ja_tinha_recebido_outro(self):
        a = item("a", joined=[{"id": "z", "name": "Z"}])
        b = item("b", joined=[{"id": "y", "name": "Y"}])
        self.assertEqual([j["id"] for j in J.junta(a, [b])[0]["joined"]], ["z", "b", "y"])

    def test_a_frase(self):
        self.assertEqual(J.lista_e([]), "")
        self.assertEqual(J.lista_e(["um"]), "um")
        self.assertEqual(J.lista_e(["um", "dois", "três"]), "um, dois e três")
        v = {"fotos": 1, "anexos": 2, "campos": ["os detalhes", "a garantia"]}
        self.assertEqual(J.frase(v), "1 foto, 2 anexos, os detalhes e a garantia")
        self.assertEqual(J.frase(v, compras=True, fora=("a garantia",)), "1 foto, 2 anexos, os detalhes e as compras")
        self.assertEqual(J.frase({"fotos": 3, "campos": list("abcde")}), "3 fotos, a, b, c e mais 2 campos")
        self.assertEqual(J.frase({"campos": list("abcd")}), "a, b, c e d", "um a mais cabe")
        self.assertEqual(J.frase({"campos": []}), "")


class Base(UnitBase):
    def setUp(self):
        super().setUp()
        S.JUNTADOS.clear()
        self.a, self.b, self.c = self.store.create_items([
            {"room": "sala", "name": "Luminária de mesa", "details": "Preta", "value": 100},
            {"room": "sala", "name": "Luminaria preta", "value": 80, "flag": "Trocar a lâmpada"},
            {"room": "cozinha", "name": "Luminária", "qty": "2"}], "Ana")
        self.ids = [self.a["id"], self.b["id"], self.c["id"]]

    def consumiveis(self, *nomes, **k):
        self.store.settings["consumiveis"] = True
        area = self.store.consumiveis_room() or self.store.create_room({"kind": "consumiveis"})
        return self.store.create_items([{"room": area["id"], "name": n, "dur": 30, **k} for n in nomes], "Ana")

    def foto(self, nome):
        for d in (S.PHOTOS_DIR, S.THUMBS_DIR):
            helpers.write_file(os.path.join(d, nome), helpers.jpeg())
        return nome

    def grava(self, arq, d):
        S.write_json_atomic(arq, d)

    def le(self, arq):
        return S.read_json(arq)


class NoStore(Base):
    def test_um_fica_e_os_outros_vao_para_os_apagados(self):
        for it, n in ((self.b, "foto-b.jpg"), (self.c, "foto-c.jpg")):
            it["photos"] = [self.foto(n)]
        r = S.juntar_itens(self.a["id"], self.ids, "Beto")
        it = self.item(self.a["id"])
        self.assertEqual((it["photos"], it["qty"], it["value"], it["flag"], it["updatedBy"]), (["foto-b.jpg", "foto-c.jpg"], "4", 180, "Trocar a lâmpada", "Beto"))
        self.assertEqual((self.item(self.b["id"]), self.item(self.c["id"])), (None, None))
        self.assertEqual(r["vem"], "2 fotos e a observação")
        fora = S.apagados_lista()
        self.assertEqual({(x["item"], x["junto"]) for x in fora}, {(self.b["id"], True), (self.c["id"], True)})
        S.faxina(S.time.time() + 60 * 86400)
        self.assertTrue(os.path.exists(os.path.join(S.PHOTOS_DIR, "foto-b.jpg")), "a foto agora é do que ficou")
        self.assertEqual(S.read_json(S.DATA_FILE)["items"][-1]["joined"], [{"id": self.b["id"], "name": "Luminaria preta"}, {"id": self.c["id"], "name": "Luminária"}])

    def test_sem_dizer_o_que_fica_fica_o_mais_completo(self):
        self.assertEqual(S.juntar_itens("", [self.c["id"], self.a["id"]])["item"]["id"], self.a["id"])

    def test_o_que_nao_da(self):
        bens = self.store.create_room({"kind": "bens"})
        self.store.settings["bens"] = True
        casa = self.store.create_items([{"room": bens["id"], "name": "Terreno"}], "Ana")[0]
        um, outros = self.a["id"], [i["id"] for i in self.store.data["items"][:6]]
        for fica, ids, cod, frase in (("", None, 400, "de 2 a 6 itens"), ("", [um], 400, "de 2 a 6 itens"), ("", [um, um], 400, "de 2 a 6 itens"), ("", [um, *outros], 400, "de 2 a 6 itens"),
                                      (um, [um, "nao-ha"], 404, "Um dos itens não existe mais."), (um, [um, casa["id"]], 400, "do mesmo tipo: da casa, bens ou consumíveis"),
                                      (self.c["id"], [um, self.b["id"]], 400, "precisa ser um dos escolhidos")):
            with self.subTest(ids=ids):
                self.assertApiError(cod, S.juntar_itens, fica, ids, msg_part=frase)
        self.assertTrue(all(self.item(i) for i in self.ids), "nada mudou")
        self.assertEqual(S.apagados_lista(), [])

    def test_o_desfazer_devolve_tudo(self):
        self.b["photos"], self.b["zone"] = [self.foto("foto-b.jpg")], "Mesa"
        self.store.save()
        antes, marcas = copy.deepcopy(self.store.data["items"]), copy.deepcopy(self.store.data.get("lastSeqs"))
        r = S.juntar_itens(self.c["id"], self.ids, "Ana")
        self.assertEqual({i["id"] for i in S.juntar_desfazer(r["codigo"])}, set(self.ids))
        self.assertEqual(self.store.data["items"], antes, "os itens, o que cada um tinha e a ordem")
        self.assertEqual(S.read_json(S.DATA_FILE)["items"], antes)
        self.assertEqual(S.apagados_lista(), [])
        self.assertApiError(404, S.juntar_desfazer, r["codigo"], msg_part="Não dá mais para desfazer")
        self.assertApiError(404, S.juntar_desfazer, None, msg_part="Dados › Apagados")
        novo = self.store.create_items([{"room": "sala", "name": "Outro"}], "Ana")[0]
        self.assertNotIn(novo["seq"], [i["seq"] for i in antes if i["room"] == "sala"], "o código de ninguém se repete")
        self.assertTrue(marcas is None or isinstance(marcas, dict))

    def test_somar_nao_muda_o_valor_de_hoje(self):
        """1.226.3: R$ 2.000 de 5 anos atrás com R$ 2.000 de hoje ficavam R$ 4.000 de 5 anos atrás. A data do total é a que faz ele
        valer hoje o que os dois valiam, a menos de um dia de perda."""
        hoje, taxas = S.date.today(), {"eletronicos": 20, "moveis": 10, "colecao": 0, "imoveis": -5}
        dia = lambda anos: (hoje - timedelta(days=round(anos * 365.25))).isoformat() + "T00:00:00-03:00"  # noqa: E731
        casos = (("a mesma categoria", taxas, [("eletronicos", 2000, 5), ("eletronicos", 2000, 0)]),
                 ("cada um perde num ritmo", taxas, [("moveis", 3000, 4), ("eletronicos", 1000, 2), ("colecao", 700, 6)]),
                 ("só um tem valor, de outra categoria", taxas, [("moveis", 0, 1), ("eletronicos", 1500, 3)]),
                 ("um sem data", taxas, [("moveis", 900, 3), ("moveis", 400, None)]), ("valorizam", taxas, [("imoveis", 90000, 8), ("imoveis", 10000, 1)]),
                 ("sem o GerencIA", None, [("moveis", 500, 6), ("moveis", 800, 1)]))
        for nome, tx, itens in casos:
            with self.subTest(nome), mock.patch.object(S, "gerencia_taxas", lambda tx=tx: tx):
                criados = self.store.create_items([{"room": "sala", "name": f"{nome} {n}", "cat": c, "value": v} for n, (c, v, _d) in enumerate(itens)], "Ana")
                for it, (_c, _v, anos) in zip(criados, itens, strict=True):
                    it["valueAt"] = dia(anos) if anos is not None else None
                    it["createdAt"] = it["createdAt"] if anos is not None else None
                antes = copy.deepcopy(self.store.data["items"])
                valia, taxa = sum(S.item_hoje(i, tx or {}) for i in criados), (tx or {}).get(itens[0][0], 10)
                r = S.juntar_itens(criados[0]["id"], [i["id"] for i in criados], "Ana")
                self.assertEqual(r["item"]["value"], sum(v for _c, v, _d in itens), "o total gravado é a soma")
                um_dia = r["item"]["value"] * abs(1 - (1 - taxa / 100) ** (1 / 365.25)) + 0.01
                self.assertLess(abs(S.item_hoje(r["item"], tx or {}) - valia), um_dia, nome)
                S.juntar_desfazer(r["codigo"])
                self.assertEqual(self.store.data["items"], antes, "o Desfazer devolve o valor e a data de cada um")

    def test_a_data_que_ja_serve_fica(self):
        """A da compra (à meia-noite, a que o relatório para o seguro mostra) só muda quando a conta pede."""
        compra, taxas = "2024-03-10T00:00:00-03:00", {"moveis": 10, "colecao": 0, "vestuario": 100}
        for cat, outro in (("moveis", compra), ("colecao", "2020-01-01T00:00:00-03:00"), ("vestuario", "2020-01-01T00:00:00-03:00")):
            with self.subTest(cat), mock.patch.object(S, "gerencia_taxas", lambda: taxas):
                x, y = self.store.create_items([{"room": "sala", "name": n, "cat": cat, "value": 300} for n in ("Um", "Outro")], "Ana")
                x["valueAt"], y["valueAt"] = compra, outro
                self.assertEqual(S.juntar_itens(x["id"], [x["id"], y["id"]])["item"]["valueAt"], compra)
        x, y = self.store.create_items([{"room": "sala", "name": n} for n in ("Sem valor", "Também sem")], "Ana")
        era = x["valueAt"]
        self.assertEqual(S.juntar_itens(x["id"], [x["id"], y["id"]])["item"]["valueAt"], era, "nenhum tem valor")
        x, y = self.store.create_items([{"room": "sala", "name": "Quase não perde", "cat": "moveis", "value": 10}, {"room": "sala", "name": "Perde muito", "cat": "texteis", "value": 5000}], "Ana")
        y["valueAt"] = "2006-01-01T00:00:00-03:00"
        with mock.patch.object(S, "gerencia_taxas", lambda: {"moveis": 0.01, "texteis": 60}):
            self.assertEqual(S.juntar_itens(x["id"], [x["id"], y["id"]])["item"]["valueAt"][:10], "2000-01-01", "a data de um valor não passa de 2000")

    def test_o_mesmo_item_e_o_desfazer(self):
        """1.225.0: a mesma luminária cadastrada três vezes continua sendo uma; o Desfazer devolve cada uma."""
        antes = copy.deepcopy(self.store.data["items"])
        r = S.juntar_itens(self.c["id"], self.ids, "Ana", soma=False)
        it = self.item(self.c["id"])
        self.assertEqual((it["qty"], it["value"], it["valueAt"]), ("2", 100, self.a.get("valueAt") or self.a["createdAt"]), "a quantidade dela; o valor da primeira que tem")
        self.assertEqual((r["veio"]["qtd"], r["veio"]["valor"], it["details"], len(it["joined"])), ("2", 100, "Preta", 2))
        S.juntar_desfazer(r["codigo"])
        self.assertEqual(self.store.data["items"], antes)

    def test_o_desfazer_depois_de_mudar_o_que_ficou(self):
        r = S.juntar_itens(self.a["id"], self.ids[:2])
        self.store.data["items"][-2]["updatedAt"] = "2026-11-04T23:00:00-03:00"
        self.assertEqual(self.item(self.a["id"])["updatedAt"], "2026-11-04T23:00:00-03:00")
        self.assertApiError(409, S.juntar_desfazer, r["codigo"], msg_part="O item mudou depois de juntar.")
        self.assertEqual(len(S.apagados_lista()), 1)

    def test_sem_gravar_nada_muda(self):
        antes = copy.deepcopy(self.store.data["items"])
        self.store.save()
        with mock.patch.object(S, "write_json_atomic", side_effect=OSError("disco cheio")), self.assertRaises((OSError, S.ApiError)):
            S.juntar_itens(self.a["id"], self.ids)
        self.assertEqual([i["name"] for i in self.store.data["items"]], [i["name"] for i in antes])
        self.assertEqual((S.apagados_lista(), S.JUNTADOS), ([], {}))

    def test_so_os_ultimos_se_desfazem(self):
        cods = []
        with mock.patch.object(S, "JUNTADOS_MAX", 2):
            for n in range(3):
                x, y = self.store.create_items([{"room": "sala", "name": f"Par {n}"}] * 2, "Ana")
                cods.append(S.juntar_itens("", [x["id"], y["id"]])["codigo"])
        self.assertEqual(list(S.JUNTADOS), cods[1:])

    def test_quem_foi_trocado_por_um_que_saiu(self):
        velho, x, y = self.consumiveis("Sabão de antes", "Sabão neutro", "Sabao neutro 500 ml")
        velho.update(archived="2026-09-01", replacedBy=y["id"])
        r = S.juntar_itens(x["id"], [x["id"], y["id"]])
        self.assertEqual(self.item(velho["id"])["replacedBy"], x["id"], "«substituído por» aponta para o que ficou")
        S.juntar_desfazer(r["codigo"])
        self.assertEqual(self.item(velho["id"])["replacedBy"], y["id"])

    def test_trazer_de_volta_um_so(self):
        S.juntar_itens(self.a["id"], self.ids)
        alvo = next(x for x in S.apagados_lista() if x["item"] == self.b["id"])
        S.trazer_de_volta(alvo["id"])
        self.assertEqual(self.item(self.b["id"])["name"], "Luminaria preta")
        self.assertEqual([j["id"] for j in self.item(self.a["id"])["joined"]], [self.c["id"]], "o que ficou não responde mais por ele")
        S.trazer_de_volta(S.apagados_lista()[0]["id"])
        self.assertNotIn("joined", self.item(self.a["id"]))

    def test_entra_e_sai_do_arquivo(self):
        S.juntar_itens(self.a["id"], self.ids)
        d = json.loads(json.dumps(self.store.data))
        d["items"][0]["joined"] = [{"id": "../fora", "name": "x"}]
        limpo = S.Store.check_inventory(d)
        por = {i["id"]: i for i in limpo["items"]}
        self.assertEqual([j["id"] for j in por[self.a["id"]]["joined"]], [self.b["id"], self.c["id"]])
        self.assertNotIn("joined", limpo["items"][0])

    def test_vendido_ou_apagado_continua_com_os_nomes_de_antes(self):
        S.juntar_itens(self.a["id"], self.ids)
        tem = self.item(self.a["id"])["joined"]
        apagado = self.store.delete_item(self.a["id"])
        volta, = self.store.create_items([{**apagado, "_restore": True}], "Ana", restore=True)
        self.assertEqual(volta["joined"], tem, "o Desfazer do Apagar")
        self.store.sell_item(self.a["id"], 50, "2026-11-01", "Ana")
        d = json.loads(json.dumps(self.store.data))
        self.assertEqual([v.get("joined") for v in S.Store.check_inventory(d)["sold"]], [tem], "e no backup, também o vendido")

    def test_a_janela_mostra_antes_o_mesmo(self):
        self.b["photos"] = [self.foto("foto-b.jpg")]
        p = S.juntar_antes(self.ids)
        self.assertEqual(p["fica"], self.b["id"])
        self.assertEqual(p["opcoes"][self.a["id"]], {"vem": "1 foto e a observação", "qtd": "4", "valor": 180, "fora": "", "mesmo": {"qtd": "1", "valor": 100}})
        self.assertEqual(p["opcoes"][self.b["id"]]["vem"], "os detalhes")
        self.assertEqual([p["opcoes"][i["id"]]["mesmo"] for i in (self.b, self.c)], [{"qtd": "1", "valor": 80}, {"qtd": "2", "valor": 100}], "sem valor, o do primeiro")
        for soma in (True, False):  # o que a janela mostrou é o que fica gravado
            for i in self.ids:
                r, o = S.juntar_itens(i, self.ids, None, soma), p["opcoes"][i]
                conta = o if soma else o["mesmo"]
                self.assertEqual((r["vem"], r["item"]["qty"], r["item"]["value"]), (o["vem"], conta["qtd"], conta["valor"]), (i, soma))
                S.juntar_desfazer(r["codigo"])

    def test_nos_consumiveis_a_janela_nao_fala_da_quantidade(self):
        x, y = self.consumiveis("Sabão neutro", "Detergente de coco")
        self.assertEqual({(o["qtd"], o["valor"], o["mesmo"]) for o in S.juntar_antes([x["id"], y["id"]])["opcoes"].values()}, {(None, None, None)})

    def test_o_que_esta_desligado_nao_se_fala(self):
        self.store.settings.update(zones=False, garantia=True, anexos=True)
        self.b.update(zone="Mesa", warranty="2027-01-01", anexos=[{"file": "n.pdf", "name": "Nota", "at": "2026-01-01"}], brand="Marca Um")
        self.assertEqual(S.juntar_antes(self.ids[:2])["opcoes"][self.a["id"]]["vem"], "1 anexo, a observação e a garantia", "sem zonas e sem a busca do item")
        self.store.settings.update(zones=True, garantia=False, anexos=False)
        self.assertEqual(S.juntar_antes(self.ids[:2])["opcoes"][self.a["id"]]["vem"], "a observação e a zona")
        S.juntar_itens(self.a["id"], self.ids[:2])
        it = self.item(self.a["id"])
        self.assertEqual((it["warranty"], it["brand"], len(it["anexos"])), ("2027-01-01", "Marca Um", 1), "vem do mesmo jeito")


class OQueSeGuardaPeloId(Base):
    def test_os_recursos_o_parecer_e_o_preco(self):
        sig = {i["id"]: S.item_sig(i) for i in (self.a, self.b, self.c)}
        a, b, c = self.ids
        self.grava(S.REC_FILE, {b: {"at": "x", "sig": sig[b], "recursos": [{"nome": "Dimerizável"}]}, c: {"at": "x", "sig": sig[c], "recursos": [{"nome": "Outro"}]}})
        self.grava(S.PAR_FILE, {a: {"at": "x", "sig": "de antes", "nota": 3}, b: {"at": "y", "sig": sig[b], "nota": 9}})
        self.grava(S.MERC_FILE, {a: {"at": "x", "sig": sig[a], "preco_medio": 120}, b: {"at": "y", "sig": sig[b], "preco_medio": 90}})
        era = [self.le(x) for x in (S.REC_FILE, S.PAR_FILE, S.MERC_FILE)]
        self.a["details"] = ""  # sem detalhes: ganha os de outro, e a chave do que está guardado muda junto
        self.b["details"] = "Preta, com regulagem"
        era[0][b]["sig"] = era[1][b]["sig"] = era[2][b]["sig"] = S.item_sig(self.b)
        era[2][a]["sig"] = S.item_sig(self.a)
        for arq, d in zip((S.REC_FILE, S.PAR_FILE, S.MERC_FILE), era):
            self.grava(arq, d)
        r = S.juntar_itens(a, self.ids)
        self.assertEqual(self.item(a)["details"], "Preta, com regulagem")
        self.assertEqual(S.rec_of(a)["recursos"], [{"nome": "Dimerizável"}], "do primeiro que tem")
        self.assertEqual((S.par_of(a)["nota"], S.merc_of(a)["preco_medio"]), (9, 120), "o que não vale mais dá lugar; o dele, se vale, fica")
        S.juntar_desfazer(r["codigo"])
        self.assertEqual([self.le(x) for x in (S.REC_FILE, S.PAR_FILE, S.MERC_FILE)], era)

    def novidade(self, titulo, data, **k):
        return {"titulo": titulo, "data": data, "tipo": "atualizacao", "fonte": "", **k}

    def test_as_novidades(self):
        a, b, c = self.ids
        d = {"itens": {a: {"at": "2026-10-01T08:00:00", "sig": S.item_sig(self.a), "news": {"novidades": [self.novidade("Firmware 1.0", "2026-08")]}},
                       b: {"at": "2026-10-20T08:00:00", "sig": S.item_sig(self.b), "news": {"resumo": "Em linha", "novidades": [self.novidade("Firmware 2.0", "2026-10")]}},
                       c: {"at": "2026-09-01T08:00:00", "sig": S.item_sig(self.c),
                           "news": {"novidades": [self.novidade("Recall do carregador", "2026-09", nova=True), self.novidade("Cor nova", "2025-01"), self.novidade("Firmware 2.0", "2026-10", nova=True)]}}},
             "triagem": {b: {"sig": S.item_sig(self.b), "conferir": True}}, "apagadas": {a: ["um"], c: ["dois", "um"]}}
        self.grava(S.NEWS_FILE, {**S.news_read(), **d})
        era = S.news_read()
        r = S.juntar_itens(a, self.ids)
        n = S.news_of(a)
        self.assertEqual((n["at"], n["news"]["resumo"]), ("2026-10-20T08:00:00", "Em linha"), "a conferência mais nova")
        self.assertEqual([x["titulo"] for x in n["news"]["novidades"]], ["Firmware 2.0", "Recall do carregador"], "com a que ninguém leu dos outros, sem repetir")
        lido = S.news_read()
        self.assertEqual(lido["itens"][a]["sig"], S.item_sig(self.item(a)))
        self.assertEqual((lido["triagem"][a], sorted(lido["apagadas"][a])), ({"sig": S.item_sig(self.item(a)), "conferir": True}, ["dois", "um"]))
        S.juntar_desfazer(r["codigo"])
        depois = S.news_read()
        self.assertEqual({k: depois[k] for k in ("itens", "triagem", "apagadas")}, {k: era[k] for k in ("itens", "triagem", "apagadas")})

    def test_o_aviso_nao_se_repete(self):
        a, b, _c = self.ids
        self.b["warranty"] = "2026-11-20"
        self.grava(S.GARANTIAS_ARQ, {"dia": "2026-11-03", "avisadas": {b: "2026-11-20"}})
        self.grava(S.BUSCA_ARQ, {"avisos_itens": {b: {"em": "2026-10-01", "de": "recall"}}})
        r = S.juntar_itens(a, self.ids[:2])
        self.assertEqual(self.le(S.GARANTIAS_ARQ)["avisadas"][a], "2026-11-20")
        self.assertEqual(self.le(S.BUSCA_ARQ)["avisos_itens"][a], {"em": "2026-10-01", "de": "recall"})
        S.juntar_desfazer(r["codigo"])
        self.assertEqual(self.le(S.GARANTIAS_ARQ)["avisadas"], {b: "2026-11-20"})
        self.assertEqual(self.le(S.BUSCA_ARQ)["avisos_itens"], {b: {"em": "2026-10-01", "de": "recall"}})

    def test_um_arquivo_estragado_nao_impede(self):
        for arq in (S.REC_FILE, S.PAR_FILE, S.MERC_FILE, S.GARANTIAS_ARQ, S.BUSCA_ARQ):
            helpers.write_file(arq, "[1")
        r = S.juntar_itens(self.a["id"], self.ids)
        self.assertEqual(len(S.juntar_desfazer(r["codigo"])), 3)
        with mock.patch.object(S, "_junta_guardados", side_effect=OSError("disco cheio")):
            r = S.juntar_itens(self.a["id"], self.ids)
        self.assertIsNone(self.item(self.b["id"]), "os itens já estão juntos")
        with mock.patch.object(S, "_volta_guardados", side_effect=OSError("disco cheio")):
            self.assertEqual(len(S.juntar_desfazer(r["codigo"])), 3)

    def test_o_arquivo_que_sumiu_antes_do_desfazer(self):
        self.grava(S.PAR_FILE, {self.b["id"]: {"at": "y", "sig": S.item_sig(self.b), "nota": 9}})
        r = S.juntar_itens(self.a["id"], self.ids)
        os.remove(S.PAR_FILE)
        S.juntar_desfazer(r["codigo"])
        self.assertFalse(os.path.exists(S.PAR_FILE))


class NosOutrosApps(Base):
    """1.226.1: quem ficou responde também pelos nomes e pelos ids de quem entrou nele, e um consumível, pelos nomes que já teve."""

    def muda(self, it, **b):
        """Mudar um item que já tinha o nome dele há mais de um dia."""
        self.store.nome_desde.pop(it["id"], None)
        self.store.item(it["id"])["createdAt"] = "2026-01-05T09:00:00-03:00"
        return self.store.update_item(it["id"], b, "Ana")

    def le_de_la(self, rota):
        h = mock.Mock()
        rota(h, {})
        return h.send_json.call_args.args[0]

    def test_o_nome_de_antes_de_um_consumivel(self):
        esponja, sal = self.consumiveis("Esponja de aço", "Sal")
        muda = self.muda
        muda(esponja, name="Palha")
        muda(esponja, name="palha")
        muda(esponja, name="Palha de aço")
        self.assertEqual(self.item(esponja["id"])["oldNames"], ["Esponja de aço", "palha"], "só a maiúscula não é outro nome")
        self.assertEqual([i["id"] for i in S.pelo_nome(self.store.data["items"], "esponja de ACO")], [esponja["id"]])
        self.assertEqual(S._consumivel_pelo_nome("Esponja de aço")["id"], esponja["id"])
        muda(esponja, name="Esponja de aço")
        self.assertEqual(self.item(esponja["id"])["oldNames"], ["palha", "Palha de aço"], "o nome de hoje não é um de antes")
        muda(self.a, name="Abajur")
        self.assertNotIn("oldNames", self.item(self.a["id"]), "só dos consumíveis")
        muda(sal, name="Palha de aço")
        por = {c["nome"]: c.get("tambem") for c in self.le_de_la(S.r_integracao_consumiveis)["consumiveis"]}
        self.assertEqual((por["Esponja de aço"], por["Palha de aço"]), (["palha"], ["Sal"]), "sem o nome que outro usa hoje")

    def test_1_226_2_o_nome_errado_ja_corrigido_nao_vale(self):
        """O nome que durou menos de um dia era um engano: a ficha do detergente dizia que ele estava na lista quando era o sabão."""
        it = self.consumiveis("Detergente")[0]
        self.muda(it, name="Sabão em pó")
        self.store.update_item(it["id"], {"name": "Detergente"}, "Ana")
        self.assertEqual(self.item(it["id"])["oldNames"], [])
        novo = self.consumiveis("Sabao")[0]
        self.store.update_item(novo["id"], {"name": "Detergente de coco"}, "Ana")
        self.assertEqual(self.item(novo["id"])["oldNames"], [], "o nome errado ao cadastrar")
        for torta in (None, "", "ontem", "2026-01-05T09:00:00"):
            self.assertFalse(S.com_menos_de_um_dia(torta))

    def test_quem_foi_juntado(self):
        fica, sai = self.consumiveis("Pilha AA", "Pilhas alcalinas")
        self.muda(sai, name="Pilhas comuns")
        S.juntar_itens(fica["id"], [fica["id"], sai["id"]])
        por = {c["nome"]: c for c in self.le_de_la(S.r_integracao_consumiveis)["consumiveis"]}
        self.assertEqual(por["Pilha AA"]["tambem"], ["Pilhas alcalinas", "Pilhas comuns"])
        self.assertEqual(S._consumivel_pelo_nome("Pilhas alcalinas")["id"], fica["id"])
        S.juntar_itens(self.a["id"], [self.a["id"], self.b["id"]])
        por = {i["id"]: i for i in self.le_de_la(S.r_integracao_itens)["itens"]}
        self.assertEqual((por[self.a["id"]]["juntados"], "juntados" in por[self.c["id"]]), ([self.b["id"]], False))
        # o que saiu volta dos Apagados: o outro não responde mais pelos nomes dele
        S.trazer_de_volta(next(x for x in S.apagados_lista() if x["item"] == sai["id"])["id"])
        por = {c["nome"]: c.get("tambem") for c in self.le_de_la(S.r_integracao_consumiveis)["consumiveis"]}
        self.assertEqual((por["Pilha AA"], por["Pilhas comuns"]), (None, ["Pilhas alcalinas"]))

    def test_os_nomes_que_vem_de_um_arquivo(self):
        self.assertEqual(J.clean_nomes(["  Um  ", "um", 3, "", "Dois", "DOIS ", "Hoje"], "hoje"), ["um", "DOIS"])
        self.assertEqual(J.clean_nomes([str(n) for n in range(9)]), ["4", "5", "6", "7", "8"])
        self.assertEqual((J.clean_nomes("x"), J.clean_nomes(None)), ([], []))
        i = {"name": "Sal", "oldNames": ["Sal", "Sal grosso", 4]}
        S._junto_do_arquivo(i)
        self.assertEqual(i, {"name": "Sal", "oldNames": ["Sal grosso"]})
        i = {"name": "Sal", "oldNames": "x"}
        S._junto_do_arquivo(i)
        self.assertEqual(i, {"name": "Sal"})
        mel = self.consumiveis("Mel")[0]
        self.muda(mel, name="Mel de flores")
        antes = dict(self.item(mel["id"]))
        self.store.delete_item(mel["id"])
        self.assertEqual(self.store.create_items([antes], "Ana", restore=True)[0]["oldNames"], ["Mel"], "o Desfazer do Apagar")


class NoResolvia(Base):
    def setUp(self):
        super().setUp()
        self.arq = os.path.join(tempfile.mkdtemp(prefix="inv-jt-"), "integracao.json")
        for alvo, novo in (("RESOLVIA_ARQ", self.arq), ("LIGAR_ARQ", self.arq + ".fila")):
            p = mock.patch.object(S, alvo, novo)
            p.start()
            self.addCleanup(p.stop)
        S._rv.update(mtime=None, info=None)
        self.ha = self.fake_ha()
        a, b, _c = self.ids
        with open(self.arq, "w", encoding="utf-8") as f:
            json.dump({"app": "ResolvIA", "nome": "ResolvIA", "equipamentos": {"lista": [], "tarefas": {
                "todo.casa": {"trocar a lampada": b, "limpar": [a, b, "outro"], "varrer": "outro"}, "light.x": {"y": b}, "todo.torta": 3}}}, f)

    def test_as_tarefas_mudam_de_item(self):
        a, b, _c = self.ids
        r = S.juntar_itens(a, [a, b])
        ev = [e[1] for e in self.ha.events if e[0] == "resolvia_comodo"]
        base = {"entity_id": "todo.casa", "origem": "InventarIA"}
        self.assertEqual(ev, [{**base, "tarefa": "trocar a lampada", "equipamento": a}, {**base, "tarefa": "limpar", "equipamento": [a, "outro"]}])
        # 1.226.1: com o ResolvIA fechado, ficam guardadas e já valem na ficha; o Desfazer troca as guardadas
        self.assertEqual([(x["chave"], x["ev"]["equipamento"]) for x in S._ligar_fila()], [("trocar a lampada", a), ("limpar", [a, "outro"])])
        self.assertEqual(S._ligados("todo.casa", "limpar"), [a, "outro"])
        S.juntar_desfazer(r["codigo"])
        self.assertEqual(S._ligar_fila(), [], "o arquivo do ResolvIA já está assim")
        ev = [e[1] for e in self.ha.events if e[0] == "resolvia_comodo"][2:]
        self.assertEqual(ev, [{**base, "tarefa": "trocar a lampada", "equipamento": b}, {**base, "tarefa": "limpar", "equipamento": [a, b, "outro"]}])

    def test_sem_o_home_assistant_a_ficha_acha_as_de_antes(self):
        a, b, _c = self.ids
        with mock.patch.object(S, "ha_request", side_effect=S.ApiError(502, "sem resposta")) as pede:
            S.juntar_itens(a, [a, b])
        self.assertEqual(pede.call_count, 1, "na primeira que falha, para")
        self.ha.todo_items["todo.casa"] = [{"summary": "Trocar a lâmpada", "uid": "u1", "status": "needs_action"}, {"summary": "Varrer", "uid": "u2", "status": "needs_action"}]
        self.ha.states += [{"entity_id": "todo.casa", "state": "2", "attributes": {"friendly_name": "Casa", "supported_features": 17}}]
        nomes = json.dumps(S.resolvia_tarefas(a), ensure_ascii=False)
        self.assertIn("Trocar a lâmpada", nomes)
        self.assertNotIn("Varrer", nomes)


class OsNomesDeAntes(Base):
    def test_pelo_nome(self):
        x, y = self.consumiveis("Sabão neutro", "Sabonete líquido")
        itens = [x, {**y, "joined": [{"id": "z", "name": "Sabao  neutro"}, {"id": "w", "name": "Detergente"}]}]
        self.assertEqual([i["id"] for i in S.pelo_nome(itens, "sabão NEUTRO")], [x["id"]], "quem tem o nome vem antes")
        self.assertEqual([i["id"] for i in S.pelo_nome(itens, "Detergente")], [y["id"]])
        self.assertEqual((S.pelo_nome(itens, ""), S.pelo_nome(itens, None), S.pelo_nome(itens, "Outro")), ([], [], []))

    def test_o_gosto_que_vem_do_economia(self):
        x, y = self.consumiveis("Sabão neutro", "Detergente de coco")
        S.juntar_itens(x["id"], [x["id"], y["id"]])
        self.store.gosto_de_fora({"nome": "detergente de coco", "gosto": "amei"}, "Ana")
        self.assertEqual(self.item(x["id"])["gosto"]["v"], "amei")

    def test_as_compras_dos_dois_nomes(self):
        it = {"name": "Sabão neutro", "joined": [{"id": "a", "name": "Detergente"}, {"id": "b", "name": "sabao neutro"}, {"id": "c", "name": "Sabão em pó"}]}
        c = {"vezes": 2, "ultima": "2026-10-01", "compras": ["2026-10-01", "2026-09-01"], "item": "Sabão neutro", "na_lista": False}
        la = {"Detergente": {"item": "Detergente", "vezes": 3, "ultima": "2026-10-20", "compras": ["2026-10-20", "2026-09-01", "2026-08-01", "2026-07-01", "2026-06-01"]},
              "Sabão em pó": {"item": "Sabão neutro", "vezes": 2, "ultima": "2026-10-01", "compras": ["2026-10-01"]}}
        with mock.patch.object(S, "economia_pedir", side_effect=lambda m, q, **k: la[S.urllib.parse.unquote(q[len("?nome="):])]) as pede:
            r = S._compras_juntadas(it, dict(c))
        self.assertEqual(pede.call_count, 2, "o mesmo nome não se pergunta de novo")
        self.assertEqual((r["vezes"], r["ultima"], r["compras"], r["item"]),
                         (5, "2026-10-20", ["2026-10-20", "2026-10-01", "2026-09-01", "2026-08-01", "2026-07-01"], "Sabão neutro"))
        with mock.patch.object(S, "economia_pedir", side_effect=S.ApiError(502, "sem resposta")):
            self.assertEqual(S._compras_juntadas(it, dict(c)), c)


    def test_as_anotacoes_dos_que_entraram(self):
        S.juntar_itens(self.a["id"], self.ids)
        self.store.settings["memoria"] = True
        bloco = lambda x: {"bloco_id": x, "bloco": f"Bloco {x}", "folhas": 1}  # noqa: E731
        la = {self.a["id"]: ["um"], self.b["id"]: ["dois", "um"], self.c["id"]: ["tres"]}
        h = mock.Mock()
        with mock.patch.object(S, "memoria_on", return_value=True), \
             mock.patch.object(S, "memoria_pedir", side_effect=lambda i: {"ligado": True, "anotacoes": [bloco(x) for x in la[i]]}):
            S.r_memoria_anotacoes(h, {"item": [self.a["id"]]})
        r = h.send_json.call_args[0][0]
        self.assertEqual(([x["bloco_id"] for x in r["anotacoes"]], r["ligado"]), (["um", "dois", "tres"], True), "as do que ficou primeiro, sem repetir")
        with mock.patch.object(S, "memoria_on", return_value=True), mock.patch.object(S, "memoria_pedir", return_value={"ligado": False, "anotacoes": [bloco("x")]}):
            S.r_memoria_anotacoes(h, {"item": [self.a["id"]]})
        self.assertEqual(h.send_json.call_args[0][0], {"anotacoes": [], "ligado": False})


class NoCorrerIA(Base):
    def usar(self, nome, **a):
        return F.chamar(S, nome, a, ANA, "Claude")

    def test_juntar_e_trazer_de_volta(self):
        r = self.usar("juntar_itens", ids=[self.a["id"], self.b["id"]], fica=self.a["id"])
        self.assertIn("Juntado em Luminária de mesa (", r)
        self.assertIn("Do outro: a observação.", r)
        self.assertIn(f"inventario_trazer_de_volta com o id {self.b['id']} devolve com tudo.", r)
        ver = json.loads(self.usar("ver_item", id=self.b["id"]))
        self.assertEqual((ver["id"], ver["recebeu"], ver["quantidade"], ver["valor"]), (self.a["id"], ["Luminaria preta"], "2", 180), "o id de antes leva ao que ficou")
        self.assertIn("De volta em ", self.usar("trazer_de_volta", id=self.b["id"]))
        self.assertNotIn("recebeu", json.loads(self.usar("ver_item", id=self.a["id"])))

    def test_varios_pelo_codigo_e_o_mais_completo(self):
        r = self.usar("juntar_itens", ids=[self.store.tag(self.c), self.store.tag(self.b), self.a["id"]])
        self.assertIn("Juntado em Luminária de mesa (", r)
        self.assertIn("Dos outros: a observação.", r)
        self.assertIn("quantidade 4", r)
        self.assertIn(f"devolve os outros ({self.c['id']}, {self.b['id']}).", r)

    def test_a_busca_acha_pelo_nome_de_antes(self):
        x, y = self.consumiveis("Sabão neutro", "Detergente de coco")
        self.usar("juntar_itens", ids=[x["id"], y["id"]], fica=x["id"])
        achou = json.loads(self.usar("buscar_itens", texto="detergente coco"))
        self.assertEqual([i["id"] for i in achou["itens"]], [x["id"]])
        self.assertIn("Sabão neutro", self.usar("comprei", id=y["id"]))
        self.assertEqual(F._cons_por(S, "Detergente de coco")["id"], x["id"])

    def test_somar_ou_o_mesmo_item(self):
        """1.225.0: a IA diz se são unidades diferentes ou a mesma coisa cadastrada mais de uma vez."""
        r = self.usar("juntar_itens", ids=[self.a["id"], self.b["id"]], fica=self.a["id"], quantidade="mesmo_item")
        self.assertIn("Juntado em Luminária de mesa (", r)
        ver = json.loads(self.usar("ver_item", id=self.a["id"]))
        self.assertEqual((ver.get("quantidade", "1"), ver["valor"]), ("1", 100))
        self.usar("juntar_itens", ids=[self.a["id"], self.c["id"]], fica=self.a["id"], quantidade="somar")
        self.assertEqual(json.loads(self.usar("ver_item", id=self.a["id"]))["quantidade"], "3")

    def test_o_que_nao_da(self):
        for args, frase in (({"ids": "x"}, "numa lista"), ({"ids": [self.a["id"]]}, "de 2 a 6"), ({"ids": [self.a["id"], "nao-ha"]}, "não encontrado"),
                            ({"ids": [self.a["id"], self.b["id"]], "quantidade": "metade"}, "somar ou mesmo_item"),
                            ({"ids": [self.a["id"], self.b["id"]], "fica": self.c["id"]}, "um dos escolhidos")):
            with self.subTest(args=args), self.assertRaises(F.ErroFerramenta) as e:
                self.usar("juntar_itens", **args)
            self.assertIn(frase, str(e.exception))

    def test_a_ferramenta(self):
        f = next(x for x in F.lista(S) if x["nome"] == "juntar_itens")
        self.assertEqual((f["entrada"]["required"], f["entrada"]["properties"]["ids"]["minItems"], f["entrada"]["properties"]["ids"]["maxItems"]), (["ids"], J.MIN, J.MAX))
