"""1.209.0 (o dono: "no cadastro de comodos também temos que ter o recurso de informar uma cor, igual as categorias, e essa cor
deve refletir nos botões dos comodos em todos os apps"; "colocar … a cor do comodo, igual a lista ao lado"): o campo Cor no
Novo cômodo e no Editar cômodo; o pontinho na cor do cômodo na barra lateral, em Cômodos, no alto do cômodo, na linha do item
e no título do grupo; o botão do cômodo no Cômodo do item e no Filtros do Buscar com o pontinho e, marcado, o fundo na cor
dele, medido pela régua contra o da categoria (o mesmo papel); a cor do app continua a mesma. Dados da casa de teste."""
from e2e_lib import OVERFLOW, main

# a régua da skill padroes-tela (medidas.md): o elemento novo contra a referência do mesmo papel; [] quando são iguais
REGUA = """([novo, ref]) => {
  const P = ['font-size', 'font-weight', 'line-height', 'font-family', 'text-transform', 'letter-spacing', 'padding-top',
    'padding-bottom', 'border-top-width', 'border-top-left-radius', 'column-gap', 'flex-direction'];
  const med = (e) => { const c = getComputedStyle(e), o = {}; for (const p of P) o[p] = c.getPropertyValue(p);
    o.altura = Math.round(e.getBoundingClientRect().height); const i = e.querySelector('svg');
    o.icone = i ? Math.round(i.getBoundingClientRect().width) : 0; return o; };
  const a = document.querySelector(novo), b = document.querySelector(ref);
  if (!a || !b) return ['não achei ' + (a ? ref : novo)];
  const A = med(a), B = med(b);
  return Object.keys(A).filter(k => A[k] !== B[k]).map(k => `${k}: ${A[k]} ≠ ${B[k]} (referência)`);
}"""
# o botão: a cor do pontinho, o fundo e a borda; e a cor do app (o --tag do <html>, a do tema)
BOTAO = """(sel) => { const e = document.querySelector(sel); if (!e) return null; const d = e.querySelector('.cat-dot'), s = getComputedStyle(e);
  return { cor: e.dataset.accent || '', ponto: d ? getComputedStyle(d).backgroundColor : '', fundo: s.backgroundColor, borda: s.borderTopColor,
    app: getComputedStyle(document.documentElement).getPropertyValue('--tag').trim() }; }"""
# a cor de uma das 12 da paleta (o --a do [data-accent]), a borda e o fundo marcado esperado (18% dela sobre o fundo do botão),
# medidos num elemento ao lado do botão (o mesmo --surface)
TINTA = """([k, perto]) => { const t = document.createElement('span'); t.dataset.accent = k;
  t.style.cssText = 'display:block;color:var(--a);border-top:1px solid var(--a-edge);background:color-mix(in srgb, var(--a) 18%, var(--surface))';
  (document.querySelector(perto) || document.body).append(t); const s = getComputedStyle(t), o = [s.color, s.borderTopColor, s.backgroundColor];
  t.remove(); return o; }"""
APP = """() => getComputedStyle(document.documentElement).getPropertyValue('--tag').trim()"""
PONTOS = """(sel) => [...document.querySelectorAll(sel)].map(d => d.dataset.accent)"""


async def body(r, p):
    r.start()
    b = await r.browser(p)
    for tema in ("light", "dark"):
        ctx, pg = await r.page(b, "cel", tema)
        await pg.set_viewport_size({"width": 390, "height": 860})
        app0 = None

        # -- Cômodos: o pontinho na cor de cada um, na ordem (a primeira livre da paleta)
        await r.open(pg, "#/comodos", ".ilist.rooms")
        app0 = await pg.evaluate(APP)
        r.eq((await pg.evaluate(PONTOS, ".ilist.rooms .croom .nm > .cat-dot"))[:3], ["vermelho", "coral", "laranja"], f"{tema}: Cômodos, o pontinho na cor de cada cômodo")
        vermelho = await pg.evaluate(TINTA, ["vermelho", "body"])
        r.eq(await pg.evaluate("() => getComputedStyle(document.querySelector('.ilist.rooms .croom .nm > .cat-dot')).backgroundColor"), vermelho[0], f"{tema}: o pontinho da Sala no vermelho")

        # -- o Novo cômodo: o campo Cor com a próxima livre; a escolhida vai para o cômodo
        await pg.click(".tabbar .tab-add")
        await pg.wait_for_selector("#rn-name")
        r.eq(await pg.evaluate("() => document.querySelector('dialog .swatches.cn-cores input:checked')?.value"), "turquesa", f"{tema}: Novo cômodo, a Cor com a primeira livre")
        await pg.fill("#rn-name", f"Garagem {tema}")
        await pg.click('dialog .swatches.cn-cores .sw[data-accent="rosa"]')
        await r.shot(pg, f"novo-{tema}-390")
        await pg.click("dialog [data-ok]")
        await pg.wait_for_selector("#rn-name", state="detached")
        novo = next(x for x in r.data()["rooms"] if x["name"] == f"Garagem {tema}")
        r.eq(novo.get("cor"), "rosa", f"{tema}: o cômodo novo gravado na cor escolhida")

        # -- o alto do cômodo: o pontinho ao lado do código
        await r.open(pg, "#/c/sala", ".rhead")
        r.eq(await pg.evaluate(PONTOS, ".rhead-name > .cat-dot"), ["vermelho"], f"{tema}: o alto do cômodo com o pontinho")

        # -- o Editar cômodo: a Cor marcada é a do cômodo; trocar grava
        await r.open(pg, "#/comodos", ".ilist.rooms")
        await pg.click('[data-act="room-edit"][data-room="quarto"]')
        await pg.wait_for_selector("#re-name")
        r.eq(await pg.evaluate("() => document.querySelector('dialog .swatches.cn-cores input:checked')?.value"), "laranja", f"{tema}: Editar cômodo, a Cor do cômodo marcada")
        await pg.click('dialog .swatches.cn-cores .sw[data-accent="azul"]')
        await pg.click('dialog [data-re="save"]')
        await pg.wait_for_selector("#re-name", state="detached")
        r.eq(next(x for x in r.data()["rooms"] if x["id"] == "quarto").get("cor"), "azul", f"{tema}: o Editar cômodo grava a cor")
        r.eq(await pg.evaluate("() => document.querySelector('.ilist.rooms li[data-id=\"quarto\"] .nm > .cat-dot')?.dataset.accent"), "azul", f"{tema}: e a lista mostra a cor nova")
        r.api("PUT", "api/rooms/quarto", {"cor": "laranja"})

        # -- o Cômodo do item: o botão com o pontinho; marcado, o fundo na cor do cômodo e a borda nela; a régua contra a categoria
        await r.open(pg, "#/c/cozinha", ".rhead")
        await pg.click(".tabbar .tab-add")
        await pg.wait_for_selector('[data-go="item"], #f-name')
        item = pg.locator('[data-go="item"]')
        if await item.count():
            await item.click()
        await pg.wait_for_selector('#f-room-g .pk[data-v="sala"]')
        r.eq(await pg.evaluate("() => document.querySelector('#f-room-g .pk.on')?.dataset.v"), "cozinha", f"{tema}: o Novo item no cômodo de onde veio")
        r.eq(await pg.evaluate(REGUA, ['#f-room-g .pk.pk-acc:not(.on)', '#f-cat-g .pk.pk-acc:not(.on)']), [], f"{tema}: o botão do cômodo igual ao da categoria (a régua)")
        r.eq(await pg.evaluate(REGUA, ['#f-room-g .pk.pk-acc.on', '#f-cat-g .pk.pk-acc:not(.on)']), ["font-weight: 600 ≠ 500 (referência)"], f"{tema}: o marcado só muda o peso")
        b0 = await pg.evaluate(BOTAO, '#f-room-g .pk[data-v="sala"]')
        r.eq([b0["cor"], b0["ponto"]], ["vermelho", vermelho[0]], f"{tema}: o botão da Sala com o pontinho vermelho")
        vermelho = await pg.evaluate(TINTA, ["vermelho", "#f-room-g"])
        coral = await pg.evaluate(TINTA, ["coral", "#f-room-g"])
        b1 = await pg.evaluate(BOTAO, '#f-room-g .pk[data-v="cozinha"]')
        r.eq([b1["fundo"], b1["borda"]], [coral[2], coral[1]], f"{tema}: a Cozinha marcada no fundo coral a 18% e a borda coral")
        await pg.click('#f-room-g .pk[data-v="sala"]')
        await pg.wait_for_selector('#f-room-g .pk.on[data-v="sala"]')
        b2 = await pg.evaluate(BOTAO, '#f-room-g .pk[data-v="sala"]')
        r.eq([b2["fundo"], b2["borda"], b2["app"]], [vermelho[2], vermelho[1], app0], f"{tema}: tocar na Sala pinta o botão dela; a cor do app não muda")
        r.check(await pg.evaluate(OVERFLOW), f"{tema}: 390 px, nada passa da largura na janela")
        await r.shot(pg, f"item-{tema}-390")
        await ctx.close()

        # -- o Buscar: o filtro do cômodo com o pontinho; a linha do item com o pontinho do cômodo
        ctx, pg = await r.page(b, "cel", tema)
        await pg.set_viewport_size({"width": 390, "height": 860})
        await r.open(pg, "#/buscar?tipo=casa", ".sbar")
        if not await pg.locator(".sfilters").is_visible():
            await pg.locator(".sbar .filtros-h").click()
        await pg.wait_for_selector('.sf-pick .pk[data-sf="sala"]')
        r.eq(await pg.evaluate(REGUA, ['.sf-pick .pk.pk-acc[data-sf="sala"]', '.sf-pick .pk.pk-acc[data-sf="moveis"]']), [], f"{tema}: o filtro do cômodo igual ao da categoria (a régua)")
        r.eq((await pg.evaluate(BOTAO, '.sf-pick .pk[data-sf="sala"]'))["cor"], "vermelho", f"{tema}: o filtro da Sala com o pontinho")
        r.eq(await pg.evaluate(PONTOS, '.sf-pick .pk[data-sf=""] .cat-dot'), [], f"{tema}: Todos os cômodos sem pontinho")
        r.check("vermelho" in await pg.evaluate(PONTOS, ".ilist .irow .z > .cat-dot"), f"{tema}: a linha do item com o pontinho do cômodo")
        await r.shot(pg, f"buscar-{tema}-390")
        await ctx.close()

    # -- o computador: a barra lateral com o pontinho de cada cômodo
    ctx, pg = await r.page(b, "pc", "light")
    await r.open(pg, "#/", ".kpis, .tag")
    await pg.wait_for_selector("#side .side-room .rn > .cat-dot")
    r.eq((await pg.evaluate(PONTOS, "#side .side-room .rn > .cat-dot"))[:2], ["vermelho", "coral"], "1280 px: a barra lateral com o pontinho de cada cômodo")
    r.check(await pg.evaluate(OVERFLOW), "1280 px: nada passa da largura")
    await r.shot(pg, "lateral-1280")
    await ctx.close()
    await b.close()


main("comodos_cor", body)
