"""1.121.0 (o PADROES.md, «Mudanças sem salvar»): a pergunta «Salvar as mudanças?» quando a pessoa sai de uma janela com
algo mudado. Salvar grava e fecha (no Editar item, pelo Esc; no Pôr à venda, pelo X); o Voltar de novo, com a pergunta
aberta, fecha a janela sem salvar (o dono: "O voltar deve fechar a tela"); sem mudança, fecha direto. E o Enter no Valor
da venda grava, como o botão. A casa de teste, 390 px."""
import e2e_lib
from e2e_lib import main

e2e_lib.SIZES.setdefault("cel390", (390, 844, True))


async def pergunta(pg):
    await pg.wait_for_selector("dialog.sair [data-r]", timeout=4000)
    return " ".join((await pg.text_content("dialog.sair h2")).split())


async def body(r, p):
    r.start(search=False)
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel390", "light", user="Ana")

    # -- Editar item: mudou o nome, Esc, «Salvar as mudanças?» › Salvar
    await r.open(pg, "#/i/sal-005", "dialog.sheet h1")
    await pg.click('dialog.sheet [data-act="item-edit"].primary')
    await pg.wait_for_selector("#f-name")
    await pg.fill("#f-name", "Quadro da sala da Ana")
    await pg.keyboard.press("Escape")
    r.eq(await pergunta(pg), "Salvar as mudanças?", "Esc com o nome mudado: a pergunta")
    await pg.click('dialog.sair [data-r="salvar"]')
    await pg.wait_for_selector("#f-name", state="detached", timeout=6000)
    r.eq(r.item_named("Quadro da sala da Ana") and r.item_named("Quadro da sala da Ana")["id"], "sal-005", "Salvar grava o nome novo e fecha o Editar item")

    # -- Editar item: mudou, Voltar (a pergunta), Voltar de novo: fecha sem salvar
    await r.open(pg, "#/i/sal-006", "dialog.sheet h1")
    await pg.click('dialog.sheet [data-act="item-edit"].primary')
    await pg.wait_for_selector("#f-name")
    antes = r.data()["rev"] if "rev" in r.data() else None
    await pg.fill("#f-name", "Tapete que não fica")
    await pg.go_back()
    r.eq(await pergunta(pg), "Salvar as mudanças?", "o Voltar com o nome mudado: a pergunta")
    await pg.go_back()
    await pg.wait_for_selector("#f-name", state="detached", timeout=4000)
    r.check(await pg.locator("dialog.sair").count() == 0, "o Voltar de novo fecha a pergunta e a janela")
    r.check(r.item_named("Tapete que não fica") is None and r.item_named("Tapete listrado") is not None, "sem salvar: o nome continua o de antes")
    r.check(await pg.locator("dialog.sheet h1").count() == 1, "a ficha continua aberta embaixo (o Voltar fechou só o Editar item)")
    if antes is not None:
        r.eq(r.data()["rev"], antes, "nada foi gravado")

    # -- Pôr à venda: o preço mudado, o X, Salvar
    await r.open(pg, "#/i/sal-008", "dialog.sheet h1")
    await pg.click('dialog.sheet [data-act="venda-por"]')
    await pg.wait_for_selector("#vp-preco")
    await pg.fill("#vp-preco", "390")
    await pg.click("dialog.modal .dlg-h [data-x]")
    r.eq(await pergunta(pg), "Salvar as mudanças?", "o X com o preço mudado: a pergunta")
    await pg.click('dialog.sair [data-r="salvar"]')
    await pg.wait_for_selector("#vp-preco", state="detached", timeout=6000)
    r.eq((r.item_named("Rack de madeira com três portas").get("sale") or {}).get("price"), 390, "Salvar põe à venda com o preço escrito")

    # -- sem mudança, o X fecha direto
    await pg.click('dialog.sheet [data-act="venda-por"]')
    await pg.wait_for_selector("#vp-preco")
    await pg.click("dialog.modal .dlg-h [data-x]")
    await pg.wait_for_selector("#vp-preco", state="detached", timeout=4000)
    r.eq(await pg.locator("dialog.sair").count(), 0, "sem mudança, o X fecha sem perguntar")

    # -- o Enter grava: no Preço pedido (Mudar) e no Valor da venda
    await pg.click('dialog.sheet [data-act="venda-por"]')
    await pg.wait_for_selector("#vp-preco")
    await pg.fill("#vp-preco", "420")
    await pg.click("dialog.modal [data-ok]")
    await pg.wait_for_selector("#vp-preco", state="detached", timeout=6000)
    r.eq((r.item_named("Rack de madeira com três portas").get("sale") or {}).get("price"), 420, "o Salvar do Mudar grava o preço novo")
    await pg.click('dialog.sheet [data-act="venda-vendido"]')
    await pg.wait_for_selector("#vd-valor")
    # 1.226.4: o Vendido também pergunta; Descartar fecha sem vender
    await pg.fill("#vd-valor", "390")
    await pg.click("dialog.modal .dlg-h [data-x]")
    r.eq(await pergunta(pg), "Salvar as mudanças?", "o X do Vendido com o valor mudado: a pergunta")
    await pg.click('dialog.sair [data-r="descartar"]')
    await pg.wait_for_selector("#vd-valor", state="detached", timeout=4000)
    r.eq(r.data().get("sold") or [], [], "Descartar não vende")
    await pg.click('dialog.sheet [data-act="venda-vendido"]')
    await pg.wait_for_selector("#vd-valor")
    await pg.fill("#vd-valor", "400")
    await pg.press("#vd-valor", "Enter")
    await pg.wait_for_selector("#vd-valor", state="detached", timeout=6000)
    vend = r.data().get("sold") or []
    r.eq([(v["name"], v["soldValue"]) for v in vend], [("Rack de madeira com três portas", 400)], "o Enter no Valor da venda: vendido por 400, hoje")

    # -- 1.226.4: o Novo cômodo pergunta; com ele vazio, ou logo depois do Adicionar e abrir outro, fecha direto
    await r.open(pg, "#/comodos", "#view")
    novo = "() => window.INV_T ? window.INV_T.openRoomNew() : document.querySelector('[data-act=\"room-new\"]').click()"
    await pg.evaluate(novo)
    await pg.wait_for_selector("#rn-name")
    await pg.click("dialog.modal .dlg-h [data-x]")
    await pg.wait_for_selector("#rn-name", state="detached", timeout=4000)
    r.eq(await pg.locator("dialog.sair").count(), 0, "o Novo cômodo vazio fecha sem perguntar")
    await pg.evaluate(novo)
    await pg.wait_for_selector("#rn-name")
    await pg.fill("#rn-name", "Varanda Exemplo")
    await pg.click("dialog.modal [data-outro]")
    await pg.wait_for_function("() => document.querySelector('#rn-name').value === ''")
    await pg.click("dialog.modal .dlg-h [data-x]")
    await pg.wait_for_selector("#rn-name", state="detached", timeout=4000)
    r.eq(await pg.locator("dialog.sair").count(), 0, "depois do Adicionar e abrir outro, a janela limpa fecha sem perguntar")
    await pg.evaluate(novo)
    await pg.wait_for_selector("#rn-name")
    await pg.fill("#rn-name", "Sótão Exemplo")
    await pg.click("dialog.modal .dlg-h [data-x]")
    r.eq(await pergunta(pg), "Salvar as mudanças?", "o X do Novo cômodo com o nome escrito: a pergunta")
    await pg.click('dialog.sair [data-r="salvar"]')
    await pg.wait_for_selector("#rn-name", state="detached", timeout=6000)
    nomes = [x["name"] for x in r.data()["rooms"]]
    r.eq([n in nomes for n in ("Varanda Exemplo", "Sótão Exemplo")], [True, True], "Salvar cria o cômodo")
    await b.close()


main("e2e_salvar_pergunta", body)
