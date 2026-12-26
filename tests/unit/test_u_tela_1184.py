"""1.184.0 (o dono: «tem que ter como configurar os dois [Claude e Gemini] e em todos os apps… lá nas caixas de seleção das
IAs»; «só no correria»): na tela, o Claude e o Gemini do CorrerIA nas caixas Para conversar e Para ler fotos e PDFs (a de
pesquisar sem eles), a escolhida que saiu só com o nome na caixa e o porquê no alto do cartão, e o Uso da IA com o nome, os
tokens de verdade, o custo e a nota do CorrerIA. 1.188.0: a de pesquisar com eles quando o CorrerIA pesquisa (o pesquisar
das entities) e, no Uso da IA, a busca com fonte («Claude pelo CorrerIA») também do CorrerIA. O que a tela faz de verdade
está no e2e_central."""
import os
import unittest

WEB = os.path.join(os.path.dirname(__file__), "..", "..", "inventario", "app", "web")


def ler(nome):
    with open(os.path.join(WEB, nome), encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n")


def corpo(js, cabeca, n=6000):
    i = js.index(cabeca)
    return js[i:i + n]


class Tela1184(unittest.TestCase):
    def setUp(self):
        self.js = ler("app.js")

    def test_as_caixas(self):
        f = corpo(self.js, "function renderAiPanel(slot, st)")
        self.assertIn("const paraPesquisar = ents.filter((e) => !e.central || e.pesquisar)", f)
        self.assertIn("paraPesquisar.map((e) => opt(e, st.search))", f, "a de pesquisar com o CorrerIA só quando ele pesquisa (1.188.0)")
        self.assertIn("${saiu(st.search, paraPesquisar)}", f)
        self.assertIn("${saiu(st.chat)}", f)
        self.assertIn("${saiu(st.selected)}", f)
        self.assertFalse("não encontrada" in self.js, "a escolhida que saiu: só o nome (o sufixo cortava em 390 px)")
        self.assertIn('`<option value="${esc(sel)}" selected>${esc(IA_CENTRAL[sel])}</option>`', f)

    def test_o_porque_no_alto_do_cartao(self):
        f = corpo(self.js, "function aiReasonText(st)", 1500)
        self.assertIn('case "gone": return st.gone;', f)
        self.assertIn('(st.gone ? ` ${st.gone}` : "")', f, "a de fotos pronta: o cartão ainda diz da de conversar")
        n = corpo(self.js, "async function needAi()", 1400)
        self.assertIn('const fora = st.reason === "error" || st.reason === "gone";', n)
        self.assertIn('if (fora && !JANELA) { toast(aiReasonText(st), { error: true }); return false; }', n, "sem a janela de configurar o Home Assistant")
        self.assertIn('${fora ? "" : `<p>Configure no Home Assistant:</p>', n, "1.226.2: na janela do CorrerIA, só o porquê")

    def test_o_uso_da_ia(self):
        self.assertIn("if (IA_CENTRAL[id]) return IA_CENTRAL[id];", corpo(self.js, "function aiName(id)", 300))
        f = corpo(self.js, "function renderUsage(slot)", 7000)
        self.assertIn('${IA_CENTRAL[c.entity] ? "" : "≈ "}${milTokens(c.tokens)} tokens', f, "os tokens de verdade, sem o ≈")
        self.assertIn('${c.custo_usd > 0 ? ` · ${usd(c.custo_usd)}` : ""}', f)
        self.assertIn("Claude e Gemini pelo CorrerIA: o consumo e o custo ficam no Uso da IA do CorrerIA; o limite de cada app, em Chaves para os apps.", f)
        self.assertIn("const doCorreria = (id) => !!IA_CENTRAL[id] || Object.values(IA_CENTRAL).includes(id);", f, "1.188.0: também a busca com fonte")
        self.assertIn("const ids = todos.filter((id) => !doCorreria(id))", f, "o Claude pelo CorrerIA não leva ao Claude Console")
        self.assertIn('const usd = (v) => `US$\\u00a0${(v >= 0.01 ? v.toFixed(2) : v.toFixed(4)).replace(".", ",")}`;', self.js)


if __name__ == "__main__":
    unittest.main()
