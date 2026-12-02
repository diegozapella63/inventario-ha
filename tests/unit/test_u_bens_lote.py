"""O Alterar de vários bens (o dono, com o print do grupo Imóveis: "opção para selecionar vários e alterar as informações,
deixar alterar o tipo a garantia"): o update_items (o POST api/items/bulk da tela) muda o Tipo (a categoria: Imóveis,
Veículos ou Outros) e a Garantia até de vários de uma vez ("" tira), tudo ou nada, e o Desfazer volta como era. Com a
Garantia desligada, a data gravada fica. A ferramenta alterar_itens do CorrerIA faz o mesmo (tipo e garantia). Bens
inventados."""
import unittest

from _boot import UnitBase, server as S

import ferramentas as F

ANA = {"id": "person.ana", "nome": "Ana"}


class AlterarBens(UnitBase):
    def setUp(self):
        super().setUp()
        area = self.store.create_room({"kind": "bens"})
        self.casa, self.carro, self.moto = self.store.create_items([
            {"room": area["id"], "name": "Casa de praia", "cat": "imoveis", "value": 300000},
            {"room": area["id"], "name": "Carro de passeio", "cat": "veiculos", "value": 40000, "warranty": "2027-03-10"},
            {"room": area["id"], "name": "Moto pequena", "cat": "outros", "value": 9000},
        ], "Ana")

    def test_a_garantia_de_varios(self):
        out = self.store.update_items([{"id": self.casa["id"], "warranty": "2028-01-31"}, {"id": self.moto["id"], "warranty": "31/12/2027"}], "Beto")
        self.assertEqual([i["warranty"] for i in out], ["2028-01-31", "2027-12-31"], "a data, também como DD/MM/AAAA")
        self.assertEqual(self.item(self.casa["id"])["updatedBy"], "Beto")
        self.store.update_items([{"id": self.carro["id"], "warranty": ""}], "Beto")
        self.assertNotIn("warranty", self.item(self.carro["id"]), "vazio tira a garantia")

    def test_o_tipo_de_varios_e_o_desfazer(self):
        antes = [{"id": i["id"], "cat": i["cat"], "warranty": i.get("warranty", "")} for i in (self.casa, self.carro)]
        self.store.update_items([{"id": self.casa["id"], "cat": "veiculos", "warranty": "2029-06-01"}, {"id": self.carro["id"], "cat": "outros"}], "Ana")
        self.assertEqual((self.item(self.casa["id"])["cat"], self.item(self.carro["id"])["cat"]), ("veiculos", "outros"))
        self.store.update_items(antes, "Ana")  # o Desfazer da tela manda o de antes
        self.assertEqual((self.item(self.casa["id"])["cat"], self.item(self.carro["id"])["cat"]), ("imoveis", "veiculos"))
        self.assertNotIn("warranty", self.item(self.casa["id"]), "a casa volta sem garantia")
        self.assertEqual(self.item(self.carro["id"])["warranty"], "2027-03-10", "o carro volta com a dele")

    def test_uma_data_errada_nao_muda_nenhum(self):
        with self.assertRaises(S.ApiError) as e:
            self.store.update_items([{"id": self.casa["id"], "warranty": "2028-01-31"}, {"id": self.moto["id"], "warranty": "amanhã"}], "Ana")
        self.assertEqual(e.exception.status, 400)
        self.assertNotIn("warranty", self.item(self.casa["id"]), "tudo ou nada")

    def test_com_a_garantia_desligada_a_data_fica(self):
        self.store.settings["garantia"] = False
        self.store.update_items([{"id": self.carro["id"], "warranty": ""}, {"id": self.casa["id"], "warranty": "2028-01-31"}], "Ana")
        self.assertEqual(self.item(self.carro["id"])["warranty"], "2027-03-10")
        self.assertNotIn("warranty", self.item(self.casa["id"]))

    def test_um_consumivel_nao_ganha_garantia(self):
        self.store.settings["consumiveis"] = True
        area = self.store.create_room({"kind": "consumiveis"})
        c = self.store.create_items([{"room": area["id"], "name": "Pilhas", "dur": 30}], "Ana")[0]
        self.store.update_items([{"id": c["id"], "warranty": "2028-01-31"}], "Ana")
        self.assertNotIn("warranty", self.item(c["id"]))


class FerramentaAlterarBens(AlterarBens.__base__):
    def setUp(self):
        super().setUp()
        self.store.settings["garantia"] = True
        area = self.store.create_room({"kind": "bens"})
        self.casa, self.carro = self.store.create_items([
            {"room": area["id"], "name": "Casa de praia", "cat": "imoveis", "value": 300000},
            {"room": area["id"], "name": "Carro de passeio", "cat": "veiculos", "value": 40000, "warranty": "2027-03-10"}], "Ana")

    def chamar(self, args):
        return F.chamar(S, "alterar_itens", args, ANA, "Claude")

    def erro(self, args, parte):
        with self.assertRaises(F.ErroFerramenta) as cm:
            self.chamar(args)
        self.assertIn(parte, str(cm.exception))

    def test_o_tipo_e_a_garantia_de_varios(self):
        ids = [self.casa["id"], self.store.tag(self.carro)]
        self.assertEqual(self.chamar({"ids": ids, "tipo": "veiculo", "garantia": "2028-05-31"}), "2 bens alterados (tipo Veículo e garantia até 31/05/2028).")
        self.assertEqual([(self.item(i["id"])["cat"], self.item(i["id"])["warranty"]) for i in (self.casa, self.carro)], [("veiculos", "2028-05-31")] * 2)
        self.assertEqual(self.item(self.casa["id"])["updatedBy"], "Ana")
        self.assertEqual(self.chamar({"ids": ids, "garantia": ""}), "2 bens alterados (sem garantia).")
        self.assertFalse(any("warranty" in self.item(i["id"]) for i in (self.casa, self.carro)))
        self.chamar({"ids": [self.casa["id"]], "tipo": "outro"})
        self.assertEqual(self.item(self.casa["id"])["cat"], "outros")

    def test_os_erros_dizem_o_que_vale(self):
        self.erro({"ids": [self.casa["id"]]}, "Diga o que muda")
        self.erro({"ids": [self.casa["id"]], "tipo": "barco"}, "tipo: imovel, veiculo ou outro.")
        self.erro({"ids": [self.casa["id"]], "categoria": "Outros"}, "a categoria de um bem é o tipo")
        self.erro({"ids": [self.casa["id"]], "garantia": "amanhã"}, "garantia")
        sofa = next(i for i in self.store.data["items"] if i.get("name", "").startswith("Sofá"))
        self.erro({"ids": [self.casa["id"], sofa["id"]], "tipo": "imovel"}, "um lado só")
        self.erro({"ids": [sofa["id"]], "tipo": "imovel"}, "só nos bens")
        self.store.settings["garantia"] = False
        self.erro({"ids": [self.casa["id"]], "garantia": "2028-01-01"}, "A garantia está desligada")
        entrada = next(f for f in F.lista() if f["nome"] == "alterar_itens")["entrada"]["properties"]
        self.assertEqual(entrada["tipo"]["enum"], ["imovel", "veiculo", "outro"])


if __name__ == "__main__":
    unittest.main()
