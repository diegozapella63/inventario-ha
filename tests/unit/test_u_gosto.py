"""1.178.0: o Amei e o Odiei dos consumíveis (o dono: "Nos consumíveis poder indicar com amei em um consumível, desse
modo eu posso analisar quando for comprar de pelo preço vale pegar o produto que eu gostei, e também poder registrar porque
gostamos"). O Store (set_gosto, o Desfazer, o que um item da casa não tem), o que vai ao EconomIA em
/api/integracao/consumiveis (gostos, também dos arquivados), a IA (gosto_consumivel, buscar_itens com gosto, ver o porquê)."""
import json
from unittest import mock

from _boot import UnitBase, server as S

import ferramentas as F

ANA = {"id": "person.ana", "nome": "Ana"}


class Base(UnitBase):
    def setUp(self):
        super().setUp()
        self.store.settings["consumiveis"] = True
        self.area = self.store.create_room({"kind": "consumiveis"})
        self.sab, self.pilha, self.creme = self.store.create_items([
            {"room": self.area["id"], "name": "Sabonete Aurora", "cat": "c-higiene", "dur": 30},
            {"room": self.area["id"], "name": "Pilhas Rex"},
            {"room": self.area["id"], "name": "Creme Mimi", "cat": "c-higiene"}], "Ana")

    def chamar(self, nome, args):
        return F.chamar(S, nome, args, ANA, "CorrerIA")


class Store(Base):
    def test_amei_com_o_porque_e_quem(self):
        it = self.store.set_gosto(self.sab["id"], {"gosto": "amei", "porque": "  não resseca   a pele "}, "Ana")
        g = it["gosto"]
        self.assertEqual((g["v"], g["por"], g["by"]), ("amei", "não resseca a pele", "Ana"))
        self.assertTrue(g["at"])
        # só o porquê muda: o quando e o quem ficam
        it2 = self.store.set_gosto(self.sab["id"], {"gosto": "amei", "porque": "cheiro suave"}, "Beto")
        self.assertEqual((it2["gosto"]["por"], it2["gosto"]["at"], it2["gosto"]["by"]), ("cheiro suave", g["at"], "Ana"))
        # sem porque, o de antes fica
        self.assertEqual(self.store.set_gosto(self.sab["id"], {"gosto": "amei"}, "Ana")["gosto"]["por"], "cheiro suave")
        # porque vazio apaga
        self.assertNotIn("por", self.store.set_gosto(self.sab["id"], {"gosto": "amei", "porque": ""}, "Ana")["gosto"])

    def test_odiei_troca_e_tirar(self):
        self.store.set_gosto(self.sab["id"], {"gosto": "amei", "porque": "macio"}, "Ana")
        it = self.store.set_gosto(self.sab["id"], {"gosto": "odiei"}, "Beto")
        self.assertEqual(it["gosto"]["v"], "odiei")
        self.assertNotIn("por", it["gosto"], "o porquê do Amei não vale no Odiei")
        self.assertEqual(it["gosto"]["by"], "Beto")
        self.assertNotIn("gosto", self.store.set_gosto(self.sab["id"], {"gosto": ""}, "Ana"))

    def test_o_desfazer_volta_quando_e_quem(self):
        it = self.store.set_gosto(self.sab["id"], {"gosto": "amei", "porque": "macio", "at": "2026-01-02T10:00:00", "by": "Carla"}, "Ana")
        self.assertEqual((it["gosto"]["at"], it["gosto"]["by"]), ("2026-01-02T10:00:00", "Carla"))

    def test_erros(self):
        with self.assertRaises(S.ApiError):
            self.store.set_gosto(self.sab["id"], {"gosto": "talvez"}, "Ana")
        with self.assertRaises(S.ApiError):
            self.store.set_gosto(self.sab["id"], {"gosto": "amei", "porque": "x" * 301}, "Ana")
        sala = self.store.create_room({"name": "Sala"})
        tv = self.store.create_items([{"room": sala["id"], "name": "TV"}], "Ana")[0]
        with self.assertRaises(S.ApiError) as cm:
            self.store.set_gosto(tv["id"], {"gosto": "amei"}, "Ana")
        self.assertIn("não é um consumível", cm.exception.msg)

    def test_fica_no_arquivado_e_sai_da_casa(self):
        self.store.set_gosto(self.sab["id"], {"gosto": "amei"}, "Ana")
        self.store.archive_item(self.sab["id"], True, "Ana")
        self.assertEqual(self.store.item(self.sab["id"])["gosto"]["v"], "amei")
        self.store.set_gosto(self.pilha["id"], {"gosto": "odiei"}, "Ana")  # um arquivado também se marca
        sala = self.store.create_room({"name": "Sala"})
        movido = self.store.update_item(self.pilha["id"], {"room": sala["id"]}, "Ana")
        self.assertNotIn("gosto", movido, "fora dos consumíveis, sem o Amei")

    def test_o_desfazer_do_apagar_volta_com_ele(self):
        it = self.store.set_gosto(self.sab["id"], {"gosto": "amei", "porque": "macio"}, "Ana")
        copia = json.loads(json.dumps(it))
        self.store.delete_item(self.sab["id"])
        volta = self.store.create_items([copia], "Ana", restore=True)[0]
        self.assertEqual(volta["gosto"], copia["gosto"])

    def test_clean_gosto(self):
        self.assertIsNone(S.clean_gosto(None))
        self.assertIsNone(S.clean_gosto({"v": "nao"}))
        self.assertEqual(S.clean_gosto({"v": "odiei", "por": " a  b ", "at": 3}), {"v": "odiei", "por": "a b"})
        self.assertEqual(S.gosto_txt({"gosto": {"v": "amei", "por": "macio"}}), "amado (macio)")
        self.assertEqual(S.gosto_txt({"gosto": {"v": "odiei"}}), "odiado")
        self.assertEqual(S.gosto_txt({}), "")


class Integracao(Base):
    def test_os_gostos_vao_ao_economia_com_os_arquivados(self):
        self.store.set_gosto(self.sab["id"], {"gosto": "amei", "porque": "macio"}, "Ana")
        self.store.set_gosto(self.creme["id"], {"gosto": "odiei", "porque": "cheiro forte"}, "Ana")
        self.store.archive_item(self.creme["id"], True, "Ana")
        h = mock.Mock()
        with mock.patch.object(S, "STORE", self.store):
            S.r_integracao_consumiveis(h, {})
        out = h.send_json.call_args[0][0]
        self.assertEqual(out["gostos"], [
            {"nome": "Sabonete Aurora", "categoria": self.store.cat_of(self.sab), "gosto": "amei", "porque": "macio"},
            {"nome": "Creme Mimi", "categoria": self.store.cat_of(self.creme), "gosto": "odiei", "porque": "cheiro forte", "arquivado": True}])
        self.assertNotIn("Creme Mimi", [c["nome"] for c in out["consumiveis"]], "o arquivado não vai à Reposição")

    def test_a_rota(self):
        h = mock.Mock()
        h.read_body.return_value = {"gosto": "amei", "porque": "macio"}
        h.user.return_value = "Ana"
        with mock.patch.object(S, "STORE", self.store):
            S.r_item_gosto(h, self.sab["id"], {})
        out = h.send_json.call_args[0][0]
        self.assertEqual(out["item"]["gosto"]["v"], "amei")
        self.assertEqual(out["rev"], self.store.data["rev"])
        self.assertTrue(any(m == "POST" and p.pattern.endswith("/gosto") for m, p, _ in S.ROUTES))


class Ferramentas(Base):
    def test_amei_e_buscar_por_categoria(self):
        txt = self.chamar("gosto_consumivel", {"id": self.sab["id"], "gosto": "amei", "por_que": "não resseca a pele"})
        self.assertEqual(txt, "Amados: Sabonete Aurora (por quê: não resseca a pele).")
        self.assertIn("Se a pessoa disser por quê", self.chamar("gosto_consumivel", {"id": self.creme["id"], "gosto": "amei"}))
        self.chamar("gosto_consumivel", {"ids": [self.pilha["id"]], "gosto": "odiei", "por_que": "acabam rápido"})
        self.store.archive_item(self.creme["id"], True, "Ana")
        achou = json.loads(self.chamar("buscar_itens", {"gosto": "amei"}))
        itens = {i["nome"]: i for i in achou["itens"]}
        self.assertEqual(set(itens), {"Sabonete Aurora", "Creme Mimi"}, "o amado arquivado também")
        self.assertEqual((itens["Sabonete Aurora"]["gosto"], itens["Sabonete Aurora"]["por_que"]), ("amei", "não resseca a pele"))
        self.assertIn("categoria", itens["Sabonete Aurora"])
        self.assertIn("arquivado_em", itens["Creme Mimi"])
        sem_arq = json.loads(self.chamar("buscar_itens", {"gosto": "amei", "arquivados": False}))
        self.assertEqual([i["nome"] for i in sem_arq["itens"]], ["Sabonete Aurora"])
        nao = json.loads(self.chamar("buscar_itens", {"gosto": "odiei"}))
        self.assertEqual([(i["nome"], i["gosto"], i["por_que"]) for i in nao["itens"]], [("Pilhas Rex", "odiei", "acabam rápido")])

    def test_tirar_e_erros(self):
        self.chamar("gosto_consumivel", {"id": self.sab["id"], "gosto": "amei"})
        self.assertEqual(self.chamar("gosto_consumivel", {"id": self.sab["id"], "gosto": "tirar"}), "Sem o Amei e sem o Odiei: Sabonete Aurora.")
        self.assertNotIn("gosto", self.store.item(self.sab["id"]))
        for args, parte in (({"id": self.sab["id"], "gosto": "talvez"}, "gosto"), ({"ids": [], "gosto": "amei"}, "ids")):
            with self.assertRaises(F.ErroFerramenta) as cm:
                F.chamar(S, "gosto_consumivel", args, ANA, "CorrerIA")
            self.assertIn(parte, str(cm.exception))
        with self.assertRaises(F.ErroFerramenta):
            self.chamar("buscar_itens", {"gosto": "talvez"})


class Odiados(Base):
    """As marcas e os produtos odiados (o dono: "Amados e odiados… eu poder odiar uma marca um produto para nunca sugerir")."""

    def test_odiar_repetir_e_tirar(self):
        o = self.store.add_odiado({"tipo": "marca", "nome": "  Rex ", "porque": "cheiro  forte"}, "Ana")
        self.assertEqual((o["tipo"], o["nome"], o["por"], o["by"]), ("marca", "Rex", "cheiro forte", "Ana"))
        self.assertTrue(o["id"].startswith("od-") and o["at"])
        # o mesmo nome (sem acento nem maiúscula) não repete: só troca o porquê; sem porque, fica o de antes
        de_novo = self.store.add_odiado({"tipo": "marca", "nome": "REX"}, "Beto")
        self.assertEqual((de_novo["id"], de_novo["por"], de_novo["by"]), (o["id"], "cheiro forte", "Ana"))
        self.assertNotIn("por", self.store.add_odiado({"tipo": "marca", "nome": "rex", "porque": ""}, "Ana"))
        # o produto com o mesmo nome é outro
        p = self.store.add_odiado({"tipo": "produto", "nome": "Rex"}, "Ana")
        self.assertNotEqual(p["id"], o["id"])
        self.assertEqual(len(self.store.public()["odiados"]), 2)
        saiu = self.store.remove_odiado(o["id"])
        self.assertEqual(saiu["nome"], "Rex")
        # o Desfazer volta com o mesmo id, o quando e o quem
        volta = self.store.add_odiado({**saiu, "porque": saiu.get("por", "")}, "Beto")
        self.assertEqual((volta["id"], volta["at"], volta["by"]), (saiu["id"], saiu["at"], "Ana"))
        self.store.remove_odiado(volta["id"])
        self.store.remove_odiado(p["id"])
        self.assertNotIn("odiados", self.store.data, "sem nenhum, a chave sai")

    def test_erros(self):
        for corpo, parte in (({"tipo": "loja", "nome": "X"}, "tipo"), ({"tipo": "marca", "nome": " "}, "nome"),
                             ({"tipo": "marca", "nome": "x" * 81}, "nome"), ("x", "tipo")):
            with self.assertRaises(S.ApiError) as cm:
                self.store.add_odiado(corpo, "Ana")
            self.assertIn(parte, cm.exception.msg)
        with self.assertRaises(S.ApiError) as cm:
            self.store.remove_odiado("od-nada")
        self.assertEqual(cm.exception.status, 404)
        with mock.patch.object(S, "MAX_ODIADOS", 1):
            self.store.add_odiado({"tipo": "marca", "nome": "Rex"}, "Ana")
            with self.assertRaises(S.ApiError) as cm:
                self.store.add_odiado({"tipo": "marca", "nome": "Mimi"}, "Ana")
            self.assertEqual(cm.exception.status, 409)
        # o id de um que já existe não é reaproveitado por outro
        o = self.store.odiados()[0]
        self.assertNotEqual(self.store.add_odiado({"tipo": "produto", "nome": "Aurora", "id": o["id"]}, "Ana")["id"], o["id"])

    def test_limpos_ao_carregar_e_no_comecar_do_zero(self):
        lista = S.clean_odiados([{"id": "od-1", "tipo": "marca", "nome": "Rex"}, {"id": "od-2", "tipo": "marca", "nome": "rex"},
                                 {"id": "od-1", "tipo": "produto", "nome": "Outro"}, {"id": "x y", "tipo": "marca", "nome": "Z"},
                                 {"id": "od-3", "tipo": "loja", "nome": "Z"}, {"id": "od-4", "tipo": "produto", "nome": " "}, "x",
                                 {"id": "od-5", "tipo": "produto", "nome": "Areia Mimi", "por": " pó ", "at": 3, "by": "Ana"}])
        self.assertEqual(lista, [{"id": "od-1", "tipo": "marca", "nome": "Rex"},
                                 {"id": "od-5", "tipo": "produto", "nome": "Areia Mimi", "por": "pó", "by": "Ana"}])
        self.assertEqual(S.clean_odiados(None), [])
        data = {"rooms": [], "items": [], "rev": 1, "odiados": [{"id": "od-1", "tipo": "marca", "nome": "Rex"}, "x"]}
        self.assertEqual(self.store.check_inventory(data)["odiados"], [{"id": "od-1", "tipo": "marca", "nome": "Rex"}])
        self.assertNotIn("odiados", self.store.check_inventory({"rooms": [], "items": [], "rev": 1, "odiados": ["x"]}))
        self.store.add_odiado({"tipo": "marca", "nome": "Rex"}, "Ana")
        h = mock.Mock()
        h.read_body.return_value = {"confirm": True}
        with mock.patch.object(S, "STORE", self.store):
            S.r_erase(h, {})
        self.assertEqual(self.store.odiados(), [])

    def test_odiado_em_e_o_texto(self):
        self.store.add_odiado({"tipo": "marca", "nome": "Rex"}, "Ana")
        self.store.add_odiado({"tipo": "produto", "nome": "Areia Mimi", "porque": "pó"}, "Ana")
        with mock.patch.object(S, "STORE", self.store):
            self.assertEqual(S.odiado_em("Sabão REX 1 kg")["nome"], "Rex")
            self.assertEqual(S.odiado_em("areia  mimi fina")["nome"], "Areia Mimi")
            self.assertIsNone(S.odiado_em("Rexona"), "palavras inteiras")
            self.assertIsNone(S.odiado_em(None))
            self.assertIn("Nunca sugira nas alternativas: a marca Rex; o produto Areia Mimi (pó).", S.par_prompt(self.sab))
            alts = S.par_clean({"alternativas": [{"nome": "Pilhas Rex"}, {"nome": "Pilhas Davi", "porque": "duram"}]})["alternativas"]
            self.assertEqual([a["nome"] for a in alts], ["Pilhas Davi"])
        self.assertEqual(S.odiado_txt({"tipo": "marca", "nome": "Rex"}), "a marca Rex")

    def test_rotas_e_integracao(self):
        h = mock.Mock()
        h.read_body.return_value = {"tipo": "marca", "nome": "Rex", "porque": "cheiro forte"}
        h.user.return_value = "Ana"
        with mock.patch.object(S, "STORE", self.store):
            S.r_odiado_add(h, {})
            o = h.send_json.call_args[0][0]["odiado"]
            S.r_integracao_consumiveis(h, {})
            self.assertEqual(h.send_json.call_args[0][0]["odiados"], [{"tipo": "marca", "nome": "Rex", "porque": "cheiro forte"}])
            self.store.settings["consumiveis"] = False
            S.r_integracao_consumiveis(h, {})
            self.assertNotIn("odiados", h.send_json.call_args[0][0], "desligados, nada vai")
            S.r_odiado_del(h, o["id"], {})
        out = h.send_json.call_args[0][0]
        self.assertEqual((out["odiado"]["id"], out["rev"]), (o["id"], self.store.data["rev"]))
        self.assertTrue(any(m == "DELETE" and "odiados" in p.pattern for m, p, _ in S.ROUTES))

    def test_ferramentas(self):
        txt = self.chamar("odiar_marca", {"nome": "Rex", "por_que": "cheiro forte"})
        self.assertEqual(txt, "A marca Rex está nos odiados (por quê: cheiro forte): o EconomIA não sugere mais.")
        self.assertIn("Se a pessoa disser por quê", self.chamar("odiar_marca", {"nome": "Areia Mimi", "tipo": "produto"}))
        self.chamar("gosto_consumivel", {"id": self.sab["id"], "gosto": "amei", "por_que": "macio"})
        self.chamar("gosto_consumivel", {"id": self.pilha["id"], "gosto": "odiei"})
        tudo = json.loads(self.chamar("amados_e_odiados", {}))
        self.assertEqual([(a["nome"], a["por_que"]) for a in tudo["amados"]], [("Sabonete Aurora", "macio")])
        self.assertEqual([a["nome"] for a in tudo["odiados"]], ["Pilhas Rex"])
        self.assertEqual([(m["tipo"], m["nome"]) for m in tudo["marcas_e_produtos_odiados"]], [("marca", "Rex"), ("produto", "Areia Mimi")])
        self.assertEqual(self.chamar("odiar_marca", {"nome": "rex", "tirar": True}), "Rex saiu dos odiados: o EconomIA pode sugerir de novo.")
        mimi = self.store.odiados()[0]
        self.assertIn("Areia Mimi saiu", self.chamar("odiar_marca", {"id": mimi["id"], "tirar": True}))
        for args, parte in (({"nome": "Rex", "tirar": True}, "nenhum"), ({"nome": " "}, "nome"), ({"nome": "X", "tipo": "loja"}, "tipo")):
            with self.assertRaises(F.ErroFerramenta) as cm:
                self.chamar("odiar_marca", args)
            self.assertIn(parte, str(cm.exception))
        self.store.settings["consumiveis"] = False
        for nome, args in (("odiar_marca", {"nome": "Rex"}), ("amados_e_odiados", {})):
            with self.assertRaises(F.ErroFerramenta) as cm:
                self.chamar(nome, args)
            self.assertIn("desligados", str(cm.exception))

    def test_a_ia_da_conversa_sabe(self):
        self.store.add_odiado({"tipo": "marca", "nome": "Rex"}, "Ana")
        with mock.patch.object(S, "STORE", self.store):
            ctx = S.chat_context({})
        self.assertIn("nunca sugira nem recomende nenhum deles): a marca Rex.", ctx)
