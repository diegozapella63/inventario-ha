"""A CSP das páginas (seguranca.py, igual nos apps em Python): só os scripts do próprio app rodam, pelo hash."""
import base64
import glob
import hashlib
import os
import re
import sys
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = AQUI
while not glob.glob(os.path.join(RAIZ, "*", "app", "seguranca.py")) and os.path.dirname(RAIZ) != RAIZ:
    RAIZ = os.path.dirname(RAIZ)
APP = os.path.dirname(glob.glob(os.path.join(RAIZ, "*", "app", "seguranca.py"))[0])
if APP not in sys.path:
    sys.path.insert(0, APP)
import seguranca  # noqa: E402


def h(texto):
    return "'sha256-" + base64.b64encode(hashlib.sha256(texto.encode("utf-8")).digest()).decode() + "'"


def script_src(pol):
    return re.search(r"script-src ([^;]*);", pol).group(1).split()


class TestCsp(unittest.TestCase):
    def test_sem_script_na_pagina_so_os_arquivos_do_app(self):
        pol = seguranca.csp(b"<html><script src=\"app.js\"></script></html>")
        self.assertEqual(script_src(pol), ["'self'"])
        for parte in ("default-src 'self'", "object-src 'none'", "base-uri 'none'", "frame-ancestors 'self'",
                      "form-action 'self'", "img-src 'self' blob: data:;", "connect-src 'self' blob: data:;"):
            self.assertIn(parte, pol)
        self.assertNotIn("unsafe-inline';", pol.split("style-src")[0])
        self.assertEqual(seguranca.csp(), seguranca.csp(b""))

    def test_o_script_escrito_na_pagina_entra_pelo_hash(self):
        corpo = ("<script>window.a = 'Baixando…';</script>\r\n<SCRIPT type=\"module\">x()\r\n</SCRIPT>"
                 "<script type=\"application/json\">{\"a\": 1}</script><script>window.a = 'Baixando…';</script>")
        src = script_src(seguranca.csp(corpo.encode("utf-8")))
        self.assertEqual(src, ["'self'", h("window.a = 'Baixando…';"), h("x()\n")])  # o \r\n vira \n, sem repetir
        self.assertNotIn("'unsafe-inline'", src)
        self.assertNotIn("'unsafe-hashes'", src)

    def test_o_onclick_entra_pelo_hash_do_texto_que_o_navegador_le(self):
        corpo = (b"<a onclick=\"if(history.length>1){history.back();return false}\">v</a>"
                 b"<select onchange='location.replace(&quot;?a=1&amp;b=2&quot;)'></select>"
                 b"<b ONCLICK=\"x&#39;y&#x27;\"></b>")
        src = script_src(seguranca.csp(corpo))
        self.assertEqual(src, ["'self'", "'unsafe-hashes'", h("if(history.length>1){history.back();return false}"),
                               h('location.replace("?a=1&b=2")'), h("x'y'")])

    def test_mais_origens_de_imagem_e_de_conexao(self):
        pol = seguranca.csp(b"", img="https:", connect="ws: wss:")
        self.assertIn("img-src 'self' blob: data: https:;", pol)
        self.assertIn("connect-src 'self' blob: data: ws: wss:;", pol)

    def test_os_cabecalhos_de_toda_resposta(self):
        self.assertEqual(seguranca.CABECALHOS["X-Content-Type-Options"], "nosniff")
        self.assertEqual(seguranca.CABECALHOS["Cross-Origin-Resource-Policy"], "same-origin")

    def test_a_pagina_do_app_roda_com_a_csp(self):
        # cada <script> sem src da página de verdade tem o hash na política, e nada de 'unsafe-inline' nos scripts
        for nome in ("index.html",):
            for pasta in ("www", "web"):
                arq = os.path.join(APP, pasta, nome)
                if not os.path.exists(arq):
                    continue
                with open(arq, "rb") as f:
                    corpo = f.read().replace(b"%%V%%", b"1")
                src = script_src(seguranca.csp(corpo))
                self.assertNotIn("'unsafe-inline'", src)
                for m in re.finditer(rb"<script\b([^>]*)>(.*?)</script>", corpo, re.S | re.I):
                    if b"src=" in m.group(1) or b"application/json" in m.group(1):
                        continue
                    self.assertIn(h(m.group(2).replace(b"\r\n", b"\n").decode("utf-8")), src)


if __name__ == "__main__":
    unittest.main()
