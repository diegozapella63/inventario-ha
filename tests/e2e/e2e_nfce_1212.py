"""1.212.0: na Nota fiscal, o Quando repor ao lado de cada consumível (vai para o servidor como a duração), o que casa
com o Nunca controlar vem desmarcado e com o selo, e a lista do Nunca controlar em Configurações › Opções › Nota fiscal
(o campo e o Adicionar, o Enter, o X). A nota lida é trocada por dentro (o window.F): loja, itens e valores inventados."""
import os
import tempfile

from e2e_lib import INV_FAKE, main

NOTA = {"emitente": "Mercado Exemplo", "data": "18/12/2026", "cnpj": "", "total": 40, "itens": [
    {"nome": "Café Exemplo", "qtd": 1, "un": "UN", "preco_total": 24.5, "destino": "consumivel", "ean": "7891000100103", "foto": True},
    {"nome": "Alface Crespa", "qtd": 1, "un": "UN", "preco_total": 3.5, "destino": "consumivel", "ignorado": "alface"},
    {"nome": "Panela Exemplo", "qtd": 1, "un": "UN", "preco_total": 12, "destino": "item"}]}


async def body(r, p):
    r.start(search=False)
    r.app.request("PUT", "api/settings", {"consumiveis": True})
    b = await r.browser(p)
    arq = os.path.join(tempfile.mkdtemp(), "nota.xml")
    with open(arq, "w", encoding="utf-8") as f:
        f.write("<nfeProc>exemplo</nfeProc>")
    for size in ("cel", "estreito", "pc"):
        ctx, pg = await r.page(b, size, "dark", sem_csp=True)
        await r.por_dentro(pg, "#/", "#view")
        r.check(await pg.evaluate(INV_FAKE), f"[{size}] a API trocada por dentro")
        await pg.evaluate("""(nota) => { window.F('POST', '^api/nfce/ler$', { nota });
          window.F('GET', '^api/nfce/estado$', { chrome: { disponivel: false }, gerencia: { ligado: false }, pendentes: [], ia_on: false });
          window.SALVOU = null; window.F('POST', '^api/nfce/salvar$', (b) => { window.SALVOU = b; return { ok: true, items: [] }; }); }""", NOTA)
        await pg.evaluate("() => window.INV_T.openCupomFiscal()")
        await pg.wait_for_selector("dialog[open] #nfce-arq", state="attached")
        await pg.set_input_files("dialog[open] #nfce-arq", arq)
        await pg.wait_for_selector("dialog[open] .nfce-li")
        await pg.wait_for_timeout(300)
        dlg = pg.locator("dialog[open]")
        li = dlg.locator(".nfce-li")
        # o Nunca controlar: desmarcado e com o selo; os outros marcados
        # 1.214.0: a alface vai para o fim, no grupo Ignorados (fechado), com o Ignorar marcado
        r.eq([await li.nth(i).evaluate("(e) => e.classList.contains('off')") for i in range(3)], [False, False, True], f"[{size}] a alface desmarcada")
        r.eq(await li.nth(2).evaluate("(e) => !!e.closest('.nfce-ign-grupo') && e.querySelector('.nfce-dest.on').dataset.d"), "ignorar", f"[{size}] a alface nos Ignorados")
        # o Quando repor: só nos consumíveis, na altura dos campos, dentro da tela
        r.eq([await li.nth(i).locator(".nfce-dur").count() for i in range(3)], [1, 0, 0], f"[{size}] o Quando repor só nos consumíveis (o ignorado sem ele)")
        cx = await pg.evaluate("""() => [...document.querySelectorAll('dialog[open] .nfce-dur')].map((s) => { const b = s.getBoundingClientRect(), d = s.closest('dialog').getBoundingClientRect(); return [Math.round(b.height), b.right <= d.right + 1 && b.left >= d.left - 1]; })""")
        r.eq(cx, [[50, True]], f"[{size}] o Quando repor com 50 px, dentro da janela")
        # 1.215.0: a caixa de seleção virou o botão que abre as escolhas embaixo da linha, com o Outro no fim
        bt = li.nth(0).locator(".nfce-dur")
        r.eq([(await bt.inner_text()).strip(), await bt.get_attribute("aria-expanded"), await li.nth(0).locator(".nfce-dur-ops").count()], ["Quando repor", "false", 0], f"[{size}] fechado, só o botão")
        await bt.click()
        ops = li.nth(0).locator(".nfce-dur-ops .chip")
        r.eq([t.strip().replace("\n", " ") for t in await ops.all_inner_texts()],
             ["Sem duração", "1 semana", "15 dias", "1 mês", "3 meses", "6 meses", "1 ano", "Outro"], f"[{size}] as opções")
        pontas = await pg.evaluate("""() => { const g = document.querySelector('dialog[open] .nfce-dur-ops .chips').getBoundingClientRect(), b = [...document.querySelectorAll('dialog[open] .nfce-dur-ops .chip')].map((x) => x.getBoundingClientRect());
          return [new Set(b.map((x) => Math.round(x.width))).size, Math.round(g.right - Math.max(...b.map((x) => x.right))), Math.min(...b.map((x) => x.height)) >= 44]; }""")
        r.eq(pontas, [1, 0, True], f"[{size}] os botões do mesmo tamanho, até o fim da linha")
        # a casa de teste não tem a foto do Café na base local (o servidor responde 404): a imagem some, sem ficar quebrada
        await pg.wait_for_function("() => !document.querySelector('dialog[open] img.nfce-foto')", timeout=4000)
        r.eq(await li.nth(0).locator("img.nfce-foto").count(), 0, f"[{size}] a foto que não baixou some")
        r.eq(await li.nth(1).locator("img.nfce-foto").count(), 0, f"[{size}] sem foto, sem a imagem")
        # o Outro: o número e a unidade; fora da faixa, a tela diz qual é e nada segue
        await ops.last.click()
        await pg.fill("dialog[open] [data-nfce-durn]", "20")
        await li.nth(0).locator('[data-nfce="dur-un"][data-d="365"]').click()
        await dlg.locator('[data-nfce="salvar"]').click()
        await pg.wait_for_timeout(300)
        r.eq([(await li.nth(0).locator(".nfce-dur-ops .err").inner_text()).strip(), await pg.evaluate("() => window.SALVOU")], ["De 1 dia a 10 anos.", None], f"[{size}] 20 anos: diz a faixa e não salva")
        await li.nth(0).locator('[data-nfce="dur-un"][data-d="7"]').click()
        await pg.fill("dialog[open] [data-nfce-durn]", "6")
        r.eq((await li.nth(0).locator(".nfce-dur").inner_text()).strip(), "Em 6 semanas", f"[{size}] o botão diz o escolhido, e não «Outro»")
        await r.shot(pg, f"nfce-1212-outro-{size}")
        await li.nth(0).locator('[data-nfce="dur-pronta"][data-d="30"]').click()
        r.eq([(await li.nth(0).locator(".nfce-dur").inner_text()).strip(), await li.nth(0).locator(".nfce-dur-ops").count()], ["Em 1 mês", 0], f"[{size}] uma das prontas fecha as escolhas")
        await r.shot(pg, f"nfce-1212-{size}")
        await dlg.locator('[data-nfce="salvar"]').click()
        await pg.wait_for_function("() => window.SALVOU", timeout=6000)
        enviados = await pg.evaluate("() => window.SALVOU.itens.map((i) => [i.nome, i.dur || 0])")
        r.eq(enviados, [["Café Exemplo", 30], ["Panela Exemplo", 0]], f"[{size}] o Quando repor vai junto; a alface não vai")
        await ctx.close()
    # Configurações › Opções › Nota fiscal: o Nunca controlar
    for size in ("cel", "pc"):
        ctx, pg = await r.page(b, size, "light")
        await r.open(pg, "#/config/opcoes", "#p-nfce")
        r.check("Nada na lista." in await pg.inner_text("#p-nfce"), f"[{size}] a lista vazia diz que está vazia")
        await pg.fill("#nfce-ign-in", "alface")
        await pg.press("#nfce-ign-in", "Enter")
        await pg.wait_for_selector("#p-nfce .nfce-ign-l li")
        await pg.fill("#nfce-ign-in", "0705.19")
        await pg.click('#p-nfce [data-act="nfce-ign-add"]')
        await pg.wait_for_function("() => document.querySelectorAll('#p-nfce .nfce-ign-l li').length === 2")
        r.eq([" ".join(t.split()) for t in await pg.locator("#p-nfce .nfce-ign-t").all_inner_texts()], ["alface", "070519 NCM"], f"[{size}] o nome, e o NCM com a marca dele ao lado")
        alt = await pg.evaluate("""() => [document.querySelector('#nfce-ign-in'), document.querySelector('[data-act="nfce-ign-add"]'), document.querySelector('#p-nfce .nfce-ign-l li')].map((e) => Math.round(e.getBoundingClientRect().height))""")
        r.eq(alt, [50, 50, 50], f"[{size}] o campo, o Adicionar e cada linha com 50 px")
        r.check(await pg.evaluate("() => document.documentElement.scrollWidth <= innerWidth"), f"[{size}] nada passa da largura")
        await r.shot(pg, f"nfce-1212-opcoes-{size}")
        await pg.click('#p-nfce [data-act="nfce-ign-x"][data-v="0"]')
        await pg.wait_for_function("() => document.querySelectorAll('#p-nfce .nfce-ign-l li').length === 1")
        r.eq(r.api("GET", "api/data")["settings"]["nfce_ignorar"], ["070519"], f"[{size}] o X tira e grava")
        r.api("PUT", "api/settings", {"nfce_ignorar": []})
        await ctx.close()
    await b.close()


main("nfce_1212", body)
