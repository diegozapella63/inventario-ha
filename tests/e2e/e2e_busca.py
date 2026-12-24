"""Buscar, além do básico (e2e_inicio_busca): ordem por nome, valor, recentes e código; código e categoria na busca; zonas
ligadas e desligadas; todos de uma vez, com muitos itens (acima de 300, conforme rola, sem botão); o X que limpa; Voltar mantém
a busca; cômodo e categoria pelo endereço."""
from e2e_lib import OVERFLOW, main

NAMES = "[...document.querySelectorAll('#view .irow .nm')].map(e => e.textContent)"
VALS = "[...document.querySelectorAll('#view .irow .val')].map(e => +e.textContent.replace(/[^0-9,]/g, '').replace(',', '.'))"
CODES = "[...document.querySelectorAll('#view .irow .mt')].map(e => e.textContent.trim())"


def hash_(pg):
    return "#" + pg.url.split("#", 1)[1] if "#" in pg.url else "#/"


ORD = """(document.querySelector('[data-act="busca-ordem"][aria-pressed="true"]') || {dataset: {}}).dataset.v"""


async def order(pg, k):
    # 1.207.0: a ordem é o Ordenar por, embaixo do Agrupar por (fora dos Filtros)
    await pg.click(f'[data-act="busca-ordem"][data-v="{k}"]')
    await pg.wait_for_timeout(250)


async def query(pg, q):
    await pg.fill('[data-input="search-q"]', q)
    await pg.wait_for_timeout(350)


async def rows(pg):
    return await pg.locator("#view .irow").count()


RESTO = "document.querySelectorAll('#results [data-resto]').length"
IDS = "[...document.querySelectorAll('#results .irow')].map((e) => e.dataset.id || e.getAttribute('href') || e.querySelector('[data-id], a[href]')?.getAttribute('href'))"


async def ate_o_fim(pg):
    """Rola uma tela por vez até o fim da lista. Diz quantas vezes a lista acabou no meio da tela, com linhas ainda por vir."""
    furos = 0
    for _ in range(400):
        pos = await pg.evaluate("""() => new Promise((ok) => { scrollBy(0, innerHeight); requestAnimationFrame(() => requestAnimationFrame(() => {
          const ul = document.querySelector('#results [data-resto]'); ok([scrollY + innerHeight >= document.body.scrollHeight - 2, !!ul, !!ul && ul.getBoundingClientRect().bottom < innerHeight]); })); })""")
        furos += pos[2]
        if pos[0] and not pos[1]:
            return furos
    return -1


async def muitos(r, b, size):
    """1.216.0: com 900 itens, as primeiras linhas na hora e o resto conforme rola (com 3 mil, cada letra travava um celular simples)."""
    comodos = [{"id": f"q{i}", "name": f"Cômodo {i}", "code": f"Q{i:02d}", "photos": []} for i in range(9)]
    its = [{"id": f"x-{i:04d}", "room": f"q{i % 9}", "seq": i + 1, "name": f"Objeto {i:04d}" + (" azul" if i % 3 == 0 else ""), "details": "", "cat": "outros", "qty": "1", "value": 1000 - i, "zone": "",
            "photos": [], "createdAt": "2026-05-10T10:00:00-03:00", "updatedAt": "2026-05-10T10:00:00-03:00"} for i in range(900)]
    r.app.stop()  # o de antes: cada largura sobe outro app
    r.start(seed=False, search=False)
    r.api("POST", "api/import", {"data": {"rooms": comodos, "items": its}})
    ctx, pg = await r.page(b, size, "dark")
    await r.open(pg, "#/buscar", ".ssum")
    await pg.wait_for_timeout(200)
    n = await rows(pg)
    r.check(60 <= n < 300 and (await pg.text_content(".ssum .ssum-n")).strip().startswith("900 itens"), f"{size}: 900 itens: a contagem de todos, e só as primeiras linhas na hora ({n})")
    await query(pg, "objeto")
    n = await rows(pg)
    r.check(60 <= n < 300, f"{size}: cada letra da busca desenha só as primeiras linhas ({n})")
    r.eq(await ate_o_fim(pg), 0, f"{size}: rolando, a lista nunca acaba antes de a próxima leva chegar")
    ids = await pg.evaluate(IDS)
    r.eq([len(ids), len(set(ids)), await pg.locator('[data-act="more-results"]').count()], [900, 900, 0], f"{size}: no fim, os 900, cada um uma vez, sem botão nenhum")
    r.eq((await pg.evaluate(NAMES))[-1], "Objeto 0899", f"{size}: na ordem de sempre")
    # marcar lá embaixo: a tela fica no lugar
    await pg.locator('[data-act="sel-start"]').evaluate("(e) => e.click()")
    await pg.wait_for_timeout(200)
    alvo = pg.locator("#results .irow", has_text="Objeto 0700")
    await alvo.scroll_into_view_if_needed()
    await pg.wait_for_timeout(200)
    antes = await pg.evaluate("scrollY")
    await alvo.click()
    await pg.wait_for_timeout(250)
    r.check(abs(await pg.evaluate("scrollY") - antes) < 3 and await alvo.is_visible() and (await pg.inner_text(".ssum .sel-n")).strip() == "1 selecionado",
            f"{size}: marcar um item lá embaixo deixa a tela no lugar ({antes} e {await pg.evaluate('scrollY')})")
    await pg.locator('[data-act="sel-all"]').evaluate("(e) => e.click()")
    await pg.wait_for_timeout(250)
    r.eq((await pg.inner_text(".ssum .sel-n")).strip(), "900 selecionados", f"{size}: o Todos marca os que ainda não estão na tela")
    await pg.locator('[data-act="sel-end"]').evaluate("(e) => e.click()")
    await pg.wait_for_timeout(300)
    # abrir um item lá embaixo e voltar
    await alvo.scroll_into_view_if_needed()
    await pg.wait_for_timeout(200)
    antes = await pg.evaluate("scrollY")
    await pg.evaluate("location.hash = document.querySelector('#view a[href^=\"#/comodo\"], .side-rooms a')?.getAttribute('href') || '#/graficos'")
    await pg.wait_for_timeout(500)
    await pg.go_back()
    await pg.wait_for_selector("#results .irow")
    await pg.wait_for_timeout(500)
    r.check(abs(await pg.evaluate("scrollY") - antes) < 150 and await rows(pg) > 300, f"{size}: o Voltar acha o lugar de antes ({antes} e {await pg.evaluate('scrollY')})")
    # em grupos: um grupo fechado ganha as linhas ao abrir
    await pg.evaluate("scrollTo(0, 0)")
    await query(pg, "")
    await pg.click('[data-act="busca-agrupar"][data-v="comodo"]')
    await pg.wait_for_timeout(250)
    await pg.locator("#results .zone-h").first.click()
    await pg.wait_for_timeout(250)
    await pg.reload(); await pg.wait_for_selector("#results .zone")
    await pg.wait_for_timeout(250)
    prim = pg.locator("#results .zone").first
    r.eq([await prim.locator(".irow").count(), await prim.locator(".zone-h").get_attribute("aria-expanded")], [0, "false"], f"{size}: grupo fechado, sem linhas desenhadas")
    await prim.locator(".zone-h").click()
    r.check(await prim.locator(".irow").count() >= 40, f"{size}: ao abrir, as linhas chegam na hora ({await prim.locator('.irow').count()})")
    r.eq(await ate_o_fim(pg), 0, f"{size}: em grupos, rolando, nada falta")
    ids = await pg.evaluate(IDS)
    r.eq([len(ids), len(set(ids))], [900, 900], f"{size}: em grupos, os 900")
    await ctx.close()


async def body(r, p):
    r.start(search=False)
    items = r.data()["items"]
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "dark", accent="lilas")

    # -- ordens
    await r.open(pg, "#/buscar", ".ssum")
    # 1.80.0: o título dos filtros se chama Filtros, como nos outros apps; fecha e abre num toque, e o aparelho lembra
    fh = pg.locator(".sbar .filtros-h")
    r.eq([(await fh.inner_text()).strip(), await fh.get_attribute("aria-expanded"), await fh.locator("svg").count()], ["Filtros", "true", 2], "Buscar: o título Filtros, com o ícone e a seta, aberto")
    r.check(await pg.locator(".sfilters select").first.is_visible(), "aberto: os filtros à mostra")
    await fh.click()
    r.eq([await fh.get_attribute("aria-expanded"), await pg.locator(".sfilters").is_visible()], ["false", False], "um toque fecha os filtros")
    r.check(" ".join((await fh.inner_text()).split()).startswith("Filtros · "), f"fechado, sem nada escolhido, diz o que vale ({(await fh.inner_text())!r})")
    await pg.reload(); await pg.wait_for_selector(".ssum")
    r.eq([await pg.locator(".sbar .filtros-h").get_attribute("aria-expanded"), await pg.locator(".sfilters").is_visible()], ["false", False], "o aparelho lembra fechado")
    await pg.locator(".sbar .filtros-h").click()
    r.eq([await pg.locator(".sbar .filtros-h").get_attribute("aria-expanded"), await pg.locator(".sfilters").is_visible()], ["true", True], "outro toque abre")
    # 1.110.0 (PADROES.md): fechado, o que está escolhido ao lado do nome
    sala = await pg.evaluate("document.querySelector('[data-input=\"search-room\"] option:nth-child(2)').value")
    await pg.select_option('[data-input="search-room"]', sala); await pg.wait_for_timeout(300)
    nome_sala = await pg.evaluate(f"(document.querySelector('[data-input=\"search-room\"] option[value=\"{sala}\"]') || {{}}).textContent")
    await pg.locator(".sbar .filtros-h").click()
    val = " ".join((await pg.locator(".sbar .filtros-h").inner_text()).split())
    r.check(val.startswith("Filtros · ") and val.endswith(nome_sala), f"fechado, o escolhido ao lado ({val})")
    await pg.locator(".sbar .filtros-h").click()
    await pg.select_option('[data-input="search-room"]', ""); await pg.wait_for_timeout(300)
    r.eq(await pg.evaluate(ORD), "val", "sem busca, a ordem começa por Maior valor")
    # 1.207.0 (o dono, com o print do Buscar › Filtros: "ordem não deve estar dentro do cômodo, do filtros, deve estar abaixo do
    # agrupar por com uma nova sessão retrátil chamado Ordenar por"): nada da Ordem nos Filtros; o Ordenar por logo depois do
    # Agrupar por, no mesmo cartão e feito como ele (o título com o ícone e a seta, as escolhas com os ícones, do mesmo tamanho)
    filtros = await pg.evaluate("[...document.querySelectorAll('.sfilters .sf-t')].map(t => t.textContent.trim())")
    r.check(filtros and "Ordem" not in filtros, f"os Filtros sem a Ordem ({filtros})")
    r.eq(await pg.locator(".sfilters [data-act=busca-ordem], .sfilters [data-input=search-ord]").count(), 0, "nenhum botão da ordem dentro dos Filtros")
    alto = await pg.evaluate("""() => { const a = document.querySelector('.sbar .alto-lista'), g = a.querySelector('.agrupar:not(.ordenar)'), o = a.querySelector('.agrupar.ordenar');
      const l = o.querySelector('.agrupar-l'), gl = g.querySelector('.agrupar-l'), bs = [...o.querySelectorAll('[data-act=busca-ordem]')];
      return { depois: g.nextElementSibling === o, titulo: l.querySelector('span').textContent, ic: l.querySelector('use').getAttribute('href'), seta: !!l.querySelector('.seta'),
        mesmoTitulo: getComputedStyle(l).fontSize === getComputedStyle(gl).fontSize && getComputedStyle(l).minHeight === getComputedStyle(gl).minHeight,
        nomes: bs.map(b => b.textContent.trim()), ics: bs.map(b => b.querySelector('use').getAttribute('href')),
        alturas: [...new Set(bs.map(b => Math.round(b.getBoundingClientRect().height)))].length, larguras: [...new Set(bs.map(b => Math.round(b.getBoundingClientRect().width)))].length,
        dentro: bs.every(b => b.getBoundingClientRect().right <= a.getBoundingClientRect().right + 1) }; }""")
    r.eq(alto, {"depois": True, "titulo": "Ordenar por", "ic": "#i-sort", "seta": True, "mesmoTitulo": True,
                "nomes": ["Mais relevantes", "Maior valor", "Menor valor", "Nome, de A a Z", "Mais recentes", "Código"],
                "ics": ["#i-star", "#i-down", "#i-up", "#i-sort", "#i-clock", "#i-tag"], "alturas": 1, "larguras": 1, "dentro": True},
         "o Ordenar por logo depois do Agrupar por, como ele, com as escolhas e os ícones de antes")
    r.check(await pg.evaluate(OVERFLOW), "o Ordenar por não passa da largura")
    await order(pg, "az")
    names = await pg.evaluate(NAMES)
    r.check(names == await pg.evaluate("(n) => [...n].sort((a, b) => a.localeCompare(b, 'pt-BR'))", names) and len(names) == 38,
            f"Nome, de A a Z (com acentos no lugar certo) ({names[:3]})")
    await order(pg, "valasc")
    vals = await pg.evaluate(VALS)
    r.check(vals == sorted(vals) and vals[0] == min(i["value"] for i in items), f"Menor valor primeiro ({vals[:4]})")
    await order(pg, "new")
    want = [i["name"] for i in sorted(items, key=lambda i: i["createdAt"], reverse=True)][:8]
    r.eq((await pg.evaluate(NAMES))[:8], want, "Mais recentes: pela data do cadastro")
    await order(pg, "code")
    codes = await pg.evaluate(CODES)
    r.check(codes[:2] == ["SAL-001", "SAL-002"] and codes[-1] == "VAR-003" and codes.index("COZ-001") == 12, f"Código: pela ordem dos cômodos e o número ({codes[11:14]})")
    r.check("ord=code" in hash_(pg), "a ordem fica no endereço")
    await r.open(pg, "#/buscar?ord=az", ".ssum")
    r.eq(await pg.evaluate(ORD), "az", "a ordem vem do endereço")
    # 1.207.0: o Ordenar por fecha pelo título, com a escolhida ao lado; o aparelho lembra; aberto de novo, as escolhas voltam
    await pg.click(".ordenar > .agrupar-l")
    await pg.wait_for_selector(".agrupar.ordenar.fechado")
    r.eq(await pg.evaluate("(l => [l.getAttribute('aria-expanded'), l.textContent.replace(/\\s+/g, ' ').trim()])(document.querySelector('.ordenar > .agrupar-l'))"),
         ["false", "Ordenar por· Nome, de A a Z"], "fechado, o Ordenar por diz a escolhida")
    r.eq(await pg.locator(".ordenar .agrupar-seg:visible").count(), 0, "fechado, sem as escolhas")
    await r.open(pg, "#/buscar?ord=valasc", ".ssum")
    r.eq((await pg.text_content(".ordenar .agrupar-val")).strip(), "· Menor valor", "o aparelho lembra fechado, com a escolhida do endereço")
    await pg.click(".ordenar > .agrupar-l")
    await pg.wait_for_selector(".agrupar.ordenar:not(.fechado) [data-act=busca-ordem]")
    r.eq(await pg.evaluate(ORD), "valasc", "aberto, a escolhida marcada")
    await r.open(pg, "#/buscar?ord=az", ".ssum")

    # -- busca por texto: relevância, código, categoria
    await r.open(pg, "#/buscar", ".ssum")
    await query(pg, "madeira")
    names = await pg.evaluate(NAMES)
    r.check(names[0] == "Estante de madeira com três prateleiras" and names[-1] in ("Sofá de 3 lugares cinza-azulado", "Mesa de jantar com 4 cadeiras"),
            f"com texto, por relevância: madeira no nome vem antes de madeira só nos detalhes, mesmo valendo menos ({names[0]}, {names[-1]})")
    ord_shown = await pg.evaluate(ORD)
    r.eq(ord_shown, "rel", "o Ordenar por diz Mais relevantes, como a lista")
    await r.shot(pg, "relevancia")
    await query(pg, "coz-004")
    r.eq(await pg.evaluate(NAMES), ["Geladeira frost free inox"], "acha pelo código do item")
    await query(pg, "eletronicos")
    r.eq(await rows(pg), sum(1 for i in items if i["cat"] == "eletronicos"), "acha pelo nome da categoria, sem acento")
    await query(pg, "lavanderia")
    r.eq(await rows(pg), sum(1 for i in items if i["room"] == "lavanderia"), "acha pelo nome do cômodo")

    # -- o X limpa
    r.check(await pg.is_visible(".sbar .busca-x"), "com texto, o X de limpar aparece")
    await pg.click(".sbar .busca-x")
    await pg.wait_for_timeout(250)
    r.check(await pg.input_value('[data-input="search-q"]') == "" and await pg.evaluate("document.activeElement.dataset.input") == "search-q"
            and await rows(pg) == 38 and "q=" not in hash_(pg) and await pg.is_hidden(".sbar .busca-x"),
            "o X apaga o texto, deixa o cursor na busca, volta tudo, tira do endereço e some")

    # -- zonas: desligadas, a zona não entra na busca; ligadas, entra e aparece na linha
    await query(pg, "bancada")
    r.check(await pg.locator("#results > .busca-nada").count() == 1 and "Procurar por nome, marca ou detalhe" == await pg.get_attribute('[data-input="search-q"]', "aria-label"),
            "zonas desligadas: Bancada (só zona) não acha nada")
    r.api("PUT", "api/settings", {"zones": True})
    await r.open(pg, "#/buscar?q=bancada", ".ssum")
    r.eq(await pg.get_attribute('[data-input="search-q"]', "aria-label"), "Procurar por nome, marca, detalhe ou zona", "zonas ligadas: a busca diz que acha pela zona")
    # 1.137.0 (o PADROES.md, «Toda busca igual»): dentro, só «Procurar», e o fundo cinza dos campos de busca
    r.eq(await pg.get_attribute('[data-input="search-q"]', "placeholder"), "Procurar", "1.137.0: só Procurar dentro")
    fundo = await pg.evaluate("[getComputedStyle(document.querySelector('[data-input=\"search-q\"]')).backgroundColor, getComputedStyle(document.querySelector('.panel, .card, .sec') || document.body).backgroundColor]")
    r.check(fundo[0] != "rgb(255, 255, 255)", f"1.137.0: a busca no cinza dos campos ({fundo})")
    r.eq(sorted(await pg.evaluate(NAMES)), ["Cafeteira espresso", "Chaleira elétrica de inox", "Fruteira de madeira"], "zonas ligadas: Bancada acha os itens da bancada")
    z = await pg.evaluate("[...document.querySelectorAll('#view .irow .z')].map(e => [e.textContent, e.querySelector('mark') && e.querySelector('mark').textContent])")
    r.check(z and all(x == ["Cozinha, Bancada", "Bancada"] for x in z), f"a linha mostra cômodo e zona, com a zona destacada ({z[:1]})")
    await r.shot(pg, "zonas")
    r.api("PUT", "api/settings", {"zones": False})

    # -- Voltar mantém a busca
    await r.open(pg, "#/buscar", ".ssum")
    await query(pg, "geladeira")
    await pg.select_option('[data-input="search-room"]', "cozinha")
    await pg.wait_for_timeout(250)
    await pg.locator("#view .irow").first.click()
    await pg.wait_for_selector("dialog.sheet h1")
    await pg.go_back()
    await pg.wait_for_selector("dialog.sheet", state="detached", timeout=4000)
    r.check(await pg.input_value('[data-input="search-q"]') == "geladeira" and await pg.input_value('[data-input="search-room"]') == "cozinha" and await rows(pg) == 1,
            "abrir um resultado e Voltar: a busca e o filtro continuam")
    await pg.click('.tabbar [data-tab="home"]')
    await pg.wait_for_selector(".tag")
    await pg.go_back()
    await pg.wait_for_selector(".ssum", timeout=4000)
    await pg.wait_for_timeout(250)
    r.check(await pg.input_value('[data-input="search-q"]') == "geladeira" and await pg.input_value('[data-input="search-room"]') == "cozinha",
            "ir para o Início e Voltar: a busca volta com o filtro")

    # -- cômodo e categoria pelo endereço
    await r.open(pg, "#/buscar?room=quarto&cat=moveis", ".ssum")
    want = [i for i in items if i["room"] == "quarto" and i["cat"] == "moveis"]
    r.check(await pg.input_value('[data-input="search-room"]') == "quarto" and await pg.input_value('[data-input="search-cat"]') == "moveis" and await rows(pg) == len(want),
            f"room=quarto&cat=moveis no endereço: os dois filtros aplicados ({len(want)} itens)")
    soma = (await pg.text_content(".ssum b")).replace("\xa0", " ")
    r.eq(soma, "R$ " + f"{sum(i['value'] for i in want):,}".replace(",", "."), "o resumo soma só o que aparece")
    await r.open(pg, "#/buscar?room=lavanderia&cat=livros", "#view .empty")
    await pg.click('[data-act="search-reset"]')
    await pg.wait_for_timeout(300)
    r.check(await rows(pg) == 38 and "room=" not in hash_(pg) and await pg.input_value('[data-input="search-cat"]') == "",
            "sem resultado com filtros: Limpar filtros volta tudo")
    await r.open(pg, "#/buscar?room=nao-existe", ".sbar")
    shown = await pg.input_value('[data-input="search-room"]')
    r.check(shown == "" and await rows(pg) == 38, f"cômodo que não existe no endereço: mostra todos, como diz a seleção ({await rows(pg)})")
    await r.shot(pg, "comodo-inexistente")
    # categoria pelos Gráficos
    await r.open(pg, "#/graficos", ".kpis")
    await pg.click("#g-valor > h2")  # 1.182.0: as categorias em «Onde está o valor», fechado de início
    await pg.click('#g-cats .hbar[href*="cat=eletronicos"]')
    await pg.wait_for_selector(".ssum")
    await pg.wait_for_timeout(250)
    r.check(await pg.input_value('[data-input="search-cat"]') == "eletronicos" and await pg.evaluate(ORD) == "val",
            "uma categoria nos Gráficos abre a busca dela, por valor")

    # -- muitos itens: tudo de uma vez (1.109.0, o dono: "ódio mortal pelo mostrar mais 120… buscar tudo por padrão")
    for start in (0, 60, 120):
        r.api("POST", "api/items/batch", {"items": [{"name": f"Pote organizador {k + 1:03d}", "room": "lavanderia", "cat": "utilidades", "value": 10}
                                                    for k in range(start, min(start + 60, 130))]})
    await r.open(pg, "#/buscar", ".ssum")
    r.check((await pg.text_content(".ssum .ssum-n")).strip().startswith("168 itens") and await rows(pg) == 168, "168 itens: todos na tela")
    r.eq(await pg.locator('[data-act="more-results"]').count(), 0, "sem o Mostrar mais")
    await query(pg, "pote")
    r.check(await rows(pg) == 130, "uma busca: todos os que batem")
    # a contagem e a soma à esquerda, o Selecionar à direita (PADROES.md)
    pos = await pg.evaluate("(() => { const c = document.querySelector('.ssum').getBoundingClientRect(), n = document.querySelector('.ssum .ssum-n').getBoundingClientRect(), s = document.querySelector('.ssum .sel-go').getBoundingClientRect(); return [Math.round(n.left - c.left), Math.round(c.right - s.right)]; })()")
    r.check(pos[0] <= 4 and pos[1] <= 4, f"a contagem à esquerda e o Selecionar à direita ({pos})")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    await r.shot(pg, "mostrar-mais")
    await ctx.close()
    for size in ("cel", "pc"):
        await muitos(r, b, size)
    await b.close()


main("busca", body)
