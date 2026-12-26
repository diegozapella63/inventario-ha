"""Google Cloud Vision (identificar por foto) e SerpApi (Fotos da internet e Preço de mercado) no InventarIA."""
import json
import os
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

from _boot import UnitBase, helpers, server as S


class _FakeApi:
    """Servidor HTTP local simples para simular Google Cloud Vision e SerpApi."""

    def __init__(self):
        self.rotas = {}
        self.pedidos = []
        self._srv = None

    def __enter__(self):
        dono = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _resp(self, metodo):
                n = int(self.headers.get("Content-Length") or 0)
                corpo = self.rfile.read(n).decode("utf-8", "replace") if n else ""
                caminho = self.path.split("?", 1)[0]
                dono.pedidos.append((metodo, self.path, corpo))
                fn = dono.rotas.get(caminho)
                if not fn:
                    b = b'{"error": "not found"}'
                    self.send_response(404)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(b)))
                    self.end_headers()
                    self.wfile.write(b)
                    return
                r = fn(self.path, corpo)
                cod, dado = r if isinstance(r, tuple) else (200, r)
                b = json.dumps(dado).encode("utf-8")
                self.send_response(cod)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)

            def do_GET(self):
                self._resp("GET")

            def do_POST(self):
                self._resp("POST")

        self._srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.base = f"http://127.0.0.1:{self._srv.server_address[1]}"
        threading.Thread(target=self._srv.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
        return self

    def __exit__(self, *a):
        self._srv.shutdown()
        self._srv.server_close()


class ApisExternasUnit(UnitBase):
    def setUp(self):
        super().setUp()
        self.tv = self.item("sal-007")
        self.foto = "vision1234567890.jpg"
        os.makedirs(S.PHOTOS_DIR, exist_ok=True)
        with open(os.path.join(S.PHOTOS_DIR, self.foto), "wb") as fp:
            fp.write(S._TEST_JPG)
        self.store.update_item(self.tv["id"], {"photos": [self.foto]}, "Ana")

    def test_vision_identificar_testar_cota_e_erros(self):
        with _FakeApi() as api, mock.patch.object(S, "VISION_API", api.base + "/vision"):
            # sem chave
            self.assertFalse(S.testar_vision()["ok"])

            S.segredos_gravar({"vision": {"key": "chave-vision"}})
            api.rotas["/vision"] = lambda p, c: {
                "responses": [{
                    "logoAnnotations": [{"description": "MarcaX"}],
                    "webDetection": {
                        "bestGuessLabels": [{"label": "Cafeteira Expressa 2000"}],
                        "webEntities": [{"description": "Cafeteira", "score": 0.9}, {"description": "Inox", "score": 0.6}],
                        "pagesWithMatchingImages": [{"pageTitle": "<b>Cafeteira Expressa</b> - Loja"}],
                    },
                }]
            }
            r = S.testar_vision()
            self.assertTrue(r["ok"])
            self.assertEqual(r["cota"]["usadas"], 1)
            self.assertEqual(r["cota"]["limite"], 1000)

            # funciona mesmo com IA desligada
            self.store.settings["ai"] = False
            res = S.ai_identificar_item({"item": self.tv["id"]})
            self.assertEqual(res["via"], "vision")
            self.assertIn("MarcaX", res["item"]["name"])
            self.assertIn("Cafeteira Expressa 2000", res["item"]["name"])
            self.assertEqual(S.vision_estado()["cota"]["usadas"], 2)

            # 1.195.0: com a IA ligada, Vision entra só como pista auxiliar no prompt da IA (não devolve tags cruas em inglês)
            self.store.settings["ai"] = True
            prompts_vistos = []
            def fake_gerar(nome, prompt, entity, arquivos):
                prompts_vistos.append(prompt)
                return {"name": "Cafeteira Expressa MarcaX", "brand": "MarcaX", "model": "EX-2000", "details": "Cafeteira em inox.", "cat": "cozinha", "value": 450, "resumo": "Cafeteira em inox."}
            with mock.patch.object(S, "photo_entity", return_value="ai_task.teste"), \
                 mock.patch.object(S, "MEDIA_ROOT", S.PHOTOS_DIR), \
                 mock.patch.object(S, "ia_gerar", side_effect=fake_gerar):
                res_ia = S.ai_identificar_item({"item": self.tv["id"]})
            self.assertNotEqual(res_ia.get("via"), "vision")
            self.assertEqual(res_ia["item"]["name"], "Cafeteira Expressa MarcaX")
            self.assertEqual((res_ia["item"]["brand"], res_ia["item"]["model"]), ("MarcaX", "EX-2000"))
            self.assertEqual(res_ia["item"]["cat"], "cozinha")
            self.assertIn("MarcaX", prompts_vistos[0])
            self.assertIn("confira olhando a foto real", prompts_vistos[0])

            # resposta sem match com IA desligada -> 422
            self.store.settings["ai"] = False
            api.rotas["/vision"] = lambda p, c: {"responses": [{"webDetection": {}}]}
            self.assertApiError(422, S.ai_identificar_item, {"item": self.tv["id"]})

            # erros HTTP e erro no payload
            api.rotas["/vision"] = lambda p, c: (403, {"error": {"message": "API key invalid"}})
            with self.assertLogs("inventario", "INFO") as reg:  # 1.216.0: o texto deles só no Registro
                r = S.testar_vision()
            self.assertEqual((r["ok"], r["msg"]), (False, "O Google recusou a chave do Vision. Confira a chave e se a API Cloud Vision está ligada no Google Cloud."))
            self.assertIn("403 API key invalid", " ".join(reg.output))
            api.rotas["/vision"] = lambda p, c: (500, {"error": {"message": "Internal"}})
            self.assertEqual(S.testar_vision()["msg"], "O Google Cloud Vision falhou. Tente de novo mais tarde.")
            with mock.patch.object(S, "VISION_API", f"http://127.0.0.1:{helpers.free_port()}/vision"):
                self.assertEqual(S.testar_vision()["msg"], "O Google Cloud Vision não respondeu. Tente de novo.")
            api.rotas["/vision"] = lambda p, c: (429, {"error": {"message": "Quota"}})
            self.assertFalse(S.testar_vision()["ok"])
            api.rotas["/vision"] = lambda p, c: {"responses": [{"error": {"message": "Bad image"}}]}
            self.assertEqual(S.testar_vision()["msg"], "O Google Cloud Vision não conseguiu ler esta foto. Tente outra.")

    def test_serpapi_conta_fotos_e_mercado(self):
        with _FakeApi() as api, mock.patch.object(S, "SERPAPI_API", api.base + "/serp"), \
                mock.patch.object(S, "SERPAPI_CONTA", api.base + "/account"):
            self.assertFalse(S.testar_serpapi()["ok"])
            S.segredos_gravar({"serpapi": {"key": "chave-serp", "fotos": True, "mercado": True}})

            api.rotas["/account"] = lambda p, c: {"searches_per_month": 250, "this_month_usage": 15, "total_searches_left": 235}
            r = S.testar_serpapi()
            self.assertTrue(r["ok"])
            self.assertEqual(r["cota"]["restam"], 235)

            # Fotos da internet via Google Imagens
            api.rotas["/serp"] = lambda p, c: {
                "images_results": [
                    {"original": "https://exemplo.com/foto1.jpg", "link": "https://exemplo.com/prod1"},
                    {"thumbnail": "https://exemplo.com/foto2.jpg", "link": "https://exemplo.com/prod2"},
                ]
            }
            imgs = S.serpapi_find_images("TV 55", "4K")
            self.assertEqual(len(imgs["pairs"]), 2)
            self.assertEqual(S.serpapi_estado()["cota"]["usadas"], 16)

            # Preço de mercado via Google Shopping (filtra acessório, modelo errado e extremos; estima usado em ~70% quando só há novos)
            self.store.settings["ai"] = False
            api.rotas["/serp"] = lambda p, c: {
                "shopping_results": [
                    {"title": "Capa controle TV 55", "extracted_price": 25.0, "source": "Loja A", "product_link": "https://loja.com/capa"},
                    {"title": "Smart TV 55 4K", "extracted_price": 2400.0, "source": "Amazon.com.br", "product_link": "https://amazon.com.br/dp/B000000001"},
                    {"title": "Smart TV 55 4K", "extracted_price": 2600.0, "source": "Magalu", "product_link": "https://magazineluiza.com.br/tv"},
                    {"title": "Smart TV 55 4K", "extracted_price": 2800.0, "source": "Casas Bahia", "product_link": "https://casasbahia.com.br/tv"},
                    {"title": "Smart TV 55 4K", "extracted_price": 9900.0, "source": "Loja Fora", "product_link": "https://lojafora.com.br/tv"},
                ]
            }
            m = S.pesquisar_mercado(self.tv["id"])
            self.assertEqual(m["preco_medio"], 1820.0)  # 70% de R$ 2.600
            self.assertEqual(m["preco_min"], 1680.0)
            self.assertEqual(m["preco_max"], 1960.0)
            self.assertEqual(m["resumo"], "Estimativa: 70% do preço de um novo, em 3 anúncios do Google Shopping, entre R$\u00a02.400,00 e R$\u00a02.800,00.")
            self.assertIn("R$\u00a02.400,00", m["resumo"])
            self.assertNotIn("9.900", m["resumo"])
            self.assertEqual(len(m["fontes"]), 3)
            self.assertEqual(S.serpapi_estado()["cota"]["usadas"], 18)  # 1.226.0: o Google Shopping e os usados do Mercado Livre

            # Quando há anúncios explicitamente usados, usa o preço direto sem desconto
            api.rotas["/serp"] = lambda p, c: {
                "shopping_results": [
                    {"title": "Smart TV 55 4K Usada", "second_hand_condition": "Usado", "extracted_price": 1700.0, "source": "OLX", "product_link": "https://olx.com.br/tv1"},
                    {"title": "Smart TV 55 4K Seminova", "extracted_price": 1900.0, "source": "ML", "product_link": "https://ml.com.br/tv2"},
                    {"title": "Smart TV 55 4K", "extracted_price": 2800.0, "source": "Loja Nova", "product_link": "https://lojanova.com.br/tv"},
                ]
            }
            mu = S.serpapi_find_merc(self.tv)
            self.assertEqual(mu["preco_medio"], 1800.0)  # 1.226.0: a média dos dois do meio
            self.assertEqual(mu["resumo"], "Preço de usado em 2 anúncios do Google Shopping, entre R$\u00a01.700,00 e R$\u00a01.900,00. Um novo sai por R$\u00a02.800,00.")

            # Fallback para Amazon quando Google Shopping volta vazio
            def serp_fb(p, c):
                if "engine=google_shopping" in p:
                    return {"shopping_results": []}
                return {"organic_results": [
                    {"title": "Smart TV 55", "extracted_price": 2500.0, "link_clean": "https://www.amazon.com.br/dp/B000000002/"},
                ]}

            api.rotas["/serp"] = serp_fb
            m2 = S.serpapi_find_merc(self.tv)
            self.assertEqual(m2["preco_medio"], 1750.0)  # 70% de 2500 (novo na Amazon)
            self.assertIn("em 1 anúncio da Amazon, por R$\u00a02.500,00", m2["resumo"])

            # 1.211.0 (o dono: "deixar essa mensagem amigável"): sem resultado, em português e sem o inglês do SerpApi
            api.rotas["/serp"] = lambda p, c: {"error": "Google hasn't returned any results for this query."}
            with self.assertRaises(S.ApiError) as cm:
                S.serpapi_pede(S.SERPAPI_API, {"q": "x"})
            self.assertEqual(cm.exception.status, 404)
            self.assertEqual(cm.exception.msg, "Nenhum preço encontrado para este item. Tente com a marca e o modelo no nome.")
            api.rotas["/serp"] = lambda p, c: {"error": "Unsupported parameter."}
            with self.assertRaises(S.ApiError) as cm:
                S.serpapi_pede(S.SERPAPI_API, {"q": "x"})
            self.assertNotIn("Unsupported", str(cm.exception))

            # Limite esgotado e erro de chave
            api.rotas["/account"] = lambda p, c: {"searches_per_month": 250, "plan_searches_left": 0}
            self.assertFalse(S.testar_serpapi()["ok"])
            api.rotas["/account"] = lambda p, c: (401, {"error": "Invalid API key"})
            self.assertFalse(S.testar_serpapi()["ok"])
            api.rotas["/account"] = lambda p, c: (429, {"error": "Limit"})
            self.assertFalse(S.testar_serpapi()["ok"])

    def test_rotas_integracoes_nao_vazam_chaves(self):
        class _H:
            def __init__(self, body=None):
                self._b = body
                self.out = None
                self.cod = 200

            def read_body(self):
                return self._b

            def send_json(self, d, cod=200):
                self.out, self.cod = d, cod

        h = _H({"vision": {"key": "segredo-vis"}, "serpapi": {"key": "segredo-serp", "fotos": True, "mercado": False}})
        S.r_integracoes_put(h, {})
        self.assertTrue(h.out["vision"]["tem_chave"])
        self.assertTrue(h.out["serpapi"]["tem_chave"])
        self.assertFalse(h.out["serpapi"]["mercado"])
        self.assertNotIn("segredo-vis", str(h.out))
        self.assertNotIn("segredo-serp", str(h.out))

        # atualiza só opção mercado mantendo chave
        h2 = _H({"serpapi": {"mercado": True}})
        S.r_integracoes_put(h2, {})
        self.assertTrue(h2.out["serpapi"]["mercado"])
        self.assertEqual(S.serpapi_chave(), "segredo-serp")

        # GET não vaza chaves
        h3 = _H()
        S.r_integracoes_get(h3, {})
        self.assertTrue(h3.out["vision"]["tem_chave"])
        self.assertNotIn("segredo", str(h3.out))

        # Apagar limpa chaves
        h4 = _H({"vision": None, "serpapi": None})
        S.r_integracoes_put(h4, {})
        self.assertFalse(h4.out["vision"]["tem_chave"])
        self.assertFalse(h4.out["serpapi"]["tem_chave"])

    def test_ferramentas_preco_mercado_e_cotas(self):
        import ferramentas as F
        with _FakeApi() as api, mock.patch.object(S, "SERPAPI_API", api.base + "/serp"), \
             mock.patch.object(S, "SERPAPI_CONTA", api.base + "/account"):
            S.segredos_gravar({"vision": {"key": "k-vis"}, "serpapi": {"key": "k-serp", "fotos": True, "mercado": True}})
            self.store.settings["ai"] = False
            api.rotas["/account"] = lambda p, c: {"searches_per_month": 250, "this_month_usage": 12, "total_searches_left": 238}
            api.rotas["/serp"] = lambda p, c: {
                "shopping_results": [
                    {"title": "TV 55 4K", "extracted_price": 2400.0, "source": "Loja A", "product_link": "https://loja.com/a"},
                    {"title": "TV 55 4K", "extracted_price": 2600.0, "source": "Loja B", "product_link": "https://loja.com/b"},
                ]
            }
            nomes = {f["nome"] for f in F.lista(S)}
            self.assertIn("preco_mercado", nomes)
            self.assertIn("cotas", nomes)
            res = json.loads(F.chamar(S, "preco_mercado", {"id": self.tv["id"]}))
            self.assertTrue(res["novo"])
            self.assertEqual(res["preco_medio"], 1750.0)  # 70% de R$ 2.500 (anúncios novos)
            res2 = json.loads(F.chamar(S, "preco_mercado", {"id": self.tv["id"]}))
            self.assertFalse(res2["novo"])
            cotas = json.loads(F.chamar(S, "cotas", {}))
            self.assertEqual(cotas["app"], "InventarIA")
            self.assertEqual({x["nome"] for x in cotas["apis"]}, {"Google Cloud Vision", "SerpApi"})
            # 1.226.0: o saldo de verdade da conta (antes, um argumento a mais na chamada deixava sempre o guardado, e aqui, nada)
            self.assertEqual(next((x["usadas"], x["limite"], x["restam"]) for x in cotas["apis"] if x["nome"] == "SerpApi"), (12, 250, 238))
            self.assertNotIn("k-vis", str(cotas))
            self.assertNotIn("k-serp", str(cotas))


if __name__ == "__main__":
    unittest.main()
