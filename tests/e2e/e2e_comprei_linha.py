"""1.223.0, IN-R02 (o consumível que acabou, ou está acabando, resolvido direto no Agora): cada linha do cartão Consumíveis
acabando é a linha da tela Consumíveis, com os mesmos botões na mesma ordem, e as duas ganham o **Comprei hoje**: a mesma
duração, contada de hoje, com o Desfazer. No celular os botões ficam embaixo e o nome sai inteiro. A linha do Agora fica no
lugar enquanto a pessoa toca no − e no +, e o foco do teclado fica no botão. O EconomIA é de mentira; itens e datas inventados."""
import json
import os
import sys
import tempfile
import threading
from datetime import datetime, timedelta
from http.server import ThreadingHTTPServer
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "integration"))
from test_economia import CHAVE, EconomiaFalso  # noqa: E402  o mesmo EconomIA de mentira dos testes do servidor

from e2e_lib import CONTRASTE, OVERFLOW, SIZES, main  # noqa: E402

SIZES.update(c360=(360, 780, True), c375=(375, 812, True), c390=(390, 844, True), t1000=(1000, 800, False))
FILTRO, CREME, PILHAS, SABAO = "Filtro de água da geladeira", "Creme de massagem para as costas e os ombros da Maria Aparecida", "Pilhas do controle", "Sabão em pó"
# os botões à vista da linha de um item: a ação, o nome, a classe e o ícone
BOTOES = """([raiz, id]) => { const li = [...document.querySelectorAll(raiz + ' li')].find((l) => l.querySelector(`a.irow[href="#/i/${id}"]`));
  return [...li.querySelectorAll('.iv-btn, .iacts .ia-b')].filter((b) => b.offsetParent).map((b) => [b.dataset.act, b.getAttribute('aria-label') || b.title || '', [...b.classList].sort().join(' '), b.querySelector('use')?.getAttribute('href') || '']); }"""
# cada linha: os botões numa linha só, embaixo do nome e do código, dentro da linha, com a altura do dedo; o nome inteiro
LINHAS = """(raiz) => [...document.querySelectorAll(raiz + ' li.ia-li')].map((li) => { const R = (e) => e.getBoundingClientRect(), nm = li.querySelector('.nm'), bs = [...li.querySelectorAll('.iacts .ia-b')].filter((b) => b.offsetParent).map(R), c = R(li);
  return { nome: nm.textContent.trim(), larg: Math.round(R(nm).width), inteiro: nm.scrollHeight <= nm.clientHeight + 1 && nm.scrollWidth <= nm.clientWidth + 1 && getComputedStyle(nm).webkitLineClamp === 'none',
    n: bs.length, filas: new Set(bs.map((b) => Math.round(b.top))).size, embaixo: Math.min(...bs.map((b) => b.top)) >= R(li.querySelector('.meta')).bottom - 1,
    dentro: bs[0].left >= c.left - 1 && bs[bs.length - 1].right <= c.right + 1, vao: Math.min(...bs.slice(1).map((b, i) => b.left - bs[i].right)), lado: Math.round(Math.min(...bs.map((b) => Math.min(b.width, b.height)))), esq: Math.round(c.left) }; })"""
CONS = "[...document.querySelectorAll('#home-cons li .nm')].map((e) => e.textContent.trim())"
CONTA = "[document.querySelector('#home-cons .cnt')?.textContent.trim() || '', document.querySelector('#tabbar .badge')?.textContent || '', document.querySelector('#side .side-badge')?.textContent || '']"
FOCO = "[document.activeElement.dataset?.act || '', document.activeElement.dataset?.id || '']"


async def body(r, p):
    eco = ThreadingHTTPServer(("127.0.0.1", 0), EconomiaFalso)
    threading.Thread(target=eco.serve_forever, daemon=True).start()
    EconomiaFalso.estado = {"na_lista": False, "vezes": 0, "ultima": None, "compras": [], "reposicao": None}
    EconomiaFalso.nomes = set()
    arq = os.path.join(tempfile.mkdtemp(prefix="inv-comprei-"), "integracao.json")
    with open(arq, "w", encoding="utf-8") as f:
        json.dump({"app": "economia", "nome": "EconomIA", "versao": "1.47.0", "url": f"http://127.0.0.1:{eco.server_address[1]}", "ip_url": None,
                   "chave": CHAVE, "compras": "/api/integracao/compras"}, f)
    # o servidor dos testes fixa o hoje (INV_HOJE); aqui, o hoje da tela, para as duas contas baterem
    hoje = datetime.now(ZoneInfo(os.environ.get("TZ") or "America/Sao_Paulo")).date()
    r.start(search=False, env={"INV_ECONOMIA": arq, "INV_HOJE": hoje.isoformat()})
    r.api("PUT", "api/settings", {"consumiveis": True})
    r.api("POST", "api/rooms", {"kind": "consumiveis"})

    def em(dias):
        return (hoje + timedelta(days=dias)).strftime("%d/%m")

    def cons(nome, dur=0, ha=0):
        """Um consumível com a duração contada de `ha` dias atrás."""
        return r.api("POST", "api/items", {"room": "consumiveis", "name": nome, "_restore": True,
                                           **({"dur": dur, "durAt": f"{(hoje - timedelta(days=ha)).isoformat()}T08:00:00"} if dur else {})})["item"]["id"]
    filtro, creme, pilhas, sabao = cons(FILTRO, 30, 40), cons(CREME, 30, 29), cons(PILHAS, 5, 3), cons(SABAO, 30, 26)
    esponja = cons("Esponja de aço")
    cons("Café em grãos", 60)
    ordem = [FILTRO, CREME, PILHAS, SABAO]

    def item(k):
        return next(i for i in r.data()["items"] if i["id"] == k)

    def dura(k):
        i = item(k)
        return i["dur"], i["durAt"][:10]
    antes = {k: dura(k) for k in (filtro, creme, pilhas, sabao)}

    def bt(k, act, raiz="#home-cons"):
        return f'{raiz} [data-act="{act}"][data-id="{k}"]'

    b = await r.browser(p)

    # -- as mesmas linhas nas duas telas, em todas as larguras
    for size, scheme in (("estreito", "light"), ("c360", "dark"), ("c375", "light"), ("cel", "dark"), ("c390", "light"), ("t1000", "dark"), ("pc", "light")):
        tag = f"[{size} {scheme}]"
        ctx, pg = await r.page(b, size, scheme)
        await r.open(pg, "#/", "#home-cons .iacts")
        r.eq(await pg.evaluate(CONS), ordem, f"{tag} do que acabou há mais tempo ao que acaba por último")
        do_agora = {k: await pg.evaluate(BOTOES, ["#home-cons", k]) for k in antes}
        linhas = await pg.evaluate(LINHAS, "#home-cons")
        for li in linhas:
            r.check(li["inteiro"] and li["filas"] == 1 and li["embaixo"] and li["dentro"] and li["vao"] >= 3.5 and li["lado"] >= 34,
                    f"{tag} «{li['nome'][:28]}»: o nome inteiro e os botões numa linha só, embaixo dele, sem encostar ({li})")
        colunas = len({li["esq"] for li in linhas})
        r.eq(colunas, 2 if size == "pc" else 1, f"{tag} as colunas do cartão")
        r.eq([x for x in await pg.evaluate(CONTRASTE, ["#home-cons .ia-comprei", "#home-cons .iv-btn .val"]) if x is None or x < (3 if scheme == "dark" else 3)], [], f"{tag} o ícone e a data se veem")
        r.check(await pg.evaluate(OVERFLOW), f"{tag} nada passa da largura")
        await pg.locator("#home-cons").scroll_into_view_if_needed()
        await r.shot(pg, f"agora-{size}")
        await r.open(pg, "#/consumiveis", ".mscreen.cons .ia-li")
        for k in antes:
            r.eq(do_agora[k], await pg.evaluate(BOTOES, [".mscreen.cons", k]), f"{tag} «{item(k)['name'][:28]}»: os mesmos botões da tela Consumíveis")
        acts = [x[0] for x in do_agora[filtro]]
        r.eq(acts, ["linha-dur", "dur-menos", "dur-mais", "linha-comprei", "item-substituir", "linha-compra", "linha-amei", *(["item-edit"] if SIZES[size][0] > 380 else [])], f"{tag} a data, o −, o +, o Comprei hoje, o Substituir, o carrinho, o Amei e o lápis")
        r.eq([x for x in do_agora[filtro] if x[0] == "linha-comprei"], [["linha-comprei", "Comprei hoje", "ia-b ia-comprei so-ic", "#i-comprei"]], f"{tag} o nome e o ícone do Comprei hoje")
        r.check("linha-comprei" not in [x[0] for x in await pg.evaluate(BOTOES, [".mscreen.cons", esponja])], f"{tag} sem duração, não há o que contar: sem o Comprei hoje")
        r.check(await pg.evaluate(OVERFLOW), f"{tag} a tela Consumíveis também cabe")
        await ctx.close()

    # -- no Agora, pelo celular
    ctx, pg = await r.page(b, "c390", "dark")
    await r.open(pg, "#/", "#home-cons .iacts")

    async def conta(n):
        await pg.wait_for_function("(n) => document.querySelectorAll('#home-cons li').length === n", arg=n, timeout=6000)
        r.eq((await pg.evaluate(CONTA))[:2], [str(n), str(n)], f"o número do título e o da aba: {n}")

    async def aviso(texto):
        t = pg.locator(".toast", has_text=texto)
        await t.first.wait_for(timeout=6000)
        return t.first
    await conta(4)
    await pg.click(f'#home-cons a.irow[href="#/i/{filtro}"] .nm')
    await pg.wait_for_selector("dialog.sheet[open]")
    r.check(pg.url.endswith(f"#/i/{filtro}"), "o toque no nome continua abrindo a ficha")
    await pg.keyboard.press("Escape")
    await pg.wait_for_selector("dialog.sheet[open]", state="detached")
    await pg.click(bt(filtro, "linha-dur"))
    await pg.wait_for_selector("dialog[open] .linha-dur")
    r.check(True, "o toque na data abre a Duração, como nos Consumíveis")
    await pg.keyboard.press("Escape")
    await pg.wait_for_selector("dialog[open]", state="detached")

    # o Comprei hoje: a mesma duração, contada de hoje; a linha sai, o número cai, e o Desfazer volta como era
    await pg.click(bt(filtro, "linha-comprei"))
    t = await aviso(f"Compra registrada: {FILTRO}, até {em(30)}")
    r.eq(dura(filtro), (30, hoje.isoformat()), "gravou: 30 dias, contados de hoje")
    r.eq(await pg.evaluate(CONS), ordem[1:], "com a compra registrada, a linha sai do Agora")
    await conta(3)
    await r.shot(pg, "comprei-390")
    await t.locator("button", has_text="Desfazer").click()
    await conta(4)
    r.eq((dura(filtro), await pg.evaluate(CONS)), (antes[filtro], ordem), "o Desfazer volta a duração de antes e a linha, no lugar dela")

    # dois toques seguidos: uma compra só
    pedidos = []
    pg.on("request", lambda q: pedidos.append(q.url) if q.method == "PUT" and q.url.endswith(f"/api/items/{filtro}") else None)
    await pg.evaluate("(s) => { const b = document.querySelector(s); b.click(); b.click(); }", bt(filtro, "linha-comprei"))
    await conta(3)
    r.eq(len(pedidos), 1, "dois toques seguidos no Comprei hoje gravam uma vez só")
    await pg.locator(".toast", has_text=f"Compra registrada: {FILTRO}").last.locator("button", has_text="Desfazer").click()
    await conta(4)

    # o que dura até 5 dias continua no cartão, com a data nova
    await pg.click(bt(pilhas, "linha-comprei"))
    t = await aviso(f"Compra registrada: {PILHAS}, até {em(5)}")
    r.eq(await pg.evaluate(CONS), [FILTRO, CREME, SABAO, PILHAS], "as pilhas de 5 dias acabam em 5 dias: ficam no cartão, por último")
    await t.locator("button", has_text="Desfazer").click()
    await pg.wait_for_function("(q) => [...document.querySelectorAll('#home-cons li .nm')].map((e) => e.textContent.trim()).join('|') === q", arg="|".join(ordem), timeout=6000)

    # o − e o +: enquanto a pessoa toca, a linha fica onde estava; gravado, ela vai para o lugar dela
    for _ in range(3):
        await pg.click(bt(pilhas, "dur-mais"))
    r.eq(await pg.evaluate(CONS), ordem, "tocando no +, a linha não sai do lugar")
    r.check("8 dias" in " ".join((await pg.text_content(f'#home-cons li:has(> a.irow[href="#/i/{pilhas}"])')).split()), "e o quanto dura muda na hora")
    r.eq(dura(pilhas), antes[pilhas], "grava só depois do último toque")
    t = await aviso(f"{PILHAS}: 8 dias, até {em(5)}")
    r.eq(dura(pilhas), (8, antes[pilhas][1]), "gravou uma vez, mais 3 dias")
    await t.locator("button", has_text="Desfazer").click()
    await pg.wait_for_timeout(600)
    r.eq(dura(pilhas), antes[pilhas], "e o Desfazer volta")
    for _ in range(3):
        await pg.click(bt(sabao, "dur-mais"))
    r.eq(await pg.evaluate(CONS), ordem, "passou dos 5 dias: a linha fica à mão até gravar")
    t = await aviso(f"{SABAO}: 33 dias, até {em(7)}")
    await conta(3)
    r.eq(await pg.evaluate(CONS), ordem[:3], "gravado, ela sai")
    await t.locator("button", has_text="Desfazer").click()
    await conta(4)

    # o + e, em seguida, o Comprei hoje: os dias postos valem, e o Desfazer volta só a compra
    await pg.click(bt(sabao, "dur-mais"))
    await pg.click(bt(sabao, "linha-comprei"))
    t = await aviso(f"Compra registrada: {SABAO}, até {em(31)}")
    r.eq(dura(sabao), (31, hoje.isoformat()), "31 dias, contados de hoje")
    await t.locator("button", has_text="Desfazer").click()
    await conta(4)
    r.eq(dura(sabao), (31, antes[sabao][1]), "o Desfazer da compra guarda o dia a mais")
    r.api("POST", "api/items/bulk", {"items": [{"id": sabao, "dur": 30, "durAt": f"{antes[sabao][1]}T08:00:00"}]})

    # o servidor recusa: o aviso, o botão volta a valer e nada muda
    await r.open(pg, "#/", "#home-cons .iacts")
    await pg.route(f"**/api/items/{filtro}", lambda rota: rota.fulfill(status=500, json={"error": "Sem espaço no disco."}))
    await pg.click(bt(filtro, "linha-comprei"))
    await aviso("Sem espaço no disco.")
    r.eq([await pg.is_disabled(bt(filtro, "linha-comprei")), dura(filtro), await pg.evaluate(CONS)], [False, antes[filtro], ordem], "com o erro, o botão continua valendo e nada muda")
    await pg.unroute(f"**/api/items/{filtro}")

    # -- na tela Consumíveis, o mesmo botão
    await r.open(pg, "#/consumiveis", ".mscreen.cons .ia-li")
    await pg.click(bt(filtro, "linha-comprei", ".mscreen.cons"))
    t = await aviso(f"Compra registrada: {FILTRO}, até {em(30)}")
    r.eq(dura(filtro), (30, hoje.isoformat()), "nos Consumíveis: gravou igual")
    r.check(f"até {em(30)}" in " ".join((await pg.text_content(f'.mscreen.cons li:has(> a.irow[href="#/i/{filtro}"])')).split()), "e a linha já diz a data nova")
    await t.locator("button", has_text="Desfazer").click()
    await pg.wait_for_timeout(600)
    r.eq(dura(filtro), antes[filtro], "o Desfazer volta")
    await ctx.close()

    # -- pelo teclado, no computador: o foco fica no botão; quando a linha sai, no mesmo botão da seguinte
    ctx, pg = await r.page(b, "pc", "light")
    await r.open(pg, "#/", "#home-cons .iacts")
    await pg.focus(bt(pilhas, "dur-mais"))
    for _ in range(3):
        await pg.keyboard.press("Enter")
    r.eq(await pg.evaluate(FOCO), ["dur-mais", pilhas], "tocando no + pelo teclado, o foco fica no +")
    t = await aviso(f"{PILHAS}: 8 dias, até {em(5)}")
    r.eq(await pg.evaluate(FOCO), ["dur-mais", pilhas], "e continua nele depois de gravar")
    await t.locator("button", has_text="Desfazer").click()
    await pg.wait_for_timeout(600)
    await pg.focus(bt(filtro, "linha-comprei"))
    await pg.keyboard.press("Enter")
    await aviso(f"Compra registrada: {FILTRO}, até {em(30)}")
    r.eq(await pg.evaluate(FOCO), ["linha-comprei", creme], "a linha saiu: o foco vai para o Comprei hoje da seguinte")
    await ctx.close()

    # -- sem o EconomIA (ele parou de compartilhar): os mesmos botões, sem o carrinho
    os.remove(arq)
    ctx, pg = await r.page(b, "c390", "light")
    await r.open(pg, "#/", "#home-cons .iacts")
    r.eq([x[0] for x in await pg.evaluate(BOTOES, ["#home-cons", creme])], ["linha-dur", "dur-menos", "dur-mais", "linha-comprei", "item-substituir", "linha-amei", "item-edit"], "sem o EconomIA, sem o carrinho")
    await ctx.close()
    await b.close()
    eco.shutdown()


main("comprei-linha", body)
