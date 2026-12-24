"""1.138.2 (o dono, com o print do Pôr à venda: "sugerir o valor atual do item"): o Preço pedido começa no valor do item
(o mesmo do «O valor do item»), escrito como o app escreve dinheiro; fechado, o campo diz «R$ 412,37»; sem mudar nada, o X
fecha sem a pergunta; os percentuais partem do valor; apagado, fica sem preço (opcional); À venda (Mudar) mostra o
gravado; um item sem valor começa vazio. A casa de teste, com valores inventados."""
from e2e_lib import OVERFLOW, main


async def body(r, p):
    r.start(search=False)
    r.api("PUT", "api/items/sal-003", {"value": 412.37})
    r.api("PUT", "api/items/sal-005", {"value": 0})
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "light", accent="verde", user="Ana")

    await r.open(pg, "#/i/sal-003", "dialog.sheet h1")
    await pg.click('dialog.sheet [data-act="venda-por"]')
    await pg.wait_for_selector("#vp-preco")
    r.eq(await pg.input_value("#vp-preco"), "412,37", "o preço pedido começa no valor do item, como o app escreve dinheiro")
    r.check("O valor do item: R$ 412,37." in (await pg.inner_text("dialog.modal")).replace("\xa0", " "), "o mesmo valor que a janela diz em cima")
    r.check(await pg.evaluate(OVERFLOW), "a janela sem rolagem para o lado")
    await r.shot(pg, "venda-preco")
    lbl = "dialog.modal .field:has(#vp-preco) > .lbl"
    await pg.click(lbl)
    await pg.wait_for_selector("dialog.modal .field.shut:has(#vp-preco)")
    r.eq(await pg.get_attribute(lbl, "data-val"), "R$\xa0412,37", "fechado, o campo diz o preço: Preço pedido · R$ 412,37")
    await pg.click(lbl)
    await pg.wait_for_selector("dialog.modal .field:not(.shut):has(#vp-preco)")
    await pg.click("dialog.modal .dlg-h [data-x]")
    await pg.wait_for_selector("#vp-preco", state="detached")
    r.eq(await pg.locator("dialog.sair").count(), 0, "sem mudar nada, o X fecha sem perguntar «Salvar as mudanças?»")
    r.check(not next(i for i in r.data()["items"] if i["id"] == "sal-003").get("sale"), "e nada fica à venda")

    # os percentuais partem do valor
    await pg.click('dialog.sheet [data-act="venda-por"]')
    await pg.wait_for_selector("#vp-preco")
    await pg.click('dialog.modal label.chip:has(input[name="vp-pct"][value="-10"])')
    r.eq(await pg.input_value("#vp-preco"), "371,13", "−10%: 90% do valor, em centavos")
    await pg.click('dialog.modal label.chip:has(input[name="vp-pct"][value="20"])')
    r.eq(await pg.input_value("#vp-preco"), "494,84", "+20%: do valor, não do preço de antes")
    await pg.fill("#vp-preco", "")
    r.eq(await pg.evaluate("document.querySelectorAll('dialog.modal input[name=\"vp-pct\"]:checked').length"), 0, "mexer no preço à mão tira a marca do percentual")
    # 1.140.3: o Enter no Preço pedido salva (o formulário tem dois campos de texto e o botão fora dele)
    await pg.press("#vp-preco", "Enter")
    await pg.wait_for_selector("#vp-preco", state="detached")
    venda = next(i for i in r.data()["items"] if i["id"] == "sal-003").get("sale")
    r.check(venda and "price" not in venda, f"apagado, fica à venda sem preço: o preço é opcional ({venda})")

    # À venda (o Mudar): o gravado, sem a sugestão
    await pg.wait_for_selector('dialog.sheet [data-act="venda-tirar"]')
    await pg.click('dialog.sheet [data-act="venda-por"]')
    await pg.wait_for_selector("#vp-preco")
    r.eq((await pg.text_content("dialog.modal h2")).strip(), "À venda", "à venda, a janela é a de mudar")
    r.eq(await pg.input_value("#vp-preco"), "", "mostra o que está gravado (sem preço), não o valor")
    await pg.keyboard.press("Escape")
    await pg.wait_for_selector("#vp-preco", state="detached")

    # um item sem valor: vazio, como antes, e sem o percentual
    await r.open(pg, "#/i/sal-005", "dialog.sheet h1")
    await pg.click('dialog.sheet [data-act="venda-por"]')
    await pg.wait_for_selector("#vp-preco")
    r.eq(await pg.input_value("#vp-preco"), "", "sem valor, o preço pedido começa vazio")
    r.eq(await pg.locator('dialog.modal [data-f="pct"]').count(), 0, "e sem o Percentual sobre o valor")
    await ctx.close()
    await b.close()


main("venda_preco", body)
