"""1.225.0 (IN-R44): Conferir um cômodo. O botão no cômodo; em cada item, Está aqui e Não achei, que o mesmo toque tira; quantos já
foram; parar aqui e continuar noutro aparelho; sem conexão, as marcas que vão depois; terminar com itens sem marca; e, terminada, o
dia e o que fazer com cada um que não achou. 320, 390, 820, 1000 e 1280 px, claro e escuro. Casa inventada."""
from e2e_lib import CONTRASTE, OVERFLOW, SIZES, main

SIZES.update(c390=(390, 844, True), t1000=(1000, 800, False))
SALA = "#/c/sala/conferir"
# cada linha: o nome, o que está marcado (o aria-pressed diz o mesmo que a cor)
LINHAS = """() => [...document.querySelectorAll('.conf-li')].filter((l) => l.getClientRects().length).map((l) => [l.querySelector('.nm').textContent.trim(),
  [...l.querySelectorAll('.pk')].filter((b) => b.classList.contains('on') && b.getAttribute('aria-pressed') === 'true').map((b) => b.textContent.trim()).join(' e ')])"""
GRUPOS = "() => Object.fromEntries([...document.querySelectorAll('.conferir .zone')].map((z) => [z.querySelector('h3').textContent.trim(), z.querySelector('.zs').textContent.trim()]))"
CONTA = "() => (document.querySelector('[data-slot=\"conf-n\"]') || {}).textContent"
STATS = "() => [...document.querySelectorAll('.rhead .stats span')].map((s) => s.textContent.trim())"
# os botões de uma linha: [a linha em que cada um está, a largura e a altura], o que saiu do cartão ou foi cortado, e se ficam ao lado do nome
MEDIDAS = """(sel) => [...document.querySelectorAll('.conf-li')].filter((l) => l.querySelector(sel)).map((l) => { const L = l.getBoundingClientRect(), G = l.querySelector(sel).getBoundingClientRect(), bs = [...l.querySelectorAll(sel + ' > button')];
  return { linhas: new Set(bs.map((b) => Math.round(b.getBoundingClientRect().top))).size, altos: [...new Set(bs.map((b) => Math.round(b.getBoundingClientRect().height)))], larg: Math.round(Math.min(...bs.map((b) => b.getBoundingClientRect().width))),
    fora: bs.filter((b) => { const r = b.getBoundingClientRect(); return r.left < L.left - 0.5 || r.right > L.right + 0.5 || b.scrollWidth > b.clientWidth + 1; }).length, lado: G.top < l.querySelector('.irow').getBoundingClientRect().bottom - 1,
    nome: Math.round(l.querySelector('.nm').getBoundingClientRect().width) }; })"""
# o pé: quantos já foram à esquerda, o Terminar à direita, na mesma linha
PE = """() => { const p = document.querySelector('.selbar.conf-pe'), n = p.querySelector('.conf-n').getBoundingClientRect(), b = p.querySelector('.btn').getBoundingClientRect(), v = document.querySelector('#view .conferir').getBoundingClientRect();
  return { lado: n.top < b.bottom && n.bottom > b.top && n.right <= b.left, larg: Math.round(b.width), alto: Math.round(b.height), direita: Math.abs(b.right - v.right) <= 1, visivel: b.bottom <= innerHeight }; }"""

# o dedo para a direita (como no e2e_navegacao)
VOLTA = """() => { const el = document.elementFromPoint(100, 600) || document.body, t = (x) => new Touch({ identifier: 1, target: el, clientX: x, clientY: 600 });
  el.dispatchEvent(new TouchEvent('touchstart', { touches: [t(100)], changedTouches: [t(100)], bubbles: true }));
  el.dispatchEvent(new TouchEvent('touchend', { touches: [], changedTouches: [t(300)], bubbles: true })); }"""


async def body(r, p):
    r.start(search=False)
    conf = lambda rid="sala": next(x for x in r.data()["rooms"] if x["id"] == rid).get("conf") or {}  # noqa: E731
    dia = lambda: "/".join(reversed(conf()["fim"][:10].split("-")))  # noqa: E731
    marcas = lambda rid="sala": (sorted(conf(rid).get("aqui", [])), sorted(conf(rid).get("nao", [])))  # noqa: E731
    post = lambda rid, **k: r.api("POST", f"api/rooms/{rid}/conferir", k)  # noqa: E731
    b = await r.browser(p)
    ctx, pg = await r.page(b, "c390", "light", accent="ouro")

    async def ate(f, label):  # o que foi para o servidor (a marca vai logo depois do toque)
        for _ in range(60):
            if f():
                break
            await pg.wait_for_timeout(100)
        r.check(f(), label)

    async def toca(iid, v, pagina=None):
        await (pagina or pg).click(f'[data-act="conf-marca"][data-id="{iid}"][data-v="{v}"]')

    async def aviso(texto):
        t = pg.locator(".toast", has_text=texto).last
        await t.wait_for(timeout=8000)
        return t

    # -- o botão no cômodo, sem nada conferido
    await r.open(pg, "#/c/sala", ".rhead-acts")
    r.eq(await pg.evaluate(STATS), ["12 itens", "3 fotos"], "nunca conferido: nada no alto do cômodo")
    r.eq([await pg.locator(".rhead-acts .btn").all_text_contents(), await pg.evaluate("(() => { const [a, b] = [...document.querySelectorAll('.rhead-acts .btn')].map((x) => x.getBoundingClientRect()), v = document.querySelector('.rhead').getBoundingClientRect(); return [Math.round(b.right - a.left - v.width), Math.round(a.width - b.width), a.top === b.top, Math.round(a.height)]; })()")],
         [["Conferir", "Imprimir etiqueta"], [0, 0, True, 50]], "o Conferir ao lado do Imprimir etiqueta (1.226.0), de lado a lado no celular")
    await pg.click(".rhead-acts .btn")
    await pg.wait_for_selector(".conf-li")
    r.eq((await pg.evaluate("location.hash"), await pg.text_content("h1.page-title"), (await pg.text_content(".uplink")).strip(), await pg.evaluate("document.querySelector('h1.page-title use').getAttribute('href')")),
         (SALA, "Conferir", "Sala de estar", "#i-conferir"), "a tela Conferir, com a volta para o cômodo")
    li = await pg.evaluate(LINHAS)
    r.eq((len(li), {x[1] for x in li}, await pg.evaluate(CONTA), await pg.evaluate(GRUPOS)), (12, {""}, "0 de 12", {"Itens": "0 de 12"}), "os 12, nenhum marcado")
    m = await pg.evaluate(MEDIDAS, ".pick-grid")
    r.check(all((x["linhas"], x["altos"], x["fora"], x["lado"]) == (1, [50], 0, False) for x in m), f"os dois botões de 50 px embaixo do item ({m[0]})")
    r.eq((await pg.evaluate(OVERFLOW), await pg.evaluate(PE)), (True, {"lado": True, "larg": 175, "alto": 50, "direita": True, "visivel": True}), "no pé, a conta e o Terminar")

    # -- marcar: na hora, sem a linha sair do lugar; o mesmo toque tira; o outro troca
    y = await pg.evaluate("document.querySelectorAll('.conf-li')[2].getBoundingClientRect().top")
    await toca("sal-001", "aqui")
    r.eq((await pg.evaluate(LINHAS))[0], ["Sofá de 3 lugares cinza-azulado", "Está aqui"], "marcado na hora")
    await toca("sal-002", "nao")
    await ate(lambda: marcas() == (["sal-001"], ["sal-002"]), "as duas marcas no servidor")
    r.eq((await pg.evaluate(CONTA), await pg.evaluate(GRUPOS), await pg.evaluate("document.querySelectorAll('.conf-li')[2].getBoundingClientRect().top") == y), ("2 de 12", {"Itens": "2 de 12"}, True), "2 de 12, sem a lista se mexer")
    await toca("sal-002", "aqui")
    r.eq((await pg.evaluate(LINHAS))[1][1], "Está aqui", "o outro botão troca")
    await toca("sal-001", "aqui")
    await ate(lambda: marcas() == (["sal-002"], []), "o mesmo toque tira")
    r.eq(((await pg.evaluate(LINHAS))[0][1], await pg.evaluate(CONTA)), ("", "1 de 12"), "a conta volta")
    r.eq(await pg.evaluate("document.activeElement.dataset.id + document.activeElement.dataset.v"), "sal-001aqui", "o teclado fica no botão tocado")
    # três toques seguidos: vão em fila, sem perder nenhum
    for iid in ("sal-003", "sal-004", "sal-005"):
        await toca(iid, "aqui")
    await ate(lambda: marcas() == (["sal-002", "sal-003", "sal-004", "sal-005"], []), "toques seguidos: todos guardados")

    # -- procurar, e fechar e abrir o grupo
    await pg.fill('[data-busca="conf"]', "sal-009")
    r.eq([x[0] for x in await pg.evaluate(LINHAS)], ["Soundbar"], "procurar pelo código")
    await pg.fill('[data-busca="conf"]', "nada disso")
    r.eq(await pg.evaluate(LINHAS), [], "nada achado")
    await pg.fill('[data-busca="conf"]', "")
    await pg.click(".conferir .dobrar-tudo")
    r.eq(await pg.evaluate(LINHAS), [], "Fechar tudo")
    await pg.click(".conferir .zone > .zone-h")
    r.eq(len(await pg.evaluate(LINHAS)), 12, "o título abre o grupo")

    # -- sair e voltar; continuar noutro aparelho
    await pg.click(".uplink")
    await pg.wait_for_selector(".rhead-acts")
    r.eq((await pg.evaluate(STATS))[-1], "Conferindo: 4 de 12", "no cômodo, até onde foi")
    await r.open(pg, SALA, ".conf-li")
    c2, pc = await r.page(b, "pc", "dark", accent="ouro")
    await r.open(pc, SALA, ".conf-li")
    r.eq(await pc.evaluate(CONTA), "4 de 12", "no computador, continua dali")
    await toca("sal-006", "nao", pc)
    await pg.wait_for_function("() => document.querySelector('[data-slot=\"conf-n\"]').textContent === '5 de 12'", timeout=30000)
    r.eq((await pg.evaluate(LINHAS))[5][1], "Não achei", "a marca do computador chega ao celular")

    # -- sem conexão: as marcas ficam na tela e vão sozinhas na volta
    await ctx.set_offline(True)
    await toca("sal-007", "aqui")
    await aviso("Sem conexão com o Home Assistant. As marcas vão sozinhas quando voltar.")
    await toca("sal-008", "aqui")
    await pg.wait_for_timeout(300)
    r.eq((await pg.evaluate(CONTA), len(marcas()[0])), ("7 de 12", 4), "marcados aqui, sem ter ido")
    await pg.click('[data-act="conf-terminar"]')
    await pg.click("dialog[open] [data-r='aqui']")
    await aviso("Tente de novo.")
    r.eq(await pg.evaluate(CONTA), "7 de 12", "o Terminar sem conexão: continua conferindo")
    await ctx.set_offline(False)
    await ate(lambda: "sal-008" in marcas()[0], "na volta, foram sozinhas")
    r.eq(marcas(), (["sal-002", "sal-003", "sal-004", "sal-005", "sal-007", "sal-008"], ["sal-006"]), "todas elas")

    # -- terminar com itens sem marca: a pergunta; fechar a janela continua conferindo
    await pg.click('[data-act="conf-terminar"]')
    await pg.wait_for_selector("dialog[open] .dlg-intro")
    r.eq((await pg.text_content("dialog[open] h2"), await pg.text_content("dialog[open] .dlg-intro"), [x.strip() for x in await pg.locator("dialog[open] .dlg-f .btn").all_text_contents()]),
         ("Terminar a conferência", "5 itens ficaram sem marca. Estão aqui?", ["Não achei", "Estão aqui"]), "a pergunta")
    await pg.click("dialog[open] [data-x]")
    await pg.wait_for_selector("dialog[open]", state="detached")
    r.eq((conf().get("fim"), await pg.evaluate(CONTA)), (None, "7 de 12"), "fechar: nada termina")
    for iid in ("sal-009", "sal-010", "sal-011"):
        await toca(iid, "aqui")
    await toca("sal-012", "nao")
    await pg.click('[data-act="conf-terminar"]')
    r.eq((await pg.text_content("dialog[open] .dlg-intro"), (await pg.text_content("dialog[open] [data-r='aqui']")).strip()), ("1 item ficou sem marca. Está aqui?", "Está aqui"), "um só")
    await pg.click("dialog[open] [data-r='nao']")
    await pg.wait_for_selector("#conf-fim")
    r.eq((conf()["n"], sorted(conf()["nao"])), (9, ["sal-001", "sal-006", "sal-012"]), "terminada: o sem marca entrou no Não achei")
    r.eq((await pg.text_content("#conf-fim h2"), await pg.text_content("#conf-fim .lead"), await pg.evaluate(GRUPOS)), (f"Conferido em {dia()}", "9 itens estavam aqui.", {"Não achei": "3 itens"}), "o dia, quantos e os que não achou")
    r.eq([await pg.locator('.conf-li [data-act]').all_text_contents()][0][:4], ["Achei", "Mudar de lugar", "Vendido", "Apagar"], "o que fazer com cada um")
    m = await pg.evaluate(MEDIDAS, ".conf-acts")
    r.check(all((x["linhas"], x["altos"], x["fora"]) == (2, [50], 0) for x in m) and await pg.evaluate(OVERFLOW), f"dois em cada linha no celular ({m[0]})")
    r.eq((await pc.wait_for_selector("#conf-fim", timeout=30000)) is not None, True, "o computador também mostra terminada")
    for tela, onde in ((pg, "390 px"), (pc, "1280 px")):
        r.eq(await tela.evaluate("Math.round(document.querySelector('#conf-fim + .zone').getBoundingClientRect().top - document.querySelector('#conf-fim').getBoundingClientRect().bottom)"), 18, f"{onde}: 18 px entre os dois cartões")
    m = await pc.evaluate(MEDIDAS, ".conf-acts")
    r.check(all((x["linhas"], x["altos"], x["fora"], x["lado"]) == (1, [50], 0, True) and x["nome"] >= 160 for x in m), f"no computador, os quatro ao lado do nome ({m})")
    r.check(min(await pc.evaluate(CONTRASTE, ["#conf-fim .lead", ".conf-acts .btn.danger", ".conferir .zone .zs"])) >= 4.5, "no escuro, dá para ler")

    # -- o Achei, com o Desfazer
    await pg.click('[data-act="conf-achei"][data-id="sal-012"]')
    t = await aviso("Livros variados: está aqui")
    r.eq((conf()["n"], sorted(conf()["nao"]), await pg.text_content("#conf-fim .lead")), (10, ["sal-001", "sal-006"], "10 itens estavam aqui."), "o Achei sai da lista e entra na conta")
    await t.locator("button").click()
    await pg.wait_for_selector('[data-act="conf-achei"][data-id="sal-012"]')
    r.eq((conf()["n"], len(conf()["nao"])), (9, 3), "o Desfazer")

    # -- Mudar de lugar, Vendido e Apagar: cada um sai da lista
    await pg.click('[data-act="item-move"][data-id="sal-006"]')
    await pg.wait_for_selector("dialog[open] [data-mv]")
    await pg.click("dialog[open] .pick-grid button:has-text('Quarto')")
    await pg.click("dialog[open] [data-ok]")
    await pg.wait_for_selector('[data-act="item-move"][data-id="sal-006"]', state="detached")
    r.eq((next(i for i in r.data()["items"] if i["id"] == "sal-006")["room"], await pg.evaluate(GRUPOS)), ("quarto", {"Não achei": "2 itens"}), "Mudar de lugar")
    await pg.click('[data-act="venda-vendido"][data-id="sal-012"]')
    await pg.fill("#vd-valor", "80")
    await pg.click("dialog[open] [data-ok]")
    await pg.wait_for_selector('[data-act="venda-vendido"][data-id="sal-012"]', state="detached")
    r.eq(([x["name"] for x in r.data()["sold"]][-1:], await pg.evaluate(GRUPOS)), (["Livros variados"], {"Não achei": "1 item"}), "Vendido")
    await pg.click('[data-act="item-apagar"][data-id="sal-001"]')
    await pg.click("dialog[open] .btn.danger")
    t = await aviso("Item apagado")
    r.eq((any(i["id"] == "sal-001" for i in r.data()["items"]), await pg.locator(".conf-li").count(), await pg.text_content("#conf-fim .lead")), (False, 0, "Os 9 itens estavam aqui."), "Apagar: a lista acabou")
    await t.locator("button").click()
    await pg.wait_for_selector('[data-act="item-apagar"][data-id="sal-001"]')
    r.eq(await pg.evaluate(GRUPOS), {"Não achei": "1 item"}, "o Desfazer do Apagar o traz de volta à lista")
    await pg.click(".uplink")
    await pg.wait_for_selector(".rhead-acts")
    r.eq((await pg.evaluate(STATS))[-1], f"Conferido em {dia()}", "no cômodo, o dia")
    await r.open(pg, SALA, "#conf-fim")
    await pg.evaluate(VOLTA)
    await pg.wait_for_selector(".rhead-acts")
    r.eq((await pg.evaluate("location.hash"), await pg.locator(".rhead-acts").count()), ("#/c/sala", 1), "arrastar para a direita volta para o cômodo")

    # -- Conferir de novo: só vale com a primeira marca
    await r.open(pg, SALA, "#conf-fim")
    await pg.click('[data-act="conf-nova"]')
    await pg.wait_for_selector(".conf-pe")
    r.eq((await pg.evaluate(CONTA), {x[1] for x in await pg.evaluate(LINHAS)}, bool(conf().get("fim"))), ("0 de 10", {""}, True), "tudo sem marca, e a de antes ainda vale")
    await pg.click(".uplink")
    await pg.wait_for_selector(".rhead-acts")
    await r.open(pg, SALA, "#conf-fim")
    r.check(conf().get("fim"), "saiu sem marcar: fica a de antes")
    # duas pessoas tocam em Conferir de novo: a marca da segunda entra na que a primeira começou
    await r.open(pc, SALA, "#conf-fim")
    for tela in (pg, pc):
        await tela.click('[data-act="conf-nova"]')
    await toca("sal-002", "aqui")
    await ate(lambda: marcas() == (["sal-002"], []) and conf().get("antes"), "a primeira marca começa a nova, com o dia da de antes")
    await pc.wait_for_function("() => document.querySelector('[data-slot=\"conf-n\"]').textContent === '1 de 10'", timeout=30000)
    await toca("sal-003", "aqui", pc)
    await ate(lambda: marcas() == (["sal-002", "sal-003"], []), "a marca da outra pessoa entra na mesma conferência")
    r.eq(await pc.evaluate(CONTA), "2 de 10", "e as duas telas contam igual")
    # todos marcados: termina sem perguntar
    for x in r.data()["items"]:
        if x["room"] == "sala" and x["id"] not in ("sal-002", "sal-003"):
            await toca(x["id"], "aqui")
    await pg.click('[data-act="conf-terminar"]')
    await pg.wait_for_selector("#conf-fim")
    r.eq((await pg.text_content("#conf-fim .lead"), await pg.locator(".conf-li").count()), ("Os 10 itens estavam aqui.", 0), "todos: sem a pergunta e sem a lista")

    # -- outro aparelho terminou enquanto este marcava: tirar uma marca não dá mais, e a tela conta o que houve
    post("cozinha", marcas={"coz-001": "aqui"})
    await r.open(pg, "#/c/cozinha/conferir", ".conf-li")
    await pg.evaluate("window.fetch = ((f) => (u, o) => String(u).includes('api/rev') ? new Promise(() => {}) : f(u, o))(window.fetch)")
    post("cozinha", terminar=True, resto="nao")
    await toca("coz-001", "aqui")
    await aviso("Esta conferência já terminou. Toque em Conferir de novo para começar outra.")
    await pg.wait_for_selector("#conf-fim")
    r.eq((await pg.text_content("#conf-fim .lead"), await pg.evaluate(GRUPOS)), ("1 item estava aqui.", {"Não achei": "6 itens"}), "a tela mostra terminada")
    # o Achei e o Desfazer sem conexão: o aviso
    await ctx.set_offline(True)
    await pg.click('[data-act="conf-achei"][data-id="coz-002"]')
    await aviso("Sem conexão com o Home Assistant. Tente de novo.")
    r.eq(await pg.evaluate(GRUPOS), {"Não achei": "6 itens"}, "sem conexão, o Achei não muda a lista")
    await ctx.set_offline(False)

    # a sessão que expira não joga as marcas fora, e recarregar a tela também não
    async def nega(route):
        await route.fulfill(status=401, content_type="application/json", body="{}")
    r.api("POST", "api/rooms/cozinha/conferir", {"de_novo": True, "marcas": {"coz-001": "aqui"}})
    await r.open(pg, "#/mais", ".menu-list")
    await pg.reload()
    await r.open(pg, "#/c/cozinha/conferir", ".conf-li")
    await ctx.set_offline(True)
    await toca("coz-002", "nao")
    await aviso("As marcas vão sozinhas quando voltar.")
    await pg.route("**/conferir", nega)
    await ctx.set_offline(False)
    await aviso("A sessão do Home Assistant expirou. Recarregue a página. As marcas vão sozinhas quando voltar.")  # o motivo mudou: avisa também
    await toca("coz-003", "aqui")
    await pg.wait_for_timeout(300)
    na_casa = lambda: next(x for x in r.data()["rooms"] if x["id"] == "cozinha")["conf"]  # noqa: E731
    r.eq((await pg.evaluate(CONTA), na_casa()["nao"]), ("3 de 7", []), "marcados aqui, sem ter ido")
    await pg.reload()
    await pg.wait_for_selector(".conf-li")
    r.eq((await pg.evaluate(CONTA), na_casa()["nao"]), ("3 de 7", []), "depois de recarregar, as marcas continuam na tela")
    await pg.unroute("**/conferir")
    await pg.reload()
    await pg.wait_for_selector(".conf-li")
    await ate(lambda: (na_casa()["aqui"], na_casa()["nao"]) == (["coz-001", "coz-003"], ["coz-002"]), "e vão sozinhas quando o app abre de novo")
    r.eq(await pg.evaluate("localStorage.getItem('inv:conferir-fila')"), "{}", "nada fica guardado depois de ir")
    # 1.226.0: a marca de mais de um dia atrás mudava uma conferência que outra pessoa já tinha terminado
    r.api("POST", "api/rooms/cozinha/conferir", {"terminar": True, "resto": "aqui"})
    antes = na_casa()
    await pg.evaluate("localStorage.setItem('inv:conferir-fila', JSON.stringify({cozinha: {em: Date.now() - 2 * 864e5, nova: false, marcas: {'coz-001': 'nao'}}}))")
    await pg.reload()
    await aviso("têm mais de um dia e não entraram. Confira de novo.")
    await pg.wait_for_timeout(600)
    r.eq((na_casa(), await pg.evaluate("localStorage.getItem('inv:conferir-fila')")), (antes, "{}"), "a marca velha não entra e sai do aparelho, com o aviso")

    # -- as zonas, o emprestado, o cômodo sem itens e o que não existe
    r.api("PUT", "api/settings", {"zones": True})
    r.api("PUT", "api/items/qua-001", {"lentTo": "Beto"})
    post("quarto", marcas={"qua-002": "aqui"}, terminar=True, resto="nao")
    await r.open(pg, "#/c/quarto/conferir", "#conf-fim")
    await pg.click('[data-act="conf-nova"]')
    await pg.wait_for_selector(".conf-pe")
    zonas = {i.get("zone") for i in r.data()["items"] if i["room"] == "quarto" and not i.get("lentTo")}
    g = await pg.evaluate(GRUPOS)
    r.eq((set(g), g["Emprestados"], await pg.evaluate(CONTA)), ({z or "Sem zona" for z in zonas} | {"Emprestados"}, "1 item", "0 de 6"), "um grupo por zona; o emprestado, fora da conta")
    r.eq(await pg.locator(".conferir .zone:last-of-type [data-act='conf-marca'], .conferir .zone:last-of-type .emp-tag").count(), 1, "o emprestado sem os dois botões, com quem está")
    r.api("POST", "api/rooms", {"name": "Edícula"})
    await r.open(pg, "#/c/edicula", ".rhead")
    r.eq(await pg.locator(".rhead-acts").count(), 0, "cômodo sem itens: sem o Conferir")
    await r.open(pg, "#/c/edicula/conferir", ".conferir .empty")
    r.eq((await pg.text_content(".conferir .empty h2"), (await pg.text_content(".conferir .empty .btn")).strip()), ("Nenhum item para conferir", "Ver o cômodo"), "o endereço direto diz o que houve")
    novo = r.api("POST", "api/items", {"room": "edicula", "name": "Escada de alumínio", "lentTo": "Carla"})["item"]["id"]
    await r.open(pg, "#/mais", ".menu-list")
    await r.open(pg, "#/c/edicula/conferir", ".conferir .empty p")
    r.eq(await pg.text_content(".conferir .empty p"), "Os emprestados ficam de fora.", "só com emprestado")
    r.api("PUT", f"api/items/{novo}", {"lentTo": ""})
    post("edicula", terminar=True, resto="nao")
    await r.open(pg, "#/mais", ".menu-list")
    await r.open(pg, "#/c/edicula/conferir", "#conf-fim")
    r.eq(await pg.text_content("#conf-fim .lead"), "Nenhum item estava aqui.", "nenhum")
    await r.open(pg, "#/c/porao/conferir", "#view .empty")
    r.eq(await pg.text_content("#view .empty h2"), "Cômodo não encontrado", "o cômodo que não existe")
    await ctx.close()
    await c2.close()

    # -- as medidas nas outras larguras, claro e escuro
    post("sala", de_novo=True, marcas={"sal-002": "aqui", "sal-003": "nao"})
    for size, esq, lado, colunas in (("estreito", "light", False, 1), ("tablet", "light", True, 1), ("t1000", "dark", True, 1), ("pc", "light", False, 2)):
        ctx, pg = await r.page(b, size, esq, accent="ouro")
        await r.open(pg, "#/c/sala", ".rhead-acts")
        larg = await pg.evaluate("Math.round(document.querySelector('.rhead-acts .btn').getBoundingClientRect().width)")
        r.check((larg == 280) if size in ("t1000", "pc") else larg >= 280, f"{size}: o Conferir com {larg} px")
        vaos = await pg.evaluate("""() => { const q = [...document.querySelectorAll('.rhead .stats > *')].map((e) => e.getBoundingClientRect()), l = [...new Set(q.map((x) => Math.round(x.top)))];
          return l.slice(1).map((t) => Math.round(t - Math.max(...q.filter((x) => Math.round(x.top) < t).map((x) => x.bottom)))); }""")
        r.check(all(v <= 6 for v in vaos), f"{size}: as linhas do que há no cômodo, juntas ({vaos})")
        await r.open(pg, SALA, ".conf-li")
        m = await pg.evaluate(MEDIDAS, ".pick-grid")
        varios = [x for x in m if size != "pc" or x["larg"] > 141]  # no computador, o sozinho na zona fica com os botões ao lado
        r.check(all(x["linhas"] == 1 and x["altos"] == [50] and x["fora"] == 0 for x in m) and all(x["lado"] == lado for x in varios), f"{size}: os dois botões inteiros, {'ao lado' if lado else 'embaixo'} do nome ({m[0]})")
        r.eq(await pg.evaluate("(() => { const l = [...document.querySelectorAll('.conf-li')]; return l[0].getBoundingClientRect().top === l[1].getBoundingClientRect().top ? 2 : 1; })()"), colunas, f"{size}: as colunas")
        pe = await pg.evaluate(PE)
        r.check(pe["lado"] and pe["direita"] and pe["alto"] == 50 and (pe["larg"] == 280 or size in ("estreito", "tablet")), f"{size}: o pé ({pe})")
        r.check(await pg.evaluate(OVERFLOW) and min(await pg.evaluate(CONTRASTE, [".conferir .muted", ".conf-li .pk.on", ".conf-li .pk:not(.on)", ".conf-n"])) >= 4.5, f"{size}: sem rolagem para o lado e com contraste")
        await r.shot(pg, f"lista-{size}")
        await ctx.close()
    await b.close()


main("conferir", body)
