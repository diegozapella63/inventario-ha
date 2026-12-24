"""1.135.0 (o dono: "campos de data deve ser no padrão"; à Garantia até com o calendário: "Sim, faz"): o app.js e o style.css
lidos como texto; o comportamento fica no e2e_garantia, no e2e_vendas e no e2e_resolvia."""
import os
import unittest

WEB = os.path.join(os.path.dirname(__file__), "..", "..", "inventario", "app", "web")


def ler(nome):
    with open(os.path.join(WEB, nome), encoding="utf-8") as f:
        return f.read()


class Tela1135(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js, cls.css = ler("app.js"), ler("style.css")

    def test_o_mes_num_lugar_so(self):
        self.assertIn("function calendario(cal, { ate = \"\", aoEscolher = () => {} } = {})", self.js)
        for quem in ('calendario($("[data-tn-cal]", entry.dlg)', 'calendario($("[data-vd-cal]", dlg), { ate: diaMais(1)', 'calendario($("[data-gar-cal]", garF)'):
            self.assertIn(quem, self.js)
        self.assertNotIn("pintaCal", self.js)

    def test_o_nome_do_mes_mostra_os_meses_do_ano(self):
        self.assertIn('class="tcal-t" data-cal-meses', self.js)
        self.assertIn('data-cal="-12" aria-label="Ano anterior"', self.js)
        self.assertIn('data-mes="${mes(k)}"', self.js)
        self.assertIn(".tcal-m { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 4px; }", self.css)

    def test_a_garantia_em_botoes_sem_o_campo_de_texto(self):
        self.assertIn('const GARANTIAS = [["", "Sem garantia", "close"], ["12", "Em 1 ano", "calendar"], ["24", "Em 2 anos", "calendar"], ["outra", "Outra data", "calendar"]];', self.js)
        self.assertIn('<input type="hidden" id="f-gar" name="warranty" value="${esc(F.warranty)}">', self.js)
        self.assertNotIn('placeholder="DD/MM/AAAA"', self.js)
        self.assertNotIn("garMask", self.js)
        self.assertIn("F.warranty = t.value ? garBr(emMeses(+t.value)) : \"\";", self.js)

    def test_buscar_com_o_abrir_tudo_dos_grupos(self):
        """1.135.1 (o dono, com o print do Buscar: "opção de abrir tudo e fechar tudo")."""
        self.assertRegex(self.js, r'<section class="sbar">\s*<div class="busca-linha">\s*<form data-form="search" role="search">\$\{procurar\(')
        self.assertIn('${dobrarGrupos("#results")', self.js)
        self.assertIn(".busca-linha > .busca-rapida, .busca-linha > form { flex: 1; min-width: 0; }", self.css)


if __name__ == "__main__":
    unittest.main()
