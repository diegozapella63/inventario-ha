"""O teclado no computador pelo teclas.js (igual em todos os apps): da busca aos resultados com as setas (o dono: "quando eu
escrevo tipo balança e aperto para seta para baixo, deveria navegar entre os itens, o tab não pode navegar dentro deles"),
o F2 que abre o Adicionar, o F3 que abre e fecha a Conversa, o F4 que toca no Salvar (e o «Salvar (F4)» ao passar o mouse) e as setas para cima e para
baixo nas escolhas em botões da janela (a linha de baixo, na mesma coluna; sem linha ali, o campo seguinte)."""
from e2e_lib import main

# quem está com o foco: o texto do resultado, o data-input do campo ou o id
FOCO = """(() => { const a = document.activeElement; if (!a) return null;
  if (a.closest('#results')) return 'res:' + (a.querySelector('b, .nm, .iname') || a).textContent.trim();
  return a.dataset.input || a.id || a.dataset.v || a.tagName; })()"""


async def body(r, p):
    r.start(search=False)
    b = await r.browser(p)
    ctx, pg = await r.page(b, "pc", "light", accent="grafite", user="Ana")

    # -- da busca aos resultados
    await r.open(pg, "#/buscar", ".sbar")
    await pg.fill('[data-input="search-q"]', "polegadas")
    await pg.wait_for_function("() => document.querySelectorAll('#results .irow').length === 3")
    nomes = await pg.evaluate("[...document.querySelectorAll('#results .irow')].map((a) => (a.querySelector('b, .nm, .iname') || a).textContent.trim())")
    await pg.focus('[data-input="search-q"]')
    await pg.keyboard.press("ArrowDown")
    r.eq(await pg.evaluate(FOCO), "res:" + nomes[0], "na busca, a seta para baixo vai ao primeiro resultado")
    await pg.keyboard.press("ArrowDown")
    r.eq(await pg.evaluate(FOCO), "res:" + nomes[1], "nos resultados, a seta para baixo desce uma linha")
    await pg.keyboard.press("End")
    r.eq(await pg.evaluate(FOCO), "res:" + nomes[2], "o End vai ao último")
    await pg.keyboard.press("ArrowDown")
    r.eq(await pg.evaluate(FOCO), "res:" + nomes[2], "no último, a seta para baixo fica nele")
    await pg.keyboard.press("Home")
    r.eq(await pg.evaluate(FOCO), "res:" + nomes[0], "o Home volta ao primeiro")
    await pg.keyboard.press("ArrowUp")
    r.eq(await pg.evaluate(FOCO), "search-q", "para cima no primeiro, volta ao campo de busca")
    r.eq(await pg.evaluate("document.documentElement.dataset.foco"), "teclado", "andar pelas setas marca o teclado (o contorno do foco aparece)")
    r.eq(await pg.evaluate("[...document.querySelectorAll('#results .irow')].map((a) => a.tabIndex)"), [-1, -1, -1],
         "os resultados ficam fora do Tab (as setas ainda os alcançam)")
    await pg.keyboard.press("ArrowDown")
    await pg.keyboard.press("ArrowDown")
    await pg.keyboard.press("Shift+Tab")
    r.eq(await pg.evaluate(FOCO), "search-q", "de um resultado, o Shift+Tab volta ao campo de busca")
    await pg.keyboard.press("ArrowDown")
    await pg.keyboard.press("Tab")
    r.check(not (await pg.evaluate(FOCO) or "").startswith("res:"), "de um resultado, o Tab sai da lista (não anda dentro dela)")
    await pg.focus('[data-input="search-q"]')
    await pg.keyboard.press("ArrowDown")
    await pg.keyboard.press("Enter")
    await pg.wait_for_selector("dialog.sheet h1")
    r.eq((await pg.text_content("dialog.sheet h1")).strip(), nomes[0], "o Enter no resultado abre a ficha dele")
    await pg.keyboard.press("Escape")
    await pg.wait_for_selector("dialog.sheet", state="detached", timeout=4000)

    # -- F2: o Adicionar (com uma janela aberta, nada)
    await r.open(pg, "#/", ".tag")
    await pg.locator("body").click(position={"x": 700, "y": 880})
    await pg.keyboard.press("F2")
    await pg.wait_for_selector("dialog[open]", timeout=4000)
    r.check(await pg.locator("dialog[open]").count() == 1, "o F2 abre o Adicionar")
    await pg.keyboard.press("F2")
    await pg.wait_for_timeout(300)
    r.eq(await pg.locator("dialog[open]").count(), 1, "com uma janela aberta, o F2 não abre outra")
    if await pg.locator('dialog[open] [data-go="item"]').count():
        await pg.click('dialog[open] [data-go="item"]')
    await pg.wait_for_selector("#f-name")

    # -- as setas para cima e para baixo nas escolhas do Cômodo
    # 1.172.0: a partir de 1000 px, a janela larga e o semcorte.js põem os 7 cômodos numa linha só (sem linha de baixo);
    # com 900 px, eles voltam à grade de duas linhas ou mais
    tam = pg.viewport_size
    await pg.set_viewport_size({"width": 900, "height": tam["height"]})
    await pg.wait_for_function("() => !document.querySelector('#f-room-g.sc-linha') && new Set([...document.querySelectorAll('#f-room-g button')].map((b) => Math.round(b.getBoundingClientRect().top))).size > 1", timeout=4000)
    pk = pg.locator("#f-room-g button")
    n = await pk.count()
    # qual opção tem o foco (a posição muda se a janela rola um pouco ao descer)
    QUAL = "[...document.querySelectorAll('#f-room-g button')].indexOf(document.activeElement)"
    # no GitHub a janela ainda se desenhava de novo logo depois de abrir e o foco caía fora (o índice -1): põe de novo
    for _ in range(20):
        await pk.first.focus()
        await pg.wait_for_timeout(150)
        if await pg.evaluate(QUAL) >= 0:
            break
    i0 = await pg.evaluate(QUAL)
    r.check(i0 >= 0, f"o foco numa opção do Cômodo ({i0})")
    # a esperada: na primeira linha abaixo, a de centro mais perto (os botões têm larguras diferentes, e com as letras
    # do GitHub a mais perto pode ficar a mais de 40 px; a conta é feita antes, com a tela parada)
    ESPERADA = """(() => { const L = [...document.querySelectorAll('#f-room-g button')];
      const m = (b) => { const q = b.getBoundingClientRect(); return [q.left + q.width / 2, q.top + q.height / 2, q.height]; };
      const [cx, cy, h] = m(document.activeElement);
      const abaixo = L.map((b, i) => [i, ...m(b)]).filter((v) => v[2] > cy + h / 2);
      if (!abaixo.length) return -1;
      const y = Math.min(...abaixo.map((v) => v[2]));
      return abaixo.filter((v) => Math.abs(v[2] - y) < h / 2).sort((u, v) => Math.abs(u[1] - cx) - Math.abs(v[1] - cx))[0][0]; })()"""
    esperada = await pg.evaluate(ESPERADA)
    await pg.keyboard.press("ArrowDown")
    i1 = await pg.evaluate(QUAL)
    r.check(esperada >= 0 and i1 == esperada, f"no Cômodo, a seta para baixo vai à opção da linha de baixo, na mesma coluna ({n} opções; {i0} → {i1}, esperada {esperada})")
    await pg.keyboard.press("ArrowUp")
    r.eq(await pg.evaluate(QUAL), i0, "a seta para cima volta à de cima")
    await pg.keyboard.press("ArrowUp")
    r.check(not await pg.evaluate("!!document.activeElement.closest('#f-room-g')") and await pg.evaluate("!!document.activeElement.closest('dialog[open]')"),
            "na primeira linha, a seta para cima vai ao campo de antes, sem sair da janela")
    await pk.last.focus()
    await pg.keyboard.press("ArrowDown")
    r.check(not await pg.evaluate("!!document.activeElement.closest('#f-room-g')") and await pg.evaluate("!!document.activeElement.closest('dialog[open]')"),
            "na última linha, a seta para baixo vai ao campo seguinte, sem sair da janela")

    await pg.set_viewport_size(tam)
    await pg.wait_for_timeout(300)

    # -- F4: o Salvar (e a dica ao passar o mouse)
    await pg.fill("#f-name", "Luminária da Ana")
    salvar = pg.locator("dialog[open] .btn.primary").last
    await salvar.hover()
    r.eq(await salvar.get_attribute("title"), "Adicionar (F4)", "passando o mouse, o Adicionar diz a tecla (o nome dele e o F4)")
    await pg.focus("#f-name")
    await pg.keyboard.press("F4")
    await pg.wait_for_selector("#f-name", state="detached", timeout=6000)
    r.check(r.item_named("Luminária da Ana") is not None, "o F4 toca no Salvar: o item é gravado com o nome escrito")

    # -- F3: a Conversa (1.186.0, o dono: "se eu aperto f3 ele abre o conversa, mas quando aperto f3 de novo ele não fecha a
    # conversa, ajustar, para todos os apps"): abre e, com ela por cima, fecha pelo mesmo caminho do X (o Voltar do histórico)
    await r.open(pg, "#/", ".tag")
    await pg.wait_for_selector(".chat-top", timeout=4000)
    await pg.locator("body").click(position={"x": 700, "y": 880})
    await pg.keyboard.press("F3")
    await pg.wait_for_selector("dialog.chat[open]", timeout=4000)
    n, url = await pg.evaluate("history.length"), pg.url
    await pg.keyboard.press("F3")  # com o foco na caixa de escrever
    await pg.wait_for_selector("dialog.chat", state="detached", timeout=4000)
    r.eq(await pg.locator("dialog[open]").count(), 0, "o F3 de novo fecha a Conversa")
    await pg.keyboard.press("F3")
    await pg.wait_for_selector("dialog.chat[open]", timeout=4000)
    r.eq([await pg.evaluate("history.length"), pg.url], [n, url], "fecha como o X: abrir de novo usa a mesma entrada do histórico")
    await pg.click("dialog.chat [data-x]")
    await pg.wait_for_selector("dialog.chat", state="detached", timeout=4000)
    await b.close()


main("e2e_teclas", body)
