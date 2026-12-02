"""1.106.0 e 1.110.0: o Buscar com mais de um tipo (os itens da casa, os bens e os consumíveis). O link de uma categoria (o
dos Gráficos e o da ficha, sem o tipo no endereço) escolhe o tipo dela: uma da casa, Itens da casa; uma dos consumíveis,
Consumíveis; Veículos (que só um bem usa), os bens. O Filtros fechado diz o tipo e a categoria escolhidos. Uma ordem que o
app não conhece no endereço fica a do maior valor. A casa de teste com um bem e um consumível inventados, 390 px."""
import e2e_lib
from e2e_lib import main

e2e_lib.SIZES.setdefault("cel390", (390, 844, True))
NOMES = "[...document.querySelectorAll('#results .irow')].map((a) => (a.querySelector('b, .nm, .iname') || a).textContent.trim())"


def txt(s):
    return " ".join((s or "").replace("\xa0", " ").split())


async def body(r, p):
    r.start(search=False)
    r.api("PUT", "api/settings", {"consumiveis": True})
    cons = r.api("POST", "api/rooms", {"kind": "consumiveis"})["room"]["id"]
    bens = r.api("POST", "api/rooms", {"kind": "bens"})["room"]["id"]
    r.api("POST", "api/items", {"room": cons, "name": "Detergente da Ana", "cat": "c-limpeza", "dur": 30})
    r.api("POST", "api/items", {"room": bens, "name": "Carro do Beto", "cat": "veiculos", "value": 41000})
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel390", "light", user="Ana")

    async def tipo():
        return await pg.eval_on_selector('[data-input="search-tipo"]', "(s) => s.value")

    # o link de uma categoria escolhe o tipo dela
    await r.open(pg, "#/buscar?cat=eletronicos", "#results")
    r.eq(await tipo(), "casa", "o link de Eletrônicos (da casa): o tipo Itens da casa")
    nomes = await pg.evaluate(NOMES)
    r.check(nomes and "Smart TV 55 polegadas" in nomes and "Carro do Beto" not in nomes, f"só os eletrônicos da casa ({len(nomes)})")
    await r.open(pg, "#/buscar?cat=c-limpeza", "#results")
    r.eq(await tipo(), "consumiveis", "o link de Limpeza (dos consumíveis): o tipo Consumíveis")
    r.eq(await pg.evaluate(NOMES), ["Detergente da Ana"], "só o consumível de limpeza")
    await r.open(pg, "#/buscar?cat=veiculos", "#results")
    r.eq(await tipo(), "veiculos", "o link de Veículos (só um bem usa): o tipo dos bens")
    r.eq(await pg.evaluate(NOMES), ["Carro do Beto"], "só o bem")

    # o Filtros fechado diz o tipo e a categoria
    await r.open(pg, "#/buscar?cat=eletronicos", "#results")
    await pg.click('[data-act="search-filtros"]')
    await pg.wait_for_selector(".filtros-val")
    r.eq(txt(await pg.text_content(".filtros-val")), "· Itens da casa, Eletrônicos", "fechado, o Filtros diz o tipo e a categoria")
    await r.open(pg, "#/buscar?tipo=consumiveis", "#results")
    r.eq(txt(await pg.text_content(".filtros-val")), "· Consumíveis", "só o tipo, sem a categoria")
    await pg.click('[data-act="search-filtros"]')
    await pg.wait_for_selector('[data-input="search-tipo"]')
    r.eq(await pg.locator(".filtros-val").count(), 0, "aberto, o resumo sai")

    # uma ordem desconhecida: a do maior valor
    await r.open(pg, "#/buscar?tipo=casa&ord=qualquer", "#results")
    nomes = await pg.evaluate(NOMES)
    caro = max((i for i in r.data()["items"] if i["room"] not in (cons, bens)), key=lambda i: i.get("value") or 0)
    r.eq(nomes[0] if nomes else None, caro["name"], "uma ordem que o app não conhece: o mais valioso primeiro")
    await b.close()


main("e2e_busca_tipos", body)
