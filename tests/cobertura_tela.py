"""A cobertura da tela (o JavaScript) pelos testes que a desenham no Chromium (Playwright). Igual em todos os apps em
Python da família; quem junta e imprime é o tools/cobertura_tela.py de cada app.

Com COBERTURA_TELA=<pasta> no ambiente, ligar() faz cada página que os testes abrem (Browser.new_page e
BrowserContext.new_page, na API síncrona e na assíncrona do Playwright) ligar a cobertura precisa do V8 pelo CDP
(Profiler.startPreciseCoverage com callCount e detailed). Ao fechar a página (ou o contexto, o navegador, o Playwright)
e antes de ela trocar de documento (goto, reload, go_back, go_forward, set_content: o V8 não guarda a conta do script
de antes), a cobertura de cada script dela vai para <pasta>/<pid>-<n>.json, e o código de cada script, uma vez só,
para <pasta>/fontes/<hash>.js. Sem a variável, nada muda.

juntar() junta as páginas de todos os testes e conta, em cada arquivo da tela, como o c8 e o node --test contam:
- funções: as do V8 (menos o próprio script); coberta se alguma página a chamou;
- caminhos: os blocos do V8 (cada função, cada lado de um if, de um ?:, de um ||, um laço, o resto depois de um return);
  coberto se alguma página passou por ele;
- linhas: as linhas com código (sem as vazias e as só de comentário); coberta se alguma página passou por ela.
"""
import bisect
import json
import os
import re
import threading

_PASTA = None
_ABERTAS = {}  # id(página) -> [página, sessão CDP, {scriptId: script}] (a API síncrona)
_ABERTAS_A = {}  # o mesmo, na API assíncrona
_TRAVA = threading.Lock()
_N = [0]
_FONTES = set()  # os hashes já gravados em fontes/
_LIGAR = ("Debugger.enable", None), ("Debugger.setSkipAllPauses", {"skip": True}), ("Profiler.enable", None), \
    ("Profiler.startPreciseCoverage", {"callCount": True, "detailed": True})
# ir para outro endereço (e recarregar) troca o documento: o V8 não guarda a conta do script de antes, que é colhida já
_TROCAM = ("goto", "reload", "go_back", "go_forward", "set_content")


def ligar(pasta=None):
    """Liga a cobertura nas páginas que forem abertas daqui em diante (uma vez só por processo)."""
    global _PASTA
    pasta = pasta or os.environ.get("COBERTURA_TELA")
    if not pasta or _PASTA:
        return
    _PASTA = os.path.abspath(pasta)
    os.makedirs(os.path.join(_PASTA, "fontes"), exist_ok=True)
    _FONTES.update(f[:-3] for f in os.listdir(os.path.join(_PASTA, "fontes")))
    _ligar_sync()
    _ligar_async()


def _ligar_sync():
    from playwright.sync_api import Browser, BrowserContext, Page, Playwright

    def nova(orig):
        def nova_pagina(self, *a, **kw):
            pg = orig(self, *a, **kw)
            _comecar(pg)
            return pg
        return nova_pagina

    def antes(orig, paginas, fechar=True):
        def colher_antes(self, *a, **kw):
            for pg in paginas(self):
                _guardar(pg, fechar)
            return orig(self, *a, **kw)
        return colher_antes

    Browser.new_page = nova(Browser.new_page)
    BrowserContext.new_page = nova(BrowserContext.new_page)
    Page.close = antes(Page.close, lambda pg: [pg])
    BrowserContext.close = antes(BrowserContext.close, lambda ctx: list(ctx.pages))
    Browser.close = antes(Browser.close, lambda nav: [pg for ctx in nav.contexts for pg in ctx.pages])
    Playwright.stop = antes(Playwright.stop, lambda _pw: [par[0] for par in list(_ABERTAS.values())])
    for m in _TROCAM:
        setattr(Page, m, antes(getattr(Page, m), lambda pg: [pg], fechar=False))


def _ligar_async():
    """O mesmo na API assíncrona do Playwright (os testes de tela do InventarIA e do EconomIA)."""
    from playwright.async_api import Browser, BrowserContext, Page, Playwright

    def nova(orig):
        async def nova_pagina(self, *a, **kw):
            pg = await orig(self, *a, **kw)
            await _comecar_a(pg)
            return pg
        return nova_pagina

    def antes(orig, paginas, fechar=True):
        async def colher_antes(self, *a, **kw):
            for pg in paginas(self):
                await _guardar_a(pg, fechar)
            return await orig(self, *a, **kw)
        return colher_antes

    Browser.new_page = nova(Browser.new_page)
    BrowserContext.new_page = nova(BrowserContext.new_page)
    Page.close = antes(Page.close, lambda pg: [pg])
    BrowserContext.close = antes(BrowserContext.close, lambda ctx: list(ctx.pages))
    Browser.close = antes(Browser.close, lambda nav: [pg for ctx in nav.contexts for pg in ctx.pages])
    Playwright.stop = antes(Playwright.stop, lambda _pw: [par[0] for par in list(_ABERTAS_A.values())])
    for m in _TROCAM:
        setattr(Page, m, antes(getattr(Page, m), lambda pg: [pg], fechar=False))


def _comecar(pg):
    try:
        cdp = pg.context.new_cdp_session(pg)
        scripts = {}
        cdp.on("Debugger.scriptParsed", lambda e: scripts.__setitem__(e["scriptId"], e))
        for metodo, params in _LIGAR:
            cdp.send(metodo, params)
        _ABERTAS[id(pg)] = [pg, cdp, scripts]
    except Exception:  # noqa: BLE001 (um navegador sem o CDP, como o Firefox: fica sem a medida)
        pass


async def _comecar_a(pg):
    try:
        cdp = await pg.context.new_cdp_session(pg)
        scripts = {}
        cdp.on("Debugger.scriptParsed", lambda e: scripts.__setitem__(e["scriptId"], e))
        for metodo, params in _LIGAR:
            await cdp.send(metodo, params)
        _ABERTAS_A[id(pg)] = [pg, cdp, scripts]
    except Exception:  # noqa: BLE001
        pass


def _guardar(pg, fechar=True):
    """Colhe a cobertura da página até agora (e, fechando, esquece a página). A conta do V8 recomeça a cada colheita."""
    par = _ABERTAS.pop(id(pg), None) if fechar else _ABERTAS.get(id(pg))
    if not par or pg.is_closed():
        return
    _, cdp, scripts = par
    try:
        cobertura = cdp.send("Profiler.takePreciseCoverage")["result"]
    except Exception:  # noqa: BLE001
        return
    fontes = {}
    for sid in _faltam(cobertura, scripts):
        try:
            fontes[sid] = cdp.send("Debugger.getScriptSource", {"scriptId": sid})["scriptSource"]
        except Exception:  # noqa: BLE001
            pass
    _escrever(cobertura, scripts, fontes)


async def _guardar_a(pg, fechar=True):
    par = _ABERTAS_A.pop(id(pg), None) if fechar else _ABERTAS_A.get(id(pg))
    if not par or pg.is_closed():
        return
    _, cdp, scripts = par
    try:
        cobertura = (await cdp.send("Profiler.takePreciseCoverage"))["result"]
    except Exception:  # noqa: BLE001
        return
    fontes = {}
    for sid in _faltam(cobertura, scripts):
        try:
            fontes[sid] = (await cdp.send("Debugger.getScriptSource", {"scriptId": sid}))["scriptSource"]
        except Exception:  # noqa: BLE001
            pass
    _escrever(cobertura, scripts, fontes)


def _da_tela(s, scripts):
    """(endereço, hash) de um script da página que conta (os de um endereço http); senão None."""
    info = scripts.get(s["scriptId"]) or {}
    url = s.get("url") or info.get("url") or ""
    return (url, info["hash"]) if url.startswith("http") and info.get("hash") else None


def _faltam(cobertura, scripts):
    """Os scripts cujo código ainda não está em fontes/."""
    return [s["scriptId"] for s in cobertura if (x := _da_tela(s, scripts)) and x[1] not in _FONTES]


def _escrever(cobertura, scripts, fontes):
    saida = []
    for s in cobertura:
        x = _da_tela(s, scripts)
        if not x:
            continue
        url, h = x
        if h not in _FONTES:
            if s["scriptId"] not in fontes:
                continue
            caminho = os.path.join(_PASTA, "fontes", h + ".js")
            with open(caminho + ".tmp", "w", encoding="utf-8", newline="", errors="surrogatepass") as f:
                f.write(fontes[s["scriptId"]])
            os.replace(caminho + ".tmp", caminho)
            _FONTES.add(h)
        info = scripts.get(s["scriptId"]) or {}
        saida.append({"url": url, "fonte": h, "linha0": info.get("startLine", 0), "coluna0": info.get("startColumn", 0),
                      **_resumir(s["functions"])})
    if not saida:
        return
    with _TRAVA:
        _N[0] += 1
        n = _N[0]
    with open(os.path.join(_PASTA, f"{os.getpid()}-{n}.json"), "w", encoding="utf-8") as f:
        json.dump(saida, f)


def _resumir(funcoes):
    """De uma página: os trechos cobertos (o bloco mais de dentro com contagem > 0), os blocos e as funções."""
    faixas, blocos, fn = [], set(), []
    for i, f in enumerate(funcoes):
        for r in f["ranges"]:
            faixas.append((r["startOffset"], r["endOffset"], r["count"]))
            blocos.add((r["startOffset"], r["endOffset"]))
        r0 = f["ranges"][0]
        if i or r0["startOffset"]:  # a primeira é o script todo
            fn.append([r0["startOffset"], r0["endOffset"], f["functionName"], 1 if r0["count"] else 0])
    return {"cobertos": _pintar(faixas), "blocos": sorted(blocos), "funcoes": fn}


def _pintar(faixas):
    """Os trechos onde o bloco mais de dentro tem contagem > 0 (os blocos de uma página se aninham)."""
    faixas.sort(key=lambda r: (r[0], -r[1]))
    out, pilha, pos = [], [], 0

    def ate(fim):
        nonlocal pos
        if fim > pos and pilha and pilha[-1][1] > 0:
            if out and out[-1][1] == pos:
                out[-1][1] = fim
            else:
                out.append([pos, fim])
        pos = max(pos, fim)

    for ini, fim, n in faixas:
        while pilha and pilha[-1][0] <= ini:
            ate(pilha[-1][0])
            pilha.pop()
        ate(ini)
        pilha.append((fim, n))
    while pilha:
        ate(pilha[-1][0])
        pilha.pop()
    return out


# ---------------------------------------------------------------------------------------------------------------------
# juntar e imprimir (o tools/cobertura_tela.py de cada app)

def _unir(trechos):
    trechos.sort()
    out = []
    for a, b in trechos:
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def _linhas_de_codigo(fonte):
    """[(número da linha no script, começo, fim)] das linhas com código, em unidades UTF-16 (as posições do V8)."""
    out, pos, comentario = [], 0, False
    for i, linha in enumerate(fonte.split("\n")):
        tam = len(linha) + sum(1 for c in linha if ord(c) > 0xFFFF)
        t = linha.strip()
        so_comentario = comentario or t.startswith("//") or t.startswith("/*")
        if t.startswith("/*") and "*/" not in t:
            comentario = True
        if comentario and "*/" in t:
            comentario = False
            so_comentario = t.endswith("*/")
        if t and not so_comentario:
            esq = len(linha) - len(linha.lstrip())
            dir_ = len(linha.rstrip())
            u = lambda k: k + sum(1 for c in linha[:k] if ord(c) > 0xFFFF)  # noqa: E731
            out.append((i, pos + u(esq), pos + u(dir_)))
        pos += tam + 1
    return out


def juntar(pasta, alvos):
    """alvos: [(nome, padrão do endereço do script (re), caminho do arquivo no disco ou None)].
    Devolve {nome: {linhas: [total, cobertas], caminhos: [...], funcoes: [...], faltam_linhas: [n...],
    faltam_funcoes: [(linha, nome)], faltam_caminhos: [linha...], versoes: quantas versões do arquivo}}."""
    pedacos = {}  # (nome, fonte, linha0, coluna0) -> {cobertos, blocos, funcoes}
    for arq in sorted(os.listdir(pasta) if os.path.isdir(pasta) else []):
        if not arq.endswith(".json"):
            continue
        with open(os.path.join(pasta, arq), encoding="utf-8") as f:
            for s in json.load(f):
                caminho = re.sub(r"[?#].*", "", s["url"])
                caminho = re.sub(r"^https?://[^/]+", "", caminho)
                for nome, padrao, _ in alvos:
                    if re.search(padrao, caminho):
                        p = pedacos.setdefault((nome, s["fonte"], s["linha0"], s["coluna0"]),
                                               {"cobertos": [], "blocos": set(), "funcoes": {}})
                        p["cobertos"].extend(s["cobertos"])
                        p["blocos"].update(map(tuple, s["blocos"]))
                        for a, b, fn, chamada in s["funcoes"]:
                            p["funcoes"][(a, b)] = (fn, chamada or p["funcoes"].get((a, b), ("", 0))[1])
                        break
    # o arquivo mudou no meio (alguém mexendo na tela enquanto os testes rodavam): vale só a versão que está no disco
    for nome, _, caminho in alvos:
        try:
            with open(caminho, encoding="utf-8", newline="") as f:
                disco = f.read()
        except (OSError, TypeError):
            continue
        meus = [k for k in pedacos if k[0] == nome]
        iguais = []
        for k in meus:
            with open(os.path.join(pasta, "fontes", k[1] + ".js"), encoding="utf-8", newline="", errors="surrogatepass") as f:
                if f.read() in disco:
                    iguais.append(k)
        if iguais and len(iguais) < len(meus):
            for k in meus:
                if k not in iguais:
                    del pedacos[k]
    res = {}
    for nome, _, _ in alvos:
        r = res[nome] = {"linhas": [0, 0], "caminhos": [0, 0], "funcoes": [0, 0], "faltam_linhas": set(),
                         "faltam_funcoes": [], "faltam_caminhos": [], "versoes": 0}
        for (n, h, linha0, coluna0), p in pedacos.items():
            if n != nome:
                continue
            r["versoes"] += 1
            with open(os.path.join(pasta, "fontes", h + ".js"), encoding="utf-8", newline="", errors="surrogatepass") as f:
                fonte = f.read()
            linhas = _linhas_de_codigo(fonte)
            inicios = [a for _, a, _ in linhas]
            cob = _unir(p["cobertos"])
            ini_cob = [a for a, _ in cob]

            def coberto(a, b):  # algum pedaço de [a, b) coberto
                k = bisect.bisect_right(ini_cob, a) - 1
                if k >= 0 and cob[k][1] > a:
                    return True
                k += 1
                return k < len(cob) and cob[k][0] < b

            def linha_de(pos):
                return linha0 + linhas[max(0, bisect.bisect_right(inicios, pos) - 1)][0] + 1 if linhas else linha0 + 1

            for i, a, b in linhas:
                r["linhas"][0] += 1
                if coberto(a, b):
                    r["linhas"][1] += 1
                else:
                    r["faltam_linhas"].add(linha0 + i + 1)
            tam = len(fonte.encode("utf-16-le", "surrogatepass")) // 2
            for a, b in p["blocos"]:
                if a == 0 and b >= tam - 1:
                    continue  # o script todo
                r["caminhos"][0] += 1
                if coberto(a, a + 1):
                    r["caminhos"][1] += 1
                else:
                    r["faltam_caminhos"].append(linha_de(a))
            for (a, b), (fn, chamada) in sorted(p["funcoes"].items()):
                r["funcoes"][0] += 1
                r["funcoes"][1] += chamada
                if not chamada:
                    r["faltam_funcoes"].append((linha_de(a), fn or "(sem nome)"))
    return res


def _pct(par):
    return 100 * par[1] / par[0] if par[0] else 100.0


def _faixas(ns):
    ns, out = sorted(ns), []
    for n in ns:
        if out and n == out[-1][1] + 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return ", ".join(f"{a}" if a == b else f"{a}-{b}" for a, b in out)


def imprimir(res, linhas=False, funcoes=False, resumo=""):
    """A tabela (e, com linhas ou funcoes, o que falta); devolve o menor % entre linhas, caminhos e funções."""
    print(f"{'arquivo':<14} {'linhas':>18} {'caminhos':>18} {'funções':>18}")
    menor = 100.0
    for nome, r in res.items():
        cols = []
        for k in ("linhas", "caminhos", "funcoes"):
            cols.append(f"{r[k][1]:>6}/{r[k][0]:<6} {_pct(r[k]):5.1f}%")
            menor = min(menor, _pct(r[k]))
        print(f"{nome:<14} " + " ".join(f"{c:>18}" for c in cols) + (f"  ({r['versoes']} versões)" if r["versoes"] > 1 else ""))
        if not r["versoes"]:
            print(f"  {nome}: nenhuma página carregou este arquivo")
            menor = 0.0
    if resumo:
        with open(resumo, "a", encoding="utf-8") as f:
            f.write("### Cobertura da tela (JavaScript)\n\n| arquivo | linhas | caminhos | funções |\n|---|---:|---:|---:|\n")
            for nome, r in res.items():
                f.write(f"| {nome} | " + " | ".join(f"{r[k][1]}/{r[k][0]} ({_pct(r[k]):.1f}%)" for k in ("linhas", "caminhos", "funcoes")) + " |\n")
            f.write("\n")
    for nome, r in res.items():
        if linhas and r["faltam_linhas"]:
            print(f"\n{nome}, linhas sem teste: {_faixas(r['faltam_linhas'])}")
        if linhas and r["faltam_caminhos"]:
            print(f"\n{nome}, caminhos sem teste (a linha onde começam): {_faixas(set(r['faltam_caminhos']))}")
        if funcoes and r["faltam_funcoes"]:
            print(f"\n{nome}, funções sem teste: " + ", ".join(f"{fn}:{n}" for n, fn in sorted(r["faltam_funcoes"])))
    return menor


ligar()
