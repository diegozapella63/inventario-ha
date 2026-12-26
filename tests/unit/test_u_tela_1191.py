"""1.191.0 (o dono: "ou é todos, ou é os que faltam"; "essas opções de escolher quais pode tirar fora de todas as abas";
"o Novo app não deve ficar em vermelho"; "o nome da aba renomeia para Gostos"; "adicionar foto tira de vermelho";
"depreciação dos bens bugado, comeu os anos ali"; "no inventaria os cards tão sem bordas"; "botão escolher fotos daqui deixa
do lado do campo código"): as Pesquisas da IA só com Todos e Os que faltam, os Apps do computador e do celular com o Novo
app na cor normal e o Encontrar com IA, a aba Gostos, o Adicionar foto sem o laranja, as datas da Depreciação sem se
encavalar, os cartões do Relatório com a borda e o Escolher fotos ao lado do Código."""
import os
import re
import unittest

WEB = os.path.join(os.path.dirname(__file__), "..", "..", "inventario", "app", "web")


def ler(nome):
    with open(os.path.join(WEB, nome), encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n")


class Tela1191(unittest.TestCase):
    def setUp(self):
        self.js = ler("app.js")
        self.css = ler("style.css")

    def test_pesquisas_so_com_todos_e_os_que_faltam(self):
        self.assertIn('<div class="oa lote-dois"><button type="button" class="btn" ${todos}>${ic("checks")}Todos</button>'
                      '<button type="button" class="btn" ${faltam}>${ic(ia ? "spark" : "search")}Os que faltam</button></div>', self.js)
        # 1.193.2 («Os que faltam não deve ficar em verde na tela de pesquisas da ia»): os dois de contorno
        self.assertNotIn('class="btn primary" ${faltam}', self.js)
        for par in ('loteHtml(\'data-act="news-all" data-so="" data-todos="1"\', \'data-act="news-all" data-so=""\'',
                    'loteHtml(\'data-act="news-all" data-so="recursos" data-todos="1"\', \'data-act="news-all" data-so="recursos"\'',
                    "loteHtml('data-act=\"par-todos\"', 'data-act=\"par-faltam\"'",
                    "loteHtml('data-act=\"merc-todos\"', 'data-act=\"merc-faltam\"'",
                    "loteHtml('data-act=\"man-todos\"', 'data-act=\"man-faltam\"'"):
            self.assertIn(par, self.js)
        for velho in ("Escolher quais", "Todas as novidades", "Conferir todos"):
            self.assertIsNone(re.search(r"\}" + velho + r"</button>", self.js), velho)
        self.assertIsNone(re.search(r"function escolher(Recursos|Pc|Pareceres|Mercado|Manual)\b", self.js))
        # do mesmo tamanho: duas colunas iguais; 1.193.0 («fazer os botoes todos e os que faltam ocupar a largura inteira do
        # card»): na largura toda também no computador, sem os 280 px de antes
        self.assertIn(".opts .oa.lote-dois { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));", self.css)
        self.assertNotIn("repeat(2, 280px)", self.css)

    def test_apps_do_computador_e_do_celular(self):
        i = self.js.index("const pcBotoes = (cel = false) =>")
        bot = self.js[i:i + 400]
        self.assertIn('class="btn" data-act="${cel ? "apps-novo" : "pc-novo"}">${ic("plus")}Novo app', bot)
        self.assertIn('class="btn" data-act="${cel ? "apps-ia" : "pc-ia"}">${ic("spark")}Encontrar com IA', bot)
        self.assertNotIn("nova", bot, "o Novo app na cor normal")
        # a janela do Novo app dos apps do celular: o ícone e o exemplo do celular
        j = self.js.index("function openPcNovo(cel = false)")
        jan = self.js[j:j + 1500]
        self.assertIn('dlgT(cel ? "phone" : "monitor", "Novo app")', jan)
        self.assertIn('placeholder="${cel ? "Ex.: Rádio da Cidade" : "Ex.: Editor Fácil"}"', jan)

    def test_a_aba_gostos(self):
        self.assertIn('amados: "Gostos"', self.js)
        self.assertIn('aria-label="Gostos"', self.js)
        self.assertNotIn('"Amados e odiados"', self.js)

    def test_adicionar_foto_na_cor_normal(self):
        self.assertIn('<button type="button" class="btn sm" data-act="item-edit" data-id="${esc(it.id)}">${ic("plus", "sm")}Adicionar foto</button>', self.js)

    def test_as_datas_da_depreciacao_sem_encavalar(self):
        # uma data a cada 60 px no mínimo, e a última sempre, sem uma colada nela
        self.assertIn("const passo = (W - L - R) / (series.length - 1), every = Math.max(1, Math.ceil(60 / passo));", self.js)
        self.assertIn("i === series.length - 1 || (i % every === 0 && (series.length - 1 - i) * passo >= 60)", self.js)

    def test_os_cartoes_do_relatorio_com_borda(self):
        self.assertIn(".report .rep-graf > .rep-g, .report .rep-valor .valor-parte { min-width: 0; padding: 4px 16px 12px; "
                      "border-radius: 14px; background: var(--surface-2); border: 1px solid var(--line); break-inside: avoid; }", self.css)
        self.assertIn(".report .rep-graf { gap: 18px; align-items: stretch; }", self.css)
        self.assertIn(".report .rep-valor .valor-partes { gap: 18px; align-items: stretch; }", self.css)

    def test_escolher_fotos_ao_lado_do_codigo(self):
        self.assertIn('<div class="row2 re-linha">', self.js)
        self.assertIn(".form .row2.re-linha { grid-template-columns: minmax(0, 1fr) 120px auto; align-items: end; }", self.css)
        # no celular: o Nome na linha toda, o Código e as fotos na de baixo
        self.assertIn("@media (max-width: 480px) { .form .row2.re-linha { grid-template-columns: 96px minmax(0, 1fr); } "
                      ".form .row2.re-linha > .field:first-child { grid-column: 1 / -1; }", self.css)


if __name__ == "__main__":
    unittest.main()
