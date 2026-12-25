"""1.215.0 (PADROES.md, «O texto de um botão nunca é cortado»): nenhum botão perde o ícone por causa de um CSS. Quem decide,
medindo, é o semcorte.js: o texto em duas linhas, a letra até 80% e, só se ainda não coube, a fileira sem os ícones. No
Relatório, no Tema, no Agrupar por, nos Filtros e na Nota fiscal, em 320, 360 e 390 px, no claro e no escuro: o ícone à vista
quando cabe, nada cortado, e o botão com o nome em duas linhas com os mesmos 50 px. A nota é trocada por dentro (o window.F):
loja, itens e valores inventados. 1.216.0: nenhuma palavra partida no meio («Lavander-ia») nesses botões, na duração e no
cômodo de um item da nota (com o overflow-wrap: anywhere, o semcorte.js não via que o nome não cabia)."""
import os
import tempfile

import e2e_lib
from e2e_lib import INV_FAKE, OVERFLOW, main

e2e_lib.SIZES.update(c360=(360, 780, True), c390=(390, 844, True), t1000=(1000, 800, False))
NOTA = {"emitente": "Mercado Exemplo", "data": "21/12/2026", "cnpj": "", "total": 30, "itens": [
    {"nome": n, "qtd": 1, "un": "UN", "preco_total": 10, "destino": d} for n, d in (("Sabão Exemplo", "consumivel"), ("Panela Exemplo", "item"), ("Vela Exemplo", "consumivel"))]}
# de cada botão com texto da raiz: [o nome, o ícone à vista, foi o semcorte.js que tirou, cortado (também o que encosta na
# borda por fora do scrollWidth), a altura, a letra]
BOTOES = """(raiz) => [...document.querySelectorAll(raiz)].filter((b) => b.offsetParent && b.innerText.trim()).map((b) => {
  const i = b.querySelector('svg, [class*="dot"]'), r = i && i.getBoundingClientRect();
  const c = b.getBoundingClientRect(), g = document.createRange(); g.selectNodeContents(b); const t = g.getBoundingClientRect();
  return [b.innerText.trim().replace(/\\s+/g, ' '), !!r && r.width > 0, b.classList.contains('sc-sem-ic'),
    t.left < c.left + 1 || t.right > c.right - 1 || b.scrollWidth > b.clientWidth + 1 || [...b.querySelectorAll('span')].some((e) => e.clientWidth && e.scrollWidth > e.clientWidth + 1),
    Math.round(b.getBoundingClientRect().height), parseFloat(getComputedStyle(b).fontSize)]; })"""
PARTIDAS = """(raiz) => { const out = [];
  for (const b of document.querySelectorAll(raiz)) { if (!b.offsetParent) continue;
    const w = document.createTreeWalker(b, NodeFilter.SHOW_TEXT); let n;
    while ((n = w.nextNode())) for (const m of n.data.matchAll(/[\\p{L}\\p{N}]{2,}/gu)) {
      const g = document.createRange(); g.setStart(n, m.index); g.setEnd(n, m.index + m[0].length);
      if (new Set([...g.getClientRects()].filter((q) => q.width > 0.5).map((q) => Math.round(q.top))).size > 1) out.push(m[0]); } }
  return out; }"""
# a letra do Linux (e a maior de um celular de verdade) sai mais larga do que a do Windows: o mesmo aperto aqui
LARGA = "() => { const s = document.createElement('style'); s.textContent = '* { letter-spacing: 0.3px !important }'; document.head.append(s); window.semCorte.conferir(document); }"
LINHAS = """() => { const m = new Map();
  for (const b of document.querySelector('dialog[open] .nfce-li').querySelectorAll('.nfce-dest')) { const r = b.getBoundingClientRect(), y = Math.round(r.top); m.set(y, [...(m.get(y) || []), [b.innerText.trim(), Math.round(r.left), Math.round(r.right)]]); }
  return [...m.entries()].sort((a, b) => a[0] - b[0]).map((x) => x[1].sort((a, b) => a[1] - b[1])); }"""
ONDE = {"o Agrupar por": ".agrupar:not(.ordenar) .agrupar-seg > button", "os Filtros": ".sfilters .pk", "o Tema": ".seg.themes > button",
        "as chaves do Relatório": ".rep-fil > .btn", "o Consumível, o Item e o Ignorar": "dialog[open] .nfce-dest", "os da nota inteira": "dialog[open] .nfce-barra > .btn",
        "os Filtros dos Consumíveis": ".cons-vence > button", "o Agrupar por dos Consumíveis": ".mscreen.cons .agrupar-seg:not(.cons-vence) > button",
        "a duração": "dialog[open] .chip", "o cômodo do item da nota": "dialog[open] .pick-grid .pk"}


async def body(r, p):
    r.start(search=False)
    r.app.request("PUT", "api/settings", {"consumiveis": True, "nfce_ignorar": []})
    r.api("POST", "api/rooms", {"kind": "consumiveis"})
    r.api("POST", "api/items", {"room": "consumiveis", "name": "Sabão em pó", "dur": 30})
    r.api("POST", "api/rooms", {"name": "Lavanderia"})
    b = await r.browser(p)
    arq = os.path.join(tempfile.mkdtemp(), "nota.xml")
    with open(arq, "w", encoding="utf-8") as f:
        f.write("<nfeProc>exemplo</nfeProc>")

    async def confere(pg, onde, tela, com_icone):
        bs = await pg.evaluate(BOTOES, ONDE[onde])
        r.check(len(bs) >= 2 and not [x for x in bs if not x[1] and not x[2]], f"{tela}, {onde}: nenhum ícone some por causa do CSS {[x[0] for x in bs if not x[1] and not x[2]]}")
        if com_icone:
            r.check(all(x[1] for x in bs), f"{tela}, {onde}: todos com o ícone {[x[0] for x in bs if not x[1]]}")
        r.check(not [x for x in bs if x[3]], f"{tela}, {onde}: nenhum nome cortado {[x[0] for x in bs if x[3]]}")
        r.eq({x[4] for x in bs}, {50}, f"{tela}, {onde}: todos com 50 px, também os de duas linhas")
        r.check(all(x[5] >= 11.1 for x in bs), f"{tela}, {onde}: a letra a 80% ou mais")
        await inteiras(pg, onde, tela)

    async def inteiras(pg, onde, tela):
        r.check(await pg.locator(ONDE[onde]).locator("visible=true").count() > 1, f"{tela}, {onde}: à vista")
        r.eq(await pg.evaluate(PARTIDAS, ONDE[onde]), [], f"{tela}, {onde}: nenhuma palavra partida no meio")

    async def nota(ctx_pg):
        await r.por_dentro(ctx_pg, "#/", "#view")
        await ctx_pg.evaluate(INV_FAKE)
        await ctx_pg.evaluate("""(nota) => { window.F('POST', '^api/nfce/ler$', { nota });
          window.F('GET', '^api/nfce/estado$', { chrome: { disponivel: false }, gerencia: { ligado: false }, pendentes: [], ia_on: false }); }""", NOTA)
        await ctx_pg.evaluate("() => window.INV_T.openCupomFiscal()")
        await ctx_pg.wait_for_selector("dialog[open] #nfce-arq", state="attached")
        await ctx_pg.set_input_files("dialog[open] #nfce-arq", arq)
        await ctx_pg.wait_for_selector("dialog[open] .nfce-li")
        await ctx_pg.wait_for_timeout(400)

    for size, larg in (("estreito", 320), ("c360", 360), ("c390", 390)):
        for tema in ("light", "dark"):
            t = f"{larg} {tema}"
            ctx, pg = await r.page(b, size, tema)
            await r.open(pg, "#/relatorio", ".rep-tools")
            # 1.217.6: no celular, o Filtros do Relatório começa fechado; o Baixar PDF, fora dele, na largura toda
            r.eq([await pg.get_attribute("#rep-filtros-h", "aria-expanded"), await pg.is_visible(".rep-itens"), await pg.is_visible(".rep-pdf")], ["false", False, True], f"{t}: o Filtros começa fechado")
            await r.shot(pg, f"relatorio-{larg}-{tema}-fechado")
            await pg.click("#rep-filtros-h")
            cx = await pg.evaluate("() => ['.rep-tools > .alto-lista', '.rep-tools > .btn'].map((s) => { const q = document.querySelector(s).getBoundingClientRect(); return [Math.round(q.left), Math.round(q.width)]; })")
            r.eq(cx[0], cx[1], f"{t}: o Baixar PDF na largura do cartão")
            await confere(pg, "as chaves do Relatório", t, True)
            await r.shot(pg, f"relatorio-{larg}-{tema}")
            await r.open(pg, "#/config/aparencia", ".seg.themes")
            await pg.wait_for_timeout(200)
            await confere(pg, "o Tema", t, True)
            await r.open(pg, "#/itens", ".sbar")
            for d in await pg.locator('.agrupar.fechado [data-act="agrupar-dobra"]').all():
                await d.click()
            if not await pg.locator(".sfilters").is_visible():
                await pg.click(".filtros-h")
            await pg.wait_for_timeout(300)
            # em 320 px, «Categoria» não cabe com o ícone nem a 80%: a fileira toda fica sem (o semcorte.js)
            await confere(pg, "o Agrupar por", t, larg >= 360)
            await confere(pg, "os Filtros", t, True)
            r.check(await pg.evaluate(OVERFLOW), f"{t}: sem rolagem para o lado")
            await r.shot(pg, f"itens-{larg}-{tema}")
            await r.open(pg, "#/consumiveis", '[data-act="linha-dur"]')
            for larga in (False, True):
                if larga:
                    await pg.evaluate(LARGA)
                    await pg.wait_for_timeout(200)
                for onde in ("os Filtros dos Consumíveis", "o Agrupar por dos Consumíveis"):
                    await confere(pg, onde, t + (", com a letra mais larga" if larga else ""), larg >= 360 and not larga)
            r.check("Vencimento" in [x[0] for x in await pg.evaluate(BOTOES, ONDE["o Agrupar por dos Consumíveis"])], f"{t}: o Vencimento por extenso")
            await r.shot(pg, f"consumiveis-{larg}-{tema}")
            await r.open(pg, "#/consumiveis", '[data-act="linha-dur"]')
            await pg.locator('[data-act="linha-dur"]').locator("visible=true").first.click()
            await pg.wait_for_selector("dialog[open] .chip")
            await pg.wait_for_timeout(400)
            await inteiras(pg, "a duração", t)
            await ctx.close()

            ctx, pg = await r.page(b, size, tema, sem_csp=True)
            await nota(pg)
            await confere(pg, "o Consumível, o Item e o Ignorar", t, True)
            await confere(pg, "os da nota inteira", t, True)
            await pg.locator("dialog[open] .nfce-li").first.scroll_into_view_if_needed()
            await r.shot(pg, f"nota-{larg}-{tema}")
            # num celular estreito, dois em cima e o Ignorar na linha toda; nos outros, os três lado a lado, sempre nesta ordem
            # (1.217.4: os botões começam onde começa o nome, e quem decide é a largura da lista)
            ls = await pg.evaluate(LINHAS)
            lista = await pg.evaluate("() => document.querySelector('dialog[open] .nfce-lista').clientWidth")
            r.eq([[x[0] for x in li] for li in ls], [["Consumível", "Item"], ["Ignorar"]] if lista <= 369 else [["Consumível", "Item", "Ignorar"]], f"{t}: o Consumível, o Item e o Ignorar, nesta ordem")
            r.eq((ls[-1][0][1], ls[-1][-1][2]), (ls[0][0][1], ls[0][-1][2]), f"{t}: a linha de baixo na largura da de cima")
            await pg.evaluate(LARGA)
            await pg.wait_for_timeout(200)
            for onde in ("o Consumível, o Item e o Ignorar", "os da nota inteira"):
                await confere(pg, onde, f"{t}, com a letra mais larga", True)
            await ctx.close()

    ctx, pg = await r.page(b, "t1000", "light", sem_csp=True)
    await nota(pg)
    await inteiras(pg, "o cômodo do item da nota", "1000 light")
    await r.shot(pg, "nota-comodo-1000")
    await ctx.close()

    # computador: as três numa linha só (1.217.6: o Baixar PDF saiu de perto delas)
    for size, larg, linhas in (("pc", 1280, 1), ("largo", 1920, 1)):
        ctx, pg = await r.page(b, size, "dark")
        await r.open(pg, "#/relatorio", ".rep-tools")
        await pg.wait_for_timeout(200)
        bb = await pg.evaluate("() => [...document.querySelectorAll('.rep-fil > .btn')].map((x) => { const q = x.getBoundingClientRect(); return [Math.round(q.top), Math.round(q.width), Math.round(q.height)]; })")
        r.check(len(bb) == 3 and len({x[0] for x in bb}) == linhas and max(x[1] for x in bb) - min(x[1] for x in bb) <= 1 and {x[2] for x in bb} == {50},
                f"{larg}: as três chaves da mesma altura, em {linhas} linha(s) ({bb})")
        await confere(pg, "as chaves do Relatório", f"{larg}", True)
        r.eq(await pg.evaluate("() => { const s = document.querySelector('.rep-sw .switch').getBoundingClientRect(); return [s.width, s.height]; }"), [50, 30], f"{larg}: a chave com 50 × 30")
        await r.shot(pg, f"relatorio-{larg}")
        await ctx.close()
    await b.close()


main("icones_botoes", body)
