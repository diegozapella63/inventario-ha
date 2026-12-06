"""1.161.0 (o dono: "igual outros processos, devo poder substituir através de fotos, pdfs ou mensagens do whatsapp. Fazer
igual temos nos outros apps"): no Substituir de um consumível, os quadrinhos «Trazer de mensagem ou foto» (Colar mensagem,
Escolher fotos ou PDF, Digitalizar com IA). A IA (simulada) preenche o nome e a duração; as fotos vão para o novo, e a
pessoa tira a que não for do produto. Sem a IA, sem os quadrinhos. Os consumíveis inventados."""
from e2e_lib import OVERFLOW, main

PNG = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000" "1f15c4890000000d49444154789c6360f8cfc0f01f0005000201"
                    "5a8a3b4b0000000049454e44ae426082")


def txt(s):
    return " ".join((s or "").replace("\xa0", " ").split())


async def body(r, p):
    r.start(search=False)
    r.app.request("PUT", "api/settings", {"consumiveis": True})
    area = r.app.request("POST", "api/rooms", {"kind": "consumiveis"})[2]["room"]
    pasta = r.app.request("POST", "api/items", {"room": area["id"], "name": "Pasta térmica comum", "dur": 180})[2]["item"]
    por_id = lambda: {i["id"]: i for i in r.data()["items"]}  # noqa: E731

    b = await r.browser(p)
    ctx, pg = await r.page(b, "pc", "light")
    await r.open(pg, f"#/i/{pasta['id']}", ".iarq")
    await pg.click('.iarq [data-act="item-substituir"]')
    await pg.wait_for_selector("[data-sb-ler]")
    r.eq(txt(await pg.inner_text("[data-sb-ler] > .lbl")), "Trazer de mensagem ou foto", "o campo dos outros apps")
    r.eq([txt(t) for t in await pg.locator("[data-sb-ler] .imp-tile > span").all_inner_texts()],
         ["Colar mensagem", "Escolher fotos ou PDF", "Digitalizar com IA"], "os três quadrinhos")
    r.eq(await pg.locator("[data-sb-ler] .imp-tile svg").count(), 3, "cada um com o seu ícone")

    # Colar mensagem: a janela por cima; vazia, recusada
    await pg.click('[data-sb-imp="texto"]')
    await pg.wait_for_selector("[data-sb-msg]")
    await pg.click("[data-sb-msg] ~ .dlg-f [data-ok]")
    r.eq(await pg.get_attribute("#sb-msg", "aria-invalid"), "true", "a mensagem vazia é recusada")
    await pg.fill("#sb-msg", "Oi! Comprei a pasta térmica prateada de 4 g, chega amanhã.")
    await r.shot(pg, "substituir-colar")
    await pg.click("[data-sb-msg] ~ .dlg-f [data-ok]")
    await pg.wait_for_selector('.toast:has-text("Preenchido pela IA")')
    r.eq(await pg.locator("[data-sb-msg]").count(), 0, "a janela da mensagem fechou")
    r.eq(await pg.input_value("#sb-nome"), "Pasta térmica prateada 4 g", "o nome que a IA leu")
    r.eq(await pg.evaluate("document.querySelector('input[name=sb-dur]:checked').value"), "365", "e a duração dela")
    r.eq(await pg.locator("[data-sb-fotos]").is_hidden(), True, "a mensagem não traz foto")

    # Escolher fotos ou PDF: a foto vai para o novo; o X tira
    async with pg.expect_file_chooser() as fc:
        await pg.click('[data-sb-imp="arquivos"]')
    chooser = await fc.value
    r.check(chooser.is_multiple(), "várias de uma vez")
    await chooser.set_files(files=[{"name": "rotulo.png", "mimeType": "image/png", "buffer": PNG},
                                   {"name": "nota.pdf", "mimeType": "application/pdf", "buffer": b"%PDF-1.4 nota"}])
    await pg.wait_for_selector("[data-sb-fotos]:not([hidden]) .sb-foto")
    r.eq(await pg.locator(".sb-foto").count(), 1, "a foto vai para o novo; o PDF, não")
    await r.shot(pg, "substituir-foto")
    await pg.click("[data-sb-rm='0']")
    r.eq(await pg.locator("[data-sb-fotos]").is_hidden(), True, "o X tira a foto")
    async with pg.expect_file_chooser() as fc:
        await pg.click('[data-sb-imp="arquivos"]')
    await (await fc.value).set_files(files=[{"name": "rotulo.png", "mimeType": "image/png", "buffer": PNG}])
    await pg.wait_for_selector("[data-sb-fotos]:not([hidden]) .sb-foto")

    await pg.click("[data-sb] ~ .dlg-f [data-ok]")
    await pg.wait_for_selector('.toast:has-text("Pasta térmica prateada 4 g no lugar de Pasta térmica comum")')
    it = por_id()
    novo = next(i for i in it.values() if i["name"] == "Pasta térmica prateada 4 g")
    r.eq((novo["source"], novo["dur"], novo["cat"], len(novo["photos"])), ("ia", 365, "c-manutencao", 1), "o novo com o que a IA leu e a foto")
    r.check("Seringa de 4 g" in novo["details"], "e os detalhes")
    r.check(it[pasta["id"]].get("archived") and it[pasta["id"]]["replacedBy"] == novo["id"], "o antigo nos arquivados")
    await ctx.close()

    # no celular estreito, nada passa da largura; sem a IA, sem os quadrinhos
    ctx, pg = await r.page(b, "estreito", "dark")
    await r.open(pg, f"#/i/{novo['id']}", ".iarq")
    await pg.click('.iarq [data-act="item-substituir"]')
    await pg.wait_for_selector("[data-sb-ler]")
    r.check(await pg.evaluate(OVERFLOW), "em 320 px, sem rolagem para o lado")
    caixas = await pg.evaluate("[...document.querySelectorAll('[data-sb-ler] .imp-tile')].map(b => { const r = b.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height), Math.round(r.top)]; })")
    r.check(all(len({c[k] for c in caixas}) == 1 for k in range(3)), f"os três do mesmo tamanho, na mesma linha: {caixas}")
    await r.shot(pg, "substituir-celular")
    await ctx.close()
    r.app.request("PUT", "api/settings", {"ai": False})
    ctx, pg = await r.page(b, "cel", "light")
    await r.open(pg, f"#/i/{novo['id']}", ".iarq")
    await pg.click('.iarq [data-act="item-substituir"]')
    await pg.wait_for_selector("[data-sb]")
    r.eq(await pg.locator("[data-sb-ler]").count(), 0, "sem a IA, sem os quadrinhos")
    await ctx.close()


main("e2e_substituir_ia", body)
