"""1.196.0: Cupom fiscal (NFC-e / NF-e) no InventarIA com identificação gratuita por EAN (Open Food/Beauty Facts) e IA."""
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

APP = os.path.join(os.path.dirname(__file__), "..", "..", "inventario", "app")
if APP not in sys.path:
    sys.path.insert(0, APP)

import nfce  # noqa: E402


XML_COM_EAN = """<?xml version="1.0" encoding="UTF-8"?>
<nfeProc xmlns="http://www.portalfiscal.inf.br/nfe" versao="4.00">
  <NFe><infNFe Id="NFe42261212345678000190650020000123451000123456" versao="4.00">
    <ide><nNF>12345</nNF><serie>2</serie><dhEmi>2026-12-16T10:15:00-03:00</dhEmi></ide>
    <emit><CNPJ>12345678000190</CNPJ><xNome>MERCADO EXEMPLO LTDA</xNome></emit>
    <det nItem="1"><prod><cProd>10</cProd><cEAN>7891000100103</cEAN><xProd>CAFE TORRADO 500G</xProd><uCom>UN</uCom><qCom>2</qCom><vUnCom>24.50</vUnCom><vProd>49.00</vProd></prod></det>
    <det nItem="2"><prod><cProd>20</cProd><cEAN>SEM GTIN</cEAN><xProd>JARRA DE VIDRO 1L</xProd><uCom>UN</uCom><qCom>1</qCom><vUnCom>32.90</vUnCom><vProd>32.90</vProd></prod></det>
    <total><ICMSTot><vNF>81.90</vNF></ICMSTot></total>
    <pag><detPag><tPag>03</tPag><vPag>81.90</vPag><card><tBand>02</tBand></card></detPag></pag>
  </infNFe></NFe>
</nfeProc>"""


class _RespFalsa(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


class TestNfceEan(unittest.TestCase):
    def test_ean_valido_gs1(self):
        self.assertEqual(nfce.ean_valido("7891000100103"), "7891000100103")  # EAN-13 válido
        self.assertEqual(nfce.ean_valido("07891000100103"), "7891000100103")  # GTIN-14 com 0 à esquerda -> EAN-13
        self.assertEqual(nfce.ean_valido("00011210115606"), "0011210115606")  # GTIN-14 UPC -> EAN-13
        self.assertEqual(nfce.ean_valido("7891000100104"), "")  # dígito verificador errado
        self.assertEqual(nfce.ean_valido("0000000000000"), "")
        self.assertEqual(nfce.ean_valido("9600710"), "")  # código interno de 7 dígitos (não é EAN)

    def test_nfce_detalhada_sc_modelo_65_com_gtin14_e_destinatario(self):
        html_sc = """<!DOCTYPE html><html><head><link id="favicon" href="x"></link></head><body>
        <div id="aba_nft_0"><div id="NFe">
          <fieldset><legend>Dados da Nota</legend><table class="box"><tr>
            <td><label>Modelo</label><span>65</span></td>
            <td><label>Série</label><span>25</span></td>
            <td><label>Número</label><span>56520</span></td>
            <td><label>Data de Emissão</label><span>13/12/2026 09:30:23-03:00</span></td>
            <td><label>Valor\xa0Total\xa0da\xa0Nota\xa0Fiscal\xa0</label><span>72,900</span></td>
          </tr></table></fieldset>
          <fieldset><legend>Emitente</legend><table class="box"><tr>
            <td><label>CNPJ</label><span>12.345.678/0001-90</span></td>
            <td><label>Nome / Razão Social</label><span>SUPERMERCADO CENTRAL LTDA</span></td>
          </tr></table></fieldset>
          <fieldset><legend>Destinatário</legend><table class="box"><tr>
            <td><label>CPF</label><span>000.000.000-00</span></td>
            <td><label>Nome / Razão Social</label><span>CARLOS CLIENTE</span></td>
          </tr></table></fieldset>
          <fieldset><table class="box"><tr><td><span>242261<input type="hidden" id="nProt" value="1"></span></td></tr></table></fieldset>
        </div></div>
        <div id="aba_nft_3"><div id="Prod">
          <table class="toggle box"><tr>
            <td class="fixo-prod-serv-descricao"><span>BISC.RECH.CHOC</span></td>
            <td class="fixo-prod-serv-qtd"><span>1,0000</span></td>
            <td class="fixo-prod-serv-uc"><span>UN</span></td>
            <td class="fixo-prod-serv-vb"><span>4,580</span></td>
          </tr></table>
          <table class="toggable box"><tr><td>
            <table class="box"><tr><td><label>Código do Produto</label><span>1731610</span></td><td><label>Código NCM</label><span>19053100</span></td></tr></table><br>
            <table class="box"><tr>
              <td><label>Código EAN Comercial</label><span>07891000100103</span></td>
              <td><label>Valor unitário de comercialização</label><span>4,5800000000</span></td>
            </tr></table>
          </td></tr></table>
          <table class="toggle box"><tr>
            <td class="fixo-prod-serv-descricao"><span>ABOBRINHA ITAL</span></td>
            <td class="fixo-prod-serv-qtd"><span>1,2000</span></td>
            <td class="fixo-prod-serv-uc"><span>KG</span></td>
            <td class="fixo-prod-serv-vb"><span>8,400</span></td>
          </tr></table>
          <table class="toggable box"><tr><td>
            <table class="box"><tr><td><label>Código do Produto</label><span>53384</span></td><td><label>Código\xa0NCM</label><span>0709.93.00</span></td></tr></table><br>
            <table class="box"><tr>
              <td><label>Código EAN Comercial</label><span>SEM GTIN</span></td>
              <td><label>Valor unitário de comercialização</label><span>7,0000000000</span></td>
            </tr></table>
          </td></tr></table>
          <table class="toggle box"><tr>
            <td class="fixo-prod-serv-descricao"><span>JARRA DE VIDRO 1L</span></td>
            <td class="fixo-prod-serv-qtd"><span>1,0000</span></td>
            <td class="fixo-prod-serv-uc"><span>UN</span></td>
            <td class="fixo-prod-serv-vb"><span>59,920</span></td>
          </tr></table>
          <table class="toggable box"><tr><td>
            <table class="box"><tr><td><label>Código do Produto</label><span>99001</span></td></tr></table><br>
            <table class="box"><tr>
              <td><label>Código EAN Comercial</label><span>SEM GTIN</span></td>
              <td><label>Valor unitário de comercialização</label><span>59,9200000000</span></td>
            </tr></table>
          </td></tr></table>
        </div></div></body></html>"""
        nota = nfce.parse_conteudo(html_sc, url="https://sat.sef.sc.gov.br/tax.NET/Sat.NFe.Web/Consultas/Nfe_DetalheCert.aspx?rq=abc")
        self.assertEqual(nota["modelo"], "65")
        self.assertEqual(nota["emitente"], "Supermercado Central Ltda")  # não pega o Destinatário
        self.assertEqual(nota["cnpj"], "12.345.678/0001-90")
        self.assertEqual(nota["data"], "13/12/2026")
        self.assertEqual(nota["numero"], "56520")
        self.assertEqual(nota["serie"], "25")
        self.assertEqual(nota["total"], 72.90)
        self.assertEqual(len(nota["itens"]), 3)
        bisc, abob, jarra = nota["itens"]
        self.assertEqual((bisc["ean"], bisc["destino"], bisc["preco_unit"]), ("7891000100103", "consumivel", 4.58))
        self.assertEqual((abob["ean"], abob["destino"], abob["qtd"], abob["un"]), ("", "consumivel", 1.2, "KG"))
        self.assertEqual((jarra["ean"], jarra["destino"]), ("", "item"))
        # 1.223.0: a página completa traz o NCM de cada produto (sem ele, o item fica sem), e o Nunca controlar o usa
        self.assertEqual([i.get("ncm") for i in nota["itens"]], ["19053100", "07099300", None])
        self.assertEqual(nfce.marcar_ignorados(nota["itens"], ["07099300"]), 1)
        self.assertEqual([i.get("ignorado") for i in nota["itens"]], [None, "07099300", None])

    def test_nfe_modelo_55_chave_e_html_portal_nacional(self):
        chave_nfe = "42261212345678000190550010000456781000456789"
        alvo = nfce.normalizar_destino(chave_nfe)
        self.assertEqual(alvo["modelo"], "55")
        self.assertEqual(alvo["chave"], chave_nfe)
        self.assertIn("nfe.fazenda.gov.br", alvo["url"])

        html_nfe = """<html><body>
        <div id="NFe"><label>Chave de Acesso</label><span>4226 1212 3456 7800 0190 5500 1000 0456 7810 0045 6789</span>
        <label>Data de Emissão</label><span>15/12/2026 14:20:00-03:00</span>
        <label>Valor Total da NF-e</label><span>1.589,90</span></div>
        <div id="Emitente"><label>Nome / Razão Social</label><span>LOJA ELETRONICOS EXEMPLO LTDA</span>
        <label>CNPJ</label><span>12.345.678/0001-90</span></div>
        <div id="Prod">
          <table class="toggle box"><tr>
            <td class="fixo-prod-serv-descricao">MONITOR LED 27 POLEGADAS</td>
            <td class="fixo-prod-serv-qtd">1,0000</td>
            <td class="fixo-prod-serv-uc">UN</td>
            <td class="fixo-prod-serv-vb">1.499,90</td>
          </tr></table>
          <table class="toggable box"><tr>
            <td><label>Código do Produto</label><span>MON-27</span></td>
            <td><label>Código NCM</label><span>85285220</span></td>
            <td><label>Código EAN Comercial</label><span>7891000100103</span></td>
            <td><label>Valor unitário de comercialização</label><span>1.499,90</span></td>
          </tr></table>
          <table class="toggle box"><tr>
            <td class="fixo-prod-serv-descricao">CAFE EM GRAOS 1KG</td>
            <td class="fixo-prod-serv-qtd">1,0000</td>
            <td class="fixo-prod-serv-uc">UN</td>
            <td class="fixo-prod-serv-vb">90,00</td>
          </tr></table>
          <table class="toggable box"><tr>
            <td><label>Código do Produto</label><span>CAF-1</span></td>
            <td><label>Código EAN Comercial</label><span>SEM GTIN</span></td>
          </tr></table>
        </div></body></html>"""
        nota = nfce.parse_conteudo(html_nfe, url=alvo["url"])
        self.assertEqual(nota["modelo"], "55")
        self.assertEqual(nota["emitente"], "Loja Eletronicos Exemplo Ltda")
        self.assertEqual(nota["total"], 1589.90)
        self.assertEqual(len(nota["itens"]), 2)
        self.assertEqual(nota["itens"][0]["destino"], "item")
        self.assertEqual(nota["itens"][0]["ean"], "7891000100103")
        self.assertEqual(nota["itens"][1]["destino"], "consumivel")
        self.assertEqual([i.get("ncm") for i in nota["itens"]], ["85285220", None])  # 1.223.0

    def test_enriquecer_por_ean_com_cache(self):
        chamadas = []

        def abrir_fake(req, timeout=4):
            chamadas.append(req.full_url)
            return _RespFalsa(json.dumps({
                "status": "success",
                "product": {
                    "product_type": "food",
                    "product_name_pt": "Café Torrado e Moído Tradicional",
                    "brands": "Marca Exemplo",
                    "quantity": "500 g",
                    "categories_tags": ["en:coffees"],
                },
            }).encode("utf-8"))

        with tempfile.TemporaryDirectory() as tmp:
            cache = os.path.join(tmp, "ean_cache.json")
            nota = nfce.parse_conteudo(XML_COM_EAN)
            n = nfce.enriquecer_por_ean(nota["itens"], cache_arq=cache, abrir=abrir_fake)
            self.assertEqual(n, 1)
            self.assertEqual(len(chamadas), 1)
            cafe, jarra = nota["itens"]
            self.assertEqual(cafe["nome"], "Café Torrado e Moído Tradicional Marca Exemplo 500 g")
            self.assertTrue(cafe["ean_achado"])
            self.assertEqual(cafe["cat"], "c-despensa")
            self.assertFalse(jarra.get("ean_achado"))
            self.assertEqual(jarra["destino"], "item")

            # segunda vez usa o cache sem chamar a rede de novo
            nota2 = nfce.parse_conteudo(XML_COM_EAN)
            n2 = nfce.enriquecer_por_ean(nota2["itens"], cache_arq=cache, abrir=abrir_fake)
            self.assertEqual((n2, len(chamadas)), (1, 1))
            self.assertEqual(nota2["itens"][0]["nome"], "Café Torrado e Moído Tradicional Marca Exemplo 500 g")

from _boot import UnitBase, server as S  # noqa: E402


class _H:
    def __init__(self, corpo=None):
        self._c = corpo or {}
        self.code = None
        self.data = None

    def read_body(self):
        return self._c

    def user(self):
        return "Ana"

    def send_json(self, d, code=200):
        self.code, self.data = code, d


class TestNfceServidor(UnitBase):
    def test_rotas_nfce_e_novos_no_servidor(self):
        self.store.settings.update(itens=True, consumiveis=True, ai=True)
        tipos = [x["tipo"] for x in S.correria_novos()]
        self.assertIn("cupom", tipos)

        h_est = _H()
        S.r_nfce_estado(h_est, {})
        self.assertEqual(h_est.code, 200)
        self.assertTrue(h_est.data["cons_on"])
        self.assertGreaterEqual(len(h_est.data["comodos"]), 1)

        sala = next(r for r in self.store.data["rooms"] if not r.get("kind"))
        h = _H({
            "emitente": "Mercado Exemplo",
            "data": "16/12/2026",
            "room": sala["id"],
            "itens": [
                {"nome": "Café Torrado 500 g", "qtd": 2, "un": "UN", "valor": 49.0, "destino": "consumivel", "ean": "7891000100103", "cat": "c-despensa"},
                {"nome": "Jarra de vidro 1L", "qtd": 1, "un": "UN", "valor": 32.9, "destino": "item", "cat": "cozinha"},
            ],
        })
        S.r_nfce_salvar(h, {})
        self.assertEqual(h.code, 201)
        self.assertEqual((h.data["consumiveis"], h.data["itens"]), (1, 1))
        nomes = [i["name"] for i in h.data["items"]]
        self.assertEqual(nomes, ["Café Torrado 500 g", "Jarra de vidro 1L"])
        self.assertIn("EAN 7891000100103", h.data["items"][0]["details"])

    def test_ler_xml_e_identificar_com_ia(self):
        self.store.settings.update(itens=True, consumiveis=True, ai=True)
        h_ler = _H({"conteudo": XML_COM_EAN})
        with mock.patch.object(nfce, "enriquecer_por_ean", side_effect=AssertionError("não deve consultar EAN ao abrir a nota")):
            S.r_nfce_ler(h_ler, {})
        self.assertEqual(h_ler.code, 200)
        nota = h_ler.data["nota"]
        self.assertEqual(len(nota["itens"]), 2)
        self.assertEqual(nota["itens"][0]["ean"], "7891000100103")
        self.assertFalse(nota["itens"][0].get("ean_achado"))
        self.assertEqual(nota["ean_achados"], 0)

        # nota recém-lida (ainda não salva) aparece em pendentes de lançamento
        h_est = _H()
        S.r_nfce_estado(h_est, {})
        self.assertEqual(len(h_est.data["pendentes"]), 1)
        self.assertEqual(h_est.data["pendentes"][0]["chave"], "42261212345678000190650020000123451000123456")

        # a nota lida fica salva no backup interno pela chave de 44 dígitos:
        # abrir de novo com a mesma chave (ou QR) volta direto sem chamar o Chrome virtual / SEFAZ
        h_ab = _H({"url": "https://sat.sef.sc.gov.br/nfce/consulta?p=42261212345678000190650020000123451000123456|2|1|1|ABC"})
        with mock.patch.object(S, "correria_chrome_chamar", side_effect=AssertionError("não deve abrir Chrome quando a chave já está no backup")):
            S.r_nfce_abrir(h_ab, {})
        self.assertEqual(h_ab.code, 200)
        self.assertTrue(h_ab.data["em_cache"])
        self.assertEqual(len(h_ab.data["nota"]["itens"]), 2)
        self.assertEqual(h_ab.data["nota"]["itens"][0]["ean"], "7891000100103")
        self.assertEqual(h_ab.data["nota"]["pagamento"], {"meio": "credito", "rotulo": "Cartão de crédito (Mastercard)"})

        # salvar lançando também no GerencIA (parcelado em 2x) e marcando chave como já lançada
        sala = next(r for r in self.store.data["rooms"] if not r.get("kind"))
        enviados = []
        def _fake_correria(metodo, rota, corpo=None, timeout=15):
            enviados.append((metodo, rota, corpo))
            return {"ok": True, "texto": "Lançado no GerencIA."}

        h_sv = _H({
            "emitente": "Mercado Exemplo Ltda",
            "data": "16/12/2026",
            "modelo": "65",
            "chave": "42261212345678000190650020000123451000123456",
            "room": sala["id"],
            "itens": [{"nome": "Café Torrado", "qtd": 1, "un": "UN", "valor": 81.90, "destino": "consumivel"}],
            "gerencia": {"ativo": True, "descricao": "Mercado Exemplo", "valor": 81.90, "conta": "k-azul", "categoria": "c-merc", "cartao": True, "parcelas": 2},
        })
        with mock.patch.object(S, "correria_chrome_chamar", side_effect=_fake_correria):
            S.r_nfce_salvar(h_sv, {})
        self.assertEqual(h_sv.code, 201)
        self.assertTrue(h_sv.data["gerencia_ok"])
        self.assertEqual(h_sv.data["pendentes"], [])  # já lançada: saiu de pendentes
        self.assertEqual(enviados[0][1], "/api/central/gerencia/lancar")
        self.assertEqual(enviados[0][2]["valor"], 40.95)  # 81.90 / 2 parcelas
        self.assertEqual(enviados[0][2]["data"], "2026-12-16")
        self.assertEqual(enviados[0][2]["parcelas"], 2)
        self.assertTrue(enviados[0][2]["cartao"])

        # reabrir a mesma nota do backup já avisa que foi lançada no GerencIA
        h_ab2 = _H({"url": "42261212345678000190650020000123451000123456"})
        S.r_nfce_abrir(h_ab2, {})
        self.assertTrue(h_ab2.data["em_cache"])
        self.assertIn("lancado_gerencia", h_ab2.data["nota"])

        h_id = _H({"chave": "42261212345678000190650020000123451000123456", "indices": [1], "itens": [{"nome": "JARRA DE VIDRO 1L", "codigo": "20", "ean": "", "destino": "item"}]})
        with mock.patch.object(S, "ai_enabled", return_value=True), \
             mock.patch.object(S, "chat_entity", return_value="conversation.fake"), \
             mock.patch.object(S, "ai_call_text", return_value='{"itens":[{"i":0,"nome":"Jarra de Vidro Temperado 1L","cat":"cozinha","destino":"item"}]}'):
            S.r_nfce_identificar(h_id, {})
        self.assertEqual(h_id.code, 200)
        self.assertEqual(h_id.data["ia_achados"], 1)
        self.assertEqual(h_id.data["itens"][0]["nome"], "Jarra de Vidro Temperado 1L")
        self.assertTrue(h_id.data["itens"][0]["ia_achado"])

        # reabrir a nota do backup já traz o nome completado pela IA (sem precisar pesquisar de novo)
        h_ab3 = _H({"url": "42261212345678000190650020000123451000123456"})
        S.r_nfce_abrir(h_ab3, {})
        self.assertEqual(h_ab3.data["nota"]["itens"][1]["nome"], "Jarra de Vidro Temperado 1L")
        self.assertTrue(h_ab3.data["nota"]["itens"][1]["ia_achado"])

        # se o EAN já estiver salvo no ean_cache.json local, aplicar_cache_ean já preenche sem rede
        with open(S.EAN_CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump({"7891000100103": {"em": int(nfce.time.time()), "info": {"nome": "Café Torrado Especial 500g", "fonte": "Open Food Facts", "categoria": "c-despensa"}}}, f)
        h_ab4 = _H({"url": "42261212345678000190650020000123451000123456"})
        S.r_nfce_abrir(h_ab4, {})
        self.assertEqual(h_ab4.data["nota"]["itens"][0]["nome"], "Café Torrado Especial 500g")
        self.assertTrue(h_ab4.data["nota"]["itens"][0]["ean_achado"])

    def test_si5_global_e_open_products_pet_facts(self):
        # Open Products Facts e Open Pet Food Facts estao em EAN_BASES
        nomes_fontes = list(nfce.EAN_BASES.values())
        self.assertIn("Open Products Facts", nomes_fontes)
        self.assertIn("Open Pet Food Facts", nomes_fontes)
        self.assertEqual(nfce._categoria_off([], "Open Pet Food Facts"), "c-pets")

        # consultar_si5 parseia produto, marca, categoria e NCM
        class _Resp:
            def __init__(self, payload):
                self._b = json.dumps(payload).encode("utf-8")
            def read(self, *_):
                return self._b
            def __enter__(self):
                return self
            def __exit__(self, *_):
                return False

        chamadas = []
        def _abrir_si5(req, timeout=5):
            chamadas.append((req.full_url, req.get_header("Authorization")))
            return _Resp({"gtin": "7891000100103", "produto": "Leite Condensado Moça 395g", "marca": "Nestlé", "categoria": "ALIMENTOS", "ncm": "04029900"})

        res = nfce.consultar_si5("7891000100103", "tok_si5_123", abrir=_abrir_si5)
        self.assertEqual(res["fonte"], "SI5 Global")
        self.assertIn("Nestlé", res["nome"])
        self.assertEqual(res["categoria"], "c-despensa")
        self.assertEqual(res["ncm"], "04029900")
        self.assertEqual(chamadas[0][1], "Bearer tok_si5_123")

        # integracoes PUT/GET/testar + cotas para CorrerIA
        h_put = _H({"si5": {"key": "tok_si5_123"}})
        S.r_integracoes_put(h_put, {})
        self.assertEqual(h_put.code, 200)
        self.assertTrue(h_put.data["si5"]["tem_chave"])

        with mock.patch.object(nfce, "consultar_si5", return_value=res):
            h_tst = _H({"servico": "si5"})
            S.r_integracoes_testar(h_tst, {})
        self.assertTrue(h_tst.data["ok"])
        self.assertEqual(h_tst.data["cota"]["usadas"], 1)
        self.assertEqual(h_tst.data["cota"]["restam"], 29)

        import ferramentas as F
        cot = json.loads(F._cotas(S))
        si5_cot = [a for a in cot["apis"] if "SI5 Global" in a["nome"]]
        self.assertEqual(len(si5_cot), 1)
        self.assertEqual(si5_cot[0]["periodo"], "dia")
        self.assertEqual(si5_cot[0]["usadas"], 1)

        # apagar chave
        h_del = _H({"si5": None})
        S.r_integracoes_put(h_del, {})
        self.assertFalse(h_del.data["si5"]["tem_chave"])

    def test_integracao_ean_usa_cache_e_si5(self):
        # 1.202.0: GET /api/integracao/ean/<codigo> aproveita cache local + Open Facts + SI5 Global
        with mock.patch.object(nfce, "consultar_ean", return_value={"nome": "Sabonete Liquido Exemplo 250 ml", "marca": "Marca Exemplo", "quantidade": "250 ml", "categoria": "c-higiene", "fonte": "SI5 Global"}) as m_cons:
            h1 = _H()
            S.r_integracao_ean(h1, "7891000100103", {})
            self.assertEqual(h1.code, 200)
            self.assertTrue(h1.data["ok"])
            self.assertEqual(h1.data["ean"], "7891000100103")
            self.assertEqual(h1.data["nome"], "Sabonete Liquido Exemplo 250 ml")
            self.assertEqual(h1.data["fonte"], "SI5 Global")
            self.assertEqual(m_cons.call_count, 1)

            # segunda chamada vem do cache local sem consultar a rede de novo
            h2 = _H()
            S.r_integracao_ean(h2, "7891000100103", {})
            self.assertEqual(h2.code, 200)
            self.assertTrue(h2.data["ok"])
            self.assertEqual(h2.data["nome"], "Sabonete Liquido Exemplo 250 ml")
            self.assertEqual(m_cons.call_count, 1)

        with self.assertRaises(S.ApiError) as ctx:
            S.r_integracao_ean(_H(), "7891000100104", {})
        self.assertEqual(ctx.exception.status, 400)


if __name__ == "__main__":
    unittest.main()
