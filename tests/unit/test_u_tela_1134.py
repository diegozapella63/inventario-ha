"""1.134.0 (o dono: "criar opção para abrir tudo e fechar tudo e veja que o buscar ficou muito colado com o título"; nas
Pesquisas da IA: "opção para abrir tudo e fechar tudo"): o app.js e o style.css lidos como texto."""
import os
import unittest

WEB = os.path.join(os.path.dirname(__file__), "..", "..", "inventario", "app", "web")


def ler(nome):
    with open(os.path.join(WEB, nome), encoding="utf-8") as f:
        return f.read()


class Tela1134(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js, cls.css = ler("app.js"), ler("style.css")

    def test_categorias_com_o_abrir_tudo_ao_lado_da_busca(self):
        self.assertIn('html = `<div class="mscreen cats">${viewCats()}</div>`', self.js)
        self.assertIn('data-cabecas="section.panel > h2" data-escopo=".mscreen.cats" data-min="1" hidden', self.js)
        self.assertIn('campoBusca("cats", "Procurar categoria", "Nenhuma categoria com esse nome.", dobrar)', self.js)

    def test_pesquisas_da_ia_com_o_abrir_tudo(self):
        # 1.136.0 (o dono: "o fechar tudo deve estar acima da parte de novidades e recursos e deve fechar e abrir tudo de
        # todas as abas"): acima das abas, com o data-todas, e o PESQ_TODAS desenha os cartões de todas as abas
        # 1.150.3: ao lado do Procurar do alto, acima das abas (o test_u_tela_1154)
        self.assertIn('data-escopo="#pp"${T.length > 1 ? " data-todas" : ""} hidden></button>`;', self.js)
        self.assertIn('return `<div class="mscreen pesq">${busca}${bar}<div class="more-panel" id="pp"', self.js)
        self.assertIn("const corpo = PESQ_TODAS ? T.map(([k]) => bodies[k]()).join(\"\") : bodies[tab]();", self.js)
        self.assertIn('else if (base.name === "news") { PESQ_TODAS = !!e.detail.liga; renderView(false); }', self.js)

    def test_graficos_fecham_todos_os_cartoes(self):
        """1.134.0 (o dono: "fechar tudo não está fechando tudo"): o Bens, os consumíveis e o Patrimônio mês a mês ficam fora das
        duplas (.chart-pair) e também fecham."""
        self.assertIn('data-cabecas="section.panel > h2" data-escopo=".mscreen.charts"', self.js)
        self.assertNotIn('data-cabecas=".chart-pair > section.panel > h2"', self.js)

    def test_grupos_com_o_abrir_tudo_ao_lado_da_busca(self):
        # os Bens, os Consumíveis e as Vendas, na linha da contagem, antes do Selecionar (test_u_tela_1136; os Bens com o
        # Selecionar, e2e_bens_selecionar)
        self.assertIn('data-cabecas="section.zone > .zone-h" data-escopo="${escopo}" data-min="1" hidden', self.js)
        self.assertIn('campoBusca("bens", "Procurar bem", "Nenhum bem com esse nome.", dobrarGrupos(".mscreen.bens"))', self.js)  # 1.148.0: ao lado do Procurar

    def test_o_agrupar_por_na_largura_toda(self):
        self.assertIn(".seg.agrupar-seg { display: grid; grid-template-columns: repeat(var(--n, 3), minmax(0, 1fr)); width: 100%; }", self.css)
        self.assertNotIn("width: min(100%, 520px)", self.css)

    def test_catalogar_com_os_campos_que_fecham(self):
        """1.134.0 (o dono, no Catalogar itens com IA: "opção para abrir tudo e fechar tudo"): o corpo da janela é desenhado
        depois de ela abrir; a cada desenho, os campos ganham o ícone e o fecha-e-abre (o dobrartudo.js põe o Abrir tudo)."""
        self.assertRegex(self.js, r'Adicionar 1 item" : "Adicionar"\}</button>`;\s*\}\s*(//[^\n]*\s*)*iconesCampos\(body\);\s*dobrarCampos\(dlg\);\s*ovSync\(\);')

    def test_vendido_com_a_data_no_padrao(self):
        """1.134.0 (o dono, com o print do Quando do Vendido: "campos de data deve ser no padrão"): os botões na grade e a
        Outra data com o mês no visual do app, nunca o campo de texto DD/MM/AAAA."""
        self.assertNotIn('id="vd-data"', self.js)
        self.assertIn('<div class="chips grid" role="radiogroup" aria-labelledby="vd-dia-l">', self.js)
        self.assertIn('<div data-vd-cal hidden></div>', self.js)
        self.assertIn('calendario($("[data-vd-cal]", dlg), { ate: diaMais(1)', self.js)  # 1.135.0: o mês pelo calendario()
        self.assertIn('${ate && d > ate ? " disabled" : ""}', self.js)
        self.assertIn(".tcal-d[disabled]", self.css)

    def test_a_busca_longe_do_titulo(self):
        self.assertIn(".mscreen > .busca-rapida:first-child, .mscreen > .busca-linha:first-child { margin-top: 14px; }", self.css)


if __name__ == "__main__":
    unittest.main()
