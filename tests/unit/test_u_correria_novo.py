"""1.139.0, o Adicionar pelo CorrerIA (o dono: "inserir do resolvia um item, do inventario um consumível, um bem… ele
deveria abrir a tela do próprio app"): o share/inventario/correria.json diz `tela` (o endereço desta tela no navegador, o
X-Ingress-Path do ingress, guardado em /data/tela.txt com 600) e `novos` (o que o + daqui cria, na ordem do menu, só o que
está ligado). Sem servidor: a ConexaoCorrerIA e as Configurações (r_settings) chamadas direto."""
import json
import os
import stat
import threading
from unittest import mock

from _boot import UnitBase, server as S

TELA = "/api/hassio_ingress/AbC-123_xyz789"


class Novos(UnitBase):
    def tipos(self):
        return [n["tipo"] for n in S.correria_novos()]

    def test_de_inicio_item_bem_comodo_e_venda(self):
        # de início: itens da casa e bens ligados, consumíveis desligados
        self.assertEqual(S.correria_novos(), [
            {"tipo": "item", "nome": "Item", "ic": "package"},
            {"tipo": "catalog", "nome": "Catalogar itens com IA", "ic": "sparkles"},  # 1.203.0: com a IA ligada (de início)
            {"tipo": "bem", "nome": "Bem", "ic": "car"},
            {"tipo": "comodo", "nome": "Cômodo", "ic": "door-open"},
            {"tipo": "categoria", "nome": "Categoria", "ic": "layers"},  # 1.203.0
            {"tipo": "venda", "nome": "Item à venda", "ic": "tag"},  # 1.142.0: o Pôr à venda
            {"tipo": "cupom", "nome": "Nota fiscal (NF-e / NFC-e)", "ic": "receipt"},  # 1.196.0 / 1.197.0
        ])

    def test_consumivel_so_com_os_consumiveis_ligados_na_ordem_do_menu(self):
        self.store.settings["consumiveis"] = True
        self.assertEqual(self.tipos(), ["item", "catalog", "bem", "consumivel", "comodo", "categoria", "venda", "gosto", "cupom"], "como no menu do +: item, catalogar, bem, consumível; o cômodo no fim")
        self.assertEqual(S.correria_novos()[3], {"tipo": "consumivel", "nome": "Consumível", "ic": "droplet"})

    def test_gostos_com_a_tela_amados_e_odiados(self):
        # 1.186.0 (o dono: "no correria no adicionar do inventaria ter a opção de adicionar amados e adicionar odiados"): com a
        # mesma condição da tela Amados e odiados, os consumíveis ligados. 1.203.0 (o dono: "no correria o adicionar deve ser
        # Gostos e tirar os dois botões de lá do item odiado e item amado"): um só, os Gostos
        self.assertNotIn("gosto", self.tipos(), "de início, sem os consumíveis, sem os Gostos")
        self.store.settings["consumiveis"] = True
        self.assertEqual(S.correria_novos()[-2], {"tipo": "gosto", "nome": "Gostos", "ic": "heart"}, "depois do item à venda")
        self.assertNotIn("amado", self.tipos())
        self.assertNotIn("odiado", self.tipos())
        self.store.settings.update(itens=False, bens=False)
        self.assertEqual(self.tipos(), ["consumivel", "categoria", "gosto", "cupom"], "só com os consumíveis, também a Categoria e os Gostos")

    def test_catalogar_so_com_os_itens_e_a_ia(self):
        # 1.203.0 (o dono, com o print do Catalogar itens com IA: "essa opção também no correria do inventaria para abrir")
        self.assertIn("catalog", self.tipos())
        self.store.settings["ai"] = False
        self.assertNotIn("catalog", self.tipos(), "sem a IA")
        self.store.settings.update(ai=True, itens=False)
        self.assertNotIn("catalog", self.tipos(), "sem os itens da casa")

    def test_opcao_desligada_some(self):
        self.store.settings.update(consumiveis=True, bens=False)
        self.assertEqual(self.tipos(), ["item", "catalog", "consumivel", "comodo", "categoria", "venda", "gosto", "cupom"], "sem os bens, sem Bem")
        self.store.settings.update(itens=False, bens=True)
        self.assertEqual(self.tipos(), ["bem", "consumivel", "categoria", "venda", "gosto", "cupom"], "sem os itens da casa, sem Item, sem Catalogar e sem Cômodo")
        self.store.settings.update(itens=False, bens=False)
        self.assertEqual(self.tipos(), ["consumivel", "categoria", "gosto", "cupom"], "1.142.0: só os consumíveis, sem o item à venda (um consumível não vai à venda)")

    def test_formato_do_contrato(self):
        self.store.settings["consumiveis"] = True
        for n in S.correria_novos():
            self.assertRegex(n["tipo"], r"^[a-z_]{1,20}$")
            self.assertTrue(0 < len(n["nome"]) <= 30)
            self.assertRegex(n["ic"], r"^[a-z0-9-]{1,30}$")
        self.assertLessEqual(len(S.correria_novos()), 12)


class Tela(UnitBase):
    def setUp(self):
        super().setUp()
        self.store.settings["correria"] = True
        self.c = S.CORRERIA

    def info(self):
        with open(self.c.arq_share, encoding="utf-8") as f:
            return json.load(f)

    def test_sem_saber_ainda_sem_a_chave(self):
        S.correria_publicar()
        self.assertNotIn("tela", self.info(), "o app nunca foi aberto: sem o tela")
        self.assertEqual(self.c.tela(), "")

    def test_o_cabecalho_do_ingress_vai_para_o_arquivo(self):
        S.correria_publicar()
        self.c.nota_tela(TELA + "/")
        self.assertEqual(self.info()["tela"], TELA, "sem a barra do fim")
        with open(self.c.arq_tela, encoding="utf-8") as f:
            self.assertEqual(f.read(), TELA)
        if os.name != "nt":  # a permissão 600 só vale no Linux (o Home Assistant)
            self.assertEqual(stat.S_IMODE(os.stat(self.c.arq_tela).st_mode), 0o600)

    def test_regrava_so_quando_muda(self):
        self.c.nota_tela(TELA)
        self.assertEqual(self.info()["tela"], TELA)
        with mock.patch.object(S, "correria_publicar") as pub:
            self.c.nota_tela(TELA)
            self.c.nota_tela(TELA + "/")
            pub.assert_not_called()
            self.c.nota_tela("/api/hassio_ingress/OutroToken9876")
            pub.assert_called_once()
        self.c.nota_tela(TELA)  # e de volta: grava de novo
        self.assertEqual(self.info()["tela"], TELA)

    def test_cabecalho_que_nao_e_do_ingress_fica_de_fora(self):
        for ruim in (None, "", "/", "/api/hassio_ingress/", "/api/hassio_ingress/curto", "/outro/AbC-123_xyz789", "https://x/api/hassio_ingress/AbC-123_xyz789",
                     TELA + "/../data", TELA + "?a=1", "/api/hassio_ingress/" + "a" * 129):
            with self.subTest(ruim=ruim):
                self.c.nota_tela(ruim)
                self.assertEqual(self.c.tela(), "")
        self.assertFalse(os.path.exists(self.c.arq_tela))

    def test_guardado_vale_depois_de_reiniciar(self):
        self.c.nota_tela(TELA)
        outra = S.correria_conexao()  # o app reiniciado
        self.assertEqual(outra.tela(), TELA)
        outra.publicar(True)
        self.assertEqual(self.info()["tela"], TELA)

    def test_arquivo_estragado_e_ignorado(self):
        os.makedirs(S.DATA_DIR, exist_ok=True)
        with open(os.path.join(S.DATA_DIR, "tela.txt"), "w", encoding="utf-8") as f:
            f.write("http://fora/do/ingress")
        self.assertEqual(S.correria_conexao().tela(), "")

    def test_sem_conseguir_guardar_ainda_vale_ate_reiniciar(self):
        with mock.patch.object(S, "write_private", side_effect=OSError("disco cheio")) as w, \
                mock.patch.object(S, "correria_publicar") as pub, self.assertLogs("inventario", "WARNING") as logs:
            self.c.nota_tela(TELA)
        self.assertEqual(w.call_count, 1)
        pub.assert_called_once()
        self.assertEqual(self.c.tela(), TELA)
        self.assertIn("endereço da tela", logs.output[0])

    def test_desligado_guarda_mas_nao_grava_o_arquivo(self):
        self.store.settings["correria"] = False
        self.c.nota_tela(TELA)
        self.assertFalse(os.path.exists(self.c.arq_share))
        self.assertTrue(os.path.exists(self.c.arq_tela), "ligar depois já sabe o endereço")
        self.store.settings["correria"] = True
        S.correria_publicar()
        self.assertEqual(self.info()["tela"], TELA)

    def test_varios_pedidos_juntos_gravam_um_arquivo_inteiro(self):
        # ao abrir, a tela pede vários arquivos ao mesmo tempo, todos com o endereço novo
        ts = [threading.Thread(target=self.c.nota_tela, args=(TELA,)) for _ in range(12)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        self.assertEqual(self.info()["tela"], TELA)
        self.assertFalse(os.path.exists(self.c.arq_share + ".tmp"))


class Configuracoes(UnitBase):
    """Ligar e desligar um tipo grava o correria.json de novo na hora (os novos)."""

    def setUp(self):
        super().setUp()
        self.store.settings["correria"] = True

    def novos(self):
        with open(S.CORRERIA.arq_share, encoding="utf-8") as f:
            return [n["tipo"] for n in json.load(f)["novos"]]

    def test_ligar_os_consumiveis_regrava(self):
        S.correria_publicar()
        self.assertEqual(self.novos(), ["item", "catalog", "bem", "comodo", "categoria", "venda", "cupom"])
        S.aplicar_ajustes({"consumiveis": True})
        self.assertEqual(self.novos(), ["item", "catalog", "bem", "consumivel", "comodo", "categoria", "venda", "gosto", "cupom"])
        S.aplicar_ajustes({"bens": False})
        self.assertEqual(self.novos(), ["item", "catalog", "consumivel", "comodo", "categoria", "venda", "gosto", "cupom"])

    def test_outra_opcao_nao_regrava(self):
        S.correria_publicar()
        with mock.patch.object(S, "correria_publicar") as pub:
            S.aplicar_ajustes({"accent": "verde", "accent_daily": True})  # 1.179.5: as Zonas vão no recursos e regravam
            pub.assert_not_called()
            S.aplicar_ajustes({"itens": True})
            pub.assert_called_once()
