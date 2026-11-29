"""InventarIA 1.133.0 (o dono, com o print da barra da Conversa larga: "em modo tela cheia pode colocar os labels nos botões, isso vale
para todos os apps"; o PADROES.md, em Conversa): cada botão da barra da Conversa leva o nome (.cb-n), que só aparece com a
barra larga (600 px ou mais, pelo @container); estreita, só o ícone. Conferido no código, sem navegador."""
import os
import re
import unittest

RAIZ = os.path.dirname(os.path.abspath(__file__))
while not os.path.exists(os.path.join(RAIZ, "PADROES.md")):
    RAIZ = os.path.dirname(RAIZ)


def ler(rel):
    with open(os.path.join(RAIZ, *rel.split("/")), encoding="utf-8") as f:
        return f.read()


class ConversaComNomes(unittest.TestCase):
    def test_cada_botao_com_o_nome(self):
        js = ler("inventario/app/web/app.js")
        for nome in ("Anexar", "Cancelar", "Perguntas prontas", "Pronto", "Enviar"):
            self.assertRegex(js, r'class="cb-n"[^>]*>[^<]*' + re.escape(nome), nome)

    def test_o_nome_so_com_a_barra_larga(self):
        css = ler("inventario/app/web/style.css")
        self.assertRegex(css, r"\.chat-in\s*\{\s*container-type:\s*inline-size;?\s*\}")
        self.assertRegex(css, r"\.chat-in \.cb-n\s*\{\s*display:\s*none;?\s*\}")
        self.assertRegex(css, r"@container \(min-width:\s*600px\)\s*\{[\s\S]*?\.cb-n\s*\{\s*display:\s*inline;?\s*\}")


if __name__ == "__main__":
    unittest.main()
