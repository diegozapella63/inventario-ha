"""1.129.0 e 1.134.0: o Pôr à venda com o Percentual sobre o valor (os botões -30% a +30% e o Outro; o preço escrito à mão
vale), o recusado fora de -99 a 500, o Tirar da venda com o Desfazer, o Vendido sem o GerencIA com a Outra data no mês
do app (e as recusas: sem valor, sem a data) e vários itens à venda pelo Buscar › Selecionar, cada um pelo seu valor, com
o Desfazer. A casa de teste (valores inventados)."""
from datetime import date, timedelta

from e2e_lib import OVERFLOW, main


async def body(r, p):
    r.start(search=False)
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "light", accent="grafite", user="Ana")
    tv = r.item_named("Smart TV 55 polegadas")
    r.eq(tv["value"], 2300, "a casa de teste: a TV vale R$ 2.300")

    # -- Pôr à venda com o percentual
    await r.open(pg, f"#/i/{tv['id']}", "dialog.sheet h1")
    await pg.click('dialog.sheet [data-act="venda-por"]')
    await pg.wait_for_selector("#vp-preco")
    r.check("O valor do item: R$ 2.300." in (await pg.inner_text("dialog.modal")).replace("\u00a0", " "), "a janela diz o valor do item, a base do percentual")
    r.eq(await pg.evaluate("[...document.querySelectorAll('dialog.modal .vp-pcts .chip')].map((c) => c.textContent.trim())"),
         ["−30%", "−20%", "−10%", "+10%", "+20%", "+30%"], "os percentuais prontos, de -30% a +30%")
    await pg.click('dialog.modal label.chip:has(input[name="vp-pct"][value="-20"])')
    r.eq(await pg.input_value("#vp-preco"), "1.840", "−20%: o preço pedido vira 80% do valor")
    await pg.fill("#vp-pct", "15")
    r.eq(await pg.input_value("#vp-preco"), "2.645", "o Outro (15): 115% do valor")
    r.eq(await pg.evaluate("document.querySelectorAll('dialog.modal input[name=\"vp-pct\"]:checked').length"), 0, "escrever o Outro desmarca o pronto")
    await pg.fill("#vp-pct", "abc")
    await pg.click("dialog.modal [data-ok]")
    r.eq((await pg.text_content("dialog.modal [data-err]")).strip(), "Percentual: um número de -99 a 500, como -20 ou 20.", "um percentual que não é número é recusado, dizendo o que vale")
    await pg.fill("#vp-pct", "-10")
    r.eq(await pg.input_value("#vp-preco"), "2.070", "−10 no Outro: 90% do valor")
    await pg.fill("#vp-preco", "2.000")
    r.eq(await pg.input_value("#vp-pct"), "", "o preço escrito à mão vale: o percentual sai")
    r.check(await pg.evaluate(OVERFLOW), "a janela sem rolagem para o lado")
    await pg.click("dialog.modal [data-ok]")
    await pg.wait_for_selector("#vp-preco", state="detached")
    r.eq(r.item_named("Smart TV 55 polegadas")["sale"].get("price"), 2000, "gravado com o preço escrito")

    # -- Tirar da venda e o Desfazer
    await pg.click('dialog.sheet [data-act="venda-tirar"]')
    await pg.wait_for_function("() => [...document.querySelectorAll('.toast')].some((t) => t.textContent.includes('Fora da venda'))", timeout=4000)
    r.check(True, "o aviso diz Fora da venda")
    r.check(not r.item_named("Smart TV 55 polegadas").get("sale"), "o Tirar da venda tira")
    await pg.locator(".toast", has_text="Fora da venda").locator("button").click()
    await pg.wait_for_function("() => document.querySelector('dialog.sheet [data-act=\"venda-tirar\"]')")
    r.eq(r.item_named("Smart TV 55 polegadas")["sale"].get("price"), 2000, "o Desfazer põe de volta, com o preço pedido")

    # -- Vendido sem o GerencIA, com a Outra data
    await pg.wait_for_selector(".toast", state="detached", timeout=12000)  # o aviso do Desfazer não fica por cima da Outra data
    await pg.click('dialog.sheet [data-act="venda-vendido"]')
    await pg.wait_for_selector("#vd-valor")
    r.eq(await pg.input_value("#vd-valor"), "2.000", "o valor começa no preço pedido")
    # 1.179.5: sem o GerencIA, a janela não pergunta do recebimento; diz por quê (o motivo cita o GerencIA)
    r.eq(await pg.locator('dialog.modal input[name="vd-rec"]').count(), 0, "sem o GerencIA, a janela não pergunta do recebimento")
    r.check("compartilhando" in await pg.inner_text('dialog.modal [data-slot="vd-rec-motivo"]'), "e diz por quê")
    await pg.fill("#vd-valor", "")
    await pg.click("dialog.modal [data-ok]")
    r.eq((await pg.text_content("dialog.modal [data-err]")).strip(), "Coloque o valor da venda.", "sem o valor, a janela pede")
    r.eq(await pg.get_attribute("#vd-valor", "aria-invalid"), "true", "e o campo fica com a borda vermelha")
    await pg.fill("#vd-valor", "1.950")
    await pg.click("dialog.modal label.chip[data-outra]")
    await pg.wait_for_selector("[data-vd-cal]:not([hidden]) .tcal-d", timeout=4000)
    await pg.click("dialog.modal [data-ok]")
    r.eq((await pg.text_content("dialog.modal [data-err]")).strip(), "Escolha a data.", "a Outra data sem o dia: a janela pede a data")
    mes_passado = (date.today().replace(day=1) - timedelta(days=1)).replace(day=15)
    await pg.click('dialog.modal [data-vd-cal] [data-cal="-1"]')
    await pg.click(f'dialog.modal [data-vd-cal] .tcal-d[data-day="{mes_passado.isoformat()}"]')
    r.eq((await pg.text_content("dialog.modal [data-outra-l]")).strip(), mes_passado.strftime("%d/%m/%Y"), "o dia escolhido fica no botão Outra data")
    r.check(await pg.evaluate("document.querySelector('dialog.modal [data-err]').hidden"), "escolhido o dia, o aviso sai")
    await pg.click("dialog.modal [data-ok]")
    await pg.wait_for_selector("#vd-valor", state="detached")
    vend = r.data().get("sold") or []
    r.eq([(v["name"], v["soldValue"], v["soldAt"]) for v in vend], [("Smart TV 55 polegadas", 1950, mes_passado.isoformat())],
         "vendida pelo valor escrito, no dia escolhido")

    # -- vários à venda pelo Selecionar, cada um pelo seu valor
    await r.open(pg, "#/buscar", ".sbar")
    await pg.click('[data-act="sel-start"]')
    linhas = pg.locator(".ilist .irow.selr")
    ids = [await linhas.nth(i).get_attribute("data-id") for i in (0, 1)]
    for i in (0, 1):
        await linhas.nth(i).click()
    await pg.click('[data-act="sel-venda"]')
    await pg.wait_for_selector("dialog.modal [data-vp-lista]")
    r.eq((await pg.text_content("dialog.modal h2")).strip(), "Pôr 2 itens à venda", "o título diz quantos")
    await pg.click('dialog.modal label.chip:has(input[name="vp-pct"][value="10"])')
    valores = {i["id"]: i["value"] for i in r.data()["items"] if i["id"] in ids}
    precos = await pg.evaluate("[...document.querySelectorAll('dialog.modal .vp-lista .vp-v')].map((s) => s.textContent)")
    r.check(len(precos) == 2 and all(p.startswith("R$") for p in precos), f"+10%: a lista mostra o preço de cada um ({precos})")
    await pg.fill("#vp-nota", "Na garagem da Ana")
    await pg.click("dialog.modal [data-ok]")
    await pg.wait_for_selector("dialog.modal", state="detached")
    vendas = {i["id"]: i.get("sale") or {} for i in r.data()["items"] if i["id"] in ids}
    r.eq({k: (v.get("price"), v.get("note")) for k, v in vendas.items()}, {k: (round(valores[k] * 1.1, 2), "Na garagem da Ana") for k in ids},
         "os dois à venda, cada um com 110% do seu valor e a observação")
    aviso = pg.locator(".toast", has_text="2 itens à venda")
    r.check(await aviso.count() == 1, "o aviso diz quantos")
    await aviso.locator("button").click()
    await pg.wait_for_timeout(500)
    r.check(not any(i.get("sale") for i in r.data()["items"] if i["id"] in ids), "o Desfazer tira os dois da venda")
    await b.close()


main("e2e_vendas_pct", body)
