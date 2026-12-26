"""O relatório e os Gráficos, dois pedidos do dono:

- **Mostrar itens** (com o print da tabela de um cômodo: "criar opção lá em cima para mostrar os equipamentos, marcado por
  padrão"): no alto do relatório, junto do Mostrar fotos e do Baixar PDF, ligado de início; desligado, o relatório fica com
  o cabeçalho, os números e os gráficos, sem as tabelas dos cômodos, na tela e no PDF (o Baixar PDF leva itens=0), e o
  Mostrar fotos fica só de leitura (1.171.1). O aparelho lembra; o Mais diz o que o relatório tem. Os três botões do mesmo
  tamanho, num cartão: lado a lado no computador, na largura toda dele (1.171.1); no celular, as duas chaves numa linha e o
  Baixar PDF embaixo, na largura toda.
- **O mosaico** (com o print dos gráficos no computador: "os bens cabiam abaixo ali no lado esquerdo, pq ele foi para o
  final?"): os cartões em duas colunas, cada um na coluna mais curta, na ordem, logo embaixo do anterior da coluna, sem o
  vão; no fim, as duas colunas terminam juntas. No relatório e nos Gráficos (1.182.0: as partes de «Onde está o valor», que
  nos Gráficos começa fechado; abrir refaz o mosaico); no celular, uma coluna. A casa de teste, com um bem inventado."""
import re
import zlib

from e2e_lib import OVERFLOW, main

# cada cartão do mosaico: a coluna (o x), o alto e o fim
CARTOES = """(sel) => [...document.querySelectorAll(sel)].map((c) => { const r = c.getBoundingClientRect();
  return { id: c.id, x: Math.round(r.left), top: r.top + scrollY, bottom: r.bottom + scrollY, fechada: c.classList.contains('fechada') }; })"""


def textos(raw):
    out = []
    for m in re.finditer(rb"stream\n(.*?)\nendstream", raw, re.S):
        try:
            out.append(zlib.decompress(m.group(1)).decode("latin-1"))
        except zlib.error:
            pass
    return "\n".join(out)


def confere_mosaico(r, cs, vao, onde):
    """Cada cartão, do terceiro em diante, entra na coluna que estava mais curta, logo embaixo do último dela (com o vão);
    no fim, as duas colunas terminam na mesma linha."""
    xs = sorted({c["x"] for c in cs})
    r.eq(len(xs), 2, f"{onde}: duas colunas")
    fundo = {x: None for x in xs}
    for k, c in enumerate(cs):
        if k >= 2:
            curta = min(xs, key=lambda x: (fundo[x], x))
            r.check(c["x"] == curta, f"{onde}: {c['id']} na coluna mais curta ({c['x']} e {curta}; {fundo})")
            r.check(abs(c["top"] - fundo[c["x"]] - vao) <= 2.5, f"{onde}: {c['id']} logo embaixo do anterior da coluna, {vao} px ({c['top'] - fundo[c['x']]:.1f})")
        fundo[c["x"]] = c["bottom"]
    r.check(abs(fundo[xs[0]] - fundo[xs[1]]) <= 2.5, f"{onde}: as duas colunas terminam juntas ({fundo})")


async def body(r, p):
    r.start(search=False)
    area = r.api("POST", "api/rooms", {"kind": "bens"})["room"]
    r.api("POST", "api/items", {"room": area["id"], "name": "Terreno na serra", "cat": "imoveis", "value": 90000})
    r.api("POST", "api/items", {"room": area["id"], "name": "Carro de passeio", "cat": "veiculos", "value": 40000})
    b = await r.browser(p)
    ctx, pg = await r.page(b, "pc", "light")
    await r.open(pg, "#/relatorio", ".report")

    # -- Mostrar itens: ligado de início, ao lado do Mostrar fotos, no Filtros; o Baixar PDF fora dele
    r.check(await pg.is_checked('[data-input="rep-items"]'), "Mostrar itens ligado de início")
    r.eq(" ".join((await pg.inner_text(".rep-tools")).split()), "Filtros Tipo Completo Para o seguro Mostrar itens Mostrar fotos Baixar PDF", "no alto: o Filtros com o Tipo (1.225.0), o Mostrar itens e o Mostrar fotos, e o Baixar PDF")
    # 1.171.1 (o dono: "veja o relatório do correria os campos se expandem na largura… faz igual do correria"): num cartão,
    # do mesmo tamanho, na largura toda dele
    bb = [await pg.locator(s).bounding_box() for s in (".rep-itens", ".rep-fotos", '[data-act="rep-pdf"]')]
    card = await pg.locator(".rep-tools > .alto-lista").bounding_box()
    r.check(all(abs(x["width"] - bb[0]["width"]) <= 1.5 and abs(x["height"] - 50) <= 1 and abs(x["y"] - bb[0]["y"]) <= 1 for x in bb[:2])
            and abs(bb[0]["x"] - card["x"] - 15) <= 1.5 and abs(card["x"] + card["width"] - (bb[1]["x"] + bb[1]["width"]) - 15) <= 1.5 and bb[0]["width"] > 250,
            f"computador: os dois lado a lado, na largura toda do cartão ({[(round(x['x']), round(x['width'])) for x in bb]}, {card})")
    # 1.217.6 (o dono: "cade opção de retrair? só dos filtros no caso dos relatórios"; "e o baixar pdf deve estar fora do retrair")
    r.check(abs(bb[2]["width"] - 280) <= 1.5 and abs(bb[2]["height"] - 50) <= 1 and abs(card["x"] + card["width"] - (bb[2]["x"] + bb[2]["width"])) <= 1.5
            and abs(bb[2]["y"] - card["y"] - card["height"] - 18) <= 1.5, f"o Baixar PDF embaixo do cartão, à direita, com 280 px ({bb[2]}, {card})")
    fundo = await pg.evaluate("getComputedStyle(document.querySelector('.rep-tools > .alto-lista')).borderTopWidth")
    r.eq(fundo, "1px", "as escolhas num cartão, com a borda")
    await pg.click("#rep-filtros-h")
    r.eq([await pg.get_attribute("#rep-filtros-h", "aria-expanded"), " ".join((await pg.inner_text("#rep-filtros-h")).split()), await pg.is_visible(".rep-itens"), await pg.is_visible('[data-act="rep-pdf"]')],
         ["false", "Filtros · Completo, com itens, fotos", False, True], "o Filtros fechado diz o que mostra, e o Baixar PDF fica à vista")
    await r.shot(pg, "relatorio-filtros-fechado")
    await pg.reload()
    await pg.wait_for_selector(".report")
    r.check(not await pg.is_visible(".rep-itens"), "o aparelho lembra o Filtros fechado")
    await pg.click("#rep-filtros-h")
    r.check(await pg.is_visible(".rep-itens"), "e o toque abre de novo")
    r.eq(await pg.locator(".rep-room").count(), 7, "as tabelas dos 6 cômodos e a dos bens")

    # -- o mosaico de «Onde está o valor»: cada parte na coluna mais curta
    cs = await pg.evaluate(CARTOES, "#rg-valor .valor-parte")
    r.eq([c["id"] for c in cs], ["rg-rooms", "rg-cats", "rg-top", "rg-bens"], "as partes na ordem de sempre")
    # 1.191.0: no relatório, cada parte num cartão com borda, com os 18 px de sempre entre um e outro (PADROES.md, Espaçamentos)
    confere_mosaico(r, cs, 18, "relatório")
    await r.shot(pg, "relatorio-mosaico", full_page=True)

    # -- desligado: sem as tabelas e sem o Mostrar fotos; os números e os gráficos ficam
    await pg.uncheck('[data-input="rep-items"]')
    await pg.wait_for_selector(".rep-room", state="detached")
    # 1.171.1 (o dono: "não faz o mostrar fotos ficar oculto no inventaria, faz ele só ficar somente leitura")
    r.eq(await pg.locator(".rep-fotos").count(), 1, "sem os itens, o Mostrar fotos fica à vista")
    r.check(await pg.is_disabled('[data-input="rep-photos"]') and await pg.is_checked('[data-input="rep-photos"]')
            and await pg.get_attribute(".rep-fotos", "aria-disabled") == "true", "só de leitura, com a escolha guardada")
    await pg.click(".rep-fotos", force=True)
    await pg.wait_for_timeout(200)
    r.check(await pg.is_checked('[data-input="rep-photos"]'), "o toque não muda o Mostrar fotos")
    r.eq(await pg.locator("#rg-valor .valor-parte").count(), 4, "os gráficos ficam")
    r.eq(await pg.locator(".rtotal > .kpi").count(), 4, "os números ficam")
    r.eq(await pg.evaluate("document.querySelector('.report').lastElementChild.className"), "marca", "a marca da CorrerIA Code no fim")
    bb = [await pg.locator(s).bounding_box() for s in (".rep-itens", ".rep-fotos", '[data-act="rep-pdf"]')]
    r.check(all(abs(x["width"] - bb[0]["width"]) <= 1.5 and abs(x["y"] - bb[0]["y"]) <= 1 for x in bb[:2]), "os dois lado a lado, do mesmo tamanho")
    href = await pg.get_attribute('[data-act="rep-pdf"]', "href")
    r.check("itens=0" in href and "fotos=0" in href, f"o Baixar PDF leva a escolha ({href})")
    async with pg.expect_download(timeout=30000) as dl:
        await pg.click('[data-act="rep-pdf"]')
    with open(await (await dl.value).path(), "rb") as f:
        raw = f.read()
    t = textos(raw)
    r.check(raw.startswith(b"%PDF-") and "(Itens mais valiosos) Tj" in t and "(SAL-001) Tj" not in t and "(Subtotal) Tj" not in t,
            "o PDF sem as tabelas dos cômodos, com os gráficos")
    r.eq(int(re.search(rb"/Count (\d+)", raw).group(1)), 2, "o PDF em duas páginas (1.185.0: o «Valiosos sem foto» entra nos gráficos)")
    await r.shot(pg, "relatorio-sem-itens", full_page=True)
    await pg.reload()
    await pg.wait_for_selector(".report")
    r.check(not await pg.is_checked('[data-input="rep-items"]') and await pg.locator(".rep-room").count() == 0, "o aparelho lembra")
    await r.open(pg, "#/mais", ".menu-list")
    r.eq(await pg.evaluate("document.querySelector('.menu-row[href=\"#/relatorio\"] .mb > span').textContent"), "Os números e os gráficos. Baixa em PDF.",
         "o Mais diz o que o relatório tem")
    await r.open(pg, "#/relatorio", ".report")
    await pg.check('[data-input="rep-items"]')
    await pg.wait_for_selector(".rep-room")
    r.check(await pg.is_checked('[data-input="rep-photos"]') and await pg.locator(".rep-room td.t img").count() > 0, "ligado de novo: as tabelas, com as fotos")
    r.check("itens=0" not in await pg.get_attribute('[data-act="rep-pdf"]', "href"), "o PDF com as tabelas de novo")

    # -- os Gráficos: o mesmo mosaico, dentro de «Onde está o valor» (fechado de início; abrir refaz o mosaico)
    await r.open(pg, "#/graficos", ".kpis")
    valor = (await pg.evaluate(CARTOES, "#g-valor"))[0]
    r.check(valor["fechada"] and valor["bottom"] - valor["top"] < 90, "Onde está o valor começa fechado, só com o título")
    await pg.click("#g-valor > h2")
    await pg.wait_for_timeout(300)
    cs = await pg.evaluate(CARTOES, "#g-valor .valor-parte")
    r.eq([c["id"] for c in cs], ["g-rooms", "g-cats", "g-top", "g-bens"], "as partes na ordem de sempre")
    confere_mosaico(r, cs, 22, "Gráficos")
    r.eq(await pg.locator("#g-time").count(), 1, "o mês a mês continua")
    tempo = (await pg.evaluate(CARTOES, "#g-time"))[0]
    largura = await pg.evaluate("document.querySelector('#g-time').getBoundingClientRect().width")
    r.check(largura > 900 and tempo["bottom"] <= min(c["top"] for c in cs), f"o mês a mês na largura toda, antes de Onde está o valor ({largura:.0f})")
    await r.shot(pg, "graficos-mosaico", full_page=True)
    # fechar e abrir de novo: o mosaico volta igual
    await pg.click("#g-valor > h2")
    await pg.wait_for_timeout(300)
    r.check((await pg.evaluate(CARTOES, "#g-valor"))[0]["fechada"], "fecha num toque")
    await pg.click("#g-valor > h2")
    await pg.wait_for_timeout(300)
    confere_mosaico(r, await pg.evaluate(CARTOES, "#g-valor .valor-parte"), 22, "Gráficos, aberto de novo")
    await ctx.close()

    # -- celular: uma coluna, na ordem; as chaves (1.215.0: com 50 × 30 e o ícone) e o Baixar PDF um embaixo do outro, na
    # largura toda
    for tam in ("cel", "estreito"):
        ctx, pg = await r.page(b, tam, "dark")
        await r.open(pg, "#/relatorio", ".report")
        cs = await pg.evaluate(CARTOES, "#rg-valor .valor-parte")
        r.check(len(cs) == 4 and len({c["x"] for c in cs}) == 1 and [c["top"] for c in cs] == sorted(c["top"] for c in cs), f"{tam}: os gráficos numa coluna, na ordem")
        r.eq([await pg.get_attribute("#rep-filtros-h", "aria-expanded"), await pg.is_visible(".rep-itens")], ["false", False], f"{tam}: no celular, o Filtros começa fechado")
        await r.shot(pg, f"relatorio-{tam}-fechado")
        await pg.click("#rep-filtros-h")
        bb = [await pg.locator(s).bounding_box() for s in (".rep-itens", ".rep-fotos", '[data-act="rep-pdf"]', ".rep-tools > .alto-lista")]
        r.check(bb[0]["y"] < bb[1]["y"] < bb[2]["y"] and len({(round(x["x"]), round(x["width"]), round(x["height"])) for x in bb[:2]}) == 1 and round(bb[2]["height"]) == 50 and abs(bb[2]["width"] - bb[3]["width"]) <= 1,
                f"{tam}: as chaves e o Baixar PDF um embaixo do outro, até a borda ({[(round(x['x']), round(x['width']), round(x['height'])) for x in bb]})")
        chaves = await pg.evaluate("() => [...document.querySelectorAll('.rep-sw')].map(b => { const s = b.querySelector('.switch').getBoundingClientRect(); return [s.width, s.height, b.querySelector('.ic').getBoundingClientRect().width > 0]; })")
        r.eq(chaves, [[50, 30, True]] * 2, f"{tam}: a chave com 50 × 30 e o ícone à vista")
        cortado = await pg.evaluate("() => [...document.querySelectorAll('.rep-tools .btn > span')].filter(s => s.scrollWidth > s.clientWidth + 1).map(s => s.textContent)")
        r.check(not cortado, f"{tam}: nenhum nome cortado {cortado}")
        r.check(await pg.evaluate(OVERFLOW), f"{tam}: sem rolagem para o lado")
        await r.shot(pg, f"relatorio-{tam}")
        await r.open(pg, "#/graficos", ".kpis")
        await pg.click("#g-valor > h2")
        await pg.wait_for_timeout(300)
        cs = await pg.evaluate(CARTOES, "#g-valor .valor-parte")
        r.check(len(cs) == 4 and len({c["x"] for c in cs}) == 1, f"{tam}: os Gráficos numa coluna")
        await ctx.close()
    await b.close()


if __name__ == "__main__":
    main("e2e_relatorio_itens", body)
