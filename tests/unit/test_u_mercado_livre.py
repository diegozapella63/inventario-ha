"""1.226.0, EC-R45: o Mercado Livre no preço de mercado, pelo SerpApi: os usados sempre, os novos quando falta anúncio, cada um com a
sua etiqueta. As respostas são inventadas, no formato da documentação (engine mercado_libre)."""
import json
import unittest
from unittest import mock
from urllib.parse import parse_qs, urlsplit

from _boot import UnitBase, server as S
from test_u_apis_externas import _FakeApi
from test_u_mercado import _esperar


def anuncio(titulo, preco, pid="", link="", **mais):
    return {"position": 1, "title": titulo, "link": link or f"https://produto.mercadolivre.com.br/{pid.replace('MLB', 'MLB-')}-anuncio",
            "product_id": pid or None, "price": {"raw": f"R$ {preco}", "extracted": preco, "currency": "R$"}, **mais}


class MercadoLivreUnit(UnitBase):
    def setUp(self):
        super().setUp()
        self.store.settings["ai"] = False
        self.furadeira = self.store.create_items([{"room": self.item("sal-007")["room"], "name": "Furadeira", "brand": "Exemplo", "model": "FE 650", "cat": "eletronicos"}], "Ana")[0]
        self.api = _FakeApi().__enter__()
        self.addCleanup(self.api.__exit__)
        for alvo in ("SERPAPI_API", "SERPAPI_CONTA"):
            p = mock.patch.object(S, alvo, self.api.base + "/" + alvo.lower())
            p.start()
            self.addCleanup(p.stop)
        S.segredos_gravar({"serpapi": {"key": "chave-serp", "fotos": True, "mercado": True}})
        S.write_json_atomic(S.APIS_CACHE_FILE, {"serpapi_conta": {"usadas": 10, "restam": 240, "mes": 250}})
        self.google, self.usados, self.novos, self.amazon = [], [], [], []
        self.api.rotas["/serpapi_api"] = self.responde

    def responde(self, caminho, _corpo):
        q = {k: v[0] for k, v in parse_qs(urlsplit(caminho).query).items()}
        if q["engine"] == "google_shopping":
            r, campo = self.google, "shopping_results"
        elif q["engine"] == "mercado_libre":
            r, campo = (self.usados if q["filters"] == "ITEM_CONDITION:2230581" else self.novos), "organic_results"
        else:
            r, campo = self.amazon, "organic_results"
        if isinstance(r, tuple):
            return r
        return {campo: r} if r else {"error": "Mercado Libre hasn't returned any results for this query."}

    def buscas(self):
        qs = [parse_qs(urlsplit(p).query) for _, p, _ in self.api.pedidos if p.startswith("/serpapi_api")]
        self.api.pedidos.clear()
        return [q["engine"][0] + (":" + {"2230581": "usados", "2230284": "novos"}[q["filters"][0].split(":")[1]] if "filters" in q else "") for q in qs]

    def test_usados_do_mercado_livre_com_a_etiqueta_e_o_novo_ao_lado(self):
        self.google = [{"title": "Furadeira Exemplo FE 650", "extracted_price": p, "source": loja, "product_link": f"https://loja.com.br/{p}"} for p, loja in ((399.0, "Loja Ana"), (459.0, "Loja Beto"))]
        self.usados = [
            anuncio("Furadeira Exemplo FE 650 usada", 210.0, "MLB3000000001"),
            anuncio("Furadeira Exemplo FE 650 220V", 240.0, "MLB3000000002"),
            anuncio("Furadeira Exemplo FE650", 250.0, "MLB3000000003"),
            anuncio("Furadeira Exemplo FE 650 para retirada de peças", 60.0, "MLB3000000004"),      # quebrada: fora
            anuncio("Furadeira Exemplo FE 650 com defeito", 90.0, "MLB3000000005"),
            anuncio("Maleta para furadeira Exemplo FE 650 com suporte", 80.0, "MLB3000000006"),      # acessório: fora
            anuncio("Furadeira Exemplo FE 650", 230.0, "", "https://click1.mercadolivre.com.br/mclics/clicks/external/MLB/count?a=x"),  # propaganda sem o anúncio
            anuncio("Furadeira Exemplo FE 650 seminova", 260.0, "MLB30000007", "https://click1.mercadolivre.com.br/mclics/clicks/external/MLB/count?a=y"),
            {**anuncio("Furadeira Exemplo FE 650", 90.0, "MLB3000000008"), "price": {"raw": "US$ 90", "extracted": 90.0, "currency": "US$"}},
            "lixo",
        ]
        m = S.pesquisar_mercado(self.furadeira["id"])
        self.assertEqual(self.buscas(), ["google_shopping", "mercado_libre:usados"])  # duas buscas bastaram
        self.assertEqual((m["preco_min"], m["preco_medio"], m["preco_max"]), (210.0, 245.0, 260.0))
        self.assertEqual(m["resumo"], "Preço de usado em 4 anúncios do Mercado Livre, entre R$\u00a0210,00 e R$\u00a0260,00. Um novo sai entre R$\u00a0399,00 e R$\u00a0459,00.")
        self.assertEqual([(f["cond"], f["preco"], f["loja"], f["titulo"]) for f in m["fontes"]],
                         [("usado", 240.0, "Mercado Livre", "Furadeira Exemplo FE 650 220V"), ("usado", 250.0, "Mercado Livre", "Furadeira Exemplo FE650"),
                          ("usado", 260.0, "Mercado Livre", "Furadeira Exemplo FE 650 seminova"), ("novo", 399.0, "Loja Ana", "Furadeira Exemplo FE 650")])
        self.assertEqual(m["fontes"][2]["url"], "https://www.mercadolivre.com.br/p/MLB30000007")  # o link da propaganda vira o do produto
        self.assertEqual(S.serpapi_estado()["cota"], {"usadas": 12, "restam": 238, "mes": 250})
        # guardado: abrir de novo não gasta busca
        self.assertEqual(S.merc_of(self.furadeira["id"])["fontes"], m["fontes"])
        self.assertEqual(self.buscas(), [])

    def test_sem_anuncio_no_google_procura_os_novos_e_a_amazon(self):
        # o SerpApi responde um erro quando não acha: antes, a busca parava ali, sem olhar as outras lojas
        self.novos = [anuncio("Furadeira Exemplo FE 650", 400.0, "MLB40000001"), anuncio("Furadeira Exemplo FE 650 Pro", 500.0, "MLB40000002")]
        m = S.serpapi_find_merc(self.furadeira)
        self.assertEqual(self.buscas(), ["google_shopping", "mercado_libre:usados", "mercado_libre:novos"])
        self.assertEqual((m["preco_min"], m["preco_medio"], m["preco_max"]), (280.0, 315.0, 350.0))
        self.assertEqual(m["resumo"], "Estimativa: 70% do preço de um novo, em 2 anúncios do Mercado Livre, entre R$\u00a0400,00 e R$\u00a0500,00.")
        self.assertEqual({f["cond"] for f in m["fontes"]}, {"novo"})
        self.assertEqual(S.serpapi_estado()["cota"]["usadas"], 13)  # as que não acharam nada também contam no plano
        # só um usado e nenhum novo: as quatro buscas, e o preço é o dele
        self.novos, self.usados = [], [anuncio("Furadeira Exemplo FE 650", 200.0, "MLB3000000001")]
        m = S.serpapi_find_merc(self.furadeira)
        self.assertEqual(self.buscas(), ["google_shopping", "mercado_libre:usados", "mercado_libre:novos", "amazon"])
        self.assertEqual((m["preco_medio"], m["resumo"]), (200.0, "Preço de usado em 1 anúncio do Mercado Livre, por R$\u00a0200,00."))
        # um usado só e novos: a estimativa sai dos novos, e o usado aparece entre as fontes
        self.google = [{"title": "Furadeira Exemplo FE 650", "extracted_price": p, "source": "Loja Ana", "product_link": f"https://loja.com.br/{p}"} for p in (400.0, 410.0, 420.0, 430.0, 440.0)]
        m = S.serpapi_find_merc(self.furadeira)
        self.assertEqual(m["preco_medio"], 294.0)
        self.assertEqual([f["cond"] for f in m["fontes"]], ["novo", "novo", "novo", "usado"])
        # nada em lugar nenhum
        self.google, self.usados = [], []
        self.assertApiError(404, S.serpapi_find_merc, self.furadeira, msg_part="marca e o modelo")

    def test_limite_no_meio_usa_o_que_ja_veio(self):
        self.google = [{"title": "Furadeira Exemplo FE 650", "extracted_price": 400.0, "source": "Loja Ana", "product_link": "https://loja.com.br/1"}]
        self.usados = (429, {"error": "Your account has run out of searches."})
        m = S.serpapi_find_merc(self.furadeira)
        self.assertEqual((self.buscas(), m["preco_medio"]), (["google_shopping", "mercado_libre:usados"], 280.0))
        self.google = (429, {"error": "Your account has run out of searches."})
        self.assertApiError(429, S.serpapi_find_merc, self.furadeira, msg_part="limite de buscas")

    def test_o_mesmo_anuncio_no_google_e_no_mercado_livre_conta_uma_vez(self):
        self.google = [{"title": "Furadeira Exemplo FE 650", "second_hand_condition": "usado", "extracted_price": 200.0, "source": "Mercado Livre", "product_link": "https://loja.com.br/1"}]
        self.usados = [anuncio("Furadeira Exemplo FE 650", 200.0, "MLB3000000001"), anuncio("Furadeira Exemplo FE 650", 240.0, "MLB3000000002")]
        m = S.serpapi_find_merc(self.furadeira)
        self.assertIn("2 anúncios do Google Shopping e do Mercado Livre", m["resumo"])

    def test_a_peca_solta_nao_faz_o_preco(self):
        """A placa, a tampa e o motor de um aparelho aparecem na busca dele; e o aparelho com carregador e bateria é o aparelho."""
        self.google = [{"title": "Furadeira Exemplo FE 650", "extracted_price": p, "source": "Loja Ana", "product_link": f"https://loja.com.br/{p}"} for p in (520.0, 560.0)]
        pecas = [anuncio("Motor furadeira Exemplo FE 650", 95.0, "MLB3000000001"), anuncio("Mandril para furadeira Exemplo FE 650", 60.0, "MLB3000000002"),
                 anuncio("Caixa vazia Exemplo FE 650", 50.0, "MLB3000000003")]
        self.usados = [*pecas, anuncio("Furadeira Exemplo FE 650 com carregador e bateria", 300.0, "MLB3000000004"), anuncio("Exemplo FE 650 + kit de brocas", 340.0, "MLB3000000005"),
                       anuncio("Bateria furadeira Exemplo FE 650 com carregador", 310.0, "MLB3000000006")]  # o acessório vem antes do «com»: fora
        m = S.serpapi_find_merc(self.furadeira)
        self.assertEqual((m["preco_min"], m["preco_medio"], m["preco_max"]), (300.0, 320.0, 340.0))
        # um aparelho só e as peças: o preço de um novo diz que o resto é peça, e a estimativa sai dele
        self.usados = [*pecas, anuncio("Furadeira Exemplo FE 650 sem carregador", 300.0, "MLB3000000004")]
        m = S.serpapi_find_merc(self.furadeira)
        self.assertEqual((m["preco_medio"], [f["preco"] for f in m["fontes"] if f["cond"] == "usado"]), (378.0, [300.0]))
        self.assertTrue(m["resumo"].startswith("Estimativa: 70% do preço de um novo"), m["resumo"])
        # com um anúncio de novo só, também; e o usado bem barato que é o aparelho inteiro conta
        self.google = self.google[:1]
        self.usados = [anuncio("Flat furadeira Exemplo FE 650", 60.0, "MLB3000000001"), anuncio("Sensor Exemplo FE 650", 45.0, "MLB3000000002")]
        self.assertEqual(S.serpapi_find_merc(self.furadeira)["preco_medio"], 364.0)
        self.usados = [anuncio("Furadeira Exemplo FE 650", 110.0, "MLB3000000004"), anuncio("Furadeira Exemplo FE 650 usada", 130.0, "MLB3000000005")]
        self.assertEqual(S.serpapi_find_merc(self.furadeira)["preco_medio"], 120.0)
        # o que não se vende mais novo: a palavra e o preço, juntos, dizem que é peça
        self.google = []
        self.usados = [*pecas, anuncio("Furadeira Exemplo FE 650", 300.0, "MLB3000000004"), anuncio("Furadeira Exemplo FE 650 usada", 320.0, "MLB3000000005")]
        self.assertEqual(S.serpapi_find_merc(self.furadeira)["preco_medio"], 310.0)

    def test_a_palavra_de_peca_no_proprio_aparelho(self):
        """«Placa de vídeo», «notebook tela 15,6»: a palavra sozinha não tira ninguém da conta."""
        placa = self.store.create_items([{"room": self.furadeira["room"], "name": "RX Exemplo", "brand": "Exemplo", "model": "RX 3060", "cat": "eletronicos"}], "Ana")[0]
        self.usados = [anuncio("Placa de Vídeo Exemplo RX 3060", p, f"MLB30000000{p:.0f}") for p in (900.0, 1000.0, 1100.0)] + [anuncio("Exemplo RX 3060 usada", 950.0, "MLB3000000099")]
        m = S.serpapi_find_merc(placa)
        self.assertEqual((m["preco_min"], m["preco_medio"], m["preco_max"]), (900.0, 975.0, 1100.0))

    def test_o_meio_de_dois_anuncios(self):
        self.usados = [anuncio("Furadeira Exemplo FE 650", 200.0, "MLB3000000001"), anuncio("Furadeira Exemplo FE 650", 300.0, "MLB3000000002")]
        self.assertEqual(S.serpapi_find_merc(self.furadeira)["preco_medio"], 250.0, "a média dos dois, e não o mais caro")
        self.usados[0]["price"]["extracted"] = 100.0  # longe um do outro: um só não decide o preço
        m = S.serpapi_find_merc(self.furadeira)
        self.assertEqual((m["preco_min"], m["preco_medio"], m["preco_max"]), (100.0, 200.0, 300.0))
        self.usados = [anuncio("Furadeira Exemplo FE 650", p, f"MLB30000000{p:.0f}") for p in (100.0, 120.0, 300.0, 320.0)]
        self.assertEqual(S.serpapi_find_merc(self.furadeira)["preco_medio"], 210.0)

    def test_o_item_que_e_um_acessorio(self):
        """Com a marca e o modelo, a busca não leva o nome: o «controle» do título não pode tirar todos os anúncios."""
        controle = self.store.create_items([{"room": self.furadeira["room"], "name": "Controle Duplo", "brand": "Exemplo", "model": "Duplo 5", "cat": "eletronicos"}], "Ana")[0]
        self.usados = [anuncio("Controle Sem Fio Exemplo Duplo 5", 250.0, "MLB3000000001"), anuncio("Controle Exemplo Duplo 5 com cabo", 270.0, "MLB3000000002"),
                       anuncio("Capa para controle Exemplo Duplo 5", 30.0, "MLB3000000003")]
        m = S.serpapi_find_merc(controle)
        self.assertEqual((m["preco_medio"], self.buscas()), (260.0, ["google_shopping", "mercado_libre:usados"]))
        # o nome que só cita o acessório não abre a porta para ele
        com = {**self.furadeira, "name": "Furadeira com controle"}
        self.usados = [anuncio("Furadeira Exemplo FE 650", 200.0, "MLB3000000001"), anuncio("Furadeira Exemplo FE 650", 220.0, "MLB3000000002"), anuncio("Controle Exemplo FE 650", 150.0, "MLB3000000003")]
        self.assertEqual(S.serpapi_find_merc(com)["preco_min"], 200.0)

    def lote(self, quantos):
        its = self.store.create_items([{"room": self.furadeira["room"], "name": f"Lixadeira {k}", "brand": "Exemplo", "model": f"LX {k}0", "cat": "eletronicos"} for k in range(1, quantos + 1)], "Ana")
        self.buscas()
        return _esperar(S.merc_lote_start({"itens": [i["id"] for i in its]})["id"]), its

    def test_o_serpapi_desligado_no_meio_do_lote(self):
        """Com a IA desligada, os itens que faltam não vão para ela."""
        self.usados = [anuncio("Lixadeira Exemplo LX 10", 200.0, "MLB3000000001"), anuncio("Lixadeira Exemplo LX 10", 220.0, "MLB3000000002")]
        de_verdade = S.serpapi_find_merc

        def desliga(it):
            r = de_verdade(it)
            S.segredos_gravar({"serpapi": {"key": "chave-serp", "fotos": True, "mercado": False}})
            return r
        with mock.patch.object(S, "serpapi_find_merc", desliga), mock.patch.object(S, "ai_find_merc", side_effect=AssertionError("a IA está desligada")):
            st, its = self.lote(3)
        self.assertEqual(st["stage"], "error")
        self.assertTrue(st["msg"].startswith("1 pesquisado antes de parar. A IA está desligada"), st["msg"])
        self.assertEqual([bool(S.merc_of(i["id"])) for i in its], [True, False, False])

    def test_sem_resposta_do_serpapi(self):
        """Um sem resposta não para o lote; dois em seguida param, com o porquê. O SerpApi fora do ar, igual."""
        fala = []
        mudo, fora = "O SerpApi não respondeu. Tente de novo.", "O SerpApi falhou. Tente de novo mais tarde."

        def responde(it):
            fala.append(it["name"])
            if len(fala) in quando:
                raise S.ApiError(502, erro)
            return S.merc_clean({"preco_medio": 100, "fontes": []})
        for quantos, quando, espera, estado, msg in ((3, {2}, 3, "done", ""), (5, {2, 3}, 3, "error", f"1 pesquisado antes de parar. {mudo}"), (4, {1, 2, 3, 4}, 2, "error", mudo),
                                                     (1, {1}, 1, "error", mudo), (4, {2, 3, 4}, 3, "error", f"1 pesquisado antes de parar. {fora}")):
            erro = fora if fora in msg else mudo
            fala.clear()
            with mock.patch.object(S, "serpapi_find_merc", responde):
                st, _ = self.lote(quantos)
            self.assertEqual((len(fala), st["stage"], st["msg"]), (espera, estado, msg), (quantos, quando))

    def test_o_lote_e_o_apagar_so_com_o_serpapi(self):
        self.usados = [anuncio("Furadeira Exemplo FE 650", 200.0, "MLB3000000001"), anuncio("Furadeira Exemplo FE 650", 240.0, "MLB3000000002")]
        with mock.patch.object(S, "ai_find_merc", side_effect=AssertionError("a IA não entra com o SerpApi ligado")):
            st = _esperar(S.merc_lote_start({"itens": [self.furadeira["id"]]})["id"])
        self.assertEqual((st["stage"], st["summary"]["pesquisados"]), ("done", 1))
        self.assertEqual(S.merc_of(self.furadeira["id"])["preco_medio"], 220.0)
        # o limite do plano acaba: o lote para e diz
        self.google = (429, {"error": "Your account has run out of searches."})
        st = _esperar(S.merc_lote_start({"itens": [self.furadeira["id"]]})["id"])
        self.assertEqual(st["stage"], "error")
        self.assertIn("limite de buscas do SerpApi", st["msg"])
        # a chave recusada: para no primeiro, com o porquê (antes, perguntava de novo em cada item e só dizia que nenhum veio)
        outra = self.store.create_items([{"room": self.furadeira["room"], "name": "Lixadeira", "brand": "Exemplo", "model": "LX 20", "cat": "eletronicos"}], "Ana")[0]
        self.google = (401, {"error": "Invalid API key."})
        self.buscas()
        st = _esperar(S.merc_lote_start({"itens": [self.furadeira["id"], outra["id"]]})["id"])
        self.assertEqual((st["stage"], st["msg"], len(self.buscas())), ("error", "O SerpApi recusou a chave. Confira em serpapi.com.", 1))
        S.merc_clear()  # com a IA desligada: antes, 409
        self.assertEqual(S.merc_of(self.furadeira["id"]), {})
        S.segredos_gravar({"serpapi": {"key": "chave-serp", "fotos": True, "mercado": False}})
        self.assertApiError(409, S.merc_clear)

    def test_o_andamento_com_a_ia_desligada(self):
        self.usados = [anuncio("Furadeira Exemplo FE 650", 200.0, "MLB3000000001"), anuncio("Furadeira Exemplo FE 650", 240.0, "MLB3000000002")]
        um = S.merc_job_start({"item": self.furadeira["id"]})["id"]
        _esperar(um)
        self.assertEqual((S.web_job(um)["stage"], S.web_job(um)["mercado"]["preco_medio"]), ("done", 220.0))  # antes, 409: «A IA está desligada»
        varios = S.merc_lote_start({"itens": [self.furadeira["id"]]})["id"]
        _esperar(varios)
        self.assertEqual(S.web_job(varios)["stage"], "done")
        S.segredos_gravar({})
        self.store.settings["ai"] = True
        with mock.patch.object(S, "AI_MOCK", True), mock.patch.object(S, "ai_find_merc", return_value={"preco_medio": 100, "fontes": []}):
            ia = S.merc_job_start({"item": self.furadeira["id"]})["id"]
            _esperar(ia)
        self.store.settings["ai"] = False
        self.assertApiError(409, S.web_job, ia)  # a pesquisa da IA para com ela

    def test_a_ferramenta_diz_a_condicao(self):
        import ferramentas as F
        self.usados = [anuncio("Furadeira Exemplo FE 650", 200.0, "MLB3000000001"), anuncio("Furadeira Exemplo FE 650", 240.0, "MLB3000000002")]
        r = json.loads(F.chamar(S, "preco_mercado", {"id": self.furadeira["id"]}))
        self.assertEqual(r["anuncios"][0], {"condicao": "usado", "preco": 200, "loja": "Mercado Livre", "titulo": "Furadeira Exemplo FE 650"})
        self.assertEqual(len(r["fontes"]), 2)
        S.merc_save(self.furadeira["id"], S.merc_clean({"preco_medio": 100, "fontes": [{"url": "https://exemplo.com.br/a", "titulo": "Anúncios", "cond": "outra"}]}))
        r = json.loads(F.chamar(S, "preco_mercado", {"id": self.furadeira["id"]}))
        self.assertNotIn("anuncios", r)  # a pesquisa pela IA não diz a condição


if __name__ == "__main__":
    unittest.main()
