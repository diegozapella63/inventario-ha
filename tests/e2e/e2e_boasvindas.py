"""Primeiro uso, sem inventário: boas-vindas, criar o primeiro cômodo (e o primeiro item) e importar um backup."""
import json
import os
import zipfile

import e2e_lib
from e2e_lib import OVERFLOW, TMP, helpers, main

e2e_lib.SIZES.update(c390=(390, 844, True))
# os botões de um vazio: [o texto, a largura, a altura, a linha]
BOTOES = "(raiz) => [...document.querySelectorAll(raiz + ' :is(.acts, .comeco-acts) > .btn')].map((b) => { const q = b.getBoundingClientRect(); return [b.textContent.trim(), Math.round(q.width), Math.round(q.height), Math.round(q.top)]; })"


def txt(s):
    return " ".join((s or "").replace("\xa0", " ").split())


def backup_zip() -> str:
    """Um backup como o do app: inventario.json e as fotos da casa de teste."""
    path = os.path.join(TMP, "backup-casa.zip")
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("inventario.json", json.dumps(helpers.fixture_data(), ensure_ascii=False))
        for d in ("photos", "thumbs"):
            for f in sorted(os.listdir(os.path.join(helpers.FIXTURE, d))):
                z.write(os.path.join(helpers.FIXTURE, d, f), f"{d}/{f}")
    return path


async def vazios(r, b):
    """1.216.0 (a revisão da primeira versão): com cômodos e sem itens, cada tela diz o que cadastrar, com o botão para isso, em vez de
    números zerados, filtros e «Nenhum item com esses filtros»."""
    r.start(seed=False, search=False)
    ctx, pg = await r.page(b, "c390", "dark")
    await r.open(pg, "#/itens", "#view .empty")
    r.eq(await pg.evaluate(BOTOES, "#view .empty"), [["Criar o primeiro cômodo", 318, 50, (await pg.evaluate(BOTOES, "#view .empty"))[0][3]]], "sem cômodos, os Itens começam pelo cômodo, com o botão na largura toda")
    r.api("POST", "api/rooms", {"name": "Sala"})
    r.api("POST", "api/rooms", {"name": "Cozinha"})
    await ctx.close()
    for size, scheme in (("estreito", "dark"), ("c390", "light"), ("pc", "dark")):
        ctx, pg = await r.page(b, size, scheme)
        await r.open(pg, "#/", ".home-primeiro")
        r.eq(txt(await pg.text_content(".home-primeiro h2")), "Cadastre o primeiro item", f"[{size}] Agora: o convite")
        r.check("Basta o nome" in txt(await pg.text_content(".home-primeiro p")), f"[{size}] e o que é preciso para cadastrar")
        r.eq(await pg.locator("#home-resumo").count(), 0, f"[{size}] sem o Resumo zerado")
        bs = await pg.evaluate(BOTOES, ".home-primeiro")
        r.check([x[0] for x in bs] == ["Adicionar item", "Catalogar itens com IA"] and len({x[1] for x in bs}) == 1 and {x[2] for x in bs} == {50}, f"[{size}] os dois botões do mesmo tamanho ({bs})")
        for tela in ("#/itens", "#/buscar"):
            await r.open(pg, tela, "#view .empty")
            r.eq([txt(await pg.text_content("#view .empty h2")), await pg.locator(".sbar, .alto-lista, #results").count()], ["Nenhum item ainda", 0], f"[{size}] {tela}: o convite, sem a busca e os filtros")
            bs = await pg.evaluate(BOTOES, "#view .empty")
            r.check([x[0] for x in bs] == ["Adicionar item", "Catalogar itens com IA"] and len({x[1] for x in bs}) == 1, f"[{size}] {tela}: os botões do mesmo tamanho ({bs})")
        await r.shot(pg, f"vazio-buscar-{size}")
        await r.open(pg, "#/graficos", "#view .empty")
        r.check("Cadastre itens com valor para ver os gráficos." in txt(await pg.text_content("#view .empty")) and await pg.locator("#view .empty svg").count() >= 1, f"[{size}] Gráficos: o desenho, a frase e o botão")
        await r.open(pg, "#/c/sala", "#view .empty")
        r.check("Basta o nome" in txt(await pg.text_content("#view .empty p")), f"[{size}] o cômodo vazio diz que o nome basta")
        r.check(await pg.evaluate(OVERFLOW), f"[{size}] nada passa da largura")
        await ctx.close()
    # o nome basta: a foto e o valor ficam para depois. Com o primeiro item, o Resumo e a lista aparecem
    ctx, pg = await r.page(b, "c390", "dark")
    await r.open(pg, "#/", ".home-primeiro")
    await pg.click('.home-primeiro [data-act="item-new"]')
    await pg.wait_for_selector("#f-name")
    await pg.fill("#f-name", "Sofá")
    await pg.click('[data-ed="save"]')
    await pg.wait_for_selector("dialog.modal", state="detached", timeout=8000)
    r.eq([(i["name"], i.get("value") or 0) for i in r.data()["items"]], [("Sofá", 0)], "só com o nome, o item entra")
    await r.open(pg, "#/", "#home-resumo")
    r.eq([await pg.locator(".home-primeiro").count(), await pg.locator("#home-resumo dt", has_text="Mais valioso").count(), await pg.locator("#home-resumo dt", has_text="Maior cômodo").count()], [0, 0, 0],
         "sem o convite, e sem «Mais valioso» nem «Maior cômodo» de um item sem valor")
    await r.open(pg, "#/itens", "#results .irow")
    await ctx.close()
    r.app.stop()


async def body(r, p):
    zpath = backup_zip()
    r.start(seed=False, search=False)
    r.eq((len(r.data()["rooms"]), len(r.data()["items"])), (0, 0), "app novo: sem cômodos nem itens")
    b = await r.browser(p)

    for size, scheme in (("cel", "dark"), ("estreito", "light"), ("pc", "light")):
        ctx, pg = await r.page(b, size, scheme, accent="coral")
        await r.open(pg, "#/", ".welcome")
        r.eq([(await pg.text_content("#comeco h2")).strip(), await pg.locator("#comeco.dobra").count()], ["Vamos começar", 0], f"[{size}] boas-vindas, num cartão que não dobra")
        acts = await pg.evaluate("[...document.querySelectorAll('.welcome .comeco-acts .btn')].map(b => b.textContent.trim())")
        r.eq(acts, ["Criar o primeiro cômodo", "Importar backup"], f"[{size}] criar o primeiro cômodo ou importar")
        bs = await pg.evaluate(BOTOES, ".welcome")
        r.check(len({x[1] for x in bs}) == 1, f"[{size}] os dois do mesmo tamanho ({bs})")
        r.check(not await pg.locator(".welcome .bk-dica").is_visible(), f"[{size}] a frase do backup em partes não aparece a quem começa")
        r.check(await pg.evaluate(OVERFLOW), f"[{size}] sem rolagem para o lado")
        await r.shot(pg, f"inicio-{size}")
        await ctx.close()

    ctx, pg = await r.page(b, "cel", "dark")
    await r.open(pg, "#/comodos", "#view .empty")
    r.eq((await pg.text_content("#view .empty h2")).strip(), "Nenhum cômodo ainda", "Cômodos vazio convida a criar")
    # 1.119.0 (o PADROES.md: "o Adicionar do meio sabe onde está"): em Cômodos, o + é o Novo cômodo, direto
    await pg.click(".tabbar .plus")
    await pg.wait_for_selector("#rn-name", timeout=5000)
    r.check(await pg.locator(".toast", has_text="Crie um cômodo antes").count() == 0, "em Cômodos, o + cria um cômodo")
    await pg.click("dialog [data-x]")
    # Adicionar sem cômodo (no Agora): pede o cômodo antes
    await r.open(pg, "#/", ".welcome")
    await pg.click(".tabbar .plus")
    await pg.click('[data-go="item"]')
    await pg.wait_for_selector("#rn-name", timeout=5000)
    r.check(await pg.locator(".toast", has_text="Crie um cômodo antes").count() == 1, "Adicionar sem cômodo: cria o cômodo antes")
    await pg.click("dialog [data-x]")
    await r.open(pg, "#/", ".welcome")
    await pg.click('.welcome [data-act="room-new"]')
    await pg.wait_for_selector("#rn-name")
    await pg.fill("#rn-name", "Sala")
    r.eq(await pg.input_value("#rn-code"), "SAL", "código sugerido")
    await pg.click("dialog.modal [data-ok]")
    await pg.wait_for_selector(".rhead h1")
    await pg.click('#view .empty [data-act="item-new"]')
    await pg.wait_for_selector("#f-name")
    await pg.fill("#f-name", "Sofá")
    await pg.fill("#f-value", "1.500")
    await pg.click('[data-ed="save"]')
    await pg.wait_for_selector("dialog.modal", state="detached", timeout=8000)
    await r.open(pg, "#/", ".tag")
    r.eq((await pg.text_content(".tag-value")).replace("\xa0", "").replace(" ", ""), "R$1.500", "o primeiro item já aparece no Início")
    r.eq(await pg.text_content(".tag-sub"), "1 item em 1 cômodo", "no singular")
    await r.shot(pg, "primeiro-item")
    await ctx.close()

    # outro app novo: importar o backup pelas boas-vindas (sem perguntar, não há o que trocar)
    r.app.stop()
    r.start(seed=False, search=False)
    ctx, pg = await r.page(b, "cel", "light")
    await r.open(pg, "#/", ".welcome")
    async with pg.expect_file_chooser() as fc:
        await pg.click('.welcome [data-act="import-file"]')
    r.check(await pg.locator(".welcome .bk-dica").is_visible(), "o toque no Importar mostra a frase do backup em partes")
    await (await fc.value).set_files(zpath)
    await pg.locator(".toast", has_text="Inventário importado: 38 itens em 6 cômodos, 9 fotos").wait_for(timeout=20000)
    r.eq(await pg.locator('[data-r="1"]').count(), 0, "inventário vazio: importa sem perguntar")
    await pg.wait_for_selector(".tag")
    r.eq(await pg.text_content(".tag-sub"), "38 itens em 6 cômodos", "o Início já mostra a casa importada")
    await r.open(pg, "#/i/sal-001", "dialog.sheet .gal-main img")
    ok = await pg.evaluate("document.querySelector('dialog.sheet .gal-main img').naturalWidth > 0")
    r.check(ok, "as fotos vieram junto")
    await r.shot(pg, "importado")
    await ctx.close()

    # 1.216.0: um backup com consumíveis, garantia e anexos num app novo, onde as opções deles começam desligadas: o app liga
    # o que veio e diz (antes, o aviso falava de 39 itens, e o Buscar só achava 38)
    r.app.stop()
    r.start(seed=False, search=False)
    casa = helpers.fixture_data()
    casa["rooms"].append({"id": "consumiveis", "name": "Consumíveis", "kind": "consumiveis", "order": 9})
    casa["items"][0].update(warranty="2099-01-10", anexos=[{"file": "a" * 24 + ".pdf", "nome": "Nota da TV", "tipo": "application/pdf", "tam": 10, "em": "2026-11-01"}])
    casa["items"].append({"id": "con-001", "room": "consumiveis", "seq": 1, "name": "Café em grãos", "dur": 30})
    completo = os.path.join(TMP, "completo.json")
    with open(completo, "w", encoding="utf-8") as f:
        json.dump(casa, f)
    for size in ("cel", "pc"):
        ctx, pg = await r.page(b, size, "dark")
        if size == "cel":
            await r.open(pg, "#/", ".welcome")
            async with pg.expect_file_chooser() as fc:
                await pg.click('.welcome [data-act="import-file"]')
            await (await fc.value).set_files(completo)
            t = pg.locator(".toast", has_text="Inventário importado")
            await t.wait_for(timeout=20000)
            r.eq((await t.locator(".tmsg").inner_text()).strip(),
                 "Inventário importado: 39 itens em 7 cômodos. Liguei os consumíveis, as zonas, a garantia e os anexos, que vieram junto.", "o aviso diz o que ligou")
            r.check(await pg.evaluate(OVERFLOW), "o aviso cabe na tela")
            await r.shot(pg, "importado-ligou")
        await r.open(pg, "#/buscar?q=graos", "#results .irow")
        r.eq(await pg.locator("#results .irow .nm").all_inner_texts(), ["Café em grãos"], f"[{size}] o consumível importado aparece na busca")
        await r.open(pg, "#/i/sal-001", "dialog.sheet h1")
        ficha = await pg.inner_text("dialog.sheet")
        r.check("10/01/2099" in ficha and "Nota da TV" in ficha, f"[{size}] a ficha mostra a garantia e o anexo")
        await ctx.close()
    r.app.stop()
    await vazios(r, b)
    await b.close()


main("boasvindas", body)
