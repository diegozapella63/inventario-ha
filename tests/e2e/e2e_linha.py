"""1.140.0, os botões na linha (o dono: "botões ali do lado para estender a duração em + ou menos dias direto por aqui";
"botão para pôr a venda direto aqui na linha, vale também para os itens"; "na própria linha botão para vendido e tirar da
venda. e também botão para alterar venda"; e, ao ver o celular estreito: "nao deve criar uma segunda linha, se não cabe, faz
o ... igual nos outros exemplos"). Nos Consumíveis, o − e o + de um dia em volta da duração (o Dura até anda junto; grava
uma vez depois dos toques, com o Desfazer); com menos de 380 px, o ⋯ com o − e o + numa janela. Num cômodo e nos Bens, o
Pôr à venda; num item à venda (e em Vendas), o Vendido, o Alterar venda e o Tirar da venda: no celular, no ⋯; no
computador, na linha. As janelas são as de sempre. Dados inventados."""
import datetime
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "unit"))
from e2e_lib import OVERFLOW, main  # noqa: E402

# 1.214.0: a data de início anda com o dia de hoje (com 20/11 fixo, a partir de 21/12 o consumível já tinha acabado e a linha
# não dizia mais «até 20/12»): começou há 10 dias, dura 30, acaba daqui a 20
_INICIO = datetime.date.today() - datetime.timedelta(days=10)
DESDE = _INICIO.isoformat() + "T09:00:00-03:00"
ATE_30, ATE_32 = [(_INICIO + datetime.timedelta(days=d)).strftime("%d/%m") for d in (30, 32)]
# 1.174.2: a data na linha do nome, o quanto dura na linha do código e os botões embaixo dos dois
LINHAS = """(sel) => { const li = document.querySelector(sel), r = (s) => li.querySelector(s).getBoundingClientRect();
  const nm = r('.nm'), val = r('.val'), meta = r('.meta'), qty = r('.qty'), bt = r('.iacts');
  return [Math.abs(val.top - nm.top) < 6, qty.top < meta.bottom && qty.bottom > meta.top, bt.top >= meta.bottom - 1]; }"""
VISIVEIS = "(sel) => [...document.querySelectorAll(sel + ' .iacts .ia-b, ' + sel + ' > .iv-btn')].filter(b => b.offsetParent).map(b => b.dataset.act)"


def txt(s):
    return " ".join((s or "").split())


async def body(r, p):
    r.start()
    r.api("PUT", "api/settings", {"consumiveis": True})
    area = r.api("POST", "api/rooms", {"kind": "consumiveis"})["room"]["id"]
    det = r.api("POST", "api/items", {"room": area, "name": "Detergente Exemplo", "dur": 30})["item"]["id"]
    r.api("POST", "api/items/bulk", {"items": [{"id": det, "dur": 30, "durAt": DESDE}]})
    r.api("POST", "api/items", {"room": area, "name": "Sabão Exemplo"})  # sem duração: sem botões
    ben = r.api("POST", "api/rooms", {"kind": "bens"})["room"]["id"]
    casa = r.api("POST", "api/items", {"room": ben, "name": "Casa de praia Exemplo", "cat": "imoveis", "value": 300000})["item"]["id"]
    sala = [i for i in r.data()["items"] if i["room"] == "sala"]
    um, dois = sala[0]["id"], sala[1]["id"]

    def item(k):
        return next((i for i in r.data()["items"] if i["id"] == k), None)

    def linha(k):
        return f'li.ia-li:has(> a.irow[href="#/i/{k}"])'

    b = await r.browser(p)
    # -- A: o − e o + nos Consumíveis (celular de 384 px)
    ctx, pg = await r.page(b, "cel", "light")
    await r.open(pg, "#/consumiveis", ".mscreen.cons .ia-li")
    r.eq(await pg.evaluate(VISIVEIS, linha(det)), ["linha-dur", "dur-menos", "dur-mais", "linha-comprei", "item-substituir", "linha-amei", "item-edit"], "A: o período clicável, o −, o +, o Comprei hoje (1.223.0), o Substituir, o Amei e o lápis (sem o ⋯, que é do celular estreito)")
    r.eq(await pg.locator('.mscreen.cons li:has(> a.irow) .iacts').count(), 2, "o sem duração também tem o Substituir")
    r.eq(await pg.get_attribute(f'{linha(det)} [data-act="dur-mais"]', "aria-label"), "Um dia a mais", "o nome do + para o leitor de tela")
    await pg.click(f'{linha(det)} [data-act="dur-mais"]')
    await pg.click(f'{linha(det)} [data-act="dur-mais"]')
    r.check("32 dias" in txt(await pg.text_content(f"{linha(det)} .iv")), "a linha muda na hora, a cada toque")
    r.eq(item(det)["dur"], 30, "e grava só depois do último toque")
    await pg.locator(".toast", has_text=f"Detergente Exemplo: 32 dias, até {ATE_32}").wait_for(timeout=6000)
    r.eq((item(det)["dur"], item(det)["durAt"]), (32, DESDE), "gravou uma vez, +2 dias; o Dura até anda junto (conta do mesmo dia)")
    await pg.locator(".toast button", has_text="Desfazer").click()
    await pg.wait_for_timeout(700)
    r.eq((item(det)["dur"], item(det)["durAt"]), (30, DESDE), "o Desfazer volta como era")
    r.check(f"até {ATE_30}" in txt(await pg.text_content(f"{linha(det)} .iv")), "e a linha também")
    alt = await pg.evaluate(f"Math.round(document.querySelector('{linha(det)}').getBoundingClientRect().height)")
    r.check(alt < 150, f"duas linhas limpas no celular ({alt} px)")
    r.eq(await pg.evaluate(LINHAS, linha(det)), [True, True, True], "A: a data na linha do nome, o quanto dura na do código e os botões embaixo")
    await r.shot(pg, "A-consumiveis-384")
    # o Selecionar: sem os botões
    await pg.click('.mscreen.cons [data-act="sel-start"]')
    await pg.wait_for_selector(".mscreen.cons .selbar")
    r.eq(await pg.locator(".mscreen.cons .iacts").count(), 0, "selecionando, a linha é só para marcar")
    await pg.click('.mscreen.cons [data-act="sel-end"]')
    await ctx.close()

    # -- A no celular estreito: em duas linhas, todos os botões cabem sem cortar nem passar da largura
    ctx, pg = await r.page(b, "estreito", "dark")
    await r.open(pg, "#/consumiveis", ".mscreen.cons .ia-li")
    r.eq(await pg.evaluate(VISIVEIS, linha(det)), ["linha-dur", "dur-menos", "dur-mais", "linha-comprei", "item-substituir", "linha-amei", "item-edit"], "320 px: todos os botões na segunda linha")
    alt = await pg.evaluate(f"Math.round(document.querySelector('{linha(det)}').getBoundingClientRect().height)")
    r.check(alt < 150 and await pg.evaluate(OVERFLOW), f"duas linhas limpas e nada passa da largura ({alt} px)")
    await pg.click(f'{linha(det)} .iv-btn')
    await pg.wait_for_selector("dialog[open] .linha-dur")
    r.eq(txt(await pg.text_content("dialog[open] .dlg-h h2")), "Detergente Exemplo", "a janela com o nome do consumível")
    await pg.click('dialog[open] [data-dur="1"]')
    await pg.click('dialog[open] [data-dur="1"]')
    await pg.click('dialog[open] [data-dur="-1"]')
    r.check("31 dias" in txt(await pg.text_content("dialog[open] [data-slot=dur]")), "na janela, a duração muda a cada toque")
    # 1.169.0 (o dono: "o duração estimada deve ficar dentro do como ajustar"; "e ser retraivel por ele"): a Duração
    # estimada dentro do Como ajustar, que fecha com ela e, fechado, diz o modo e até quando
    r.eq(await pg.evaluate("!!document.querySelector('dialog[open] [data-dur-campo] > .dur-hero [data-slot=dur]')"), True, "1.169.0: a Duração estimada dentro do Como ajustar")
    await pg.click("dialog[open] [data-dur-campo] > .lbl")
    r.check(not await pg.locator("dialog[open] .dur-hero").is_visible(), "1.169.0: o Como ajustar fecha com a Duração estimada")
    val = await pg.get_attribute("dialog[open] [data-dur-campo] > .lbl", "data-val") or ""
    r.check(val.startswith("Total · até ") or val.startswith("Total · acabou em "), f"1.169.0: fechado, o modo e até quando ({val})")
    await pg.click("dialog[open] [data-dur-campo] > .lbl")
    r.check(await pg.locator("dialog[open] .dur-hero").is_visible(), "1.169.0: e abre de novo")
    await r.shot(pg, "A-consumiveis-320-janela")
    await pg.click("dialog[open] [data-dur-ok]")
    await pg.locator(".toast", has_text="31 dias").wait_for(timeout=6000)
    r.eq(item(det)["dur"], 31, "ao salvar na janela, gravou +1")
    r.api("POST", "api/items/bulk", {"items": [{"id": det, "dur": 30, "durAt": DESDE}]})
    # o B e o C no estreito: só o ícone (Pôr à venda) e o ⋯, sem passar da largura
    await r.open(pg, "#/c/sala", "#zones .ia-li")
    r.check(await pg.evaluate(OVERFLOW), "320 px: o cômodo cabe na largura")
    await ctx.close()

    # -- B: Pôr à venda na linha de um item da casa e de um bem (celular)
    ctx, pg = await r.page(b, "cel", "light")
    await r.open(pg, "#/c/sala", "#zones .ia-li")
    r.eq(await pg.evaluate(VISIVEIS, linha(um)), ["venda-por"], "B: no celular, o Pôr à venda (só o ícone)")
    r.eq(await pg.get_attribute(f'{linha(um)} [data-act="venda-por"]', "aria-label"), "Pôr à venda", "com o nome para o leitor de tela")
    await pg.click(f'{linha(um)} [data-act="venda-por"]')
    await pg.wait_for_selector("dialog.modal [data-vp]")
    r.eq(txt(await pg.text_content("dialog.modal .dlg-h h2")), "Pôr à venda", "a janela de sempre")
    await pg.fill("#vp-preco", "123")
    await pg.click("dialog.modal [data-ok]")
    await pg.locator(".toast", has_text="À venda").wait_for(timeout=6000)
    r.eq(item(um)["sale"].get("price"), 123, "à venda, com o preço pedido")
    await pg.wait_for_selector(f'{linha(um)} [data-act="venda-vendido"]')
    # 1.211.0 (o dono: "Deixar as opções embaixo, nada de três pontinhos")
    r.eq(await pg.evaluate(VISIVEIS, linha(um)), ["venda-vendido", "venda-por", "venda-tirar"], "à venda, os três embaixo do item, sem o ⋯")
    caixas = await pg.evaluate("""(sel) => { const li = document.querySelector(sel), n = li.querySelector('.irow').getBoundingClientRect();
        return [...li.querySelectorAll('.iacts .ia-b')].filter((b) => b.offsetParent).map((b) => { const r = b.getBoundingClientRect();
          return [Math.round(r.top - n.bottom), Math.round(r.width), b.querySelector('.ia-t').offsetWidth > 0, b.scrollWidth <= b.clientWidth + 1]; }); }""", linha(um))
    r.check(len(caixas) == 3 and all(c[0] >= -1 and c[2] and c[3] for c in caixas) and max(c[1] for c in caixas) - min(c[1] for c in caixas) <= 1,
            f"embaixo do item, da mesma largura, com o nome inteiro ({caixas})")
    r.check(await pg.evaluate(OVERFLOW), "o cômodo cabe na largura")
    await r.shot(pg, "B-comodo-384")
    await r.open(pg, "#/bens", ".mscreen.bens .ia-li")
    r.eq(await pg.evaluate(VISIVEIS, linha(casa)), ["venda-por"], "B: o bem também tem o Pôr à venda")

    # -- C: em Vendas, o Vendido, o Alterar venda e o Tirar da venda embaixo do item (1.211.0: sem o ⋯)
    await r.open(pg, "#/vendas", ".mscreen.vendas .ia-li")
    r.eq([txt(x) for x in await pg.locator(f'{linha(um)} .iacts .ia-b.ia-lg .ia-t').all_inner_texts()], ["Vendido", "Alterar venda", "Tirar da venda"], "C: as três ações, com o nome (e o lápis do Editar, como antes)")
    await r.shot(pg, "C-vendas-384")
    await pg.click(f'{linha(um)} [data-act="venda-por"]')
    await pg.wait_for_selector("dialog.modal [data-vp] #vp-preco")
    r.eq(await pg.input_value("#vp-preco"), "123", "Alterar venda abre a janela de sempre, com o preço pedido")
    await pg.fill("#vp-preco", "150")
    await pg.click("dialog.modal [data-ok]")
    await pg.locator(".toast", has_text="Venda salva").wait_for(timeout=6000)
    r.eq(item(um)["sale"].get("price"), 150, "o preço novo")
    await pg.click(f'{linha(um)} [data-act="venda-tirar"]')
    await pg.locator(".toast", has_text="Fora da venda").wait_for(timeout=6000)
    r.check("sale" not in item(um), "Tirar da venda")
    await pg.locator(".toast button", has_text="Desfazer").click()
    await pg.wait_for_timeout(700)
    r.eq(item(um)["sale"].get("price"), 150, "o Desfazer põe à venda de novo")
    await r.open(pg, "#/vendas", ".mscreen.vendas .ia-li")
    await pg.click(f'{linha(um)} [data-act="venda-vendido"]')
    await pg.wait_for_selector("dialog.modal [data-vd]")
    r.eq(await pg.input_value("#vd-valor"), "150", "o Vendido de sempre, com o preço pedido")
    await pg.click("dialog.modal [data-ok]")
    await pg.locator(".toast", has_text="Vendido").wait_for(timeout=6000)
    r.check(item(um) is None and any(v["id"] == um for v in r.data().get("sold", [])), "vendido: sai dos itens e vai para os Vendidos")
    await ctx.close()

    # -- no computador: os botões com o nome na linha, os valores alinhados
    r.api("PUT", f"api/items/{dois}", {"sale": True})
    ctx, pg = await r.page(b, "pc", "light")
    await r.open(pg, "#/c/sala", "#zones .ia-li")
    # 1.172.0: com 1280 px, a lista em duas colunas; 1.190.0 (o dono: «em telas grandes, deixa esses botões direto na tela
    # principal (somente o botão e o icone)»): na coluna, o Vendido, o Alterar venda e o Tirar da venda redondos, e o lápis
    r.eq(await pg.evaluate(VISIVEIS, linha(dois)), ["venda-vendido", "venda-por", "venda-tirar", "item-edit"], "C: com 1280 px, numa coluna da lista, os botões da venda e o lápis")
    outra = next(i["id"] for i in sala[2:] if i["room"] == "sala")
    r.eq(txt(await pg.text_content(f'{linha(outra)} [data-act="venda-por"]')), "Pôr à venda", "B: o Pôr à venda com o nome")
    cols = await pg.evaluate("[...document.querySelectorAll('#zones .zone .ilist > li:not(:only-child)')].map(e => [Math.round(e.getBoundingClientRect().left), Math.round(e.getBoundingClientRect().width)])")
    r.eq(len({x for x, _ in cols}), 2 if len(cols) > 1 else 1, f"duas colunas: as linhas começam em dois lugares ({sorted({x for x, _ in cols})})")
    r.eq(len({w for _, w in cols}), 1, "as duas colunas com a mesma largura")
    # 1.216.0: o item sozinho no grupo usa a largura toda (com meia largura, o nome dele ficava com duas palavras)
    r.check(await pg.evaluate("[...document.querySelectorAll('#zones .zone .ilist > li:only-child')].every(e => Math.abs(e.getBoundingClientRect().width - e.parentElement.clientWidth) <= 1)"), "o item sozinho no grupo, na largura toda")
    await r.shot(pg, "B-C-comodo-pc")
    await ctx.close()
    ctx, pg = await r.page(b, "largo", "light")
    await r.open(pg, "#/c/sala", "#zones .ia-li")
    r.eq(await pg.evaluate(VISIVEIS, linha(dois)), ["venda-vendido", "venda-por", "venda-tirar", "item-edit"], "C: com 1920 px, os três na linha (sem o ⋯) e o lápis")
    r.eq([txt(x) for x in await pg.locator(f"{linha(dois)} .ia-b.ia-lg").all_text_contents()], ["Vendido", "Alterar venda", "Tirar da venda"], "com os nomes")
    await r.shot(pg, "C-comodo-largo")
    await r.open(pg, "#/consumiveis", ".mscreen.cons .ia-li")
    r.eq(await pg.evaluate(VISIVEIS, linha(det)), ["linha-dur", "dur-menos", "dur-mais", "linha-comprei", "item-substituir", "linha-amei", "item-edit"], "A: no computador, o período clicável, o −, o +, o Substituir, o Amei e o lápis")
    r.eq((await pg.evaluate(LINHAS, linha(det)))[:2], [True, True], "A: no computador, a data na linha do nome e o quanto dura na do código")
    await r.shot(pg, "A-consumiveis-pc")
    await ctx.close()
    await b.close()


main("linha", body)
