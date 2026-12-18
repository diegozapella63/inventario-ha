"""1.208.0, as medidas da skill padroes-tela (o coordenador, com a auditoria _revisao/padroes-fora.md, InventarIA 1 a 7):
os botões de escolha em 500 14px/1.2, borda 1.5px e cantos 12 (o Filtros e o Agrupar por iguais; o marcado em 600); o nome
de um grupo com o ícone de 18 px, a 8 px dos botões; o nome de um campo a 8 px do campo; o campo com a borda de 1.5px e os
16px; e nada passa da largura nem corta em 390 e 320 px. Dados inventados da prévia."""
from e2e_lib import OVERFLOW, main

# a letra, o peso, a borda (o navegador arredonda os 1.5px para os pixels da tela: compara com um de 1.5px ali) e os cantos
ESTILO = """(sel) => { const e = document.querySelector(sel); if (!e) return null; const s = getComputedStyle(e);
  const t = document.createElement('div'); t.style.borderTop = '1.5px solid'; document.body.append(t); const b15 = getComputedStyle(t).borderTopWidth; t.remove();
  return [s.fontSize, s.fontWeight, s.borderTopWidth === b15 ? '1.5px' : s.borderTopWidth, s.borderTopLeftRadius]; }"""
# o vão entre o fim de um e o começo do outro
VAO = """([a, b]) => Math.round(document.querySelector(b).getBoundingClientRect().top - document.querySelector(a).getBoundingClientRect().bottom)"""
CORTADOS = """(sel) => [...document.querySelectorAll(sel)].filter(b => b.offsetParent && b.scrollWidth > b.clientWidth + 1).map(b => b.textContent.trim())"""
ICONE = """(sel) => { const i = document.querySelector(sel + ' svg'), t = document.createElement('span'); t.style.color = 'var(--tag-text)';
  document.querySelector(sel).append(t); const c = getComputedStyle(t).color; t.remove();
  return [Math.round(i.getBoundingClientRect().width), getComputedStyle(i).color === c, getComputedStyle(document.querySelector(sel)).columnGap]; }"""


async def body(r, p):
    r.start(search=False)
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "light")

    # -- o Buscar: as escolhas do Filtros e do Agrupar por
    await r.open(pg, "#/buscar", ".sbar")
    if not await pg.locator(".sfilters").is_visible():
        await pg.locator(".sbar .filtros-h").click()
    await pg.wait_for_selector(".sf-pick .pk")
    esc = ["14px", "500", "1.5px", "12px"]
    r.eq(await pg.evaluate(ESTILO, ".sf-pick .pk:not(.on)"), esc, "as escolhas do Filtros: 500 14px, borda 1.5px, cantos 12")
    r.eq(await pg.evaluate(ESTILO, ".seg.agrupar-seg button:not([aria-pressed='true'])"), esc, "as do Agrupar por do mesmo jeito")
    r.eq((await pg.evaluate(ESTILO, ".sf-pick .pk.on"))[1], "600", "a marcada em 600")
    r.eq(await pg.evaluate(ICONE, ".sf-grupo > .sf-t"), [18, True, "8px"], "o nome do grupo com o ícone de 18 px na cor do app, 8 px até o nome")
    r.eq(await pg.evaluate(VAO, [".sf-grupo > .sf-t", ".sf-grupo > .sf-pick"]), 8, "8 px do nome do grupo aos botões")
    r.check(await pg.evaluate(OVERFLOW), "390 px: nada passa da largura")
    r.eq(await pg.evaluate(CORTADOS, ".sbar button"), [], "390 px: nenhum botão cortado")
    await pg.set_viewport_size({"width": 320, "height": 800})
    await pg.wait_for_timeout(300)
    r.check(await pg.evaluate(OVERFLOW), "320 px: nada passa da largura")
    r.eq(await pg.evaluate(CORTADOS, ".sbar button"), [], "320 px: nenhum botão cortado")
    await r.shot(pg, "padroes-1208-filtros-320")
    await ctx.close()

    # -- a janela do item: o nome do campo a 8 px do campo; o campo com a borda de 1.5px e os 16px
    ctx, pg = await r.page(b, "cel", "dark")
    await r.open(pg, "#/buscar", ".sbar")
    await pg.click(".tabbar .tab-add")
    await pg.wait_for_selector('[data-go="item"], #f-name')
    item = pg.locator('[data-go="item"]')
    if await item.count():
        await item.click()
    await pg.wait_for_selector("#f-name")
    r.eq(await pg.evaluate(VAO, ["label[for='f-name']", "#f-name"]), 8, "8 px do nome do campo ao campo")
    st = await pg.evaluate(ESTILO, "#f-name")
    r.eq([st[0], st[2]], ["16px", "1.5px"], "o campo em 16px, com a borda de 1.5px")
    await r.shot(pg, "padroes-1208-item")
    await ctx.close()
    await b.close()


main("padroes_1208", body)
