"""1.155.0 (o dono: "no inventaria a parte de comodos deve ir para o mais e dar lugar a parte de itens, já que temos bens e
consumiveis, nada mais justo que ter a parte de itens. Seria basicamente a parte do buscar, mas sem as possibilidades de
filtrar por consumiveis, bens, etc."): a 3ª aba é **Itens** (#/itens): o Buscar só com os itens da casa, sem o filtro do
tipo; os Cômodos ficam no Mais (com o ‹ Mais); o quadro Itens da casa do Agora abre os Itens; no computador, a barra
lateral tem Itens, Bens e Consumíveis. A casa de teste, com um bem inventado."""
from e2e_lib import OVERFLOW, main


def txt(s):
    return " ".join((s or "").replace("\xa0", " ").split())


async def body(r, p):
    r.start(search=False)
    r.api("PUT", "api/settings", {"bens": True})
    st, _, bens = r.app.request("POST", "api/rooms", {"kind": "bens"})
    r.app.request("POST", "api/items", {"room": bens["room"]["id"], "name": "Carro do Beto", "cat": "veiculos", "value": 30000})
    casa = [i for i in r.data()["items"] if i["room"] != bens["room"]["id"]]
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "light", user="Ana")
    await r.open(pg, "#/", ".tag")
    r.eq([txt(await pg.text_content('.tabbar [data-tab="rooms"]')), await pg.get_attribute('.tabbar [data-tab="rooms"]', "href")], ["Itens", "#/itens"], "a 3ª aba é Itens")
    r.eq(await pg.get_attribute('a.tipo:has-text("Itens da casa")', "href"), "#/itens", "o quadro Itens da casa do Agora abre os Itens")
    await pg.click('.tabbar [data-tab="rooms"]')
    await pg.wait_for_selector("#results .irow")
    r.eq(txt(await pg.text_content("#topbar .page-title")), "Itens", "a tela Itens, com o título")
    r.eq(await pg.locator("#topbar .page-title .sec-ic svg").count(), 1, "o título com o ícone")
    r.eq(await pg.get_attribute('.tabbar [data-tab="rooms"]', "aria-current"), "page", "a aba Itens marcada")
    r.eq(await pg.locator("#topbar .uplink").count(), 0, "na aba, sem o ‹ Mais")
    r.eq(await pg.locator('[data-input="search-tipo"]').count(), 0, "sem o filtro do tipo")
    r.eq(await pg.locator('[data-input="search-room"]').count(), 1, "com o filtro do cômodo")
    r.eq(await pg.locator("#results .irow", has_text="Carro do Beto").count(), 0, "só os itens da casa: o bem fica fora")
    r.check(await pg.locator("#results .irow").count() > 0 and len(casa) > 0, "os itens da casa aparecem")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    await r.shot(pg, "itens-cel")
    # o filtro do cômodo fica na tela Itens
    sala = next(x for x in r.data()["rooms"] if x["id"] == "sala")
    await pg.select_option('[data-input="search-room"]', sala["id"])
    await pg.wait_for_timeout(300)
    r.check(pg.url.split("#")[1].startswith("/itens") and "room=sala" in pg.url, f"o filtro fica no endereço dos Itens ({pg.url.split('#')[1]})")
    r.check("tipo=" not in pg.url, "sem o tipo no endereço")
    nomes = {txt(t) for t in await pg.locator("#results .irow .nm").all_inner_texts()}
    r.check(nomes and nomes <= {i["name"] for i in casa if i["room"] == "sala"}, f"só os da Sala ({sorted(nomes)[:3]})")
    # o Buscar continua com o tipo
    await r.open(pg, "#/buscar", ".sbar")
    r.eq(await pg.locator('[data-input="search-tipo"]').count(), 1, "o Buscar continua com o filtro do tipo")
    # os Cômodos no Mais
    await r.open(pg, "#/mais", ".menu-list")
    menu = await pg.evaluate("[...document.querySelectorAll('.menu-row')].map(a => a.getAttribute('href'))")
    r.check("#/comodos" in menu and "#/itens" not in menu, f"o Mais com Cômodos e sem Itens, que está na barra ({menu[:3]})")
    await pg.click('.menu-row[href="#/comodos"]')
    await pg.wait_for_selector(".ilist.rooms")
    r.eq(txt(await pg.text_content("#topbar .uplink")), "Mais", "os Cômodos pelo Mais, com o ‹ Mais")
    r.eq(await pg.get_attribute('.tabbar [data-tab="data"]', "aria-current"), "page", "e o Mais marcado na barra")
    await ctx.close()

    ctx, pg = await r.page(b, "pc", "dark", user="Ana")
    await r.open(pg, "#/itens", "#results .irow")
    nav = [txt(t) for t in await pg.locator("#side .nav a").all_inner_texts()]
    r.check("Itens" in nav and "Bens" in nav and "Cômodos" not in nav, f"no computador, a barra lateral com Itens e Bens, sem Cômodos ({nav})")
    r.eq(await pg.get_attribute('#side .nav a[href="#/itens"]', "aria-current"), "page", "Itens marcado na barra lateral")
    await r.open(pg, "#/mais", ".menu-list")
    r.check(await pg.locator('.menu-row[href="#/comodos"]').is_visible(), "no computador, os Cômodos continuam no Mais")
    r.check(not await pg.locator('.menu-row[href="#/itens"]').is_visible(), "e os Itens, que estão na barra lateral, não")
    await r.shot(pg, "itens-pc")
    await ctx.close()

    # 1.216.0: um nome com aspas, < e > (de uma nota, de uma página, de um arquivo importado) é texto também no lápis da linha:
    # antes, um <style> no nome deixava a tela em branco, e o leitor de tela lia só até as aspas
    r.api("PUT", "api/settings", {"consumiveis": True})
    r.api("POST", "api/rooms", {"kind": "consumiveis"})
    nomes = {"sala": 'Estante 24" <style>*{display:none}</style>', bens["room"]["id"]: 'Moto "<b>azul</b>" & prata', "consumiveis": "Creme 'A' < 20 <i>x</i>"}
    for sala, nome in nomes.items():
        r.api("POST", "api/items", {"room": sala, "name": nome, "value": 10})
    for size in ("cel", "pc"):
        ctx, pg = await r.page(b, size, "light", user="Ana")
        for tela, onde in (("#/buscar", list(nomes)), ("#/itens", ["sala"]), ("#/c/sala", ["sala"]), ("#/consumiveis", ["consumiveis"]), ("#/bens", [bens["room"]["id"]])):
            await r.open(pg, tela, "#view .irow")
            lapis = await pg.evaluate("[...document.querySelectorAll('#view [data-act=\"item-edit\"]')].map((x) => [x.getAttribute('aria-label'), x.title])")
            for sala in onde:
                r.check([f"Editar {nomes[sala]}"] * 2 in lapis, f"[{size}] {tela}: o lápis com o nome inteiro ({nomes[sala]})")
                r.check(await pg.locator("#view .nm", has_text=nomes[sala]).first.is_visible(), f"[{size}] {tela}: a linha aparece, com o nome como texto")
            r.eq(await pg.evaluate("document.querySelectorAll('#view style, #view .ia-t *').length"), 0, f"[{size}] {tela}: nada do nome entra como código")
        await ctx.close()
    await b.close()


main("itens_aba", body)
