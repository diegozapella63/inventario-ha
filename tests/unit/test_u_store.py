"""Armazenamento (Store): carregar (primeira vez, casa inicial, arquivos corrompidos), gravar (revisão, data, arquivo
legível e atômico), configurações, versões anteriores (a cada HISTORY_EVERY, só HISTORY_KEEP, motivos), has_data,
public, replace_all e a revisão entre as operações.

O relógio das versões é de mentira (Relogio): o tempo só anda quando o teste manda, sem sleep.
Complementa test_basicos.py (Carga) e test_dados.py (Versoes), sem repetir o que eles já conferem.
"""
import errno
import io
import json
import os
import shutil
import tempfile
import time
import unittest
import zipfile
from datetime import datetime
from unittest import mock

from _boot import UnitBase, helpers, server as S

CASA_DATA = "2026-10-18T18:00:00-03:00"  # updatedAt gravado em tests/fixtures/casa/inventario.json


class Relogio:
    """time.time() e datetime.now() do servidor: só andam com passa()."""

    def __init__(self, t):
        self.t = float(t)

    def time(self):
        return self.t

    def passa(self, segundos):
        self.t += segundos


def relogio(case, t=None) -> Relogio:
    r = Relogio(time.time() if t is None else t)

    class Agora(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime.fromtimestamp(r.t, tz)

    for p in (mock.patch.object(S, "time", r), mock.patch.object(S, "datetime", Agora)):
        p.start()
        case.addCleanup(p.stop)
    return r


def copias():
    try:
        return sorted(n for n in os.listdir(S.HISTORY_DIR) if S.HISTORY_NAME.fullmatch(n))
    except FileNotFoundError:
        return []


def bytes_de(path):
    with open(path, "rb") as f:
        return f.read()


class Carga(UnitBase):
    def test_primeira_vez_nao_troca_fotos_que_ja_existem(self):
        shutil.rmtree(S.DATA_DIR)
        outra = helpers.fixture_photo("cozinha-1.jpg")
        helpers.write_file(os.path.join(S.PHOTOS_DIR, "sala-1.jpg"), outra)
        S.Store().load()
        self.assertEqual(bytes_de(os.path.join(S.PHOTOS_DIR, "sala-1.jpg")), outra, "a foto que já estava lá fica")
        self.assertEqual(bytes_de(os.path.join(S.PHOTOS_DIR, "sala-2.jpg")), helpers.fixture_photo("sala-2.jpg"), "as outras são copiadas")

    def test_primeira_vez_marca_a_data_de_agora(self):
        quando = self.store.data["updatedAt"]
        self.assertNotEqual(quando, CASA_DATA)
        self.assertLess(abs(datetime.fromisoformat(quando).timestamp() - time.time()), 120)

    def test_quem_apagou_tudo_nao_ganha_a_casa_inicial_de_volta(self):
        self.store.data["items"], self.store.data["rooms"] = [], []
        self.store.save()
        st = S.Store()
        st.load()
        self.assertEqual((st.data["rooms"], st.data["items"]), ([], []))

    def test_cria_as_pastas_de_trabalho(self):
        shutil.rmtree(S.DATA_DIR)
        S.Store().load()
        for d in (S.PHOTOS_DIR, S.THUMBS_DIR, S.HISTORY_DIR, S.TMP_DIR):
            self.assertTrue(os.path.isdir(d), d)

    def test_casa_inicial_sem_pasta_de_fotos(self):
        seed = tempfile.mkdtemp(prefix="inventaria-seed-")
        self.addCleanup(shutil.rmtree, seed, True)
        S.write_json_atomic(os.path.join(seed, "inventario.json"), {"rooms": [{"id": "sala", "name": "Sala", "code": "SAL"}], "items": []})
        shutil.rmtree(S.DATA_DIR)
        with mock.patch.object(S, "SEED_DIR", seed):
            st = S.Store()
            st.load()
        self.assertEqual([r["id"] for r in st.data["rooms"]], ["sala"])
        self.assertEqual(os.listdir(S.PHOTOS_DIR), [])

    def test_instalacao_nova_comeca_sem_as_novidades(self):
        """1.120.0 (o PADROES.md: "De início, o básico"): numa casa nova, as Novidades começam desligadas; numa casa que
        já usava (com itens, sem a chave gravada), continuam ligadas."""
        seed = tempfile.mkdtemp(prefix="inventaria-seed-")
        self.addCleanup(shutil.rmtree, seed, True)
        shutil.rmtree(S.DATA_DIR)
        with mock.patch.object(S, "SEED_DIR", seed):
            st = S.Store()
            st.load()
        self.assertEqual(st.settings, {"news": False, "garantia": False}, "1.124.0: e a Garantia até")
        S.STORE, antes = st, S.STORE
        self.addCleanup(setattr, S, "STORE", antes)
        self.assertFalse(S.news_enabled())
        self.assertFalse(S.garantia_enabled())
        self.assertTrue(self.store.data["items"] and "news" not in self.store.settings)
        S.STORE = self.store
        self.assertTrue(S.news_enabled(), "a casa que já usava fica como estava")

    def test_lembra_a_ultima_copia_ao_reiniciar(self):
        r = relogio(self)
        self.store.save()
        self.assertEqual(len(copias()), 1)
        st = S.Store()
        st.load()
        self.assertEqual(st.last_snapshot, os.path.getmtime(os.path.join(S.HISTORY_DIR, copias()[0])))
        r.passa(1)
        st.save()
        self.assertEqual(len(copias()), 1, "reiniciar o app não faz uma cópia nova se a última é recente")

    def test_inventario_corrompido_nao_derruba_e_nao_se_perde(self):
        self.store.save()  # guarda uma versão anterior com a casa inteira
        quebrado = '{"rooms": [{"id": "sala", "name": "Sala de es'
        helpers.write_file(S.DATA_FILE, quebrado)
        st = S.Store()
        st.load()
        self.assertEqual(len(st.data["rooms"]), 6, "volta para a última versão anterior")
        st.save()
        guardados = [os.path.join(d, n) for d, _, ns in os.walk(S.DATA_DIR) for n in ns]
        self.assertTrue(any(bytes_de(p) == quebrado.encode() for p in guardados), "o arquivo corrompido fica guardado")

    def test_inventario_vazio_em_bytes_nao_derruba(self):
        self.store.save()
        helpers.write_file(S.DATA_FILE, b"")
        st = S.Store()
        st.load()
        self.assertEqual(len(st.data["rooms"]), 6, "volta para a última versão anterior")

    def test_versao_anterior_cortada_nao_derruba(self):
        self.store.save()
        helpers.write_file(os.path.join(S.HISTORY_DIR, copias()[0]), '{"rooms": [')
        st = S.Store()
        st.load()
        self.assertEqual(len(st.data["rooms"]), 6)
        self.assertEqual(len(st.history_list()), 1, "a lista de versões continua abrindo")

    def test_configuracoes_corrompidas_nao_derrubam(self):
        helpers.write_file(S.SETTINGS_FILE, '{"zones": tr')
        st = S.Store()
        st.load()
        self.assertEqual(st.settings, {})
        self.assertEqual(len(st.data["rooms"]), 6)


def ruins():
    """As cópias dos arquivos estragados, ao lado do inventario.json."""
    return sorted(n for n in os.listdir(S.DATA_DIR) if ".corrompido-" in n)


class NaoAbre(UnitBase):
    """1.216.0 (a revisão final dos 8 apps): o arquivo dos dados que não abre. Fica uma cópia dele, o app volta à versão
    anterior mais nova que abre e avisa (até alguém tocar em Entendi, também depois de reiniciar); sem versão boa, nada é
    gravado por cima até importar, restaurar ou começar do zero."""
    QUEBRADO = '{"rooms": [{"id": "sala", "name": "Sala de es'

    def abrir(self):
        st = S.Store()
        st.load()
        S.STORE = st
        return st

    def estraga(self, texto=QUEBRADO, versao=False):
        if versao:
            self.store.save()  # guarda uma versão com a casa inteira
        helpers.write_file(S.DATA_FILE, texto)

    def test_volta_a_versao_boa_e_avisa_tambem_depois_de_reiniciar(self):
        self.estraga(versao=True)
        st = self.abrir()
        data = st.history_list()[0]["date"]
        self.assertEqual((st.ruim, st.voltou, len(st.data["items"])), (False, data, 38))
        self.assertEqual([bytes_de(os.path.join(S.DATA_DIR, n)) for n in ruins()], [self.QUEBRADO.encode()], "uma cópia do arquivo estragado")
        self.assertEqual(len(S.read_json(S.DATA_FILE)["items"]), 38, "a versão boa virou o arquivo de agora")
        st = self.abrir()
        self.assertEqual((st.voltou, len(ruins())), (data, 1), "reiniciar não tira o aviso nem faz outra cópia")
        st.entendi()
        self.assertEqual((st.voltou, self.abrir().voltou), ("", ""), "o Entendi vale para a casa toda")

    def test_a_versao_cortada_e_pulada(self):
        relogio(self)
        self.store.save()
        boa = copias()[0]
        helpers.write_file(os.path.join(S.HISTORY_DIR, "inventario-20990101-000000.json"), '{"rooms": [')
        self.estraga()
        st = self.abrir()
        self.assertEqual((st.ruim, len(st.data["items"])), (False, 38))
        self.assertEqual(st.voltou, next(v["date"] for v in st.history_list() if v["name"] == boa))

    def test_vazio_de_verdade_continua_valendo_e_outra_coisa_nao(self):
        for texto, ruim in (('{"rooms": [], "items": []}', False), ("{}", True), ("null", True), ("[]", True), ('{"rooms": {}, "items": []}', True), ("", True)):
            with self.subTest(texto=texto):
                self.estraga(texto)
                self.assertEqual(self.abrir().ruim, ruim)

    def test_sem_versao_boa_nada_e_gravado_por_cima(self):
        self.estraga()
        st = self.abrir()
        self.assertEqual((st.ruim, st.voltou, st.data["rooms"], st.data["items"]), (True, "", [], []))
        self.abrir()
        self.assertEqual(len(ruins()), 1, "abrir de novo não faz outra cópia")
        st = S.STORE
        for fn, *a in ((st.create_room, {"name": "Sala"}), (st.create_room, {"kind": "bens"}), (st.create_cat, {"name": "Nova"}), (st.save,),
                       (S.create_backup,), (S.r_export, mock.Mock(), "zip")):
            with self.subTest(fn=fn.__name__):
                self.assertApiError(409, fn, *a, **({"query": {}} if fn is S.r_export else {}), msg_part="Não consegui abrir os dados guardados")
        self.assertEqual((st.data["rooms"], S.backups_list(), copias()), ([], [], []))
        st.snapshot_if_due(force=True, reason="import")
        self.assertEqual(copias(), [], "o arquivo que não abre não vira versão")
        self.assertEqual(bytes_de(S.DATA_FILE), self.QUEBRADO.encode(), "o arquivo fica como está")

    def test_sem_os_dados_nenhum_anexo_e_apagado(self):
        p = helpers.write_file(os.path.join(S.ANEXOS_DIR, "a" * 24 + ".pdf"), b"%PDF-1.4")
        os.utime(p, (1, 1))
        self.estraga()
        self.abrir()
        self.assertEqual((S.anexos_varrer(), os.path.exists(p)), (0, True), "sem os dados, nenhum anexo parece ter dono")

    def test_sem_os_dados_nada_se_confere_sozinho_nem_muda_nos_sensores(self):
        """Uma casa vazia ficaria como conferida, e a automação do Home Assistant veria zero consumíveis e nenhum recall."""
        ha = self.fake_ha()
        self.store.settings.update(ha_sensors=True, news_every=7, news_hora="10:00", recall_mensal=True, recall_hora="09:00")
        self.store.save_settings()
        quando = datetime(2026, 11, 4, 12, 0)
        with mock.patch.object(S, "recall_ligado", return_value=True):
            self.assertEqual((S.news_auto_due(quando.timestamp()), S.recall_na_hora(quando)), (True, True))
            self.estraga()
            self.abrir()
            self.assertEqual((S.news_auto_due(quando.timestamp()), S.recall_na_hora(quando)), (False, False))
        S.publish_mais_sensores(force=True)
        S.publish_recall_sensor(force=True)
        S.indicadores_registrar()
        self.assertEqual((ha.calls("POST"), os.path.exists(S.INDICADORES_ARQ)), ([], False))

    def test_importar_ou_comecar_do_zero_resolve(self):
        for jeito in ("importar", "zero"):
            with self.subTest(jeito=jeito):
                self.estraga()
                st = self.abrir()
                if jeito == "importar":
                    self.assertIsNone(S.safety_backup("antes-de-importar"), "não há o que guardar")
                    st.replace_all({"rooms": [{"id": "r", "name": "Só um"}], "items": []}, "import")
                else:
                    h = mock.Mock()
                    h.read_body.return_value = {"confirm": True}
                    S.r_erase(h, {})
                self.assertFalse(st.ruim)
                self.assertEqual(len(S.read_json(S.DATA_FILE)["rooms"]), 1 if jeito == "importar" else 0)
                self.assertEqual(len(ruins()), 1, "a cópia do arquivo estragado fica")
                st.create_room({"name": "Copa"})

    def test_o_importar_que_nao_grava_continua_sem_abrir(self):
        self.estraga()
        st = self.abrir()
        with mock.patch.object(S, "write_json_atomic", side_effect=OSError(errno.ENOSPC, "No space left on device")):
            self.assertApiError(507, st.replace_all, {"rooms": [], "items": []}, "import")
        self.assertTrue(st.ruim)
        self.assertEqual(bytes_de(S.DATA_FILE), self.QUEBRADO.encode())

    def test_sem_conseguir_guardar_a_copia_nada_muda(self):
        self.estraga(versao=True)
        with mock.patch.object(S.shutil, "copy2", side_effect=OSError(errno.ENOSPC, "cheio")):
            st = self.abrir()
        self.assertEqual((st.ruim, bytes_de(S.DATA_FILE)), (True, self.QUEBRADO.encode()), "nem com uma versão boa: o arquivo se perderia")
        st.reabrir()  # o disco voltou
        self.assertEqual((st.ruim, bool(st.voltou), len(st.data["items"])), (False, True, 38))

    def test_sem_conseguir_gravar_a_versao_o_aviso_nao_mente(self):
        self.estraga(versao=True)
        real = S.write_json_atomic

        def cheio(path, obj):
            if path == S.DATA_FILE:
                raise OSError(errno.ENOSPC, "cheio")
            return real(path, obj)
        with mock.patch.object(S, "write_json_atomic", cheio):
            st = self.abrir()
        self.assertEqual((st.ruim, st.voltou, os.path.exists(S.VOLTOU_FILE)), (True, "", False))

    def test_erro_de_leitura_nao_troca_de_versao(self):
        self.store.save()
        real = S.read_json

        def falha(path, default=None):
            if path == S.DATA_FILE:
                raise OSError(errno.EIO, "Input/output error")
            return real(path, default)
        with mock.patch.object(S, "read_json", falha):
            st = self.abrir()
            self.assertEqual((st.ruim, st.voltou, ruins()), (True, "", []))
        st.reabrir()
        self.assertEqual((st.ruim, len(st.data["items"])), (False, 38), "a leitura voltou: os dados de agora, sem perder nada")

    def test_opcoes_que_nao_abrem_ficam_guardadas(self):
        helpers.write_file(S.SETTINGS_FILE, '{"zones": tr')
        st = self.abrir()
        self.assertEqual((st.settings, len(ruins())), ({}, 1))
        self.assertTrue(ruins()[0].startswith("settings.json.corrompido-"))

    def test_um_arquivo_de_apoio_estragado_nao_derruba_a_tela(self):
        for arq in (S.SEGREDOS_FILE, S.APIS_CACHE_FILE, S.REC_FILE, S.PAR_FILE, S.MERC_FILE, S.USAGE_FILE):
            helpers.write_file(arq, '{"x": ')
        iid = self.store.data["items"][0]["id"]
        self.assertIsNone(S.vision_chave())
        self.assertIsNone(S.vision_cota())
        self.assertEqual((S.rec_of(iid), S.par_of(iid), S.usage_summary()["recent"]), ({}, {}, []))


class NaoGrava(UnitBase):
    """1.216.0: com o disco cheio ou com defeito, o pedido dá erro e nada muda na memória: antes, o item recusado já estava na
    lista, e quem tentava de novo ficava com repetidos."""

    def disco(self, numero=errno.ENOSPC):
        p = mock.patch.object(S, "write_json_atomic", side_effect=OSError(numero, "não gravou"))
        p.start()
        return p

    def test_nenhum_caminho_muda_a_memoria(self):
        st = self.store
        st.settings.update(consumiveis=True, bens=True)
        st.create_items([{"room": "sala", "name": "Para vender", "value": 100}], None)
        vend = st.sell_item(st.data["items"][-1]["id"], 50, None, None)
        cons = st.create_room({"kind": "consumiveis"})["id"]
        gasta, outro = st.create_items([{"room": cons, "name": "Pasta térmica"}, {"room": cons, "name": "Sabão"}], None)
        iid, antes = st.data["items"][0]["id"], json.dumps(st.data, sort_keys=True)
        st.last_snapshot = 0  # a cópia automática também está na hora
        h = mock.Mock()
        h.read_body.return_value = {"confirm": True}
        caminhos = [
            ("criar", lambda: st.create_items([{"room": "sala", "name": "Disco cheio"}], None)),
            ("editar", lambda: st.update_item(iid, {"name": "Outro nome"}, None)),
            ("vários", lambda: st.update_items([{"id": iid, "zone": "Estante"}], None)),
            ("apagar", lambda: st.delete_item(iid)),
            ("vender", lambda: st.sell_item(iid, 10, None, None)),
            ("desfazer a venda", lambda: st.unsell_item(vend["id"])),
            ("apagar o vendido", lambda: st.delete_sold(vend["id"])),
            ("recebido", lambda: st.mark_received(vend["id"], "Conta")),
            ("anexo", lambda: st.add_anexo(iid, {"file": "b" * 24 + ".pdf", "nome": "Nota", "tipo": "application/pdf", "tam": 1, "em": "2026-11-04"})),
            ("arquivar", lambda: st.archive_item(gasta["id"], True, None)),
            ("substituir", lambda: st.substitute(gasta["id"], {"id": outro["id"]}, None)),
            ("categoria", lambda: st.create_cat({"name": "Ferramentas"})),
            ("apagar a categoria", lambda: st.delete_cat("moveis")),
            ("cômodo", lambda: st.create_room({"name": "Garagem"})),
            ("bens", lambda: st.create_room({"kind": "bens"})),
            ("editar o cômodo", lambda: st.update_room("sala", {"name": "Sala de TV"})),
            ("foto do cômodo", lambda: st.add_room_photo("sala", {"file": "sala-1.jpg"})),
            ("ordem", lambda: st.reorder_rooms(["cozinha", "sala"])),
            ("apagar tudo", lambda: S.r_erase(h, {})),
        ]
        p = self.disco()
        try:
            for nome, fn in caminhos:
                with self.subTest(caminho=nome):
                    self.assertApiError(507, fn, msg_part="O disco do Home Assistant está cheio. Nada foi salvo.")
                    self.assertEqual(json.dumps(st.data, sort_keys=True), antes)
        finally:
            p.stop()
        st.create_items([{"room": "sala", "name": "Disco cheio"}], None)
        self.assertEqual(sum(i["name"] == "Disco cheio" for i in S.read_json(S.DATA_FILE)["items"]), 1, "liberado o espaço, entra uma vez só")

    def test_as_opcoes_voltam_e_a_causa_que_nao_e_espaco(self):
        self.store.settings.update(zones=True)
        self.store.save_settings()
        p = self.disco(errno.EIO)
        try:
            self.assertApiError(500, S.aplicar_ajustes, {"zones": False}, msg_part="Não consegui gravar no disco do Home Assistant. Nada foi salvo.")
        finally:
            p.stop()
        self.assertTrue(self.store.settings["zones"])

    def test_com_o_disco_cheio_o_app_abre(self):
        self.store.save()
        helpers.write_file(os.path.join(S.HISTORY_DIR, S.HISTORY_REASONS), '{"inventario-20200101-000000.json": "import"}')
        p = self.disco()
        try:
            st = S.Store()
            st.load()
            st.settings["recall_mensal"] = True
            with mock.patch.object(S, "STORE", st):
                S.busca_migrar()
        finally:
            p.stop()
        self.assertEqual((st.ruim, len(st.data["items"])), (False, 38))

    def test_a_copia_cortada_e_a_foto_pela_metade_nao_ficam(self):
        with mock.patch.object(S.shutil, "copyfile", side_effect=OSError(errno.ENOSPC, "cheio")):
            self.assertApiError(507, self.store.create_room, {"name": "Garagem"})
        self.assertEqual([n for n in os.listdir(S.HISTORY_DIR) if n.endswith(".tmp")], [])
        import base64
        foto = {"full": base64.b64encode(helpers.jpeg()).decode()}
        antes = [sorted(os.listdir(d)) for d in (S.PHOTOS_DIR, S.THUMBS_DIR)]
        with mock.patch.object(S.os, "replace", side_effect=OSError(errno.ENOSPC, "cheio")):
            self.assertApiError(507, S.save_photo, foto)
        self.assertEqual([sorted(os.listdir(d)) for d in (S.PHOTOS_DIR, S.THUMBS_DIR)], antes)
        # as fotos de um backup, ao importar
        z = io.BytesIO()
        with zipfile.ZipFile(z, "w") as f:
            f.writestr("photos/nova-1.jpg", helpers.jpeg())
        with zipfile.ZipFile(z) as f, mock.patch.object(S.shutil, "copyfileobj", side_effect=OSError(errno.ENOSPC, "cheio")):
            self.assertApiError(507, S._extract_media, f, msg_part="O disco do Home Assistant está cheio.")
        self.assertEqual(sorted(os.listdir(S.PHOTOS_DIR)), antes[0])


class Gravar(UnitBase):
    def test_revisao_sobe_um_e_data_de_agora(self):
        rev = self.store.data["rev"]
        self.store.save()
        disco = S.read_json(S.DATA_FILE)
        self.assertEqual((self.store.data["rev"], disco["rev"]), (rev + 1, rev + 1))
        self.assertRegex(disco["updatedAt"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}$", "com o fuso, sem frações de segundo")
        self.assertEqual(disco["updatedAt"], self.store.data["updatedAt"])

    def test_revisao_em_texto_vira_numero(self):
        self.store.data["rev"] = "7"
        self.store.save()
        self.assertEqual(S.read_json(S.DATA_FILE)["rev"], 8)

    def test_arquivo_legivel_com_acentos(self):
        self.store.save()
        with open(S.DATA_FILE, encoding="utf-8") as f:
            texto = f.read()
        self.assertIn('"Escritório"', texto, "acentos sem escapar: dá para abrir em qualquer editor")
        self.assertNotIn("\\u00", texto)
        self.assertGreater(texto.count("\n"), 100, "uma informação por linha")

    def test_gravacao_nao_deixa_temporarios(self):
        for _ in range(3):
            self.store.save()
        self.assertEqual([n for n in os.listdir(S.DATA_DIR) if n.startswith(".tmp-")], [])

    def test_configuracoes_nao_mexem_no_inventario(self):
        antes = bytes_de(S.DATA_FILE)
        rev = self.store.data["rev"]
        self.store.settings["zones"] = True
        self.store.save_settings()
        self.assertEqual(bytes_de(S.DATA_FILE), antes)
        self.assertEqual(self.store.data["rev"], rev, "mudar uma opção não muda a revisão do inventário")
        self.assertEqual(copias(), [], "nem guarda versão")


class Versoes(UnitBase):
    def test_copia_guarda_o_que_havia_antes_da_gravacao(self):
        relogio(self)
        rev, quando = self.store.data["rev"], self.store.data["updatedAt"]
        self.store.save()
        copia = S.read_json(os.path.join(S.HISTORY_DIR, copias()[0]))
        self.assertEqual((copia["rev"], copia["updatedAt"]), (rev, quando))
        self.assertEqual(S.read_json(S.DATA_FILE)["rev"], rev + 1)

    def test_sem_arquivo_nao_copia(self):
        os.remove(S.DATA_FILE)
        self.store.snapshot_if_due(force=True, reason="import")
        self.assertEqual(copias(), [])
        self.store.save()
        self.assertTrue(os.path.isfile(S.DATA_FILE), "a gravação recria o arquivo")
        self.assertEqual(copias(), [])

    def test_copia_exatamente_a_cada_10_minutos(self):
        r = relogio(self)
        self.store.save()
        self.assertEqual(len(copias()), 1)
        r.passa(S.HISTORY_EVERY - 1)
        self.store.save()
        self.assertEqual(len(copias()), 1, "um segundo antes dos 10 minutos, não")
        r.passa(1)
        self.store.save()
        self.assertEqual(len(copias()), 2, "aos 10 minutos, sim")

    def test_copia_forcada_sem_motivo_e_automatica(self):
        relogio(self)
        self.store.snapshot_if_due(force=True)
        self.assertEqual(len(copias()), 1)
        self.assertFalse(os.path.exists(os.path.join(S.HISTORY_DIR, S.HISTORY_REASONS)), "motivo só para importar e restaurar")
        self.assertEqual(self.store.history_list()[0]["reason"], "auto")

    def test_copia_forcada_logo_depois_com_mudanca_copia_de_novo(self):
        r = relogio(self, time.time() - 30)
        self.store.snapshot_if_due(force=True, reason="import")
        r.passa(2)
        self.store.create_room({"name": "Depois da cópia"})  # muda o arquivo, dentro dos 10 minutos (sem cópia automática)
        self.assertEqual(len(copias()), 1)
        self.store.snapshot_if_due(force=True, reason="restore")
        self.assertEqual(len(copias()), 2, "o arquivo mudou depois da última cópia")
        self.assertEqual([v["reason"] for v in self.store.history_list()], ["restore", "import"])
        self.assertEqual(self.store.history_list()[0]["rooms"], 7)

    def test_copia_forcada_depois_de_5_segundos_copia_de_novo(self):
        r = relogio(self)
        self.store.snapshot_if_due(force=True, reason="import")
        r.passa(5)
        self.store.snapshot_if_due(force=True, reason="restore")
        self.assertEqual(len(copias()), 2)

    def test_duas_copias_no_mesmo_segundo_ficam_as_duas(self):
        # a segunda cópia do mesmo segundo ganha o -2 e não passa por cima da primeira (antes, a de antes de restaurar sumia)
        relogio(self, time.time() - 30)
        self.store.snapshot_if_due(force=True, reason="import")
        self.store.create_room({"name": "Depois da cópia"})
        self.store.snapshot_if_due(force=True, reason="restore")
        self.assertEqual(len(copias()), 2, copias())
        lista = self.store.history_list()
        self.assertEqual([(v["reason"], v["rooms"]) for v in lista], [("restore", 7), ("import", 6)], "as duas, a mais nova primeiro")
        self.assertTrue(lista[0]["name"].endswith("-2.json"), lista[0]["name"])
        self.store.create_room({"name": "Mais um"})
        self.store.snapshot_if_due(force=True, reason="erase")
        self.assertEqual([v["name"][-7:] for v in self.store.history_list()][:2], ["-3.json", "-2.json"], "a terceira ganha o -3")

    def test_guarda_so_history_keep_e_apaga_as_mais_antigas(self):
        r = relogio(self)
        feitas = []
        with mock.patch.object(S, "HISTORY_KEEP", 2):
            for _ in range(4):
                self.store.save()
                feitas.append(copias()[-1])
                r.passa(S.HISTORY_EVERY + 1)
        self.assertEqual(copias(), feitas[-2:])

    def test_as_automaticas_nao_tiram_as_de_antes(self):
        # 1.168.16 (a revisão completa de 9/12; o dono: "de acordo"): as automáticas e as de antes de uma mudança contam à
        # parte, HISTORY_KEEP de cada; antes, 3 automáticas seguidas tiravam a cópia de antes de importar
        r = relogio(self)
        feitas = {True: [], False: []}
        for motivo in ("import", "restore", "erase", "import", "auto", "auto", "auto", "auto", "auto"):
            self.store.snapshot_if_due(force=True, reason=motivo)
            feitas[motivo != "auto"].append(copias()[-1])
            r.passa(10)
        antes, autos = feitas[True][-S.HISTORY_KEEP:], feitas[False][-S.HISTORY_KEEP:]
        self.assertEqual(copias(), sorted(antes + autos), "ficam as 3 de antes e as 3 automáticas mais novas")
        with open(os.path.join(S.HISTORY_DIR, S.HISTORY_REASONS), encoding="utf-8") as f:
            self.assertEqual(sorted(json.load(f)), sorted(antes), "o motivos.json só com as que ficaram")
        self.assertEqual([v["reason"] for v in self.store.history_list()][:S.HISTORY_KEEP], ["auto"] * S.HISTORY_KEEP)

    def test_outros_arquivos_da_pasta_ficam(self):
        r = relogio(self)
        outros = ("notas.txt", "inventario-copia.json", "inventario-2026.json")
        for n in outros:
            helpers.write_file(os.path.join(S.HISTORY_DIR, n), "{}")
        for _ in range(S.HISTORY_KEEP + 2):
            self.store.save()
            r.passa(S.HISTORY_EVERY)
        self.assertEqual(len(copias()), S.HISTORY_KEEP)
        for n in outros:
            self.assertTrue(os.path.exists(os.path.join(S.HISTORY_DIR, n)), n)
        self.assertNotIn("notas.txt", [v["name"] for v in self.store.history_list()])

    def test_lista_sem_detalhes_nao_abre_as_copias(self):
        relogio(self)
        self.store.save()
        self.assertEqual(set(self.store.history_list(details=False)[0]), {"name", "size", "date"})

    def test_lista_sem_pasta_fica_vazia(self):
        shutil.rmtree(S.HISTORY_DIR)
        self.assertEqual(self.store.history_list(), [])
        self.store.prune_history()  # e não dá erro

    def test_tamanho_e_data_de_cada_copia(self):
        relogio(self)
        self.store.save()
        v = self.store.history_list()[0]
        p = os.path.join(S.HISTORY_DIR, v["name"])
        self.assertEqual(v["size"], os.path.getsize(p))
        self.assertLess(abs(datetime.fromisoformat(v["date"]).timestamp() - os.path.getmtime(p)), 1)
        self.assertEqual((v["items"], v["rooms"], v["reason"]), (38, 6, "auto"))


class Consultas(UnitBase):
    def test_tem_dados_so_com_comodos(self):
        self.store.data["items"] = []
        self.assertTrue(self.store.has_data())

    def test_sem_comodos_nem_itens_nao_tem_dados(self):
        self.store.data["items"], self.store.data["rooms"] = [], []
        self.assertFalse(self.store.has_data())

    def test_publico_tem_so_o_que_a_tela_usa(self):
        self.store.data["segredo"] = "não vai"
        self.store.settings["ai_entity"] = "ai_task.x"
        out = self.store.public()
        self.assertEqual(set(out), {"rev", "updatedAt", "rooms", "items", "cats", "consCats", "sold", "odiados", "amados", "lentNames"})
        self.assertEqual((out["rev"], len(out["rooms"]), len(out["items"]), len(out["cats"])), (self.store.data["rev"], 6, 38, 15))

    def test_publico_sem_data_de_atualizacao(self):
        self.store.data.pop("updatedAt")
        self.assertIsNone(self.store.public()["updatedAt"])


class TrocarTudo(UnitBase):
    def novo(self, **kw):
        return {"rooms": [{"id": "r", "name": "Único"}], "items": [{"id": "i1", "room": "r", "name": "Coisa"}], **kw}

    def test_revisao_do_arquivo_maior_e_respeitada(self):
        self.store.replace_all(self.novo(rev=500))
        self.assertEqual(self.store.data["rev"], 501)
        self.assertEqual(S.read_json(S.DATA_FILE)["rev"], 501)

    def test_arquivo_invalido_nao_muda_nada(self):
        antes = bytes_de(S.DATA_FILE)
        rev = self.store.data["rev"]
        self.assertApiError(400, self.store.replace_all, {"rooms": "x", "items": []})
        self.assertEqual((self.store.data["rev"], len(self.store.data["items"])), (rev, 38))
        self.assertEqual(bytes_de(S.DATA_FILE), antes)
        self.assertEqual(copias(), [], "nem guarda cópia")

    def test_configuracoes_continuam(self):
        self.store.settings.update(zones=True, ai=False)
        self.store.save_settings()
        self.store.replace_all(self.novo())
        self.assertEqual(self.store.settings, {"zones": True, "ai": False})
        self.assertEqual(S.read_json(S.SETTINGS_FILE), {"zones": True, "ai": False})

    def test_ordem_do_arquivo_e_normalizada(self):
        d = {"rooms": [{"id": "a", "name": "A", "order": 7}, {"id": "b", "name": "B", "order": 3}, {"id": "c", "name": "C"}], "items": []}
        self.store.replace_all(d)
        self.assertEqual([(r["id"], r["order"]) for r in self.store.data["rooms"]], [("c", 0), ("b", 1), ("a", 2)])

    def test_arquivo_sem_formato_ganha_formato(self):
        self.store.replace_all(self.novo())
        disco = S.read_json(S.DATA_FILE)
        self.assertEqual((disco["format"], disco["schema"]), ("inventario-casa", 1))
        self.assertEqual(disco["rooms"][0]["code"], "R")


class Revisao(UnitBase):
    def test_cada_operacao_de_comodo_sobe_um(self):
        operacoes = [
            ("criar", lambda: self.store.create_room({"name": "Garagem"})),
            ("editar", lambda: self.store.update_room("garagem", {"name": "Garagem coberta"})),
            ("foto", lambda: self.store.add_room_photo("garagem", {"file": "sala-1.jpg"})),
            ("ordem", lambda: self.store.reorder_rooms(["garagem"])),
            ("excluir", lambda: self.store.delete_room("garagem")),
        ]
        for nome, fn in operacoes:
            with self.subTest(operacao=nome):
                rev = self.store.data["rev"]
                fn()
                self.assertEqual(self.store.data["rev"], rev + 1)
                self.assertEqual(S.read_json(S.DATA_FILE)["rev"], rev + 1)

    def test_operacao_recusada_nao_muda_revisao_nem_arquivo(self):
        antes = bytes_de(S.DATA_FILE)
        rev = self.store.data["rev"]
        recusadas = [
            (400, self.store.delete_room, "sala"), (404, self.store.delete_room, "nao-existe"),
            (404, self.store.update_room, "nao-existe", {"name": "X"}), (400, self.store.add_room_photo, "sala", {"file": "sumiu.jpg"}),
            (400, self.store.create_room, {"name": ""}), (400, self.store.update_room, "sala", {"code": "--"}),
        ]
        for status, fn, *args in recusadas:
            with self.subTest(fn=fn.__name__, args=args):
                self.assertApiError(status, fn, *args)
        self.assertEqual(self.store.data["rev"], rev)
        self.assertEqual(bytes_de(S.DATA_FILE), antes)


if __name__ == "__main__":
    unittest.main()
