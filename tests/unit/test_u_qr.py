"""O QR Code da etiqueta (qr.py): os números conhecidos da norma (ISO/IEC 18004) e a leitura de volta, feita aqui por um leitor à parte,
que confere a correção de erro de cada bloco."""
import os
import sys
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [AQUI, os.path.join(AQUI, "..", "..", "inventario", "app")]
import qr  # noqa: E402

FORMATOS_M = ("101010000010010", "101000100100101", "101111001111100", "101101101001011", "100010111111001", "100000011001110", "100111110010111", "100101010100000")


def le(m):
    """O texto de volta: o formato, a máscara, os bytes na ordem, os blocos, a correção (tem de dar zero) e o texto."""
    t = len(m)
    versao = (t - 17) // 4
    f = "".join("1" if b else "0" for b in [m[8][x] for x in (0, 1, 2, 3, 4, 5, 7, 8)] + [m[y][8] for y in (7, 5, 4, 3, 2, 1, 0)])
    f2 = "".join("1" if b else "0" for b in [m[y][8] for y in range(t - 1, t - 8, -1)] + [m[8][x] for x in range(t - 8, t)])
    assert f == f2 and m[t - 8][8], (f, f2)
    mascara = qr._MASCARAS[FORMATOS_M.index(f)]
    bits = [m[y][x] != mascara(x, y) for x, y in qr.lugares(qr._moldura(versao))]
    tudo = [sum(b << 7 - k for k, b in enumerate(bits[i:i + 8])) for i in range(0, len(bits) - 7, 8)]
    n, c = qr._BLOCOS[versao - 1], qr._CORRECAO[versao - 1]
    curto, longos = divmod(len(tudo) - n * c, n)
    tams = [curto + (k >= n - longos) for k in range(n)]
    blocos, i = [[] for _ in range(n)], 0
    for j in range(curto + 1):
        for k in range(n):
            if j < tams[k]:
                blocos[k].append(tudo[i])
                i += 1
    corr = [[] for _ in range(n)]
    for j in range(c):
        for k in range(n):
            corr[k].append(tudo[i])
            i += 1
    for d, e in zip(blocos, corr):
        for r in range(c):  # o valor do bloco inteiro em cada raiz do gerador
            v = 0
            for x in d + e:
                v = qr._vezes(v, qr._EXP[r]) ^ x
            assert v == 0, "a correção não fecha"
    s = "".join(format(x, "08b") for d in blocos for x in d)
    conta = 8 if versao < 10 else 16
    assert s[:4] == "0100"
    tam = int(s[4:4 + conta], 2)
    return bytes(int(s[4 + conta + 8 * k:12 + conta + 8 * k], 2) for k in range(tam)).decode("utf-8")


class Numeros(unittest.TestCase):
    def test_correcao_dos_exemplos_conhecidos(self):
        self.assertEqual(qr.correcao([16, 32, 12, 86, 97, 128] + [236, 17] * 5, 10), [165, 36, 212, 193, 237, 54, 199, 135, 44, 85])
        self.assertEqual(qr.correcao([32, 91, 11, 120, 209, 114, 220, 77, 67, 64, 236, 17, 236, 17, 236, 17], 10), [196, 35, 39, 119, 235, 215, 231, 226, 93, 23])

    def test_formato_e_versao(self):
        self.assertEqual([format(qr.formato(i), "015b") for i in range(8)], list(FORMATOS_M))
        self.assertEqual(format(qr._bch(7, 0x1F25, 12), "018b"), "000111110010010100")

    def test_alinhamentos_e_quanto_cabe(self):
        self.assertEqual({v: qr.alinhamentos(v) for v in (1, 2, 7, 10, 14, 32, 40)}, {
            1: [], 2: [6, 18], 7: [6, 22, 38], 10: [6, 28, 50], 14: [6, 26, 46, 66], 32: [6, 34, 60, 86, 112, 138], 40: [6, 30, 58, 86, 114, 142, 170]})
        self.assertEqual([qr._dados_da(v) for v in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 40)], [16, 28, 44, 64, 86, 108, 124, 154, 182, 216, 2334])


class LeituraDeVolta(unittest.TestCase):
    def test_o_texto_volta_igual_em_cada_tamanho(self):
        self.assertEqual([len(qr.matriz("x" * n)) for n in (1, 14, 15, 26, 27, 213, 214)], [21, 21, 25, 25, 29, 57, 61])
        for n in (0, 1, 14, 15, 62, 106, 107, 122, 152, 180, 181, 213, 214, 600):
            t = ("https://casa.exemplo:8123/a1b2c3d4_inventario/comodo/" + "abc123-" * 90)[:n]
            self.assertEqual(le(qr.matriz(t)), t, n)

    def test_acentos(self):
        self.assertEqual(le(qr.matriz("Armário da área de serviço")), "Armário da área de serviço")

    def test_nao_cabe(self):
        self.assertEqual(len(qr.matriz("y" * 2331)), 177)
        with self.assertRaises(ValueError):
            qr.matriz("y" * 2332)

    def test_as_faixas_cobrem_so_o_escuro(self):
        m = qr.matriz("https://casa.exemplo:8123/x")
        pintado = [[False] * len(m) for _ in m]
        for x, y, larg in qr.faixas(m):
            for k in range(larg):
                self.assertFalse(pintado[y][x + k])
                pintado[y][x + k] = True
        self.assertEqual(pintado, m)

    def test_os_tres_cantos_e_a_contagem(self):
        m = qr.matriz("Garagem")
        canto = ["1111111", "1000001", "1011101", "1011101", "1011101", "1000001", "1111111"]
        for x0, y0 in ((0, 0), (14, 0), (0, 14)):
            self.assertEqual(["".join("1" if m[y0 + y][x0 + x] else "0" for x in range(7)) for y in range(7)], canto)
        self.assertEqual([m[6][x] for x in range(8, 13)], [True, False, True, False, True])


if __name__ == "__main__":
    unittest.main()
