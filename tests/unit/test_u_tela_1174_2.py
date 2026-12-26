"""1.174.2 (o dono, com o print dos Consumíveis: "o acabou em dd/mm deve ficar na mesma linha do nome em cima. e o '2 semnas'
logo abaixo, mas deve ficar na mesma linha do nome e do código"; com o print do Substituir: "o nome xxxx deve ficar
no titulo, igual quando clica em alterar a duração"): a linha do consumível com duração numa grade com subgrid (a data ao
lado do link, fora dos botões) e o nome do consumível no título do Substituir."""
import os
import unittest

WEB = os.path.join(os.path.dirname(__file__), "..", "..", "inventario", "app", "web")


def ler(nome):
    with open(os.path.join(WEB, nome), encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n")


class Tela1174_2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = ler("app.js")
        cls.css = ler("style.css")

    def test_a_data_fora_dos_botoes(self):
        self.assertIn('return `<li class="ia-li dur-li"><a class="irow" href="${href}">${head}</a>${ivBtn}<div class="iacts durs">${passos}${bt("linha-comprei"', self.js)
        self.assertNotIn('<div class="iacts durs">${ivBtn}', self.js)

    def test_a_grade_com_subgrid(self):
        for regra in (
            ".ilist > li.ia-li.dur-li { display: grid; grid-template-columns: minmax(0, 1fr) auto auto; grid-template-rows: 1fr auto auto 1fr auto;",
            ".ilist > li.ia-li.dur-li > .irow { grid-column: 1; grid-row: 1 / 5; grid-template-columns: auto minmax(0, 1fr); grid-template-rows: subgrid;",
            ".ilist > li.ia-li.dur-li > .irow > .ib { grid-row: 2 / 4; grid-template-columns: minmax(0, 1fr); grid-template-rows: subgrid;",
            ".ilist > li.ia-li.dur-li > .iv-btn { grid-column: 2; grid-row: 1 / 5; display: grid; grid-template-rows: subgrid;",
            ".ilist > li.ia-li.dur-li > .iv-btn > .iv { grid-row: 2 / 4; grid-template-rows: subgrid;",
            ".ilist > li.ia-li.dur-li > .irow .nm, .ilist > li.ia-li.dur-li > .iv-btn .val { align-self: baseline; margin-bottom: 4px; }",
            # 1.191.0 (o dono: "o acabou em estava na linha de cima sozinho na direita antes"): os botões embaixo em toda largura
            ".ilist > li.ia-li.dur-li > .iacts { grid-column: 1 / -1; grid-row: 5; margin: 0; padding: 0 2px 10px; justify-content: flex-end;",
            ".iacts .iv .val, .dur-li > .iv-btn .val { font:",
        ):
            self.assertIn(regra, self.css)
        # estreita (o celular e a linha das duas colunas do computador): os botões na linha 5, na largura toda
        for ini in ("@media (max-width: 680px) {", "@container linha (max-width: 540px) {"):
            bloco = self.css[self.css.index(ini):]
            bloco = bloco[:bloco.index("\n}\n")]
            self.assertIn(".ilist > li.ia-li.dur-li > .iacts { grid-column: 1 / -1; grid-row: 5; margin: 0; }", bloco)

    def test_o_nome_no_titulo_do_substituir(self):
        j = self.js[self.js.index("function openSubstituir(it) {"):]
        j = j[:3000]
        self.assertIn('label: `Substituir ${it.name}`', j)
        self.assertIn('<h2>${dlgT("swap", esc(it.name))}</h2>', j)
        # 1.190.0 (o dono: «pode tirar essa info fora»): embaixo do título, nada; o «Vai para os arquivados…» saiu
        self.assertNotIn("sb-antigo", self.js)
        self.assertNotIn("Vai para os arquivados", self.js)


if __name__ == "__main__":
    unittest.main()
