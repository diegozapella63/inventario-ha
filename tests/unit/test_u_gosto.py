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
        self.store.add_odiado({"tipo": "produto", "nome": "Leite Vaca Feliz 1 L"}, "EconomIA", "amados")
        with mock.patch.object(S, "STORE", self.store):
            ctx = S.chat_context({})
        self.assertIn("nunca sugira nem recomende nenhum deles): a marca Rex.", ctx)
        self.assertIn("Marcas e produtos amados (fora do inventário): o produto Leite Vaca Feliz 1 L.", ctx)


class DeFora(Base):
    """1.179.3 (o dono, no Escolher a marca do EconomIA 1.110.0: "Sim", marcar ali o amado e o odiado): o POST
    /api/integracao/gostos. O consumível com o nome recebe o Amei ou o Odiei; senão, a marca ou o produto vai para os amados
    ou os odiados daqui, e sai da outra lista. Marcas inventadas (Vaca Feliz, Campo Verde)."""
    LEITE = "Leite Integral Vaca Feliz 1 L"

    def test_amar_odiar_repetir_e_tirar_um_produto_de_fora(self):
        r = self.store.gosto_de_fora({"nome": f"  {self.LEITE} ", "gosto": "amei"}, "EconomIA")
        self.assertEqual(r, {"nome": self.LEITE, "tipo": "produto", "gosto": "amei", "antes": {"gosto": ""}, "mudou": True})
        a = self.store.amados()[0]
        self.assertEqual((a["tipo"], a["nome"], a["by"]), ("produto", self.LEITE, "EconomIA"))
        self.assertTrue(a["id"].startswith("am-") and a["at"])
        self.assertEqual(self.store.public()["amados"], [a])
        # o mesmo de novo (sem acento nem maiúscula): nada muda, nem a revisão
        rev = self.store.data["rev"]
        r = self.store.gosto_de_fora({"nome": self.LEITE.upper(), "gosto": "amei"}, "EconomIA")
        self.assertEqual((r["mudou"], r["antes"]["gosto"], r["antes"]["by"]), (False, "amei", "EconomIA"))
        self.assertEqual((self.store.data["rev"], self.store.amados()), (rev, [a]))
        # odiar: sai dos amados e entra nos odiados
        r = self.store.gosto_de_fora({"nome": self.LEITE, "gosto": "odiei"}, "EconomIA")
        self.assertEqual((r["antes"]["gosto"], r["mudou"]), ("amei", True))
        self.assertEqual(([x["nome"] for x in self.store.odiados()], self.store.amados()), ([self.LEITE], []))
        self.assertNotIn("amados", self.store.data, "sem nenhum, a chave sai")
        # tirar: sai de tudo; o Desfazer volta com o quando e o quem de antes
        o = self.store.odiados()[0]
        r = self.store.gosto_de_fora({"nome": self.LEITE, "gosto": ""}, "EconomIA")
        self.assertEqual((r["antes"], self.store.odiados()), ({"gosto": "odiei", "at": o["at"], "by": "EconomIA"}, []))
        self.store.gosto_de_fora({"nome": self.LEITE, "gosto": "odiei", "at": "2026-01-02T03:04:05", "by": "Ana", "porque": "azedo"}, "EconomIA")
        o = self.store.odiados()[0]
        self.assertEqual((o["at"], o["by"], o["por"]), ("2026-01-02T03:04:05", "Ana", "azedo"))
        # tirar o que não está marcado: nada muda
        self.assertFalse(self.store.gosto_de_fora({"nome": "Leite Campo Verde", "gosto": ""}, "EconomIA")["mudou"])
        # a marca é outra coisa que o produto com o mesmo nome
        self.store.gosto_de_fora({"nome": "Campo Verde", "tipo": "marca", "gosto": "odiei"}, "EconomIA")
        self.assertEqual(sorted((x["tipo"], x["nome"]) for x in self.store.odiados()), [("marca", "Campo Verde"), ("produto", self.LEITE)])

    def test_o_consumivel_recebe_o_gosto_dele(self):
        self.store.add_odiado({"tipo": "produto", "nome": "Sabonete Aurora"}, "Ana", "amados")  # um de antes, com o mesmo nome
        r = self.store.gosto_de_fora({"nome": "sabonete aurora", "gosto": "amei"}, "EconomIA")
        self.assertEqual((r["antes"]["gosto"], r["mudou"]), ("amei", True), "o de antes vinha da lista")
        g = self.store.item(self.sab["id"])["gosto"]
        self.assertEqual((g["v"], g["by"]), ("amei", "EconomIA"))
        self.assertEqual(self.store.amados(), [], "o consumível manda: a lista não repete")
        self.store.set_gosto(self.sab["id"], {"gosto": "amei", "porque": "macio"}, "Ana")
        r = self.store.gosto_de_fora({"nome": "Sabonete Aurora", "gosto": ""}, "EconomIA")
        self.assertEqual((r["antes"]["gosto"], r["antes"]["porque"]), ("amei", "macio"))
        self.assertNotIn("gosto", self.store.item(self.sab["id"]))
        # o Desfazer devolve o porquê
        self.store.gosto_de_fora({"nome": "Sabonete Aurora", "gosto": "amei", "porque": "macio"}, "EconomIA")
        self.assertEqual(self.store.item(self.sab["id"])["gosto"]["por"], "macio")
        self.assertFalse(self.store.gosto_de_fora({"nome": "Creme Mimi", "gosto": ""}, "EconomIA")["mudou"], "sem gosto, nada a tirar")

    def test_erros(self):
        for body, parte in (({"nome": "X", "gosto": "talvez"}, "gosto vale"), ({"nome": "X", "gosto": "amei", "tipo": "loja"}, "tipo vale"),
                            ({"nome": " ", "gosto": "amei"}, "nome"), ({"gosto": "amei"}, "nome"), ("x", "Mande")):
            with self.assertRaises(S.ApiError) as cm:
                self.store.gosto_de_fora(body, "EconomIA")
            self.assertEqual(cm.exception.status, 400)
            self.assertIn(parte, str(cm.exception))

    def test_a_rota_e_o_que_vai_ao_economia(self):
        h = mock.Mock()
        h.read_body.return_value = {"nome": self.LEITE, "gosto": "amei"}
        with mock.patch.object(S, "STORE", self.store):
            S.r_integracao_gostos(h, {})
            out = h.send_json.call_args[0][0]
            self.assertEqual((out["gosto"], out["mudou"], out["versao"]), ("amei", True, S.VERSION))
            S.r_integracao_consumiveis(h, {})
            self.assertEqual(h.send_json.call_args[0][0]["amados"], [{"tipo": "produto", "nome": self.LEITE}])
            self.store.settings["consumiveis"] = False
            with self.assertRaises(S.ApiError) as cm:
                S.r_integracao_gostos(h, {})
            self.assertEqual(cm.exception.status, 409)
            S.r_integracao_consumiveis(h, {})
            self.assertNotIn("amados", h.send_json.call_args[0][0], "desligados, nada vai")
        self.assertTrue(any(m == "POST" and p.pattern == r"/api/integracao/gostos" for m, p, _ in S.ROUTES))

    def test_tirar_dos_amados_pela_tela_e_o_desfazer(self):
        self.store.gosto_de_fora({"nome": self.LEITE, "gosto": "amei"}, "EconomIA")
        a = self.store.amados()[0]
        h = mock.Mock()
        h.user.return_value = "Ana"
        with mock.patch.object(S, "STORE", self.store):
            S.r_amado_del(h, a["id"], {})
            self.assertEqual(h.send_json.call_args[0][0]["amado"]["id"], a["id"])
            with self.assertRaises(S.ApiError) as cm:
                S.r_amado_del(h, a["id"], {})
            self.assertIn("amados", str(cm.exception))
            h.read_body.return_value = {**a, "porque": ""}
            S.r_amado_add(h, {})
        v = h.send_json.call_args[0][0]["amado"]
        self.assertEqual((v["id"], v["at"], v["by"]), (a["id"], a["at"], "EconomIA"), "o Desfazer volta igual")
        self.assertTrue(any(m == "DELETE" and "amados" in p.pattern for m, p, _ in S.ROUTES))

    def test_amar_pela_tela(self):
        # 1.186.0 (o dono: "lá em cima deve aparecer adicionar amados igual aparece no adicionar odiados"): o Amar marca ou
        # produto manda só {tipo, nome, porque}: o servidor põe o id, o quando e o quem (a pessoa da tela)
        h = mock.Mock()
        h.user.return_value = "Ana"
        with mock.patch.object(S, "STORE", self.store):
            h.read_body.return_value = {"tipo": "marca", "nome": "  Aurora ", "porque": "rende  muito"}
            S.r_amado_add(h, {})
            a = h.send_json.call_args[0][0]["amado"]
            self.assertEqual((a["tipo"], a["nome"], a["por"], a["by"]), ("marca", "Aurora", "rende muito", "Ana"))
            self.assertTrue(a["id"].startswith("am-") and a["at"])
            self.assertEqual(h.send_json.call_args[0][0]["rev"], self.store.data["rev"])
            # o nome vazio é recusado; o mesmo tipo e nome não repete (só troca o porquê), como nos odiados
            for vazio in ("", "   "):
                h.read_body.return_value = {"tipo": "marca", "nome": vazio}
                with self.assertRaises(S.ApiError) as cm:
                    S.r_amado_add(h, {})
                self.assertEqual(cm.exception.status, 400)
                self.assertIn("nome", cm.exception.msg)
            h.user.return_value = "Beto"
            h.read_body.return_value = {"tipo": "marca", "nome": "AURORA", "porque": "cheiro bom"}
            S.r_amado_add(h, {})
            de_novo = h.send_json.call_args[0][0]["amado"]
            self.assertEqual((de_novo["id"], de_novo["por"], de_novo["by"]), (a["id"], "cheiro bom", "Ana"))
            h.read_body.return_value = {"tipo": "produto", "nome": "Aurora"}
            S.r_amado_add(h, {})
            self.assertEqual([(x["tipo"], x["nome"]) for x in self.store.amados()], [("marca", "Aurora"), ("produto", "Aurora")], "o produto com o mesmo nome é outro")
            # e vai ao EconomIA, para o Escolher a marca
            S.r_integracao_consumiveis(h, {})
            self.assertEqual(h.send_json.call_args[0][0]["amados"], [{"tipo": "marca", "nome": "Aurora", "porque": "cheiro bom"}, {"tipo": "produto", "nome": "Aurora"}])

    def test_limpos_ao_carregar_no_comecar_do_zero_e_na_ia(self):
        data = {"rooms": [], "items": [], "rev": 1, "amados": [{"id": "am-1", "tipo": "produto", "nome": "Leite"}, "x"]}
        self.assertEqual(self.store.check_inventory(data)["amados"], [{"id": "am-1", "tipo": "produto", "nome": "Leite"}])
        self.assertNotIn("amados", self.store.check_inventory({"rooms": [], "items": [], "rev": 1, "amados": ["x"]}))
        self.store.gosto_de_fora({"nome": self.LEITE, "gosto": "amei"}, "EconomIA")
        tudo = json.loads(self.chamar("amados_e_odiados", {}))
        self.assertEqual([(m["tipo"], m["nome"]) for m in tudo["marcas_e_produtos_amados"]], [("produto", self.LEITE)])
        h = mock.Mock()
        h.read_body.return_value = {"confirm": True}
        with mock.patch.object(S, "STORE", self.store):
            S.r_erase(h, {})
        self.assertEqual(self.store.amados(), [])


class Editar(Base):
    """1.215.0 (o dono: "faltou o botão editar para eu poider editar um produto amado ou odiado, colocar ao lado do exlcuir"): o
    lápis de Mais › Gostos muda o registro que já existe (o nome, o tipo, o porquê, a lista). Marcas inventadas."""

    def rota(self, metodo, caminho, corpo):
        """O que o servidor responde, pela tabela de rotas (o pedido da tela)."""
        fn, partes = next((f, p.fullmatch(caminho)) for m, p, f in S.ROUTES if m == metodo and p.fullmatch(caminho))
        h = mock.Mock()
        h.read_body.return_value = corpo
        h.user.return_value = "Beto"
        with mock.patch.object(S, "STORE", self.store):
            fn(h, *partes.groups(), {})
        return h.send_json.call_args[0][0]

    def test_muda_o_mesmo_registro_e_nada_duplica(self):
        a = self.store.add_odiado({"tipo": "produto", "nome": "Leite Vaca Feliz", "porque": "cremoso"}, "EconomIA", "amados")
        self.store.add_odiado({"tipo": "marca", "nome": "Rex"}, "Ana", "amados")
        out = self.rota("PUT", f"/api/amados/{a['id']}", {"nome": "  Leite  Vaca Feliz 1 L ", "tipo": "produto", "porque": "cremoso"})
        self.assertEqual(out["amado"], {**a, "nome": "Leite Vaca Feliz 1 L"}, "o id, o quando e o pelo EconomIA ficam")
        self.assertEqual(out["rev"], self.store.data["rev"])
        self.assertEqual([x["nome"] for x in self.store.amados()], ["Leite Vaca Feliz 1 L", "Rex"], "no mesmo lugar da lista")
        # o que não veio fica; o porquê vazio sai; o tipo troca
        self.assertEqual(self.store.edit_odiado(a["id"], {"tipo": "marca"}, "amados")["por"], "cremoso")
        self.assertEqual(self.store.edit_odiado(a["id"], {"porque": " "}, "amados"), {k: v for k, v in {**a, "tipo": "marca", "nome": "Leite Vaca Feliz 1 L"}.items() if k != "por"})
        # salvar sem mudar nada, ou só o acento e a maiúscula do próprio nome, não é um nome repetido
        self.assertEqual(self.store.edit_odiado(a["id"], {"nome": "LEITE VACA FELIZ 1 L"}, "amados")["nome"], "LEITE VACA FELIZ 1 L")

    def test_de_amei_para_odiei_muda_de_lista(self):
        a = self.store.add_odiado({"tipo": "marca", "nome": "Aurora", "porque": "rende"}, "EconomIA", "amados")
        out = self.rota("PUT", f"/api/amados/{a['id']}", {"lista": "odiados", "tipo": "marca", "nome": "Aurora", "porque": "mudou a fórmula"})
        self.assertEqual(out["odiado"], {**a, "por": "mudou a fórmula"})
        self.assertNotIn("amados", self.store.data, "sem nenhum, a chave sai")
        self.assertEqual([x["id"] for x in self.store.odiados()], [a["id"]])
        # o Desfazer é o mesmo pedido, com o de antes
        volta = self.rota("PUT", f"/api/odiados/{a['id']}", {"lista": "amados", "tipo": "marca", "nome": "Aurora", "porque": "rende"})
        self.assertEqual((volta["amado"], self.store.odiados()), (a, []))
        # um id que já é de outro na lista de destino ganha um novo
        self.store.data["odiados"] = [{"id": a["id"], "tipo": "produto", "nome": "Areia Mimi"}]
        foi = self.store.edit_odiado(a["id"], {"lista": "odiados"}, "amados")
        self.assertTrue(foi["id"].startswith("od-") and foi["id"] != a["id"])
        self.assertEqual([x["nome"] for x in self.store.odiados()], ["Areia Mimi", "Aurora"])

    def test_nome_repetido_diz_o_que_aconteceu_e_nada_muda(self):
        rex = self.store.add_odiado({"tipo": "marca", "nome": "Rex", "porque": "cheiro"}, "Ana")
        mimi = self.store.add_odiado({"tipo": "marca", "nome": "Mimi"}, "Ana")
        self.store.add_odiado({"tipo": "marca", "nome": "Aurora"}, "Ana", "amados")
        antes, rev = self.store.odiados(), self.store.data["rev"]
        self.assertApiError(409, self.store.edit_odiado, mimi["id"], {"nome": "REX"}, msg_part="Rex já está nos odiados.")
        self.assertApiError(409, self.store.edit_odiado, rex["id"], {"nome": "Aurora", "lista": "amados"}, msg_part="Aurora já está nos amados.")
        self.assertEqual((self.store.odiados(), self.store.data["rev"]), (antes, rev), "nem dois iguais, nem o porquê do outro perdido")
        # a marca e o produto com o mesmo nome são dois
        self.assertEqual(self.store.edit_odiado(mimi["id"], {"nome": "Rex", "tipo": "produto"})["tipo"], "produto")

    def test_erros(self):
        o = self.store.add_odiado({"tipo": "marca", "nome": "Rex"}, "Ana")
        self.assertApiError(404, self.store.edit_odiado, "od-nada", {"nome": "X"}, msg_part="Esta marca ou produto não está mais nos odiados.")
        self.assertApiError(404, self.store.edit_odiado, o["id"], {"nome": "X"}, "amados", msg_part="não está mais nos amados.")
        for corpo, parte in (("x", "Mande"), ({"lista": "talvez"}, "lista vale"), ({"tipo": "loja"}, "tipo vale"), ({"nome": " "}, "nome"),
                             ({"nome": "x" * 81}, "nome"), ({"porque": "x" * 301}, "por quê")):
            self.assertApiError(400, self.store.edit_odiado, o["id"], corpo, msg_part=parte)
        self.assertEqual(self.store.odiados(), [o])
        with mock.patch.object(S, "MAX_ODIADOS", 1):
            self.store.add_odiado({"tipo": "marca", "nome": "Mimi"}, "Ana", "amados")
            self.assertApiError(409, self.store.edit_odiado, o["id"], {"lista": "amados"}, msg_part="tire algum antes")
            self.assertEqual(self.store.edit_odiado(o["id"], {"nome": "Rexona"})["nome"], "Rexona", "na mesma lista, o limite não conta")

    def test_o_economia_e_a_ia_leem_o_nome_novo(self):
        o = self.store.add_odiado({"tipo": "marca", "nome": "Rexx"}, "Ana")
        self.rota("PUT", f"/api/odiados/{o['id']}", {"nome": "Rex", "porque": "cheiro forte"})
        h = mock.Mock()
        with mock.patch.object(S, "STORE", self.store):
            S.r_integracao_consumiveis(h, {})
            self.assertEqual(h.send_json.call_args[0][0]["odiados"], [{"tipo": "marca", "nome": "Rex", "porque": "cheiro forte"}])
            self.assertEqual(S.odiado_em("Sabão Rex 1 kg")["nome"], "Rex")
            self.assertIsNone(S.odiado_em("Sabão Rexx 1 kg"))
        self.assertEqual([m["nome"] for m in json.loads(self.chamar("amados_e_odiados", {}))["marcas_e_produtos_odiados"]], ["Rex"])
