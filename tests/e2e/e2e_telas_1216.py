"""1.216.0 (a revisão final): as telas que cortavam nomes e valores. A barra do computador com um cômodo de nome comprido; as Vendas e
as linhas à venda nas duas colunas; o Selecionar, com o círculo na coluna dele; a faixa de alerta e a lista do ResolvIA com a cor de
ler; o Relatório em blocos no celular; os números do Resumo na letra que cabe; os Cômodos num cartão, com o nome em cima; o Quem
recebe na medida do botão de escolha e a última escolha, sozinha na linha, até a borda; o alto das listas, fechado no celular na
primeira vez; os títulos dos grupos e as linhas sem um texto por cima do outro; os botões da venda com o ícone ao lado do nome; o R$
preso ao número. Tudo com dados inventados."""
import json
import os

import e2e_lib
from e2e_lib import CONTRASTE, OVERFLOW, TMP, FakeHA, main

e2e_lib.SIZES.update(c360=(360, 780, True), c390=(390, 844, True), c460=(460, 900, True), t1000=(1000, 800, False))
LONGO = "Quarto de hóspedes, escritório da Ana e depósito das caixas"
CELS = ("estreito", "c360", "c390")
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

# o alto de uma lista: [o bloco, aberto, o escolhido ao lado do nome]
ALTO = """() => [...document.querySelectorAll('.filtros-h, .agrupar-l')].filter((b) => b.getClientRects().length).map((b) => [b.id, b.getAttribute('aria-expanded') === 'true',
  ((b.querySelector('.filtros-val, .agrupar-val') || {}).textContent || '').replace(/\\s+/g, ' ').trim()])"""
# num título de grupo e numa linha: o texto que passa por cima de outro (medido pelas letras à vista, não pela caixa)
ENCONTRA = """(raiz) => { const letras = (e) => { if (e.matches('svg')) return [e.getBoundingClientRect()]; const out = [];
    const corta = (q, p) => { let r = q; for (; ; p = p.parentElement) { if (getComputedStyle(p).overflowX !== 'visible') { const k = p.getBoundingClientRect(); r = { left: Math.max(r.left, k.left), top: Math.max(r.top, k.top), right: Math.min(r.right, k.right), bottom: Math.min(r.bottom, k.bottom) }; } if (p === e) return r; } };
    const anda = (n) => { for (const c of n.childNodes) { if (c.nodeType === 1 && c.localName !== 'svg') { anda(c); continue; } if (c.nodeType !== 1 && !c.textContent.trim()) continue;
      const g = document.createRange(); g.selectNode(c); for (const q of c.nodeType === 1 ? [c.getBoundingClientRect()] : g.getClientRects()) { const r = corta(q, n); if (r.right - r.left > 0.5 && r.bottom - r.top > 0.5) out.push(r); } } };
    anda(e); return out; };
  const bate = (a, b) => a.some((x) => b.some((y) => x.left < y.right - 0.5 && y.left < x.right - 0.5 && x.top < y.bottom - 3 && y.top < x.bottom - 3)), out = [];
  const confere = (l, sels) => { const ps = sels.map((s) => l.querySelector(s)).filter((e) => e && e.getClientRects().length).map((e) => [e.getAttribute('class') || e.localName, letras(e)]);
    for (let i = 0; i < ps.length; i++) for (let k = i + 1; k < ps.length; k++) if (bate(ps[i][1], ps[k][1])) out.push(`${l.textContent.trim().replace(/\\s+/g, ' ').slice(0, 40)}: ${ps[i][0]} e ${ps[k][0]}`); };
  document.querySelectorAll(raiz + ' .zone > .zone-h').forEach((h) => { if (h.getClientRects().length) confere(h, ['h3', '.zs', '.seta']); });
  document.querySelectorAll(raiz + ' .ilist > li').forEach((l) => { if (l.getClientRects().length) confere(l, ['.nm', '.meta', '.iv', '.iacts']); });
  return out; }"""
# os botões da venda na linha: [o nome, o ícone, o ícone ao lado (antes do texto, no meio da altura dele)]
VENDA = """(raiz) => [...document.querySelectorAll(raiz + ' .iacts .ia-lg')].filter((b) => b.getClientRects().length).map((b) => { const i = b.querySelector('svg').getBoundingClientRect(), t = b.querySelector('.ia-t').getBoundingClientRect();
  return [b.textContent.trim(), b.querySelector('use').getAttribute('href'), i.right <= t.left + 0.5 && Math.abs(i.top + i.height / 2 - t.top - t.height / 2) < 3]; })"""


def nfe(chave, loja, itens):
    dets = "".join(f'<det nItem="{i}"><prod><cProd>{i}</cProd><cEAN>SEM GTIN</cEAN><xProd>{n}</xProd><uCom>UN</uCom><qCom>1</qCom><vUnCom>{v:.2f}</vUnCom><vProd>{v:.2f}</vProd></prod></det>'
                   for i, (n, v) in enumerate(itens, 1))
    return (f'<?xml version="1.0" encoding="UTF-8"?><nfeProc xmlns="http://www.portalfiscal.inf.br/nfe" versao="4.00"><NFe><infNFe Id="NFe{chave}" versao="4.00">'
            f'<ide><nNF>1</nNF><serie>1</serie><dhEmi>2026-12-16T10:15:00-03:00</dhEmi></ide><emit><CNPJ>12345678000190</CNPJ><xNome>{loja}</xNome></emit>{dets}'
            f'<total><ICMSTot><vNF>{sum(v for _n, v in itens):.2f}</vNF></ICMSTot></total></infNFe></NFe></nfeProc>')


async def barra_lateral(r, b):
    """Um cômodo de nome comprido não empurra os valores para fora da barra e, desde a 1.217.2, aparece inteiro, em mais de uma linha."""
    for tam in ("t1000", "pc", "largo"):
        ctx, pg = await r.page(b, tam, "dark")
        await r.open(pg, "#/", "#side .side-room")
        m = await pg.evaluate("""() => { const s = document.querySelector('.side-rooms').getBoundingClientRect(), l = [...document.querySelectorAll('.side-room')];
          return { fora: l.filter((x) => x.getBoundingClientRect().right > s.right + 0.5).length, dir: [...new Set(l.map((x) => Math.round(s.right - x.lastElementChild.getBoundingClientRect().right)))],
            cortado: l.filter((x) => { const n = x.querySelector('.rn'); return n.scrollWidth > n.clientWidth + 1 || n.scrollHeight > n.clientHeight + 1; }).length,
            longo: l.filter((x) => { const n = x.querySelector('.rn'); return n.getBoundingClientRect().height > 1.5 * parseFloat(getComputedStyle(n).lineHeight); }).length }; }""")
        r.eq([m["fora"], len(m["dir"])], [0, 1], f"[{tam}] nenhum cômodo passa da barra, e os valores ficam numa coluna só ({m})")
        r.check(m["dir"][0] >= 0 and m["longo"] >= 1 and m["cortado"] == 0, f"[{tam}] o nome comprido aparece inteiro, em mais de uma linha ({m})")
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
          return { linhas: t.flatMap((s) => [...s.querySelectorAll('tbody tr')].map(um)), fotos: t.map((s) => [[...s.querySelectorAll('td.t')].some((d) => d.getClientRects().length), !!s.querySelector('td.t img')]), cabeca: r(document.querySelector('.rtable thead')).height,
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


async def comodo_comprido(r, b):
    """1.217.0: um cômodo de nome comprido numa palavra só, com um valor alto: o nome inteiro em toda largura, e o valor ao lado só
    quando cabe; senão, embaixo do nome."""
    sala = r.api("POST", "api/rooms", {"name": "Churrasqueira"})
    r.api("POST", "api/items", {"name": "Churrasqueira de alvenaria", "room": next(x["id"] for x in r.data()["rooms"] if x["name"] == "Churrasqueira"), "cat": "moveis", "value": 125300})
    lado = {}
    for tam in CELS + ("cel", "c460", "pc"):
        ctx, pg = await r.page(b, tam, "dark")
        await r.open(pg, "#/comodos", ".ilist.rooms")
        ls = await pg.evaluate("""() => [...document.querySelectorAll('.croom')].map((l) => { const r = (e) => e.getBoundingClientRect(), n = l.querySelector('.nm'), v = r(l.querySelector('.val')), c = r(n), a = r(l.querySelector('.croom-a')), t = r(l.querySelector('.thumb')), m = r(l.querySelector('.meta'));
          const g = document.createRange(); g.selectNodeContents(n.lastChild); const fs = [...g.getClientRects()], w = Math.max(...fs.map((x) => x.right)), b = n.querySelector('.cat-dot'), bo = b && r(b);
          return { nome: n.textContent, ponto: !b || (Math.abs((bo.top + bo.bottom) / 2 - (fs[0].top + fs[0].bottom) / 2) <= 2 && Math.round(fs[0].left - bo.right) === 6 && fs.every((x) => Math.abs(x.left - fs[0].left) <= 1)), inteiro: n.scrollWidth <= n.clientWidth + 1 && w <= c.right + 1, lado: v.left >= c.right - 1 && v.top < c.bottom && v.bottom > c.top, embaixo: v.top >= c.bottom - 1,
            dentro: v.right <= a.right + 1 && m.right <= a.right + 1 && t.left >= a.left - 1 && t.right <= c.left, foto: Math.abs((t.top + t.bottom) / 2 - (a.top + a.bottom) / 2) <= 1 }; })""")
        r.eq([x["nome"] for x in ls if not x["inteiro"]], [], f"[{tam}] o nome de todo cômodo inteiro")
        r.check(all((x["lado"] or x["embaixo"]) and x["dentro"] and x["foto"] for x in ls), f"[{tam}] o valor ao lado ou embaixo, tudo dentro da linha e a foto no meio ({[x for x in ls if not x['dentro'] or not x['foto']]})")
        r.eq([x["nome"] for x in ls if not x["ponto"]], [], f"[{tam}] a bolinha da cor na linha da primeira palavra")
        lado[tam] = next(x["lado"] for x in ls if x["nome"] == "Churrasqueira")
        r.check(await pg.evaluate(OVERFLOW), f"[{tam}] nada passa da largura")
        await r.shot(pg, f"comodo-comprido-{tam}")
        await ctx.close()
    r.eq([lado[t] for t in ("estreito", "c360", "c390", "c460", "pc")], [False, False, False, True, True], "o valor da Churrasqueira: embaixo do nome no celular estreito, ao lado onde cabe")
    r.check(bool(sala), "o cômodo de teste entrou")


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


async def alto(r, b):
    """O alto das listas num aparelho novo: no celular, fechado, com o escolhido ao lado do nome, e o primeiro item já na tela; no
    computador, aberto. O toque fica guardado no aparelho."""
    telas = (("#/itens", "#results .irow", 3), ("#/c/sala", "#zones .irow", 1), ("#/bens", ".mscreen .irow", 1), ("#/vendas", ".mscreen.vendas .irow", 1), ("#/consumiveis", ".mscreen.cons .irow", 2), ("#/buscar", "#results .irow", 3))
    for tam in ("estreito", "c390", "t1000", "pc"):
        cel = tam in CELS
        ctx, pg = await r.page(b, tam, "dark", alto=False)
        for tela, linha, blocos in telas:
            await r.open(pg, tela, linha)
            bs = await pg.evaluate(ALTO)
            r.eq([len(bs), {x[1] for x in bs}], [blocos, {not cel}], f"[{tam}] {tela}: {'fechados' if cel else 'abertos'} na primeira vez ({[x[0] for x in bs]})")
            r.check(all(x[2].startswith("· ") and len(x[2]) > 3 if cel else not x[2] for x in bs), f"[{tam}] {tela}: {'o escolhido ao lado do nome' if cel else 'sem o escolhido ao lado: ele está à vista'} ({[x[2] for x in bs]})")
        if cel:
            await r.open(pg, "#/itens", "#results .irow")
            y = await pg.evaluate("document.querySelector('#results .irow').getBoundingClientRect().bottom")
            r.check(y < await pg.evaluate("document.querySelector('.tabbar').getBoundingClientRect().top"), f"[{tam}] Itens: o primeiro item já aparece, sem rolar ({round(y)} px)")
        await r.open(pg, "#/itens", "#results .irow")
        await pg.click('[data-act="search-filtros"]')
        r.eq(await pg.get_attribute('[data-act="search-filtros"]', "aria-expanded"), str(cel).lower(), f"[{tam}] o toque {'abre' if cel else 'fecha'} o Filtros")
        await pg.click('[data-act="agrupar-dobra"][data-k="busca-agrupar"]')
        await r.open(pg, "#/itens", "#results .irow")
        r.eq([x[1] for x in await pg.evaluate(ALTO)], [cel, cel, not cel], f"[{tam}] o aparelho lembra os dois, e o Ordenar por fica como estava")
        await ctx.close()


async def grupos(r, b):
    """Em cada lista, no celular: o nome do grupo e a contagem, e o nome, o código e o valor do item, um do lado do outro."""
    for tam, tema in (("estreito", "dark"), ("c360", "light"), ("cel", "dark"), ("c390", "light"), ("pc", "dark")):
        ctx, pg = await r.page(b, tam, tema)
        for tela, raiz in (("#/itens", "#results"), ("#/c/sala", "#zones"), ("#/bens", ".mscreen"), ("#/vendas", ".mscreen.vendas"), ("#/", "#view")):
            await r.open(pg, tela, f"{raiz} .ilist > li")
            r.eq(await pg.evaluate(ENCONTRA, raiz), [], f"[{tam} {tema}] {tela}: nenhum texto por cima de outro")
            LARGURAS = "(sel) => [...document.querySelectorAll(sel + ' .nm')].filter((n) => n.getClientRects().length).map((n) => Math.round(n.getBoundingClientRect().width))"
            ns = await pg.evaluate(LARGURAS, f"{raiz} .ilist > li:not(.dur-li)")
            # o menor é o do apartamento de sete dígitos no Agora a 360 px (145 px no Windows, 139 no Linux, com a letra mais larga)
            r.check(min(ns) >= 130, f"[{tam} {tema}] {tela}: o nome com lugar ({min(ns)} px no menor)")
            # 1.223.0: o Consumíveis acabando do Agora tem a linha da tela Consumíveis, com a data à direita do nome (a 320 px, 135 px no Windows, 127 no Linux)
            ns = await pg.evaluate(LARGURAS, f"{raiz} .ilist > li.dur-li")
            r.check((min(ns) >= 120) if tela == "#/" else not ns, f"[{tam} {tema}] {tela}: o nome do consumível com lugar ({ns})")
            r.check(await pg.evaluate(OVERFLOW), f"[{tam} {tema}] {tela}: nada passa da largura")
        await r.shot(pg, f"linhas-{tam}")
        await r.open(pg, "#/vendas", ".mscreen.vendas .irow")
        vs = await pg.evaluate(VENDA, ".mscreen.vendas")
        r.eq({x[1] for x in vs if x[0] == "Alterar venda"}, {"#i-tag"}, f"[{tam}] Alterar venda com a etiqueta (o lápis é o Editar)")
        if tam in CELS + ("cel",):
            r.check(vs and all(x[2] for x in vs), f"[{tam}] os botões da venda com o ícone ao lado do nome ({vs[:3]})")
        if tam in ("c390", "pc"):  # em Itens, o cartão da lista chama Itens; no Buscar, Resultados
            for tela, nome, ic in (("#/itens", "Itens", "#i-package"), ("#/buscar", "Resultados", "#i-search")):
                await r.open(pg, tela, "#results .zone-h")
                r.eq(await pg.evaluate("() => { const h = document.querySelector('#results .zone-h h3'); return [h.textContent.trim(), h.querySelector('use').getAttribute('href')]; }"), [nome, ic], f"[{tam}] {tela}: o cartão da lista")
        # o R$ nunca fica sozinho no fim de uma linha
        for tela, sel in (("#/", "#home-resumo"), ("#/graficos", "#g-kpis"), ("#/relatorio", ".rep-room")):
            await r.open(pg, tela, sel)
            r.eq(await pg.evaluate("(document.querySelector('#view').textContent.match(/R\\$ [\\d]+/g) || []).slice(0, 5)"), [], f"[{tam}] {tela}: o R$ preso ao número")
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
    r.api("PUT", "api/settings", {"consumiveis": True})
    r.api("POST", "api/rooms", {"kind": "consumiveis"})
    for nome, dur in (("Pilhas AAA", 2), ("Sabão em pó de lavar roupa branca", 3)):
        r.api("POST", "api/items", {"room": "consumiveis", "name": nome, "dur": dur})
    r.api("PUT", f"api/items/{next(i['id'] for i in r.data()['items'] if i['name'] == 'Apartamento da família')}", {"sale": True})
    await alto(r, b)
    await grupos(r, b)
    await comodo_comprido(r, b)
    await b.close()


main("telas_1216", body)
