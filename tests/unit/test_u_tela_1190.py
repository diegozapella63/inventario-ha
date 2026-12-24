"""1.190.0 (o dono, com o print da Duração estimada da Substituir: «nao temos algum padrão que todos os botões tem que ter
icones?»; PADROES.md, «todo botão com texto tem ícone»): toda escolha em botões (o chip) tem o ícone antes do nome."""
import os
import re
import unittest

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "inventario", "app", "web")
# o que conta como ícone dentro de uma escolha: o ic(), o icTxt(), o ícone passado à chip() e a bolinha da cor
ICONE = re.compile(r"\bic\(|icTxt\(|\bicone\b|pontoCat\(|class=\"dot\"|class=\"sw\"")


def _chamadas(js):
    """Os argumentos de cada chip("…", …), separados pelas vírgulas de fora dos parênteses e dos textos."""
    out = []
    for m in re.finditer(r'(?<![\w.])chip\("', js):
        i, nivel, arg, args, aspas = m.end() - 1, 1, "", [], None
        while nivel:
            c = js[i]
            if aspas:
                aspas = None if c == aspas else aspas
            elif c in "\"'`":
                aspas = c
            elif c in "([{":
                nivel += 1
            elif c in ")]}":
                nivel -= 1
            if nivel == 1 and c == "," and not aspas:
                args.append(arg.strip()); arg = ""
            elif nivel:
                arg += c
            i += 1
        args.append(arg.strip())
        out.append(args)
    return out


class Escolhas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(WEB, "app.js"), encoding="utf-8") as f:
            cls.js = f.read()

    def test_toda_escolha_tem_icone(self):
        sem = []
        for m in re.finditer(r'<(label|button)[^>]*class="chip[ "][^`]*?</(label|button)>', self.js):
            if not ICONE.search(m.group(0)):
                sem.append(f"{self.js.count(chr(10), 0, m.start()) + 1}: {m.group(0)[:90]}")
        self.assertEqual(sem, [], "escolhas sem ícone")

    def test_a_chip_de_cada_janela_recebe_o_icone(self):
        # as chip(name, value, label, on) das janelas em lote: o Manter e as outras com o ícone no 5º
        defs = re.findall(r"const chip = \(name, value, label, on = false(, icone = \"\")?\)", self.js)
        self.assertTrue(defs)
        self.assertEqual([d for d in defs if not d], [], "toda chip() aceita o ícone")
        sem = [", ".join(a) for a in _chamadas(self.js) if len(a) < 5 and not ICONE.search(a[2])]
        self.assertEqual(sem, [], "chip() chamada sem o ícone (o 5º, ou o ícone já no nome)")

    def test_nenhum_css_esconde_o_icone_de_um_botao(self):
        # 1.215.0 (PADROES.md, «O texto de um botão nunca é cortado»): por falta de lugar, só o semcorte.js tira, medindo, e só
        # no fim (o texto em duas linhas, a letra até 80%); as abas das Configurações são as únicas sem o ícone no celular
        with open(os.path.join(WEB, "style.css"), encoding="utf-8") as f:
            css = re.sub(r"/\*.*?\*/", "", f.read(), flags=re.S)
        escondem = []
        for seletores, corpo in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
            if re.search(r"(?:^|;)\s*(?:display:\s*none|visibility:\s*hidden)", corpo.strip()):
                escondem += [s.strip() for s in re.split(r",(?![^(]*\))", seletores) if re.search(r"(?:^|[\s>])(?:\.ic|svg|\.dot)\S*$", s.strip())]
        self.assertEqual([s for s in escondem if not s.startswith(".more-tabs")], [])

    def test_a_medida_do_semcorte_vale_com_o_movimento_reduzido(self):
        # com 0,01 ms (e não 0 s), a letra e a altura mudadas pelo semcorte.js ainda eram as de antes na hora de medir
        with open(os.path.join(WEB, "style.css"), encoding="utf-8") as f:
            css = f.read()
        self.assertIn("transition-duration: 0s !important", css)
        self.assertNotRegex(css, r"transition-duration:\s*0?\.\d+ms")

    def test_o_botao_que_conta_nao_perde_o_icone(self):
        # o Usar fotos e o Usar foto: o nome muda no span, e o check fica
        self.assertNotIn("okBtn.textContent", self.js)
        self.assertNotIn('ok.textContent = "Usar foto"', self.js)
        self.assertIn('$("span", okBtn).textContent = n > 1 ? `Usar ${n} fotos` : "Usar foto";', self.js)
        self.assertIn('ok.innerHTML = `${ic("check")}<span>Usar foto</span>`;', self.js)

    def test_os_icones_das_duracoes(self):
        self.assertIn('${icTxt("check", "A mesma")}', self.js)
        self.assertIn('${icTxt("calendar", t)}', self.js)
        self.assertIn('${icTxt("edit", "Outra")}', self.js)
        self.assertIn('icTxt(k === "" ? "close" : k === "outra" ? "edit" : "calendar", esc(t))', self.js)

    def test_os_valiosos_sem_a_nota_e_sem_o_amados_odiados(self):
        # o dono: «aqui deve ser valiosos sem foto, esquece esse de NOTA»; «popde tirar fora esse nos gráfricos e relatório»
        for fora in ("Valiosos sem foto ou nota", "gostosData", "duplas(", '"Amados × odiados"', "sem foto e nota"):
            self.assertNotIn(fora, self.js, fora)
        self.assertIn('title: "Valiosos sem foto", d: v,', self.js)


if __name__ == "__main__":
    unittest.main()
