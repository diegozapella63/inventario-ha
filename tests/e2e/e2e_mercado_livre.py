"""1.226.0, EC-R45: o preço de mercado pelo SerpApi, com o Mercado Livre: na ficha, os anúncios com a etiqueta, o preço e a loja; com a IA
desligada, os Preços de mercado no lugar das Pesquisas da IA (vários de uma vez, a janela de um item e o Apagar). O SerpApi é de
mentira; os itens, as lojas e os preços, inventados."""
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from e2e_lib import OVERFLOW, SIZES, main

SIZES.update(c390=(390, 844, True))
PEDIDOS = []


class SerpFalso(BaseHTTPRequestHandler):
    """A conta e a busca, no formato da documentação: no Google Shopping, dois novos; no Mercado Livre, três usados."""

    def log_message(self, *a):
        pass

    def do_GET(self):
        u = urlsplit(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path == "/conta":
            r = {"searches_per_month": 250, "this_month_usage": len(PEDIDOS), "total_searches_left": 250 - len(PEDIDOS)}
        else:
            PEDIDOS.append(q["engine"])
            nome = q.get("q") or q.get("query") or q.get("search_query") or ""
            if q["engine"] == "google_shopping":
                r = {"shopping_results": [{"title": nome, "extracted_price": p, "source": loja, "product_link": f"https://loja.exemplo.com.br/{int(p)}"} for p, loja in ((399.0, "Loja Ana"), (459.0, "Loja Beto"))]}
            else:
                r = {"organic_results": [{"position": n, "title": f"{nome} {fim}".strip(), "link": f"https://produto.mercadolivre.com.br/MLB-300000000{n}-anuncio", "product_id": f"MLB300000000{n}",
                                          "price": {"raw": f"R$ {p}", "extracted": p, "currency": "R$"}} for n, p, fim in ((1, 210.0, "usado"), (2, 240.0, ""), (3, 260.0, "seminovo"))]}
        b = json.dumps(r).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)


ANUNCIOS = "[...document.querySelectorAll('[data-slot=\"item-merc\"] .man-fontes li')].map((l) => [l.querySelector('a').textContent.trim(), l.querySelector('.merc-cond').textContent.replace(/\\s+/g, ' ').trim()])"
MENU = "[...document.querySelectorAll('.menu-row')].filter((a) => a.hash === '#/pesquisas').map((a) => [a.querySelector('b').textContent, a.querySelector('.mb > span').textContent])"
LINHAS = "[...document.querySelectorAll('#p-merc-list .nrow')].map((l) => [l.querySelector('b').textContent, l.querySelector('.pill')?.textContent.replace(/\\s+/g, ' ') || ''])"
ONDE = "#view .ot:has(#serp-mc-h) > span"  # a frase da chave do Preço de mercado, nas Integrações


async def body(r, p):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), SerpFalso)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"
    r.start(search=False, env={"INV_SERPAPI": f"{base}/busca", "INV_SERPAPI_CONTA": f"{base}/conta"})
    r.api("PUT", "api/settings", {"ai": False})
    with open(os.path.join(r.app.path("data"), "segredos.json"), "w", encoding="utf-8") as f:
        json.dump({"serpapi": {"key": "chave-de-mentira", "fotos": True, "mercado": True}}, f)
    item = r.api("POST", "api/items", {"room": "sala", "name": "Furadeira", "brand": "Exemplo", "model": "FE 650", "cat": "eletronicos", "value": 300})["item"]["id"]
    b = await r.browser(p)

    # -- a ficha, em três larguras: o preço do meio dos usados e os anúncios, cada um com a etiqueta
    for size, scheme in (("c390", "light"), ("estreito", "dark"), ("pc", "light")):
        tag = f"[{size} {scheme}]"
        ctx, pg = await r.page(b, size, scheme)
        await r.open(pg, f"#/i/{item}", '[data-slot="item-merc"] .btn')
        if size == "c390":
            r.eq((await pg.text_content('[data-slot="item-merc"] .muted')).strip(), "Preço médio de um usado no Brasil, pelos anúncios do Mercado Livre e do Google Shopping.", f"{tag} de onde vem o preço, com a IA desligada")
            r.eq(await pg.locator('dialog.sheet [data-act="web-photo"]').count(), 1, f"{tag} e as fotos da internet, sem abrir as Integrações antes")
            await pg.click('[data-slot="item-merc"] [data-act="item-merc"]')
        await pg.wait_for_selector('[data-slot="item-merc"] .man-fontes-h')
        r.eq((await pg.text_content('[data-slot="item-merc"] .merc-val b')).replace("\xa0", " "), "R$ 240", f"{tag} o preço do meio dos usados")
        vi = [[t, c.replace("\xa0", " ")] for t, c in await pg.evaluate(ANUNCIOS)]
        r.eq([c for _, c in vi], ["Usado · R$ 240 · Mercado Livre", "Usado · R$ 260 · Mercado Livre", "Usado · R$ 210 · Mercado Livre", "Novo · R$ 399 · Loja Ana"], f"{tag} os anúncios, com a etiqueta, o preço e a loja")
        r.eq(await pg.text_content('[data-slot="item-merc"] .par-resumo'),
             "Preço de usado em 3 anúncios do Mercado Livre, entre R$ 210,00 e R$ 260,00. Um novo sai entre R$ 399,00 e R$ 459,00.".replace("R$ ", "R$\xa0"), f"{tag} o resumo, sem o R$ sozinho no fim da linha")
        r.check(await pg.evaluate(OVERFLOW), f"{tag} a ficha cabe")
        await pg.evaluate("document.querySelector('[data-slot=\"item-merc\"]').scrollIntoView({ block: 'center' })")
        await r.shot(pg, f"ficha-{size}")
        await ctx.close()
    r.eq(PEDIDOS, ["google_shopping", "mercado_libre"], "duas buscas; abrir de novo não gasta outra")

    # -- com a IA desligada, o Mais tem os Preços de mercado, e a tela, só eles
    ctx, pg = await r.page(b, "c390", "dark")
    await r.open(pg, "#/mais", ".menu-list")
    r.eq(await pg.evaluate(MENU), [["Preços de mercado", "De itens usados, pelos anúncios da internet."]], "a linha do Mais, com a IA desligada")
    await pg.click('.menu-row[href="#/pesquisas"]')
    await pg.wait_for_selector("#p-merc-list .nrow")
    r.eq([(await pg.text_content("h1.page-title")).strip(), await pg.locator('.more-tabs [role="tab"]').count(), (await pg.text_content("#p-merc .ot > span")).strip()],
         ["Preços de mercado", 0, "Busca todos de uma vez, ou só os que faltam."], "o título, sem abas e sem falar da IA")
    antes = await pg.evaluate(LINHAS)
    r.eq([v for n, v in antes if n == "Furadeira"], ["R$ 240"], "o que já foi buscado")
    r.check(any(not v for _, v in antes), "e o que falta")
    r.check(await pg.evaluate(OVERFLOW), "a tela cabe")
    await r.shot(pg, "precos-de-mercado", full_page=True)
    await pg.click('[data-act="merc-faltam"]')
    await pg.locator(".toast", has_text="pesquisado").wait_for(timeout=60000)
    await pg.wait_for_function("() => [...document.querySelectorAll('#p-merc-list .nrow')].every((l) => l.querySelector('.pill'))")
    r.check(len(PEDIDOS) <= 2 * len(antes), f"os que faltam: duas buscas por item ({len(PEDIDOS)} em {len(antes)} linhas)")
    await pg.locator("#p-merc-list .nrow", has_text="Furadeira").click()
    await pg.wait_for_selector("dialog.modal .man-fontes-h")
    r.eq(await pg.locator("dialog.modal .man-fontes li").count(), 4, "a janela do item, com os mesmos anúncios")
    await pg.click("dialog.modal .dlg-h [data-x]")
    await pg.wait_for_selector("dialog.modal", state="detached")
    await pg.click('[data-act="merc-clear"]')
    await pg.click('dialog[open] [data-r="1"]')
    await pg.locator(".toast", has_text="Preços de mercado apagados.").wait_for()
    await pg.wait_for_function("() => { const l = [...document.querySelectorAll('#p-merc-list .nrow')]; return l.length && l.every((x) => !x.querySelector('.pill')); }")
    r.check(True, "Apagar preços funciona sem a IA")
    await r.open(pg, "#/novidades", ".menu-list")
    r.check(True, "o endereço das Novidades, sem a IA, abre o Mais")
    await r.open(pg, "#/config/integracoes", "#serp-mc-h")
    r.eq((await pg.text_content(ONDE)).strip(), "Pesquisa anúncios novos e usados na ficha do item, em Pôr à venda e em Preços de mercado. Cada item usa de 2 a 4 buscas.", "a chave das Integrações diz a tela que há sem a IA")
    await ctx.close()

    # -- com a IA ligada, as Pesquisas da IA de sempre, com o preço pelo SerpApi
    r.api("PUT", "api/settings", {"ai": True})
    ctx, pg = await r.page(b, "pc", "dark")
    await r.open(pg, "#/pesquisas/mercado", "#p-merc-list .nrow")
    r.eq([(await pg.text_content("h1.page-title")).strip(), (await pg.text_content("#p-merc .ot > span")).strip()], ["Pesquisas da IA", "Busca todos de uma vez, ou só os que faltam."], "com a IA ligada, a tela de sempre; o SerpApi busca")
    r.check(await pg.locator('.more-tabs [data-tab="recursos"]').count() == 1, "com as outras abas")
    await r.open(pg, "#/config/integracoes", "#serp-mc-h")
    r.check("em Pesquisas da IA." in await pg.text_content(ONDE), "e as Integrações dizem o nome dela")
    await ctx.close()
    srv.shutdown()


if __name__ == "__main__":
    main("mercado_livre", body)
