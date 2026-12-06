"""1.161.0 (o dono: "igual outros processos, devo poder substituir através de fotos, pdfs ou mensagens do whatsapp"):
o Substituir de um consumível lê o produto novo na mensagem colada, nas fotos e nos PDFs (ai_ler_consumivel, a rota
/api/ai/consumivel). Não grava nada; o Substituir leva o nome, os detalhes, a categoria e as fotos."""
import base64
import json
import os
from unittest import mock

from _boot import UnitBase, server as S

JPG = "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8\xff\xe0" + b"\1" * 60).decode()
PDF = base64.b64encode(b"%PDF-1.4 nota").decode()
LIDO = {"items": [{"name": "Sabonete Lírio 90 g", "details": "Sabonete em barra para o banho. 90 g.", "cat": "c-higiene", "dur": 30}]}


class Base(UnitBase):
    def setUp(self):
        super().setUp()
        self.store.settings["consumiveis"] = True
        self.area = self.store.create_room({"kind": "consumiveis"})
        self.sab, = self.store.create_items([{"room": self.area["id"], "name": "Sabonete Aurora", "cat": "c-higiene", "dur": 30}], "Ana")


class Ler(Base):
    def test_a_mensagem_colada_vai_pela_ia_de_conversar(self):
        ha = self.fake_ha()
        ha.ai_reply = lambda kind, payload: LIDO
        self.store.settings["ai_entity"] = "ai_task.google_ai_task"
        self.store.settings["ai_chat"] = "ai_task.texto_apenas"
        out = S.ai_ler_consumivel({"texto": "Comprei o sabonete Lírio de 90 g, R$ 4,90", "antigo": self.sab["id"]})
        self.assertEqual(out, {"item": {"name": "Sabonete Lírio 90 g", "details": "Sabonete em barra para o banho. 90 g.", "cat": "c-higiene", "dur": 30}})
        body = ha.calls("POST", "/core/api/services/ai_task")[-1]["body"]
        self.assertEqual(body["entity_id"], "ai_task.texto_apenas", "sem arquivo, a IA para conversar")
        self.assertEqual(body["task_name"], "InventarIA: ler o consumível")
        self.assertIn("A mensagem que a pessoa colou:\nComprei o sabonete Lírio", body["instructions"])
        self.assertIn("devolva exatamente 1 item", body["instructions"])
        self.assertIn("Este item é um consumível", body["instructions"])
        self.assertIn("«Sabonete Aurora»", body["instructions"], "a IA sabe de qual ele fica no lugar")
        self.assertIn("c-higiene", body["instructions"], "as categorias dos consumíveis")
        self.assertNotIn('"value"', body["instructions"], "um consumível não tem valor")
        self.assertEqual(self.store.item(self.sab["id"]).get("archived"), None, "ler não grava nada")

    def test_fotos_e_pdf_vao_pela_ia_de_fotos_e_somem_depois(self):
        ha = self.fake_ha()
        vistos = []

        def responder(kind, payload):
            for a in payload.get("attachments") or []:
                rel = a["media_content_id"].split("media-source://media_source/local/", 1)[1]
                vistos.append((a["media_content_type"], os.path.isfile(os.path.join(S.MEDIA_ROOT, rel))))
            return json.dumps(LIDO)

        ha.ai_reply = responder
        self.store.settings["ai_entity"] = "ai_task.google_ai_task"
        self.store.settings["ai_chat"] = "ai_task.texto_apenas"
        out = S.ai_ler_consumivel({"anexos": [{"nome": "rotulo.jpg", "b64": JPG}, {"nome": "nota.pdf", "b64": PDF}]})
        self.assertEqual(out["item"]["name"], "Sabonete Lírio 90 g")
        body = ha.calls("POST", "/core/api/services/ai_task")[-1]["body"]
        self.assertEqual((body["entity_id"], body["task_name"]), ("ai_task.google_ai_task", "InventarIA: ler o consumível"))
        self.assertEqual(vistos, [("image/jpeg", True), ("application/pdf", True)], "os dois vão juntos")
        self.assertEqual(os.listdir(os.path.join(S.MEDIA_ROOT, S.AI_TMP_REL)), [], "e somem depois")
        u = S.usage_summary()
        self.assertGreaterEqual(u["today"]["images"], 2, "no Uso da IA, com os arquivos")

    def test_a_categoria_que_nao_existe_vira_outros_e_a_duracao_fora_da_lista_sai(self):
        self.fake_ha().ai_reply = lambda kind, payload: {"items": [{"name": "Pilhas Nova", "details": "", "cat": "x-nada", "dur": 12345}]}
        it = S.ai_ler_consumivel({"texto": "pilhas"})["item"]
        self.assertEqual(it["cat"], S.CONS_OUTROS)
        self.assertEqual(it["dur"], 0)

    def test_o_que_nao_vale(self):
        self.assertApiError(400, S.ai_ler_consumivel, {}, msg_part="Cole a mensagem ou escolha")
        self.assertApiError(400, S.ai_ler_consumivel, {"texto": "  "}, msg_part="Cole a mensagem ou escolha")
        self.assertApiError(400, S.ai_ler_consumivel, {"texto": "x" * 4001}, msg_part="limite")
        self.assertApiError(400, S.ai_ler_consumivel, {"anexos": [{"b64": base64.b64encode(b"texto").decode()}]}, msg_part="não abriu")
        self.assertApiError(400, S.ai_ler_consumivel, {"anexos": [{"b64": JPG}] * 7}, msg_part="No máximo 6")
        self.store.settings["ai"] = False
        self.assertApiError(409, S.ai_ler_consumivel, {"texto": "pilhas"}, msg_part="A IA está desligada")
        self.store.settings["ai"] = True
        self.store.settings["consumiveis"] = False
        self.assertApiError(409, S.ai_ler_consumivel, {"texto": "pilhas"}, msg_part="Os consumíveis estão desligados")

    def test_nada_achado_e_sem_resposta(self):
        ha = self.fake_ha()
        ha.ai_reply = lambda kind, payload: {"items": []}
        self.assertApiError(422, S.ai_ler_consumivel, {"texto": "oi"}, msg_part="nessa mensagem")
        self.assertApiError(422, S.ai_ler_consumivel, {"anexos": [{"b64": JPG}]}, msg_part="nessas fotos")
        self.assertApiError(422, S.ai_ler_consumivel, {"texto": "oi", "anexos": [{"b64": JPG}]}, msg_part="no que você mandou")
        ha.ai_reply = lambda kind, payload: "não é JSON"
        self.assertApiError(422, S.ai_ler_consumivel, {"texto": "oi"})
        with mock.patch.object(S, "ai_call_text", return_value=None):
            self.assertApiError(502, S.ai_ler_consumivel, {"texto": "oi"}, msg_part="não devolveu")

    def test_um_antigo_que_nao_existe_so_fica_sem_a_dica(self):
        self.fake_ha().ai_reply = lambda kind, payload: LIDO
        self.assertEqual(S.ai_ler_consumivel({"texto": "x", "antigo": "nao-existe"})["item"]["name"], "Sabonete Lírio 90 g")

    def test_ia_simulada(self):
        with mock.patch.object(S, "AI_MOCK", True), mock.patch.object(S.time, "sleep"):
            out = S.ai_ler_consumivel({"anexos": [{"b64": JPG}]})
        self.assertEqual(out["item"]["name"], S.MOCK_LIDO["name"])
        self.assertEqual(out["item"]["dur"], 365)


class Substituir(Base):
    def test_o_que_a_ia_leu_vai_com_o_substituir(self):
        """O novo leva os detalhes, a categoria, as fotos e a origem Leitura por IA."""
        full = base64.b64encode(b"\xff\xd8\xff\xe0" + b"\2" * 200).decode()
        foto = S.save_photo({"full": full})["file"]
        body = {"name": "Sabonete Lírio 90 g", "details": "Sabonete em barra. 90 g.", "cat": "c-higiene", "source": "ia", "photos": [foto]}
        out = self.store.substitute(self.sab["id"], body, "Ana")
        nv = out["novo"]
        self.assertEqual((nv["name"], nv["details"], nv["cat"], nv["source"]), ("Sabonete Lírio 90 g", "Sabonete em barra. 90 g.", "c-higiene", "ia"))
        self.assertEqual(nv["photos"], [foto])
        self.assertEqual(self.store.item(self.sab["id"])["replacedBy"], nv["id"])
