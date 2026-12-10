"""O Run.por_dentro (o window.INV_T, pelo depurador do Chromium): lê e troca o que está dentro do app.js."""
from e2e_lib import main


async def body(r, p):
    r.start(search=False)
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "dark", sem_csp=True)
    await r.por_dentro(pg, "#/", ".tag, .welcome, #view .empty, .sec")
    r.check(await pg.evaluate("Array.isArray(INV_T.D.items) && INV_T.D.items.length > 0"), "INV_T.D: os dados da tela")
    r.eq(await pg.evaluate("INV_T.money(1234.5)"), await pg.evaluate("INV_T.money(1234.5)"), "uma função de dentro")
    await pg.evaluate("INV_T.SIDE_Q = 'xyz'")
    r.eq(await pg.evaluate("INV_T.SIDE_Q"), "xyz", "o set troca a variável de lá")
    await ctx.close()
    await b.close()


main("por_dentro", body)
