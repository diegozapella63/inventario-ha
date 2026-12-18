"""1.207.0 (o dono: "no inventaria como ele tem uso de ias próprias também precisamos nos gráficos ter o Uso da IA igual você tá
fazendo no Correria"): o cartão Uso da IA dos Gráficos, o do CorrerIA 1.152.2. Os três quadros (Custo do mês com a previsão,
Tokens do mês com os pedidos ao CorrerIA, Hoje com os 7 dias), o Custo por tipo e o Claude e Gemini meio a meio e o Tokens por
tipo sozinho embaixo, na largura do cartão, sem cortar os nomes (o dono: "tokens por tipo deixa sozinho abaixo dos dois para
não cortar os nomes"); os nomes do custo do Uso da IA; só as cores do tema; na Ordem dos cartões (esconde e muda de lugar como
os outros); abrir e fechar não muda o lugar da tela (o dono, no CorrerIA: "se eu clico em expandir, o scroll sobe e some o uso
da ia"); sem custo no mês, sem o cartão. O uso é o arquivo do servidor de verdade, com um dia de antes da 1.206.0 (sem a IA
anotada): o dia que só usou o Gemini do CorrerIA conta como Gemini; o que usou os dois fica «IA não anotada». Valores
inventados; capturas em 1280 e 390 px (com E2E_PRINTS, também nessa pasta)."""
import json
import os
import shutil
import time

from e2e_lib import OVERFLOW, main

# a largura da skill padroes-tela (medidas.md): {passa: False, fora: [], cortados: []}
LARGURA = """(() => {
  const W = document.documentElement.clientWidth, fora = [], cortados = [];
  const rola = (e) => { for (let p = e.parentElement; p; p = p.parentElement || p.getRootNode().host)
    if (/(auto|scroll|hidden)/.test(getComputedStyle(p).overflowX)) return true; return false; };
  const anda = (r) => { for (const e of r.querySelectorAll('*')) {
    if (e.shadowRoot) anda(e.shadowRoot);
    if (!e.getClientRects().length) continue;
    if (e.getBoundingClientRect().right > W + 1 && !rola(e)) fora.push(e.className || e.tagName);
    if (e.matches('button, .btn') && e.scrollWidth > e.clientWidth + 1) cortados.push(e.textContent.trim().slice(0, 30)); } };
  anda(document);
  return { passa: document.documentElement.scrollWidth > W, fora: fora.slice(0, 10), cortados };
})()"""

CARD = "#g-uso-ia"
NOMES = "(s) => [...document.querySelectorAll(s)].map(e => e.textContent.trim().replace(/\\s+/g, ' '))"


def uso(r, com_custo=True):
    """O uso_ia.json do servidor: hoje (as duas IAs, com um tipo de antes sem a IA) e outro dia deste mês (só o Gemini, sem a IA)."""
    hoje = r.app.hoje()
    outro = f"{hoje[:7]}-28" if hoje.endswith("-01") else f"{hoje[:7]}-01"
    if not com_custo:
        days = {hoje: {"calls": 3, "tokens": 900, "entities": {"ai_task.google_ai_task": 3}, "kinds": {"foto": 3}}}
    else:
        days = {
            hoje: {"calls": 11, "tokens": 124000, "custo_usd": 0.36, "kinds": {"recursos": 6, "identificar": 3, "chat": 2},
                   "entities": {"correria.claude": 6, "correria.gemini": 3, "ai_task.google_ai_task": 2},
                   "custo_tipos": {"recursos": {"usd": 0.2, "tokens": 90000, "chamadas": 6, "ias": {"claude": {"usd": 0.2, "tokens": 90000, "chamadas": 6}}},
                                   "identificar": {"usd": 0.11, "tokens": 30000, "chamadas": 3, "ias": {"gemini": {"usd": 0.11, "tokens": 30000, "chamadas": 3}}},
                                   "chat": {"usd": 0.05, "tokens": 4000}}},
            outro: {"calls": 5, "tokens": 69000, "custo_usd": 0.4, "kinds": {"recursos": 3, "cupom": 2}, "entities": {"correria.gemini": 5},
                    "custo_tipos": {"recursos": {"usd": 0.25, "tokens": 60000}, "cupom": {"usd": 0.15, "tokens": 9000}}}}
    with open(r.app.path("data", "uso_ia.json"), "w", encoding="utf-8") as f:
        json.dump({"days": days, "recent": []}, f)
    semana = {r.app.hoje(antes=i * 86400) for i in range(7)}
    return f"US$ {sum(d.get('custo_usd', 0) for k, d in days.items() if k in semana):.2f}".replace(".", ",")


async def body(r, p):
    r.start(search=False)
    sete = uso(r)
    prints = os.environ.get("E2E_PRINTS")

    async def foto(pg, nome, sel=CARD):
        await pg.locator(sel).screenshot(path=r.shot_path(nome))
        if prints:
            os.makedirs(prints, exist_ok=True)
            shutil.copyfile(r.shot_path(nome), os.path.join(prints, f"inventaria-{nome}.png"))

    b = await r.browser(p)
    ctx, pg = await r.page(b, "pc", "dark")
    await r.open(pg, "#/graficos", ".mscreen.charts")
    await pg.wait_for_selector(CARD)
    await pg.wait_for_timeout(300)
    r.eq(await pg.evaluate("[...document.querySelectorAll('.mscreen.charts section.panel')].map(s => s.id).pop()"), "g-uso-ia",
         "o Uso da IA no fim dos Gráficos, na ordem de sempre")
    r.eq((await pg.text_content(f"{CARD} > h2")).strip(), "Uso da IA", "o título")
    r.eq(await pg.evaluate(NOMES, f"{CARD} .uso-tile .k"), ["Custo do mês", "Tokens do mês", "Hoje"], "os três quadros")
    r.eq(await pg.evaluate(NOMES, f"{CARD} .uso-tile .v"), ["US$ 0,76", "193 mil", "US$ 0,36"], "o custo do mês, os tokens e o de hoje")
    subs = await pg.evaluate(NOMES, f"{CARD} .uso-tile .s")
    r.check(subs[0].startswith("previsão: US$ "), f"a previsão até o fim do mês ({subs[0]})")
    r.eq(subs[1:], ["14 pedidos", f"7 dias: {sete}"], "os pedidos ao CorrerIA no mês (sem os do Home Assistant) e os 7 dias")
    r.eq(await pg.evaluate(NOMES, f"{CARD} .iag-b > .lbl"), ["Custo por tipo", "Claude e Gemini", "Tokens por tipo"], "os três blocos")
    # a skill padroes-tela: o nome de cada bloco é o título de um grupo dentro do cartão (o .field > .lbl com o ícone de 18 px na
    # cor do app, 500 14px na cor secundária, 8 px entre o ícone e o nome), e o nome do quadro como se escreve, em 13px cinza
    tit = await pg.evaluate(f"""(() => {{ const l = document.querySelector('{CARD} .iag-b > .lbl'), s = getComputedStyle(l), i = l.querySelector('svg'), k = getComputedStyle(document.querySelector('{CARD} .uso-tile .k'));
      const cor = (v) => {{ const t = document.createElement('span'); t.style.color = v; l.append(t); const c = getComputedStyle(t).color; t.remove(); return c; }}; const c2 = cor('var(--ink-2)'), ca = cor('var(--tag-text)');
      return [s.fontSize, s.fontWeight, s.color === c2, s.columnGap, Math.round(i.getBoundingClientRect().width), getComputedStyle(i).color === ca || [getComputedStyle(i).color, ca].join(' '), k.textTransform, k.letterSpacing, k.fontSize]; }})()""")
    r.eq(tit, ["14px", "500", True, "8px", 18, True, "none", "normal", "13px"], "os nomes dos blocos e dos quadros no padrão")
    r.eq(await pg.evaluate(NOMES, f"{CARD} .iag-b:nth-child(1) .iag-n"), ["InventarIA: Recursos dos equipamentos", "InventarIA: Leitura de NFC-e/NF-e", "InventarIA: Identificar item pela foto", "InventarIA: Conversa por chat"],
         "o custo por tipo, com os nomes do Uso da IA, do maior para o menor")
    r.eq(await pg.evaluate(NOMES, f"{CARD} .iag-b:nth-child(1) .iag-v"), ["US$ 0,45", "US$ 0,15", "US$ 0,11", "US$ 0,05"], "e o custo de cada um")
    r.eq(await pg.evaluate(NOMES, f"{CARD} .iag-leg li"), ["Gemini pelo CorrerIA · US$ 0,51 (67%)", "Claude pelo CorrerIA · US$ 0,20 (26%)", "IA não anotada · US$ 0,05 (7%)"],
         "o Claude e o Gemini: o dia de antes que só usou o Gemini conta como Gemini; o de hoje, com as duas, fica sem a IA")
    r.eq(await pg.evaluate(NOMES, f"{CARD} .iag-larga .iag-n"), ["InventarIA: Recursos dos equipamentos", "InventarIA: Identificar item pela foto", "InventarIA: Leitura de NFC-e/NF-e", "InventarIA: Conversa por chat"], "os tokens por tipo")
    r.eq(await pg.evaluate(NOMES, f"{CARD} .iag-larga .iag-v"), ["150 mil", "30 mil", "9 mil", "4 mil"], "e os tokens de cada um")
    # os dois blocos meio a meio, o Tokens por tipo embaixo, na largura toda, e nenhum nome cortado
    LUGAR = """() => { const g = document.querySelector('#g-uso-ia .iag-graf').getBoundingClientRect(), b = [...document.querySelectorAll('#g-uso-ia .iag-b')].map(e => e.getBoundingClientRect());
      const cortados = [...document.querySelectorAll('#g-uso-ia .iag-n, #g-uso-ia .uso-tile .k, #g-uso-ia .uso-tile .v, #g-uso-ia .iag-leg span')].filter(n => n.scrollWidth > n.clientWidth + 1).length;
      return [Math.abs(b[0].top - b[1].top) < 2 && Math.abs(b[0].width - b[1].width) < 2, b[2].top >= Math.max(b[0].bottom, b[1].bottom), Math.round(b[2].width) === Math.round(g.width), cortados]; }"""
    r.eq(await pg.evaluate(LUGAR), [True, True, True, 0], "1280 px: os dois meio a meio, o Tokens por tipo sozinho embaixo, nada cortado")
    # as barras de uma lista do mesmo tamanho (as linhas nas mesmas colunas); «NFC-e/NF-e» numa linha só, sem quebrar no hífen
    IGUAIS = """[...document.querySelectorAll('#g-uso-ia ul.iag-barras')].map(u => new Set([...u.querySelectorAll('.iag-bar')].map(b => Math.round(b.getBoundingClientRect().width))).size === 1)
      .concat([...document.querySelectorAll('#g-uso-ia .iag-nq')].map(s => s.getClientRects().length === 1))"""
    r.eq(await pg.evaluate(IGUAIS), [True] * 4, "1280 px: as barras do mesmo tamanho, «NFC-e/NF-e» inteiro")
    # só as cores do tema: as barras e o Claude na cor do app, o Gemini mais claro, a IA não anotada na cor das linhas
    cores = await pg.evaluate("""() => { const c = document.querySelector('#g-uso-ia'), t = document.createElement('i'), l = document.createElement('i');
      t.style.background = 'var(--tag)'; l.style.background = 'var(--line-2)'; c.append(t, l);
      const bg = (e) => getComputedStyle(e).backgroundColor, out = [bg(t), bg(l), ...['.iag-bar > i', '.iag-leg i.iag-c', '.iag-leg i.iag-gem', '.iag-leg i.iag-o'].map((s) => bg(c.querySelector(s)))];
      t.remove(); l.remove(); return out; }""")
    r.eq([cores[2] == cores[0], cores[3] == cores[0], cores[4] not in (cores[0], cores[1]), cores[5] == cores[1]], [True, True, True, True],
         f"as cores do tema ({cores})")
    r.check(await pg.evaluate(OVERFLOW), "1280 px: nada passa da largura")
    await foto(pg, "graficos-uso-ia-1280")

    # abrir e fechar o cartão lá embaixo não muda o lugar da tela
    h2 = f"{CARD} > h2"
    topo = f"document.querySelector('{h2}').getBoundingClientRect().top"
    for vez in ("fechar", "abrir", "fechar de novo"):
        await pg.evaluate(f"document.querySelector('{h2}').scrollIntoView({{ block: 'end' }})")
        await pg.wait_for_timeout(200)
        y0 = await pg.evaluate(topo)
        await pg.click(h2)
        await pg.wait_for_timeout(400)
        y1 = await pg.evaluate(topo)
        r.check(abs(y1 - y0) < 2, f"{vez}: o título do Uso da IA no mesmo lugar ({y0} → {y1})")
    r.check(await pg.evaluate(f"document.querySelector('{CARD}').classList.contains('fechada')"), "fechado, fica só o título")
    await r.open(pg, "#/graficos", CARD)
    r.check(await pg.evaluate(f"document.querySelector('{CARD}').classList.contains('fechada')"), "e o aparelho lembra fechado")
    await pg.click(h2)

    # na Ordem dos cartões, como os outros: esconder tira da tela; mudar a ordem muda o lugar
    await pg.click(".mscreen.charts > .ordem-fim")
    await pg.wait_for_selector('dialog[open] .ord-linha[data-id="uso_ia"]')
    r.eq(await pg.evaluate("""(l => [l.querySelector('.ord-nome').textContent, l.querySelector('input[data-mostrar]').getAttribute('aria-label'), l.querySelector('input[data-mostrar]').checked])
      (document.querySelector('dialog[open] .ord-linha[data-id="uso_ia"]'))"""), ["Uso da IA", "Mostrar Uso da IA", True], "a linha do Uso da IA na Ordem dos cartões")
    await pg.click('dialog[open] .ord-linha[data-id="uso_ia"] input[data-mostrar]')
    await pg.wait_for_function(f"() => !document.querySelector('{CARD}')", timeout=5000)
    fim = time.time() + 5
    while "uso_ia" not in r.data()["settings"].get("graficos_ocultos", []) and time.time() < fim:
        time.sleep(0.1)
    r.check("uso_ia" in r.data()["settings"]["graficos_ocultos"], "escondido, sai dos Gráficos e fica guardado no servidor")
    await pg.click('dialog[open] .ord-linha[data-id="uso_ia"] input[data-mostrar]')
    await pg.wait_for_selector(CARD)
    await pg.keyboard.press("Escape")
    await pg.wait_for_selector("dialog[open]", state="detached")
    r.api("PUT", "api/settings", {"graficos_ordem": ["uso_ia", "kpis"]})
    await r.open(pg, "#/graficos", CARD)
    r.eq(await pg.evaluate("document.querySelector('.mscreen.charts section.panel').id"), "g-uso-ia", "na ordem guardada, o Uso da IA em primeiro")
    r.api("PUT", "api/settings", {"graficos_ordem": []})
    r.check(not [l for l in r.logs if "pageerror" in l], "sem erros na página (1280)")
    await ctx.close()

    # no celular: os blocos um embaixo do outro, os nomes em duas linhas, nada cortado nem fora da tela
    ctx, pg = await r.page(b, "cel", "light")
    await pg.set_viewport_size({"width": 390, "height": 844})
    await r.open(pg, "#/graficos", ".mscreen.charts")
    await pg.wait_for_selector(CARD)
    await pg.wait_for_timeout(300)
    r.check(await pg.evaluate(OVERFLOW), "390 px: nada passa da largura")
    r.eq((await pg.evaluate(LUGAR))[1:], [True, True, 0], "390 px: o Tokens por tipo embaixo, na largura toda, nada cortado")
    r.eq(await pg.evaluate(IGUAIS), [True] * 4, "390 px: as barras do mesmo tamanho, «NFC-e/NF-e» inteiro")
    r.eq(await pg.evaluate("[...document.querySelectorAll('#g-uso-ia .uso-tile .s')].map(s => s.innerHTML.includes('US$&nbsp;') && !s.innerHTML.includes('US$ '))"), [True, False, True],
         "390 px: o US$ junto do número embaixo dos quadros")
    r.check(not await pg.evaluate("[...document.querySelectorAll('#g-uso-ia .iag-bar')].some(b => b.getBoundingClientRect().width < 40)"), "390 px: as barras continuam à vista")
    r.check(await pg.evaluate("""() => [...document.querySelectorAll('#g-uso-ia *')].every(e => { const a = e.getBoundingClientRect(), c = document.querySelector('#g-uso-ia').getBoundingClientRect();
      return a.width === 0 || (a.left >= c.left - 1 && a.right <= c.right + 1); })"""), "390 px: nada sai do cartão")
    await foto(pg, "graficos-uso-ia-390")
    # 320 px (a largura da skill padroes-tela, medidas.md): nada passa da largura nem corta; os três quadros um embaixo do outro
    await pg.set_viewport_size({"width": 320, "height": 844})
    await pg.wait_for_timeout(400)
    r.eq(await pg.evaluate(LARGURA), {"passa": False, "fora": [], "cortados": []}, "320 px: nada passa da largura")
    r.eq(await pg.evaluate("[...document.querySelectorAll('#g-uso-ia .uso-tile :is(.k, .v, .s)')].filter(e => e.scrollWidth > e.clientWidth + 1).map(e => e.textContent)"), [],
         "320 px: nada cortado nos quadros")
    r.eq(await pg.evaluate("new Set([...document.querySelectorAll('#g-uso-ia .uso-tile')].map(t => Math.round(t.getBoundingClientRect().left))).size"), 1,
         "320 px: os quadros um embaixo do outro")
    await foto(pg, "graficos-uso-ia-320")
    # sem custo neste mês, sem o cartão (e sem a linha na Ordem dos cartões)
    uso(r, com_custo=False)
    await ctx.close()
    ctx, pg = await r.page(b, "cel", "dark")
    await r.open(pg, "#/graficos", ".mscreen.charts")
    await pg.wait_for_timeout(800)
    r.eq(await pg.locator(CARD).count(), 0, "sem custo no mês, sem o cartão")
    await pg.click(".mscreen.charts > .ordem-fim")
    await pg.wait_for_selector("dialog[open] .ord-linha")
    r.eq(await pg.locator('dialog[open] .ord-linha[data-id="uso_ia"]').count(), 0, "nem a linha dele na Ordem dos cartões")
    r.check(not [l for l in r.logs if "pageerror" in l], "sem erros na página (390)")
    await ctx.close()
    await b.close()


main("graficos_uso_ia", body)
