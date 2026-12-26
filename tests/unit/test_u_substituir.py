"""1.157.0: Substituir e Arquivar um consumível (o dono: "eu fui no mercado e comprei outra marca de sabonete, não quer
dizer que a que tinha nunca mais vai ser comprada… eu quero substituir mas posso ficar transicionando entre os
consumíveis"). O Store (archive_item, substitute), o que fica de fora (visible_data, a avaliação de vários, os outros
apps), o parecer que fica guardado e as ferramentas do CorrerIA (substituir_consumivel, substituir_por_foto,
arquivar_consumivel, buscar_itens com arquivados, ver_item, pareceres)."""
import base64
import os
import json
from unittest import mock

from _boot import UnitBase, server as S

import ferramentas as F

ANA = {"id": "person.ana", "nome": "Ana"}
FOTO = {"tipo": "image/jpeg", "nome": "foto.jpg", "b64": "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8" + b"x" * 200).decode()}


class Base(UnitBase):
    def setUp(self):
        super().setUp()
        self.store.settings["consumiveis"] = True
        self.area = self.store.create_room({"kind": "consumiveis"})
        self.sab, self.pilha = self.store.create_items([
            {"room": self.area["id"], "name": "Sabonete Aurora", "cat": "c-higiene", "dur": 30},
            {"room": self.area["id"], "name": "Pilhas Rex"}], "Ana")

    def chamar(self, nome, args, anexo=None):
        return F.chamar(S, nome, args, ANA, "CorrerIA", **({"anexo": anexo} if anexo else {}))

    def erro(self, nome, args, parte, anexo=None):
        with self.assertRaises(F.ErroFerramenta) as cm:
            self.chamar(nome, args, anexo)
        self.assertIn(parte, str(cm.exception))


class Store(Base):
    def test_substituir_por_um_novo(self):
        out = self.store.substitute(self.sab["id"], {"name": "Sabonete Beto", "dur": 60}, "Ana")
        old, new = out["antigo"], out["novo"]
        self.assertEqual((out["criado"], out["reativado"]), (True, False))
        self.assertTrue(old["archived"])
        self.assertEqual(old["replacedBy"], new["id"])
        self.assertEqual((new["room"], new["cat"], new["dur"], new["name"]), (self.area["id"], "c-higiene", 60, "Sabonete Beto"))
        self.assertTrue(new["durAt"])
        # sem a duração, a do antigo
        out = self.store.substitute(new["id"], {"name": "Sabonete Davi"}, "Ana")
        self.assertEqual(out["novo"]["dur"], 60)

    def test_ir_e_voltar_entre_os_dois(self):
        new = self.store.substitute(self.sab["id"], {"name": "Sabonete Beto"}, "Ana")["novo"]
        out = self.store.substitute(new["id"], {"id": self.sab["id"], "dur": 45}, "Ana")
        self.assertEqual((out["criado"], out["reativado"]), (False, True))
        volta = self.store.item(self.sab["id"])
        self.assertNotIn("archived", volta)
        self.assertNotIn("replacedBy", volta)
        self.assertEqual(volta["dur"], 45)
        self.assertEqual(self.store.item(new["id"])["replacedBy"], self.sab["id"])
        # um que já estava em uso entra no lugar: nem criado, nem reativado
        out = self.store.substitute(self.sab["id"], {"id": self.pilha["id"]}, "Ana")
        self.assertEqual((out["criado"], out["reativado"]), (False, False))

    def test_os_erros(self):
        self.assertApiError(404, self.store.substitute, "nao-existe", {"name": "X"}, "Ana")
        casa = next(i for i in self.store.data["items"] if not self.store.is_cons(i["room"]))
        self.assertApiError(400, self.store.substitute, casa["id"], {"name": "X"}, "Ana")
        self.assertApiError(400, self.store.archive_item, casa["id"], True, "Ana")
        self.assertApiError(400, self.store.substitute, self.sab["id"], {"id": self.sab["id"]}, "Ana")
        self.assertApiError(400, self.store.substitute, self.sab["id"], {"name": "X", "dur": 9999}, "Ana")
        self.assertApiError(400, self.store.substitute, self.sab["id"], {"name": ""}, "Ana")
        self.store.archive_item(self.sab["id"], True, "Ana")
        self.assertApiError(409, self.store.substitute, self.sab["id"], {"name": "X"}, "Ana")

    def test_o_desfazer_devolve_o_dia_e_o_no_lugar_dele(self):
        """1.226.0: o arquivado voltava aos arquivados com a data de hoje e sem dizer quem ficou no lugar dele."""
        era = {"archived": "2026-01-10T08:00:00-03:00", "replacedBy": self.sab["id"]}
        self.store.item(self.pilha["id"]).update(era)
        self.store.substitute(self.sab["id"], {"id": self.pilha["id"]}, "Ana")
        self.assertFalse(self.store.item(self.pilha["id"]).keys() & era.keys())
        for manda, fica in ((era, era), ({"archived": era["archived"], "replacedBy": "nao-existe"}, {"archived": era["archived"]}),
                            ({"archived": era["archived"], "replacedBy": None}, {"archived": era["archived"]})):
            self.store.update_items([{"id": self.pilha["id"], "archived": False}], "Ana")
            self.store.update_items([{"id": self.pilha["id"], **manda}], "Ana")
            self.assertEqual({k: v for k, v in self.store.item(self.pilha["id"]).items() if k in era}, fica)
        for torto in (True, "ontem", 7):
            self.store.update_items([{"id": self.pilha["id"], "archived": False}], "Ana")
            self.store.update_items([{"id": self.pilha["id"], "archived": torto}], "Ana")
            self.assertGreater(self.store.item(self.pilha["id"])["archived"], "2026-02", "sem um dia que valha, agora")

    def test_arquivar_e_voltar(self):
        it = self.store.archive_item(self.pilha["id"], True, "Ana")
        quando = it["archived"]
        self.assertEqual(self.store.archive_item(self.pilha["id"], True, "Ana")["archived"], quando, "de novo: a mesma data")
        it = self.store.archive_item(self.pilha["id"], False, "Ana")
        self.assertNotIn("archived", it)

    def test_mover_para_a_casa_tira_o_arquivado(self):
        self.store.archive_item(self.pilha["id"], True, "Ana")
        it = self.store.update_item(self.pilha["id"], {"room": "sala"}, "Ana")
        self.assertNotIn("archived", it)

    def test_o_desfazer_traz_o_arquivado(self):
        out = self.store.substitute(self.sab["id"], {"name": "Sabonete Beto"}, "Ana")
        old = out["antigo"]
        self.store.delete_item(old["id"])
        back = self.store.create_items([{**old, "_restore": True}], "Ana", restore=True)[0]
        self.assertEqual((back["archived"], back["replacedBy"]), (old["archived"], old["replacedBy"]))


class ForaDaVista(Base):
    def test_visible_data_e_os_outros_apps(self):
        self.store.archive_item(self.pilha["id"], True, "Ana")
        ids = {i["id"] for i in S.visible_data()[1]}
        self.assertNotIn(self.pilha["id"], ids)
        self.assertIn(self.sab["id"], ids)
        self.assertIn(self.pilha["id"], {i["id"] for i in S.visible_data(arquivados=True)[1]})

    def test_o_parecer_fica_guardado(self):
        S.par_save(self.sab["id"], {"nota": 4, "resumo": "Bom."})
        self.store.settings["ai"] = True
        new = self.store.substitute(self.sab["id"], {"name": "Sabonete Beto"}, "Ana")["novo"]
        S.par_save(new["id"], {"nota": 3, "resumo": "Ok."})  # o par_save limpa só os apagados
        self.assertEqual(S.par_of(self.sab["id"])["nota"], 4, "o arquivado continua com o parecer")
        ov = S.par_overview()
        self.assertEqual(ov["itens"][self.sab["id"]], {"nota": 4, "at": mock.ANY, "arquivado": True})
        self.assertNotIn("arquivado", ov["itens"][new["id"]])
        # a avaliação dos que faltam não pega o arquivado: sem parecer, só a pilha, que está nos arquivados
        self.store.archive_item(self.pilha["id"], True, "Ana")
        with mock.patch.object(S, "SUPERVISOR_TOKEN", "x"), mock.patch.object(S.threading, "Thread") as th:
            self.assertApiError(400, S.par_lote_start, {})
            self.store.archive_item(self.pilha["id"], False, "Ana")
            S.par_lote_start({})
        self.assertEqual(th.call_args.kwargs["args"][1], [self.pilha["id"]])


class Ferramentas(Base):
    def test_a_lista(self):
        self.assertEqual(F.POR_NOME["substituir_por_foto"]["anexo"], ["image/jpeg"])
        self.assertNotIn("anexo", F.POR_NOME["substituir_consumivel"])
        for n in ("substituir_consumivel", "substituir_por_foto", "arquivar_consumivel"):
            self.assertTrue(F.POR_NOME[n]["grava"])
            self.assertFalse(F.POR_NOME[n].get("apaga"))

    def test_substituir_por_nome_e_voltar_ao_arquivado(self):
        txt = self.chamar("substituir_consumivel", {"antigo": self.store.tag(self.sab), "novo": "Sabonete Beto", "duracao_dias": 60})
        self.assertIn("Substituído: Sabonete Aurora foi para os arquivados (o parecer dele fica guardado). No lugar, Sabonete Beto", txt)
        self.assertIn("cadastrado agora, dura 2 meses", txt)
        beto = next(i for i in self.store.data["items"] if i["name"] == "Sabonete Beto")
        # o arquivado pelo nome, sem acento nem maiúscula: volta
        txt = self.chamar("substituir_consumivel", {"antigo": beto["id"], "novo": "sabonete aurora"})
        self.assertIn("voltou dos arquivados", txt)
        self.assertNotIn("archived", self.store.item(self.sab["id"]))
        # um que está em uso
        self.assertIn("já estava cadastrado", self.chamar("substituir_consumivel", {"antigo": self.sab["id"], "novo": self.pilha["id"]}))
        self.erro("substituir_consumivel", {"antigo": "nao-existe", "novo": "X"}, "Item não encontrado")
        casa = next(i for i in self.store.data["items"] if not self.store.is_cons(i["room"]))
        self.erro("substituir_consumivel", {"antigo": casa["id"], "novo": "X"}, "não é um consumível")
        self.erro("substituir_consumivel", {"antigo": self.pilha["id"], "novo": "X", "duracao_dias": -1}, "duracao_dias")

    def test_pela_foto(self):
        lido = {"items": [{"name": "Sabonete Beto", "details": "Barra, 90 g.", "cat": "c-higiene"}]}
        with mock.patch.object(S, "ai_enabled", return_value=True), mock.patch.object(S, "ai_identify", return_value=lido) as ia:
            txt = self.chamar("substituir_por_foto", {"antigo": self.sab["id"], "duracao_dias": 60}, FOTO)
        self.assertEqual(ia.call_args.args[0]["consumivel"], True)
        self.assertIn("No lugar, Sabonete Beto", txt)
        beto = next(i for i in self.store.data["items"] if i["name"] == "Sabonete Beto")
        self.assertEqual((beto["dur"], beto["details"], len(beto["photos"])), (60, "Barra, 90 g.", 1))
        # com o nome de um arquivado: volta, e fica com a foto (não tinha nenhuma)
        with mock.patch.object(S, "ai_identify") as ia:
            txt = self.chamar("substituir_por_foto", {"antigo": beto["id"], "nome": "Sabonete Aurora"}, FOTO)
        ia.assert_not_called()
        self.assertIn("voltou dos arquivados", txt)
        self.assertEqual(len(self.store.item(self.sab["id"])["photos"]), 1)
        self.erro("substituir_por_foto", {"antigo": beto["id"], "nome": "X"}, "já está nos arquivados", FOTO)

    def test_1_160_1_pela_foto_com_varias_fotos(self):
        """1.160.1: todas as fotos da mensagem vão para o que entra (a IA lê a primeira); o que já existia com foto fica com as dele."""
        fotos = [{"tipo": "image/jpeg", "nome": f"f{k}.jpg", "b64": "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8" + bytes([k]) * 200).decode()}
                 for k in (1, 2, 3)]
        lido = {"items": [{"name": "Sabonete Beto", "details": "", "cat": "c-higiene"}]}
        with mock.patch.object(S, "ai_enabled", return_value=True), mock.patch.object(S, "ai_identify", return_value=lido) as ia:
            F.chamar(S, "substituir_por_foto", {"antigo": self.sab["id"]}, ANA, "CorrerIA", anexo=fotos[-1], anexos=fotos)
        beto = next(i for i in self.store.data["items"] if i["name"] == "Sabonete Beto")
        self.assertEqual(ia.call_count, 1)
        self.assertEqual(ia.call_args.args[0]["file"], beto["photos"][0], "a IA lê a primeira")
        self.assertEqual(len(beto["photos"]), 3)
        antes = set(os.listdir(S.PHOTOS_DIR))
        F.chamar(S, "substituir_por_foto", {"antigo": self.pilha["id"], "nome": "Sabonete Beto"}, ANA, "CorrerIA", anexo=fotos[-1], anexos=fotos)
        self.assertEqual(set(os.listdir(S.PHOTOS_DIR)), antes, "já tinha as fotos dele: as novas não ficam")
        with mock.patch.object(S, "ai_enabled", return_value=False), self.assertRaises(F.ErroFerramenta):
            F.chamar(S, "substituir_por_foto", {"antigo": beto["id"]}, ANA, "CorrerIA", anexo=fotos[-1], anexos=fotos)
        self.assertEqual(set(os.listdir(S.PHOTOS_DIR)), antes, "sem ler, as fotos saem")

    def test_pela_foto_sem_a_ia_ou_sem_ler(self):
        with mock.patch.object(S, "ai_enabled", return_value=False):
            self.erro("substituir_por_foto", {"antigo": self.sab["id"]}, "IA do InventarIA está desligada", FOTO)
        with mock.patch.object(S, "ai_enabled", return_value=True), mock.patch.object(S, "ai_identify", return_value={"items": []}):
            self.erro("substituir_por_foto", {"antigo": self.sab["id"]}, "Não reconheci o produto", FOTO)
        with mock.patch.object(S, "ai_enabled", return_value=True), mock.patch.object(S, "ai_identify", side_effect=S.ApiError(502, "Fora do ar.")):
            self.erro("substituir_por_foto", {"antigo": self.sab["id"]}, "Não consegui ler a foto (Fora do ar.)", FOTO)

    def test_arquivar_buscar_e_ver(self):
        self.assertIn("foi para os arquivados", self.chamar("arquivar_consumivel", {"id": self.pilha["id"]}))
        self.assertIn("já está nos arquivados", self.chamar("arquivar_consumivel", {"id": self.pilha["id"]}))
        achados = json.loads(self.chamar("buscar_itens", {"arquivados": True}))
        self.assertEqual([i["id"] for i in achados["itens"]], [self.pilha["id"]])
        self.assertTrue(achados["itens"][0]["arquivado_em"])
        self.assertNotIn(self.pilha["id"], [i["id"] for i in json.loads(self.chamar("buscar_itens", {}))["itens"]])
        self.erro("buscar_itens", {"arquivados": "sim"}, "arquivados é true ou false")
        self.assertIn("voltou a ser usado", self.chamar("arquivar_consumivel", {"id": self.pilha["id"], "voltar_a_usar": True}))
        self.assertIn("já está em uso", self.chamar("arquivar_consumivel", {"id": self.pilha["id"], "voltar_a_usar": True}))
        self.chamar("substituir_consumivel", {"antigo": self.sab["id"], "novo": "Sabonete Beto"})
        ver = json.loads(self.chamar("ver_item", {"id": self.sab["id"]}))
        self.assertTrue(ver["arquivado_em"])
        self.assertEqual(ver["substituido_por"]["nome"], "Sabonete Beto")

    def test_pareceres_com_o_arquivado(self):
        self.store.settings["ai"] = True
        S.par_save(self.sab["id"], {"nota": 4, "resumo": "Bom."})
        self.store.archive_item(self.sab["id"], True, "Ana")
        self.store.archive_item(self.pilha["id"], True, "Ana")
        with mock.patch.object(S, "ai_enabled", return_value=True):
            out = json.loads(self.chamar("pareceres", {}))
        self.assertEqual(out["com_parecer"][0]["arquivado"], True)
        self.assertNotIn(self.pilha["id"], [x["id"] for x in out["sem_parecer"]], "o arquivado sem parecer não pede avaliação")
