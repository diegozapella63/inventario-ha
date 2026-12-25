"""1.224.0 (IN-R42): os Apagados de Mais › Configurações › Dados: o que saiu nos últimos 30 dias, inteiro, e o Trazer de volta
(o apagados.py, o Store e as ferramentas do CorrerIA). As fotos e os anexos esperam no disco o mesmo tempo. Casa inventada."""
import copy
import json
import os
import time
from unittest import mock

from _boot import UnitBase, server as S

import apagados as AP
import ferramentas as F

DIA = 86400
JPG = b"\xff\xd8\xff\xe0" + b"\x00" * 200
PDF = b"%PDF-1.4\n% nota inventada\n%%EOF\n"


class Base(UnitBase):
    def setUp(self):
        super().setUp()
        self.agora = time.time()

    def lista(self):
        return S.apagados_lista()

    def volta(self, n=0):
        return S.trazer_de_volta(self.lista()[n]["id"])

    def foto(self, nome):
        for d in (S.PHOTOS_DIR, S.THUMBS_DIR):
            with open(os.path.join(d, nome), "wb") as f:
                f.write(JPG)
        return nome

    def no_disco(self, nome):
        return os.path.exists(os.path.join(S.PHOTOS_DIR, nome))


class OArquivo(Base):
    def ap(self):
        a = AP.Apagados(S.APAGADOS_ARQ, S.read_json, S.write_json_atomic)
        a.abrir()
        return a

    def test_guarda_e_reabre(self):
        self.store.delete_item("sal-001")
        self.assertEqual([x["dado"]["id"] for x in self.ap().itens], ["sal-001"], "reiniciar o app não perde nada")
        if os.name != "nt":  # o Windows não guarda o 600
            self.assertEqual(os.stat(S.APAGADOS_ARQ).st_mode & 0o777, 0o600)

    def test_o_estragado_recomeca(self):
        for lixo in ("{", "[]", '{"itens": 3}', "null"):
            with open(S.APAGADOS_ARQ, "w", encoding="utf-8") as f:
                f.write(lixo)
            self.assertEqual(self.ap().itens, [], lixo)

    def test_so_entram_os_que_servem(self):
        bom = {"id": "a", "em": self.agora, "tipo": "item", "dado": {"id": "sal-001", "name": "Sofá"}}
        ruins = [3, {**bom, "id": 1}, {**bom, "em": True}, {**bom, "em": "ontem"}, {**bom, "tipo": "outro"}, {**bom, "dado": []}, {**bom, "dado": {"id": "x"}}]
        S.write_json_atomic(S.APAGADOS_ARQ, {"itens": [*ruins, bom, {**bom, "id": "b", "em": self.agora + 90 * DIA}]})
        a = self.ap()
        self.assertEqual([x["id"] for x in a.itens], ["a", "b"])
        self.assertLessEqual(a.itens[1]["em"], time.time(), "o relógio que andou para trás não guarda ninguém para sempre")

    def test_no_maximo_300_e_30_dias(self):
        a = self.ap()
        with mock.patch.object(AP, "MAX", 3):
            for n in range(5):
                a.apagou("item", [{"id": f"x-{n}", "name": f"Item {n}"}], lambda d: None)
        self.assertEqual([x["dado"]["id"] for x in a.itens], ["x-4", "x-3", "x-2"], "o mais novo primeiro")
        a.itens[1]["em"] -= 31 * DIA
        self.assertEqual([x["dado"]["id"] for x in a.fora()], ["x-4", "x-2"])
        self.assertEqual((a.tem("x-3"), a.tem("x-2"), a.pega(a.itens[1]["id"])), (False, True, None))
        a.limpa()
        self.assertEqual(len(self.ap().itens), 2)

    def test_sem_gravar_ninguem_percebe(self):
        def cheio(*_a):
            raise OSError("disco cheio")
        self.store.apagados.gravar = cheio
        self.assertEqual(self.store.delete_item("sal-001")["id"], "sal-001", "o pedido de apagar segue")
        self.assertEqual(len(self.lista()), 1)

    def test_nada_a_guardar(self):
        self.store.apagados.apagou("item", [], lambda d: None)
        self.assertEqual(self.lista(), [])


class Item(Base):
    def test_volta_como_era(self):
        self.store.settings["anexos"] = True
        S.anexo_guardar("sal-001", PDF, "Nota.pdf")
        self.store.update_item("sal-001", {"warranty": "2027-01-06", "sale": {"price": 900}, "brand": "Marca", "model": "M1", "photos": [self.foto("sofa.jpg")]}, "Beto")
        era = copy.deepcopy(self.item("sal-001"))
        self.store.delete_item("sal-001")
        x = self.lista()[0]
        self.assertEqual((x["tipo"], x["item"], x["nome"], x["comodo"], x["area"], x["junto"]), ("item", "sal-001", era["name"], "Sala de estar", "", False))
        r = S.trazer_de_volta(x["id"])
        self.assertEqual((r["tipo"], r["onde"], r["item"]["id"]), ("item", "Sala de estar", "sal-001"))
        self.assertNotIn("ligou", r)
        self.assertEqual(self.item("sal-001"), era)
        self.assertEqual(self.lista(), [])
        self.assertApiError(404, S.trazer_de_volta, x["id"], msg_part="não está mais nos Apagados")
        self.assertApiError(404, S.trazer_de_volta, None)

    def test_o_desfazer_tira_da_lista(self):
        it = copy.deepcopy(self.store.delete_item("sal-001"))
        self.store.create_items([it], None, restore=True)
        self.assertEqual(self.lista(), [])
        self.store.delete_item("sal-002", guardar=False)  # o Desfazer de quem acabou de criar
        self.assertEqual(self.lista(), [])

    def test_o_comodo_que_nao_existe_mais(self):
        for i in list(self.items_in("varanda")):
            self.store.delete_item(i["id"])
        n = len(self.lista())
        self.store.delete_room("varanda")
        r = self.volta(1)
        sem = self.store.room(r["item"]["room"])
        self.assertEqual((r["onde"], sem["name"], sem["code"]), ("Sem cômodo", "Sem cômodo", "SEM"))
        self.assertTrue(sem["cor"])
        self.assertEqual(self.lista()[1]["comodo"], "Varanda", "o nome de quando saiu")
        self.volta(1)
        juntos = self.items_in(sem["id"])
        self.assertEqual(len(juntos), 2)
        self.assertEqual(sorted(i["seq"] for i in juntos), [1, 2])
        self.assertTrue(all(i["id"].startswith("var-") for i in juntos), "o id fica: as tarefas e as novidades acham o item")
        self.assertEqual(len([r for r in self.store.data["rooms"] if r["name"] == "Sem cômodo"]), 1)
        self.assertEqual(len(self.lista()), n - 1)

    def test_o_numero_a_categoria_e_o_id_ocupados(self):
        self.store.data["cats"] = S.default_cats() + [{"id": "festa", "name": "Festa", "cor": "rosa"}]
        self.store.update_item("sal-001", {"cat": "festa"}, None)
        velho = copy.deepcopy(self.store.delete_item("sal-001"))
        self.store.delete_cat("festa")
        self.item("sal-002").update(seq=velho["seq"])
        novo = dict(copy.deepcopy(self.item("sal-003")), id="sal-001", createdAt="2020-01-01T10:00:00-03:00")
        self.store.data["items"].append(novo)
        r = self.volta()["item"]
        self.assertEqual(r["cat"], "outros")
        self.assertNotEqual(r["seq"], velho["seq"])
        self.assertRegex(r["id"], r"^sal-001-[0-9a-f]{4}$")
        self.assertEqual(len({i["id"] for i in self.store.data["items"]}), len(self.store.data["items"]))

    def test_a_foto_que_sumiu_do_disco(self):
        self.store.update_item("sal-001", {"photos": [self.foto("a.jpg"), self.foto("b.jpg")]}, None)
        self.store.delete_item("sal-001")
        os.unlink(os.path.join(S.PHOTOS_DIR, "a.jpg"))
        self.assertEqual(self.volta()["item"]["photos"], ["b.jpg"])

    def test_o_bem_e_o_consumivel(self):
        self.store.settings.update(consumiveis=True, bens=True)
        cons = self.store.create_room({"kind": "consumiveis"})
        bens = self.store.create_room({"kind": "bens"})
        pasta = self.store.create_items([{"room": cons["id"], "name": "Pasta de dente", "cat": "c-higiene", "dur": 30, "usedIn": ["quarto", "varanda"]}], "Ana")[0]
        carro = self.store.create_items([{"room": bens["id"], "name": "Carro", "cat": "veiculos", "value": 50000}], None)[0]
        self.store.set_gosto(pasta["id"], {"gosto": "amei", "porque": "Não arde"}, "Ana")
        self.store.archive_item(pasta["id"], True, "Ana")
        era = copy.deepcopy(self.item(pasta["id"]))
        for i in (pasta, carro):
            self.store.delete_item(i["id"])
        for i in list(self.items_in("varanda")):
            self.store.delete_item(i["id"])
        self.store.delete_room("varanda")
        self.store.settings.update(consumiveis=False, bens=True)
        self.store.data["rooms"] = [r for r in self.store.data["rooms"] if not r.get("kind")]
        self.store.data["consCats"] = [{"id": "c-outros", "name": "Outros"}, {"id": "c-pets", "name": "Pets"}]
        por = {x["nome"]: x for x in self.lista()}
        self.assertEqual([(por[n]["area"], por[n]["comodo"]) for n in ("Pasta de dente", "Carro")], [("consumiveis", "Consumíveis"), ("bens", "Bens")])
        r = S.trazer_de_volta(por["Pasta de dente"]["id"])
        self.assertEqual((r["onde"], r["ligou"]), ("Consumíveis", "Liguei os consumíveis."))
        self.assertTrue(S.consumiveis_enabled())
        it = self.item(pasta["id"])
        self.assertEqual({k: it[k] for k in ("gosto", "archived", "dur", "durAt", "createdAt")}, {k: era[k] for k in ("gosto", "archived", "dur", "durAt", "createdAt")})
        self.assertEqual((it["usedIn"], it["cat"]), (["quarto"], "c-outros"), "sem o cômodo e a categoria que saíram")
        r = S.trazer_de_volta(por["Carro"]["id"])
        self.assertEqual((r["onde"], r.get("ligou")), ("Bens", None))
        self.assertEqual(self.store.room(r["item"]["room"])["kind"], "bens")

    def test_a_opcao_que_nao_grava_nao_segura(self):
        self.store.delete_item("sal-001")
        self.store.settings["itens"] = False
        with mock.patch.object(S, "itens_enabled", return_value=False), mock.patch.object(S, "aplicar_ajustes", side_effect=S.ApiError(500, "disco cheio")):
            r = self.volta()
        self.assertNotIn("ligou", r)
        self.assertTrue(self.item("sal-001"))

    def test_sem_gravar_o_inventario_continua_na_lista(self):
        self.store.delete_item("sal-001")
        with mock.patch.object(S, "write_json_atomic", side_effect=OSError("disco cheio")):
            self.assertApiError(500, self.volta, msg_part="Nada foi salvo")
        self.assertIsNone(self.item("sal-001"))
        self.assertEqual(len(self.lista()), 1)


class VendidoEComodo(Base):
    def test_o_vendido_volta_para_o_lugar(self):
        for n, iid in enumerate(("sal-001", "sal-002", "sal-003")):
            self.store.sell_item(iid, 100 + n, "2026-11-01", "Ana")
            self.item(iid)
        ordem = [v["id"] for v in self.store.sold()]
        era = copy.deepcopy(self.store.sold_item("sal-002"))
        for n, v in enumerate(self.store.sold()):  # vendidos em segundos diferentes
            v["soldTs"] = f"2026-11-01T10:00:0{n}-03:00"
        era["soldTs"] = "2026-11-01T10:00:01-03:00"
        self.store.delete_sold("sal-002")
        x = self.lista()[0]
        self.assertEqual((x["tipo"], x["comodo"]), ("vendido", "Sala de estar"))
        r = S.trazer_de_volta(x["id"])
        self.assertEqual((r["tipo"], r["onde"], r["sold"]), ("vendido", "Vendidos", era))
        self.assertEqual([v["id"] for v in self.store.sold()], ordem)

    def test_o_comodo_volta_com_as_fotos_e_no_lugar(self):
        ordem = [r["id"] for r in self.store.data["rooms"]]
        for i in list(self.items_in("quarto")):
            self.store.delete_item(i["id"])
        era = copy.deepcopy(self.store.delete_room("quarto"))
        x = self.lista()[0]
        self.assertEqual((x["tipo"], x["nome"], x["comodo"]), ("comodo", "Quarto", ""))
        r = S.trazer_de_volta(x["id"])
        self.assertEqual((r["tipo"], r["onde"]), ("comodo", "Cômodos"))
        self.assertEqual([r["id"] for r in self.store.data["rooms"]], ordem)
        self.assertEqual({k: r["room"][k] for k in ("id", "code", "name", "cor", "photos", "cover")}, {k: era[k] for k in ("id", "code", "name", "cor", "photos", "cover")})
        self.assertEqual(self.volta()["onde"], "Quarto", "e os itens voltam para ele")

    def test_outro_com_o_mesmo_nome_e_a_capa_que_sumiu(self):
        for i in list(self.items_in("quarto")):
            self.store.delete_item(i["id"])
        self.store.room("quarto").update(cover=1, photos=[{"file": "nao-existe.jpg", "label": ""}, {"file": self.foto("q.jpg"), "label": "Porta"}])
        self.store.delete_room("quarto")
        self.store.create_room({"name": "Quarto"})
        r = self.volta()["room"]
        self.assertEqual((r["id"], r["name"], r["cover"], [p["file"] for p in r["photos"]]), ("quarto-2", "Quarto", 0, ["q.jpg"]))
        self.assertEqual(len({x["code"] for x in self.store.data["rooms"]}), len(self.store.data["rooms"]))


class OsArquivos(Base):
    """A foto e o anexo saem do disco quando o item faz 30 dias nos Apagados, e não 30 dias depois disso."""

    def apaga(self):
        self.store.settings["anexos"] = True
        f = S.anexo_guardar("sal-001", PDF, "Nota.pdf")["anexos"][0]["file"]
        self.store.update_item("sal-001", {"photos": [self.foto("sofa.jpg")]}, None)
        self.store.delete_item("sal-001")
        for v in os.listdir(S.HISTORY_DIR):
            os.unlink(os.path.join(S.HISTORY_DIR, v))
        return os.path.join(S.ANEXOS_DIR, f)

    def test_ficam_30_dias_e_saem(self):
        anexo = self.apaga()
        os.utime(anexo, (self.agora - 90 * DIA,) * 2)  # um relógio de arquivo que não vale: quem segura é a lista
        S.faxina(self.agora + 29 * DIA)
        self.assertTrue(self.no_disco("sofa.jpg") and os.path.exists(anexo))
        self.assertEqual(len(self.lista()), 1)
        S.faxina(self.agora + 31 * DIA)
        self.assertFalse(self.no_disco("sofa.jpg") or os.path.exists(anexo))
        self.assertEqual(self.store.apagados.itens, [])

    def test_a_foto_que_outro_usa_fica(self):
        self.apaga()
        self.store.update_item("sal-002", {"photos": ["sofa.jpg"]}, None)
        S.faxina(self.agora + 31 * DIA)
        self.assertTrue(self.no_disco("sofa.jpg"))

    def test_a_de_dois_apagados_conta_do_ultimo(self):
        self.foto("casa.jpg")
        for iid in ("sal-001", "sal-002"):
            self.store.update_item(iid, {"photos": ["casa.jpg"]}, None)
            self.store.delete_item(iid)
        self.store.apagados.itens[1]["em"] -= 20 * DIA
        self.assertGreaterEqual(self.store.apagados.fotos(S.FOTO_NO_JSON)["casa.jpg"], int(self.agora))

    def test_uma_vez_por_dia_sem_reiniciar(self):
        class Parou(Exception):
            pass
        dias = iter([S.date(2026, 11, 4)] * 2 + [S.date(2026, 11, 5)] * 3 + [S.date(2026, 11, 6)] * 9)
        with mock.patch.object(S, "faxina", side_effect=[None, RuntimeError("inventado")]) as faz, \
                mock.patch.object(S, "date", mock.Mock(today=lambda: next(dias))), \
                mock.patch.object(S.time, "sleep", side_effect=[None, None, None, None, Parou]):
            with self.assertRaises(Parou):
                S.faxina_loop()
        self.assertEqual(faz.call_count, 2, "um erro não para o laço")

    def test_o_que_a_ia_guardou_dele_espera_junto(self):
        S.write_json_atomic(S.REC_FILE, {"sal-001": {"sig": "x", "recursos": ["a"]}, "nao-existe": {"sig": "y"}})
        S.write_json_atomic(S.PAR_FILE, {"sal-001": {"sig": "x"}, "nao-existe": {"sig": "y"}})
        S.write_json_atomic(S.MERC_FILE, {"sal-001": {"sig": "x"}, "nao-existe": {"sig": "y"}})
        self.store.delete_item("sal-001")
        S.rec_save("sal-002", {"recursos": ["b"]})
        S.par_save("sal-002", {"parecer": "bom"})
        S.merc_save("sal-002", {"preco_medio": 10})
        for arq in (S.REC_FILE, S.PAR_FILE, S.MERC_FILE):
            self.assertEqual(sorted(S.read_json(arq)), ["sal-001", "sal-002"], arq)


class TrocarOInventario(Base):
    def test_o_que_voltou_no_arquivo_sai_da_lista(self):
        antes = json.loads(json.dumps(self.store.data))
        self.store.delete_item("sal-001")
        for i in list(self.items_in("varanda")):
            self.store.delete_item(i["id"])
        self.store.delete_room("varanda")
        self.assertGreater(len(self.lista()), 2)
        self.store.replace_all(antes)
        self.assertEqual(self.lista(), [])

    def test_outro_item_com_o_mesmo_codigo_nao_conta(self):
        antes = json.loads(json.dumps(self.store.data))
        self.store.delete_item("sal-001")
        next(i for i in antes["items"] if i["id"] == "sal-001").update(name="Outra coisa", createdAt="2020-01-01T10:00:00-03:00")
        self.store.replace_all(antes)
        self.assertEqual([x["item"] for x in self.lista()], ["sal-001"])


class CorrerIA(Base):
    def chamar(self, nome, args=None):
        return F.chamar(S, nome, args or {}, {"id": "person.ana", "nome": "Ana"}, "WhatsApp")

    def erro(self, nome, args, parte):
        with self.assertRaises(F.ErroFerramenta) as cm:
            self.chamar(nome, args)
        self.assertIn(parte, str(cm.exception))

    def test_lista_e_traz_de_volta(self):
        self.assertEqual(json.loads(self.chamar("apagados")), {"apagados": [], "total": 0})
        txt = self.chamar("apagar_item", {"id": "sal-001"})
        self.assertTrue(txt.endswith("Por 30 dias, inventario_trazer_de_volta com o id sal-001 devolve com tudo."), txt)
        self.store.sell_item("sal-002", 10, "2026-11-01", None)
        self.assertIn("id sal-002", self.chamar("apagar_vendido", {"id": "sal-002"}))
        self.chamar("novo_comodo", {"nome": "Garagem"})
        self.assertIn("com o id garagem", self.chamar("editar_comodo", {"comodo": "Garagem", "apagar": True}))
        r = json.loads(self.chamar("apagados"))
        hoje = time.strftime("%Y-%m-%d")
        self.assertEqual(r["total"], 3)
        self.assertEqual([(x["id"], x["tipo"], x.get("de"), x["apagado_em"]) for x in r["apagados"]],
                         [("garagem", "cômodo", None, hoje), ("sal-002", "vendido", "Sala de estar", hoje), ("sal-001", "item", "Sala de estar", hoje)])
        self.assertEqual([x["id"] for x in json.loads(self.chamar("apagados", {"busca": "SOFA"}))["apagados"]], ["sal-001"])
        self.assertTrue(self.chamar("trazer_de_volta", {"id": "SAL-001"}).startswith("De volta em Sala de estar: Sofá"))
        self.assertEqual(self.chamar("trazer_de_volta", {"id": "garagem"}), "De volta em Cômodos: Garagem.")
        self.assertTrue(self.store.room("garagem") and self.item("sal-001"))

    def test_pelo_nome_e_os_erros(self):
        self.erro("trazer_de_volta", {"id": " "}, "Falta o id")
        self.erro("trazer_de_volta", {"id": "Sofá"}, "não está nos Apagados")
        for iid in ("sal-001", "sal-002"):
            self.store.update_item(iid, {"name": "Banqueta"}, None)
            self.store.delete_item(iid)
        self.erro("trazer_de_volta", {"id": "banqueta"}, "Há 2 apagados com esse nome. Mande o id de um: sal-002, sal-001.")
        with mock.patch.object(S.STORE, "trazer_de_volta", side_effect=S.ApiError(404, "saiu agora")):
            self.erro("trazer_de_volta", {"id": "sal-001"}, "saiu agora")
        self.store.settings["consumiveis"] = True
        cons = self.store.create_room({"kind": "consumiveis"})
        it = self.store.create_items([{"room": cons["id"], "name": "Sabonete", "cat": "c-higiene"}], None)[0]
        self.store.delete_item(it["id"])
        self.store.settings["consumiveis"] = False
        self.assertEqual(json.loads(self.chamar("apagados", {"busca": "sabonete"}))["apagados"][0]["tipo"], "consumível")
        self.assertTrue(self.chamar("trazer_de_volta", {"id": "sabonete"}).endswith("Liguei os consumíveis."))
