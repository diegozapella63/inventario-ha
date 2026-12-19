"""1.209.0: a cor de cada cômodo (rooms[].cor), como a das categorias: comodos_com_cor dá a primeira livre na ordem, as
áreas (Bens, Consumíveis) ficam no Grafite, o Novo cômodo e o Editar cômodo aceitam uma das 12, e o backup, a restauração
e a importação guardam a cor."""
import copy
import unittest
from unittest import mock

from _boot import UnitBase, server as S

CASA = ["vermelho", "coral", "laranja", "ouro", "verde", "menta"]  # a casa de teste tem 6 cômodos


def cores(store):
    return {r["id"]: r.get("cor") for r in store.data["rooms"]}


class CorDeInicio(UnitBase):
    def test_cada_comodo_da_casa_tem_uma_cor_na_ordem(self):
        casa = [r for r in self.store.data["rooms"] if not r.get("kind")]
        self.assertEqual([r["cor"] for r in casa][:6], CASA)

    def test_a_cor_fica_gravada_depois_de_salvar(self):
        self.store.save()
        self.store.load()
        self.assertEqual([r["cor"] for r in self.store.data["rooms"] if not r.get("kind")][:6], CASA)

    def test_o_arquivo_de_antes_ganha_as_cores_ao_abrir_sem_mudar_a_revisao(self):
        data = S.read_json(S.DATA_FILE)
        for r in data["rooms"]:
            r.pop("cor", None)
        S.write_json_atomic(S.DATA_FILE, data)
        self.store.load()
        gravado = S.read_json(S.DATA_FILE)
        self.assertEqual([r["cor"] for r in gravado["rooms"]][:6], CASA)
        self.assertEqual(gravado["rev"], data["rev"])

    def test_sem_poder_gravar_ao_abrir_as_cores_ficam_na_memoria(self):
        data = S.read_json(S.DATA_FILE)
        for r in data["rooms"]:
            r.pop("cor", None)
        S.write_json_atomic(S.DATA_FILE, data)
        with mock.patch.object(S, "write_json_atomic", side_effect=OSError("cheio")):
            self.store.load()
        self.assertEqual([r["cor"] for r in self.store.data["rooms"]][:6], CASA)
        self.assertNotIn("cor", S.read_json(S.DATA_FILE)["rooms"][0])

    def test_cor_que_nao_e_da_paleta_ganha_uma_livre(self):
        rooms = [{"id": "a", "cor": "roxo"}, {"id": "b", "cor": "vermelho"}]
        S.comodos_com_cor(rooms)
        self.assertEqual([r["cor"] for r in rooms], ["coral", "vermelho"])

    def test_areas_ficam_no_grafite(self):
        rooms = [{"id": "sala"}, {"id": "bens", "kind": "bens"}, {"id": "consumiveis", "kind": "consumiveis"}]
        S.comodos_com_cor(rooms)
        self.assertEqual([r["cor"] for r in rooms], ["vermelho", "grafite", "grafite"])

    def test_acabadas_as_11_a_paleta_recomeca(self):
        rooms = [{"id": f"c{n}"} for n in range(13)]
        S.comodos_com_cor(rooms)
        self.assertEqual([r["cor"] for r in rooms], list(S.CORES[:-1]) + ["vermelho", "coral"])

    def test_lixo_na_lista_nao_quebra(self):
        rooms = [None, "x", {"name": "sem id"}, {"id": "sala"}]
        S.comodos_com_cor(rooms)
        self.assertEqual(rooms[3]["cor"], "vermelho")
        self.assertNotIn("cor", rooms[2])


class NovoComodo(UnitBase):
    def test_sem_cor_ganha_a_primeira_livre(self):
        r = self.store.create_room({"name": "Garagem"})
        self.assertEqual(r["cor"], "turquesa")

    def test_com_a_cor_escolhida(self):
        r = self.store.create_room({"name": "Garagem", "cor": "rosa"})
        self.assertEqual(self.store.room(r["id"])["cor"], "rosa")

    def test_cor_vazia_e_o_mesmo_que_sem_cor(self):
        self.assertEqual(self.store.create_room({"name": "Garagem", "cor": ""})["cor"], "turquesa")

    def test_cor_fora_da_paleta_recusada_sem_criar(self):
        antes = len(self.store.data["rooms"])
        self.assertApiError(400, self.store.create_room, {"name": "Garagem", "cor": "#ff0000"}, msg_part="Escolha uma cor da paleta")
        self.assertEqual(len(self.store.data["rooms"]), antes)

    def test_area_bens_no_grafite(self):
        self.assertEqual(self.store.create_room({"kind": "bens"})["cor"], "grafite")


class EditarComodo(UnitBase):
    def test_troca_a_cor(self):
        self.store.update_room("sala", {"cor": "azul"})
        self.assertEqual(self.store.room("sala")["cor"], "azul")

    def test_sem_cor_no_pedido_mantem(self):
        self.store.update_room("sala", {"name": "Sala"})
        self.assertEqual(self.store.room("sala")["cor"], "vermelho")

    def test_cor_fora_da_paleta_recusada_e_nada_muda(self):
        self.assertApiError(400, self.store.update_room, "sala", {"name": "Outra sala", "cor": "roxo"}, msg_part="Escolha uma cor da paleta")
        self.assertEqual((self.store.room("sala")["name"], self.store.room("sala")["cor"]), ("Sala de estar", "vermelho"))

    def test_a_cor_de_um_nao_muda_a_dos_outros(self):
        antes = cores(self.store)
        self.store.update_room("sala", {"cor": "coral"})
        depois = cores(self.store)
        self.assertEqual({k: v for k, v in depois.items() if k != "sala"}, {k: v for k, v in antes.items() if k != "sala"})

    def test_reordenar_nao_muda_as_cores(self):
        antes = cores(self.store)
        self.store.reorder_rooms(list(reversed([r["id"] for r in self.store.data["rooms"]])))
        self.assertEqual(cores(self.store), antes)


class BackupERestaurar(UnitBase):
    def test_restaurar_o_backup_volta_a_cor(self):
        self.store.update_room("sala", {"cor": "lilas"})
        nome = S.create_backup()["name"]
        self.store.update_room("sala", {"cor": "verde"})
        S.restore_backup(nome)
        self.assertEqual(S.STORE.room("sala")["cor"], "lilas")

    def test_importar_guarda_a_cor_e_completa_a_que_falta(self):
        data = copy.deepcopy(self.store.data)
        data["rooms"][0]["cor"] = "indigo"
        data["rooms"][1].pop("cor", None)
        data["rooms"][2]["cor"] = "cor-inventada"
        self.store.replace_all(data, "import")
        rs = self.store.data["rooms"]
        self.assertEqual(rs[0]["cor"], "indigo")
        self.assertIn(rs[1]["cor"], S.CORES)
        self.assertIn(rs[2]["cor"], S.CORES)
        self.assertNotEqual(rs[2]["cor"], "cor-inventada")

    def test_inventario_de_antes_sem_cores_ganha_na_ordem(self):
        data = copy.deepcopy(self.store.data)
        for r in data["rooms"]:
            r.pop("cor", None)
        self.store.replace_all(data, "import")
        self.assertEqual([r["cor"] for r in self.store.data["rooms"] if not r.get("kind")][:6], CASA)


if __name__ == "__main__":
    unittest.main()
