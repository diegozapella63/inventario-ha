"""1.226.0 (IN-R05), a etiqueta com QR Code (inventario/app/etiqueta.py): o endereço que o QR Code abre, o nome na maior letra que cabe,
as folhas de cada tamanho e o QR Code lido de volta do próprio PDF; e as rotas, com o endereço do Home Assistant de mentira."""
import re
import unittest
import zlib
from unittest import mock

from _boot import UnitBase, server as S
import etiqueta as E
import qr


def desenho(raw):
    """O texto e os desenhos de cada página do PDF."""
    out = []
    for m in re.finditer(rb"stream\n(.*?)\nendstream", raw, re.S):
        try:
            out.append(zlib.decompress(m.group(1)).decode("latin-1"))
        except zlib.error:
            pass
    return out


def escuros(pagina):
    """Os retângulos escuros (os quadradinhos do QR Code) de uma página: [(x, y de cima, largura)]."""
    achados = []
    for m in re.finditer(r"0\.078 0\.102 0\.133 rg ([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+) re", pagina):
        x, b, w, h = (float(v) for v in m.groups())
        achados.append((x, 841.89 - b - h, w))
    return achados


def le_qr(rets, lado):
    """A matriz de volta: o canto e o tamanho do quadradinho saem dos próprios retângulos."""
    x0, y0 = min(r[0] for r in rets), min(r[1] for r in rets)
    u = (max(r[0] + r[2] for r in rets) - x0) / lado
    m = [[False] * lado for _ in range(lado)]
    for x, y, w in rets:
        for k in range(round(w / u)):
            m[round((y - y0) / u)][round((x - x0) / u) + k] = True
    return m, x0, y0, u


class Endereco(unittest.TestCase):
    def test_so_o_protocolo_o_nome_e_a_porta(self):
        for v, quer in (("https://casa.exemplo.com/", "https://casa.exemplo.com"), (" http://192.168.1.10:8123 ", "http://192.168.1.10:8123"),
                        ("http://homeassistant:8123", "http://homeassistant:8123"), ("http://[fd00::1]:8123", "http://[fd00::1]:8123"),
                        ("https://casa.exemplo.com/lovelace", ""), ("ftp://casa.exemplo.com", ""), ("javascript:alert(1)", ""), ("https://a b.com", ""),
                        ("https://pessoa:senha@casa.exemplo.com", ""), ("https://casa.exemplo.com?x=1", ""), (None, ""), ("", "")):
            self.assertEqual(E.endereco_limpo(v), quer, v)

    def test_o_que_so_abre_em_casa(self):
        for v in ("http://192.168.1.10:8123", "http://10.0.0.2", "http://homeassistant.local:8123", "http://homeassistant:8123", "http://casa.lan", "http://[fd00::1]:8123"):
            self.assertTrue(E.so_em_casa(v), v)
        for v in ("https://casa.exemplo.com", "https://abc.ui.nabu.casa", "http://8.8.8.8:8123"):
            self.assertFalse(E.so_em_casa(v), v)

    def test_a_ordem_sem_repetidos_e_sem_o_do_proprio_aparelho(self):
        self.assertEqual(E.enderecos(None, "http://192.168.1.10:8123", "https://casa.exemplo.com"),
                         [{"url": "https://casa.exemplo.com", "casa": False}, {"url": "http://192.168.1.10:8123", "casa": True}], "o que abre fora de casa primeiro")
        self.assertEqual(E.enderecos("https://Casa.exemplo.com/", "https://casa.exemplo.com", ""), [{"url": "https://Casa.exemplo.com", "casa": False}], "o mesmo endereço conta uma vez")
        self.assertEqual(E.enderecos("http://localhost:8123", "http://127.0.0.1:8123", "http://0.0.0.0:8123", "http://[::1]:8123", "http://x.localhost"), [], "num celular, abriria o celular")

    def test_o_link(self):
        self.assertEqual(E.link("https://casa.exemplo.com", "/app/a1b2c3d4_inventario", "deposito"), "https://casa.exemplo.com/app/a1b2c3d4_inventario/comodo/deposito")
        self.assertEqual(E.link("http://h", "/app/x_inventario", "deposito", "Caixa nº 2/3 ção"), "http://h/app/x_inventario/comodo/deposito/zona/Caixa%20n%C2%BA%202%2F3%20%C3%A7%C3%A3o")


class Nome(unittest.TestCase):
    def test_a_maior_letra_que_cabe(self):
        self.assertEqual(E.cabe("Sala", 100, 60, 25, 10), (25, ["Sala"]))
        t, linhas = E.cabe("Eletrodomésticos", 100, 60, 25, 10)
        self.assertEqual(linhas, ["Eletrodomésticos"], "a palavra não se parte")
        self.assertTrue(10 <= t < 25 and E.pdf.largura("Eletrodomésticos", t, True) <= 100, t)
        self.assertLessEqual(len(E.cabe("Prateleira de cima, à esquerda", 108, 100, 25, 10)[1]), 3, "em até 3 linhas enquanto a letra é grande")

    def test_o_que_nao_cabe_sai_cortado(self):
        t, linhas = E.cabe("palavra " * 40, 60, 30, 15, 7)
        self.assertEqual((t, len(linhas)), (7, 3))
        self.assertTrue(linhas[-1].endswith("…"), linhas)
        self.assertTrue(E.cabe("x" * 80, 60, 30, 15, 7)[1][0].endswith("…"), "a palavra mais comprida que a etiqueta")


class Folha(unittest.TestCase):
    ETQ = [{"nome": "Depósito", "codigo": "DEP", "url": "https://casa.exemplo.com/app/a1b2c3d4_inventario/comodo/deposito"},
           {"nome": "Caixa de Natal", "comodo": "Depósito", "codigo": "DEP", "url": "https://casa.exemplo.com/app/a1b2c3d4_inventario/comodo/deposito/zona/Caixa%20de%20Natal"}]

    def test_quantas_por_folha(self):
        self.assertEqual({t: E.por_folha(t) for t in E.TAMANHOS}, {"pequena": 21, "media": 8, "grande": 2})
        for tam, quantas, folhas in (("pequena", 10, 1), ("pequena", 11, 2), ("media", 4, 1), ("media", 5, 2), ("grande", 1, 1), ("grande", 2, 2)):
            ps = desenho(E.gerar_pdf(self.ETQ, tam, quantas))
            self.assertEqual(len(ps), folhas, (tam, quantas))
            self.assertEqual(sum(p.count("(DEP) Tj") for p in ps), quantas * 2, "o código em cada uma")

    def test_o_qr_code_lido_do_pdf_e_a_margem_clara(self):
        for tam, ((lw, lh, cols, lins, _, _), _) in E.TAMANHOS.items():
            for e in self.ETQ:
                m = qr.matriz(e["url"])
                pagina = desenho(E.gerar_pdf([e], tam))[0]
                lido, x0, y0, u = le_qr(escuros(pagina), len(m))
                self.assertEqual(lido, m, f"{tam}: o QR Code do PDF é o do endereço")
                self.assertGreaterEqual(u / E.MM, 0.45, f"{tam}: o quadradinho não fica pequeno demais para a câmera")
                # 4 quadradinhos claros em volta: nem a borda da etiqueta nem o texto entram ali
                ex = (595.28 - (cols * lw + (cols - 1) * E.VAO) * E.MM) / 2
                ey = (841.89 - lins * lh * E.MM) / 2
                fim_x, fim_y = x0 + len(m) * u, y0 + len(m) * u
                folga = 4 * u - 0.05
                self.assertTrue(ex + lw * E.MM - fim_x >= folga and y0 - ey >= folga and ey + lh * E.MM - fim_y >= folga, f"{tam}: dentro da etiqueta")
                for t in re.finditer(r"/F([12]) ([\d.]+) Tf [\d. ]+ rg ([\d.]+) ([\d.]+) Td \((.*?)\) Tj", pagina):
                    texto = t[5].encode("latin-1").decode("cp1252")
                    self.assertLessEqual(float(t[3]) + E.pdf.largura(texto, float(t[2]), t[1] == "2"), x0 - folga, f"{tam}: «{texto}» longe do QR Code")

    def test_a_zona_diz_o_comodo(self):
        p = desenho(E.gerar_pdf(self.ETQ, "media"))[0]
        self.assertIn("(Caixa de) Tj", p)
        self.assertEqual(p.count("(Dep\xf3sito) Tj"), 2, "o nome do cômodo na etiqueta dele e embaixo da zona")


class Resposta:
    """O que a rota mandou."""

    def send_json(self, obj, status=200):
        self.json = obj

    def send_bytes(self, status, body, ctype, headers):
        self.pdf, self.ctype, self.headers = body, ctype, headers


class Rotas(UnitBase):
    def setUp(self):
        super().setUp()
        p = mock.patch.dict(S.os.environ, {"INV_HOST": "a1b2c3d4-inventario"})
        p.start()
        self.addCleanup(p.stop)
        self.zonas = ["Caixa de Natal", "caixa de natal", "Prateleira"]
        with S.STORE.lock:
            for i, z in zip(self.items_in("cozinha"), self.zonas):
                i["zone"] = z

    def pede(self, **q):
        h = Resposta()
        S.r_etiqueta_pdf(h, {"comodo": ["cozinha"], "endereco": ["https://casa.exemplo.com"], **{k: v if isinstance(v, list) else [v] for k, v in q.items()}})
        return h

    def enderecos(self, conf, aqui=""):
        h = Resposta()
        falha = S.ApiError(504, "sem resposta") if conf is None else None
        with mock.patch.object(S, "ha_request", side_effect=falha, return_value=conf) as ha:
            S.r_etiqueta(h, {"aqui": [aqui]} if aqui else {})
        return h.json["enderecos"], ha

    def test_os_enderecos_do_home_assistant(self):
        achados, ha = self.enderecos({"external_url": "https://casa.exemplo.com", "internal_url": "http://homeassistant.local:8123"}, "http://192.168.1.10:8123")
        self.assertEqual([e["url"] for e in achados], ["https://casa.exemplo.com", "http://192.168.1.10:8123", "http://homeassistant.local:8123"])
        self.assertEqual([e["casa"] for e in achados], [False, True, True])
        self.assertEqual(ha.call_args[0], ("GET", "/config"))
        self.assertEqual(self.enderecos(None, "https://casa.exemplo.com")[0], [{"url": "https://casa.exemplo.com", "casa": False}], "sem resposta do Home Assistant, o de por onde a pessoa entrou")
        self.assertEqual(self.enderecos(["?"])[0], [])
        self.assertEqual(self.enderecos({"external_url": None, "internal_url": None}, "http://127.0.0.1:8099")[0], [], "nenhum que sirva")

    def test_fora_do_home_assistant_nenhum(self):
        with mock.patch.dict(S.os.environ, {"INV_HOST": "computador"}):
            achados, ha = self.enderecos({"external_url": "https://casa.exemplo.com"})
            self.assertEqual((achados, ha.called), ([], False))
            self.assertApiError(400, self.pede, msg_part="endereço do Home Assistant")

    def test_a_do_comodo_e_as_das_zonas(self):
        h = self.pede()
        self.assertEqual((h.ctype, h.headers["Content-Disposition"]), ("application/pdf", 'attachment; filename="etiqueta-cozinha.pdf"'))
        self.assertEqual("".join(desenho(h.pdf)).count("(COZ) Tj"), 1)
        h = self.pede(zona="Prateleira", quantas="3", tamanho="pequena")
        t = "".join(desenho(h.pdf))
        self.assertEqual((h.headers["Content-Disposition"], t.count("(Prateleira) Tj"), t.count("(COZ) Tj")), ('attachment; filename="etiqueta-prateleira.pdf"', 3, 3))
        h = self.pede(zona=["Prateleira", "Caixa de Natal"], inteiro="1")
        t = "".join(desenho(h.pdf))
        self.assertEqual((h.headers["Content-Disposition"], t.count("(COZ) Tj")), ('attachment; filename="etiqueta-cozinha.pdf"', 3), "o cômodo e as duas zonas")

    def test_a_zona_pelo_nome_exato_ou_sem_os_acentos(self):
        with mock.patch.object(S.etiqueta, "gerar_pdf", return_value=b"%PDF") as g:
            self.pede(zona="caixa de natal")
            self.assertEqual([e["nome"] for e in g.call_args[0][0]], ["caixa de natal"], "duas zonas com o mesmo nome em maiúsculas e minúsculas")
            self.pede(zona=["PRATELEIRA", "Prateleira"])
            self.assertEqual([(e["nome"], e["comodo"], e["codigo"], e["url"]) for e in g.call_args[0][0]],
                             [("Prateleira", "Cozinha", "COZ", "https://casa.exemplo.com/app/a1b2c3d4_inventario/comodo/cozinha/zona/Prateleira")], "a mesma zona conta uma vez")

    def test_o_que_a_rota_recusa(self):
        self.assertApiError(404, self.pede, comodo="nada", msg_part="cômodo não existe")
        self.assertApiError(404, self.pede, zona="Sótão", msg_part="zona não existe")
        self.assertApiError(400, self.pede, tamanho="gigante", msg_part="tamanho")
        self.assertApiError(400, self.pede, endereco="https://casa.exemplo.com/x", msg_part="endereço do Home Assistant")
        for q in ("0", "201", "dez", "-1"):
            self.assertApiError(400, self.pede, quantas=q, msg_part="1 a 200")
        self.assertApiError(400, self.pede, zona=["Prateleira", "Caixa de Natal"], quantas="101", msg_part="1 a 200")

    def test_o_comodo_dos_bens_e_dos_consumiveis_nao_tem_etiqueta(self):
        with S.STORE.lock:
            S.STORE.data["rooms"].append({"id": "bens", "name": "Bens", "code": "BEM", "kind": "bens", "photos": [], "order": 99})
        self.assertApiError(404, self.pede, comodo="bens", msg_part="cômodo não existe")


if __name__ == "__main__":
    unittest.main()
