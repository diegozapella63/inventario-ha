"""1.137.0: o app.js e o style.css lidos como texto, e o recusar e o dobrartudo.js pelo Node.

- «Toda busca igual» (o dono: "falta de padrão dos buscar, coloca nos padrões que o buscar deve ser aquele com fundo mais
  cinza, isso vale para todos os apps"; "o padrão pode ser sempre procurar, não precisa ser procurar XXXXX"): dentro de
  todo campo de busca, só «Procurar»; o nome para o leitor de tela diz o quê; o fundo cinza dos campos de busca.
- «Campo obrigatório» (o dono: "campos obrigatórios deve ter talvez uma borda diferente"; "o foco deve ir para o campo
  obrigatório quando rodado em desktop, no celular nunca ir para o campo automático"): o nome de um item, de um cômodo, de
  uma categoria e de uma tarefa, e o valor de uma venda.
- O Tab não para no Abrir tudo e no Fechar tudo, no X das janelas, na alça de arrastar nem na lixeira de uma linha.
"""
import json
import os
import re
import shutil
import subprocess
import unittest

WEB = os.path.join(os.path.dirname(__file__), "..", "..", "inventario", "app", "web")


def ler(nome):
    with open(os.path.join(WEB, nome), encoding="utf-8") as f:
        return f.read()


def node(js):
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise AssertionError(r.stdout + r.stderr)
    return json.loads(r.stdout.strip().splitlines()[-1])


class Tela1137(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js, cls.css = ler("app.js"), ler("style.css")

    def test_so_procurar_dentro_de_toda_busca(self):
        buscas = re.findall(r'<input[^>]*type="search"[^>]*>', self.js)
        self.assertGreaterEqual(len(buscas), 8)  # 1.154.0: saíram as duas das listas das Pesquisas da IA
        for b in buscas:  # 1.138.0: também a busca de foto na internet (#wq)
            with self.subTest(busca=b[:90]):
                self.assertIn('placeholder="Procurar"', b)
                self.assertRegex(b, r'aria-label="(Procurar[^"]*|\$\{esc\(ph\)\}|\$\{ph\}|\$\{zonesOn\(\) \? "Procurar[^"]*" : "Procurar[^"]*"\})"')
        self.assertNotRegex(self.js, r'placeholder="(Buscar|Filtrar|Nome, marca)')
        self.assertIn('aria-label="Procurar entre ${esc(plural(n, "item", "itens"))}"', self.js)
        self.assertIn('aria-label="Procurar neste cômodo"', self.js)
        self.assertIn('campoBusca("pesq", "Procurar nas pesquisas"', self.js)  # 1.154.0: uma só, no alto

    def test_o_fundo_cinza_das_buscas(self):
        self.assertIn('.input[type="search"] { background: var(--surface-2); border-radius: var(--r); }', self.css)
        self.assertRegex(self.css, r"\.side-busca \{[^}]*border: 1px solid var\(--line-2\); border-radius: var\(--r\);[^}]*background: var\(--surface-2\);")
        self.assertIn(".homesearch .input { height: 50px; padding-left: 44px; font-size: 17px; border-radius: var(--r); }", self.css)

    def test_os_campos_obrigatorios(self):
        for campo in ('id="vd-valor"', 'id="cn-name"', 'id="tn-nome"', 'id="f-name"', 'id="rn-name"', 'id="re-name"'):
            with self.subTest(campo=campo):
                m = re.search(r"<(?:input|textarea)[^>]*%s[^>]*>" % re.escape(campo), self.js)
                self.assertIsNotNone(m)
                self.assertIn('aria-required="true"', m.group(0))
        for recusa in ('recusar(form.name); return; }', 'recusar(form.tarefa); return; }', 'recusar(name ? form.value : form.name); return; }',
                       'recusar($("#re-name", dlg)); return; }', 'if (campo) recusar(campo); };'):
            self.assertIn(recusa, self.js)
        self.assertIn('.input[aria-required="true"] { border-color: color-mix(in srgb, var(--tag-edge) 55%, var(--line-2)); }', self.css)
        self.assertIn('.input[aria-required="true"][aria-invalid="true"] { border-color: var(--danger); }', self.css)
        self.assertIn('.input[aria-invalid="true"]:focus-visible { outline-color: var(--danger); }', self.css)

    @unittest.skipUnless(shutil.which("node"), "sem o Node")
    def test_recusar_o_foco_so_no_computador(self):
        m = re.search(r"^function recusar\(.*?^\}", self.js, re.M | re.S)
        self.assertIsNotNone(m)
        js = m.group(0) + """
const campo = (top, bottom) => { const feito = [], attrs = {}, ouv = {}; return { feito, attrs, ouv, setAttribute: (k, v) => (attrs[k] = v), removeAttribute: (k) => delete attrs[k], addEventListener: (n, f) => (ouv[n] = f), focus: (o) => feito.push(['foco', o]), scrollIntoView: (o) => feito.push(['rolou', o]), getBoundingClientRect: () => ({ top, bottom }) }; };
const win = (fino) => ({ innerHeight: 800, matchMedia: (q) => ({ matches: q === '(hover: hover) and (pointer: fine)' && fino }) });
const pc = campo(100, 150), cel = campo(100, 150), fora = campo(900, 950);
const r = [recusar(pc, win(true)), recusar(cel, win(false)), recusar(fora, win(false)), recusar(null, win(true))];
const antes = pc.attrs['aria-invalid']; pc.ouv.input();
console.log(JSON.stringify({ r, pc: pc.feito, cel: cel.feito, fora: fora.feito, antes, depois: pc.attrs['aria-invalid'] || null }));
"""
        o = node(js)
        self.assertEqual(o["r"], ["foco", "", "rolou", ""])
        self.assertEqual(o["pc"], [["foco", {"preventScroll": True}], ["rolou", {"block": "center"}]])
        self.assertEqual(o["cel"], [], "no celular, à vista: nem o foco")
        self.assertEqual(o["fora"], [["rolou", {"block": "center"}]], "fora da tela: só a rolagem")
        self.assertEqual((o["antes"], o["depois"]), ("true", None), "escrever tira o vermelho")

    def test_fora_do_tab(self):
        fechar = re.findall(r'<button[^>]*aria-label="Fechar"[^>]*>', self.js)
        self.assertGreaterEqual(len(fechar), 30)
        for b in fechar:
            if "cam-btn" in b:  # a câmera, que não é uma janela
                continue
            with self.subTest(b=b):
                self.assertIn('tabindex="-1"', b)
        for linha in ('data-act="app-del" data-id="${esc(a.pacote)}" tabindex="-1"', 'data-act="mem-del" data-mid="${esc(x.id)}" tabindex="-1"',
                      'data-re="rm" data-i="${i}" tabindex="-1"', 'class="btn ghost icon sm grip" data-arrasta="${grupo}" tabindex="-1"'):
            self.assertIn(linha, self.js)

    @unittest.skipUnless(shutil.which("node"), "sem o Node")
    def test_o_abrir_tudo_e_o_fechar_tudo(self):
        js = "const vm = require('vm'); const ctx = { window: { requestAnimationFrame: (f) => f() } };\n"
        js += "vm.runInNewContext(require('fs').readFileSync(%s, 'utf8'), ctx);\n" % json.dumps(os.path.join(WEB, "dobrartudo.js"))
        js += """const attrs = {};
const b = { classList: { contains: () => false }, hidden: true, title: '', innerHTML: '', getAttribute: (k) => (k in attrs ? attrs[k] : null), setAttribute: (k, v) => (attrs[k] = String(v)), hasAttribute: (k) => k in attrs };
const h = { getAttribute: () => 'true', hasAttribute: () => true, getClientRects: () => [1] };
ctx.window.dobrarTudo.rotular({ querySelectorAll: (sel) => (sel === '.dobrar-tudo' ? [b] : [h, h]) });
console.log(JSON.stringify({ tab: attrs.tabindex, hidden: b.hidden }));
"""
        self.assertEqual(node(js), {"tab": "-1", "hidden": False})


if __name__ == "__main__":
    unittest.main()
