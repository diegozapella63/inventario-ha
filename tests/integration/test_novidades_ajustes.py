"""Ajustes das novidades pelo HTTP: ligar e desligar (as rotas recusam), de quanto em quanto tempo conferir sozinho, quem
avisar (as pessoas do Home Assistant, nunca um aparelho), Testar no meu celular (o de quem está na tela, pelo
X-Remote-User-Id do Ingress) e a conferência sozinha que avisa quando acha novidade."""
import json
import os
import tempfile
import time
import unittest

from _boot import AppServer, FakeHA

DESLIGADAS = "As novidades estão desligadas. Para usar, ligue em Mais › Configurações › Opções."
PHONE = "mobile_app_celular_da_ana"  # o celular ligado à Ana no Home Assistant de mentira
ANA = "person.ana"


class Ajustes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ha = FakeHA()
        cls.app = AppServer(mock_ai=True, ha=cls.ha)

    @classmethod
    def tearDownClass(cls):
        cls.app.stop()
        cls.ha.stop()

    def tearDown(self):
        self.app.ok("PUT", "api/settings", {"news": True, "news_every": 0, "news_notify": ""})

    def erro(self, method, path, body, status, msg):
        st, _, out = self.app.request(method, path, body)
        self.assertEqual((st, out.get("error") if isinstance(out, dict) else out), (status, msg), (method, path, body))

    def test_de_inicio(self):
        s = self.app.data()["settings"]
        self.assertEqual((s["news"], s["news_every"], s["news_notify"]), (True, 0, ""), "ligadas, sem conferir sozinho e sem aviso")

    def test_desligadas_as_rotas_recusam(self):
        self.app.ok("PUT", "api/settings", {"news": False})
        self.assertIs(self.app.data()["settings"]["news"], False)
        self.erro("GET", "api/news", None, 409, DESLIGADAS)
        self.erro("POST", "api/news", {"item": "sal-007"}, 409, DESLIGADAS)
        self.erro("POST", "api/news/all", {}, 409, DESLIGADAS)
        self.app.ok("PUT", "api/settings", {"news": True})
        self.assertIn("itens", self.app.ok("GET", "api/news"), "ligadas de novo: voltam")

    def test_intervalo(self):
        for v in (7, 15, 30, 10, 1, 365, 0):  # 1.215.0: também o Outro da tela, qualquer número de 1 a 365
            self.assertEqual(self.app.ok("PUT", "api/settings", {"news_every": v})["news_every"], v)
        for v in (366, -1, 2.5, "7", True, None):
            with self.subTest(v=v):
                self.erro("PUT", "api/settings", {"news_every": v}, 400, "Escolha de 1 a 365 dias.")
        self.assertEqual(self.app.data()["settings"]["news_every"], 0, "o pedido ruim não muda nada")

    def test_quem_avisar(self):
        for v in ("todos", ANA, ""):
            self.assertEqual(self.app.ok("PUT", "api/settings", {"news_notify": v})["news_notify"], v)
        for v in ("persistent", PHONE, "person.Ana", "light.sala", "person.../x"):
            with self.subTest(v=v):
                self.erro("PUT", "api/settings", {"news_notify": v}, 400, "Escolha quem avisar.")
        self.erro("PUT", "api/settings", {"news": "sim"}, 400, "Use verdadeiro ou falso nesta opção.")

    def test_horario_aviso_e_quem_recebe(self):
        out = self.app.ok("PUT", "api/settings", {"news_hora": "21:30", "news_aviso": True, "news_para": [ANA, "person.beto", ANA]})
        self.assertEqual((out["news_hora"], out["news_aviso"], out["news_para"]), ("21:30", True, [ANA, "person.beto"]), "sem repetir")
        s = self.app.data()["settings"]
        self.assertEqual((s["news_hora"], s["news_aviso"], s["news_para"]), ("21:30", True, [ANA, "person.beto"]))
        for v in ("9:30", "24:00", "21h30", "", None, 930):
            with self.subTest(v=v):
                self.erro("PUT", "api/settings", {"news_hora": v}, 400, "Escolha o horário (como 09:30).")
        for v in ("person.ana", [PHONE], ["todos"], [3], None):
            with self.subTest(v=v):
                self.erro("PUT", "api/settings", {"news_para": v}, 400, "Escolha quem recebe entre as pessoas da casa.")
        self.erro("PUT", "api/settings", {"news_aviso": "sim"}, 400, "Use verdadeiro ou falso nesta opção.")
        self.app.ok("PUT", "api/settings", {"news_hora": "10:00", "news_aviso": False, "news_para": []})

    def test_pessoas(self):
        self.assertEqual(self.app.ok("GET", "api/news/people")["people"],
                         [{"id": ANA, "name": "Ana", "phone": True, "eu": False}, {"id": "person.beto", "name": "Beto", "phone": False, "eu": False},
                          {"id": "person.carla", "name": "Carla", "phone": True, "eu": False}], "as pessoas, e quem tem celular")
        eu = self.app.ok("GET", "api/news/people", headers={"X-Remote-User-Id": "u-beto"})["people"]
        self.assertEqual([p["id"] for p in eu if p["eu"]], ["person.beto"], "quem está na tela, pelo user_id da pessoa")

    def test_pessoas_com_a_cor_da_cronologia(self):
        """1.210.0: a cor de cada pessoa vem do `pessoas` do integracao.json da CronologIA, achada pelo nome (o inteiro ou,
        senão, o primeiro nome que só uma tem); sem achar, sem cor."""
        pasta = tempfile.mkdtemp()
        arq = os.path.join(pasta, "integracao.json")
        with open(arq, "w", encoding="utf-8") as f:
            json.dump({"app": "cronologia", "pessoas": [{"nome": "Ana Souza", "pet": False, "cor": "rosa"}, {"nome": "BETO", "pet": False, "cor": "azul"},
                                                        {"nome": "Rex", "pet": True, "cor": "ouro"}]}, f)
        ha = FakeHA()
        app = AppServer(mock_ai=True, ha=ha, env={"INV_CRONOLOGIA": arq})
        try:
            cores = {p["id"]: p.get("cor") for p in app.ok("GET", "api/news/people")["people"]}
        finally:
            app.stop()
            ha.stop()
            os.unlink(arq)
            os.rmdir(pasta)
        self.assertEqual(cores, {ANA: "rosa", "person.beto": "azul", "person.carla": None})

    def test_testar_no_meu_celular(self):
        n = len(self.ha.calls("POST", f"/core/api/services/notify/{PHONE}"))
        self.assertEqual(self.app.ok("POST", "api/news/notify-test", {"who": "eu"}, headers={"X-Remote-User-Id": "u-ana"}), {"ok": True, "sent": 1})
        self.assertEqual(len(self.ha.calls("POST", f"/core/api/services/notify/{PHONE}")), n + 1, "no celular de quem está na tela (Ana)")
        st, _, out = self.app.request("POST", "api/news/notify-test", {"who": "eu"}, headers={"X-Remote-User-Id": "u-beto"})
        self.assertEqual((st, out["error"]), (400, "Sem celular ligado a Beto no Home Assistant (Configurações › Pessoas)."))
        for h in ({"X-Remote-User-Id": "u-ninguem"}, {}):
            st, _, out = self.app.request("POST", "api/news/notify-test", {"who": "eu"}, headers=h)
            self.assertEqual((st, out["error"]), (400, "Sua conta não está ligada a uma pessoa no Home Assistant (Configurações › Pessoas)."))

    def test_testar_o_aviso(self):
        n = len(self.ha.calls("POST", "/core/api/services/notify/"))
        self.assertEqual(self.app.ok("POST", "api/news/notify-test", {"who": ANA}), {"ok": True, "sent": 1})
        c = self.ha.calls("POST", "/core/api/services/notify/")
        self.assertEqual(len(c), n + 1)
        self.assertEqual(c[-1]["path"], f"/core/api/services/notify/{PHONE}", "no celular da Ana")
        self.assertEqual((c[-1]["body"]["title"], c[-1]["body"]["message"]), ("InventarIA · 🆕 Novidades (teste)", "Novidades em 2 itens. Toque para abrir."))
        self.assertEqual(self.app.ok("POST", "api/news/notify-test", {"who": "todos"})["sent"], 2, "Todos: o celular de cada pessoa")

    def test_testar_sem_destino_recusa(self):
        self.erro("POST", "api/news/notify-test", {}, 400, "Escolha quem avisar.")
        self.erro("POST", "api/news/notify-test", {"who": PHONE}, 400, "Escolha quem avisar.")
        self.erro("POST", "api/news/notify-test", {"who": "person.beto"}, 400, "Sem celular ligado a Beto no Home Assistant (Configurações › Pessoas).")

    def test_testar_com_o_escolhido(self):
        self.app.ok("PUT", "api/settings", {"news_notify": ANA})
        n = len(self.ha.calls("POST", f"/core/api/services/notify/{PHONE}"))
        self.app.ok("POST", "api/news/notify-test", {})
        self.assertEqual(len(self.ha.calls("POST", f"/core/api/services/notify/{PHONE}")), n + 1)

    def test_home_assistant_recusa(self):
        self.ha.notify_status = 500
        try:
            st, _, out = self.app.request("POST", "api/news/notify-test", {"who": ANA})
            self.assertEqual(st, 502)
            self.assertEqual("O Home Assistant recusou o pedido. Tente de novo.", out["error"])
        finally:
            self.ha.notify_status = 200


class Sozinho(unittest.TestCase):
    """INV_NEWS_TICK=1: o servidor olha a cada segundo se está na hora de conferir sozinho."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.mock = os.path.join(cls.tmp.name, "novidades.json")
        with open(cls.mock, "w", encoding="utf-8") as f:
            json.dump({"produto": "Aparelho", "novidades": [{"tipo": "atualizacao", "titulo": "Atualização 3.0", "data": "2026-10-20",
                                                             "fonte": "https://fab.exemplo/notas"}]}, f)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def subir(self, **settings):
        ha = FakeHA()
        self.addCleanup(ha.stop)
        app = AppServer(mock_ai=True, ha=ha, env={"INV_NEWS_TICK": "1", "INV_MOCK_NEWS": self.mock})
        self.addCleanup(app.stop)
        app.ok("PUT", "api/settings", settings)
        return app, ha

    def esperar(self, cond, timeout=40):
        fim = time.time() + timeout
        while time.time() < fim:
            if cond():
                return True
            time.sleep(0.3)
        return False

    def test_confere_e_avisa_uma_vez(self):
        app, ha = self.subir(news_every=7, news_hora="00:00", news_aviso=True, news_para=[ANA])
        self.assertTrue(self.esperar(lambda: ha.calls("POST", "/core/api/services/notify/")), "conferiu sozinho e avisou")
        c = ha.calls("POST", "/core/api/services/notify/")
        ultima = app.ok("GET", "api/news")["ultima"]
        self.assertGreater(ultima["novos"], 0)
        self.assertEqual(c[0]["path"], f"/core/api/services/notify/{PHONE}")
        n = ultima["novos"]
        self.assertEqual(c[0]["body"]["message"], f"Novidades em {n} {'item' if n == 1 else 'itens'}. Toque para abrir.")
        self.assertEqual(c[0]["body"]["title"], "InventarIA · 🆕 Novidades")
        time.sleep(3)
        self.assertEqual(len(ha.calls("POST", "/core/api/services/notify/")), 1, "na mesma semana, não confere de novo")

    def test_do_jeito_antigo_continua_avisando(self):
        app, ha = self.subir(news_every=7, news_hora="00:00", news_notify=ANA)
        self.assertTrue(self.esperar(lambda: ha.calls("POST", "/core/api/services/notify/")), "quem escolheu a Ana antes da 1.43 continua avisado")
        self.assertEqual((app.data()["settings"]["news_aviso"], app.data()["settings"]["news_para"]), (True, [ANA]))

    def test_sem_aviso_confere_calado(self):
        app, ha = self.subir(news_every=7, news_hora="00:00", news_para=[ANA])
        self.assertTrue(self.esperar(lambda: (app.ok("GET", "api/news")["ultima"] or {}).get("conferidos")), "conferiu sozinho")
        self.assertEqual(ha.calls("POST", "/core/api/services/notify/"), [], "sem aviso escolhido, não avisa")

    def test_sem_intervalo_nao_confere(self):
        app, ha = self.subir(news_hora="00:00", news_aviso=True, news_para=[ANA])
        time.sleep(3)
        self.assertIsNone(app.ok("GET", "api/news")["ultima"], "Conferir sozinho: Não")
        self.assertEqual(app.ok("GET", "api/ai/usage")["today"]["calls"], 0, "e não chama a IA")


if __name__ == "__main__":
    unittest.main()
