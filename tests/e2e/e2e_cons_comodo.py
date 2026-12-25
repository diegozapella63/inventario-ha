"""1.88.0: Consumíveis por cômodo (Mais › Configurações › Opções > Inventário, embaixo do Usar consumíveis; desligado de
início): ligado, o consumível ganha o campo Cômodo onde é usado (Nenhum ou um cômodo da casa), a linha da lista e a ficha
dizem o cômodo, e o /api/integracao/consumiveis leva o comodo. E os botões das fotos do cômodo (Editar cômodo) alinhados
no celular: a Capa, a alça (1.132.0) e o Apagar na mesma linha e com a mesma altura, sem texto para fora do botão."""
from e2e_lib import OVERFLOW, main


def txt(s):
    return " ".join((s or "").replace("\xa0", " ").split())


async def body(r, p):
    r.start(search=False)
    r.app.request("PUT", "api/settings", {"consumiveis": True})
    st, _, area = r.app.request("POST", "api/rooms", {"kind": "consumiveis"})
    area = area["room"]
    st, _, novo = r.app.request("POST", "api/items", {"room": area["id"], "name": "Detergente", "dur": 30})
    iid = (novo.get("item") or novo)["id"]
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "dark")

    # -- desligado de início: a chave embaixo do Usar consumíveis, num quadro recuado; o editor sem o campo
    await r.open(pg, "#/config/opcoes", "#p-tipos")
    r.eq(txt(await pg.text_content("#p-tipos li.sub .ot b")), "Consumíveis por cômodo", "a sub-opção embaixo do Usar consumíveis")
    r.check(await pg.locator("#p-tipos li.sub .sub-box .ot b .ic").count() == 1, "com o ícone antes do título")
    r.check(not await pg.is_checked('[data-input="consc-on"]'), "desligada de início")
    await r.open(pg, f"#/i/{iid}", "dl")
    r.eq(await pg.locator('[data-slot="usado-em"]').count(), 0, "desligado: a ficha sem o Usado em")

    await r.open(pg, "#/config/opcoes", "#p-tipos")
    await pg.click('label.switch:has([data-input="consc-on"])')
    await pg.locator(".toast", has_text="Consumíveis por cômodo ligados").wait_for(timeout=5000)
    r.check(r.data()["settings"]["cons_comodo"] is True, "ligado fica gravado")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    await r.shot(pg, "opcoes", full_page=True)

    # -- o editor do consumível com o campo; escolher grava
    await r.open(pg, f"#/i/{iid}", '[data-slot="usado-em"]')
    r.eq(txt(await pg.text_content('[data-slot="usado-em"]')), "Nenhum cômodo", "ligado e sem cômodo: a ficha diz")
    await pg.click('.btn.primary[data-act="item-edit"]')
    await pg.wait_for_selector("#f-usado", state="attached", timeout=5000)
    r.eq(txt(await pg.text_content("#f-usado-l")), "Cômodos onde é usado", "o campo no editor")
    ops = [txt(t) for t in await pg.locator("#f-usado .pk").all_inner_texts()]
    r.check(ops[:2] == ["Nenhum", "Todos"] and "Cozinha" in ops and "Consumíveis" not in ops and "Bens" not in ops, f"Nenhum, Todos e os cômodos da casa, sem as áreas ({ops})")
    # 1.91.1: como nos outros apps: botões em duas colunas, com ícone, do mesmo tamanho; 1.209.0: o cômodo, com o pontinho da cor
    r.eq(await pg.locator("#f-usado .pk svg, #f-usado .pk .cat-dot").count(), len(ops), "todo botão com ícone ou o pontinho da cor")
    r.eq(await pg.locator("#f-usado .pk.pk-acc .cat-dot").count(), len(ops) - 2, "os cômodos com o pontinho da cor deles")
    cx = await pg.evaluate("[...document.querySelectorAll('#f-usado .pk')].slice(0, 4).map(b => { const r = b.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.width), Math.round(r.height)]; })")
    r.check(cx[0][0] == cx[2][0] and cx[1][0] == cx[3][0] and cx[0][0] != cx[1][0] and len({(w, h) for _, w, h in cx}) == 1 and cx[0][2] >= 50, f"duas colunas, do mesmo tamanho ({cx})")
    # 1.91.2: o nome de cada botão aparece dentro dele (a 1.91.1 saiu só com os ícones)
    dentro = await pg.evaluate("[...document.querySelectorAll('#f-usado .pk')].every(b => { const n = b.querySelector('span:not(.cat-dot)'), s = n.getBoundingClientRect(), r = b.getBoundingClientRect(); return s.width > 10 && s.top >= r.top && s.bottom <= r.bottom && s.left >= r.left && s.right <= r.right && getComputedStyle(n).position === 'static'; })")
    r.check(dentro, "o nome de cada cômodo dentro do botão")
    r.eq(await pg.get_attribute('#f-usado [data-usado=""]', "aria-pressed"), "true", "começa em Nenhum")
    await pg.click('#f-usado [data-usado="*"]')
    r.eq(await pg.locator('#f-usado .pk.on').count(), len(ops) - 1, "Todos marca todos os cômodos (e o Todos)")
    await pg.click('#f-usado [data-usado=""]')
    r.eq(await pg.locator('#f-usado .pk.on').count(), 1, "Nenhum desmarca")
    for rid in ("cozinha", "quarto"):  # 1.91.0: mais de um cômodo
        await pg.click(f'#f-usado [data-usado="{rid}"]')
    r.eq(await pg.locator('#f-usado .pk.on').count(), 2, "dois marcados")
    await r.shot(pg, "editor-comodos")
    await pg.click('[data-ed="save"]')
    await pg.wait_for_function("() => document.querySelector('[data-slot=\"usado-em\"]') && document.querySelector('[data-slot=\"usado-em\"]').textContent.includes('Quarto')", timeout=5000)
    r.eq(txt(await pg.text_content('[data-slot="usado-em"]')), "Cozinha, Quarto", "a ficha diz os dois")
    r.eq(await pg.locator('[data-slot="usado-em"] a').count(), 2, "cada cômodo é um link")
    r.eq(next(i for i in r.data()["items"] if i["id"] == iid).get("usedIn"), ["cozinha", "quarto"], "os cômodos ficam gravados no consumível")
    await r.shot(pg, "ficha")
    await r.open(pg, "#/consumiveis", ".irow")
    r.check("Cozinha, Quarto" in txt(await pg.text_content(".irow .meta")), "a linha da lista diz os cômodos")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")

    # -- 1.91.0: Agrupar por Categoria ou Cômodo; cada grupo fecha pelo título e o aparelho lembra
    r.eq([txt(t) for t in await pg.locator(".agrupar .seg button").all_inner_texts()], ["Categoria", "Vencimento", "Cômodo"], "Agrupar por (1.102.0: também Vencimento)")
    r.eq(await pg.locator(".agrupar .seg button svg").count(), 3, "com ícone")
    # 1.102.1 (o dono: "Agrupar por ficou ridículo"): o título em cima e as três escolhas numa linha só, do mesmo tamanho
    caixas = [await x.bounding_box() for x in await pg.locator(".agrupar .seg button").all()]
    r.check(len({round(c["y"]) for c in caixas}) == 1, f"as três na mesma linha {[round(c['y']) for c in caixas]}")
    r.check(max(c["width"] for c in caixas) - min(c["width"] for c in caixas) < 2, "do mesmo tamanho")
    tit = await pg.locator(".agrupar-l").bounding_box()
    r.check(tit["y"] + tit["height"] <= caixas[0]["y"] + 1, "o título Agrupar por em cima")
    r.eq(await pg.get_attribute('.agrupar [data-v="cat"]', "aria-pressed"), "true", "começa por categoria")
    await pg.click('.agrupar [data-v="comodo"]')
    await pg.wait_for_selector('.zone[data-zk="r:cozinha"]')
    r.eq([txt(t) for t in await pg.locator(".zone .zone-h h3").all_inner_texts()], ["Cozinha", "Quarto"], "um grupo por cômodo: o de dois cômodos aparece nos dois")
    await pg.click('.zone[data-zk="r:cozinha"] .zone-h')
    r.check(not await pg.locator('.zone[data-zk="r:cozinha"] .ilist').is_visible(), "o grupo fecha pelo título")
    r.eq(await pg.get_attribute('.zone[data-zk="r:cozinha"] .zone-h', "aria-expanded"), "false", "e diz que está fechado")
    await pg.reload()
    await pg.wait_for_selector('.zone[data-zk="r:quarto"] .irow')
    r.check(await pg.locator('.zone[data-zk="r:cozinha"].fechada').count() == 1 and await pg.get_attribute('.agrupar [data-v="comodo"]', "aria-pressed") == "true", "o aparelho lembra o agrupamento e o grupo fechado")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    await r.shot(pg, "agrupar", full_page=True)
    await pg.click('.zone[data-zk="r:cozinha"] .zone-h')
    await pg.click('.agrupar [data-v="cat"]')
    await pg.wait_for_selector('.zone[data-zk^="c:"] .irow')

    # -- os outros apps (o EconomIA) recebem o cômodo
    import json, os
    with open(os.path.join(r.app.path("share"), "integracao.json"), encoding="utf-8") as f:
        chave = json.load(f)["chave"]
    st, _, d = r.app.request("GET", "api/integracao/consumiveis", headers={"Authorization": "Bearer " + chave})
    r.eq([(c.get("comodo"), c.get("comodos")) for c in d["consumiveis"]], [("Cozinha", ["Cozinha", "Quarto"])], "o /api/integracao/consumiveis leva o comodo (o primeiro) e os comodos")

    # -- 1.89.0: Buscar › Selecionar com consumíveis: vários de uma vez, a categoria e o cômodo onde são usados
    st, _, n2 = r.app.request("POST", "api/items", {"room": area["id"], "name": "Sabão em pó", "dur": 30})
    i2 = (n2.get("item") or n2)["id"]
    await r.open(pg, "#/buscar?tipo=consumiveis", ".ssum")
    r.eq(await pg.locator(".ssum > b").count(), 0, "só consumíveis: sem a soma em reais")
    # 1.105.3 (o dono: "se eles podem estar vinculados a cômodos, por que não aparece filtro por cômodos e por categoria?")
    sels = await pg.evaluate("[...document.querySelectorAll('.sfilters select')].map(s => s.dataset.input)")
    r.eq(sels, ["search-tipo", "search-room", "search-cat"], "Consumíveis, usados em cômodos: o Cômodo e a Categoria")
    ops = await pg.evaluate("[...document.querySelectorAll('[data-input=\"search-cat\"] option')].map(o => o.value)")
    r.check(len(ops) > 1 and all(v == "" or v.startswith("c-") for v in ops), f"as categorias dos consumíveis ({ops})")
    await pg.select_option('[data-input="search-room"]', "quarto")
    await pg.wait_for_timeout(400)
    r.eq(await pg.evaluate("[...document.querySelectorAll('#results .irow .nm')].map(n => n.textContent)"), ["Detergente"], "Quarto: só o usado lá")
    await pg.select_option('[data-input="search-tipo"]', "")
    await pg.wait_for_timeout(400)
    r.check(await pg.input_value('[data-input="search-room"]') == "quarto" and await pg.locator('[data-input="search-cat"]').count() == 0
            and "Detergente" in await pg.evaluate("[...document.querySelectorAll('#results .irow .nm')].map(n => n.textContent)"),
            "Todos os tipos: o cômodo fica, sem Categoria, e o consumível usado lá aparece junto dos itens")
    await r.open(pg, "#/buscar?tipo=consumiveis", ".ssum")
    await pg.click('[data-act="sel-start"]')
    await pg.wait_for_selector(".selbar")
    r.eq(await pg.locator(".irow.selr:not([disabled])").count(), 2, "os consumíveis entram no Selecionar")
    await pg.click('[data-act="sel-all"]')
    r.eq(txt(await pg.text_content('.selbar [data-act="sel-change"]')), "Alterar 2 consumíveis", "o botão diz consumíveis")
    await pg.click('.selbar [data-act="sel-change"]')
    await pg.wait_for_selector("dialog.modal [data-bk]")
    r.eq(txt(await pg.text_content("dialog.modal h2")), "Alterar 2 consumíveis", "a janela")
    r.eq([txt(t) for t in await pg.locator("dialog.modal .field > .lbl").all_text_contents()], ["Categoria", "Cômodo onde é usado", "Duração estimada"],
         "a categoria, o cômodo onde é usado e (1.140.0) a duração estimada")
    r.check(await pg.locator('dialog.modal input[name="bk-cat"][value="c-limpeza"]').count() == 1 and await pg.locator('dialog.modal input[name="bk-cat"][value="moveis"]').count() == 0,
            "as categorias dos consumíveis, não as da casa")
    r.check(await pg.is_disabled("dialog.modal [data-ok]"), "tudo em Manter: o Aplicar desligado")
    await pg.locator("dialog.modal .chip", has=pg.locator('input[name="bk-cat"][value="c-limpeza"]')).click()
    await pg.locator("dialog.modal .chip", has=pg.locator('input[name="bk-usado"][value="sala"]')).click()
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    await r.shot(pg, "alterar-consumiveis")
    await pg.click("dialog.modal [data-ok]")
    t = pg.locator(".toast", has_text="2 consumíveis alterados")
    await t.wait_for(timeout=6000)
    d = {i["id"]: i for i in r.data()["items"]}
    r.eq([(d[k]["cat"], d[k].get("usedIn")) for k in (iid, i2)], [("c-limpeza", ["sala"]), ("c-limpeza", ["sala"])], "a categoria e o cômodo dos dois")
    r.eq(await pg.locator('.irow.selr[aria-pressed="true"]').count(), 0, "feita a alteração, ficam desmarcados")
    await t.locator("button", has_text="Desfazer").click()
    await pg.wait_for_timeout(600)
    d = {i["id"]: i for i in r.data()["items"]}
    r.eq((d[iid].get("usedIn"), d[i2].get("usedIn")), (["cozinha", "quarto"], None), "o Desfazer volta o cômodo de cada um")
    await pg.click('[data-act="sel-end"]')
    # numa lista misturada, a seleção é de um lado só
    await r.open(pg, "#/buscar", ".ssum")
    await pg.click('[data-act="sel-start"]')
    await pg.wait_for_selector(".selbar")
    r.eq(await pg.locator(".irow.selr[disabled]").count(), 0, "sem nada marcado, a casa e os consumíveis podem")
    await pg.locator(f'.irow.selr[data-id="{iid}"]').scroll_into_view_if_needed()
    await pg.click(f'.irow.selr[data-id="{iid}"]')
    r.check(await pg.locator(".irow.selr[disabled]").count() > 0 and await pg.locator(f'.irow.selr[data-id="{i2}"]:not([disabled])').count() == 1,
            "marcado um consumível, os itens da casa ficam de fora")
    await pg.click('[data-act="sel-end"]')

    # -- 1.125.0 (o dono: "Opção de seleção em lote para poder alterar cômodo e categoria"): o Selecionar nos Consumíveis
    await r.open(pg, "#/consumiveis", ".mscreen.cons .ssum")
    r.eq(txt(await pg.text_content(".mscreen.cons .ssum-n")), "2 consumíveis", "a contagem e o Selecionar na linha antes da lista")
    await pg.click('.mscreen.cons [data-act="sel-start"]')
    await pg.wait_for_selector(".mscreen.cons .selbar")
    await pg.click('.mscreen.cons [data-act="sel-all"]')
    r.eq(txt(await pg.text_content('.mscreen.cons .selbar [data-act="sel-change"]')), "Alterar 2 consumíveis", "Todos marca os dois")
    # 1.174.0: ao lado do Alterar, o Arquivar
    r.eq([txt(t) for t in await pg.locator(".mscreen.cons .selbar .btn").all_text_contents()], ["Arquivar", "Juntar", "Alterar 2 consumíveis"], "1.174.0: o Arquivar; 1.224.0: o Juntar")
    await pg.click('.mscreen.cons .selbar [data-act="sel-change"]')
    await pg.wait_for_selector("dialog.modal [data-bk]")
    await pg.locator("dialog.modal .chip", has=pg.locator('input[name="bk-usado"][value="quarto"]')).click()
    await pg.click("dialog.modal [data-ok]")
    await pg.locator(".toast", has_text="2 consumíveis alterados").wait_for(timeout=6000)
    d = {i["id"]: i for i in r.data()["items"]}
    r.eq([d[k].get("usedIn") for k in (iid, i2)], [["quarto"], ["quarto"]], "1.125.0: o cômodo dos dois, pelos Consumíveis")
    await pg.click('.mscreen.cons [data-act="sel-end"]')
    await pg.wait_for_selector(".mscreen.cons .ssum:not(.sel)")

    # -- as fotos do cômodo no celular: os três botões na mesma linha, com a mesma altura, e o texto dentro do botão
    sala = next(x for x in r.data()["rooms"] if (x.get("photos") or []) and not x.get("kind"))
    await r.open(pg, "#/comodos", ".ilist.rooms")
    await pg.click(f'[data-act="room-edit"][data-room="{sala["id"]}"]')
    await pg.wait_for_selector(".rph", timeout=5000)
    # 1.132.0 (o PADROES.md, «Mudar a ordem é arrastar e soltar»): a alça (.grip) no lugar do Subir
    cx = await pg.evaluate("""[...document.querySelectorAll('.rph')].map(li => ['[data-re="cover"]', '.grip', '[data-re="rm"]'].map(k => { const b = li.querySelector(k), q = b.getBoundingClientRect();
      return [Math.round(q.top), Math.round(q.height), b.scrollWidth <= b.clientWidth + 1]; }))""")
    r.check(all(len({(t, h) for t, h, _ in li}) == 1 for li in cx), f"Capa, a alça e Apagar na mesma linha e com a mesma altura ({cx[:2]})")
    r.check(all(ok for li in cx for _, _, ok in li), "o texto da capa cabe no botão")
    quad = await pg.evaluate("[...document.querySelectorAll('.rph .grip, .rph [data-re=\"rm\"]')].map(b => { const q = b.getBoundingClientRect(); return Math.round(q.width) === Math.round(q.height); })")
    borda = await pg.evaluate("(li => Math.round(li.querySelector('[data-re=\"rm\"]').getBoundingClientRect().right - li.querySelector('.input').getBoundingClientRect().right))(document.querySelector('.rph'))")
    r.check(all(quad) and abs(borda) <= 1, f"a alça e o Apagar quadrados, até a borda da legenda ({borda})")
    # 1.191.0 (o dono: "botão escolher fotos daqui deixa do lado do campo código"): o Escolher fotos na linha do Código, rente a ele
    # no celular, o Nome fica na linha toda e o Código com o Tirar foto e o Escolher fotos na de baixo
    ad = await pg.evaluate("""(() => { const c = document.querySelector('#re-code').getBoundingClientRect(), f = document.querySelector('.re-fotos').getBoundingClientRect(),
        bs = [...document.querySelectorAll('.re-fotos .btn')].map(b => b.getBoundingClientRect());
      return [Math.round(f.bottom - c.bottom), Math.round(f.left - c.right), document.querySelectorAll('.rph-add .btn').length,
        bs.every(q => Math.round(q.bottom) === Math.round(c.bottom)), document.querySelector('.re-fotos [data-re="upload"]') !== null]; })()""")
    r.check(abs(ad[0]) <= 1 and 0 < ad[1] <= 16 and ad[2] == 0 and ad[3] and ad[4], f"o Escolher fotos ao lado do Código, na mesma linha ({ad})")
    await r.shot(pg, "fotos-comodo")
    await ctx.close()
    await b.close()


main("cons_comodo", body)
