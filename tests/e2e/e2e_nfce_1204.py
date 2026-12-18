"""1.204.0 (o dono, com o print da Nota fiscal: "a tela deve ter o recurso padrão de abrir e fechar, e o comodo deixa no
modelo padrão de selecionar os comodos e os comodos em vários botões igual o resto do app"): na revisão da Nota fiscal
(NF-e / NFC-e), o Cômodo para os itens da casa em botões (o pick-grid do Catalogar, 50 px, dentro da tela) e ele e os
Itens da nota fecham pelo título, com o Abrir tudo e o Fechar tudo no alto da janela; o Cômodo escolhido é o que vai
para o servidor. A nota lida é trocada por dentro (o window.F): loja, itens e valores inventados."""
import os
import tempfile

from e2e_lib import INV_FAKE, main

NOTA = {"emitente": "Mercado Exemplo", "data": "01/12/2026", "cnpj": "", "total": 31.5, "itens": [
    {"nome": "Sabão Exemplo", "qtd": 1, "un": "UN", "preco_total": 9.5, "destino": "consumivel"},
    {"nome": "Panela Exemplo", "qtd": 1, "un": "UN", "preco_total": 22, "destino": "item"}]}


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
          window.SALVOU = null; window.F('POST', '^api/nfce/salvar$', (b) => { window.SALVOU = b; return { ok: true, criados: 2 }; }); }""", NOTA)
        await pg.evaluate("() => window.INV_T.openCupomFiscal()")
        await pg.wait_for_selector("dialog[open] #nfce-arq", state="attached")
        # 1.205.0 (o dono: "pode aumentar a largura da tela"): a janela larga das de adicionar, no começo e na revisão
        async def largura(passo):
            w = await pg.evaluate("""() => { const d = document.querySelector('dialog[open]').getBoundingClientRect();
              const lado = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--side-w')) || 0;
              return [Math.round(d.width), innerWidth, innerWidth >= 1000 ? Math.round(Math.min(1280, innerWidth - lado - 48)) : innerWidth < 700 ? innerWidth : null]; }""")
            if w[2] is not None:
                r.check(abs(w[0] - w[2]) <= 1, f"[{size}] {passo}: a janela com {w[2]} px ({w[0]} de {w[1]})")
            else:
                r.check(w[0] > 660, f"[{size}] {passo}: a janela mais larga que a simples ({w[0]} de {w[1]})")
        await largura("o começo")
        await pg.set_input_files("dialog[open] #nfce-arq", arq)
        await pg.wait_for_selector("dialog[open] .nfce-comodo .pick-grid .pk")
        await pg.wait_for_timeout(300)
        dlg = pg.locator("dialog[open]")
        await largura("a revisão")
        # o Cômodo em botões: um por cômodo, o primeiro marcado, 50 px, dentro da tela; sem a caixa de seleção
        nomes = [t.strip() for t in await dlg.locator(".nfce-comodo .pk").all_inner_texts()]
        r.check(len(nomes) >= 2, f"[{size}] um botão por cômodo ({nomes})")
        r.eq(await dlg.locator("#nfce-room, .nfce-comodo select").count(), 0, f"[{size}] sem a caixa de seleção")
        r.eq(await dlg.locator(".nfce-comodo .pk.on").count(), 1, f"[{size}] um marcado")
        ruins = await pg.evaluate("""() => [...document.querySelectorAll('dialog[open] .nfce-comodo .pk')].map((k) => k.getBoundingClientRect())
          .filter((x) => Math.round(x.height) !== 50 || x.right > innerWidth + 1 || x.left < -1).length""")
        r.eq(ruins, 0, f"[{size}] os botões com 50 px, dentro da tela")
        # tocar num outro: marca só ele
        await dlg.locator(".nfce-comodo .pk").nth(1).click()
        await pg.wait_for_timeout(200)
        r.eq([t.strip() for t in await dlg.locator(".nfce-comodo .pk.on").all_inner_texts()], [nomes[1]], f"[{size}] o tocado fica marcado")
        # o Cômodo e os Itens da nota fecham pelo título; o Abrir tudo e o Fechar tudo no alto
        r.eq(await dlg.locator(".field.dobravel > .lbl[aria-expanded]").count(), 2, f"[{size}] o Cômodo e os Itens da nota fecham")
        topo = dlg.locator(".dlg-h .dobrar-tudo")
        await topo.wait_for(state="visible")
        await topo.click()
        await pg.wait_for_timeout(250)
        r.eq(await dlg.locator(".field.dobravel.shut").count(), 2, f"[{size}] o Fechar tudo fecha os dois")
        r.check(await dlg.locator(".nfce-lista").is_hidden() and await dlg.locator(".nfce-comodo .pick-grid").is_hidden(), f"[{size}] fechados, só os títulos")
        await topo.click()
        await pg.wait_for_timeout(250)
        r.eq(await dlg.locator(".field.dobravel.shut").count(), 0, f"[{size}] o Abrir tudo abre os dois")
        await dlg.locator(".nfce-itens > .lbl").click()
        await pg.wait_for_timeout(200)
        r.check(await dlg.locator(".nfce-lista").is_hidden(), f"[{size}] o título dos Itens da nota fecha só ele")
        await dlg.locator(".nfce-itens > .lbl").click()
        await pg.wait_for_timeout(200)
        if size in ("cel", "pc"):
            await r.shot(pg, f"nfce-1204-{size}")
        # salvar: o cômodo tocado vai para o servidor
        await dlg.locator('[data-nfce="salvar"]').click()
        await pg.wait_for_function("() => !!window.SALVOU", timeout=8000)
        sala = await pg.evaluate("(n) => (window.INV_T.D.rooms.find((x) => x.name === n) || {}).id", nomes[1])
        r.eq((await pg.evaluate("() => window.SALVOU"))["room"], sala, f"[{size}] o cômodo escolhido vai para o servidor")
        # 1.205.0 (o dono: "essa opção de marcar não é nosso padrão, o das telas de config é nosso padrão"; "as categorias (e
        # acho que até os bancos tem cores) porque não usar elas aqui"): o Lançar gasto no GerencIA com a chave das
        # Configurações, e o banco e a categoria com a cor do GerencIA (bancos e categorias inventados)
        if size in ("cel", "pc"):
            await pg.keyboard.press("Escape")
            await pg.wait_for_function("() => !document.querySelector('dialog[open]')", timeout=8000)
            await pg.evaluate("""() => window.F('GET', '^api/nfce/estado$', { chrome: { disponivel: false }, pendentes: [], ia_on: false, gerencia: { ligado: true,
              contas: [{ id: 'k-azul', nome: 'Banco Azul · Ana', banco: 'Banco Azul', cartao: false, debito: true, cor: '#62B5FF' },
                       { id: 'k-cart', nome: 'Carteira', banco: '', cartao: false, debito: true, cor: 'azul; x' }],
              categorias: [{ id: 'c-feira', nome: 'Feira', cor: '#8BD45F' }, { id: 'c-casa', nome: 'Casa' }] } })""")
            await pg.evaluate("() => window.INV_T.openCupomFiscal()")
            await pg.wait_for_selector("dialog[open] #nfce-arq", state="attached")
            await pg.set_input_files("dialog[open] #nfce-arq", arq)
            await pg.locator('dialog[open] [data-nfce="ir-fin"]').click()  # com o GerencIA ligado, o Prosseguir leva ao lançamento
            await pg.wait_for_selector("dialog[open] .nfce-ger-h")
            r.eq(await dlg.locator(".nfce-ger-h .switch #nfce-ger-on[role=switch]").count(), 1, f"[{size}] o Lançar gasto no GerencIA com a chave")
            r.eq(await dlg.locator(".nfce-ger-h .nfce-chk").count(), 0, f"[{size}] sem a caixa de marcar")
            if not await dlg.locator("#nfce-ger-on").is_checked():
                await dlg.locator(".nfce-ger-t").click()
            await pg.wait_for_selector("dialog[open] .nfce-ger-body .pk[data-nfce=ger-cat]")
            cores = await pg.evaluate("""() => ['ger-conta', 'ger-cat'].map((a) => [...document.querySelectorAll(`dialog[open] .pk[data-nfce=${a}]`)]
              .map((k) => [k.textContent.trim(), k.querySelector('.dot') ? getComputedStyle(k.querySelector('.dot')).backgroundColor : '', !!k.querySelector('svg')]))""")
            r.eq(cores, [[["Banco Azul · Ana", "rgb(98, 181, 255)", False], ["Carteira", "", True]], [["Feira", "rgb(139, 212, 95)", False], ["Casa", "", True]]],
                 f"[{size}] o pontinho na cor do banco e da categoria; sem cor (ou uma que não é cor), o ícone")
            await dlg.locator(".pk[data-nfce=ger-cat]", has_text="Feira").click()
            await pg.wait_for_timeout(200)
            marcado = await pg.evaluate("""() => { const k = document.querySelector('dialog[open] .pk[data-nfce=ger-cat].on'), c = getComputedStyle(k);
              return [k.textContent.trim(), c.borderTopColor, c.backgroundColor !== getComputedStyle(document.querySelector('dialog[open] .pk[data-nfce=ger-cat]:not(.on)')).backgroundColor]; }""")
            r.eq(marcado, ["Feira", "rgb(139, 212, 95)", True], f"[{size}] marcada, a borda e o fundo na cor dela")
            await r.shot(pg, f"nfce-1205-cores-{size}")
            await dlg.locator(".nfce-ger-t").click()
            await pg.wait_for_function("() => !document.querySelector('dialog[open] .nfce-ger-body')", timeout=5000)
            r.check(not await dlg.locator("#nfce-ger-on").is_checked(), f"[{size}] a chave desliga o lançamento")
        r.check(not [l for l in r.logs if "pageerror" in l], f"[{size}] sem erros na página")
        await ctx.close()
    await b.close()


main("nfce_1204", body)
