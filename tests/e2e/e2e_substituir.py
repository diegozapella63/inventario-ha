"""1.157.0 (o dono: "eu fui no mercado e comprei outra marca de sabonete… eu quero substituir mas posso ficar
transicionando entre os consumíveis"): na ficha de um consumível, o Substituir (um novo, ou um dos arquivados, que volta)
e o Arquivar; o antigo nos Arquivados (N) no fim dos Consumíveis, no tipo Consumíveis arquivados do Buscar, com o
Voltar a usar na ficha; o Desfazer da troca; o nome do novo recusado vazio. Os consumíveis inventados."""
from e2e_lib import OVERFLOW, main


def txt(s):
    return " ".join((s or "").replace("\xa0", " ").split())


async def body(r, p):
    r.start(search=False)
    r.app.request("PUT", "api/settings", {"consumiveis": True})
    area = r.app.request("POST", "api/rooms", {"kind": "consumiveis"})[2]["room"]
    sab = r.app.request("POST", "api/items", {"room": area["id"], "name": "Sabonete Aurora", "dur": 30})[2]["item"]
    pil = r.app.request("POST", "api/items", {"room": area["id"], "name": "Pilhas Rex"})[2]["item"]
    por_id = lambda: {i["id"]: i for i in r.data()["items"]}  # noqa: E731

    b = await r.browser(p)
    ctx, pg = await r.page(b, "pc", "light")
    await r.open(pg, f"#/i/{sab['id']}", ".iarq")
    r.eq(txt(await pg.inner_text(".iarq .inews-h")), "Trocar de produto", "o bloco na ficha do consumível")
    # o nome vazio é recusado
    await pg.click('.iarq [data-act="item-substituir"]')
    await pg.wait_for_selector("[data-sb]")
    r.eq(await pg.locator(".sb-qual").count(), 0, "sem arquivados, sem a escolha")
    await pg.click("[data-sb] ~ .dlg-f [data-ok]")
    r.eq(txt(await pg.inner_text("[data-sb] [data-err]")), "Escreva o nome do novo.", "o nome do novo é obrigatório")
    r.eq(await pg.get_attribute("#sb-nome", "aria-invalid"), "true", "a borda vermelha")
    await pg.fill("#sb-nome", "Sabonete Beto")
    await pg.click('.sb-dur label:has-text("3 meses")')
    await r.shot(pg, "substituir-janela")
    await pg.click("[data-sb] ~ .dlg-f [data-ok]")
    await pg.wait_for_selector('.toast:has-text("Sabonete Beto no lugar de Sabonete Aurora")')
    await pg.wait_for_function("() => document.querySelector('.ihead h1') && document.querySelector('.ihead h1').textContent === 'Sabonete Beto'")
    it = por_id()
    beto = next(i for i in it.values() if i["name"] == "Sabonete Beto")
    r.check(it[sab["id"]].get("archived") and it[sab["id"]]["replacedBy"] == beto["id"], "o antigo nos arquivados, com o que entrou")
    r.eq((beto["dur"], beto["room"]), (90, area["id"]), "o novo nos consumíveis, com a duração escolhida")
    r.check(beto["id"] in await pg.evaluate("location.hash"), "a ficha passou para o novo")

    # os Consumíveis: o antigo fora da lista, nos Arquivados (1)
    await r.open(pg, "#/consumiveis", ".irow")
    nomes = [txt(t) for t in await pg.locator(".mscreen.cons .zone .irow .nm").all_inner_texts()]
    r.check("Sabonete Aurora" not in nomes and "Sabonete Beto" in nomes, f"na lista, só o que está em uso: {nomes}")
    r.eq(txt(await pg.inner_text(".arquivados > summary")), "Arquivados (1)", "os arquivados no fim, recolhidos")
    r.eq(await pg.evaluate("document.querySelector('.arquivados').open"), False, "fechado de início")
    await pg.click(".arquivados > summary")
    r.eq([txt(t) for t in await pg.locator(".arquivados .irow .nm").all_inner_texts()], ["Sabonete Aurora"], "aberto, o antigo")
    await r.shot(pg, "consumiveis-arquivados", full_page=True)

    # o Buscar: o tipo Consumíveis arquivados
    await r.open(pg, "#/buscar?tipo=arquivados", ".sbar")
    await pg.wait_for_selector("#results .irow")
    r.eq([txt(t) for t in await pg.locator("#results .irow .nm").all_inner_texts()], ["Sabonete Aurora"], "no Buscar, só os arquivados")
    await r.open(pg, "#/buscar?tipo=consumiveis", ".sbar")
    nomes = [txt(t) for t in await pg.locator("#results .irow .nm").all_inner_texts()]
    r.check("Sabonete Aurora" not in nomes, "nos Consumíveis do Buscar, o arquivado não aparece")

    # a ficha do arquivado
    await r.open(pg, f"#/i/{sab['id']}", ".iarq")
    r.eq(txt(await pg.inner_text(".iarq .inews-h")), "Arquivado", "a ficha do arquivado")
    r.check("no lugar: Sabonete Beto" in txt(await pg.inner_text('[data-slot="arq-l"]')), "e quem entrou no lugar")

    # voltar ao antigo pelo Substituir do novo: o arquivado volta, sem a validade e o lote da embalagem antiga (1.226.0)
    velha = {"dur": 30, "durAt": "2020-01-10T08:00:00", "validade": "2020-02-01", "lote": "A1", "valAt": "2020-01-10T08:00:00"}
    r.app.request("POST", "api/items/bulk", {"items": [{"id": sab["id"], **velha}]})
    await r.open(pg, f"#/i/{beto['id']}", ".iarq")
    await pg.click('.iarq [data-act="item-substituir"]')
    await pg.wait_for_selector(".sb-qual")
    await pg.click('.sb-qual label:has-text("Sabonete Aurora")')
    r.eq(await pg.locator("[data-sb-novo]").is_hidden(), True, "um arquivado: sem o nome")
    await pg.click("[data-sb] ~ .dlg-f [data-ok]")
    await pg.wait_for_selector('.toast:has-text("Sabonete Aurora de volta, no lugar de Sabonete Beto")')
    it = por_id()
    r.check(not it[sab["id"]].get("archived") and it[beto["id"]].get("archived"), "o antigo de volta e o outro nos arquivados")
    r.eq(sorted({"validade", "lote", "valAt"} & set(it[sab["id"]])), [], "e sem a validade e o lote da embalagem antiga")
    r.check(it[sab["id"]]["durAt"] > "2026", "a duração conta de hoje")
    # o Desfazer
    await pg.locator(".toast button", has_text="Desfazer").click()
    await pg.wait_for_function(f"() => !document.querySelector('.ihead h1') || document.querySelector('.ihead h1').textContent === 'Sabonete Beto'")
    import time
    for _ in range(40):
        it = por_id()
        if it[sab["id"]].get("archived"):
            break
        time.sleep(0.1)
    r.check(it[sab["id"]].get("archived") and not it[beto["id"]].get("archived"), "o Desfazer volta como estava")
    r.eq({k: it[sab["id"]].get(k) for k in velha}, velha, "também a duração, a validade e o lote")

    # Arquivar e Voltar a usar
    await r.open(pg, f"#/i/{pil['id']}", ".iarq")
    await pg.click('.iarq [data-act="item-arquivar"]')
    await pg.wait_for_selector('.iarq [data-act="item-reativar"]')
    r.check(por_id()[pil["id"]].get("archived"), "arquivado")
    await pg.click('.iarq [data-act="item-reativar"]')
    await pg.wait_for_selector('.iarq [data-act="item-substituir"]')
    r.check(not por_id()[pil["id"]].get("archived"), "de volta")

    # um novo no lugar, e o Desfazer: o novo sai de vez (1.224.0: sem ficar nos Apagados, como todo Desfazer)
    await pg.click('.iarq [data-act="item-substituir"]')
    await pg.wait_for_selector("[data-sb]")
    await pg.click('.sb-qual label:has-text("Um novo")')
    await pg.fill("#sb-nome", "Pilhas Nova")
    await pg.click("[data-sb] ~ .dlg-f [data-ok]")
    t = pg.locator(".toast", has_text="Pilhas Nova no lugar de Pilhas Rex")
    await t.wait_for(timeout=8000)
    r.check("Pilhas Nova" in [i["name"] for i in r.data()["items"]], "o novo entrou")
    await t.locator("button").click()
    await pg.wait_for_function("() => document.querySelector('.ihead h1') && document.querySelector('.ihead h1').textContent === 'Pilhas Rex'")
    r.check("Pilhas Nova" not in [i["name"] for i in r.data()["items"]] and not por_id()[pil["id"]].get("archived"), "o Desfazer tira o novo e volta o antigo")
    r.eq([x["nome"] for x in r.api("GET", "api/apagados")["apagados"]], [], "e ele não fica nos Apagados")
    await ctx.close()

    ctx, pg = await r.page(b, "cel", "dark")
    await r.open(pg, f"#/i/{sab['id']}", ".iarq")
    r.check(await pg.evaluate(OVERFLOW), "no celular, sem rolagem para o lado")
    await r.shot(pg, "ficha-arquivado")
    await ctx.close()


main("e2e_substituir", body)
