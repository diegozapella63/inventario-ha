"""1.179.5 (o dono: «Revisar se as configurações de cada app ativam e desativam tudo relacionado a ela em todos os apps»;
depois da revisão: «Sim, todos»). A lista das ferramentas do CorrerIA segue as chaves daqui (a que depende de uma chave
desligada sai; as que ficam perdem os campos e as frases dela; chamada assim mesmo, diz por quê); o correria.json leva o
`recursos` (o que está ligado), gravado de novo quando muda; o que depende do GerencIA e do EconomIA diz por quê quando eles
não compartilham; com Usar bens desligado, nenhum pedido à Tabela FIPE; a IA desligada tira os sensores. Casa inventada."""
import json
import os
import tempfile
from unittest import mock

from _boot import UnitBase, server as S

import ferramentas as F

ANA = {"id": "person.ana", "nome": "Ana"}
RECURSOS = {"consumiveis", "bens", "areas", "novidades", "valor_hoje", "compras_economia", "ia", "zonas", "garantia", "anexos", "aparelhos"}


def props(sch, pre=""):
    out = set()
    for k, v in sch.get("properties", {}).items():
        out.add(pre + k)
        if v.get("type") == "array" and isinstance(v.get("items"), dict):
            out |= props(v["items"], pre + k + ".")
    return out


class Base(UnitBase):
    def setUp(self):
        super().setUp()
        pasta = tempfile.mkdtemp(prefix="inv-chaves-")
        self.ger = os.path.join(pasta, "gerencia.json")
        self.eco = os.path.join(pasta, "economia.json")
        self.mem = os.path.join(pasta, "memoria.json")
        for nome, arq in (("GERENCIA_ARQ", self.ger), ("ECONOMIA_ARQ", self.eco), ("RESOLVIA_ARQ", os.path.join(pasta, "resolvia.json")),
                          ("MEMORIA_APP_ARQ", self.mem)):
            if hasattr(S, nome):
                p = mock.patch.object(S, nome, arq)
                p.start()
                self.addCleanup(p.stop)
        S._ger.update(mtime=None, taxas=None)

    def liga(self, **kw):
        self.store.settings.update(kw)

    def lista(self):
        return {f["nome"]: f for f in F.lista(S)}

    def grava(self, arq, corpo):
        with open(arq, "w", encoding="utf-8") as f:
            json.dump(corpo, f)


class Lista(Base):
    def test_sem_o_servidor_todas(self):
        self.assertEqual([f["nome"] for f in F.lista()], [f["nome"] for f in F.FERRAMENTAS])

    def test_o_formato_continua_o_do_contrato(self):
        for f in F.lista(S):
            with self.subTest(f=f["nome"]):
                e = f["entrada"]
                self.assertTrue(set(e["required"]) <= set(e["properties"]))
                self.assertGreater(len(f["descricao"]), 30)
                self.assertLessEqual(len(f["descricao"]), 1500, "o CorrerIA corta em 1500")
                self.assertNotIn("  ", f["descricao"])

    def test_consumiveis_desligados_saem(self):
        self.liga(consumiveis=False)
        ls = self.lista()
        so_cons = {n for n, p in F.PRECISA.items() if "consumiveis" in p}
        self.assertFalse(so_cons & set(ls), "as dos consumíveis saem")
        b = ls["buscar_itens"]
        self.assertFalse({"acaba_em_dias", "acaba_de", "acaba_ate", "vencimento", "arquivados", "gosto", "usado_em"} & set(b["entrada"]["properties"]))
        self.assertNotIn("acaba", b["entrada"]["properties"]["ordem"]["enum"])
        for n in ("buscar_itens", "cadastrar_itens", "editar_item", "resumo", "agora", "mover_itens", "ver_item", "cadastrar_por_foto"):
            self.assertNotIn("onsum", ls[n]["descricao"], n)
        self.assertNotIn("itens.duracao_dias", props(ls["cadastrar_itens"]["entrada"]))
        self.assertIn("consumiveis", ls["mudar_opcoes"]["entrada"]["properties"], "o mudar_opcoes fica inteiro: é ele que liga")
        self.liga(consumiveis=True)
        ls = self.lista()
        self.assertTrue(so_cons - {"avaliar", "pareceres", "avaliar_varios"} <= set(ls))
        self.assertIn("acaba", ls["buscar_itens"]["entrada"]["properties"]["ordem"]["enum"])
        self.assertIn("itens.duracao_dias", props(ls["cadastrar_itens"]["entrada"]))

    def test_ia_desligada(self):
        self.liga(ai=False, consumiveis=True, news=True)
        ls = self.lista()
        for n in ("ler_arquivo", "avaliar", "pareceres", "avaliar_varios", "recursos", "buscar_recursos", "apagar_pesquisa", "novidades", "conferir_novidades"):
            self.assertNotIn(n, ls)
        self.liga(ai=True)
        self.assertTrue({"ler_arquivo", "avaliar", "recursos", "novidades"} <= set(self.lista()))

    def test_novidades_desligadas(self):
        self.liga(news=False, news_apps=True, news_pc=True)
        self.assertFalse({"novidades", "conferir_novidades", "apps_novidades", "apps_computador"} & set(self.lista()))
        self.liga(news=True)
        self.assertTrue({"novidades", "conferir_novidades", "apps_novidades", "apps_computador"} <= set(self.lista()))

    def test_bens_desligados(self):
        self.liga(bens=False, consumiveis=True)
        ls = self.lista()
        self.assertNotIn("fipe", ls)
        self.assertNotIn("itens.fipe", props(ls["cadastrar_itens"]["entrada"]))
        self.assertFalse({"fipe", "tipo"} & set(ls["alterar_itens"]["entrada"]["properties"]) | {"fipe"} & set(ls["editar_item"]["entrada"]["properties"]))
        self.assertIn("tipo", ls["odiar_marca"]["entrada"]["properties"], "o tipo do odiar (marca ou produto) fica")
        self.assertNotIn("Bens", ls["mover_itens"]["descricao"])
        self.assertNotIn("os bens (casa", ls["resumo"]["descricao"])

    def test_itens_da_casa_desligados(self):
        self.liga(itens=False)
        ls = self.lista()
        self.assertFalse({"novo_comodo", "editar_comodo", "ordenar_comodos"} & set(ls))
        self.assertIn("vendas", ls, "os bens ainda vendem")
        self.assertNotIn("os cômodos (id", ls["resumo"]["descricao"])
        self.assertTrue(ls["cadastrar_itens"]["descricao"].startswith("Cadastra um ou mais itens em Bens"))
        self.liga(bens=False, consumiveis=True)
        ls = self.lista()
        self.assertFalse({"vendas", "por_a_venda", "marcar_vendido", "recursos", "fipe"} & set(ls), "sem itens da casa e sem bens, nada de vendas")
        self.assertNotIn("Valor:", ls["cadastrar_itens"]["descricao"])

    def test_zonas_e_garantia(self):
        self.liga(zones=False, garantia=False, consumiveis=True)
        ls = self.lista()
        for n, f in ls.items():
            if n != "mudar_opcoes":
                self.assertFalse({p.split(".")[-1] for p in props(f["entrada"])} & {"zona", "garantia_ate", "garantia_em_dias"}, n)
        self.assertNotIn("garantia", ls["alterar_itens"]["entrada"]["properties"])
        self.assertNotIn("garantia", ls["buscar_itens"]["entrada"]["properties"]["ordem"]["enum"])
        self.assertNotIn("garantias", ls["agora"]["descricao"])
        self.assertIn("garantia", ls["mudar_opcoes"]["entrada"]["properties"])
        self.liga(zones=True, garantia=True)
        ls = self.lista()
        self.assertIn("zona", ls["mover_itens"]["entrada"]["properties"])
        self.assertIn("garantia_em_dias", ls["buscar_itens"]["entrada"]["properties"])

    def test_agora_segue_o_que_esta_ligado(self):
        """1.215.0: com as notas por lançar (dos itens da casa ou dos consumíveis) e as novidades por ler, o agora só sai com tudo
        isso desligado."""
        self.liga(consumiveis=False, garantia=False, news=False, itens=False)
        self.assertNotIn("agora", self.lista())
        with self.assertRaises(F.ErroFerramenta) as cm:
            F.chamar(S, "agora", {}, {}, "Claude")
        self.assertIn("Os itens da casa, os consumíveis, a garantia e as Novidades estão desligados", str(cm.exception))
        self.liga(garantia=True)
        self.assertEqual(self.lista()["agora"]["descricao"], "Em poucas linhas, o que precisa de atenção agora: as garantias que acabam nos "
                                                              "próximos 30 dias, os mais urgentes primeiro. Para os detalhes, use inventario_buscar_itens.")
        self.liga(garantia=False, consumiveis=True)
        self.assertEqual(self.lista()["agora"]["descricao"], "Em poucas linhas, o que precisa de atenção agora: os consumíveis que acabaram, venceram, acabam ou vencem nesta "
                         "semana (com na_lista, os que já estão na lista de compras do EconomIA) e as notas fiscais lidas que ainda não foram lançadas "
                         "(notas_por_lancar diz quantas são), os mais urgentes primeiro. Para os detalhes, use inventario_buscar_itens.")
        self.liga(consumiveis=False, news=True)
        self.assertEqual(self.lista()["agora"]["descricao"], "Em poucas linhas, o que precisa de atenção agora: as novidades dos equipamentos e dos apps que "
                         "ninguém leu ainda (novidades_para_ler diz quantas são), os mais urgentes primeiro. Para os detalhes, use inventario_buscar_itens e "
                         "inventario_novidades.")

    def test_os_outros_apps(self):
        ls = self.lista()
        self.assertFalse({"tarefas_do_item", "criar_tarefa_do_item", "concluir_tarefa_do_item", "receber_venda"} & set(ls),
                         "sem o ResolvIA e sem o GerencIA compartilhando")
        self.grava(self.ger, {"app": "gerencia", "url": "http://127.0.0.1:9", "chave": "x" * 40, "recebimentos": "/api/integracao/nova"})
        self.assertIn("receber_venda", self.lista())

    def test_so_com_diz_o_recurso(self):
        for nome, rid in F.SO_COM.items():
            self.assertIn(nome, F.POR_NOME)
            self.assertIn(rid, RECURSOS)
        self.assertEqual(self.lista()["fipe"]["so_com"], "bens")
        self.assertNotIn("so_com", self.lista()["resumo"])

    def test_cada_chave_desligada_deixa_frases_inteiras(self):
        for k in F.TODOS:
            on = dict(F.TODOS, **{k: False})
            for n, fn in F.DESCRICOES.items():
                with self.subTest(chave=k, ferramenta=n):
                    t = fn(on)
                    self.assertFalse(any(x in t for x in ("  ", " ,", " .", "()", "( ", ",.", ";.")), t)

    def test_chamar_a_desligada_diz_por_que_e_nao_chama_nada(self):
        self.liga(bens=False)
        with mock.patch.object(S, "fipe_de", side_effect=AssertionError("não consulta a FIPE")):
            with self.assertRaises(F.ErroFerramenta) as cm:
                F.chamar(S, "fipe", {"codigo": "005340-6", "ano": 2014}, ANA, "Claude")
        self.assertEqual(str(cm.exception), F.DESLIGADO["bens"])
        with self.assertRaises(F.ErroFerramenta) as cm:
            F.chamar(S, "receber_venda", {"id": "x"}, ANA, "Claude")
        self.assertEqual(str(cm.exception), "O GerencIA não está compartilhando: ligue em GerencIA › Integrações com outros apps.")


class Recursos(Base):
    def correria(self):
        with open(S.CORRERIA.arq_share, encoding="utf-8") as f:
            return json.load(f)

    def test_o_recursos_no_correria_json(self):
        S.aplicar_ajustes({"correria": True})
        r = self.correria()["recursos"]
        self.assertEqual(set(r), RECURSOS)
        self.assertTrue(all(isinstance(v, bool) for v in r.values()))
        self.assertEqual((r["consumiveis"], r["bens"], r["areas"], r["ia"], r["valor_hoje"], r["compras_economia"]), (False, True, True, True, False, False))
        S.aplicar_ajustes({"consumiveis": True})
        self.assertIs(self.correria()["recursos"]["consumiveis"], True, "gravado de novo na hora")
        S.aplicar_ajustes({"ai": False})
        r = self.correria()["recursos"]
        self.assertEqual((r["ia"], r["novidades"]), (False, False), "sem a IA, as novidades não andam")
        S.aplicar_ajustes({"zones": True, "garantia": False})
        r = self.correria()["recursos"]
        self.assertEqual((r["zonas"], r["garantia"]), (True, False))

    def test_valor_de_hoje_e_compras_seguem_os_outros_apps(self):
        S.aplicar_ajustes({"correria": True, "deprec": True, "consumiveis": True})
        self.assertIs(self.correria()["recursos"]["valor_hoje"], False, "a chave ligada, sem o GerencIA")
        self.grava(self.ger, {"depreciacao": {"eletronicos": 20}})
        self.grava(self.eco, {"url": "http://127.0.0.1:9", "chave": "y" * 40, "compras": "/api/integracao/compras"})
        S.correria_conferir()
        r = self.correria()["recursos"]
        self.assertEqual((r["valor_hoje"], r["compras_economia"]), (True, True))
        antes = self.correria()["gravado_em"]
        with mock.patch.object(S.CORRERIA, "publicar", side_effect=AssertionError("igual: não grava")):
            S.correria_conferir()
        self.assertEqual(self.correria()["gravado_em"], antes)

    def test_desligado_o_correria_json_some(self):
        S.aplicar_ajustes({"correria": True})
        S.aplicar_ajustes({"correria": False})
        self.assertFalse(os.path.exists(S.CORRERIA.arq_share))
        S.correria_conferir()
        self.assertFalse(os.path.exists(S.CORRERIA.arq_share), "conferir não grava com o CorrerIA desligado")


class Motivos(Base):
    def test_sem_os_outros_apps_diz_por_que(self):
        self.assertEqual(S.motivos(), {"valor_hoje": S.GERENCIA_NAO_COMPARTILHA, "receber": S.GERENCIA_NAO_COMPARTILHA, "memoria": S.MEMORIA_NAO_COMPARTILHA})
        self.assertEqual(S.MEMORIA_NAO_COMPARTILHA, "O MemorIA não está compartilhando: ligue em MemorIA › Integrações › InventarIA › Equipamentos do InventarIA.")
        self.grava(self.mem, {"url": "http://127.0.0.1:9", "chave": "z" * 40})
        self.assertIn("memoria", S.motivos(), "o MemorIA sem as anotações (Equipamentos do InventarIA desligado lá)")
        self.grava(self.mem, {"url": "http://127.0.0.1:9", "chave": "z" * 40, "anotacoes": "/api/integracao/anotacoes"})
        self.assertNotIn("memoria", S.motivos())
        self.liga(consumiveis=True)
        self.assertEqual(S.motivos()["compras"], "O EconomIA não está compartilhando: ligue em EconomIA › Opções › Reposição › Consumíveis do InventarIA.")
        self.grava(self.ger, {"url": "http://127.0.0.1:9", "chave": "x" * 40, "recebimentos": "/api/integracao/nova"})
        self.assertEqual(S.motivos().get("valor_hoje"), S.GERENCIA_SEM_DEPRECIACAO, "compartilha, sem a depreciação")
        self.assertNotIn("receber", S.motivos())
        self.grava(self.ger, {"url": "http://127.0.0.1:9", "chave": "x" * 40, "recebimentos": "/api/integracao/nova", "depreciacao": {"outros": 10}})
        os.utime(self.ger, (5, 5))
        eco = {"url": "http://127.0.0.1:9", "chave": "y" * 40, "compras": "/api/integracao/compras"}
        for de, aceita in ((["CronologIA"], False), ([], False), ("InventarIA", False), (["CronologIA", "InventarIA"], True), (None, True)):
            self.grava(self.eco, {**eco, "compras_de": de})  # 1.224.0: o campo veio: vale ele
            self.assertEqual("compras" not in S.motivos(), aceita, f"compras_de: {de}")
        self.grava(self.eco, eco)  # um EconomIA de antes da 1.151.0
        self.assertEqual(S.motivos(), {})

    def test_as_rotas_dizem_o_mesmo_sem_chamar_os_outros_apps(self):
        self.liga(consumiveis=True)
        with mock.patch("urllib.request.OpenerDirector.open", side_effect=AssertionError("não chama ninguém")):
            with self.assertRaises(S.ApiError) as cm:
                S.economia_pedir("GET", "?nome=Sabonete")
            self.assertEqual((cm.exception.status, cm.exception.msg), (409, S.ECONOMIA_NAO_COMPARTILHA))
            with self.assertRaises(S.ApiError) as cm:
                S.gerencia_receber({"name": "Cadeira", "soldValue": 10, "soldAt": "2026-11-01"})
            self.assertEqual((cm.exception.status, cm.exception.msg), (409, S.GERENCIA_NAO_COMPARTILHA))


class Desligado(Base):
    def test_fipe_com_bens_desligados_nao_consulta(self):
        bem = self.store.create_room({"kind": "bens"})
        it = self.store.create_items([{"room": bem["id"], "name": "Carro de teste", "fipe": "005340-6", "fipeYear": 2014}], None)[0]
        self.liga(bens=False)
        with mock.patch.object(S, "fipe_linhas", side_effect=AssertionError("não consulta a FIPE")):
            with self.assertRaises(S.ApiError) as cm:
                S.fipe_item(it["id"])
        self.assertEqual(cm.exception.status, 409)

    def test_a_ia_desligada_tira_os_sensores(self):
        feito = []

        class Agora:  # a thread roda na hora, para o teste ver
            def __init__(self, target, daemon=None):
                self.target = target

            def start(self):
                feito.append(self.target)
                self.target()
        self.liga(ha_sensors=True, news=True)
        with mock.patch.object(S.threading, "Thread", Agora), mock.patch.object(S, "remove_usage_sensor") as tira_uso, \
                mock.patch.object(S, "remove_recall_sensor") as tira_recall, mock.patch.object(S, "publish_usage_sensor") as uso, \
                mock.patch.object(S, "publish_mais_sensores") as mais:
            S.aplicar_ajustes({"ai": False})
            self.assertEqual((tira_uso.call_count, tira_recall.call_count), (1, 1), "a IA desligada tira os dois sensores dela")
            self.assertEqual(mais.call_count, 1, "1.192.0: os dos consumíveis e das garantias ficam")
            S.aplicar_ajustes({"ai": True, "news": False})
            self.assertEqual((uso.call_count, tira_recall.call_count), (1, 2), "as novidades desligadas tiram o do recall")
        self.assertEqual(len(feito), 2, "cada mudança, uma vez")


if __name__ == "__main__":
    import unittest
    unittest.main()
