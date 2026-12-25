"""1.214.0: na revisão da Nota fiscal, o Ignorar ao lado do Consumível e do Item (o dono: "ter opção de adicionar aqui
para ignorar na adição dos consumiveis, que dai ele vai lá para as configurações o EAN ou item"): o EAN, ou o nome sem ele,
vai para o Nunca controlar, e o item para o grupo Ignorados, no fim e fechado ("esses aqui ignorados deixar por ultimo
ocultos dentro de alguma coisa retraivel chamada 'Ignorados'"); o Consumível ou o Item nele tira da lista. E tocar no
Consumível ou no Item não mexe a rolagem ("quando vai clicando nos botões de consumivel ou item o scroll vai se mexendo
sozinho"). A nota lida é trocada por dentro (o window.F): loja, itens e valores inventados."""
import os
import tempfile

from e2e_lib import INV_FAKE, OVERFLOW, main

EAN = "7891000200308"
NOMES = ["Sabão Exemplo", "Detergente Exemplo", "Esponja Exemplo", "Alface Exemplo", "Arroz Exemplo", "Feijão Exemplo",
         "Papel Exemplo", "Sal Exemplo", "Óleo Exemplo", "Vela Exemplo"]
NOTA = {"emitente": "Mercado Exemplo", "data": "21/12/2026", "cnpj": "", "total": 50, "itens": [
    {"nome": n, "qtd": 1, "un": "UN", "preco_total": 5, "destino": "consumivel", **({"ean": EAN} if i == 2 else {})}
    for i, n in enumerate(NOMES)]}
TOPO = "(i) => Math.round(document.querySelector(`dialog[open] [data-nfce-li='${i}']`).getBoundingClientRect().top)"


async def body(r, p):
    r.start(search=False)
    r.app.request("PUT", "api/settings", {"consumiveis": True, "nfce_ignorar": []})
    b = await r.browser(p)
    arq = os.path.join(tempfile.mkdtemp(), "nota.xml")
    with open(arq, "w", encoding="utf-8") as f:
        f.write("<nfeProc>exemplo</nfeProc>")
    for size in ("cel", "pc"):
        r.app.request("PUT", "api/settings", {"nfce_ignorar": []})
        ctx, pg = await r.page(b, size, "dark", sem_csp=True)
        await r.por_dentro(pg, "#/", "#view")
        r.check(await pg.evaluate(INV_FAKE), f"[{size}] a API trocada por dentro")
        await pg.evaluate("""(nota) => { window.F('POST', '^api/nfce/ler$', { nota });
          window.F('GET', '^api/nfce/estado$', { chrome: { disponivel: false }, gerencia: { ligado: false }, pendentes: [], ia_on: false });
          window.SALVOU = null; window.F('POST', '^api/nfce/salvar$', (b) => { window.SALVOU = b; return { ok: true, items: [] }; }); }""", NOTA)
        await pg.evaluate("() => window.INV_T.openCupomFiscal()")
        await pg.wait_for_selector("dialog[open] #nfce-arq", state="attached")
        await pg.set_input_files("dialog[open] #nfce-arq", arq)
        await pg.wait_for_selector("dialog[open] .nfce-li")
        await pg.wait_for_timeout(300)
        dlg = pg.locator("dialog[open]")
        # os três com 50 px, do mesmo tamanho, sem cortar (1.217.4: com 390 px, o Ignorar desce e ocupa a linha dos dois)
        seg = await pg.evaluate("""() => [...document.querySelectorAll('dialog[open] [data-nfce-li="0"] .nfce-dest')].map((b) => { const x = b.getBoundingClientRect();
          const rg = document.createRange(); rg.selectNodeContents(b); const t = rg.getBoundingClientRect();
          return [b.textContent.trim(), Math.round(x.height), Math.round(x.width), t.left >= x.left + 5.5 && t.right <= x.right - 5.5, x.right <= innerWidth + 1]; })""")  # a tolerância do semcorte.js: 6 menos meio
        r.eq([x[0] for x in seg], ["Consumível", "Item", "Ignorar"], f"[{size}] o Consumível, o Item e o Ignorar")
        r.eq({(x[1], x[3], x[4]) for x in seg}, {(50, True, True)}, f"[{size}] 50 px, o texto com folga da borda, dentro da tela")
        a, b_, c = [x[2] for x in seg]
        r.check(abs(a - b_) <= 1 and (abs(c - a) <= 1 if size == "pc" else abs(c - a - b_ - 8) <= 1), f"[{size}] da mesma largura ({[a, b_, c]})")
        # a rolagem: o item tocado fica no mesmo lugar, com o Cômodo do alto aparecendo e sumindo
        await dlg.locator('[data-nfce-li="6"]').scroll_into_view_if_needed()
        await pg.evaluate("() => document.querySelector('dialog[open] [data-nfce-li=\"6\"]').scrollIntoView({ block: 'center' })")
        await pg.wait_for_timeout(200)
        t0 = await pg.evaluate(TOPO, 6)
        r.eq(await dlg.locator(".nfce-comodo").count(), 0, f"[{size}] só consumíveis: sem o Cômodo")
        await dlg.locator('[data-nfce-li="6"] .nfce-dest[data-d="item"]').click()
        await pg.wait_for_selector("dialog[open] .nfce-comodo")
        r.check(abs(await pg.evaluate(TOPO, 6) - t0) <= 1, f"[{size}] o Item: o Cômodo aparece e a linha fica no lugar")
        await dlg.locator('[data-nfce-li="6"] .nfce-dest[data-d="consumivel"]').click()
        await pg.wait_for_selector("dialog[open] .nfce-comodo", state="detached")
        r.check(abs(await pg.evaluate(TOPO, 6) - t0) <= 1, f"[{size}] de volta ao Consumível: a linha fica no lugar")
        # o Ignorar com o EAN: ele vai para a lista; a linha some para os Ignorados (fechado, «1 item») e a de baixo fica no lugar
        await pg.evaluate("() => document.querySelector('dialog[open] [data-nfce-li=\"3\"]').scrollIntoView({ block: 'center' })")
        await pg.wait_for_timeout(200)
        t3 = await pg.evaluate(TOPO, 3)
        await dlg.locator('[data-nfce-li="2"] .nfce-dest[data-d="ignorar"]').click()
        await pg.wait_for_selector("dialog[open] .nfce-ign-grupo")
        r.eq(r.api("GET", "api/data")["settings"]["nfce_ignorar"], [EAN], f"[{size}] o EAN no Nunca controlar")
        r.check(abs(await pg.evaluate(TOPO, 3) - t3) <= 1, f"[{size}] a linha de baixo fica no lugar")
        g = await pg.evaluate("""() => { const g = document.querySelector('dialog[open] .nfce-ign-grupo'), l = g.querySelector(':scope > .lbl');
          return [g.classList.contains('shut'), l.textContent.trim(), l.getAttribute('data-val'), !!g.closest('.nfce-itens'), g === g.parentElement.lastElementChild,
                  Math.round(getComputedStyle(l).fontSize.replace('px', '')), getComputedStyle(l).fontWeight]; }""")
        r.eq(g, [True, "Ignorados", "1 item", True, True, 14, "500"], f"[{size}] o Ignorados no fim, fechado, com quantos")
        r.check(await dlg.locator('.nfce-ign-grupo [data-nfce-li="2"]').is_hidden(), f"[{size}] fechado, a linha escondida")
        # sem o EAN: o nome
        await dlg.locator('[data-nfce-li="4"] .nfce-dest[data-d="ignorar"]').click()
        await pg.wait_for_function("() => document.querySelector('dialog[open] .nfce-ign-grupo > .lbl').getAttribute('data-val') === '2 itens'", timeout=4000)
        r.eq(r.api("GET", "api/data")["settings"]["nfce_ignorar"], [EAN, "Arroz Exemplo"], f"[{size}] sem o EAN, o nome")
        # abre: o Ignorar marcado e desmarcados; continua aberto depois de outro toque
        await dlg.locator(".nfce-ign-grupo > .lbl").click()
        await pg.wait_for_function("() => !document.querySelector('dialog[open] .nfce-ign-grupo').classList.contains('shut')", timeout=4000)
        r.eq(await pg.evaluate("() => [...document.querySelectorAll('dialog[open] .nfce-ign-grupo .nfce-li')].map((l) => [l.dataset.nfceLi, l.classList.contains('off'), l.querySelector('.nfce-dest.on').dataset.d, !!l.querySelector('.nfce-dur')])"),
             [["2", True, "ignorar", False], ["4", True, "ignorar", False]], f"[{size}] os dois, desmarcados, com o Ignorar marcado e sem o Quando repor")
        await r.shot(pg, f"nfce-1214-ignorados-{size}")
        if size == "pc":
            # a lista larga: cada item numa linha só (o nome, os detalhes, os botões e o Quando repor); a 1280 px, em duas
            dois = await pg.evaluate("() => { const l = document.querySelector('dialog[open] .nfce-li'); return l.querySelector('.nfce-info').getBoundingClientRect().top > l.querySelector('.nfce-nome').getBoundingClientRect().bottom; }")
            r.check(dois, "[pc] a 1280 px, os detalhes embaixo do nome")
            vp = pg.viewport_size
            await pg.set_viewport_size({"width": 1920, "height": 1080})
            await pg.wait_for_timeout(400)
            um = await pg.evaluate("""() => { const l = document.querySelector('dialog[open] [data-nfce-li="0"]'), c = (s) => { const b = l.querySelector(s).getBoundingClientRect(); return Math.round(b.top + b.height / 2); };
              const xs = ['.nfce-nome', '.nfce-info', '.nfce-dest-seg', '.nfce-dur'].map((s) => l.querySelector(s).getBoundingClientRect());
              return [new Set(['.nfce-nome', '.nfce-info', '.nfce-dest-seg', '.nfce-dur'].map(c)).size, xs.every((x, i) => i === 0 || x.left >= xs[i - 1].right - 1), Math.round(l.getBoundingClientRect().height)]; }""")
            r.eq(um[:2], [1, True], f"[largo] numa linha só, na ordem ({um})")
            r.check(um[2] <= 76, f"[largo] a linha com a altura de um campo ({um[2]} px)")
            await r.shot(pg, "nfce-1214-largo")
            await pg.set_viewport_size(vp)
            await pg.wait_for_timeout(300)
        await dlg.locator('[data-nfce-li="0"] .nfce-dest[data-d="item"]').click()
        await pg.wait_for_timeout(200)
        r.check(not await pg.evaluate("() => document.querySelector('dialog[open] .nfce-ign-grupo').classList.contains('shut')"), f"[{size}] o Ignorados fica aberto")
        await dlg.locator('[data-nfce-li="0"] .nfce-dest[data-d="consumivel"]').click()
        # o Consumível num ignorado: sai do Nunca controlar e volta marcado para a lista
        await dlg.locator('.nfce-ign-grupo [data-nfce-li="4"] .nfce-dest[data-d="consumivel"]').click()
        await pg.wait_for_function("() => !document.querySelector('dialog[open] [data-nfce-li=\"4\"]').closest('.nfce-ign-grupo')", timeout=4000)
        r.eq(r.api("GET", "api/data")["settings"]["nfce_ignorar"], [EAN], f"[{size}] o Consumível tira o nome da lista")
        r.check(not await pg.evaluate("() => document.querySelector('dialog[open] [data-nfce-li=\"4\"]').classList.contains('off')"), f"[{size}] e volta marcado")
        # o Marcar todos não marca os ignorados; o Adicionar não leva o ignorado
        await dlg.locator('[data-nfce="marcar"][data-v="1"]').click()
        r.check(await pg.evaluate("() => document.querySelector('dialog[open] [data-nfce-li=\"2\"]').classList.contains('off')"), f"[{size}] o Marcar todos deixa o ignorado de fora")
        await dlg.locator('[data-nfce="salvar"]').click()
        await pg.wait_for_function("() => window.SALVOU", timeout=6000)
        r.eq(await pg.evaluate("() => window.SALVOU.itens.map((i) => i.nome)"), [n for i, n in enumerate(NOMES) if i != 2], f"[{size}] o ignorado não vai")
        await ctx.close()
    # Configurações › Opções › Nota fiscal: o código de barras com a marca dele (1.216.0: por extenso)
    r.app.request("PUT", "api/settings", {"nfce_ignorar": [EAN, "alface"]})
    ctx, pg = await r.page(b, "pc", "dark")
    await r.por_dentro(pg, "#/mais/opcoes", "#p-nfce")
    r.eq([" ".join(t.split()) for t in await pg.locator("#p-nfce .nfce-ign-l li .nfce-ign-t").all_inner_texts()], [f"{EAN} código de barras", "alface"], "[pc] o código de barras com a marca")
    await ctx.close()
    # 1.224.0: no celular, o campo na largura toda (o exemplo aparece inteiro) e o Adicionar embaixo; no computador, lado a lado. A
    # marca do código de barras, quando cai para a segunda linha, começa junto do número
    r.app.request("PUT", "api/settings", {"nfce_ignorar": [EAN, "alface", "leite"]})
    for tam, larg, embaixo in (("cel", 390, True), ("estreito", 320, True), ("pc", 1000, True), ("pc", 1280, False)):
        ctx, pg = await r.page(b, tam, "light")
        await pg.set_viewport_size({"width": larg, "height": 800})
        await r.open(pg, "#/config/opcoes", "#p-nfce")
        m = await pg.evaluate("""() => { const c = document.querySelector('#p-nfce'), i = c.querySelector('#nfce-ign-in'), a = i.getBoundingClientRect(), b = c.querySelector('[data-act="nfce-ign-add"]').getBoundingClientRect(), l = c.querySelector('.nfce-ign-add').getBoundingClientRect();
          const t = document.createElement('canvas').getContext('2d'), k = getComputedStyle(i); t.font = `${k.fontWeight} ${k.fontSize} ${k.fontFamily}`;
          const e = c.querySelector('.nfce-ign-t > span'), s = e.querySelector('small').getBoundingClientRect(), g = document.createRange(); g.selectNodeContents(e.firstChild); const n = g.getBoundingClientRect();
          return { embaixo: b.top >= a.bottom, campo: Math.round(l.width - a.width), botao: Math.round(l.width - b.width), cabe: t.measureText(i.placeholder).width <= a.width - 2 * parseFloat(k.borderLeftWidth) - parseFloat(k.paddingLeft) - parseFloat(k.paddingRight),
            marca: s.top >= n.bottom - 2 ? Math.round(s.left - n.left) : Math.round(s.left - n.right) }; }""")
        r.eq((m["embaixo"], m["cabe"]), (embaixo, True), f"[{larg}] o Adicionar {'embaixo do campo' if embaixo else 'ao lado do campo'}, e o exemplo inteiro ({m})")
        if embaixo:
            r.eq((m["campo"], m["botao"]), (0, 0), f"[{larg}] os dois na largura toda")
        r.check(m["marca"] in (0, 8), f"[{larg}] a marca a 8 px do número, ou embaixo dele, no mesmo alinhamento ({m['marca']})")
        r.check(await pg.evaluate(OVERFLOW), f"[{larg}] nada passa da largura")
        await ctx.close()
    r.app.request("PUT", "api/settings", {"nfce_ignorar": []})
    await b.close()


main("nfce_1214", body)
