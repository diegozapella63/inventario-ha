"""1.216.0 (a revisão final), a busca igual em toda tela: o mesmo campo (a altura, a letra, a lupa e o Procurar) no Agora, no Buscar,
nos Itens, no cômodo, nos Bens, nos Consumíveis, nas Vendas, nos Gostos, nos Cômodos, nas Categorias, nas Configurações, nas Pesquisas
da IA e na janela Pôr à venda; sem nada com o nome, uma frase só e o Limpar embaixo; o X e o Limpar trazem a lista de volta; nos Itens,
o Limpar filtros não traz bens nem consumíveis; com dois filtros, nada passa da largura do celular. Tudo com dados inventados."""
import e2e_lib
from e2e_lib import OVERFLOW, main

e2e_lib.SIZES.update(c390=(390, 844, True), t1000=(1000, 800, False))
FRASE = "Nada com esse nome. Tente outra palavra."
# cada busca: o nome, a tela e o campo; as linhas da lista que ela filtra
TELAS = [
    ("Buscar", "#/buscar", '[data-input="search-q"]', "#results .irow"),
    ("Itens", "#/itens", '[data-input="search-q"]', "#results .irow"),
    ("cômodo", "#/c/sala", '[data-input="room-filter"]', "#zones .irow"),
    ("Bens", "#/bens", "#busca-bens", ".mscreen.bens .irow"),
    ("Consumíveis", "#/consumiveis", "#busca-cons", ".mscreen.cons .irow"),
    ("Vendas", "#/vendas", "#busca-vendas", ".mscreen.vendas .irow"),
    ("Gostos", "#/amados", "#busca-amados", ".mscreen.amados :is(.irow, .od-li)"),
    ("Cômodos", "#/comodos", "#busca-comodos", ".ilist.rooms > li"),
    ("Categorias", "#/categorias", "#busca-cats", ".catrow"),
    ("Configurações", "#/config/dados", "#busca-config", "#mp section.panel"),
    ("Pesquisas da IA", "#/pesquisas/novidades", "#busca-pesq", "#pp > section.panel"),
]
CAMPO = """(sel) => { const i = document.querySelector(sel), q = i.getBoundingClientRect(), s = getComputedStyle(i), l = i.parentNode.querySelector(':scope > svg').getBoundingClientRect();
  return [Math.round(q.height), s.fontSize, s.paddingLeft, s.borderTopLeftRadius, s.backgroundColor, Math.round(l.left - q.left), Math.round(l.width), Math.round(l.top + l.height / 2 - q.top - q.height / 2), i.placeholder, i.type]; }"""
A_VISTA = "(sel) => [...document.querySelectorAll(sel)].filter((e) => e.getClientRects().length).length"
# a frase à vista: o texto, a letra, os botões (o nome, a largura, a altura) e a largura do lugar; os cartões e as listas que sobraram
NADA = """(raiz) => { const e = [...document.querySelectorAll(raiz + ' .busca-nada')].filter((x) => x.getClientRects().length), v = (x) => x.getClientRects().length;
  return { n: e.length, p: e.map((x) => [x.querySelector('p').textContent, getComputedStyle(x.querySelector('p')).fontSize])[0], botoes: e.flatMap((x) => [...x.querySelectorAll('.btn')].filter(v).map((b) => { const q = b.getBoundingClientRect();
      return [b.textContent.trim(), Math.round(q.width), Math.round(q.height), !!b.querySelector('svg')]; })), lugar: e.length ? Math.round(e[0].getBoundingClientRect().width) : 0,
    sobra: [...document.querySelectorAll(raiz + ' :is(.zone, .ilist, .alto-lista ~ .ssum)')].filter(v).length }; }"""


async def nada_e_volta(r, pg, tag, raiz, campo, linhas, cel):
    """Escreve o que não existe: a frase e o Limpar; o Limpar (e depois o X) trazem a lista de volta."""
    antes = await pg.evaluate(A_VISTA, linhas)
    r.check(antes > 0 and await pg.locator(f"{raiz} .busca-nada:visible").count() == 0, f"{tag}: a lista inteira, sem a frase ({antes} linhas)")
    for como in ("Limpar", "X"):
        await pg.fill(campo, "zzqx")
        await pg.wait_for_selector(f"{raiz} .busca-nada:visible", timeout=8000)
        await pg.wait_for_timeout(250)
        m = await pg.evaluate(NADA, raiz)
        r.eq([m["n"], m["p"], [x[0] for x in m["botoes"]], m["sobra"]], [1, [FRASE, "16px"], ["Limpar"], 0], f"{tag}: a frase uma vez, com o Limpar, e nenhum cartão vazio")
        b = m["botoes"][0]
        r.check(b[2] == 50 and b[3] and (abs(b[1] - m["lugar"]) <= 1 if cel else 200 <= b[1] <= 280), f"{tag}: o Limpar com o ícone, de 50 px{', na largura toda' if cel else ''} ({b}, {m['lugar']})")
        r.check(await pg.evaluate(OVERFLOW), f"{tag}: nada passa da largura")
        await pg.click(f"{raiz} .busca-nada:visible [data-act='busca-x']" if como == "Limpar" else f".busca-rapida:has({campo.replace(raiz + ' ', '')}) .busca-x")
        await pg.wait_for_function("([c, n, s]) => document.querySelector(c).value === '' && [...document.querySelectorAll(s)].filter((e) => e.getClientRects().length).length === n", arg=[campo, antes, linhas], timeout=8000)
        r.eq([await pg.locator(f"{raiz} .busca-nada:visible").count(), await pg.locator(f".busca-rapida:has({campo.replace(raiz + ' ', '')}) .busca-x:visible").count(), await pg.evaluate("(c) => document.activeElement === document.querySelector(c)", campo)],
             [0, 0, True], f"{tag}: o {como} traz tudo de volta, some e deixa o cursor no campo")


async def body(r, p):
    r.start(search=False)
    r.api("PUT", "api/settings", {"consumiveis": True, "zones": True})
    bens = r.api("POST", "api/rooms", {"kind": "bens"})["room"]["id"]
    cons = r.api("POST", "api/rooms", {"kind": "consumiveis"})["room"]["id"]
    for nome, cat, valor in (("Casa de praia", "imoveis", 300000), ("Carro de passeio", "veiculos", 40000)):
        r.api("POST", "api/items", {"room": bens, "name": nome, "cat": cat, "value": valor})
    sab = [r.api("POST", "api/items", {"room": cons, "name": n, "cat": "c-higiene", "dur": 30})["item"]["id"] for n in ("Sabonete Aurora", "Creme Mimi")]
    r.api("POST", f"api/items/{sab[0]}/gosto", {"gosto": "amei", "porque": "Cheiro bom"})
    r.api("POST", "api/amados", {"tipo": "marca", "nome": "Aurora", "porque": "Rende muito"})
    for i in ("sal-001", "sal-003"):
        r.api("PUT", f"api/items/{i}", {"sale": True})
    casa = sum(1 for i in r.data()["items"] if i["room"] not in (bens, cons))
    b = await r.browser(p)

    for tam, tema in (("estreito", "light"), ("c390", "dark"), ("t1000", "light"), ("pc", "dark")):
        cel = tam in ("estreito", "c390")
        ctx, pg = await r.page(b, tam, tema)
        await r.open(pg, "#/", ".tag")
        quer = await pg.evaluate(CAMPO, '[data-input="home-q"]')
        r.eq(quer[:4] + quer[5:], [50, "16px", "42px", quer[3], 14, 16, 0, "Procurar", "search"], f"[{tam}] o Procurar do Agora na medida de toda busca")
        for nome, tela, campo, linhas in TELAS:
            tag = f"[{tam}] {nome}"
            await r.open(pg, tela, linhas)
            r.eq(await pg.evaluate(CAMPO, campo), quer, f"{tag}: o mesmo campo do Agora")
            await nada_e_volta(r, pg, tag, "#view", campo, linhas, cel)
        # a janela Pôr à venda
        await r.open(pg, "#/vendas", ".mscreen.vendas .irow")
        await pg.click(".tabbar .tab-add" if cel else '.top-actions [data-act="venda-escolher"], .top-actions .nova')
        await pg.wait_for_selector("dialog.modal .venda-esc")
        await pg.wait_for_timeout(500) # a janela termina de abrir
        r.eq(await pg.evaluate(CAMPO, "dialog.modal [data-vq]"), quer, f"[{tam}] Pôr à venda: o mesmo campo")
        await nada_e_volta(r, pg, f"[{tam}] Pôr à venda", "dialog.modal", "dialog.modal [data-vq]", "dialog.modal .venda-esc > li", cel)
        await r.shot(pg, f"busca-{tam}")
        await ctx.close()

    # -- com filtros: o Limpar tira o texto e o Limpar filtros tira os filtros; nos Itens, sem trazer os bens nem os consumíveis
    ctx, pg = await r.page(b, "c390", "light")
    await r.open(pg, "#/itens?room=sala&q=zzqx", "#results > .busca-nada")
    r.eq([x[0] for x in (await pg.evaluate(NADA, "#results"))["botoes"]], ["Limpar", "Limpar filtros"], "Itens, com um cômodo e sem nada com o nome: o Limpar e o Limpar filtros")
    await pg.click('#results [data-act="search-reset"]')
    await pg.wait_for_function("() => !document.querySelector('#results [data-act=\"search-reset\"]')")
    r.eq([[x[0] for x in (await pg.evaluate(NADA, "#results"))["botoes"]], await pg.input_value('[data-input="search-q"]')], [["Limpar"], "zzqx"], "o Limpar filtros tira o cômodo e deixa o que está escrito")
    await pg.click('#results [data-act="busca-x"]')
    await pg.wait_for_selector("#results .irow")
    r.eq([" ".join((await pg.text_content(".ssum-n")).replace("\xa0", " ").split()).split(" ·")[0], await pg.locator("#results .irow", has_text="Casa de praia").count(), await pg.locator("#results .irow", has_text="Sabonete Aurora").count()],
         [f"{casa} itens", 0, 0], "e o Limpar mostra os itens da casa, sem os bens e os consumíveis")
    await r.open(pg, "#/buscar?room=lavanderia&cat=livros", "#view .empty")
    r.eq([(await pg.text_content("#view .empty h2")).strip(), await pg.locator("#view .busca-nada").count()], ["Nenhum item com esses filtros", 0], "só com os filtros, a frase é a dos filtros")
    await r.open(pg, "#/itens?room=lavanderia&cat=livros", "#view .empty")
    await pg.click('#view .empty [data-act="search-reset"]')
    await pg.wait_for_selector("#results .irow")
    r.eq([" ".join((await pg.text_content(".ssum-n")).replace("\xa0", " ").split()).split(" ·")[0], await pg.evaluate("location.hash.split('?')[0]")], [f"{casa} itens", "#/itens"],
         "nos Itens, o Limpar filtros continua só com os itens da casa")
    for tam in ("estreito", "c390"):
        await pg.set_viewport_size({"width": e2e_lib.SIZES[tam][0], "height": 800})
        await r.open(pg, "#/buscar?room=sala&cat=eletronicos", ".sbar")
        m = await pg.evaluate("[document.documentElement.scrollWidth - document.documentElement.clientWidth, document.querySelector('.sbar').getBoundingClientRect().right, innerWidth]")
        r.check(m[0] <= 0 and m[1] <= m[2], f"[{tam}] com o cômodo e a categoria escolhidos, nada passa da largura ({m})")
    await ctx.close()

    # -- os apps detectados e a barra lateral: a mesma frase
    ctx, pg = await r.page(b, "pc", "light")
    await r.open(pg, "#/", ".side-rooms")
    await pg.fill("#side-busca", "zzqx")
    r.eq([await pg.is_visible(".side-vazio"), (await pg.text_content(".side-vazio")).strip(), await pg.locator(".side-rooms a.side-room:visible").count()], [True, FRASE, 0], "a barra lateral: só a frase (o X do campo está logo acima)")
    await ctx.close()
    await b.close()


main("busca_1216", body)
