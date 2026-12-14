"""1.179.5 (o dono: «Revisar se as configurações de cada app ativam e desativam tudo relacionado a ela em todos os apps»;
depois da revisão: «Sim, todos»): sem o GerencIA e o EconomIA compartilhando, o que depende deles diz por quê, no lugar
de sumir calado: o cartão GerencIA das Integrações (sem a chave do Valor de hoje), a janela do Vendido (sem a pergunta do
recebimento) e as Compras no EconomIA da ficha de um consumível. No celular e no computador, claro e escuro. Casa inventada."""
from e2e_lib import OVERFLOW, main

GER = "O GerencIA não está compartilhando: ligue em GerencIA › Integrações com outros apps."
ECO = "O EconomIA não está compartilhando: ligue em EconomIA › Opções › Reposição › Consumíveis do InventarIA."


async def body(r, p):
    r.start(search=False)
    r.api("PUT", "api/settings", {"consumiveis": True})
    r.api("POST", "api/rooms", {"kind": "consumiveis"})
    creme = r.api("POST", "api/items", {"room": "consumiveis", "name": "Creme de teste", "dur": 90})["item"]
    r.eq(r.data()["motivos"], {"valor_hoje": GER, "receber": GER, "compras": ECO}, "o /api/data diz os três")
    b = await r.browser(p)
    for size, scheme in (("cel", "dark"), ("pc", "light")):
        tag = f"[{size} {scheme}]"
        ctx, pg = await r.page(b, size, scheme)
        await r.open(pg, "#/config/integracoes", ".more-tabs")
        card = pg.locator("#p-gerencia")
        r.eq(" ".join((await card.locator(".ot > span").text_content()).split()), GER, f"{tag} o cartão GerencIA diz por quê")
        r.eq(await card.locator('[data-input="deprec-on"]').count(), 0, f"{tag} sem a chave do Valor de hoje")
        ids = await pg.evaluate("[...document.querySelectorAll('#view section.panel')].map(s => s.id)")
        r.check(ids[:2] == ["p-gerencia", "p-correria"], f"{tag} o GerencIA continua antes do CorrerIA ({ids[:3]})")
        r.check(await pg.evaluate(OVERFLOW), f"{tag} nada passa da largura")
        await card.screenshot(path=r.shot_path(f"gerencia-{size}"))
        # o Vendido: o porquê no lugar da pergunta
        await r.open(pg, "#/i/sal-001", "dialog.sheet .ivenda")
        await pg.click('dialog.sheet [data-act="venda-vendido"]')
        await pg.wait_for_selector("#vd-valor")
        r.eq((await pg.text_content('dialog.modal [data-slot="vd-rec-motivo"]')).strip(), GER, f"{tag} o Vendido diz por quê")
        r.eq(await pg.locator('dialog.modal input[name="vd-rec"]').count(), 0, f"{tag} sem a pergunta do recebimento")
        r.check(await pg.evaluate(OVERFLOW), f"{tag} a janela sem rolagem para o lado")
        await r.shot(pg, f"vendido-{size}")
        await pg.keyboard.press("Escape")
        # a ficha de um consumível: as Compras no EconomIA com o porquê
        await r.open(pg, f"#/i/{creme['id']}", "dialog.sheet .icompras")
        r.eq((await pg.text_content("dialog.sheet .icompras h3")).strip(), "Compras no EconomIA", f"{tag} o título da seção")
        r.eq((await pg.text_content("dialog.sheet .icompras .motivo")).strip(), ECO, f"{tag} a ficha diz por quê")
        await pg.locator("dialog.sheet .icompras").scroll_into_view_if_needed()
        await r.shot(pg, f"compras-{size}")
        await ctx.close()
    await b.close()


if __name__ == "__main__":
    main("e2e_motivos", body)
