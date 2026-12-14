"""O Baixar PDF leva a escolha do Mostrar itens (o dono: "criar opção lá em cima para mostrar os equipamentos, marcado por
padrão"): itens=0 sai sem as tabelas de cada cômodo (e sem as fotos dos itens); sem o itens, como sempre. A casa de teste."""
import re
import unittest
import zlib

from _boot import ServerCase


def textos(raw):
    out = []
    for m in re.finditer(rb"stream\n(.*?)\nendstream", raw, re.S):
        try:
            out.append(zlib.decompress(m.group(1)).decode("latin-1"))
        except zlib.error:
            pass
    return "\n".join(out)


class RelatorioSemItens(ServerCase):
    def test_itens_0_sai_sem_as_tabelas(self):
        st, h, raw = self.app.get("api/relatorio.pdf?fotos=1&itens=0")
        self.assertEqual((st, h["Content-Type"]), (200, "application/pdf"))
        t = textos(raw)
        self.assertIn("(Itens mais valiosos) Tj", t, "os gráficos ficam")
        self.assertIn("(38 itens em 6 c\xf4modos", t, "a contagem fica")
        self.assertFalse("(SAL-001) Tj" in t or "(Subtotal) Tj" in t, "sem as tabelas dos cômodos")
        self.assertFalse(b"/Subtype /Image" in raw, "sem as fotos dos itens")
        # 1.185.0: o «Valiosos sem foto» entra nos gráficos e eles passam para a 2ª página (com as tabelas, são 5)
        self.assertEqual(int(re.search(rb"/Count (\d+)", raw).group(1)), 2)

    def test_de_inicio_com_as_tabelas(self):
        for q in ("fotos=1", "fotos=1&itens=1"):
            st, _, raw = self.app.get(f"api/relatorio.pdf?{q}")
            self.assertEqual(st, 200)
            t = textos(raw)
            self.assertIn("(SAL-001) Tj", t, q)
            self.assertIn("(Subtotal) Tj", t, q)
            self.assertIn(b"/Subtype /Image", raw, q)


if __name__ == "__main__":
    unittest.main()
