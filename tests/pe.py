"""O pé das janelas (este arquivo é igual nos 8 apps: tools/iguais.py).

O Salvar, o Adicionar e a lixeira ficam sempre à vista, presos no fim da janela (o PADROES.md, «O Salvar sempre à vista»). Abre cada
janela em 390, 320 e 1280 px e diz o que está errado:

  pé       os botões não estão no fim da janela, na largura dela e com o fundo dela
  à vista  um botão do pé fora da tela ou embaixo de outra coisa, com a janela no começo, no meio ou no fim
  último   há alguma coisa depois dos botões
  vão      do último campo aos botões, com a janela no fim, menos ou mais do que o combinado (8 a 22 px)
  coberto  o respiro de cima dos botões (uma sombra) passa por cima do que vem antes, com a janela no fim
  linha    a linha em cima dos botões aparece sem ter mais nada para baixo, ou falta quando há

Quem usa é o teste de cada app, que diz a página e como abrir cada janela:

    erros = Pe(url, [("Novo item", "() => …")], janela=".sheet", pe=".sheet-actions", pronto="main").medir()

PE_FOTOS=<pasta> guarda a foto de cada janela."""
import json
import os
import re

from playwright.sync_api import sync_playwright

TELAS = ((390, 844), (320, 568), (1280, 720))

MEDE = r"""async ([janela, pe]) => {
  const todos = []; const anda = (r) => { for (const e of r.querySelectorAll('*')) { todos.push(e); if (e.shadowRoot) anda(e.shadowRoot); } }; anda(document);
  const visto = (e) => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden', quadro = () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
  const j = todos.filter((e) => e.matches(janela) && visto(e)).pop(); if (!j) return { sem: 'a janela não abriu' };
  const p = [...j.querySelectorAll(pe)].filter(visto).pop(); if (!p) return { sem: 'sem os botões' };
  const rola = (function acha(e) { for (let x = e; x; x = x.parentElement) { if (/auto|scroll/.test(getComputedStyle(x).overflowY)) return x; if (x === j) break; } return j; })(p.parentElement);
  const em = (x, y) => { let e = document.elementFromPoint(x, y); while (e && e.shadowRoot) { const d = e.shadowRoot.elementFromPoint(x, y); if (!d || d === e) break; e = d; } return e; };
  const erros = [], botoes = [...p.querySelectorAll('button, a')].filter(visto), sombra = [], alto = rola.scrollHeight - rola.clientHeight;
  const caixa = () => { const s = getComputedStyle(j), r = j.getBoundingClientRect(); return { e: r.left + parseFloat(s.borderLeftWidth), d: r.left + parseFloat(s.borderLeftWidth) + j.clientWidth, b: r.bottom - parseFloat(s.borderBottomWidth) }; };
  for (const onde of alto > 2 ? [0, 0.5, 1] : [0]) { rola.scrollTop = alto * onde; await quadro(); await quadro();
    const c = caixa(), q = p.getBoundingClientRect(); sombra.push(getComputedStyle(p).boxShadow);
    if (Math.abs(c.b - q.bottom) > 1 || Math.abs(q.left - c.e) > 1 || Math.abs(c.d - q.right) > 1) erros.push('pé: fora do fim da janela (' + [q.left - c.e, c.d - q.right, c.b - q.bottom].map(Math.round) + ')');
    for (const b of botoes) { const r = b.getBoundingClientRect(), n = em(r.left + r.width / 2, r.top + r.height / 2), t = (b.innerText || b.getAttribute('aria-label') || '').trim();
      if (r.top < 0 || r.bottom > innerHeight + 0.5) erros.push('à vista: ' + t + ' fora da tela'); else if (!n || !(b.contains(n) || n.contains(b))) erros.push('à vista: ' + t + ' embaixo de ' + (n ? n.className || n.tagName : 'nada')); } }
  if (getComputedStyle(p).backgroundColor === 'rgba(0, 0, 0, 0)') erros.push('pé: sem o fundo da janela');
  for (let n = p.nextElementSibling; n; n = n.nextElementSibling) if (visto(n) && n.getBoundingClientRect().height > 1 && getComputedStyle(n).position !== 'absolute' && getComputedStyle(n).position !== 'fixed') { erros.push('último: depois dos botões há ' + (n.className || n.tagName)); break; }
  let a = p.previousElementSibling; while (a && (!visto(a) || a.getBoundingClientRect().height < 1)) a = a.previousElementSibling;
  const vao = a && botoes.length ? Math.round(botoes[0].getBoundingClientRect().top - a.getBoundingClientRect().bottom) : null, alta = Math.max(0, ...[...getComputedStyle(p).boxShadow.matchAll(/0px -([\d.]+)px 0px 0px/g)].slice(0, 1).map((m) => +m[1]));
  if (a && p.getBoundingClientRect().top - alta < a.getBoundingClientRect().bottom - 0.5) erros.push('coberto: ' + (a.className || a.tagName) + ' por ' + Math.round(a.getBoundingClientRect().bottom - p.getBoundingClientRect().top + alta) + ' px'); rola.scrollTop = 0; await quadro();
  return { erros, vao, alto, sombra, em: a ? a.className || a.tagName : '' }; }"""


class Pe:
    def __init__(self, url, janelas, *, janela=".sheet", pe=".sheet-actions", pronto="main", antes=None, vao=(8, 22), soltos=(), telas=TELAS, espera=450, contexto=None):
        self.url, self.janelas, self.janela, self.pe, self.pronto, self.antes, self.vao = url, janelas, janela, pe, pronto, antes, vao
        self.soltos, self.telas, self.espera, self.contexto = [(re.compile(a), b) for a, b in soltos], telas, espera, contexto or {}
        self.vistos = {}

    def _erros(self, r):
        if r.get("sem"):
            return [r["sem"]]
        e = list(r["erros"])
        if r["vao"] is not None and not self.vao[0] <= r["vao"] <= self.vao[1]:
            e.append(f"vão: {r['vao']} px até os botões, depois de {r['em']}")
        if r["alto"] > 60 and r["sombra"][0] == r["sombra"][-1]:
            e.append("linha: a mesma sombra no começo e no fim da rolagem")
        return e

    def medir(self):
        erros, fotos = [], os.environ.get("PE_FOTOS")
        with sync_playwright() as p:
            b = p.chromium.launch()
            for largura, altura in self.telas:
                ctx = b.new_context(viewport={"width": largura, "height": altura}, has_touch=largura < 700, is_mobile=largura < 700, locale="pt-BR", **{"timezone_id": "America/Sao_Paulo", **self.contexto})
                pg = ctx.new_page()
                pg.goto(self.url, timeout=30000)
                pg.wait_for_selector(self.pronto, timeout=30000)
                pg.set_default_timeout(9000)
                pg.wait_for_timeout(700)
                if self.antes:
                    self.antes(pg)
                for nome, abre in self.janelas:
                    try:
                        pg.evaluate(abre) if isinstance(abre, str) else abre(pg)
                        pg.wait_for_timeout(self.espera)
                        r = pg.evaluate(MEDE, [self.janela, self.pe])
                    except Exception as e:  # noqa: BLE001
                        r = {"sem": "não abri: " + str(e).splitlines()[0][:160]}
                    self.vistos[(nome, largura)] = r
                    if fotos:
                        pg.screenshot(path=os.path.join(fotos, re.sub(r"\W+", "-", nome) + f"-{largura}.png"))
                    for x in self._erros(r):
                        t = f"{nome} ({largura} px): {x}"
                        if not any(q.search(t) for q, _ in self.soltos) and t not in erros:
                            erros.append(t)
                ctx.close()
            b.close()
        return erros


if __name__ == "__main__":
    print(json.dumps({"telas": TELAS}))
