"""Mais › Configurações › Integrações > Uso da IA (Home Assistant de mentira): os números de hoje, 7 dias e do mês, os pedidos por dia
(tocar numa barra mostra o dia), os tipos, os últimos pedidos com erro e recusados pelo limite (no fim do cartão, com a seta
e o relógio do CorrerIA), e o link do consumo para OpenAI, Anthropic e Google (nenhuma nota quando não dá para saber o
provedor). 1.186.0: a ordem do cartão do CorrerIA (os números, as barras, Em 7 dias, o Custo pelo CorrerIA, as notas e os
Últimos pedidos), os vãos, os quadros e as linhas do custo e um print do cartão em 390 px."""
import json
import os
import time
from datetime import datetime
from zoneinfo import ZoneInfo

os.environ.setdefault("TZ", "America/Sao_Paulo")  # o servidor, este script e o Chromium no mesmo fuso
if hasattr(time, "tzset"):
    time.tzset()


def local(t):
    """A hora no fuso do TZ (no Windows, o time.localtime fica no fuso do aparelho)."""
    return datetime.fromtimestamp(t, ZoneInfo(os.environ["TZ"])).timetuple()


from e2e_lib import OVERFLOW, FakeHA, main  # noqa: E402

WEEKDAY = ["dom", "seg", "ter", "qua", "qui", "sex", "sáb"]
CALLS = [3, 0, 5, 1, 0, 2, 4]  # do mais antigo até hoje
KINDS = [{"catalogo": 3}, {}, {"fala": 2, "foto": 3}, {"busca": 1}, {}, {"foto": 2}, {"busca": 2, "foto": 1, "catalogo": 1}]
OPENAI = {"entity_id": "ai_task.openai_ai_task", "state": "unknown", "attributes": {"friendly_name": "OpenAI AI Task", "supported_features": 3}}
CLAUDE = {"entity_id": "ai_task.claude_ai_task", "state": "unknown", "attributes": {"friendly_name": "Claude AI Task", "supported_features": 3}}
# 1.186.0: o resumo dos Últimos pedidos (como o do CorrerIA) e a seta girada 90° com ele aberto
RESUMO = """(() => { const s = document.querySelector('#p-usage .uso-ult summary'), c = getComputedStyle(s), i = s.querySelectorAll('svg');
  return [c.display, c.listStyleType, c.fontWeight, i.length, i[0].innerHTML.includes('m9 18 6-6-6-6'), i[1].innerHTML.includes('M12 7v5l3 2'),
          getComputedStyle(i[0]).transform]; })()"""
GIROU = """() => { const m = getComputedStyle(document.querySelector('#p-usage .uso-ult summary svg')).transform.match(/matrix\\(([^,]+), ([^,]+), ([^,]+)/);
  return !!m && Math.abs(+m[1]) < 1e-6 && Math.abs(+m[2] - 1) < 1e-6 && Math.abs(+m[3] + 1) < 1e-6; }"""


def txt(s):
    return " ".join((s or "").replace("\xa0", " ").split())


def day(i, now=None):
    return time.strftime("%Y-%m-%d", local((now or time.time()) - i * 86400))


def label(d):
    """Como a tela escreve um dia que não é hoje: "Qua, 28/10"."""
    wd = WEEKDAY[(datetime.strptime(d, "%Y-%m-%d").weekday() + 1) % 7]
    return f"{wd[0].upper()}{wd[1:]}, {d[8:10]}/{d[5:7]}"


def usd(n):
    """Como a tela escreve um custo (o usdCurto do app.js)."""
    return "menos de US$\xa00,01" if 0 < n < 0.01 else "US$\xa0" + f"{round(n * 100) / 100:.2f}".replace(".", ",")


# 1.186.0: pedidos pelo CorrerIA com custo (hoje, menos de um centavo; ontem e há 4 dias, mais), por tipo
CUSTOS = {0: {"foto": (0.004, 3100)}, 1: {"busca": (0.3, 2600)}, 4: {"chat": (1.0, 120000), "foto": (0.25, 9000)}}
NOMES = {"foto": "Digitalizar com IA", "busca": "Buscar foto na internet", "chat": "Conversa por chat"}
# as partes do cartão, na ordem, e os vãos: o título de cada parte, a lista de tipos (nada encosta nela), as notas, os quadros
# e as linhas do custo
PARTES = """(() => { const s = document.querySelector('#p-usage [data-slot="usage"]'), cs = (e) => getComputedStyle(e);
  const notas = [...s.querySelectorAll('.uso-nota')];
  return { ordem: [...s.querySelectorAll('.uso-hist > *, .uso-cons > *')].map((e) => e.className), secs: [...s.querySelectorAll('.uso-sec')].map((e) => [e.textContent.trim(), cs(e).marginTop, cs(e).marginBottom, cs(e).fontWeight, !!e.querySelector('svg')]),
    notas: notas.map((n, i) => [cs(n).marginTop, cs(n).fontSize]),
    ult: cs(s.querySelector('.uso-ult')).marginTop,
    quadros: [...s.querySelectorAll('.uso-tile.din')].map((t) => [t.querySelector('.k').textContent, t.querySelector('.v').textContent, (t.querySelector('.s') || {}).textContent || '', cs(t.querySelector('.v')).fontSize, cs(t.querySelector('.v')).whiteSpace]),
    linhas: [...s.querySelectorAll('.uso-custo li')].map((li) => [li.querySelector('b').textContent, li.querySelector('.v').textContent, li.querySelector('.t').textContent]),
    jeito: (li => [cs(li).display, cs(li).paddingTop, cs(li).paddingBottom, cs(li).borderTopWidth, cs(li).fontSize, cs(li.querySelector('.v')).whiteSpace, cs(li.querySelector('.v')).textAlign,
      Math.abs(li.querySelector('.t').getBoundingClientRect().width - li.getBoundingClientRect().width) < 1,
      li.querySelector('b').getBoundingClientRect().left < li.querySelector('.v').getBoundingClientRect().left])(s.querySelector('.uso-custo li')) }; })()"""


def iso(t):
    return datetime.fromtimestamp(t).astimezone().isoformat(timespec="seconds")


def usage_file(entity):
    now = time.time()
    days = {}
    for k, (n, kinds) in enumerate(zip(CALLS, KINDS)):
        if not n:
            continue
        days[day(6 - k, now)] = {"calls": n, "tokens": n * 1200, "images": n, "seconds": n * 6.0, "errors": 1 if k == 2 else 0,
                                 "quota": 1 if k == 2 else 0, "kinds": kinds, "entities": {entity: n}}
    recent = [
        {"at": iso(now - 60), "kind": "foto", "entity": entity, "result": "ok", "seconds": 5.1, "tokens": 1300, "images": 1},
        {"at": iso(now - 86400), "kind": "catalogo", "entity": entity, "result": "cota", "seconds": 1.2, "tokens": 900, "images": 1},
        {"at": iso(now - 3 * 86400), "kind": "busca", "entity": entity, "result": "sem_busca", "seconds": 31.0, "tokens": 2600, "images": 0},
        {"at": iso(now - 4 * 86400), "kind": "fala", "entity": entity, "result": "formato", "seconds": 4.0, "tokens": 700, "images": 0},
        {"at": iso(now - 5 * 86400), "kind": "foto", "entity": entity, "result": "erro", "seconds": 2.0, "tokens": 400, "images": 1},
    ]
    return {"days": days, "recent": recent}, now


def com_custo(data, now):
    """1.186.0: o custo de cada dia e de cada tipo (o custo_tipos do record_usage) e o que a tela deve mostrar."""
    hoje = day(0, now)
    v = [0.0, 0.0, 0.0]
    tipos = {}
    for i, ts in CUSTOS.items():
        d = data["days"][day(i, now)]
        d["entities"] = {"correria.claude": d["calls"]}
        d["custo_usd"] = round(sum(u for u, _ in ts.values()), 6)
        d["custo_tipos"] = {k: {"usd": u, "tokens": n} for k, (u, n) in ts.items()}
        v[0] += d["custo_usd"] if i == 0 else 0
        v[1] += d["custo_usd"]
        if day(i, now)[:7] == hoje[:7]:
            v[2] += d["custo_usd"]
            for k, (u, n) in ts.items():
                y = tipos.setdefault(k, [0.0, 0])
                y[0], y[1] = y[0] + u, y[1] + n
    # 1.207.0: os dias só com o Claude do CorrerIA (sem o ias de cada tipo, como antes da 1.206.0) contam como Claude
    linhas = [[f"InventarIA: {NOMES[k]} (Claude)", usd(u), f"{round(n / 1000)} mil tokens"] for k, (u, n) in sorted(tipos.items(), key=lambda x: -x[1][0])]
    return v, linhas


async def body(r, p):
    ha = FakeHA()
    r.start(search=False, mock_ai=False, ha=ha)
    ha.media_root = r.app.path("media")
    path = r.app.path("data", "uso_ia.json")

    def write(entity):
        data, now = usage_file(entity)
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(data, f)
        os.replace(path + ".tmp", path)
        return now

    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "dark", accent="turquesa")

    async def panel():
        await r.open(pg, "#/config/integracoes", ".more-tabs")
        await pg.wait_for_selector(".uso-tiles", timeout=10000)

    async def help_text():  # 1.186.0: cada nota no seu parágrafo (.uso-nota, como no CorrerIA)
        return " | ".join(await pg.evaluate("[...document.querySelectorAll('#p-usage .uso-nota')].map(p => p.textContent.replace(/\\s+/g, ' ').trim())"))

    # -- sem uso ainda
    await panel()
    r.eq(await pg.evaluate("[...document.querySelectorAll('.uso-tile .v')].map(e => e.textContent)"), ["0", "0", "0"], "sem uso: zero hoje, em 7 dias e no mês")
    r.eq(await pg.locator(".uso-tipos").count(), 0, "sem uso: sem a lista de tipos")
    await pg.click(".uso-ult summary")
    r.eq((await pg.text_content(".uso-ult li")).strip(), "Nenhum pedido.", "sem uso: Nenhum pedido")
    r.eq(txt(await pg.text_content(".uso-ult summary")), "Últimos pedidos", "1.186.0: sem pedidos, sem o número")

    # -- uma semana de uso (OpenAI)
    ha.states = ha.states + [OPENAI]
    now = write("ai_task.openai_ai_task")
    await panel()
    tiles = await pg.evaluate("[...document.querySelectorAll('.uso-tile')].map(t => [t.querySelector('.k').textContent, t.querySelector('.v').textContent, t.querySelector('.s').textContent])")
    month = sum(n for k, n in enumerate(CALLS) if day(6 - k, now)[:7] == day(0, now)[:7])
    r.eq([t[:2] for t in tiles], [["Hoje", "4"], ["7 dias", "15"], ["Este mês", str(month)]], "chamadas de hoje, dos 7 dias e do mês")
    r.eq([tiles[0][2], tiles[1][2]], ["≈ 5 mil tokens", "1 recusado pelo limite"], "hoje: tokens estimados; 7 dias: o recusado pelo limite")
    heights = await pg.evaluate("[...document.querySelectorAll('.uso-bar i')].map(i => i.style.height)")
    r.eq(heights, ["60%", "0%", "100%", "20%", "0%", "40%", "80%"], "uma barra por dia, do tamanho das chamadas (o maior dia é a barra cheia)")
    r.eq(await pg.evaluate("[...document.querySelectorAll('.uso-dias span')].map(s => s.textContent)"),
         [WEEKDAY[(datetime.strptime(day(i, now), "%Y-%m-%d").weekday() + 1) % 7] for i in range(6, 0, -1)] + ["hoje"], "embaixo, o dia da semana; o último é hoje")
    r.eq(await pg.get_attribute(".uso-bar:last-child", "aria-pressed"), "true", "hoje vem escolhido")
    r.eq(" ".join((await pg.text_content(".uso-cap")).split()), "Hoje: 4 pedidos.", "e a legenda diz o de hoje")
    r.eq(await pg.get_attribute(".uso-chart", "aria-label"), "Pedidos à IA nos últimos 7 dias", "1.186.0: pedidos, não chamadas")
    await pg.locator(".uso-bar").nth(2).click()
    r.eq(" ".join((await pg.text_content(".uso-cap")).split()), f"{label(day(4, now))}: 5 pedidos, 1 com erro, 1 recusado pelo limite.", "tocar num dia mostra os pedidos, o erro e o recusado pelo limite")
    r.eq(await pg.evaluate("[...document.querySelectorAll('.uso-bar')].map(b => b.getAttribute('aria-pressed'))"),
         ["false", "false", "true", "false", "false", "false", "false"], "e só ele fica marcado")
    await pg.locator(".uso-bar").nth(1).click()
    r.eq(" ".join((await pg.text_content(".uso-cap")).split()), f"{label(day(5, now))}: 0 pedidos.", "um dia sem uso: 0 pedidos")
    # 1.206.0 (o dono: "tirar fora esse em 7 dias de todos os apps"): sem a lista dos tipos da semana
    r.eq(await pg.locator(".uso-tipos").count(), 0, "1.206.0: sem o Em 7 dias")
    r.eq(await pg.evaluate("document.querySelector('.uso-ult').open"), False, "Últimos pedidos começa fechado")
    # 1.186.0 (o dono: "esse ultimas chamadas está fora do padrão do correria, alem disso deixa ele lá no final, abaixo do
    # ultimo texto informativo"): o último do cartão, depois da nota; a seta (que gira ao abrir) e o relógio do CorrerIA
    # 1.212.0: o histórico numa coluna (.uso-hist) e os Últimos pedidos na outra (.uso-cons); no celular, um embaixo do outro
    r.eq(await pg.evaluate("(d => [d.parentElement.className, d.parentElement.previousElementSibling.className, d.parentElement.previousElementSibling.lastElementChild.className, d.nextElementSibling])(document.querySelector('#p-usage .uso-ult'))"),
         ["uso-cons", "uso-hist", "uso-onde", None], "Últimos pedidos: o último do cartão, logo depois das notas")
    # 1.206.0 (o dono: "coloca isso dentro de uma sessão de informação retrátil para não aparecer sempre sem necessidade")
    r.eq(await pg.evaluate("(d => [d.open, d.querySelector('summary').textContent.trim()])(document.querySelector('#p-usage .uso-onde'))"),
         [False, "Onde ver o consumo e o saldo"], "as notas na dobra Onde ver, fechada de início")
    r.eq(txt(await pg.text_content(".uso-ult summary")), "Últimos pedidos (5)", "com o número entre parênteses")
    r.eq(await pg.evaluate(RESUMO), ["inline-flex", "none", "600", 2, True, True, "none"], "a seta e o relógio do CorrerIA, sem o triângulo")
    await pg.click(".uso-ult summary")
    await pg.wait_for_function(GIROU)
    await pg.locator(".uso-bar").nth(2).click()
    r.eq(await pg.evaluate("document.querySelector('.uso-ult').open"), True, "tocar num dia redesenha o cartão: os Últimos pedidos continuam abertos")
    rows = await pg.evaluate("[...document.querySelectorAll('.uso-ult li')].map(li => [li.querySelector('b').textContent, li.querySelector('span').textContent, (li.querySelector('.r-erro') || {}).textContent || '', li.querySelector('.t').textContent])")
    r.eq([x[:3] for x in rows], [["Digitalizar com IA", "OpenAI AI Task", ""], ["Catalogar itens", "OpenAI AI Task", "recusado pelo limite"],
                                ["Buscar foto na internet", "OpenAI AI Task", "sem busca na web"], ["Falar os itens", "OpenAI AI Task", "fora do formato"],
                                ["Digitalizar com IA", "OpenAI AI Task", "erro"]], "últimas chamadas: o tipo, a IA pelo nome e o que deu errado")
    hm = lambda t: time.strftime("%H:%M", local(t))  # noqa: E731
    r.eq(rows[0][3], f"5,1 s · ≈ 1 mil tokens · 1 imagem · hoje {hm(now - 60)}", "tempo, tokens, imagem e hora de hoje")
    r.eq(rows[1][3], f"1,2 s · ≈ 900 tokens · 1 imagem · ontem {hm(now - 86400)}", "a de ontem diz ontem")
    d3 = day(3, now)
    r.eq(rows[2][3], f"31 s · ≈ 3 mil tokens · {d3[8:10]}/{d3[5:7]} {hm(now - 3 * 86400)}", "a mais antiga diz o dia; sem imagem, não fala de imagem")
    t = await help_text()
    r.eq(t, "OpenAI: veja o consumo e o custo em platform.openai.com/usage.", "OpenAI: o link do consumo da OpenAI (1.186.0: a frase do CorrerIA)")
    a = await pg.evaluate("(a => [a.href, a.target, a.rel])(document.querySelector('#p-usage .uso-nota a'))")
    r.eq(a, ["https://platform.openai.com/usage", "_blank", "noopener noreferrer"], "o link abre fora do app")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    await pg.evaluate("document.querySelector('#p-usage').scrollIntoView()")
    await r.shot(pg, "uso-openai")
    # 1.186.0 (o dono: "organizar isso aqui, olha a zona"): sem custo, nada do custo; o título Em 7 dias com os tipos
    r.eq(await pg.evaluate("[...document.querySelectorAll('#p-usage .uso-hist > *, #p-usage .uso-cons > *')].map(e => e.className)"),
         ["uso-tiles", "uso-chart", "uso-dias", "uso-cap", "uso-onde", "uso-ult"], "sem custo: os números, as barras, as notas e os Últimos pedidos")

    # -- 1.186.0: os pedidos pelo CorrerIA com custo: o Custo pelo CorrerIA em quadros e a lista do mês por tipo
    data, now = usage_file("correria.claude")
    valores, linhas = com_custo(data, now)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(data, f)
    os.replace(path + ".tmp", path)
    await panel()
    p = await pg.evaluate(PARTES)
    nn = len(p["notas"])
    r.eq(p["ordem"], ["uso-tiles", "uso-chart", "uso-dias", "uso-cap", "uso-sec", "uso-tiles", "alto-lista uso-agrupar", "uso-custo", "uso-onde", "uso-ult"],
         "a ordem do CorrerIA: os números, as barras, os dias, a linha do dia, o custo (1.206.0: com o Agrupar por), as notas e os Últimos pedidos")
    r.eq(p["secs"], [["Custo pelo CorrerIA", "16px", "8px", "600", True]], "a parte com o título, o ícone e o vão (16 em cima, 8 embaixo)")
    r.eq(p["quadros"], [["Hoje", "US$\xa00", "menos de 1 centavo", "20px", "nowrap"], ["7 dias", usd(valores[1]), "", "20px", "nowrap"], ["Este mês", usd(valores[2]), "", "20px", "nowrap"]],
         "os três quadros do custo, como os de cima (20 px, sem quebrar); abaixo de um centavo, US$ 0 e menos de 1 centavo")
    r.eq(p["linhas"], linhas, "a lista do mês por tipo: o nome, o custo e os tokens, do mais caro ao mais barato")
    r.eq(p["jeito"], ["grid", "8px", "8px", "1px", "14px", "nowrap", "right", True, True], "cada linha: o nome à esquerda, o valor à direita sem quebrar, os tokens na largura toda")
    notas = (await help_text()).split(" | ")
    # 1.205.0 (o dono: "A lista é deste mês. O CorrerIA estima o custo… pode tirar isso de todos os apps"): só a do CorrerIA
    r.eq(notas[:1], ["Claude e Gemini pelo CorrerIA: o consumo e o custo ficam no Uso da IA do CorrerIA; o limite de cada app, em Chaves para os apps."],
         "sem a nota da lista; a do CorrerIA")
    r.check(not any("deste mês" in n or "estima o custo" in n for n in notas), f"1.205.0: nenhuma nota do custo estimado ({notas})")
    r.eq(p["notas"], [["4px", "13px"]] * nn, "as notas no mesmo jeito: 4 px em cima (dentro da dobra), 13 px")
    r.eq(p["ult"], "10px", "os Últimos pedidos com 10 px em cima")
    # 1.187.0 (o dono: «Pode colocar o mês»): com o precos_de do CorrerIA no dia, a nota diz o mês da tabela de preços
    data["days"][max(k for k in data["days"] if k[:7] == day(0, now)[:7])]["precos_de"] = "2026-11"
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(data, f)
    os.replace(path + ".tmp", path)
    await panel()
    r.check("preços de" not in await help_text(), "1.205.0: nem com o mês dos preços a nota volta")
    # 1.206.0 (o dono, com o print do Custo pelo CorrerIA: "as opções de agrupar que ficaram excelentes no correria também
    # precisam estar aqui… claro que aqui onde for por App não precisa"): Tipo e IA, Tipo e IA, com quantos pedidos
    k4 = day(4, now)
    if k4[:7] == day(0, now)[:7]:
        data["days"][k4]["custo_tipos"]["chat"] = {"usd": 1.0, "tokens": 120000, "chamadas": 3, "ias": {"claude": {"usd": 0.7, "tokens": 80000, "chamadas": 2},
                                                                                                      "gemini": {"usd": 0.3, "tokens": 40000, "chamadas": 1}}}
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(data, f)
        os.replace(path + ".tmp", path)
        await panel()
        nomes = lambda: pg.evaluate("[...document.querySelectorAll('#p-usage .uso-custo li b')].map(b => b.textContent)")  # noqa: E731
        r.eq(await pg.evaluate("[...document.querySelectorAll('#p-usage .uso-agrupar .agrupar-seg button')].map(b => b.textContent.trim())"), ["Tipo e IA", "Tipo", "IA"],
             "1.206.0: o Agrupar por sem o App")
        r.check("InventarIA: Conversa por chat (Claude)" in await nomes() and "InventarIA: Conversa por chat (Gemini)" in await nomes(), f"Tipo e IA: cada tipo com a IA ({await nomes()})")
        r.check(any("· 2 pedidos" in t for t in await pg.evaluate("[...document.querySelectorAll('#p-usage .uso-custo li .t')].map(t => t.textContent)")), "com quantos pedidos")
        await pg.evaluate("document.querySelector('#p-usage .uso-agrupar').scrollIntoView({ block: 'center' })")  # à vista, como quem toca
        y0 = await pg.evaluate("document.querySelector('#p-usage .uso-agrupar').getBoundingClientRect().top")
        await pg.click('#p-usage [data-uso-por="ia"]')
        await pg.wait_for_selector('#p-usage [data-uso-por="ia"][aria-pressed="true"]')
        ns = await nomes()
        r.check("Claude pelo CorrerIA" in ns and "Gemini pelo CorrerIA" in ns and ns.index("Claude pelo CorrerIA") < ns.index("Gemini pelo CorrerIA"),
                f"IA: o Claude e o Gemini, do maior custo para o menor ({ns})")
        y1 = await pg.evaluate("document.querySelector('#p-usage .uso-agrupar').getBoundingClientRect().top")
        r.check(abs(y1 - y0) < 2, f"trocar não mexe na rolagem ({y0} → {y1})")
        await pg.click('#p-usage [data-uso-por="tipo"]')
        await pg.wait_for_selector('#p-usage [data-uso-por="tipo"][aria-pressed="true"]')
        r.check("InventarIA: Conversa por chat" in await nomes() and not any("(Claude)" in n for n in await nomes()), f"Tipo: sem a IA ({await nomes()})")
        r.check("tipo" in await pg.evaluate("Object.keys(localStorage).filter(k => k.includes('inv-uso-por') && !k.includes('fechado')).map(k => localStorage.getItem(k)).join()"), "o aparelho lembra o Tipo")
        await pg.click("#p-usage .uso-agrupar .agrupar-l")
        await pg.wait_for_selector("#p-usage .uso-agrupar .agrupar.fechado")
        r.eq(txt(await pg.text_content("#p-usage .uso-agrupar .agrupar-val")), "· Tipo", "fechado, o escolhido ao lado")
        await pg.click("#p-usage .uso-agrupar .agrupar-l")
        await pg.click('#p-usage [data-uso-por="linha"]')
        await pg.wait_for_selector('#p-usage [data-uso-por="linha"][aria-pressed="true"]')
        await pg.locator("#p-usage").screenshot(path=r.shot_path("uso-agrupar-1206"))
    r.check(await pg.evaluate(OVERFLOW), "com o custo: sem rolagem para o lado")
    # o print do cartão em 390 px (o _revisao/prints/inventaria-uso-390.png sai daqui)
    await pg.set_viewport_size({"width": 390, "height": 1400})
    await pg.locator("#p-usage").screenshot(path=r.shot_path("uso-390"))
    await pg.set_viewport_size({"width": 384, "height": 854})
    data, now = usage_file("ai_task.openai_ai_task")
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(data, f)
    os.replace(path + ".tmp", path)

    # -- Anthropic e Google, pela IA que foi usada
    ha.states = ha.states + [CLAUDE]
    write("ai_task.claude_ai_task")
    await panel()
    t = await help_text()
    r.check(t.startswith("Claude: veja o consumo e o custo no Claude Console. O saldo fica em Billing."), f"Claude: o Claude Console e o saldo ({t[:80]})")
    r.eq(await pg.evaluate("[...document.querySelectorAll('#p-usage .uso-nota a')].map(a => a.getAttribute('href'))"), ["https://platform.claude.com/usage", "https://platform.claude.com/settings/billing"], "que levam ao uso e ao saldo dos créditos")
    write("ai_task.google_ai_task")
    await panel()
    t = await help_text()
    r.eq(t, "Gemini: veja o consumo e o limite no Google AI Studio, em Dashboard › Usage. O saldo fica em Billing.",
         "1.186.0: Google: o AI Studio (não o Cloud Console), o consumo, o limite e o saldo")
    r.eq(await pg.get_attribute("#p-usage .uso-nota a", "href"), "https://aistudio.google.com/", "que leva ao Google AI Studio")
    # 1.79.0: uma IA para conversar (Google) e outra nas chamadas (Claude): uma linha de cada, com o link de cada uma
    write("ai_task.claude_ai_task")
    r.api("PUT", "api/settings", {"ai_chat": "ai_task.google_ai_task"})
    await pg.reload()
    await panel()
    linhas = (await help_text()).split(" | ")
    r.check(len(linhas) == 2 and linhas[0].startswith("Gemini: veja o consumo e o limite no Google AI Studio") and linhas[1].startswith("Claude: veja o consumo e o custo no Claude Console"),
            f"duas IAs em uso: o consumo de cada uma, cada uma no seu parágrafo ({linhas})")
    r.eq(await pg.evaluate("[...document.querySelectorAll('#p-usage .uso-nota')].map(n => getComputedStyle(n).marginTop)"), ["4px", "4px"], "1.206.0: as notas no Onde ver, 4 px entre elas")
    r.eq(await pg.locator("#p-usage .uso-nota a").count(), 3, "com os links das duas")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    await pg.evaluate("document.querySelector('#p-usage').scrollIntoView()")
    await r.shot(pg, "uso-duas-ias")
    r.api("PUT", "api/settings", {"ai_chat": ""})
    await pg.reload()

    # -- usou a IA padrão: o provedor vem das IAs do Home Assistant, se houver um só
    write("padrão do Home Assistant")
    await panel()
    r.eq(await pg.locator("#p-usage .uso-nota").count(), 0, "1.186.0: IAs de vários provedores: nenhuma nota (saiu a que não dizia onde)")
    r.eq(await pg.evaluate("document.querySelector('#p-usage .uso-hist').lastElementChild.className"), "uso-cap", "1.206.0: sem os tipos (estão no Agrupar por), os Últimos pedidos logo depois do limite")
    ha.states = [s for s in ha.states if not s["entity_id"].startswith(("ai_task.", "conversation.google"))] + [CLAUDE]
    await panel()
    r.check((await help_text()).startswith("Claude: veja o consumo e o custo no Claude Console"), "só a Anthropic no Home Assistant: o link dela")
    await ctx.close()

    # -- chamadas de verdade entram na hora: erro e cota
    ha.states = [s for s in ha.states if s["entity_id"] != CLAUDE["entity_id"]] + [{
        "entity_id": "ai_task.google_ai_task", "state": "unknown", "attributes": {"friendly_name": "Google AI Task", "supported_features": 3}}]
    photo = next(i["photos"][0] for i in r.data()["items"] if i["photos"])
    ctx, pg = await r.page(b, "pc", "light", accent="azul")
    ha.ai_error = (500, "Erro inesperado no modelo")
    r.app.post("api/ai/identify", {"file": photo, "mode": "single"})
    await panel()
    tile = await pg.evaluate("(t => [t.querySelector('.v').textContent, t.querySelector('.s').textContent])(document.querySelector('.uso-tile'))")
    r.eq(tile, ["5", "1 com erro"], "uma leitura que deu erro: 5 hoje, 1 com erro")
    ha.ai_error = (500, "429 RESOURCE_EXHAUSTED")
    r.app.post("api/ai/identify", {"file": photo, "mode": "multi"})
    await panel()
    tile = await pg.evaluate("(t => [t.querySelector('.v').textContent, t.querySelector('.s').textContent])(document.querySelector('.uso-tile'))")
    r.eq(tile, ["6", "1 recusado pelo limite"], "e uma recusada pelo limite: aparece no lugar do erro")
    motivos = await pg.evaluate("[...document.querySelectorAll('.uso-ult li')].slice(0, 3).map(l => l.querySelector('.uso-motivo')?.textContent || '')")
    r.eq(motivos, ["500: 429 RESOURCE_EXHAUSTED", "500: Erro inesperado no modelo", ""], "1.216.0: o texto técnico da falha fica aqui, só nos pedidos que falharam")
    # 1.212.0 (o dono: "Uso da IA nas configurações deixar em uma linha só ela inteira separando histórico e consultas em 2
    # colunas"): no computador, o cartão na largura toda das Configurações, o histórico à esquerda e os Últimos pedidos à
    # direita, abertos de início, com o vão de 18 px
    lay = await pg.evaluate("""() => { const c = document.querySelector('#p-usage'), g = c.parentElement.getBoundingClientRect(), b = c.getBoundingClientRect();
      const h = c.querySelector('.uso-hist').getBoundingClientRect(), u = c.querySelector('.uso-cons').getBoundingClientRect();
      return [Math.round(b.width - g.width), Math.round(u.left - h.right), Math.round(h.top - u.top), Math.abs(h.width - u.width) <= 1, c.querySelector('.uso-ult').open]; }""")
    r.eq(lay, [0, 18, 0, True, True], "computador: o Uso da IA na largura toda, o histórico e os Últimos pedidos lado a lado, abertos")
    first = await pg.evaluate("[...document.querySelector('.uso-ult li').children].map(e => e.textContent.trim()).slice(0, 3)")
    r.eq(first, ["Catalogar itens", "Padrão do Home Assistant", "recusado pelo limite"], "o último pedido fica em primeiro, com a IA padrão")
    await pg.evaluate("document.querySelector('#p-usage').scrollIntoView()")
    await r.shot(pg, "uso-computador")
    await ctx.close()

    # celular estreito: o painel cabe
    ctx, pg = await r.page(b, "estreito", "light")
    await panel()
    await pg.click(".uso-ult summary")
    r.check(await pg.evaluate(OVERFLOW), "celular de 320 px: sem rolagem para o lado")
    await pg.evaluate("document.querySelector('#p-usage').scrollIntoView()")
    await r.shot(pg, "uso-estreito", full_page=False)
    await ctx.close()
    await b.close()
    ha.stop()


main("uso_ia", body)
