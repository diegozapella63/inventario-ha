"""1.179.0 (o dono: "Cadê os adicionar e abrir outra? Tem um monte de lugar faltando"; "Abrir e fechar tudo deve sempre
aparecer, mesmo quando marcado nenhum, padrão, todos os apps"; "Cadê os ícones no botão adicionar? Todo. Botões devem ter
ícone"): o Adicionar e abrir outro no Novo cômodo, na Nova categoria, no Odiar uma marca ou produto, no Novo app e também
na janela que o CorrerIA abre (o aviso adicionado, sem fechar); o Agrupar por Nenhum num grupo só, que fecha; o ícone dos
botões fica (sem o display: none)."""
import os
import re
import unittest

WEB = os.path.join(os.path.dirname(__file__), "..", "..", "inventario", "app", "web")


def ler(nome):
    with open(os.path.join(WEB, nome), encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n")


def corpo(js, cabeca, n=6000):
    i = js.index(cabeca)
    return js[i:i + n]


class Tela1179(unittest.TestCase):
    def setUp(self):
        self.js = ler("app.js")
        self.css = ler("style.css")

    def test_o_outro_nas_janelas_de_criar(self):
        botao = '<button type="button" class="btn outro" data-outro>${ic("plus")}Adicionar e abrir outro</button>'
        for cabeca in ("function openRoomNew", "function openCatName", "function openOdiar", "function openPcNovo"):
            f = corpo(self.js, cabeca, 8000)
            self.assertIn(botao, f, cabeca)
            self.assertIn('if (e.target.closest("[data-outro]")) go(true);', f, cabeca)
            self.assertIn('toast("Adicionado. Pode adicionar o próximo.");', f, cabeca)
        # a categoria: só na nova; o pé com os dois botões do mesmo tamanho (1.216.0: a regra de todo pé de janela)
        self.assertIn('${id ? "" : `<button type="button" class="btn outro" data-outro>', corpo(self.js, "function openCatName"))
        self.assertIn("  display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); gap: 8px;", self.css[self.css.index("\n.dlg-f {"):][:200])
        for velha in ("so-salvar", "dois-pe", "pe-apagar", "sair-bts", "app-news-f"):
            self.assertNotIn(velha, self.js + self.css, velha)

    def test_o_outro_na_janela_do_correria(self):
        self.assertIn("const outro = !item && !dup;", self.js)
        self.assertIn("janelaAdicionou(res.item.name, res.item.id);", self.js)
        self.assertIn("janelaAdicionou(res.room.name, res.room.id);", self.js)
        f = corpo(self.js, "function janelaAdicionou", 400)
        self.assertIn("if (!JANELA || !JAN.aberta) return;", f)
        self.assertIn('avisarFora({ novo: "adicionado", tipo: JAN.tipo,', f)
        # o que já foi avisado não vira o salvo quando a janela fecha
        self.assertIn('!antes.has("i" + i.id) && !JAN.vistos.has(i.id)', self.js)
        self.assertIn('!antes.has("r" + x.id) && !JAN.vistos.has(x.id)', self.js)

    def test_o_nenhum_num_grupo_so(self):
        self.assertIn('grupoHtml("comodo-fechados", `${id}::${zona || "todos"}`, "Itens", "grid"', self.js)
        self.assertIn('grupoHtml("bens-fechados", "-", "Bens", "home"', self.js)
        self.assertIn('grupoHtml("vendas-fechados", "-", "À venda", "tag"', self.js)
        self.assertIn('grupoHtml("busca-fechados", "-", itens ? "Itens" : "Resultados", itens ? "package" : "search"', self.js)  # 1.216.0: em Itens, Itens
        self.assertNotIn('<section class="zone">${linhas(list)}</section>', self.js)

    def test_amados_e_odiados_em_abas(self):
        f = corpo(self.js, "function viewAmados", 5000)
        self.assertIn('<div class="tabs-wrap"><div class="more-tabs amados-abas" role="tablist" aria-label="Gostos">', f)
        self.assertIn('role="tab" id="am-${k}" aria-controls="am-painel" aria-selected="${k === v}"', f)
        self.assertIn('<div class="more-panel" id="am-painel" role="tabpanel" aria-labelledby="am-${v}">', f)
        self.assertNotIn("amados-seg", self.js)
        self.assertIn('case "amados-ver": setAmadosVer(b.dataset.v); break;', self.js)
        self.assertIn("(amados ? setAmadosVer : pesq ? setPesqTab : setMoreTab)(keys[j]);", self.js)

    def test_os_botoes_ficam_com_o_icone(self):
        self.assertIsNone(re.search(r"\.sec-acao\.dois > \.btn svg \{ display: none", self.css))


if __name__ == "__main__":
    unittest.main()
