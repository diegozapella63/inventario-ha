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

TMP = os.environ.get("E2E_TMP") or os.path.join(os.environ.get("TMPDIR", "/tmp"), "inventaria-e2e")
SHOTS = os.path.join(TMP, "shots")
os.makedirs(SHOTS, exist_ok=True)
COV = os.environ.get("E2E_COV")  # pasta: grava a cobertura do app.js (tools/cobertura.py)
# pasta: linhas, caminhos e funções de cada .js da tela (tools/cobertura_tela.py). O tests/cobertura_tela.py, igual nos apps
# em Python, liga sozinho no Playwright síncrono; os testes daqui usam o assíncrono: o Run faz a mesma medida (com o _resumir
# e o formato do arquivo dele) e grava um arquivo por teste.
TELA = os.environ.get("COBERTURA_TELA")
if TELA:
    import cobertura_tela  # noqa: E402

ANDROID_APP_UA = ("Mozilla/5.0 (Linux; Android 14; SM-S921B Build/UP1A; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 "
                  "Chrome/130.0 Mobile Safari/537.36 Home Assistant/2026.10.1-full")
ANDROID_CHROME_UA = "Mozilla/5.0 (Linux; Android 14; SM-S921B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Mobile Safari/537.36"

OLD_ACCENTS = {"amarelo": "ouro", "kraft": "coral", "cinza": "grafite"}  # as cores de antes da paleta da família (até a 1.41)

SIZES = {  # nome: (largura, altura, celular?)
    "cel": (384, 854, True), "estreito": (320, 700, True), "tablet": (820, 1100, True), "pc": (1280, 900, False),
}


class Run:
    """Um teste visual: conferências, capturas e o app no ar."""

    def __init__(self, name: str):
        self.name = name
        self.ok, self.failed, self.logs = 0, [], []
        self.app: AppServer | None = None
        self.site: FakeSite | None = None
        self.pages = []  # para a captura de tela quando o teste para no meio
        self.cov, self._cdp = [], {}
        self._scripts, self.tela = {}, {}  # COBERTURA_TELA: os scripts de cada página e o que rodou de cada um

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
        if COV or TELA:
            close = b.close

            async def b_close(*a, **k):
                await self.cov_take_all()
                return await close(*a, **k)
            b.close = b_close
        return b

    async def page(self, b, size="cel", scheme="dark", accent="ouro", ua=None, perms=None, init=None, user="Davi", motion="reduce", user_id=None):
        w, h, mobile = SIZES[size]
        ctx = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile,
                                  color_scheme=scheme, reduced_motion=motion, user_agent=ua, permissions=perms or [],
                                  extra_http_headers={**({"X-Remote-User-Display-Name": user} if user else {}), **({"X-Remote-User-Id": user_id} if user_id else {})})
        ctx.set_default_timeout(8000)  # um clique ou uma leitura que não acha o que procura desiste em 8 s, não nos 30 s do Playwright
        if accent:  # uma cor fixa, sem a Cor do dia; None: fica a do dia ou a que a pessoa escolher na tela
            # a cor vale para a casa toda (gravada no servidor, 1.42.0); o aparelho guarda a cópia que pinta antes de carregar.
            # As cores de antes da paleta da família viram a mais próxima.
            accent = OLD_ACCENTS.get(accent, accent)
            if self.app:
                self.app.ok("PUT", "api/settings", {"accent": accent, "accent_daily": False})
            await ctx.add_init_script(f"try{{localStorage.setItem('inv:accent', JSON.stringify('{accent}'));localStorage.setItem('inv:accentDaily', 'false')}}catch(e){{}}")
        if init:
            await ctx.add_init_script(init)
        pg = await ctx.new_page()
        self.pages.append(pg)
        if COV or TELA:
            await self._cov_start(ctx, pg)
        pg.on("pageerror", lambda e: self.logs.append(f"[pageerror] {e}"))
        pg.on("console", lambda m: self.logs.append(f"[console] {m.text}") if m.type == "error" and "Failed to load resource" not in m.text else None)
        return ctx, pg

    # -- cobertura do app.js (E2E_COV): o Chromium perde a contagem ao recarregar, então ela é lida antes de cada goto/reload e ao fechar
    async def _cov_start(self, ctx, pg):
        cdp = await ctx.new_cdp_session(pg)
        if TELA:  # o código de cada script (para as linhas) e a contagem de cada função e de cada bloco (caminhos)
            scripts = self._scripts[id(pg)] = {}
            cdp.on("Debugger.scriptParsed", lambda e: scripts.__setitem__(e["scriptId"], e))
            await cdp.send("Debugger.enable")
            await cdp.send("Debugger.setSkipAllPauses", {"skip": True})
        await cdp.send("Profiler.enable")
        await cdp.send("Profiler.startPreciseCoverage", {"callCount": bool(TELA), "detailed": True})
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
        if COV:
            for sc in res:
                if sc["url"].split("?")[0].endswith("/app.js"):
                    self.cov.append([[[r["startOffset"], r["endOffset"], r["count"]] for r in f["ranges"]] for f in sc["functions"]])
        if TELA:
            await self._tela_juntar(cdp, self._scripts.get(id(pg), {}), res)

    async def _tela_juntar(self, cdp, scripts, res):
        """Como o _guardar do tests/cobertura_tela.py: o código de cada script vai uma vez para <pasta>/fontes/<hash>.js;
        o que rodou fica junto por script até o fim do teste (o finish grava)."""
        T = cobertura_tela
        for s in res:
            info = scripts.get(s["scriptId"]) or {}
            url = s.get("url") or info.get("url") or ""
            if not url.startswith("http") or not info.get("hash"):
                continue
            h = info["hash"]
            if h not in T._FONTES:
                try:
                    fonte = (await cdp.send("Debugger.getScriptSource", {"scriptId": s["scriptId"]}))["scriptSource"]
                except Exception:  # noqa: BLE001
                    continue
                caminho = os.path.join(T._PASTA, "fontes", h + ".js")
                with open(f"{caminho}.{os.getpid()}.tmp", "w", encoding="utf-8", newline="", errors="surrogatepass") as f:
                    f.write(fonte)
                os.replace(f"{caminho}.{os.getpid()}.tmp", caminho)
                T._FONTES.add(h)
            linha0, coluna0 = info.get("startLine", 0), info.get("startColumn", 0)
            r = T._resumir(s["functions"])
            p = self.tela.setdefault((url.split("?")[0], h, linha0, coluna0), {"cobertos": [], "blocos": set(), "funcoes": {}})
            p["cobertos"] = T._unir(p["cobertos"] + r["cobertos"])
            p["blocos"].update(map(tuple, r["blocos"]))
            for a, b, fn, chamada in r["funcoes"]:
                p["funcoes"][(a, b)] = (fn, chamada or p["funcoes"].get((a, b), ("", 0))[1])

    def _tela_gravar(self):
        saida = [{"url": url, "fonte": h, "linha0": l0, "coluna0": c0, "cobertos": p["cobertos"], "blocos": sorted(p["blocos"]),
                  "funcoes": [[a, b, fn, ch] for (a, b), (fn, ch) in sorted(p["funcoes"].items())]}
                 for (url, h, l0, c0), p in self.tela.items()]
        with open(os.path.join(cobertura_tela._PASTA, f"{self.name}-{os.getpid()}.json"), "w", encoding="utf-8") as f:
            json.dump(saida, f)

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
        if TELA and self.tela:
            self._tela_gravar()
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
    """1.138.0: o Adicionar item e o Catalogar ficam no alto da tela (o .top-actions, a partir de 700 px); no celular,
    são o + da barra, que abre o menu (com a IA desligada, o + já abre o item)."""
    act = {"item": "item-new", "catalog": "catalog"}[go]
    top = pg.locator(f'.top-actions [data-act="{act}"]')
    if await top.count() and await top.first.is_visible():
        await top.first.click()
        return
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

    try:
        asyncio.run(go())
    finally:
        run.finish()


# -- trechos de JavaScript usados por vários testes
# nada mais largo que a tela: no celular, o Chrome encolhe a página inteira quando algo passa da largura (innerWidth cresce)
OVERFLOW = "innerWidth <= screen.width + 1 && document.documentElement.scrollWidth <= innerWidth + 1"
TEXTS = "(sel) => [...document.querySelectorAll(sel)].map(e => e.textContent.trim().replace(/\\s+/g, ' '))"
