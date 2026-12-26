"""1.132.0, os padrões da família na tela (o app.js e o style.css, lidos como texto; o comportamento fica nos visuais
e2e_organizar, e2e_fotos_comodo, e2e_comodos e e2e_padroes_1132):
- «Mudar a ordem é arrastar e soltar»: nenhum Subir nem Descer nos cômodos e nas fotos; a alça com o arrastar pelo ponteiro;
- «O alto das listas»: o Filtros e o Agrupar por dentro do cartão `.alto-lista`;
- no computador, o Mais sem os tipos e o Relatório da barra lateral;
- «O Adicionar sabe onde está»: o Buscar passa o cômodo e a categoria dos filtros."""
import os
import re
import unittest

WEB = os.path.join(os.path.dirname(__file__), "..", "..", "inventario", "app", "web")


def ler(nome):
    with open(os.path.join(WEB, nome), encoding="utf-8") as f:
        return f.read()


class Tela1132(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js, cls.css, cls.html = ler("app.js"), ler("style.css"), ler("index.html")

    def test_sem_subir_nem_descer(self):
        for velho in ('data-act="room-up"', 'data-act="room-down"', 'data-re="up"', '"room-up"', "Subir foto"):
            self.assertNotIn(velho, self.js, velho)

    def test_a_alca_e_o_arrastar(self):
        self.assertIn('id="i-grip"', self.html)
        self.assertIn('alca("comodo", r.name)', self.js)
        self.assertIn('alca("foto",', self.js)
        self.assertRegex(self.js, r'document\.addEventListener\("pointerdown"[\s\S]{0,200}arrastar\(ev, g\)')
        self.assertRegex(self.js, r"setPointerCapture")
        self.assertRegex(self.js, r'new CustomEvent\("arrastou"')
        self.assertRegex(self.css, r"\.grip \{[^}]*touch-action: none")

    def test_os_cômodos_gravam_pelo_id_e_as_fotos_levam_a_capa(self):
        self.assertRegex(self.js, r'e\.detail\.grupo !== "comodo"[\s\S]{0,300}moveRoomNow\(id, passo, para\)')
        self.assertRegex(self.js, r'R\.cover = Math\.max\(0, R\.photos\.indexOf\(capa\)\)')

    def test_filtros_e_agrupar_num_cartao(self):
        # 1.207.0: o Filtros só com algum filtro, e o Ordenar por logo depois do Agrupar por, no mesmo cartão
        m = re.search(r'<div class="alto-lista">\s*\$\{n \? `<button type="button" class="filtros-h"[\s\S]*?\$\{buscaAgrupar\(q\)\}\s*\$\{ordenarHtml\(ord\)\}\s*</div>', self.js)
        self.assertTrue(m, "no Buscar, o Filtros, os filtros, o Agrupar por e o Ordenar por no mesmo cartão")
        self.assertIn('agruparHtml("busca-agrupar", buscaOpcoes(q), buscaComo(q), "busca-agrupar", true)', self.js)
        self.assertRegex(self.js, r'\$\{solto \? "" : `<div class="alto-lista">`\}')
        self.assertRegex(self.css, r"\.alto-lista \{[^}]*border: 1px solid var\(--line\)[^}]*border-radius: var\(--r-card\)")

    def test_o_mais_sem_a_barra_lateral(self):
        self.assertIn('const NA_LATERAL = ["#/itens", "#/bens", "#/consumiveis", "#/graficos", "#/relatorio"]', self.js)  # 1.155.0: os Cômodos no Mais
        self.assertRegex(self.css, r"@media \(min-width: 1000px\) \{\s*\.menu-list > li\.na-lateral \{ display: none; \}")

    def test_o_adicionar_do_buscar(self):
        self.assertRegex(self.js, r"function addContexto\(\)")
        self.assertIn("openEditor({ room: rid, zone, cat })", self.js)  # 1.226.0: na tela de uma zona, já nela
        self.assertIn("cat: from.cat || cat ||", self.js)


if __name__ == "__main__":
    unittest.main()
