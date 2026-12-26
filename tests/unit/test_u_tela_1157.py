"""1.157.0: Substituir e Arquivar um consumível na tela (o dono: "o sabonete antigo vai para arquivados… na parte de
busca eu vou poder filtrar pelo arquivados"). O app.js, o style.css, o index.html e a prévia lidos como texto: o derive
com os arquivados fora da lista, o bloco da ficha, a janela, os Arquivados (N), o tipo do Buscar e os Pareceres."""
import os
import unittest

RAIZ = os.path.join(os.path.dirname(__file__), "..", "..")
WEB = os.path.join(RAIZ, "inventario", "app", "web")


def ler(*partes):
    with open(os.path.join(*partes), encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n")


class Tela1157(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = ler(WEB, "app.js")
        cls.css = ler(WEB, "style.css")
        cls.html = ler(WEB, "index.html")
        cls.prev = ler(RAIZ, "preview", "preview.js")

    def corpo(self, inicio, n=2500):
        return self.js[self.js.index(inicio):][:n]

    def test_derive_tira_os_arquivados(self):
        self.assertIn("const vivos = S.items.filter((i) => !i.archived), arqItems = cons ? S.items.filter((i) => i.archived && i.room === cons.id) : [];", self.js)
        self.assertIn("const todos = [...items, ...arqItems]", self.js)
        self.assertIn("for (const i of todos) porId.set(i.id, i);", self.js, "a ficha de um arquivado abre")

    def test_a_ficha_e_a_janela(self):
        self.assertIn('<div class="inews iarq" data-slot="item-arq">${arqHtml(it)}</div>', self.js)
        a = self.corpo("function arqHtml(it) {")
        for t in ('"item-reativar", "archive-restore", "Voltar a usar", " primary"', '"item-substituir", "swap", "Substituir"', '"item-arquivar", "archive", "Arquivar"', "no lugar:"):
            self.assertIn(t, a)
        j = self.corpo("function openSubstituir(it) {", 14000)
        for t in ('aria-required="true"', 'recusar(form.nome)', "api/items/${encodeURIComponent(it.id)}/substitute", 'value="" checked>${icTxt("plus", "Um novo")}', 'value="" checked>${icTxt("check", "A mesma")}',
                  "onAction: () => desfazSubst(res, antes)", "guardaCampos(entry)"):
            self.assertIn(t, j)
        d = self.corpo("async function desfazSubst(res, antes) {", 900)
        self.assertIn("if (res.criado) {", d)
        self.assertIn('else if (antes) { r = await API.post("api/items/bulk", { items: [antes] });', d)  # 1.226.0: volta como estava, com o dia em que foi arquivado
        for c in ('case "item-substituir": if (item) openSubstituir(item); break;', 'case "item-arquivar": if (item) arquivarItem(item, true); break;',
                  'case "item-reativar": if (item) arquivarItem(item, false); break;'):
            self.assertIn(c, self.js)
        self.assertIn('<symbol id="i-swap"', self.html)
        self.assertIn(":is(.ivenda, .iarq, .iemp) .venda-b { display: grid", self.css)

    def test_arquivados_no_fim_no_buscar_e_nos_pareceres(self):
        self.assertIn('<details class="news-out arquivados"', self.js)
        self.assertIn("Arquivados (${int(its.length)})", self.js)
        self.assertIn('D.arqItems.length && ["arquivados", "Consumíveis arquivados"]', self.js)
        self.assertIn('else if (tipo === "arquivados") list = D.arqItems;', self.js)
        self.assertIn('<details class="news-out par-arq"', self.js)
        self.assertIn("const arq = D.arqItems.filter((it) => res[it.id])", self.js)

    def test_a_previa_imita_o_servidor(self):
        self.assertIn("(archive|substitute)$/", self.prev)
        self.assertIn("return { antigo: clone(it), novo: clone(nv), criado, reativado, rev: bump() };", self.prev)


class PapelDaFolha(unittest.TestCase):
    """1.157.0 (o dono: "respeitar a config. da folha, se a folha é lisa, com essas linhas, etc... isso é tudo
    configurado no bloco"): o papel e a letra do bloco do MemorIA na folha da ficha."""

    def test_o_servidor_guarda_o_papel_e_a_letra(self):
        from _boot import server as S
        out = {"anotacoes": [
            {"bloco_id": "b1", "bloco": "Geladeira", "papel": "quadriculado", "letra": "normal", "texto": "Ana trocou o filtro."},
            {"bloco_id": "b2", "bloco": "Rex", "papel": "pontilhado", "letra": "mao"},
            {"bloco_id": "b3", "bloco": "Aurora", "papel": "liso"},
            {"bloco_id": "b4", "bloco": "Velho"},
            {"bloco_id": "b5", "bloco": "Errado", "papel": "<b>", "letra": 1}]}
        got = [(a["papel"], a["letra"]) for a in S.memoria_anotacoes(out)]
        self.assertEqual(got, [("quadriculado", "normal"), ("pontilhado", "mao"), ("liso", "mao"), ("pautado", "mao"), ("pautado", "mao")],
                         "sem o papel (um MemorIA de antes) ou fora da lista, o pautado; a letra, à mão")

    def test_a_folha_com_a_classe_do_papel(self):
        js = ler(WEB, "app.js")
        self.assertIn('const PAPEIS = ["pautado", "quadriculado", "pontilhado", "liso"];', js)
        self.assertIn('const papel = PAPEIS.includes(a.papel) ? a.papel : "pautado";', js)
        self.assertIn('<div class="folha papel-${papel}${a.letra === "normal" ? " normal" : ""}', js)

    def test_o_css_de_cada_papel_e_a_letra(self):
        css = ler(WEB, "style.css")
        for t in (".folha:not(.papel-pautado)::before { content: none; }", ".folha.papel-quadriculado {", ".folha.papel-pontilhado { background: radial-gradient(",
                  ".folha.papel-liso { background: var(--surface-2); }", '.folha:not(.normal) .folha-t, .folha:not(.normal) .folha-x { font-family: "Caveat",',
                  '@font-face { font-family: "Caveat"; src: url("fonts/caveat.woff2") format("woff2");'):
            self.assertIn(t, css)
        self.assertTrue(os.path.isfile(os.path.join(WEB, "fonts", "caveat.woff2")))
        self.assertTrue(os.path.isfile(os.path.join(WEB, "fonts", "OFL-Caveat.txt")), "a licença da fonte vai junto")
        self.assertIn("family=Caveat:wght@400;700", ler(RAIZ, "tools", "build_preview.py"), "na prévia, do Google Fonts")


if __name__ == "__main__":
    unittest.main()
