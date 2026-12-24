"""1.103.0 (o dono: "criar botão para avaliar com a IA, para que a IA traga um parecer do consumível, qualidade, etc."): na
ficha de um consumível, a seção Parecer da IA com Avaliar com IA; avaliando, "Avaliando…"; depois, a nota em estrelas, o
resumo, o preço, os pontos fortes e fracos, as dicas, as outras opções, as fontes e Avaliado em, com Buscar de novo. Fechada
e aberta de novo, a ficha mostra o parecer guardado. Um item da casa não tem a seção; com a IA desligada, some. IA simulada,
consumível inventado; 390 px escuro e 320 px claro. 1.107.0: Pesquisas da IA › Pareceres e o Apagar. 1.191.0: em Avaliar
consumíveis, o Todos (manda os ids de todos os consumíveis da lista e avalia de novo) e o Os que faltam (o servidor escolhe),
do mesmo tamanho e lado a lado; o Escolher quais saiu."""
import json

from e2e_lib import OVERFLOW, main


def txt(s):
    return " ".join((s or "").replace("\xa0", " ").split())


async def body(r, p):
    r.start(search=False)
    r.app.request("PUT", "api/settings", {"consumiveis": True})
    st, _, area = r.app.request("POST", "api/rooms", {"kind": "consumiveis"})
    st, _, res = r.app.request("POST", "api/items", {"room": area["room"]["id"], "name": "Pasta térmica Exemplo", "dur": 365})
    cid = res["item"]["id"]
    b = await r.browser(p)
    for tam, tema in (("cel", "dark"), ("estreito", "light")):
        ctx, pg = await r.page(b, tam, tema)
        await r.open(pg, f"#/i/{cid}", ".dlg .ihead")
        sec = pg.locator('[data-slot="item-par"]')
        r.check(await sec.count() == 1, f"{tam}: a seção Parecer da IA na ficha do consumível")
        if tam == "cel":
            r.eq(txt(await sec.locator(".inews-h").inner_text()), "Parecer da IA", "o título")
            btn = sec.locator('[data-act="item-par"]')
            r.eq(txt(await btn.inner_text()), "Avaliar com IA", "o botão")
            await r.shot(pg, "antes")
            await btn.click()
            await pg.wait_for_selector('[data-slot="item-par"] .par', timeout=15000)
            r.check(await sec.locator(".par-nota .on").count() == 4, "a nota em estrelas (4 de 5)")
            t = txt(await sec.inner_text())
            for parte in ("Bem avaliado pelos compradores", "Preço hoje: R$ 20 a R$ 30", "Pontos fortes", "Rende bastante", "Pontos fracos", "Dicas",
                          "Outras opções", "Outra marca de exemplo", "Fonte Avaliações", "Avaliado em", "Buscar de novo"):
                r.check(parte in t, f"o parecer mostra «{parte}»")
            await r.shot(pg, "parecer", full_page=True)
        else:
            await pg.wait_for_selector('[data-slot="item-par"] .par', timeout=8000)
            r.check("Avaliado em" in txt(await sec.inner_text()), "aberta de novo: o parecer guardado")
            r.check(await pg.evaluate(OVERFLOW), "320 px: sem rolagem para o lado")
            await r.shot(pg, "parecer-320", full_page=True)
        await ctx.close()
    # 1.107.0 (o dono: "uma central mesmo de coisas que eu vou buscar de novidades, recursos, avaliações"): Mais › Pesquisas da
    # IA › Pareceres: os consumíveis com a nota, Avaliar consumíveis (1.191.0: Todos ou Os que faltam), a janela de um e o Apagar
    todos = [cid] + [r.app.request("POST", "api/items", {"room": area["room"]["id"], "name": nome, "dur": 90})[2]["item"]["id"]
                     for nome in ("Pilhas AA Exemplo", "Creme Exemplo")]
    ctx, pg = await r.page(b, "cel", "light")
    await r.open(pg, "#/mais", ".menu-list")
    r.eq([txt(await pg.text_content(f'.menu-row[href="#/pesquisas"] {q}')) for q in ("b", ".mb span")], ["Pesquisas da IA", "Novidades, recursos, preços de mercado e pareceres, pela internet."], "no menu Mais")
    await r.open(pg, "#/pesquisas/pareceres", "#p-par-list")
    await pg.wait_for_selector("#p-par-list .nrow", timeout=8000)
    r.eq(await pg.evaluate("[...document.querySelectorAll('#view .more-tabs [role=tab]')].map(t => t.textContent.trim())"), ["Novidades", "Recursos", "Preços de mercado", "Pareceres"], "as quatro abas")
    ROWS = "() => [...document.querySelectorAll('#p-par-list .nrow')].map(b => [b.querySelector('b').textContent, b.querySelector('.nm').textContent, (b.querySelector('.pill') || {}).textContent || ''])"
    rows = await pg.evaluate(ROWS)
    r.eq([x[0] for x in rows], ["Pasta térmica Exemplo", "Creme Exemplo", "Pilhas AA Exemplo"], "os avaliados primeiro")
    r.check(rows[0][2] == "4" and rows[0][1].startswith("Outros · Avaliado") and rows[1][1].endswith("Ainda não avaliado"), f"a nota e quando ({rows[:2]})")
    # 1.191.0 (o dono: "padronizar os botoes"; "ou é todos, ou é os que faltam"): o Todos e o Os que faltam, lado a lado
    bts = await pg.evaluate("""[...document.querySelectorAll('#p-par .btn')].map(b => { const q = b.getBoundingClientRect();
      return [b.textContent.trim(), Math.round(q.width), Math.round(q.height), Math.round(q.top), b.dataset.act]; })""")
    r.eq([(x[0], x[4]) for x in bts], [("Todos", "par-todos"), ("Os que faltam", "par-faltam")], "os dois botões: o Todos e o Os que faltam")
    r.check(bts[0][1:4] == bts[1][1:4], f"do mesmo tamanho, na mesma linha ({bts})")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    await r.shot(pg, "pareceres")
    corpos = []
    pg.on("request", lambda q: corpos.append(q.post_data) if q.url.endswith("/api/parecer/lote") else None)
    await pg.click('[data-act="par-faltam"]')
    await pg.locator(".toast", has_text="2 consumíveis avaliados").wait_for(timeout=20000)
    await pg.wait_for_timeout(500)
    r.eq(corpos, ["{}"], "Os que faltam: o servidor escolhe os que faltam")
    r.check(all(x[2] == "4" for x in await pg.evaluate(ROWS)), "todos com a nota")
    # o Todos: todos têm parecer, e ele avalia de novo os três (os ids de todos os consumíveis da lista)
    corpos.clear()
    await pg.click('[data-act="par-todos"]')
    await pg.locator(".toast", has_text="3 consumíveis avaliados").wait_for(timeout=20000)
    r.check(len(corpos) == 1 and sorted(json.loads(corpos[0]).get("itens") or []) == sorted(todos), f"Todos: manda os três, também os já avaliados ({corpos})")
    # a janela de um: o parecer guardado, Buscar de novo, Apagar e Ver item; Apagar pede confirmação
    await pg.locator("#p-par-list .nrow").first.click()
    await pg.wait_for_selector("dialog.modal .par", timeout=6000)
    r.eq([t.strip() for t in await pg.locator("dialog.modal .dlg-f .btn:visible").all_inner_texts()], ["Buscar de novo", "Apagar", "Ver item"], "Buscar de novo, Apagar e Ver item")
    await pg.click("dialog.modal [data-apagar]")
    await pg.locator('dialog[open] [data-r="1"]').last.click()
    await pg.locator(".toast", has_text="Parecer apagado").wait_for(timeout=6000)
    r.check("Parecer apagado" in await pg.text_content("dialog.modal [data-slot=par]"), "a janela diz que apagou")
    await pg.click("dialog.modal .dlg-h [data-x]")
    await pg.wait_for_timeout(300)
    r.eq(await pg.locator("dialog[open] [data-slot=par]").count(), 0, "o X da janela do parecer fecha")
    rows = await pg.evaluate(ROWS)
    r.check(rows[-1][1].endswith("Ainda não avaliado") and rows[-1][2] == "", f"e a lista também, no fim ({rows[-1]})")
    # 1.109.0 (o dono: "criar opção para apagar todos", igual ao das Novidades): Apagar pesquisas › Apagar pareceres, com a confirmação
    r.eq((await pg.locator("#p-par-clear h2").inner_text()).strip(), "Apagar pesquisas", "o cartão Apagar pesquisas, depois do Avaliar consumíveis")
    await pg.click('#p-par-clear [data-act="par-clear"]')
    await pg.locator('dialog[open] [data-r="1"]').last.click()
    await pg.locator(".toast", has_text="Pareceres apagados").wait_for(timeout=6000)
    await pg.wait_for_timeout(400)
    r.check(all(x[1].endswith("Ainda não avaliado") for x in await pg.evaluate(ROWS)), "todos sem parecer")
    # na ficha: Buscar de novo e Apagar lado a lado
    await r.open(pg, f"#/i/{cid}", ".dlg .ihead")
    if await pg.locator('[data-act="item-par-del"]').count() == 0:
        await pg.click('[data-act="item-par"]')
    await pg.wait_for_selector('[data-act="item-par-del"]', timeout=15000)
    b2 = await pg.evaluate("""[...document.querySelectorAll('[data-slot="item-par"] .inews-acts .btn')].map(b => { const q = b.getBoundingClientRect(); return [b.textContent.trim(), Math.round(q.width), Math.round(q.top)]; })""")
    r.check([x[0] for x in b2] == ["Buscar de novo", "Apagar"] and b2[0][1:] == b2[1][1:], f"na ficha, Buscar de novo e Apagar lado a lado ({b2})")
    await pg.click('[data-act="item-par-del"]')
    await pg.locator('dialog[open] [data-r="1"]').last.click()
    await pg.locator(".toast", has_text="Parecer apagado").wait_for(timeout=6000)
    r.eq(txt(await pg.locator('[data-act="item-par"]').inner_text()), "Avaliar com IA", "apagado: volta o Avaliar com IA")
    await ctx.close()
    # um item da casa não tem a seção; com a IA desligada, some
    st, _, d = r.app.request("GET", "api/data")
    casa = next(i for i in d["items"] if i["room"] != area["room"]["id"])
    ctx, pg = await r.page(b, "cel", "light")
    await r.open(pg, f"#/i/{casa['id']}", ".dlg .ihead")
    r.check(await pg.locator('[data-slot="item-par"]').count() == 0, "um item da casa não tem o Parecer da IA")
    r.app.request("PUT", "api/settings", {"ai": False})
    await r.open(pg, f"#/i/{cid}", ".dlg .ihead")
    r.check(await pg.locator('[data-slot="item-par"]').count() == 0, "a IA desligada: some")
    await ctx.close()
    await b.close()


if __name__ == "__main__":
    main("e2e_parecer", body)
