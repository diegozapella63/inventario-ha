"""1.215.0, pelo HTTP: o que pede ação no Agora (o dono: «vamos entender aquele numero que aparece no agora em vermelho por: tudo que
eu preciso tomar alguma ação.»): as notas fiscais lidas e não lançadas e as novidades que ninguém leu vão no que a tela pede ao
abrir (api/data) e no que ela confere a cada 30 segundos (api/rev), e saem quando a pessoa lança, dispensa ou lê. Dados inventados."""
import json
import os
import tempfile
import time
import unittest

from _boot import ServerCase

CHAVE = "42261212345678000190650020000123451000123456"
XML = f"""<?xml version="1.0" encoding="UTF-8"?>
<nfeProc xmlns="http://www.portalfiscal.inf.br/nfe" versao="4.00">
  <NFe><infNFe Id="NFe{CHAVE}" versao="4.00">
    <ide><nNF>12345</nNF><serie>2</serie><dhEmi>2026-12-16T10:15:00-03:00</dhEmi></ide>
    <emit><CNPJ>12345678000190</CNPJ><xNome>MERCADO EXEMPLO LTDA</xNome></emit>
    <det nItem="1"><prod><cProd>10</cProd><cEAN>SEM GTIN</cEAN><xProd>CAFE TORRADO 500G</xProd><uCom>UN</uCom><qCom>2</qCom><vUnCom>24.50</vUnCom><vProd>49.00</vProd></prod></det>
    <det nItem="2"><prod><cProd>20</cProd><cEAN>SEM GTIN</cEAN><xProd>JARRA DE VIDRO 1L</xProd><uCom>UN</uCom><qCom>1</qCom><vUnCom>32.90</vUnCom><vProd>32.90</vProd></prod></det>
    <total><ICMSTot><vNF>81.90</vNF></ICMSTot></total>
  </infNFe></NFe>
</nfeProc>"""


class PedeAcao(ServerCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.mock = os.path.join(cls.tmp.name, "novidades.json")
        with open(cls.mock, "w", encoding="utf-8") as f:
            json.dump({"produto": "TV de teste", "novidades": [
                {"tipo": "recall", "titulo": "Recall da fonte", "resumo": "Lote com defeito.", "data": "2026-08", "fonte": "https://fab.exemplo/recall"},
                {"tipo": "sucessor", "titulo": "Modelo 2027", "data": "2026-10-20", "fonte": "https://fab.exemplo/novo"}]}, f)
        cls.server_kw = {"mock_ai": True, "env": {"INV_MOCK_NEWS": cls.mock}}
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls.tmp.cleanup()

    def pendentes(self, chave):
        """O que a tela recebe ao abrir e a cada 30 segundos: tem de ser o mesmo."""
        a, b = self.app.data()[chave], self.app.ok("GET", "api/rev")[chave]
        self.assertEqual(a, b)
        return a

    def test_a_nota_fica_ate_lancar_ou_dispensar(self):
        self.assertEqual(self.pendentes("notas"), [])
        r = self.app.ok("POST", "api/nfce/ler", {"conteudo": XML})
        n = {"chave": CHAVE, "emitente": "Mercado Exemplo Ltda", "data": "16/12/2026", "total": 81.9, "qtd_itens": 2}
        lida = self.pendentes("notas")
        self.assertEqual([{k: x[k] for k in n} for x in lida], [n])
        self.assertEqual(r["pendentes"], lida, "e na resposta da leitura")
        # o X e o Desfazer
        self.assertEqual(self.app.ok("POST", "api/nfce/dispensar", {"chave": CHAVE})["pendentes"], [])
        self.assertEqual(self.pendentes("notas"), [])
        self.app.ok("POST", "api/nfce/dispensar", {"chave": CHAVE, "dispensada": False})
        self.assertEqual(self.pendentes("notas"), lida)
        # lançar: a nota sai, os itens entram
        antes = len(self.app.data()["items"])
        out = self.app.ok("POST", "api/nfce/salvar", {"chave": CHAVE, "emitente": n["emitente"], "data": n["data"], "modelo": "65", "room": "sala",
                                                      "itens": [{"nome": "Jarra de vidro 1 L", "destino": "item", "valor": 32.9}]})
        self.assertEqual((out["ok"], self.pendentes("notas"), len(self.app.data()["items"])), (True, [], antes + 1))
        # o gasto que não entrou: só de uma nota guardada que ainda não o tem
        st, _, erro = self.app.post("api/nfce/gasto", {"chave": "0" * 44})
        self.assertEqual((st, erro["error"]), (404, "Esta nota não está mais guardada. Leia de novo."))

    def test_a_novidade_fica_ate_ler(self):
        self.app.ok("PUT", "api/settings", {"ai": True, "news": True})
        self.assertEqual(self.pendentes("novas"), [])
        jid = self.app.ok("POST", "api/news", {"item": "sal-007"})["id"]
        fim = time.time() + 8
        while self.app.ok("GET", f"api/news/{jid}")["stage"] == "busy" and time.time() < fim:
            time.sleep(0.15)
        linha = self.pendentes("novas")
        self.assertEqual([(x["tipo"], x["titulo"], x.get("recall")) for x in linha], [("item", "Recall da fonte", True)], "uma linha por equipamento, com o recall antes")
        self.assertIn("sal-007", linha[0]["itens"])
        self.assertEqual(self.app.ok("GET", "api/news")["novas"], linha, "e na tela Pesquisas da IA")
        self.app.ok("PUT", "api/settings", {"news": False})
        self.assertEqual(self.pendentes("novas"), [], "com as Novidades desligadas, nada")
        self.app.ok("PUT", "api/settings", {"news": True})
        self.app.ok("POST", "api/news/visto", {"item": linha[0]["id"]})
        self.assertEqual(self.pendentes("novas"), [])


if __name__ == "__main__":
    unittest.main()
