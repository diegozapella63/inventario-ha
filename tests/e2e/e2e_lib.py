"""O que os testes visuais usam em comum.

Cada teste sobe o app (com a casa de teste fictícia e a IA simulada do próprio app), abre o Chromium (Playwright)
como celular, celular estreito, tablet ou computador, clica e confere o que aparece, e grava capturas de tela
em $E2E_TMP/shots. Saída: uma linha "PASS ..." ou "FAIL ..." por conferência e, no fim, o total.
"""
from __future__ import annotations

import asyncio
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TESTS = os.path.dirname(HERE)
if TESTS not in sys.path:
    sys.path.insert(0, TESTS)
import helpers  # noqa: E402
from helpers import AppServer, FakeHA, FakeSite  # noqa: E402,F401

# sem o run.sh, as capturas ficam na pasta temporária de fora (a dos testes sai no fim: helpers.RAIZ_TEMP)
TMP = os.environ.get("E2E_TMP") or os.path.join(helpers.TEMP_DE_FORA, "inventaria-e2e")
SHOTS = os.path.join(TMP, "shots")
os.makedirs(SHOTS, exist_ok=True)
COV = os.environ.get("E2E_COV")  # pasta: grava a cobertura do app.js (tools/cobertura.py)
# pasta: linhas, caminhos e funções de cada .js da tela (tools/cobertura_tela.py): importar o tests/cobertura_tela.py (igual nos
# apps em Python) liga a medida em toda página que o Playwright abrir, também na API assíncrona daqui. Sem a variável, nada muda.
if os.environ.get("COBERTURA_TELA"):
    import cobertura_tela  # noqa: E402,F401

ANDROID_APP_UA = ("Mozilla/5.0 (Linux; Android 14; SM-S921B Build/UP1A; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 "
                  "Chrome/130.0 Mobile Safari/537.36 Home Assistant/2026.10.1-full")
ANDROID_CHROME_UA = "Mozilla/5.0 (Linux; Android 14; SM-S921B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Mobile Safari/537.36"

OLD_ACCENTS = {"amarelo": "ouro", "kraft": "coral", "cinza": "grafite"}  # as cores de antes da paleta da família (até a 1.41)

SIZES = {  # nome: (largura, altura, celular?)
    "cel": (384, 854, True), "estreito": (320, 700, True), "tablet": (820, 1100, True), "pc": (1280, 900, False),
    "largo": (1920, 1080, False),  # 1.172.0: as listas em duas colunas com os botões da venda com o nome
}


# 1.140.2: no celular, o tecladoCalmo só deixa o app pôr o foco num campo depois do toque nele (nada abre o teclado
# sozinho); o fill dos testes punha o foco sem tocar, e o texto se perdia. Antes do fill, o toque no campo, como a pessoa faz.
from playwright.async_api import Locator as _Locator, Page as _Page  # noqa: E402

_loc_fill, _pg_fill = _Locator.fill, _Page.fill


async def _loc_fill_toque(self, valor, **kw):
    try:
        await self.dispatch_event("pointerdown", {"pointerType": "touch"}, timeout=kw.get("timeout"))
    except Exception:
        pass  # o campo que não está na tela: o fill de sempre diz por quê
    return await _loc_fill(self, valor, **kw)


async def _pg_fill_toque(self, seletor, valor, **kw):
    try:
        await self.dispatch_event(seletor, "pointerdown", {"pointerType": "touch"}, timeout=kw.get("timeout"))
    except Exception:
        pass
    return await _pg_fill(self, seletor, valor, **kw)


_Locator.fill, _Page.fill = _loc_fill_toque, _pg_fill_toque


class Run:
    """Um teste visual: conferências, capturas e o app no ar."""

    def __init__(self, name: str):
        self.name = name
        self.ok, self.failed, self.logs = 0, [], []
        self.app: AppServer | None = None
        self.site: FakeSite | None = None
        self.pages = []  # para a captura de tela quando o teste para no meio
        self.cov, self._cdp = [], {}

    # -- conferências
    def check(self, cond, label):
        print(("PASS " if cond else "FAIL ") + label, flush=True)
        if cond:
            self.ok += 1
        else:
            self.failed.append(label)
        return cond

    def eq(self, got, want, label):
        return self.check(got == want, f"{label} ({got!r})" if got == want else f"{label}: esperava {want!r}, veio {got!r}")

    def shot_path(self, label):
        return os.path.join(SHOTS, f"{self.name}-{label}.png")

    async def shot(self, pg, label, **kw):
        await pg.screenshot(path=self.shot_path(label), **kw)

    # -- app
    def start(self, seed=True, mock_ai=True, search=True, env=None, **kw) -> AppServer:
        e = dict(env or {})
        if search:
            self.site = FakeSite()
            path = os.path.join(TMP, f"busca-{self.name}.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(helpers.search_answer(self.site), f)
            e.update({"INV_MOCK_SEARCH": path, "INV_WEB_ALLOW_LOCAL": "1"})
        self.app = AppServer(seed=seed, mock_ai=mock_ai, env=e, **kw)
        self.base = self.app.base
        return self.app

    def set_search(self, answer: dict):
        with open(self.app.env["INV_MOCK_SEARCH"], "w", encoding="utf-8") as f:
            json.dump(answer, f)

    def api(self, method, path, body=None, **kw):
        return self.app.ok(method, path, body, **kw)

    def data(self):
        return self.app.data()

    def item_named(self, name):
        return next((i for i in self.data()["items"] if i["name"] == name), None)

    # -- navegador
    async def browser(self, p, camera=False, mic=False):
        args = []
        if camera or mic:
            args = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"]
        b = await p.chromium.launch(args=args)
        if COV:
            close = b.close

            async def b_close(*a, **k):
                await self.cov_take_all()
                return await close(*a, **k)
            b.close = b_close
        return b

    async def page(self, b, size="cel", scheme="dark", accent="ouro", ua=None, perms=None, init=None, user="Davi", motion="reduce", user_id=None, sem_csp=False, alto=True):
        # alto (1.216.0): o Filtros, o Agrupar por e o Ordenar por das listas já abertos, como num aparelho em que a pessoa os abriu
        # (no celular eles começam fechados); alto=False é o aparelho novo
        # sem_csp: a página sem a CSP do app (o bypass_csp do Playwright), só nos testes do por_dentro: o window.INV_T lê o
        # escopo do app.js com o eval, que o script-src da 1.168.13 recusa. Os outros visuais abrem com a CSP valendo.
        w, h, mobile = SIZES[size]
        ctx = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile,
                                  color_scheme=scheme, reduced_motion=motion, user_agent=ua, permissions=perms or [], bypass_csp=sem_csp,
                                  extra_http_headers={**({"X-Remote-User-Display-Name": user} if user else {}), **({"X-Remote-User-Id": user_id} if user_id else {})})
        ctx.set_default_timeout(8000)  # um clique ou uma leitura que não acha o que procura desiste em 8 s, não nos 30 s do Playwright
        if accent:  # uma cor fixa, sem a Cor do dia; None: fica a do dia ou a que a pessoa escolher na tela
            # a cor vale para a casa toda (gravada no servidor, 1.42.0); o aparelho guarda a cópia que pinta antes de carregar.
            # As cores de antes da paleta da família viram a mais próxima.
            accent = OLD_ACCENTS.get(accent, accent)
            if self.app:
                self.app.ok("PUT", "api/settings", {"accent": accent, "accent_daily": False})
            await ctx.add_init_script(f"try{{localStorage.setItem('inv:accent', JSON.stringify('{accent}'));localStorage.setItem('inv:accentDaily', 'false')}}catch(e){{}}")
        if alto:
            await ctx.add_init_script(ALTO_ABERTO)
        if init:
            await ctx.add_init_script(init)
        pg = await ctx.new_page()
        self.pages.append(pg)
        if COV:
            await self._cov_start(ctx, pg)
        pg.on("pageerror", lambda e: self.logs.append(f"[pageerror] {e}"))
        pg.on("console", lambda m: self.logs.append(f"[console] {m.text}") if m.type == "error" and "Failed to load resource" not in m.text else None)
        return ctx, pg

    # -- cobertura do app.js (E2E_COV): o Chromium perde a contagem ao recarregar, então ela é lida antes de cada goto/reload e ao fechar
    async def _cov_start(self, ctx, pg):
        cdp = await ctx.new_cdp_session(pg)
        await cdp.send("Profiler.enable")
        await cdp.send("Profiler.startPreciseCoverage", {"callCount": False, "detailed": True})
        self._cdp[id(pg)] = cdp
        for name in ("goto", "reload", "close"):
            orig = getattr(pg, name)

            async def wrapped(*a, _orig=orig, **k):
                await self._cov_take(pg)
                return await _orig(*a, **k)
            setattr(pg, name, wrapped)
        close = ctx.close

        async def ctx_close(*a, **k):
            await self.cov_take_all()
            return await close(*a, **k)
        ctx.close = ctx_close

    async def _cov_take(self, pg):
        cdp = self._cdp.get(id(pg))
        if not cdp or pg.is_closed():
            return
        try:
            res = (await cdp.send("Profiler.takePreciseCoverage"))["result"]
        except Exception:  # noqa: BLE001
            return
        for sc in res:
            if sc["url"].split("?")[0].endswith("/app.js"):
                self.cov.append([[[r["startOffset"], r["endOffset"], r["count"]] for r in f["ranges"]] for f in sc["functions"]])

    async def cov_take_all(self):
        for pg in self.pages:
            await self._cov_take(pg)

    async def open(self, pg, hash_="#/", wait=".tag, .welcome, #view .empty, .mscreen, .sbar, .rooms, .more-tabs, .report, .rhead, .menu-list, #p-news, #p-cats, .kpis, .about"):
        if pg.url.startswith(self.base):  # só o # mudaria: recarrega para ler o que a API gravou
            await pg.goto("about:blank")
        await pg.goto(self.base + hash_)
        await pg.wait_for_selector(wait, timeout=15000)  # abrir o app: a tela e os dados do servidor; no GitHub, com três scripts de cada vez, pode passar dos 8 s
        await pg.wait_for_timeout(250)

    async def adicionar(self, pg, go="item"):
        await adicionar(pg, go)

    async def por_dentro(self, pg, hash_="#/", wait="body"):
        """Abre o app com o window.INV_T: qualquer função ou variável de dentro do app.js pelo nome (INV_T.D, INV_T.openEditor(...),
        INV_T.PREVIEW_X = ...), como o GERENCIA_TESTE do GerencIA, sem mexer no app.js: o depurador do Chromium para na linha do
        boot(), e o Proxy é criado ali dentro (o eval enxerga o escopo do app). Só nos testes, numa página do page(..., sem_csp=True)."""
        with open(os.path.join(TESTS, "..", "inventario", "app", "web", "app.js"), encoding="utf-8") as f:
            linha = next(i for i, l in enumerate(f) if l.strip() == "if (!PREVIEW || window.INV_BACKEND) boot();")
        cdp = await pg.context.new_cdp_session(pg)
        parou = asyncio.Event()
        quadro = {}

        def pausa(ev):
            quadro["id"] = ev["callFrames"][0]["callFrameId"]
            parou.set()
        cdp.on("Debugger.paused", pausa)
        await cdp.send("Debugger.enable")
        bp = await cdp.send("Debugger.setBreakpointByUrl", {"urlRegex": r"/app\.js(\?.*)?$", "lineNumber": linha})
        if pg.url.startswith(self.base):
            await pg.goto("about:blank")
        ida = asyncio.ensure_future(pg.goto(self.base + hash_))
        await asyncio.wait_for(parou.wait(), 15)
        res = await cdp.send("Debugger.evaluateOnCallFrame", {"callFrameId": quadro["id"], "expression": INV_T})
        if res.get("exceptionDetails"):
            raise RuntimeError(f"INV_T: {res['exceptionDetails']}")
        await cdp.send("Debugger.removeBreakpoint", {"breakpointId": bp["breakpointId"]})
        await cdp.send("Debugger.resume")
        await ida
        await cdp.send("Debugger.disable")
        await cdp.detach()
        await pg.wait_for_selector(wait, timeout=15000)
        await pg.wait_for_timeout(250)

    async def arrastar(self, pg, alca, ate, acima=True):
        """1.132.0 (PADROES.md, «Mudar a ordem é arrastar e soltar»): segura a alça (o .grip) e solta na borda de cima (ou de
        baixo) da linha `ate`, pelo mouse (o ponteiro, como o dedo)."""
        a, b = await pg.locator(alca).bounding_box(), await pg.locator(ate).bounding_box()
        x, y = a["x"] + a["width"] / 2, a["y"] + a["height"] / 2
        await pg.mouse.move(x, y)
        await pg.mouse.down()
        await pg.mouse.move(x, b["y"] + 2 if acima else b["y"] + b["height"] - 2, steps=8)
        await pg.mouse.up()
        await pg.wait_for_timeout(150)

    def finish(self):
        if COV and self.cov:
            os.makedirs(COV, exist_ok=True)
            with open(os.path.join(COV, f"js-{self.name}-{os.getpid()}.json"), "w") as f:
                json.dump(self.cov, f)
        if self.app:
            self.app.stop()
        if self.site:
            self.site.stop()
        errs = [l for l in self.logs if l.startswith("[pageerror]")]
        self.check(not errs, "nenhum erro de JavaScript na tela" + ("" if not errs else f": {errs[:3]}"))
        for l in self.logs:
            if not l.startswith("[pageerror]"):
                print("     " + l)
        print(f"{self.ok} conferências ok, {len(self.failed)} com falha", flush=True)
        sys.exit(1 if self.failed else 0)


async def adicionar(pg, go="item"):
    """1.165.0: o Adicionar item do alto no computador e o + da barra no celular abrem o menu Adicionar (que traz
    Adicionar item e Catalogar itens com IA); quando só há uma opção, abre o formulário direto."""
    top = pg.locator('.top-actions [data-act="add-menu"]')
    if await top.count() and await top.first.is_visible():
        await top.first.click()
    else:
        await pg.click(".tabbar .plus")
    await pg.wait_for_selector(f'[data-go="{go}"], #f-name')
    if await pg.locator(f'[data-go="{go}"]').count():
        await pg.click(f'[data-go="{go}"]')


def main(name: str, body):
    """Roda `body(run, playwright)` e encerra com o resumo."""
    from playwright.async_api import async_playwright

    run = Run(name)

    async def go():
        async with async_playwright() as p:
            try:
                await body(run, p)
                await run.cov_take_all()
            except Exception as e:  # noqa: BLE001
                import traceback
                traceback.print_exc()
                run.check(False, f"o teste parou: {e.__class__.__name__}: {str(e)[:300]}")
                for i, pg in enumerate(x for x in run.pages if not x.is_closed()):
                    try:
                        await pg.screenshot(path=run.shot_path(f"parou-{i}"))
                    except Exception:  # noqa: BLE001
                        pass
            finally:
                # fechar cada página colhe a cobertura da tela (COBERTURA_TELA) do que veio depois do último goto: os
                # testes pelo Run.por_dentro abrem a página uma vez só, e sem isto o que eles faziam não contava
                for pg in [x for x in run.pages if not x.is_closed()]:
                    try:
                        await pg.close()
                    except Exception:  # noqa: BLE001
                        pass

    try:
        asyncio.run(go())
    finally:
        run.finish()


# -- trechos de JavaScript usados por vários testes
# o window.INV_T do Run.por_dentro: avaliado no escopo do app.js (parado no boot()); o get e o set pelo eval de lá
INV_T = """window.INV_T = new Proxy({}, {
  get: (_, k) => { if (typeof k !== 'string' || !/^[A-Za-z_$][\\w$]*$/.test(k) || k === 'then') return undefined;
    try { return eval(k); } catch (e) { return undefined; } },
  set: (_, k, v) => { if (/^[A-Za-z_$][\\w$]*$/.test(k)) eval(k + ' = v'); return true; },
}), true"""
ALTO_ABERTO = """try { for (const k of ['cons-filtros', 'busca-filtros', 'cons-agrupar', 'busca-agrupar', 'busca-ordem', 'comodo-agrupar', 'bens-agrupar', 'vendas-agrupar'])
  if (localStorage.getItem(`inv:${k}-fechado`) === null) localStorage.setItem(`inv:${k}-fechado`, 'false'); } catch (e) {}"""
# nada mais largo que a tela: no celular, o Chrome encolhe a página inteira quando algo passa da largura (innerWidth cresce)
OVERFLOW = "innerWidth <= screen.width + 1 && document.documentElement.scrollWidth <= innerWidth + 1"
# o contraste do texto de cada seletor com o fundo dele (o primeiro com cor, subindo; um fundo que deixa ver o de trás conta por cima
# dele), como o WCAG manda
CONTRASTE = """(sels) => { const cor = (s) => { const c = document.createElement('canvas').getContext('2d', { willReadFrequently: true }); c.fillStyle = s; c.fillRect(0, 0, 1, 1); return [...c.getImageData(0, 0, 1, 1).data]; };
  const lum = ([r, g, b]) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const fundo = (e) => { const c = document.createElement('canvas').getContext('2d', { willReadFrequently: true }), pilha = []; for (let p = e; p; p = p.parentElement) pilha.unshift(getComputedStyle(p).backgroundColor);
    c.fillStyle = '#fff'; c.fillRect(0, 0, 1, 1); for (const f of pilha) { c.fillStyle = f; c.fillRect(0, 0, 1, 1); } return [...c.getImageData(0, 0, 1, 1).data]; };
  return sels.map((s) => { const e = [...document.querySelectorAll(s)].find((x) => x.getClientRects().length); if (!e) return null;
    const [a, b] = [lum(cor(getComputedStyle(e).color)), lum(fundo(e))].sort((x, y) => y - x); return Math.round((a + 0.05) / (b + 0.05) * 10) / 10; }); }"""
# 1.216.0: o texto no meio da etiqueta: [o texto, quanto a letra (da linha de baixo ao alto de um H) fica fora do meio da caixa]
MEIO = """(sel) => { const c = document.createElement('canvas').getContext('2d'); return [...document.querySelectorAll(sel)].filter((e) => e.getClientRects().length && e.textContent.trim()).map((e) => {
  const w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT, { acceptNode: (n) => n.textContent.trim() ? 1 : 2 }), n = w.nextNode(), s = getComputedStyle(n.parentElement), g = document.createRange(); g.selectNodeContents(n);
  c.font = `${s.fontWeight} ${s.fontSize} ${s.fontFamily}`; const m = c.measureText('H'), b = e.getBoundingClientRect(), x = g.getBoundingClientRect();
  const base = x.top + (x.height - (m.fontBoundingBoxAscent + m.fontBoundingBoxDescent)) / 2 + m.fontBoundingBoxAscent;
  return [n.textContent.trim(), Math.round((base - m.actualBoundingBoxAscent / 2 - (b.top + b.height / 2)) * 10) / 10]; }); }"""
TEXTS = "(sel) => [...document.querySelectorAll(sel)].map(e => e.textContent.trim().replace(/\\s+/g, ' '))"

# a API trocada por dentro (depois do por_dentro): window.F(método, caminho, resposta) responde no lugar do servidor; o
# resto vai ao servidor de teste. {__erro: 'texto'} é um erro do servidor; uma função responde na hora (pode esperar)
INV_FAKE = """() => {
  const T = window.INV_T, orig = T.API.req;
  window.__F = []; window.__H = [];
  window.F = (m, re, out) => { window.__F.unshift([m, new RegExp(re), out]); };
  window.Fseq = (m, re, outs) => { const l = [...outs]; window.F(m, re, () => (l.length > 1 ? l.shift() : l[0])); };
  window.Flimpa = () => { window.__F = []; window.__H = []; };
  window.Fviu = (s) => window.__H.some((h) => h.includes(s));
  T.API.req = async (m, p, b) => {
    window.__H.push(m + ' ' + p);
    for (const [mm, re, out] of window.__F) if (mm === m && re.test(p)) {
      const v = typeof out === 'function' ? await out(b, p) : out;
      if (v && v.__erro) throw Object.assign(new Error(v.__erro), { status: 500 });
      return v == null ? v : JSON.parse(JSON.stringify(v));
    }
    return orig(m, p, b);
  };
  window.dorme = (ms) => new Promise((ok) => setTimeout(ok, ms));
  window.resp = async (r, ms = 80) => { await window.dorme(ms); const b = [...document.querySelectorAll('dialog[open] [data-r="' + r + '"]')].pop(); if (b) b.click(); await window.dorme(40); };
  window.topo = () => [...document.querySelectorAll('dialog[open]')].pop();
  window.clica = async (sel, ms = 60) => { const d = window.topo(); const b = d && d.querySelector(sel); if (b) b.click(); await window.dorme(ms); return !!b; };
  window.slot = (s) => (document.querySelector('#view [data-slot="' + s + '"]') || {}).textContent || '';
  window.todas = () => { T.PESQ_TODAS = true; T.renderView(false); };
  window.ultimo = () => { const t = [...document.querySelectorAll('#toasts .toast')].pop(); return t ? t.querySelector('.tmsg').textContent : ''; };
  window.ate = async (f, ms = 8000) => { for (const t0 = Date.now(); !f() && Date.now() - t0 < ms;) await window.dorme(40); return !!f(); };
window.acao = async (ms = 150) => { const t = [...document.querySelectorAll('#toasts .toast')].pop(); const b = t && t.querySelector('button'); if (b) b.click(); await window.dorme(ms); return !!b; };
  return true;
}"""
