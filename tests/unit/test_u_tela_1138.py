"""1.138.0: o app.js, o style.css, o teclas.js e o selectsheet.js lidos como texto.

- «O contorno do foco só com o teclado» (o dono: "percebi que o foco em vários campos fica muito estranho"): o teclas.js
  marca o jeito da última mexida no data-foco do <html>; o CSS só desenha o contorno com o teclado, na cor do app, sem
  mudar os cantos do elemento, e por dentro nas linhas de lista.
- «Passar o mouse não pinta nada» (o dono: "olha a borda quando passo com mouse… revisar todos os apps"): nenhum :hover
  do CSS pinta (fundo, borda, contorno, sombra, filtro ou cor), fora as linhas da barra lateral.
- O InventarIA: o Catalogar itens com IA do alto na cor do app; no cômodo, o Adicionar item e o Catalogar só no alto, a
  busca com o Abrir tudo e o Fechar tudo, o Agrupar por logo embaixo e as fotos depois; a janela do item sem o Conversar;
  no Catalogar, a Zona embaixo do Cômodo; a busca de foto da internet com «Procurar»; no Agora, o Abrir tudo dos cartões.
"""
import os
import re
import unittest

WEB = os.path.join(os.path.dirname(__file__), "..", "..", "inventario", "app", "web")


def ler(nome):
    with open(os.path.join(WEB, nome), encoding="utf-8") as f:
        return f.read()


# o que um :hover pode fazer: o cursor, o sublinhado de um link e mostrar um botão escondido (a opacidade)
PODE = {"cursor", "text-decoration", "text-decoration-line", "text-underline-offset", "opacity"}
LATERAL = re.compile(r"\.nav a:hover|\.side-room:hover|button\.side-room:hover")


def hovers(css):
    """Cada regra com :hover: (seletor, [propriedades])."""
    for m in re.finditer(r":hover", css):
        i = m.start()
        a = max(css.rfind("}", 0, i), css.rfind("{", 0, i), css.rfind(";", 0, i), css.rfind("`", 0, i))
        b = css.find("{", i)
        c = css.find("}", b)
        sel = " ".join(css[a + 1:b].split())
        props = [p.split(":")[0].strip() for p in css[b + 1:c].split(";") if ":" in p]
        yield sel, props


class Tela1138(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js, cls.css, cls.teclas, cls.ss = ler("app.js"), ler("style.css"), ler("teclas.js"), ler("selectsheet.js")

    # -- o foco
    def test_o_teclas_marca_o_jeito_da_ultima_mexida(self):
        self.assertIn('window.addEventListener("pointerdown", () => marcarFoco("ponteiro"), true);', self.teclas)
        self.assertIn('if (e.key === "Tab" || (/^(Arrow|Page)|^(Home|End)$/.test(e.key) && !escrevendo(ativo()))) marcarFoco("teclado");', self.teclas)
        self.assertIn("for (const el of [document.documentElement, r && r.host])", self.teclas)
        # da busca para a lista de resultados, pela seta: o teclado
        self.assertRegex(self.teclas, r'marcarFoco\("teclado"\);[^\n]*\n\s*L\[0\]\.focus\(\);')

    def test_o_contorno_so_com_o_teclado(self):
        self.assertIn(":focus-visible { outline: 2px solid var(--focus); outline-offset: 2px; }", self.css)
        self.assertNotRegex(self.css, r"\n:focus-visible \{[^}]*border-radius")  # os cantos são os do elemento
        self.assertIn("--focus: var(--a-text);", self.css)  # na cor do app, também no tema claro
        self.assertFalse("--focus: #" in self.css, "o --focus sempre na cor do app")
        guarda = self.css[self.css.index('html:not([data-foco="teclado"]) :focus-visible,'):]
        guarda = guarda[:guarda.index("}") + 1]
        for sel in (".switch input:focus-visible + .track", ".chip:has(input:focus-visible)", ".sw:has(input:focus-visible)"):
            with self.subTest(sel=sel):
                self.assertIn(f'html:not([data-foco="teclado"]) {sel}', guarda)
        self.assertIn("{ outline: none !important; }", guarda)
        # nas linhas de lista, por dentro
        self.assertRegex(self.css, r"\.irow:focus-visible, \.rrow:focus-visible, \.menu-row:focus-visible[^{]*\{ outline-offset: -2px; \}")

    def test_a_caixa_de_selecao_tambem(self):
        self.assertIn('html[data-foco="teclado"] .ss-opt:focus-visible{background:var(--ss-soft2)}', self.ss)
        self.assertIn('html:not([data-foco="teclado"]) .ss-wrap :focus-visible{outline:none}', self.ss)

    # -- passar o mouse
    def test_passar_o_mouse_nao_pinta_nada(self):
        for nome, css in (("style.css", self.css), ("selectsheet.js", self.ss)):
            for sel, props in hovers(css):
                if LATERAL.search(sel):
                    continue
                with self.subTest(arquivo=nome, sel=sel):
                    self.assertEqual([p for p in props if p not in PODE], [])

    # -- o alto das telas e o cômodo
    def test_o_catalogar_esta_dentro_do_adicionar(self):
        # 1.165.0: Catalogar itens com IA saiu da barra do alto e fica dentro do menu Adicionar
        top = self.js[self.js.index("function renderTop()"):self.js.index("// ------------------------------------------------------------------ renderização das telas")]
        self.assertNotIn('data-act="catalog"', top)
        self.assertIn('["catalog", "scan", "Catalogar itens com IA"', self.js)

    def test_no_comodo_o_adicionar_e_o_catalogar_so_no_alto(self):
        top = self.js[self.js.index("function renderTop()"):self.js.index("// ------------------------------------------------------------------ renderização das telas")]
        self.assertNotIn('r.name !== "room" ? `<div class="top-actions">', top)
        # 1.186.0: o botão do alto sempre Adicionar, com a ação da tela (o addAqui); no cômodo, o menu com o cômodo
        self.assertIn('${aq.act === "add-menu" && r.name === "room" ? ` data-room="${esc(r.id)}"` : ""}', top)
        sala = self.js[self.js.index("function viewRoom(id, zona"):self.js.index("function zonesHtml(id)")]
        acoes = sala[sala.index('<section class="rhead">'):sala.index("</section>")]
        self.assertNotIn('data-act="item-new"', acoes)
        self.assertNotIn('data-act="catalog"', acoes)
        self.assertNotIn('data-act="room-edit"', acoes)  # o Editar cômodo é o lápis da linha, em Mais › Cômodos
        self.assertFalse("so-pc" in self.css, "sem o .so-pc no CSS")

    def test_no_comodo_a_busca_o_agrupar_e_as_fotos(self):
        sala = self.js[self.js.index("function viewRoom(id, zona"):self.js.index("function zonesHtml(id)")]
        busca, agrupar, fotos = sala.index('data-input="room-filter"'), sala.index('agruparHtml("comodo-agrupar"'), sala.index('<div class="strip"')
        self.assertLess(busca, agrupar)
        self.assertLess(agrupar, fotos)
        # 1.148.0: o Abrir tudo ao lado do Procurar do cômodo; sem a busca (6 itens ou menos), na linha da contagem
        self.assertIn('"Procurar neste cômodo", roomFilter[id])}${dobrarGrupos("#zones")}</div>', sala)
        zonas = self.js[self.js.index("function zonesHtml(id)"):self.js.index("const comodoOpcoes")]
        self.assertIn('${all.length > 6 ? "" : dobrarGrupos("#zones")}<button type="button" class="sel-go" data-act="sel-start">', zonas)
        self.assertNotIn("agruparHtml(", zonas)

    def test_a_janela_do_item_sem_o_conversar(self):
        ficha = self.js[self.js.index("function itemSheetHtml(it)"):]
        ficha = ficha[:ficha.index('<div class="dlg-b">')]
        self.assertNotIn('data-act="chat"', ficha)
        self.assertFalse("Conversar sobre este item" in self.js, "sem o Conversar sobre este item")

    def test_no_catalogar_a_zona_embaixo_do_comodo(self):
        cat = self.js[self.js.index("async function openCatalog("):self.js.index("const setFile = async (files)")]
        self.assertNotIn('<div class="${zonesUse ? "row2" : ""}">', cat)
        self.assertRegex(cat, r'\$\{roomField\(C\.room, \["", "A IA escolhe"\]\)\}\n\s*\$\{zonesUse \? `<div class="field"><label for="c-zone">Zona</label>')  # 1.211.0: sem o (opcional)

    def test_a_busca_de_foto_diz_procurar(self):
        m = re.search(r'<input id="wq"[^>]*>', self.js)
        self.assertIn('placeholder="Procurar"', m.group(0))
        self.assertIn('aria-label="Procurar foto na internet"', m.group(0))
        self.assertIn('<label class="wq-campo">${ic("search", "sm")}', self.js)

    def test_no_agora_o_abrir_tudo_dos_cartoes(self):
        # 1.148.0: ao lado do Procurar do Agora, na .busca-linha.home-busca
        home = self.js[self.js.index('<div class="busca-linha home-busca">'):]
        self.assertIn('<button type="button" class="dobrar-tudo" data-cabecas="section.sec[id] > .sec-h h2" data-escopo="#view" data-min="1" hidden></button>', home[:900])
        self.assertLess(home.index("dobrar-tudo"), home.index('id="home-comodos"'))


if __name__ == "__main__":
    unittest.main()
