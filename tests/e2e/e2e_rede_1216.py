"""1.216.0 (a revisão final), o que não carregou: sem conexão, cada cartão, a ficha e as janelas Backups e Versões anteriores dizem o que
houve, com o Tentar de novo embaixo (antes, alguns ficavam em «Carregando…» para sempre ou diziam que não havia nada); quando a conexão
volta, tudo carrega sozinho; o app que não responde diz isso; o erro que não é de conexão espera o toque; a janela fecha enquanto
carrega. Tudo com dados inventados."""
import json
import os
import tempfile

import e2e_lib
from e2e_lib import OVERFLOW, main

e2e_lib.SIZES.update(c390=(390, 844, True))
SEM, SEM_APP = "Sem conexão com o Home Assistant.", "O InventarIA não respondeu."
# os avisos à vista: a frase, o botão (o nome, a altura, a largura dele e a do lugar) e o cartão
AVISOS = """() => [...document.querySelectorAll('#view .nao-veio, #view .empty[data-volta], dialog[open] .nao-veio')].filter((e) => e.getClientRects().length).map((e) => { const b = e.querySelector('.btn'), q = b.getBoundingClientRect(), c = e.closest('section.panel, .inews, dialog');
  return { frase: e.querySelector('p, h2').textContent, letra: getComputedStyle(e.querySelector('p, h2')).fontSize, botao: b.textContent.trim(), icone: !!b.querySelector('svg'), alto: Math.round(q.height), larg: Math.round(q.width), lugar: Math.round(e.getBoundingClientRect().width),
    onde: ((c && c.querySelector('h2, h3, .inews-h')) || document.querySelector('.page-title, h1') || {}).textContent }; })"""
CARREGANDO = "() => [...document.querySelectorAll('#view .panel p, #view .skel, #view .skel-l')].filter((e) => e.getClientRects().length && (/Carregando/.test(e.textContent) || /skel/.test(e.className))).length"
# a tela e os cartões que precisam do servidor
TELAS = [
    ("#/config/integracoes", ["Memória da IA", "Uso da IA", "Google Cloud Vision", "SerpApi", "SI5 Global"]),
    ("#/config/dados", ["Backup na pasta share"]),
    ("#/config/opcoes", ["Novidades", "Apps do celular", "Apps do computador"]),
    ("#/pesquisas/novidades", ["Equipamentos", "Apps do celular", "Apps do computador"]),
    ("#/pesquisas/recursos", ["Eletrônicos"]),
    ("#/pesquisas/mercado", ["Eletrônicos"]),
    ("#/pesquisas/recalls", ["Recalls dos itens"]),
    ("#/pesquisas/manuais", ["Manuais dos itens"]),
    ("#/pesquisas/pareceres", ["Consumíveis"]),
]


async def cai(rota):
    await rota.abort()


async def body(r, p):
    # a busca com fonte ligada (as abas Recalls e Manuais), o EconomIA e o MemorIA de mentira, que não respondem
    env = {}
    for var, dado in (("INV_CENTRAL", {"versao": 1, "buscar": {"modelo": "gemini-2.5-flash", "rota": "/api/central/buscar"}}),
                      ("INV_ECONOMIA", {"app": "economia", "nome": "EconomIA", "chave": "x" * 40, "compras": "/api/integracao/compras"}),
                      ("INV_MEMORIA", {"app": "memoria", "nome": "MemorIA", "chave": "x" * 40, "anotacoes": "/api/integracao/anotacoes", "painel": "/app/memoria_dev"})):
        env[var] = os.path.join(tempfile.mkdtemp(prefix="inv-e2e-rede-"), "integracao.json")
        with open(env[var], "w", encoding="utf-8") as f:
            json.dump({**dado, "url": "http://127.0.0.1:9", "ip_url": None}, f)
    r.start(search=False, env=env)
    r.api("PUT", "api/settings", {"consumiveis": True, "correria": True, "memoria": True, "news": True, "news_every": 7, "news_aviso": True, "news_apps": True, "news_pc": True})
    cons = r.api("POST", "api/rooms", {"kind": "consumiveis"})["room"]["id"]
    sab = r.api("POST", "api/items", {"room": cons, "name": "Sabonete Aurora", "cat": "c-higiene", "dur": 30})["item"]["id"]
    b = await r.browser(p)
    for tam, tema in (("estreito", "light"), ("c390", "dark"), ("pc", "light")):
        cel = tam != "pc"
        ctx, pg = await r.page(b, tam, tema)
        await r.open(pg, "#/", ".tag")
        await pg.route("**/api/**", cai)

        async def confere(tag, quais, volta=True):
            await pg.wait_for_function("(n) => [...document.querySelectorAll('.nao-veio, .empty[data-volta]')].filter((e) => e.getClientRects().length).length >= n", arg=len(quais), timeout=8000)
            await pg.wait_for_timeout(250)
            ms = await pg.evaluate(AVISOS)
            faltam = [q for q in quais if not any(q in (m["onde"] or "") for m in ms)]
            r.check(not faltam and all(m["frase"] == SEM and m["botao"] == "Tentar de novo" and m["icone"] and m["alto"] == 50 for m in ms), f"{tag}: a frase e o Tentar de novo em cada um ({faltam or [m['onde'] for m in ms]})")
            r.check(all(abs(m["larg"] - m["lugar"]) <= 1 if cel else m["larg"] <= 280 for m in ms), f"{tag}: o botão na largura {'toda do cartão' if cel else 'dele'} ({[(m['larg'], m['lugar']) for m in ms]})")
            r.eq([await pg.evaluate(CARREGANDO), await pg.evaluate(OVERFLOW)], [0, True], f"{tag}: nada fica em Carregando, nem passa da largura")

        for tela, quais in TELAS:
            await pg.evaluate("(h) => { location.hash = h; }", tela)
            await confere(f"[{tam}] {tela}", quais)
        await r.shot(pg, f"sem-conexao-{tam}")
        # a volta: sem tocar em nada, os cartões carregam
        await pg.evaluate("location.hash = '#/pesquisas/recursos'")
        await confere(f"[{tam}] os Recursos", ["Eletrônicos"])
        await pg.unroute("**/api/**", cai)
        await pg.wait_for_function("() => !document.querySelector('#view .nao-veio') && document.querySelector('#view .nlist > li')", timeout=15000)
        r.check(True, f"[{tam}] a conexão voltou: a lista carrega sozinha")

        # a ficha: as compras do consumível e as anotações do item
        for ficha, url, nome, slot in ((sab, "**/api/economia/compras?*", "Compras no EconomIA", "compras-lista"), ("sal-001", "**/api/memoria/**", "Anotações no MemorIA", "item-anotacoes")):
            await pg.route(url, cai)
            await r.open(pg, f"#/i/{ficha}", f'dialog.sheet [data-slot="{slot}"] .nao-veio')
            ms = [m for m in await pg.evaluate(AVISOS) if m["frase"] == SEM]
            r.check([(m["botao"], m["alto"], m["icone"]) for m in ms] == [("Tentar de novo", 50, True)] and await pg.evaluate(OVERFLOW), f"[{tam}] a ficha, {nome}: a frase e o Tentar de novo ({ms})")
            await pg.unroute(url, cai)
            await pg.click(f'dialog.sheet [data-slot="{slot}"] .nao-veio .btn')
            await pg.wait_for_function("([s, t]) => { const e = document.querySelector(`dialog.sheet [data-slot=\"${s}\"]`); return e && !e.textContent.includes(t) && !/Carregando/.test(e.textContent); }", arg=[slot, SEM], timeout=15000)
            r.check(True, f"[{tam}] a ficha, {nome}: o Tentar de novo pergunta outra vez")

        # as janelas: abrem, dizem o que houve, carregam pelo botão, e o X vale enquanto carregam
        await r.open(pg, "#/config/dados", '[data-act="backups"]')
        for ato, url, nome in (("backups", "**/api/backups", "Backups"), ("versions", "**/api/history", "Versões anteriores")):
            await pg.route(url, cai)
            await pg.click(f'#view [data-act="{ato}"]')
            await pg.wait_for_selector("dialog[open] .nao-veio")
            await pg.wait_for_timeout(500) # a janela termina de abrir
            m = (await pg.evaluate(AVISOS))[-1]
            r.eq([m["frase"], m["botao"], m["alto"]], [SEM, "Tentar de novo", 50], f"[{tam}] {nome} sem conexão: a frase e o Tentar de novo")
            await pg.unroute(url, cai)
            await pg.click("dialog[open] .nao-veio .btn")
            await pg.wait_for_selector("dialog[open] .nao-veio", state="detached", timeout=8000)
            r.check(await pg.locator("dialog[open] .dlg-b :is(li, p)").count() > 0, f"[{tam}] {nome}: o Tentar de novo carrega a lista")
            await pg.click("dialog[open] .dlg-h [data-x]")
            await pg.wait_for_selector("dialog[open]", state="detached")

            async def demora(rota):
                await pg.wait_for_timeout(1500)
                await rota.continue_()
            await pg.route(url, demora)
            await pg.click(f'#view [data-act="{ato}"]')
            await pg.wait_for_selector("dialog[open] .dlg-h [data-x]")
            await pg.click("dialog[open] .dlg-h [data-x]")
            await pg.wait_for_selector("dialog[open]", state="detached", timeout=1200)
            r.check(True, f"[{tam}] {nome}: o X fecha enquanto carrega")
            await pg.wait_for_timeout(1600)
            await pg.unroute(url, demora)
        await ctx.close()

    # -- o app que não responde (o Home Assistant de pé e o InventarIA reiniciando) abre sozinho na volta
    ctx, pg = await r.page(b, "c390", "light")

    async def fora(rota):
        await rota.fulfill(status=502, content_type="text/html", body="<h1>502</h1>")
    await pg.route("**/api/**", fora)
    await r.open(pg, "#/", "#view .empty")
    m = (await pg.evaluate(AVISOS))[0]
    r.eq([m["frase"], m["botao"], await pg.locator("#view .empty p").count()], [SEM_APP, "Tentar de novo", 0], "o app reiniciando: O InventarIA não respondeu")
    await pg.unroute("**/api/**", fora)
    await pg.wait_for_selector(".tag", timeout=15000)
    r.check(True, "o app voltou: o Agora abre sozinho")

    # -- uma página no lugar dos dados (o Home Assistant responde 200 com a tela dele): a mesma frase, e não um erro do programa
    async def pagina(rota):
        await rota.fulfill(status=200, content_type="text/html", body="<h1>Home Assistant</h1>")
    await pg.route("**/api/**", pagina)
    await r.open(pg, "#/", "#view .empty")
    m = (await pg.evaluate(AVISOS))[0]
    r.eq([m["frase"], m["botao"]], [SEM_APP, "Tentar de novo"], "uma página no lugar dos dados: O InventarIA não respondeu")
    await pg.unroute("**/api/**", pagina)
    await pg.wait_for_selector(".tag", timeout=15000)
    r.check(True, "e o Agora abre sozinho na volta")

    # -- o erro que não é de conexão: a mensagem dele, e só o toque tenta de novo
    n = []

    async def ruim(rota):
        n.append(1)
        await rota.fulfill(status=500, content_type="application/json", body='{"error": "Não consegui ler a pasta."}')
    await pg.route("**/api/backups", ruim)
    await r.open(pg, "#/config/dados", '[data-slot="backups"] .nao-veio')
    r.eq([(await pg.text_content('[data-slot="backups"] .nao-veio p')).strip(), await pg.locator("#view [data-volta]").count()], ["Não consegui ler a pasta.", 0], "outro erro: a mensagem do app, sem tentar sozinho")
    antes = len(n)
    await pg.wait_for_timeout(5600)
    r.eq(len(n), antes, "nenhum pedido a mais enquanto ninguém toca")
    await pg.unroute("**/api/backups", ruim)
    await pg.click('[data-slot="backups"] .nao-veio .btn')
    await pg.wait_for_selector('[data-slot="backups"] .nao-veio', state="detached", timeout=8000)
    r.check(True, "o Tentar de novo carrega o cartão")

    # -- um cartão sem conexão e uma chave escrita noutro, ainda não salva: nada recarrega sozinho por cima dela
    await pg.route("**/api/ai/usage", cai)
    await r.open(pg, "#/config/integracoes", '[data-slot="usage"] [data-volta]')
    await pg.wait_for_selector("#si5-key")
    await pg.fill("#si5-key", "chave-inventada-1")
    await pg.unroute("**/api/ai/usage", cai)
    await pg.wait_for_timeout(11000)
    r.eq([await pg.input_value("#si5-key"), await pg.locator('[data-slot="usage"] [data-volta]').count()], ["chave-inventada-1", 1], "com uma chave por salvar, o cartão espera o toque, e a chave continua no campo")
    await pg.fill("#si5-key", "")
    await pg.wait_for_selector('[data-slot="usage"] [data-volta]', state="detached", timeout=15000)
    r.check(True, "sem nada por salvar, o cartão carrega sozinho")

    # -- salvar sem conexão: a frase inteira
    await r.open(pg, "#/comodos", ".ilist.rooms")
    await pg.click('[data-act="room-edit"][data-room="sala"]')
    await pg.wait_for_selector("#re-name")
    await pg.fill("#re-name", "Sala grande")
    await pg.route("**/api/rooms/**", cai)
    await pg.click("dialog[open] .dlg-f .primary, dialog[open] .dlg-f [data-ok]")
    await pg.wait_for_function("(t) => [...document.querySelectorAll('dialog[open] .err, dialog[open] .formerr, .toast')].some((e) => e.textContent.includes(t))", arg=f"{SEM} Tente de novo.", timeout=8000)
    r.eq(await pg.input_value("#re-name"), "Sala grande", "salvar sem conexão: a frase com o Tente de novo, e o que foi escrito continua")
    await ctx.close()
    await b.close()


main("rede_1216", body)
