"""1.155.0 (o dono: "os relatórios também não mostram o titulo, devem mostrar igual as outras abas"; "pq o gráfico mostra o
mais, se ele não veio da sessão mais? veja se tem mais casos assim"): o Relatório com o título e o ícone, como as outras
telas; no computador, as telas que a barra lateral abre (Cômodos, Bens, Consumíveis e o Relatório) sem o ‹ Mais; no
celular, o ‹ Mais continua (elas vêm do Mais). A casa de teste."""
from e2e_lib import main


async def body(r, p):
    r.start(search=False)
    r.api("PUT", "api/settings", {"bens": True, "consumiveis": True})
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "light", user="Ana")
    await r.open(pg, "#/relatorio", ".report")
    r.eq((await pg.text_content("#topbar .page-title")).strip(), "Relatório do inventário", "o Relatório com o título no alto")
    r.eq(await pg.locator("#topbar .page-title .sec-ic svg").count(), 1, "o título com o ícone")
    r.check(await pg.locator("#topbar .uplink").is_visible(), "no celular, o ‹ Mais no Relatório (veio do Mais)")
    await r.shot(pg, "relatorio-cel")
    await ctx.close()

    ctx, pg = await r.page(b, "pc", "light", user="Ana")
    # 1.171.0 (o dono: "gráficos deve estar acima de relatório no inventaria"): os Gráficos na barra, logo antes do Relatório
    await r.open(pg, "#/relatorio", ".report")
    nav = await pg.evaluate("[...document.querySelectorAll('#side .nav a')].map(a => a.getAttribute('href'))")
    r.eq(nav[nav.index("#/relatorio") - 1] if "#/relatorio" in nav else None, "#/graficos", f"computador: os Gráficos logo acima do Relatório ({nav})")
    for hash_, nome in (("#/relatorio", "Relatório"), ("#/graficos", "Gráficos"), ("#/itens", "Itens"), ("#/bens", "Bens"), ("#/consumiveis", "Consumíveis")):
        await r.open(pg, hash_)
        await pg.wait_for_timeout(200)
        r.check(await pg.locator(f'#side .nav a[href="{hash_}"]').count() == 1, f"computador: {nome} na barra lateral")
        r.eq(await pg.locator("#topbar .uplink:visible").count(), 0, f"computador: {nome} sem o ‹ Mais")
        r.check(await pg.locator("#topbar .page-title").is_visible(), f"computador: {nome} com o título")
    await r.shot(pg, "relatorio-pc")
    # o que não está na barra lateral continua com o ‹ Mais (1.155.0: também os Cômodos, que ficam no Mais)
    await r.open(pg, "#/comodos", ".ilist.rooms")
    r.eq(await pg.locator("#topbar .uplink:visible").count(), 1, "computador: os Cômodos (no Mais) com o ‹ Mais")
    await r.open(pg, "#/graficos", ".kpis")
    r.eq(await pg.get_attribute('#side .nav a[href="#/graficos"]', "aria-current"), "page", "computador: nos Gráficos, Gráficos marcado")
    r.check(await pg.get_attribute('#side .nav a[href="#/mais"]', "aria-current") is None, "computador: nos Gráficos, o Mais não fica marcado")
    await ctx.close()
    await b.close()


main("lateral_sem_mais", body)
