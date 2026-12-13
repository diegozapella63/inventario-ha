"""1.102.0 (o dono: "agrupar por vencimento, onde mostra o que está vencendo essa semana, esse mês, mês que vem"): em
Consumíveis, Agrupar por Vencimento põe cada consumível no grupo do Dura até, o que acaba primeiro no alto. A Semana que
vem (o dono: "ao agrupar por data ter a opção Essa Semana e Semana que vem"): Já acabou; Esta semana (até o domingo, com o
de hoje); Semana que vem (de segunda a domingo); Este mês (o resto do mês); Mês que vem; Depois; Sem duração; cada grupo só
com algum consumível. Sem os Consumíveis por cômodo, o Agrupar por mostra Categoria e Vencimento. O dia fixo no navegador
(uma quarta-feira, 11/11/2026) e os consumíveis inventados, com a duração contada de 1º/11."""
import datetime

from e2e_lib import OVERFLOW, main

HOOK = "window.INV_TEST = (f) => { window.__f = f; };"
HOJE = datetime.datetime(2026, 11, 11, 10, 0)  # quarta: a semana vai até o domingo, 15; a que vem, de 16 a 22
ITENS = [("Pilhas velhas", 5, "Já acabou"), ("Detergente", 10, "Esta semana"), ("Esponja", 14, "Esta semana"),
         ("Sabão em pó", 15, "Semana que vem"), ("Filtro de café", 21, "Semana que vem"), ("Amaciante", 22, "Este mês"),
         ("Pasta térmica", 45, "Mês que vem"), ("Fita isolante", 120, "Depois"), ("Lâmpada reserva", 0, "Sem duração")]


def txt(s):
    return " ".join((s or "").replace("\xa0", " ").split())


async def body(r, p):
    r.start(search=False)
    r.app.request("PUT", "api/settings", {"consumiveis": True})
    st, _, area = r.app.request("POST", "api/rooms", {"kind": "consumiveis"})
    area = area["room"]
    for nome, dias, _g in ITENS:  # a duração contada de 1º/11 (o durAt), pelo Desfazer (_restore), que guarda a data
        r.app.request("POST", "api/items", {"room": area["id"], "name": nome, "_restore": True, **({"dur": dias, "durAt": "2026-11-01T08:00:00"} if dias else {})})
    b = await r.browser(p)
    ctx, pg = await r.page(b, "pc", "light", init=HOOK)
    await ctx.clock.set_fixed_time(HOJE)
    await r.open(pg, "#/consumiveis", ".irow")
    r.eq([txt(t) for t in await pg.locator(".agrupar .seg button").all_inner_texts()], ["Categoria", "Vencimento"], "sem os Consumíveis por cômodo: Categoria e Vencimento")
    await pg.click('.agrupar [data-v="vence"]')
    await pg.wait_for_selector('.zone[data-zk^="v:"]')
    grupos = []
    for _n, _d, g in ITENS:
        if g not in grupos:
            grupos.append(g)
    r.eq([txt(t) for t in await pg.locator(".zone .zone-h h3").all_inner_texts()], grupos, "os grupos do vencimento, na ordem: a Semana que vem antes do Este mês")
    for g in grupos:
        nomes = [txt(t) for t in await pg.locator(".zone", has=pg.locator(".zone-h h3", has_text=g)).first.locator(".irow .nm").all_inner_texts()]
        r.eq(nomes, [n for n, _d, gg in ITENS if gg == g], f"{g}: os dele, o que acaba primeiro no alto")
    await r.shot(pg, "vencimento-pc", full_page=True)
    # 1.172.2 (o dono: "vermelho é o que acabou, coloca amarelo o que acaba essa semana, coloca outra cor no que acaba este
    # mês"): a cor da data na linha (1.174.2: a data no `.iv-btn`, na linha do nome, fora dos botões)
    tons = await pg.evaluate("""(ns) => ns.map((n) => { const li = [...document.querySelectorAll('li.ia-li')].find((l) => (l.querySelector('.nm') || {}).textContent === n);
      const a = li && li.querySelector('.iv-btn .ate'); return a ? [[...a.classList].filter((c) => ['fim', 'semana', 'mes'].includes(c)).join(' '), getComputedStyle(a).color] : null; })""",
                             ["Pilhas velhas", "Detergente", "Sabão em pó", "Amaciante", "Pasta térmica"])
    r.eq([t[0] for t in tons], ["fim", "semana", "mes", "mes", ""], "a data: acabou, esta semana (com a de hoje), este mês (com a semana que vem no mesmo mês), depois")
    r.eq(len({t[1] for t in tons}), 4, f"quatro cores diferentes ({[t[1] for t in tons]})")
    # 1.176.1 (o dono: "Faz o até a data ali ficar com uma linha embaixo para ficar claro que dá para clicar nele"): cada data
    # sublinhada, na cor dela; o quanto dura, não
    linhas = await pg.evaluate("""() => [...document.querySelectorAll('li.dur-li > .iv-btn')].filter((b) => b.offsetParent).map((b) => {
      const v = getComputedStyle(b.querySelector('.val')), q = b.querySelector('.qty');
      return [v.textDecorationLine, v.textDecorationColor === v.color, q ? getComputedStyle(q).textDecorationLine : 'none']; })""")
    r.check(linhas and all(t[0] == "underline" and t[1] and t[2] == "none" for t in linhas), f"a data de cada linha sublinhada, na cor dela, e o quanto dura sem a linha ({linhas[:3]})")
    r.eq(await pg.evaluate("[[5, 11], [14, 11], [29, 11], [30, 11], [28, 28], [29, 28]].map(([d, h]) => __f.durTom({ dur: d, durAt: '2026-11-01T08:00:00' }, new Date(2026, 10, h)))"),
         ["fim", "semana", "mes", "", "semana", "mes"], "o tom de cada data: o último dia do mês é do mês; o 1º do mês que vem, não; num sábado, o domingo é desta semana e a segunda, do mês")
    # as datas de cada grupo, pela regra do app (o venceGrupo), em dias que mudam a conta: o domingo, a segunda e a virada do
    # ano (a duração contada de 1º/11: 60 dias é 31/12, 63 é 03/01, 64 é 04/01)
    casos = [("2026-11-15", 14, "semana"), ("2026-11-15", 15, "semana-vem"), ("2026-11-15", 21, "semana-vem"), ("2026-11-15", 22, "mes"),
             ("2026-11-09", 14, "semana"), ("2026-11-09", 15, "semana-vem"), ("2026-11-09", 22, "mes"),
             ("2026-12-28", 60, "semana"), ("2026-12-28", 63, "semana"), ("2026-12-28", 64, "semana-vem"), ("2026-12-28", 70, "semana-vem"),
             ("2026-12-28", 71, "proximo"), ("2026-12-28", 92, "depois"), ("2026-11-11", 9, "acabou"), ("2026-11-11", 10, "semana")]
    got = await pg.evaluate("""(cs) => cs.map(([hoje, dias]) => { const [y, m, d] = hoje.split('-').map(Number);
      return __f.venceGrupo({ dur: dias, durAt: '2026-11-01T08:00:00' }, new Date(y, m - 1, d)); })""",
                            [[h, d] for h, d, _g in casos])
    r.eq(got, [g for _h, _d, g in casos], "o grupo de cada data, contado de domingo, de segunda e na virada do ano")
    r.eq(await pg.evaluate("__f.vence().map(([k]) => k)"), ["acabou", "semana", "semana-vem", "mes", "proximo", "depois", "sem"], "os grupos, na ordem")
    await pg.reload()
    await pg.wait_for_selector('.zone[data-zk^="v:"]')
    r.eq(await pg.get_attribute('.agrupar [data-v="vence"]', "aria-pressed"), "true", "o aparelho lembra o agrupamento")
    await ctx.close()
    ctx, pg = await r.page(b, "cel", "dark")
    await ctx.clock.set_fixed_time(HOJE)
    await r.open(pg, "#/consumiveis", ".irow")
    await pg.click('.agrupar [data-v="vence"]')
    await pg.wait_for_selector('.zone[data-zk^="v:"]')
    r.eq([txt(t) for t in await pg.locator(".zone .zone-h h3").all_inner_texts()], grupos, "no celular, os mesmos grupos")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    await r.shot(pg, "vencimento", full_page=True)
    await ctx.close()
    # 1.102.1: em 320 px as escolhas cabem numa linha, sem nada cortado
    ctx, pg = await r.page(b, "estreito", "light")
    await r.open(pg, "#/consumiveis", ".irow")
    caixas = [await x.bounding_box() for x in await pg.locator(".agrupar .seg button").all()]
    r.check(len({round(c["y"]) for c in caixas}) == 1, "320 px: numa linha")
    cortado = await pg.evaluate("() => [...document.querySelectorAll('.agrupar .seg button > span')].filter(s => s.scrollWidth > s.clientWidth + 1).map(s => s.textContent)")
    r.check(not cortado, f"320 px: nenhum nome cortado {cortado}")
    r.check(await pg.evaluate(OVERFLOW), "320 px: sem rolagem para o lado")
    await r.shot(pg, "vencimento-320")
    await ctx.close()
    await b.close()


if __name__ == "__main__":
    main("e2e_cons_vence", body)
