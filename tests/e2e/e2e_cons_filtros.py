"""1.155.0 (o dono, nos Consumíveis: "criar parte de filtros e adicionar: Vencendo esta semana, vencendo este mês, vencendo
mês que vem"): o cartão do alto da lista tem o Filtros (Todos, Vence esta semana, Vence este mês, Vence mês que vem) junto do
Agrupar por; a lista, a contagem e o Selecionar seguem o filtro; fechado, o Filtros diz o escolhido; o aparelho lembra.
Esta semana vai de hoje ao domingo; este mês, de hoje ao fim do mês (com esta semana); o mês que vem, inteiro; o que já
acabou e o que não tem duração ficam fora dos três. 1.215.0 (o dono: "filtros por data também precisam de um Outro."): o Outro
período, com o De e o Até no calendário. O dia fixo no navegador (uma quarta-feira, 11/11/2026) e os consumíveis inventados, com
a duração contada de 1º/11."""
import datetime

from e2e_lib import OVERFLOW, main

HOOK = "window.INV_TEST = (f) => { window.__f = f; };"
HOJE = datetime.datetime(2026, 11, 11, 10, 0)  # quarta: a semana vai até o domingo, 15
ITENS = [("Pilhas velhas", 5), ("Detergente", 10), ("Esponja", 14), ("Sabão em pó", 15), ("Filtro de café", 21),
         ("Amaciante", 22), ("Pasta térmica", 45), ("Fita isolante", 120), ("Lâmpada reserva", 0)]
ESPERA = {"": sorted(n for n, _d in ITENS), "semana": ["Detergente", "Esponja"],
          "mes": sorted(["Detergente", "Esponja", "Sabão em pó", "Filtro de café", "Amaciante"]), "proximo": ["Pasta térmica"]}


def txt(s):
    return " ".join((s or "").replace("\xa0", " ").split())


async def nomes(pg):
    return sorted(txt(t) for t in await pg.locator("#view .mscreen.cons .irow .nm").all_inner_texts())


async def body(r, p):
    r.start(search=False)
    r.app.request("PUT", "api/settings", {"consumiveis": True})
    st, _, area = r.app.request("POST", "api/rooms", {"kind": "consumiveis"})
    area = area["room"]
    for nome, dias in ITENS:
        r.app.request("POST", "api/items", {"room": area["id"], "name": nome, "_restore": True, **({"dur": dias, "durAt": "2026-11-01T08:00:00"} if dias else {})})
    b = await r.browser(p)
    ctx, pg = await r.page(b, "pc", "light", init=HOOK)
    await ctx.clock.set_fixed_time(HOJE)
    await r.open(pg, "#/consumiveis", ".irow")
    r.eq(await pg.locator(".alto-lista #cons-filtros-h + .seg.cons-vence + .agrupar").count(), 1, "o Filtros e o Agrupar por no mesmo cartão, o Filtros em cima")
    r.eq([txt(t) for t in await pg.locator(".seg.cons-vence button").all_inner_texts()],
         ["Todos", "Vence esta semana", "Vence este mês", "Vence mês que vem", "Amados", "Odiados", "Outro período"], "as escolhas do Filtros (1.178.0: com os Amados e os Odiados; 1.215.0: o Outro no fim)")
    r.eq(await pg.get_attribute('.seg.cons-vence [data-v=""]', "aria-pressed"), "true", "de início, Todos")
    r.eq(await nomes(pg), ESPERA[""], "Todos: a lista inteira")
    larg = await pg.evaluate("[...document.querySelectorAll('.seg.cons-vence button')].map(b => [Math.round(b.getBoundingClientRect().top), Math.round(b.getBoundingClientRect().width)])")
    r.check(len({t for t, _w in larg}) <= 3 and len({w for _t, w in larg[:6]}) == 1, f"no computador, os seis do mesmo tamanho ({larg})")
    r.check(await pg.evaluate("(() => { const g = document.querySelector('.seg.cons-vence').getBoundingClientRect(), b = [...document.querySelectorAll('.seg.cons-vence button')].map((x) => x.getBoundingClientRect().right); return Math.abs(g.right - Math.max(...b)) <= 6 && Math.abs(g.right - b[b.length - 1]) <= 6; })()"),
            "e o Outro período até o fim da linha")
    for k in ("semana", "mes", "proximo"):
        await pg.click(f'.seg.cons-vence [data-v="{k}"]')
        await pg.wait_for_selector(f'.seg.cons-vence [data-v="{k}"][aria-pressed="true"]')
        r.eq(await nomes(pg), ESPERA[k], f"{k}: só os que vencem nesse período")
        n = len(ESPERA[k])
        r.eq(txt(await pg.text_content(".mscreen.cons .ssum-n")), f"{n} consumíve{'l' if n == 1 else 'is'}", f"{k}: a contagem segue o filtro")
    await r.shot(pg, "filtro-proximo-pc")
    # o Selecionar marca só os que aparecem
    await pg.click('.seg.cons-vence [data-v="semana"]')
    await pg.wait_for_selector('.seg.cons-vence [data-v="semana"][aria-pressed="true"]')
    await pg.click('.mscreen.cons [data-act="sel-start"]')
    await pg.click('.mscreen.cons [data-act="sel-all"]')
    r.eq(txt(await pg.text_content(".mscreen.cons .sel-n")), "2 selecionados", "Todos, no Selecionar: só os que o filtro mostra")
    await pg.click('.mscreen.cons [data-act="sel-end"]')
    # fechado, o escolhido ao lado do nome; o aparelho lembra
    await pg.click("#cons-filtros-h")
    await pg.wait_for_selector('#cons-filtros-h[aria-expanded="false"]')
    r.eq(txt(await pg.text_content("#cons-filtros-h")), "Filtros · Vence esta semana", "fechado, o Filtros diz o escolhido")
    r.check(not await pg.locator(".seg.cons-vence").is_visible(), "fechado, sem as escolhas")
    await pg.reload()
    await pg.wait_for_selector(".mscreen.cons .irow")
    r.eq(await nomes(pg), ESPERA["semana"], "o aparelho lembra o filtro")
    r.eq(await pg.get_attribute("#cons-filtros-h", "aria-expanded"), "false", "e o Filtros fechado")
    await pg.click("#cons-filtros-h")
    await pg.click('.seg.cons-vence [data-v=""]')
    await pg.wait_for_selector('.seg.cons-vence [data-v=""][aria-pressed="true"]')
    r.eq(await nomes(pg), ESPERA[""], "Todos de novo: a lista inteira")
    # 1.215.0: o Outro período abre o De e o Até (de hoje a daqui a 30 dias); o dia escolhido filtra na hora
    await pg.click('.seg.cons-vence [data-v="periodo"]')
    await pg.wait_for_selector(".sub-box.cons-periodo")
    lados = lambda: pg.locator(".cons-periodo .chip").all_inner_texts()  # noqa: E731
    r.eq([txt(t) for t in await lados()], ["De 11/11/2026", "Até 11/12/2026"], "de hoje a daqui a 30 dias, de início")
    r.eq(await nomes(pg), ESPERA["mes"], "só os que vencem no período")
    await pg.click("#cons-per-ate")
    await pg.wait_for_selector('.cons-periodo .tcal-d.on[data-day="2026-12-11"]')
    r.eq([await pg.get_attribute(f"#cons-per-{k}", "aria-expanded") for k in ("de", "ate")], ["false", "true"], "o mês abre embaixo, no dia do Até")
    await r.shot(pg, "filtro-periodo-pc")
    await pg.click('.cons-periodo .tcal-d[data-day="2026-12-16"]')
    await pg.wait_for_function("() => document.querySelector('#cons-per-ate').textContent.includes('16/12/2026')")
    r.eq(await nomes(pg), sorted(ESPERA["mes"] + ["Pasta térmica"]), "até 16/12: a Pasta térmica entra, na hora")
    r.eq([await pg.locator(".cons-periodo .tcal-d").count(), await pg.evaluate("document.activeElement.id")], [0, "cons-per-ate"], "o mês fecha, e o foco volta ao botão")
    # o que já acabou também entra (o que o Vence não mostra); o De depois do Até leva o Até junto
    await pg.click("#cons-per-de")
    await pg.click('.cons-periodo .tcal-d[data-day="2026-11-06"]')
    await pg.wait_for_function("() => document.querySelector('#cons-per-de').textContent.includes('06/11/2026')")
    r.check("Pilhas velhas" in await nomes(pg), "de 06/11: também o que acabou nesse dia")
    await pg.click("#cons-per-ate")
    await pg.click('.cons-periodo [data-cal="-1"]')
    await pg.click('.cons-periodo .tcal-d[data-day="2026-11-04"]')
    await pg.wait_for_function("() => document.querySelector('#cons-per-de').textContent.includes('04/11/2026')")
    r.eq([txt(t) for t in await lados()], ["De 04/11/2026", "Até 04/11/2026"], "o Até antes do De leva o De junto: nunca um período ao contrário")
    r.eq(txt(await pg.text_content('[data-slot="cons-nada"]')), "Nenhum consumível vence nesse período.", "nada no período: o aviso")
    # fechado, o Filtros diz o período, e não «Outro»; o aparelho lembra
    await pg.evaluate("localStorage.setItem('inv:cons-periodo', JSON.stringify({ de: '2026-12-01', ate: '2027-03-31' }))")
    await pg.reload()
    await pg.wait_for_selector(".mscreen.cons .irow")
    r.eq(await nomes(pg), ["Fita isolante", "Pasta térmica"], "o aparelho lembra o período")
    await pg.click("#cons-filtros-h")
    await pg.wait_for_selector('#cons-filtros-h[aria-expanded="false"]')
    r.eq(txt(await pg.text_content("#cons-filtros-h")), "Filtros · 01/12 a 31/03/2027", "fechado, o Filtros diz o período, com o ano só quando não é o de agora")
    r.check(not await pg.locator(".cons-periodo").is_visible(), "fechado, sem o De e o Até")
    await pg.click("#cons-filtros-h")
    await pg.click('.seg.cons-vence [data-v=""]')
    await pg.wait_for_selector('.seg.cons-vence [data-v=""][aria-pressed="true"]')
    r.eq(await pg.locator(".cons-periodo").count(), 0, "noutra escolha, o De e o Até saem")
    # as contas, em dias que mudam: o domingo, a virada do mês e do ano (a duração contada de 1º/11: 29 é 30/11, 30 é 01/12,
    # 35 é 06/12, 60 é 31/12, 61 é 01/01)
    casos = [("2026-11-15", 14, "semana", True), ("2026-11-15", 15, "semana", False), ("2026-11-11", 9, "semana", False),
             ("2026-11-30", 29, "mes", True), ("2026-11-30", 30, "mes", False), ("2026-11-30", 35, "semana", True),
             ("2026-11-30", 30, "proximo", True), ("2026-11-30", 60, "proximo", True), ("2026-11-30", 61, "proximo", False),
             ("2026-12-28", 61, "proximo", True), ("2026-11-11", 0, "mes", False), ("2026-11-11", 9, "", True)]
    got = await pg.evaluate("""(cs) => cs.map(([hoje, dias, f]) => { const [y, m, d] = hoje.split('-').map(Number);
      return __f.venceNo(dias ? { dur: dias, durAt: '2026-11-01T08:00:00' } : {}, f, new Date(y, m - 1, d)); })""",
                            [[h, d, f] for h, d, f, _e in casos])
    r.eq(got, [e for _h, _d, _f, e in casos], "a conta de cada filtro, no domingo, na virada do mês e do ano")
    await ctx.close()

    # no celular, dois por linha, do mesmo tamanho, sem passar da largura; e com nada no período, o aviso
    ctx, pg = await r.page(b, "estreito", "dark")
    await ctx.clock.set_fixed_time(datetime.datetime(2027, 4, 1, 10, 0))
    await r.open(pg, "#/consumiveis", ".irow")
    larg = await pg.evaluate("[...document.querySelectorAll('.seg.cons-vence button')].map(b => Math.round(b.getBoundingClientRect().width))")
    r.check(len(set(larg[:6])) == 1 and larg[6] > 2 * larg[0], f"no celular, os botões do mesmo tamanho, e o último na largura toda ({larg})")
    linhas = await pg.evaluate("Object.values([...document.querySelectorAll('.seg.cons-vence button')].reduce((m, b) => { const t = Math.round(b.getBoundingClientRect().top); m[t] = (m[t] || 0) + 1; return m; }, {}))")
    r.eq(linhas, [2, 2, 2, 1], "dois por linha (as seis escolhas, com os Amados e os Odiados, em três linhas), e o Outro período na linha dele")
    await pg.click('.seg.cons-vence [data-v="semana"]')
    await pg.wait_for_selector('[data-slot="cons-nada"]')
    r.eq(txt(await pg.text_content('[data-slot="cons-nada"]')), "Nenhum consumível vence nesse período.", "nada no período: o aviso")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado em 320 px")
    await r.shot(pg, "filtro-vazio-estreito")
    await pg.click('.seg.cons-vence [data-v="periodo"]')
    await pg.click("#cons-per-de")
    await pg.wait_for_selector(".cons-periodo .tcal-d.on")
    r.eq(await pg.evaluate("[...document.querySelectorAll('.cons-periodo .chip')].map((b) => [b.scrollWidth > b.clientWidth, Math.round(b.parentElement.getBoundingClientRect().right - b.getBoundingClientRect().right)])"),
         [[False, 0], [False, 0]], "o De e o Até inteiros, um embaixo do outro, até o fim do quadro")
    r.check(await pg.evaluate(OVERFLOW), "com o mês aberto, sem rolagem para o lado em 320 px")
    await r.shot(pg, "filtro-periodo-estreito")
    await ctx.close()
    await b.close()


main("cons_filtros", body)
