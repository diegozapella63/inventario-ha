"""1.216.0 (a revisão final), as frases e os nomes que valem para os 8 apps, conferidos no código: o que falhou («Não consegui…», nunca
«Não deu para»), «o» para todo app, a falta de conexão, a busca sem nada, o microfone, o ZIP sem as chaves, o gráfico do valor daqui a um
ano e o repositório com o nome de quem mantém."""
import os
import re
import unittest

from _boot import UnitBase, server as S

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def le(*partes):
    with open(os.path.join(ROOT, *partes), encoding="utf-8") as f:
        return f.read()


class TestFrases(UnitBase):
    def test_nao_consegui(self):
        """Nenhum texto do app diz «Não deu para»: na família é «Não consegui»."""
        for arq in ("server.py", "nfce.py", "busca.py", "ferramentas.py", os.path.join("web", "app.js"), os.path.join("web", "index.html")):
            achou = [l.strip()[:120] for l in le("inventario", "app", arq).splitlines() if re.search(r"[\"'`>«(]N[ãa]o deu para", l)]
            self.assertEqual(achou, [], arq)

    def test_o_app(self):
        """Todo app da família é «o»: o CronologIA, o MemorIA, o EconomIA… (a CorrerIA Code, a marca, é «a»)"""
        errado = re.compile(r"\b(?:[Aa]|[Dd]a|[Nn]a|[Pp]ela|[Àà]) (?:CronologIA|MemorIA|EconomIA|OdisseIA|GerencIA|ResolvIA|InventarIA|CorrerIA)\b(?! Code)")
        for partes in (("inventario", "app", "web", "app.js"), ("inventario", "app", "server.py"), ("inventario", "DOCS.md"), ("README.md",)):
            achou = [m.group(0) for m in errado.finditer(le(*partes))]
            self.assertEqual(achou, [], partes[-1])

    def test_sem_conexao_e_busca(self):
        js = le("inventario", "app", "web", "app.js")
        for frase in ('rede: ["Sem conexão com o Home Assistant.", "Tente de novo."]', 'app: ["O InventarIA não respondeu.", "Espere um pouco e tente de novo."]',
                      "Nada com esse nome. Tente outra palavra.", "Não consegui abrir o microfone. Tente de novo.", "As chaves das Integrações não vão junto."):
            self.assertIn(frase, js)
        # o campo de busca das listas mora num lugar só (o procurar); à parte, o da barra lateral e o da foto na internet
        campos = [l for l in js.splitlines() if re.search(r'<input[^>]*type="search"', l)]
        self.assertEqual([next((n for n in ("const procurar", "side-busca", 'id="wq"') if n in l), l.strip()[:80]) for l in campos], ["side-busca", "const procurar", 'id="wq"'])
        self.assertEqual(js.count("Nada com esse nome"), 1, "a frase de quando nada casa mora num lugar só")

    def test_zip_sem_chaves(self):
        """O LEIA-ME do ZIP avisa que as chaves ficam de fora."""
        self.assertIn("As chaves das Integrações não vão junto", S.README_ZIP)

    def test_grafico_do_valor(self):
        """O nome diz o que o gráfico mostra; o código dele (o que a casa já guardou) não muda."""
        self.assertIn("Valor dos bens daqui a um ano", le("inventario", "app", "graficos.py"))
        self.assertIn("Valor dos bens daqui a um ano", le("inventario", "app", "relatorio.py"))
        self.assertIn('"id": "depreciacao", "titulo": "Valor dos bens daqui a um ano"', le("inventario", "app", "graficos.py"))

    def test_repositorio(self):
        y = le("repository.yaml")
        self.assertRegex(y, r'(?m)^maintainer: "?Diego Zapella \(@diegozapella63\)"?$')
        self.assertRegex(y, r'(?m)^url: "https://github\.com/')


if __name__ == "__main__":
    unittest.main()
