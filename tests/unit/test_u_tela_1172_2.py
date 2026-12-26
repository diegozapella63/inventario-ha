"""1.172.2: as escolhas das janelas com mais colunas no computador (o dono: "poderia ficar mais organizado, igual nos outros
apps, cabe mais botoes numa mesma linha"; "no novo consumivel mesma coisa também"; "o outra poderia ficar na mesma linha ao
lado do 1 ano"); a linha do consumível em duas linhas com a data e os botões à direita ("esses botoes no consumivel devem
ficar a direita"; "o texto do acabou ali deve ficar acima dos botões a direita"); a cor da data ("vermelho é o que acabou,
coloca amarelo o que acaba essa semana, coloca outra cor no que acaba este mês"); as Anotações do MemorIA nos bens ("nos
bens não aparece as anotações igual os itens"); sem a frase do http ("pode tirar fora todos esses comentários do app")."""
import os
import re
import unittest

WEB = os.path.join(os.path.dirname(__file__), "..", "..", "inventario", "app", "web")


def ler(nome):
    with open(os.path.join(WEB, nome), encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n")


class Tela1172_2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = ler("app.js")
        cls.css = ler("style.css")
        i = cls.css.rindex("@media (min-width: 1000px) {\n  .pick-grid { grid-template-columns")
        cls.pc = cls.css[i:cls.css.index("\n}\n", i)]

    def test_mais_colunas_no_computador(self):
        self.assertIn(".pick-grid { grid-template-columns: repeat(auto-fit, minmax(min(100%, 12.5em), 1fr)); }", self.pc)
        # 1.215.0: num quadro estreito (o A cada do Avisar no celular), as escolhas ficam em duas colunas, e não uma por linha
        self.assertIn(".chips.colunas { grid-template-columns: repeat(auto-fit, minmax(min(50% - 4px, 12.5em), 1fr)); }", self.pc)
        self.assertIn(".chips.grid.durs { grid-template-columns: repeat(auto-fit, minmax(min(100%, 8em), 1fr)); }", self.pc)
        # no celular, as duas colunas de sempre
        self.assertIn(".pick-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }", self.css)

    def test_outra_ao_lado_do_um_ano(self):
        self.assertIn(".chips.grid.durs.sb-dur { grid-template-columns: repeat(7, minmax(0, 1fr)); }", self.pc)
        self.assertIn(".chips.grid.sb-dur > .sb-dur-outra-c { grid-column: auto; }", self.pc)
        self.assertIn('<div class="chips grid durs sb-dur" data-sc-grade role="radiogroup"', self.js)

    def test_data_e_botoes_a_direita(self):
        for bloco in (self.css[self.css.index("@media (max-width: 680px) {"):], self.css[self.css.index("@container linha (max-width: 540px) {"):]):
            bloco = bloco[:bloco.index("\n}\n")]
            self.assertRegex(bloco, r"\.iacts\.durs \{[^}]*justify-content: flex-end; flex-wrap: wrap;")
            # 1.174.2: a data saiu de cima dos botões (vai na linha do nome, no .dur-li); os botões embaixo, na linha 5
            self.assertIn(".ilist > li.ia-li.dur-li > .iacts { grid-column: 1 / -1; grid-row: 5; margin: 0; }", bloco)
            self.assertNotIn("> .iv-btn { flex: 1 0 100%", bloco)
            self.assertNotIn("justify-content: flex-start", bloco)
            self.assertNotIn(".ia-subst { margin-left: auto; }", bloco)

    def test_cor_da_data(self):
        self.assertIn('<span class="val ate${durTom(it) ? ` ${durTom(it)}` : ""}">', self.js)
        self.assertIn('<dd data-slot="dura-ate"${durTom(it) ? ` class="${durTom(it)}"` : ""}>', self.js)
        f = self.js[self.js.index("const tomDaData = "):]  # 1.226.0: a mesma conta para o Dura até e para a validade
        f = f[:f.index("\n  };\n")]
        self.assertIn('if (g === "acabou") return "fim";', f)
        self.assertIn('if (g === "semana") return "semana";', f)
        self.assertIn('? "mes" : ""', f)
        self.assertIn(".iv .ate.semana, .props dd.semana { color: var(--acaba-semana); font-weight: 600; }", self.css)
        self.assertIn(".iv .ate.mes, .props dd.mes { color: var(--acaba-mes); font-weight: 600; }", self.css)
        self.assertEqual(len(re.findall(r"--acaba-semana: #", self.css)), 3, "no claro e nos dois escuros")
        self.assertEqual(len(re.findall(r"--acaba-mes: #", self.css)), 3)

    def test_anotacoes_tambem_nos_bens(self):
        self.assertIn("if (memoriaOn() && !isCons(it.room)) loadAnotacoes(it);", self.js)
        self.assertIn('${memoriaOn() && room.kind !== "consumiveis" ? `<div class="inews itasks imemo" data-slot="item-anotacoes">', self.js)

    def test_sem_a_frase_do_http(self):
        self.assertNotIn("imp-help", self.js + self.css)
        self.assertNotIn("Em http a câmera", self.js)


if __name__ == "__main__":
    unittest.main()
