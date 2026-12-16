"""1.186.0 (o dono: "no inventaria a IA deixa igual aqui, o titulo 'para conversar' em cima e o campo embaixo"; "campo fala
para texto deve estar na largura inteira"): em Configurações › Integrações, as IAs de cada uso (IA) e a Fala para texto
(Falar) como no GerencIA e no OdisseIA: o nome com o ícone numa linha e, embaixo, a caixa na largura do conteúdo do
quadro; embaixo da de pesquisar, uma linha só. O Verificar de novo fica com a largura de botão de sempre. No celular, no
estreito e no computador, claro e escuro, com um Home Assistant de mentira."""
from e2e_lib import OVERFLOW, FakeHA, main

# cada campo: o nome em cima (o rótulo inteiro acima da caixa), a caixa alinhada ao nome e na largura do conteúdo de onde
# está (o quadro da IA, sem a borda e o recuo; a linha do Falar, sem o recuo dela)
GEO = """(sel) => { const s = document.querySelector(sel), f = s.closest('.field'), l = f.querySelector('label'), box = f.closest('.sub-box') || f.closest('li');
  const cs = getComputedStyle(box), rb = box.getBoundingClientRect(), rs = s.getBoundingClientRect(), rl = l.getBoundingClientRect();
  const esq = rb.left + parseFloat(cs.borderLeftWidth) + parseFloat(cs.paddingLeft), larg = box.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
  return { acima: rl.bottom <= rs.top + 0.5, perto: Math.round(rs.top - rl.bottom), alinhado: Math.abs(rl.left - rs.left) < 1, esq: Math.abs(rs.left - esq) < 1.5,
           larg: Math.abs(rs.width - larg) < 1.5, w: Math.round(rs.width), cw: Math.round(larg), h: Math.round(rs.height), ic: !!l.querySelector('svg'), nome: l.textContent.trim() }; }"""
BTN = """(sel) => { const b = document.querySelector(sel), li = b.closest('li'), cs = getComputedStyle(li);
  return [Math.round(b.getBoundingClientRect().width), Math.round(li.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight))]; }"""


async def body(r, p):
    ha = FakeHA()
    r.start(search=False, mock_ai=False, ha=ha)
    b = await r.browser(p)
    for size, scheme, accent in (("cel", "dark", "laranja"), ("estreito", "light", "azul"), ("pc", "light", "verde"), ("pc", "dark", "lilas")):
        ctx, pg = await r.page(b, size, scheme, accent=accent)
        await r.open(pg, "#/config/integracoes", ".more-tabs")
        await pg.wait_for_selector('#p-ai [data-input="ai-search"]', timeout=10000)
        await pg.wait_for_selector('#p-voice [data-input="voice-stt"]', timeout=10000)
        k = f"{size} {scheme}"
        campos = [await pg.evaluate(GEO, f'[data-input="{x}"]') for x in ("ai-chat", "ai-entity", "ai-search", "voice-stt")]
        r.eq([c["nome"] for c in campos], ["Para conversar", "Para ler fotos e PDFs", "Para pesquisar na internet", "Fala para texto"], f"{k}: os nomes, na ordem da família")
        for c in campos:
            r.check(c["acima"] and c["alinhado"] and c["ic"] and 0 <= c["perto"] <= 10, f"{k}: {c['nome']}: o nome com o ícone em cima, a caixa embaixo ({c})")
            r.check(c["esq"] and c["larg"] and c["h"] == 50, f"{k}: {c['nome']}: a caixa na largura do conteúdo ({c['w']} de {c['cw']} px), com 50 px")
        r.eq(await pg.locator("#p-ai .sub-box .ot > span").count(), 1, f"{k}: só o estado tem frase embaixo (as dicas de cada IA saíram)")
        notas = await pg.evaluate("[...document.querySelectorAll('#p-ai .field .help')].map(p => p.textContent.trim())")
        r.eq(notas, ["Para pesquisar, a IA precisa da busca na web ligada no Home Assistant."], f"{k}: embaixo da de pesquisar, uma linha só")
        r.check("Enable" not in await pg.text_content("#p-ai"), f"{k}: sem os nomes em inglês das opções da busca na web (foram para a Documentação)")
        for sel in ('[data-act="ai-refresh"]', '[data-act="voice-refresh"]'):
            w, cw = await pg.evaluate(BTN, sel)
            r.check(w == (280 if size == "pc" else cw), f"{k}: o Verificar de novo com a largura de sempre ({w} de {cw} px)")
        r.check(await pg.evaluate(OVERFLOW), f"{k}: sem rolagem para o lado")
        await pg.locator("#p-ai").scroll_into_view_if_needed()
        await r.shot(pg, f"ia-{size}-{scheme}", full_page=True)
        await ctx.close()

    # escolher continua gravando, e a nota muda com a de conversar pelo CorrerIA (o Claude de lá não pesquisa na internet)
    ctx, pg = await r.page(b, "cel", "dark", accent="laranja")
    await r.open(pg, "#/config/integracoes", ".more-tabs")
    await pg.wait_for_selector('#p-ai [data-input="ai-chat"]', timeout=10000)
    await pg.select_option('[data-input="ai-chat"]', "ai_task.google_ai_task")
    await pg.locator(".toast", has_text="IA para conversar atualizada").wait_for(timeout=5000)
    r.eq(r.data()["settings"]["ai_chat"], "ai_task.google_ai_task", "a escolha fica gravada")
    await pg.select_option('[data-input="ai-search"]', "conversation.google_generative_ai")
    await pg.locator(".toast", has_text="IA para pesquisar na internet atualizada").wait_for(timeout=5000)
    r.eq(await pg.input_value('[data-input="ai-search"]'), "conversation.google_generative_ai", "a caixa mostra a escolhida depois de pintar de novo")
    await ctx.close()


main("e2e_ia_campos", body)
