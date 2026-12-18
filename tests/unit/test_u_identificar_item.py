"""1.166.0: Identificar com IA dentro da ficha do item (server.py, app.js, style.css, preview.js)."""
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

TESTS_DIR = os.path.dirname(__file__)
if TESTS_DIR not in sys.path:
    sys.path.insert(0, TESTS_DIR)
from _boot import UnitBase, server as S  # noqa: E402

WEB = os.path.join(TESTS_DIR, "..", "..", "inventario", "app", "web")
PREVIEW = os.path.join(TESTS_DIR, "..", "..", "preview", "preview.js")


class IdentificarItemUnit(UnitBase):
    def setUp(self):
        super().setUp()
        self.media_tmp = tempfile.TemporaryDirectory()
        self.store.settings["ai"] = True
        self.store.settings["consumiveis"] = True
        self.room = self.store.create_room({"name": "Cozinha", "code": "COZ"})
        self.cons_room = self.store.create_room({"kind": "consumiveis"})
        self.foto1 = "abcdef1234567890.jpg"
        self.foto2 = "1234567890abcdef.jpg"
        os.makedirs(S.PHOTOS_DIR, exist_ok=True)
        for f in (self.foto1, self.foto2):
            with open(os.path.join(S.PHOTOS_DIR, f), "wb") as fp:
                fp.write(b"\xff\xd8\xff\xe0fakejpeg")
        self.it = self.store.create_items(
            [{"room": self.room["id"], "name": "Utensílio vermelho", "cat": "cozinha", "value": 0, "photos": [self.foto1, self.foto2]}],
            "Ana",
        )[0]
        self.sem_foto = self.store.create_items(
            [{"room": self.room["id"], "name": "Caneca azul", "cat": "cozinha", "value": 25}],
            "Ana",
        )[0]
        self.cons = self.store.create_items(
            [{"room": self.cons_room["id"], "name": "Sabonete", "cat": "c-higiene", "dur": 0, "photos": [self.foto1]}],
            "Ana",
        )[0]

    def tearDown(self):
        self.media_tmp.cleanup()
        super().tearDown()

    def test_prompt_e_clean(self):
        p = S.identificar_prompt(self.it, self.room, "qual modelo é esse?")
        self.assertIn("Utensílio vermelho", p)
        self.assertIn("qual modelo é esse?", p)
        self.assertIn("OEM", p)
        pc = S.identificar_prompt(self.cons, self.cons_room)
        self.assertIn("consumível", pc)
        self.assertIn('"dur"', pc)

        limpo = S.identificar_clean({
            "name": "  Afiador manual 4 em 1  ",
            "details": "Afiador com 4 estágios.\n\n\nDica: passe num sentido.",
            "cat": "cozinha",
            "value": 45,
            "resumo": "Modelo OEM popular no Brasil.",
        })
        self.assertEqual(limpo["name"], "Afiador manual 4 em 1")
        self.assertEqual(limpo["cat"], "cozinha")
        self.assertEqual(limpo["value"], 45.0)
        self.assertNotIn("\n\n\n", limpo["details"])

        limpo_c = S.identificar_clean({"name": "Sabonete líquido", "details": "Para mãos", "cat": "invalida", "dur": 90, "value": 50}, eh_cons=True)
        self.assertEqual((limpo_c["cat"], limpo_c["dur"], limpo_c["value"]), ("c-outros", 90, 0.0))

    def test_erros_sem_ia_sem_item_sem_foto(self):
        with self.assertRaises(S.ApiError) as e:
            S.ai_identificar_item({"item": "nao-existe"})
        self.assertEqual(e.exception.status, 404)

        with self.assertRaises(S.ApiError) as e:
            S.ai_identificar_item({"item": self.sem_foto["id"]})
        self.assertEqual(e.exception.status, 400)

        self.store.settings["ai"] = False
        with self.assertRaises(S.ApiError) as e:
            S.ai_identificar_item({"item": self.it["id"]})
        self.assertEqual(e.exception.status, 409)

    def test_ai_mock_e_ha_request_limpa_temporarios(self):
        with patch.object(S, "AI_MOCK", True):
            r = S.ai_identificar_item({"item": self.it["id"]})
            self.assertTrue(r.get("example"))
            self.assertEqual(r["item"]["cat"], "cozinha")
            rc = S.ai_identificar_item({"item": self.cons["id"]})
            self.assertEqual((rc["item"]["dur"], rc["item"]["value"]), (180, 0.0))

        fake_resp = {
            "service_response": {
                "data": json.dumps({
                    "name": "Afiador manual de facas 4 em 1",
                    "details": "Afiador com 4 estágios (tesouras, desbaste, afiação e acabamento).",
                    "cat": "cozinha",
                    "value": 39,
                    "dur": 0,
                    "resumo": "Modelo manual de 4 estágios muito comum no Brasil.",
                })
            }
        }
        with patch.object(S, "AI_MOCK", False), \
             patch.object(S, "MEDIA_ROOT", self.media_tmp.name), \
             patch.object(S, "photo_entity", return_value="ai_task.teste"), \
             patch.object(S, "ha_request", return_value=fake_resp) as req:
            r = S.ai_identificar_item({"item": self.it["id"], "hint": "qual afiador é esse?"})
            self.assertEqual(r["item"]["name"], "Afiador manual de facas 4 em 1")
            self.assertEqual(r["item"]["value"], 39.0)
            payload = req.call_args[0][2]
            self.assertEqual(len(payload["attachments"]), 2)
            tmp_dir = os.path.join(self.media_tmp.name, S.AI_TMP_REL)
            self.assertEqual(os.listdir(tmp_dir), [])
            self.assertEqual(self.store.item(self.it["id"])["name"], "Utensílio vermelho")

    def test_rota_e_frontend(self):
        class FakeH:
            def __init__(self, body):
                self._b = body
                self.out = None

            def read_body(self):
                return self._b

            def send_json(self, obj):
                self.out = obj

        with patch.object(S, "AI_MOCK", True):
            h = FakeH({"item": self.it["id"]})
            S.r_ai_identificar_item(h, {})
            self.assertIn("item", h.out)
            self.assertTrue(h.out["item"]["resumo"])

        js = open(os.path.join(WEB, "app.js"), encoding="utf-8").read()
        css = open(os.path.join(WEB, "style.css"), encoding="utf-8").read()
        prev = open(PREVIEW, encoding="utf-8").read()
        self.assertIn('data-act="item-identificar"', js)
        self.assertIn("function openIdentificar(it0)", js)
        self.assertIn('identificar: "Identificar item pela foto"', js)  # 1.205.0: o nome claro no Uso da IA
        self.assertIn(".gal-id", css)
        # 1.190.0 (o dono, com o print do botão laranja embaixo da foto: «pode tirar essa cor, deixa na cor normal»): o botão
        # comum, sem o fundo do tema
        self.assertIn('<div class="gal-id"><button type="button" class="btn" data-act="item-identificar"', js)
        self.assertNotIn(".gal-id .btn.tema", css)
        self.assertIn('path === "api/ai/item"', prev)
        # 1.191.0 (o dono: "essas opções de escolher quais pode tirar fora de todas as abas"): sem as janelas Escolher quais,
        # sai também a busca dentro delas
        self.assertNotIn("buscaEscolhaHtml(", js)
        self.assertNotIn("ligarBuscaEscolha(", js)
        # Relatório: sem a seção dos consumíveis com mostrar_cons=False (1.181.0: o gráfico Consumíveis por categoria saiu; só contava)
        import relatorio
        rooms = [{"id": "sala", "name": "Sala", "code": "SAL", "order": 0}]
        items = [{"id": "s1", "room": "sala", "seq": 1, "name": "Sofá", "cat": "moveis", "value": 1000, "qty": "1"}]
        d = relatorio.dados(rooms, items, {"moveis": "Móveis"}, consumiveis=[{"id": "c1", "room": "cons", "seq": 1, "name": "Sabonete", "cat": "c-higiene", "dur": 30}],
                            cons_room={"id": "cons", "name": "Consumíveis", "code": "CON", "kind": "consumiveis"}, cons_cats={"c-higiene": "Higiene"}, mostrar_cons=False)
        self.assertFalse(any(g["titulo"] == "Consumíveis" for g in d["graficos"]))
        self.assertFalse(any(s.get("cons") for s in d["secoes"]))
        # 1.167.0: separador entre seções temáticas da ficha, Substituir só com ícone e atalho para lista de compras
        html = open(os.path.join(WEB, "index.html"), encoding="utf-8").read()
        self.assertIn(".inews + .inews:not(:empty)", css)
        self.assertNotIn(".ia-b.ia-subst .ia-t { display: inline; }", css)
        self.assertIn('bt("item-substituir", "swap", "Substituir", " ia-subst so-ic")', js)
        # 1.169.0: o carrinho diz se está na lista (e o mesmo toque tira)
        self.assertIn('bt("linha-compra", "cart", naL ? "Tirar da lista de compras" : "Pôr na lista de compras", ` ia-compra so-ic${naL ? " na-lista" : ""}`)', js)
        self.assertIn("async function linhaCompra(it, b)", js)
        self.assertIn('id="i-cart"', html)
        # 1.168.0: data em negrito acima da duração, linha do Abrir/Fechar tudo restaurada e Outra duração no Substituir
        self.assertIn('class="val ate', js)
        self.assertNotIn(".dlg-b > .dobrar-linha.dt-janela:first-child::before { background: transparent; }", css)
        self.assertIn('name="sb-dur" value="outra"', js)
        self.assertIn('data-sb-dur-outra', js)


if __name__ == "__main__":
    unittest.main()
