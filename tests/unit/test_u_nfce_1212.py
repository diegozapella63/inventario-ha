"""1.212.0: na Nota fiscal, a foto do produto pelo código de barras, o Quando repor de cada consumível e o Nunca controlar
(o NCM ou um pedaço do nome). Produtos e lojas inventados."""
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
from _boot import UnitBase, server as S  # noqa: E402

XML = """<?xml version="1.0" encoding="UTF-8"?>
<nfeProc xmlns="http://www.portalfiscal.inf.br/nfe" versao="4.00">
  <NFe><infNFe Id="NFe42261212345678000190650020000999991000999990" versao="4.00">
    <ide><nNF>99999</nNF><serie>2</serie><dhEmi>2026-12-18T10:15:00-03:00</dhEmi></ide>
    <emit><CNPJ>12345678000190</CNPJ><xNome>MERCADO DE EXEMPLO</xNome></emit>
    <det nItem="1"><prod><cProd>10</cProd><cEAN>7891000100103</cEAN><xProd>CAFE TORRADO 500G</xProd><NCM>09012100</NCM><uCom>UN</uCom><qCom>1</qCom><vUnCom>24.50</vUnCom><vProd>24.50</vProd></prod></det>
    <det nItem="2"><prod><cProd>30</cProd><cEAN>SEM GTIN</cEAN><xProd>ALFACE CRESPA</xProd><NCM>07051900</NCM><uCom>UN</uCom><qCom>1</qCom><vUnCom>3.50</vUnCom><vProd>3.50</vProd></prod></det>
    <det nItem="3"><prod><cProd>31</cProd><cEAN>SEM GTIN</cEAN><xProd>PAO FRANCES KG</xProd><NCM>19059090</NCM><uCom>KG</uCom><qCom>0.5</qCom><vUnCom>16.00</vUnCom><vProd>8.00</vProd></prod></det>
    <total><ICMSTot><vNF>36.00</vNF></ICMSTot></total>
  </infNFe></NFe>
</nfeProc>"""


class _Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


class TestRegras(unittest.TestCase):
    def test_regras_e_ignorado(self):
        self.assertEqual(nfce.regras_ignorar(["alface", " Alface ", "0705.19", "x", "1", "pão francês", 7, None, "123456789"]),
                         ["alface", "070519", "pão francês"], "sem repetir; NCM de 2 a 8 números; nome com 2 letras ou mais")
        self.assertEqual(nfce.regras_ignorar("alface"), [])
        self.assertEqual(len(nfce.regras_ignorar([f"item {i}" for i in range(150)])), 100)
        it = {"nome": "Alface Crespa", "nome_original": "ALFACE CRESPA", "ncm": "07051900"}
        self.assertEqual(nfce.ignorado(it, ["0705"]), "0705", "o NCM que começa com a regra")
        self.assertEqual(nfce.ignorado(it, ["alface"]), "alface", "o nome, sem acento nem maiúscula")
        self.assertEqual(nfce.ignorado({"nome": "Pão Francês"}, ["pao frances"]), "pao frances")
        self.assertEqual(nfce.ignorado({"nome": "Calface"}, ["alface"]), "", "um pedaço no começo de uma palavra")
        self.assertEqual(nfce.ignorado({"nome": "Café"}, ["0705"]), "", "sem o NCM, a regra de NCM não pega")
        itens = [dict(it), {"nome": "Café", "ignorado": "velho"}]
        self.assertEqual(nfce.marcar_ignorados(itens, ["alface"]), 1)
        self.assertEqual([x.get("ignorado") for x in itens], ["alface", None], "o que não casa mais perde a marca")

    def test_1_214_o_ean(self):
        """1.214.0: o EAN (12 a 14 números) também entra na lista e pega o item pelo código inteiro."""
        self.assertEqual(nfce.regras_ignorar(["7891000200308", "789100020030", "12345678901234", "123456789", "1234567890123456"]),
                         ["7891000200308", "789100020030", "12345678901234"], "9 e 16 números ficam de fora")
        self.assertEqual(nfce.ignorado({"nome": "Esponja", "ean": "7891000200308"}, ["7891000200308"]), "7891000200308")
        self.assertEqual(nfce.ignorado({"nome": "Esponja", "ean": "07891000200308"}, ["7891000200308"]), "7891000200308", "com o zero do GTIN-14")
        self.assertEqual(nfce.ignorado({"nome": "Esponja", "ean": "7891000200315"}, ["7891000200308"]), "", "outro código")
        self.assertEqual(nfce.ignorado({"nome": "Esponja", "ncm": "78910002"}, ["7891000200308"]), "", "o EAN não é um começo de NCM")

    def test_ncm_do_xml_e_imagem(self):
        nota = nfce.parse_conteudo(XML)
        self.assertEqual([i.get("ncm") for i in nota["itens"]], ["09012100", "07051900", "19059090"])
        self.assertEqual(nfce.imagem_url("https://images.exemplo.org/p/1.jpg"), "https://images.exemplo.org/p/1.jpg")
        for ruim in ("http://images.exemplo.org/1.jpg", "javascript:alert(1)", "https://a b", "", None, "https://" + "a" * 400):
            self.assertEqual(nfce.imagem_url(ruim), "", ruim)

    def test_foto_pelas_bases_abertas_e_cache(self):
        def abrir(req, timeout=4):
            self.assertIn("image_front_url", req.full_url)
            return _Resp(json.dumps({"status": "success", "product": {"product_name_pt": "Café de Exemplo", "brands": "Marca X",
                                                               "image_front_url": "https://images.exemplo.org/cafe.jpg"}}).encode())
        with tempfile.TemporaryDirectory() as tmp:
            cache = os.path.join(tmp, "ean.json")
            nota = nfce.parse_conteudo(XML)
            nfce.enriquecer_por_ean(nota["itens"], cache_arq=cache, abrir=abrir)
            self.assertTrue(nota["itens"][0]["foto"])
            self.assertNotIn("foto", nota["itens"][1])
            self.assertEqual(nfce.foto_do_ean("7891000100103", cache), "https://images.exemplo.org/cafe.jpg")
            self.assertEqual(nfce.foto_do_ean("7891000100104", cache), "", "código de barras inválido")
            self.assertEqual(nfce.foto_do_ean("7891000100103", None), "")
            nota2 = nfce.parse_conteudo(XML)
            nfce.aplicar_cache_ean(nota2["itens"], cache)
            self.assertTrue(nota2["itens"][0]["foto"], "da base local, sem rede")
        si5 = {"produto": "Café", "imagem_url": "http://inseguro/1.jpg", "ncm": "0901.21.00"}
        with mock.patch("urllib.request.urlopen", return_value=_Resp(json.dumps(si5).encode())):
            r = nfce.consultar_si5("7891000100103", "tok")
        self.assertEqual((r["imagem_url"], r["ncm"]), ("", "09012100"), "só https")


class _H:
    def __init__(self, corpo=None):
        self._c = corpo or {}
        self.code = self.data = None
        self.bytes = None

    def read_body(self):
        return self._c

    def user(self):
        return "Ana"

    def send_json(self, d, code=200):
        self.code, self.data = code, d

    def send_bytes(self, code, body, ctype, headers=None):
        self.code, self.bytes, self.ctype = code, body, ctype


class TestServidor(UnitBase):
    def test_nunca_controlar_na_leitura(self):
        self.store.settings.update(itens=True, consumiveis=True)
        S.aplicar_ajustes({"nfce_ignorar": ["alface", "1905", "x"]})
        self.assertEqual(self.store.settings["nfce_ignorar"], ["alface", "1905"])
        with self.assertRaises(S.ApiError):
            S.aplicar_ajustes({"nfce_ignorar": "alface"})
        h = _H({"conteudo": XML})
        S.r_nfce_ler(h, {})
        self.assertEqual([i.get("ignorado") for i in h.data["nota"]["itens"]], [None, "alface", "1905"])
        h2 = _H({"url": "42261212345678000190650020000999991000999990"})
        S.r_nfce_abrir(h2, {})
        self.assertEqual([i.get("ignorado") for i in h2.data["nota"]["itens"]], [None, "alface", "1905"], "também da nota guardada")
        S.aplicar_ajustes({"nfce_ignorar": []})
        h3 = _H({"url": "42261212345678000190650020000999991000999990"})
        S.r_nfce_abrir(h3, {})
        self.assertEqual([i.get("ignorado") for i in h3.data["nota"]["itens"]], [None, None, None], "a lista mudou: a marca sai")

    def test_quando_repor_e_foto_ao_salvar(self):
        self.store.settings.update(itens=True, consumiveis=True)
        foto = S.save_photo({"full": "/9j/" + "A" * 200})["file"]
        h = _H({"emitente": "Mercado de Exemplo", "itens": [
            {"nome": "Café de Exemplo", "destino": "consumivel", "dur": 30, "foto": foto},
            {"nome": "Detergente de Exemplo", "destino": "consumivel", "dur": "abc", "foto": "nao-existe.jpg"},
        ]})
        S.r_nfce_salvar(h, {})
        a, b = h.data["items"]
        self.assertEqual((a.get("dur"), a.get("photos")), (30, [foto]))
        self.assertTrue(a.get("durAt"), "o Dura até conta de hoje")
        self.assertEqual((b.get("dur") or 0, b.get("photos") or []), (0, []), "duração ruim e foto que não existe ficam de fora")

    def test_foto_do_produto(self):
        with open(S.EAN_CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump({"7891000100103": {"em": int(nfce.time.time()), "info": {"nome": "Café", "imagem_url": "https://images.exemplo.org/cafe.jpg"}},
                       "7896004000015": {"em": int(nfce.time.time()), "info": {"nome": "Sem foto"}}}, f)
        jpg = b"\xff\xd8\xff" + b"0" * 4000
        with mock.patch.object(S, "fetch_image", return_value=("https://images.exemplo.org/cafe.jpg", "jpeg", (400, 400), jpg)) as fi:
            h = _H()
            S.r_nfce_foto(h, {"ean": ["7891000100103"]})
            self.assertEqual((h.code, h.ctype, h.bytes), (200, "image/jpeg", jpg))
            S.r_nfce_foto(_H(), {"ean": ["7891000100103"]})
        self.assertEqual(fi.call_count, 1, "a segunda vez vem do tmp")
        for ean in ("7896004000015", "123", ""):
            with self.assertRaises(S.ApiError) as e:
                S.r_nfce_foto(_H(), {"ean": [ean]})
            self.assertEqual(e.exception.status, 404)
        os.remove(os.path.join(S.TMP_DIR, "ean-7891000100103.img"))
        with mock.patch.object(S, "fetch_image", side_effect=S.WebError("foto pequena demais")), self.assertRaises(S.ApiError):
            S.r_nfce_foto(_H(), {"ean": ["7891000100103"]})


if __name__ == "__main__":
    unittest.main()
