"""1.139.0, o Adicionar pelo CorrerIA (o dono: "inserir do resolvia um item, do inventario um consumível, um bem… não queria
escrever as telas do zero no correria para inserir, ele deveria abrir a tela do próprio app"). Uma página de mentira da
mesma origem (a moldura do CorrerIA) abre o app num quadro com ?novo=<tipo>&janela=1: só a janela de cadastro, a página
toda; os avisos pronto, salvo (salvando de verdade) e fechou; a ordem fechar sem mudança, com mudança (a pergunta) e de
novo com a pergunta aberta (fecha sem salvar); a caixa de seleção dentro da janela; nenhuma entrada no histórico; o tipo
que o app não tem ou que está desligado. E o caminho /novo/<tipo> do painel do Home Assistant: o app de sempre, com a
janela aberta. A casa de teste (nomes inventados)."""
from e2e_lib import OVERFLOW, main

MOLDURA = """<!doctype html><meta charset="utf-8"><title>Moldura</title>
<body style="margin:0"><iframe id="q" style="display:block;width:100vw;height:100vh;border:0"></iframe>
<script>
window.msgs = [];
addEventListener("message", (e) => { if (e.source === document.getElementById("q").contentWindow) msgs.push({ origem: e.origin, ...e.data }); });
window.abrir = (u) => { msgs = []; const v = document.getElementById("q"), f = v.cloneNode(); f.src = u; v.replaceWith(f); }; // um quadro novo: trocar o src entraria no histórico
window.ordem = (m) => document.getElementById("q").contentWindow.postMessage(m, location.origin);
</script>"""


async def body(r, p):
    r.start(search=False)
    r.api("PUT", "api/settings", {"consumiveis": True})
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "dark", accent="laranja", user="Ana")
    await ctx.route(r.base + "moldura.html", lambda rota: rota.fulfill(status=200, content_type="text/html; charset=utf-8", body=MOLDURA))
    await pg.goto(r.base + "moldura.html")
    origem = r.base.rstrip("/")
    hist = await pg.evaluate("history.length")

    async def abrir(tipo):
        await pg.evaluate("(u) => abrir(u)", f"./?novo={tipo}&janela=1")
        await pg.wait_for_function("() => msgs.some((m) => m.novo === 'pronto' || m.novo === 'fechou')", timeout=15000)
        return next(f for f in pg.frames if "janela=1" in f.url)

    async def msgs():
        return await pg.evaluate("msgs")

    # -- o bem: só a janela, a página toda, e o salvar de verdade
    q = await abrir("bem")
    r.eq(await msgs(), [{"origem": origem, "novo": "pronto", "tipo": "bem"}], "pronto, com o tipo, para a página em volta e da mesma origem")
    r.eq((await q.text_content("dialog[open] .dlg-h h2")).strip(), "Novo bem", "a janela de sempre do + (Novo bem)")
    so = await q.evaluate("""() => ({
        barra: getComputedStyle(document.querySelector('#tabbar')).display, lado: getComputedStyle(document.querySelector('#side')).display,
        alto: getComputedStyle(document.querySelector('#topbar')).display, n: document.querySelectorAll('dialog[open]').length })""")
    r.eq(so, {"barra": "none", "lado": "none", "alto": "none", "n": 1}, "sem a barra de baixo, a barra lateral e o alto da tela")
    caixa = await q.evaluate("(() => { const d = document.querySelector('dialog[open]').getBoundingClientRect(); return [Math.round(d.left), Math.round(d.top), Math.round(d.width) === innerWidth, Math.round(d.height) === innerHeight]; })()")
    r.eq(caixa, [0, 0, True, True], "a janela ocupa a página toda (a moldura é do CorrerIA)")
    fundo = await q.evaluate("[getComputedStyle(document.querySelector('dialog[open]'), '::backdrop').backgroundColor, getComputedStyle(document.body).backgroundColor, getComputedStyle(document.querySelector('dialog[open]')).backgroundColor]")
    r.check(fundo[0] in ("rgba(0, 0, 0, 0)", "transparent") and fundo[1] == fundo[2], f"sem a sombra escura, o fundo é o do cartão ({fundo})")
    r.check(await q.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), "nada passa da largura")  # no quadro, o screen.width é o do celular de mentira
    await r.shot(pg, "janela-bem")
    await q.fill("#f-name", "Bicicleta de exemplo")
    await q.click('dialog[open] [data-ed="save"]')
    await pg.wait_for_function("() => msgs.some((m) => m.novo === 'salvo')")
    await pg.wait_for_timeout(300)
    r.eq([m for m in await msgs() if m["novo"] != "pronto"], [{"origem": origem, "novo": "salvo", "tipo": "bem", "nome": "Bicicleta de exemplo"}],
         "salvo, com o nome, e nenhum fechou depois")
    bem = r.item_named("Bicicleta de exemplo")
    r.check(bem and bem["room"] == next(x["id"] for x in r.data()["rooms"] if x.get("kind") == "bens"), "gravado de verdade, nos Bens")
    r.eq(await q.evaluate("document.querySelectorAll('dialog[open]').length"), 0, "a janela fechou")

    # -- o consumível: a caixa de seleção dentro da janela e a ordem fechar sem mudança
    q = await abrir("consumivel")
    r.eq((await q.text_content("dialog[open] .dlg-h h2")).strip(), "Novo consumível", "Novo consumível, com os consumíveis ligados")
    await q.click('dialog[open] label.chip:has(input[name="dur"][value="outra"])')
    await q.wait_for_selector("#f-dur-u")
    await q.click("#f-dur-u", force=True)  # a caixa não recebe o toque (pointer-events: none): o selectsheet.js abre pelo mousedown
    await q.wait_for_selector(".ss-wrap.in")
    await q.click('.ss-wrap .ss-opt:has-text("anos")')
    await q.wait_for_selector(".ss-wrap", state="detached")
    r.eq(await q.input_value("#f-dur-u"), "365", "a caixa de seleção abre e fecha dentro da janela, com o escolhido")
    r.eq(await q.evaluate("document.querySelectorAll('dialog[open]').length"), 1, "e a janela continua aberta")
    q2 = await abrir("consumivel")  # a janela de antes, mudada, vai embora com o quadro
    await pg.evaluate("ordem({novo: 'fechar'})")
    await pg.wait_for_function("() => msgs.some((m) => m.novo === 'fechou')")
    r.eq([m for m in await msgs() if m["novo"] != "pronto"], [{"origem": origem, "novo": "fechou", "tipo": "consumivel"}], "fechar sem mudança: fecha e diz fechou")
    r.eq(await q2.evaluate("document.querySelectorAll('dialog[open]').length"), 0, "sem a pergunta")

    # -- o item: fechar com mudança pergunta; fechar de novo com a pergunta aberta fecha sem salvar
    q = await abrir("item")
    await q.fill("#f-name", "Abajur de teste")
    await pg.evaluate("ordem({novo: 'fechar'})")
    await q.wait_for_selector("dialog.sair[open]")
    r.check(not any(m["novo"] == "fechou" for m in await msgs()), "com mudança, a pergunta «Salvar as mudanças?», sem fechar ainda")
    await pg.evaluate("ordem({novo: 'fechar'})")
    await pg.wait_for_function("() => msgs.some((m) => m.novo === 'fechou')")
    r.eq(await q.evaluate("document.querySelectorAll('dialog[open]').length"), 0, "a ordem de novo, com a pergunta aberta: fecha sem salvar")
    r.check(not r.item_named("Abajur de teste"), "nada gravado")
    # a ordem que não vem da página em volta não vale (o próprio quadro mandando)
    q = await abrir("item")
    await q.evaluate("window.postMessage({novo: 'fechar'}, location.origin)")
    await pg.wait_for_timeout(400)
    r.eq(await q.evaluate("document.querySelectorAll('dialog[open]').length"), 1, "só a página em volta manda fechar")
    await q.click('dialog[open] .dlg-h [data-ed="cancel"]')
    await pg.wait_for_function("() => msgs.some((m) => m.novo === 'fechou')")
    r.check(True, "o X fecha e diz fechou")
    r.eq(await pg.evaluate("history.length"), hist, "nenhuma entrada no histórico em nenhuma das janelas")

    # -- 1.142.0, o item à venda (o dono: "opção para adicionar item a venda"): a escolha do item e depois o preço, as duas na
    # página toda; o salvo só no fim, com o nome do item que foi à venda
    q = await abrir("venda")
    r.eq((await q.text_content("dialog[open] .dlg-h h2")).strip(), "Pôr à venda", "a escolha do item (o Pôr à venda de Mais › Vendas)")
    nome = (await q.locator("dialog[open] .venda-esc [data-vid] b").first.text_content()).strip()
    await q.locator("dialog[open] .venda-esc [data-vid]").first.click()
    await q.wait_for_selector("dialog[open] [data-vp]")
    r.eq(await q.evaluate("[...document.querySelectorAll('dialog[open]')].map((d) => d.classList.contains('janela-pagina'))"), [True], "o preço, também na página toda")
    r.check(not any(m["novo"] in ("salvo", "fechou") for m in await msgs()), "trocar de janela não avisa nada")
    await q.click("dialog[open] [data-ok]")
    await pg.wait_for_function("() => msgs.some((m) => m.novo === 'salvo' || m.novo === 'fechou')")
    await pg.wait_for_timeout(300)
    r.eq([m for m in await msgs() if m["novo"] != "pronto"], [{"origem": origem, "novo": "salvo", "tipo": "venda", "nome": nome}], "salvo, com o nome do item à venda")
    r.check(bool((r.item_named(nome) or {}).get("sale")), "à venda de verdade")
    q = await abrir("venda")
    await pg.evaluate("ordem({novo: 'fechar'})")
    await pg.wait_for_function("() => msgs.some((m) => m.novo === 'fechou')")
    r.eq([m for m in await msgs() if m["novo"] != "pronto"], [{"origem": origem, "novo": "fechou", "tipo": "venda"}], "fechar na escolha do item: fechou")
    r.eq(await pg.evaluate("history.length"), hist, "nenhuma entrada no histórico no Pôr à venda")

    # -- 1.186.0 (o dono: "no correria no adicionar do inventaria ter a opção de adicionar amados e adicionar odiados"): o Amar e o
    # Odiar marca ou produto, só a janela; o salvo com o nome; fechar sem mudança diz fechou
    q = await abrir("amado")
    r.eq((await q.text_content("dialog[open] .dlg-h h2")).strip(), "Amar marca ou produto", "?novo=amado: a janela Amar marca ou produto")
    r.eq(await q.evaluate("[document.querySelectorAll('dialog[open]').length, getComputedStyle(document.querySelector('#topbar')).display, !!document.querySelector('#view .mscreen')]"),
         [1, "none", False], "só a janela, sem a tela atrás")
    await q.fill("#od-nome", "Aurora")
    await q.fill("#od-por", "Rende muito")
    await r.shot(pg, "janela-amado")
    await q.click("dialog[open] .dlg-f [data-ok]")
    await pg.wait_for_function("() => msgs.some((m) => m.novo === 'salvo' || m.novo === 'fechou')")
    await pg.wait_for_timeout(300)
    r.eq([m for m in await msgs() if m["novo"] != "pronto"], [{"origem": origem, "novo": "salvo", "tipo": "amado", "nome": "Aurora"}], "o amado: salvo, com o nome")
    r.eq([(o["tipo"], o["nome"], o.get("por")) for o in r.data().get("amados") or []], [("marca", "Aurora", "Rende muito")], "gravado nos amados")
    q = await abrir("odiado")
    r.eq((await q.text_content("dialog[open] .dlg-h h2")).strip(), "Odiar marca ou produto", "?novo=odiado: a janela Odiar marca ou produto")
    await q.click('dialog[open] [data-od-tipo="produto"]')
    await q.fill("#od-nome", "Areia Mimi Fina")
    await q.click("dialog[open] .dlg-f [data-ok]")
    await pg.wait_for_function("() => msgs.some((m) => m.novo === 'salvo' || m.novo === 'fechou')")
    await pg.wait_for_timeout(300)
    r.eq([m for m in await msgs() if m["novo"] != "pronto"], [{"origem": origem, "novo": "salvo", "tipo": "odiado", "nome": "Areia Mimi Fina"}], "o odiado: salvo, com o nome")
    r.eq([(o["tipo"], o["nome"]) for o in r.data().get("odiados") or []], [("produto", "Areia Mimi Fina")], "gravado nos odiados")
    q = await abrir("odiado")
    await pg.evaluate("ordem({novo: 'fechar'})")
    await pg.wait_for_function("() => msgs.some((m) => m.novo === 'fechou')")
    r.eq([m for m in await msgs() if m["novo"] != "pronto"], [{"origem": origem, "novo": "fechou", "tipo": "odiado"}], "fechar o Odiar sem mudança: fechou")

    # -- o Catalogar: 1.226.1: ele pergunta da IA antes de abrir, e a janela fechava sozinha
    q = await abrir("catalog")
    r.eq(([m["novo"] for m in await msgs()], (await q.text_content("dialog[open] .dlg-h h2")).strip()), (["pronto"], "Catalogar itens com IA"), "o Catalogar abre e fica")
    await pg.evaluate("ordem({novo: 'fechar'})")
    await pg.wait_for_function("() => msgs.some((m) => m.novo === 'fechou')")

    # 1.226.2: com a IA fora do ar, a janela diz o motivo (o aviso fechava junto com ela)
    async def sem_ia(rota):
        await rota.fulfill(status=200, content_type="application/json", body='{"ready": false, "reason": "gone", "gone": "O CorrerIA não respondeu.", "entities": []}')
    await ctx.route("**/api/ai/status*", sem_ia)
    q = await abrir("catalog")
    r.eq(([m["novo"] for m in await msgs()], (await q.text_content("dialog[open] .dlg-h h2")).strip(), (await q.text_content("dialog[open] .dlg-b")).strip(),
          [x.strip() for x in await q.locator("dialog[open] .dlg-f .btn").all_text_contents()]),
         (["pronto"], "Leitura por IA", "O CorrerIA não respondeu.", ["Entendi"]), "1.226.2: a IA fora do ar é dita na janela")
    await r.shot(pg, "janela-sem-ia")
    await q.click("dialog[open] .dlg-f .btn")
    await pg.wait_for_function("() => msgs.some((m) => m.novo === 'fechou')")
    await ctx.unroute("**/api/ai/status*", sem_ia)

    # 1.226.3: a categoria também diz que salvou (o CorrerIA fechava calado, como se a pessoa tivesse desistido)
    q = await abrir("categoria")
    await q.fill("#cn-name", "Jardinagem")
    await q.click("dialog[open] .dlg-f [data-ok]")
    await pg.wait_for_function("() => msgs.some((m) => m.novo === 'salvo' || m.novo === 'fechou')")
    await pg.wait_for_timeout(300)
    r.eq([m for m in await msgs() if m["novo"] != "pronto"], [{"origem": origem, "novo": "salvo", "tipo": "categoria", "nome": "Jardinagem"}], "a categoria: salvo, com o nome")
    r.check("Jardinagem" in [c["name"] for c in r.data()["cats"]], "gravada nas categorias")
    q = await abrir("categoria")
    await q.fill("#cn-name", "Piscina")
    await q.click("dialog[open] .dlg-f [data-outro]")
    await pg.wait_for_function("() => msgs.some((m) => m.novo === 'adicionado')")
    for _ in range(2):  # a segunda ordem responde «Salvar as mudanças?», se ela abrir (a cor da próxima já é outra)
        await pg.evaluate("ordem({novo: 'fechar'})")
        await pg.wait_for_timeout(300)
    await pg.wait_for_function("() => msgs.some((m) => m.novo === 'fechou')")
    r.eq([(m["novo"], m.get("nome")) for m in await msgs() if m["novo"] != "pronto"], [("adicionado", "Piscina"), ("fechou", None)], "Adicionar e abrir outro: a dita antes não se diz de novo ao fechar")

    # -- o cômodo, e os tipos que o app não tem ou que estão desligados
    q = await abrir("comodo")
    r.eq((await q.text_content("dialog[open] .dlg-h h2")).strip(), "Novo cômodo", "Novo cômodo")
    await pg.evaluate("abrir('./?novo=foguete&janela=1')")
    await pg.wait_for_function("() => msgs.some((m) => m.novo === 'fechou')")
    r.eq(await msgs(), [{"origem": origem, "novo": "fechou", "tipo": "foguete", "erro": "tipo"}], "um tipo que o app não tem: fechou com o erro")
    r.api("PUT", "api/settings", {"bens": False})
    await pg.evaluate("abrir('./?novo=bem&janela=1')")
    await pg.wait_for_function("() => msgs.some((m) => m.novo === 'fechou')")
    r.eq(await msgs(), [{"origem": origem, "novo": "fechou", "tipo": "bem", "erro": "tipo"}], "os bens desligados: o Bem também não")
    r.api("PUT", "api/settings", {"bens": True})
    await ctx.close()

    # -- /novo/<tipo>: o painel do Home Assistant passa o caminho; o app de sempre, com a janela aberta e a entrada no histórico
    ctx, pg = await r.page(b, "pc", "light", init="window.INV_TESTE = true")
    await r.open(pg, "#/buscar", ".sbar")
    await pg.wait_for_function("() => typeof window.__haOpen === 'function'")
    await pg.evaluate("window.__haOpen('/novo/consumivel')")
    await pg.wait_for_selector("dialog[open] #f-name")
    r.eq((await pg.text_content("dialog[open] .dlg-h h2")).strip(), "Novo consumível", "/novo/consumivel abre a janela")
    r.eq(await pg.evaluate("location.hash"), "#/consumiveis", "com a tela dos consumíveis atrás")
    r.check(await pg.locator("#side").is_visible(), "o app de sempre, com a barra lateral")
    await pg.go_back()
    await pg.wait_for_selector("dialog[open] #f-name", state="detached")
    # a janela guardada (o «Salvar as mudanças?») volta com o forward e sai pelo back dela: espera a entrada dela sair
    await pg.wait_for_function("() => !(history.state && history.state.invModal)")
    r.eq(await pg.evaluate("location.hash"), "#/consumiveis", "o Voltar fecha a janela")
    await pg.go_back()
    await pg.wait_for_function("() => location.hash.startsWith('#/buscar')")
    r.check(True, "e o seguinte volta para onde estava")
    # 1.186.0: /novo/odiado leva aos Amados e odiados, na aba Odiados, com a janela aberta
    await pg.evaluate("window.__haOpen('/novo/odiado')")
    await pg.wait_for_selector("dialog[open] #od-nome")
    r.eq((await pg.text_content("dialog[open] .dlg-h h2")).strip(), "Odiar marca ou produto", "/novo/odiado abre o Odiar")
    r.eq(await pg.evaluate("location.hash"), "#/amados", "com a tela Amados e odiados atrás")
    await pg.wait_for_selector('[data-act="amados-ver"][data-v="odiei"][aria-selected="true"]')
    await pg.click("dialog[open] [data-x]")
    await pg.wait_for_selector("dialog[open] #od-nome", state="detached")
    await pg.evaluate("window.__haOpen('/novo/foguete')")
    await pg.wait_for_timeout(400)
    r.eq(await pg.locator("dialog[open]").count(), 0, "um tipo que o app não tem: fica onde estava")
    await ctx.close()
    await b.close()


main("correria_novo", body)
