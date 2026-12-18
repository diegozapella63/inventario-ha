"""1.143.0, dois padrões da família (o PADROES.md), lidos no app.js e no style.css:

- «Escolhas em botões» (o dono: "colocar os botões no modelo padrão… esse jeito sem borda não fica bom"; "Em todo lugar"):
  a barra .seg é feita de botões com a borda, a marcada cheia na cor do app; as grades de escolhas esticam até a borda.
- «O alto das telas» (o dono: "quando eu clicar no ícone (vale para todos apps) ir para a janela inicial"): o ícone e o
  nome do app, no alto e na barra lateral, são o link do Agora.
"""
import os
import re
import unittest

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "inventario", "app", "web")


def ler(nome):
    with open(os.path.join(WEB, nome), encoding="utf-8") as f:
        return f.read()


CSS = ler("style.css")
APP = ler("app.js")


def regra(sel, ultima=False):
    """A primeira regra com o seletor (ou a última, a que vale no fim do arquivo)."""
    ms = re.findall(r"^" + re.escape(sel) + r"\s*\{([^}]*)\}", CSS, re.M)
    assert ms, sel
    return ms[-1] if ultima else ms[0]


class Escolhas(unittest.TestCase):
    def test_a_barra_sem_fundo_cinza(self):
        seg = regra(".seg")
        self.assertNotIn("background", seg)
        self.assertNotIn("padding", seg)
        self.assertIn("gap: 8px", seg)

    def test_cada_botao_com_borda_e_o_marcado_na_cor_do_app(self):
        # 1.208.0 (o PADROES.md, «Botão de escolha»): borda de 1.5px, 500 14px/1.2
        self.assertIn("border: 1.5px solid var(--line-2)", regra(".seg button"))
        self.assertIn("font: 500 14px/1.2 var(--font)", regra(".seg button"))
        on = regra('.seg button[aria-pressed="true"]')
        self.assertIn("background: var(--tag)", on)
        self.assertIn("color: var(--tag-ink)", on)
        self.assertNotIn("box-shadow", on)
        self.assertIn("color: inherit", regra('.seg.themes button[aria-pressed="true"] .ic'))
        self.assertIn("min-height: var(--altura)", regra(".seg.tipo button", ultima=True))

    def test_as_grades_esticam_ate_a_borda(self):
        self.assertIn("repeat(auto-fit,", regra(".chips.grid"))


class Marca(unittest.TestCase):
    def test_o_alto_e_a_barra_lateral_levam_ao_agora(self):
        self.assertIn('<a class="brand-word" href="#/" tabindex="-1" aria-label="Ir para o Agora" title="Agora">${APP_ICON}Inventar<span>IA</span></a>', APP)
        self.assertIn('<a class="brand" href="#/" tabindex="-1" aria-label="Ir para o Agora" title="Agora">', APP)
        self.assertNotIn('<span class="brand-word">', APP)
        self.assertIn("a.brand-word { text-decoration: none;", CSS)


if __name__ == "__main__":
    unittest.main()
