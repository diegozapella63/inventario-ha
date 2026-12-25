"""1.116.0: a auditoria da tela contra as ferramentas do CorrerIA: o recebimento e o apagar dos vendidos, duplicar,
tirar fotos, a ordem dos cômodos, a foto de um cômodo, as opções, os apps das novidades e o backup. A casa de teste
(inventada)."""
import base64
import json
from unittest import mock

from _boot import server as S
from test_u_vendas import Base, Gerencia

import ferramentas as F


class Vendidos(Base):
    def test_receber_e_apagar(self):
        self.chamar("marcar_vendido", {"id": self.it["id"], "valor": 300})
        self.erro("receber_venda", {"id": self.it["id"]}, "O GerencIA não está compartilhando")
        self.gerencia()
        self.assertEqual(self.chamar("receber_venda", {"id": self.it["name"]}), f"Recebimento lançado no GerencIA: {self.it['name']} (R$ 300).")
        self.assertEqual(Gerencia.pedidos[-1][2]["valor"], 300)
        self.erro("receber_venda", {"id": self.it["id"]}, "já foi lançado")
        self.assertIn("continua lá", self.chamar("apagar_vendido", {"id": self.it["id"]}))
        self.assertEqual(self.store.sold(), [])
        self.erro("apagar_vendido", {"id": self.it["id"]}, "não está nos vendidos")


class Itens(Base):
    def test_duplicar(self):
        it = self.store.item("sal-001")
        antes = len(self.store.data["items"])
        t = self.chamar("duplicar_item", {"id": "SAL-001", "vezes": 2})
        self.assertTrue(t.startswith(f"2 cópias criadas de {it['name']}: "), t)
        novos = self.store.data["items"][antes:]
        self.assertEqual([(n["name"], n["room"], n.get("zone"), n["cat"], n["value"], n["photos"]) for n in novos], [(it["name"], it["room"], it.get("zone"), it["cat"], it["value"], it["photos"])] * 2)
        self.assertEqual(novos[0]["createdBy"], "Ana")
        t = self.chamar("duplicar_item", {"id": "sal-001", "nome": "Abajur da Ana", "comodo": "Quarto"})
        n = self.store.data["items"][-1]
        self.assertEqual((n["name"], n["room"], n.get("zone", "")), ("Abajur da Ana", "quarto", ""), "noutro cômodo, sem a zona de lá")
        self.erro("duplicar_item", {"id": "sal-001", "vezes": 11}, "de 1 a 10")
        self.store.settings["consumiveis"] = True
        self.store.create_room({"kind": "consumiveis"})
        self.erro("duplicar_item", {"id": "sal-001", "comodo": "Consumíveis"}, "Um consumível se duplica")

    def test_tirar_fotos(self):
        it = self.store.item("sal-001")
        fotos = ["sala-1.jpg", "cozinha-1.jpg", "quarto-1.jpg"]
        self.store.update_item(it["id"], {"photos": fotos}, "Ana")
        self.assertEqual(self.chamar("tirar_fotos", {"id": "sal-001", "quais": [1, 3]}), f"2 fotos tiradas de {it['name']} (SAL-001); fica 1.")
        self.assertEqual(self.store.item("sal-001")["photos"], ["cozinha-1.jpg"])
        self.erro("tirar_fotos", {"id": "sal-001", "quais": [2]}, "a 2 não existe")
        self.erro("tirar_fotos", {"id": "sal-001"}, "Diga quais")
        self.assertIn("1 foto tirada", self.chamar("tirar_fotos", {"id": "sal-001", "todas": True}))
        self.erro("tirar_fotos", {"id": "sal-001", "todas": True}, "não tem fotos")


class Comodos(Base):
    def test_ordenar(self):
        casa = lambda: [r["id"] for r in sorted(self.store.data["rooms"], key=lambda r: r["order"]) if not r.get("kind")]  # noqa: E731
        self.assertEqual(casa()[:3], ["sala", "cozinha", "quarto"])
        t = self.chamar("ordenar_comodos", {"comodo": "Quarto", "posicao": 1})
        self.assertTrue(t.startswith("Quarto agora é o 1º. A ordem: Quarto, Sala de estar, Cozinha"), t)
        self.assertEqual(casa()[:3], ["quarto", "sala", "cozinha"])
        self.assertIn("agora é o 6º", self.chamar("ordenar_comodos", {"comodo": "quarto", "posicao": 99}))
        self.assertEqual(casa()[-1], "quarto")
        self.erro("ordenar_comodos", {"comodo": "Sala", "posicao": 0}, "1 é o primeiro")
        self.store.settings["consumiveis"] = True
        self.store.create_room({"kind": "consumiveis"})
        self.erro("ordenar_comodos", {"comodo": "Consumíveis", "posicao": 1}, "ficam sempre no fim")

    def test_foto_do_comodo(self):
        with open(S.os.path.join(S.PHOTOS_DIR, "sala-1.jpg"), "rb") as f:
            anexo = {"tipo": "image/jpeg", "nome": "f.jpg", "b64": base64.b64encode(f.read()).decode()}
        antes = len(self.store.room("cozinha")["photos"])
        t = F.chamar(S, "anexar_foto", {"comodo": "Cozinha"}, {"nome": "Ana"}, "WhatsApp", anexo=anexo)
        self.assertEqual(t, f"Foto guardada no cômodo Cozinha: agora tem {antes + 1} fotos." if antes else "Foto guardada no cômodo Cozinha: agora tem 1 foto.")
        with self.assertRaises(F.ErroFerramenta) as cm:
            F.chamar(S, "anexar_foto", {}, {"nome": "Ana"}, "WhatsApp", anexo=anexo)
        self.assertIn("Diga o item (id) ou o cômodo", str(cm.exception))
        self.store.settings["consumiveis"] = True
        self.store.create_room({"kind": "consumiveis"})
        with self.assertRaises(F.ErroFerramenta) as cm:
            F.chamar(S, "anexar_foto", {"comodo": "Consumíveis"}, {"nome": "Ana"}, "WhatsApp", anexo=anexo)
        self.assertIn("não para uma área", str(cm.exception))


class Opcoes(Base):
    PESSOAS = [{"id": "person.ana", "name": "Ana Souza", "phones": []}, {"id": "person.beto", "name": "Beto", "phones": []}]

    def test_ler_e_mudar_pelo_caminho_da_tela(self):
        with mock.patch.object(S, "news_people", return_value=self.PESSOAS):
            o = json.loads(self.chamar("opcoes"))
            self.assertEqual((o["itens_da_casa"], o["zonas"], o["conferir_a_cada"], o["aviso_para"]), (True, S.zones_enabled(), 0, "todas as pessoas"))
            self.assertEqual((o["novidades"], o["horario"], o["avisar_no_celular"]), (True, "10:00", False), "o que vale sem ninguém ter mudado, como na tela")
            with mock.patch.object(S, "aplicar_ajustes", wraps=S.aplicar_ajustes) as ap:
                t = self.chamar("mudar_opcoes", {"zonas": True, "conferir_a_cada": 15, "horario": "07:30", "aviso_para": ["ana", "Beto"], "avisar_no_celular": True})
            self.assertEqual(t, "Opções mudadas: zonas ligado; avisar no celular ligado; conferir as novidades a cada 15 dias; às 07:30; o aviso vai para Ana Souza, Beto.")
            ap.assert_called_once_with({"zones": True, "news_aviso": True, "news_every": 15, "news_hora": "07:30", "news_para": ["person.ana", "person.beto"]})
            o = json.loads(self.chamar("opcoes"))
            self.assertEqual((o["zonas"], o["conferir_a_cada"], o["horario"], o["aviso_para"]), (True, 15, "07:30", ["Ana Souza", "Beto"]))
            self.assertIn("conferir as novidades só quando pedir", self.chamar("mudar_opcoes", {"conferir_a_cada": 0}))
            # 1.215.0: o Outro da tela: qualquer número de 1 a 365
            self.assertIn("conferir as novidades a cada 10 dias", self.chamar("mudar_opcoes", {"conferir_a_cada": 10}))
            self.assertIn("conferir as novidades todo dia", self.chamar("mudar_opcoes", {"conferir_a_cada": 1}))
            self.assertEqual(json.loads(self.chamar("opcoes"))["conferir_a_cada"], 1)
            for ruim in (366, -1, 2.5, "10", True):
                self.erro("mudar_opcoes", {"conferir_a_cada": ruim}, "conferir_a_cada: de 1 a 365 dias (0: só quando pedir).")
            self.erro("mudar_opcoes", {}, "Nada a mudar")
            self.erro("mudar_opcoes", {"zonas": "sim"}, "true ou false")
            self.erro("mudar_opcoes", {"horario": "07:15"}, "de meia em meia hora")
            self.erro("mudar_opcoes", {"aviso_para": ["Caio"]}, "Caio não é uma pessoa da casa. As pessoas: Ana Souza, Beto")
            self.erro("mudar_opcoes", {"aviso_para": "Ana"}, "a lista das pessoas")
            self.erro("mudar_opcoes", {"itens_da_casa": False, "bens": False, "consumiveis": False}, "Pelo menos um fica ligado")
        with mock.patch.object(S, "news_people", side_effect=OSError("fora do ar")):
            self.assertIn('"aviso_para"', self.chamar("opcoes"))

    def test_o_backup_sozinho(self):
        """1.223.0: a chave da aba Dados também pelo CorrerIA."""
        self.assertIs(json.loads(self.chamar("opcoes"))["backup_sozinho"], True, "ligado de início")
        self.assertIn("backup sozinho desligado", self.chamar("mudar_opcoes", {"backup_sozinho": False}))
        self.assertIs(json.loads(self.chamar("opcoes"))["backup_sozinho"], False)
        self.assertFalse(S.backup_auto())
        with mock.patch.object(S, "backup_olhar"):
            self.assertIn("backup sozinho ligado", self.chamar("mudar_opcoes", {"backup_sozinho": True}))
        self.assertTrue(S.backup_auto())

    def test_backup(self):
        with mock.patch.object(S, "create_backup", return_value={"name": "inventario-2026.zip"}):
            self.assertEqual(self.chamar("fazer_backup"), "Backup salvo em share/inventario/inventario-2026.zip.")


class AppsNovidades(Base):
    def test_listar_renomear_apagar(self):
        self.erro("apps_novidades", {"acao": "listar"}, "")
        apps = {"apps": {"com.exemplo.banco": {"nome": "Banco Exemplo"}, "com.exemplo.mapa": {"nome": "Mapa"}}, "lido": {}, "apagados": {}}
        with mock.patch.object(S, "need_apps_on"), mock.patch.object(S, "apps_enabled", return_value=True), mock.patch.object(S, "apps_read", return_value=apps), \
                mock.patch.object(S, "app_rename") as ren, mock.patch.object(S, "app_remove") as rem:
            self.assertEqual(self.chamar("apps_novidades", {"acao": "listar"}), "Apps acompanhados: Banco Exemplo (com.exemplo.banco); Mapa (com.exemplo.mapa)")
            self.assertEqual(self.chamar("apps_novidades", {"acao": "renomear", "app": "mapa", "novo_nome": "Mapas"}), "Mapa agora se chama Mapas.")
            ren.assert_called_once_with({"pacote": "com.exemplo.mapa", "nome": "Mapas"})
            self.assertEqual(self.chamar("apps_novidades", {"acao": "renomear", "app": "com.exemplo.mapa"}), "Mapa volta ao nome de antes.")
            self.assertIn("App tirado das novidades: Banco Exemplo", self.chamar("apps_novidades", {"acao": "apagar", "app": "Banco exemplo"}))
            rem.assert_called_once_with("com.exemplo.banco")
            self.erro("apps_novidades", {"acao": "apagar", "app": "Nada"}, "App não encontrado: Nada")
            self.erro("apps_novidades", {"acao": "trocar", "app": "Mapa"}, "listar, renomear ou apagar")
        with mock.patch.object(S, "need_apps_on"), mock.patch.object(S, "apps_enabled", return_value=True), mock.patch.object(S, "apps_read", return_value={"apps": {}, "lido": {}, "apagados": {}}):
            self.assertEqual(self.chamar("apps_novidades", {"acao": "listar"}), "Nenhum app acompanhado ainda.")
