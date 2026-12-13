"""1.164.0 (o dono, com os prints do Lançamentos e do Recebimento cortados no celular: "os textos nunca devem cortar nos
botões, em todos os apps, coloca no padrão"): o semcorte.js (o mesmo arquivo dos outros apps) confere os botões quando a
tela muda. Uma fileira de botões que não cabe (a letra maior do celular) leva o nome para a linha de baixo, diminui a
letra e, só então (1.179.0, o dono: "Botões devem ter ícone"), perde o ícone: nenhum botão corta o texto. Com a letra normal, nada muda. E as janelas sem a linha dobrada
no alto (o dono: "E essas linhas duplicadas no topo da tela?"). A casa de teste."""
from e2e_lib import main

SEL = ".seg > button, .btn, .chip, .pk"
CORTADOS = """(sel) => [...document.querySelectorAll(sel)].filter(b => b.offsetParent && b.textContent.trim()
  && window.semCorte.corta(b)).map(b => b.textContent.replace(/\\s+/g, ' ').trim())"""
# uma fileira de escolhas com a letra grande, posta na tela como o app põe (o semcorte.js vê pela mudança na tela)
FILEIRA = """() => { const d = document.createElement('div'); d.className = 'seg'; d.id = 'sc-teste';
  d.style.cssText = 'display:flex;gap:6px;width:280px;margin:10px';
  d.innerHTML = ['Lançamentos', 'Recebimento', 'Categorias'].map(t => `<button type="button" style="flex:1 1 0;min-width:0;white-space:nowrap;overflow:hidden;font-size:24px;padding:0 6px;display:flex;align-items:center;gap:5px"><svg width="18" height="18"></svg>${t}</button>`).join('');
  document.querySelector('#view').prepend(d); }"""
QUADROS = "() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(r))))"


async def body(r, p):
    r.start(search=False)
    r.api("PUT", "api/settings", {"bens": True, "consumiveis": True})
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "light", user="Ana")
    for hash_ in ("#/", "#/busca", "#/consumiveis", "#/config/aparencia"):
        await r.open(pg, hash_)
        await pg.wait_for_timeout(250)
        r.eq(await pg.evaluate(CORTADOS, SEL), [], f"{hash_}: nenhum botão corta o texto")
    await r.open(pg, "#/")
    await pg.evaluate(FILEIRA)
    await pg.evaluate(QUADROS)
    r.eq(await pg.evaluate(CORTADOS, "#sc-teste > button"), [], "a fileira grande: nenhum botão corta")
    r.eq(await pg.evaluate("() => [...document.querySelectorAll('#sc-teste > button')].every(b => b.classList.contains('sc-sem-ic'))"), True,
         "a fileira toda sem o ícone")
    await r.shot(pg, "fileira")
    # a janela: 1.174.1 (o dono, com as duas linhas no alto: "gostei da ideia 1, pode seguir"): o Abrir tudo no cabeçalho, logo
    # antes do X, e nenhuma linha fina embaixo dele
    await r.open(pg, "#/")
    await pg.evaluate("() => document.querySelector('.tab-add').click()")
    await pg.locator("[data-go=\"item\"]").click()
    await pg.wait_for_selector(".dlg-h > .dobrar-tudo.dt-cab", state="visible")
    onde = await pg.evaluate("() => { const b = document.querySelector('.dlg-h > .dobrar-tudo.dt-cab'); return [!!b.nextElementSibling && b.nextElementSibling.getAttribute('aria-label') === 'Fechar', document.querySelectorAll('dialog[open] .dt-janela').length]; }")
    r.eq(onde, [True, 0], "o Abrir tudo no cabeçalho, antes do X, sem a linha fina")
    await r.shot(pg, "janela-alto")
    await ctx.close()
    await b.close()


main("semcorte", body)
