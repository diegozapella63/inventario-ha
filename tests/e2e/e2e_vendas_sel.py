"""1.140.0 (o dono, com o print de Vendas: "criar recurso de selecionar vários e permitir alterar o percentual do preço que
quero vender - igual do cadastro"): Mais › Vendas › Selecionar, o da família (na linha da contagem, à direita do Fechar
tudo; segurar o dedo numa linha também começa, com os bens à venda), e o Alterar N itens: o Percentual sobre o valor (Manter,
−30% a +30% ou o Outro) dá o preço pedido de cada um pelo valor dele, sem a Observação (o dono: "observação nao deve entrar
na alteração em lote"), e por último o Como vão ficar, que fecha pelo título (o dono: "deve ficar por ultimo antes de salvar,
em uma parte que pode ser retraida/expandida"); o Desfazer volta o preço de antes. Em 384 e 320 px e no computador. Dados
inventados."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "unit"))
from e2e_lib import OVERFLOW, main  # noqa: E402


def txt(s):
    return " ".join((s or "").split())


async def body(r, p):
    r.start()
    ben = r.api("POST", "api/rooms", {"kind": "bens"})["room"]["id"]
    carro = r.api("POST", "api/items", {"room": ben, "name": "Carro Exemplo", "cat": "veiculos", "value": 50000})["item"]["id"]
    vaso = r.api("POST", "api/items", {"room": "sala", "name": "Vaso Exemplo"})["item"]["id"]  # sem valor
    d = {i["id"]: i for i in r.data()["items"]}
    a, b_, c = "sal-003", "coz-001", "coz-002"
    for k, venda in ((a, True), (b_, True), (c, {"price": "100", "note": "Na caixa"}), (carro, {"price": "48000"}), (vaso, True)):
        r.api("PUT", f"api/items/{k}", {"sale": venda})
    val = {k: d[k]["value"] for k in (a, b_, c)}

    def venda(k):
        it = next(i for i in r.data()["items"] if i["id"] == k)
        return (it["sale"].get("price"), it["sale"].get("note"))

    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "light")
    await r.open(pg, "#/vendas", ".mscreen.vendas .ssum")
    ordem = await pg.evaluate("[...document.querySelector('.mscreen.vendas .ssum').children].map(e => e.classList.contains('dobrar-tudo') ? 'dobrar-tudo' : e.dataset.act || '')")
    r.eq(ordem[-1:], ["sel-start"], "o Selecionar no fim da linha da contagem")
    r.check(await pg.locator(".mscreen.vendas .busca-linha .dobrar-tudo").count() == 1, "1.148.0: o Fechar tudo ao lado do Procurar")
    # segurar o dedo numa linha (um bem à venda) começa o Selecionar com ela marcada
    await pg.locator(f'.mscreen.vendas a.irow[href="#/i/{carro}"]').click(button="right")
    await pg.wait_for_selector(".mscreen.vendas .selbar")
    r.check("#/vendas" in pg.url, "segurar não abre a ficha")
    r.eq(await pg.get_attribute(f'.mscreen.vendas .irow.selr[data-id="{carro}"]', "aria-pressed"), "true", "o bem segurado fica marcado")
    r.eq(txt(await pg.text_content(".mscreen.vendas .ssum.sel .sel-n")), "1 selecionado", "em cima, quantos")
    r.eq(await pg.locator(".mscreen.vendas .iacts").count(), 0, "selecionando, as linhas só marcam")
    await pg.click('.mscreen.vendas [data-act="sel-all"]')
    r.eq([txt(t) for t in await pg.locator(".mscreen.vendas .selbar .btn").all_text_contents()], ["Tirar da venda", "Alterar 5 itens"],
         "o Todos marca os cinco; embaixo, o Alterar e (1.174.0) o Tirar da venda")
    r.eq(txt(await pg.text_content('.mscreen.vendas [data-act="sel-all"]')), "Nenhum", "com todos marcados, o Nenhum")
    await pg.click('.mscreen.vendas [data-act="sel-all"]')
    r.check(await pg.is_disabled('.mscreen.vendas .selbar [data-act="sel-change"]') and await pg.is_disabled('.mscreen.vendas .selbar [data-act="sel-tirar-venda"]'),
            "o Nenhum desmarca, e o Alterar e o Tirar da venda desligam")
    for k in (a, b_, c, vaso):
        await pg.click(f'.mscreen.vendas .irow.selr[data-id="{k}"]')
    await pg.click('.mscreen.vendas .selbar [data-act="sel-change"]')
    await pg.wait_for_selector("dialog.modal [data-bv]")
    r.eq(txt(await pg.text_content("dialog.modal h2")), "Alterar 4 itens", "a janela")
    r.eq([txt(x) for x in await pg.locator("dialog.modal .form > .field > .lbl").all_text_contents()], ["Percentual sobre o valor", "Como vão ficar"],
         "o percentual e, por último, como vão ficar (sem a observação)")
    r.eq(await pg.evaluate("[...document.querySelectorAll('dialog.modal input[name=\"bv-pct\"]')].map(i => i.closest('label').textContent.trim())"),
         ["Manter", "−30%", "−20%", "−10%", "+10%", "+20%", "+30%"], "os percentuais do Pôr à venda, com o Manter primeiro")
    r.check(await pg.is_checked('input[name="bv-pct"][value="__manter__"]'), "começa em Manter")
    r.check(await pg.is_disabled("dialog.modal [data-ok]"), "em Manter, o Aplicar fica desligado")
    r.check("Um sem valor fica com o preço de antes" in txt(await pg.text_content('dialog.modal [data-f="pct"] .help')), "a frase do sem valor")
    await pg.locator("dialog.modal .chip", has=pg.locator('input[name="bv-pct"][value="-20"]')).click()
    precos = [txt(x) for x in await pg.locator("dialog.modal .vp-lista .vp-v").all_text_contents()]
    r.check(len(precos) == 4 and precos[-1] == "Sem preço", f"a lista mostra o preço novo de cada um ({precos})")
    r.check(await pg.evaluate(OVERFLOW), "a janela cabe na largura")
    await r.shot(pg, "alterar-384")
    # o Como vão ficar fecha pelo título; fechado, diz quantos e a soma
    await pg.click('dialog.modal [data-f="previa"] > .lbl')
    r.check(not await pg.is_visible("dialog.modal .vp-lista"), "o Como vão ficar fecha pelo título")
    soma = await pg.get_attribute('dialog.modal [data-f="previa"] > .lbl', "data-val")
    r.check(soma.startswith("4 itens · R$"), f"fechado, quantos e a soma ({soma})")
    await r.shot(pg, "alterar-384-fechado")
    await pg.click('dialog.modal [data-f="previa"] > .lbl')
    r.check(await pg.is_visible("dialog.modal .vp-lista"), "e abre de novo")
    await pg.click("dialog.modal [data-ok]")
    await pg.locator(".toast", has_text="3 itens alterados").wait_for(timeout=6000)  # o sem valor não muda
    r.eq([venda(k) for k in (a, b_, c)], [(round(val[k] * 0.8, 2), None if k != c else "Na caixa") for k in (a, b_, c)],
         "−20%: o preço de cada um pelo valor dele; a observação fica")
    r.eq(venda(vaso), (None, None), "o sem valor fica sem preço")
    r.eq(venda(carro), (48000, None), "o que não foi marcado não muda")
    await pg.locator(".toast button", has_text="Desfazer").click()
    await pg.wait_for_timeout(700)
    r.eq([venda(k) for k in (a, b_, c)], [(None, None), (None, None), (100, "Na caixa")], "o Desfazer volta o preço de antes")
    # o Outro
    r.check(await pg.locator(".mscreen.vendas .selbar").count() == 1, "depois do Aplicar, continua selecionando (desmarcado)")
    await pg.click(f'.mscreen.vendas .irow.selr[data-id="{c}"]')
    await pg.click('.mscreen.vendas .selbar [data-act="sel-change"]')
    await pg.wait_for_selector("dialog.modal [data-bv]")
    await pg.fill("#bv-pct-n", "dez")
    r.eq(await pg.get_attribute("#bv-pct-n", "aria-invalid"), "true", "um percentual errado: a borda vermelha")
    r.check(await pg.is_disabled("dialog.modal [data-ok]"), "e o Aplicar desligado")
    await pg.fill("#bv-pct-n", "15")
    r.check(not await pg.is_checked('input[name="bv-pct"][value="__manter__"]') and not await pg.is_disabled("dialog.modal [data-ok]"), "15 vale e desmarca o Manter")
    await pg.fill("#bv-pct-n", "")
    r.check(await pg.is_checked('input[name="bv-pct"][value="__manter__"]') and await pg.is_disabled("dialog.modal [data-ok]"), "apagar volta ao Manter")
    await pg.fill("#bv-pct-n", "15")
    await pg.click("dialog.modal [data-ok]")
    await pg.locator(".toast", has_text="1 item alterado").wait_for(timeout=6000)
    r.eq(venda(c), (round(val[c] * 1.15, 2), "Na caixa"), "+15%; a observação fica")
    # só sem valor: nada a calcular
    await pg.click(f'.mscreen.vendas .irow.selr[data-id="{vaso}"]')
    await pg.click('.mscreen.vendas .selbar [data-act="sel-change"]')
    await pg.locator(".toast", has_text="não tem valor para calcular o preço").wait_for(timeout=6000)
    r.eq(await pg.locator("dialog.modal [data-bv]").count(), 0, "só um sem valor: o aviso, sem a janela")
    await pg.click(f'.mscreen.vendas .irow.selr[data-id="{vaso}"]')
    await pg.click('.mscreen.vendas [data-act="sel-end"]')
    await pg.wait_for_selector(".mscreen.vendas .ssum:not(.sel)")
    r.check(await pg.locator(".mscreen.vendas .iacts").count() > 0, "o X sai do Selecionar e as linhas voltam com os botões")
    await ctx.close()
    for size in ("estreito", "pc"):
        ctx, pg = await r.page(b, size, "dark")
        await r.open(pg, "#/vendas", ".mscreen.vendas .ssum")
        await pg.click('.mscreen.vendas [data-act="sel-start"]')
        await pg.click('.mscreen.vendas [data-act="sel-all"]')
        r.check(await pg.evaluate(OVERFLOW), f"{size}: selecionando, cabe na largura")
        await pg.click('.mscreen.vendas .selbar [data-act="sel-change"]')
        await pg.wait_for_selector("dialog.modal [data-bv]")
        r.check(await pg.evaluate(OVERFLOW), f"{size}: a janela cabe")
        await r.shot(pg, f"alterar-{size}")
        await ctx.close()
    await b.close()


main("vendas_sel", body)
