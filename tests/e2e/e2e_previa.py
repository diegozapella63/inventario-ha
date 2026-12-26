"""A prévia (tools/build_preview.py): a mesma tela com o servidor imitado em memória, montada com a casa de teste.
Confere que abre, que dá para clicar em tudo e que nada vai para um servidor de verdade."""
import functools
import http.server
import os
import subprocess
import sys
import threading
from datetime import date, timedelta

import e2e_lib
from e2e_lib import OVERFLOW, TMP, helpers, main


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def build() -> str:
    out = os.path.join(TMP, "previa")
    tool = os.path.join(helpers.ROOT, "tools", "build_preview.py")
    subprocess.run([sys.executable, tool, out], check=True, capture_output=True)
    return out


async def body(r, p):
    out = build()
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=out))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    r.base = f"http://127.0.0.1:{srv.server_port}/index.html"
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "dark", accent="coral")
    api = []
    pg.on("request", lambda q: api.append(q.url) if "/api/" in q.url else None)
    await pg.goto(r.base + "#/")
    await pg.wait_for_selector(".tag", timeout=15000)
    r.check("Prévia do app" in await pg.text_content(".pv-note"), "aviso de prévia no alto")
    r.eq(await pg.text_content(".tag-sub"), "38 itens em 6 cômodos", "a casa de teste")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    await r.shot(pg, "inicio")

    # cadastrar um item (fica só na tela)
    await pg.click(".tabbar .plus")
    await pg.click('[data-go="item"]')
    await pg.wait_for_selector("#f-name")
    await pg.fill("#f-name", "Item da prévia")
    await pg.fill("#f-value", "250")
    await pg.click('[data-ed="save"]')
    await pg.wait_for_selector("dialog.modal", state="detached", timeout=8000)
    await pg.locator(".toast", has_text="Item adicionado").wait_for(timeout=4000)
    r.eq(await pg.text_content(".tag-sub"), "39 itens em 6 cômodos", "item novo entra na conta")

    # Falar e Catalogar: exemplos simulados
    await pg.click(".mic-top")
    await pg.wait_for_selector(".voice", timeout=5000)
    r.check("Na prévia, o microfone não grava" in await pg.text_content(".voice-note"), "Falar avisa que é exemplo")
    await pg.click('[data-ct="mic"]')
    await pg.wait_for_timeout(1200)
    await pg.click('[data-ct="mic"]')
    await pg.wait_for_selector(".found li", timeout=10000)
    r.check(await pg.locator(".found li").count() >= 2, "Falar: itens de exemplo para conferir")
    r.eq(await pg.evaluate("[...document.querySelectorAll('.found [data-rf=room]')].map(s => s.value)"), ["cozinha", "cozinha", ""],
         "a IA de exemplo põe cada item no seu cômodo")
    await r.shot(pg, "falar")
    await pg.click('.dlg-h [data-ct="cancel"]')
    await pg.click('[data-r="1"]')
    await pg.goto(r.base + "#/c/quarto")
    await pg.wait_for_selector(".rhead")
    await e2e_lib.adicionar(pg, "catalog")
    await pg.wait_for_selector('[data-ct="roomphoto"]')
    await pg.click('[data-ct="roomphoto"]')
    picker = pg.locator("dialog", has=pg.locator(".pick"))
    # 1.208.0 (o PADROES.md, «Proibido» 6): as fotos e os itens achados com o círculo do Selecionar, não a caixinha do navegador
    circ = """(sel) => [...document.querySelectorAll(sel)].map(w => { const p = w.querySelector('.pk'), i = w.querySelector('input'), s = getComputedStyle(p), r = p.getBoundingClientRect();
      return [Math.round(r.width), Math.round(r.height), s.borderTopLeftRadius, getComputedStyle(i).opacity, i.type]; })"""
    fotos = await pg.evaluate(circ, "dialog .pick .nfce-ck")
    r.check(fotos and all(f == [26, 26, "50%", "0", "checkbox"] for f in fotos), f"fotos: o círculo de 26 px ({fotos[:2]})")
    await picker.locator(".pick label").first.click()
    await picker.locator("[data-ok]").click()
    await pg.click('[data-ct="read"]')
    await pg.wait_for_selector(".found li", timeout=10000)
    r.check(await pg.locator(".inote", has_text="Exemplo simulado da prévia").count() == 1, "Catalogar: exemplo marcado como simulado")
    achados = await pg.evaluate(circ, ".found .nfce-ck")
    r.check(achados and all(f == [26, 26, "50%", "0", "checkbox"] for f in achados), f"itens achados: o círculo de 26 px ({achados[:2]})")
    await pg.check('.fcheck[data-ri="0"]')  # o exemplo do quarto já está cadastrado: vem desmarcado
    r.eq(await pg.evaluate("""(() => { const p = document.querySelector('.found .fcheck[data-ri="0"] + .pk'), t = document.createElement('span'); t.style.color = 'var(--tag)'; document.body.append(t);
      const c = getComputedStyle(t).color; t.remove(); return getComputedStyle(p).backgroundColor === c; })()"""), True, "marcado, o círculo na cor do app")
    await pg.click('[data-ct="add"]')
    await pg.locator(".toast", has_text="adicionado em Quarto").wait_for(timeout=5000)
    r.check(True, "e os itens entram")

    # Buscar na internet: fotos de exemplo
    nophoto = next(i["id"] for i in helpers.fixture_data()["items"] if not i.get("photos"))
    await pg.goto(r.base + f"#/i/{nophoto}")
    await pg.wait_for_selector('dialog.sheet [data-act="web-photo"]', timeout=8000)
    await pg.click('dialog.sheet [data-act="web-photo"]')
    await pg.wait_for_selector(".wgrid .wimg", timeout=15000)
    r.check(await pg.locator(".wgrid .wimg").count() >= 1, "Buscar na internet: fotos de exemplo")
    await pg.click("dialog [data-x]")

    # Novidades: exemplo simulado
    await pg.goto(r.base + "#/i/sal-007")
    await pg.wait_for_selector('dialog.sheet [data-act="item-news"]', timeout=8000)
    await pg.click('dialog.sheet [data-act="item-news"]')
    await pg.wait_for_selector("dialog.sheet .news li", timeout=10000)
    r.check(await pg.locator("dialog.sheet .news li").count() == 3 and "Exemplo simulado da prévia" in await pg.text_content("dialog.sheet .news-foot"),
            "Novidades na ficha: exemplo marcado como simulado")
    await pg.click('dialog.sheet [data-act="sheet-close"]')
    await pg.wait_for_timeout(400)
    await pg.goto(r.base + "#/i/sal-007")
    await pg.wait_for_selector("dialog.sheet .news li", timeout=8000)
    r.check(True, "e continuam lá ao abrir a ficha de novo")
    await pg.click('dialog.sheet [data-act="sheet-close"]')
    await pg.wait_for_timeout(400)

    # Conversar: resposta de exemplo
    await pg.goto(r.base + "#/")
    await pg.wait_for_selector(".chat-top", timeout=8000)
    await pg.click(".chat-top")
    await pg.fill("dialog.chat textarea", "quanto vale a sala?")
    await pg.click('dialog.chat button[type="submit"]')  # no celular, quem envia é o botão
    await pg.wait_for_selector("dialog.chat .msg.ai:not(.typing)", timeout=10000)
    r.check("Exemplo da prévia" in await pg.text_content("dialog.chat .msg.ai"), "Conversar: resposta de exemplo")
    await pg.click("dialog.chat [data-x]")

    # 1.224.0: juntar dois e desfazer; o que é apagado vai para os Apagados e volta; o emprestado aparece na linha
    await pg.goto(r.base + "#/c/sala")
    await pg.click('#zones [data-act="sel-start"]')
    linhas = pg.locator("#zones .irow.selr")
    n = await linhas.count()
    await linhas.nth(0).click()
    await linhas.nth(1).click()
    await pg.click('[data-act="sel-juntar"]')
    await pg.wait_for_selector(".jt .pk.on")
    await pg.click("dialog[open] [data-ok]")
    t = pg.locator(".toast", has_text="Juntados em ")
    await t.wait_for(timeout=5000)
    r.eq(await linhas.count(), n - 1, "Juntar: fica um")
    await t.locator("button").click()
    await pg.wait_for_function("(n) => document.querySelectorAll('#zones .irow.selr').length === n", arg=n)
    r.check(True, "e o Desfazer devolve o outro")
    await pg.click('[data-act="sel-end"]')
    await pg.goto(r.base + "#/i/esc-001")
    await pg.click('dialog.sheet [data-act="item-edit"].primary')
    await pg.click('[data-ed="delete"]')
    await pg.click('[data-r="1"]')
    await pg.wait_for_selector("dialog[open]", state="detached", timeout=8000)
    await pg.goto(r.base + "#/config/dados")
    await pg.click('[data-act="apagados"]')
    await pg.click(".bk-lista.apagados [data-volta]")
    await pg.locator(".toast", has_text="De volta em ").wait_for(timeout=5000)
    await pg.goto(r.base + "#/i/esc-001")
    await pg.wait_for_selector("dialog.sheet h1", timeout=8000)
    r.check(True, "Apagados: o item apagado volta")
    await pg.click('dialog.sheet [data-act="sheet-close"]')
    await pg.wait_for_timeout(400)

    # 1.225.0: conferir um cômodo, terminar e o Achei
    await pg.goto(r.base + "#/c/varanda")
    await pg.click(".rhead-acts .btn")
    await pg.click('[data-act="conf-marca"][data-v="nao"] >> nth=0')
    await pg.click('[data-act="conf-marca"][data-v="aqui"] >> nth=1')
    await pg.click('[data-act="conf-terminar"]')
    await pg.click('dialog[open] [data-r="aqui"]')
    await pg.wait_for_selector("#conf-fim", timeout=5000)
    r.eq((await pg.text_content("#conf-fim .lead"), await pg.locator(".conf-li").count()), ("2 itens estavam aqui.", 1), "Conferir: terminada, com o que não achou")
    await pg.click('[data-act="conf-achei"]')
    await pg.wait_for_selector(".conf-li", state="detached", timeout=5000)
    r.eq(await pg.text_content("#conf-fim .lead"), "Os 3 itens estavam aqui.", "e o Achei")

    # 1.225.0: o Relatório para o seguro, com uma nota em imagem (que fica na memória da prévia); o Baixar PDF explica
    await pg.goto(r.base + "#/config/opcoes")
    await pg.click('#p-anexos [data-input="anx-on"]')
    await pg.wait_for_timeout(300)
    await pg.goto(r.base + "#/i/esc-001")
    async with pg.expect_file_chooser() as fc:
        await pg.click('dialog.sheet [data-act="anexo-add"]')
    await (await fc.value).set_files({"name": "nota do notebook.jpg", "mimeType": "image/jpeg", "buffer": helpers.jpeg()})
    await pg.wait_for_selector("dialog.sheet .anx", timeout=8000)
    await pg.click('dialog.sheet [data-act="sheet-close"]')
    await pg.wait_for_timeout(400)
    await pg.goto(r.base + "#/relatorio")
    await pg.click("#rep-filtros-h")
    await pg.click("#rep-tipo-seguro")
    await pg.locator(".rsg-nota img").scroll_into_view_if_needed(timeout=5000)
    await pg.wait_for_timeout(300)
    r.eq((await pg.locator(".rsg").count() > 5, await pg.evaluate("document.querySelector('.rsg-nota img').naturalWidth > 0"), await pg.evaluate(OVERFLOW)), (True, True, True), "o Relatório para o seguro, com a nota")
    await pg.click(".rep-pdf")
    await pg.locator(".toast", has_text="este botão baixa o PDF").wait_for(timeout=4000)
    await pg.wait_for_selector(".toast", state="detached", timeout=8000)  # o da etiqueta, embaixo, tem a mesma frase
    await pg.click("#rep-tipo-completo")
    await pg.wait_for_selector(".rep-room")

    # Mais é um menu; Configurações: as abas abrem; exportar explica que é prévia
    await pg.goto(r.base + "#/mais")
    await pg.wait_for_selector(".menu-list")
    r.eq(await pg.evaluate("[...document.querySelectorAll('.menu-row b')].map(b => b.textContent)"), ["Cômodos", "Bens", "Vendas", "Gráficos", "Pesquisas da IA", "Categorias", "Relatório", "Configurações", "Sobre"],
         "Mais: o menu (1.155.0: a aba é Itens, e os Cômodos ficam no Mais)")
    await pg.click('.menu-row[href="#/config"]')
    await pg.wait_for_selector(".more-tabs")
    for k in ("integracoes", "aparencia", "opcoes", "dados"):
        await pg.click(f'.more-tabs [data-tab="{k}"]')
        await pg.wait_for_timeout(300)
    await pg.click('[data-act="export"][data-kind="csv"]')
    r.check(await pg.locator(".toast", has_text="baixa o arquivo").count() == 1, "Exportar na prévia: explica")
    await r.shot(pg, "mais")

    # 1.226.0: Imprimir etiqueta, com um endereço de exemplo; e um consumível pelo código de barras, com a validade
    await pg.goto(r.base + "#/c/cozinha")
    await pg.click('.rhead-acts [data-act="etiqueta"]')
    await pg.wait_for_selector("dialog.modal [data-etq-ok]")
    r.eq((await pg.text_content(".etq-end")).strip(), "casa.exemplo.com", "Imprimir etiqueta: o endereço de exemplo")
    await pg.click("dialog.modal [data-etq-ok]")
    await pg.locator(".toast", has_text="este botão baixa o PDF").wait_for()
    await pg.wait_for_selector("dialog.modal", state="detached")
    await pg.goto(r.base + "#/config/opcoes")
    await pg.click('label.switch:has([data-input="cons-on"])')
    await pg.locator(".toast", has_text="Consumíveis ligados").wait_for()
    await pg.goto(r.base + "#/consumiveis")
    await e2e_lib.adicionar(pg, "consumivel")
    await pg.click('dialog.modal [data-ed="codigo"]')
    await pg.fill("#cod-txt", "https://id.gs1.org/01/07890000000024/10/L77?17=" + (date.today() + timedelta(days=5)).strftime("%y%m%d"))
    await pg.click("dialog[open] [data-ok]")
    await pg.locator(".toast", has_text="Produto, validade e lote pelo código").wait_for()
    await pg.click('dialog.modal [data-ed="save"]')
    await pg.wait_for_selector("dialog.modal", state="detached")
    linha = pg.locator(".mscreen.cons .ia-li", has_text="Produto de exemplo")
    await linha.wait_for()
    r.check("faltam 5 dias" in await linha.inner_text(), "o consumível do código entra com a validade")
    r.eq(api, [], "nada vai para um servidor de verdade")
    await ctx.close()

    ctx, pg = await r.page(b, "pc", "light")
    await pg.goto(r.base + "#/")
    await pg.wait_for_selector(".tag", timeout=15000)
    await r.shot(pg, "computador")
    await ctx.close()
    await b.close()
    srv.shutdown()
    srv.server_close()


main("previa", body)
