"""Nota fiscal (nfce.py), os casos de borda que o test_u_nfce.py não pega: o endereço e a chave que entram, os números
e os nomes do cupom, o pagamento, o XML e o HTML estragados, a verificação da SEFAZ, a SI5 Global e as bases abertas
que falham, e a base local de EAN (o cache). Sem rede: a resposta é trocada por dentro. Lojas, itens e valores
inventados."""
import io
import json
import os
import sys
import tempfile
import time
import unittest
import urllib.error
from unittest import mock

APP = os.path.join(os.path.dirname(__file__), "..", "..", "inventario", "app")
if APP not in sys.path:
    sys.path.insert(0, APP)

import nfce  # noqa: E402

EAN13 = "7891000100103"  # EAN-13 válido
EAN13_B = "7891000053508"  # outro EAN-13 válido


def chave(uf="42", modelo="65"):
    """Uma chave de acesso de 44 dígitos inventada: a UF nos 2 primeiros, o modelo nas posições 21 e 22."""
    c = uf + "2612" + "12345678000190" + modelo + "002000012345" + "1000123456"
    assert len(c) == 44, len(c)
    return c


class _Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


def _erro_http(code):
    return urllib.error.HTTPError("https://exemplo.invalid/", code, "erro", {}, io.BytesIO(b""))


def _abrir_que(*respostas):
    """Um abrir() que devolve, a cada chamada, a próxima resposta: um dict (vira JSON), bytes, ou uma exceção."""
    fila = list(respostas)
    chamadas = []

    def abrir(req, timeout=None):
        chamadas.append(req.full_url)
        r = fila.pop(0) if fila else {"status": 0}
        if isinstance(r, BaseException):
            raise r
        return _Resp(r if isinstance(r, bytes) else json.dumps(r).encode("utf-8"))
    abrir.chamadas = chamadas
    return abrir


class TestEnderecoEChave(unittest.TestCase):
    def test_ean_de_8_e_12_digitos_e_vazio(self):
        self.assertEqual(nfce.ean_valido("96385074"), "96385074")  # EAN-8
        self.assertEqual(nfce.ean_valido("036000291452"), "036000291452")  # UPC-A
        self.assertEqual(nfce.ean_valido(None), "")
        self.assertEqual(nfce.ean_valido("12345"), "")

    def test_url_segura_recusa_o_que_nao_e_da_internet(self):
        for url, msg in (("ftp://nfce.exemplo.invalid/x", "inválido"), ("https://", "inválido"),
                         ("http://localhost/nfce", "local"), ("https://roteador.local/nfce", "local"),
                         ("https://[::1]/nfce", "local"), ("http://192.168.0.10/nfce", "rede interna"),
                         ("http://10.0.0.1/nfce", "rede interna"), ("http://169.254.1.1/nfce", "rede interna")):
            with self.subTest(url=url), self.assertRaises(ValueError) as cm:
                nfce._url_segura(url)
            self.assertIn(msg, str(cm.exception))
        self.assertEqual(nfce._url_segura("https://8.8.8.8/nfce"), "https://8.8.8.8/nfce")
        self.assertEqual(nfce._url_segura("https://nfce.exemplo.invalid/q?p=1"), "https://nfce.exemplo.invalid/q?p=1")

    def test_normalizar_destino_link_e_chave(self):
        with self.assertRaises(ValueError):
            nfce.normalizar_destino("   ")
        with self.assertRaises(ValueError):
            nfce.normalizar_destino("não é uma nota")
        c65 = chave("42", "65")
        d = nfce.normalizar_destino(f"https://sat.sef.sc.gov.br/nfce/consulta?p={c65}|2|1")
        self.assertEqual((d["chave"], d["modelo"]), (c65, "65"))
        d = nfce.normalizar_destino("https://www.nfe.fazenda.gov.br/portal/consulta.aspx")
        self.assertEqual((d["chave"], d["modelo"]), ("", "55"))
        d = nfce.normalizar_destino("https://nfce.exemplo.invalid/consulta")
        self.assertEqual((d["chave"], d["modelo"]), ("", ""))
        d = nfce.normalizar_destino(" ".join(c65[i:i + 4] for i in range(0, 44, 4)))  # a chave com espaços
        self.assertEqual(d, {"url": nfce.PORTAIS_UF["42"], "chave": c65, "modelo": "65"})
        d = nfce.normalizar_destino(chave("99", "65"))  # uma UF sem portal: o nacional
        self.assertEqual(d["url"], nfce.PORTAL_NFE_NACIONAL)
        d = nfce.normalizar_destino(chave("35", "55"))
        self.assertEqual((d["url"], d["modelo"]), (nfce.PORTAL_NFE_NACIONAL, "55"))
        self.assertEqual(nfce._formatar_chave("123"), "")


class TestNumerosNomesEPagamento(unittest.TestCase):
    def test_num_br(self):
        self.assertIsNone(nfce._num_br(""))
        self.assertIsNone(nfce._num_br("R$"))
        self.assertEqual(nfce._num_br("R$ 1.234,56"), 1234.56)
        self.assertEqual(nfce._num_br("12.5"), 12.5)
        self.assertIsNone(nfce._num_br("-"))
        self.assertIsNone(nfce._num_br("1,2,3"))

    def test_limpar_nome(self):
        self.assertEqual(nfce.limpar_nome("   "), "")
        self.assertEqual(nfce.limpar_nome("Café Torrado Exemplo"), "Café Torrado Exemplo")  # já legível
        self.assertEqual(nfce.limpar_nome("12345 678"), "12345 678")  # sem letras
        self.assertEqual(nfce.limpar_nome("CAFE DE 500G PARA TV"), "Cafe de 500G para TV")

    def test_sugerir_destino(self):
        self.assertEqual(nfce.sugerir_destino("DETERGENTE EXEMPLO 500ML", "55"), "consumivel")
        self.assertEqual(nfce.sugerir_destino("PECA EXEMPLO", "55"), "item")
        self.assertEqual(nfce.sugerir_destino("PANELA EXEMPLO 20CM", "65"), "item")
        self.assertEqual(nfce.sugerir_destino("BISCOITO EXEMPLO", "65"), "consumivel")

    def test_pagamento(self):
        P = nfce._normalizar_pagamento
        self.assertEqual(P("17"), {"meio": "pix", "rotulo": "PIX"})
        self.assertEqual(P("Cartão de Crédito", "Mastercard"), {"meio": "credito", "rotulo": "Cartão de crédito (Mastercard)"})
        self.assertEqual(P("Cartao de debito", "06"), {"meio": "debito", "rotulo": "Cartão de débito (Elo)"})
        self.assertEqual(P("Pagamento Instantâneo"), {"meio": "pix", "rotulo": "PIX"})
        self.assertEqual(P("Dinheiro"), {"meio": "dinheiro", "rotulo": "Dinheiro"})
        self.assertEqual(P("Vale Refeição"), {"meio": "vale", "rotulo": "Vale"})
        self.assertEqual(P("Crédito", "99 - Outros"), {"meio": "credito", "rotulo": "Cartão de crédito"})
        self.assertEqual(P("Débito", "7 - Bandeira Exemplo"), {"meio": "debito", "rotulo": "Cartão de débito (Bandeira Exemplo)"})
        self.assertEqual(P("Dinheiro", "Visa"), {"meio": "dinheiro", "rotulo": "Dinheiro"})  # bandeira só no cartão
        self.assertEqual(P(""), {"meio": "", "rotulo": ""})
        self.assertEqual(P("Boleto"), {"meio": "", "rotulo": ""})

    def test_agrupar_e_finalizar(self):
        self.assertIsNone(nfce._finalizar_item("   "))
        it = nfce._finalizar_item("SABAO EXEMPLO", qtd=0, preco_unit=3.5)
        self.assertEqual((it["qtd"], it["preco_total"]), (1, 3.5))
        it = nfce._finalizar_item("QUEIJO EXEMPLO", qtd=0.5, un="kg", preco_total=20)
        self.assertEqual((it["qtd"], it["un"], it["preco_unit"]), (0.5, "KG", 40.0))
        a = nfce._finalizar_item("SUCO EXEMPLO", ean=EAN13, qtd=1, preco_unit=5, preco_total=5)
        b = dict(a)
        kg = nfce._finalizar_item("BANANA EXEMPLO", codigo="77", qtd=1.2, un="KG", preco_unit=6, preco_total=7.2)
        juntos = nfce._agrupar_itens([a, b, kg, dict(kg)])
        self.assertEqual([(x["nome_original"], x["qtd"], x["preco_total"]) for x in juntos],
                         [("SUCO EXEMPLO", 2, 10.0), ("BANANA EXEMPLO", 1.2, 7.2), ("BANANA EXEMPLO", 1.2, 7.2)])


XML_BASE = """<?xml version="1.0" encoding="UTF-8"?>
<nfeProc xmlns="http://www.portalfiscal.inf.br/nfe"><NFe><infNFe Id="NFe{chave}">
  <ide><mod>55</mod><nNF>77</nNF><serie>1</serie><dEmi>2026-11-30</dEmi></ide>
  <emit><CNPJ>123</CNPJ><xNome>LOJA EXEMPLO LTDA</xNome><xFant>LOJA EXEMPLO</xFant></emit>
  {dets}
</infNFe></NFe></nfeProc>"""


class TestXml(unittest.TestCase):
    def test_xml_recusado(self):
        for txt, msg in (('<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "b">]><x/>', "declarações"),
                         ("<nfeProc><infNFe>", "Não consegui ler este XML"),
                         ("<?xml version='1.0'?><outra><coisa/></outra>", "não é de uma nota fiscal"),
                         (XML_BASE.format(chave=chave(), dets='<det nItem="1"><imposto/></det>'), "Nenhum item")):
            with self.subTest(msg=msg), self.assertRaises(ValueError) as cm:
                nfce.parse_xml(txt)
            self.assertIn(msg, str(cm.exception))

    def test_xml_sem_total_sem_pagamento_e_com_dEmi(self):
        dets = ('<det nItem="1"><prod><cProd>9</cProd><cEAN></cEAN><xProd>MESA EXEMPLO</xProd><uCom>UN</uCom><qCom>1</qCom>'
                '<vUnCom>300.00</vUnCom><vProd>300.00</vProd></prod></det>'
                '<det nItem="2"><prod><cProd>8</cProd><xProd>CADEIRA EXEMPLO</xProd><qCom>2</qCom><vUnCom>50.00</vUnCom></prod></det>')
        n = nfce.parse_xml(XML_BASE.format(chave=chave("35", "55"), dets=dets))
        self.assertEqual((n["emitente"], n["cnpj"], n["data"], n["modelo"]), ("Loja Exemplo", "123", "30/11/2026", "55"))
        self.assertEqual(n["total"], 400.0, "sem o vNF: a soma dos itens")
        self.assertEqual(n["pagamento"], {"meio": "", "rotulo": ""})
        self.assertEqual([(i["nome"], i["qtd"], i["preco_total"], i["destino"]) for i in n["itens"]],
                         [("Mesa Exemplo", 1, 300.0, "item"), ("Cadeira Exemplo", 2, 100.0, "item")])

    def test_parse_conteudo(self):
        with self.assertRaises(ValueError):
            nfce.parse_conteudo(" ﻿ ")
        dets = '<det nItem="1"><prod><xProd>PANO EXEMPLO</xProd><qCom>1</qCom><vProd>9.90</vProd></prod></det>'
        n = nfce.parse_conteudo("﻿" + XML_BASE.format(chave=chave(), dets=dets))
        self.assertEqual((n["origem"], n["total"]), ("xml", 9.9))


HTML_DANFE = """<html><head><script>var tabResult = 1;</script><style>.x{}</style></head><body>
<div id="u20">MERCADO EXEMPLO</div>
<div>CNPJ: 12.345.678/0001-90</div><div>Emissão: 01/12/2026 10:00</div><div>Número: 321</div><div>Série: 4</div>
<table id="tabResult"><tr id="Item + 1">
  <td><span class="txtTit">CAFE EXEMPLO 500G</span><span class="RCod">(Código: 123 )</span><br>
  <span class="Rqtd">Qtde.: 2</span><span class="RUN">UN: PC</span><span class="RvlUnit">Vl. Unit.: 12,50</span></td>
  <td><span class="valor">25,00</span></td></tr>
  <tr><td><span class="txtTit"></span></td></tr>
</table>
<div class="txtMax">25,00</div>
<div>Forma de pagamento: Cartão de Débito</div>
<span class="chave">{chave_espacos}</span>
</body></html>"""


class TestHtml(unittest.TestCase):
    def test_danfe_nfce(self):
        c = chave("42", "65")
        html = HTML_DANFE.replace("{chave_espacos}", " ".join(c[i:i + 4] for i in range(0, 44, 4)))
        n = nfce.parse_html(html)
        self.assertEqual((n["origem"], n["modelo"], n["emitente"], n["chave"]), ("html", "65", "Mercado Exemplo", c))
        self.assertEqual((n["cnpj"], n["data"], n["numero"], n["serie"]), ("12.345.678/0001-90", "01/12/2026", "321", "4"))
        self.assertEqual(n["total"], 25.0)
        self.assertEqual(n["pagamento"], {"meio": "debito", "rotulo": "Cartão de débito"})
        self.assertEqual([(i["nome"], i["codigo"], i["qtd"], i["un"], i["preco_unit"]) for i in n["itens"]],
                         [("Cafe Exemplo 500G", "123", 2, "PC", 12.5)])

    def test_danfe_sem_chave_no_html_acha_no_texto_e_na_url(self):
        c = chave("42", "65")
        sem = HTML_DANFE.replace('<span class="chave">{chave_espacos}</span>', "")
        n = nfce.parse_html(sem.replace("<div>Série: 4</div>", f"<div>{' '.join(c[i:i + 4] for i in range(0, 44, 4))}</div>"))
        self.assertEqual(n["chave"], c, "a chave de 11 grupos de 4 no texto")
        n = nfce.parse_html(sem, url=f"https://sat.sef.sc.gov.br/nfce?p={c}")
        self.assertEqual(n["chave"], c, "a chave do endereço")
        sem_total = sem.replace('<div class="txtMax">25,00</div>', "").replace("Forma de pagamento: Cartão de Débito", "")
        n = nfce.parse_html(sem_total)
        self.assertEqual((n["total"], n["chave"], n["pagamento"]["meio"]), (25.0, "", ""))

    def test_pagina_sem_itens(self):
        with self.assertRaises(ValueError):
            nfce.parse_html("   ")
        casos = (("<html><body>Confirme que você não é um robô (reCAPTCHA)</body></html>", "", "ainda pede a verificação"),
                 ("<html><body>Consulta</body></html>", "https://www.nfe.fazenda.gov.br/portal/x", "Produtos e Serviços"),
                 ("<html><body>Dados da NF-e · Produtos e Serviços</body></html>", "", "Produtos e Serviços"),
                 ("<html><body><table id='tabResult'></table>Nada aqui</body></html>", "", "Não achei os itens"))
        for html, url, msg in casos:
            with self.subTest(msg=msg), self.assertRaises(ValueError) as cm:
                nfce.parse_html(html, url=url)
            self.assertIn(msg, str(cm.exception))

    def test_portal_com_os_pares_e_o_ean_tributavel(self):
        c = chave("35", "55")

        def par(lbl, val):
            return f"<td><label>{lbl}</label><span>{val}</span></td>"
        html = f"""<html><body><script>x()</script><br>
        <table>{par('Nome / Razão Social', 'LOJA EXEMPLO SA')}{par('CNPJ', '11.222.333/0001-44')}
        {par('Data de Emissão', '02/12/2026 09:00:00')}{par('Número', '55')}{par('Série', '3')}{par('Modelo', '55')}
        {par('Valor Total da NFe', '1.250,00')}{par('Chave de Acesso', c)}{par('Meio de Pagamento', '03 - Cartão de Crédito')}
        {par('Bandeira da operadora de cartão de crédito e/ou débito', '01 - Visa')}</table>
        <div id="Prod">
          <table class="toggle"><tr><td class="fixo-prod-serv-descricao"><span>FURADEIRA EXEMPLO</span></td>
            <td class="fixo-prod-serv-qtd"><span>1</span></td><td class="fixo-prod-serv-uc"><span>UN</span></td>
            <td class="fixo-prod-serv-vb"><span>1.250,00</span></td></tr></table>
          <table class="toggable"><tr>{par('Código do Produto', 'F-1')}{par('EAN Comercial', 'SEM GTIN')}
            {par('EAN Tributável', EAN13)}{par('Valor unitário de comercialização', '1250,00')}{par('Outro', 'x')}</tr></table>
          <table class="toggle"><tr><td class="fixo-prod-serv-qtd"><span>1</span></td></tr></table>
        </div></body></html>"""
        n = nfce.parse_html(html)
        self.assertEqual((n["modelo"], n["emitente"], n["cnpj"], n["data"], n["numero"], n["serie"]),
                         ("55", "Loja Exemplo Sa", "11.222.333/0001-44", "02/12/2026", "55", "3"))
        self.assertEqual((n["total"], n["chave"]), (1250.0, c))
        self.assertEqual(n["pagamento"], {"meio": "credito", "rotulo": "Cartão de crédito (Visa)"})
        self.assertEqual([(i["nome"], i["codigo"], i["ean"], i["preco_unit"]) for i in n["itens"]],
                         [("Furadeira Exemplo", "F-1", EAN13, 1250.0)])


class TestCategorias(unittest.TestCase):
    def test_categoria_das_bases_abertas(self):
        C = nfce._categoria_off
        self.assertEqual(C([], "Open Beauty Facts"), "c-higiene")
        self.assertEqual(C(["en:dish-cleaners"], "Open Food Facts"), "c-limpeza")
        self.assertEqual(C(["en:shampoos"], "Open Food Facts"), "c-higiene")
        self.assertEqual(C(["en:dog-food"], "Open Food Facts"), "c-pets")
        self.assertEqual(C(["en:vitamins"], "Open Food Facts"), "c-farmacia")
        self.assertEqual(C(None, "Open Food Facts"), "c-despensa")

    def test_categoria_da_si5(self):
        C = nfce._categoria_si5
        self.assertEqual(C("Limpeza"), "c-limpeza")
        self.assertEqual(C("", "Sabonete Exemplo"), "c-higiene")
        self.assertEqual(C("Ração para cães"), "c-pets")
        self.assertEqual(C("Farmácia"), "c-farmacia")
        self.assertEqual(C(None, None), "c-despensa")


class TestSi5(unittest.TestCase):
    def test_sem_codigo_ou_sem_chave(self):
        self.assertIsNone(nfce.consultar_si5("123", "tok"))
        self.assertIsNone(nfce.consultar_si5(EAN13, "  "))

    def test_erros(self):
        self.assertIsNone(nfce.consultar_si5(EAN13, "tok", abrir=_abrir_que(_erro_http(404))))
        for erro, status, msg in ((_erro_http(401), 401, "recusou a chave"), (_erro_http(403), 403, "recusou a chave"),
                                  (_erro_http(429), 429, "limite diário"), (_erro_http(500), 500, "A SI5 Global falhou. Tente de novo mais tarde."),
                                  (urllib.error.URLError("sem rede"), 502, "falar com a SI5"),
                                  (TimeoutError(), 502, "falar com a SI5"), (b"{nao e json", 502, "resposta inválida")):
            with self.subTest(status=status, msg=msg), self.assertRaises(nfce.SI5Error) as cm:
                nfce.consultar_si5(EAN13, "tok", abrir=_abrir_que(erro))
            self.assertEqual(cm.exception.status, status)
            self.assertIn(msg, cm.exception.msg)

    def test_respostas(self):
        abrir = _abrir_que({"data": {"descricao": "Biscoito Exemplo 200g", "marca": "Marca Exemplo", "categoria": "Alimentos",
                                     "ncm": "1905.31.00", "imagem": "https://img.exemplo.invalid/b.jpg"}})
        r = nfce.consultar_si5(EAN13, "tok", abrir=abrir, base_url="https://si5.exemplo.invalid/api/")
        self.assertEqual(abrir.chamadas, [f"https://si5.exemplo.invalid/api/produtos/{EAN13}"])
        self.assertEqual(r, {"nome": "Biscoito Exemplo 200g Marca Exemplo", "marca": "Marca Exemplo", "quantidade": "",
                             "categoria": "c-despensa", "ncm": "19053100", "imagem_url": "https://img.exemplo.invalid/b.jpg",
                             "fonte": "SI5 Global"})
        r = nfce.consultar_si5(EAN13, "tok", abrir=_abrir_que({"produto": "Sabão Marca Exemplo", "marca": "Marca Exemplo"}))
        self.assertEqual(r["nome"], "Sabão Marca Exemplo", "a marca que já está no nome não repete")
        self.assertIsNone(nfce.consultar_si5(EAN13, "tok", abrir=_abrir_que({"data": {"marca": "Só a marca"}})))
        self.assertIsNone(nfce.consultar_si5(EAN13, "tok", abrir=_abrir_que(b"")), "a resposta vazia: nada")


class TestBasesAbertas(unittest.TestCase):
    def test_nome_montado(self):
        self.assertEqual(nfce._montar_nome_ean({"brands": "X"}), "")
        self.assertEqual(nfce._montar_nome_ean({"product_name": "Leite Exemplo", "brands": "Exemplo, Outra", "quantity": "1 L"}),
                         "Leite Exemplo 1 L")
        self.assertEqual(nfce._montar_nome_ean({"product_name_pt": "Arroz 5kg", "brands": "Marca", "quantity": "5 kg"}), "Arroz 5kg Marca")

    def test_consultar_ean_passa_pelas_bases_e_pela_si5(self):
        self.assertIsNone(nfce.consultar_ean("123"))
        # 1.228.1: um pedido só, na v3 (product_type=all); o 429 ganha mais uma tentativa
        prod = {"status": "success", "product": {"product_type": "beauty", "product_name": "Shampoo Exemplo", "brands": "Marca Exemplo", "quantity": "300 ml"}}
        abrir = _abrir_que(_erro_http(429), prod)
        with mock.patch.object(nfce.time, "sleep") as dorme:
            r = nfce.consultar_ean(EAN13, abrir=abrir)
        dorme.assert_called_once()
        self.assertEqual((r["fonte"], r["categoria"], r["nome"]), ("Open Beauty Facts", "c-higiene", "Shampoo Exemplo Marca Exemplo 300 ml"))
        self.assertEqual(len(abrir.chamadas), 2)
        self.assertTrue(abrir.chamadas[0].startswith(f"https://world.openfoodfacts.org/api/v3.6/product/{EAN13}?product_type=all&fields=product_type,"))
        for tipo, fonte in (("petfood", "Open Pet Food Facts"), ("product", "Open Products Facts"), ("food", "Open Food Facts"), ("novo", "Open Food Facts"), (None, "Open Food Facts")):
            p = {"status": "success_with_warnings", "product": {"product_type": tipo, "product_name": "Produto Exemplo"}}
            self.assertEqual(nfce.consultar_ean(EAN13, abrir=_abrir_que(p))["fonte"], fonte)
        # o código que não existe (404), erro 500, sem rede, JSON estragado, falha dita na resposta e um produto sem nome: a SI5 acha
        achou = {"nome": "Produto Exemplo", "fonte": "SI5 Global"}
        for ruim in (_erro_http(404), _erro_http(500), urllib.error.URLError("x"), b"{", b"[]", {"status": "failure", "product": {"product_name": "X"}},
                     {"status": "success", "product": {"brands": "X"}}, {"status": "success", "product": None}):
            si5 = mock.Mock(return_value=dict(achou))
            abrir = _abrir_que(ruim)
            self.assertEqual(nfce.consultar_ean(EAN13, abrir=abrir, si5_fn=si5), achou)
            self.assertEqual(len(abrir.chamadas), 1)
            si5.assert_called_once_with(EAN13)
        with mock.patch.object(nfce.time, "sleep"):
            abrir = _abrir_que(_erro_http(503), _erro_http(503))
            self.assertIsNone(nfce.consultar_ean(EAN13, abrir=abrir), "duas vezes fora do ar: para")
        self.assertEqual(len(abrir.chamadas), 2)
        self.assertIsNone(nfce.consultar_ean(EAN13, abrir=_abrir_que(), si5_fn=mock.Mock(side_effect=nfce.SI5Error(429, "cota"))))
        self.assertIsNone(nfce.consultar_ean(EAN13, abrir=_abrir_que(), si5_fn=lambda c: {"nome": ""}))
        self.assertIsNone(nfce.consultar_ean(EAN13, abrir=_abrir_que()))


class TestBaseLocal(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.arq = os.path.join(self.dir, "sub", "ean_cache.json")

    def gravar(self, d):
        os.makedirs(os.path.dirname(self.arq), exist_ok=True)
        with open(self.arq, "w", encoding="utf-8") as f:
            json.dump(d, f)

    def ler(self):
        with open(self.arq, encoding="utf-8") as f:
            return json.load(f)

    def test_ler_e_gravar(self):
        self.assertEqual(nfce._ler_cache(None), {})
        self.assertEqual(nfce._ler_cache(self.arq), {}, "sem o arquivo")
        self.gravar([1, 2])
        self.assertEqual(nfce._ler_cache(self.arq), {}, "não é um dicionário")
        with open(self.arq, "w", encoding="utf-8") as f:
            f.write("{estragado")
        self.assertEqual(nfce._ler_cache(self.arq), {})
        nfce._gravar_cache(None, {"a": 1})  # sem arquivo: nada
        muitos = {str(i): {"em": i, "info": None} for i in range(2005)}
        nfce._gravar_cache(self.arq, muitos)
        d = self.ler()
        self.assertEqual(len(d), 2000, "só os 2000 mais recentes")
        self.assertNotIn("0", d)
        self.assertIn("2004", d)
        bloqueio = os.path.join(self.dir, "um-arquivo")
        open(bloqueio, "w").close()
        nfce._gravar_cache(os.path.join(bloqueio, "ean_cache.json"), {"a": 1})  # a pasta é um arquivo: segue sem erro

    def test_buscar_com_cache(self):
        self.assertIsNone(nfce.buscar_ean_com_cache("123", self.arq))
        agora = time.time()
        info = {"nome": "Café Exemplo", "fonte": "Open Food Facts"}
        self.gravar({EAN13: {"em": agora, "info": info}, EAN13_B: {"em": agora, "info": None}})
        with mock.patch.object(nfce, "consultar_ean") as c:
            self.assertEqual(nfce.buscar_ean_com_cache(EAN13, self.arq), info)
            self.assertIsNone(nfce.buscar_ean_com_cache(EAN13_B, self.arq), "o não achado de hoje, sem a SI5: não pergunta de novo")
        c.assert_not_called()
        # com a SI5 ligada, o não achado sem ela pergunta de novo, e fica marcado
        with mock.patch.object(nfce, "consultar_ean", return_value={"nome": "Achado Exemplo"}) as c:
            self.assertEqual(nfce.buscar_ean_com_cache(EAN13_B, self.arq, si5_fn=lambda cod: None), {"nome": "Achado Exemplo"})
        c.assert_called_once()
        self.assertEqual(self.ler()[EAN13_B]["si5"], True)
        # vencido: pergunta de novo
        self.gravar({EAN13: {"em": agora - nfce.EAN_CACHE_TTL - 10, "info": info}})
        with mock.patch.object(nfce, "consultar_ean", return_value=None) as c:
            self.assertIsNone(nfce.buscar_ean_com_cache(EAN13, self.arq))
        c.assert_called_once()
        self.assertIsNone(self.ler()[EAN13]["info"])

    def test_aplicar_cache(self):
        self.assertEqual(nfce.aplicar_cache_ean([{"ean": EAN13}], None), 0)
        self.assertEqual(nfce.aplicar_cache_ean([], self.arq), 0)
        agora = time.time()
        self.gravar({EAN13: {"em": agora, "info": {"nome": "Detergente Exemplo", "marca": "Marca Exemplo", "categoria": "c-limpeza"}},
                     EAN13_B: {"em": agora - nfce.EAN_CACHE_TTL - 10, "info": {"nome": "Vencido"}}})
        itens = [{"ean": "0" + EAN13, "destino": "consumivel"}, {"codigo": EAN13, "destino": "item"}, {"ean": EAN13_B},
                 {"ean": "123"}, {"ean": EAN13, "ean_achado": True, "nome": "já achado"}, "não é item"]
        self.assertEqual(nfce.aplicar_cache_ean(itens, self.arq), 2)
        self.assertEqual(itens[0], {"ean": EAN13, "destino": "consumivel", "nome": "Detergente Exemplo", "ean_achado": True,
                                    "ean_fonte": "Open Food Facts", "marca": "Marca Exemplo", "cat": "c-limpeza"})
        self.assertNotIn("cat", itens[1], "o item da casa não ganha a categoria de consumível")
        self.assertNotIn("ean_achado", itens[2], "o vencido não vale")
        self.assertEqual(itens[4]["nome"], "já achado")

    def test_150_dias_que_se_renovam_a_cada_uso(self):
        # 1.211.0 (o dono: "Deixar guardando o ean por 150 dias, e esses dias devem se renovar se eu usar de novo o mesmo ean
        # da base local")
        self.assertEqual(nfce.EAN_CACHE_TTL, 150 * 86400)
        agora = time.time()
        velho = agora - 149 * 86400
        info = {"nome": "Sabonete Exemplo"}
        self.gravar({EAN13: {"em": velho, "info": info}, EAN13_B: {"em": velho, "info": None}})
        with mock.patch.object(nfce, "consultar_ean") as c:
            self.assertEqual(nfce.buscar_ean_com_cache(EAN13, self.arq), info, "com 149 dias, ainda vale")
        c.assert_not_called()
        self.assertGreaterEqual(self.ler()[EAN13]["em"], round(agora), "o uso conta os 150 dias de novo")
        self.gravar({EAN13: {"em": velho, "info": info}})
        self.assertEqual(nfce.aplicar_cache_ean([{"ean": EAN13}], self.arq), 1)
        self.assertGreaterEqual(self.ler()[EAN13]["em"], round(agora), "pela nota fiscal também")
        self.gravar({EAN13: {"em": velho, "info": info}})
        with mock.patch.object(nfce, "consultar_ean") as c:
            self.assertEqual(nfce.enriquecer_por_ean([{"ean": EAN13}], self.arq), 1)
        c.assert_not_called()
        self.assertGreaterEqual(self.ler()[EAN13]["em"], round(agora), "e no Completar nomes")
        nfce._renovar(None, [EAN13], agora)  # sem arquivo: nada
        nfce._renovar(self.arq, [EAN13_B], agora)  # nada a renovar: segue

    def test_enriquecer(self):
        agora = time.time()
        self.gravar({EAN13: {"em": agora, "info": {"nome": "Do Cache Exemplo", "fonte": "SI5 Global"}}})

        def consultar(cod, abrir, timeout, si5_fn):
            if cod == EAN13_B:
                raise RuntimeError("caiu")
            return {"nome": "Novo Exemplo", "marca": "Marca", "categoria": "c-despensa"}
        itens = [{"ean": EAN13, "destino": "consumivel"}, {"ean": EAN13_B}, {"codigo": "96385074", "destino": "item"}, {"ean": "x"}]
        with mock.patch.object(nfce, "consultar_ean", side_effect=consultar) as c:
            n = nfce.enriquecer_por_ean(itens, self.arq, si5_fn=lambda cod: None)
        self.assertEqual(sorted(a.args[0] for a in c.call_args_list), sorted([EAN13_B, "96385074"]),
                         "o do cache não pergunta; com a SI5 ligada, o achado do cache vale")
        self.assertEqual(n, 2)
        self.assertEqual((itens[0]["nome"], itens[0]["ean_fonte"]), ("Do Cache Exemplo", "SI5 Global"))
        self.assertNotIn("ean_achado", itens[1], "o que caiu fica sem nome")
        self.assertEqual((itens[2]["nome"], itens[2]["marca"]), ("Novo Exemplo", "Marca"))
        self.assertNotIn("cat", itens[2])
        d = self.ler()
        self.assertIsNone(d[EAN13_B]["info"])
        self.assertTrue(d["96385074"]["si5"])


if __name__ == "__main__":
    unittest.main()
