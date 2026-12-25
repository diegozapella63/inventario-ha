"""1.224.0 (IN-R01), com o servidor de verdade e o Home Assistant de mentira: o laço que avisa a garantia que vence, a mesma nunca
duas vezes, também depois de reiniciar o app, e o Testar no meu celular. Dados inventados."""
import json
import time
import unittest

from _boot import AppServer, FakeHA

FONE = "mobile_app_celular_da_ana"  # o celular ligado à Ana no Home Assistant de mentira
NOTIFY = "/core/api/services/notify/"


class Garantia(unittest.TestCase):
    def setUp(self):
        self.ha = FakeHA()
        self.addCleanup(self.ha.stop)
        self.app = AppServer(ha=self.ha, env={"INV_NEWS_TICK": "1"})
        self.addCleanup(lambda: self.app.stop())

    def avisos(self):
        return self.ha.calls("POST", NOTIFY)

    def esperar(self, cond, timeout=30):
        fim = time.time() + timeout
        while time.time() < fim:
            if cond():
                return True
            time.sleep(0.2)
        return False

    def conferido(self):
        try:
            with open(self.app.path("data", "garantias.json"), encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return {}

    def test_avisa_uma_vez_tambem_depois_de_reiniciar(self):
        for iid, dia in (("sal-001", "2026-12-04"), ("coz-001", "2026-11-20"), ("sal-002", "2026-12-05")):  # hoje: 04/11/2026
            self.app.ok("PUT", f"api/items/{iid}", {"warranty": dia})
        time.sleep(2.5)
        self.assertEqual(self.avisos(), [], "a chave vem desligada")
        self.app.ok("PUT", "api/settings", {"garantia_hora": "00:00", "garantia_para": ["person.ana"], "garantia_aviso": True})
        self.assertTrue(self.esperar(self.avisos), "avisou sozinho")
        nomes = {i["id"]: i["name"] for i in self.app.data()["items"]}
        c = self.avisos()[0]
        self.assertEqual((c["path"], c["body"]["title"], c["body"]["message"]),
                         ("/core/api/services/notify/" + FONE, "InventarIA · 📅 Garantia",
                          f"2 garantias acabam logo: {nomes['coz-001']} em 20/11/2026 e {nomes['sal-001']} em 04/12/2026."))
        self.assertTrue(self.esperar(lambda: self.conferido().get("dia")))
        self.assertEqual(self.conferido(), {"dia": "2026-11-04", "avisadas": {"coz-001": "2026-11-20", "sal-001": "2026-12-04"}})
        # o app reiniciado no dia seguinte: só a que entrou agora
        root, porta = self.app.root, self.app.port
        self.app.stop(clean=False)
        self.app = AppServer(ha=self.ha, env={"INV_NEWS_TICK": "1", "INV_HOJE": "2026-11-05"}, root=root, port=porta)
        self.assertTrue(self.esperar(lambda: len(self.avisos()) == 2))
        self.assertEqual(self.avisos()[1]["body"]["message"], f"{nomes['sal-002']}: a garantia acaba em 05/12/2026.")
        time.sleep(2.5)
        self.assertEqual(len(self.avisos()), 2, "e nenhuma outra vez")

    def test_testar_no_meu_celular(self):
        out = self.app.ok("POST", "api/garantias/notify-test", {"who": "eu"}, headers={"X-Remote-User-Id": "u-ana"})
        self.assertEqual(out, {"ok": True, "sent": 1})
        c = self.avisos()
        self.assertEqual([(x["path"], x["body"]["title"], x["body"]["message"]) for x in c],
                         [(NOTIFY + FONE, "InventarIA · 📅 Garantia (teste)", "Geladeira de exemplo: a garantia acaba em 04/12/2026.")])
        st, _, out = self.app.request("POST", "api/garantias/notify-test", {"who": "eu"}, headers={"X-Remote-User-Id": "u-beto"})
        self.assertEqual((st, out["error"]), (400, "Sem celular ligado a Beto no Home Assistant (Configurações › Pessoas)."))


if __name__ == "__main__":
    unittest.main()
