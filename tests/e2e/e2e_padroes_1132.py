"""1.132.0, os padrões da família (PADROES.md): o Filtros e o Agrupar por num cartão só (o dono: "colocar os filtros e o
agrupar por dentro de algum card para ficar com as bordas padrões dos apps"); o Adicionar do Buscar abre com o cômodo e a
categoria dos filtros (o dono: "os apps precisam ser inteligentes e saber definir algumas coisas padrões ao adicionar novo
item com base na tela"); no computador, o Mais sem o que a barra lateral já tem (o dono: "se as opções aparecem na barra
lateral na tela, não faz sentido aparecer no mais")."""
from e2e_lib import OVERFLOW, main

CARTAO = """(() => { const c = document.querySelector('.sbar .alto-lista'); if (!c) return null; const s = getComputedStyle(c);
  return [!!c.querySelector('.filtros-h'), !!c.querySelector('.agrupar'), !!c.querySelector('.sfilters'), parseFloat(s.borderTopWidth) > 0,
    parseFloat(s.borderTopLeftRadius) > 0]; })()"""


async def body(r, p):
    r.start(search=False)
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "dark", accent="azul")

    # -- o cartão do alto da busca
    await r.open(pg, "#/buscar", ".sbar")
    r.eq(await pg.evaluate(CARTAO), [True, True, True, True, True], "o Filtros, os filtros e o Agrupar por dentro de um cartão com borda e cantos")
    r.eq(await pg.locator(".sbar .alto-lista").count(), 1, "um cartão só para os dois")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    await r.shot(pg, "busca-cartao")
    # num cômodo, o Agrupar por também num cartão
    await r.open(pg, "#/c/sala", ".rhead")
    r.eq(await pg.locator("#view .alto-lista .agrupar").count(), 1, "no cômodo, o Agrupar por dentro do cartão")

    # -- o Adicionar do Buscar com o cômodo e a categoria dos filtros
    await r.open(pg, "#/buscar?room=quarto&cat=moveis", ".ssum")
    await pg.click(".tabbar .tab-add")
    await pg.wait_for_selector('[data-go="item"], #f-name')  # o menu do + ou já o item: espera um dos dois antes de olhar
    item = pg.locator('[data-go="item"]')
    if await item.count():
        await item.click()
    await pg.wait_for_selector("#f-room")
    r.eq([await pg.input_value("#f-room"), await pg.input_value("#f-cat")], ["quarto", "moveis"], "o item novo já vem no Quarto, em Móveis")
    await pg.click('[data-ed="cancel"]')
    await pg.wait_for_selector("#f-room", state="detached")
    # sem filtro, como sempre (o último cômodo usado, sem categoria)
    await r.open(pg, "#/buscar", ".sbar")
    await pg.click(".tabbar .tab-add")
    await pg.wait_for_selector('[data-go="item"], #f-name')  # o menu do + ou já o item: espera um dos dois antes de olhar
    item = pg.locator('[data-go="item"]')
    if await item.count():
        await item.click()
    await pg.wait_for_selector("#f-cat")
    r.eq(await pg.input_value("#f-cat"), "", "sem filtro, sem categoria escolhida")
    await pg.click('[data-ed="cancel"]')
    await pg.wait_for_selector("#f-cat", state="detached")

    # -- o Mais: no celular, tudo; no computador, sem o que está na barra lateral
    await r.open(pg, "#/mais", ".menu-list")
    vis = "[...document.querySelectorAll('.menu-list > li')].filter(l => l.offsetParent).map(l => l.querySelector('b').textContent)"
    r.check("Relatório do inventário" in await pg.evaluate(vis), "no celular, o Relatório no Mais")
    await ctx.close()
    ctx, pc = await r.page(b, "pc", "light", accent="azul")
    await r.open(pc, "#/mais", ".menu-list")
    itens = await pc.evaluate(vis)
    r.check("Relatório do inventário" not in itens and "Gráficos" not in itens, f"no computador, o Relatório e os Gráficos (1.171.0) só na barra lateral ({itens})")
    top = await pc.evaluate("getComputedStyle([...document.querySelectorAll('.menu-list > li')].find(l => l.offsetParent).querySelector('.menu-row')).borderTopWidth")
    r.eq(top, "0px", "a primeira linha que aparece fica sem a linha de cima")
    await r.shot(pc, "mais-computador")
    await ctx.close()
    await b.close()


main("padroes_1132", body)
