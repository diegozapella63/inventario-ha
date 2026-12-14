"""1.183.0: o Manual e recall. Nas Integrações, o cartão Busca com fonte (Gemini) com as três escolhas (Pelo CorrerIA, Chave
própria com os passos e só o fim da chave, Desligado) e a conferência de recall do mês; no Editar, a Marca e o modelo; na
ficha, a seção Manual e recall com a resposta, as fontes e o Guardar o link do manual. A central do CorrerIA e o Gemini são
de mentira (sem rede); a geladeira é inventada."""
import json
import os
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from e2e_lib import OVERFLOW, main

MANUAL = "https://marcax.example/manuais/ab123.pdf"
AVISO = "https://recall.example/avisos/ab123"
DADOS = {"resumo": "A Marca X publica o manual do AB123 em PDF.", "manual": {"url": MANUAL, "titulo": "Manual da geladeira AB123"},
         "recall": {"ha": True, "resumo": "Risco no compressor: a Marca X troca de graça.", "url": AVISO}}
CHAVE = "AIzaFalsaDeTeste_0123456789abcdefghijklm"
PEDIDOS = []


class Api(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        PEDIDOS.append(self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode("utf-8"))
        out = {"texto": json.dumps(DADOS), "dados": DADOS, "fontes": [{"titulo": "marcax.example", "url": MANUAL}, {"titulo": "recall.example", "url": AVISO}],
               "modelo": "gemini-2.5-flash"}
        dado = json.dumps(out).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(dado)))
        self.end_headers()
        self.wfile.write(dado)


def txt(s):
    return " ".join((s or "").replace("\xa0", " ").split())


async def body(r, p):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Api)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}"
    central = os.path.join(tempfile.gettempdir(), f"inv-e2e-central-{os.getpid()}.json")
    with open(central, "w", encoding="utf-8") as f:
        json.dump({"versao": 1, "url": url, "ip_url": None, "buscar": {"modelo": "gemini-2.5-flash", "rota": "/api/central/buscar"}}, f)
    r.start(search=False, env={"INV_CENTRAL": central, "INV_GEMINI_URL": url})
    r.api("PUT", "/api/settings", {"correria": True})
    gel = r.api("POST", "/api/items", {"room": "cozinha", "name": "Geladeira Marca X modelo AB123", "cat": "utilidades", "brand": "Marca X", "model": "AB123"})["item"]
    tv = r.api("POST", "/api/items", {"room": "sala", "name": "TV de exemplo", "cat": "eletronicos"})["item"]
    b = await r.browser(p)
    for aparelho, tema in (("cel", "dark"), ("estreito", "light")):
        ctx, pg = await r.page(b, aparelho, tema, accent="azul")
        # -- Integrações: o cartão
        await r.open(pg, "#/config/integracoes", ".more-tabs")
        card = pg.locator("#p-busca")
        await card.scroll_into_view_if_needed()
        r.check(await card.is_visible(), f"{aparelho}: o cartão Busca com fonte (Gemini)")
        segs = card.locator('[data-act="busca-modo"]')
        r.eq([txt(t) for t in await segs.all_text_contents()], ["Pelo CorrerIA", "Chave própria", "Desligado"], f"{aparelho}: as três escolhas")
        r.eq(await card.locator('[data-act="busca-modo"][aria-pressed="true"]').get_attribute("data-v"), "correria", f"{aparelho}: com o CorrerIA, pelo CorrerIA de início")
        r.eq({round((await segs.nth(k).bounding_box())["height"]) for k in range(3)}, {50}, f"{aparelho}: as escolhas com 50 px")
        r.check(await pg.evaluate(OVERFLOW), f"{aparelho}: as Integrações sem rolagem para o lado")
        await r.shot(pg, f"manual-cartao-{aparelho}")
        if aparelho == "cel":
            await card.locator('[data-v="propria"]').click()
            await pg.wait_for_selector("#p-busca [data-busca-chave]")
            r.check(await card.locator('a[href="https://aistudio.google.com/apikey"]').count() == 1, "chave própria: os passos com o link do AI Studio")
            await card.locator('[data-act="busca-chave-salvar"]').click()
            await pg.wait_for_timeout(300)
            r.check(await pg.locator("#p-busca [data-busca-chave]").count() == 1, "vazia, não salva")
            await pg.fill("#p-busca [data-busca-chave]", CHAVE)
            await r.shot(pg, "manual-chave-passos")
            await pg.press("#p-busca [data-busca-chave]", "Enter")
            await pg.wait_for_selector('#p-busca [data-slot="busca-chave"]')
            r.eq(txt(await pg.text_content('#p-busca [data-slot="busca-chave"]')), "••••jklm", "a chave salva: só o fim")
            r.check(CHAVE not in await pg.content(), "a chave inteira não volta para a tela")
            on = card.locator('[data-input="recall-on"]')
            r.check(not await on.is_checked(), "a conferência de recall do mês, desligada de início")
            await card.locator('label.switch:has([data-input="recall-on"])').click()
            await pg.wait_for_selector("#recall-max")
            await pg.select_option("#recall-max", "20")
            await pg.wait_for_timeout(400)
            info = r.api("GET", "/api/busca")
            r.eq((info["recall_mensal"], info["recall_max"]), (True, 20), "ligada, até 20 itens por mês")
            await r.shot(pg, "manual-chave-salva")
            await card.locator('[data-act="busca-chave-apagar"]').click()
            await pg.click('dialog.modal [data-r="1"]')
            await pg.wait_for_selector("#p-busca [data-busca-chave]")
            r.check(True, "Apagar: volta aos passos")
            await card.locator('[data-v="correria"]').click()
            await pg.wait_for_selector('#p-busca [data-v="correria"][aria-pressed="true"]')
            r.check(True, "de volta ao CorrerIA")
        # -- o Editar: a marca e o modelo
        if aparelho == "cel":
            await r.open(pg, f"#/i/{tv['id']}", "dialog.sheet h1")
            r.check(await pg.locator('[data-slot="item-manual"]').count() == 1, "sem marca e modelo: a seção diz o que falta")
            r.check("marca e o modelo" in txt(await pg.text_content('[data-slot="item-manual"]')), "o que falta, em texto")
            await pg.click('dialog.sheet [data-act="item-edit"]')
            await pg.wait_for_selector("#f-marca-f")
            lbl = pg.locator("#f-marca-f > .lbl")
            r.check("shut" in (await pg.get_attribute("#f-marca-f", "class")), "vazia, a Marca e modelo começa fechada")
            await lbl.click()
            await pg.fill("#f-brand", "Marca Y")
            await pg.fill("#f-model", "111111111111111")
            await pg.click('[data-ed="save"]')
            await pg.wait_for_timeout(600)
            r.check(await pg.locator('[data-ed="save"]').count() == 1, "um modelo que parece IMEI: não salva")
            await pg.fill("#f-model", "TV55")
            r.check(await pg.evaluate(OVERFLOW), "o editor sem rolagem para o lado")
            await r.shot(pg, "manual-editor")
            await pg.click('[data-ed="save"]')
            await pg.wait_for_selector("dialog.modal", state="detached", timeout=8000)
            it = next(i for i in r.data()["items"] if i["id"] == tv["id"])
            r.eq((it.get("brand"), it.get("model")), ("Marca Y", "TV55"), "a marca e o modelo gravados")
            await pg.go_back()
            await pg.wait_for_timeout(300)
        # -- a ficha
        await r.open(pg, f"#/i/{gel['id']}", "dialog.sheet h1")
        sec = pg.locator('[data-slot="item-manual"]')
        await sec.scroll_into_view_if_needed()
        if aparelho == "cel":
            r.eq(len(PEDIDOS), 0, "abrir a ficha não busca sozinho")
            bt = sec.locator('[data-act="item-manual"]')
            r.check(await bt.count() == 1 and await bt.locator("svg").count() == 1, "o Manual e recall, com ícone")
            r.eq(round((await bt.bounding_box())["height"]), 50, "o botão com 50 px")
            await bt.click()
        await pg.wait_for_selector('[data-slot="item-manual"] .man-fontes', timeout=8000)
        r.eq(len(PEDIDOS), 1, f"{aparelho}: uma busca só (a outra tela usa a guardada)")
        r.check("Risco no compressor" in txt(await sec.text_content()), f"{aparelho}: o recall na resposta")
        r.eq(await sec.locator(".man-fontes a").count(), 2, f"{aparelho}: as fontes como links")
        r.check(all([await a.get_attribute("target") == "_blank" for a in await sec.locator("a").all()]), f"{aparelho}: os links abrem fora")
        r.check(await pg.evaluate(OVERFLOW), f"{aparelho}: a ficha sem rolagem para o lado")
        await r.shot(pg, f"manual-ficha-{aparelho}")
        if aparelho == "cel":
            r.check("manual" not in next(i for i in r.data()["items"] if i["id"] == gel["id"]), "nada é guardado sozinho")
            await sec.locator('[data-act="item-manual-guardar"]').click()
            await pg.wait_for_selector('[data-slot="item-manual"] .pill')
            r.eq(next(i for i in r.data()["items"] if i["id"] == gel["id"])["manual"]["url"], MANUAL, "o Guardar o link do manual grava na ficha")
            r.check(await pg.locator('dd[data-slot="manual"] a').count() == 1, "a ficha mostra o manual guardado")
            await r.shot(pg, "manual-guardado")
            privado = " ".join(PEDIDOS)
            r.check("Geladeira" not in privado and "Cozinha" not in privado and "Davi" not in privado, "o pedido sem o nome do item, o cômodo nem quem usa")
        await ctx.close()
    await b.close()
    srv.shutdown()
    os.unlink(central)


main("manual", body)
