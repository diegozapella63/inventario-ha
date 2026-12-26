"""1.225.0, IN-R44: Conferir um cômodo: as contas (conferencia.py), o Store e a ferramenta do CorrerIA. A casa de teste (inventada)."""
import copy
import json
from unittest import mock

from _boot import UnitBase, helpers, server as S

import conferencia as C
import ferramentas as F

ANA = {"id": "person.ana", "nome": "Ana"}
D1, D2, D3 = ("2026-11-04T10:00:00-03:00", "2026-11-05T18:30:00-03:00", "2026-12-25T09:00:00-03:00")
IDS = ["a", "b", "c", "d"]


class AsContas(UnitBase):
    def test_quem_se_confere(self):
        itens = [{"id": "a", "room": "sala"}, {"id": "b", "room": "cozinha"}, {"id": "c", "room": "sala", "lentTo": "Beto"},
                 {"id": "d", "room": "sala", "archived": "2026-01-01"}, {"id": "e", "room": "sala", "lentTo": ""}]
        self.assertEqual(C.do_comodo(itens, "sala"), ["a", "e"], "o emprestado está com outra pessoa: fica de fora")

    def test_a_primeira_marca_comeca(self):
        conf = C.marca(None, IDS, {"a": "aqui"}, D1)
        self.assertEqual(conf, {"desde": D1, "aqui": ["a"], "nao": []})
        self.assertEqual(C.estado(conf, IDS), {"andando": True, "conferido_em": "", "total": 4, "aqui": ["a"], "nao": [], "falta": ["b", "c", "d"]})
        self.assertEqual(C.marca(conf, IDS, {"b": "nao"}, D2)["desde"], D1, "começou na primeira")

    def test_o_botao_que_poe_tambem_tira(self):
        conf = C.marca(None, IDS, {"a": "aqui", "b": "nao"}, D1)
        conf = C.marca(conf, IDS, {"a": "nao"}, D1)
        self.assertEqual((conf["aqui"], conf["nao"]), ([], ["b", "a"]), "trocou de lado")
        conf = C.marca(conf, IDS, {"a": "", "b": ""}, D1)
        self.assertEqual((conf["aqui"], conf["nao"]), ([], []))
        self.assertFalse(C.estado(conf, IDS)["andando"], "sem marca nenhuma, não está conferindo")

    def test_o_que_saiu_no_meio_nao_conta(self):
        conf = C.marca(None, IDS, {"a": "aqui", "b": "nao"}, D1)
        e = C.estado(conf, ["b", "c", "novo"])
        self.assertEqual((e["total"], e["aqui"], e["nao"], e["falta"]), (3, [], ["b"], ["c", "novo"]))
        self.assertEqual(C.estado(conf, IDS)["aqui"], ["a"], "voltou: a marca também")
        self.assertEqual(C.marca(conf, ["b", "c"], {"a": "aqui", "c": "aqui"}, D1)["aqui"], ["a", "c"], "a marca de um que saiu não derruba as outras")
        with self.assertRaisesRegex(ValueError, "Este item não está mais neste cômodo."):
            C.marca(conf, ["b", "c"], {"a": "nao"}, D1)

    def test_terminar(self):
        conf = C.marca(None, IDS, {"a": "aqui", "b": "nao"}, D1)
        with self.assertRaisesRegex(ValueError, "^Faltam 2 itens para conferir.$"):
            C.termina(conf, IDS, D2)
        with self.assertRaisesRegex(ValueError, "^Falta 1 item para conferir.$"):
            C.termina(conf, IDS[:3], D2, "talvez")
        self.assertEqual(C.termina(conf, IDS, D2, "aqui"), {"fim": D2, "n": 3, "nao": ["b"]})
        self.assertEqual(C.termina(conf, IDS, D2, "nao"), {"fim": D2, "n": 1, "nao": ["b", "c", "d"]})
        cheia = C.marca(conf, IDS, {"c": "aqui", "d": "aqui"}, D1)
        fim = C.termina(cheia, IDS, D2)
        self.assertEqual(fim, {"fim": D2, "n": 3, "nao": ["b"]}, "tudo marcado: sem precisar do resto")
        self.assertIs(C.termina(fim, IDS, D3, "nao"), fim, "outro aparelho já terminou: fica como está")
        self.assertEqual(C.termina(None, IDS, D1, "aqui"), {"fim": D1, "n": 4, "nao": []}, "tudo no lugar, sem marcar um por um")
        self.assertEqual(C.estado(fim, IDS), {"andando": False, "conferido_em": D2, "total": 4, "aqui": [], "nao": ["b"], "falta": []})

    def test_depois_de_terminar(self):
        fim = {"fim": D2, "n": 2, "nao": ["b", "c"]}
        self.assertEqual(C.marca(fim, IDS, {"b": "aqui"}, D3), {"fim": D2, "n": 3, "nao": ["c"]}, "o Achei")
        self.assertEqual(C.marca({"fim": D2, "n": 3, "nao": ["c"]}, IDS, {"b": "nao"}, D3), {"fim": D2, "n": 2, "nao": ["c", "b"]}, "e o Desfazer dele")
        self.assertEqual(C.marca(fim, IDS, {"a": "aqui", "b": "nao"}, D3), fim, "já estava assim")
        self.assertEqual(C.marca({"fim": D2, "n": 0, "nao": []}, IDS, {"b": "nao"}, D3)["n"], 0)
        with self.assertRaisesRegex(ValueError, "já terminou"):
            C.marca(fim, IDS, {"b": ""}, D3)
        self.assertEqual(C.marca({"fim": D2, "n": 4, "nao": []}, IDS, {"a": "", "b": "nao", "c": "nao"}, D3), {"fim": D2, "n": 2, "nao": ["b", "c"]},
                         "as marcas feitas sem conexão: a que a pessoa tirou não derruba as outras")

    def test_outra_guarda_a_data_da_ultima(self):
        nova = C.nova({"fim": D2, "n": 2, "nao": ["b"]}, D3)
        self.assertEqual(nova, {"desde": D3, "aqui": [], "nao": [], "antes": D2})
        self.assertEqual(C.estado(nova, IDS)["conferido_em"], D2, "até a nova terminar, vale a última")
        self.assertEqual(C.nova(nova, D3)["antes"], D2)
        self.assertEqual(C.nova(None, D1), {"desde": D1, "aqui": [], "nao": []})
        self.assertEqual(C.termina(C.marca(nova, IDS, {"a": "aqui"}, D3), IDS, D3, "aqui"), {"fim": D3, "n": 4, "nao": []})

    def test_as_marcas_que_nao_valem(self):
        for ruim in (None, {}, [], "a", {"a": "sim"}, {"a": None}, {"a": ["aqui"]}, {"a": "aqui", "b": 1}):
            with self.subTest(ruim=ruim), self.assertRaisesRegex(ValueError, "Marque os itens com Está aqui ou Não achei."):
                C.marca(None, IDS, ruim, D1)

    def test_o_que_vem_de_um_arquivo(self):
        for ruim in (None, "x", [], {}, {"desde": "ontem"}, {"fim": 3}, {"aqui": ["a"]}, {"fim": "2026-11-05<script>"}):
            self.assertIsNone(C.limpa(ruim), ruim)
        self.assertEqual(C.limpa({"desde": D1, "aqui": ["a", "a", 3, ""], "nao": ["a", "b"], "antes": D2, "lixo": 1}),
                         {"desde": D1, "aqui": ["a"], "nao": ["b"], "antes": D2})
        self.assertEqual(C.limpa({"fim": "2026-11-05", "n": True, "nao": "b", "desde": D1}), {"fim": "2026-11-05", "n": 0, "nao": []})
        for conf in ({"desde": D1, "aqui": ["a"], "nao": []}, {"fim": D2, "n": 3, "nao": ["b"]}):
            self.assertEqual(C.limpa(copy.deepcopy(conf)), conf, "o que o app grava volta igual")


class NoStore(UnitBase):
    def conferir(self, rid="varanda", **corpo):
        return self.store.conferir_room(rid, corpo)

    def erro(self, status, msg, rid="varanda", **corpo):
        with self.assertRaises(S.ApiError) as cm:
            self.conferir(rid, **corpo)
        self.assertEqual((cm.exception.status, cm.exception.msg), (status, msg))

    def test_marca_grava_e_continua_depois_de_reiniciar(self):
        with mock.patch.object(S, "now_iso", return_value=D1):
            room = self.conferir(marcas={"var-001": "aqui", "var-002": "nao"})
        self.assertEqual(room["conf"], {"desde": D1, "aqui": ["var-001"], "nao": ["var-002"]})
        S.STORE = S.Store()
        S.STORE.load()
        self.assertEqual(S.STORE.room("varanda")["conf"], room["conf"])
        with mock.patch.object(S, "now_iso", return_value=D2):
            room = S.STORE.conferir_room("varanda", {"marcas": {"var-003": "aqui"}, "terminar": True})
        self.assertEqual(room["conf"], {"fim": D2, "n": 2, "nao": ["var-002"]})

    def test_so_grava_quando_muda(self):
        rev = self.store.data["rev"]
        self.conferir(marcas={"var-001": "aqui"})
        self.assertEqual(self.store.data["rev"], rev + 1)
        self.conferir(marcas={"var-001": "aqui"})
        self.assertEqual(self.store.data["rev"], rev + 1, "o mesmo toque duas vezes")
        self.conferir()
        self.assertEqual(self.store.data["rev"], rev + 1, "sem nada para fazer")

    def test_duas_pessoas_no_conferir_de_novo(self):
        """A tela manda o fim da conferência que mostrava: a primeira marca de cada pessoa começa a nova uma vez só."""
        with mock.patch.object(S, "now_iso", return_value=D1):
            self.conferir(terminar=True, resto="aqui")
        with mock.patch.object(S, "now_iso", return_value=D2):
            self.assertEqual(self.conferir(de_novo=D1, marcas={"var-001": "nao"})["conf"], {"desde": D2, "aqui": [], "nao": ["var-001"], "antes": D1})
            self.assertEqual(self.conferir(de_novo=D1, marcas={"var-002": "aqui"})["conf"], {"desde": D2, "aqui": ["var-002"], "nao": ["var-001"], "antes": D1})
        with mock.patch.object(S, "now_iso", return_value=D3):
            self.assertEqual(self.conferir(de_novo=True, marcas={"var-003": "aqui"})["conf"], {"desde": D3, "aqui": ["var-003"], "nao": [], "antes": D1}, "o True, sempre")

    def test_o_editar_comodo_aberto_nao_perde_nada(self):
        antes = self.store.room("varanda").get("updatedAt")
        self.conferir(marcas={"var-001": "aqui"})
        self.assertEqual(self.store.room("varanda").get("updatedAt"), antes)
        r = self.store.update_room("varanda", {"name": "Varanda da frente", "_base": antes})
        self.assertEqual(r["conf"]["aqui"], ["var-001"], "e mudar o nome não apaga a conferência")

    def test_o_que_nao_da(self):
        self.erro(404, "Este cômodo não existe mais.", "nao-ha", marcas={"var-001": "aqui"})
        self.erro(409, "Este item não está mais neste cômodo.", marcas={"sal-001": "aqui"})
        self.erro(409, "Marque os itens com Está aqui ou Não achei.", marcas="var-001")
        self.erro(409, "Faltam 3 itens para conferir.", terminar=True)
        self.assertNotIn("conf", self.store.room("varanda"), "um pedido recusado não muda nada")
        vazio = self.store.create_room({"name": "Sótão"})
        self.erro(409, "Este cômodo não tem itens para conferir.", vazio["id"], terminar=True, resto="aqui")
        self.store.settings["bens"] = True
        self.erro(404, "Este cômodo não existe mais.", self.store.create_room({"kind": "bens"})["id"], marcas={})

    def test_o_emprestado_fica_de_fora(self):
        self.store.update_item("var-002", {"lentTo": "Beto"}, "Ana")
        with mock.patch.object(S, "now_iso", return_value=D1):
            self.assertEqual(self.conferir(terminar=True, resto="aqui")["conf"], {"fim": D1, "n": 2, "nao": []})

    def test_o_restaurar_so_traz_o_que_o_app_grava(self):
        d = helpers.fixture_data()
        d["rooms"][0]["conf"] = {"fim": D2, "n": 2, "nao": ["sal-001"], "lixo": "x"}
        d["rooms"][1]["conf"] = "estragada"
        S.Store.check_inventory(d)
        self.assertEqual(d["rooms"][0]["conf"], {"fim": D2, "n": 2, "nao": ["sal-001"]})
        self.assertNotIn("conf", d["rooms"][1])


class NoCorreria(UnitBase):
    def usa(self, **a):
        return json.loads(F.chamar(S, "conferir_comodo", a, ANA, "Claude"))

    def erro(self, msg, **a):
        with self.assertRaises(F.ErroFerramenta) as cm:
            F.chamar(S, "conferir_comodo", a, ANA, "Claude")
        self.assertEqual(str(cm.exception), msg)

    def test_marca_para_e_continua(self):
        with mock.patch.object(S, "now_iso", return_value=D1):
            r = self.usa(comodo="Varanda")
            self.assertEqual((r["comodo"], r["itens"], r["nao_achou"], [x["codigo"] for x in r["faltam"]]), ("Varanda", 3, [], ["VAR-001", "VAR-002", "VAR-003"]))
            self.assertNotIn("conf", self.store.room("varanda"), "ver não começa nada")
            r = self.usa(comodo="varanda", aqui=["VAR-001"], nao_achei=["var-002"])
            self.assertEqual((r["conferindo"], [x["id"] for x in r["nao_achou"]], [x["id"] for x in r["faltam"]]), ("2 de 3", ["var-002"], ["var-003"]))
            self.assertEqual(self.usa(comodo="varanda", sem_marca=["var-002"])["conferindo"], "1 de 3")
        with mock.patch.object(S, "now_iso", return_value=D2):
            r = self.usa(comodo="varanda", terminar=True, o_resto="nao_achei")
        self.assertEqual((r["conferido_em"], len(r["nao_achou"]), r["faltam"], "conferindo" in r), ("2026-11-05", 2, [], False))
        self.assertEqual(self.store.room("varanda")["conf"], {"fim": D2, "n": 1, "nao": ["var-002", "var-003"]})
        self.assertEqual([x["nome"] for x in self.usa(comodo="varanda", aqui=["var-003"])["nao_achou"]], [self.store.item("var-002")["name"]], "achou depois")
        with mock.patch.object(S, "now_iso", return_value=D3):
            r = self.usa(comodo="varanda", de_novo=True, terminar=True, o_resto="aqui")
        self.assertEqual((r["conferido_em"], r["nao_achou"]), ("2026-12-25", []))

    def test_num_comodo_ja_conferido(self):
        """Sem o de_novo, a conferência de hoje não aconteceria e a resposta diria que sim, com a data da de antes."""
        with mock.patch.object(S, "now_iso", return_value=D1):
            self.usa(comodo="Varanda", nao_achei=["var-002"], terminar=True, o_resto="aqui")
        antes = copy.deepcopy(self.store.room("varanda")["conf"])
        msg = "A última conferência deste cômodo terminou em 04/11/2026. Para conferir outra vez, mande de_novo na primeira chamada. Se a pessoa achou um item que faltava, mande só ele, em aqui."
        for a in ({"terminar": True, "o_resto": "aqui"}, {"aqui": ["var-001"]}, {"nao_achei": ["var-003"]}, {"sem_marca": ["var-002"]}, {"aqui": ["var-002", "var-001"]}):
            with self.subTest(a=a):
                self.erro(msg, comodo="Varanda", **a)
        self.assertEqual(self.store.room("varanda")["conf"], antes)
        with mock.patch.object(S, "now_iso", return_value=D1):  # no mesmo dia, a pessoa ainda corrige: «a bicicleta também não está»
            self.erro(msg, comodo="Varanda", terminar=True, o_resto="aqui")
            r = self.usa(comodo="Varanda", nao_achei=["var-003"])
        self.assertEqual((r["conferido_em"], [x["id"] if isinstance(x, dict) else x for x in r["nao_achou"]], self.store.room("varanda")["conf"]["n"]), ("2026-11-04", ["var-002", "var-003"], antes["n"] - 1))
        with mock.patch.object(S, "now_iso", return_value=D2):
            r = self.usa(comodo="Varanda", de_novo=True, terminar=True, o_resto="aqui")
        self.assertEqual((r["conferido_em"], r["nao_achou"]), ("2026-11-05", []))

    def test_o_resumo_diz_quando_foi(self):
        comodo = lambda: next(c for c in json.loads(F.chamar(S, "resumo", {}, ANA, "Claude"))["comodos"] if c["id"] == "varanda")  # noqa: E731
        self.assertFalse(comodo().keys() & {"conferido_em", "conferindo", "nao_achou"}, "nunca conferido: nada")
        with mock.patch.object(S, "now_iso", return_value=D1):
            self.store.conferir_room("varanda", {"marcas": {"var-002": "nao"}, "terminar": True, "resto": "aqui"})
        self.assertEqual({k: comodo().get(k) for k in ("conferido_em", "conferindo", "nao_achou")}, {"conferido_em": "2026-11-04", "conferindo": None, "nao_achou": 1})
        self.store.conferir_room("varanda", {"de_novo": True, "marcas": {"var-001": "aqui"}})
        self.assertEqual({k: comodo().get(k) for k in ("conferido_em", "conferindo", "nao_achou")}, {"conferido_em": "2026-11-04", "conferindo": "1 de 3", "nao_achou": None})

    def test_o_que_nao_da(self):
        self.erro("Mesa bistrô com 2 cadeiras não está em Sala de estar: está em Varanda.", comodo="Sala de estar", aqui=["var-001"])
        self.erro("Mesa bistrô com 2 cadeiras veio duas vezes: mande cada item numa lista só.", comodo="Varanda", aqui=["var-001"], nao_achei=["VAR-001"])
        self.erro("aqui: uma lista de ids.", comodo="Varanda", aqui="var-001")
        self.erro("Faltam 3 itens para conferir.", comodo="Varanda", terminar=True)
        self.store.update_item("var-002", {"lentTo": "Beto"}, "Ana")
        self.erro("Bicicleta aro 29 está emprestado: não entra na conferência.", comodo="Varanda", nao_achei=["var-002"])
        self.store.settings["bens"] = True
        self.store.create_room({"kind": "bens"})
        self.erro("Só os cômodos da casa se conferem: Bens e Consumíveis não.", comodo="Bens")
        self.store.settings["itens"] = False
        self.assertNotIn("conferir_comodo", [f["nome"] for f in F.lista(S)])
