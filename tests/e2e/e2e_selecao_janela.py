"""As caixas de seleção dentro de uma janela (1.38.4): a janela do app é modal (fica por cima de tudo e o resto não recebe
o toque), então a folha das opções (selectsheet.js) também abre como janela modal, por cima dela. No Editar item, o
Cômodo e a Categoria mudam pelo toque, no celular, e pelo clique, no computador; o Voltar do celular fecha só a folha;
na Duração de um consumível, a Unidade também muda. 1.216.0: o Cômodo do Mover é botões, como o do Editar."""
from e2e_lib import OVERFLOW, main

# o que está no ponto do meio da primeira opção não marcada: a folha (e não a janela de baixo)
EM_CIMA = """() => { const o = document.querySelector('.ss-wrap.in .ss-opt:not(.on)'); if (!o) return 'sem folha';
  const b = o.getBoundingClientRect(), hit = document.elementFromPoint(b.x + b.width / 2, b.y + b.height / 2);
  return hit && hit.closest('.ss-wrap') ? 'folha' : (hit ? hit.tagName + '.' + hit.className : 'nada'); }"""


async def tap(pg, sel):
    loc = pg.locator(sel).first
    await loc.scroll_into_view_if_needed()
    bx = await loc.bounding_box()
    await pg.touchscreen.tap(bx["x"] + bx["width"] / 2, bx["y"] + bx["height"] / 2)
    await pg.wait_for_timeout(450)


async def body(r, p):
    r.start()
    r.api("PUT", "api/settings", {"consumiveis": True})
    area = r.api("POST", "api/rooms", {"kind": "consumiveis"})["room"]["id"]
    det = r.api("POST", "api/items", {"room": area, "name": "Detergente Exemplo", "dur": 45})["item"]["id"]
    b = await r.browser(p)
    for scheme in ("dark", "light"):
        ctx, pg = await r.page(b, "cel", scheme, accent="coral")
        await r.open(pg, "#/i/qua-001", "dialog.sheet h1")
        await pg.click('dialog.sheet [data-act="item-edit"]')
        # 1.97.0: no Editar item, o Cômodo e a Categoria são botões na tela (sem a folha); quem guarda o valor é a caixa de
        # seleção, fora da vista
        await pg.wait_for_selector("#f-room-g .pk")
        r.eq(await pg.locator(".ss-wrap").count(), 0, f"{scheme}: o Cômodo e a Categoria direto na tela, sem folha")
        r.check(await pg.locator("#f-room-g .pk.on").count() == 1 and (await pg.locator("#f-room-g .pk.on").inner_text()).strip() == "Quarto", f"{scheme}: o cômodo do item vem marcado")
        r.check(await pg.evaluate("[...document.querySelectorAll('#f-room, #f-cat')].every((s) => s.getBoundingClientRect().width <= 1 && getComputedStyle(s).pointerEvents === 'none')"), f"{scheme}: as caixas de seleção fora da vista")
        cols = await pg.evaluate("[...document.querySelectorAll('#f-room-g .pk')].slice(0, 2).map((b) => { const r = b.getBoundingClientRect(); return [Math.round(r.top), Math.round(r.width), Math.round(r.height)]; })")
        r.check(cols[0][0] == cols[1][0] and abs(cols[0][1] - cols[1][1]) <= 1 and cols[0][2] >= 50, f"{scheme}: dois por linha, do mesmo tamanho, com 50 px ({cols})")
        if scheme == "dark":
            await r.shot(pg, "editar-comodo")
        await pg.locator("#f-room-g .pk", has_text="Cozinha").click()
        await pg.wait_for_timeout(300)
        r.eq(await pg.input_value("#f-room"), "cozinha", f"{scheme}: o Cômodo muda")
        r.eq([t.strip() for t in await pg.locator("#f-room-g .pk.on").all_inner_texts()], ["Cozinha"], f"{scheme}: e só ele fica marcado")
        await pg.locator("#f-cat-g .pk", has_text="Eletrônicos").click()
        await pg.wait_for_timeout(300)
        r.eq(await pg.input_value("#f-cat"), "eletronicos", f"{scheme}: a Categoria muda")
        r.eq(await pg.get_attribute("#f-cat-g .pk.on", "aria-pressed"), "true", f"{scheme}: marcada para quem ouve a tela")
        # 1.206.0 (o dono: "em alguns apps mesmo com cores, o botão fica sempre na cor do tema"): a categoria marcada no fundo e
        # na borda da cor dela (o data-accent dela no botão). 1.209.0 (o dono: "essa cor deve refletir nos botões dos comodos em
        # todos os apps"): o cômodo marcado também, na borda da cor dele (o data-accent do cômodo), como a categoria
        cor = await pg.evaluate("""(scheme) => { const k = document.querySelector('#f-cat-g .pk.on'), c = getComputedStyle(k), a = k.dataset.accent;
          const p = document.createElement('i'); p.dataset.accent = a; p.style.color = 'var(--a-edge)'; document.body.append(p); const borda = getComputedStyle(p).color;
          p.style.color = 'var(--a)'; const cheia = getComputedStyle(p).color; p.remove();
          const q = document.createElement('i'); q.style.color = 'var(--a-edge)'; k.closest('.form').append(q); const tema = getComputedStyle(q).color;
          q.style.color = 'var(--tag-edge)'; const marca = getComputedStyle(q).color; q.remove();
          return [a, c.borderTopColor === borda, c.borderTopColor !== tema || a === (document.documentElement.dataset.accent || 'ouro'),
                  (() => { const m = document.querySelector('#f-room-g .pk.on'), am = m.dataset.accent; if (!am) return false;
                    const t = document.createElement('i'); t.dataset.accent = am; t.style.color = 'var(--a-edge)'; document.body.append(t); const bm = getComputedStyle(t).color; t.remove();
                    return getComputedStyle(m).borderTopColor === bm; })(), !!k.querySelector('.dot, .cat-dot, [class*=dot]'), cheia]; }""", scheme)
        r.check(cor[0] and cor[1] and cor[2] and cor[3], f"{scheme}: a categoria marcada na cor dela e o cômodo na dele ({cor})")
        r.check(await pg.evaluate(OVERFLOW), f"{scheme}: sem rolagem para o lado")
        await ctx.close()
    # o Editar item gravado com o cômodo e a categoria novos (no claro, a cama ficou como estava)
    ctx, pg = await r.page(b, "cel", "dark")
    await r.open(pg, "#/i/qua-001", "dialog.sheet h1")
    await pg.click('dialog.sheet [data-act="item-edit"]')
    await pg.wait_for_selector("#f-room")
    await pg.locator("#f-cat-g .pk", has_text="Eletrônicos").click()
    await pg.wait_for_timeout(300)
    await pg.click('[data-ed="save"]')
    await pg.wait_for_selector("#f-room", state="detached", timeout=6000)
    r.eq(next(i for i in r.data()["items"] if i["id"] == "qua-001")["cat"], "eletronicos", "Salvar alterações grava a categoria escolhida")
    # Mover: o cômodo de destino em botões, com o de agora marcado, sem a folha
    await pg.wait_for_selector('dialog.sheet [data-act="item-move"]')
    await pg.click('dialog.sheet [data-act="item-move"]')
    await pg.wait_for_selector("#mv-room-g .pk")
    r.eq([t.strip() for t in await pg.locator("#mv-room-g .pk.on").all_inner_texts()], ["Quarto"], "Mover: o cômodo de agora vem marcado")
    await pg.locator("#mv-room-g .pk", has_text="Escritório").click()
    r.eq([await pg.input_value("#mv-room"), [t.strip() for t in await pg.locator("#mv-room-g .pk.on").all_inner_texts()], await pg.locator(".ss-wrap").count()], ["escritorio", ["Escritório"], 0],
         "Mover: um toque muda o cômodo, e só ele fica marcado")
    # a Unidade da duração de um consumível: a folha abre por cima da janela
    await r.open(pg, "#/consumiveis", f'[data-act="linha-dur"][data-id="{det}"]')
    await pg.locator(f'[data-act="linha-dur"][data-id="{det}"]').locator("visible=true").first.click()
    await pg.wait_for_selector("#ld-un")
    await pg.wait_for_timeout(500)  # a janela termina de subir
    await tap(pg, "#ld-un")
    r.eq(await pg.evaluate(EM_CIMA), "folha", "Duração: a folha fica por cima")
    await pg.locator(".ss-wrap.in .ss-opt", has_text="semanas").click()
    await pg.wait_for_timeout(400)
    r.eq(await pg.input_value("#ld-un"), "7", "Duração: a unidade muda")
    # o Voltar do celular fecha só a folha; a janela continua aberta, com o que mudou
    await tap(pg, "#ld-un")
    await pg.go_back()
    await pg.wait_for_timeout(500)
    r.check(await pg.locator(".ss-wrap").count() == 0 and await pg.locator("#ld-un").is_visible(), "o Voltar fecha só a folha")
    r.eq(await pg.input_value("#ld-un"), "7", "e nada se perde")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    await ctx.close()
    # no computador, pelo clique; o Esc fecha só a folha
    ctx, pg = await r.page(b, "pc", "light")
    await r.open(pg, "#/consumiveis", f'[data-act="linha-dur"][data-id="{det}"]')
    await pg.locator(f'[data-act="linha-dur"][data-id="{det}"]').locator("visible=true").first.click()
    await pg.wait_for_selector("#ld-un")
    await pg.wait_for_timeout(400)
    await pg.click("#ld-un", force=True)
    await pg.wait_for_timeout(400)
    r.eq(await pg.evaluate(EM_CIMA), "folha", "computador: a folha fica por cima")
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(400)
    r.check(await pg.locator(".ss-wrap").count() == 0 and await pg.locator("#ld-un").is_visible(), "computador: o Esc fecha só a folha")
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(400)
    await r.open(pg, "#/i/sal-001", "dialog.sheet h1")
    await pg.click('dialog.sheet [data-act="item-edit"]')
    await pg.wait_for_selector("#f-cat-g .pk")
    await pg.locator("#f-cat-g .pk", has_text="Decoração").first.click()
    await pg.wait_for_timeout(300)
    r.eq(await pg.input_value("#f-cat"), "decoracao", "computador: a Categoria muda pelo clique")
    await ctx.close()
    await b.close()


main("selecao_janela", body)
