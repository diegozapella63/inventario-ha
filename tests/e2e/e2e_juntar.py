"""1.224.0 (IN-R45): o Juntar do Selecionar. O botão só com 2 a 6 do mesmo tipo marcados, nas cinco telas; a janela com «Qual fica?»
(o mais completo já marcado), a Quantidade (1.225.0: Somar ou É o mesmo item) e o que vem dos outros; juntar, o Desfazer, os Apagados e o Trazer de volta; e o que ficou responde
pelos outros: na busca, no endereço de antes, na ficha e na Nota fiscal. 390, 320, 1000 e 1280 px, claro e escuro. Casa inventada."""
import asyncio
import base64
import os
import tempfile

from e2e_lib import CONTRASTE, OVERFLOW, SIZES, helpers, main
from e2e_nfce_1216 import LINHAS as LINHAS_NOTA, ler, xml

SIZES.update(c390=(390, 844, True), t1000=(1000, 800, False))
EAN = "7891000200308"
BOTOES = "() => [...document.querySelectorAll('.selbar .btn')].map((b) => b.textContent.trim())"
# a barra: [a linha, a coluna, a largura, a altura] de cada botão, e o texto cortado
BARRA = """() => { const bs = [...document.querySelectorAll('.selbar .btn')].map((b) => [b, b.getBoundingClientRect()]), y0 = Math.min(...bs.map((x) => x[1].top));
  return bs.map(([b, r]) => ({ linha: Math.round((r.top - y0) / 58), larg: Math.round(r.width), alto: Math.round(r.height), cortado: b.scrollWidth > b.clientWidth + 1 })); }"""
JANELA = """() => { const d = document.querySelector('dialog[open]'); if (!d) return null;
  return { titulo: d.querySelector('h2').textContent.trim(), nomes: [...d.querySelectorAll('.jt .pk b')].map((e) => e.textContent), linhas: [...d.querySelectorAll('.jt .jt-t > span')].map((e) => e.textContent),
    qtd: [...d.querySelectorAll('.jq .pk.on')].map((b) => b.textContent.trim() + (b.getAttribute('aria-checked') === 'true' ? '' : ' (sem dizer)')), campos: [...d.querySelectorAll('.field > .lbl')].map((e) => e.textContent.trim()),
    marcados: [...d.querySelectorAll('.jt .pk')].filter((b) => b.classList.contains('on') && b.getAttribute('aria-checked') === 'true').map((b) => b.dataset.jt),
    vem: Object.fromEntries([...d.querySelectorAll('.jt-r li')].map((l) => [l.children[0].textContent, l.children[1].textContent.replace(/\\u00a0/g, ' ')])), dica: d.querySelector('.jt-r .help').textContent.trim() }; }"""
# dentro da janela, nada cortado nem para fora
FORA = """() => { const d = document.querySelector('dialog[open] .dlg'), L = d.getBoundingClientRect(), out = [];
  for (const e of d.querySelectorAll('.pick-grid .pk, .jt-t > *, .jt-r li > *, .help, .dlg-f .btn')) { const r = e.getBoundingClientRect(), p = e.closest('.pk, li, .dlg').getBoundingClientRect();
    if (r.left < L.left || r.right > L.right + 0.5 || r.right > p.right + 0.5) out.push(e.textContent.trim().slice(0, 30)); if (e.scrollWidth > e.clientWidth + 1 && e.matches('.pk, .btn')) out.push(['cortado', e.textContent.trim().slice(0, 30)]); }
  for (const b of d.querySelectorAll('.jt .pk')) if (b.getBoundingClientRect().height < 50) out.push('baixo'); return out; }"""
# a Quantidade: metade cada um, com 50 px, na mesma linha, cada nome numa linha só, a letra e o ícone de sempre; a janela estreita
METADE = """() => { const g = document.querySelector('dialog[open] .pick-grid.jq'), G = g.getBoundingClientRect(), R = document.createRange();
  const bs = [...g.children].map((b) => { const r = b.getBoundingClientRect(), s = getComputedStyle(b); R.selectNodeContents([...b.childNodes].find((n) => n.nodeType === 3));
    return { topo: Math.round(r.top - G.top), larg: Math.round(r.width * 2) / 2, alto: Math.round(r.height), linhas: R.getClientRects().length, letra: s.fontSize, texto: Math.round(R.getBoundingClientRect().width * 10) / 10, icone: b.querySelector('svg').getBoundingClientRect().width,
      dentro: [...R.getClientRects()].every((q) => q.left >= r.left + 6 && q.right <= r.right - 6), parte: /sc-/.test(b.className) }; });
  return { bs, metade: Math.abs(bs[0].larg - (G.width - 8) / 2) <= 1 && bs[0].larg === bs[1].larg, janela: Math.round(document.querySelector('dialog[open]').getBoundingClientRect().width) }; }"""


async def body(r, p):
    r.start(search=False)
    r.api("PUT", "api/settings", {"bens": True, "consumiveis": True, "garantia": True})
    for k in ("bens", "consumiveis"):
        r.api("POST", "api/rooms", {"kind": k})
    bens, cons = (next(x["id"] for x in r.data()["rooms"] if x.get("kind") == k) for k in ("bens", "consumiveis"))
    foto = base64.b64encode(helpers.fixture_photo()).decode()
    fs = [r.api("POST", "api/photos", {"full": foto, "thumb": foto})["file"] for _ in range(3)]

    def novo(**k):
        return r.api("POST", "api/items", k)["item"]
    a = novo(room="sala", name="Luminária de mesa", details="Preta, com braço articulado.", value=180, photos=fs[:1])["id"]
    b2 = novo(room="sala", name="Luminária preta da escrivaninha do escritório de casa", value=150, photos=fs[1:], flag="Trocar a lâmpada", warranty="2027-08-01")["id"]
    c = novo(room="cozinha", name="Luminária")["id"]
    s1 = novo(room=cons, name="Sabonete líquido de lavanda", dur=30, details="Para as mãos.")["id"]
    s2 = novo(room=cons, name="Sabonete liq 250ml", details=f"EAN {EAN}.")["id"]
    t1, t2 = (novo(room=bens, name=n)["id"] for n in ("Terreno do sítio", "Terreno"))
    d = lambda: {i["id"]: i for i in r.data()["items"]}  # noqa: E731
    b = await r.browser(p)
    ctx, pg = await r.page(b, "c390", "light", accent="ouro")

    async def marca(*ids):
        for x in ids:
            await pg.click(f'[data-act="sel-toggle"][data-id="{x}"]')

    async def seleciona(hash_, espera, *ids):
        await r.open(pg, hash_, espera)
        await pg.click('[data-act="sel-start"]')
        await pg.wait_for_selector(".selbar")
        await marca(*ids)

    async def aviso(texto):
        t = pg.locator(".toast", has_text=texto).last
        await t.wait_for(timeout=8000)
        return t

    # -- o botão: de 2 a 6 do mesmo tipo
    await seleciona("#/itens", "#results .irow")
    r.eq(await pg.evaluate(BOTOES), ["Pôr à venda", "Alterar"], "nada marcado: sem o Juntar")
    await marca(a)
    r.eq(await pg.evaluate(BOTOES), ["Pôr à venda", "Alterar 1 item"], "com um, também")
    await marca(b2)
    r.eq(await pg.evaluate(BOTOES), ["Pôr à venda", "Juntar", "Alterar 2 itens"], "com dois, o Juntar no meio")
    m = await pg.evaluate(BARRA)
    r.eq([(x["linha"], x["alto"]) for x in m], [(0, 50), (0, 50), (1, 50)], "no celular, o Alterar embaixo")
    r.check(m[0]["larg"] == m[1]["larg"] and abs(m[2]["larg"] - 2 * m[0]["larg"] - 8) <= 1 and not any(x["cortado"] for x in m), f"os dois de cima iguais e o Alterar na largura toda ({m})")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    outros = [i["id"] for i in r.data()["items"] if i["room"] == "quarto"][:5]
    await marca(*outros[:4])
    r.check("Juntar" in await pg.evaluate(BOTOES), "seis: dá")
    await marca(outros[4])
    r.eq(await pg.evaluate(BOTOES), ["Pôr à venda", "Alterar 7 itens"], "sete: não dá")

    # -- a janela: o mais completo já marcado, o que vem dos outros muda com a escolha
    await seleciona("#/buscar?q=lumin", "#results .irow", a, b2, c)
    await r.shot(pg, "barra")
    await pg.click('[data-act="sel-juntar"]')
    await pg.wait_for_selector(".jt .pk.on")
    j = await pg.evaluate(JANELA)
    r.eq((j["titulo"], j["marcados"], len(j["nomes"])), ("Juntar 3 itens", [b2], 3), "os três em botões, um marcado")
    r.eq(j["linhas"], ["SAL-013 · Sala de estar · 1 foto", "SAL-014 · Sala de estar · 2 fotos", "COZ-008 · Cozinha"], "o código, o cômodo e as fotos de cada um")
    r.eq(j["vem"], {"Vem dos outros": "1 foto e os detalhes", "Quantidade": "3", "Valor total": "R$ 330"}, "o que vem dos outros")
    r.eq((j["campos"], j["qtd"]), (["Qual fica?", "Quantidade"], ["Somar"]), "a Quantidade entre o Qual fica e o quadro, com Somar marcado")
    r.eq(j["dica"], "Os outros vão para Configurações › Dados › Apagados, por 30 dias.", "para onde vão os outros")
    await r.shot(pg, "janela")
    await pg.click(f'[data-jt="{a}"]')
    j = await pg.evaluate(JANELA)
    r.eq((j["marcados"], j["vem"]["Vem dos outros"]), ([a], "2 fotos, a observação e a garantia"), "outro escolhido: outra conta")

    # -- 1.225.0, a Quantidade: É o mesmo item fica com a do que fica; sem valor, com o do primeiro que tem
    conta = lambda j: (j["marcados"], j["qtd"], j["vem"]["Quantidade"], j["vem"].get("Valor total"))  # noqa: E731
    r.eq(conta(j), ([a], ["Somar"], "3", "R$ 330"), "Somar: a soma, com qualquer um deles")
    await pg.click('[data-jq="mesmo"]')
    r.eq(conta(await pg.evaluate(JANELA)), ([a], ["É o mesmo item"], "1", "R$ 180"), "É o mesmo item: os do que fica, na hora")
    await r.shot(pg, "mesmo")
    await pg.click(f'[data-jt="{b2}"]')
    r.eq(conta(await pg.evaluate(JANELA)), ([b2], ["É o mesmo item"], "1", "R$ 150"), "outro escolhido: os dele")
    await pg.click(f'[data-jt="{c}"]')
    r.eq(conta(await pg.evaluate(JANELA)), ([c], ["É o mesmo item"], "1", "R$ 180"), "sem valor: o do primeiro que tem")
    await pg.click('dialog[open] .field[data-f="jq"] > .lbl')
    r.eq(await pg.get_attribute('dialog[open] .field[data-f="jq"] > .lbl', "data-val"), "É o mesmo item", "o campo fechado diz a escolha")
    await pg.click('dialog[open] .field[data-f="jq"] > .lbl')
    antes = r.data()["items"]
    await pg.click("dialog[open] [data-ok]")
    t = await aviso("Juntados em Luminária")
    it = d()[c]
    r.eq((it["qty"], it["value"], len(it["photos"])), ("1", 180, 3), "gravado como a janela mostrou")
    await t.locator("button").click()
    await pg.wait_for_function("() => document.querySelectorAll('#results .irow').length === 4")
    r.eq(r.data()["items"], antes, "Desfazer: cada um com a quantidade e o valor de antes")
    await marca(a, b2, c)
    await pg.click('[data-act="sel-juntar"]')
    await pg.wait_for_selector(".jt .pk.on")
    r.eq((await pg.evaluate(JANELA))["qtd"], ["Somar"], "a janela sempre começa em Somar")
    await pg.click('[data-jq="mesmo"]')
    await pg.click('[data-jq="soma"]')
    await pg.click(f'[data-jt="{a}"]')
    r.eq(conta(await pg.evaluate(JANELA)), ([a], ["Somar"], "3", "R$ 330"), "de volta a Somar")
    await pg.click('dialog[open] .field[data-f="jt"] > .lbl')
    r.eq(await pg.get_attribute('dialog[open] .field[data-f="jt"] > .lbl', "data-val"), "Luminária de mesa", "o campo fechado diz o nome do que fica")
    await pg.click('dialog[open] .field[data-f="jt"] > .lbl')

    # -- juntar e desfazer
    antes = r.data()["items"]
    await pg.click("dialog[open] [data-ok]")
    t = await aviso("Juntados em Luminária de mesa")
    r.eq(await pg.locator("dialog[open]").count(), 0, "a janela fecha")
    r.eq((await pg.locator("#results .irow").count(), (await pg.text_content(".ssum.sel .sel-n")).strip()), (2, "Selecionar"), "sobram ele e a de chão, sem nada marcado")
    it = d()[a]
    r.eq((it["qty"], it["value"], len(it["photos"]), it["flag"], it["warranty"], [x["id"] for x in it["joined"]]), ("3", 330, 3, "Trocar a lâmpada", "2027-08-01", [b2, c]), "ficou com tudo")
    r.check(b2 not in d() and c not in d(), "os outros saíram")
    await r.shot(pg, "juntados")
    await t.locator("button").click()
    await pg.wait_for_function("() => document.querySelectorAll('#results .irow').length === 4")
    r.eq(r.data()["items"], antes, "Desfazer: tudo como era")

    # -- de novo, para valer: a busca pelo nome de antes, o endereço de antes, a ficha e os Apagados
    await marca(a, b2, c)
    await pg.click('[data-act="sel-juntar"]')
    await pg.wait_for_selector(".jt .pk.on")
    await pg.click(f'[data-jt="{a}"]')
    await pg.click("dialog[open] [data-ok]")
    await aviso("Juntados em")
    await r.open(pg, "#/buscar?q=escrivaninha", "#results .irow")
    r.eq(await pg.locator("#results .irow .nm").all_text_contents(), ["Luminária de mesa"], "a busca acha pelo nome de antes")
    await r.open(pg, f"#/i/{b2}", "dialog.sheet h1")
    r.eq(await pg.text_content("dialog.sheet h1"), "Luminária de mesa", "o endereço de um que saiu (o link de uma tarefa) abre o que ficou")
    r.eq(await pg.text_content('[data-slot="juntado"]'), "Luminária preta da escrivaninha do escritório de casa · Luminária", "a ficha diz com quem foi juntado")
    await r.open(pg, "#/i/sal-001", "dialog.sheet h1")
    r.eq(await pg.locator('[data-slot="juntado"]').count(), 0, "nos outros, nada")
    await r.open(pg, "#/config/dados", "#p-apagados")
    await pg.click('[data-act="apagados"]')
    await pg.wait_for_selector(".bk-lista.apagados li")
    linhas = await pg.locator(".bk-lista.apagados .ot > span").all_text_contents()
    r.check(len(linhas) == 2 and all("juntado em " in x for x in linhas), f"nos Apagados, «juntado em» ({linhas})")
    await pg.click('.bk-lista.apagados li:has-text("escrivaninha") [data-volta]')
    await aviso("De volta em Sala de estar")
    r.eq([x["id"] for x in d()[a]["joined"]], [c], "o que voltou é ele mesmo de novo")
    await pg.keyboard.press("Escape")

    # -- os consumíveis: sem quantidade nem valor; o Arquivar continua na barra
    await seleciona("#/consumiveis", ".mscreen.cons .irow", s1, s2)
    r.eq(await pg.evaluate(BOTOES), ["Arquivar", "Juntar", "Alterar 2 consumíveis"], "nos Consumíveis")
    await pg.click('[data-act="sel-juntar"]')
    await pg.wait_for_selector(".jt .pk.on")
    j = await pg.evaluate(JANELA)
    r.eq((j["titulo"], j["marcados"], j["linhas"], j["vem"], j["dica"]),
         ("Juntar 2 consumíveis", [s1], ["CON-001 · 1 mês", "CON-002"], {}, "O outro vai para Configurações › Dados › Apagados, por 30 dias."), "nada a trazer: sem o quadro")
    r.eq((j["campos"], j["qtd"]), (["Qual fica?"], []), "nos consumíveis não há a Quantidade")
    await pg.click("dialog[open] [data-ok]")
    await aviso("Juntados em Sabonete líquido de lavanda")
    r.eq(d()[s1]["joined"], [{"id": s2, "name": "Sabonete liq 250ml", "ean": [EAN]}], "o código de barras do outro vai junto")

    # -- os bens e as Vendas; dois tipos juntos não dá
    await seleciona("#/bens", ".mscreen.bens .irow", t1, t2)
    r.eq(await pg.evaluate(BOTOES), ["Juntar", "Alterar 2 bens"], "nos Bens")
    r.eq([x["linha"] for x in await pg.evaluate(BARRA)], [0, 0], "os dois na mesma linha")
    await pg.click('[data-act="sel-juntar"]')
    await pg.wait_for_selector(".jt .pk.on")
    j = await pg.evaluate(JANELA)
    r.eq((j["titulo"], j["linhas"], j["campos"]), ("Juntar 2 bens", ["BEN-001", "BEN-002"], ["Qual fica?", "Quantidade"]), "a janela dos bens, sem o cômodo")
    await pg.click("dialog[open] [data-ok]")
    t = await aviso("Juntados em Terreno do sítio")
    await pg.route("**/api/items/juntar/desfazer", lambda rt: rt.fulfill(status=409, json={"error": "Um deles mudou depois. Os outros estão em Configurações › Dados › Apagados."}))
    await t.locator("button").click()
    await aviso("Um deles mudou depois.")
    r.check(t2 not in d(), "sem o Desfazer do servidor, continuam juntos")
    await pg.unroute("**/api/items/juntar/desfazer")
    r.api("POST", "api/apagados/volta", {"id": next(x["id"] for x in r.api("GET", "api/apagados")["apagados"] if x["item"] == t2)})
    r.api("PUT", f"api/items/{t1}", {"sale": {"price": 100}})
    r.api("PUT", f"api/items/{a}", {"sale": {"price": 50}})
    r.api("PUT", f"api/items/{b2}", {"sale": {"price": 60}})
    await seleciona("#/vendas", ".mscreen.vendas .irow", a, t1)
    r.check("Juntar" not in await pg.evaluate(BOTOES), "um item da casa e um bem: não")
    await marca(t1, b2)
    r.eq(await pg.evaluate(BOTOES), ["Tirar da venda", "Juntar", "Alterar 2 itens"], "nas Vendas, com dois da casa")
    await r.open(pg, "#/c/sala", "#zones .irow")
    await pg.click('#zones [data-act="sel-start"]')
    await marca(a, b2)
    r.eq(await pg.evaluate(BOTOES), ["Pôr à venda", "Juntar", "Alterar 2 itens"], "e no cômodo")

    # -- o servidor que não responde: a barra e a janela voltam a valer
    await pg.route("**/api/items/juntar?*", lambda rt: rt.fulfill(status=500, json={"error": "O disco está cheio."}))
    await pg.click('[data-act="sel-juntar"]')
    await aviso("O disco está cheio.")
    r.eq((await pg.locator("dialog[open]").count(), await pg.evaluate(BOTOES)), (0, ["Pôr à venda", "Juntar", "Alterar 2 itens"]), "sem a janela, com o botão de volta")
    await pg.unroute("**/api/items/juntar?*")
    await pg.click('[data-act="sel-juntar"]')
    await pg.wait_for_selector(".jt .pk.on")
    await pg.route("**/api/items/juntar", lambda rt: rt.fulfill(status=409, json={"error": "Um dos itens não existe mais. Atualize a página."}))
    await pg.click("dialog[open] [data-ok]")
    await aviso("Um dos itens não existe mais.")
    r.eq((await pg.text_content("dialog[open] [data-ok]")).strip(), "Juntar", "o botão da janela volta")
    r.check(await pg.is_enabled("dialog[open] [data-ok]"), "e vale de novo")
    await pg.unroute("**/api/items/juntar")
    await pg.click("dialog[open] [data-x]")
    await pg.wait_for_selector("dialog[open]", state="detached")
    r.check(b2 in d(), "sem juntar nada")

    async def devagar(rt):
        await asyncio.sleep(0.5)
        await rt.continue_()
    await pg.route("**/api/items/juntar?*", devagar)
    await pg.click('[data-act="sel-juntar"]')
    await pg.click('[data-act="sel-end"]')
    await pg.wait_for_timeout(900)
    r.eq(await pg.locator("dialog[open]").count(), 0, "quem sai do Selecionar antes da resposta não vê a janela abrir depois")
    await ctx.close()

    # -- mais fotos do que um item guarda: a janela diz quantas ficam de fora
    muitas = [r.api("POST", "api/photos", {"full": foto, "thumb": foto})["file"] for _ in range(14)]
    v1, v2 = (novo(room="varanda", name=n, photos=x)["id"] for n, x in (("Vaso azul de cerâmica", muitas[:8]), ("Vaso azul", muitas[8:])))
    ctx, pg = await r.page(b, "estreito", "light", accent="ouro")
    await seleciona("#/buscar?q=vaso%20azul", "#results .irow", v1, v2)
    await pg.click('[data-act="sel-juntar"]')
    await pg.wait_for_selector(".jt .pk.on")
    j = await pg.evaluate(JANELA)
    r.eq((j["marcados"], j["vem"]["Vem do outro"], j["dica"]), ([v1], "4 fotos", "Cabem 12 fotos: 2 ficam de fora. O outro vai para Configurações › Dados › Apagados, por 30 dias."), "o que não cabe")
    r.eq((await pg.evaluate(FORA), await pg.evaluate(OVERFLOW)), ([], True), "e a janela inteira em 320 px")
    await ctx.close()

    # -- a Nota fiscal: o que ficou responde pelo nome e pelo código de barras do que saiu
    arq = os.path.join(tempfile.mkdtemp(), "nota.xml")
    with open(arq, "w", encoding="utf-8") as f:
        f.write(xml([("SABON NEUTRO 90G", EAN, 1, 3.5), ("SABONETE LIQ 250ML", "", 1, 9.9), ("LEITE INTEGRAL 1L", "", 1, 5.2)]))
    ctx, pg = await r.page(b, "c390", "light", sem_csp=True)
    await r.por_dentro(pg, "#/", "#view")
    await ler(pg, arq)
    tem = "Você já tem: renovar Sabonete líquido de lavanda"
    r.eq([x[2] for x in await pg.evaluate(LINHAS_NOTA)], [[tem, True], [tem, True], None], "renova o que ficou, pelo código de barras e pelo nome de antes")
    await ctx.close()

    # -- nas outras larguras, claro e escuro: nada cortado, e a barra numa linha no computador
    for tam, tema, linhas in (("estreito", "dark", [0, 0, 1]), ("c390", "light", [0, 0, 1]), ("t1000", "light", [0, 0, 0]), ("pc", "dark", [0, 0, 0])):
        ctx, pg = await r.page(b, tam, tema, accent="coral")
        await seleciona("#/buscar?q=lumin", "#results .irow", a, b2)
        m = await pg.evaluate(BARRA)
        r.eq(([x["linha"] for x in m], {x["alto"] for x in m}, any(x["cortado"] for x in m)), (linhas, {50}, False), f"[{tam}] a barra")
        await pg.click('[data-act="sel-juntar"]')
        await pg.wait_for_selector(".jt .pk.on")
        await pg.wait_for_timeout(350)
        r.eq(await pg.evaluate(FORA), [], f"[{tam}] nada cortado nem para fora da janela")
        q = await pg.evaluate(METADE)
        r.eq((q["metade"], [(x["topo"], x["alto"], x["linhas"], x["letra"], x["icone"], x["dentro"], x["parte"]) for x in q["bs"]], q["janela"]),
             (True, [(0, 50, 1, "14px", 17, True, False)] * 2, {"estreito": 320, "c390": 390}.get(tam, 460)), f"[{tam}] a Quantidade: metade cada um, 50 px, cada nome numa linha, e a janela estreita ({q})")
        r.check(await pg.evaluate(OVERFLOW), f"[{tam}] sem rolagem para o lado")
        r.check(await pg.evaluate("""(() => { const cv = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
          const luz = (c) => { cv.clearRect(0, 0, 1, 1); cv.fillStyle = c; cv.fillRect(0, 0, 1, 1); const d = cv.getImageData(0, 0, 1, 1).data; return (d[0] + d[1] + d[2]) / 3; };
          const l = document.querySelector('.jt-r .vp-lista'), li = l.querySelector('li + li'); return !li || Math.abs(luz(getComputedStyle(li).borderTopColor) - luz(getComputedStyle(l).backgroundColor)) >= 12; })()"""),
                f"{tam}: a divisória do quadro aparece ({tema})")
        cor = await pg.evaluate(CONTRASTE, [".jt .pk.on .jt-t > b", ".jt .pk.on .jt-t > span", ".jt .pk:not(.on) .jt-t > span", ".jq .pk.on", ".jq .pk:not(.on)", ".jt-r .vp-n", ".jt-r .help"])
        r.check(all(x and x >= 4.5 for x in cor), f"[{tam} {tema}] dá para ler ({cor})")
        await r.shot(pg, f"janela-{tam}-{tema}")
        await ctx.close()


if __name__ == "__main__":
    main("juntar", body)
