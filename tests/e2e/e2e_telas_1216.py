"""1.216.0 (a revisão final): as telas que cortavam nomes e valores. A barra do computador com um cômodo de nome comprido; as Vendas e
as linhas à venda nas duas colunas; o Selecionar, com o círculo na coluna dele; a faixa de alerta e a lista do ResolvIA com a cor de
ler; o Relatório em blocos no celular; os números do Resumo na letra que cabe; os Cômodos num cartão, com o nome em cima; o Quem
recebe na medida do botão de escolha e a última escolha, sozinha na linha, até a borda. Tudo com dados inventados."""
import json
import os

import e2e_lib
from e2e_lib import OVERFLOW, TMP, FakeHA, main

e2e_lib.SIZES.update(c360=(360, 780, True), c390=(390, 844, True), t1000=(1000, 800, False))
LONGO = "Quarto de hóspedes, escritório da Ana e depósito das caixas"
CELS = ("estreito", "c360", "c390")
# o contraste do texto de cada seletor com o fundo dele (o primeiro com cor, subindo; um fundo que deixa ver o de trás conta por cima
# dele), como o WCAG manda
CONTRASTE = """(sels) => { const cor = (s) => { const c = document.createElement('canvas').getContext('2d', { willReadFrequently: true }); c.fillStyle = s; c.fillRect(0, 0, 1, 1); return [...c.getImageData(0, 0, 1, 1).data]; };
  const lum = ([r, g, b]) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const fundo = (e) => { const c = document.createElement('canvas').getContext('2d', { willReadFrequently: true }), pilha = []; for (let p = e; p; p = p.parentElement) pilha.unshift(getComputedStyle(p).backgroundColor);
    c.fillStyle = '#fff'; c.fillRect(0, 0, 1, 1); for (const f of pilha) { c.fillStyle = f; c.fillRect(0, 0, 1, 1); } return [...c.getImageData(0, 0, 1, 1).data]; };
  return sels.map((s) => { const e = [...document.querySelectorAll(s)].find((x) => x.getClientRects().length); if (!e) return null;
    const [a, b] = [lum(cor(getComputedStyle(e).color)), lum(fundo(e))].sort((x, y) => y - x); return Math.round((a + 0.05) / (b + 0.05) * 10) / 10; }); }"""
# as linhas de item à vista: o nome, a largura dele, a da linha e a do lugar que a lista dá (o cartão, sem o espaço de dentro)
LINHAS = """(raiz) => [...document.querySelectorAll(raiz + ' .ilist > li')].filter((l) => l.getClientRects().length).map((l) => { const r = (e) => e.getBoundingClientRect(), n = l.querySelector('.nm'), i = l.querySelector('.irow');
  return { nome: n.textContent.trim(), ib: Math.round(r(l.querySelector('.ib')).width), li: Math.round(r(l).width), lista: Math.round(r(l.parentElement).width), cortado: n.scrollHeight > n.clientHeight + 1,
    sozinho: l.parentElement.children.length === 1, venda: !!l.querySelector('.vacts'), direita: Math.round(r(l.parentElement).right - Math.max(...[...l.children].map((c) => r(c).right))) }; })"""
# o Selecionar: cada linha com o círculo, a foto, o nome e o valor, um do lado do outro, dentro da linha
SELECIONA = """() => [...document.querySelectorAll('.irow.selr')].filter((l) => l.getClientRects().length).map((l) => { const r = (e) => e.getBoundingClientRect(), pk = r(l.querySelector('.pk')), th = r(l.querySelector('.thumb')),
  ib = r(l.querySelector('.ib')), v = r(l.querySelector('.iv')), li = r(l), n = l.querySelector('.nm'), s = getComputedStyle(l);
  return { id: l.dataset.id, circulo: [Math.round(pk.width), Math.round(pk.height)], vao: Math.round(th.left - pk.right), esq: Math.round(pk.left - li.left), dir: Math.round(li.right - v.right), nome: Math.round(ib.width),
    fora: pk.left < li.left || v.right > li.right + 0.5 || pk.top < li.top, palavra: n.scrollWidth > n.clientWidth + 1, raio: parseFloat(s.borderTopLeftRadius), fundo: s.backgroundColor, on: l.getAttribute('aria-pressed') === 'true' }; })"""
# um número do Resumo: a letra, as linhas dele e se o nome ou o número foi cortado
NUMEROS = """(raiz) => [...document.querySelectorAll(raiz + ' .kpi')].map((k) => { const b = k.querySelector(':scope > b'), t = k.querySelector('.kpi-t'), s = getComputedStyle(b);
  return [t.textContent, b.textContent.replace(/\\u00a0/g, ' '), Math.round(parseFloat(s.fontSize) * 10) / 10, Math.round(b.getBoundingClientRect().height / parseFloat(s.lineHeight)),
    b.scrollWidth > b.clientWidth + 1 || t.scrollWidth > t.clientWidth + 1 || t.scrollHeight > t.clientHeight + 2]; })"""
MEDIDA = """(sel) => { const c = getComputedStyle(document.querySelector(sel)); return ['minHeight', 'borderTopWidth', 'borderTopLeftRadius', 'fontSize', 'fontWeight', 'paddingLeft', 'columnGap'].map((k) => c[k]); }"""
# numa grade: quantas escolhas em cada linha e o vão que sobra à direita da última
GRADE = """(sel) => { const g = document.querySelector(sel), f = [...g.children].filter((x) => x.getClientRects().length), tops = {}; for (const x of f) { const t = Math.round(x.getBoundingClientRect().top); tops[t] = (tops[t] || 0) + 1; }
  return { linhas: Object.keys(tops).sort((a, b) => a - b).map((t) => tops[t]), vao: Math.round(g.getBoundingClientRect().right - f[f.length - 1].getBoundingClientRect().right), larguras: [...new Set(f.map((x) => Math.round(x.getBoundingClientRect().width)))] }; }"""


def nfe(chave, loja, itens):
    dets = "".join(f'<det nItem="{i}"><prod><cProd>{i}</cProd><cEAN>SEM GTIN</cEAN><xProd>{n}</xProd><uCom>UN</uCom><qCom>1</qCom><vUnCom>{v:.2f}</vUnCom><vProd>{v:.2f}</vProd></prod></det>'
                   for i, (n, v) in enumerate(itens, 1))
    return (f'<?xml version="1.0" encoding="UTF-8"?><nfeProc xmlns="http://www.portalfiscal.inf.br/nfe" versao="4.00"><NFe><infNFe Id="NFe{chave}" versao="4.00">'
            f'<ide><nNF>1</nNF><serie>1</serie><dhEmi>2026-12-16T10:15:00-03:00</dhEmi></ide><emit><CNPJ>12345678000190</CNPJ><xNome>{loja}</xNome></emit>{dets}'
            f'<total><ICMSTot><vNF>{sum(v for _n, v in itens):.2f}</vNF></ICMSTot></total></infNFe></NFe></nfeProc>')


async def barra_lateral(r, b):
    """Um cômodo de nome comprido não empurra os valores para fora da barra."""
    for tam in ("t1000", "pc", "largo"):
        ctx, pg = await r.page(b, tam, "dark")
        await r.open(pg, "#/", "#side .side-room")
        m = await pg.evaluate("""() => { const s = document.querySelector('.side-rooms').getBoundingClientRect(), l = [...document.querySelectorAll('.side-room')];
          return { fora: l.filter((x) => x.getBoundingClientRect().right > s.right + 0.5).length, dir: [...new Set(l.map((x) => Math.round(s.right - x.lastElementChild.getBoundingClientRect().right)))],
            longo: l.map((x) => [...x.querySelectorAll('*')].find((e) => e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).textOverflow === 'ellipsis')).filter(Boolean).length }; }""")
        r.eq([m["fora"], len(m["dir"])], [0, 1], f"[{tam}] nenhum cômodo passa da barra, e os valores ficam numa coluna só ({m})")
        r.check(m["dir"][0] >= 0 and m["longo"] >= 1, f"[{tam}] o nome comprido termina em «…» ({m})")
        await ctx.close()


async def vendas(r, b, itens):
    for iid in itens:
        r.api("PUT", f"api/items/{iid}", {"sale": True})
    for tam in ("pc", "largo"):
        ctx, pg = await r.page(b, tam, "dark")
        await r.open(pg, "#/vendas", ".mscreen.vendas .irow")
        ls = await pg.evaluate(LINHAS, ".mscreen.vendas")
        r.check(len(ls) == len(itens) and all(x["li"] >= x["lista"] - 2 for x in ls), f"[{tam}] Vendas: cada item na largura toda do cartão ({ls})")
        r.check(all(x["ib"] >= 160 and not x["cortado"] for x in ls), f"[{tam}] Vendas: o nome inteiro")
        await r.shot(pg, f"vendas-{tam}")
        for tela, raiz in (("#/itens", "#results"), ("#/c/sala", "#zones")):
            await r.open(pg, tela, f"{raiz} .ia-li")
            ls = await pg.evaluate(LINHAS, raiz)
            vs = [x for x in ls if x["venda"]]
            r.check(vs and all(x["ib"] >= 160 and not x["cortado"] for x in vs), f"[{tam}] {tela}: o nome do item à venda com lugar ({vs})")
            r.check(any(x["li"] < x["lista"] * 0.6 for x in ls), f"[{tam}] {tela}: as duas colunas continuam")
            r.check(all(x["li"] >= x["lista"] - 2 for x in ls if x["sozinho"]), f"[{tam}] {tela}: um item sozinho no grupo usa a largura toda")
        r.check(await pg.evaluate(OVERFLOW), f"[{tam}] nada passa da largura")
        await ctx.close()


async def selecionar(r, b):
    for tam, tema in (("estreito", "dark"), ("c390", "light"), ("c390", "dark"), ("pc", "light")):
        ctx, pg = await r.page(b, tam, tema)
        await r.open(pg, "#/itens", "#results .irow")
        await pg.locator('[data-act="sel-start"]').first.click()
        await pg.wait_for_selector(".irow.selr")
        for k in (0, 1, 14):  # a 15ª também: da 13ª em diante a linha é desenhada à parte e cortava o que passava da borda
            x = pg.locator(".irow.selr").nth(k)
            await x.scroll_into_view_if_needed()
            await x.click()
        ls = await pg.evaluate(SELECIONA)
        perto = [ls[0], ls[1], ls[14]]
        r.check(all(x["circulo"] == [26, 26] and x["vao"] >= 8 and x["esq"] >= 6 and x["dir"] >= 6 and not x["fora"] for x in perto), f"[{tam} {tema}] o círculo de 26 px antes da foto, dentro da linha ({perto})")
        r.check(len({x["esq"] for x in ls}) == 1, f"[{tam} {tema}] os círculos numa coluna só")
        r.check(all(x["nome"] >= (110 if tam == "estreito" else 120) and not x["palavra"] for x in perto), f"[{tam} {tema}] o nome com lugar")
        r.check(all(x["on"] and x["raio"] >= 10 and x["fundo"] not in ("rgba(0, 0, 0, 0)", "transparent") for x in perto), f"[{tam} {tema}] a linha marcada com o fundo clarinho e os cantos redondos")
        r.check(await pg.evaluate(OVERFLOW), f"[{tam} {tema}] nada passa da largura")
        await r.shot(pg, f"selecionar-{tam}-{tema}")
        await ctx.close()


async def alerta(r, b):
    """A nota lida e não lançada, na janela da Nota fiscal: o texto da faixa se lê nos dois temas."""
    chave = "42261212345678000190650020000123451000123456"
    r.api("POST", "api/nfce/ler", {"conteudo": nfe(chave, "Mercado de Exemplo", [("ARROZ BRANCO 5KG", 27.9), ("SABAO EM PO 1KG", 14.9)])})
    for tema in ("light", "dark"):
        ctx, pg = await r.page(b, "c390", tema)
        await r.open(pg, "#/", "#view .sec")
        await pg.click('.tabbar [data-act="add-menu"]')
        await pg.locator("dialog[open]", has_text="Nota fiscal").get_by_text("Nota fiscal").first.click()
        await pg.wait_for_selector(".nfce-pend summary")
        c = await pg.evaluate(CONTRASTE, [".nfce-pend .av-t", ".nfce-pend .av-n"])
        r.check(all(x and x >= 7 for x in c), f"[{tema}] Pendentes de lançamento e a contagem com contraste ({c})")
        ic, texto = await pg.evaluate("() => ['.nfce-pend > summary > .ic', '.nfce-pend .av-t'].map((s) => getComputedStyle(document.querySelector(s)).color)")
        r.check(ic != texto, f"[{tema}] o âmbar fica no ícone ({ic}, {texto})")
        await r.shot(pg, f"nota-pendente-{tema}")
        await ctx.close()


async def relatorio(r, b):
    for tam in CELS:
        ctx, pg = await r.page(b, tam, "light")
        await r.open(pg, "#/relatorio", ".rep-room")
        m = await pg.evaluate("""() => { const r = (e) => e.getBoundingClientRect(), t = [...document.querySelectorAll('.rep-room')], um = (l) => { const c = r(l.querySelector('.c')), n = r(l.querySelector('.n')), v = r(l.querySelector('.v'));
            return { nome: Math.round(n.width), linha: Math.round(r(l).width), embaixo: n.top >= c.bottom - 1, valor: Math.abs(v.top - c.top) < 12 && Math.round(r(l).right - v.right), cortado: [...l.querySelectorAll('td')].some((d) => d.scrollWidth > d.clientWidth + 1) }; };
          return { linhas: t.flatMap((s) => [...s.querySelectorAll('tbody tr')].map(um)), fotos: t.map((s) => [!!s.querySelector('td.t'), !!s.querySelector('td.t img')]), cabeca: r(document.querySelector('.rtable thead')).height,
            um: [...document.querySelectorAll('.rtable .q')].filter((q) => q.textContent === '1' && q.getClientRects().length).length, dois: [...document.querySelectorAll('.rtable .q')].filter((q) => q.textContent !== '1' && q.getClientRects().length).length }; }""")
        ls = m["linhas"]
        r.check(ls and all(x["embaixo"] and x["valor"] is not False and x["valor"] <= 1 and not x["cortado"] for x in ls), f"[{tam}] cada item é um bloco: o código e o valor em cima, o nome embaixo, inteiro ({[x for x in ls if x['cortado'] or not x['embaixo']][:3]})")
        r.check(min(x["nome"] for x in ls) >= 190, f"[{tam}] o nome na largura toda ({min(x['nome'] for x in ls)} px)")
        r.check(all(coluna == tem for coluna, tem in m["fotos"]), f"[{tam}] o cômodo sem foto, sem a coluna dela ({m['fotos']})")
        r.eq([m["cabeca"], m["um"]], [1, 0], f"[{tam}] sem a linha dos nomes das colunas nem a quantidade de um só")
        r.check(m["dois"] >= 1, f"[{tam}] a quantidade de mais de um aparece")
        r.check(await pg.evaluate(OVERFLOW), f"[{tam}] nada passa da largura")
        await pg.locator(".rep-room").first.scroll_into_view_if_needed()
        await r.shot(pg, f"relatorio-{tam}")
        await ctx.close()
    ctx, pg = await r.page(b, "pc", "light")
    await r.open(pg, "#/relatorio", ".rep-room")
    r.eq(await pg.evaluate("[...document.querySelectorAll('.rtable, .rtable tbody tr, .rtable td.n')].slice(0, 3).map((e) => getComputedStyle(e).display)"), ["table", "table-row", "table-cell"], "[pc] no computador, a tabela de sempre")
    r.eq(await pg.evaluate("[...document.querySelector('.rtable thead').querySelectorAll('th')].at(-1).textContent"), "Valor", "[pc] com os nomes das colunas")
    await ctx.close()


async def numeros(r, b):
    """Os números com o patrimônio de sete algarismos: inteiros, numa linha, todos do mesmo tamanho."""
    for tam in CELS + ("t1000", "pc"):
        ctx, pg = await r.page(b, tam, "dark")
        for tela, raiz in (("#/graficos", "#g-kpis"), ("#/relatorio", ".rtotal")):
            await r.open(pg, tela, f"{raiz} .kpi")
            ns = await pg.evaluate(NUMEROS, raiz)
            r.check(any(len(x[1]) >= 11 for x in ns), f"[{tam}] {tela}: há um valor de milhões ({[x[1] for x in ns]})")
            r.check(all(not x[4] and x[3] == 1 for x in ns), f"[{tam}] {tela}: nenhum número nem nome cortado ({ns})")
            r.check(len({x[2] for x in ns}) == 1 and ns[0][2] >= 17, f"[{tam}] {tela}: a mesma letra em todos ({ns[0][2]} px)")
        r.check(await pg.evaluate(OVERFLOW), f"[{tam}] nada passa da largura")
        await ctx.close()


async def comodos(r, b):
    for tam in CELS + ("pc",):
        ctx, pg = await r.page(b, tam, "light")
        await r.open(pg, "#/comodos", ".ilist.rooms")
        m = await pg.evaluate("""() => { const z = document.querySelector('.ilist.rooms').parentElement, r = (e) => e.getBoundingClientRect(), ls = [...document.querySelectorAll('.croom')];
          return { cartao: z.matches('.zone') && parseFloat(getComputedStyle(z).borderTopWidth) > 0, textos: ls.map((l) => l.querySelector('.rc').textContent), cortados: ls.filter((l) => { const c = l.querySelector('.rc'), m = l.querySelector('.meta'); return c.scrollWidth > c.clientWidth + 1 || r(c).right > r(m).right + 1; }).length,
            nomes: ls.filter((l) => { const n = l.querySelector('.nm'); return n.scrollWidth > n.clientWidth + 1; }).length, juntos: ls.filter((l) => { const n = r(l.querySelector('.nm')), v = r(l.querySelector('.val')); return v.left < n.right && v.top < n.bottom && v.bottom > n.top; }).length }; }""")
        r.eq([m["cartao"], m["cortados"], m["nomes"], m["juntos"]], [True, 0, 0, 0], f"[{tam}] a lista num cartão, com o nome e a contagem inteiros e o valor sem encostar no nome ({m})")
        r.check(all(t.endswith(("item", "itens")) for t in m["textos"]), f"[{tam}] só a quantidade de itens ({m['textos'][:3]})")
        r.check(await pg.evaluate(OVERFLOW), f"[{tam}] nada passa da largura")
        await r.shot(pg, f"comodos-{tam}")
        await pg.fill('.rooms-busca input[type="search"]', "nada com esse nome")
        await pg.wait_for_selector('[data-busca-nada="comodos"]:not([hidden])')
        r.eq(await pg.evaluate("document.querySelector('.ilist.rooms').parentElement.getClientRects().length"), 0, f"[{tam}] a busca que não acha nada não deixa um cartão vazio")
        await ctx.close()


async def escolhas(r, b):
    """O Quem recebe na medida do A cada; a última escolha, sozinha na linha, até a borda; o Manter na linha dos outros."""
    r.api("PUT", "api/settings", {"news_every": 7, "news_aviso": True, "news_para": ["person.carla"]})
    for tam, tema in (("estreito", "dark"), ("c390", "light"), ("t1000", "light"), ("pc", "dark")):
        ctx, pg = await r.page(b, tam, tema, user="Ana", user_id="u-ana")
        await r.open(pg, "#/config/opcoes", "#p-news-opts")
        await pg.wait_for_selector('.quem-p[data-id="person.carla"]', timeout=8000)
        r.eq(await pg.evaluate(MEDIDA, '.quem-p[data-id="person.beto"]'), await pg.evaluate(MEDIDA, '#p-news-opts .chips.colunas > button.chip[aria-pressed="false"]'), f"[{tam} {tema}] o botão da pessoa com a medida do A cada")
        g = await pg.evaluate(GRADE, ".quem")
        r.check(g["vao"] <= 1 and g["linhas"] in ([2, 1], [3]), f"[{tam} {tema}] a última pessoa, sozinha na linha, vai até a borda ({g})")
        c = await pg.evaluate(CONTRASTE, ['.quem-p[data-id="person.carla"] b', '.quem-p[data-id="person.beto"] b', '.quem-p[data-id="person.beto"] span'])
        r.check(all(x and x >= 4.5 for x in c[:2]) and (c[2] is None or c[2] >= 4.5), f"[{tam} {tema}] o nome marcado, o outro e o «sem celular» com contraste ({c})")
        await ctx.close()
    for tam in ("estreito", "c390"):
        ctx, pg = await r.page(b, tam, "dark")
        await r.open(pg, "#/c/sala", "#zones .irow")
        await pg.click(".tabbar .plus")
        await pg.click('dialog[open] [data-go="item"]')
        await pg.wait_for_selector("#f-cat-g .pk")
        for sel in ("#f-cat-g", "#f-room-g"):
            g = await pg.evaluate(GRADE, sel)
            r.check(g["vao"] <= 1 and all(n == 2 for n in g["linhas"][:-1]), f"[{tam}] {sel}: a grade vai até a borda, até a última linha ({g})")
        await ctx.close()
    ctx, pg = await r.page(b, "pc", "light")
    await r.open(pg, "#/itens", "#results .irow")
    await pg.locator('[data-act="sel-start"]').first.click()
    await pg.locator(".irow.selr").first.click()
    await pg.click('.selbar [data-act="sel-change"]')
    await pg.wait_for_selector('dialog[open] [name="bk-venda"]', state="attached")
    if await pg.locator("dialog[open] .dobrar-tudo[data-estado='abrir']").count():
        await pg.click("dialog[open] .dobrar-tudo[data-estado='abrir']")
    # com qualquer número de cômodos (tirando do fim), nenhuma linha do meio com um vão
    furos = await pg.evaluate("""() => { const g = document.querySelector('[name="bk-room"]').closest('.chips'), tirados = [], out = [];
      for (let k = 0; k < 5; k++) { if (k) { const u = g.lastElementChild; tirados.unshift(u); u.remove(); }
        const dir = g.getBoundingClientRect().right, ls = new Map();
        for (const c of g.children) { const q = c.getBoundingClientRect(), y = Math.round(q.top); ls.set(y, Math.max(ls.get(y) || 0, q.right)); }
        const v = [...ls.entries()].sort((a, b) => a[0] - b[0]).map((x) => Math.round(dir - x[1]));
        if (v.slice(0, -1).some((x) => x > 2)) out.push([g.children.length, v]); }
      g.append(...tirados); return out; }""")
    r.eq(furos, [], "[pc] Alterar, Cômodo: nenhum vão no meio da grade, com qualquer número de escolhas")
    await pg.evaluate("() => { document.querySelector('[name=\"bk-venda\"]').closest('.chips').id = 'teste-venda'; }")
    await pg.wait_for_function("() => document.querySelector('#teste-venda').matches('.sc-linha')")
    g = await pg.evaluate(GRADE, "#teste-venda")
    r.eq([g["linhas"], g["vao"], len(g["larguras"])], [[3], 0, 1], f"[pc] Manter, Sim e Não numa linha, do mesmo tamanho ({g})")
    await ctx.close()


async def body(r, p):
    arq = os.path.join(TMP, "resolvia-telas.json")
    with open(arq, "w", encoding="utf-8") as f:
        json.dump({}, f)
    r.start(search=False, ha=FakeHA())
    r.api("POST", "api/rooms", {"name": LONGO})
    r.api("POST", "api/rooms", {"kind": "bens"})
    bens = next(x for x in r.data()["rooms"] if x.get("kind") == "bens")
    r.api("POST", "api/items", {"name": "Apartamento da família", "room": bens["id"], "cat": "imoveis", "value": 1531000})
    salas = [i for i in r.data()["items"] if i["room"] == "sala"]
    quarto = next(i for i in r.data()["items"] if i["room"] == "quarto")
    b = await r.browser(p)
    await barra_lateral(r, b)
    await selecionar(r, b)
    await vendas(r, b, [salas[0]["id"], quarto["id"]])
    await alerta(r, b)
    await relatorio(r, b)
    await numeros(r, b)
    await comodos(r, b)
    await escolhas(r, b)
    await b.close()


main("telas_1216", body)
