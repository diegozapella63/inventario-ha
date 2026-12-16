"""1.161.0 (o dono: "igual outros processos, devo poder substituir através de fotos, pdfs ou mensagens do whatsapp. Fazer
igual temos nos outros apps"): no Substituir, os quadrinhos «Trazer de mensagem ou foto». O app.js, o style.css, o
index.html e a prévia lidos como texto (o resto, no e2e_substituir_ia)."""
import os
import re
import unittest

RAIZ = os.path.join(os.path.dirname(__file__), "..", "..")
WEB = os.path.join(RAIZ, "inventario", "app", "web")


def ler(*partes):
    with open(os.path.join(*partes), encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n")


class Tela1161(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = ler(WEB, "app.js")
        cls.css = ler(WEB, "style.css")
        cls.html = ler(WEB, "index.html")
        cls.prev = ler(RAIZ, "preview", "preview.js")
        i = cls.js.index("function openSubstituir(it) {")
        cls.sb = cls.js[i:cls.js.index("\n  function openLinhaVenda(", i)]

    def test_os_quadrinhos_da_familia_so_com_a_ia(self):
        self.assertIn('${aiOn() ? `<div class="field imp-field" data-sb-ler><span class="lbl">${oti("scan")}Trazer de mensagem ou foto</span>', self.sb)
        for t in ('data-sb-imp="texto">${ic("paste")}<span>Colar mensagem</span>', 'data-sb-imp="arquivos">${ic("images")}<span>Escolher fotos ou PDF</span>',
                  'data-sb-imp="camera"', "<small>Precisa de endereço seguro</small>"):  # 1.186.0: o texto da família
            self.assertIn(t, self.sb)
        # 1.172.2 (o dono: "pode tirar fora todos esses comentários do app, pq já aparece no botão a informação")
        self.assertNotIn("imp-help", self.sb)
        self.assertNotIn("Em http a câmera", self.js)
        self.assertIn('<symbol id="i-paste"', self.html)

    def test_le_e_preenche_sem_gravar(self):
        for t in ('API.post("api/ai/consumivel", { texto, antigo: it.id, anexos:', 'form.nome.value = x.name || "";',
                  'input[name="sb-dur"][value="${+x.dur}"]', 'toast("Preenchido pela IA: confira e toque em Substituir")',
                  'inp.accept = "image/*,application/pdf"; inp.multiple = MULTI_PICK;', 'camera((files) => lerCom({ files }), { max: 6, title: "Digitalizar com IA" })'):
            self.assertIn(t, self.sb)
        self.assertIn('if (!t) { recusar(ta); return; }', self.sb, "a mensagem vazia é recusada")
        self.assertIn('aria-required="true"></textarea>', self.sb)

    def test_o_substituir_leva_o_que_a_ia_leu_e_as_fotos(self):
        self.assertIn('if (!id && L.lido) { extra.details = L.lido.details; if (L.lido.cat) extra.cat = L.lido.cat; extra.source = "ia"; }', self.sb)
        self.assertIn("extra.photos.push(await uploadPhoto(", self.sb)
        self.assertIn('const novas = anexos.filter((a) => a.blob)', self.sb, "as fotos, os PDFs não")
        self.assertIn('data-sb-rm="${i}" tabindex="-1"', self.sb, "o X de cada foto fora do Tab")

    def test_o_estilo_e_a_previa(self):
        self.assertRegex(self.css, r"\.imp-tiles \{ display: grid; grid-template-columns: repeat\(3, minmax\(0, 1fr\)\);")
        self.assertIn(".imp-tile {\n  min-height: 100px;", self.css, "os três da mesma altura")
        self.assertNotRegex(self.css, r"\.imp-tile[^{]*:hover", "passar o mouse não pinta nada")
        self.assertIn('path === "api/ai/consumivel"', self.prev)
        self.assertIn('source: body.source || "manual" }, false);', self.prev)


if __name__ == "__main__":
    unittest.main()
