"""1.181.0 (o dono: «gráficos que realmente importam, que tragam coisas boas ou ruins»; «Gostei de todas as sugestões, faça
todas»): as contas do graficos.py (o que acaba e quando, as garantias vencendo, os amados × odiados e a depreciação dos bens),
cada uma com a frase do sinal; o PDF com os mesmos; a ferramenta indicadores do CorrerIA (só o que está ligado, o mensal do
log, o graficos compacto); o log de cada mês. 1.182.0: as garantias de 30 dias, o consumo do mês contra a média e o mensal
dos 12 meses tirado das datas dos itens (o log só para o que não tem data). 1.185.0: os valiosos sem foto ou nota. Casa e
nomes inventados."""
import json
import os
import re
import tempfile
import unittest
import zlib
from datetime import date
from unittest import mock

from _boot import UnitBase, server as S

import ferramentas as F
import graficos as G
import relatorio

HOJE = date(2026, 12, 9)  # uma quarta-feira: a semana vai até o domingo, 13/12


def cons(nome, fim="", **kw):
    return {"id": "c-" + nome.lower().replace(" ", "-"), "name": nome, "fim": fim, **kw}


def fim_de(it):
    return it.get("fim", "")


def dias(it):
    return (date.fromisoformat(it["warranty"]) - HOJE).days if it.get("warranty") else None


class Acaba(unittest.TestCase):
    def test_os_grupos_e_a_frase_ruim(self):
        a = G.acaba([cons("Pilhas", "2026-12-01"), cons("Sabonete", "2026-12-12"), cons("Detergente", "2026-12-20"),
                     cons("Filtro", "2027-03-01"), cons("Vela")], HOJE, fim_de)
        self.assertEqual([(g["id"], g["n"]) for g in a["grupos"]],
                         [("acabou", 1), ("esta_semana", 1), ("semana_que_vem", 1), ("este_mes", 0), ("mes_que_vem", 0), ("depois", 1)])
        self.assertEqual((a["frase"], a["sinal"]), ("1 consumível já acabou: hora de comprar de novo.", "ruim"))
        self.assertEqual((a["em14"], a["total"], a["sem"]), (["Sabonete", "Detergente"], 4, 1))

    def test_esta_semana_e_o_bom(self):
        a = G.acaba([cons("Sabonete", "2026-12-12"), cons("Pasta", "2026-12-13")], HOJE, fim_de)
        self.assertEqual((a["frase"], a["sinal"]), ("2 consumíveis acabam esta semana.", "ruim"))
        a = G.acaba([cons("Filtro", "2027-03-01"), cons("Detergente", "2026-12-20")], HOJE, fim_de)
        self.assertEqual((a["frase"], a["sinal"]), ("Nada acaba esta semana: o próximo, Detergente, dura até 20/12.", "bom"))
        self.assertIsNone(G.acaba([cons("Vela")], HOJE, fim_de), "sem nenhum com duração, sem gráfico")
        self.assertEqual(G.acaba([cons("Pilhas", "2026-12-01"), cons("Sal", "2026-11-01")], HOJE, fim_de)["frase"],
                         "2 consumíveis já acabaram: hora de comprar de novo.")


class Garantias(unittest.TestCase):
    ITENS = [{"id": "tv", "name": "TV da sala", "warranty": "2027-01-08", "anexos": [{"file": "a" * 24 + ".pdf", "nome": "Nota da TV.pdf"}]},
             {"id": "geladeira", "name": "Geladeira", "warranty": "2026-12-09"},
             {"id": "notebook", "name": "Notebook", "warranty": "2027-06-01"},
             {"id": "ventilador", "name": "Ventilador", "warranty": "2026-12-01"},
             {"id": "sofa", "name": "Sofá"}]

    def test_as_dos_proximos_90_dias(self):
        g = G.garantias(self.ITENS, HOJE, dias, lambda it: (it.get("anexos") or [None])[0])
        self.assertEqual([(x["nome"], x["dias"]) for x in g["linhas"]], [("Geladeira", 0), ("TV da sala", 30)])
        self.assertEqual(g["linhas"][1]["anexo"]["nome"], "Nota da TV.pdf")
        self.assertNotIn("anexo", g["linhas"][0])
        self.assertEqual((g["frase"], g["sinal"], g["total"], g["com_anexo"]),
                         ("2 garantias acabam nos próximos 90 dias; a primeira, Geladeira, hoje.", "ruim", 4, 1))

    def test_uma_nenhuma_e_sem_garantia(self):
        g = G.garantias(self.ITENS[:1], HOJE, dias)
        self.assertEqual(g["frase"], "1 garantia acaba nos próximos 90 dias: TV da sala, em 08/01.")
        self.assertNotIn("anexo", g["linhas"][0], "sem o anexo_de (os Anexos desligados)")
        g = G.garantias(self.ITENS[2:4], HOJE, dias)
        self.assertEqual((g["linhas"], g["frase"], g["sinal"]), ([], "Nenhuma garantia acaba nos próximos 90 dias.", "bom"))
        self.assertIsNone(G.garantias(self.ITENS[4:], HOJE, dias))

    def test_o_mensal_pelas_datas(self):
        """1.182.0: no fim de cada um dos 11 meses de antes, quantas acabavam em 30 e em 90 dias."""
        g = G.garantias(self.ITENS, HOJE, dias)
        self.assertEqual(list(g["mensal"]), [f"2026-{m:02d}" for m in range(1, 12)])
        # 30/11: a Geladeira (09/12) e o Ventilador (01/12) em 30 dias; a TV (08/01) em 90
        self.assertEqual(g["mensal"]["2026-11"], {"garantias_30_dias": 2, "garantias_90_dias": 3})
        # 31/08: nenhuma (o Ventilador, o mais perto, a 92 dias); 30/09: o Ventilador e a Geladeira em 90 dias
        self.assertEqual(g["mensal"]["2026-08"], {"garantias_30_dias": 0, "garantias_90_dias": 0})
        self.assertEqual(g["mensal"]["2026-09"], {"garantias_30_dias": 0, "garantias_90_dias": 2})
        self.assertEqual(G.meses_antes(date(2026, 3, 31), 2), [("2026-01", date(2026, 1, 31)), ("2026-02", date(2026, 2, 28))])


class Valiosos(unittest.TestCase):
    """1.185.0 (o dono: o gráfico «valiosos sem foto ou nota»): os de R$ 1 mil ou mais sem foto ou sem anexo."""
    NOTA = [{"file": "b" * 24 + ".pdf", "nome": "Nota.pdf"}]
    ITENS = [{"id": "tv", "name": "TV da sala", "value": 3500, "photos": ["tv.jpg"]},
             {"id": "note", "name": "Notebook da Ana", "value": 4200, "anexos": NOTA},
             {"id": "bici", "name": "Bicicleta do Beto", "value": 1500},
             {"id": "gel", "name": "Geladeira", "value": 2800, "photos": ["gel.jpg"], "anexos": NOTA},
             {"id": "mesa", "name": "Mesa", "value": 1000, "photos": ["mesa.jpg"], "anexos": NOTA},
             {"id": "abajur", "name": "Abajur", "value": 300}]

    def v(self, its, nota=True):
        return G.valiosos(its, lambda it: it["value"], nota, lambda it: "Sala")

    def test_o_mais_caro_primeiro_com_o_que_falta(self):
        v = self.v(self.ITENS)
        self.assertEqual([(x["nome"], x["v"], x["falta"], x["sala"]) for x in v["linhas"]],
                         [("Notebook da Ana", 4200, "sem foto", "Sala"), ("TV da sala", 3500, "sem nota", "Sala"),
                          ("Bicicleta do Beto", 1500, "sem foto e nota", "Sala")])
        self.assertEqual((v["total"], v["soma"], v["sinal"]), (5, 9200, "ruim"), "a de R$ 1 mil conta; o abajur, não")
        self.assertEqual(v["frase"], "3 itens de R$ 1 mil ou mais estão sem foto ou nota, R$ 9.200 ao todo; o mais caro, Notebook da Ana.")
        self.assertEqual(G.titulo_valiosos(v), "Valiosos sem foto ou nota")
        # sem os Anexos, só a foto conta
        v = self.v(self.ITENS, nota=False)
        self.assertEqual([(x["nome"], x["falta"]) for x in v["linhas"]], [("Notebook da Ana", "sem foto"), ("Bicicleta do Beto", "sem foto")])
        self.assertEqual(v["frase"], "2 itens de R$ 1 mil ou mais estão sem foto, R$ 5.700 ao todo; o mais caro, Notebook da Ana.")
        self.assertEqual(G.titulo_valiosos(v), "Valiosos sem foto")

    def test_um_todos_em_dia_e_nenhum_valioso(self):
        self.assertEqual(self.v(self.ITENS[:1])["frase"], "TV da sala, de R$ 3.500, está sem nota.")
        ok = self.v(self.ITENS[3:4])
        self.assertEqual((ok["linhas"], ok["frase"], ok["sinal"]), ([], "O item de R$ 1 mil ou mais tem foto e nota.", "bom"))
        self.assertEqual(self.v(self.ITENS[3:5])["frase"], "Os 2 itens de R$ 1 mil ou mais têm foto e nota.")
        self.assertEqual(self.v(self.ITENS[:1], nota=False)["frase"], "O item de R$ 1 mil ou mais tem foto.")
        self.assertIsNone(self.v(self.ITENS[5:]), "nenhum de R$ 1 mil ou mais: sem o gráfico")
        self.assertIsNone(self.v([]))


class Gostos(unittest.TestCase):
    CATS = {"c-limpeza": "Limpeza", "c-higiene": "Higiene e cuidados", "c-outros": "Outros"}

    def test_odiado_em_uso_e_por_categoria(self):
        cs = [cons("Sabão Sol", cat="c-limpeza", gosto={"v": "amei"}), cons("Detergente Lua", cat="c-limpeza", gosto={"v": "odiei", "by": "EconomIA"}),
              cons("Creme Mar", cat="c-higiene", gosto={"v": "amei", "por": "não resseca"}), cons("Velho", cat="c-limpeza", gosto={"v": "odiei"}, archived=True),
              cons("Sem marca", cat="nada"), cons("Pilha", cat="sumiu", gosto={"v": "amei"})]
        s = G.gostos(cs, [{"tipo": "marca", "nome": "Marca Azul", "by": "EconomIA"}], [{"tipo": "produto", "nome": "Esponja Cinza"}], self.CATS)
        self.assertEqual(s["linhas"], [{"nome": "Limpeza", "a": 1, "o": 2}, {"nome": "Higiene e cuidados", "a": 1, "o": 0},
                                       {"nome": "Outros", "a": 1, "o": 0}, {"nome": "Marcas", "a": 1, "o": 0}, {"nome": "Produtos", "a": 0, "o": 1}])
        self.assertEqual((s["amados"], s["odiados"], s["economia"], s["em_uso"]), (4, 3, 2, ["Detergente Lua"]))
        self.assertEqual((s["frase"], s["sinal"]), ("Detergente Lua é odiado e ainda está em uso: troque no Substituir.", "ruim"))

    def test_varios_em_uso_nenhum_e_nada(self):
        od = [cons("A", gosto={"v": "odiei"}), cons("B", gosto={"v": "odiei"})]
        self.assertEqual(G.gostos(od, [], [], self.CATS)["frase"], "2 odiados ainda estão em uso: troque no Substituir.")
        s = G.gostos([cons("A", gosto={"v": "amei"})], [], [], self.CATS)
        self.assertEqual((s["frase"], s["sinal"]), ("Nada do que vocês odeiam está em uso: 1 amado e 0 odiados.", "bom"))
        self.assertIsNone(G.gostos([cons("A"), cons("B", gosto={"v": "talvez"})], [], [], self.CATS))


class Depreciacao(unittest.TestCase):
    def test_perde_ganha_e_fica(self):
        bens = [{"id": "carro", "name": "Carro", "cat": "veiculos", "value": 50000, "valueAt": "2026-06-09"},
                {"id": "zero", "name": "Sem valor", "cat": "veiculos", "value": 0}]
        d = G.depreciacao(bens, lambda it: 10, HOJE, S.valor_hoje)
        self.assertEqual(len(d["serie"]), 24)
        self.assertEqual((d["serie"][0]["mes"], d["serie"][11]["mes"], d["serie"][23]["mes"]), ("2026-01", "2026-12", "2027-12"))
        self.assertEqual([x["v"] for x in d["serie"][:5]], [0, 0, 0, 0, 0], "antes do dia do valor, o bem não conta")
        self.assertEqual(d["serie"][5]["v"], 50000, "no dia do valor, o valor")
        self.assertFalse(d["serie"][11].get("previsao"))
        self.assertTrue(all(x.get("previsao") for x in d["serie"][12:]))
        agora, ano = round(S.valor_hoje(50000, "2026-06-09", 10, HOJE), 2), round(S.valor_hoje(50000, "2026-06-09", 10, date(2027, 12, 9)), 2)
        self.assertEqual((d["hoje"], d["ano"], d["n"]), (agora, ano, 1))
        self.assertEqual(d["frase"], f"Os bens perdem {relatorio.brl(agora - ano, False)} (10%) nos próximos 12 meses: de "
                                     f"{relatorio.brl(agora, False)} para {relatorio.brl(ano, False)}.")
        self.assertEqual(d["sinal"], "ruim")
        d = G.depreciacao([dict(bens[0], cat="imoveis")], lambda it: -3, HOJE, S.valor_hoje)
        self.assertEqual(d["sinal"], "bom")
        self.assertTrue(d["frase"].startswith("Os bens ganham R$ "))
        d = G.depreciacao(bens[:1], lambda it: 0, HOJE, S.valor_hoje)
        self.assertEqual((d["frase"], d["sinal"]), ("Os bens não perdem valor nos próximos 12 meses.", "neutro"))
        # 1.182.0: o mensal pelas datas: do mês do valor em diante, o valor no fim do mês e quanto perdia em 12 meses
        d = G.depreciacao(bens, lambda it: 10, HOJE, S.valor_hoje)
        self.assertEqual(list(d["mensal"]), [f"2026-{m:02d}" for m in range(6, 12)], "antes do dia do valor, o mês fica de fora")
        fim = date(2026, 8, 31)
        v, v12 = S.valor_hoje(50000, "2026-06-09", 10, fim), S.valor_hoje(50000, "2026-06-09", 10, date(2027, 8, 31))
        self.assertEqual(d["mensal"]["2026-08"], {"bens_valor_hoje": round(v), "bens_12_meses": round(v12 - v)})
        self.assertIsNone(G.depreciacao(bens[1:], lambda it: 10, HOJE, S.valor_hoje))

    def test_mes_mais(self):
        self.assertEqual(G.mes_mais(date(2026, 1, 31), 1), date(2026, 2, 28))
        self.assertEqual(G.mes_mais(date(2026, 12, 9), -11), date(2026, 1, 9))
        self.assertEqual(G.mes_mais(date(2026, 12, 31), 2), date(2027, 2, 28))


class Consumo(unittest.TestCase):
    def test_comprados_no_mes(self):
        """1.182.0: os consumíveis comprados este mês (novos ou repostos: o dia de onde o Dura até conta; sem ele, o cadastro)."""
        cs = [cons("Sabão Sol", durAt="2026-12-02T10:00:00-03:00", createdAt="2026-01-05T10:00:00-03:00"), cons("Café", createdAt="2026-12-08T09:00:00-03:00"),
              cons("Pilhas", durAt="2026-11-30T22:00:00-03:00"), cons("Vela"), cons("Amanhã", durAt="2026-12-10T08:00:00-03:00")]
        c = G.consumo(cs, HOJE)
        self.assertEqual(c, {"n": 2, "nomes": ["Café", "Sabão Sol"]}, "o mais recente primeiro; o de amanhã e o do mês passado, não")
        self.assertEqual(G.comprado_em(cs[0]), date(2026, 12, 2))
        self.assertIsNone(G.comprado_em(cs[3]))
        self.assertEqual(G.consumo([cons("Vela")], HOJE), {"n": 0, "nomes": []})
        self.assertIsNone(G.consumo([], HOJE), "sem consumível, sem o número")


def ctx_cheio():
    a = G.acaba([cons("Pilhas", "2026-12-01"), cons("Sabonete", "2026-12-12"), cons("Detergente", "2026-12-20"), cons("Filtro", "2027-03-01")], HOJE, fim_de)
    g = G.garantias(Garantias.ITENS, HOJE, dias, lambda it: (it.get("anexos") or [None])[0])
    s = G.gostos([cons("Sabão Sol", cat="c-limpeza", gosto={"v": "amei"}), cons("Detergente Lua", cat="c-limpeza", gosto={"v": "odiei"})],
                 [], [{"tipo": "marca", "nome": "Marca Azul"}], Gostos.CATS)
    d = G.depreciacao([{"id": "carro", "cat": "veiculos", "value": 50000, "valueAt": "2025-01-09"}], lambda it: 10, HOJE, S.valor_hoje)
    c = G.consumo([cons("Sabão Sol", durAt="2026-12-02"), cons("Café", durAt="2026-12-08"), cons("Sal", durAt="2026-10-01")], HOJE)
    v = G.valiosos(Valiosos.ITENS, lambda it: it["value"], True, lambda it: "Sala")
    return {"acaba": a, "garantias": g, "valiosos": v, "gostos": s, "deprec": d, "consumo": c}


class Pdf(unittest.TestCase):
    def test_o_pdf_com_os_graficos_novos(self):
        novos = G.para_pdf(ctx_cheio())
        self.assertEqual([g["titulo"] for g in novos], ["O que acaba e quando", "Garantias vencendo", "Valiosos sem foto ou nota", "Amados × odiados",
                                                    "Depreciação dos bens"])
        self.assertEqual(novos[2]["linhas"][0], {"nome": "Notebook da Ana", "sub": "Sala", "v": 4200, "pv": "sem foto"})
        self.assertEqual(novos[0]["linhas"][0], {"nome": "Já acabou", "sub": "Pilhas", "v": 1})
        self.assertEqual({k: novos[1]["linhas"][1][k] for k in ("nome", "sub", "txt", "pv")}, {"nome": "TV da sala", "sub": "com anexo", "txt": "08/01", "pv": "30 dias"})
        self.assertEqual(novos[1]["linhas"][0]["pv"], "hoje")
        rooms = [{"id": "sala", "name": "Sala", "code": "SAL", "order": 0}]
        items = [{"id": "s1", "room": "sala", "seq": 1, "name": "Sofá", "cat": "moveis", "value": 1000, "qty": "1"}]
        d = relatorio.dados(rooms, items, {"moveis": "Móveis"}, novos=novos,
                            consumiveis=[{"id": "c1", "room": "cons", "seq": 1, "name": "Sabonete", "cat": "c-higiene", "dur": 30}],
                            cons_room={"id": "cons", "name": "Consumíveis", "code": "CON", "kind": "consumiveis"}, cons_cats={"c-higiene": "Higiene"})
        self.assertEqual([g["titulo"] for g in d["graficos"]][:5], [g["titulo"] for g in novos], "no começo")
        self.assertNotIn("Consumíveis", [g["titulo"] for g in d["graficos"]], "o Consumíveis por categoria saiu (só contava)")
        for g in novos:
            self.assertGreater(relatorio.altura(g), 34 + 12, g["titulo"])
            self.assertEqual(relatorio.partes(g, 300), [g], "um gráfico novo não se divide")
        raw = relatorio.gerar_pdf(d)
        txt = b"\n".join(zlib.decompress(m.group(1)) for m in re.finditer(rb"stream\n(.*?)\nendstream", raw, re.S))
        for t in (b"O que acaba e quando", b"Garantias vencendo", b"Deprecia", b"hora de comprar de novo", b"com anexo", b"hoje",
                  b"1 amado", b"previs", b"Valiosos sem foto ou nota", b"sem foto e nota"):
            self.assertIn(t, txt, t)
        self.assertIn(b"0.702 0.149 0.118 rg", txt, "a frase ruim em vermelho")
        self.assertEqual(relatorio.icone_de("Garantias vencendo", relatorio.IC_GRAFICO), relatorio.ICONES["receipt"])
        self.assertEqual(relatorio.icone_de("Valiosos sem foto", relatorio.IC_GRAFICO), relatorio.ICONES["image"], "o da tela")

    def test_partes_e_frase(self):
        self.assertEqual(relatorio.frase_linhas({"titulo": "x"}), [])
        longa = {"frase": "palavra " * 200, "sinal": "ruim"}
        self.assertEqual(len(relatorio.frase_linhas(longa)), 3, "até 3 linhas")


class Indicadores(unittest.TestCase):
    def test_itens_mensal_e_graficos(self):
        ctx = ctx_cheio()
        log = {"meses": {f"2026-{m:02d}": {"acabam_14_dias": m, "garantias_90_dias": 99, "zz_desligado": 1, "ok": True} for m in range(1, 12)}
               | {"2025-01": {"acabam_14_dias": 9}, "2024-12": {"x": 1}, "2026-05": "estragado"}}
        out = G.indicadores(ctx, HOJE, log)
        self.assertEqual((out["app"], out["em"]), ("inventario", "2026-12-09"))
        ids = {x["id"]: x for x in out["itens"]}
        self.assertEqual(list(ids), ["consumiveis_acabaram", "acabam_14_dias", "consumo_mes", "garantias_30_dias", "garantias_90_dias",
                                     "valiosos_sem_foto_ou_nota", "odiados_em_uso", "amados", "odiados", "bens_valor_hoje", "bens_12_meses"])
        self.assertEqual({k: ids["valiosos_sem_foto_ou_nota"][k] for k in ("titulo", "valor", "unidade", "sinal", "detalhe")},
                         {"titulo": "Itens de R$ 1 mil ou mais sem foto ou nota", "valor": 3, "unidade": "itens", "sinal": "ruim",
                          "detalhe": "Notebook da Ana, TV da sala, Bicicleta do Beto"})
        tudo_ok = G.itens({"valiosos": G.valiosos(Valiosos.ITENS[3:5], lambda it: it["value"], False)})[0]
        self.assertEqual((tudo_ok["titulo"], tudo_ok["valor"], tudo_ok["sinal"], tudo_ok["detalhe"]),
                         ("Itens de R$ 1 mil ou mais sem foto", 0, "bom", "os 2 têm foto"))
        self.assertEqual((ids["acabam_14_dias"]["valor"], ids["acabam_14_dias"]["detalhe"], ids["acabam_14_dias"]["sinal"]), (2, "Sabonete, Detergente", "ruim"))
        self.assertEqual(ids["garantias_90_dias"]["detalhe"], "Geladeira em 09/12; TV da sala em 08/01")
        # 1.182.0: as de 30 dias
        self.assertEqual({k: ids["garantias_30_dias"][k] for k in ("valor", "unidade", "sinal", "detalhe")},
                         {"valor": 2, "unidade": "garantias", "sinal": "ruim", "detalhe": "Geladeira em 09/12; TV da sala em 08/01"})
        self.assertEqual((ids["odiados_em_uso"]["valor"], ids["bens_12_meses"]["sinal"]), (1, "ruim"))
        self.assertTrue(all(x["sinal"] in ("bom", "ruim", "neutro") for x in out["itens"]))
        # o mensal: os 12 meses, o de hoje por último (parcial, os números de agora)
        self.assertEqual([m["mes"] for m in out["mensal"]], [f"2026-{m:02d}" for m in range(1, 13)], "os 12 meses (o 2025-01 ficou de fora)")
        nov, dez = out["mensal"][-2], out["mensal"][-1]
        self.assertEqual((dez.get("parcial"), dez["acabam_14_dias"], dez["garantias_30_dias"]), (True, 2, 2))
        self.assertNotIn("parcial", nov)
        self.assertEqual(nov["acabam_14_dias"], 11, "o que não tem data, do log")
        self.assertEqual((nov["garantias_30_dias"], nov["garantias_90_dias"]), (2, 3), "as garantias pelas datas, não pelo log (99)")
        self.assertIn("bens_valor_hoje", nov, "o valor dos bens pelas datas")
        self.assertNotIn("zz_desligado", nov, "o que não está ligado agora fica de fora")
        self.assertNotIn("ok", nov, "só números")
        self.assertEqual(set(out["mensal"][4]) - {"mes"}, {"garantias_30_dias", "garantias_90_dias", "bens_valor_hoje", "bens_12_meses"}, "um registro estragado: só as datas")
        # o consumo do mês: sem nenhum mês de antes no log, sem a média (neutro)
        self.assertEqual((ids["consumo_mes"]["valor"], ids["consumo_mes"]["sinal"]), (2, "neutro"))
        self.assertEqual(ids["consumo_mes"]["detalhe"], "Café, Sabão Sol; ainda sem a média dos meses de antes")
        self.assertNotIn("graficos", out)
        out = G.indicadores(ctx, HOJE, None, True)
        self.assertEqual([g["id"] for g in out["graficos"]], ["o_que_acaba", "garantias_vencendo", "valiosos_sem_foto_ou_nota", "amados_odiados", "depreciacao"])
        self.assertEqual(out["graficos"][2]["serie"][0], {"rotulo": "Notebook da Ana", "v": 4200, "falta": "sem foto"})
        self.assertTrue(all(len(g["serie"]) <= 24 and g["frase"] and g["pergunta"] for g in out["graficos"]))
        self.assertLess(len(json.dumps(out, ensure_ascii=False, separators=(",", ":")).encode()), 6000, "pequeno")
        self.assertEqual(len(out["mensal"]), 12, "sem o log, o mensal sai das datas")
        vazio = G.indicadores({"acaba": None, "garantias": None, "gostos": None, "deprec": None}, HOJE)
        self.assertEqual((vazio["itens"], vazio["mensal"]), ([], []))

    def test_o_consumo_contra_a_media(self):
        """1.182.0: o consumo_mes contra a média dos 3 meses fechados de antes (o log): acima de 10% a mais, ruim."""
        ctx = {"consumo": G.consumo([cons("A", durAt="2026-12-01"), cons("B", durAt="2026-12-02"), cons("C", durAt="2026-12-03")], HOJE)}
        log = {"meses": {"2026-07": {"consumo_mes": 40}, "2026-09": {"consumo_mes": 2}, "2026-10": {"consumo_mes": 1}, "2026-11": {"consumo_mes": 2}}}
        x = G.indicadores(ctx, HOJE, log)["itens"][0]
        self.assertEqual((x["id"], x["valor"], x["sinal"]), ("consumo_mes", 3, "ruim"))
        self.assertEqual(x["detalhe"], "C, B, A; média de 1,7 por mês (3 meses de antes)")
        log["meses"]["2026-11"]["consumo_mes"] = 6
        x = G.indicadores(ctx, HOJE, log)["itens"][0]
        self.assertEqual((x["sinal"], x["detalhe"]), ("bom", "C, B, A; média de 3 por mês (3 meses de antes)"))
        x = G.indicadores(ctx, HOJE, {"meses": {"2026-11": {"consumo_mes": 1}}})["itens"][0]
        self.assertEqual((x["sinal"], x["detalhe"]), ("ruim", "C, B, A; média de 1 por mês (1 mês de antes)"))

    def test_nomes_curtos(self):
        a = G.acaba([cons(f"Item {k}", "2026-12-01") for k in range(5)], HOJE, fim_de)
        self.assertEqual(G.itens({"acaba": a})[0]["detalhe"], "Item 0, Item 1, Item 2 e mais 2")

    def test_o_log(self):
        log = {}
        self.assertTrue(G.registrar(log, ctx_cheio(), HOJE))
        self.assertEqual(log["meses"]["2026-12"]["acabam_14_dias"], 2)
        self.assertEqual(log["meses"]["2026-12"]["consumo_mes"], 2)
        self.assertFalse(set(log["meses"]["2026-12"]) & G.DATADOS, "1.182.0: o que tem data não vai para o log")
        self.assertFalse(G.registrar(log, ctx_cheio(), HOJE), "os mesmos números: nada muda")
        log = {"meses": {f"{2020 + k // 12}-{k % 12 + 1:02d}": {"x": 1} for k in range(40)}}
        self.assertTrue(G.registrar(log, {"acaba": None}, date(2023, 4, 1)))
        self.assertEqual(len(log["meses"]), 36)
        self.assertFalse(G.registrar({"meses": []}, {}, HOJE), "sem números, nada")


class NoServidor(UnitBase):
    """O graficos_ctx segue as chaves daqui; a ferramenta indicadores só com algo ligado; o log no /data, 600."""

    def setUp(self):
        super().setUp()
        self.arq = os.path.join(tempfile.mkdtemp(prefix="inv-ger-"), "integracao.json")
        p = mock.patch.object(S, "GERENCIA_ARQ", self.arq)
        p.start()
        self.addCleanup(p.stop)
        S._ger.update(mtime=None, taxas=None)
        st = S.STORE
        st.data["rooms"] += [{"id": "bens", "name": "Bens", "code": "BEM", "kind": "bens", "order": 90},
                             {"id": "cons", "name": "Consumíveis", "code": "CON", "kind": "consumiveis", "order": 91}]
        st.data["items"] += [
            {"id": "bem-1", "room": "bens", "seq": 1, "name": "Carro da Carla", "cat": "veiculos", "value": 40000, "valueAt": "2025-11-04"},
            {"id": "con-1", "room": "cons", "seq": 1, "name": "Pilhas", "cat": "c-limpeza", "dur": 7, "durAt": "2026-10-01", "gosto": {"v": "odiei"}},
            {"id": "con-2", "room": "cons", "seq": 2, "name": "Sabão Sol", "cat": "c-limpeza", "dur": 30, "durAt": "2026-11-01", "gosto": {"v": "amei"}}]
        st.data["items"][0]["warranty"] = "2026-12-01"
        st.settings.update(consumiveis=True, bens=True, garantia=True)

    def taxas(self):
        with open(self.arq, "w", encoding="utf-8") as f:
            json.dump({"depreciacao": {"veiculos": 10}}, f)
        S.STORE.settings["deprec"] = True

    def test_o_ctx_segue_as_chaves(self):
        c = S.graficos_ctx()
        self.assertEqual(c["acaba"]["acabou"], 1)
        self.assertEqual(c["garantias"]["linhas"][0]["dias"], 27)
        self.assertEqual(c["gostos"]["em_uso"], ["Pilhas"])
        self.assertIsNone(c["deprec"], "sem o Valor de hoje")
        self.assertEqual([(x["id"], x["falta"], x["sala"]) for x in c["valiosos"]["linhas"]],
                         [("qua-005", "sem foto", "Quarto"), ("coz-007", "sem foto", "Cozinha"), ("qua-006", "sem foto", "Quarto")],
                         "só os itens da casa (o carro dos bens fica de fora); sem os Anexos, só a foto")
        S.STORE.settings["anexos"] = True
        v = S.graficos_ctx()["valiosos"]
        self.assertEqual((v["com_nota"], len(v["linhas"]), v["total"]), (True, 11, 11), "com os Anexos, os sem anexo também")
        self.taxas()
        self.assertEqual(S.graficos_ctx()["deprec"]["n"], 1)
        self.assertEqual(c["consumo"], {"n": 1, "nomes": ["Sabão Sol"]}, "comprado no mês de hoje (novembro)")
        next(i for i in S.STORE.data["items"] if i["id"] == "con-1")["durAt"] = "2026-11-02T10:00:00-03:00"
        S.STORE.data["items"].append({"id": "con-3", "room": "cons", "seq": 3, "name": "Vela", "cat": "c-limpeza", "createdAt": "2026-11-01T10:00:00-03:00",
                                      "archived": True})
        self.assertEqual(S.graficos_ctx()["consumo"], {"n": 2, "nomes": ["Pilhas", "Sabão Sol"]}, "reposto conta; o arquivado não")
        S.STORE.settings.update(consumiveis=False, garantia=False, bens=False, itens=False)
        self.assertEqual(S.graficos_ctx(), {"acaba": None, "garantias": None, "valiosos": None, "gostos": None, "deprec": None, "consumo": None,
                                            "recalls": None})

    def test_a_ferramenta(self):
        self.assertIn("indicadores", {f["nome"] for f in F.lista(S)})
        out = json.loads(F.chamar(S, "indicadores", {"graficos": True}, {"id": "person.ana", "nome": "Ana"}, "CorrerIA"))
        self.assertEqual(out["app"], "inventario")
        self.assertIn("graficos", out)
        d = next(f for f in F.lista(S) if f["nome"] == "indicadores")["descricao"]
        self.assertIn("garantias", d)
        self.assertNotIn("valor dos bens", d, "sem o Valor de hoje, a frase sai")
        self.assertNotIn("graficos", json.loads(F.chamar(S, "indicadores", {"graficos": "sim"}, None, "CorrerIA")), "só com true")
        S.STORE.settings.update(consumiveis=False, garantia=False)
        self.assertIn("indicadores", {f["nome"] for f in F.lista(S)}, "1.185.0: os itens da casa bastam (os valiosos)")
        self.assertIn("sem foto ou nota", next(f for f in F.lista(S) if f["nome"] == "indicadores")["descricao"])
        S.STORE.settings["itens"] = False
        self.assertNotIn("indicadores", {f["nome"] for f in F.lista(S)}, "nada ligado: sai da lista")
        with self.assertRaises(F.ErroFerramenta) as e:
            F.chamar(S, "indicadores", {}, None, "CorrerIA")
        self.assertIn("não há indicadores", str(e.exception))
        self.taxas()
        self.assertIn("indicadores", {f["nome"] for f in F.lista(S)}, "o Valor de hoje com os bens basta")

    def test_o_log_no_data(self):
        S.indicadores_registrar()
        with open(S.INDICADORES_ARQ, encoding="utf-8") as f:
            log = json.load(f)
        self.assertEqual(log["meses"]["2026-11"]["consumiveis_acabaram"], 1)
        if os.name == "posix":
            self.assertEqual(os.stat(S.INDICADORES_ARQ).st_mode & 0o777, 0o600)
        mensal = json.loads(F.chamar(S, "indicadores", {}, None, "CorrerIA"))["mensal"]
        self.assertEqual((mensal[-1]["mes"], mensal[-1]["parcial"], mensal[-1]["consumiveis_acabaram"]), ("2026-11", True, 1))
        self.assertEqual([m["mes"] for m in mensal[:2]], ["2025-12", "2026-01"], "as garantias pelas datas: os 12 meses")
        with mock.patch.object(S.graficos, "registrar", side_effect=RuntimeError("x")):
            S.indicadores_registrar()  # o log nunca derruba nada
        S._indicadores_em[0] = 0.0
        with mock.patch.object(S.threading, "Thread") as t:
            S.indicadores_talvez()
            S.indicadores_talvez()
        self.assertEqual(t.call_count, 1, "no máximo uma vez por hora")

    def test_o_pdf_do_servidor(self):
        self.taxas()

        class H:
            def send_bytes(self, st, body, tipo, hd):
                self.body = body
        h = H()
        S.r_relatorio_pdf(h, {"fotos": ["0"]})
        txt = b"\n".join(zlib.decompress(m.group(1)) for m in re.finditer(rb"stream\n(.*?)\nendstream", h.body, re.S))
        for t in (b"O que acaba e quando", b"Garantias vencendo", b"Deprecia"):
            self.assertIn(t, txt, t)


if __name__ == "__main__":
    unittest.main()
