"""Cobertura da tela (PADROES.md, «Toda mudança», item 3): os arquivos iguais em todos os apps (abanova.js, dobrartudo.js,
teclas.js, selectsheet.js, textareas.js, hatema.js) com o que quase nunca acontece. O app dentro de uma página em volta
de mentira (o painel do Home Assistant, pelo page.route), o botão do meio, o Ctrl + clique, outro app em volta, outra
origem. Nada de dados de verdade."""
from e2e_lib import main


async def body(r, p):
    r.start(search=False)
    b = await r.browser(p)
    ctx, pg = await r.page(b, "pc", "light")
    base = r.base.rstrip("/")

    # -- abanova.js: as páginas em volta de mentira, na mesma origem do app
    async def volta(route):
        url = route.request.url
        if "/meio/" in url:  # a moldura do meio (nada de painel), com o app dentro
            html = f'<iframe id="app" src="{base}/" style="width:900px;height:600px"></iframe>'
        else:
            html = f'<iframe id="app" src="{base}/" style="width:900px;height:600px"></iframe>'
            if "/topo/" in url:
                html = f'<iframe id="meio" src="{base}/meio/" style="width:950px;height:650px"></iframe>'
        await route.fulfill(status=200, content_type="text/html", body=f"<!doctype html><meta charset=utf-8>{html}")
    for caminho in ("app/**", "hassio/ingress/a1_inv/**", "a1b2c3d4_inventario/**", "api/hassio_ingress/tok/**",
                    "topo/**", "meio/**"):
        await ctx.route(f"{base}/{caminho}", volta)

    async def quadro(url):
        await pg.goto(url)
        el = await pg.wait_for_selector("iframe#app" if "/topo/" not in url else "iframe#meio")
        f = await el.content_frame()
        if "/topo/" in url:
            el2 = await f.wait_for_selector("iframe#app")
            f = await el2.content_frame()
        await f.wait_for_function("() => window.abaNova && document.querySelector('#view')")
        await f.evaluate("""() => { window.__ab = []; window.open = (u, alvo, j) => { window.__ab.push([u, alvo, j]); return null; };
            const d = document.createElement('div'); d.innerHTML = '<a id="ab1" data-caminho="/buscar"><span id="ab2">Buscar</span></a><a id="ab3" data-caminho="mais">Mais</a><a id="ab4" data-caminho="/">Agora</a><b id="ab5">nada</b>';
            document.body.append(d); }""")
        return f

    async def toques(f):
        return await f.evaluate("""() => {
            const ev = (id, tipo, o) => { const e = new MouseEvent(tipo, Object.assign({ bubbles: true, cancelable: true, composed: true }, o)); document.getElementById(id).dispatchEvent(e); return e.defaultPrevented; };
            const res = [];
            res.push(ev('ab2', 'mousedown', { button: 1 }), ev('ab5', 'mousedown', { button: 1 }), ev('ab2', 'mousedown', { button: 0 }));
            res.push(ev('ab2', 'auxclick', { button: 1 }), ev('ab2', 'auxclick', { button: 2 }), ev('ab5', 'auxclick', { button: 1 }));
            res.push(ev('ab3', 'click', { button: 0, ctrlKey: true }), ev('ab4', 'click', { button: 0, metaKey: true }));
            res.push(ev('ab3', 'click', { button: 0 }), ev('ab3', 'click', { button: 1, ctrlKey: true }), ev('ab5', 'click', { button: 0, ctrlKey: true }));
            // sem o composedPath (um navegador velho): não acha a linha
            const cp = Event.prototype.composedPath; delete Event.prototype.composedPath;
            try { res.push(ev('ab1', 'click', { button: 0, ctrlKey: true })); } finally { Event.prototype.composedPath = cp; }
            res.push(window.__ab.map((x) => x[0].replace(location.origin, '') + ' ' + x[1] + ' ' + x[2]));
            return res; }""")

    f = await quadro(f"{base}/app/a1_inv/c/x")
    r.eq(await f.evaluate("() => [window.abaNova.endereco('/buscar'), window.abaNova.endereco('/'), window.abaNova.endereco(''), window.abaNova.endereco(null), window.abaNova.endereco(' mais ')].map((u) => u.replace(location.origin, ''))"),
         ["/app/a1_inv/buscar", "/app/a1_inv", "/app/a1_inv", "/app/a1_inv", "/app/a1_inv/mais"], "abanova: o endereço no painel /app/<slug>")
    r.eq(await toques(f), [True, False, False, True, False, False, True, True, False, False, False, False,
                           ["/app/a1_inv/buscar _blank noopener", "/app/a1_inv/mais _blank noopener", "/app/a1_inv _blank noopener"]],
         "abanova: o botão do meio, o Ctrl e o ⌘ + clique, o clique comum e sem o composedPath")
    # ligar de novo não liga duas vezes; o arquivo carregado de novo não refaz nada
    r.eq(await f.evaluate("""async () => { const a = window.abaNova; window.abaNova.ligar(); window.abaNova.ligar(document);
        const s = document.createElement('script'); s.src = 'abanova.js?de-novo'; const ok = new Promise((v) => { s.onload = v; s.onerror = v; });
        document.head.append(s); await ok; return window.abaNova === a; }"""), True, "abanova: ligar de novo e o arquivo carregado duas vezes")

    f = await quadro(f"{base}/hassio/ingress/a1_inv/")
    r.eq(await f.evaluate("() => window.abaNova.endereco('/mais').replace(location.origin, '')"), "/hassio/ingress/a1_inv/mais", "abanova: o painel de antes")
    f = await quadro(f"{base}/a1b2c3d4_inventario/")
    r.eq(await f.evaluate("() => window.abaNova.endereco('/c/1').replace(location.origin, '')"), "/a1b2c3d4_inventario/c/1", "abanova: o app na barra lateral do Home Assistant")
    f = await quadro(f"{base}/api/hassio_ingress/tok/")
    r.eq(await f.evaluate("() => [window.abaNova.endereco('/mais')]"), [None], "abanova: dentro de outro app, nada")
    r.eq((await toques(f))[:4], [False, False, False, False], "abanova: dentro de outro app, o botão do meio não faz nada")
    f = await quadro(f"{base}/topo/a1/")
    r.eq(await f.evaluate("() => window.abaNova.endereco('/mais')"), None, "abanova: a página de cima sem o painel")
    f = await quadro(f"{base}/app/b2_inv/topo/")
    r.eq(await f.evaluate("() => window.abaNova.endereco('/mais').replace(location.origin, '')"), "/app/b2_inv/mais", "abanova: o painel na página de cima, com outra no meio")
    # fora do Home Assistant (sem página em volta)
    await pg.goto(base + "/")
    await pg.wait_for_function("() => window.abaNova")
    r.eq(await pg.evaluate("() => [window.abaNova.endereco('/mais')]"), [None], "abanova: fora do Home Assistant")
    # as páginas em volta que não deixam ler (outra origem): o parent e o top que falham, o endereço que falha
    await ctx.route(f"{base}/vazio/**", lambda route: route.fulfill(status=200, content_type="text/html",
                                                                body="<!doctype html><html><head></head><body><p>x</p></body></html>"))
    r.eq(await pg.evaluate("""async () => {
        const res = [];
        for (const antes of [
          (w) => { Object.defineProperty(w, 'parent', { get() { throw new Error('outra origem'); } }); },
          (w) => { const fora = { location: { get pathname() { throw new Error('outra origem'); } } }; Object.defineProperty(w, 'parent', { get: () => fora }); }]) {
          const f = document.createElement('iframe'); const ok = new Promise((v) => { f.onload = v; });
          f.src = new URL('vazio/aba' + res.length, location.href.split('#')[0]).href; document.body.append(f); await ok;
          const w = f.contentWindow; antes(w);
          await new Promise((v) => { const s = w.document.createElement('script'); s.src = new URL('abanova.js', location.href.split('#')[0]).href + '?n=' + res.length; s.onload = v; s.onerror = v; w.document.head.append(s); });
          res.push(w.abaNova.endereco('/mais')); f.remove();
        }
        return res; }"""), [None, None], "abanova: a página em volta que não deixa ler")

    # -- os outros: o app aberto, e janelas novas (iframes da mesma origem) onde cada arquivo carrega de novo do zero
    await pg.goto(base + "/")
    await pg.wait_for_selector("#view")

    async def js(expr, arg=None):
        return await pg.evaluate(f"async (arg) => {{ {expr} }}", arg)

    await js("""
      window.dorme = (ms) => new Promise((ok) => setTimeout(ok, ms));
      let nq = 0;
      window.quadro = async (antes) => { const f = document.createElement('iframe'); f.style.cssText = 'width:320px;height:240px;border:0';
        const carregou = new Promise((ok) => { f.onload = ok; }); f.src = new URL('vazio/' + (++nq), location.href.split('#')[0]).href;
        document.body.append(f); await carregou; const w = f.contentWindow;
        if (antes) antes(w); return w; };
      let n = 0;
      window.carrega = (w, arq) => new Promise((ok) => { const s = w.document.createElement('script');
        s.src = new URL(arq, location.href.split('#')[0]).href + '?n=' + (++n); s.onload = ok; s.onerror = ok; w.document.head.append(s); });
      return true""")

    # textareas.js
    r.eq(await js("""const res = [];
        // o arquivo de novo na mesma janela: nada muda
        const a = window.__textareas; await carrega(window, 'textareas.js'); res.push(window.__textareas === a);
        // sem título, sem ResizeObserver, sem o aparelho (navegação privada), um campo dentro de um Shadow DOM já desenhado
        const w = await quadro((w) => { w.document.title = ''; w.ResizeObserver = undefined;
          w.Storage.prototype.getItem = () => { throw new Error('privado'); }; w.Storage.prototype.setItem = () => { throw new Error('privado'); };
          const h = w.document.createElement('div'); h.attachShadow({ mode: 'open' }).innerHTML = '<textarea id="ts1"></textarea>'; w.document.body.append(h); });
        await carrega(w, 'textareas.js');
        res.push(w.document.querySelector('div').shadowRoot.querySelector('textarea').style.resize);
        const d = w.document;
        const h2 = d.createElement('div'); h2.attachShadow({ mode: 'open' }).innerHTML = '<textarea name="ts2"></textarea>'; d.body.append(h2);
        const caixa = d.createElement('div'); const h3 = d.createElement('span'); h3.attachShadow({ mode: 'open' }).innerHTML = '<textarea aria-label="ts3"></textarea>';
        caixa.append(h3); caixa.insertAdjacentHTML('beforeend', '<textarea placeholder="ts4"></textarea><textarea data-size="off"></textarea><textarea></textarea>'); d.body.append(caixa);
        d.body.append(d.createTextNode('texto')); await dorme(30);
        d.body.append(h2); await dorme(30); // de novo: o Shadow DOM já vigiado
        w.__textareas.fit(d.createElement('div'));
        res.push([...d.querySelectorAll('textarea')].map((t) => t.style.resize || '-').join(','), h2.shadowRoot.querySelector('textarea').style.resize, h3.shadowRoot.querySelector('textarea').style.resize);
        res.push([...d.querySelectorAll('textarea')].map((t) => w.__textareas.keyOf(t)).join(','));
        // com o ResizeObserver e o aparelho que não grava: puxar o canto não quebra nada
        const w2 = await quadro((w) => { w.document.title = 'Teste · Exemplo'; w.Storage.prototype.setItem = () => { throw new Error('cheio'); }; });
        await carrega(w2, 'textareas.js');
        const t2 = w2.document.createElement('textarea'); t2.id = 'puxa'; w2.document.body.append(t2); await dorme(50);
        t2.style.height = '120px'; await dorme(80); t2.style.height = '140px'; await dorme(600);
        const t3 = w2.document.createElement('textarea'); w2.document.body.append(t3); await dorme(50); t3.style.height = '90px'; await dorme(600);
        res.push(t2.__tsSet, t3.__tsSet);
        // a altura que já estava guardada volta; a mesma altura de novo não grava
        const w4 = await quadro((w) => { w.document.title = 'Guardado'; w.localStorage.setItem('textareas:Guardado:volta', '77'); });
        await carrega(w4, 'textareas.js');
        const t4 = w4.document.createElement('textarea'); t4.id = 'volta'; w4.document.body.append(t4); await dorme(80);
        t4.style.height = '77px'; await dorme(80); t4.style.height = ''; await dorme(80);
        res.push(t4.style.height, t4.__tsSet); w4.localStorage.removeItem('textareas:Guardado:volta');
        // sem o <body> ainda: espera o DOMContentLoaded e vigia o <html>
        const w3 = await quadro((w) => w.document.body.remove());
        await carrega(w3, 'textareas.js'); w3.document.dispatchEvent(new Event('DOMContentLoaded'));
        const t5 = w3.document.createElement('textarea'); w3.document.documentElement.append(t5); await dorme(30);
        res.push(t5.style.resize);
        return res"""),
         [True, "vertical", "vertical,-,vertical", "vertical", "vertical", "ts4,off,", 140, 90, "", 77, "vertical"],
         "textareas: de novo, sem título, sem ResizeObserver, sem o aparelho, o Shadow DOM, sem o body")

    # hatema.js: o <home-assistant> na página de cima (esta), com o tema dele no <html>
    r.eq(await js("""const res = [];
        const a = window.__haTema; await carrega(window, 'hatema.js'); res.push(window.__haTema === a);
        const html = document.documentElement, ha = document.createElement('home-assistant'); document.body.append(ha);
        const tema = (bg, card) => { html.style.setProperty('--primary-background-color', bg || ''); html.style.setProperty('--ha-card-background', card || ''); };
        const le = async (antes) => { const w = await quadro(antes); await carrega(w, 'hatema.js'); return w; };
        // sem a cor do fundo: nada do Home Assistant
        tema(''); let w = await le(); res.push(w.__haTema.doHA);
        // o fundo claro, sem o modo dito e sem o cartão
        tema('#fafafa'); w = await le(); res.push(w.__haTema.doHA, w.__haTema.cores.light.card);
        // o fundo escuro com transparência (sem o #), sem o MutationObserver nem o matchMedia
        tema('rgba(10, 10, 10, 0.5)'); w = await le((w) => { w.MutationObserver = undefined; w.matchMedia = undefined; }); res.push(w.__haTema.doHA);
        // o modo dito pelo Home Assistant e o cartão do tema; o MutationObserver que falha e o matchMedia antigo
        ha.hass = { themes: { darkMode: true } }; tema('#fafafa', '#202020');
        w = await le((w) => { w.MutationObserver = function () { return { observe() { throw new Error('não'); } }; }; w.matchMedia = () => ({}); });
        res.push(w.__haTema.doHA, w.__haTema.cores.dark.card);
        // o matchMedia que falha; o getComputedStyle de cima que falha
        const gcs = window.getComputedStyle; window.getComputedStyle = () => { throw new Error('não'); };
        try { w = await le((w) => { w.matchMedia = () => { throw new Error('não'); }; }); } finally { window.getComputedStyle = gcs; }
        res.push(w.__haTema.doHA);
        // vigiando: o tema muda duas vezes seguidas (uma leitura só), a tela volta a aparecer
        ha.hass = { themes: { darkMode: false } }; tema('#fafafa', '');
        w = await le(); res.push(w.__haTema.doHA);
        ha.hass = { themes: { darkMode: true } }; tema('#101010', '#181818'); html.style.setProperty('--x', '1'); await dorme(150);
        res.push(w.__haTema.doHA, w.__haTema.cores.dark.bg);
        w.document.dispatchEvent(new Event('visibilitychange')); await dorme(150);
        // dentro de outra moldura: a página do alto
        const meio = await quadro(); const f2 = meio.document.createElement('iframe'); meio.document.body.append(f2);
        const w5 = f2.contentWindow; w5.document.open(); w5.document.write('<!doctype html><html><head></head><body></body></html>'); w5.document.close();
        await carrega(w5, 'hatema.js'); res.push(w5.__haTema.doHA);
        // sem o canvas, e um canvas que diz uma cor sem números; a de cima e a do alto que não deixam ler (outra origem)
        ha.hass = {}; tema('#fafafa');
        w = await le((w) => { w.HTMLCanvasElement.prototype.getContext = () => null; }); res.push(w.__haTema.doHA);
        w = await le((w) => { w.HTMLCanvasElement.prototype.getContext = () => ({ set fillStyle(v) {}, get fillStyle() { return 'nada'; } }); }); res.push(w.__haTema.doHA);
        w = await le((w) => { Object.defineProperty(w, 'parent', { get() { throw new Error('outra origem'); } }); });
        res.push(w.__haTema.doHA);
        ha.remove(); delete ha.hass; tema(''); html.style.removeProperty('--x');
        return res"""),
         [True, None, "light", "#ffffff", "dark", "dark", "#202020", None, "light", "dark", "#101010", "dark", "light", "dark", "light"],
         "hatema: de novo, sem o fundo, claro, escuro pela luz, o modo dito, o que falha, vigiando, a página do alto")

    # dobrartudo.js: um Shadow DOM com janelas de mentira
    r.eq(await js("""const res = [];
        const a = window.dobrarTudo; await carrega(window, 'dobrartudo.js'); res.push(window.dobrarTudo === a);
        const D = window.dobrarTudo;
        D.observar(null); D.rotular(null); D.rotular({});
        const host = document.createElement('div'); document.body.append(host);
        const sr = host.attachShadow({ mode: 'open' });
        const H = (t, ab = true) => `<span class="h" aria-expanded="${ab}">${t}</span>`;
        const j4 = () => `<h3 class="cab">T4</h3>${H('g')}${H('h')}`;
        sr.innerHTML = `
          <div class="j" id="j1"><h3 class="cab">T1</h3><div>${H('a')}</div><div>${H('b', false)}</div></div>
          <div class="j" id="j2" data-sem-dobrar><h3 class="cab">T2</h3>${H('x')}${H('y')}</div>
          <div class="j" id="j3"><div class="dobrar-linha"><button class="dobrar-tudo" data-cabecas=".h" data-escopo="#j3"></button></div>${H('c')}${H('c2')}</div>
          <div class="j" id="j4">${j4()}</div>
          <div class="j" id="j5"><h3 class="cab">T5</h3>${H('s')}${H('t')}</div>
          <div class="k" id="k1">${H('d')}${H('e')}</div>
          <button class="dobrar-tudo" id="geral" data-escopo="#k1" data-cabecas=".h"></button>
          <button class="dobrar-tudo" id="semescopo" data-min="1" data-escopo="#j2"></button>
          <button class="dobrar-tudo" id="naoacha" data-escopo="#nao-ha"></button>
          <button class="dobrar-tudo" id="longe" data-escopo="^.nao-ha" data-cabecas=".h"></button>
          <button class="dobrar-tudo" id="todas" data-todas data-escopo="#k1" data-cabecas=".h"></button>`;
        sr.addEventListener('click', (e) => {
          const h = e.target.closest && e.target.closest('.h'); if (!h) return;
          h.setAttribute('aria-expanded', h.getAttribute('aria-expanded') === 'false' ? 'true' : 'false');
          const j = h.closest('.j');
          if (j && j.id === 'j4') { const ab = [...j.querySelectorAll('.h')].map((x) => x.getAttribute('aria-expanded')); j.innerHTML = `<h3 class="cab">T4</h3>${H('g', ab[0])}${H('h', ab[1])}`; }
          if (j && j.id === 'j5') j.remove();
        });
        D.observar(sr, { janelas: [{ janela: '.j', cabeca: '.cab', cabecas: '.h' }] });
        D.observar(sr, { janelas: [{ janela: '.k', cabeca: '', cabecas: '.h' }] });
        D.observar(sr);
        await dorme(80);
        const q = (s) => sr.querySelector(s);
        // 1.174.1 (o dono: "gostei da ideia 1, pode seguir"): o botão no cabeçalho (.dt-cab); sem cabeçalho, a linha no começo
        res.push(!!q('#j1 > .cab > .dt-cab'), !!q('#j2 .dt-cab'), !!q('#j3 .dt-cab'), q('#k1').firstElementChild.className);
        res.push(q('#j1 .dt-cab').textContent, q('#geral').textContent, q('#semescopo').hidden, q('#naoacha').hidden);
        // o botão e a linha fora do lugar: saem, e o lugar ganha os deles
        q('#j1').append(q('#j1 .dt-cab')); q('#k1 .h').append(q('#k1 .dt-janela')); D.rotular(sr);
        res.push(!!q('#j1 > .cab > .dt-cab') && sr.querySelectorAll('#j1 .dobrar-tudo').length === 1, q('#k1').firstElementChild.className);
        // fechar tudo numa janela; numa que se desenha de novo a cada toque; numa que some no toque; longe de tudo
        q('#j1 .dt-cab').click(); await dorme(50);
        res.push([...sr.querySelectorAll('#j1 .h')].map((h) => h.getAttribute('aria-expanded')).join());
        D.rotular(sr); q('#j4 .dt-cab').click(); await dorme(50);
        res.push([...sr.querySelectorAll('#j4 .h')].map((h) => h.getAttribute('aria-expanded')).join());
        q('#j5 .dt-cab').click(); await dorme(50); res.push(!q('#j5'));
        await D.alternar(q('#longe'));
        // o geral, duas vezes; o de todas as abas com o app que espera
        q('#geral').click(); await dorme(50); res.push([...sr.querySelectorAll('#k1 .h')].map((h) => h.getAttribute('aria-expanded')).join(), q('#geral').textContent);
        const avisos = []; sr.addEventListener('dobrartudo-todas', (e) => { avisos.push(e.detail.liga); if (e.detail.liga) e.detail.espera = dorme(20); });
        q('#todas').click(); await dorme(120); res.push([...sr.querySelectorAll('#k1 .h')].map((h) => h.getAttribute('aria-expanded')).join(), avisos.join());
        sr.dispatchEvent(new MouseEvent('click', { bubbles: true }));
        host.remove(); return res"""),
         [True, True, False, False, "dobrar-linha dt-janela", "Fechar tudo", "Fechar tudo", False, False, True, "dobrar-linha dt-janela",
          "false,false", "false,false", True, "false,false", "Abrir tudo", "true,true", "true,false"],
         "dobrartudo: de novo, as janelas (o botão no cabeçalho, fora do lugar, desenhada de novo, que some), o geral e o de todas as abas")

    # selectsheet.js: numa janela nova, sem o tema do app
    r.eq(await js("""const res = []; try {
        const a = window.__selectSheet; await carrega(window, 'selectsheet.js'); res.push(window.__selectSheet === a);
        const url = (q) => new URL('selectsheet.js', location.href.split('#')[0]).href + '?n=' + q;
        // a página ainda carregando: o estilo entra no DOMContentLoaded (sem o <head>, no <html>)
        const f0 = document.createElement('iframe'); document.body.append(f0); const w0 = f0.contentWindow;
        w0.document.open(); w0.document.write('<!doctype html><html><head></head><body><p>x</p>');
        await new Promise((ok) => { const s = w0.document.createElement('script'); s.src = url('carregando'); s.onload = ok; s.onerror = ok; w0.document.documentElement.append(s); });
        w0.document.head.remove(); w0.document.close(); await dorme(30);
        const css0 = w0.document.getElementById('ss-css');
        res.push(!!css0, !!css0 && css0.parentNode === w0.document.documentElement);
        const f1 = document.createElement('iframe'); document.body.append(f1); const w1 = f1.contentWindow;
        w1.document.open(); w1.document.write('<!doctype html><html><head><style id="ss-css"></style></head><body></body>');
        await new Promise((ok) => { const s = w1.document.createElement('script'); s.src = url('jatem'); s.onload = ok; s.onerror = ok; w1.document.documentElement.append(s); });
        w1.document.close(); await dorme(30); res.push(w1.document.querySelectorAll('#ss-css').length);
        // a janela de testes: sem matchMedia, as cores de cada jeito
        const w = await quadro((w) => { w.matchMedia = undefined; w.document.body.style.margin = '0'; });
        await carrega(w, 'selectsheet.js');
        const d = w.document, S = w.__selectSheet;
        const ops = '<option value="a">A</option><option value="b" label="Bê">B</option><option value="h" hidden>H</option><optgroup label="Grupo"><option value="c">C</option><option value="i" hidden>I</option></optgroup>';
        d.body.innerHTML = `
          <div id="cx" style="display:flex;gap:4px"><select id="s7" disabled>${ops}</select><select id="s8" multiple>${ops}</select><select id="s13">${ops}</select></div>
          <label for="s1"><svg id="ic1"></svg>Primeira</label><select id="s1" style="--a: rgb(1, 2, 3); --surface: #fff; --text: #000; --muted: #777; --scrim: rgba(0,0,0,.3)">${ops}</select>
          <span id="lb1"><svg id="ic2"></svg>Pelo id</span><select id="s2" aria-labelledby="lb1 nao-ha">${ops}</select>
          <select id="s3" aria-labelledby="nao-ha" style="--a: #abc">${ops}</select>
          <div class="field"><span class="flabel">Do campo</span><select id="s4" style="--a: #112233">${ops}</select></div>
          <label><span><select id="s5">${ops}</select></span></label>
          <div class="campo"><b><svg id="ic3"></svg></b><select id="s6" aria-label="Com nome">${ops}</select></div>
          <select id="s9"><option value="x" disabled>X</option></select>
          <dialog id="dm"><select id="s10">${ops}</select></dialog><dialog id="dn"><select id="s11">${ops}</select></dialog>
          <select id="s14" style="background: transparent"><option value="v"></option><option value="w">W</option></select>
          <div id="sh"></div>`;
        const sh = d.getElementById('sh').attachShadow({ mode: 'open' }); sh.innerHTML = `<div><select id="s12" style="background: transparent">${ops}</select></div>`;
        const $ = (id) => d.getElementById(id);
        const aberta = () => d.querySelector('.ss-wrap:not(.out)');
        const titulo = () => { const b = aberta(); return b ? b.querySelector('.ss-head b').textContent : null; };
        const fecha = async () => { S.close(); await dorme(450); };
        const abre = async (sel) => { S.open(sel); await dorme(40); const t = titulo(); const st = aberta() ? aberta().style : null;
          const ic = aberta() ? aberta().querySelector('.ss-ic svg').id || 'lista' : null; return [t, ic, st && st.getPropertyValue('--ss-soft')]; };
        res.push(await abre($('s1'))); res.push(aberta().querySelectorAll('.ss-opt').length, aberta().querySelector('.ss-group').textContent, [...aberta().querySelectorAll('.ss-opt span')].map((x) => x.textContent).join());
        S.open($('s2')); await fecha();
        res.push(await abre($('s2'))); await fecha();
        res.push(await abre($('s3'))); await fecha();
        res.push(await abre($('s4'))); await fecha();
        res.push(await abre($('s5'))); await fecha();
        S.icon = () => { throw new Error('não'); }; res.push(await abre($('s6'))); await fecha();
        S.icon = () => '<svg id="do-app"></svg>'; S.theme = () => ({ dark: true, accent: 'red', bg: '#000', fg: '#fff', muted: '#888' });
        res.push(await abre(sh.getElementById('s12'))); res.push(aberta().style.getPropertyValue('--ss-bg')); await fecha();
        S.icon = null; S.theme = () => null;
        // solta da página (sem raiz com getElementById), desligada, várias, sem nada para abrir
        const solta = d.createElement('select'); solta.innerHTML = ops; solta.id = 'solta'; solta.setAttribute('aria-labelledby', 'x');
        res.push(await abre(solta)); await fecha();
        S.open(null); S.open($('s7')); S.open($('s8')); res.push(!!aberta());
        // as setas sem nada escolhido, sem nenhuma opção que dê; o Esc
        res.push(await abre($('s9')));
        const k = (key, o) => aberta().dispatchEvent(new w.KeyboardEvent('keydown', Object.assign({ key, bubbles: true, cancelable: true }, o)));
        k('ArrowDown'); k('ArrowUp'); k('x'); k('Escape'); await dorme(450); res.push(!!aberta());
        S.open($('s1')); await dorme(40); k('ArrowDown'); k('ArrowDown'); k('ArrowUp'); res.push(d.activeElement.textContent);
        // escolher a mesma: nada muda; outra: os eventos
        let mudou = 0; $('s1').addEventListener('change', () => mudou++);
        d.activeElement.click(); await dorme(450); res.push($('s1').value, mudou);
        S.open($('s1')); await dorme(40); aberta().querySelectorAll('.ss-opt')[1].click(); await dorme(450); res.push($('s1').value, mudou);
        // numa janela que é modal: a caixa vira <dialog>; o cancel; o showModal que falha; o :modal que o navegador não conhece
        $('dm').showModal(); res.push(await abre($('s10'))); res.push(aberta().tagName);
        aberta().dispatchEvent(new w.Event('cancel', { cancelable: true })); await dorme(450); res.push(!!aberta());
        const sm = w.HTMLDialogElement.prototype.showModal; w.HTMLDialogElement.prototype.showModal = function () { throw new Error('não'); };
        S.open($('s10')); await dorme(40); res.push(!!aberta()); w.HTMLDialogElement.prototype.showModal = sm; await fecha();
        w.HTMLDialogElement.prototype.matches = function () { throw new Error('não'); };
        S.open($('s10')); await dorme(40); res.push(aberta() && aberta().tagName); delete w.HTMLDialogElement.prototype.matches; await fecha();
        $('dm').close(); $('dn').show(); res.push(await abre($('s11'))); res.push(aberta().tagName); await fecha(); $('dn').close();
        // o Voltar: fecha só ela; o Voltar quando já fechava; o pushState que falha; o foco que falha
        S.open($('s4')); await dorme(40); w.history.back(); await dorme(300); res.push(!!aberta());
        S.open($('s4')); await dorme(40); S.close(); w.dispatchEvent(new w.PopStateEvent('popstate')); await dorme(450); res.push(!!aberta());
        w.dispatchEvent(new w.PopStateEvent('popstate'));
        w.history.pushState(null, ''); const ps = w.History.prototype.pushState; w.History.prototype.pushState = () => { throw new Error('não'); };
        $('s4').focus = () => { throw new Error('não'); };
        S.open($('s4')); await dorme(40); res.push(!!aberta()); S.open($('s1')); await fecha(); w.History.prototype.pushState = ps; delete $('s4').focus;
        S.open($('s4')); await dorme(40); aberta().querySelector('.ss-x').click(); await dorme(450);
        S.open($('s4')); await dorme(40); aberta().querySelector('.ss-back').click(); await dorme(450); res.push(!!aberta());
        // o toque e o clique: na caixa, perto dela, longe, arrastando; o teclado na caixa
        const r1 = $('s1').getBoundingClientRect(), cx = r1.left + r1.width / 2, cy = r1.top + r1.height / 2;
        const toque = (tipo, alvo, x, y, sem) => { const e = new w.Event(tipo, { bubbles: true, cancelable: true, composed: true });
          const t = sem ? [] : [{ clientX: x, clientY: y }]; Object.defineProperty(e, 'touches', { value: t }); Object.defineProperty(e, 'changedTouches', { value: t }); alvo.dispatchEvent(e); return e.defaultPrevented; };
        toque('touchstart', $('s1'), cx, cy); res.push(toque('touchend', $('s1'), cx + 40, cy)); // arrastou: nada
        toque('touchstart', $('s1'), 0, 0, true); res.push(toque('touchend', $('s1'), cx, cy, true)); await dorme(40); res.push(!!aberta());
        res.push(toque('touchend', $('s1'), cx, cy)); // com ela aberta: nada
        toque('touchend', d.body, cx, cy);
        // o clique logo depois do toque não abre de novo
        await fecha(); toque('touchstart', $('s1'), cx, cy); toque('touchend', $('s1'), cx, cy); await dorme(40); await fecha();
        const clica = (alvo, o) => { const e = new w.MouseEvent('click', Object.assign({ bubbles: true, cancelable: true, composed: true }, o)); alvo.dispatchEvent(e); return e.defaultPrevented; };
        res.push(clica($('s1'), { clientX: cx, clientY: cy }), !!aberta());
        await dorme(650);
        res.push(clica(d.querySelector('label[for="s1"]'), { clientX: cx, clientY: cy })); await dorme(40); res.push(!!aberta());
        res.push(clica($('s1'), { clientX: cx, clientY: cy })); await fecha();
        d.body.dispatchEvent(new w.Event('click', { bubbles: true })); // sem as coordenadas
        // perto da caixa: a do lado que está desligada, a de várias, a que está embaixo do dedo; longe; coberta
        w.scrollTo(0, 0); const r13 = $('s13').getBoundingClientRect(), x13 = r13.left + r13.width / 2, y13 = r13.top + r13.height / 2;
        res.push(clica($('cx'), { clientX: x13, clientY: y13 })); await dorme(40); res.push(!!aberta()); await fecha();
        res.push(clica($('cx'), { clientX: x13, clientY: y13 + 400 }));
        $('s13').style.setProperty('pointer-events', 'none'); res.push(clica($('cx'), { clientX: x13, clientY: y13 })); await fecha();
        const efp = w.Document.prototype.elementFromPoint; w.Document.prototype.elementFromPoint = () => { throw new Error('não'); };
        res.push(clica($('cx'), { clientX: x13, clientY: y13 })); w.Document.prototype.elementFromPoint = efp;
        const capa = d.createElement('div'); capa.style.cssText = `position:fixed;left:0;top:0;width:100%;height:${r13.bottom + 5}px`; d.body.append(capa);
        res.push(clica($('cx'), { clientX: x13, clientY: y13 })); capa.remove();
        const md = new w.MouseEvent('mousedown', { bubbles: true, cancelable: true }); $('s1').dispatchEvent(md); res.push(md.defaultPrevented);
        const tec = (alvo, key, o) => { const e = new w.KeyboardEvent('keydown', Object.assign({ key, bubbles: true, cancelable: true }, o)); alvo.dispatchEvent(e); return e.defaultPrevented; };
        res.push(tec($('s1'), 'x'), tec(d.body, 'Enter'), tec($('s1'), 'ArrowDown', { altKey: true })); await dorme(40); res.push(tec($('s1'), 'Enter')); await fecha();
        res.push(tec($('s1'), ' ')); await fecha(); res.push(tec($('s1'), 'F4')); await fecha(); res.push(tec($('s1'), 'ArrowUp', { altKey: true })); await fecha();
        // sem o composedPath
        const cp = w.Event.prototype.composedPath; delete w.Event.prototype.composedPath;
        try { res.push(tec($('s1'), 'Enter')); await fecha(); res.push(clica($('s1'), { clientX: cx, clientY: cy })); await fecha(); } finally { w.Event.prototype.composedPath = cp; }
        // o tema do aparelho (o matchMedia escuro), sem fundo atrás da caixa: a solta, a sem nome, no Shadow DOM
        w.matchMedia = () => ({ matches: true });
        const solta2 = d.createElement('select'); solta2.style.background = 'transparent'; solta2.innerHTML = '<option>Z</option>';
        res.push((await abre(solta2))[0], aberta().style.getPropertyValue('--ss-bg')); await fecha();
        res.push((await abre($('s14')))[0], aberta().querySelectorAll('.ss-opt')[0].textContent); S.close(); S.close(); await dorme(450);
        // uma caixa que não é caixa (sem o closest)
        try { S.open({}); } catch (e) { res.push('não abriu'); }
        // o toque perto de uma caixa dentro de um Shadow DOM sem o elementFromPoint dele
        const s12 = sh.getElementById('s12'); s12.scrollIntoView(); const r12 = s12.getBoundingClientRect();
        const efp2 = w.ShadowRoot.prototype.elementFromPoint; delete w.ShadowRoot.prototype.elementFromPoint;
        try { res.push(clica(sh.firstElementChild, { clientX: r12.left + 5, clientY: r12.top + 5 })); } finally { w.ShadowRoot.prototype.elementFromPoint = efp2; }
        await fecha();
        } catch (e) { res.push("ERRO " + e.stack); }
        return res"""),
         [True, True, True, 1, ["Primeira", "ic1", "rgba(1,2,3,0.16)"], 3, "Grupo", "A,Bê,C", ["Pelo id", "ic2", "rgba(100,181,246,0.16)"],
          ["", "lista", "rgba(100,160,240,0.16)"], ["Do campo", "lista", "rgba(17,34,51,0.16)"], ["", "lista", "rgba(100,181,246,0.16)"],
          ["Com nome", "ic3", "rgba(100,181,246,0.16)"], ["", "do-app", "rgba(100,160,240,0.22)"], "#000", ["", "lista", "rgba(100,181,246,0.16)"],
          False, ["", "lista", "rgba(100,181,246,0.16)"], False, "Bê", "b", 1, "b", 1, ["", "lista", "rgba(100,181,246,0.16)"], "DIALOG", False,
          True, "DIALOG", ["", "lista", "rgba(100,181,246,0.16)"], "DIV", False, False, True, False, False, True, True, False, True, False, False,
          True, False, True, True, False, True, False, False, True, False, False, True, False, True, True, True, True, True,
          "", "#1b2229", "", "", "não abriu", False], "selectsheet: de novo, carregando, as cores, os títulos e ícones, o modal, o Voltar, o toque, o clique e o teclado")

    # selectsheet.js, o Procurar (o dono: "criar opção de pesquisar no componente do medidor de energia… esse componente
    # deve ter esse padrão de pesquisar em todos os apps"): com 8 opções ou mais; filtrar sem acento nem maiúscula, o grupo,
    # nada, o X, o Enter, as setas e escrever com o foco numa opção
    r.eq(await js("""const res = []; try {
        const w = await quadro((w) => { w.document.body.style.margin = '0'; w.matchMedia = () => ({ matches: true }); });
        await carrega(w, 'selectsheet.js');
        const d = w.document, S = w.__selectSheet, $ = (id) => d.getElementById(id);
        const op = (v, t) => `<option value="${v}">${t}</option>`;
        const oito = [1, 2, 3, 4, 5, 6, 7].map((n) => op(n, 'N' + n)).join('');
        d.body.innerHTML = `<div class="campo"><label for="m">Medidor</label><select id="m">${op('', 'Escolha')}${op('g', 'Consumo total · Geladeira · Cozinha')}${op('l', 'Consumo total · Máquina de lavar · Lavanderia')}${op('t', 'Televisão · Sala')}${op('f', 'Forno · Cozinha')}${op('c', 'Chuveiro · Banheiro')}${op('a', 'Ar · Quarto')}<optgroup label="Lá fora">${op('p', 'Piscina')}<option value="x" disabled>Portão</option></optgroup></select></div>
          <select id="sn">${oito}<optgroup>${op(8, 'N8')}</optgroup><optgroup label="Vazio"></optgroup></select><select id="curta">${op(1, 'Um')}${op(2, 'Dois')}</select>`;
        const aberta = () => d.querySelector('.ss-wrap:not(.out)');
        const fecha = async () => { S.close(); await dorme(450); };
        const vis = () => [...aberta().querySelectorAll('.ss-opt:not([hidden])')].map((x) => x.textContent.trim()).join('|');
        const grupos = () => [...aberta().querySelectorAll('.ss-group:not([hidden])')].map((x) => x.textContent).join('|');
        const tecla = (alvo, key, o) => { const e = new w.KeyboardEvent('keydown', Object.assign({ key, bubbles: true, cancelable: true }, o)); alvo.dispatchEvent(e); return e.defaultPrevented; };
        S.open($('curta')); await dorme(40); res.push(!!aberta().querySelector('.ss-busca'), aberta().querySelector('.ss-sheet').style.height); await fecha();
        S.open($('m')); await dorme(40);
        const b = aberta().querySelector('.ss-busca input'), lx = aberta().querySelector('.ss-limpa'), nada = aberta().querySelector('.ss-nada');
        const escreve = (t) => { b.value = t; b.dispatchEvent(new w.Event('input', { bubbles: true })); };
        res.push(b.type, b.placeholder, b.getAttribute('aria-label'), aberta().querySelector('.ss-list').getAttribute('aria-label'), lx.hidden, nada.hidden, d.activeElement !== b, aberta().querySelector('.ss-sheet').style.height !== '');
        escreve('COZINHA'); res.push(vis(), lx.hidden);
        escreve('lavanderia  maquina'); res.push(vis());
        escreve('la fora'); res.push(vis(), grupos());
        escreve('zzz'); res.push(vis(), grupos(), nada.hidden, tecla(b, 'Enter'), !!aberta());
        const md = new w.MouseEvent('mousedown', { bubbles: true, cancelable: true }); lx.dispatchEvent(md); res.push(md.defaultPrevented);
        lx.click(); res.push(b.value, vis().split('|').length, lx.hidden, nada.hidden, d.activeElement === b, tecla(b, 'Enter'), !!aberta());
        res.push(tecla(b, 'ArrowUp')); tecla(b, 'ArrowDown'); res.push(d.activeElement.textContent.trim());
        tecla(d.activeElement, 'ArrowUp'); res.push(d.activeElement === b);
        tecla(b, 'ArrowDown'); tecla(d.activeElement, 'ArrowDown'); const o2 = d.activeElement;
        res.push(tecla(o2, ' '), tecla(o2, 'Shift'), tecla(o2, 'k', { ctrlKey: true }), tecla(o2, 'k', { metaKey: true }), tecla(o2, 'k', { altKey: true }), d.activeElement === o2);
        tecla(o2, 'p'); res.push(d.activeElement === b);
        escreve('piscina'); tecla(b, 'Enter'); await dorme(450); res.push($('m').value, !!aberta());
        w.matchMedia = () => ({ matches: false });
        S.open($('sn')); await dorme(40);
        const b2 = aberta().querySelector('.ss-busca input');
        res.push(b2.getAttribute('aria-label'), aberta().querySelector('.ss-list').getAttribute('aria-label'));
        b2.value = '8'; b2.dispatchEvent(new w.Event('input')); res.push(vis(), grupos());
        d.body.focus(); aberta().querySelector('.ss-limpa').click(); res.push(d.activeElement === b2, grupos());
        await fecha();
        } catch (e) { res.push("ERRO " + e.stack); }
        return res"""),
         [False, "", "search", "Procurar", "Procurar em Medidor", "Medidor", True, True, True, True,
          "Consumo total · Geladeira · Cozinha|Forno · Cozinha", False, "Consumo total · Máquina de lavar · Lavanderia",
          "Piscina|Portão", "Lá fora", "", "", False, True, True, True, "", 9, True, True, True, True, True, False,
          "Escolha", True, False, False, False, False, False, True, True, "p", False,
          "Procurar", "Opções", "N8", "", False, ""],
         "selectsheet: o Procurar (filtrar, o grupo, nada, o X, o Enter, as setas, escrever já procura)")

    # teclas.js: janelas novas, cada uma com o seu jeito (sem opções, sem raiz, um Shadow DOM com janelas e listas). Do
    # segundo botão de uma linha, a seta desce para a linha de baixo no arquivo que tem o data-abre; no de antes, fica
    segundo = [True, "r5"] if "data-abre" in await (await ctx.request.get(f"{base}/teclas.js")).text() else [False, "r1b"]
    r.eq(await js("""const res = []; try {
        const a = window.tecladoComputador; await carrega(window, 'teclas.js'); res.push(window.tecladoComputador === a);
        const evento = (w, alvo, key, o) => { const e = new w.KeyboardEvent('keydown', Object.assign({ key, bubbles: true, cancelable: true, composed: true }, o)); alvo.dispatchEvent(e); return e.defaultPrevented; };
        // sem opções
        const wa = await quadro(); await carrega(wa, 'teclas.js'); wa.tecladoComputador();
        wa.document.body.innerHTML = '<button id="x1">X</button>'; wa.document.getElementById('x1').focus();
        res.push(evento(wa, wa.document.getElementById('x1'), 'F2'), evento(wa, wa.document.getElementById('x1'), 'Tab'));
        // sem raiz: nada acha a janela, a busca nem o Adicionar
        const wc = await quadro(); await carrega(wc, 'teclas.js'); wc.tecladoComputador({ raiz: () => null, adicionar: '.add' });
        wc.document.body.innerHTML = '<section class="card"><input type="search" id="b"><ul data-resultados><li><button id="r">R</button></li></ul><button class="btn primary" id="p">P</button></section>';
        const C = (id) => wc.document.getElementById(id);
        C('b').focus(); res.push(evento(wc, C('b'), 'ArrowDown'), evento(wc, C('b'), 'F4'), evento(wc, C('b'), 'F2'));
        C('r').focus(); res.push(evento(wc, C('r'), 'Tab', { shiftKey: true }), evento(wc, C('r'), 'Tab'));
        // o app num Shadow DOM, com o Adicionar, as janelas e as listas
        const wb = await quadro(); await carrega(wb, 'teclas.js');
        const db = wb.document; db.body.innerHTML = '<div id="host"></div>';
        const sr = db.getElementById('host').attachShadow({ mode: 'open' });
        sr.innerHTML = `
          <button class="add" disabled>Add0</button><button class="add" id="add1" style="display:none">Add1</button>
          <section class="card" id="cart">
            <input id="campo" type="search">
            <ul data-resultados id="lista">
              <li><button id="r1">R1</button><button id="r1b">R1b</button></li>
              <li><button id="r2" disabled>R2</button></li><li><button id="r3" style="visibility:hidden">R3</button></li>
              <li><button id="r4" tabindex="-1">R4</button></li><li><a href="#" id="r5">R5</a></li>
            </ul>
            <button class="btn primary" id="verde" style="background: rgb(26, 127, 55)"></button>
            <div class="seg" id="seg1"><button id="g1">A</button><button id="g2" class="on">B</button></div>
            <div class="seg" id="seg2"><button id="g3">Só</button></div>
            <span id="solto" tabindex="0">solto</span><input id="texto">
          </section>
          <div class="jan" id="jan" hidden>
            <div class="seg" style="display:grid;grid-template-columns:1fr 1fr" id="grade"><button id="q1">1</button><button id="q2" aria-pressed="true">2</button><button id="q3">3</button><button id="q4">4</button></div>
            <button class="btn primary" id="jpri">OK</button><input id="j1">
            <div class="seg" id="jseg"><button id="jg1">X</button><button id="jg2" aria-checked="true">Y</button></div>
            <input type="search" id="jbusca"><ul data-resultados id="jlista"><li><button id="jr1">J1</button></li><li><button id="jr2">J2</button></li></ul>
            <button id="jfim">Fim</button>
          </div>
          <div class="jan" id="jvazia" hidden><p>nada</p></div>
          <input type="search" id="vazio">`;
        const B = (id) => sr.getElementById(id);
        const foco = () => (sr.activeElement || db.activeElement || {}).id || '';
        let adds = 0, pris = 0; B('add1').addEventListener('click', () => adds++);
        B('verde').addEventListener('click', () => pris++); B('jpri').addEventListener('click', () => pris++);
        wb.tecladoComputador({ raiz: () => sr, janelas: '.jan', adicionar: '.add' });
        const k = (key, o) => evento(wb, sr.activeElement || db.body, key, o);
        const vai = (id) => { B(id).focus(); return foco(); };
        // o jeito da última mexida, também no host
        wb.dispatchEvent(new wb.PointerEvent('pointerdown')); const p1 = db.getElementById('host').getAttribute('data-foco');
        vai('texto'); k('ArrowLeft'); const p2 = db.documentElement.getAttribute('data-foco'); vai('g1'); k('PageDown'); res.push(p1, p2, db.documentElement.getAttribute('data-foco'));
        // o F2: com o Shift, repetido, o Adicionar escondido
        res.push(k('F2', { shiftKey: true }), k('F2', { repeat: true }), k('F2'), adds);
        // a dica ao passar o mouse; o toque e o que não é botão não dão dica
        const passa = (el, tipo = 'mouse') => el.dispatchEvent(new wb.PointerEvent('pointerover', { bubbles: true, composed: true, pointerType: tipo }));
        passa(B('add1')); vai('campo'); passa(B('verde')); passa(B('g1')); passa(B('verde'), 'touch'); passa(B('cart'));
        res.push(B('add1').title, B('verde').title, B('g1').title);
        // o F4: o campo entrega o que foi escrito; sem botão (o foco fora de um cartão); o botão que some antes do toque
        vai('campo'); res.push(k('F4')); await dorme(20); res.push(pris, foco());
        db.body.focus(); B('campo').blur(); res.push(evento(wb, db.body, 'F4'));
        vai('g1'); k('F4'); const vd = B('verde'); vd.remove(); await dorme(20); res.push(pris); B('seg1').before(vd);
        // os resultados: do campo à lista, para baixo, para cima, o Home e o End; a linha que não conta; o Tab fora da janela
        vai('campo'); res.push(k('ArrowDown'), foco()); k('ArrowDown'); res.push(foco()); k('ArrowDown'); res.push(foco()); k('ArrowUp'); res.push(foco());
        k('ArrowUp'); res.push(foco()); vai('r1'); k('End'); res.push(foco()); k('Home'); res.push(foco());
        vai('r1b'); res.push(k('ArrowDown'), foco());
        vai('r1'); res.push(k('Tab', { shiftKey: true }), foco()); vai('r1'); res.push(k('Tab'));
        vai('vazio'); res.push(k('ArrowDown'));
        // as escolhas fora da janela: para o lado, Home, End; uma só; para cima sem outra linha; um campo; fora de um grupo
        vai('g1'); k('ArrowRight'); res.push(foco()); k('ArrowLeft'); res.push(foco()); k('End'); res.push(foco()); k('Home'); res.push(foco());
        res.push(k('ArrowUp')); vai('g3'); res.push(k('ArrowRight')); vai('texto'); res.push(k('ArrowRight')); vai('solto'); res.push(k('ArrowRight'), k('Tab'));
        // com a janela aberta: o Tab dá a volta e para uma vez em cada grupo; as setas na grade; a lista da janela
        B('jan').hidden = false;
        vai('j1'); k('Tab'); res.push(foco()); k('Tab'); res.push(foco()); k('Tab'); res.push(foco()); k('Tab'); res.push(foco()); k('Tab'); res.push(foco());
        k('Tab', { shiftKey: true }); res.push(foco()); vai('jfim'); k('Tab'); res.push(foco()); k('Tab', { shiftKey: true }); res.push(foco());
        vai('q1'); k('ArrowDown'); res.push(foco()); k('ArrowRight'); res.push(foco()); k('ArrowUp'); res.push(foco());
        vai('q1'); res.push(k('ArrowUp'), foco()); vai('q3'); k('ArrowDown'); res.push(foco());
        vai('jbusca'); k('ArrowDown'); res.push(foco()); k('Tab'); res.push(foco());
        vai('jr2'); k('ArrowUp'); res.push(foco()); k('ArrowUp'); res.push(foco());
        vai('g1'); res.push(k('ArrowRight'), k('F2')); vai('campo'); k('Tab'); res.push(foco());
        vai('j1'); res.push(k('F4')); await dorme(20); res.push(pris);
        // uma janela sem nada que pare o Tab
        B('jvazia').hidden = false; vai('j1'); res.push(k('Tab')); B('jvazia').hidden = true;
        // o que não é com ele: com o Ctrl, já tratado, com a caixa de seleção aberta
        res.push(k('Tab', { ctrlKey: true }), k('Tab', { altKey: true }));
        const pre = new wb.KeyboardEvent('keydown', { key: 'Tab', bubbles: true, cancelable: true, composed: true }); pre.preventDefault(); B('j1').dispatchEvent(pre);
        const ss = db.createElement('div'); ss.className = 'ss-wrap'; db.body.append(ss); res.push(k('Tab')); ss.remove();
        } catch (e) { res.push('ERRO ' + e.stack); }
        return res"""),
         [True, False, False, False, False, True, False, False, "ponteiro", "ponteiro", "teclado", False, False, True, 1, "Add1 (F2)", "F4", "",
          True, 1, "", False, 1, True, "r1", "r5", "r5", "r1", "campo", "r5", "r1", *segundo, True, "campo", False, False, "g2", "g1", "g2", "g1",
          False, False, False, False, False, "jg2", "jbusca", "jfim", "q2", "jpri", "q2", "q2", "jfim", "q3", "q4", "q2", True, "q1", "jpri", "jr1",
          "jfim", "jr1", "jbusca", False, False, "q2", True, 2, False, False, False, False], "teclas: de novo, sem opções, sem raiz, o Shadow DOM, o F2 e o F4, a dica, os resultados, as escolhas e a janela")


main("e2e_cob_iguais", body)
