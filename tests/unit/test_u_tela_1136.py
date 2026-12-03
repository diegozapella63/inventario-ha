"""1.136.0: o app.js e o style.css lidos como texto.

- O dono, com o print da barra lateral: "opção de busca aqui"; "igual do correria e resolvia"; "a opção de busca aqui deve
  estar sempre visivel": o Procurar dos cômodos da barra lateral.
- O dono, nas listas do ResolvIA e no Buscar do MemorIA: "o fechar tudo e abrir tudo deve ficar do lado do selecionar": o
  Abrir tudo e o Fechar tudo dos grupos na linha da contagem.
"""
import os
import unittest

WEB = os.path.join(os.path.dirname(__file__), "..", "..", "inventario", "app", "web")


def ler(nome):
    with open(os.path.join(WEB, nome), encoding="utf-8") as f:
        return f.read()


class Tela1136(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js, cls.css = ler("app.js"), ler("style.css")

    def test_procurar_comodo_na_barra_lateral_sempre_a_vista(self):
        self.assertIn('${itensOn() ? `<label class="side-busca">${ic("search", "sm")}<input type="search" id="side-busca" placeholder="Procurar" aria-label="Procurar cômodo"', self.js)
        self.assertNotIn("D.rooms.length > 1 ? `<label class=\"side-busca\">", self.js)
        self.assertIn('<p class="side-vazio" hidden>Nenhum cômodo com isso.</p>', self.js)
        # pelo nome, pelo código e pelos itens do cômodo, sem acento nem maiúscula (o dobra)
        self.assertIn('data-busca="${esc(dobra(`${r.name} ${r.code} ${D.items.filter((it) => it.room === r.id).map((it) => it.name).join(" ")}`))}"', self.js)
        self.assertIn('const ok = !q || (a.dataset.busca || "").includes(q);', self.js)
        # filtra sem desenhar a barra de novo (o foco fica no campo) e de novo depois de cada renderSide
        self.assertIn('if (e.target && e.target.id === "side-busca") { SIDE_Q = e.target.value; filtraSide(); }', self.js)
        self.assertRegex(self.js, r'a\.setAttribute\("data-caminho", a\.getAttribute\("href"\)\.slice\(1\)\)\);\s*filtraSide\(\);')
        self.assertIn(".side-busca { display: flex; align-items: center; gap: 8px; margin: 0 4px 8px;", self.css)
        self.assertIn(".side-room[hidden], .side-vazio[hidden] { display: none !important; }", self.css)

    def test_abrir_tudo_na_linha_da_contagem(self):
        # 1.144.0 (o dono: "padronizar tudo na esquerda, em todos os apps"): o Selecionar na ponta esquerda, o Abrir tudo
        # logo depois dele e a contagem à direita
        self.assertIn('Selecionar</button>` : ""}${dobrarGrupos("#results")}<span class="ssum-n">', self.js)
        self.assertIn('Selecionar</button>${dobrarGrupos(".mscreen.cons")}<span class="ssum-n">', self.js)
        # 1.140.0: em Vendas, o Selecionar também
        self.assertIn('Selecionar</button>${como ? dobrarGrupos(".mscreen.vendas") : ""}<span class="ssum-n">', self.js)
        self.assertNotIn('</span>${dobrarGrupos(', self.js)
        for tela in ('campoBusca("cons", "Procurar consumível", "Nenhum consumível com esse nome.")',
                     'campoBusca("vendas", "Procurar item", "Nenhum item com esse nome.")'):
            self.assertIn(tela, self.js)
        self.assertNotIn('${dobrarGrupos("#results") /*', self.js)
        self.assertIn(".ssum > .dobrar-tudo { flex: none; margin: -8px 0 -8px -4px; }", self.css)
        self.assertIn(".ssum:not(.sel) > .ssum-n { margin-left: auto; text-align: right; }", self.css)


if __name__ == "__main__":
    unittest.main()
