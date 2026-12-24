"""1.212.0: na Nota fiscal, o Quando repor ao lado de cada consumível (vai para o servidor como a duração), o que casa
com o Nunca controlar vem desmarcado e com o selo, e a lista do Nunca controlar em Configurações › Opções › Nota fiscal
(o campo e o Adicionar, o Enter, o X). A nota lida é trocada por dentro (o window.F): loja, itens e valores inventados."""
import os
import tempfile

from e2e_lib import INV_FAKE, main

NOTA = {"emitente": "Mercado Exemplo", "data": "18/12/2026", "cnpj": "", "total": 40, "itens": [
    {"nome": "Café Exemplo", "qtd": 1, "un": "UN", "preco_total": 24.5, "destino": "consumivel", "ean": "7891000100103", "foto": True},
    {"nome": "Alface Crespa", "qtd": 1, "un": "UN", "preco_total": 3.5, "destino": "consumivel", "ignorado": "alface"},
    {"nome": "Panela Exemplo", "qtd": 1, "un": "UN", "preco_total": 12, "destino": "item"}]}


async def body(r, p):
    r.start(search=False)
    r.app.request("PUT", "api/settings", {"consumiveis": True})
    b = await r.browser(p)
    arq = os.path.join(tempfile.mkdtemp(), "nota.xml")
    with open(arq, "w", encoding="utf-8") as f:
        f.write("<nfeProc>exemplo</nfeProc>")
    for size in ("cel", "estreito", "pc"):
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
        li = dlg.locator(".nfce-li")
        # o Nunca controlar: desmarcado e com o selo; os outros marcados
        # 1.214.0: a alface vai para o fim, no grupo Ignorados (fechado), com o Ignorar marcado
        r.eq([await li.nth(i).evaluate("(e) => e.classList.contains('off')") for i in range(3)], [False, False, True], f"[{size}] a alface desmarcada")
        r.eq(await li.nth(2).evaluate("(e) => !!e.closest('.nfce-ign-grupo') && e.querySelector('.nfce-dest.on').dataset.d"), "ignorar", f"[{size}] a alface nos Ignorados")
        # o Quando repor: só nos consumíveis, na altura dos campos, dentro da tela
        r.eq([await li.nth(i).locator(".nfce-dur").count() for i in range(3)], [1, 0, 0], f"[{size}] o Quando repor só nos consumíveis (o ignorado sem ele)")
        cx = await pg.evaluate("""() => [...document.querySelectorAll('dialog[open] .nfce-dur')].map((s) => { const b = s.getBoundingClientRect(), d = s.closest('dialog').getBoundingClientRect(); return [Math.round(b.height), b.right <= d.right + 1 && b.left >= d.left - 1]; })""")
        r.eq(cx, [[50, True]], f"[{size}] o Quando repor com 50 px, dentro da janela")
        # 1.217.4 (o dono, com o print da nota: "A imagem e aquela linha deve ficar acima dos botões ali, e os botões consumível e quando
        # repor devem ficar no mesmo padrão"): no celular, o nome, a foto com os detalhes, os três botões e o Quando repor, um embaixo
        # do outro, começando onde começa o nome ("Eles devem começar com espaçamento a esquerda maior, igual o Repor estava"); em
        # todas as telas, o Quando repor com a letra, a borda, os cantos e a altura dos três, na largura deles
        linha = await pg.evaluate("""() => { const l = document.querySelector('dialog[open] .nfce-li'), c = (s) => l.querySelector(s).getBoundingClientRect(), n = c('.nfce-nome'), i = c('.nfce-info'), g = c('.nfce-dest-seg'), d = c('.nfce-dur');
          const j = (e) => { const x = getComputedStyle(e), t = getComputedStyle(e.querySelector('span')); return [x.fontSize, x.fontWeight, x.color, t.fontSize, x.borderTopWidth, x.borderTopColor, x.borderRadius, x.backgroundColor, e.querySelector('svg').getBoundingClientRect().width, Math.round(e.getBoundingClientRect().height)].join(' '); };
          return [i.top >= n.bottom && g.top >= i.bottom && d.top >= g.bottom, i.left === n.left && g.left === n.left && g.right === n.right, Math.round(d.left - g.left), Math.round(d.right - g.right), j(l.querySelector('.nfce-dest:not(.on)')) === j(l.querySelector('.nfce-dur'))]; }""")
        r.eq(linha, [size != "pc", size != "pc", 0, 0, True], f"[{size}] a foto e os detalhes em cima dos botões, alinhados ao nome, e o Quando repor no padrão deles")
        if size == "cel":
            # sem a barra de rolagem, que num celular não ocupa lugar: com 412 px os três cabem lado a lado; com 390, o Ignorar desce
            await pg.add_style_tag(content="* { scrollbar-width: none !important; } *::-webkit-scrollbar { display: none !important; }")
            await pg.evaluate("() => document.querySelector('dialog[open] .nfce-info').insertAdjacentHTML('afterbegin', `<img class=\"nfce-foto\" alt=\"\" width=\"40\" height=\"40\" src=\"data:image/svg+xml,${encodeURIComponent('<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 40 40\"><rect x=\"12\" y=\"5\" width=\"16\" height=\"30\" rx=\"4\" fill=\"#8a4b2a\"/></svg>')}\">`)")
            # 1.217.5: larga, as letras uns 4 px mais largas, como no Linux do GitHub: a letra continua com 14 px
            for w, larga, fileiras in ((412, 0, [3]), (412, .4, [3]), (390, 0, [2, 1])):
                await pg.add_style_tag(content=".nfce-dest-seg .pk span { letter-spacing: %spx !important; }" % larga)
                await pg.set_viewport_size({"width": w + 20, "height": 844})
                await pg.wait_for_timeout(250)
                await pg.set_viewport_size({"width": w, "height": 844})
                await pg.wait_for_timeout(500)
                v = await pg.evaluate("""() => { const l = document.querySelector('dialog[open] .nfce-li'), b = [...l.querySelectorAll('.nfce-dest')], y = b.map((x) => Math.round(x.getBoundingClientRect().top));
                  return [[...new Set(y)].map((k) => y.filter((q) => q === k).length), [...new Set([...b, l.querySelector('.nfce-dur')].map((x) => getComputedStyle(x.querySelector('span')).fontSize))].join(), b.every((x) => x.scrollWidth <= x.clientWidth), l.querySelectorAll('.nfce-dest svg').length, Math.round(l.parentElement.clientWidth)]; }""")
                r.eq(v[:4], [fileiras, "14px", True, 3], f"[{w}{', letras largas' if larga else ''}] os botões e o Quando repor com a letra de 14 px, sem cortar e com os ícones (a lista com {v[4]} px)")
                await pg.locator("dialog[open] .nfce-lista").first.screenshot(path=r.shot_path(f"nota-{w}{'-larga' if larga else ''}"))
        # 1.215.0: a caixa de seleção virou o botão que abre as escolhas embaixo da linha, com o Outro no fim
        bt = li.nth(0).locator(".nfce-dur")
        r.eq([(await bt.inner_text()).strip(), await bt.get_attribute("aria-expanded"), await li.nth(0).locator(".nfce-dur-ops").count()], ["Quando repor", "false", 0], f"[{size}] fechado, só o botão")
        await bt.click()
        ops = li.nth(0).locator(".nfce-dur-ops .chip")
        r.eq([t.strip().replace("\n", " ") for t in await ops.all_inner_texts()],
             ["Sem duração", "1 semana", "15 dias", "1 mês", "3 meses", "6 meses", "1 ano", "Outro"], f"[{size}] as opções")
        pontas = await pg.evaluate("""() => { const g = document.querySelector('dialog[open] .nfce-dur-ops .chips').getBoundingClientRect(), b = [...document.querySelectorAll('dialog[open] .nfce-dur-ops .chip')].map((x) => x.getBoundingClientRect());
          return [new Set(b.map((x) => Math.round(x.width))).size, Math.round(g.right - Math.max(...b.map((x) => x.right))), Math.min(...b.map((x) => x.height)) >= 44]; }""")
        r.eq(pontas, [1, 0, True], f"[{size}] os botões do mesmo tamanho, até o fim da linha")
        # a casa de teste não tem a foto do Café na base local (o servidor responde 404): a imagem some, sem ficar quebrada
        await pg.wait_for_function("() => !document.querySelector('dialog[open] img.nfce-foto')", timeout=4000)
        r.eq(await li.nth(0).locator("img.nfce-foto").count(), 0, f"[{size}] a foto que não baixou some")
        r.eq(await li.nth(1).locator("img.nfce-foto").count(), 0, f"[{size}] sem foto, sem a imagem")
        # o Outro: o número e a unidade; fora da faixa, a tela diz qual é e nada segue
        await ops.last.click()
        await pg.fill("dialog[open] [data-nfce-durn]", "20")
        await li.nth(0).locator('[data-nfce="dur-un"][data-d="365"]').click()
        await dlg.locator('[data-nfce="salvar"]').click()
        await pg.wait_for_timeout(300)
        r.eq([(await li.nth(0).locator(".nfce-dur-ops .err").inner_text()).strip(), await pg.evaluate("() => window.SALVOU")], ["De 1 dia a 10 anos.", None], f"[{size}] 20 anos: diz a faixa e não salva")
        await li.nth(0).locator('[data-nfce="dur-un"][data-d="7"]').click()
        await pg.fill("dialog[open] [data-nfce-durn]", "6")
        r.eq((await li.nth(0).locator(".nfce-dur").inner_text()).strip(), "Em 6 semanas", f"[{size}] o botão diz o escolhido, e não «Outro»")
        await r.shot(pg, f"nfce-1212-outro-{size}")
        await li.nth(0).locator('[data-nfce="dur-pronta"][data-d="30"]').click()
        r.eq([(await li.nth(0).locator(".nfce-dur").inner_text()).strip(), await li.nth(0).locator(".nfce-dur-ops").count()], ["Em 1 mês", 0], f"[{size}] uma das prontas fecha as escolhas")
        await r.shot(pg, f"nfce-1212-{size}")
        await dlg.locator('[data-nfce="salvar"]').click()
        await pg.wait_for_function("() => window.SALVOU", timeout=6000)
        enviados = await pg.evaluate("() => window.SALVOU.itens.map((i) => [i.nome, i.dur || 0])")
        r.eq(enviados, [["Café Exemplo", 30], ["Panela Exemplo", 0]], f"[{size}] o Quando repor vai junto; a alface não vai")
        await ctx.close()
    # Configurações › Opções › Nota fiscal: o Nunca controlar
    for size in ("cel", "pc"):
        ctx, pg = await r.page(b, size, "light")
        await r.open(pg, "#/config/opcoes", "#p-nfce")
        r.check("Nada na lista." in await pg.inner_text("#p-nfce"), f"[{size}] a lista vazia diz que está vazia")
        await pg.fill("#nfce-ign-in", "alface")
        await pg.press("#nfce-ign-in", "Enter")
        await pg.wait_for_selector("#p-nfce .nfce-ign-l li")
        await pg.fill("#nfce-ign-in", "0705.19")
        await pg.click('#p-nfce [data-act="nfce-ign-add"]')
        await pg.wait_for_function("() => document.querySelectorAll('#p-nfce .nfce-ign-l li').length === 2")
        r.eq([" ".join(t.split()) for t in await pg.locator("#p-nfce .nfce-ign-t").all_inner_texts()], ["alface", "070519 NCM"], f"[{size}] o nome, e o NCM com a marca dele ao lado")
        alt = await pg.evaluate("""() => [document.querySelector('#nfce-ign-in'), document.querySelector('[data-act="nfce-ign-add"]'), document.querySelector('#p-nfce .nfce-ign-l li')].map((e) => Math.round(e.getBoundingClientRect().height))""")
        r.eq(alt, [50, 50, 50], f"[{size}] o campo, o Adicionar e cada linha com 50 px")
        r.check(await pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth"), f"[{size}] nada passa da largura")
        await r.shot(pg, f"nfce-1212-opcoes-{size}")
        await pg.click('#p-nfce [data-act="nfce-ign-x"][data-v="0"]')
        await pg.wait_for_function("() => document.querySelectorAll('#p-nfce .nfce-ign-l li').length === 1")
        r.eq(r.api("GET", "api/data")["settings"]["nfce_ignorar"], ["070519"], f"[{size}] o X tira e grava")
        r.api("PUT", "api/settings", {"nfce_ignorar": []})
        await ctx.close()
    await b.close()


main("nfce_1212", body)
