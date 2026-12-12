"""1.170.0 (o dono, na tela Itens: "botão de por a venda igual o bens ja faz"): na tela Itens (#/itens), a linha de cada
item tem o Pôr à venda, como nos Bens e no cômodo; à venda, o ⋯ no celular (Vendido, Alterar venda, Tirar da venda,
com o Desfazer) e os três com o nome no computador. O Buscar continua só com os links. A casa de teste, inventada."""
from e2e_lib import OVERFLOW, main

VISIVEIS = "(sel) => [...document.querySelectorAll(sel + ' .iacts .ia-b')].filter(b => b.offsetParent).map(b => b.dataset.act)"


def txt(s):
    return " ".join((s or "").split())


async def body(r, p):
    r.start()
    sala = [i for i in r.data()["items"] if i["room"] == "sala"]
    um, dois = sala[0]["id"], sala[1]["id"]

    def item(k):
        return next((i for i in r.data()["items"] if i["id"] == k), None)

    def linha(k):
        return f'#results li.ia-li:has(> a.irow[href="#/i/{k}"])'

    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "light")
    await r.open(pg, "#/itens", "#results .ia-li")
    r.eq(await pg.evaluate(VISIVEIS, linha(um)), ["venda-por"], "no celular, o Pôr à venda na linha (só o ícone)")
    r.eq(await pg.get_attribute(f'{linha(um)} [data-act="venda-por"]', "aria-label"), "Pôr à venda", "com o nome para o leitor de tela")
    r.eq(await pg.locator(f'{linha(um)} > a.irow').get_attribute("href"), f"#/i/{um}", "o toque no nome continua abrindo a ficha")
    r.check(await pg.evaluate(OVERFLOW), "a tela Itens cabe na largura")
    await pg.click(f'{linha(um)} [data-act="venda-por"]')
    await pg.wait_for_selector("dialog.modal [data-vp]")
    r.eq(txt(await pg.text_content("dialog.modal .dlg-h h2")), "Pôr à venda", "a janela de sempre")
    await pg.fill("#vp-preco", "123")
    await pg.click("dialog.modal [data-ok]")
    await pg.locator(".toast", has_text="À venda").wait_for(timeout=6000)
    r.eq(item(um)["sale"].get("price"), 123, "à venda, com o preço de venda")
    await pg.wait_for_selector(f'{linha(um)} [data-act="linha-venda"]')
    r.eq(await pg.evaluate(VISIVEIS, linha(um)), ["linha-venda"], "à venda, a linha ganha o ⋯")
    r.eq(await pg.locator(f'{linha(um)} .venda-tag').count(), 1, "e a etiqueta À venda")
    await r.shot(pg, "itens-venda-384")
    # o mesmo botão tira da venda (o ⋯), com o Desfazer
    await pg.click(f'{linha(um)} [data-act="linha-venda"]')
    await pg.click('dialog[open] [data-go="venda-tirar"]')
    await pg.locator(".toast", has_text="Fora da venda").wait_for(timeout=6000)
    r.check("sale" not in item(um), "Tirar da venda")
    await pg.wait_for_selector(f'{linha(um)} [data-act="venda-por"]')
    await pg.locator(".toast button", has_text="Desfazer").click()
    await pg.wait_for_timeout(700)
    r.eq(item(um)["sale"].get("price"), 123, "o Desfazer põe à venda de novo")
    # o Buscar sem os botões da venda: só o lápis (1.172.0), escondido no celular estreito (a ficha tem o Editar)
    await r.open(pg, "#/buscar", "#results .irow")
    r.eq(await pg.locator("#results [data-act^='venda'], #results [data-act='linha-venda']").count(), 0, "o Buscar sem os botões da venda")
    r.eq(await pg.evaluate(VISIVEIS, "#results li.ia-li:first-child"), [], "no celular, a linha do Buscar sem o lápis")
    await ctx.close()

    # no computador largo (1.172.0: a lista em duas colunas): os três com o nome num item à venda, o Pôr à venda com o nome
    # nos outros, e o lápis no fim
    r.api("PUT", f"api/items/{dois}", {"sale": True})
    ctx, pg = await r.page(b, "largo", "dark")
    await r.open(pg, "#/itens", "#results .ia-li")
    r.eq(await pg.evaluate(VISIVEIS, linha(dois)), ["venda-vendido", "venda-por", "venda-tirar", "item-edit"], "no computador largo, os três na linha (sem o ⋯) e o lápis")
    r.eq([txt(x) for x in await pg.locator(f"{linha(dois)} .ia-b.ia-lg").all_text_contents()], ["Vendido", "Alterar venda", "Tirar da venda"], "com os nomes")
    outra = sala[2]["id"]
    r.eq(txt(await pg.text_content(f'{linha(outra)} [data-act="venda-por"]')), "Pôr à venda", "o Pôr à venda com o nome")
    await r.shot(pg, "itens-venda-pc")
    await ctx.close()
    await b.close()


main("itens_venda", body)
