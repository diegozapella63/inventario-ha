"""1.178.0 (o dono: "Nos consumíveis poder indicar com amei em um consumível… e também poder registrar porque gostamos";
"tinha que ter algum lugar como consultar os produtos que amei separados pela categoria"; "Amados e odiados… numa aba nova
também e eu poder odiar uma marca um produto para nunca sugerir"): o coração na linha do consumível, o Amei e o Odiei na
ficha com o porquê, os filtros Amados e Odiados, Mais › Amados e odiados (por categoria, com os arquivados) e as marcas e os
produtos odiados (o Odiar marca ou produto, o nome recusado vazio, o tirar com o Desfazer). Os consumíveis inventados."""
import time

from e2e_lib import OVERFLOW, main


def txt(s):
    return " ".join((s or "").replace("\xa0", " ").split())


def esperar(fn, msg):
    for _ in range(50):
        v = fn()
        if v:
            return v
        time.sleep(0.1)
    raise AssertionError(msg)


async def body(r, p):
    r.start(search=False)
    r.app.request("PUT", "api/settings", {"consumiveis": True})
    area = r.app.request("POST", "api/rooms", {"kind": "consumiveis"})[2]["room"]
    sab = r.app.request("POST", "api/items", {"room": area["id"], "name": "Sabonete Aurora", "cat": "c-higiene", "dur": 30})[2]["item"]
    pil = r.app.request("POST", "api/items", {"room": area["id"], "name": "Pilhas Rex"})[2]["item"]
    cre = r.app.request("POST", "api/items", {"room": area["id"], "name": "Creme Mimi", "cat": "c-higiene"})[2]["item"]
    por_id = lambda: {i["id"]: i for i in r.data()["items"]}  # noqa: E731

    b = await r.browser(p)
    ctx, pg = await r.page(b, "pc", "light")
    await r.open(pg, "#/consumiveis", ".irow")
    # o coração da linha: um toque ama, com o Desfazer
    cor = pg.locator(f'[data-act="linha-amei"][data-id="{sab["id"]}"]')
    r.eq(await cor.get_attribute("aria-pressed"), "false", "de início, sem o Amei")
    await cor.click()
    await pg.wait_for_selector('.toast:has-text("Amado")')
    esperar(lambda: (por_id()[sab["id"]].get("gosto") or {}).get("v") == "amei", "o coração grava o Amei")
    await pg.wait_for_selector(f'[data-act="linha-amei"][data-id="{sab["id"]}"][aria-pressed="true"]')

    # a ficha: o Odiei pergunta o porquê
    await r.open(pg, f"#/i/{pil['id']}", ".igosto")
    r.eq(txt(await pg.inner_text(".igosto .inews-h")), "Vocês gostaram?", "o bloco na ficha")
    await pg.click('.igosto [data-act="item-gosto"][data-v="odiei"]')
    await pg.wait_for_selector("#gp-por")
    r.eq(txt(await pg.locator("dialog[open] .dlg-h h2").last.inner_text()), "Por que vocês odeiam?", "a janela do porquê")
    await pg.fill("#gp-por", "Acabam rápido")
    await r.shot(pg, "porque-odeiam")
    await pg.click("[data-gp] ~ .dlg-f [data-ok]")
    await pg.wait_for_selector('.toast:has-text("Odiado")')
    g = esperar(lambda: por_id()[pil["id"]].get("gosto"), "o Odiei gravado")
    r.eq((g["v"], g.get("por")), ("odiei", "Acabam rápido"), "o Odiei com o porquê")
    await pg.wait_for_selector('.igosto [data-act="item-gosto"][data-v="odiei"][aria-pressed="true"]')
    r.check("Acabam rápido" in txt(await pg.inner_text('[data-slot="gosto-l"]')), "a ficha mostra o porquê")

    # os filtros Amados e Odiados dos Consumíveis
    await r.open(pg, "#/consumiveis", ".irow")
    await pg.click('.seg.cons-vence [data-v="odiei"]')
    await pg.wait_for_selector('.seg.cons-vence [data-v="odiei"][aria-pressed="true"]')
    r.eq([txt(t) for t in await pg.locator("#view .mscreen.cons .irow .nm").all_inner_texts()], ["Pilhas Rex"], "o filtro Odiados")
    await pg.click('.seg.cons-vence [data-v=""]')

    # Mais › Amados e odiados: o Creme arquivado e amado aparece, com a etiqueta
    r.app.request("POST", f"api/items/{cre['id']}/gosto", {"gosto": "amei", "porque": "Cheiro suave"})
    r.app.request("POST", f"api/items/{cre['id']}/archive", {"on": True})
    await r.open(pg, "#/mais", ".menu-list")
    r.check("Amados e odiados" in txt(await pg.inner_text(".menu-list")), "a linha no Mais")
    await r.open(pg, "#/amados", ".mscreen.amados")
    r.eq(txt(await pg.inner_text(".page-title")), "Amados e odiados", "o título")
    r.eq([txt(t) for t in await pg.locator('[data-act="amados-ver"]').all_inner_texts()], ["Amados (2)", "Odiados (1)"], "as abas com as contagens")
    # 1.179.0 (o dono: "se é uma aba o amados e odiados deixa no padrão das configs as abas"): a barra das Configurações
    r.eq(await pg.locator('.mscreen.amados .tabs-wrap > .more-tabs[role="tablist"] > [role="tab"]').count(), 2, "a barra de abas das Configurações")
    r.eq(await pg.locator(".mscreen.amados .seg").count(), 0, "não as escolhas em botões")
    r.eq(await pg.get_attribute("#am-painel", "aria-labelledby"), "am-amei", "o painel da aba")
    r.eq(sorted(txt(t) for t in await pg.locator(".mscreen.amados .irow .nm").all_inner_texts()), ["Creme Mimi", "Sabonete Aurora"], "os amados, também o arquivado")
    r.check("Cheiro suave" in txt(await pg.inner_text(".mscreen.amados")), "com o porquê")
    r.eq(await pg.locator(".mscreen.amados .arq-tag").count(), 1, "o arquivado com a etiqueta")

    # os Odiados: o consumível e as marcas e os produtos
    await pg.focus("#am-amei")
    await pg.keyboard.press("ArrowRight")
    await pg.wait_for_selector('[data-act="amados-ver"][data-v="odiei"][aria-selected="true"]')
    r.eq(await pg.evaluate("document.activeElement.id"), "am-odiei", "a seta para o lado troca a aba, e o foco vai junto")
    r.eq([txt(t) for t in await pg.locator(".mscreen.amados .irow .nm").all_inner_texts()], ["Pilhas Rex"], "o consumível odiado")
    r.eq(await pg.locator(".mscreen.amados .od-vazio").count(), 1, "sem marcas nem produtos ainda")
    r.check(await pg.locator(".top-actions [data-act='odiar-nova']").is_visible(), "no computador, o Odiar marca ou produto no alto")
    await pg.click(".top-actions [data-act='odiar-nova']")
    await pg.wait_for_selector("#od-nome")
    await pg.click("[data-od] ~ .dlg-f [data-ok]")
    r.eq(txt(await pg.inner_text("[data-od] [data-err]")), "Escreva o nome da marca ou do produto.", "o nome é obrigatório")
    r.eq(await pg.get_attribute("#od-nome", "aria-invalid"), "true", "a borda vermelha")
    await pg.click('[data-od-tipo="produto"]')
    r.eq(await pg.get_attribute("#od-nome", "placeholder"), "Ex.: Sabão Rex 1 kg", "o exemplo muda com o tipo")
    await pg.fill("#od-nome", "Areia Mimi Fina")
    await pg.fill("#od-por", "Faz muito pó")
    await r.shot(pg, "odiar-janela")
    await pg.click("[data-od] ~ .dlg-f [data-ok]")
    await pg.wait_for_selector('.toast:has-text("Areia Mimi Fina: odiado")')
    od = esperar(lambda: r.data().get("odiados"), "o odiado gravado")
    r.eq([(o["tipo"], o["nome"], o.get("por")) for o in od], [("produto", "Areia Mimi Fina", "Faz muito pó")], "gravado com o tipo e o porquê")
    await pg.wait_for_selector(".od-li")
    r.eq(txt(await pg.inner_text(".od-li")), "Areia Mimi Fina Produto · Faz muito pó", "a linha do odiado")
    r.eq(await pg.locator(".od-nova").count(), 0, "com algum, o botão do fim sai (o + já odeia)")
    # tirar, com o Desfazer
    await pg.click('[data-act="odiado-tirar"]')
    await pg.wait_for_selector('.toast:has-text("Areia Mimi Fina saiu dos odiados")')
    esperar(lambda: not r.data().get("odiados"), "tirado")
    await pg.locator(".toast", has_text="saiu dos odiados").locator("button", has_text="Desfazer").click()
    volta = esperar(lambda: r.data().get("odiados"), "o Desfazer volta")
    r.eq((volta[0]["id"], volta[0].get("por")), (od[0]["id"], "Faz muito pó"), "com o mesmo id e o porquê")
    await pg.wait_for_selector(".od-li")
    await r.shot(pg, "amados-odiados-pc", full_page=True)
    await ctx.close()

    # 1.179.3 (o dono, no Escolher a marca do EconomIA: "Sim", marcar ali): o produto amado lá aparece nos Amados, em Marcas
    # e produtos, «pelo EconomIA», com o tirar e o Desfazer
    leite = "Leite Integral Vaca Feliz 1 L"
    r.app.request("POST", "api/amados", {"tipo": "produto", "nome": leite, "by": "EconomIA"})
    ctx, pg = await r.page(b, "cel", "dark")
    await r.open(pg, "#/amados", ".mscreen.amados")
    r.eq([txt(t) for t in await pg.locator('[data-act="amados-ver"]').all_inner_texts()], ["Amados (3)", "Odiados (2)"], "o amado do EconomIA conta")
    await pg.wait_for_selector('.od-li [data-lista="amados"]')
    r.eq(txt(await pg.inner_text(".od-li")), f"{leite} Produto · pelo EconomIA", "a linha do amado, pelo EconomIA")
    r.check(await pg.evaluate(OVERFLOW), "no celular, sem rolagem para o lado")
    await r.shot(pg, "amados-odiados-cel", full_page=True)
    await pg.click('[data-act="odiado-tirar"][data-lista="amados"]')
    await pg.wait_for_selector(f'.toast:has-text("{leite} saiu dos amados")')
    esperar(lambda: not r.data().get("amados"), "tirado dos amados")
    await pg.locator(".toast", has_text="saiu dos amados").locator("button", has_text="Desfazer").click()
    volta = esperar(lambda: r.data().get("amados"), "o Desfazer volta")
    r.eq((volta[0]["nome"], volta[0]["by"]), (leite, "EconomIA"), "volta igual, pelo EconomIA")
    await pg.wait_for_selector('.od-li [data-lista="amados"]')
    await ctx.close()


main("e2e_amei", body)
