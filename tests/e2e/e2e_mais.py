"""Mais é um menu (Bens, Gráficos, Pesquisas da IA, Categorias, Relatório, Configurações, Sobre), com Voltar e os endereços antigos; Mais › Configurações › Dados: abas,
exportar (CSV, JSON, ZIP), backup na pasta share, versões anteriores, importar; botões do mesmo tamanho e alinhados."""
import csv
import io
import json
import os
import re
import zipfile

from e2e_lib import OVERFLOW, TMP, main

# botões e seleções das linhas de Mais: 280 × 50 (1.45: a altura da família) e com a borda direita alinhada (ou a largura toda, no celular estreito)
# cada botão: largura, altura, a folga até a direita da linha dele e a largura de dentro da linha (1.60.0: os da IA ficam no
# quadro de Usar IA, mais estreito que o cartão)
BUTTONS = """(() => [...document.querySelectorAll('.more-panel .opts .oa > .btn:not(.icon), .more-panel .opts .oa > .select')]
  .filter(e => e.offsetParent).map(e => { const b = e.getBoundingClientRect(), li = e.closest('li'), r = li.getBoundingClientRect(), st = getComputedStyle(li);
    return [Math.round(b.width), Math.round(b.height), Math.round(r.right - parseFloat(st.paddingRight) - b.right), Math.round(r.width - parseFloat(st.paddingLeft) - parseFloat(st.paddingRight))]; }))()"""


async def tab(pg, k):
    await pg.click(f'.more-tabs [data-tab="{k}"]')
    await pg.wait_for_selector(f'#mt-{k}[aria-selected="true"]')
    await pg.wait_for_timeout(500)


async def body(r, p):
    r.start(search=False)
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "dark", accent="azul")

    # Mais: um menu
    await r.open(pg, "#/", ".tag")
    await pg.click('.tabbar a[data-tab="data"]')
    await pg.wait_for_selector(".menu-list")
    r.eq((await pg.text_content(".page-title")).strip(), "Mais", "a aba Mais abre um menu")
    rows = await pg.evaluate("[...document.querySelectorAll('.menu-row')].map(a => [a.querySelector('b').textContent, a.getAttribute('href')])")
    r.eq(rows, [["Cômodos", "#/comodos"], ["Bens", "#/bens"], ["Vendas", "#/vendas"], ["Gráficos", "#/graficos"], ["Pesquisas da IA", "#/pesquisas"], ["Categorias", "#/categorias"], ["Relatório", "#/relatorio"], ["Configurações", "#/config"], ["Sobre", "#/sobre"]],
         "com Cômodos (1.155.0: a barra tem os Itens), Bens, Vendas (1.115.0), Gráficos, Pesquisas da IA (1.107.0, antes Novidades), Categorias, Relatório, Configurações e, por último, Sobre")
    r.eq(await pg.locator("#view .more-tabs").count(), 0, "sem as abas de configurações no menu")
    r.eq(await pg.get_attribute('.tabbar a[data-tab="data"]', "aria-current"), "page", "a aba Mais fica marcada")
    hs = await pg.evaluate("[...document.querySelectorAll('.menu-row')].map(a => Math.round(a.getBoundingClientRect().height))")
    r.check(min(hs) >= 64 and max(hs) - min(hs) <= 24, f"linhas grandes, fáceis de tocar ({hs})")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    await r.shot(pg, "menu")
    for title, href, wait in (("Gráficos", "#/graficos", ".kpis"), ("Pesquisas da IA", "#/pesquisas", "#p-news"), ("Categorias", "#/categorias", "#p-cats"),
                              ("Relatório", "#/relatorio", ".report"), ("Configurações", "#/config", ".more-tabs"), ("Sobre", "#/sobre", ".about")):
        await pg.click(f'.menu-row[href="{href}"]')
        await pg.wait_for_selector(wait, timeout=8000)
        r.check(pg.url.endswith(href), f"{title} abre a sua tela ({href})")
        r.eq(await pg.get_attribute('.tabbar a[data-tab="data"]', "aria-current"), "page", f"{title}: a aba Mais continua marcada")
        # 1.155.0: o Relatório também com o título, o nome da linha do Mais
        r.eq((await pg.text_content(".page-title")).strip(), "Relatório" if href == "#/relatorio" else title, f"{title}: com o título")
        r.check(await pg.locator('.uplink[href="#/mais"]').count() == 1, f"{title}: com o link de volta para Mais")
        await pg.go_back()
        await pg.wait_for_selector(".menu-list")
    r.check(True, "Voltar volta ao menu")
    # 1.186.0 (o dono: "O nome resolvia lá embaixo deve ficar com ia colorido igual o correria, vale para todos os apps")
    cores = await pg.evaluate("""() => { const c = s => getComputedStyle(document.querySelector(s)).color;
      return [document.querySelector('#view .foot b').textContent, c('#view .foot b .ia'), c('.brand-word span'), c('#view .foot b')]; }""")
    r.check(cores[0] == "InventarIA" and cores[1] == cores[2] and cores[1] != cores[3], f"o «IA» do rodapé na cor da marca: {cores}")
    await pg.click('.menu-row[href="#/config"]')
    await pg.wait_for_selector(".more-tabs")
    await pg.click('.uplink[href="#/mais"]')
    await pg.wait_for_selector(".menu-list")
    r.check(True, "o link Mais, no alto, volta ao menu")

    # endereços antigos: Mais com abas
    for old, new in (("#/mais/integracoes", "#/config"), ("#/config/integracoes", "#/config"), ("#/mais/opcoes", "#/config/opcoes"), ("#/mais/novidades", "#/pesquisas/novidades"), ("#/novidades", "#/pesquisas/novidades"), ("#/dados", "#/config/dados"), ("#/mais/dados", "#/config/dados")):
        await pg.goto("about:blank")
        await pg.goto(r.base + old)
        await pg.wait_for_selector(".more-tabs, #p-news", timeout=8000)
        r.check(pg.url.endswith(new), f"o endereço antigo {old} vira {new}")

    await r.open(pg, "#/config", ".more-tabs")
    r.eq((await pg.text_content(".page-title")).strip(), "Configurações", "Configurações com o título")
    tabs = await pg.evaluate("[...document.querySelectorAll('.more-tabs [role=tab]')].map(t => t.textContent.trim())")
    r.eq(tabs, ["Integrações", "Dados", "Aparência", "Opções"], "as quatro abas na ordem da família, sem Novidades")
    r.eq(await pg.get_attribute(".more-tabs [aria-selected=true]", "id"), "mt-integracoes", "Configurações abre em Integrações")
    r.eq(await pg.locator('#view a[href="#/relatorio"]').count(), 0, "o Relatório fica no menu, não em Dados")
    r.eq(await pg.locator(".page-sub").count(), 0, "1.122.0: sem a linha embaixo do título")
    r.eq(await pg.locator("#view .foot").count(), 0, "1.122.4: nada embaixo das Configurações")
    for k in ("dados", "aparencia", "opcoes", "integracoes"):
        await tab(pg, k)
        r.check(pg.url.endswith("#/config" if k == "integracoes" else f"#/config/{k}"), f"aba {k} no endereço")
        sizes = await pg.evaluate(BUTTONS)
        if k in ("aparencia", "opcoes", "dados"):  # tema e cor: botões de escolha; Opções: só a chave das zonas; Dados: o padrão da família (e2e_backups)
            continue
        # 1.51.0: no celular, na largura do cartão (o padrão da família); a partir de 1000 px, 280 px
        cel = await pg.evaluate("innerWidth < 1000")
        r.check(sizes and all((abs(w - larg) <= 2 if cel else w == 280) and h == 50 for w, h, _, larg in sizes), f"[{k}] botões {'na largura do cartão' if cel else '280'}×50 ({sizes})")
        r.check(all(abs(x) <= 1 for _, _, x, _ in sizes), f"[{k}] alinhados pela direita ({sorted({x for _, _, x, _ in sizes})})")
        r.check(await pg.evaluate(OVERFLOW), f"[{k}] sem rolagem para o lado")
        await r.shot(pg, f"aba-{k}", full_page=True)
    # 1.61.0: toda seção contrai e expande no cabeçalho, com a seta; o aparelho lembra a que ficou fechada
    await tab(pg, "opcoes")
    secs = await pg.evaluate("[...document.querySelectorAll('.more-panel > section.panel')].map(s => [s.id, !!s.querySelector(':scope > h2 .fold-ic'), s.querySelector(':scope > h2').getAttribute('aria-expanded')])")
    r.check(secs and all(x[1] and x[2] == "true" for x in secs), f"cada seção com a seta, aberta de início ({secs})")
    alvo = secs[0][0]
    await pg.click(f"#{alvo} > h2")
    fech = await pg.evaluate(f"(s => [s.classList.contains('fechada'), [...s.children].filter(c => c.tagName !== 'H2').every(c => !c.getClientRects().length), s.querySelector('h2').getAttribute('aria-expanded')])(document.getElementById('{alvo}'))")
    r.eq(fech, [True, True, "false"], "um toque no cabeçalho fecha a seção (só o cabeçalho fica)")
    await pg.reload()
    await pg.wait_for_selector(f"#{alvo}")
    r.check(await pg.evaluate(f"document.getElementById('{alvo}').classList.contains('fechada')"), "fechada continua fechada (o aparelho lembra)")
    await pg.click(f"#{alvo} > h2")
    r.check(not await pg.evaluate(f"document.getElementById('{alvo}').classList.contains('fechada')"), "outro toque abre")
    # teclado nas abas
    await pg.focus("#mt-integracoes")
    await pg.keyboard.press("ArrowRight")
    await pg.wait_for_timeout(400)
    r.check(pg.url.endswith("#/config/dados"), "seta para a direita troca de aba")
    await tab(pg, "dados")
    await ctx.close()

    # celular estreito: tudo cabe
    ctx, pg = await r.page(b, "estreito", "light")
    await r.open(pg, "#/config", ".more-tabs")
    for k in ("integracoes", "dados", "aparencia", "opcoes"):
        await tab(pg, k)
        sizes = await pg.evaluate(BUTTONS)
        r.check(all(h == 50 and abs(w - larg) <= 2 for w, h, _, larg in sizes), f"[estreito {k}] botões na largura da linha ({sizes})")
        r.check(await pg.evaluate(OVERFLOW), f"[estreito {k}] sem rolagem para o lado")
    await r.shot(pg, "estreito-dados", full_page=True)
    await ctx.close()

    # exportar
    ctx, pg = await r.page(b, "pc", "light")
    await r.open(pg, "#/config/dados", ".more-tabs")
    got = {}
    for kind in ("csv", "json", "zip"):
        async with pg.expect_download(timeout=30000) as dl:  # um download: o arquivo é feito no servidor e pode passar dos 8 s
            await pg.click(f'[data-act="export"][data-kind="{kind}"]')
        d = await dl.value
        path = os.path.join(TMP, f"export.{kind}")
        await d.save_as(path)
        got[kind] = (d.suggested_filename, path)
    rows = list(csv.reader(io.StringIO(open(got["csv"][1], encoding="utf-8-sig").read()), delimiter=";"))
    r.check(got["csv"][0].endswith(".csv") and len(rows) == 39 and rows[0][:6] == ["Código", "Cômodo", "Zona", "Item", "Marca", "Modelo"] and rows[1][9] == "1800,00", f"CSV: cabeçalho e 38 itens ({got['csv'][0]}, {len(rows)} linhas)")
    js = json.load(open(got["json"][1], encoding="utf-8"))
    r.check(len(js["items"]) == 38 and len(js["rooms"]) == 6, "JSON: todos os itens e cômodos")
    with zipfile.ZipFile(got["zip"][1]) as z:
        names = z.namelist()
    r.check("inventario.json" in names and sum(1 for n in names if n.startswith("photos/")) == 9, f"ZIP: dados e as 9 fotos ({len(names)} arquivos)")
    r.check(await pg.locator(".toast", has_text="Preparando o ZIP").count() == 1, "o ZIP avisa que demora um pouco")

    # backup na pasta share
    await pg.wait_for_selector('[data-act="backup-create"]')
    await pg.click('[data-act="backup-create"]')
    await pg.locator(".toast", has_text="Backup salvo").wait_for(timeout=15000)
    # 1.118.0: a lista na janela Backups (o Ver backups, ao lado do Criar backup)
    await pg.click('[data-act="backups"]')
    await pg.wait_for_selector('dialog[aria-label="Backups"] [data-bk="0"]')
    name = await pg.get_attribute('dialog[aria-label="Backups"] .bk-lista li:first-child .ot span', "title")
    r.check(name and name.endswith(".zip"), f"backup aparece na lista ({name})")
    await r.shot(pg, "backup")
    r.api("POST", "api/items", {"name": "Item depois do backup", "room": "sala"})
    await pg.click('dialog[aria-label="Backups"] [data-bk="0"]')
    await pg.wait_for_selector('[data-r="1"]')
    await pg.click('[data-r="1"]')
    await pg.locator(".toast", has_text="Backup restaurado").wait_for(timeout=15000)
    r.check(r.item_named("Item depois do backup") is None and len(r.data()["items"]) == 38, "Restaurar volta ao backup")
    # 1.122.0: sem a linha embaixo do título; o Início diz quantos itens (o Procurar entre N itens), sem carregar de novo
    await pg.evaluate("location.hash = '#/'")
    q = pg.locator('[data-input="home-q"]')
    await q.wait_for()
    r.eq(await q.get_attribute("aria-label"), "Procurar entre 38 itens", "a tela já mostra o restaurado")
    await pg.go_back()
    await pg.wait_for_selector('[data-act="versions"]')

    # versões anteriores
    await pg.click('[data-act="versions"]')
    await pg.wait_for_selector("dialog .versions li", timeout=8000)
    rows = await pg.evaluate("[...document.querySelectorAll('dialog .versions li .ot span')].map(e => e.textContent)")
    r.check(any("antes de restaurar" in x for x in rows), f"a versão de antes de restaurar ({rows})")
    datas = await pg.evaluate("[...document.querySelectorAll('dialog .versions li .ot b')].map(e => e.textContent)")
    r.check(datas and all(re.fullmatch(r"\d\d/\d\d/\d{4} às \d\d:\d\d", x) for x in datas), f"1.216.0: a data como nos Backups ({datas[:2]})")
    r.check(await pg.evaluate("[...document.querySelectorAll('dialog .versions li')].every((li) => li.querySelector('.btn').getBoundingClientRect().left >= li.querySelector('.ot').getBoundingClientRect().right - 1)"), "e o Restaurar ao lado dela")
    await r.shot(pg, "versoes")
    await pg.click('dialog .versions [data-ver="0"]')
    await pg.wait_for_selector('[data-r="1"]')
    await pg.click('[data-r="1"]')
    await pg.locator(".toast", has_text="Versão restaurada").wait_for(timeout=15000)
    r.check(r.item_named("Item depois do backup") is not None, "Restaurar a versão traz o item de volta")

    # importar o ZIP exportado (troca o inventário, com confirmação)
    r.api("DELETE", f"api/items/{r.data()['items'][0]['id']}")
    async with pg.expect_file_chooser() as fc:
        await pg.click('[data-act="import-file"]')
    await (await fc.value).set_files(got["zip"][1])
    await pg.wait_for_selector('[data-r="1"]', timeout=15000)
    r.check("Trocar o inventário atual" in await pg.text_content("dialog[open]:last-of-type"), "importar pergunta antes de trocar")
    await r.shot(pg, "importar-confirmar")
    await pg.click('[data-r="1"]')
    await pg.locator(".toast", has_text="Inventário importado: 38 itens em 6 cômodos").wait_for(timeout=20000)
    r.eq(len(r.data()["items"]), 38, "importado")
    r.check(pg.url.endswith("#/"), f"depois de importar, vai para o Início ({pg.url.split('#')[-1]})")

    # arquivo errado
    bad = os.path.join(TMP, "lista.txt")
    with open(bad, "w") as f:
        f.write("não é backup")
    await r.open(pg, "#/config/dados", ".more-tabs")
    async with pg.expect_file_chooser() as fc:
        await pg.click('[data-act="import-file"]')
    await (await fc.value).set_files(bad)
    t = pg.locator(".toast", has_text="não é um backup")
    await t.wait_for(timeout=5000)
    r.check(True, "arquivo que não é backup: aviso, nada muda")

    # Dados na ordem da família, com Começar do zero no fim: apaga tudo só depois de confirmar, com uma versão antes
    secs = await pg.evaluate("[...document.querySelectorAll('#mp .panel > h2')].map(h => h.textContent.trim())")
    r.eq(secs, ["Exportar", "Backup na pasta share", "Apagados", "Importar", "Versões anteriores", "Onde ficam os dados", "Começar do zero"], "Dados: as seções na ordem da família")
    r.eq((await pg.text_content("#p-zero .lead")).strip(), "Apaga os cômodos, os itens, os bens, os consumíveis e as vendas. As configurações ficam. Antes, o app guarda uma cópia em Versões anteriores.",
         "Começar do zero diz o que apaga, o que fica e que uma cópia fica em Versões anteriores")
    r.eq((await pg.text_content("#p-history .lead")).strip(), "O app guarda uma cópia sozinho enquanto você usa e antes de importar, restaurar ou começar do zero.",
         "1.186.0: Versões anteriores diz quando o app guarda uma cópia")
    n0 = len(r.data()["items"])
    await pg.click('[data-act="erase-all"]')
    await pg.wait_for_selector('[data-r="1"]')
    dlg = pg.locator("dialog[open]:last-of-type")
    r.eq((await dlg.locator("h2").text_content()).strip(), "Apagar tudo?", "pergunta antes")
    body = " ".join((await dlg.locator(".dlg-b").inner_text()).split())
    r.check(body.startswith(f"Saem 6 cômodos, {n0 - 3} itens e 3 bens.") or body.startswith(f"Saem 6 cômodos e {n0} itens."), f"com o que sai ({body})")
    r.eq((await dlg.locator('[data-r="1"]').text_content()).strip(), "Apagar tudo", "o botão diz o que faz")
    await r.shot(pg, "apagar-tudo")
    await pg.click('[data-r="0"]')
    await pg.wait_for_timeout(400)
    r.eq(len(r.data()["items"]), n0, "Cancelar não apaga nada")
    await pg.click('[data-act="erase-all"]')
    await pg.click('[data-r="1"]')
    await pg.locator(".toast", has_text="Tudo apagado").wait_for(timeout=8000)
    d = r.data()
    r.eq((d["rooms"], d["items"]), ([], []), "confirmado: sem cômodos nem itens")
    r.check(await pg.is_disabled('[data-act="erase-all"]'), "sem nada, o Apagar tudo fica inativo")
    await pg.click('[data-act="versions"]')
    await pg.wait_for_selector("dialog .versions li", timeout=8000)
    rows = await pg.evaluate("[...document.querySelectorAll('dialog .versions li .ot span')].map(e => e.textContent)")
    r.check(any("antes de apagar tudo" in x for x in rows), f"a versão de antes de apagar tudo ({rows})")
    await pg.click('dialog .versions [data-ver="0"]')
    await pg.wait_for_selector('[data-r="1"]')
    await pg.click('[data-r="1"]')
    await pg.locator(".toast", has_text="Versão restaurada").wait_for(timeout=15000)
    r.eq(len(r.data()["items"]), n0, "restaurar a versão traz tudo de volta")
    await ctx.close()
    await b.close()


main("mais", body)
