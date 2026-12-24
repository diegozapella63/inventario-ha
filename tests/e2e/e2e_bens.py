"""Bens (Mais > Bens): o que tem valor e fica fora de casa (casa, terreno, carro). A área é criada com o primeiro bem;
Imóveis, Veículos e Outros com o total de cada; conta no patrimônio do Início, nos gráficos e na busca; fora da lista de
cômodos; no relatório, numa seção à parte (o total da casa não muda); a ficha, Mover para Bens e o tema claro e o 320 px."""
from e2e_lib import OVERFLOW, main


# o texto escolhido de cada seleção da busca que não cabe nela (com a fonte do app)
# 1.203.0: os filtros em botões (o select escondido fica para o código): nenhum botão com o texto cortado
CUT = "[...document.querySelectorAll('.sfilters .sf-pick .pk')].filter(b => b.scrollWidth > b.clientWidth + 1).map(b => b.textContent.trim())"


def txt(s):
    return " ".join((s or "").replace("\xa0", " ").split())


async def body(r, p):
    r.start(search=False)
    d0 = r.data()
    house_total = sum(float(i["value"] or 0) for i in d0["items"])
    n_house = len(d0["items"])
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "dark", accent="turquesa")

    # -- o menu Mais: Bens logo depois dos Cômodos (1.126.0 e 1.155.0: os Cômodos no alto); sem nenhum, o convite
    await r.open(pg, "#/mais", ".menu-list")
    rows = await pg.evaluate("[...document.querySelectorAll('.menu-row b')].map(b => b.textContent)")
    r.eq(rows[:2], ["Cômodos", "Bens"], "Bens logo depois dos Cômodos no menu Mais")
    await pg.click('.menu-row[href="#/bens"]')
    await pg.wait_for_selector(".mscreen .empty", timeout=5000)
    r.eq(txt(await pg.text_content(".page-title")), "Bens", "a tela Bens, com ‹ Mais no alto")
    r.eq(txt(await pg.text_content(".mscreen .empty h2")), "Nenhum bem ainda", "sem bens: o convite")
    r.check(not any(x.get("kind") == "bens" for x in r.data()["rooms"]), "a área Bens só é criada com o primeiro bem")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    await r.shot(pg, "vazio")

    # -- o primeiro bem, pelo botão da tela
    await pg.click('.mscreen [data-act="item-new"]')
    await pg.wait_for_selector("#f-name")
    r.eq(txt(await pg.text_content("dialog.modal .dlg-h h2")), "Novo bem", "a janela diz Novo bem")
    r.eq(await pg.locator("#f-room, #f-zone, #f-cat").count(), 0, "um bem não tem Cômodo nem Categoria")
    tipos = await pg.evaluate("[...document.querySelectorAll('.seg.tipo button')].map(b => [b.textContent, b.getAttribute('aria-pressed')])")
    r.eq(tipos, [["Imóvel", "false"], ["Veículo", "false"], ["Outro", "true"]], "só o Tipo: Imóvel, Veículo ou Outro (de início, Outro)")
    w = await pg.evaluate("[...document.querySelectorAll('.seg.tipo button')].map(b => Math.round(b.getBoundingClientRect().width))")
    r.check(len(set(w)) == 1, f"os três do mesmo tamanho ({w})")
    # 1.108.1 (o dono: "a parte do tipo tá bugado a seleção"): cada botão ocupa a altura da barra, que tem os 50 px dos outros
    alt = await pg.evaluate("(() => { const s = document.querySelector('.seg.tipo'), r = s.getBoundingClientRect(); return [Math.round(r.height), ...[...s.querySelectorAll('button')].map(b => Math.round(b.getBoundingClientRect().height))]; })()")
    r.check(alt[0] == 50 and all(h >= 40 for h in alt[1:]), f"o Tipo: a barra com 50 px e cada botão com a altura dela ({alt})")
    r.eq(txt(await pg.text_content('[data-ed="save"]')), "Adicionar", "o botão do bem novo diz Adicionar (1.157.1)")
    await pg.fill("#f-name", "Apartamento na praia")
    await pg.click('.seg.tipo [data-v="imoveis"]')
    r.eq(await pg.get_attribute('.seg.tipo [data-v="imoveis"]', "aria-pressed"), "true", "Imóvel marcado")
    # 1.105.0: o Tipo fecha pelo título, como nos outros apps; fechado, Tipo · Imóvel
    tipo = pg.locator("dialog .field.dobravel:has(> .seg.tipo) > .lbl")
    await tipo.click(); await pg.wait_for_timeout(200)
    r.check(not await pg.locator(".seg.tipo").is_visible() and await tipo.get_attribute("data-val") == "Imóvel", "o Tipo fechado: · Imóvel")
    await tipo.click(); await pg.wait_for_timeout(200)
    await pg.fill("#f-value", "450.000")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    await r.shot(pg, "novo-bem")
    await pg.click('[data-ed="save"]')
    await pg.locator(".toast", has_text="Bem adicionado").wait_for(timeout=8000)
    d = r.data()
    bens = [x for x in d["rooms"] if x.get("kind") == "bens"]
    r.check(len(bens) == 1 and bens[0]["code"] == "BEN" and bens[0]["name"] == "Bens", f"a área Bens foi criada, com o código BEN ({bens})")
    ben = bens[0]["id"]
    apto = next(i for i in d["items"] if i["name"] == "Apartamento na praia")
    r.check(apto["room"] == ben and apto["cat"] == "imoveis" and apto["value"] == 450000, "o bem foi gravado em Bens, como Imóveis, com o valor")
    r.check(d["rooms"][-1]["id"] == ben, "Bens fica depois de todos os cômodos")
    r.api("POST", "api/items", {"room": ben, "name": "Carro hatch 2020", "cat": "veiculos", "value": 60000})
    r.api("POST", "api/items", {"room": ben, "name": "Barco inflável", "cat": "outros", "value": 3000})
    r.api("POST", "api/rooms", {"name": "Garagem", "code": "GAR"})
    order = [x["name"] for x in r.data()["rooms"]]
    r.eq(order[-2:], ["Garagem", "Bens"], "um cômodo novo entra antes de Bens")
    bens_total = 450000 + 60000 + 3000

    # -- a tela Bens: Imóveis, Veículos e Outros, cada um com o total
    await r.open(pg, "#/bens", ".mscreen.bens .zone")
    r.check(await pg.locator("#busca-bens").count() == 1, "1.123.0 (o dono: \"Campo buscar nos 3\"): a busca no alto dos Bens")
    groups = await pg.evaluate("[...document.querySelectorAll('.bens .zone')].map(z => [z.querySelector('h3').textContent, [...z.querySelectorAll('.nm')].map(n => n.textContent)])")
    r.eq(groups, [["Imóveis", ["Apartamento na praia"]], ["Veículos", ["Carro hatch 2020"]], ["Outros", ["Barco inflável"]]], "Imóveis, Veículos e Outros")
    r.eq(await pg.locator('#view [data-act="item-new"]').count(), 0, "com bens, sem o Adicionar bem repetido no alto")
    await pg.click(".tabbar .plus")
    await pg.wait_for_selector("#f-name")
    r.eq(txt(await pg.text_content("dialog.modal .dlg-h h2")), "Novo bem", "o + de baixo, em Bens, adiciona um bem")
    await pg.click('dialog.modal .dlg-h [data-ed="cancel"]')
    await pg.wait_for_timeout(300)
    # 1.122.0: sem a linha embaixo do título; cada grupo diz quantos bens e o total dele
    r.eq(await pg.locator(".mscreen.bens .irow").count(), 3, "os 3 bens, nos grupos")
    r.check("Outros" in txt(await pg.text_content(".bens .zone:last-child .irow .z")), "em Outros, cada um diz a categoria")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    await r.shot(pg, "lista", full_page=True)

    # -- Início: o patrimônio soma os bens; Bens tem a sua lista e não entra em Cômodos
    await r.open(pg, "#/", ".tag")
    r.eq(txt(await pg.text_content(".tag-sub")), f"{n_house} itens em 7 cômodos e 3 bens", "a etiqueta diz quantos itens, cômodos e bens")
    val = int("".join(ch for ch in await pg.text_content(".tag-value") if ch.isdigit()))
    r.eq(val, round(house_total + bens_total), "o patrimônio soma a casa e os bens")
    r.eq(await pg.evaluate("[...document.querySelectorAll('#home-bens .nm')].map(n => n.textContent)"),
         ["Apartamento na praia", "Carro hatch 2020", "Barco inflável"], "Início: Bens, do maior para o menor")
    r.check("Bens" not in await pg.evaluate("[...document.querySelectorAll('.rows .rn')].map(n => n.firstChild.textContent)"), "Bens não aparece entre os cômodos")
    r.check("Bens" not in txt(await pg.text_content(".facts")).split("Maior cômodo")[1].split("Último")[0], "nem como Maior cômodo")
    await r.shot(pg, "inicio", full_page=True)
    await pg.click('#home-bens a.aside')
    await pg.wait_for_selector(".mscreen.bens", timeout=5000)
    r.check(pg.url.endswith("#/bens"), "Ver todos abre Bens")

    # -- Cômodos: sem Bens, com o total da casa
    await r.open(pg, "#/comodos", ".rooms")
    r.check("Bens" not in txt(await pg.text_content("#view .rooms")), "a aba Cômodos não tem Bens")
    # 1.122.0: sem a linha embaixo do título; cada cômodo diz quantos itens tem
    rc = await pg.evaluate("[...document.querySelectorAll('#view .rooms .rc')].map(e => parseInt(e.textContent, 10) || 0)")
    r.eq(sum(rc), n_house, "e conta só os itens da casa")

    # -- a ficha de um bem
    await r.open(pg, f"#/i/{apto['id']}", "dialog.sheet h1")
    r.check("Onde" in txt(await pg.text_content("dialog.sheet .facts, dialog.sheet dl")), "a ficha diz Onde: Bens")
    props = [txt(t) for t in await pg.locator("dialog.sheet .props dt").all_text_contents()]
    r.check("Tipo" in props and "Categoria" not in props and await pg.locator('dialog.sheet .props a[href^="#/buscar?tipo=imoveis"]').count() == 1,
            f"1.105.3: um bem tem o Tipo (que leva à busca dele), não a Categoria ({props})")
    await pg.click('dialog.sheet a[href="#/bens"]')
    await pg.wait_for_selector(".mscreen.bens", timeout=5000)
    r.check(True, "e o link leva para Bens")

    # -- busca: o filtro Tipo, antes do de cômodos (itens da casa, imóveis, veículos, outros bens)
    await r.open(pg, "#/buscar", ".sbar")
    sels = await pg.evaluate("[...document.querySelectorAll('.sfilters select')].map(s => s.dataset.input)")
    r.eq(sels, ["search-tipo", "search-room"], "Todos os tipos: o Tipo antes do Cômodo, sem Categoria (cada tipo tem as suas); 1.207.0: a Ordem é o Ordenar por")
    r.eq(await pg.evaluate("[...document.querySelectorAll('[data-input=\"search-tipo\"] option')].map(o => o.textContent)"),
         ["Todos os tipos", "Itens da casa", "Imóveis", "Veículos", "Outros bens"], "os tipos")
    r.check("Bens" not in await pg.evaluate("[...document.querySelectorAll('[data-input=\"search-room\"] option')].map(o => o.textContent)"), "Bens sai da lista de cômodos")
    all_n = len(await pg.query_selector_all("#results .irow"))
    await pg.select_option('[data-input="search-tipo"]', "casa")
    await pg.wait_for_selector('[data-input="search-cat"]', timeout=4000)
    sels = await pg.evaluate("[...document.querySelectorAll('.sfilters select')].map(s => s.dataset.input)")
    r.eq(sels, ["search-tipo", "search-room", "search-cat"], "Itens da casa: o Tipo, o Cômodo e a Categoria")
    cats = await pg.evaluate("[...document.querySelectorAll('[data-input=\"search-cat\"] option')].map(o => o.textContent)")
    r.check("Imóveis" not in cats and "Veículos" not in cats and "Outros" in cats, f"Itens da casa: as categorias da casa, sem as dos bens ({cats})")
    grid = await pg.evaluate("[...document.querySelectorAll('.sfilters .sf-grupo')].map(s => { const b = s.getBoundingClientRect(); return [Math.round(b.left), Math.round(b.top), Math.round(b.width)]; })")
    # 1.120.5: no celular (até 430 px), uma por linha: «Todos os cômodos» não cabe em meia largura (nada cortado)
    r.check(len({x[2] for x in grid}) == 1 and len({x[0] for x in grid}) == 1 and len({x[1] for x in grid}) == 3, f"no celular, os três grupos de botões iguais, um por linha ({grid})")
    await pg.evaluate("document.fonts.ready.then(() => 1)")  # medir com a fonte do app, não com a de reserva
    cut = await pg.evaluate(CUT)
    r.eq(cut, [], "nenhum texto das seleções cortado")
    await r.shot(pg, "busca-tipos")
    # 1.206.0 (o dono, com o print dos Filtros: "fora do padrão, sem ícones padrões deles"; da Categoria: "sem as cores"): cada
    # opção com o ícone dela; cada categoria com o pontinho na cor dela e, marcada, o fundo e a borda na cor dela
    ics = await pg.evaluate("""[...document.querySelectorAll('.sfilters .sf-grupo')].map(g => [g.querySelector('select').dataset.input,
      [...g.querySelectorAll('.pk')].map(b => b.querySelector('.cat-dot') ? 'cor:' + b.dataset.accent : (b.querySelector('use') || {getAttribute: () => ''}).getAttribute('href'))])""")
    tipos = dict(ics)
    r.eq(tipos["search-tipo"], ["#i-layers", "#i-package", "#i-home", "#i-car", "#i-gem"], "o Tipo: o ícone de cada tipo")
    # 1.209.0: cada cômodo com o pontinho na cor dele (como a categoria); o de todos com o ícone
    r.check(tipos["search-room"][0] == "#i-layers" and len(tipos["search-room"]) > 1 and all(x.startswith("cor:") for x in tipos["search-room"][1:]),
            f"o Cômodo: o de todos com o ícone e cada cômodo com o pontinho na cor dele ({tipos['search-room']})")
    r.eq(await pg.evaluate("[...document.querySelectorAll('.ordenar [data-act=busca-ordem] use')].map(u => u.getAttribute('href'))"),
         ["#i-star", "#i-down", "#i-up", "#i-sort", "#i-clock", "#i-tag"], "o Ordenar por (1.207.0, fora dos Filtros): o ícone de cada ordem")
    r.check(tipos["search-cat"][0] == "#i-layers" and all(x.startswith("cor:") and len(x) > 4 for x in tipos["search-cat"][1:]), f"a Categoria: o pontinho na cor de cada uma ({tipos['search-cat']})")
    v = await pg.locator('.sf-grupo:has([data-input="search-cat"]) [data-sf]').nth(1).get_attribute("data-sf")
    await pg.click(f'.sf-grupo:has([data-input="search-cat"]) [data-sf="{v}"]')
    await pg.wait_for_selector(f'.sf-grupo:has([data-input="search-cat"]) [data-sf="{v}"].on', timeout=4000)
    # 1.207.0: a borda e o fundo do .pk mudam com a transição (0,15 s): no GitHub (o CI da 1.206.0 falhou só lá, [False, True]),
    # a leitura logo depois do .on pegava a borda no meio do caminho. Espera chegar na cor da categoria e então confere
    TOM = """(v) => { const b = document.querySelector(`.sf-grupo:has([data-input="search-cat"]) [data-sf="${v}"]`), c = getComputedStyle(b);
      const i = document.createElement('i'); i.dataset.accent = b.dataset.accent; i.style.color = 'var(--a-edge)'; document.body.append(i); const borda = getComputedStyle(i).color; i.remove();
      const t = getComputedStyle(document.querySelector('.sf-grupo:has([data-input="search-tipo"]) .pk.on'));
      return [c.borderTopColor === borda, c.backgroundColor !== t.backgroundColor]; }"""
    try:
        await pg.wait_for_function(f"(v) => ({TOM})(v).every(Boolean)", arg=v, timeout=3000)
    except Exception:  # noqa: BLE001 - o r.eq abaixo diz o que veio
        pass
    tom = await pg.evaluate(TOM, v)
    r.eq(tom, [True, True], "a categoria marcada na cor dela, não na do app")
    await pg.click('.sf-grupo:has([data-input="search-cat"]) [data-sf=""]')
    await pg.wait_for_selector('.sf-grupo:has([data-input="search-cat"]) [data-sf=""].on', timeout=4000)
    await pg.select_option('[data-input="search-tipo"]', "imoveis")
    await pg.wait_for_selector('.sfilters.n1', timeout=4000)  # 1.207.0: só o Tipo (a Ordem foi para o Ordenar por)
    r.eq(await pg.locator('[data-input="search-room"], [data-input="search-cat"]').count(), 0, "num tipo de bem, sem Cômodo e Categoria")
    r.eq(await pg.evaluate("[...document.querySelectorAll('#results .irow .nm')].map(n => n.textContent)"), ["Apartamento na praia"], "Imóveis: só o apartamento")
    r.check(pg.url.endswith("tipo=imoveis"), "o tipo fica no endereço")
    await pg.select_option('[data-input="search-tipo"]', "outros")
    await pg.wait_for_timeout(300)
    r.eq(await pg.evaluate("[...document.querySelectorAll('#results .irow .nm')].map(n => n.textContent)"), ["Barco inflável"], "Outros bens")
    await pg.select_option('[data-input="search-tipo"]', "casa")
    await pg.wait_for_selector('[data-input="search-room"]', timeout=4000)
    r.eq(len(await pg.query_selector_all("#results .irow")), all_n - 3, "Itens da casa: sem os 3 bens")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")

    # 1.106.0: no cadastro de um item da casa, as categorias dos itens, sem Imóveis e Veículos (o tipo de um bem)
    await r.open(pg, "#/i/sal-001", "dialog.sheet h1")
    await pg.click('dialog.sheet [data-act="item-edit"]')
    await pg.wait_for_selector("#f-cat-g .pk", timeout=5000)
    nomes = [txt(t) for t in await pg.locator("#f-cat-g .pk").all_text_contents()]
    r.check(nomes and not any(n in ("Imóveis", "Veículos") for n in nomes), f"o item da casa sem Imóveis e Veículos ({nomes})")
    await pg.keyboard.press("Escape"); await pg.wait_for_timeout(300)

    # -- o + de baixo, fora de Bens: Adicionar bem no menu
    await r.open(pg, "#/", ".tag")
    await pg.click(".tabbar .plus")
    await pg.wait_for_selector("[data-go]", timeout=4000)
    r.eq(await pg.evaluate("[...document.querySelectorAll('[data-go]')].map(b => b.dataset.go)"), ["item", "catalog", "voice", "bem", "cupom"],
         "Adicionar: item, catalogar e falar, o bem e a Nota fiscal por último (1.196.0)")
    await r.shot(pg, "adicionar-menu")
    await pg.click('[data-go="bem"]')
    await pg.wait_for_selector("#f-name")
    r.eq(txt(await pg.text_content("dialog.modal .dlg-h h2")), "Novo bem", "Adicionar bem abre o cadastro de um bem")
    await pg.click('dialog.modal .dlg-h [data-ed="cancel"]')
    await pg.wait_for_timeout(300)

    # -- Mover um item para Bens, e Desfazer
    await r.open(pg, "#/i/sal-007", "dialog.sheet h1")
    await pg.click('dialog.sheet [data-act="item-move"]')
    await pg.wait_for_selector("#mv-room")
    r.eq((await pg.evaluate("[...document.querySelectorAll('#mv-room option')].map(o => o.textContent)"))[-1], "Bens", "Mover: Bens no fim")
    await pg.select_option("#mv-room", ben)
    await pg.click("dialog.modal [data-ok]")
    await pg.locator(".toast", has_text="Movido para Bens").wait_for(timeout=5000)
    r.eq(next(i for i in r.data()["items"] if i["id"] == "sal-007")["room"], ben, "o item foi para Bens")
    sal = next(i for i in r.data()["items"] if i["id"] == "sal-007")
    await pg.locator(".toast button", has_text="Desfazer").click()
    await pg.wait_for_timeout(600)
    r.eq(next(i for i in r.data()["items"] if i["id"] == "sal-007")["room"], "sala", "Desfazer volta para a sala")

    # -- Editar um bem: sem Cômodo nem Categoria; Outro guarda a categoria que o item trouxe do cômodo
    r.api("PUT", f"api/items/{sal['id']}", {"room": ben, "_base": next(i for i in r.data()["items"] if i["id"] == "sal-007")["updatedAt"]})
    cat0, sal_zone = sal["cat"], next(i for i in d0["items"] if i["id"] == "sal-007").get("zone", "")
    await r.open(pg, f"#/i/{sal['id']}", "dialog.sheet h1")
    await pg.click('dialog.sheet [data-act="item-edit"]')
    await pg.wait_for_selector("#f-name")
    r.eq(txt(await pg.text_content("dialog.modal .dlg-h h2")), "Editar bem", "a janela diz Editar bem")
    r.eq(await pg.locator("#f-room, #f-cat").count(), 0, "editar um bem: sem Cômodo nem Categoria")
    r.eq(await pg.get_attribute('.seg.tipo [data-v=""]', "aria-pressed"), "true", "o item que veio da sala é Outro")
    await pg.click('.seg.tipo [data-v="veiculos"]')
    await pg.click('.seg.tipo [data-v=""]')
    await pg.click('[data-ed="save"]')
    await pg.locator(".toast", has_text="Alterações salvas").wait_for(timeout=5000)
    r.eq(next(i for i in r.data()["items"] if i["id"] == "sal-007")["cat"], cat0, "Outro de novo: a categoria que ele tinha continua")
    await r.open(pg, f"#/i/{apto['id']}", "dialog.sheet h1")
    await pg.click('dialog.sheet [data-act="item-edit"]')
    await pg.wait_for_selector("#f-name")
    r.eq(await pg.get_attribute('.seg.tipo [data-v="imoveis"]', "aria-pressed"), "true", "o apartamento abre como Imóvel")
    await pg.click('.seg.tipo [data-v="veiculos"]')
    await pg.click('[data-ed="save"]')
    await pg.locator(".toast", has_text="Alterações salvas").wait_for(timeout=5000)
    r.eq(next(i for i in r.data()["items"] if i["id"] == apto["id"])["cat"], "veiculos", "trocar o tipo grava a categoria")
    cur = next(i for i in r.data()["items"] if i["id"] == "sal-007")
    r.api("PUT", "api/items/sal-007", {"room": "sala", "zone": sal_zone, "_base": cur["updatedAt"]})  # de volta, para o relatório
    await ctx.close()

    # -- relatório: a casa como antes; Bens numa seção à parte, com o total dele
    ctx, pg = await r.page(b, "pc", "light", accent="verde")
    await r.open(pg, "#/relatorio", ".report")
    boxes = await pg.evaluate("[...document.querySelectorAll('.rtotal > .kpi')].map(d => [d.querySelector('.kpi-t').textContent, d.querySelector('b').textContent.replace(/\\s/g, ' ')])")
    r.eq([x[0] for x in boxes], ["Na casa", "Itens", "Cômodos", "Bens"], "no alto: na casa, itens, cômodos e bens")
    r.eq(boxes[1][1], str(n_house), "os itens da casa")
    r.eq(txt(boxes[3][1]), "R$ 513.000", "o total dos bens")
    # 1.36: os gráficos da tela Gráficos: os cômodos sem a área Bens (a casa não muda com eles); os bens no gráfico deles
    rooms = txt(await pg.text_content("#rg-rooms"))
    r.check("Bens" not in rooms and "513.000" not in rooms, f"Bens fora do gráfico dos cômodos ({rooms[:80]})")
    r.check("513.000" not in txt(await pg.text_content(".rtotal > .kpi:first-child b")), "o total da casa não muda com os bens")
    r.check(await pg.locator("#rg-bens .hbar").count() >= 1, "os bens no gráfico deles")
    last = pg.locator(".rep-room").last
    r.eq(await last.get_attribute("class"), "rep-room rep-bens", "a seção Bens é a última")
    tf = txt(await last.locator("tfoot").text_content())
    r.check("Total dos bens" in tf and "513.000" in tf, f"com o total dos bens ({tf})")
    await r.shot(pg, "relatorio", full_page=True)

    # -- gráficos: a casa de um lado (cômodos, categorias, mais valiosos), os bens no gráfico deles (1.182.0: em «Onde está o valor»)
    await r.open(pg, "#/graficos", ".kpis")
    await pg.click("#g-valor > h2")
    r.eq(txt(await pg.text_content("#g-rooms h3")), "Cômodos", "Cômodos só com os cômodos")
    r.check("Bens" not in txt(await pg.text_content("#g-rooms")), "sem Bens entre os cômodos")
    r.check("do que há em casa" in txt(await pg.text_content("#g-rooms .lead")), "a parte de cada cômodo é do que há em casa")
    r.check("Veículos" not in txt(await pg.text_content("#g-cats")) and "Barco" not in txt(await pg.text_content("#g-top")), "categorias e mais valiosos só da casa")
    r.eq(txt(await pg.text_content("#g-bens h3")), "Bens", "o gráfico exclusivo dos bens")
    hrefs = await pg.evaluate("[...document.querySelectorAll('#g-bens a')].map(a => a.getAttribute('href'))")
    r.eq(hrefs, [f"#/i/{apto['id']}"] + [f"#/i/{i['id']}" for i in sorted([x for x in r.data()["items"] if x["room"] == ben and x["id"] != apto["id"]], key=lambda x: -x["value"])],
         "cada bem, do maior para o menor, abre a ficha")
    r.check(txt(await pg.text_content("#g-bens .lead")).startswith("Veículos são"), f"o tipo que mais vale ({txt(await pg.text_content('#g-bens .lead'))})")
    r.check("R$ 513.000 em bens" in txt(await pg.text_content(".kpis")), "o patrimônio do alto diz quanto está em bens")
    await r.shot(pg, "graficos", full_page=True)
    await r.open(pg, "#/bens", ".mscreen.bens")
    r.check(await pg.evaluate(OVERFLOW), "Bens no computador, sem rolagem para o lado")
    await r.shot(pg, "lista-pc", full_page=True)
    await ctx.close()

    # -- Usar bens desligado (Mais › Configurações › Opções): os bens somem de tudo, sem apagar
    ctx, pg = await r.page(b, "cel", "dark", accent="turquesa")
    await r.open(pg, "#/config/opcoes", "#p-tipos")
    r.check(await pg.is_checked('[data-input="bens-on"]'), "Usar bens vem ligado")
    await pg.click('label.switch:has([data-input="bens-on"])')
    await pg.locator(".toast", has_text="Bens desligados").wait_for(timeout=5000)
    r.check(r.data()["settings"]["bens"] is False and sum(1 for i in r.data()["items"] if i["room"] == ben) == 3, "desligado fica gravado, e os bens continuam guardados")
    await r.shot(pg, "opcoes-desligado", full_page=True)
    await r.open(pg, "#/mais", ".menu-list")
    r.check("Bens" not in await pg.evaluate("[...document.querySelectorAll('.menu-row b')].map(b => b.textContent)"), "o menu Mais fica sem Bens")
    await r.open(pg, "#/bens", ".menu-list")
    r.check(pg.url.endswith("#/mais"), "o endereço de Bens abre o menu Mais")
    await r.open(pg, "#/", ".tag")
    r.eq(await pg.locator("#home-bens").count(), 0, "Início sem a lista Bens")
    r.eq(txt(await pg.text_content(".tag-sub")), f"{n_house} itens em 7 cômodos", "a etiqueta sem os bens")
    val = int("".join(ch for ch in await pg.text_content(".tag-value") if ch.isdigit()))
    r.eq(val, round(house_total), "o patrimônio sem os bens")
    await pg.click(".tabbar .plus")
    await pg.wait_for_selector("[data-go]", timeout=4000)
    r.eq(await pg.locator('[data-go="bem"]').count(), 0, "Adicionar sem Adicionar bem")
    await pg.click("dialog.modal [data-x]")
    await pg.wait_for_timeout(300)
    await r.open(pg, "#/buscar", ".sfilters")
    r.eq(await pg.locator('[data-input="search-tipo"]').count(), 0, "Buscar sem o filtro Tipo")
    r.check(not any("BEN-" in t for t in await pg.evaluate("[...document.querySelectorAll('#results .irow')].map(r => r.textContent)")), "e sem os bens nos resultados")
    await r.open(pg, "#/graficos", ".kpis")
    r.eq(await pg.locator("#g-bens").count(), 0, "Gráficos sem os bens")
    r.check("em bens" not in txt(await pg.text_content(".kpis")), "o patrimônio do alto sem os bens")
    await r.open(pg, "#/relatorio", ".report")
    r.eq(await pg.locator(".rep-bens").count(), 0, "o relatório sem a seção Bens")
    await r.open(pg, f"#/i/{sal['id']}", "dialog.sheet h1")
    await pg.click('dialog.sheet [data-act="item-move"]')
    await pg.wait_for_selector("#mv-room")
    r.check("Bens" not in await pg.evaluate("[...document.querySelectorAll('#mv-room option')].map(o => o.textContent)"), "Mover sem Bens")
    await pg.click("dialog.modal [data-x]")
    st, _, out = r.app.request("POST", "api/rooms", {"kind": "bens"})
    r.eq(st, 409, "o servidor não cria a área Bens com eles desligados")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    await r.open(pg, "#/config/opcoes", "#p-tipos")
    await pg.click('label.switch:has([data-input="bens-on"])')
    await pg.locator(".toast", has_text="Bens ligados").wait_for(timeout=5000)
    await r.open(pg, "#/", ".tag")
    r.eq(await pg.locator("#home-bens .nm").count(), 3, "ligado de novo: os bens voltam, como estavam")
    await ctx.close()

    # -- 320 px, claro
    ctx, pg = await r.page(b, "estreito", "light", accent="coral")
    for h, w in (("#/bens", ".mscreen.bens"), ("#/", ".tag")):
        await r.open(pg, h, w)
        r.check(await pg.evaluate(OVERFLOW), f"320 px, {h}: nada passa da largura")
    await r.open(pg, "#/buscar", ".sfilters")
    await pg.evaluate("document.fonts.ready.then(() => 1)")
    r.eq(await pg.evaluate(CUT), [], "320 px: as seleções da busca, uma por linha, sem texto cortado")
    await r.shot(pg, "estreito", full_page=True)
    await ctx.close()
    await b.close()


main("bens", body)
