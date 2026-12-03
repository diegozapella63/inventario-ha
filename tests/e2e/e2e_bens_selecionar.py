"""Bens › Selecionar (o dono, com o print do grupo Imóveis: "opção para selecionar vários e alterar as informações, deixar
alterar o tipo a garantia"): a linha da contagem (quantos e a soma) com o Fechar tudo e o Selecionar, como nos Consumíveis;
marcados, o Alterar muda o Tipo (Imóvel, Veículo, Outro) e a Garantia até (Sem garantia, Em 1 ano, Em 2 anos ou a Outra
data, no mês do app), cada um começando em Manter, com o Desfazer; segurar o dedo numa linha começa; o Todos; a Garantia
desligada some do Alterar. O dia fixo no navegador (11/11/2026) e os bens inventados."""
import datetime

from e2e_lib import OVERFLOW, main

HOJE = datetime.datetime(2026, 11, 11, 10, 0)


def txt(s):
    return " ".join((s or "").replace("\xa0", " ").split())


async def body(r, p):
    r.start(search=False)
    r.api("PUT", "api/settings", {"garantia": True})
    area = r.api("POST", "api/rooms", {"kind": "bens"})["room"]
    ids = {}
    for nome, cat, valor in (("Casa de praia", "imoveis", 300000), ("Terreno na serra", "imoveis", 90000), ("Carro de passeio", "veiculos", 40000), ("Moto pequena", "outros", 9000)):
        ids[nome] = r.api("POST", "api/items", {"room": area["id"], "name": nome, "cat": cat, "value": valor})["item"]["id"]
    dado = lambda nome: next(i for i in r.data()["items"] if i["id"] == ids[nome])  # noqa: E731
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "dark")
    await ctx.clock.set_fixed_time(HOJE)
    await r.open(pg, "#/bens", ".irow")

    # -- a linha da contagem (1.144.0): o Selecionar à esquerda, o Fechar tudo logo depois, quantos e a soma à direita
    r.eq(txt(await pg.inner_text(".mscreen.bens .ssum .ssum-n")), "4 bens · R$ 439.000", "a contagem e a soma dos bens")
    caixas = await pg.evaluate("""() => ['.ssum .dobrar-tudo', '.ssum .sel-go'].map(s => { const q = document.querySelector('.mscreen.bens ' + s).getBoundingClientRect(); return [q.left, q.top + q.height / 2]; })""")
    r.check(caixas[0][0] > caixas[1][0] and abs(caixas[0][1] - caixas[1][1]) < 3, f"o Fechar tudo logo depois do Selecionar, na mesma linha ({caixas})")
    r.eq(await pg.locator(".mscreen.bens .busca-linha .dobrar-tudo").count(), 0, "o Fechar tudo saiu da linha da busca")

    # -- Selecionar: o X, quantos e o Todos; o Alterar embaixo
    await pg.click('.mscreen.bens [data-act="sel-start"]')
    await pg.wait_for_selector(".mscreen.bens .ssum.sel")
    r.eq(txt(await pg.inner_text(".mscreen.bens .ssum.sel")), "Selecionar Todos", "em cima, o X, Selecionar e o Todos")
    r.check(await pg.is_disabled('.selbar [data-act="sel-change"]'), "sem nenhum marcado, o Alterar fica inativo")
    for nome in ("Terreno na serra", "Moto pequena"):
        await pg.click(f'[data-act="sel-toggle"][data-id="{ids[nome]}"]')
    r.eq(txt(await pg.inner_text(".mscreen.bens .sel-n")), "2 selecionados", "dois marcados")
    r.eq(txt(await pg.inner_text('.selbar [data-act="sel-change"]')), "Alterar 2 bens", "o Alterar diz quantos")
    await r.shot(pg, "selecionar")

    # -- o Alterar: o Tipo e a Garantia até, começando em Manter
    await pg.click('.selbar [data-act="sel-change"]')
    dlg = pg.locator("dialog.modal[open]")
    await dlg.wait_for()
    r.eq([txt(t) for t in await dlg.locator(".field .lbl").all_inner_texts()], ["Tipo", "Garantia até"], "o Tipo e a Garantia até")
    r.eq([txt(t) for t in await dlg.locator('[data-f="tipo"] .chip').all_inner_texts()], ["Manter", "Imóvel", "Veículo", "Outro"], "os tipos do cadastro do bem")
    r.eq([txt(t) for t in await dlg.locator('[data-f="gar"] .chip').all_inner_texts()], ["Manter", "Sem garantia", "Em 1 ano", "Em 2 anos", "Outra data"], "as escolhas da garantia do cadastro")
    r.check(await dlg.locator('input[name="bk-tipo"][value="__manter__"]').is_checked() and await dlg.locator('input[name="bk-gar"][value="__manter__"]').is_checked(), "os dois em Manter")
    r.check(await dlg.locator("[data-ok]").is_disabled(), "nada mudou: o Aplicar inativo")
    await dlg.locator('[data-f="tipo"] .chip', has_text="Veículo").click()
    await dlg.locator('[data-f="gar"] .chip', has_text="Em 1 ano").click()
    await r.shot(pg, "alterar")
    await dlg.locator("[data-ok]").click()
    await pg.locator(".toast", has_text="2 bens alterados").wait_for(timeout=6000)
    r.eq([(dado(n)["cat"], dado(n).get("warranty")) for n in ("Terreno na serra", "Moto pequena")], [("veiculos", "2027-11-11")] * 2, "os dois viram Veículo, com garantia até daqui a 1 ano")
    r.eq((dado("Casa de praia")["cat"], dado("Casa de praia").get("warranty")), ("imoveis", None), "os outros ficam como estavam")
    r.eq(await pg.locator(".mscreen.bens .ssum.sel .sel-n").inner_text(), "Selecionar", "depois do Alterar, nenhum marcado")
    await pg.locator(".toast button", has_text="Desfazer").click()
    await pg.wait_for_timeout(500)
    r.eq([(dado(n)["cat"], dado(n).get("warranty")) for n in ("Terreno na serra", "Moto pequena")], [("imoveis", None), ("outros", None)], "o Desfazer volta o tipo e a garantia")

    # -- a Outra data: o mês do app; o Aplicar só com o dia escolhido
    await pg.click('[data-act="sel-all"]')
    r.eq(txt(await pg.inner_text(".mscreen.bens .sel-n")), "4 selecionados", "o Todos marca todos")
    await pg.click('.selbar [data-act="sel-change"]')
    await dlg.wait_for()
    await dlg.locator('[data-f="gar"] .chip', has_text="Outra data").click()
    await dlg.locator(".tcal").wait_for()
    r.check(await dlg.locator("[data-ok]").is_disabled(), "a Outra data sem o dia: o Aplicar inativo")
    r.eq(txt(await dlg.locator(".tcal-t").inner_text()), "Novembro de 2026", "o mês de hoje")
    await dlg.locator('[data-day="2026-11-20"]').click()
    r.eq(txt(await dlg.locator("[data-gar-l]").inner_text()), "20/11/2026", "a data escolhida no lugar de Outra data")
    await dlg.locator("[data-ok]").click()
    await pg.locator(".toast", has_text="4 bens alterados").wait_for(timeout=6000)
    r.eq({dado(n).get("warranty") for n in ids}, {"2026-11-20"}, "a garantia dos quatro")
    r.eq({dado(n)["cat"] for n in ids}, {"imoveis", "veiculos", "outros"}, "o tipo em Manter não muda")
    # o Sem garantia tira; o Outro num Imóvel vira Outros
    await pg.click(f'[data-act="sel-toggle"][data-id="{ids["Casa de praia"]}"]')
    await pg.click('.selbar [data-act="sel-change"]')
    await dlg.wait_for()
    await dlg.locator('[data-f="tipo"] .chip', has_text="Outro").click()
    await dlg.locator('[data-f="gar"] .chip', has_text="Sem garantia").click()
    await dlg.locator("[data-ok]").click()
    await pg.locator(".toast", has_text="1 bem alterado").wait_for(timeout=6000)
    r.eq((dado("Casa de praia")["cat"], dado("Casa de praia").get("warranty")), ("outros", None), "Outro e Sem garantia")
    await pg.click('.mscreen.bens [data-act="sel-end"]')
    await pg.wait_for_selector(".mscreen.bens .ssum:not(.sel)")

    # -- segurar o dedo numa linha começa o Selecionar com ela marcada
    await pg.dispatch_event(f'.mscreen.bens a.irow[href$="{ids["Carro de passeio"]}"]', "contextmenu")
    await pg.wait_for_selector(".mscreen.bens .ssum.sel")
    r.eq(txt(await pg.inner_text(".mscreen.bens .sel-n")), "1 selecionado", "segurar o dedo marca o bem")
    await pg.go_back()
    await pg.wait_for_selector(".mscreen.bens .ssum:not(.sel)")
    r.check(pg.url.endswith("#/bens"), "o Voltar sai da seleção e fica nos Bens")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    await ctx.close()

    # -- a Garantia desligada: o Alterar só com o Tipo; no computador, a mesma linha
    r.api("PUT", "api/settings", {"garantia": False})
    ctx, pg = await r.page(b, "pc", "light")
    await r.open(pg, "#/bens", ".irow")
    await pg.click('.mscreen.bens [data-act="sel-start"]')
    await pg.click(f'[data-act="sel-toggle"][data-id="{ids["Moto pequena"]}"]')
    await pg.click('.selbar [data-act="sel-change"]')
    dlg = pg.locator("dialog.modal[open]")
    await dlg.wait_for()
    r.eq([txt(t) for t in await dlg.locator(".field .lbl").all_inner_texts()], ["Tipo"], "sem a Garantia, só o Tipo")
    await dlg.locator("[data-x]").first.click()
    await r.shot(pg, "pc", full_page=True)
    await ctx.close()
    ctx, pg = await r.page(b, "estreito", "light")
    await r.open(pg, "#/bens", ".irow")
    r.check(await pg.evaluate(OVERFLOW), "320 px: sem rolagem para o lado")
    cortado = await pg.evaluate("() => { const s = document.querySelector('.mscreen.bens .ssum'); return s.scrollWidth > s.clientWidth + 1; }")
    r.check(not cortado, "320 px: a linha da contagem cabe")
    await ctx.close()
    await b.close()


if __name__ == "__main__":
    main("e2e_bens_selecionar", body)
