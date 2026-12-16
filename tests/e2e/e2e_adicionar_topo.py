"""1.186.0 (o dono: "na verdade em todos os apps o botão de adicionar lá do topo não pode ficar sendo renomeado, deve sempre se
chamar Adicionar"): no computador (1280 px), o botão laranja do alto de cada tela diz exatamente «Adicionar», com a ação de
cada tela; quando cria uma coisa só, o aria-label diz «Adicionar: <coisa>» e o title, a coisa (como o botaoAdicionar do
CorrerIA); quando abre o menu, os dois dizem «Adicionar». No celular, o + da barra com os mesmos nomes. A casa de teste."""
from e2e_lib import main

TOPO = """() => { const b = document.querySelector('.top-actions .btn.nova'); if (!b) return null;
  return [b.textContent.replace(/\\s+/g, ' ').trim(), b.dataset.act, b.getAttribute('aria-label'), b.getAttribute('title'), document.querySelectorAll('.top-actions .btn').length]; }"""
MENU = ("add-menu", "Adicionar", "Adicionar")
# a tela, o que esperar no alto (a ação, o aria-label e o title)
TELAS = [
    ("#/", MENU), ("#/buscar", MENU), ("#/itens", MENU), ("#/c/sala", MENU),
    ("#/comodos", ("room-new", "Adicionar: novo cômodo", "Novo cômodo")),
    ("#/bens", ("add-menu", "Adicionar: novo bem", "Novo bem")),
    ("#/consumiveis", ("add-menu", "Adicionar: novo consumível", "Novo consumível")),
    ("#/vendas", ("venda-escolher", "Adicionar: item à venda", "Pôr à venda")),
    ("#/categorias", ("cat-new", "Adicionar: nova categoria", "Nova categoria")),
    ("#/amados", ("amar-nova", "Adicionar: marca ou produto amado", "Amar marca ou produto")),
    ("#/graficos", MENU), ("#/relatorio", MENU), ("#/pesquisas", MENU), ("#/mais", MENU), ("#/config", MENU), ("#/sobre", MENU),
]


async def body(r, p):
    r.start(search=False)
    r.api("PUT", "api/settings", {"consumiveis": True})
    cons = r.api("POST", "api/rooms", {"kind": "consumiveis"})["room"]["id"]
    r.api("POST", "api/rooms", {"kind": "bens"})
    sab = r.api("POST", "api/items", {"room": cons, "name": "Sabonete Aurora", "cat": "c-higiene"})["item"]
    r.app.request("POST", f"api/items/{sab['id']}/gosto", {"gosto": "amei"})
    r.api("POST", "api/odiados", {"tipo": "marca", "nome": "Rex"})
    b = await r.browser(p)
    ctx, pg = await r.page(b, "pc", "light")
    for tela, (act, aria, title) in TELAS:
        await r.open(pg, tela, "#topbar .top-actions .btn")
        t = await pg.evaluate(TOPO)
        r.eq(t, ["Adicionar", act, aria, title, 1], f"{tela}: o botão do alto diz Adicionar")
    # nos Odiados, o Odiar
    await r.open(pg, "#/amados", ".mscreen.amados")
    await pg.click("#am-odiei")
    await pg.wait_for_selector('[data-act="amados-ver"][data-v="odiei"][aria-selected="true"]')
    r.eq(await pg.evaluate(TOPO), ["Adicionar", "odiar-nova", "Adicionar: marca ou produto odiado", "Odiar marca ou produto", 1], "#/amados › Odiados: o Odiar")
    await r.shot(pg, "odiados-1280")
    # a ação continua a de cada tela
    await r.open(pg, "#/comodos", "#topbar .top-actions .btn")
    await pg.click(".top-actions .btn.nova")
    await pg.wait_for_selector("#rn-name")
    r.check(True, "em Cômodos, o Adicionar abre o Novo cômodo")
    await r.shot(pg, "comodos-1280")
    await ctx.close()

    # no celular, o + da barra (só o ícone) com os mesmos nomes
    ctx, pg = await r.page(b, "cel", "dark")
    for tela, (act, aria, title) in TELAS:
        await r.open(pg, tela, ".tabbar .tab-add")
        r.eq([await pg.get_attribute(".tabbar .tab-add", "aria-label"), await pg.get_attribute(".tabbar .tab-add", "title")], [aria, title], f"{tela}: o + da barra no celular")
    await ctx.close()
    await b.close()


main("e2e_adicionar_topo", body)
