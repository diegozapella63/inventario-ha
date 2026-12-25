"""1.215.0, os outros pedidos do dono da mesma rodada (o Agora está no e2e_agora; o Outro, no teste de cada escolha de tempo):
- Configurações › Nota fiscal: «em telas grandes coloca ali embaixo os itens em 2 colunas»;
- Mais › Gostos: «faltou o botão editar para eu poider editar um produto amado ou odiado, colocar ao lado do exlcuir»;
- Buscar › Filtros: «filtro de comodo deve ficar em uma coluna só e categoria logo abaixo.»;
- «botões devem ocupar a largura inteira da tela.» (o Tipo do bem, o Tema e a Cor do app);
- cada janela que cria ou edita: «deixar o nome por primeiro», «os nomes principais de algo nunca podem ser retraidos», e as chaves
  soltas «em um retraivel Opções no final da tela».
A 390, 320, 1000 e 1280 px, no claro e no escuro. Casa, marcas e produtos inventados."""
import json
import os

from e2e_lib import OVERFLOW, SIZES, adicionar, helpers, main

SIZES.update(c390=(390, 844, True), t1000=(1000, 800, False))
TODOS = [(s, t) for s in ("c390", "estreito", "t1000", "pc") for t in ("dark", "light")]

# as caixas do que está à vista: [esquerda, alto, direita, baixo]
CAIXAS = """(s) => [...document.querySelectorAll(s)].filter((e) => e.getClientRects().length).map((e) => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom].map((v) => Math.round(v)); })"""
# a grade de botões g dentro do campo c: quantas linhas, quanto falta para as duas pontas do campo em cada linha, e o que ficou cortado
GRADE = """([g, c]) => { const gr = [...document.querySelectorAll(g)].find((e) => e.getClientRects().length), f = gr.closest(c).getBoundingClientRect(), cs = getComputedStyle(gr.closest(c));
  const esq = f.left + parseFloat(cs.paddingLeft) + parseFloat(cs.borderLeftWidth), dir = f.right - parseFloat(cs.paddingRight) - parseFloat(cs.borderRightWidth), linhas = new Map();
  for (const b of gr.children) { const r = b.getBoundingClientRect(); if (!r.width) continue; const k = Math.round(r.top); linhas.set(k, [Math.min(r.left, (linhas.get(k) || [1e9])[0]), Math.max(r.right, (linhas.get(k) || [0, 0])[1])]); }
  return { linhas: linhas.size, pontas: [...linhas.values()].flatMap(([a, b]) => [a - esq, dir - b]).map((v) => Math.round(Math.abs(v))), cortados: [...gr.children].filter((b) => b.scrollWidth > b.clientWidth + 1).map((b) => b.textContent.trim()) }; }"""
# a janela de cima: o nome dos campos à vista, na ordem, e onde está o cursor
JANELA = """() => { const d = [...document.querySelectorAll('dialog[open]')].at(-1), cs = [...d.querySelectorAll('.field')].filter((f) => f.getClientRects().length && !f.parentElement.closest('.field'));
  const nome = (f) => { const l = f.querySelector(':scope > .lbl, :scope > label, :scope > .lbl-h label'); return (l ? l.textContent : '?').trim().split('\\n')[0]; }, a = document.activeElement;
  const um = cs[0].querySelector('input:not([type=radio]):not([type=checkbox]), textarea');
  return { titulo: d.querySelector('.dlg-h h2').textContent.trim(), campos: cs.map(nome), dobra: cs[0].classList.contains('dobravel') || cs[0].classList.contains('shut'), visivel: !!um && um.getClientRects().length > 0,
    foco: a === um ? 'nome' : /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName) ? a.id || a.name : '', sobra: d.scrollWidth - d.clientWidth }; }"""

LONGO = "Fermento biológico seco instantâneo para massas doces e salgadas"
LEITE = "Leite condensado em lata da Fazenda Exemplo 395 g"


def txt(s):
    return " ".join((s or "").replace("\xa0", " ").split())


async def nota_em_colunas(r, b):
    """O Nunca controlar: duas colunas no cartão largo do computador, uma no celular e no estreito; o X sempre inteiro no fim."""
    for size, scheme in TODOS:
        tag = f"[{size} {scheme}] Nunca controlar"
        ctx, pg = await r.page(b, size, scheme)
        for lista in (["alface"], ["alface", "pão francês", LONGO, "070519", "7891000100103"]):
            r.api("PUT", "api/settings", {"nfce_ignorar": lista})
            await r.open(pg, "#/config/opcoes", "#p-nfce .nfce-ign-l > li")
            li, (lista_c,) = await pg.evaluate(CAIXAS, "#p-nfce .nfce-ign-l > li"), await pg.evaluate(CAIXAS, "#p-nfce .nfce-ign-l")
            if len(lista) == 1:
                r.eq((li[0][0], li[0][2]), (lista_c[0], lista_c[2]), f"{tag}: um só ocupa a largura toda")
                continue
            if size == "pc":
                r.check(li[0][1] == li[1][1] and li[1][0] - li[0][2] == 8 and abs((li[0][2] - li[0][0]) - (li[1][2] - li[1][0])) <= 1 and li[1][2] == lista_c[2],
                        f"{tag}: os dois primeiros lado a lado, iguais, com 8 px entre eles ({li[:2]})")
                r.check(li[2][1] == max(li[0][3], li[1][3]) + 8 and li[2][0] == li[0][0] and li[4][1] > li[2][1], f"{tag}: a leitura é por linha, e o ímpar fica na esquerda ({li})")
            else:
                r.check(all(x[0] == lista_c[0] and x[2] == lista_c[2] for x in li) and all(b_[1] - a[3] == 8 for a, b_ in zip(li, li[1:])), f"{tag}: um embaixo do outro, na largura toda ({li})")
            xs = await pg.evaluate("""() => [...document.querySelectorAll('#p-nfce .nfce-ign-l > li')].map((l) => { const r = l.getBoundingClientRect(), x = l.querySelector('button').getBoundingClientRect(), t = l.querySelector('.nfce-ign-t > span');
              return x.width >= 40 && x.right <= r.right && x.left >= t.getBoundingClientRect().right - 1 && t.scrollWidth <= t.clientWidth + 1 && t.getBoundingClientRect().bottom <= r.bottom; })""")
            r.check(all(xs), f"{tag}: o nome comprido quebra a linha, e o X fica inteiro no fim ({xs})")
            await pg.focus("#p-nfce .nfce-ign-l button >> nth=0")
            await pg.keyboard.press("Tab")
            r.eq(await pg.evaluate("document.activeElement.getAttribute('aria-label')"), "Tirar pão francês", f"{tag}: o Tab vai para o do lado (ou o de baixo), na ordem da leitura")
            r.check(await pg.evaluate(OVERFLOW), f"{tag}: sem rolagem para o lado")
            await pg.locator("#p-nfce").screenshot(path=r.shot_path(f"nota-{size}-{scheme}"))
        await ctx.close()
    r.api("PUT", "api/settings", {"nfce_ignorar": []})


async def gostos(r, b):
    """O lápis ao lado da lixeira nas três linhas (marca, produto e consumível), nas duas abas, e a janela que ele abre."""
    sab = r.api("POST", "api/items", {"room": "consumiveis", "name": "Sabonete Aurora", "cat": "c-higiene"})["item"]
    pil = r.api("POST", "api/items", {"room": "consumiveis", "name": "Pilhas Rex"})["item"]
    r.api("POST", f"api/items/{sab['id']}/gosto", {"gosto": "amei", "porque": "Rende muito"})
    r.api("POST", f"api/items/{pil['id']}/gosto", {"gosto": "odiei"})
    aurora = r.api("POST", "api/amados", {"tipo": "marca", "nome": "Aurora", "porque": "Cheiro suave"})["amado"]
    leite = r.api("POST", "api/amados", {"tipo": "produto", "nome": LEITE, "by": "EconomIA"})["amado"]
    r.api("POST", "api/odiados", {"tipo": "marca", "nome": "Rex", "porque": "Acabam rápido"})
    r.api("POST", "api/odiados", {"tipo": "produto", "nome": "Areia Mimi Fina"})
    for size, scheme in TODOS:
        ctx, pg = await r.page(b, size, scheme)
        await r.open(pg, "#/amados", ".mscreen.amados .od-li")
        for aba, dos, nomes in (("amei", "amados", ["Sabonete Aurora", "Aurora", LEITE]), ("odiei", "odiados", ["Pilhas Rex", "Rex", "Areia Mimi Fina"])):
            tag = f"[{size} {scheme}] {dos}"
            await pg.click(f"#am-{aba}")
            await pg.wait_for_selector(f'[data-act="amados-ver"][data-v="{aba}"][aria-selected="true"]')
            linhas = await pg.evaluate("""() => [...document.querySelectorAll('.mscreen.amados .od-li, .mscreen.amados .gosto-li')].map((l) => { const n = l.querySelector('.od-n, .nm'), c = (e) => e.getBoundingClientRect(), [a, z] = [...l.querySelectorAll('.iacts button')];
              const r = c(l), e = c(a), t = c(z), q = c(n); return { nome: n.textContent, rotulos: [a, z].map((x) => x.getAttribute('aria-label')), ordem: e.right <= t.left && Math.abs(e.top - t.top) <= 1, iguais: Math.round(e.width) === Math.round(t.width) && e.width >= 36 && e.height >= 36,
                dentro: t.right <= r.right + 1, nomeInteiro: n.scrollWidth <= n.clientWidth + 1 && n.scrollHeight <= n.clientHeight + 1 && q.width >= 90, tab: [a.tabIndex, z.tabIndex] }; })""")
            r.eq([x["nome"] for x in linhas], nomes, f"{tag}: o consumível, a marca e o produto")
            r.eq([x["rotulos"] for x in linhas], [[f"Editar {n}", f"Tirar {n} dos {dos}"] for n in nomes], f"{tag}: o lápis, e a lixeira ao lado, com o nome")
            r.check(all(x["ordem"] and x["iguais"] and x["dentro"] and x["nomeInteiro"] for x in linhas), f"{tag}: os dois botões inteiros e iguais, e o nome inteiro ({linhas})")
            r.check(all(x["tab"] == [0, -1] for x in linhas), f"{tag}: o Tab para no lápis, nunca na lixeira")
            r.check(await pg.evaluate(OVERFLOW), f"{tag}: sem rolagem para o lado")
            await r.shot(pg, f"gostos-{dos}-{size}-{scheme}", full_page=True)
        await ctx.close()

    # a janela do lápis: a mesma do Adicionar, já preenchida, com o Salvar; o mesmo registro
    ctx, pg = await r.page(b, "pc", "light")
    abas = lambda: pg.locator('[data-act="amados-ver"]').all_inner_texts()  # noqa: E731
    lapis = lambda i: pg.click(f'[data-act="odiado-editar"][data-id="{i}"]')  # noqa: E731
    toast = lambda t: pg.locator(".toast", has_text=t)  # noqa: E731

    async def fechou():
        await pg.wait_for_selector("dialog[open]", state="detached", timeout=6000)
    await r.open(pg, "#/amados", ".mscreen.amados .od-li")
    await pg.click("#am-amei")
    await lapis(aurora["id"])
    await pg.wait_for_function("() => document.activeElement && document.activeElement.id === 'od-nome'")
    r.eq([txt(await pg.inner_text("dialog[open] .dlg-h h2")), await pg.input_value("#od-nome"), await pg.input_value("#od-por"),
          await pg.evaluate("[...document.querySelectorAll('dialog[open] .seg button[aria-pressed=\"true\"]')].map((b) => b.textContent.trim())"),
          [txt(t) for t in await pg.locator("dialog[open] .dlg-f button").all_inner_texts()]],
         ["Editar gosto", "Aurora", "Cheiro suave", ["Amei", "Marca"], ["Salvar"]], "o lápis abre a janela preenchida, só com o Salvar, e o cursor no nome")
    await r.shot(pg, "gosto-janela")
    await pg.click("dialog[open] [data-ok]")
    await fechou()
    r.eq([o.get("at") for o in r.data()["amados"] if o["id"] == aurora["id"]], [aurora.get("at")], "sem mudar nada, o Salvar só fecha")
    await lapis(aurora["id"])
    await pg.fill("#od-nome", "Aurora Boreal")
    await pg.press("#od-nome", "Enter")
    await fechou()
    await toast("Marca salva").wait_for(timeout=5000)
    r.eq([(o["id"], o["nome"], o.get("por")) for o in r.data()["amados"] if o["tipo"] == "marca"], [(aurora["id"], "Aurora Boreal", "Cheiro suave")], "o mesmo registro, com o nome novo, sem outro em dobro")
    await toast("Marca salva").get_by_text("Desfazer").click()
    await pg.wait_for_function("() => [...document.querySelectorAll('.od-n')].some((e) => e.textContent === 'Aurora')")
    r.eq([o["nome"] for o in r.data()["amados"] if o["tipo"] == "marca"], ["Aurora"], "o Desfazer volta o nome de antes")
    # o Amei que vira Odiei passa para a outra aba, com o mesmo id e o «pelo EconomIA»
    await lapis(leite["id"])
    await pg.click('[data-od-gosto="odiados"]')
    r.eq([txt(await pg.inner_text("dialog[open] .dlg-h h2")), txt(await pg.inner_text("[data-od-help]"))], ["Editar gosto", "O EconomIA nunca sugere uma oferta com ela, e a IA também não."], "o título fica, e a frase do gosto muda")
    await pg.click("dialog[open] [data-ok]")
    await fechou()
    await toast(f"{LEITE}: odiado. O EconomIA não sugere mais.").wait_for(timeout=5000)
    await pg.wait_for_selector('[data-act="amados-ver"][data-v="odiei"][aria-selected="true"]')
    r.eq([[txt(t) for t in await abas()], [(o["id"], o["by"]) for o in r.data()["odiados"] if o["nome"] == LEITE], [o["nome"] for o in r.data()["amados"]]],
         [["Amados (2)", "Odiados (4)"], [(leite["id"], "EconomIA")], ["Aurora"]], "passa para os Odiados, na aba deles, o mesmo registro")
    await toast(LEITE).get_by_text("Desfazer").click()
    await pg.wait_for_selector('[data-act="amados-ver"][data-v="amei"][aria-selected="true"]')
    r.eq([txt(t) for t in await abas()], ["Amados (3)", "Odiados (3)"], "o Desfazer traz de volta")
    # um nome que já existe: a janela diz e continua aberta
    await lapis(leite["id"])
    await pg.click('[data-od-tipo="marca"]')
    await pg.fill("#od-nome", "aurora")
    await pg.click("dialog[open] [data-ok]")
    await pg.wait_for_selector("dialog[open] [data-err]:not([hidden])")
    r.eq(txt(await pg.inner_text("dialog[open] [data-err]")), "Aurora já está nos amados.", "um nome repetido: diz o que houve, e nada se perde")
    # fechar com mudança pergunta
    await pg.keyboard.press("Escape")
    await pg.wait_for_selector("dialog.sair[open]")
    r.eq(txt(await pg.inner_text("dialog.sair h2, dialog.sair b >> nth=0")), "Salvar as mudanças?", "sair com mudança: a pergunta")
    await pg.click('dialog.sair [data-r="descartar"]')
    await fechou()
    r.eq(sorted(o["nome"] for o in r.data()["amados"]), ["Aurora", LEITE], "sem salvar, nada mudou")
    # o lápis de um consumível abre a ficha dele, no Vocês gostaram?
    await pg.click(f'[data-act="gosto-editar"][data-id="{sab["id"]}"]')
    await pg.wait_for_selector("dialog.sheet .igosto")
    await pg.wait_for_timeout(700)
    r.check(await pg.evaluate("(() => { const p = document.querySelector('dialog.sheet .igosto').getBoundingClientRect(); return p.top >= 0 && p.top < innerHeight - 80; })()"), "o lápis do consumível abre a ficha no Vocês gostaram?")
    await ctx.close()


async def larguras(r, b):
    """O Cômodo na largura toda e a Categoria embaixo; o Tema e a Cor do app até a borda do cartão."""
    for size, scheme in TODOS:
        tag = f"[{size} {scheme}]"
        ctx, pg = await r.page(b, size, scheme)
        await r.open(pg, "#/itens", ".sbar")
        if not await pg.locator(".sfilters").is_visible():
            await pg.click(".sbar .filtros-h")
        com, cat = [await pg.evaluate(CAIXAS, f'.sfilters .sf-grupo:has([data-input="search-{k}"])') for k in ("room", "cat")]
        r.check(cat[0][1] >= com[0][3] and com[0][0] == cat[0][0] and com[0][2] == cat[0][2], f"{tag} Filtros: a Categoria embaixo do Cômodo, da mesma largura ({com}, {cat})")
        for k in ("room", "cat"):
            g = await pg.evaluate(GRADE, [f'.sfilters .sf-grupo:has([data-input="search-{k}"]) .sf-pick', ".sf-grupo"])
            r.check(max(g["pontas"][:2]) <= 1 and not g["cortados"], f"{tag} Filtros: os botões de ponta a ponta, sem nome cortado ({k}: {g})")
        r.check(await pg.evaluate(OVERFLOW), f"{tag} Filtros: sem rolagem para o lado")
        await r.shot(pg, f"filtros-{size}-{scheme}")
        await r.open(pg, "#/config/aparencia", ".seg.themes")
        for sel in (".seg.themes", "#p-accent .swatches"):
            g = await pg.evaluate(GRADE, [sel, ".panel"])
            r.check(max(g["pontas"]) <= 5 and not g["cortados"], f"{tag} {sel}: até a borda do cartão ({g})")
        await r.shot(pg, f"aparencia-{size}-{scheme}", full_page=True)
        await ctx.close()


async def janelas(r, b):
    """Cada janela que cria ou edita: o nome é o primeiro campo, sempre aberto (também ao editar); o cursor vai para ele no
    computador e para nenhum campo no celular; as chaves soltas ficam no Opções, o último campo."""
    carro = r.api("POST", "api/items", {"room": r.api("POST", "api/rooms", {"kind": "bens"})["room"]["id"], "name": "Carro do Beto", "cat": "veiculos", "value": 41000})["item"]
    det = r.api("POST", "api/items", {"room": "consumiveis", "name": "Detergente neutro", "dur": 30})["item"]
    with open(r.app.path("data", "apps_pc.json"), "w", encoding="utf-8") as f:
        json.dump({"apps": {"pc.editor": {"nome": "Editor Sol"}}}, f)
    r.api("PUT", "api/settings", {"news_pc": True, "bens": True})
    marca = r.data()["amados"][0]["id"]
    foto = os.path.join(helpers.FIXTURE, "photos", "sala-1.jpg")

    def toca(*sels):
        async def f(pg):
            for s in sels:
                await pg.locator(s).locator("visible=true").first.click()
                await pg.wait_for_timeout(150)
        return f

    async def catalogar(pg):
        await adicionar(pg, "catalog")
        await pg.wait_for_selector('[data-ct="upload"]')
        async with pg.expect_file_chooser() as fc:
            await pg.click('[data-ct="upload"]')
        await (await fc.value).set_files(foto)
        await pg.wait_for_selector(".cat-photo img")
        await pg.click('[data-ct="read"]')
        await pg.wait_for_selector(".found li", timeout=15000)

    async def mais(pg):
        """O Adicionar do que a tela mostra: o do alto no computador, o + da barra no celular."""
        topo = pg.locator('.top-actions .btn.nova, .top-actions [data-act="add-menu"], .top-actions [data-act="item-new"]').locator("visible=true")
        await (topo.first if await topo.count() else pg.locator(".tabbar .plus")).click()
    editar = toca('dialog.sheet [data-act="item-edit"].primary')
    async def identificar(pg):  # os campos chegam com a resposta da IA
        await toca('dialog.sheet [data-act="item-identificar"]')(pg)
        await pg.wait_for_selector("[data-id-form] .field", timeout=15000)
    LISTA = [  # a janela, a tela, os toques, o primeiro campo, o segundo (quando importa) e se o cursor vai para o nome no computador
        ("item novo", "#/c/escritorio", adicionar, "Nome", "Fotos", True), ("item", "#/i/sal-007", editar, "Nome", "Fotos", True),
        ("bem novo", "#/bens", mais, "Nome", "Fotos", True), ("bem", f"#/i/{carro['id']}", editar, "Nome", "Fotos", True),
        ("consumível novo", "#/consumiveis", mais, "Nome", "Fotos", True), ("consumível", f"#/i/{det['id']}", editar, "Nome", "Fotos", True),
        ("cômodo novo", "#/comodos", mais, "Nome", "", True), ("cômodo", "#/comodos", toca('[data-act="room-edit"][data-room="sala"]'), "Nome", "", True),
        ("categoria nova", "#/categorias", mais, "Nome", "", True), ("categoria", "#/categorias", toca('#p-cats .catrow[data-cat="livros"]'), "Nome", "", True),
        ("gosto novo", "#/amados", mais, "Nome", "Gosto", True), ("gosto", "#/amados", toca("#am-amei", f'[data-act="odiado-editar"][data-id="{marca}"]'), "Nome", "Gosto", True),
        ("substituir", f"#/i/{det['id']}", toca('dialog.sheet [data-act="item-substituir"]'), "Nome do novo", "", True),
        ("app novo", "#/pesquisas/novidades", toca('[data-act="pc-novo"]'), "Nome", "", True), ("app", "#/config/opcoes", toca('.pc-det [data-act="app-rename"]'), "Nome", "", True),
        ("identificar", "#/i/sal-002", identificar, None, "", False), ("catalogar", "#/c/quarto", catalogar, None, "", False),
    ]
    for size, scheme in (("c390", "dark"), ("estreito", "light"), ("t1000", "light"), ("pc", "dark")):
        celular = SIZES[size][2]
        ctx, pg = await r.page(b, size, scheme)
        for nome, hash_, abre, primeiro, segundo, cursor in LISTA:
            tag = f"[{size}] {nome}"
            await r.open(pg, hash_, *(["dialog.sheet h1"] if hash_.startswith("#/i/") else []))
            antes = await pg.locator("dialog[open]").count()
            await abre(pg)
            await pg.wait_for_function("(n) => document.querySelectorAll('dialog[open]').length > n && [...document.querySelectorAll('dialog[open]')].at(-1).querySelector('.field')", arg=antes, timeout=8000)
            await pg.wait_for_timeout(450)
            j = await pg.evaluate(JANELA)
            if primeiro:
                r.check(j["campos"][0] == primeiro and not j["dobra"] and j["visivel"], f"{tag}: o nome por primeiro, sempre aberto ({j})")
                r.check(j["campos"][1].startswith(segundo) if segundo else True, f"{tag}: o segundo é {segundo or 'o de sempre'} ({j['campos'][:3]})")
                r.eq(j["foco"], "nome" if cursor and not celular else "", f"{tag}: o cursor {'no nome' if cursor and not celular else 'em nenhum campo'}")
            else:
                r.eq([j["campos"][-1], j["campos"].count("Opções")], ["Opções", 1], f"{tag}: as chaves no Opções, o último campo ({j['campos']})")
                ult = 'dialog[open]:last-of-type .field[data-f="opcoes"]'
                soltas = await pg.evaluate("""() => { const d = [...document.querySelectorAll('dialog[open]')].at(-1); return [...d.querySelectorAll('.dlg-b .switch')].filter((s) => !s.closest('.field')).length; }""")
                r.eq(soltas, 0, f"{tag}: nenhuma chave solta")
                await pg.locator(ult).last.scroll_into_view_if_needed()
                await r.shot(pg, f"janela-{nome}-{size}")
                await pg.locator(f"{ult} > .lbl").last.click()
                await pg.wait_for_timeout(150)
                r.eq(await pg.locator(f"{ult} .switch").last.is_visible(), False, f"{tag}: o Opções fecha")
                await pg.locator(f"{ult} > .lbl").last.click()  # aberto de novo: o aparelho lembra, e a outra janela também o tem
            r.eq(j["sobra"], 0, f"{tag}: nada passa da largura")
            if nome == "bem novo":
                g = await pg.evaluate(GRADE, ["dialog[open] .seg.tipo", ".field"])
                r.check(max(g["pontas"]) <= 1 and not g["cortados"], f"{tag}: os botões do Tipo ocupam a largura toda ({g})")
                await r.shot(pg, f"bem-novo-{size}")
            if nome == "item novo" and not celular:
                await pg.keyboard.press("Tab")
                r.check(await pg.evaluate("document.activeElement.closest('.field') && /^Fotos/.test(document.activeElement.closest('.field').textContent.trim())"), f"{tag}: o Tab sai do nome para as fotos, na ordem da tela")
        await ctx.close()


async def body(r, p):
    r.start(search=False)
    r.api("PUT", "api/settings", {"consumiveis": True})
    r.api("POST", "api/rooms", {"kind": "consumiveis"})
    b = await r.browser(p)
    await nota_em_colunas(r, b)
    await gostos(r, b)
    await larguras(r, b)
    await janelas(r, b)
    await b.close()


main("pedidos_1215", body)
