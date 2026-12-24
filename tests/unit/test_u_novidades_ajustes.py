"""Ajustes das novidades (Mais › Configurações › Opções): ligar e desligar, conferir sozinho de tempos em tempos e o aviso
no celular ("Novidades em 3 itens. Toque para abrir.", que abre o app em Novidades)."""
import time
import unittest
from datetime import datetime, timedelta
from unittest import mock

from _boot import UnitBase, server


def ago(days=0.0, hours=0.0) -> str:
    return (datetime.now().astimezone() - timedelta(days=days, hours=hours)).isoformat(timespec="seconds")


class Ligar(UnitBase):
    def test_ligadas_de_inicio(self):
        self.assertTrue(server.news_enabled())
        server.need_news_on()  # não recusa

    def test_desligadas_recusam_com_o_caminho(self):
        self.store.settings["news"] = False
        with self.assertRaises(server.ApiError) as e:
            server.need_news_on()
        self.assertEqual(e.exception.status, 409)
        self.assertIn("Mais › Configurações › Opções", e.exception.msg)

    def test_ia_desligada_recusa_antes(self):
        self.store.settings["ai"] = False
        with self.assertRaises(server.ApiError) as e:
            server.need_news_on()
        self.assertIn("A IA está desligada", e.exception.msg)


class Intervalo(UnitBase):
    def test_de_inicio_nao_confere_sozinho(self):
        self.assertEqual(server.news_every(), 0)

    def test_de_1_a_365_dias(self):
        # 1.215.0 (o dono: "todos esses casos deve ter uma opção 'Outros' para que a pessoa tenha a libverdade total de indicar a
        # cada quantos dias ela quer fazer"): todo número inteiro de 1 a 365, e não só 7, 15 e 30
        for v, want in ((7, 7), (15, 15), (30, 30), (3, 3), (1, 1), (365, 365), (10.0, 10), (366, 0), (-1, 0), (2.5, 0),
                        (float("nan"), 0), (float("inf"), 0), ("7", 0), (True, 0), (None, 0)):
            self.store.settings["news_every"] = v
            self.assertEqual(server.news_every(), want, repr(v))

    def test_a_folga_de_um_dia_e_todo_dia(self):
        self.assertEqual([server.folga_dias(n) for n in (1, 2, 7, 30)], [0.5, 1, 6, 29], "com 1, a de ontem não faz pular a de hoje")


class Destino(UnitBase):
    def test_todos_ou_uma_pessoa(self):
        for v, want in (("todos", "todos"), ("person.ana", "person.ana"), ("", ""), ("persistent", ""), ("mobile_app_celular_da_ana", ""),
                        ("person.Ana", ""), ("person.a/../b", ""), ("light.sala", ""), (None, "")):
            self.store.settings["news_notify"] = v
            self.assertEqual(server.news_notify_target(), want, repr(v))

    def test_slug_como_o_home_assistant(self):
        self.assertEqual(server.ha_slug("Celular da Ana"), "celular_da_ana")
        self.assertEqual(server.ha_slug("Relógio  Zé!"), "relogio_ze")


class Pessoas(UnitBase):
    """O aviso vai para a pessoa: os celulares dela são os do app Home Assistant entre os rastreadores dela (como no
    ResolvIA e na CronologIA)."""

    def test_pessoas_e_celulares(self):
        self.fake_ha()
        self.assertEqual(server.news_people(), [
            {"id": "person.ana", "name": "Ana", "user_id": "u-ana", "phones": ["mobile_app_celular_da_ana"]},  # pelo nome do aparelho, não do rastreador
            {"id": "person.beto", "name": "Beto", "user_id": "u-beto", "phones": []},  # o roteador não é celular
            {"id": "person.carla", "name": "Carla", "user_id": "", "phones": ["mobile_app_tablet_da_sala"]},  # fora dos registros: pelo nome do rastreador
        ])

    def test_sem_os_registros_pelo_nome_do_rastreador(self):
        ha = self.fake_ha()
        ha.ws_fail = True
        ana = next(p for p in server.news_people() if p["id"] == "person.ana")
        self.assertEqual(ana["phones"], [], "device_tracker.pixel_ana → mobile_app_pixel_ana, que não existe")
        carla = next(p for p in server.news_people() if p["id"] == "person.carla")
        self.assertEqual(carla["phones"], ["mobile_app_tablet_da_sala"])

    def test_rastreadores_tortos(self):
        self.assertEqual(server.tracker_phones(None, {"mobile_app_x"}, None), [])
        self.assertEqual(server.tracker_phones(["device_tracker.x", "device_tracker.x"], {"mobile_app_x"}, None), ["mobile_app_x"], "sem repetir")
        self.assertEqual(server.tracker_phones(["device_tracker.x"], {"mobile_app_x"}, {"device_tracker.x": None}), [], "rastreador sem aparelho")

    def test_cache_de_um_minuto(self):
        ha = self.fake_ha()
        server.news_people()
        n = len(ha.calls("GET", "/core/api/states"))
        server.news_people()
        self.assertEqual(len(ha.calls("GET", "/core/api/states")), n)

    def test_sem_home_assistant_ninguem(self):
        self.assertEqual(server.news_people(), [])

    def test_celulares_de_quem_recebe(self):
        self.fake_ha()
        self.assertEqual(server.news_phones("todos"), ["mobile_app_celular_da_ana", "mobile_app_tablet_da_sala"],
                         "todos: os celulares de todas as pessoas (o celular de ninguém fica de fora)")
        self.assertEqual(server.news_phones("person.ana"), ["mobile_app_celular_da_ana"])
        with self.assertRaises(server.ApiError) as e:
            server.news_phones("person.beto")
        self.assertEqual(e.exception.msg, "Sem celular ligado a Beto no Home Assistant (Configurações › Pessoas).")
        with self.assertRaises(server.ApiError) as e:
            server.news_phones("person.zeca")
        self.assertIn("não está mais no Home Assistant", e.exception.msg)


def abrir(news):
    """A pessoa abriu as novidades (o news_seen): nenhuma é mais Nova."""
    for n in news["novidades"]:
        n.pop("nova", None)
    return news


class NovasEntradas(UnitBase):
    """1.62.0: news_mark marca nova o que não estava na conferência anterior (pela fonte ou pelo título) e guarda o desde."""
    A = {"titulo": "Atualização 2.1", "fonte": "https://fab.exemplo/a"}
    B = {"titulo": "Modelo 2027", "fonte": "https://fab.exemplo/b"}
    novas = staticmethod(lambda r: [n["titulo"] for n in r["novidades"] if n.get("nova")])

    def test_sem_busca_anterior_tudo_e_novo(self):
        r = server.news_mark(None, {"produto": "X", "novidades": [self.A, self.B]}, at="2026-11-14T21:00:00-03:00")
        self.assertEqual(self.novas(r), ["Atualização 2.1", "Modelo 2027"])
        self.assertEqual({n["desde"] for n in r["novidades"]}, {"2026-11-14T21:00:00-03:00"})
        self.assertEqual(r["produto"], "X")

    def test_a_mesma_fonte_nao_e_nova_e_fica_com_o_desde_de_antes(self):
        antes = server.news_mark(None, {"novidades": [self.A]}, at="2026-11-01T10:00:00-03:00")
        r = server.news_mark(antes, {"novidades": [self.A, self.B]}, at="2026-11-14T21:00:00-03:00")
        self.assertEqual(self.novas(r), ["Atualização 2.1", "Modelo 2027"], "1.171.0: a A ainda não foi aberta: continua Nova")
        self.assertEqual(r["novas_agora"], 1, "nova desta vez, só a B")
        self.assertEqual([n["desde"] for n in r["novidades"]], ["2026-11-01T10:00:00-03:00", "2026-11-14T21:00:00-03:00"])
        abrir(r)
        de_novo = server.news_mark(r, {"novidades": [self.A, self.B]})
        self.assertEqual((self.novas(de_novo), de_novo["novas_agora"]), ([], 0), "aberto e conferido de novo sem nada novo: nenhuma nova")

    def test_o_mesmo_titulo_com_outra_fonte_nao_e_novo(self):
        antes = {"novidades": [{"titulo": "ATUALIZAÇÃO 2.1", "fonte": "https://outro.exemplo/x"}]}
        r = server.news_mark(antes, {"novidades": [self.A]})
        self.assertEqual(self.novas(r), [])
        self.assertNotIn("desde", r["novidades"][0], "guardada antes da 1.62.0: sem o desde")

    def test_nada_achado(self):
        self.assertEqual(server.news_mark({"novidades": [self.A]}, {"novidades": []})["novidades"], [])

    def test_as_apagadas_nao_entram(self):
        """1.63.0: as que a pessoa apagou (pela fonte ou pelo título) ficam de fora, e apagadas diz quantas."""
        r = server.news_mark(None, {"novidades": [self.A, self.B]}, fora=[server.fold("ATUALIZAÇÃO 2.1")])
        self.assertEqual(([n["titulo"] for n in r["novidades"]], r["apagadas"]), (["Modelo 2027"], 1))
        r = server.news_mark(None, {"novidades": [self.A, self.B]}, fora=["https://fab.exemplo/b"])
        self.assertEqual(([n["titulo"] for n in r["novidades"]], r["apagadas"]), (["Atualização 2.1"], 1))


class JaLidas(UnitBase):
    """1.171.0 (o dono: "ele aparece como novidade mas não tem novidade nenhuma, pq já tinha carregado isso ali"; "ele
    precisa saber que eu já li as ultimas novidades e se ela ainda for a ultima, não vai sentido me forçar a ler de novo";
    "vale para equipamentos e apps"): a IA escreve a mesma novidade de outro jeito a cada busca."""
    AT1, AT2 = "2026-12-09T21:40:00-03:00", "2026-12-11T10:00:00-03:00"
    ANTES = {"produto": "Fone Exemplo Som 720 branco", "novidades": [
        {"tipo": "atualizacao", "titulo": "App Exemplo Fones 5.38 passa a suportar o Som 720", "data": "2026-10-26", "fonte": "https://suporte.exemplo.com/app"},
        {"tipo": "sucessor", "titulo": "Exemplo lança o Som 730, sucessor do 720", "data": "2026-02", "fonte": "https://www.blog-a.exemplo/som-730"},
        {"tipo": "atualizacao", "titulo": "Firmware 4.2.0 do Som 720", "data": "2026-01-30", "fonte": "https://suporte.exemplo.com/fw"}]}
    novas = staticmethod(lambda r: [n["titulo"] for n in r["novidades"] if n.get("nova")])

    def lida(self):
        return abrir(server.news_mark(None, self.ANTES, at=self.AT1))

    def test_a_mesma_escrita_de_outro_jeito_nao_e_nova(self):
        r = server.news_mark(self.lida(), {"produto": "Fone Exemplo Som 720", "novidades": [
            {"tipo": "atualizacao", "titulo": "Aplicativo Exemplo Fones 5.38 com suporte ao Som 720", "data": "2026-10-26", "fonte": "https://suporte.exemplo.com/fones-app"},
            {"tipo": "sucessor", "titulo": "Som 730 substitui o Som 720", "data": "2026-02", "fonte": "https://blog-b.exemplo/730"},
            {"tipo": "atualizacao", "titulo": "Firmware 4.2.0 do Som 720", "data": "2026-01-30", "fonte": "http://suporte.exemplo.com/fw/?utm=x"}]}, at=self.AT2)
        self.assertEqual((self.novas(r), r["novas_agora"]), ([], 0))
        self.assertEqual({n["desde"] for n in r["novidades"]}, {self.AT1}, "o desde fica o da primeira vez (a versão, o modelo, a página)")
        self.assertEqual(r["visto_ate"], "2026-10-26")

    def test_a_de_antes_da_ultima_lida_nao_e_nova(self):
        """A que não estava, mas é de antes da mais recente que a pessoa já viu: não é novidade desde a última leitura."""
        r = server.news_mark(self.lida(), {"novidades": [
            {"tipo": "recall", "titulo": "Recall de carregadores", "data": "2026-09", "fonte": "https://c.exemplo/recall"},
            {"tipo": "lancamento", "titulo": "Capa nova à venda", "data": "2026-10-26", "fonte": "https://c.exemplo/capa"}]}, at=self.AT2)
        self.assertEqual((self.novas(r), r["novas_agora"]), ([], 0))
        self.assertEqual({n["desde"] for n in r["novidades"]}, {self.AT2}, "é a primeira vez que aparecem")

    def test_o_que_saiu_depois_da_ultima_lida_e_nova(self):
        r = server.news_mark(self.lida(), {"novidades": [
            {"tipo": "atualizacao", "titulo": "Firmware 4.3.0 do Som 720", "data": "2026-12-05", "fonte": "https://suporte.exemplo.com/fw"},
            {"tipo": "atualizacao", "titulo": "Firmware 4.2.0 do Som 720", "data": "2026-01-30", "fonte": "https://suporte.exemplo.com/fw"},
            {"tipo": "lancamento", "titulo": "Edição limitada em azul", "data": "2026-11", "fonte": "https://c.exemplo/azul"},
            {"tipo": "lancamento", "titulo": "Sem data", "data": "", "fonte": "https://c.exemplo/sem-data"}]}, at=self.AT2)
        self.assertEqual(self.novas(r), ["Firmware 4.3.0 do Som 720", "Edição limitada em azul", "Sem data"],
                         "outra versão na mesma página é outra novidade; depois da última lida e sem data, Nova")
        self.assertEqual(r["novas_agora"], 3)

    def test_so_o_site_nao_basta(self):
        """Duas novidades que citam só o site (sem o caminho) não são a mesma."""
        antes = abrir(server.news_mark(None, {"novidades": [{"tipo": "lancamento", "titulo": "Cor nova", "data": "", "fonte": "https://c.exemplo"}]}))
        r = server.news_mark(antes, {"novidades": [{"tipo": "dica", "titulo": "Modo noturno chega", "data": "", "fonte": "https://www.c.exemplo/"}]})
        self.assertEqual(self.novas(r), ["Modo noturno chega"])

    def test_o_mesmo_site_dia_e_tipo(self):
        antes = abrir(server.news_mark(None, {"novidades": [{"tipo": "recall", "titulo": "Chamado para troca", "data": "2026-11-03", "fonte": "https://c.exemplo/a"}]}))
        r = server.news_mark(antes, {"novidades": [{"tipo": "recall", "titulo": "Fabricante convoca donos", "data": "2026-11-03", "fonte": "https://c.exemplo/b"}]})
        self.assertEqual(self.novas(r), [])

    def test_o_visto_ate_fica_depois_de_apagar(self):
        """news_seen guarda até onde a pessoa leu; sem nenhuma lida, não há visto_ate."""
        self.assertEqual(server.news_visto_ate(server.news_mark(None, self.ANTES)), "")
        self.assertEqual(server.news_visto_ate({"visto_ate": "2026-03", "novidades": [{"data": "2026-01-02"}]}), "2026-03")
        self.assertEqual(server.news_visto_ate(None), "")
        self.assertEqual(server.news_dia("2026-03", True), (2026, 3, 31))
        self.assertIsNone(server.news_dia("março"))
        r = server.news_mark({"visto_ate": "2026-10-26", "novidades": []}, {"novidades": [
            {"tipo": "dica", "titulo": "Dica antiga", "data": "2026-10", "fonte": "https://c.exemplo/d"}]})
        self.assertEqual(self.novas(r), [], "as apagadas saíram, e o visto_ate de antes vale")

    def test_paginas(self):
        self.assertEqual(server.news_pagina("HTTPS://www.Exemplo.com/a/?x=1#y"), "exemplo.com/a")
        self.assertEqual(server.news_pagina(""), "")
        self.assertEqual(server.news_palavras("O Som 720 da Exemplo, v1.2", server.news_palavras("Exemplo Som")), {"720", "v1.2"})


class Aviso(UnitBase):
    def test_texto(self):
        with mock.patch.object(server.socket, "gethostname", return_value="a1b2c3d4-inventario"):
            n = server.news_notice(3)
            self.assertEqual(n["title"], "InventarIA · 🆕 Novidades", "o nome do app na frente, como em todos os apps da família")
            self.assertEqual(n["message"], "Novidades em 3 itens. Toque para abrir.")
            self.assertEqual(n["link"], "/app/a1b2c3d4_inventario/novidades", "abre o app em Novidades, no Home Assistant")
            self.assertEqual(server.news_notice(1)["message"], "Novidades em 1 item. Toque para abrir.")
            self.assertEqual(server.news_notice(2, test=True)["title"], "InventarIA · 🆕 Novidades (teste)")

    def test_o_caminho_do_atalho_no_celular(self):
        # o mesmo caminho do aviso é o do Atalho no celular (Opções); INV_HOST troca o nome da máquina nos testes
        with mock.patch.dict(server.os.environ, {"INV_HOST": "e5f6a7b8-inventario"}):
            self.assertEqual(server.ingress_path(), "/app/e5f6a7b8_inventario")
        with mock.patch.object(server.socket, "gethostname", return_value="meu-computador"):
            self.assertIsNone(server.ingress_path())

    def test_fora_do_home_assistant_sem_link(self):
        with mock.patch.object(server.socket, "gethostname", return_value="meu-computador"):
            self.assertIsNone(server.news_notice(2)["link"])

    def test_para_a_pessoa(self):
        ha = self.fake_ha()
        with mock.patch.object(server.socket, "gethostname", return_value="local-inventario"):
            self.assertEqual(server.send_news_notice(3, "person.ana"), 1)
        c = ha.calls("POST", "/core/api/services/notify/")
        self.assertEqual([x["path"] for x in c], ["/core/api/services/notify/mobile_app_celular_da_ana"], "no celular da Ana")
        b = c[0]["body"]
        self.assertEqual((b["title"], b["message"]), ("InventarIA · 🆕 Novidades", "Novidades em 3 itens. Toque para abrir."))
        self.assertEqual(b["data"]["notification_icon"], "mdi:tag-outline", "o ícone do app")
        self.assertEqual(b["data"]["url"], "/app/local_inventario/novidades", "no iPhone, tocar abre o app em Novidades")
        self.assertEqual(b["data"]["clickAction"], "/app/local_inventario/novidades", "no Android também")
        self.assertEqual(b["data"]["tag"], "inventaria-novidades", "um aviso novo troca o anterior, não empilha")

    def test_para_todos(self):
        ha = self.fake_ha()
        self.assertEqual(server.send_news_notice(2, "todos"), 2)
        self.assertEqual(sorted(x["path"].rsplit("/", 1)[1] for x in ha.calls("POST", "/core/api/services/notify/")),
                         ["mobile_app_celular_da_ana", "mobile_app_tablet_da_sala"])

    def test_nenhum_celular_recebe_da_erro(self):
        ha = self.fake_ha()
        ha.notify_status = 500
        with self.assertRaises(server.ApiError):
            server.send_news_notice(2, "todos")

    def test_o_escolhido_nas_opcoes(self):
        self.fake_ha()
        self.store.settings["news_notify"] = "person.carla"
        self.assertEqual(server.send_news_notice(2), 1)

    def test_sem_destino_recusa(self):
        self.fake_ha()
        for who in ("", "persistent", "mobile_app_celular_da_ana"):
            with self.assertRaises(server.ApiError) as e:
                server.send_news_notice(2, who)
            self.assertEqual((e.exception.status, e.exception.msg), (400, "Escolha quem avisar."))


class Sozinho(UnitBase):
    """Conferir sozinho a cada N dias, no horário (hora local do servidor), pela última conferência que terminou."""

    def setUp(self):
        super().setUp()
        self.store.settings.update(news_every=7, news_hora="10:00")

    def ultima(self, at, tentativa=None):
        d = server.news_read()
        d["ultima"] = {"at": at.isoformat() if at else None, "conferidos": 1} if at else None
        if tentativa:
            d["auto_tentativa"] = tentativa.isoformat()
        server.write_json_atomic(server.NEWS_FILE, d)

    def due(self, quando):
        return server.news_auto_due(quando.timestamp())

    def test_nunca_conferido_confere_hoje_no_horario(self):
        self.assertFalse(self.due(datetime(2026, 11, 4, 9, 59)), "antes do horário, espera")
        self.assertTrue(self.due(datetime(2026, 11, 4, 10, 0)), "no horário, confere")
        self.assertTrue(self.due(datetime(2026, 11, 4, 22, 0)), "e depois dele, no mesmo dia")

    def test_desligado_nao_confere(self):
        self.store.settings["news_every"] = 0
        self.assertFalse(self.due(datetime(2026, 11, 4, 12, 0)))

    def test_novidades_ou_ia_desligadas_nao_conferem(self):
        for key in ("news", "ai"):
            with self.subTest(key=key):
                self.store.settings[key] = False
                self.assertFalse(self.due(datetime(2026, 11, 4, 12, 0)))
                self.store.settings[key] = True

    def test_a_cada_n_dias_no_horario(self):
        self.ultima(datetime(2026, 11, 4, 10, 3))  # a última terminou às 10h03 de 4/11
        self.assertFalse(self.due(datetime(2026, 11, 7, 12, 0)), "3 dias depois: espera")
        self.assertFalse(self.due(datetime(2026, 11, 11, 9, 59)), "no 7º dia, antes do horário: espera")
        self.assertTrue(self.due(datetime(2026, 11, 11, 10, 0)), "no 7º dia, no horário: confere (não escorrega os 3 minutos)")
        self.store.settings.update(news_every=15, news_hora="21:30")
        self.assertFalse(self.due(datetime(2026, 11, 19, 21, 29)), "a cada 15 dias, às 21h30: um minuto antes, espera")
        self.assertTrue(self.due(datetime(2026, 11, 19, 21, 30)), "no 15º dia, às 21h30: confere")
        self.store.settings.update(news_every=1, news_hora="10:00")
        self.assertFalse(self.due(datetime(2026, 11, 5, 9, 59)), "todo dia: antes do horário, espera")
        self.assertTrue(self.due(datetime(2026, 11, 5, 10, 0)), "todo dia: no dia seguinte, no horário, confere")

    def test_horario_ruim_vale_o_padrao(self):
        for v in ("25:00", "9h", "", None, 930):
            with self.subTest(v=v):
                self.store.settings["news_hora"] = v
                self.assertEqual(server.news_hora(), "10:00")

    def test_depois_de_uma_tentativa_espera_6_horas(self):
        self.ultima(datetime(2026, 11, 1, 8, 0), tentativa=datetime(2026, 11, 11, 10, 0))
        self.assertFalse(self.due(datetime(2026, 11, 11, 12, 0)))
        self.assertTrue(self.due(datetime(2026, 11, 11, 16, 1)))


class QuemRecebe(UnitBase):
    """Avisar no celular e Quem recebe (as pessoas da casa, uma ou várias); quem vinha do jeito antigo (news_notify)
    continua recebendo."""

    def test_de_inicio_desligado_e_ninguem(self):
        self.assertEqual((server.news_aviso(), server.news_para(), server.news_para_salvo()), (False, [], []))

    def test_escolhidas(self):
        self.store.settings.update(news_aviso=True, news_para=["person.ana", "person.beto", "person.ana", "x", 3, "person.Ana"])
        self.assertEqual(server.news_para(), ["person.ana", "person.beto"], "só pessoas, sem repetir")
        self.assertEqual(server.news_para_salvo(), ["person.ana", "person.beto"])
        self.assertTrue(server.news_aviso())

    def test_do_jeito_antigo(self):
        self.store.settings["news_notify"] = "person.carla"
        self.assertEqual((server.news_aviso(), server.news_para(), server.news_para_salvo()), (True, ["person.carla"], ["person.carla"]))
        self.fake_ha()
        self.store.settings["news_notify"] = "todos"
        self.assertEqual(server.news_para_salvo(), ["todos"], "a tela marca todas as pessoas com celular")
        self.assertEqual(server.news_para(), ["person.ana", "person.beto", "person.carla"], "todas as pessoas da casa")
        self.store.settings["news_aviso"] = False
        self.assertFalse(server.news_aviso(), "desligado vale sobre o jeito antigo")

    def test_avisa_os_celulares_de_quem_recebe(self):
        self.fake_ha()
        self.store.settings.update(news_aviso=True, news_para=["person.ana", "person.beto", "person.carla"])
        self.assertEqual(server.send_news_notice(2), 2, "Ana e Carla têm celular; Beto, não (fica de fora)")
        self.store.settings["news_para"] = ["person.beto"]
        with self.assertRaises(server.ApiError) as e:
            server.send_news_notice(2)
        self.assertEqual(e.exception.msg, "Ninguém escolhido tem celular ligado no Home Assistant (Configurações › Pessoas).")
        self.store.settings["news_para"] = []
        with self.assertRaises(server.ApiError) as e:
            server.send_news_notice(2)
        self.assertEqual(e.exception.msg, "Escolha quem avisar.")


if __name__ == "__main__":
    unittest.main()
