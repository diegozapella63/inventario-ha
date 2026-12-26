"""1.172.0 (o dono, com o print de um consumível: "deixa o - ao lado do + e o texto ao lado esquerdo do -"; com os prints dos
Itens, dos Bens, dos Consumíveis e do Buscar: "separar em duas colunas também nessas abas", "aqui também no inventaria
quebrar em 2 colunas"; com o das Rotinas da CronologIA: "adicionar lá no canto direito um botão para abrir a edição", "mesma
coisa na aba itens, na aba buscar, na aba bens, e consumíveis"): o Dura até, o − e o + lado a lado; as listas em duas
colunas a partir de 1200 px; o lápis no fim de cada linha."""
import os
import re
import unittest

WEB = os.path.join(os.path.dirname(__file__), "..", "..", "inventario", "app", "web")


def ler(nome):
    with open(os.path.join(WEB, nome), encoding="utf-8") as f:
        return f.read()


class Tela1172(unittest.TestCase):
    def setUp(self):
        self.js = ler("app.js")
        self.css = ler("style.css")
        ini = self.js.index("function itemRow")
        self.row = self.js[ini:self.js.index("\n  }\n", ini)]  # até o fim da função

    def test_texto_menos_e_mais_lado_a_lado(self):
        # 1.174.2: a data (o ivBtn) vai para a linha do nome; o − e o + continuam lado a lado, nos botões de baixo
        self.assertIn('bt("dur-menos", "minus", "Um dia a menos", " so-ic") + bt("dur-mais", "plus", "Um dia a mais", " so-ic")', self.row)
        self.assertIn('${ivBtn}<div class="iacts durs">${passos}${bt("linha-comprei"', self.row)
        self.assertIn(".iacts.durs:not(.grande) .iv { justify-items: end; text-align: right; }", self.css)

    def test_lapis_no_fim_de_cada_linha(self):
        self.assertIn("editar = acoes", self.row)
        self.assertIn('bt("item-edit", "edit", `Editar ${it.name}`, " ia-edit so-ic")', self.row)
        for fim in ("${subst}${compra}${lapis}</div>", '" ia-dmenu so-ic")}${lapis}</div>', "${acts}${lapis}</div>"):
            self.assertIn(fim, self.row)
        # no Buscar (sem os botões da venda), só o lápis; 1.223.0: no Consumíveis acabando do Agora, a linha dos Consumíveis inteira
        self.assertIn('<div class="iacts">${lapis}</div></li>', self.row)
        self.assertIn('return acaoCard("cons", its.length, `<ul class="ilist">${its.map((it) => itemRow(it, { mode: "cons", acoes: true })).join("")}</ul>`', self.js)
        self.assertIn("itemRow(it, { toks, acoes: itens, editar: true })", self.js)
        # a seleção continua sem botões
        self.assertNotIn("editar", self.js[self.js.index("pick: marca.has(it)") - 80:self.js.index("pick: marca.has(it)") + 80])
        self.assertIn('case "item-edit": if (item) openEditor({ item }); break;', self.js)

    def test_duas_colunas_a_partir_de_1200px(self):
        bloco = self.css[self.css.index("/* 1.172.0 (o dono, com o print dos Itens"):]
        # 1.216.0: as Vendas, com quatro botões em toda linha, ficam em uma coluna
        # 1.223.0: o cartão Consumíveis acabando do Agora também; 1.224.0: e o Garantias vencendo; 1.227.0: e o Pilhas fracas; a
        # lista dos aparelhos do Home Assistant (ap-l) tem as colunas dela
        sel = ":where(.zone:not(.fechada), #results, .mscreen.bens, #home-cons, #home-pilhas, #home-garantias) > .ilist:not(.rooms, .ap-l, .vendas *)"
        self.assertLess(bloco.index("@media (min-width: 1200px) {"), bloco.index(sel))
        self.assertIn(sel + " {\n    display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); column-gap: 0;", bloco.replace("\r\n", "\n"))
        # a linha em pé entre as colunas e o vão de cada lado
        self.assertIn(sel + " > li:nth-child(odd) { padding-left: 0; padding-right: 14px; box-shadow: inset -1px 0 0 var(--line); }", bloco)
        self.assertIn(sel + " > li:nth-child(even) { padding-left: 14px; padding-right: 0; }", bloco)
        self.assertIn(sel + " > li:only-child { grid-column: 1 / -1; padding-right: 0; box-shadow: none; }", bloco)  # 1.216.0: sozinho, a largura toda
        # a última linha do cartão sem a linha de baixo; fora do cartão, o último sozinho com a linha até o fim
        self.assertIn(".zone > .ilist:not(.rooms, .ap-l, .vendas *) > li:nth-last-child(2):nth-child(odd) { border-bottom: 0; }", bloco)
        self.assertIn(":is(#home-cons, #home-pilhas, #home-garantias) > .ilist > li:nth-last-child(2):nth-child(odd), #home-garantias > .ilist > li:last-child { border-bottom: 0; }", bloco)
        self.assertRegex(bloco, re.escape("li:nth-child(odd):last-child:not(:first-child)::after {") + r"\s*content: \"\"; position: absolute; left: 100%;")
        # um grupo fechado continua fechado (o :where não passa por cima do display: none)
        self.assertIn(".dobra-z.fechada > .ilist { display: none; }", self.css)
        self.assertNotIn(":is(.zone", bloco)
        # a linha estreita: o ⋯ da venda e o consumível em duas linhas
        self.assertIn("container: linha / inline-size;", bloco)
        # 1.190.0: os botões da venda só com o ícone cabem até 420px (antes, o ⋯ já com 700px)
        for q in (420, 540):
            self.assertIn(f"@container linha (max-width: {q}px) {{", bloco)
        self.assertNotIn("@container linha (max-width: 700px)", bloco)
        self.assertIn("li.ia-li:has(> .iacts.durs) > .irow { flex: 1 0 100%;", bloco)
        # os Cômodos (a lista que se arrasta) ficam numa coluna
        self.assertIn(".ilist:not(.rooms,", sel)

    def test_resumo_em_cartoes_com_icones(self):
        # o dono, com o print do alto do Relatório: "deixar em forma de cards separados com icones, igual voce fez nos outros apps"
        self.assertIn('const kpiCard = (icone, nome, valor, sub = "", cls = "", roda = "") =>', self.js)
        self.assertIn('<span class="kpi-ic" aria-hidden="true">${ic(icone)}</span><span class="kpi-t">${nome}</span><b>${valor}</b>', self.js)
        # o alto do Relatório e o Resumo dos Gráficos com os cartões
        self.assertIn('<div class="kpis rtotal" style="${kpiN(', self.js)  # 1.216.0: com as letras do número mais comprido
        for icone, nome in (("wallet", 'nb ? "Na casa" : "Patrimônio"'), ("package", '"Itens"'), ("rooms", '"Cômodos"'), ("home", '"Bens"'), ("drop", '"Consumíveis"')):
            self.assertIn(f'kpiCard("{icone}", {nome},', self.js)
        for icone in ("tag", "image"):
            self.assertIn(f'kpiCard("{icone}", ', self.js)
        self.assertNotIn("const stat = (label, value", self.js)
        # cada número num cartão (a borda, o fundo e os cantos), o ícone num quadrado na cor do app
        self.assertRegex(self.css, r"\.kpi \{[^}]*padding: 12px 14px; border-radius: 14px; background: var\(--surface-2\); border: 1px solid var\(--line\);")
        self.assertIn(".kpi-ic { width: 30px; height: 30px; border-radius: 9px;", self.css)
        # 1.216.0: a última linha também vai até a borda
        self.assertIn("@media (min-width: 700px) { .report .rtotal { display: flex; flex-wrap: wrap; } .report .rtotal > .kpi { flex: 1 1 150px; } }", self.css)

class Anel1172(unittest.TestCase):
    """O dono, com a Rotina da casa da CronologIA: "deixa aquela mesma vibe ali do 3/5 do remédios… isso vale para todos
    esses cards que tem quantidade X de X": o «Com foto» dos Gráficos com o anel, no lugar do «12 de 30»."""

    def test_com_foto_com_o_anel(self):
        js, css = ler("app.js"), ler("style.css")
        self.assertIn('kpiCard("image", "Com foto", pctTxt(c.photos, c.items.length), "", "", anel(c.photos, c.items.length))', js)
        self.assertNotIn("${int(c.photos)} de ${int(c.items.length)}", js)
        self.assertIn('role="img" aria-label="${int(feitos)} de ${int(total)}"', js)
        self.assertIn("<b>${rot}</b></span>", js)
        for regra in (".anel { position: relative; width: 44px; height: 44px;", ".anel.ok .a-fg { stroke: var(--ok); }",
                      ".kpi.com-anel > .anel { grid-column: 3; grid-row: 2;", ".kpi.com-anel .kpi-t { grid-column: 2 / -1; }"):
            self.assertIn(regra, css)


if __name__ == "__main__":
    unittest.main()


class JanelasLargas1172(unittest.TestCase):
    """1.172.0 (o dono: "acho que em telas maiores essas telas de adicionar de todos os apps poderiam ter largura pelo menos o
    dobro maior, até para ter mais espaço para os botões, isso vale para TODOS os APPS"; o PADROES.md, «Janelas largas»)."""

    def setUp(self):
        self.js = ler("app.js")
        self.css = ler("style.css").replace("\r\n", "\n")

    def test_a_janela_com_campos_fica_larga(self):
        f = self.js[self.js.index("function janelaLarga(dlg)"):self.js.index("function openDialog(")]
        self.assertIn('dlg.classList.contains("modal")', f)
        self.assertIn("(chat|rv-quadro|sair|curta)", f, "a Conversa, o quadro do ResolvIA, a pergunta de sair e as escolhas curtas (o Juntar) ficam como estão")
        self.assertIn('dlg.querySelectorAll(".field").length >= 2', f, "uma escolha curta, de um campo só, também")
        abre = self.js[self.js.index("function openDialog("):self.js.index("function openDialog(") + 1500]
        self.assertLess(abre.index("dobrarCampos(dlg);"), abre.index('dlg.classList.toggle("larga", /\\blarga\\b/.test(cls) || janelaLarga(dlg));'))

    def test_so_no_computador_ate_1280(self):
        i = self.css.index("dialog.modal.larga {")
        self.assertEqual(self.css.rindex("@media", 0, i), self.css.rindex("@media (min-width: 1000px) {", 0, i))
        self.assertIn("dialog.modal.larga { width: min(1280px, calc(100vw - var(--side-w) - 48px)); }", self.css)
        self.assertIn("dialog.modal { width: min(660px, calc(100vw - 32px));", self.css, "no celular e fora do .larga, como era")
