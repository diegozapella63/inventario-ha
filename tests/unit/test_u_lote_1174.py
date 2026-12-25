"""1.174.0: no Selecionar, o Tirar da venda (Vendas) e o Arquivar (Consumíveis) de uma vez (o dono: "na seleção em massa de
consumiveis e vendas, ter o recurso do caso vendas de tirar do vendas em lote e de consumiveis, arquivar em lote"), pelo
update_items (o POST api/items/bulk), com o Desfazer; a ferramenta arquivar_consumivel com ids; a tarefa da CronologIA que
abre o Editar de lá (o dono: "ele poderia abrir o editar lá do cronologia quando é isso aqui, tanto no resolvia quanto no
inventaria"); e as cores da janela da categoria na largura do campo (o dono: "as cores podem se adequar ao tamanho da tela
para não ficar esse espaço vazio"). O app.js e o style.css lidos como texto. Itens inventados."""
import os

from _boot import UnitBase, server as S

import ferramentas as F

ANA = {"id": "person.ana", "nome": "Ana"}
WEB = os.path.join(os.path.dirname(__file__), "..", "..", "inventario", "app", "web")


def ler(nome):
    with open(os.path.join(WEB, nome), encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n")


class Lote(UnitBase):
    def setUp(self):
        super().setUp()
        self.store.settings["consumiveis"] = True
        area = self.store.create_room({"kind": "consumiveis"})
        self.sab, self.pilha, self.vela = self.store.create_items([
            {"room": area["id"], "name": "Sabonete Aurora", "dur": 30}, {"room": area["id"], "name": "Pilhas Rex"},
            {"room": area["id"], "name": "Vela Mimi"}], "Ana")
        self.casa = [i for i in self.store.data["items"] if not self.store.is_cons(i["room"])][:2]

    def item(self, iid):
        return self.store.item(iid)

    def test_arquivar_varios_e_voltar(self):
        self.store.archive_item(self.vela["id"], True, "Ana")
        quando = self.item(self.vela["id"])["archived"]
        out = self.store.update_items([{"id": i["id"], "archived": True} for i in (self.sab, self.pilha, self.vela, self.casa[0])], "Beto")
        self.assertEqual(len(out), 4)
        self.assertTrue(self.item(self.sab["id"])["archived"] and self.item(self.pilha["id"])["archived"])
        self.assertEqual(self.item(self.vela["id"])["archived"], quando, "o que já estava fica com a data de antes")
        self.assertNotIn("archived", self.item(self.casa[0]["id"]), "só um consumível vai para os arquivados")
        self.assertEqual(self.item(self.sab["id"])["updatedBy"], "Beto")
        self.item(self.sab["id"])["replacedBy"] = self.pilha["id"]
        self.store.update_items([{"id": self.sab["id"], "archived": False}, {"id": self.pilha["id"], "archived": False}], "Ana")
        self.assertNotIn("archived", self.item(self.sab["id"]))
        self.assertNotIn("replacedBy", self.item(self.sab["id"]), "voltar a usar tira o substituído por, como o archive_item")
        _rooms, items = S.visible_data()
        self.assertNotIn(self.vela["id"], {i["id"] for i in items}, "o arquivado fica de fora")

    def test_tirar_da_venda_varios_e_o_desfazer_com_o_desde_quando(self):
        a, b = self.casa
        self.store.update_items([{"id": a["id"], "sale": {"price": "120", "note": "Na caixa"}}, {"id": b["id"], "sale": True}], "Ana")
        antes = {i: dict(self.item(i)["sale"]) for i in (a["id"], b["id"])}
        self.item(a["id"])["sale"]["at"] = antes[a["id"]]["at"] = "2026-11-01T10:00:00-03:00"
        self.store.update_items([{"id": a["id"], "sale": False}, {"id": b["id"], "sale": False}, {"id": self.sab["id"], "sale": False}], "Ana")
        self.assertNotIn("sale", self.item(a["id"]))
        self.assertNotIn("sale", self.item(b["id"]))
        # o Desfazer: o À venda de antes, com o preço, a observação e o desde quando
        self.store.update_items([{"id": a["id"], "sale": antes[a["id"]]}, {"id": b["id"], "sale": antes[b["id"]]}], "Ana")
        self.assertEqual(self.item(a["id"])["sale"], {"at": "2026-11-01T10:00:00-03:00", "price": 120, "note": "Na caixa"})
        self.assertEqual(self.item(b["id"])["sale"]["at"], antes[b["id"]]["at"])
        self.assertNotEqual(S.clean_sale({"at": "ontem"})["at"], "ontem", "um desde quando que não é data fica o de agora")

    def test_a_ferramenta_arquiva_varios(self):
        chamar = lambda a: F.chamar(S, "arquivar_consumivel", a, ANA, "CorrerIA")
        self.store.archive_item(self.vela["id"], True, "Ana")
        txt = chamar({"ids": [self.sab["id"], self.pilha["id"], self.vela["id"], self.sab["id"]]})
        self.assertIn("Foram para os arquivados: Sabonete Aurora, Pilhas Rex", txt)
        self.assertIn("Já estavam nos arquivados: Vela Mimi.", txt)
        self.assertTrue(all(self.item(i["id"]).get("archived") for i in (self.sab, self.pilha)))
        self.assertEqual(self.item(self.sab["id"])["updatedBy"], "Ana")
        txt = chamar({"ids": [self.sab["id"], self.vela["id"]], "voltar_a_usar": True})
        self.assertEqual(txt, "Voltaram a ser usados: Sabonete Aurora, Vela Mimi.")
        self.assertEqual(chamar({"ids": [self.sab["id"]], "voltar_a_usar": True}), "Já estavam em uso: Sabonete Aurora.")
        for ruim in ([], "x"):
            with self.assertRaises(F.ErroFerramenta) as cm:
                chamar({"ids": ruim})
            self.assertIn("ids: uma lista", str(cm.exception))
        with self.assertRaises(F.ErroFerramenta) as cm:
            chamar({"ids": [self.casa[0]["id"]]})
        self.assertIn("não é um consumível", str(cm.exception))
        self.assertIn("ids", next(t for t in F.FERRAMENTAS if t["nome"] == "arquivar_consumivel")["entrada"]["properties"])


class Tela(UnitBase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.js, cls.css = ler("app.js"), ler("style.css")

    def test_os_botoes_do_selecionar(self):
        # 1.224.0: a barra é uma só (selBarra): o botão da tela, o Juntar, quando dá, e o Alterar
        self.assertIn('selBarra(ns, plural(ns, "item", "itens"), "sel-tirar-venda", "close", "Tirar da venda")', self.js, "Vendas: o Tirar da venda ao lado do Alterar")
        self.assertIn('selBarra(n, plural(n, "consumível", "consumíveis"), "sel-arquivar", "archive", "Arquivar")', self.js, "Consumíveis: o Arquivar ao lado do Alterar")
        barra = self.js[self.js.index("function selBarra("):][:900]
        self.assertLess(barra.index('data-act="${act}"'), barra.index('data-act="sel-juntar"'))
        self.assertLess(barra.index('data-act="sel-juntar"'), barra.index('class="btn primary" data-act="sel-change"'))
        self.assertIn('case "sel-tirar-venda": if (SEL && SEL.size) tirarDaVendaLote(', self.js)
        self.assertIn('case "sel-arquivar": if (SEL && SEL.size) arquivarLote(', self.js)
        lote = self.js[self.js.index("async function emLote("):][:1500]
        self.assertIn('API.post("api/items/bulk", { items: its.map((i) => ({ id: i.id, ...mudar })) })', lote)
        self.assertIn('action: "Desfazer"', lote)
        self.assertIn("(i) => ({ id: i.id, sale: i.sale })", self.js, "o Desfazer da venda volta o que era de cada um")

    def test_a_tarefa_da_cronologia_abre_o_editar_de_la(self):
        self.assertIn("cronologiaTela: d.cronologia_tela || null", self.js)
        t = self.js[self.js.index("function abrirTarefa(it, t) {"):][:1500]
        self.assertIn("url: `${S.cronologiaTela}/?editar=${encodeURIComponent(`${t.cal}|${t.ev}`)}&janela=1`", t)
        self.assertIn("if (erro) { noResolvia(); return; }", t, "o evento que a CronologIA não acha: a janela do ResolvIA")
        self.assertIn("semResposta: noResolvia", t)
        self.assertIn("const podeAbrir = (t) => !!S.resolviaTela || daCronologia(t);", self.js)
        self.assertIn('fim(false, "", typeof e.data.erro === "string" ? e.data.erro.slice(0, 40) : "")', self.js)
        # a janela seguinte só depois de esta sair do histórico (aberta antes, o Voltar desta fechava a nova)
        j = self.js[self.js.index("function janelaDoApp("):][:900]
        self.assertIn("finalizeThen(entry, () => aoFim(salvo, nome, erro));", j)
        self.assertNotIn("requestClose(entry, { force: true });\n      aoFim(", j)

    def test_as_cores_na_largura_do_campo(self):
        self.assertIn(".field:has(> .swatches.cn-cores) { container-type: inline-size; }", self.css)
        self.assertIn("@container (min-width: 400px) { .swatches.cn-cores { grid-template-columns: repeat(6, minmax(0, 1fr)); } }", self.css)
        self.assertIn("@container (min-width: 800px) { .swatches.cn-cores { grid-template-columns: repeat(12, minmax(0, 1fr)); } }", self.css)
