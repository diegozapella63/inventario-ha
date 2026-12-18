"""1.178.0 (o dono: "Nos consumíveis poder indicar com amei em um consumível… e também poder registrar porque gostamos";
"tinha que ter algum lugar como consultar os produtos que amei separados pela categoria"; "Amados e odiados… numa aba nova
também e eu poder odiar uma marca um produto para nunca sugerir"): o coração na linha do consumível, o Amei e o Odiei na
ficha com o porquê, os filtros Amados e Odiados, Mais › Amados e odiados (por categoria, com os arquivados) e as marcas e os
produtos odiados (o Odiar marca ou produto, o nome recusado vazio, o tirar com o Desfazer). 1.186.0: Marcas e Produtos em dois
cartões, sem o botão no vazio, o Amar marca ou produto pelo Adicionar do alto e pelo + da barra, e a linha do consumível sem o
estado e com a lixeira. Os consumíveis inventados."""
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
    r.check("Gostos" in txt(await pg.inner_text(".menu-list")), "a linha no Mais (1.191.0: Gostos)")
    await r.open(pg, "#/amados", ".mscreen.amados")
    r.eq(txt(await pg.inner_text(".page-title")), "Gostos", "o título")
    r.eq([txt(t) for t in await pg.locator('[data-act="amados-ver"]').all_inner_texts()], ["Amados (2)", "Odiados (1)"], "as abas com as contagens")
    # 1.179.0 (o dono: "se é uma aba o amados e odiados deixa no padrão das configs as abas"): a barra das Configurações
    r.eq(await pg.locator('.mscreen.amados .tabs-wrap > .more-tabs[role="tablist"] > [role="tab"]').count(), 2, "a barra de abas das Configurações")
    r.eq(await pg.locator(".mscreen.amados .seg").count(), 0, "não as escolhas em botões")
    r.eq(await pg.get_attribute("#am-painel", "aria-labelledby"), "am-amei", "o painel da aba")
    r.eq(sorted(txt(t) for t in await pg.locator(".mscreen.amados .irow .nm").all_inner_texts()), ["Creme Mimi", "Sabonete Aurora"], "os amados, também o arquivado")
    r.check("Cheiro suave" in txt(await pg.inner_text(".mscreen.amados")), "com o porquê")
    r.eq(await pg.locator(".mscreen.amados .arq-tag").count(), 1, "o arquivado com a etiqueta")
    # 1.186.0 (o dono: "tirar a info de acabou em xxx aqui no amados e odiados"): sem o estado do consumível (o Sabonete dura 30 dias)
    r.eq(await pg.locator(".mscreen.amados .iv, .mscreen.amados .iv-btn, .mscreen.amados .z").count(), 0, "sem a coluna do estado nem a do vencimento")
    painel = txt(await pg.inner_text("#am-painel"))
    r.check(not any(t in painel for t in ("acabou em", "até ", "1 mês", "30 dias")), f"nenhum texto de estado ({painel})")
    r.eq(await pg.locator(".mscreen.amados .zone[data-zk*='marca'], .mscreen.amados .zone[data-zk*='produto']").count(), 0, "nos Amados, sem marca nem produto, sem os cartões")

    # 1.186.0 (o dono: "lá em cima deve aparecer adicionar amados igual aparece no adicionar odiados"): o Adicionar do alto
    # nos Amados abre o Amar marca ou produto
    topo = pg.locator(".top-actions .btn.nova")
    r.eq((txt(await topo.inner_text()), await topo.get_attribute("data-act"), await topo.get_attribute("aria-label"), await topo.get_attribute("title")),
         ("Adicionar", "amar-nova", "Adicionar: marca ou produto amado", "Amar marca ou produto"), "nos Amados, o Adicionar do alto é o Amar")
    await topo.click()
    await pg.wait_for_selector("#od-nome")
    r.eq(txt(await pg.locator("dialog[open] .dlg-h h2").last.inner_text()), "Amar marca ou produto", "a janela do Amar")
    r.eq(await pg.locator("dialog[open] .dlg-h h2 use[href='#i-heart']").count(), 1, "com o coração")
    # 1.203.0 (o dono: "ao clicar em adicionar tem que ter antes do tipo a opção de selecionar se quer adicionar um amei ou
    # odiei"): o Gosto antes do Tipo, de início Amei; o Odiei troca o título, a dica e o exemplo, e volta
    r.eq(await pg.evaluate("[...document.querySelectorAll('[data-od] .field[data-f]')].map(f => f.dataset.f)"), ["gosto", "tipo", "por"], "o Gosto antes do Tipo")
    r.eq(await pg.evaluate("[...document.querySelectorAll('[data-od-gosto]')].map(b => [b.textContent.trim(), b.getAttribute('aria-pressed')])"),
         [["Amei", "true"], ["Odiei", "false"]], "de início, Amei")
    await pg.click('[data-od-gosto="odiados"]')
    r.eq(txt(await pg.locator("dialog[open] .dlg-h h2").last.inner_text()), "Odiar marca ou produto", "o Odiei troca o título")
    r.eq(txt(await pg.inner_text("[data-od-help]")), "O EconomIA nunca sugere uma oferta com ela, e a IA também não.", "e a dica")
    r.eq(await pg.get_attribute("#od-por", "placeholder"), "Ex.: cheiro forte demais, acaba rápido", "e o exemplo do porquê")
    await pg.click('[data-od-gosto="amados"]')
    r.eq(txt(await pg.locator("dialog[open] .dlg-h h2").last.inner_text()), "Amar marca ou produto", "o Amei volta")
    await pg.click("[data-od] ~ .dlg-f [data-ok]")
    r.eq(txt(await pg.inner_text("[data-od] [data-err]")), "Escreva o nome da marca ou do produto.", "o nome é obrigatório")
    await pg.fill("#od-nome", "Aurora")
    await pg.fill("#od-por", "Rende muito")
    await r.shot(pg, "amar-janela")
    await pg.click("[data-od] ~ .dlg-f [data-ok]")
    await pg.wait_for_selector('.toast:has-text("Aurora: amado")')
    am = esperar(lambda: r.data().get("amados"), "o amado gravado")
    r.eq([(o["tipo"], o["nome"], o.get("por"), bool(o.get("at"))) for o in am], [("marca", "Aurora", "Rende muito", True)], "gravado com o tipo, o porquê e o quando")
    await pg.wait_for_selector(".mscreen.amados .zone[data-zk='marcas-amadas'] .od-li")
    r.eq(txt(await pg.inner_text(".zone[data-zk='marcas-amadas'] .zone-h")), "Marcas 1 amada", "o cartão Marcas, com a contagem")
    r.eq(txt(await pg.inner_text(".zone[data-zk='marcas-amadas'] .od-li")), "Aurora Rende muito", "a linha sem o tipo")
    r.eq(await pg.locator(".zone[data-zk='produtos-amados']").count(), 0, "sem produto amado, sem o cartão Produtos")
    r.eq([txt(t) for t in await pg.locator('[data-act="amados-ver"]').all_inner_texts()], ["Amados (3)", "Odiados (1)"], "a aba Amados conta a marca")
    r.eq(await pg.locator(".od-nova").count(), 0, "sem o botão no fim da lista")

    # 1.186.0: a lixeira na linha do consumível tira o Amei, com o Desfazer (o mesmo porquê)
    linha_cre = pg.locator(f".gosto-li:has([data-id='{cre['id']}'])")
    lixo = linha_cre.locator("[data-act='gosto-tirar']")
    r.eq((await lixo.get_attribute("aria-label"), await lixo.get_attribute("title"), await lixo.get_attribute("tabindex")),
         ("Tirar Creme Mimi dos amados", "Tirar dos amados", "-1"), "a lixeira com o nome")
    await lixo.click()
    await pg.wait_for_selector('.toast:has-text("Creme Mimi saiu dos amados")')
    esperar(lambda: not por_id()[cre["id"]].get("gosto"), "o Amei saiu do consumível")
    await pg.wait_for_function(f"() => !document.querySelector(\".gosto-li [data-id='{cre['id']}']\")")
    r.eq([txt(t) for t in await pg.locator('[data-act="amados-ver"]').all_inner_texts()], ["Amados (2)", "Odiados (1)"], "a contagem muda")
    await pg.locator(".toast", has_text="saiu dos amados").locator("button", has_text="Desfazer").click()
    g = esperar(lambda: por_id()[cre["id"]].get("gosto"), "o Desfazer volta o Amei")
    r.eq((g["v"], g.get("por")), ("amei", "Cheiro suave"), "com o mesmo porquê")
    await pg.wait_for_selector(f".gosto-li [data-id='{cre['id']}']")
    # tocar na linha ainda abre a ficha
    await pg.click(f".gosto-li:has([data-id='{sab['id']}']) .irow")
    await pg.wait_for_selector(".igosto")
    r.check(pg.url.endswith(f"#/i/{sab['id']}"), "o toque no nome abre a ficha")
    await pg.go_back()
    await pg.wait_for_function("() => !document.querySelector('dialog[open]') && !!document.querySelector('.mscreen.amados')")

    # os Odiados: o consumível e os cartões Marcas e Produtos
    await pg.focus("#am-amei")
    await pg.keyboard.press("ArrowRight")
    await pg.wait_for_selector('[data-act="amados-ver"][data-v="odiei"][aria-selected="true"]')
    r.eq(await pg.evaluate("document.activeElement.id"), "am-odiei", "a seta para o lado troca a aba, e o foco vai junto")
    r.eq([txt(t) for t in await pg.locator(".mscreen.amados .irow .nm").all_inner_texts()], ["Pilhas Rex"], "o consumível odiado")
    r.eq(await pg.get_attribute(f"[data-act='gosto-tirar'][data-id='{pil['id']}']", "aria-label"), "Tirar Pilhas Rex dos odiados", "a lixeira dos odiados")
    # 1.195.0: sem marcas nem produtos odiados, os cartões Marcas e Produtos não aparecem vazios
    r.eq(await pg.locator(".mscreen.amados .zone[data-zk=marcas], .mscreen.amados .zone[data-zk=produtos]").count(), 0, "sem cartões Marcas/Produtos vazios")
    r.eq(await pg.locator(".od-nova, .zone .btn.nova").count(), 0, "vazio, sem o botão (o Adicionar do alto já odeia)")
    topo = pg.locator(".top-actions .btn.nova")
    r.eq((txt(await topo.inner_text()), await topo.get_attribute("data-act"), await topo.get_attribute("aria-label")),
         ("Adicionar", "odiar-nova", "Adicionar: marca ou produto odiado"), "nos Odiados, o Adicionar do alto é o Odiar")
    await topo.click()
    await pg.wait_for_selector("#od-nome")
    r.eq(txt(await pg.locator("dialog[open] .dlg-h h2").last.inner_text()), "Odiar marca ou produto", "a janela do Odiar")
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
    await pg.wait_for_selector(".zone[data-zk='produtos'] .od-li")
    r.eq(txt(await pg.inner_text(".zone[data-zk='produtos'] .od-li")), "Areia Mimi Fina Faz muito pó", "a linha do odiado, sem o tipo")
    r.eq(txt(await pg.inner_text(".zone[data-zk='produtos'] .zs")), "1 odiado", "a contagem dos Produtos")
    r.eq(await pg.locator(".mscreen.amados .zone[data-zk=marcas]").count(), 0, "Marcas vazio não aparece")
    r.eq(await pg.locator(".od-nova").count(), 0, "com algum, também sem o botão")
    # tirar, com o Desfazer
    await pg.click('[data-act="odiado-tirar"]')
    await pg.wait_for_selector('.toast:has-text("Areia Mimi Fina saiu dos odiados")')
    esperar(lambda: not r.data().get("odiados"), "tirado")
    await pg.locator(".toast", has_text="saiu dos odiados").locator("button", has_text="Desfazer").click()
    volta = esperar(lambda: r.data().get("odiados"), "o Desfazer volta")
    r.eq((volta[0]["id"], volta[0].get("por")), (od[0]["id"], "Faz muito pó"), "com o mesmo id e o porquê")
    await pg.wait_for_selector(".zone[data-zk='produtos'] .od-li")
    await r.shot(pg, "amados-odiados-pc", full_page=True)
    await ctx.close()

    # 1.179.3 (o dono, no Escolher a marca do EconomIA: "Sim", marcar ali): o produto amado lá aparece nos Amados, no cartão
    # Produtos, «pelo EconomIA», com o tirar e o Desfazer
    leite = "Leite Integral Vaca Feliz 1 L"
    r.app.request("POST", "api/amados", {"tipo": "produto", "nome": leite, "by": "EconomIA"})
    ctx, pg = await r.page(b, "cel", "dark")
    await r.open(pg, "#/amados", ".mscreen.amados")
    r.eq([txt(t) for t in await pg.locator('[data-act="amados-ver"]').all_inner_texts()], ["Amados (4)", "Odiados (2)"], "o amado do EconomIA conta")
    await pg.wait_for_selector('.od-li [data-lista="amados"]')
    r.eq([txt(await pg.inner_text(f".zone[data-zk='{k}'] .zone-h")) for k in ("marcas-amadas", "produtos-amados")], ["Marcas 1 amada", "Produtos 1 amado"], "os dois cartões nos Amados")
    r.eq(txt(await pg.inner_text(".zone[data-zk='produtos-amados'] .od-li")), f"{leite} pelo EconomIA", "a linha do amado, pelo EconomIA")
    r.check(await pg.evaluate(OVERFLOW), "no celular, sem rolagem para o lado")
    # no celular, a lixeira não empurra o nome para fora
    caixas = await pg.evaluate("""[...document.querySelectorAll('.gosto-li')].map(li => { const a = li.querySelector('.irow').getBoundingClientRect(), b = li.querySelector('.od-tirar').getBoundingClientRect(),
        n = li.querySelector('.nm').getBoundingClientRect(), l = li.getBoundingClientRect(); return [n.right <= b.left + 1, a.right <= b.left + 1, b.right <= l.right + 1, n.width > 80]; })""")
    r.check(len(caixas) == 2 and all(all(c) for c in caixas), f"a lixeira ao lado do nome, dentro da linha ({caixas})")
    # o + da barra abre a janela da aba
    r.eq((await pg.get_attribute(".tabbar .tab-add", "aria-label"), await pg.get_attribute(".tabbar .tab-add", "title")),
         ("Adicionar: marca ou produto amado", "Amar marca ou produto"), "o + da barra nos Amados")
    await pg.click(".tabbar .tab-add")
    await pg.wait_for_selector("#od-nome")
    r.eq(txt(await pg.locator("dialog[open] .dlg-h h2").last.inner_text()), "Amar marca ou produto", "no celular, o + dos Amados abre o Amar")
    await pg.click("dialog[open] [data-x]")
    await pg.wait_for_selector("#od-nome", state="detached")
    await pg.click("#am-odiei")
    await pg.wait_for_selector('[data-act="amados-ver"][data-v="odiei"][aria-selected="true"]')
    await pg.click(".tabbar .tab-add")
    await pg.wait_for_selector("#od-nome")
    r.eq(txt(await pg.locator("dialog[open] .dlg-h h2").last.inner_text()), "Odiar marca ou produto", "no celular, o + dos Odiados abre o Odiar")
    await pg.click("dialog[open] [data-x]")
    await pg.wait_for_selector("#od-nome", state="detached")
    await r.shot(pg, "odiados-cel", full_page=True)
    await pg.click("#am-amei")
    await pg.wait_for_selector('.od-li [data-lista="amados"]')
    await r.shot(pg, "amados-odiados-cel", full_page=True)
    await pg.click(f'.zone[data-zk="produtos-amados"] [data-act="odiado-tirar"]')
    await pg.wait_for_selector(f'.toast:has-text("{leite} saiu dos amados")')
    esperar(lambda: all(o["nome"] != leite for o in r.data().get("amados") or []), "tirado dos amados")
    await pg.locator(".toast", has_text="saiu dos amados").locator("button", has_text="Desfazer").click()
    volta = esperar(lambda: [o for o in r.data().get("amados") or [] if o["nome"] == leite], "o Desfazer volta")
    r.eq((volta[0]["nome"], volta[0]["by"]), (leite, "EconomIA"), "volta igual, pelo EconomIA")
    await pg.wait_for_selector('.zone[data-zk="produtos-amados"] .od-li')
    await ctx.close()


main("e2e_amei", body)
