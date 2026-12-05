"""1.138.0, os padrões da família (PADROES.md) e os pedidos do dono no InventarIA:

- o contorno do foco só com o teclado (o dono: "percebi que o foco em vários campos fica muito estranho"): depois de um
  clique, nem o foco que o app põe de volta mostra o contorno; com o Tab, o contorno de 2 px na cor do app;
- passar o mouse não pinta nada (o dono: "olha a borda quando passo com mouse"): as linhas do Mais, os botões e os campos;
- no cômodo (o dono: "agrupar por coloca abaixo do filtrar neste comodo"; "criar opção abrir e fechar tudo nesta tela";
  "adicionar e catalogar sempre deve ficar no topo"): a busca e o Abrir tudo, o Agrupar por e as fotos, nesta ordem; o
  Adicionar item e o Catalogar só no alto, o Catalogar na cor do app;
- a janela do item sem o Conversar (o dono: "tirar a opção de conversa lá de cima");
- no Catalogar itens com IA, a Zona embaixo do Cômodo e fechando pelo título;
- no Agora, o Abrir tudo e o Fechar tudo dos cartões (o dono: "opção para abrir e retrair tudo aqui")."""
from e2e_lib import OVERFLOW, main

ATIVO = """(() => { let a = document.activeElement; while (a && a.shadowRoot && a.shadowRoot.activeElement) a = a.shadowRoot.activeElement;
  if (!a || a === document.body) return null; const s = getComputedStyle(a);
  return { el: a.tagName + '.' + a.className + ' ' + (a.getAttribute('data-v') || ''), estilo: s.outlineStyle, largura: s.outlineWidth, cor: s.outlineColor, foco: document.documentElement.dataset.foco || '' }; })()"""
COR_APP = "getComputedStyle(document.documentElement).getPropertyValue('--a-text').trim()"
PINTA = """(sel) => { const e = document.querySelector(sel); if (!e) return null; const s = getComputedStyle(e);
  return [s.backgroundColor, s.borderTopColor, s.outlineStyle, s.boxShadow, s.filter, s.color].join(' | '); }"""
ORDEM = """(() => { const v = document.querySelector('#view'); const at = (sel) => { const e = v.querySelector(sel); return e ? [...v.querySelectorAll('*')].indexOf(e) : -1; };
  return [at('[data-input="room-filter"]'), at('.alto-lista .agrupar'), at('.strip'), at('#zones')]; })()"""


def rgb(hexa):
    h = hexa.lstrip("#")
    return "rgb(%d, %d, %d)" % (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


async def body(r, p):
    r.start(search=False)
    r.api("PUT", "api/settings", {"zones": True})
    b = await r.browser(p)
    ctx, pg = await r.page(b, "pc", "light", accent="azul")

    # -- o foco: o clique não mostra o contorno, nem o foco que o app põe de volta; o Tab mostra
    await r.open(pg, "#/c/sala", ".rhead")
    await pg.click('.agrupar-seg button[data-v="cat"]')
    await pg.wait_for_timeout(200)
    await pg.click('.agrupar-seg button[data-v="cat"]')
    await pg.evaluate("document.querySelector('.agrupar-seg button[data-v=\"cat\"]').focus()")  # como o app faz depois de desenhar
    a = await pg.evaluate(ATIVO)
    r.eq([a["estilo"], a["foco"]], ["none", "ponteiro"], "depois do clique, o foco posto de volta não mostra o contorno")
    if await pg.locator('[data-input="room-filter"]').count():
        await pg.click('[data-input="room-filter"]')
    a = await pg.evaluate(ATIVO)
    r.check(a is None or a["estilo"] == "none", "o campo de texto clicado sem o contorno (fica a borda)")
    await pg.keyboard.press("Tab")
    await pg.wait_for_timeout(500)  # o botão anima o contorno
    a = await pg.evaluate(ATIVO)
    cor = rgb(await pg.evaluate(COR_APP))
    r.eq([a["estilo"], a["largura"], a["cor"], a["foco"]], ["solid", "2px", cor, "teclado"], "com o Tab, o contorno de 2 px na cor do app (" + a["el"] + ")")
    await pg.mouse.click(5, 5)

    # -- passar o mouse não pinta nada
    await r.open(pg, "#/mais", ".menu-list")
    antes = await pg.evaluate(PINTA, ".menu-list li:not(.na-lateral) .menu-row")
    await pg.hover(".menu-list li:not(.na-lateral) .menu-row")
    r.eq(await pg.evaluate(PINTA, ".menu-list li:not(.na-lateral) .menu-row"), antes, "a linha do Mais não muda ao passar o mouse")
    await r.open(pg, "#/", ".tag")
    for sel in ('.top-actions [data-act="item-new"]', '.top-actions [data-act="catalog"]', ".chat-top", ".homesearch .input"):
        antes = await pg.evaluate(PINTA, sel)
        await pg.hover(sel)
        await pg.wait_for_timeout(200)
        r.eq(await pg.evaluate(PINTA, sel), antes, f"{sel}: nada muda ao passar o mouse")
    await pg.mouse.move(5, 5)

    # -- o Catalogar do alto na cor do app, como o Conversar
    cat = await pg.evaluate("(() => { const c = getComputedStyle(document.querySelector('.top-actions [data-act=\"catalog\"]')), t = getComputedStyle(document.querySelector('.chat-top')); return [c.backgroundColor === t.backgroundColor, c.color === t.color, c.borderTopColor]; })()")
    r.eq(cat, [True, True, "rgba(0, 0, 0, 0)"], "o Catalogar com o fundo e o texto do Conversar, sem contorno")

    # -- o Agora: o Abrir tudo e o Fechar tudo dos cartões
    dt = pg.locator(".home-busca .dobrar-tudo")  # 1.148.0: ao lado do Procurar
    r.check(await dt.is_visible(), "no Agora, o Fechar tudo dos cartões, ao lado do Procurar")
    r.eq((await dt.inner_text()).strip(), "Fechar tudo", "com algum aberto, Fechar tudo")
    await dt.click()
    await pg.wait_for_timeout(200)
    r.eq(await pg.evaluate("[...new Set([...document.querySelectorAll('#view section.sec[id] > .sec-h h2')].map(h => h.getAttribute('aria-expanded')))]"), ["false"], "todos os cartões fechados")
    r.eq((await dt.inner_text()).strip(), "Abrir tudo", "com todos fechados, Abrir tudo")
    await r.shot(pg, "agora-fechado")
    await dt.click()

    # -- o cômodo: a busca e o Abrir tudo, o Agrupar por, as fotos e os grupos
    await r.open(pg, "#/c/sala", ".rhead")
    o = await pg.evaluate(ORDEM)
    # 1.142.0: o Abrir tudo e o Fechar tudo foram para a linha da contagem, ao lado do Selecionar; a busca só com mais de 6
    o = [x for x in o[:1] if x != -1] + o[1:]
    r.check(-1 not in o and o == sorted(o), f"a busca, o Agrupar por, as fotos e os grupos, nesta ordem ({o})")
    # 1.148.0: com a busca (mais de 6 itens), o Fechar tudo ao lado dela; sem ela, logo antes do Selecionar
    if await pg.locator('[data-input="room-filter"]').count():
        r.eq(await pg.locator(".filterbar.busca-linha .dobrar-tudo").count(), 1, "o Fechar tudo ao lado do Procurar")
    else:
        r.eq(await pg.locator("#zones .ssum .dobrar-tudo + .sel-go").count(), 1, "o Fechar tudo logo antes do Selecionar")
    r.eq(await pg.locator(".rhead .btn").count(), 0, "embaixo do nome, nenhum botão (o Editar cômodo é o lápis da lista de Cômodos)")
    r.eq([await pg.get_attribute('.top-actions [data-act="item-new"]', "data-room"), await pg.get_attribute('.top-actions [data-act="catalog"]', "data-room")], ["sala", "sala"], "no alto, o Adicionar item e o Catalogar com o cômodo")
    dt = pg.locator("#view .dobrar-tudo")
    if await pg.locator("#view section.zone > .zone-h").count():
        r.check(await dt.is_visible(), "o Abrir tudo e o Fechar tudo dos grupos")
        await dt.click()
        await pg.wait_for_timeout(200)
        r.eq(await pg.evaluate("[...new Set([...document.querySelectorAll('#zones section.zone > .zone-h')].map(h => h.getAttribute('aria-expanded')))]"), ["false"], "o Fechar tudo fecha os grupos do cômodo")
        await dt.click()
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    await r.shot(pg, "comodo")

    # -- a janela do item sem o Conversar
    await r.open(pg, "#/i/sal-001", "dialog.sheet h1")
    r.eq(await pg.locator('dialog.sheet .dlg-h [data-act="chat"]').count(), 0, "a janela do item sem o Conversar no alto")
    await pg.keyboard.press("Escape")

    # -- o Catalogar: a Zona embaixo do Cômodo, fechando pelo título
    await r.open(pg, "#/c/quarto", ".rhead")
    await pg.click('.top-actions [data-act="catalog"]')
    await pg.wait_for_selector("#c-zone")
    pos = await pg.evaluate("(() => { const c = document.querySelector('#c-room').closest('.field').getBoundingClientRect(), z = document.querySelector('#c-zone').closest('.field'); return [z.getBoundingClientRect().top >= c.bottom - 1, z.classList.contains('dobravel')]; })()")
    r.eq(pos, [True, True], "a Zona embaixo do Cômodo, e ela fecha")
    await pg.click("#c-zone >> xpath=../label")
    r.eq(await pg.evaluate("document.querySelector('#c-zone').closest('.field').classList.contains('shut')"), True, "a Zona fecha pelo título")
    await pg.click("#c-zone >> xpath=../label")
    await r.shot(pg, "catalogar")
    await ctx.close()

    # -- no celular, o tema escuro e a cor de outro app
    ctx, pg = await r.page(b, "cel", "dark", accent="vermelho")
    await r.open(pg, "#/c/sala", ".rhead")
    r.check(await pg.evaluate(OVERFLOW), "celular: sem rolagem para o lado")
    r.eq(await pg.locator(".top-actions").is_visible(), False, "celular: o Adicionar e o Catalogar são o + da barra")
    await r.shot(pg, "comodo-cel")
    await ctx.close()


main("e2e_padroes_1138", body)
