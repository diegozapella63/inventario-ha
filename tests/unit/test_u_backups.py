"""Backups na pasta share e versões anteriores.

backups_list (ordem, só .zip do app, tamanho e data), create_backup (nome, conteúdo, share indisponível),
share_available, safety_backup (a cópia antes de importar ou restaurar), restore_backup (nomes ruins, inexistente,
backup corrompido) e restaurar uma versão anterior pela função da rota (r_history_restore). A lista das versões
(history_list) e as cópias automáticas estão em test_u_store.py. 1.223.0: ficam os 10 últimos do Criar backup, e o Criar backup
sozinho, um por semana.
"""
import io
import json
import os
import re
import shutil
import tempfile
import threading
import time
import unittest
import zipfile
from datetime import datetime
from unittest import mock

from _boot import UnitBase, helpers, server as S

DATA_ISO = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}")


class Resposta:
    """Um pedido de mentira para chamar as funções das rotas direto; guarda o que seria enviado ao navegador."""
    send_bytes = S.Handler.send_bytes
    send_json = S.Handler.send_json

    def __init__(self, body=None, command="POST"):
        self.body, self.command = body or {}, command
        self.status, self.headers, self.wfile = None, {}, io.BytesIO()

    def read_body(self):
        return self.body

    def send_response(self, status):
        self.status = status

    def send_header(self, k, v):
        self.headers[k] = v

    def end_headers(self):
        pass

    def json(self):
        return json.loads(self.wfile.getvalue())


def backup_da_casa(**extra) -> bytes:
    """Um backup como o app faz, da casa de teste (com mais arquivos, se pedir)."""
    files = {"inventario.json": json.dumps(helpers.fixture_data()), "photos/sala-1.jpg": helpers.fixture_photo("sala-1.jpg")}
    files.update(extra)
    return helpers.zip_bytes(files)


def na_share(nome, conteudo=b"", quando=None) -> str:
    p = helpers.write_file(os.path.join(S.SHARE_DIR, nome), conteudo)
    if quando is not None:
        os.utime(p, (quando, quando))
    return p


def zips_na_share():
    return sorted(n for n in os.listdir(S.SHARE_DIR) if n.endswith(".zip"))


def data_de(path) -> str:
    return datetime.fromtimestamp(os.path.getmtime(path)).astimezone().isoformat(timespec="seconds")


class ListaDeBackups(UnitBase):
    def test_mais_novo_primeiro(self):
        t = time.time()
        na_share("a.zip", backup_da_casa(), t - 3000)
        na_share("b.zip", backup_da_casa(), t - 1000)
        na_share("c.zip", backup_da_casa(), t - 2000)
        self.assertEqual([b["name"] for b in S.backups_list()], ["b.zip", "c.zip", "a.zip"])

    def test_so_entram_zip_com_nome_aceito(self):
        na_share("inventario-2026-01-02-0304.zip", backup_da_casa())
        for outro in ("leia.txt", ".oculto.zip", ".inventario-2026-01-02-0305.zip.tmp", "integracao.json", "parte.zip.part"):
            na_share(outro, b"x")
        self.assertEqual([b["name"] for b in S.backups_list()], ["inventario-2026-01-02-0304.zip"],
                         "nem o .tmp de um backup sendo gravado, nem o integracao.json dos outros apps")

    def test_tamanho_e_data_do_arquivo(self):
        p = na_share("x.zip", backup_da_casa(), time.time() - 600)
        b = S.backups_list()[0]
        self.assertEqual(b["size"], os.path.getsize(p))
        self.assertRegex(b["date"], DATA_ISO, "data com o fuso, como 2026-11-02T10:00:00-03:00")
        self.assertEqual(b["date"], data_de(p))

    def test_sem_a_pasta_inventario_a_lista_fica_vazia(self):
        shutil.rmtree(S.SHARE_DIR)
        self.assertTrue(S.share_available(), "a share existe; só falta a pasta do app")
        self.assertEqual(S.backups_list(), [])

    def test_a_pasta_que_nao_abre(self):
        """1.224.0: o Ver backups diz que não leu a pasta, em vez de uma lista vazia; quem só conta (o Criar backup sozinho) segue."""
        with mock.patch.object(S.os, "listdir", side_effect=PermissionError(13, "sem acesso")):
            self.assertEqual(S.backups_list(), [])
            self.assertApiError(500, S.backups_list, True, msg_part="Não consegui ler a pasta dos backups. Tente de novo.")
            self.assertApiError(500, S.r_backups, Resposta(), {}, msg_part="Tente de novo.")
        for erro in (FileNotFoundError(2, "x"), NotADirectoryError(20, "x")):
            with self.subTest(erro=erro), mock.patch.object(S.os, "listdir", side_effect=erro):
                self.assertEqual(S.backups_list(avisa=True), [], "sem a pasta, sem backups")

    def test_copias_de_seguranca_aparecem_na_lista(self):
        safety = S.safety_backup("antes-de-importar")
        self.assertIn(safety["name"], [b["name"] for b in S.backups_list()], "dá para voltar ao que era antes de importar")

    def test_backup_com_espaco_ou_parenteses_no_nome_aparece_na_lista(self):
        nomes = ["inventario-2026-11-02-1200 (1).zip", "inventario - Cópia.zip"]
        for n in nomes:
            na_share(n, backup_da_casa())
        self.assertEqual(sorted(b["name"] for b in S.backups_list()), sorted(nomes))
        self.assertIsNotNone(S.restore_backup(nomes[0]))


class CriarBackup(UnitBase):
    def setUp(self):
        super().setUp()
        p = mock.patch.object(S, "stamp", return_value="2026-03-04-0506")
        p.start()
        self.addCleanup(p.stop)

    def test_nome_leva_a_data_e_a_hora(self):
        self.assertEqual(S.create_backup()["name"], "inventario-2026-03-04-0506.zip")

    def test_no_mesmo_minuto_ganha_um_numero(self):
        nomes = [S.create_backup()["name"] for _ in range(3)]
        self.assertEqual(nomes, ["inventario-2026-03-04-0506.zip", "inventario-2026-03-04-0506-2.zip", "inventario-2026-03-04-0506-3.zip"])

    def test_prefixo_da_copia_de_seguranca(self):
        self.assertEqual(S.create_backup("antes-de-importar")["name"], "antes-de-importar-2026-03-04-0506.zip")

    def test_conteudo_e_o_inventario_atual(self):
        self.store.create_room({"name": "Garagem"})
        b = S.create_backup()
        with zipfile.ZipFile(os.path.join(S.SHARE_DIR, b["name"])) as z:
            d = json.loads(z.read("inventario.json"))
            names = set(z.namelist())
        self.assertIn("garagem", [r["id"] for r in d["rooms"]])
        self.assertEqual(len(d["items"]), 38)
        self.assertTrue({"inventario.csv", "LEIA-ME.txt", "photos/sala-1.jpg", "thumbs/sala-1.jpg"} <= names)

    def test_devolve_o_mesmo_que_a_lista_mostra(self):
        b = S.create_backup()
        self.assertEqual(b, next(x for x in S.backups_list() if x["name"] == b["name"]))
        self.assertEqual(b["size"], os.path.getsize(os.path.join(S.SHARE_DIR, b["name"])))

    def test_cria_a_pasta_inventario_se_faltar(self):
        shutil.rmtree(S.SHARE_DIR)
        b = S.create_backup()
        self.assertTrue(os.path.isfile(os.path.join(S.SHARE_DIR, b["name"])))

    def test_backup_que_falha_no_meio_nao_deixa_temporario(self):
        with mock.patch.object(S, "write_zip", side_effect=OSError("disco cheio")), self.assertLogs("inventario", "WARNING"):
            e = self.assertApiError(500, S.create_backup)  # 1.186.0: o texto da família, o detalhe vai para o registro
        self.assertIn("Confira se há espaço livre", e.msg)
        self.assertEqual(os.listdir(S.SHARE_DIR), [])


class PastaShare(UnitBase):
    def base(self):
        d = tempfile.mkdtemp(prefix="inventaria-share-")
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        return d

    def test_basta_existir_a_pasta_share(self):
        d = self.base()
        os.makedirs(os.path.join(d, "share"))
        with mock.patch.object(S, "SHARE_DIR", os.path.join(d, "share", "inventario")):
            self.assertTrue(S.share_available(), "share/inventario é criada no primeiro backup")
        with mock.patch.object(S, "SHARE_DIR", os.path.join(d, "sem-share", "inventario")):
            self.assertFalse(S.share_available())

    def test_barra_no_fim_do_caminho_nao_atrapalha(self):
        d = self.base()
        os.makedirs(os.path.join(d, "share"))
        with mock.patch.object(S, "SHARE_DIR", os.path.join(d, "share", "inventario") + "/"):
            self.assertTrue(S.share_available())
        with mock.patch.object(S, "SHARE_DIR", os.path.join(d, "sem-share", "inventario") + "/"):
            self.assertFalse(S.share_available())


class CopiaDeSeguranca(UnitBase):
    def test_guarda_um_zip_na_share_com_o_prefixo(self):
        safety = S.safety_backup("antes-de-importar")
        self.assertTrue(safety["name"].startswith("antes-de-importar-"))
        with zipfile.ZipFile(os.path.join(S.SHARE_DIR, safety["name"])) as z:
            self.assertEqual(len(json.loads(z.read("inventario.json"))["items"]), 38)

    def test_antes_de_importar_guarda_versao_com_motivo_import(self):
        S.safety_backup("antes-de-importar")
        v = self.store.history_list()[0]
        self.assertEqual((v["reason"], v["items"], v["rooms"]), ("import", 38, 6))

    def test_antes_de_restaurar_guarda_versao_com_motivo_restore(self):
        S.safety_backup("antes-de-restaurar")
        self.assertEqual(self.store.history_list()[0]["reason"], "restore")

    def test_casa_vazia_nao_gera_zip(self):
        self.store.data["rooms"], self.store.data["items"] = [], []
        self.store.save()
        self.assertIsNone(S.safety_backup("antes-de-importar"))
        self.assertEqual(zips_na_share(), [], "não há o que guardar")

    def test_sem_share_nao_da_erro_e_guarda_a_versao(self):
        with mock.patch.object(S, "SHARE_DIR", "/nao/existe/inventario"):
            self.assertIsNone(S.safety_backup("antes-de-importar"))
        self.assertEqual(self.store.history_list()[0]["reason"], "import", "a versão anterior continua garantindo o desfazer")


class RestaurarBackup(UnitBase):
    def test_nomes_ocultos_absolutos_ou_compridos_sao_recusados(self):
        for ruim in (".oculto.zip", "/tmp/x.zip", "..\\x.zip", "a\\b.zip", "a" * 152 + ".zip", "x.zip\n", "x.zip/"):
            with self.subTest(ruim=ruim):
                self.assertApiError(400, S.restore_backup, ruim, msg_part="Nome de backup inválido")

    def test_pasta_com_nome_de_zip_nao_e_backup(self):
        os.makedirs(os.path.join(S.SHARE_DIR, "pasta.zip"))
        self.assertApiError(404, S.restore_backup, "pasta.zip", msg_part="share/inventario")

    def test_arquivo_que_nao_e_zip_nao_muda_nada(self):
        na_share("falso.zip", "isto não é um zip")
        rev = self.store.data["rev"]
        self.assertApiError(400, S.restore_backup, "falso.zip", msg_part="incompleto ou não é um backup")
        self.assertEqual(self.store.data["rev"], rev)
        self.assertEqual(zips_na_share(), ["falso.zip"], "nem cópia de segurança")

    def test_zip_cortado_ao_meio_e_recusado(self):
        inteiro = backup_da_casa()
        na_share("cortado.zip", inteiro[: len(inteiro) // 2])
        rev = self.store.data["rev"]
        self.assertApiError(400, S.restore_backup, "cortado.zip")
        self.assertEqual(self.store.data["rev"], rev)

    def test_inventario_corrompido_nao_traz_fotos_nem_faz_copia(self):
        na_share("ruim.zip", helpers.zip_bytes({"inventario.json": '{"rooms": [', "photos/nova.jpg": helpers.jpeg()}))
        self.assertApiError(400, S.restore_backup, "ruim.zip", msg_part="danificado")
        self.assertFalse(S.photo_exists("nova.jpg"))
        self.assertEqual(zips_na_share(), ["ruim.zip"])
        self.assertEqual(self.store.history_list(), [])
        self.assertEqual(len(self.store.data["items"]), 38)

    def test_backup_so_de_fotos_acrescenta_sem_trocar_os_itens(self):
        na_share("parte-2.zip", helpers.zip_bytes({"photos/parte2.jpg": helpers.jpeg(), "thumbs/parte2.jpg": helpers.jpeg()}))
        rev = self.store.data["rev"]
        self.assertIsNone(S.restore_backup("parte-2.zip"), "sem troca, sem cópia de segurança")
        self.assertTrue(S.photo_exists("parte2.jpg"))
        self.assertEqual(self.store.data["rev"], rev)

    def test_categorias_voltam_com_o_backup(self):
        self.store.create_cat({"name": "Ferramentas"})
        b = S.create_backup()
        self.store.delete_cat("ferramentas")
        S.restore_backup(b["name"])
        self.assertIn("Ferramentas", [c["name"] for c in self.store.cats()])

    def test_guarda_a_casa_de_antes_como_versao_restore(self):
        b = S.create_backup()
        self.store.create_room({"name": "Garagem"})
        S.restore_backup(b["name"])
        v = self.store.history_list()[0]
        self.assertEqual((v["reason"], v["rooms"]), ("restore", 7))
        self.assertEqual(len(self.store.data["rooms"]), 6)

    def test_foto_corrompida_no_backup_nao_vira_erro_interno(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
            z.writestr("inventario.json", json.dumps(helpers.fixture_data()))
            z.writestr("photos/estragada.jpg", b"\xff\xd8" + b"A" * 200)
        raw = bytearray(buf.getvalue())
        raw[raw.find(b"A" * 200) + 10] = ord("B")
        na_share("estragado.zip", bytes(raw))
        try:
            S.restore_backup("estragado.zip")
        except S.ApiError as e:
            self.assertEqual(e.status, 400, e.msg)
        self.assertEqual([n for n in os.listdir(S.PHOTOS_DIR) if n.endswith(".tmp")], [])


class Versoes(UnitBase):
    def versao(self, nome, data) -> str:
        p = os.path.join(S.HISTORY_DIR, nome)
        if isinstance(data, dict):
            S.write_json_atomic(p, data)
        else:
            helpers.write_file(p, data)
        return p

    def so_duas_salas(self) -> dict:
        d = helpers.fixture_data()
        d["rooms"] = [r for r in d["rooms"] if r["id"] in ("sala", "cozinha")]
        d["items"] = [i for i in d["items"] if i["room"] in ("sala", "cozinha")]
        return d

    def restaurar(self, nome):
        h = Resposta({"name": nome})
        S.r_history_restore(h, query={})
        return h

    def test_restaurar_versao_com_nome_invalido(self):
        for ruim in ("../inventario.json", "motivos.json", "", None, "inventario-2026-01-01.json", "inventario-20260101-120000.json/"):
            with self.subTest(ruim=ruim):
                self.assertApiError(400, self.restaurar, ruim, msg_part="Versão inválida")

    def test_restaurar_versao_que_nao_existe(self):
        self.assertApiError(404, self.restaurar, "inventario-20200101-000000.json", msg_part="não encontrada")

    def test_restaurar_versao_volta_o_inventario(self):
        self.versao("inventario-20260101-120000.json", self.so_duas_salas())
        rev = self.store.data["rev"]
        h = self.restaurar("inventario-20260101-120000.json")
        self.assertEqual(h.status, 200)
        self.assertEqual([r["id"] for r in self.store.data["rooms"]], ["sala", "cozinha"])
        self.assertEqual(len(self.store.data["items"]), 19)
        resp = h.json()
        self.assertEqual(resp, {"ok": True, "rev": self.store.data["rev"]})
        self.assertGreater(resp["rev"], rev, "a revisão sobe, e os outros aparelhos recarregam")

    def test_restaurar_versao_guarda_a_atual_antes(self):
        self.versao("inventario-20260101-120000.json", self.so_duas_salas())
        self.restaurar("inventario-20260101-120000.json")
        v = self.store.history_list()[0]
        self.assertEqual((v["reason"], v["rooms"], v["items"]), ("restore", 6, 38), "dá para desfazer a restauração")

    def test_restauracao_fica_gravada_no_disco(self):
        self.versao("inventario-20260101-120000.json", self.so_duas_salas())
        self.restaurar("inventario-20260101-120000.json")
        st = S.Store()
        st.load()
        self.assertEqual([r["id"] for r in st.data["rooms"]], ["sala", "cozinha"], "continua assim depois de reiniciar o app")

    def test_restaurar_versao_que_nao_e_inventario(self):
        self.versao("inventario-20260101-120000.json", {"rooms": "nada"})
        self.assertApiError(400, self.restaurar, "inventario-20260101-120000.json", msg_part="não é um backup do InventarIA")
        self.assertEqual(len(self.store.data["items"]), 38)

    def test_restaurar_versao_corrompida_responde_erro_claro(self):
        self.versao("inventario-20260101-120000.json", '{"rooms": [')
        try:
            self.restaurar("inventario-20260101-120000.json")
        except S.ApiError as e:
            self.assertIn(e.status, (400, 404), e.msg)
        else:
            self.fail("uma versão corrompida não pode ser restaurada")
        self.assertEqual(len(self.store.data["items"]), 38)


class FicamOsDezUltimos(UnitBase):
    """1.223.0 (o PADROES.md, «Backup»: "Ficam os 10 últimos"): só os que o Criar backup fez, contando o novo."""

    def velhos(self, n, fim=None):
        """n backups do app, um por dia, do mais velho ao mais novo (o último em fim)."""
        fim = int(time.time()) - 3600 if fim is None else fim
        out = [f"inventario-2026-01-{k + 1:02d}-0900.zip" for k in range(n)]
        for k, nome in enumerate(out):
            na_share(nome, b"x", fim - 86400 * (n - 1 - k))
        return out

    def test_do_decimo_primeiro_em_diante_sai_o_mais_velho(self):
        velhos = self.velhos(9)
        nove = S.create_backup()["name"]
        self.assertEqual(zips_na_share(), sorted(velhos + [nove]), "com 10, nenhum sai")
        dez = S.create_backup()["name"]
        self.assertEqual(zips_na_share(), sorted(velhos[1:] + [nove, dez]), "o mais velho sai, e continuam 10")

    def test_o_que_enchia_a_pasta_antes_sai_de_uma_vez(self):
        velhos = self.velhos(25)
        novo = S.create_backup()["name"]
        self.assertEqual(zips_na_share(), sorted(velhos[-9:] + [novo]))

    def test_as_copias_de_antes_e_os_que_a_pessoa_pos_ficam(self):
        velhos, t = self.velhos(12), time.time() - 900 * 86400
        ficam = ["antes-de-importar-2025-01-01-0900.zip", "antes-de-restaurar-2025-01-01-0900-2.zip", "minha-casa.zip",
                 "inventario-2025-01-01-0900 (1).zip", "inventario-antigo.zip"]
        for n in ficam:
            na_share(n, b"x", t)
        novo = S.create_backup()["name"]
        self.assertEqual(zips_na_share(), sorted(ficam + velhos[-9:] + [novo]))

    def test_a_copia_de_antes_de_importar_nao_apaga_nenhum(self):
        velhos = self.velhos(12)
        safety = S.safety_backup("antes-de-importar")["name"]
        self.assertEqual(zips_na_share(), sorted(velhos + [safety]))

    def test_o_novo_fica_mesmo_com_os_outros_no_futuro(self):
        velhos = self.velhos(12, int(time.time()) + 400 * 86400)  # o relógio estava adiantado quando os fez
        novo = S.create_backup()["name"]
        self.assertEqual(zips_na_share(), sorted(velhos[-9:] + [novo]))

    def test_um_velho_que_nao_sai_nao_estraga_o_novo(self):
        velhos = self.velhos(10)
        with mock.patch.object(S.os, "unlink", side_effect=PermissionError("em uso")), self.assertLogs("inventario", "WARNING") as reg:
            novo = S.create_backup()
        self.assertIn(novo["name"], zips_na_share())
        self.assertIn(velhos[0], reg.output[0], "o registro diz qual ficou")
        S.create_backup()
        self.assertNotIn(velhos[0], zips_na_share(), "sai no próximo")

    def test_um_que_sai_no_meio_da_lista_nao_e_erro(self):
        self.velhos(2)
        with mock.patch.object(S.os.path, "getsize", side_effect=[FileNotFoundError("saiu"), 1]):
            self.assertEqual(len(S.backups_list()), 1)


class CriarBackupSozinho(UnitBase):
    """1.223.0, Criar backup sozinho: ligado de início, um por semana, o mesmo arquivo do Criar backup."""
    T0 = 1_780_000_000  # uma hora qualquer, fixa: os testes não dependem do relógio
    SEMANA = 7 * 86400

    def setUp(self):
        super().setUp()
        self.o_disco = mock.patch.object(S, "espaco_livre", return_value=50 * 10**9)  # nem do disco deste computador
        self.livre = self.o_disco.start()
        self.addCleanup(self.o_disco.stop)

    def test_ligado_de_inicio_e_so_o_desligado_fica_gravado(self):
        self.assertTrue(S.backup_auto())
        self.assertNotIn("backup_auto", self.store.settings, "uma casa nova não grava nada")
        S.aplicar_ajustes({"backup_auto": False})
        st = S.Store()
        st.load()
        self.assertIs(st.settings["backup_auto"], False, "o desligado continua depois de reiniciar o app")
        self.assertFalse(S.backup_auto())
        with mock.patch.object(S, "backup_olhar"):
            S.aplicar_ajustes({"backup_auto": True})
        self.assertNotIn("backup_auto", self.store.settings, "ligado de novo, como uma casa nova")
        self.assertApiError(400, S.aplicar_ajustes, {"backup_auto": "sim"})

    def test_ligar_ja_olha_se_falta_o_da_semana(self):
        olhou = threading.Event()
        with mock.patch.object(S, "backup_olhar", side_effect=olhou.set):
            S.aplicar_ajustes({"backup_auto": False})
            self.assertFalse(olhou.is_set(), "desligar não olha")
            S.aplicar_ajustes({"backup_auto": True})
            self.assertTrue(olhou.wait(10), "sem esperar a próxima hora")

    def test_falta_quando_o_ultimo_tem_sete_dias(self):
        self.assertTrue(S.backup_falta(self.T0), "nenhum backup")
        na_share("inventario-2026-05-28-2026.zip", b"x", self.T0)
        self.assertFalse(S.backup_falta(self.T0 + self.SEMANA - 1))
        self.assertTrue(S.backup_falta(self.T0 + self.SEMANA))

    def test_a_copia_de_antes_e_o_zip_de_fora_nao_contam_como_o_da_semana(self):
        for n in ("antes-de-importar-2026-05-28-2026.zip", "minha-casa.zip"):
            na_share(n, b"x", self.T0)
        self.assertTrue(S.backup_falta(self.T0 + 60))

    def test_cria_o_da_semana_uma_vez(self):
        novo = S.backup_sozinho()
        self.assertRegex(novo["name"], r"^inventario-\d{4}-\d{2}-\d{2}-\d{4}\.zip$", "o mesmo arquivo do Criar backup")
        self.assertIsNone(S.backup_sozinho())
        self.assertEqual(zips_na_share(), [novo["name"]])
        self.assertIsNotNone(S.backup_sozinho(time.time() + self.SEMANA + 60), "na outra semana, mais um")

    def test_o_criado_na_mao_vale_como_o_da_semana(self):
        S.create_backup()
        self.assertIsNone(S.backup_sozinho())

    def test_desligado_estragado_vazio_ou_sem_a_pasta_nao_cria(self):
        for porque, troca in (("desligado", mock.patch.dict(self.store.settings, {"backup_auto": False})),
                              ("os dados não abriram", mock.patch.object(self.store, "ruim", True)),
                              ("a casa vazia", mock.patch.object(self.store, "has_data", return_value=False)),
                              ("sem a pasta share", mock.patch.object(S, "SHARE_DIR", os.path.join(S.SHARE_DIR, "nao-existe", "inventario"))),
                              ("a pasta share não deixa gravar", mock.patch.object(S.os, "access", return_value=False))):
            with self.subTest(porque), troca:
                self.assertIsNone(S.backup_sozinho())
        self.assertEqual(zips_na_share(), [])
        shutil.rmtree(S.SHARE_DIR)
        self.assertIsNotNone(S.backup_sozinho(), "a share/inventario é criada no primeiro")

    def test_com_menos_de_2_gb_livres_espera_e_o_botao_continua(self):
        self.livre.return_value = 2 * 10**9 - 1
        self.assertTrue(S.sem_espaco())
        with self.assertLogs("inventario", "WARNING") as reg:
            self.assertIsNone(S.backup_sozinho())
        self.assertIn("há menos de 2 GB livres", reg.output[0])
        self.assertEqual(zips_na_share(), [])
        feito = S.create_backup()
        self.assertEqual(zips_na_share(), [feito["name"]], "o Criar backup do botão continua valendo")
        self.livre.return_value = 2 * 10**9
        self.assertFalse(S.sem_espaco())
        self.assertIsNotNone(S.backup_sozinho(time.time() + self.SEMANA + 60), "com espaço de novo, cria")

    def test_a_lista_dos_backups_diz_que_falta_espaco(self):
        def lista():
            h = Resposta(command="GET")
            S.r_backups(h, {})
            return h.json()
        self.assertNotIn("sem_espaco", lista())
        self.livre.return_value = 2 * 10**9 - 1
        self.assertIs(lista()["sem_espaco"], True)
        self.assertIs(lista()["available"], True, "a pasta continua valendo: o Criar backup não desliga")

    def test_sem_falta_o_disco_cheio_nao_enche_o_registro(self):
        self.livre.return_value = 0
        S.create_backup()
        with self.assertNoLogs("inventario", "WARNING"):
            self.assertIsNone(S.backup_sozinho(), "o da semana já foi criado")

    def test_o_espaco_livre_e_o_da_pasta_share(self):
        self.livre.side_effect = OSError("não sei dizer")
        self.assertFalse(S.sem_espaco(), "sem como perguntar, vale como tem espaço")
        self.assertIsNotNone(S.backup_sozinho())
        self.o_disco.stop()
        with mock.patch.object(S.shutil, "disk_usage", return_value=mock.Mock(free=123)) as disco:
            self.assertEqual(S.espaco_livre(), 123)
            disco.assert_called_once_with(S.SHARE_DIR)
            shutil.rmtree(S.SHARE_DIR)
            S.espaco_livre()
            self.assertEqual(disco.call_args.args, (os.path.dirname(S.SHARE_DIR),), "antes do primeiro backup, a share")

    def test_dois_ao_mesmo_tempo_viram_um(self):
        dentro, segue, escrever, feitos = threading.Event(), threading.Event(), S.write_zip, []

        def devagar(f):
            dentro.set()
            segue.wait(10)
            return escrever(f)
        with mock.patch.object(S, "write_zip", side_effect=devagar):
            ts = [threading.Thread(target=lambda: feitos.append(S.backup_sozinho())) for _ in range(2)]
            ts[0].start()
            self.assertTrue(dentro.wait(10))
            ts[1].start()
            segue.set()
            for t in ts:
                t.join(20)
        self.assertEqual(len([x for x in feitos if x]), 1)
        self.assertEqual(len(zips_na_share()), 1)

    def test_um_erro_fica_no_registro_e_nao_para_o_laco(self):
        for erro, nivel, diz in ((S.ApiError(500, S.SEM_SHARE), "WARNING", S.SEM_SHARE), (ValueError("ops"), "ERROR", "Backup sozinho")):
            with mock.patch.object(S, "backup_sozinho", side_effect=erro), self.assertLogs("inventario", nivel) as reg:
                S.backup_olhar()
            self.assertIn(diz, reg.output[0])

    def test_o_laco_olha_um_minuto_depois_de_abrir_e_de_hora_em_hora(self):
        class Fim(Exception):
            pass
        sonos = []

        def dormir(s):
            sonos.append(s)
            if len(sonos) == 3:
                raise Fim
        with mock.patch.object(S.time, "sleep", side_effect=dormir), mock.patch.object(S, "backup_olhar") as olhar, self.assertRaises(Fim):
            S.backup_loop()
        self.assertEqual((sonos, olhar.call_count), ([S.BACKUP_ESPERA, 3600, 3600], 2))
        self.assertEqual(S.BACKUP_ESPERA, 60)


if __name__ == "__main__":
    unittest.main()
