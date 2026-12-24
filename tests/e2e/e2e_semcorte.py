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
# 1.217.1 (o dono: "botões devem ocupar a largura inteira da tela."): numa grade de escolhas, a última sozinha numa linha vai até a borda;
# a dos botões de ação, não. E a fileira de três nomes, de 120 a 420 px: com o ícone à vista, a letra nunca fica com menos de 12 px
GRADE = """(cls) => { const d = document.createElement('div'); d.className = 'seg';
  d.style.cssText = 'display:grid;grid-template-columns:repeat(2,1fr);gap:8px;width:280px;margin:10px;padding:0;border:0';
  d.innerHTML = ['Uma', 'Duas', 'Três', 'Quatro', 'Cinco'].map(n => `<button type="button" class="${cls}">${n}</button>`).join('');
  document.body.prepend(d); window.semCorte.conferir(document);
  const l = [...d.children].map(b => Math.round(b.getBoundingClientRect().width)); d.remove(); return l; }"""
LETRAS = """() => { const ruins = [], d = document.createElement('div'); d.className = 'seg'; document.body.prepend(d);
  for (let w = 120; w <= 420; w += 10) {
    d.style.cssText = `display:flex;flex-wrap:nowrap;gap:6px;width:${w}px;margin:10px`;
    d.innerHTML = ['Lançamentos', 'Recebimento', 'Categorias'].map(t => `<button type="button" style="flex:1 1 0;min-width:0;white-space:nowrap;overflow:hidden;` +
      `font-size:14px;padding:0 6px;display:flex;align-items:center;gap:5px"><svg width="17" height="17" style="flex:none"></svg>${t}</button>`).join('');
    window.semCorte.conferir(document);
    for (const b of d.children) { const l = parseFloat(getComputedStyle(b).fontSize), ic = b.firstElementChild.getClientRects().length > 0;
      if (l < 11.15 || (ic && l < 11.99) || b.scrollWidth > b.clientWidth + 1) ruins.push([w, b.textContent, l, ic]); } }
  d.remove(); return ruins; }"""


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
    larguras = await pg.evaluate(GRADE, "escolha")
    r.eq([larguras[4], len(set(larguras[:4]))], [280, 1], f"a última escolha sozinha vai até a borda ({larguras})")
    larguras = await pg.evaluate(GRADE, "btn")
    r.eq(larguras[4], larguras[0], f"os botões de ação ficam do mesmo tamanho ({larguras})")
    r.eq(await pg.evaluate(LETRAS), [], "com o ícone à vista, a letra nunca fica com menos de 12 px")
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
