"""1.113.0: a Garantia até de um item da casa (ou de um bem): no Editar item, um campo que fecha; a ficha diz até quando e,
perto do fim, quantos dias faltam; um consumível não tem. 1.135.0 (o dono: "campos de data deve ser no padrão"): Sem garantia,
Em 1 ano, Em 2 anos ou a Outra data, com o mês no visual do app (o nome do mês mostra os meses do ano)."""
from datetime import date, timedelta

from e2e_lib import OVERFLOW, main


async def body(r, p):
    r.start()
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "dark", accent="coral")
    await r.open(pg, "#/i/qua-001", "dialog.sheet h1")
    r.check(await pg.locator('[data-slot="garantia"]').count() == 0, "sem garantia, a ficha não fala dela")
    await pg.click('dialog.sheet [data-act="item-edit"]')
    await pg.wait_for_selector("#f-gar-f")
    lbl = pg.locator("#f-gar-f > .lbl")
    r.check("shut" in (await pg.get_attribute("#f-gar-f", "class")) and await lbl.get_attribute("data-val") == "Sem garantia", "vazia, começa fechada e diz Sem garantia")
    r.check(await lbl.locator("svg").count() == 1, "o título tem o ícone")
    await lbl.click()
    await pg.wait_for_timeout(200)
    gar = pg.locator("#f-gar-f")
    r.eq([t.strip() for t in await gar.locator(".chip").all_text_contents()], ["Sem garantia", "Em 1 ano", "Em 2 anos", "Outra data"], "1.135.0: as escolhas em botões")
    r.eq(await pg.locator('input[type="date"], #f-gar-f input.input').count(), 0, "1.135.0: nada de escrever a data nem da janela do celular")
    await gar.locator('label.chip:has(input[value="12"])').click()
    um_ano = date.today().replace(year=date.today().year + 1) if not (date.today().month == 2 and date.today().day == 29) else date(date.today().year + 1, 2, 28)
    r.eq(await pg.input_value("#f-gar"), um_ano.strftime("%d/%m/%Y"), "1.135.0: Em 1 ano, a partir de hoje")
    em = date.today() + timedelta(days=20)
    await gar.locator("[data-gar-outra]").click()
    cal = gar.locator("[data-gar-cal]")
    await cal.locator(".tcal-g").wait_for()
    # a Outra data abre no mês da data que o campo já tem (aqui, a do Em 1 ano), com ela marcada, como a dos outros apps
    r.check(await cal.locator(f'.tcal-d.on[data-day="{um_ano.isoformat()}"]').count() == 1, "1.135.0: Outra data abre no mês da data escolhida, com ela marcada")
    await cal.locator("[data-cal-meses]").click()
    r.eq(await cal.locator(".tcal-mes").count(), 12, "1.135.0: o nome do mês mostra os meses do ano")
    for _ in range(um_ano.year - em.year):  # a seta de cima volta um ano
        await cal.locator('[data-cal="-12"]').click()
    await cal.locator(f'[data-mes="{em.strftime("%Y-%m")}"]').click()
    await cal.locator(f'[data-day="{em.isoformat()}"]').click()
    r.check(await cal.is_hidden() and (await gar.locator("[data-gar-l]").inner_text()).strip() == em.strftime("%d/%m/%Y"), "o dia escolhido no botão, o mês fecha")
    r.check(await pg.evaluate(OVERFLOW), "o editor sem rolagem para o lado")
    await r.shot(pg, "garantia-editor")
    await pg.click('[data-ed="save"]')
    await pg.wait_for_selector("dialog.modal", state="detached", timeout=8000)
    it = next(i for i in r.data()["items"] if i["id"] == "qua-001")
    r.eq(it.get("warranty"), em.isoformat(), "gravada AAAA-MM-DD")
    await pg.wait_for_selector('[data-slot="garantia"]')
    r.eq(await pg.text_content('[data-slot="garantia"]'), f"{em.strftime('%d/%m/%Y')} · faltam 20 dias", "a ficha diz até quando e quantos dias faltam")
    await r.shot(pg, "garantia-ficha")
    # 1.124.0 (o dono: "Criar na tela de config a opção de controlar garantia"): Opções › Garantia; desligada, some da ficha
    # e do editor, e a data gravada fica
    await r.open(pg, "#/config/opcoes", "#p-garantia")
    await pg.click('label.switch:has([data-input="gar-on"])')
    await pg.locator(".toast", has_text="Garantia desligada").wait_for(timeout=5000)
    r.check(r.data()["settings"].get("garantia") is False, "1.124.0: desligada fica gravada")
    await r.open(pg, "#/i/qua-001", "dialog.sheet h1")
    r.check(not await pg.locator('[data-slot="garantia"]').count(), "1.124.0: desligada, a ficha não mostra a garantia")
    await pg.click('dialog.sheet [data-act="item-edit"]')
    await pg.wait_for_selector("#f-name, [data-ed=\"save\"]")
    r.check(not await pg.locator("#f-gar-f").count(), "1.124.0: e o editor não tem o campo")
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(300)
    r.eq(next(i for i in r.data()["items"] if i["id"] == "qua-001").get("warranty"), em.isoformat(), "1.124.0: a data gravada fica")
    r.api("PUT", "api/settings", {"garantia": True})
    await r.open(pg, "#/i/qua-001", '[data-slot="garantia"]')
    # de novo no editor: vem preenchida e aberta; apagada, sai
    await pg.click('dialog.sheet [data-act="item-edit"]')
    await pg.wait_for_selector("#f-gar-f")
    r.eq((await pg.locator("#f-gar-f [data-gar-l]").inner_text()).strip(), em.strftime("%d/%m/%Y"), "no editor, a Outra data com a data")
    await pg.locator('#f-gar-f label.chip:has(input[value=""])').click()
    r.eq(await pg.input_value("#f-gar"), "", "Sem garantia tira a data")
    await pg.click('[data-ed="save"]')
    await pg.wait_for_selector("dialog.modal", state="detached", timeout=8000)
    it = next(i for i in r.data()["items"] if i["id"] == "qua-001")
    r.check("warranty" not in it, "apagada, a garantia sai do item")
    await ctx.close()
    await b.close()


main("garantia", body)
