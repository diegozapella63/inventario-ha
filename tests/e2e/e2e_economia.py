"""1.85.0: Compras no EconomIA, na ficha de um consumível (como as Tarefas no ResolvIA). Um EconomIA de mentira (o
contrato do 1.47.0) diz se o consumível está na lista de compras, a última compra e a Reposição; Pôr na lista e Repor a
cada duração mandam só o nome (e a duração). Um item da casa não tem a seção. Dados inventados."""
import json
import os
import sys
import tempfile
import threading
from http.server import ThreadingHTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "integration"))
from test_economia import CHAVE, EconomiaFalso  # noqa: E402  o mesmo EconomIA de mentira dos testes do servidor

from e2e_lib import OVERFLOW, SIZES, main  # noqa: E402

SIZES["c390"] = (390, 844, True)  # o celular do dono

LINHAS = "[...document.querySelectorAll('dialog.sheet .icompras .clist li')].map(li => [li.querySelector('b').textContent, li.querySelector('span').textContent])"
BOTOES = "[...document.querySelectorAll('dialog.sheet .icompras .cbtns .btn')].map(b => b.textContent.trim())"
# 1.189.2 (o dono, com o print da seção a 390 px: «Revisar espaçamentos»): os vãos da seção Compras no EconomIA, os das
# outras seções da ficha (Trocar de produto, Parecer da IA) e a caixa Em qual lista? com as escolhas em botões do padrão
VAOS = """(() => {
  const d = document.querySelector('dialog.sheet'), R = (e) => e.getBoundingClientRect(), vao = (a, b) => Math.round(R(b).top - R(a).bottom);
  const secao = (h) => [...d.querySelectorAll('.inews > .inews-h')].find((x) => x.textContent.trim() === h);
  const primeiro = (h) => { let e = h.nextElementSibling; while (e && e.matches('[data-slot]') && e.firstElementChild) e = e.firstElementChild; return e; };
  const comp = secao('Compras no EconomIA'), lista = d.querySelector('.icompras .clist'), btns = d.querySelector('.icompras .cbtns');
  const caixa = d.querySelector('.icompras .clistas'), tit = caixa && caixa.querySelector('.lbl'), grade = caixa && caixa.querySelector('.clistas-b');
  const btn = btns.querySelector('.btn'), esc = grade ? [...grade.querySelectorAll('button')] : [], cs = (e) => getComputedStyle(e);
  const ant = (s) => { const p = s.closest('.inews').previousElementSibling; return p ? vao(p, s.closest('.inews')) : null; };
  return {
    titulo: Object.fromEntries(['Trocar de produto', 'Parecer da IA', 'Compras no EconomIA'].filter(secao).map((h) => [h, vao(secao(h), primeiro(secao(h)))])),
    entre: Object.fromEntries(['Trocar de produto', 'Parecer da IA', 'Compras no EconomIA'].filter(secao).map((h) => [h, ant(secao(h))])),
    lista_botoes: vao(lista, btns), botoes_caixa: caixa ? vao(btns, caixa) : null, caixa_titulo: tit ? vao(tit, grade) : null,
    linhas: [...lista.children].map((li) => Math.round(R(li).height)),
    escolhas: esc.map((b) => [Math.round(R(b).height), cs(b).borderRadius === cs(btn).borderRadius, cs(b).color === cs(btn).color, cs(b).borderTopWidth, cs(b).borderTopStyle]),
    lado_a_lado: esc.length > 1 && Math.round(R(esc[0]).top) === Math.round(R(esc[1]).top) && Math.abs(R(esc[0]).width - R(esc[1]).width) < 1,
    largura: grade ? Math.round(R(esc[esc.length - 1]).right - R(grade).right) : null,
  };
})()"""


async def body(r, p):
    eco = ThreadingHTTPServer(("127.0.0.1", 0), EconomiaFalso)
    threading.Thread(target=eco.serve_forever, daemon=True).start()
    arq = os.path.join(tempfile.mkdtemp(prefix="inv-eco-"), "integracao.json")
    with open(arq, "w", encoding="utf-8") as f:
        json.dump({"app": "economia", "nome": "EconomIA", "versao": "1.47.0", "url": f"http://127.0.0.1:{eco.server_address[1]}", "ip_url": None,
                   "chave": CHAVE, "compras": "/api/integracao/compras"}, f)
    r.start(env={"INV_ECONOMIA": arq})
    r.api("PUT", "api/settings", {"consumiveis": True})
    r.api("POST", "api/rooms", {"kind": "consumiveis"})
    creme = r.api("POST", "api/items", {"room": "consumiveis", "name": "Creme de mãos", "dur": 180})["item"]
    casa = next(i for i in r.data()["items"] if i["room"] != "consumiveis")
    b = await r.browser(p)
    for size, scheme in (("c390", "dark"), ("estreito", "light")):
        EconomiaFalso.estado = {"na_lista": False, "vezes": 2, "ultima": "2026-10-28", "compras": ["2026-10-28", "2026-09-01"], "reposicao": None}
        tag = f"[{size} {scheme}]"
        ctx, pg = await r.page(b, size, scheme)
        await r.open(pg, f"#/i/{creme['id']}", "dialog.sheet .icompras .clist")
        r.eq((await pg.text_content("dialog.sheet .icompras h3")).strip(), "Compras no EconomIA", f"{tag} o título da seção")
        r.eq(await pg.evaluate(LINHAS), [["Lista de compras", "Fora da lista"], ["Última compra", "28/10/2026 · 2 compras"], ["Reposição", "Não"]], f"{tag} o que o EconomIA sabe")
        # 1.169.0 (o dono: "tirar as linhas exageradas entre esses labels ali"): sem a linha entre os rótulos
        bordas = await pg.evaluate("[...document.querySelectorAll('dialog.sheet .icompras .clist, dialog.sheet .icompras .clist li')].map(e => [getComputedStyle(e).borderTopWidth, getComputedStyle(e).borderBottomWidth])")
        r.check(all(x == ["0px", "0px"] for x in bordas), f"{tag} 1.169.0: os rótulos sem a linha entre eles ({bordas})")
        props = await pg.evaluate("[...document.querySelectorAll('dialog.sheet .props dt, dialog.sheet .props dd')].map(e => getComputedStyle(e).borderBottomWidth)")
        bloco = await pg.evaluate("(() => { const s = getComputedStyle(document.querySelector('dialog.sheet .props')); return [s.borderTopWidth, s.borderBottomWidth]; })()")
        r.check(props and all(x == "0px" for x in props) and bloco == ["1px", "1px"], f"{tag} 1.169.0: o alto da ficha também, com a linha só em cima e embaixo ({props}, {bloco})")
        r.eq(await pg.evaluate(BOTOES), ["Pôr na lista", "Repor a cada 6 meses"], f"{tag} os dois botões")
        hs = await pg.evaluate("[...document.querySelectorAll('dialog.sheet .icompras .cbtns .btn')].map(b => [Math.round(b.getBoundingClientRect().width), Math.round(b.getBoundingClientRect().top)])")
        r.check(abs(hs[0][0] - hs[1][0]) <= 1 and hs[0][1] == hs[1][1], f"{tag} lado a lado, do mesmo tamanho ({hs})")
        r.check(await pg.evaluate(OVERFLOW), f"{tag} sem rolagem para o lado")
        # 1.172.1: a linha do consumível atrás da ficha, com o carrinho, cabe em 320 px (sem o lápis no estreito)
        vis = await pg.evaluate("[...document.querySelectorAll('.iacts.durs:has(> .ia-compra) > .ia-b')].filter(b => b.offsetWidth).map(b => b.dataset.act)")
        if size == "estreito":
            r.check(vis and "item-edit" not in vis and "linha-compra" in vis, f"{tag} 1.172.1: com o carrinho, a linha sem o lápis ({vis})")
        await pg.locator("dialog.sheet .icompras").scroll_into_view_if_needed()
        await r.shot(pg, f"ficha-{size}-{scheme}")
        await pg.locator("dialog.sheet .icompras .btn", has_text="Pôr na lista").click()
        await pg.locator(".toast", has_text="Pus Creme de mãos na lista.").wait_for(timeout=6000)
        r.eq((await pg.evaluate(LINHAS))[0], ["Lista de compras", "Está na lista"], f"{tag} depois do Pôr na lista")
        r.eq(await pg.evaluate(BOTOES), ["Tirar da lista", "Repor a cada 6 meses"], f"{tag} o Pôr na lista vira Tirar da lista")
        await pg.locator("dialog.sheet .icompras .btn", has_text="Repor a cada 6 meses").click()
        await pg.locator(".toast", has_text="Pus Creme de mãos na Reposição.").wait_for(timeout=6000)
        r.eq((await pg.evaluate(LINHAS))[2], ["Reposição", "a cada 6 meses · volta em 02/05/2027"], f"{tag} depois do Repor")
        r.eq(await pg.evaluate(BOTOES), ["Tirar da lista", "Tirar reposição"], f"{tag} com os dois ligados, ficam os botões de tirar")
        r.eq(EconomiaFalso.pedidos[-1]["corpo"], {"nome": "Creme de mãos", "acao": "repor", "dias": 180}, f"{tag} só o nome e a duração vão")
        # 1.86.0: o item de lá com nome parecido aparece com o nome dele; com várias listas prontas, o Pôr na lista pergunta em qual
        EconomiaFalso.estado = {"na_lista": False, "vezes": 1, "ultima": "2026-10-30", "compras": ["2026-10-30"], "reposicao": None,
                                "item": "Creme de mãos Nivea 50 g", "listas": ["Mercado", "Farmácia"], "lista_padrao": "Mercado"}
        await pg.evaluate("location.hash = '#/'")
        await pg.reload()
        await r.open(pg, f"#/i/{creme['id']}", "dialog.sheet .icompras .clist")
        r.eq((await pg.evaluate(LINHAS))[0], ["Lista de compras", "Fora da lista · Creme de mãos Nivea 50 g"], f"{tag} o item parecido, com o nome dele")
        r.eq(await pg.locator("dialog.sheet .clistas").count(), 0, f"{tag} as listas só depois do toque")
        # 1.203.0 (o dono: "ao adicionar por na lista, deixa abrir o em qual lista, mas já marca a lista padrão e já deixa
        # adicionado nela"): o toque já põe na lista padrão do EconomIA e abre o Em qual lista com ela marcada
        await pg.locator("dialog.sheet .icompras .cbtns .btn", has_text="Pôr na lista").click()
        await pg.wait_for_selector("dialog.sheet .clistas .btn")
        await pg.locator(".toast", has_text="Pus Creme de mãos na lista.").wait_for(timeout=6000)
        r.eq(EconomiaFalso.pedidos[-1]["corpo"], {"nome": "Creme de mãos", "acao": "lista", "lista": "Mercado"}, f"{tag} 1.203.0: já na lista padrão")
        r.eq(await pg.locator("dialog.sheet .clistas .btn").all_inner_texts(), ["Mercado", "Farmácia"], f"{tag} Em qual lista?")
        r.eq(await pg.evaluate("[...document.querySelectorAll('dialog.sheet .clistas .btn')].map(b => b.getAttribute('aria-pressed'))"), ["true", "false"],
             f"{tag} 1.203.0: a lista padrão marcada")
        r.check(await pg.evaluate(OVERFLOW), f"{tag} as listas sem rolagem para o lado")
        await pg.locator("dialog.sheet .clistas").scroll_into_view_if_needed()
        await r.shot(pg, f"listas-{size}-{scheme}")
        v = await pg.evaluate(VAOS)
        r.eq(v["titulo"]["Compras no EconomIA"], v["titulo"]["Parecer da IA"], f"{tag} 1.189.2: do título para o texto, como no Parecer da IA ({v['titulo']})")
        r.eq(set(v["entre"].values()), {20}, f"{tag} 1.189.2: o mesmo vão entre as seções da ficha ({v['entre']})")
        r.eq((v["lista_botoes"], v["botoes_caixa"]), (v["titulo"]["Trocar de produto"],) * 2,
             f"{tag} 1.189.2: entre os blocos da seção, o vão do título para os botões do Trocar de produto (12 px)")
        r.eq(v["caixa_titulo"], 7, f"{tag} 1.189.2: o Em qual lista? a 7 px das escolhas (antes, colado)")
        r.eq(v["escolhas"][1], [50, True, True, "1px", "solid"], f"{tag} 1.189.2: as escolhas com a borda, 50 px, o raio e a cor do Pôr na lista")
        r.eq(v["escolhas"][0][0], 50, f"{tag} a marcada, do mesmo tamanho")
        r.eq((v["lado_a_lado"], v["largura"]), (True, 0), f"{tag} 1.189.2: lado a lado, do mesmo tamanho, até a borda da caixa")
        n_antes = len(EconomiaFalso.pedidos)
        await pg.locator("dialog.sheet .clistas .btn", has_text="Farmácia").click()
        await pg.wait_for_function("() => document.querySelectorAll('dialog.sheet .clistas .btn[aria-pressed=\"true\"]').length === 2")
        r.eq(EconomiaFalso.pedidos[-1]["corpo"], {"nome": "Creme de mãos", "acao": "lista", "lista": "Farmácia"}, f"{tag} outra lista: põe lá também")
        r.eq((await pg.evaluate(LINHAS))[0], ["Lista de compras", "Está na lista · Creme de mãos Nivea 50 g"], f"{tag} depois de escolher")
        await pg.locator("dialog.sheet .clistas .btn", has_text="Mercado").click()
        await pg.wait_for_timeout(300)
        r.eq(len(EconomiaFalso.pedidos), n_antes + 1, f"{tag} a lista onde já está não pede de novo")
        await r.open(pg, f"#/i/{casa['id']}", "dialog.sheet h1")
        r.eq(await pg.locator("dialog.sheet .icompras").count(), 0, f"{tag} um item da casa não tem Compras no EconomIA")
        await ctx.close()
    # 1.169.0 (o dono: "botao de adicionar na lista de compras top, mas dai não deixa tirar pelo mesmo botão"): o carrinho da
    # linha liga e desliga, e diz se está na lista
    EconomiaFalso.estado = {"na_lista": True, "vezes": 1, "ultima": "2026-10-30", "compras": ["2026-10-30"], "reposicao": None}
    ctx, pg = await r.page(b, "cel", "light")
    cart = f'[data-act="linha-compra"][data-id="{creme["id"]}"]'
    # 1.226.1: alguém pôs na lista pelo EconomIA há pouco: o botão daqui diz Pôr, e o toque só marca (antes, tirava)
    EconomiaFalso.estado = dict(EconomiaFalso.estado, na_lista=False)
    r.api("GET", f"api/economia/compras?item={creme['id']}")
    EconomiaFalso.estado = dict(EconomiaFalso.estado, na_lista=True)
    await r.open(pg, "#/consumiveis", cart + '[aria-pressed="false"]')
    n = len(EconomiaFalso.pedidos)
    await pg.click(cart)
    await pg.locator(".toast", has_text="Na lista de compras do EconomIA.").locator("button", has_text="Desfazer").wait_for(timeout=6000)
    r.eq((await pg.get_attribute(cart, "aria-pressed"), [p["metodo"] for p in EconomiaFalso.pedidos[n:]]), ("true", ["GET"]), "1.226.1: já estava na lista: fica")
    # 1.226.2: e o contrário: o botão diz Tirar, e alguém já comprou ou tirou pelo EconomIA: o toque só desmarca (antes, punha de volta)
    EconomiaFalso.estado = dict(EconomiaFalso.estado, na_lista=False)
    await pg.wait_for_function("() => !document.querySelector('.toast')", timeout=12000)
    n = len(EconomiaFalso.pedidos)
    await pg.click(cart)
    await pg.locator(".toast", has_text="Creme de mãos já não estava na lista de compras.").wait_for(timeout=6000)
    r.eq((await pg.get_attribute(cart, "aria-pressed"), [p["metodo"] for p in EconomiaFalso.pedidos[n:]]), ("false", ["GET"]), "1.226.2: já não estava na lista: sai do botão")
    EconomiaFalso.estado = dict(EconomiaFalso.estado, na_lista=True)
    r.api("GET", f"api/economia/compras?item={creme['id']}")
    await ctx.close()
    # com o EconomIA 1.153.6, o carrinho de cada um já chega certo
    EconomiaFalso.de_uma_vez = True
    ctx, pg = await r.page(b, "cel", "light")
    await r.open(pg, "#/consumiveis", cart + '[aria-pressed="true"]')
    await pg.click(cart)
    await pg.locator(".toast", has_text="Creme de mãos saiu da lista de compras.").wait_for(timeout=6000)
    r.eq(EconomiaFalso.pedidos[-1]["corpo"], {"nome": "Creme de mãos", "acao": "tirar_lista"}, "1.169.0: na lista, o carrinho tira")
    estado = "(s) => { const b = document.querySelector(s); return [b.getAttribute('aria-pressed'), b.classList.contains('na-lista'), b.getAttribute('aria-label')]; }"
    r.eq(await pg.evaluate(estado, cart), ["false", False, "Pôr na lista de compras"], "1.169.0: fora da lista, o carrinho diz Pôr na lista")
    # 1.226.1: o Desfazer pede o item como era (a quantidade, o setor e as listas)
    await pg.locator(".toast button", has_text="Desfazer").click()
    await pg.wait_for_selector(cart + '[aria-pressed="true"]', timeout=6000)
    r.eq(EconomiaFalso.pedidos[-1]["corpo"], {"nome": "Creme de mãos", "acao": "lista", "desfazer": True}, "1.226.1: o Desfazer do carrinho")
    await pg.wait_for_function("() => !document.querySelector('.toast')", timeout=12000)
    await pg.click(cart)
    await pg.locator(".toast", has_text="saiu da lista de compras.").wait_for(timeout=6000)
    # no celular, o carrinho fica na segunda linha (1.168.1), embaixo, e os avisos com o Desfazer (8 s) ficam por cima
    # dele; no GitHub, com a outra fonte, o clique (8 s também) perdia a corrida. Como a pessoa, espera o aviso sair.
    sem_aviso = "() => !document.querySelector('.toast')"
    await pg.wait_for_function(sem_aviso, timeout=12000)
    await pg.click(cart)
    await pg.locator(".toast", has_text="Pus Creme de mãos na lista.").wait_for(timeout=6000)
    r.eq(await pg.evaluate(estado, cart), ["true", True, "Tirar da lista de compras"], "1.169.0: na lista, o carrinho marcado diz Tirar da lista")
    await r.shot(pg, "carrinho-na-lista")
    await pg.wait_for_function(sem_aviso, timeout=12000)
    await pg.click(cart)
    await pg.locator(".toast", has_text="Creme de mãos saiu da lista de compras.").wait_for(timeout=6000)
    r.eq(await pg.evaluate(estado, cart), ["false", False, "Pôr na lista de compras"], "1.169.0: o mesmo toque tira de novo")
    await ctx.close()
    await b.close()
    eco.shutdown()


main("economia", body)
