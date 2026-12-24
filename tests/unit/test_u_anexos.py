"""1.180.0 (o dono: «Pode fazer conforme todas suas sugestões»): os Anexos de um item da casa, de um bem e de um vendido.
Guardar (conferido pelos primeiros bytes, até 15 MB, até 6), apagar, a varredura dos soltos depois de 30 dias, o backup e o
restaurar, o Ler com a IA (só sugestões, sem número de série nem IMEI), o Mandar ao Gemini Notebook (pela pasta de entrada,
só com o CorrerIA conectado), a ferramenta anexos do CorrerIA e o ler_arquivo com PDF e PNG. Documentos inventados.
1.216.0: as fotos que ninguém usa saem do mesmo jeito (o fotos_varrer)."""
import base64
import io
import json
import os
import tempfile
import time
import zipfile
from unittest import mock

from _boot import UnitBase, server as S

import ferramentas as F

PDF = b"%PDF-1.4\n% nota fiscal inventada\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 40
JPG = b"\xff\xd8\xff\xe0" + b"\x00" * 200
ANA = {"id": "person.ana", "nome": "Ana"}


class Base(UnitBase):
    def setUp(self):
        super().setUp()
        self.store.settings["anexos"] = True
        self.it = self.store.item("sal-001")

    def guarda(self, dado=PDF, nome="Nota fiscal da TV.pdf", iid=None):
        return S.anexo_guardar(iid or self.it["id"], dado, nome)

    def arq(self, f):
        return os.path.join(S.ANEXOS_DIR, f)


class Guardar(Base):
    def test_guarda_o_pdf_com_nome_sorteado(self):
        it = self.guarda()
        a = it["anexos"][0]
        self.assertRegex(a["file"], r"^[a-f0-9]{24}\.pdf$")
        self.assertEqual((a["nome"], a["tipo"], a["tam"]), ("Nota fiscal da TV.pdf", "application/pdf", len(PDF)))
        self.assertTrue(a["em"].startswith("20"))
        with open(self.arq(a["file"]), "rb") as fh:
            self.assertEqual(fh.read(), PDF)
        if os.name != "nt":  # o Windows não guarda o 600
            self.assertEqual(os.stat(self.arq(a["file"])).st_mode & 0o777, 0o600)
        self.assertEqual(self.store.item(self.it["id"])["updatedAt"], self.it["updatedAt"], "o Editar aberto salva sem conflito")

    def test_o_tipo_pelos_primeiros_bytes(self):
        self.assertEqual([S.tipo_do_arquivo(x) for x in (PDF, PNG, JPG, b"RIFF0000WEBPVP8 ", b"PK\x03\x04docx")],
                         ["application/pdf", "image/png", "image/jpeg", "image/webp", ""])
        self.assertApiError(400, self.guarda, b"PK\x03\x04 um docx inventado", "contrato.pdf", msg_part="Use um PDF ou uma foto")
        self.assertEqual(self.guarda(PNG, "foto.pdf")["anexos"][0]["tipo"], "image/png", "o nome não decide o tipo")

    def test_ate_15_mb_e_6_por_item(self):
        self.assertApiError(413, self.guarda, b"%PDF-" + b"0" * S.ANEXO_MAX, msg_part="15 MB")
        for n in range(6):
            self.guarda(nome=f"doc {n}.pdf")
        self.assertApiError(400, self.guarda, msg_part="até 6 anexos")
        self.assertEqual(len(os.listdir(S.ANEXOS_DIR)), 6, "o sétimo não ficou no disco")

    def test_o_nome_sem_caminho(self):
        a = self.guarda(nome="../../etc/\x00senha\\x.pdf")["anexos"][0]
        self.assertNotIn("/", a["nome"])
        self.assertNotIn("\\", a["nome"])
        self.assertEqual(self.guarda(PNG, "")["anexos"][1]["nome"], "foto.png")

    def test_desligado_consumivel_e_item_que_nao_existe(self):
        self.store.settings["anexos"] = False
        self.assertApiError(409, self.guarda, msg_part="Anexos em Mais")
        self.store.settings["anexos"] = True
        self.store.settings.update(itens=False, bens=False, consumiveis=True)
        self.assertFalse(S.anexos_enabled(), "sem os itens e os bens, não há anexos")
        self.store.settings.update(itens=True, bens=True)
        self.store.create_room({"kind": "consumiveis"})
        area = next(r for r in self.store.data["rooms"] if r.get("kind") == "consumiveis")
        c = self.store.create_items([{"room": area["id"], "name": "Creme inventado"}], None)[0]
        self.assertApiError(400, self.guarda, iid=c["id"], msg_part="consumível não tem anexos")
        self.assertApiError(404, self.guarda, iid="nao-existe")

    def test_o_recibo_de_um_vendido(self):
        self.store.sell_item(self.it["id"], 300, "2026-11-01", "Ana")
        v = self.guarda(nome="Recibo.pdf")
        self.assertEqual((v["soldValue"], v["anexos"][0]["nome"]), (300.0, "Recibo.pdf"))
        self.assertEqual(self.store.sold_item(self.it["id"])["anexos"][0]["nome"], "Recibo.pdf")


class Apagar(Base):
    def test_apaga_o_registro_e_o_arquivo(self):
        f = self.guarda()["anexos"][0]["file"]
        it = S.anexo_apagar(self.it["id"], f)
        self.assertNotIn("anexos", it)
        self.assertFalse(os.path.exists(self.arq(f)))
        self.assertApiError(404, S.anexo_apagar, self.it["id"], f)
        self.assertApiError(404, S.anexo_achar, self.it["id"], "nao.pdf")

    def test_apagar_o_item_deixa_30_dias_e_a_varredura_tira(self):
        f = self.guarda()["anexos"][0]["file"]
        outro = self.guarda(nome="manual.pdf", iid="sal-002")["anexos"][0]["file"]
        velho = time.time() - 90 * 86400
        for x in (f, outro):
            os.utime(self.arq(x), (velho, velho))
        self.store.delete_item(self.it["id"])
        self.assertTrue(os.path.exists(self.arq(f)), "fica para o Desfazer")
        self.assertEqual(S.anexos_varrer(), 0, "solto há menos de 30 dias: fica")
        self.assertEqual(S.anexos_varrer(time.time() + 31 * 86400), 1, "depois de 30 dias sai; o em uso, nunca")
        self.assertFalse(os.path.exists(self.arq(f)))
        self.assertTrue(os.path.exists(self.arq(outro)))

    def test_o_desfazer_traz_os_anexos(self):
        it = self.guarda()
        self.store.delete_item(it["id"])
        volta = self.store.create_items([dict(it)], None, restore=True)[0]
        self.assertEqual(volta["anexos"], it["anexos"])
        dup = self.store.create_items([{k: v for k, v in it.items() if k != "id"}], None)[0]
        self.assertNotIn("anexos", dup, "o Duplicar não leva os anexos")

    def test_o_vendido_apagado_e_a_restauracao_soltam(self):
        f = self.guarda()["anexos"][0]["file"]
        self.store.sell_item(self.it["id"], 10, "2026-11-01", None)
        velho = time.time() - 90 * 86400
        os.utime(self.arq(f), (velho, velho))
        self.store.delete_sold(self.it["id"])
        self.assertGreater(os.path.getmtime(self.arq(f)), time.time() - 60, "o recibo conta 30 dias de hoje")
        g = self.guarda(iid="sal-002")["anexos"][0]["file"]
        os.utime(self.arq(g), (velho, velho))
        dados = json.loads(json.dumps(self.store.data))
        for i in dados["items"]:
            i.pop("anexos", None)
        self.store.replace_all(dados)
        self.assertGreater(os.path.getmtime(self.arq(g)), time.time() - 60, "o arquivo novo sem ele: 30 dias de hoje")


class FotosSoltas(UnitBase):
    """1.216.0 (a revisão da primeira versão): a foto de um item apagado, ou de um item novo que não foi salvo, ficava para sempre."""
    DIA = 86400

    def setUp(self):
        super().setUp()
        self.agora = time.time()
        for n in ("solta.jpg", "outra.jpg"):
            self.por(n)

    def por(self, nome, dias=200):
        for d in (S.PHOTOS_DIR, S.THUMBS_DIR):
            p = os.path.join(d, nome)
            with open(p, "wb") as f:
                f.write(JPG)
            os.utime(p, (self.agora - dias * self.DIA,) * 2)

    def tem(self, nome):
        return [os.path.exists(os.path.join(d, nome)) for d in (S.PHOTOS_DIR, S.THUMBS_DIR)]

    def test_30_dias_de_quando_foi_vista_solta(self):
        antes = sorted(os.listdir(S.PHOTOS_DIR))
        self.assertEqual(S.fotos_varrer(self.agora), 0, "a data do arquivo é a da foto: os dias contam de hoje")
        self.assertEqual(S.fotos_varrer(self.agora + 29 * self.DIA), 0)
        self.assertEqual(S.fotos_varrer(self.agora + 31 * self.DIA), 2)
        self.assertEqual((self.tem("solta.jpg"), self.tem("outra.jpg")), ([False, False], [False, False]))
        self.assertEqual(sorted(os.listdir(S.PHOTOS_DIR)), [n for n in antes if n not in ("solta.jpg", "outra.jpg")], "as da casa ficam")
        self.assertEqual(S.read_json_ok(S.FOTOS_SOLTAS), {})

    def test_em_uso_em_qualquer_lugar_fica(self):
        for n in ("versao.jpg", "vendido.jpg", "estragado.jpg", "comodo.jpg", "voltou.jpg"):
            self.por(n)
        self.store.data["sold"] = [{"id": "v1", "name": "Banqueta", "photos": ["vendido.jpg"]}]
        self.store.data["rooms"][0]["photos"] = [{"file": "comodo.jpg", "label": ""}]
        self.store.save()
        S.write_json_atomic(os.path.join(S.HISTORY_DIR, "inventario-20260101-120000.json"), {"rooms": [], "items": [{"id": "x", "photos": ["versao.jpg"]}]})
        with open(os.path.join(S.DATA_DIR, "inventario.json.corrompido"), "w", encoding="utf-8") as f:
            f.write('{"rooms": [], "items": [{"id": "y", "photos": ["estragado.jpg"], ')  # o estragado que alguém ainda pode recuperar
        S.fotos_varrer(self.agora)
        self.store.update_item("sal-001", {"photos": ["voltou.jpg"]}, None)  # solta por um tempo e usada de novo: os dias recomeçam
        S.fotos_varrer(self.agora + 20 * self.DIA)
        self.store.update_item("sal-001", {"photos": []}, None)
        for f in os.listdir(S.HISTORY_DIR):
            if f != "inventario-20260101-120000.json":
                os.unlink(os.path.join(S.HISTORY_DIR, f))
        self.assertEqual(S.fotos_varrer(self.agora + 31 * self.DIA), 2, "só a solta e a outra")
        for n in ("versao.jpg", "vendido.jpg", "estragado.jpg", "comodo.jpg", "voltou.jpg"):
            self.assertEqual(self.tem(n), [True, True], n)

    def test_sem_saber_o_que_esta_em_uso_nao_apaga(self):
        S.fotos_varrer(self.agora)
        depois = self.agora + 90 * self.DIA
        with mock.patch.object(self.store, "ruim", True):
            self.assertEqual(S.fotos_varrer(depois), 0, "os dados não abriram")
        with mock.patch.object(S, "HISTORY_DIR", os.path.join(S.DATA_DIR, "nao-existe")):
            self.assertEqual(S.fotos_varrer(depois), 0, "a pasta das versões não abriu")
        self.assertEqual(self.tem("solta.jpg"), [True, True])
        S.write_json_atomic(S.FOTOS_SOLTAS, {"solta.jpg": "lixo", "outra.jpg": -5})  # a lista estragada: os dias recomeçam
        self.assertEqual(S.fotos_varrer(depois), 0)
        with mock.patch.object(S, "write_json_atomic", side_effect=OSError("disco cheio")):
            self.assertEqual(S.fotos_varrer(depois + self.DIA), 0, "sem gravar a lista, o app sobe do mesmo jeito")


class Arquivo(Base):
    def test_check_inventory_so_deixa_os_bons(self):
        bom = {"file": "a" * 24 + ".pdf", "nome": "Nota", "tipo": "application/pdf", "tam": 10, "em": "2026-11-01", "nb": "2026-11-02"}
        d = json.loads(json.dumps(self.store.data))
        d["items"][0]["anexos"] = [bom, dict(bom), {"file": "../x.pdf", "tipo": "application/pdf"}, {"file": "b" * 24 + ".png", "tipo": "application/pdf"},
                                   {"file": "c" * 24 + ".jpg", "tipo": ["x"]}, "lixo"]
        d["items"][1]["anexos"] = "lixo"
        d["sold"] = [dict(d["items"][2], soldAt="2026-11-01", anexos=[bom, {"file": 3}])]
        out = S.Store.check_inventory(d)
        self.assertEqual(out["items"][0]["anexos"], [bom])
        self.assertNotIn("anexos", out["items"][1])
        self.assertEqual(out["sold"][0]["anexos"], [bom])
        self.assertEqual(S.clean_anexos([dict(bom, file=f"{i:024x}.pdf") for i in range(9)]).__len__(), 6)

    def test_backup_e_restaurar(self):
        f = self.guarda()["anexos"][0]["file"]
        g = self.guarda(PNG, "foto da garantia.png", iid="sal-002")["anexos"][0]["file"]
        with open(self.arq("ffffffffffffffffffffffff.pdf"), "wb") as fh:
            fh.write(PDF)  # solto: não vai
        buf = io.BytesIO()
        S.write_zip(buf)
        z = zipfile.ZipFile(io.BytesIO(buf.getvalue()))
        self.assertEqual(sorted(n for n in z.namelist() if n.startswith("anexos/")), sorted([f"anexos/{f}", f"anexos/{g}"]))
        for x in os.listdir(S.ANEXOS_DIR):
            os.unlink(self.arq(x))
        caminho = os.path.join(tempfile.mkdtemp(prefix="inv-anx-"), "backup.zip")
        with open(caminho, "wb") as fh:
            fh.write(buf.getvalue())
        self.assertEqual(S.inspect_file(caminho)["kind"], "backup")
        S.restore_zip(caminho, "antes-de-restaurar")
        with open(self.arq(f), "rb") as fh:
            self.assertEqual(fh.read(), PDF)
        self.assertTrue(os.path.exists(self.arq(g)))
        self.assertEqual(self.store.item("sal-001")["anexos"][0]["file"], f)
        # um zip só com anexos (parte de um backup): eles chegam, os itens não mudam
        os.unlink(self.arq(g))
        so = os.path.join(os.path.dirname(caminho), "so.zip")
        with zipfile.ZipFile(so, "w") as zz:
            zz.writestr(f"x/anexos/{g}", PNG)
            zz.writestr("anexos/../../fora.pdf", PDF)
        S.restore_zip(so, "antes-de-importar")
        self.assertTrue(os.path.exists(self.arq(g)))
        self.assertFalse(os.path.exists(os.path.join(S.DATA_DIR, "fora.pdf")))

    def test_a_data_da_compra_vira_a_data_do_valor(self):
        it = self.store.update_item(self.it["id"], {"value": 1899.9, "valueAt": "14/03/2026"}, "Ana")
        self.assertEqual((it["value"], it["valueAt"][:10]), (1899.9, "2026-03-14"))
        self.assertApiError(400, self.store.update_item, self.it["id"], {"valueAt": "2099-01-01"}, None, msg_part="data da compra")
        self.assertApiError(400, self.store.update_item, self.it["id"], {"valueAt": "ontem"}, None, msg_part="data da compra")
        self.assertEqual(S.anexo_dia("2026-03-14T10:00:00-03:00"), "2026-03-14")
        self.assertEqual(S.anexo_dia("31/02/2026"), "")
        self.assertEqual(S.anexo_dia("1999-01-01"), "")


class Ler(Base):
    def test_so_sugestoes_sem_serie_nem_imei(self):
        f = self.guarda()["anexos"][0]["file"]
        with mock.patch.object(S, "AI_MOCK", True):
            self.store.settings["ai"] = True
            r = S.ai_ler_anexo(self.it["id"], f)
        self.assertEqual(r["sugestoes"], {"comprado_em": "2026-03-14", "valor": 1899.9, "loja": "Loja Exemplo", "garantia_ate": "2027-03-14"})
        txt = json.dumps(r, ensure_ascii=False)
        for proibido in ("SN4455667788", "111111111111111", "ABC123456789", "12.345.678"):
            self.assertNotIn(proibido, txt)
        self.assertEqual(self.store.item(self.it["id"]).get("value"), self.it.get("value"), "nada é gravado sozinho")

    def test_a_limpeza(self):
        s = S.anexo_sugestoes({"comprado_em": "2099-01-01", "valor": True, "loja": "Tel 11 3333-4444", "garantia_ate": "lixo", "serial": "X"})
        self.assertEqual(s, {})
        s = S.anexo_sugestoes({"valor": "1.200,50", "loja": "Casa das Coisas — CNPJ 00.000.000/0001-00", "garantia_ate": "2027-01-31"})
        self.assertEqual(s, {"valor": 1200.5, "loja": "Casa das Coisas", "garantia_ate": "2027-01-31"})
        self.assertEqual(S.anexo_sugestoes([1, 2]), {})
        self.assertEqual(S.anexo_sugestoes({"valor": "abc", "loja": "1234567"}), {})

    def test_pela_ia_do_home_assistant(self):
        f = self.guarda(PNG, "nota.png")["anexos"][0]["file"]
        self.store.settings["ai"] = True
        resposta = '{"comprado_em": "2026-01-02", "valor": 10, "loja": "Bazar Exemplo", "imei": "123456789012345"}'
        with mock.patch.object(S, "SUPERVISOR_TOKEN", "x"), mock.patch.object(S, "chat_com_arquivos", return_value=resposta) as ia:
            r = S.ai_ler_anexo(self.it["id"], f)
        self.assertEqual(r["sugestoes"], {"comprado_em": "2026-01-02", "valor": 10.0, "loja": "Bazar Exemplo"})
        (prompt, _, arquivos), kw = ia.call_args
        self.assertEqual((arquivos[0][0], arquivos[0][1], kw["tarefa"]), (PNG, "image/png", "InventarIA: ler anexo"))
        self.assertIn("Nunca extraia nem devolva número de série, IMEI", prompt)
        with mock.patch.object(S, "SUPERVISOR_TOKEN", "x"), mock.patch.object(S, "chat_com_arquivos", return_value=None):
            self.assertApiError(502, S.ai_ler_anexo, self.it["id"], f)
        with mock.patch.object(S, "SUPERVISOR_TOKEN", "x"), mock.patch.object(S, "chat_com_arquivos", return_value="sem json"):
            self.assertApiError(502, S.ai_ler_anexo, self.it["id"], f)
        self.assertApiError(503, S.ai_ler_anexo, self.it["id"], f)
        self.store.settings["ai"] = False
        self.assertApiError(409, S.ai_ler_anexo, self.it["id"], f, msg_part="IA está desligada")
        self.store.settings.update(ai=True, anexos=False)
        self.assertApiError(409, S.ai_ler_anexo, self.it["id"], f, msg_part="anexos estão desligados")


class Notebook(Base):
    def setUp(self):
        super().setUp()
        pasta = tempfile.mkdtemp(prefix="inv-nb-")
        self.estado = os.path.join(pasta, "estado.json")
        p = mock.patch.object(S, "NB_ESTADO_ARQ", self.estado)
        p.start()
        self.addCleanup(p.stop)
        S._nb_cache.update(mtime=None, valor={})
        self.store.settings["correria"] = True

    def grava(self, corpo):
        with open(self.estado, "w", encoding="utf-8") as fh:
            json.dump(corpo, fh)
        t = time.time() + len(json.dumps(corpo))  # o mtime muda a cada gravação (o cache relê)
        os.utime(self.estado, (t, t))

    def test_so_com_o_correria_conectado(self):
        f = self.guarda()["anexos"][0]["file"]
        self.assertEqual(S.nb_info(), {"conectado": False, "envios": {}})
        self.assertApiError(409, S.nb_mandar, self.it["id"], f, msg_part="não está conectado")
        self.grava({"conectado": False})
        self.assertFalse(S.nb_conectado())
        self.grava({"conectado": True})
        self.store.settings["correria"] = False
        self.assertFalse(S.nb_conectado(), "o CorrerIA desligado aqui: não leva")
        self.store.settings["correria"] = True
        self.assertTrue(S.nb_conectado())
        with open(self.estado, "w") as fh:
            fh.write("{meio escrito")
        os.utime(self.estado, (time.time() + 999, time.time() + 999))
        self.assertFalse(S.nb_conectado())

    def test_a_pasta_de_entrada_e_o_status(self):
        f = self.guarda()["anexos"][0]["file"]
        slug = f[:-4]
        self.grava({"conectado": True})
        r = S.nb_mandar(self.it["id"], f)
        self.assertEqual(r["status"], {"estado": "fila"})
        with open(os.path.join(S.NB_ENTRADA, f), "rb") as fh:
            self.assertEqual(fh.read(), PDF)
        with open(os.path.join(S.NB_ENTRADA, f"{slug}.json"), encoding="utf-8") as fh:
            meta = json.load(fh)
        self.assertEqual((meta["titulo"], meta["app"]), (f"{self.it['name']} — Nota fiscal da TV.pdf", "inventario"))
        self.assertRegex(meta["pedido_em"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}$")
        self.assertTrue(self.store.item(self.it["id"])["anexos"][0]["nb"])
        self.assertEqual(S.nb_info()["envios"], {f: {"estado": "fila"}})
        os.unlink(os.path.join(S.NB_ENTRADA, f))  # o CorrerIA levou
        self.grava({"conectado": True, "ultimo": {f"inventario/{slug}": {"estado": "enviado", "em": "2026-12-13T21:40:00-03:00", "fonte_id": "x"}}})
        self.assertEqual(S.nb_status(f), {"estado": "enviado", "em": "2026-12-13T21:40:00-03:00", "motivo": ""})
        self.grava({"conectado": True, "ultimo": {f"inventario/{slug}": {"estado": "erro", "motivo": "O notebook está cheio"}}})
        self.assertEqual(S.nb_info()["envios"][f]["motivo"], "O notebook está cheio")
        self.grava({"conectado": True, "ultimo": "lixo"})
        self.assertIsNone(S.nb_status(f))
        self.store.settings["anexos"] = False
        self.assertApiError(409, S.nb_mandar, self.it["id"], f, msg_part="anexos estão desligados")
        self.assertEqual(S.nb_info(), {"conectado": False, "envios": {}})


class CorrerIA(Base):
    def chamar(self, nome, args=None, anexo=None, anexos=None):
        return F.chamar(S, nome, args or {}, ANA, anexo=anexo, anexos=anexos)

    def test_a_ferramenta_lista_so_os_nomes(self):
        self.assertIn("anexos", {f["nome"] for f in F.lista(S)})
        self.assertIn("anexos", S.correria_recursos())
        self.guarda()
        out = json.loads(self.chamar("anexos", {"id": self.it["id"]}))
        self.assertEqual(out["anexos"], [{"nome": "Nota fiscal da TV.pdf", "tipo": "PDF", "tamanho_kb": 1, "em": out["anexos"][0]["em"]}])
        self.assertNotIn("file", json.dumps(out))
        self.assertIn("não tem anexos", self.chamar("anexos", {"id": "sal-002"}))
        self.store.sell_item(self.it["id"], 10, "2026-11-01", None)
        self.assertTrue(json.loads(self.chamar("anexos", {"id": self.it["id"]}))["vendido"])
        self.store.settings["anexos"] = False
        self.assertNotIn("anexos", {f["nome"] for f in F.lista(S)})
        with self.assertRaises(F.ErroFerramenta) as cm:
            self.chamar("anexos", {"id": "sal-002"})
        self.assertIn("Anexos", str(cm.exception))

    def test_um_consumivel_nao_tem(self):
        self.store.settings["consumiveis"] = True
        self.store.create_room({"kind": "consumiveis"})
        area = next(r for r in self.store.data["rooms"] if r.get("kind") == "consumiveis")
        c = self.store.create_items([{"room": area["id"], "name": "Creme inventado"}], None)[0]
        with self.assertRaises(F.ErroFerramenta) as cm:
            self.chamar("anexos", {"id": c["id"]})
        self.assertIn("consumíveis não têm anexos", str(cm.exception))

    def test_ler_arquivo_aceita_pdf_e_png(self):
        self.assertEqual(F.POR_NOME["ler_arquivo"]["anexo"], ["image/jpeg", "image/png", "application/pdf"])
        self.store.settings["ai"] = True
        vistos = []

        def ia(body):
            vistos.append(body.get("_arquivo") or body.get("file"))
            return {"items": [{"name": "Televisão inventada", "cat": "eletronicos"}]}
        with mock.patch.object(S, "ai_identify", side_effect=ia):
            out = self.chamar("ler_arquivo", {}, anexos=[{"tipo": "application/pdf", "b64": base64.b64encode(PDF).decode()},
                                                         {"tipo": "image/png", "b64": "data:image/png;base64," + base64.b64encode(PNG).decode()}])
        self.assertIn("Televisão inventada", out)
        self.assertEqual(vistos, [(PDF, "application/pdf"), (PNG, "image/png")])
        self.assertEqual(os.listdir(S.PHOTOS_DIR).__len__(), len([x for x in os.listdir(S.PHOTOS_DIR)]), "nada guardado nas fotos")
        with self.assertRaises(F.ErroFerramenta):
            self.chamar("ler_arquivo", {}, anexo={"tipo": "application/pdf", "b64": base64.b64encode(PDF).decode()[:-3] + "*=="})

    def test_ai_identify_com_o_arquivo_cru(self):
        ha = self.fake_ha()
        self.store.settings["ai"] = True
        with mock.patch.object(S, "ha_request", return_value={"service_response": {"data": {"items": [{"name": "Manual inventado", "cat": "outros"}]}}}) as req:
            r = S.ai_identify({"_arquivo": (PDF, "application/pdf")})
        self.assertEqual(r["items"][0]["name"], "Manual inventado")
        att = req.call_args[0][2]["attachments"][0]
        self.assertEqual(att["media_content_type"], "application/pdf")
        self.assertTrue(att["media_content_id"].endswith(".pdf"))
        self.assertApiError(400, S.ai_identify, {"_arquivo": [PDF, "application/pdf"]}, msg_part="Envie uma foto")
        del ha
