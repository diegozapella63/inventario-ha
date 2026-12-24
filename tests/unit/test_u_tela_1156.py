"""1.156.0: o Resumo dos Gráficos num cartão que fecha (o Abrir tudo logo abaixo do título); as Anotações no MemorIA como
uma folha de caderno (o dono: "mostrar no padrão de caderno aqui bonitinho para poder efetuar a leitura"); as Tarefas no
ResolvIA com o ✓ ao lado e o toque que abre a janela da tarefa no ResolvIA (o dono: "eu poder clicar ali na tarefa e abrir
as alterações dela. e também poder ao lado da tarefa marcar como concluida."). O app.js e o style.css lidos como texto, e o
texto da folha que vem do MemorIA (memoria_anotacoes)."""
import os
import unittest

from _boot import server as S

WEB = os.path.join(os.path.dirname(__file__), "..", "..", "inventario", "app", "web")


def ler(nome):
    with open(os.path.join(WEB, nome), encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n")


class Tela1156(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = ler("app.js")
        cls.css = ler("style.css")

    def corpo(self, inicio, n=2500):
        return self.js[self.js.index(inicio):][:n]

    def test_resumo_dos_graficos_num_cartao(self):
        v = self.corpo("function viewCharts() {", 4000)
        linha = v.index('<div class="dobrar-linha"><button type="button" class="dobrar-tudo" data-cabecas="section.panel > h2" data-escopo=".mscreen.charts" hidden>')
        cartao = v.index('<section class="panel" id="g-kpis">')
        self.assertLess(linha, cartao, "o Abrir tudo logo abaixo do título, antes do Resumo")
        self.assertIn('<h2>${secIc("gauge")}Resumo</h2>', v)
        self.assertLess(cartao, v.index('<div class="kpis" style="${kpiN('), "os números dentro do cartão")
        # 1.181.0: sem itens com valor, só os gráficos novos (num return só deles); 1.182.0: o chart-pair depois do Resumo e,
        # no fim, Onde está o valor; 1.187.0: cada um é um cartão (C), e o cartoesGraficos os põe na Ordem dos cartões (a de
        # sempre é essa: o e2e_ordem_cartoes confere a tela)
        self.assertIn('C.kpis = `<section class="panel" id="g-kpis">', v)
        self.assertLess(cartao, v.index('C.valor = `<section class="panel valor" id="g-valor" data-recolhida>', cartao))
        self.assertLess(v.index('C.valor = `', cartao), v.index("${cartoesGraficos(C, nomes)}", cartao))
        self.assertIn("#view .mscreen > section.panel", self.js, "o foldPanels fecha o cartão")
        self.assertIn(".mscreen > .dobrar-linha + #g-kpis { margin-top: 0; }", self.css)

    def test_tarefas_com_o_concluir_e_o_abrir(self):
        t = self.corpo("function tarefasHtml(it) {")
        self.assertIn('class="tchk" data-act="tarefa-concluir"', t)
        self.assertIn('aria-label="Concluir: ${esc(t.tarefa)}"', t)
        self.assertIn('button type="button" class="tabre" data-act="tarefa-abrir"', t)
        self.assertIn("const abre = podeAbrir(t);", t, "sem a tela do ResolvIA (nem a da CronologIA), o nome não abre nada")
        c = self.corpo("async function concluirTarefa(it, k) {", 700)
        self.assertIn("st.lista = st.lista.filter((x) => x !== t);", c, "some na hora")
        self.assertIn('API.post("api/resolvia/concluir", { item: it.id, lista: t.lista, uid: t.uid || "", tarefa: t.tarefa })', c)
        self.assertIn("loadTarefas(it, true);", c)
        o = self.corpo("function openNovoResolvia(it, t = null) {", 3000)
        self.assertIn("&editar=${encodeURIComponent(t.uid || t.tarefa)}&lista=${encodeURIComponent(t.lista)}", o)
        self.assertIn('if (t) toast("O ResolvIA não abriu. Tente de novo."); else openTarefaNova(it);', o)
        self.assertIn('case "tarefa-concluir": if (item) concluirTarefa(item, +b.dataset.k); break;', self.js)
        self.assertIn("if (t && podeAbrir(t)) abrirTarefa(item, t);", self.js)
        self.assertIn(".tchk {", self.css)

    def test_anotacao_como_folha_de_caderno(self):
        a = self.corpo("function anotacoesHtml(it) {", 3000)
        self.assertIn("const texto = a.texto || a.trecho", a, "a folha inteira; de um MemorIA de antes, o trecho")
        self.assertIn('const longa = texto.length > 420 || texto.split("\\n").length > 9;', a)
        self.assertIn('<div class="folha papel-${papel}${a.letra === "normal" ? " normal" : ""}${longa ? " longa" : ""}" id="folha-${k}">', a)
        self.assertIn('data-act="folha-toda" aria-expanded="false" aria-controls="folha-${k}"', a)
        f = self.corpo("function folhaToda(b) {", 400)
        self.assertIn('f.classList.toggle("toda")', f)
        self.assertIn('"Ler menos" : "Ler tudo"', f)
        self.assertIn(".folha { --pauta: 28px;", self.css)
        self.assertIn(".folha::before {", self.css, "a margem na cor do bloco")
        self.assertIn(".folha.longa:not(.toda) .folha-x { max-height: calc(var(--pauta) * 8);", self.css)
        self.assertIn(".folha-x { margin: 0; font-size: 15px; white-space: pre-wrap;", self.css, "as linhas da folha ficam")


class TextoDaFolha(unittest.TestCase):
    def test_o_texto_com_as_linhas(self):
        out = {"anotacoes": [
            {"bloco_id": "b1", "bloco": "Geladeira", "cor": "azul", "folhas": 2, "titulo": "Troca do filtro",
             "trecho": "Ana trocou o filtro.", "texto": "Ana   trocou o filtro.\r\n\r\nO próximo  em março.\n  ", "atualizada": "2026-11-20T10:00:00Z"},
            {"bloco_id": "b2", "bloco": "Velho", "folhas": 0, "texto": "x" * 4100},
            {"bloco_id": "b3", "bloco": "Sem texto", "folhas": 1, "texto": 7}]}
        a, b, c = S.memoria_anotacoes(out)
        self.assertEqual(a["texto"], "Ana trocou o filtro.\n\nO próximo em março.", "os espaços a mais saem, as linhas ficam")
        self.assertEqual((a["cor"], a["atualizada"]), ("azul", "2026-11-20"))
        self.assertEqual(len(b["texto"]), 4000, "até 4000 letras")
        self.assertEqual(c["texto"], "7")


if __name__ == "__main__":
    unittest.main()
