"""1.174.0: no Selecionar, o Tirar da venda (Vendas) e o Arquivar (Consumíveis) de uma vez (o dono: "na seleção em massa
de consumiveis e vendas, ter o recurso do caso vendas de tirar do vendas em lote e de consumiveis, arquivar em lote"),
com o Desfazer; a tarefa que a CronologIA leva ao ResolvIA abre o Editar de lá (o dono: "ele poderia abrir o editar lá do
cronologia quando é isso aqui, tanto no resolvia quanto no inventaria"); e as cores da janela de uma categoria na largura
do campo (o dono: "as cores podem se adequar ao tamanho da tela para não ficar esse espaço vazio"). Itens, listas e
tarefas inventados."""
import json
import os
from urllib.parse import quote

from e2e_lib import OVERFLOW, TMP, FakeHA, main

LISTAS = [{"entity_id": "todo.casa", "state": "0", "attributes": {"friendly_name": "Casa", "supported_features": 1 | 16}}]
TELA_CR, TELA_RV = "/api/hassio_ingress/CrTeste_12345", "/api/hassio_ingress/RvTeste_12345"


def txt(s):
    return " ".join((s or "").split())


async def quadro_de(pg, pedaco):
    for _ in range(50):
        q = next((f for f in pg.frames if pedaco in f.url), None)
        if q:
            await q.wait_for_load_state()
            return q
        await pg.wait_for_timeout(100)
    return None


async def body(r, p):
    rv, cr = os.path.join(TMP, "rv-1174.json"), os.path.join(TMP, "cr-1174.json")
    ha = FakeHA()
    ha.states += [dict(x) for x in LISTAS]
    r.start(search=False, ha=ha, env={"INV_RESOLVIA": rv, "INV_CRONOLOGIA": cr})
    r.api("PUT", "api/settings", {"consumiveis": True})
    casa = [i for i in r.data()["items"] if i.get("room") and not i.get("archived")]
    it = casa[0]

    def resolvia(**mais):
        with open(rv, "w", encoding="utf-8") as f:
            json.dump({"app": "ResolvIA", "nome": "ResolvIA", "prazos": True, "listas": [{"id": "todo.casa", "nome": "Casa", "prazo": True}],
                       "equipamentos": {"lista": [], "tarefas": {"todo.casa": {"trocar o filtro": it["id"], "varrer a garagem": it["id"]}}}, **mais}, f)

    with open(cr, "w", encoding="utf-8") as f:
        json.dump({"app": "CronologIA", "nome": "CronologIA", "tela": TELA_CR,
                   "espelho": {"todo.casa": {"u-cr": {"pontos": 5, "tipo": "manutencao", "cal": "calendar.casa", "ev": "ev-123"}}}}, f)
    ha.todo_items = {"todo.casa": [{"summary": "Trocar o filtro", "uid": "u-cr", "status": "needs_action"},
                                   {"summary": "Varrer a garagem", "uid": "u-rv", "status": "needs_action"}]}
    resolvia()
    b = await r.browser(p)

    # -- a tarefa da CronologIA: o Editar de lá num quadro; a do ResolvIA, sem a tela dele, não abre
    ctx, pg = await r.page(b, "cel", "light", sem_csp=True)
    await r.open(pg, f"#/i/{it['id']}", '[data-slot="item-tarefas"] .tlist li')
    abre = await pg.evaluate("[...document.querySelectorAll('[data-slot=item-tarefas] .trow .tabre')].map(e => [e.querySelector('b').textContent.trim(), e.tagName])")
    r.eq(abre, [["Trocar o filtro", "BUTTON"], ["Varrer a garagem", "DIV"]], "sem a tela do ResolvIA, só a da CronologIA abre")
    await pg.click('[data-slot="item-tarefas"] button.tabre')
    await pg.wait_for_selector("dialog.rv-quadro iframe")
    r.eq(await pg.get_attribute("dialog.rv-quadro iframe", "src"), f"{TELA_CR}/?editar={quote('calendar.casa|ev-123', safe='')}&janela=1",
         "o Editar da CronologIA, pelo calendário e o evento")
    r.check("Abrindo o CronologIA" in await pg.text_content("dialog.rv-quadro .rv-espera"), "o Abrindo… até o pronto")
    q = await quadro_de(pg, "editar=")
    r.check(q is not None, "o quadro abriu")
    await q.evaluate("parent.postMessage({novo: 'pronto', tipo: 'editar'}, location.origin)")
    await pg.wait_for_selector("dialog.rv-quadro.pronto")
    await r.shot(pg, "cronologia-editar")
    await q.evaluate("parent.postMessage({novo: 'salvo', tipo: 'editar', nome: 'Trocar o filtro'}, location.origin)")
    await pg.locator(".toast", has_text="Salvo no CronologIA: Trocar o filtro").wait_for(timeout=6000)
    await pg.wait_for_timeout(300)
    r.eq(await pg.locator("dialog.rv-quadro").count(), 0, "salvo, o quadro fecha")
    # o evento que a CronologIA não acha mais: sem a tela do ResolvIA, o aviso
    await pg.click('[data-slot="item-tarefas"] button.tabre')
    q = await quadro_de(pg, "editar=")
    await q.evaluate("parent.postMessage({novo: 'fechou', tipo: 'editar', erro: 'evento'}, location.origin)")
    await pg.locator(".toast", has_text="O CronologIA não abriu").wait_for(timeout=6000)
    r.eq(await pg.locator("dialog.rv-quadro").count(), 0, "o quadro fecha")
    await ctx.close()
    # com a tela do ResolvIA: as duas abrem; a da CronologIA que não abre lá cai na janela do ResolvIA
    resolvia(tela=TELA_RV)
    ctx, pg = await r.page(b, "pc", "dark", sem_csp=True)
    await r.open(pg, f"#/i/{it['id']}", '[data-slot="item-tarefas"] .tlist li')
    r.eq(await pg.locator('[data-slot="item-tarefas"] button.tabre').count(), 2, "com a tela do ResolvIA, as duas abrem")
    await pg.locator('[data-slot="item-tarefas"] button.tabre', has_text="Trocar o filtro").click()
    q = await quadro_de(pg, "editar=calendar")
    await q.evaluate("parent.postMessage({novo: 'fechou', tipo: 'editar', erro: 'evento'}, location.origin)")
    await pg.wait_for_function("() => (document.querySelector('dialog.rv-quadro iframe') || {}).src?.includes('novo=item')")
    r.eq(await pg.get_attribute("dialog.rv-quadro iframe", "src"), f"{TELA_RV}/?novo=item&janela=1&editar=u-cr&lista=todo.casa",
         "a CronologIA não achou o evento: a janela da tarefa no ResolvIA")
    # a janela do ResolvIA fecha (o foco fica no quadro dele: o Esc é de lá, que avisa fechou)
    q = await quadro_de(pg, "novo=item")
    await q.evaluate("parent.postMessage({novo: 'fechou'}, location.origin)")
    await pg.wait_for_function("() => !document.querySelector('dialog.rv-quadro')")
    # fechar sem salvar não mexe em nada
    await pg.locator('[data-slot="item-tarefas"] button.tabre', has_text="Trocar o filtro").click()
    q = await quadro_de(pg, "editar=calendar")
    await q.evaluate("parent.postMessage({novo: 'fechou', tipo: 'editar'}, location.origin)")
    await pg.wait_for_timeout(400)
    r.eq(await pg.locator("dialog.rv-quadro").count(), 0, "fechou: o quadro fecha, sem abrir outro")
    await ctx.close()

    # -- Vendas: o Tirar da venda de vários, com o Desfazer (o preço, a observação e o desde quando)
    a, b_, c = (i["id"] for i in casa[:3])
    for k, venda in ((a, {"price": "120", "note": "Na caixa"}), (b_, True), (c, {"price": "80"})):
        r.api("PUT", f"api/items/{k}", {"sale": venda})
    antes = {i["id"]: i["sale"] for i in r.data()["items"] if i["id"] in (a, b_, c)}
    for size, scheme in (("cel", "light"), ("pc", "dark")):
        tag = f"[{size} {scheme}]"
        ctx, pg = await r.page(b, size, scheme)
        await r.open(pg, "#/vendas", ".mscreen.vendas .ssum")
        await pg.click('.mscreen.vendas [data-act="sel-start"]')
        await pg.wait_for_selector(".mscreen.vendas .selbar")
        r.check(await pg.is_disabled('.mscreen.vendas [data-act="sel-tirar-venda"]'), f"{tag} nada marcado: o Tirar da venda desligado")
        await pg.click(f'.mscreen.vendas .irow.selr[data-id="{a}"]')
        tam = await pg.locator(".mscreen.vendas .selbar .btn").evaluate_all("es => es.map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; })")
        r.check(len(tam) == 2 and abs(tam[0][0] - tam[1][0]) <= 2 and tam[0][1] == tam[1][1], f"{tag} o Tirar da venda e o Alterar do mesmo tamanho ({tam})")
        await pg.click(f'.mscreen.vendas .irow.selr[data-id="{b_}"]')
        r.check(await pg.evaluate(OVERFLOW), f"{tag} nada passa da largura")
        await r.shot(pg, f"vendas-sel-{size}")
        await pg.click('.mscreen.vendas [data-act="sel-tirar-venda"]')
        await pg.locator(".toast", has_text="2 itens fora da venda").wait_for(timeout=6000)
        d = {i["id"]: i for i in r.data()["items"]}
        r.eq([bool(d[k].get("sale")) for k in (a, b_, c)], [False, False, True], f"{tag} os dois marcados saem da venda; o outro fica")
        r.eq(await pg.locator(".mscreen.vendas .irow.selr").count(), 1, f"{tag} a lista fica com o que sobrou, sem nada marcado")
        await pg.locator(".toast button", has_text="Desfazer").click()
        await pg.wait_for_timeout(500)
        d = {i["id"]: i for i in r.data()["items"]}
        r.eq({k: d[k].get("sale") for k in (a, b_, c)}, antes, f"{tag} o Desfazer volta a venda de cada um como era")
        await ctx.close()

    # -- Consumíveis: o Arquivar de vários, com o Desfazer
    area = r.api("POST", "api/rooms", {"kind": "consumiveis"})["room"]["id"]
    cons = [r.api("POST", "api/items", {"room": area, "name": n, "dur": 30})["item"]["id"] for n in ("Sabonete Rex", "Pilhas Mimi", "Vela Davi")]
    ctx, pg = await r.page(b, "cel", "dark")
    await r.open(pg, "#/consumiveis", ".mscreen.cons .ssum")
    await pg.click('.mscreen.cons [data-act="sel-start"]')
    await pg.wait_for_selector(".mscreen.cons .selbar")
    for k in cons[:2]:
        await pg.click(f'.mscreen.cons .irow.selr[data-id="{k}"]')
    r.eq(txt(await pg.text_content('.mscreen.cons [data-act="sel-arquivar"]')), "Arquivar", "o Arquivar ao lado do Alterar")
    await r.shot(pg, "cons-sel")
    await pg.click('.mscreen.cons [data-act="sel-arquivar"]')
    await pg.locator(".toast", has_text="2 consumíveis arquivados").wait_for(timeout=6000)
    d = {i["id"]: i for i in r.data()["items"]}
    r.eq([bool(d[k].get("archived")) for k in cons], [True, True, False], "os dois marcados vão para os arquivados")
    r.eq(await pg.locator(".mscreen.cons .irow.selr").count(), 1, "na lista, só o que ficou em uso")
    await pg.locator(".toast button", has_text="Desfazer").click()
    await pg.wait_for_timeout(500)
    d = {i["id"]: i for i in r.data()["items"]}
    r.eq([bool(d[k].get("archived")) for k in cons], [False, False, False], "o Desfazer traz os dois de volta")
    await ctx.close()

    # -- as cores da janela da categoria: na largura do campo, as linhas sempre cheias (sem o vão no fim)
    for size in ("cel", "estreito", "pc", "largo"):
        ctx, pg = await r.page(b, size, "light")
        await r.open(pg, "#/categorias", ".catrow[data-act=cat-open]")
        await pg.locator(".catrow[data-act=cat-open]").first.click()
        await pg.wait_for_selector("dialog .swatches.cn-cores .sw")
        m = await pg.evaluate("""() => { const g = document.querySelector('dialog .swatches.cn-cores'), f = g.closest('.field');
          const cols = getComputedStyle(g).gridTemplateColumns.split(' ').length, gr = g.getBoundingClientRect();
          const sws = [...g.querySelectorAll('.sw')].map(s => s.getBoundingClientRect());
          const col = gr.width / cols, maisDir = Math.max(...sws.map(s => s.left + s.width / 2));
          return {cols, campo: Math.round(f.getBoundingClientRect().width), n: sws.length, vao: Math.round(gr.right - maisDir - col / 2)}; }""")
        quer = 12 if m["campo"] >= 800 else 6 if m["campo"] >= 400 else 4
        r.eq(m["cols"], quer, f"[{size}] {m['campo']} px de campo: {quer} cores por linha")
        r.check(m["n"] == 12 and 12 % m["cols"] == 0, f"[{size}] as 12 cores, as linhas cheias")
        r.check(abs(m["vao"]) <= 3, f"[{size}] a última coluna vai até a borda, sem vão ({m['vao']} px)")
        r.check(await pg.evaluate(OVERFLOW), f"[{size}] nada passa da largura")
        await r.shot(pg, f"cores-{size}")
        await ctx.close()
    await b.close()


main("e2e_lote_1174", body)
