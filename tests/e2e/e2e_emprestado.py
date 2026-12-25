"""1.224.0 (IN-R04): Emprestado para. No Editar, o campo com os últimos nomes e o Desde (Hoje, Ontem, Outro); na linha, a etiqueta
«com Beto»; na ficha, «Com Beto desde 20/12» e o Devolvido; em Itens › Filtros, os Emprestados, só com algum. Sem uso, nada disso
aparece fora do Editar. E o Carregar a versão atual e o Adicionar e abrir outro com todos os campos do Editar. 390, 320, 1000 e
1280 px, claro e escuro. Casa inventada."""
import json
import os
import tempfile
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from e2e_lib import CONTRASTE, OVERFLOW, SIZES, main

SIZES.update(c390=(390, 844, True), t1000=(1000, 800, False))
COMPRIDO = "Maria Aparecida de Souza Vasconcelos"
CAMPO = """() => { const f = document.querySelector('dialog[open] #f-emp-f'); if (!f) return null; const d = f.querySelector('[data-emp-dia]'), m = f.querySelector('input[name=empDia]:checked');
  return { fechado: f.classList.contains('shut'), val: f.querySelector('.lbl').getAttribute('data-val'), nome: f.querySelector('#f-emp').value, desde: !d.hidden,
    marcado: m ? m.closest('label').textContent.trim() : null, mes: !f.querySelector('[data-emp-cal]').hidden }; }"""
ETIQUETAS = """() => [...document.querySelectorAll('.irow')].filter((l) => l.querySelector('.emp-tag')).map((l) => [l.querySelector('.nm').textContent.trim(), l.querySelector('.emp-tag').textContent.trim()])"""
# a etiqueta dentro da linha e inteira (só o nome comprido termina em «…»), sem o que vem depois dela virar um pedaço de letra
LINHAS = """() => [...document.querySelectorAll('.irow')].filter((l) => l.querySelector('.emp-tag')).map((l) => { const t = l.querySelector('.emp-tag'), s = t.querySelector('span'), z = l.querySelector('.z'), m = l.querySelector('.meta').getBoundingClientRect(), r = t.getBoundingClientRect();
  return { fora: r.right > m.right + 1 || r.left < m.left - 1, cortada: s.scrollWidth > s.clientWidth + 1, alto: Math.round(r.height), z: z && z.offsetParent ? Math.round(z.getBoundingClientRect().width) : null }; })"""


async def body(r, p):
    hoje = datetime.now(ZoneInfo(os.environ.get("TZ") or "America/Sao_Paulo")).date()  # o hoje da tela
    central = os.path.join(tempfile.gettempdir(), f"inv-e2e-central-emp-{os.getpid()}.json")
    with open(central, "w", encoding="utf-8") as f:  # a busca com fonte, que põe a Marca e modelo no Editar (nada é buscado aqui)
        json.dump({"versao": 1, "url": "http://127.0.0.1:9", "ip_url": None, "buscar": {"modelo": "gemini-2.5-flash", "rota": "/api/central/buscar"}}, f)
    r.start(search=False, env={"INV_HOJE": hoje.isoformat(), "INV_CENTRAL": central})
    r.api("PUT", "api/settings", {"correria": True, "consumiveis": True, "bens": True})
    curta = lambda d: d.strftime("%d/%m" if d.year == hoje.year else "%d/%m/%Y")  # noqa: E731
    item = lambda iid: next(i for i in r.data()["items"] if i["id"] == iid)  # noqa: E731
    emp = lambda iid: (item(iid).get("lentTo"), item(iid).get("lentAt"))  # noqa: E731
    b = await r.browser(p)
    ctx, pg = await r.page(b, "c390", "light", accent="ouro")

    async def editar(iid):
        await r.open(pg, f"#/i/{iid}", "dialog.sheet h1")
        await pg.click('dialog.sheet [data-act="item-edit"].primary')
        await pg.wait_for_selector("#f-name")

    async def aviso(texto):
        await pg.locator(".toast", has_text=texto).last.wait_for(timeout=8000)

    async def salvar(texto="Alterações salvas"):
        await pg.click('dialog[open] [data-ed="save"]')
        await aviso(texto)
        await pg.wait_for_selector("#f-name", state="detached")

    # -- sem uso: nada nos Filtros, na linha nem na ficha; no item novo e na cópia, o campo não existe
    await r.open(pg, "#/itens", "#results .irow")
    r.eq((await pg.locator('[data-input="search-emp"]').count(), await pg.locator(".emp-tag").count()), (0, 0), "sem uso, sem o filtro e sem a etiqueta")
    await r.open(pg, "#/i/sal-001", "dialog.sheet h1")
    r.eq(await pg.locator('[data-slot="item-emp"]').count(), 0, "nem na ficha")
    await pg.click('[data-act="item-dup"]')
    await pg.wait_for_selector("#f-name")
    r.eq(await pg.evaluate(CAMPO), None, "a cópia nasce em casa: sem o campo")
    await pg.reload()

    # -- emprestar: o campo fechado diz Ninguém; com o nome, o Desde aparece, no Hoje
    await editar("sal-001")
    r.eq(await pg.evaluate(CAMPO), {"fechado": True, "val": "Ninguém", "nome": "", "desde": False, "marcado": "Hoje", "mes": False}, "o campo fechado, sem ninguém")
    r.eq(await pg.evaluate("[...document.querySelectorAll('#f-emp-l use, #f-emp-d use')].map((u) => u.getAttribute('href'))"), ["#i-user", "#i-calendar"], "cada título com o ícone dele")
    await pg.click("#f-emp-l")
    r.check(await pg.evaluate("document.activeElement.id") != "f-emp", "no celular, abrir o campo não abre o teclado")
    await pg.click("#f-emp")
    r.eq(await pg.locator(".sug-box").count(), 0, "sem nomes de antes, sem sugestão")
    await pg.fill("#f-emp", "Beto")
    r.eq(await pg.evaluate(CAMPO), {"fechado": False, "val": f"Beto desde {curta(hoje)}", "nome": "Beto", "desde": True, "marcado": "Hoje", "mes": False}, "com o nome, o Desde em Hoje")
    m = await pg.evaluate("""() => { const q = (s) => document.querySelector(s).getBoundingClientRect(), c = [...document.querySelectorAll('#f-emp-f .chip')].map((x) => x.getBoundingClientRect());
      return { ate: Math.round(q('#f-emp-d').top - q('#f-emp').bottom), titulo: Math.round(c[0].top - q('#f-emp-d').bottom), alto: c.map((x) => Math.round(x.height)), largo: Math.round(q('#f-emp').width - (c[1].right - c[0].left)), ultimo: Math.round(q('#f-emp').width - c[2].width) }; }""")
    r.eq(m, {"ate": 18, "titulo": 8, "alto": [50, 50, 50], "largo": 0, "ultimo": 0}, "o Desde 18 px embaixo do nome, e os três botões na largura do campo")
    await salvar()
    r.eq(emp("sal-001"), ("Beto", hoje.isoformat()), "gravou")

    # -- na ficha e na linha
    await r.open(pg, "#/i/sal-001", '[data-slot="item-emp"]')
    r.eq(" ".join((await pg.inner_text('[data-slot="item-emp"]')).split()), f"Emprestado Com Beto desde {curta(hoje)} Devolvido", "a ficha diz com quem está")

    # -- o Outro abre o mês, até hoje; o dia escolhido vai para o botão
    await editar("sal-001")
    r.eq((await pg.evaluate(CAMPO))["fechado"], False, "emprestado, o campo já vem aberto")
    await pg.click("#f-emp-f [data-emp-outra]")
    r.eq((await pg.evaluate(CAMPO))["mes"], True, "o Outro abre o mês")
    amanha = hoje + timedelta(days=1)
    if amanha.month == hoje.month:
        r.check(await pg.locator(f'#f-emp-f [data-day="{amanha.isoformat()}"]').is_disabled(), "amanhã não dá para escolher")
    await pg.click('#f-emp-f [data-cal="-1"]')
    dia = (hoje.replace(day=1) - timedelta(days=1)).replace(day=10)
    await pg.click(f'#f-emp-f [data-day="{dia.isoformat()}"]')
    r.eq(await pg.evaluate(CAMPO), {"fechado": False, "val": f"Beto desde {curta(dia)}", "nome": "Beto", "desde": True, "marcado": dia.strftime("%d/%m/%Y"), "mes": False}, "o dia no botão, e o mês fecha")
    await pg.click("#f-emp-f .chip:has-text('Ontem')")
    r.eq((await pg.evaluate(CAMPO))["marcado"], "Ontem", "o Ontem de um toque")
    await pg.click("#f-emp-f [data-emp-outra]")
    await pg.click('#f-emp-f [data-cal="-1"]' if hoje.day > 1 else "#f-emp-l")
    if hoje.day > 1:
        await pg.click(f'#f-emp-f [data-day="{dia.isoformat()}"]')
        await salvar()
        r.eq(emp("sal-001"), ("Beto", dia.isoformat()), "gravou o dia escolhido")
    else:
        await pg.reload()

    # -- os últimos nomes são sugestões, também num item que nunca saiu de casa
    r.api("PUT", "api/items/sal-003", {"lentTo": "Carla", "lentAt": hoje.isoformat()})
    r.api("PUT", "api/items/sal-003", {"lentTo": ""})
    await pg.reload()
    await editar("coz-001")
    await pg.click("#f-emp-l")
    await pg.click("#f-emp")
    r.eq(await pg.locator(".sug-box .sug-op").all_inner_texts(), ["Carla", "Beto"], "as últimas pessoas, também quem já devolveu")
    await pg.locator(".sug-op", has_text="Carla").click()
    r.eq((await pg.evaluate(CAMPO))["nome"], "Carla", "um toque escolhe")
    await salvar()
    r.eq(emp("coz-001")[0], "Carla", "gravou a escolhida")

    # -- os Filtros da tela Itens: só os emprestados
    nomes = {i["id"]: i["name"] for i in r.data()["items"]}
    await r.open(pg, "#/itens", "#results .irow")
    r.eq(sorted(map(tuple, await pg.evaluate(ETIQUETAS))), sorted([(nomes["sal-001"], "com Beto"), (nomes["coz-001"], "com Carla")]), "a etiqueta na linha")
    g = pg.locator(".sf-grupo", has=pg.locator('[data-input="search-emp"]'))
    r.eq((await g.locator(".sf-t").inner_text(), await g.locator(".pk").all_inner_texts()), ("Mostrar", ["Todos os itens", "Emprestados"]), "o filtro aparece com algum emprestado")
    await g.locator(".pk", has_text="Emprestados").click()
    await pg.wait_for_function("() => document.querySelectorAll('#results .irow').length === 2")
    r.check("emp=1" in pg.url, f"o endereço guarda o filtro ({pg.url})")
    await pg.click("#filtros-h")
    r.eq((await pg.inner_text("#filtros-h .filtros-val")).strip(), "· Emprestados", "fechado, os Filtros dizem")
    await pg.click("#filtros-h")
    await pg.locator('.sf-grupo:has([data-input="search-room"]) .pk', has_text="Quarto").first.click()
    await pg.wait_for_selector("text=Nenhum item com esses filtros")
    await pg.click('#results [data-act="search-reset"]')
    await pg.wait_for_function("() => document.querySelectorAll('#results .irow').length > 2")
    r.check("emp=" not in pg.url, "o Limpar filtros limpa este também")
    await r.open(pg, "#/buscar?q=carla", "#results .irow")
    r.eq([x[0] for x in await pg.evaluate(ETIQUETAS)], [nomes["coz-001"]], "a busca acha pelo nome da pessoa")

    # -- o Devolvido, com o Desfazer; sem nenhum, o filtro some e a lista volta inteira
    await r.open(pg, "#/i/sal-001", '[data-slot="item-emp"]')
    await pg.route("**/api/items/sal-001", lambda rt: rt.fulfill(status=500, json={"error": "O disco está cheio."}) if rt.request.method == "PUT" else rt.continue_())
    await pg.click('[data-act="item-devolvido"]')
    await aviso("O disco está cheio.")
    r.eq((emp("sal-001")[0], await pg.locator('[data-slot="item-emp"]').count()), ("Beto", 1), "não gravou: continua com quem está")
    await pg.unroute("**/api/items/sal-001")
    await pg.click('[data-act="item-devolvido"]')
    await aviso("Devolvido")
    r.eq((emp("sal-001"), await pg.locator('[data-slot="item-emp"]').count()), ((None, None), 0), "devolvido: o bloco sai da ficha")
    antes = dia if hoje.day > 1 else hoje
    await pg.locator(".toast", has_text="Devolvido").locator("button").click()
    await pg.wait_for_selector('[data-slot="item-emp"]')
    r.eq(emp("sal-001"), ("Beto", antes.isoformat()), "o Desfazer volta a pessoa e o dia")
    r.api("PUT", "api/items/sal-001", {"lentTo": ""})
    await r.open(pg, "#/itens?emp=1", "#results .irow")
    r.eq(await pg.locator("#results .irow").count(), 1, "um só emprestado")
    r.api("PUT", "api/items/coz-001", {"lentTo": ""})
    await pg.reload()
    await pg.wait_for_function("() => document.querySelectorAll('#results .irow').length > 2")
    r.eq(await pg.locator('[data-input="search-emp"]').count(), 0, "ninguém com nada: sem o filtro, com a lista inteira")

    # -- levado para os Consumíveis, o Desfazer devolve também o que não vale lá
    cons = r.api("POST", "api/rooms", {"kind": "consumiveis"})["room"]["id"]
    r.api("PUT", "api/items/sal-003", {"lentTo": "Carla", "sale": {"price": 40}})
    era = item("sal-003")
    await r.open(pg, "#/i/sal-003", '[data-slot="item-emp"]')
    await pg.click('dialog.sheet [data-act="item-move"]')
    await pg.wait_for_selector("#mv-room", state="attached")
    await pg.evaluate("(v) => { const s = document.querySelector('#mv-room'); s.value = v; s.dispatchEvent(new Event('change', { bubbles: true })); }", cons)
    await pg.click("dialog.modal [data-ok]")
    await aviso("Movido para Consumíveis")
    foi = item("sal-003")
    r.eq((foi["room"], "lentTo" in foi, "sale" in foi), (cons, False, False), "um consumível não se empresta nem se vende")
    await pg.locator(".toast", has_text="Movido para Consumíveis").locator("button").click()
    for _ in range(40):
        if item("sal-003")["room"] == "sala":
            break
        await pg.wait_for_timeout(100)
    sem = lambda i: {k: v for k, v in i.items() if k not in ("updatedAt", "updatedBy")}  # noqa: E731
    r.eq(sem(item("sal-003")), sem(era), "o Desfazer devolve o item como era")
    r.api("PUT", "api/items/sal-003", {"lentTo": "", "sale": False})

    # -- o outro aparelho mudou o item: o Carregar a versão atual traz todos os campos
    await editar("sal-004")
    await pg.fill("#f-name", "Meu nome")
    r.api("PUT", "api/items/sal-004", {"brand": "Marca X", "model": "AB123", "lentTo": "Ana", "lentAt": hoje.isoformat(), "flag": "Riscado"})
    await pg.click('dialog[open] [data-ed="save"]')
    await pg.click('[data-ed="theirs"]')
    v = await pg.evaluate("() => { const f = document.querySelector('form[data-ed-form]'); return [f.name.value, f.brand.value, f.model.value, f.lentTo.value, f.flag.value]; }")
    r.eq(v, [nomes["sal-004"], "Marca X", "AB123", "Ana", "Riscado"], "a versão atual, com a marca, o modelo e o emprestado")
    await salvar()
    it = item("sal-004")
    r.eq((it["brand"], it["model"], it["lentTo"], it["flag"]), ("Marca X", "AB123", "Ana", "Riscado"), "e salvar não apaga o que o outro escreveu")

    # -- o Adicionar e abrir outro deixa a marca e o modelo vazios também na tela
    await r.open(pg, "#/c/sala", ".irow")
    await pg.click('#tabbar [data-act="add-menu"]')
    await pg.wait_for_selector('#f-name, dialog[open] [data-go="item"]')
    if await pg.locator('[data-go="item"]').count():
        await pg.click('[data-go="item"]')
    await pg.wait_for_selector("#f-name")
    r.eq(await pg.evaluate(CAMPO), None, "no item novo, sem o Emprestado para")
    await pg.fill("#f-name", "Vaso de exemplo")
    await pg.click("#f-marca-l")
    await pg.fill("#f-brand", "Marca Y")
    await pg.fill("#f-model", "V1")
    await pg.click('[data-ed="again"]')
    await aviso("Adicionado. Pode adicionar o próximo.")
    r.eq(await pg.evaluate("() => { const f = document.querySelector('form[data-ed-form]'); return [f.name.value, f.brand.value, f.model.value]; }"), ["", "", ""], "a janela fica limpa")
    await ctx.close()

    # -- o desenho: a etiqueta inteira, um nome comprido e um item à venda; também em Bens e no cômodo
    r.api("PUT", "api/items/sal-001", {"lentTo": "Beto", "lentAt": hoje.isoformat()})
    r.api("PUT", "api/items/sal-002", {"lentTo": COMPRIDO, "lentAt": (hoje - timedelta(days=400)).isoformat(), "sale": {"price": 50}})
    bens = r.api("POST", "api/rooms", {"kind": "bens"})["room"]["id"] if not any(x.get("kind") == "bens" for x in r.data()["rooms"]) else next(x["id"] for x in r.data()["rooms"] if x.get("kind") == "bens")
    r.api("POST", "api/items", {"room": bens, "name": "Carro hatch", "cat": "veiculos", "value": 30000})
    carro = next(i["id"] for i in r.data()["items"] if i["name"] == "Carro hatch")
    r.api("PUT", f"api/items/{carro}", {"lentTo": "Carla"})
    for tam, tema in (("c390", "light"), ("estreito", "dark"), ("t1000", "light"), ("pc", "dark"), ("pc", "light")):
        ctx, pg = await r.page(b, tam, tema, accent="ouro")
        for onde, n in (("#/itens?emp=1", 3), ("#/c/sala", 3), ("#/bens", 1)):
            await r.open(pg, onde, ".emp-tag")
            ls = await pg.evaluate(LINHAS)
            r.eq(len(ls), n, f"{tam} {tema} {onde}: as etiquetas")
            r.check(all(not x["fora"] and x["alto"] <= 24 for x in ls) and sum(x["cortada"] for x in ls) <= 1 and all(x["z"] is None or x["z"] >= 60 for x in ls),
                    f"{tam} {tema} {onde}: a etiqueta dentro da linha, e o que vem depois com lugar ({ls})")
            r.check(await pg.evaluate(OVERFLOW), f"{tam} {tema} {onde}: sem rolagem para o lado")
        c = await pg.evaluate(CONTRASTE, [".emp-tag span"])
        r.check(all(x and x >= 4.5 for x in c), f"{tam} {tema}: contraste da etiqueta ({c})")
        await r.open(pg, "#/i/sal-002", '[data-slot="item-emp"]')
        velho = (hoje - timedelta(days=400)).strftime("%d/%m/%Y")
        r.eq(" ".join((await pg.inner_text('[data-slot="emp-l"]')).split()), f"Com {COMPRIDO} desde {velho}", f"{tam} {tema}: de outro ano, com o ano")
        m = await pg.evaluate("""() => { const q = (s) => document.querySelector(s).getBoundingClientRect(), b = q('[data-act="item-devolvido"]'), c = q('[data-slot="item-emp"]'); return [Math.round(b.width - c.width), Math.round(b.height)]; }""")
        r.eq(m, [0, 50], f"{tam} {tema}: o Devolvido na largura toda")
        await r.shot(pg, f"ficha-{tam}-{tema}")
        await ctx.close()

    # -- a Conversa sabe que a tela mostra só os emprestados
    ctx, pg = await r.page(b, "c390", "light", sem_csp=True)
    await r.por_dentro(pg, "#/itens?emp=1", "#results .irow")
    tela = await pg.evaluate("INV_T.chatScreen()")
    r.eq([tela["view"], tela["filtros"], tela["total"]], ["itens", "Itens da casa · Emprestados", 3], "a Conversa recebe o filtro e o total")
    await ctx.close()
    await b.close()
    os.remove(central)


main("emprestado", body)
