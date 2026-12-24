"""1.51.0, o padrão da família: os campos de texto aberto (Detalhes) aumentam puxando o canto e guardam o tamanho no
aparelho (textareas.js, igual em todos os apps); aberto de novo, o campo volta como ficou. A caixa da conversa (que cresce
sozinha) fica de fora. No celular, os botões das telas de Mais na largura do cartão (Nova categoria, Conferir novidades), o
Limpar novidades no fim da tela, o Digitalizar com IA na largura toda e, sem foto, Adicionar foto e Buscar na internet do
mesmo tamanho. 1.52.0: o Adicionar da barra de baixo só com o + (o nome no aria-label), no meio da barra."""
import e2e_lib
from e2e_lib import OVERFLOW, main

e2e_lib.SIZES.setdefault("cel390", (390, 844, True))
LARG = "(s) => [...document.querySelectorAll(s)].map(e => Math.round(e.getBoundingClientRect().width))"


async def body(r, p):
    r.start(search=False)
    it = next(i for i in r.data()["items"] if not i.get("photos"))
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel390", "dark")
    # o Adicionar só com o +, no meio da barra
    await r.open(pg, "#/", ".tabbar .plus")
    add = await pg.evaluate("""() => { const b = document.querySelector('.tabbar .tab-add'), c = (e) => { const r = e.getBoundingClientRect(); return r.top + r.height / 2; };
      return [b.textContent.trim(), b.getAttribute('aria-label'), Math.round(Math.abs(c(b.querySelector('.plus')) - c(document.querySelector('.tabbar [data-tab=home] .ic')) - 0))]; }""")
    r.check(add[0] == "" and add[1] == "Adicionar", f"Adicionar só com o + ({add})")
    first = (await pg.text_content(".tabbar [data-tab=home]")).strip()
    r.eq([first, (await pg.text_content(".page-title, h1")).strip() if await pg.locator(".page-title, h1").count() else ""][0], "Agora", "1.53.0: a primeira aba é Agora, como em todos os apps")
    await r.shot(pg, "barra")
    # Detalhes: aumentado, fica do tamanho na próxima vez
    await r.open(pg, f"#/i/{it['id']}", ".ihead")
    await pg.click('dialog.sheet [data-act="item-edit"].primary')
    await pg.wait_for_selector("#f-details")
    r.eq(await pg.eval_on_selector("#f-details", "(e) => getComputedStyle(e).resize"), "vertical", "Detalhes: dá para aumentar")
    await pg.eval_on_selector("#f-details", "(e) => { e.style.height = '240px'; }")  # como puxar o canto
    await pg.wait_for_timeout(700)
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(300)
    await r.open(pg, f"#/i/{it['id']}", ".ihead")
    await pg.click('dialog.sheet [data-act="item-edit"].primary')
    await pg.wait_for_selector("#f-details")
    h = await pg.eval_on_selector("#f-details", "(e) => Math.round(parseFloat(e.style.height))")
    r.eq(h, 240, "aberto de novo, do tamanho que ficou")
    # 1.53.0: o Nome mostra o texto todo (cresce com o texto) e o Enter salva, como antes
    nome = "Cafeteira expresso automática com moedor de grãos, vaporizador de leite e reservatório de dois litros"
    await pg.fill("#f-name", nome)
    grown = await pg.eval_on_selector("#f-name", "(e) => [e.tagName, e.scrollHeight <= e.clientHeight + 2, e.clientHeight > 50]")
    r.eq(grown, ["TEXTAREA", True, True], "o Nome longo à vista, inteiro")
    await pg.press("#f-name", "Enter")
    await pg.wait_for_timeout(800)
    saved = next((i for i in r.data()["items"] if i["id"] == it["id"]), {}).get("name")
    r.eq(saved, nome, "o Enter salva o item, sem quebrar a linha")
    # Digitalizar com IA na largura toda (com uma foto); sem foto, os dois botões do mesmo tamanho
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(300)
    await r.open(pg, f"#/i/{it['id']}", ".ihead")
    ws = await pg.evaluate(LARG, "dialog.sheet .gal-acts > .btn")
    r.check(len(ws) == 2 and ws[0] == ws[1], f"sem foto: Adicionar foto e Buscar na internet do mesmo tamanho ({ws})")
    await r.shot(pg, "sem-foto")
    # Mais › Categorias e Novidades: os botões na largura do cartão; o Limpar no fim
    # 1.122.1: só com as categorias da casa, o + da barra cria a categoria e a lista fica sem o Nova categoria no fim
    await r.open(pg, "#/categorias", "#p-cats")
    r.eq(await pg.locator('#view [data-act="cat-new"]').count(), 0, "1.122.1: uma lista só, sem o Nova categoria no fim (o + cria)")
    r.eq(await pg.get_attribute(".tabbar .tab-add", "aria-label"), "Adicionar: nova categoria", "o + da barra diz que cria uma categoria")
    # 1.169.0 (o dono: "tirar nova categoria daqui, já que está lá em cima já"): com os consumíveis, as duas listas sem a Nova
    # categoria no fim; o + da barra abre a Nova categoria com o Tipo (Itens ou Consumíveis)
    r.api("PUT", "api/settings", {"consumiveis": True})
    await r.open(pg, "#/categorias", "#p-cats")
    r.eq(await pg.locator('#view [data-act="cat-new"]').count(), 0, "1.169.0: as duas listas sem a Nova categoria no fim")
    await pg.click(".tabbar .tab-add")
    await pg.wait_for_selector("dialog[open] [data-cn-tipo]")
    tipos = await pg.evaluate("[...document.querySelectorAll('dialog[open] [data-cn-tipo]')].map(b => [b.textContent.trim(), b.getAttribute('aria-pressed')])")
    r.eq(tipos, [["Itens", "true"], ["Consumíveis", "false"]], "1.169.0: a Nova categoria pergunta o Tipo, de início Itens")
    ws = await pg.evaluate(LARG, "dialog[open] [data-cn-tipo]")
    r.check(len(ws) == 2 and abs(ws[0] - ws[1]) <= 1, f"Itens e Consumíveis do mesmo tamanho ({ws})")
    await pg.click('dialog[open] [data-cn-tipo="consumiveis"]')
    r.eq(await pg.get_attribute("dialog[open] #cn-name", "placeholder"), "Ex.: Piscina", "Consumíveis: o exemplo do nome muda")
    await r.shot(pg, "nova-categoria-tipo")
    await pg.fill("dialog[open] #cn-name", "Aquário Teste")
    await pg.click("dialog[open] [data-ok]")
    await pg.locator(".toast", has_text="Aquário Teste criada").wait_for(timeout=5000)
    nomes = lambda k: [c["name"] if isinstance(c, dict) else c[1] for c in r.data().get(k) or []]
    r.check("Aquário Teste" in nomes("consCats") and "Aquário Teste" not in nomes("cats"), "1.169.0: criada nas categorias dos consumíveis")
    await r.open(pg, "#/novidades", "#p-news")
    ids = await pg.evaluate("[...document.querySelectorAll('#view section.panel')].map(s => s.id)")
    r.eq(ids[-1], "p-news-clear", "Apagar pesquisas no fim da tela")
    r.eq(ids[-2], "p-news", "1.61.2: Conferir novidades logo acima do Limpar, depois do que foi achado")
    conf = await pg.evaluate(LARG, '#p-news [data-act="news-all"]')
    r.check(len(conf) == 2 and abs(conf[0] - conf[1]) <= 1 and sum(conf) > 300, f"1.191.0: Todos e Os que faltam lado a lado, do mesmo tamanho, na largura do cartão ({conf})")
    r.check(await pg.evaluate(OVERFLOW), "nada passa da largura")
    await r.shot(pg, "novidades", full_page=True)
    await ctx.close()
    # no computador, como antes: 280 px
    ctx, pg = await r.page(b, "pc", "light")
    await r.open(pg, "#/categorias", "#p-cats")
    r.eq(await pg.locator('#view [data-act="cat-new"]').count(), 0, "1.169.0: no computador, também sem a Nova categoria no fim")
    r.eq(await pg.locator('#topbar [data-act="cat-new"]').count(), 1, "1.169.0: a Nova categoria fica no alto")
    # 1.191.1 (o dono, com o print do Buscar recursos: "botoes com tamanhos divergentes"; "mesma coisa na aba preços de
    # mercado, recalls, manuais e parecer"): no computador, o Todos e o Os que faltam do mesmo tamanho, e o Limpar da mesma
    # aba na largura dos dois; 1.193.0 («fazer os botoes todos e os que faltam ocupar a largura inteira do card»): os três
    # na largura toda do cartão
    vistas = set()
    for aba in ("novidades", "recursos", "pareceres", "mercado", "manuais", "recalls"):  # as que estão ligadas nos dados de teste
        await r.open(pg, "#/pesquisas/" + aba, ".oa.lote-dois")
        m = await pg.evaluate("""(() => { const w = (e) => e ? Math.round(e.getBoundingClientRect().width) : 0;
          const par = [...document.querySelectorAll('#view .oa.lote-dois > .btn')].map(w);
          const limpar = w(document.querySelector('#view section[id$="-clear"] .oa > .btn'));
          const aberta = document.querySelector('#view .more-tabs [role=tab][aria-selected="true"]');
          const lote = document.querySelector('#view .oa.lote-dois'), li = lote.closest('li'), cl = getComputedStyle(li);
          const dentro = Math.round(li.getBoundingClientRect().width - parseFloat(cl.paddingLeft) - parseFloat(cl.paddingRight));
          const fundos = [...document.querySelectorAll('#view .oa.lote-dois > .btn')].map((e) => getComputedStyle(e).backgroundColor + "|" + getComputedStyle(e).color);
          return [par, limpar, aberta ? aberta.textContent.trim() : "", w(lote), dentro, fundos]; })()""")
        if m[2] in vistas:
            continue
        vistas.add(m[2])
        r.check(len(m[0]) == 2 and abs(m[0][0] - m[0][1]) <= 1 and abs(m[3] - m[4]) <= 1 and m[3] > 600 and abs(m[1] - m[3]) <= 1,
                f"{m[2]}: o Todos e o Os que faltam do mesmo tamanho, na largura toda do cartão, e o Limpar na mesma largura ({m})")
        # 1.193.2 («Os que faltam não deve ficar em verde na tela de pesquisas da ia»): os dois de contorno, iguais
        r.check(len(m[5]) == 2 and m[5][0] == m[5][1] and "26, 127, 55" not in m[5][1], f"{m[2]}: o Os que faltam de contorno, como o Todos ({m[5]})")
        if aba == "recursos":
            await r.shot(pg, "pesquisas-recursos-pc")
    r.check(len(vistas) >= 4, f"as abas conferidas ({sorted(vistas)})")
    await ctx.close()
    await b.close()


if __name__ == "__main__":
    main("e2e_campos", body)
