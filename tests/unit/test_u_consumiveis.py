"""1.78.0: os três tipos do inventário, cada um com a sua chave: os itens da casa (vem ligado), os bens (vem ligado) e os
consumíveis (vem desligado; o que se gasta: pasta térmica, creme de massagem). O que aparece (visible_data), o que conta
no patrimônio (sem os consumíveis), a área Consumíveis no Store, a leitura por IA de um consumível, o que a Conversa
recebe e as ferramentas do CorrerIA (achar pelo uso, cadastrar, mover, o resumo)."""
import re
import json
import os
from unittest import mock
import unittest

from _boot import UnitBase, server as S

import ferramentas as F

ANA = {"id": "person.ana", "nome": "Ana"}


class Base(UnitBase):
    def setUp(self):
        super().setUp()
        self.store.settings["consumiveis"] = True

    def chamar(self, nome, args=None):
        return F.chamar(S, nome, args or {}, ANA, "Claude")

    def json(self, nome, args=None):
        return json.loads(self.chamar(nome, args))

    def erro(self, nome, args, parte):
        with self.assertRaises(F.ErroFerramenta) as cm:
            self.chamar(nome, args)
        self.assertIn(parte, str(cm.exception))

    def consumivel(self, nome="Creme de massagem", detalhes="Creme para massagem nas costas, de arnica.", **mais):
        area = self.store.create_room({"kind": "consumiveis"})
        return self.store.create_items([{"room": area["id"], "name": nome, "details": detalhes, **mais}], "Ana")[0]


class Area(Base):
    def test_criada_uma_vez_depois_dos_comodos_e_dos_bens(self):
        con = self.store.create_room({"kind": "consumiveis"})
        self.assertEqual((con["id"], con["code"], con["name"], con["kind"]), ("consumiveis", "CON", "Consumíveis", "consumiveis"))
        self.assertIs(self.store.create_room({"kind": "consumiveis"}), con, "de novo: a mesma área")
        ben = self.store.create_room({"kind": "bens"})
        self.assertEqual([r["id"] for r in self.store.data["rooms"]][-2:], [ben["id"], con["id"]], "os cômodos, depois Bens, depois Consumíveis")
        sala = self.store.create_room({"name": "Sala nova"})
        ordem = [r.get("kind") or "" for r in self.store.data["rooms"]]
        self.assertEqual(ordem[-2:], ["bens", "consumiveis"], "um cômodo novo entra antes das áreas")
        self.assertLess(sala["order"], ben["order"])

    def test_o_codigo_con_ja_usado(self):
        self.store.create_room({"name": "Construção", "code": "CON"})
        self.assertEqual(self.store.create_room({"kind": "consumiveis"})["code"], "CON2")

    def test_desligados_nao_cria(self):
        self.store.settings["consumiveis"] = False
        with self.assertRaises(S.ApiError) as cm:
            self.store.create_room({"kind": "consumiveis"})
        self.assertEqual(cm.exception.status, 409)
        self.assertIsNone(self.store.consumiveis_room())

    def test_tipo_desconhecido(self):
        with self.assertRaises(S.ApiError) as cm:
            self.store.create_room({"kind": "outro", "name": "X"})
        self.assertEqual(cm.exception.status, 400)


class OQueAparece(Base):
    def test_cada_tipo_com_a_sua_chave(self):
        self.assertIs(S.itens_enabled(), True)
        self.assertIs(S.bens_enabled(), True)
        self.assertIs(S.consumiveis_enabled(), True)
        self.store.settings.pop("consumiveis")
        self.assertIs(S.consumiveis_enabled(), False, "os consumíveis vêm desligados")
        self.store.settings.update(itens=False)
        self.assertIs(S.itens_enabled(), False)
        self.assertEqual([S.area_enabled(k) for k in (None, "", "bens", "consumiveis")], [False, False, True, False])

    def test_visible_data(self):
        it = self.consumivel()
        ben = self.store.create_room({"kind": "bens"})
        carro = self.store.create_items([{"room": ben["id"], "name": "Carro de exemplo", "value": 40000}], "Ana")[0]
        ids = lambda **k: {i["id"] for i in S.visible_data(**k)[1]}  # noqa: E731
        self.assertEqual(len(ids()), 40)
        self.assertIn(it["id"], ids())
        self.assertNotIn(it["id"], ids(consumiveis=False), "os consumíveis não contam no patrimônio")
        self.assertIn(carro["id"], ids(consumiveis=False))
        self.assertNotIn("consumiveis", [r["id"] for r in S.visible_data(consumiveis=False)[0]])
        self.store.settings["itens"] = False  # sem os itens da casa: só as áreas
        self.assertEqual(ids(), {it["id"], carro["id"]})
        self.assertEqual([r["id"] for r in S.visible_data()[0]], ["bens", "consumiveis"])
        self.store.settings["consumiveis"] = False
        self.assertEqual(ids(), {carro["id"]})
        self.assertEqual(len(self.store.data["items"]), 40, "nada é apagado")

    def test_sem_os_itens_da_casa_nao_cria_comodo(self):
        self.store.settings["itens"] = False
        with self.assertRaises(S.ApiError) as cm:
            self.store.create_room({"name": "Garagem"})
        self.assertEqual(cm.exception.status, 409)
        self.assertIn("itens da casa estão desligados", cm.exception.msg)
        self.assertEqual(self.store.create_room({"kind": "bens"})["kind"], "bens", "as áreas continuam valendo")


class LeituraPorIA(Base):
    def test_o_pedido_de_um_consumivel(self):
        self.store.settings["zones"] = True
        p = S.ai_prompt("single", None, "", consumivel=True)
        self.assertIn("Este item é um consumível", p)
        self.assertIn("o que é e para que serve", p)
        # 1.82.0: sem valor e sem quantidade: as categorias dos consumíveis e quanto dura
        self.assertNotIn("preço TOTAL", p)
        self.assertNotIn('"qty"', p)
        self.assertNotIn('"value"', p)
        self.assertIn('- "dur": quantos dias uma embalagem costuma durar numa casa, um destes números: 7, 15, 30, 90, 180 ou 365', p)
        self.assertIn("c-limpeza (Limpeza), c-higiene (Higiene e cuidados)", p)
        self.assertNotIn("eletronicos (Eletrônicos)", p, "as categorias da casa não valem num consumível")
        self.assertIn('{"name":"","details":"","cat":"","dur":0,', p)
        self.assertNotIn("mercado de usados", p, "um consumível não é um usado")
        self.assertNotIn('"zone"', p, "sem zona, mesmo com as zonas ligadas")
        comum = S.ai_prompt("single", None, "")
        self.assertNotIn("consumível", comum)
        self.assertIn("mercado de usados", comum)
        self.assertIn('"zone"', comum)

    def test_a_ia_nao_escolhe_uma_area_como_comodo(self):
        self.consumivel()
        self.store.create_room({"kind": "bens"})
        self.assertEqual([r["id"] for r, _ in S.ai_house()], ["sala", "cozinha", "quarto", "escritorio", "lavanderia", "varanda"])
        self.assertEqual(S.ai_room_id("consumiveis"), "")
        self.assertEqual(S.ai_room_id("Consumíveis"), "")
        self.assertIsNone(S.ai_fixed_room({"room": "consumiveis"}))
        self.assertEqual(S.ai_fixed_room({"room": "sala"})["id"], "sala")
        self.store.settings["itens"] = False  # sem os itens da casa, a IA não tem cômodo para escolher
        self.assertEqual(S.ai_house(), [])
        self.assertEqual(S.ai_room_id("sala"), "")
        self.assertIsNone(S.ai_fixed_room({"room": "sala"}))

    def test_o_nome_igual_de_um_consumivel_nao_e_item_ja_cadastrado(self):
        self.consumivel(nome="Luminária de exemplo")
        its = S.clean_ai_items({"items": [{"name": "Luminária de exemplo", "existing": "Luminária de exemplo"}]}, None)
        self.assertEqual(its[0]["existing"], "", "os consumíveis não entram na lista do que já há na casa")


class Conversa(Base):
    def test_consumiveis_a_parte_com_para_que_serve(self):
        self.consumivel(qty="2", dur=30, cat="c-higiene")
        txt = S.chat_context({})
        self.assertIn("Inventário da casa: 38 itens em 6 cômodos", txt, "o patrimônio sem os consumíveis")
        linha = next(ln for ln in txt.splitlines() if ln.startswith("Consumíveis (1;"))
        self.assertIn("não contam no patrimônio", linha)
        self.assertRegex(txt, r"- CON-001 Creme de massagem \| Higiene e cuidados \| dura 1 mês, até \d\d/\d\d/\d{4} \| Creme para massagem nas costas, de arnica\.")
        self.assertIn("sem quantidade e sem valor", linha)
        todos = txt.split("Todos os itens (")[1].split("Consumíveis (")[0]
        self.assertNotIn("Creme de massagem", todos, "fora da lista dos itens com valor")

    def test_sem_os_itens_da_casa(self):
        self.consumivel()
        self.store.settings["itens"] = False
        txt = S.chat_context({})
        self.assertIn("Os itens da casa (os cômodos) estão desligados", txt)
        self.assertNotIn("Cômodos:", txt)
        self.assertNotIn("SAL-001", txt)
        self.assertIn("CON-001 Creme de massagem", txt)

    def test_desligados_a_ia_nao_ve(self):
        self.consumivel()
        self.store.settings["consumiveis"] = False
        self.assertNotIn("Creme de massagem", S.chat_context({}))


class Ferramentas(Base):
    def test_instrucoes_dizem_o_que_esta_ligado(self):
        self.assertIn("os consumíveis (o que se gasta", F.instrucoes(S))
        self.store.settings["consumiveis"] = False
        self.assertNotIn("consumíveis", F.instrucoes(S))
        self.store.settings["itens"] = False
        self.assertIn("sem os itens da casa (desligados)", F.instrucoes(S))

    def test_cadastrar_cria_a_area_e_guarda_o_para_que_serve(self):
        txt = self.chamar("cadastrar_itens", {"comodo": "Consumíveis", "itens": [
            {"nome": "Creme de massagem", "duracao_dias": 90, "categoria": "Higiene e cuidados", "detalhes": "Creme para massagem nas costas, de arnica."},
            {"nome": "Pasta térmica", "detalhes": "Vai entre o processador e o cooler."}]})
        area = self.store.consumiveis_room()
        self.assertEqual((area["code"], area["kind"]), ("CON", "consumiveis"))
        self.assertRegex(txt, re.escape("Cadastrados 2 itens em Consumíveis: Creme de massagem (CON-001, Consumíveis, dura 3 meses, até DATA, id con-001); Pasta térmica (CON-002, Consumíveis, id con-002).").replace("DATA", r"\d\d/\d\d/\d{4}"))
        self.assertNotIn("Total:", txt, "1.82.0: um consumível não tem valor")
        it = self.item("con-001")
        self.assertEqual((it["room"], it["qty"], it["value"], it["dur"], it["cat"], it["zone"], it["source"], it["createdBy"]),
                         (area["id"], "1", 0, 90, "c-higiene", "", "correria", "Ana"))
        self.assertEqual((self.item("con-002")["cat"], self.item("con-002")["dur"]), ("c-outros", 0))
        self.chamar("cadastrar_itens", {"comodo": "consumivel", "itens": [{"nome": "Pilhas AA"}]})
        self.assertEqual(len([r for r in self.store.data["rooms"] if r.get("kind") == "consumiveis"]), 1, "a mesma área")

    def test_o_que_temos_para_massagem(self):
        """A pergunta do dono no CorrerIA: achar pelo uso, o consumível (pelo para que serve) e o item da casa (pelo nome)."""
        self.consumivel()
        self.store.create_items([{"room": "quarto", "name": "Massageador elétrico de exemplo", "value": 200}], "Ana")
        r = self.json("buscar_itens", {"texto": "massag"})
        self.assertEqual(sorted(i["nome"] for i in r["itens"]), ["Creme de massagem", "Massageador elétrico de exemplo"])
        creme = next(i for i in r["itens"] if i["nome"] == "Creme de massagem")
        self.assertEqual((creme["tipo"], creme["para_que_serve"], creme["comodo"]), ("consumível", "Creme para massagem nas costas, de arnica.", "Consumíveis"))
        self.assertNotIn("tipo", next(i for i in r["itens"] if i["nome"].startswith("Massageador")))
        self.assertEqual(r["valor_total"], 200.0, "a soma sem os consumíveis")
        self.assertIn("massag acha massagem e massageador", F.POR_NOME["buscar_itens"]["descricao"])
        so = self.json("buscar_itens", {"comodo": "consumíveis"})
        self.assertEqual([i["nome"] for i in so["itens"]], ["Creme de massagem"])

    def test_buscar_sem_a_area_ainda(self):
        self.assertEqual(self.json("buscar_itens", {"comodo": "Consumíveis"})["encontrados"], 0)

    def test_resumo_a_parte_e_fora_do_total(self):
        self.consumivel(value=30)
        r = self.json("resumo")
        self.assertEqual((r["total"], r["itens"]), (28795.0, 38), "o total sem os consumíveis")
        self.assertEqual(r["consumiveis"]["itens"], 1)
        self.assertEqual(r["consumiveis"]["lista"][0]["para_que_serve"], "Creme para massagem nas costas, de arnica.")
        self.assertNotIn("CON", [c["codigo"] for c in r["comodos"]])
        self.assertEqual(r["opcoes"], {"zonas": False, "itens_da_casa": True, "bens": True, "consumiveis": True, "consumiveis_por_comodo": False, "novidades": True,
                                       "garantia": True})  # 1.124.0: Controlar garantia (sem a chave gravada, ligada)
        self.store.settings["consumiveis"] = False
        self.assertNotIn("consumiveis", self.json("resumo"))

    def test_ver_e_mover(self):
        it = self.consumivel()
        v = self.json("ver_item", {"id": "CON-001"})
        self.assertEqual(v["comodo"]["obs"], "Consumíveis: o que se gasta e se compra de novo; fora do patrimônio")
        txt = self.chamar("mover_itens", {"ids": ["sal-001"], "comodo": "Consumíveis"})
        self.assertIn("para Consumíveis", txt)
        self.assertEqual(self.item("sal-001")["room"], it["room"])

    def test_sem_zona_e_desligados(self):
        self.store.settings["zones"] = True
        self.erro("cadastrar_itens", {"comodo": "Consumíveis", "zona": "Gaveta", "itens": [{"nome": "Pilhas"}]}, "Um consumível não tem zona")
        self.assertIsNone(self.store.consumiveis_room(), "nada criado antes de conferir")
        self.store.settings["consumiveis"] = False
        self.erro("cadastrar_itens", {"comodo": "Consumíveis", "itens": [{"nome": "Pilhas"}]}, "Os consumíveis estão desligados")

    def test_nomes_dos_comodos_no_erro(self):
        self.erro("cadastrar_itens", {"comodo": "porão", "itens": [{"nome": "X"}]}, "Consumíveis (o que se gasta)")

    def test_novo_comodo(self):
        self.erro("novo_comodo", {"nome": "Consumíveis"}, "Consumíveis é a área do que se gasta")
        self.store.settings["itens"] = False
        self.erro("novo_comodo", {"nome": "Garagem"}, "Os itens da casa estão desligados")

    def test_sem_os_itens_da_casa_o_resumo_so_com_as_areas(self):
        self.consumivel()
        self.store.settings["itens"] = False
        r = self.json("resumo")
        self.assertEqual((r["total"], r["itens"], r["comodos"]), (0, 0, []))
        self.assertEqual(r["consumiveis"]["itens"], 1)
        self.assertIs(r["opcoes"]["itens_da_casa"], False)
        self.erro("ver_item", {"id": "sal-001"}, "Item não encontrado")


class CategoriasEDuracao(Base):
    """1.82.0: os consumíveis têm as categorias deles (à parte das da casa, já com sugestões) e, no lugar da quantidade e
    do valor, a duração estimada."""

    def test_as_sugestoes_e_a_lista_a_parte(self):
        nomes = [c["name"] for c in self.store.cons_cats()]
        self.assertEqual(nomes, ["Limpeza", "Higiene e cuidados", "Cozinha e despensa", "Farmácia", "Pets", "Escritório e papelaria",
                                 "Manutenção e reparos", "Pilhas e eletrônicos", "Carro", "Jardim", "Outros"])
        self.assertTrue(all(c["id"].startswith("c-") for c in self.store.cons_cats()))
        self.assertEqual(self.store.public()["consCats"], self.store.cons_cats())
        self.assertFalse(set(self.store.cons_cat_map()) & set(self.store.cat_map()), "nenhum id igual ao de uma categoria da casa")

    def test_criar_renomear_e_apagar(self):
        casa = list(self.store.cats())
        c = self.store.create_cat({"name": "Piscina", "kind": "consumiveis"})
        self.assertEqual(c, {"id": "c-piscina", "name": "Piscina", "cor": "rosa"})
        self.assertEqual([x["id"] for x in self.store.cons_cats()][-2:], ["c-piscina", "c-outros"], "Outros fica no fim")
        self.assertEqual(self.store.cats(), casa, "a lista da casa não muda")
        with self.assertRaises(S.ApiError):
            self.store.create_cat({"name": "piscina", "kind": "consumiveis"})
        self.assertEqual(self.store.create_cat({"name": "Limpeza"})["id"], "limpeza", "o mesmo nome pode existir na casa")
        self.assertEqual(self.store.update_cat("c-piscina", {"name": "Piscina e spa"})["name"], "Piscina e spa")
        it = self.consumivel(cat="c-piscina")
        self.assertEqual(it["cat"], "c-piscina")
        self.assertEqual(self.store.delete_cat("c-piscina"), 1)
        self.assertEqual(self.item(it["id"])["cat"], "c-outros", "os dela vão para Outros dos consumíveis")
        with self.assertRaises(S.ApiError):
            self.store.delete_cat("c-outros")

    def test_de_que_dia_contar_para_acabar_numa_data(self):
        """1.225.0: o contrário do Dura até, para desfazer a compra de hoje."""
        for dias, ate, da in ((30, "2027-01-31", "2027-01-01"), (365, "2027-11-21", "2026-11-21"), (1, "2028-03-01", "2028-02-29")):
            self.assertEqual(S.dur_desde(dias, ate), da)
            self.assertEqual(S.dur_until({"dur": dias, "durAt": da}), ate, "ida e volta")
        for dias, ate in ((0, "2027-01-31"), (None, "2027-01-31"), (30, "31/01/2027"), (30, "2027-02-30"), (30, "2027-01-31T10:00:00"), (30, ""), (30, None), (30, 20270131), (3650, "0001-01-05")):
            self.assertEqual(S.dur_desde(dias, ate), "", (dias, ate))

    def test_o_consumivel_sem_quantidade_e_sem_valor_com_a_duracao(self):
        it = self.consumivel(qty="3", value=50, dur=15, cat="eletronicos")
        self.assertEqual((it["qty"], it["value"], it["dur"], it["cat"]), ("1", 0, 15, "c-outros"), "a categoria da casa não vale; sem quantidade e sem valor")
        n = self.store.update_item(it["id"], {"qty": "9", "value": 80, "dur": 365, "cat": "c-pets"}, "Ana")
        self.assertEqual((n["qty"], n["value"], n["dur"], n["cat"]), ("1", 0, 365, "c-pets"))
        self.assertEqual(self.store.update_item(it["id"], {"dur": "abc"}, "Ana")["dur"], 0)
        self.assertEqual([S.dur_text(d) for d in (7, 15, 30, 90, 180, 365, 45, 1, 0, 9999)],
                         ["1 semana", "15 dias", "1 mês", "3 meses", "6 meses", "1 ano", "45 dias", "1 dia", "", ""])
        self.assertEqual(self.store.cat_of(n), "Pets")

    def test_ate_quando_dura_e_a_duracao_escolhida_a_mao(self):
        """1.83.0: a duração conta do dia em que foi informada (durAt); a escolhida à mão diz a unidade."""
        self.assertEqual([S.dur_text(d) for d in (730, 120, 21, 45, 14, 3650)], ["2 anos", "4 meses", "3 semanas", "45 dias", "2 semanas", "10 anos"])
        self.assertEqual(S.dur_until({"dur": 365, "createdAt": "2026-11-21T09:20:00"}), "2027-11-21", "num de antes, do cadastro")
        self.assertEqual(S.dur_until({"dur": 30, "durAt": "2027-01-31T10:00:00", "createdAt": "2026-01-01T00:00:00"}), "2027-03-02")
        self.assertEqual([S.dur_until(x) for x in ({"dur": 0, "createdAt": "2026-01-01"}, {"dur": 30}, None, {"dur": 30, "durAt": "2026-13-40"})], ["", "", "", ""])
        self.assertEqual((S.dia_br("2027-11-21"), S.dia_br("")), ("21/11/2027", ""))
        sem = self.consumivel(name="Sabão")
        self.assertNotIn("durAt", sem, "sem duração, sem a data")
        it = self.consumivel(dur=30)
        self.assertEqual(it["durAt"], it["createdAt"])
        it["durAt"] = "2026-01-10T08:00:00"  # como se tivesse sido informada em janeiro
        self.assertEqual(self.store.update_item(it["id"], {"name": "Creme novo", "dur": 30}, "Ana")["durAt"], "2026-01-10T08:00:00", "a mesma duração: a data fica")
        n = self.store.update_item(it["id"], {"dur": 730}, "Ana")
        self.assertNotEqual(n["durAt"], "2026-01-10T08:00:00", "mudou a duração: conta de hoje")
        ate = S.dur_until(n)
        v = self.json("ver_item", {"id": it["id"]})
        self.assertEqual((v["duracao"], v["duracao_dias"], v["dura_ate"]), ("2 anos", 730, ate))
        linha = next(x for x in self.json("buscar_itens", {"texto": "Creme novo"})["itens"] if x["id"] == it["id"])
        self.assertEqual(linha["dura_ate"], ate)
        self.assertNotIn("dura_ate", self.json("ver_item", {"id": sem["id"]}))

    def test_de_antes_com_categoria_da_casa_aparece_em_outros_sem_mudar_o_gravado(self):
        it = self.consumivel()
        it["cat"], it["value"], it["qty"] = "cozinha", 30, "2"  # como um gravado antes da 1.82.0
        self.assertEqual(self.store.cat_of(it), "Outros")
        self.assertEqual((it["value"], it["qty"]), (30, "2"), "o que estava gravado continua guardado")
        self.assertEqual(self.store.update_item(it["id"], {"name": "Creme"}, "Ana")["cat"], "c-outros")

    def test_mudar_de_lado_troca_a_categoria(self):
        it = self.consumivel(cat="c-limpeza")
        area = it["room"]
        self.assertEqual(self.store.update_item(it["id"], {"room": "sala"}, "Ana")["cat"], "outros")
        out = self.store.update_items([{"id": "sal-001", "room": area}], "Ana")
        self.assertEqual(out[0]["cat"], "c-outros")
        with self.assertRaises(S.ApiError):
            self.store.update_items([{"id": "sal-001", "cat": "moveis"}], "Ana")
        self.assertEqual(self.store.update_items([{"id": "sal-001", "cat": "c-limpeza"}], "Ana")[0]["cat"], "c-limpeza")

    def test_a_leitura_por_ia(self):
        its = S.clean_ai_items({"items": [{"name": "Detergente", "cat": "c-limpeza", "dur": 30, "value": 5, "qty": "3"},
                                          {"name": "Outro", "cat": "cozinha", "dur": "x"}]}, None, consumivel=True)
        self.assertEqual([(i["cat"], i["dur"], i["value"], i["qty"]) for i in its], [("c-limpeza", 30, 0, "1"), ("c-outros", 0, 0, "1")])

    def test_ferramentas(self):
        self.erro("cadastrar_itens", {"comodo": "Consumíveis", "itens": [{"nome": "Pilhas", "valor": 20}]}, "Um consumível não tem valor nem quantidade: mande duracao_dias")
        self.erro("cadastrar_itens", {"comodo": "Consumíveis", "itens": [{"nome": "Pilhas", "quantidade": "4"}]}, "Um consumível não tem valor nem quantidade")
        self.erro("cadastrar_itens", {"comodo": "Consumíveis", "itens": [{"nome": "Pilhas", "duracao_dias": 1.5}]}, "duracao_dias: um número inteiro de dias")
        self.erro("cadastrar_itens", {"comodo": "sala", "itens": [{"nome": "Vaso", "duracao_dias": 30}, {"nome": "Mesa", "valor": 10}]}, "Item 1: A duração só vale num consumível: mande comodo \"Consumíveis\"")
        self.chamar("cadastrar_itens", {"comodo": "Consumíveis", "itens": [{"nome": "Pilhas AA", "categoria": "pilhas", "duracao_dias": 180}]})
        v = self.json("ver_item", {"id": "CON-001"})
        self.assertEqual((v["categoria"], v["duracao_dias"], v["duracao"]), ({"id": "c-eletronicos", "nome": "Pilhas e eletrônicos"}, 180, "6 meses"))
        for k in ("quantidade", "valor", "valor_desde"):
            self.assertNotIn(k, v)
        txt = self.chamar("editar_item", {"id": "CON-001", "duracao_dias": 365, "categoria": "Carro"})
        self.assertIn("duração: 6 meses → 1 ano", txt)
        self.assertIn("categoria: Pilhas e eletrônicos → Carro", txt)
        self.erro("editar_item", {"id": "CON-001", "valor": 10}, "Um consumível não tem valor nem quantidade")
        self.erro("editar_item", {"id": "sal-001", "duracao_dias": 30}, "duracao_dias só vale num consumível")
        self.erro("editar_item", {"id": "CON-001"}, "Diga o que muda: nome, categoria, duracao_dias, validade, lote, detalhes ou observacao.")
        r = self.json("resumo")
        self.assertEqual(r["categorias_consumiveis"][0], {"id": "c-limpeza", "nome": "Limpeza"})
        linha = r["consumiveis"]["lista"][0]
        self.assertEqual((linha["categoria"], linha["duracao"], linha["duracao_dias"]), ("Carro", "1 ano", 365))
        self.assertNotIn("valor", linha)
        b = self.json("buscar_itens", {"categoria": "Carro"})
        self.assertEqual([i["nome"] for i in b["itens"]], ["Pilhas AA"], "a busca pela categoria dos consumíveis")
        self.assertNotIn("Pilhas AA", [i["nome"] for i in self.json("buscar_itens", {"categoria": "Outros"})["itens"]])
        self.assertIn("Um consumível não tem quantidade nem valor", F.instrucoes(S))


class PorComodo(Base):
    """1.88.0: Consumíveis por cômodo (desligado de início): cada consumível pode dizer em que cômodo é usado."""

    def test_desligado_nao_aparece_e_a_ferramenta_explica(self):
        it = self.consumivel(usedIn="sala")
        self.assertEqual(it["usedIn"], ["sala"], "o Store guarda")
        self.assertFalse(S.cons_comodo_enabled())
        self.assertEqual(S.used_in(it), [])
        self.assertNotIn("usado_em", self.json("ver_item", {"id": it["id"]}))
        self.assertFalse(self.json("resumo")["opcoes"]["consumiveis_por_comodo"])
        self.erro("buscar_itens", {"usado_em": "sala"}, "Consumíveis por cômodo estão desligados")
        self.erro("editar_item", {"id": it["id"], "usado_em": "sala"}, "Consumíveis por cômodo estão desligados")
        self.assertNotIn("usado_em", F.instrucoes(S))

    def test_ligado_cadastra_edita_busca_e_tira(self):
        self.store.settings["cons_comodo"] = True
        self.assertTrue(self.json("resumo")["opcoes"]["consumiveis_por_comodo"])
        self.assertIn("usado_em", F.instrucoes(S))
        self.chamar("cadastrar_itens", {"comodo": "Consumíveis", "itens": [{"nome": "Detergente", "duracao_dias": 30, "usado_em": "Cozinha"},
                                                                          {"nome": "Pilhas AA", "usado_em": "sala"}, {"nome": "Fita isolante"}]})
        r = self.json("buscar_itens", {"usado_em": "cozinha"})
        self.assertEqual([(i["nome"], i["usado_em"]) for i in r["itens"]], [("Detergente", "Cozinha")])
        self.assertEqual(self.json("buscar_itens", {"comodo": "Consumíveis", "usado_em": "COZ"})["encontrados"], 1, "pelo código do cômodo também")
        fita = next(i for i in self.json("buscar_itens", {"comodo": "Consumíveis"})["itens"] if i["nome"] == "Fita isolante")
        self.assertNotIn("usado_em", fita)
        self.assertIn("usado em: (nenhum) → Sala de estar", self.chamar("editar_item", {"id": fita["id"], "usado_em": "sala"}))
        self.assertEqual(self.json("ver_item", {"id": fita["id"]})["usado_em"], "Sala de estar")
        self.assertEqual(self.json("buscar_itens", {"usado_em": "sala"})["encontrados"], 2)
        self.assertIn("usado em: Sala de estar → (nenhum)", self.chamar("editar_item", {"id": fita["id"], "usado_em": ""}))
        self.assertNotIn("usedIn", self.store.item(fita["id"]))
        self.assertIn("usado em Cozinha", S.chat_context({}))

    def test_so_num_consumivel_e_so_um_comodo_da_casa(self):
        self.store.settings["cons_comodo"] = True
        it = self.consumivel()
        self.erro("editar_item", {"id": it["id"], "usado_em": "Consumíveis"}, "um cômodo da casa")
        self.erro("editar_item", {"id": "sal-001", "usado_em": "cozinha"}, "usado_em só vale num consumível")
        self.erro("cadastrar_itens", {"comodo": "sala", "itens": [{"nome": "Vaso", "usado_em": "cozinha"}, {"nome": "Mesa"}]}, "O cômodo onde é usado só vale num consumível")
        self.erro("editar_item", {"id": it["id"], "usado_em": "porão"}, "cômodo")
        novo = self.store.update_item(it["id"], {"usedIn": "consumiveis"}, "Ana")
        self.assertNotIn("usedIn", novo, "a área dos consumíveis não é um cômodo")

    def test_varios_de_uma_vez(self):
        """1.89.0: o Alterar em lote (Buscar › Selecionar) leva o cômodo onde é usado; só num consumível."""
        a, b = self.consumivel(), self.consumivel(name="Sabão em pó")
        out = self.store.update_items([{"id": a["id"], "usedIn": "sala", "cat": "c-limpeza"}, {"id": b["id"], "usedIn": "cozinha"}], "Ana")
        self.assertEqual([(i["cat"], i["usedIn"]) for i in out], [("c-limpeza", ["sala"]), (b["cat"], ["cozinha"])])
        self.store.update_items([{"id": a["id"], "usedIn": ""}], "Ana")
        self.assertNotIn("usedIn", self.store.item(a["id"]))
        with self.assertRaises(S.ApiError) as e:
            self.store.update_items([{"id": b["id"], "usedIn": "consumiveis"}], "Ana")
        self.assertEqual(e.exception.message if hasattr(e.exception, "message") else str(e.exception.args[-1]), "Escolha um cômodo que exista.")
        self.assertEqual(self.store.item(b["id"])["usedIn"], ["cozinha"], "tudo ou nada")
        self.store.update_items([{"id": "sal-001", "usedIn": "cozinha"}], "Ana")
        self.assertNotIn("usedIn", self.store.item("sal-001"), "num item da casa, não vale")

    def test_comodo_apagado_ou_itens_da_casa_desligados(self):
        self.store.settings["cons_comodo"] = True
        it = self.consumivel(usedIn="nao-existe")
        self.assertNotIn("usedIn", it)
        it = self.store.update_item(it["id"], {"usedIn": "sala"}, "Ana")
        self.assertEqual([r["name"] for r in S.used_in(it)], ["Sala de estar"])
        self.store.settings["itens"] = False
        self.assertFalse(S.cons_comodo_enabled(), "sem os cômodos, não há por cômodo")
        self.assertEqual(S.used_in(it), [])


class VariosComodosENaRonda(Base):
    """1.91.0: um consumível usado em mais de um cômodo; e o cadastro que a IA manda no meio de uma ronda, com o cômodo da
    ronda no lugar de Consumíveis (o dono viu "Não deu: duracao_dias só vale num consumível")."""

    def setUp(self):
        super().setUp()
        self.store.settings["cons_comodo"] = True

    def test_mais_de_um_comodo(self):
        it = self.consumivel(usedIn=["sala", "cozinha", "sala", "nao-existe", "consumiveis"])
        self.assertEqual(it["usedIn"], ["sala", "cozinha"], "sem repetir, só os cômodos da casa")
        self.assertEqual(S.used_in_text(it), "Sala de estar, Cozinha")
        self.assertEqual(self.json("ver_item", {"id": it["id"]})["usado_em"], "Sala de estar, Cozinha")
        for onde in ("sala", "cozinha"):
            self.assertEqual(self.json("buscar_itens", {"usado_em": onde})["encontrados"], 1, onde)
        self.chamar("editar_item", {"id": it["id"], "usado_em": "Cozinha; Quarto"})
        self.assertEqual(self.store.item(it["id"])["usedIn"], ["cozinha", "quarto"])
        self.chamar("editar_item", {"id": it["id"], "usado_em": ""})
        self.assertNotIn("usedIn", self.store.item(it["id"]))
        self.store.update_items([{"id": it["id"], "usedIn": ["sala", "quarto"]}], "Ana")
        self.assertEqual(self.store.item(it["id"])["usedIn"], ["sala", "quarto"])

    def test_o_de_antes_com_um_id_so_continua_valendo(self):
        it = self.consumivel()
        self.store.item(it["id"])["usedIn"] = "sala"  # como a 1.88.0 gravava
        self.assertEqual(S.used_in_text(self.store.item(it["id"])), "Sala de estar")
        self.assertEqual(self.json("buscar_itens", {"usado_em": "sala"})["encontrados"], 1)

    def test_com_duracao_e_o_comodo_da_ronda_vai_para_os_consumiveis(self):
        txt = self.chamar("cadastrar_itens", {"comodo": "Cozinha", "itens": [{"nome": "Detergente", "duracao_dias": 30, "categoria": "Limpeza"}]})
        self.assertIn("Cadastrado em Consumíveis", txt)
        it = next(i for i in self.store.data["items"] if i["name"] == "Detergente")
        self.assertTrue(self.store.is_cons(it["room"]))
        self.assertEqual((it["dur"], it["usedIn"]), (30, ["cozinha"]), "o cômodo mandado vira o usado em")
        self.chamar("cadastrar_itens", {"comodo": "Cozinha", "itens": [{"nome": "Sabão", "duracao_dias": 15, "usado_em": "Quarto"}]})
        self.assertEqual(next(i for i in self.store.data["items"] if i["name"] == "Sabão")["usedIn"], ["quarto"], "o usado_em dito vale")
        self.store.settings["cons_comodo"] = False
        self.chamar("cadastrar_itens", {"comodo": "Cozinha", "itens": [{"nome": "Esponja", "duracao_dias": 7}]})
        it = next(i for i in self.store.data["items"] if i["name"] == "Esponja")
        self.assertTrue(self.store.is_cons(it["room"]))
        self.assertNotIn("usedIn", it, "sem Consumíveis por cômodo, sem o cômodo")
        self.store.settings["consumiveis"] = False
        self.erro("cadastrar_itens", {"comodo": "Cozinha", "itens": [{"nome": "Pano", "duracao_dias": 7}]}, "A duração só vale num consumível")


class PelaFoto(Base):
    """1.92.0: a foto que a pessoa mandou na conversa do CorrerIA vira um item (o dono mandou a foto de um consumível com
    "coloca 6 meses" no meio de uma ronda): a foto fica no item e, sem o nome, a IA daqui lê."""

    FOTO = {"tipo": "image/jpeg", "nome": "foto.jpg", "b64": "data:image/jpeg;base64," + __import__("base64").b64encode(b"\xff\xd8" + b"x" * 200).decode()}

    def setUp(self):
        super().setUp()
        self.store.settings["cons_comodo"] = True

    def foto(self, args, anexo="sim"):
        return F.chamar(S, "cadastrar_por_foto", args, ANA, "CorrerIA", anexo=self.FOTO if anexo == "sim" else anexo)

    def test_declara_que_recebe_a_foto(self):
        f = F.POR_NOME["cadastrar_por_foto"]
        self.assertEqual((f["anexo"], f["grava"], f["entrada"]["required"]), (["image/jpeg"], True, ["comodo"]))

    def test_sem_nome_a_ia_le_a_foto_e_o_consumivel_fica_com_ela(self):
        lido = {"items": [{"name": "Sabão líquido", "details": "Sabão para lavar roupa, 3 litros.", "cat": "c-limpeza"}]}
        with mock.patch.object(S, "ai_identify", return_value=lido) as ia:
            txt = self.foto({"comodo": "Cozinha", "duracao_dias": 180})
        self.assertIn("Cadastrado em Consumíveis: Sabão líquido", txt)
        self.assertEqual((ia.call_args.args[0]["mode"], ia.call_args.args[0]["consumivel"]), ("single", True))
        it = next(i for i in self.store.data["items"] if i["name"] == "Sabão líquido")
        self.assertEqual((it["dur"], it["cat"], it["usedIn"], it["details"], it["source"]), (180, "c-limpeza", ["cozinha"], "Sabão para lavar roupa, 3 litros.", "correria"))
        self.assertEqual(it["photos"], [ia.call_args.args[0]["file"]], "a foto da conversa fica no item")
        self.assertTrue(S.photo_exists(it["photos"][0]))

    def test_com_o_nome_nao_chama_a_ia_e_vale_num_comodo_da_casa(self):
        with mock.patch.object(S, "ai_identify") as ia:
            txt = self.foto({"comodo": "sala", "nome": "Vaso azul", "valor": 80})
        ia.assert_not_called()
        self.assertIn("Cadastrado em Sala de estar: Vaso azul", txt)
        it = next(i for i in self.store.data["items"] if i["name"] == "Vaso azul")
        self.assertEqual((it["room"], it["value"], len(it["photos"])), ("sala", 80, 1))

    def test_a_categoria_que_a_ia_leu_e_nao_existe_vira_outros(self):
        with mock.patch.object(S, "ai_identify", return_value={"items": [{"name": "Esponja", "details": "", "cat": "nao-existe"}]}):
            self.foto({"comodo": "Consumíveis"})
        self.assertEqual(next(i for i in self.store.data["items"] if i["name"] == "Esponja")["cat"], S.CONS_OUTROS)

    def test_anexar_foto_num_item_que_ja_existe(self):
        """1.93.0: a foto da conversa num item (pelo id ou pelo código)."""
        f = F.POR_NOME["anexar_foto"]
        self.assertEqual((f["anexo"], f["grava"]), (["image/jpeg"], True))
        it = next(i for i in self.store.data["items"] if i["room"] == "sala")
        antes = len(it.get("photos") or [])
        txt = F.chamar(S, "anexar_foto", {"id": self.store.tag(it)}, ANA, "CorrerIA", anexo=self.FOTO)
        self.assertIn(f"Foto guardada em {it['name']} ({self.store.tag(it)}): agora tem {antes + 1} foto", txt)
        self.assertEqual(len(self.store.item(it["id"])["photos"]), antes + 1)
        with self.assertRaises(F.ErroFerramenta) as cm:
            F.chamar(S, "anexar_foto", {"id": it["id"]}, ANA, "CorrerIA")
        self.assertIn("Não chegou nenhuma foto", str(cm.exception))

    def test_1_158_varias_fotos_ficam_no_item(self):
        """1.158.0 (o dono: "mandei imagens mas não salvou as imagens"): o CorrerIA 1.99.0 manda o anexos (todas da
        mensagem): o cadastro pela foto fica com todas (a IA lê a primeira) e o anexar guarda o que cabe (até 12)."""
        tres = [self.FOTO, self.FOTO, self.FOTO]
        with mock.patch.object(S, "ai_identify", return_value={"items": [{"name": "Detergente", "details": "", "cat": "c-limpeza"}]}) as ia:
            F.chamar(S, "cadastrar_por_foto", {"comodo": "Consumíveis"}, ANA, "CorrerIA", anexo=self.FOTO, anexos=tres)
        it = next(i for i in self.store.data["items"] if i["name"] == "Detergente")
        self.assertEqual(len(it["photos"]), 3)
        # 1.160.0: a IA lê cada foto; as três são a mesma coisa, então um item só, com as três
        self.assertEqual(ia.call_count, 3)
        self.assertEqual(sorted(c.args[0]["file"] for c in ia.call_args_list), sorted(it["photos"]))
        # anexar: o que cabe, e diz quantas ficaram de fora
        txt = F.chamar(S, "anexar_foto", {"id": it["id"]}, ANA, "CorrerIA", anexo=self.FOTO, anexos=tres)
        self.assertIn("3 fotos guardadas em Detergente", txt)
        self.assertIn("agora tem 6 fotos", txt)
        F.chamar(S, "anexar_foto", {"id": it["id"]}, ANA, "CorrerIA", anexos=[self.FOTO] * 5)
        txt = F.chamar(S, "anexar_foto", {"id": it["id"]}, ANA, "CorrerIA", anexos=tres)
        self.assertEqual(len(self.store.item(it["id"])["photos"]), F.MAX_FOTOS_ITEM)
        self.assertIn("2 não couberam (até 12 por item)", txt)
        with self.assertRaises(F.ErroFerramenta) as cm:
            F.chamar(S, "anexar_foto", {"id": it["id"]}, ANA, "CorrerIA", anexo=self.FOTO)
        self.assertIn("já tem 12 fotos, o máximo", str(cm.exception))
        # no cômodo, várias de uma vez
        txt = F.chamar(S, "anexar_foto", {"comodo": "Cozinha"}, ANA, "CorrerIA", anexos=[self.FOTO, self.FOTO])
        self.assertIn("2 fotos guardadas no cômodo Cozinha", txt)

    def _fotos(self, n, b=0):
        """n fotos diferentes (os bytes de cada uma mudam)."""
        import base64
        return [dict(self.FOTO, b64="data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8" + bytes([b + k + 1]) * 200).decode()) for k in range(n)]

    def _lido(self, por_foto, b=0):
        """O ai_identify de mentira: cada foto (pelo byte que _fotos muda nela; as leituras vão juntas, fora de ordem) lida como um nome."""
        def ler(corpo):
            with open(os.path.join(S.PHOTOS_DIR, corpo["file"]), "rb") as f:
                nome = por_foto[f.read()[2] - b - 1]
            if isinstance(nome, Exception):
                raise nome
            return {"items": [{"name": nome, "details": f"Sobre {nome}.", "cat": "eletronicos"}] if nome else []}
        return ler

    def test_1_160_quatro_fotos_de_quatro_coisas_viram_quatro_itens(self):
        """1.160.0 (o dono, com 4 fotos: "Mandei 4 fotos como raios ele só fez um cadastro?"): sem itens e sem
        o nome, a IA lê cada foto, e cada coisa vira um item com a foto dela; a mesma coisa em duas fotos fica junta."""
        fotos = self._fotos(4)
        nomes = ["Ventilador de mesa Brisa 30", "Hub USB-C 7 em 1", "Ventilador Brisa 30", "Suporte de monitor"]
        with mock.patch.object(S, "ai_identify", side_effect=self._lido(nomes)) as ia:
            txt = F.chamar(S, "cadastrar_por_foto", {"comodo": "sala"}, ANA, "CorrerIA", anexo=fotos[-1], anexos=fotos)
        self.assertEqual(ia.call_count, 4)
        self.assertTrue(all(c.args[0]["mode"] == "single" for c in ia.call_args_list))
        self.assertIn("Cadastrados 3 itens em Sala de estar", txt)
        por = {i["name"]: i for i in self.store.data["items"] if i.get("source") == "correria"}
        self.assertEqual(sorted(por), ["Hub USB-C 7 em 1", "Suporte de monitor", "Ventilador de mesa Brisa 30"])
        self.assertEqual([len(por[k]["photos"]) for k in ("Ventilador de mesa Brisa 30", "Hub USB-C 7 em 1", "Suporte de monitor")], [2, 1, 1],
                         "o ventilador das fotos 1 e 3 num item só")
        self.assertEqual(len({f for i in por.values() for f in i["photos"]}), 4, "cada foto num item")
        self.assertEqual(por["Hub USB-C 7 em 1"]["details"], "Sobre Hub USB-C 7 em 1.")

    def test_1_160_itens_cada_um_com_as_fotos_e_o_valor_dele(self):
        """1.160.0: com itens, cada um leva as fotos dele (fotos: os números) e o valor; sem o nome, a IA lê a primeira foto dele."""
        fotos = self._fotos(3)
        args = {"comodo": "sala", "itens": [{"fotos": [1], "nome": "Ventilador", "valor": 150}, {"fotos": [2, 3], "valor": 120}]}
        with mock.patch.object(S, "ai_identify", side_effect=self._lido(["Mouse", "Hub USB-C"])) as ia:
            txt = F.chamar(S, "cadastrar_por_foto", args, ANA, "CorrerIA", anexos=fotos)
        self.assertEqual(ia.call_count, 1, "só o sem nome é lido")
        self.assertIn("Cadastrados 2 itens", txt)
        por = {i["name"]: i for i in self.store.data["items"] if i.get("source") == "correria"}
        self.assertEqual((por["Ventilador"]["value"], len(por["Ventilador"]["photos"]), por["Hub USB-C"]["value"], len(por["Hub USB-C"]["photos"])), (150, 1, 120, 2))
        self.assertEqual(ia.call_args.args[0]["file"], por["Hub USB-C"]["photos"][0], "a primeira foto do item")
        # sem fotos em cada item: um por foto, na ordem
        with mock.patch.object(S, "ai_identify") as ia:
            F.chamar(S, "cadastrar_por_foto", {"comodo": "sala", "itens": [{"nome": "Mouse"}, {"nome": "Teclado"}]}, ANA, "CorrerIA", anexos=fotos[:2])
        ia.assert_not_called()
        self.assertEqual([len(i["photos"]) for i in self.store.data["items"] if i["name"] in ("Mouse", "Teclado")], [1, 1])
        # só as fotos de um item, sem itens
        F.chamar(S, "cadastrar_por_foto", {"comodo": "sala", "nome": "Monitor", "fotos": [2]}, ANA, "CorrerIA", anexos=fotos)
        self.assertEqual(len(next(i for i in self.store.data["items"] if i["name"] == "Monitor")["photos"]), 1)
        # o que não vale
        for a, msg in (({"comodo": "sala", "itens": [{"nome": "A"}]}, "diga as fotos dele"),
                       ({"comodo": "sala", "itens": [{"nome": "A", "fotos": [5]}]}, "não há a foto 5: vieram 3 fotos, de 1 a 3."),
                       ({"comodo": "sala", "itens": [{"nome": "A", "fotos": "1"}]}, "fotos é uma lista com os números"),
                       ({"comodo": "sala", "itens": [{"nome": "A", "fotos": [1], "cor": "azul"}]}, "campo desconhecido: cor"),
                       ({"comodo": "sala", "itens": ["A"]}, "mande um objeto"),
                       ({"comodo": "sala", "itens": "A"}, "itens é uma lista"),
                       ({"comodo": "sala", "valor": 10, "itens": [{"nome": "A", "fotos": [1]}]}, "vão dentro de cada item")):
            with self.assertRaises(F.ErroFerramenta) as cm:
                F.chamar(S, "cadastrar_por_foto", a, ANA, "CorrerIA", anexos=fotos)
            self.assertIn(msg, str(cm.exception))
        with self.assertRaises(F.ErroFerramenta) as cm:
            F.chamar(S, "cadastrar_por_foto", {"comodo": "sala", "fotos": [2]}, ANA, "CorrerIA", anexo=self.FOTO)
        self.assertIn("não há a foto 2: veio 1 foto.", str(cm.exception))
        self.assertEqual(F._numeros(2, 3, ""), [2])

    def test_1_160_coisas_diferentes_com_um_valor_so_pede_os_itens(self):
        """1.160.0: o valor é da pessoa: coisas diferentes com um valor só não ganham o mesmo valor; o erro diz o que leu,
        nada é cadastrado e as fotos guardadas saem."""
        fotos = self._fotos(2)
        antes = (len(self.store.data["items"]), set(os.listdir(S.PHOTOS_DIR)))
        with mock.patch.object(S, "ai_identify", side_effect=self._lido(["Ventilador", "Hub"])):
            with self.assertRaises(F.ErroFerramenta) as cm:
                F.chamar(S, "cadastrar_por_foto", {"comodo": "sala", "valor": 300}, ANA, "CorrerIA", anexos=fotos)
        self.assertIn("As 2 fotos são de 2 coisas diferentes: foto 1: Ventilador; foto 2: Hub. Chame de novo com itens", str(cm.exception))
        self.assertEqual((len(self.store.data["items"]), set(os.listdir(S.PHOTOS_DIR))), antes)
        # a mesma coisa nas duas: o valor vale
        with mock.patch.object(S, "ai_identify", side_effect=self._lido(["Ventilador", "Ventilador"])):
            F.chamar(S, "cadastrar_por_foto", {"comodo": "sala", "valor": 300}, ANA, "CorrerIA", anexos=fotos)
        it = next(i for i in self.store.data["items"] if i["name"] == "Ventilador")
        self.assertEqual((it["value"], len(it["photos"])), (300, 2))
        # uma foto que a IA não reconhece: as outras viram itens, e ela é dita
        fotos3 = self._fotos(3, 10)
        with mock.patch.object(S, "ai_identify", side_effect=self._lido(["Mouse", "", "Teclado"], 10)):
            txt = F.chamar(S, "cadastrar_por_foto", {"comodo": "sala"}, ANA, "CorrerIA", anexos=fotos3)
        self.assertIn("Não reconheci a foto 2: pergunte à pessoa o que é.", txt)
        # nenhuma reconhecida
        with mock.patch.object(S, "ai_identify", side_effect=self._lido(["", S.ApiError(502, "A IA não devolveu resposta.")])):
            with self.assertRaises(F.ErroFerramenta) as cm:
                F.chamar(S, "cadastrar_por_foto", {"comodo": "sala"}, ANA, "CorrerIA", anexos=fotos)
        self.assertIn("Não reconheci nada nas fotos", str(cm.exception))
        # com itens, a foto de um sem nome que a IA não lê
        for lido, msg in (([S.ApiError(502, "A IA não devolveu resposta.")], "Não consegui ler a foto 1"), ([""], "Não reconheci nada na foto 1")):
            with mock.patch.object(S, "ai_identify", side_effect=self._lido(lido)):
                with self.assertRaises(F.ErroFerramenta) as cm:
                    F.chamar(S, "cadastrar_por_foto", {"comodo": "sala", "itens": [{"fotos": [1]}]}, ANA, "CorrerIA", anexos=fotos)
            self.assertIn(msg, str(cm.exception))
        # a IA desligada, sem o nome
        self.store.settings["ai"] = False
        with self.assertRaises(F.ErroFerramenta) as cm:
            F.chamar(S, "cadastrar_por_foto", {"comodo": "sala"}, ANA, "CorrerIA", anexos=fotos)
        self.assertIn("a IA do InventarIA está desligada", str(cm.exception))
        self.assertTrue(F._mesma_coisa(S, "Ventilador Brisa 30", "Ventilador de mesa Brisa 30 Turbo"))
        self.assertFalse(F._mesma_coisa(S, "Ventilador", "Ventilador de CPU"))

    def test_1_160_ler_arquivo_le_cada_foto(self):
        """1.160.0: o Ler a foto lê cada foto e diz o que há em cada uma, com o número dela."""
        fotos = self._fotos(3)
        antes = set(os.listdir(S.PHOTOS_DIR))
        with mock.patch.object(S, "ai_identify", side_effect=self._lido(["Ventilador", "", S.ApiError(502, "A IA não devolveu resposta.")])) as ia:
            txt = F.chamar(S, "ler_arquivo", {"comodo": "Sala de estar"}, ANA, "CorrerIA", anexo=fotos[-1], anexos=fotos)
        self.assertEqual(ia.call_count, 3)
        linhas = txt.split("\n")
        self.assertEqual(linhas[:5], ["As 3 fotos (lidas pela IA do InventarIA, cada uma com o número dela, na ordem em que vieram):",
                                      "Foto 1:", "- Ventilador (Eletrônicos; Sobre Ventilador.)", "Foto 2: nada reconhecido.",
                                      "Foto 3: não consegui ler (A IA não devolveu resposta.)"])
        self.assertIn("A mesma coisa em duas fotos é um item só", txt)
        self.assertEqual(set(os.listdir(S.PHOTOS_DIR)), antes, "nenhuma foto lida fica guardada")
        with mock.patch.object(S, "ai_identify", side_effect=self._lido(["Creme", "Sabonete"])):
            txt = F.chamar(S, "ler_arquivo", {"consumiveis": True}, ANA, "CorrerIA", anexos=fotos[:2])
        self.assertIn("Foto 2:\n- Sabonete", txt)
        self.assertIn("São todos consumíveis", txt)
        with self.assertRaises(F.ErroFerramenta):
            F.chamar(S, "ler_arquivo", {}, ANA, "CorrerIA")

    def test_ler_arquivo_varias_coisas_numa_foto_sem_cadastrar(self):
        """1.93.0: o Digitalizar com IA de várias coisas, pelo CorrerIA: devolve o que há; nada muda e a foto não fica."""
        f = F.POR_NOME["ler_arquivo"]
        self.assertEqual((f["anexo"], f["grava"]), (["image/jpeg", "image/png", "application/pdf"], False), "1.180.0: também um PDF ou PNG (um anexo)")
        antes = (len(self.store.data["items"]), set(os.listdir(S.PHOTOS_DIR)))
        lido = {"items": [{"name": "Abajur", "details": "Abajur de mesa\ncom cúpula.", "cat": "decoracao", "existing": ""}, {"name": "Sofá", "details": "", "cat": "moveis", "existing": "Sofá de 3 lugares"}]}
        with mock.patch.object(S, "ai_identify", return_value=lido) as ia:
            txt = F.chamar(S, "ler_arquivo", {"comodo": "Sala de estar", "dica": "a estante"}, ANA, "CorrerIA", anexo=self.FOTO)
        self.assertEqual(txt, "Na foto (lida pela IA do InventarIA) há 2 itens:\n- Abajur (Decoração e arte; Abajur de mesa com cúpula.)\n- Sofá (Móveis) [parece já estar cadastrado: Sofá de 3 lugares]\n"
                              "Nada foi cadastrado. Mostre à pessoa e cadastre os que ela quiser (o valor é ela quem diz): com as fotos, "
                              "inventario_cadastrar_por_foto com itens, um por coisa, cada um com fotos [o número da foto]; sem as fotos, "
                              "inventario_cadastrar_itens.")
        c = ia.call_args.args[0]
        self.assertEqual((c["mode"], c["room"], c["hint"]), ("multi", "sala", "a estante"))
        self.assertEqual((len(self.store.data["items"]), set(os.listdir(S.PHOTOS_DIR))), antes, "nada cadastrado e a foto lida não fica guardada")
        with mock.patch.object(S, "ai_identify", return_value={"items": []}):
            self.assertIn("não reconheceu nenhum item", F.chamar(S, "ler_arquivo", {}, ANA, "CorrerIA", anexo=self.FOTO))
        with mock.patch.object(S, "ai_identify", side_effect=S.ApiError(502, "A IA não devolveu resposta.")):
            with self.assertRaises(F.ErroFerramenta) as cm:
                F.chamar(S, "ler_arquivo", {}, ANA, "CorrerIA", anexo=self.FOTO)
        self.assertIn("sem inventar o que há nelas", str(cm.exception))
        self.assertEqual(set(os.listdir(S.PHOTOS_DIR)), antes[1], "nem quando a leitura falha")
        self.store.settings["ai"] = False
        with self.assertRaises(F.ErroFerramenta) as cm:
            F.chamar(S, "ler_arquivo", {}, ANA, "CorrerIA", anexo=self.FOTO)
        self.assertIn("A IA do InventarIA está desligada", str(cm.exception))

    def test_categoria_que_nao_existe_nao_trava_o_cadastro(self):
        """1.94.0 (o dono, depois do Sim: "Não deu: Categoria não encontrada: Consumíveis"): fica em Outros, dos dois lados;
        ao editar, o erro continua dizendo as que há."""
        F.chamar(S, "cadastrar_itens", {"comodo": "Consumíveis", "itens": [{"nome": "Protetor solar", "categoria": "Consumíveis", "duracao_dias": 60}]}, ANA, "CorrerIA")
        F.chamar(S, "cadastrar_itens", {"comodo": "sala", "itens": [{"nome": "Coisa", "categoria": "Não existe"}]}, ANA, "CorrerIA")
        por = {i["name"]: i for i in self.store.data["items"]}
        self.assertEqual((por["Protetor solar"]["cat"], por["Protetor solar"]["dur"], por["Coisa"]["cat"]), (S.CONS_OUTROS, 60, "outros"))
        with self.assertRaises(F.ErroFerramenta) as cm:
            F.chamar(S, "editar_item", {"id": por["Coisa"]["id"], "categoria": "Não existe"}, ANA, "CorrerIA")
        self.assertIn("Categoria não encontrada: Não existe. As categorias:", str(cm.exception))

    def test_a_categoria_que_nao_existe_e_dita(self):
        """1.226.1: o item ia para Outros sem dizer nada."""
        cad = lambda *itens: F.chamar(S, "cadastrar_itens", {"comodo": "Escritório", "itens": list(itens)}, ANA, "Conversa")  # noqa: E731
        self.assertIn(" A categoria Cozinhaa não existe: ficou em Outros.", cad({"nome": "Copo", "categoria": "Cozinhaa"}))
        self.assertIn(" As categorias Cozinhaa, Salão não existem: ficaram em Outros.",
                      cad({"nome": "Vaso", "categoria": "Cozinhaa"}, {"nome": "Jarra", "categoria": "Cozinhaa"}, {"nome": "Mesa", "categoria": "Salão"}))
        for certo in ({"nome": "Quadro"}, {"nome": "Tapete", "categoria": "outros"}):
            self.assertNotIn("Outros", cad(certo))

    def test_ler_arquivo_de_consumiveis_traz_so_eles(self):
        """1.94.0 (o dono, na etapa dos consumíveis de uma ronda, com a foto dos cremes: veio o gabinete, a cuba e uma toalha, pedindo
        valor): com consumiveis: true a leitura é a dos consumíveis, com a duração estimada e os que já existem; sem valor."""
        self.assertEqual(F.POR_NOME["ler_arquivo"]["entrada"]["properties"]["consumiveis"]["type"], "boolean")
        self.foto({"comodo": "Consumíveis", "nome": "Creme para as mãos", "duracao_dias": 90})
        antes = len(self.store.data["items"])
        p = S.ai_prompt("multi", None, "", consumivel=True)
        self.assertIn("Liste só os consumíveis da foto", p)
        self.assertIn("Ignore os móveis, a louça, as toalhas", p)
        self.assertIn('"dur": quantos dias', p)
        for fora in ("Liste cada objeto da foto que valha a pena catalogar", '- "value"', '- "qty"', '"room"', "Itens já cadastrados"):
            self.assertNotIn(fora, p)
        lido = {"items": [{"name": "Loção corporal", "details": "Loção hidratante.\n200 ml.", "cat": "c-higiene", "dur": 90},
                          {"name": "creme para as maos", "details": "", "cat": "nada", "dur": 0}]}
        with mock.patch.object(S, "ai_identify", return_value={"items": S.clean_ai_items(lido, None, consumivel=True)}) as ia:
            txt = F.chamar(S, "ler_arquivo", {"consumiveis": True, "comodo": "Banheiro"}, ANA, "CorrerIA", anexo=self.FOTO)
        c = ia.call_args.args[0]
        self.assertEqual((c["mode"], c["consumivel"], "room" in c), ("multi", True, False))
        linhas = txt.split("\n")
        self.assertEqual(linhas[0], "Na foto (lida pela IA do InventarIA) há 2 consumíveis:")
        self.assertIn("Loção hidratante. 200 ml.; duração estimada: 90 dias)", linhas[1])
        self.assertEqual(linhas[2], "- creme para as maos (Outros) [já está nos consumíveis: Creme para as mãos]")
        self.assertIn("São todos consumíveis: não pergunte se são bens nem peça valor.", linhas[3])
        self.assertNotIn("o valor é ela quem diz", txt)
        self.assertEqual(len(self.store.data["items"]), antes)
        # o cômodo «Consumíveis» diz o mesmo; a leitura de verdade (a IA simulada) também vai pelos consumíveis
        with mock.patch.object(S, "AI_MOCK", True):
            txt = F.chamar(S, "ler_arquivo", {"comodo": "consumíveis"}, ANA, "CorrerIA", anexo=self.FOTO)
        self.assertIn("há 2 consumíveis:\n- Pasta térmica (", txt)
        self.assertIn("[já está nos consumíveis: Creme para as mãos]", txt)
        self.store.settings["consumiveis"] = False
        with self.assertRaises(F.ErroFerramenta) as cm:
            F.chamar(S, "ler_arquivo", {"consumiveis": True}, ANA, "CorrerIA", anexo=self.FOTO)
        self.assertIn("Os consumíveis estão desligados", str(cm.exception))

    def test_erros_que_dizem_o_que_fazer(self):
        with self.assertRaises(F.ErroFerramenta) as cm:
            self.foto({"comodo": "sala"}, anexo=None)
        self.assertIn("Não chegou nenhuma foto", str(cm.exception))
        self.store.settings["ai"] = False
        with self.assertRaises(F.ErroFerramenta) as cm:
            self.foto({"comodo": "sala"})
        self.assertIn("a IA do InventarIA está desligada", str(cm.exception))
        self.store.settings["ai"] = True
        for volta, parte in (({"items": []}, "Não reconheci nada na foto"), (S.ApiError(502, "A IA não devolveu resposta."), "Não consegui ler a foto")):
            with mock.patch.object(S, "ai_identify", **({"side_effect": volta} if isinstance(volta, Exception) else {"return_value": volta})):
                with self.assertRaises(F.ErroFerramenta) as cm:
                    self.foto({"comodo": "sala"})
            self.assertIn(parte, str(cm.exception))
            self.assertIn("Pergunte o nome", str(cm.exception))
        with self.assertRaises(F.ErroFerramenta) as cm:
            self.foto({"comodo": "sala", "nome": "X"}, anexo={"b64": "data:image/png;base64,iVBORw0KGgo="})
        self.assertIn("JPG", str(cm.exception))


if __name__ == "__main__":
    unittest.main()


class AcabaEmDias(Base):
    """1.111.0 (a etapa Acabam esta semana das rondas do CorrerIA): buscar_itens com acaba_em_dias, pelo Dura até."""

    def test_so_os_que_acabam_ate_la_na_ordem(self):
        a = self.consumivel("Creme A", dur=10)
        b = self.consumivel("Creme B", dur=3)
        c = self.consumivel("Creme C", dur=200)
        d = self.consumivel("Creme D")  # sem duração
        velho = self.consumivel("Creme velho", dur=5)
        for it, quando in ((a, "2026-11-01"), (b, "2026-11-01"), (c, "2026-11-01"), (velho, "2026-10-01")):
            self.store.item(it["id"])["durAt"] = quando + "T08:00:00"
        with mock.patch.dict(os.environ, {"INV_HOJE": "2026-11-05"}):
            r = self.json("buscar_itens", {"acaba_em_dias": 7})
            self.assertEqual([i["nome"] for i in r["itens"]], ["Creme velho", "Creme B", "Creme A"], "os que já acabaram também, o que acaba antes primeiro")
            self.assertEqual(r["itens"][1]["dura_ate"], "2026-11-04")
            self.assertEqual([i["nome"] for i in self.json("buscar_itens", {"acaba_em_dias": 0})["itens"]], ["Creme velho", "Creme B"])
            self.assertEqual([i["nome"] for i in self.json("buscar_itens", {"acaba_em_dias": 7, "ordem": "nome"})["itens"]], ["Creme A", "Creme B", "Creme velho"])
            todos = [i["nome"] for i in self.json("buscar_itens", {"comodo": "Consumíveis", "ordem": "acaba"})["itens"]]
            self.assertEqual(todos[-1], "Creme D", "sem duração, no fim")
        for ruim in (-1, 3651, 1.5, True, "7"):
            self.erro("buscar_itens", {"acaba_em_dias": ruim}, "acaba_em_dias")
        self.erro("buscar_itens", {"ordem": "x"}, "acaba")
        self.assertNotIn(d["id"], [i["id"] for i in self.json("buscar_itens", {"acaba_em_dias": 3650})["itens"]])
        # 1.215.0 (o dono: "filtros por data também precisam de um Outro."): um período qualquer, com os dois dias, como na tela
        nomes = lambda **k: [i["nome"] for i in self.json("buscar_itens", k)["itens"]]  # noqa: E731
        self.assertEqual(nomes(acaba_de="2026-11-04", acaba_ate="2026-11-11"), ["Creme B", "Creme A"], "os que acabaram antes ficam fora")
        self.assertEqual(nomes(acaba_de="04/11/2026", acaba_ate="04/11/2026"), ["Creme B"], "um dia só; a data também como na tela")
        self.assertEqual(nomes(acaba_ate="2026-11-04"), ["Creme velho", "Creme B"])
        self.assertEqual(nomes(acaba_de="2026-11-05", ordem="nome"), ["Creme A", "Creme C"], "sem o fim, daqui em diante")
        self.erro("buscar_itens", {"acaba_de": "2026-11-12", "acaba_ate": "2026-11-11"}, "acaba_de é depois de acaba_ate.")
        for campo in ("acaba_de", "acaba_ate"):
            for ruim in ("ontem", "2026-02-31", 7):
                self.erro("buscar_itens", {campo: ruim}, f"{campo}: uma data, AAAA-MM-DD.")


class Agora117(Base):
    """1.117.0 (o dono, no CorrerIA: "colocar algumas coisas do tipo agora com os dados da tela cheia, para que o correria vire
    uma centralzinha de infos"): o agora, para o Agora do CorrerIA."""

    def test_os_que_acabam_e_as_garantias(self):
        cremes = [self.consumivel(n, dur=d) for n, d in (("Creme A", 10), ("Creme B", 3), ("Creme hoje", 4), ("Creme C", 200), ("Creme velho", 5))]
        for it, quando in zip(cremes, ("2026-11-01", "2026-11-01", "2026-11-01", "2026-11-01", "2026-10-01")):
            self.store.item(it["id"])["durAt"] = quando + "T08:00:00"
        self.consumivel("Sem duração")
        sala = next(r for r in self.store.data["rooms"] if not r.get("kind"))
        self.store.create_items([{"room": sala["id"], "name": "Lavadora Exemplo", "warranty": "2026-11-20"},
                                 {"room": sala["id"], "name": "Forno Exemplo", "warranty": "2027-06-01"}], "Ana")
        with mock.patch.dict(os.environ, {"INV_HOJE": "2026-11-05"}):
            r = self.json("agora")
        self.assertEqual(r["linhas"], [
            {"texto": "Creme velho", "detalhe": "acabou há 30 dias", "tom": "atrasado", "tipo": "consumivel"}, {"texto": "Creme B", "detalhe": "acabou ontem", "tom": "atrasado", "tipo": "consumivel"},
            {"texto": "Creme hoje", "detalhe": "acaba hoje", "tom": "hoje", "tipo": "consumivel"}, {"texto": "Creme A", "detalhe": "acaba em 6 dias", "tipo": "consumivel"},
            {"texto": "Lavadora Exemplo", "detalhe": "garantia acaba em 15 dias", "tipo": "garantia"}])
        self.assertEqual(r["total"], 5)
        self.assertEqual((F._dias_txt(1, "acabou", "acaba"), F._dias_txt(0, "acabou", "garantia acaba")), ("acaba amanhã", "garantia acaba hoje"))
        self.assertFalse(F.POR_NOME["agora"]["grava"])
        self.store.settings["consumiveis"] = False
        with mock.patch.dict(os.environ, {"INV_HOJE": "2026-11-20"}):
            r = self.json("agora")
        self.assertEqual(r["linhas"], [{"texto": "Lavadora Exemplo", "detalhe": "garantia acaba hoje", "tom": "hoje", "tipo": "garantia"}], "os consumíveis desligados somem")
