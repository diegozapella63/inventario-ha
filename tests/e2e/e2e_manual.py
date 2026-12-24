"""1.183.0: o Manual e recall. Nas Integrações, o cartão Manual e recall; no Editar, a Marca e o modelo; na ficha, a
seção Manual e recall com a resposta, as fontes e o Guardar o link do manual. 1.186.0 (o dono: "pode tirar fora, ou usa do
correria ou não usa"; "troca o recalls todo mes pelo nosso outro padrão de conferir recalls"): no cartão, a chave Usar a
busca com fonte (sem a Chave própria; sem a central do CorrerIA, desligada e com o que fazer) e o Conferir recalls sozinho
como as Novidades: Horário e A cada lado a lado, o Até, Avisar no celular, Quem recebe e Testar no meu celular. A central
do CorrerIA e o Home Assistant são de mentira (sem rede); a geladeira e as pessoas são inventadas. 1.188.0 (o dono: «Sim,
Claude ou Gemini»): com o buscar.ia do CorrerIA, o pedido com o "ia" e a ficha dizendo quem buscou; com o CorrerIA antigo,
sem o "ia"; o título sem «(Gemini)». 1.190.0: a busca usa a IA Para pesquisar na internet (a caixa do cartão saiu); a
escolhida que saiu da lista da busca: a frase da chave diz por quê."""
import json
import os
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from e2e_lib import OVERFLOW, SIZES, FakeHA, main

SIZES["c390"] = (390, 844, True)  # o celular do dono

MANUAL = "https://marcax.example/manuais/ab123.pdf"
AVISO = "https://recall.example/avisos/ab123"
DADOS = {"resumo": "A Marca X publica o manual do AB123 em PDF.", "manual": {"url": MANUAL, "titulo": "Manual da geladeira AB123"},
         "recall": {"ha": True, "resumo": "Risco no compressor: a Marca X troca de graça.", "url": AVISO}}
ANA = "person.ana"
PHONE = "mobile_app_celular_da_ana"  # o celular ligado à Ana no Home Assistant de mentira
# 1.215.0: os botões de um campo (k: news-every, recall-every, recall-max): os nomes, quantas larguras e alturas, quanto falta
# para as duas pontas do campo e o alto dele
GRADE = """(k) => { const r = (e) => { const b = e.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom].map(Math.round); };
  const f = document.getElementById(k + '-l').closest('.field'), bt = [...f.querySelector('.chips').children], q = bt.map(r), c = r(f);
  return { nomes: bt.map((b) => b.textContent.trim()), marcado: bt.filter((b) => b.getAttribute('aria-pressed') === 'true').map((b) => b.textContent.trim()),
    larguras: new Set(q.map((b) => b[2] - b[0])).size, alturas: [...new Set(q.map((b) => b[3] - b[1]))],
    pontas: [Math.min(...q.map((b) => b[0])) - c[0], c[2] - Math.max(...q.map((b) => b[2]))], alto: c[1] }; }"""
# o Horário em cima e, embaixo, na largura toda, o A cada e o Itens por mês em botões (1.215.0); Testar no meu celular embaixo das pessoas
GEO = """(() => { const r = (e) => { const b = e.getBoundingClientRect(); return [Math.round(b.left), Math.round(b.top), Math.round(b.width), Math.round(b.height)]; };
  const box = document.querySelector('#p-busca .aviso-quando');
  return { quando: [...box.querySelectorAll('.aviso-quando select')].map(r), larg: Math.round(box.clientWidth - parseFloat(getComputedStyle(box).paddingLeft) - parseFloat(getComputedStyle(box).paddingRight)) }; })()"""
SUB = """[...document.querySelectorAll('#p-busca .sub-box')].map(b => { const cima = b.closest('li').previousElementSibling;
  return [cima.querySelector('[data-input]').dataset.input, Math.round(b.getBoundingClientRect().left - cima.getBoundingClientRect().left) > 10]; })"""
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
    ha = FakeHA()
    r.start(search=False, ha=ha, env={"INV_CENTRAL": central})
    r.api("PUT", "/api/settings", {"correria": True})
    gel = r.api("POST", "/api/items", {"room": "cozinha", "name": "Geladeira Marca X modelo AB123", "cat": "utilidades", "brand": "Marca X", "model": "AB123"})["item"]
    tv = r.api("POST", "/api/items", {"room": "sala", "name": "TV de exemplo", "cat": "eletronicos"})["item"]
    b = await r.browser(p)
    for aparelho, tema in (("cel", "dark"), ("estreito", "light")):
        ctx, pg = await r.page(b, aparelho, tema, accent="azul", user="Ana", user_id="u-ana")
        # -- Integrações: o cartão
        await r.open(pg, "#/config/integracoes", ".more-tabs")
        card = pg.locator("#p-busca")
        await card.scroll_into_view_if_needed()
        r.check(await card.is_visible(), f"{aparelho}: o cartão Manual e recall")
        r.eq(await card.locator('[data-act="busca-modo"], [data-busca-chave], a[href*="aistudio"]').count(), 0, f"{aparelho}: sem as três escolhas nem a chave própria")
        on = card.locator('[data-input="busca-on"]')
        r.check(await on.is_checked() and await on.is_enabled(), f"{aparelho}: com o CorrerIA, Usar a busca com fonte ligada de início")
        r.eq([txt(await card.locator(f"li:has([data-input=busca-on]) .ot > {t}").text_content()) for t in ("b", "span")],
             ["Usar a busca com fonte", "A ficha de um item com marca e modelo mostra o manual e os recalls."], f"{aparelho}: a chave e a frase")
        r.eq((txt(await card.locator("h2").text_content()), await card.locator('[data-input="busca-ia"]').count()), ("Manual e recall", 0),
             f"{aparelho}: o título sem «(Gemini)»; o CorrerIA antigo, sem a escolha da IA")
        r.check(not await card.locator('[data-input="recall-on"]').is_checked(), f"{aparelho}: Conferir recalls sozinho desligado de início")
        r.eq(await card.locator('#recall-hora, #recall-max, [data-input="recall-aviso"]').count(), 0, f"{aparelho}: desligado, sem horário nem aviso")
        r.check(await pg.evaluate(OVERFLOW), f"{aparelho}: as Integrações sem rolagem para o lado")
        await r.shot(pg, f"manual-cartao-{aparelho}")
        if aparelho == "cel":
            await card.locator('label.switch:has([data-input="recall-on"])').click()
            await pg.locator(".toast", has_text="Conferir recalls sozinho: a cada 30 dias, às 10:00").wait_for(timeout=5000)
            await pg.click("#recall-every-7")
            await pg.locator(".toast", has_text="Conferir recalls a cada 7 dias").wait_for(timeout=5000)
            await pg.select_option("#recall-hora", "08:30")
            await pg.locator(".toast", has_text="Conferir recalls às 08:30").wait_for(timeout=5000)
            await pg.click("#recall-max-20")
            await pg.locator(".toast", has_text="Até 20 itens por mês").wait_for(timeout=5000)
            info = r.api("GET", "/api/busca")
            r.eq((info["recall_every"], info["recall_hora"], info["recall_max"]), (7, "08:30", 20), "a cada 7 dias, às 08:30, até 20 itens por mês")
            geo = await pg.evaluate(GEO)
            q, cada, ate = geo["quando"], await pg.evaluate(GRADE, "recall-every"), await pg.evaluate(GRADE, "recall-max")
            r.check(len(q) == 1 and q[0][3] == 50 and abs(q[0][2] - geo["larg"]) <= 1 and q[0][1] < cada["alto"] < ate["alto"], f"o Horário, o A cada e o Itens por mês, um embaixo do outro ({q}, {cada['alto']}, {ate['alto']})")
            for nome, g in (("A cada", cada), ("Itens por mês", ate)):
                r.check(g["larguras"] <= 2 and all(h >= 50 for h in g["alturas"]) and all(abs(x) <= 1 for x in g["pontas"]), f"os botões do {nome} até o fim do campo ({g})")
            r.eq((cada["nomes"], ate["nomes"]), (["7 dias", "15 dias", "30 dias", "Outro"], ["Até 5", "Até 10", "Até 20", "Até 50", "Outro"]), "as escolhas prontas e o Outro")
            # o Outro dos dois, com a faixa de cada um
            await pg.click("#recall-max-outro")
            await pg.fill("#recall-max", "101")
            await pg.press("#recall-max", "Enter")
            r.eq([txt(await pg.text_content("#recall-max-err")), r.api("GET", "/api/busca")["recall_max"]], ["De 1 a 100 itens por mês.", 20], "101 itens: a tela diz a faixa")
            await pg.fill("#recall-max", "35")
            await pg.press("#recall-max", "Enter")
            await pg.locator(".toast", has_text="Até 35 itens por mês").wait_for(timeout=5000)
            await pg.click("#recall-every-outro")
            await pg.fill("#recall-every", "90")
            await pg.press("#recall-every", "Enter")
            await pg.locator(".toast", has_text="Conferir recalls a cada 90 dias").wait_for(timeout=5000)
            info = r.api("GET", "/api/busca")
            r.eq((info["recall_every"], info["recall_max"]), (90, 35), "a cada 90 dias, até 35 itens por mês")
            r.eq([(await pg.evaluate(GRADE, k))["marcado"] for k in ("recall-every", "recall-max")], [["Outro"], ["Outro"]], "os dois com o Outro marcado")
            await card.locator('label.switch:has([data-input="recall-aviso"])').click()
            await pg.locator(".toast", has_text="Aviso no celular ligado").wait_for(timeout=5000)
            await pg.wait_for_selector("#p-busca .quem-p", timeout=8000)
            r.eq(r.api("GET", "/api/busca")["recall_para"], [ANA], "ligar o aviso sem ninguém: começa com quem está usando o app")
            r.eq(await pg.evaluate(SUB), [["recall-on", True], ["recall-aviso", True]], "um quadro recuado embaixo de Conferir recalls sozinho e outro embaixo de Avisar no celular")
            r.eq(await pg.evaluate("[...document.querySelectorAll('#p-busca .quem-p b')].map(b => b.textContent)"), ["Ana", "Beto", "Carla"], "Quem recebe: um botão por pessoa")
            r.check(await pg.evaluate("[...document.querySelectorAll('#p-busca .quem-p b')].every(b => b.scrollWidth <= b.clientWidth)"), "o nome inteiro em cada botão (nunca cortado)")
            await card.locator('.quem-p[data-id="person.carla"]').click()
            await pg.locator(".toast", has_text="Carla recebe o aviso").wait_for(timeout=5000)
            r.eq(r.api("GET", "/api/busca")["recall_para"], [ANA, "person.carla"], "tocar numa pessoa a põe em Quem recebe")
            r.eq(r.data()["settings"].get("news_para") or [], [], "as pessoas da conferência de recall são só dela (as Novidades não mudam)")
            n = len(ha.calls("POST", "/core/api/services/notify/"))
            await card.locator('[data-act="recall-notify-test"]').click()
            await pg.locator(".toast", has_text="Aviso enviado para o seu celular.").wait_for(timeout=8000)
            c = ha.calls("POST", "/core/api/services/notify/")
            r.eq((len(c), c[-1]["path"]), (n + 1, f"/core/api/services/notify/{PHONE}"), "Testar no meu celular: um aviso, no celular de quem está na tela")
            r.eq((c[-1]["body"]["title"], c[-1]["body"]["message"]), ("InventarIA · ⚠️ Recall (teste)", "Geladeira de exemplo: o fabricante troca uma peça de graça."), "o aviso com o nome do item e o recall, marcado como teste")
            r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
            await card.scroll_into_view_if_needed()
            await r.shot(pg, "manual-recall", full_page=True)
            await card.locator('label.switch:has([data-input="recall-on"])').click()
            await pg.locator(".toast", has_text="Conferir recalls sozinho desligado").wait_for(timeout=5000)
            r.eq(await card.locator('#recall-hora, [data-input="recall-aviso"]').count(), 0, "desligado: o horário e o aviso somem")
            r.eq(r.api("GET", "/api/busca")["recall_para"], [ANA, "person.carla"], "quem recebe continua guardado")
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
        r.eq(("ia" in json.loads(PEDIDOS[0]), txt(await sec.locator(".news-foot").text_content())[:33]), (False, "Pelo Gemini com a busca do Google"),
             f"{aparelho}: o CorrerIA antigo, sem o ia; pelo Gemini")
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
            r.check("Geladeira" not in privado and "Cozinha" not in privado and "Ana" not in privado, "o pedido sem o nome do item, o cômodo nem quem usa")
        await ctx.close()
    # -- 1.188.0: o CorrerIA com o buscar.ia (o Claude ou o Gemini). 1.190.0 (o dono: «pq voce nao tirou ainda a ia da busca
    # aqui do recall? para considerar o padrão?»): sem a caixa no cartão; a busca usa a IA Para pesquisar na internet
    def grava_central(ias):
        with open(central, "w", encoding="utf-8") as f:
            json.dump({"versao": 1, "url": url, "ip_url": None, "buscar": {"modelo": "gemini-2.5-flash", "rota": "/api/central/buscar", "ia": ias}}, f)
    grava_central(["correria.claude", "correria.gemini"])
    frase = "A ficha de um item com marca e modelo mostra o manual e os recalls."
    for aparelho, tema in (("c390", "dark"), ("estreito", "light")):
        ctx, pg = await r.page(b, aparelho, tema, accent="azul")
        await r.open(pg, "#/config/integracoes", ".more-tabs")
        card = pg.locator("#p-busca")
        await card.scroll_into_view_if_needed()
        r.eq((await card.locator('[data-input="busca-ia"], .busca-ia').count(), "IA da busca" in txt(await card.text_content())), (0, False),
             f"{aparelho}: sem a caixa da IA da busca")
        r.eq(txt(await card.locator("li:has([data-input=busca-on]) .ot > span").text_content()), frase, f"{aparelho}: a frase da chave")
        r.check(await pg.evaluate(OVERFLOW), f"{aparelho}: sem rolagem para o lado")
        await r.shot(pg, f"manual-ia-{aparelho}")
        await ctx.close()
    ctx, pg = await r.page(b, "c390", "dark", accent="azul")
    r.api("PUT", "/api/settings", {"ai_search": "correria.claude"})
    # a ficha: a busca de novo vai pela IA Para pesquisar na internet (o Claude) e diz quem buscou
    await r.open(pg, f"#/i/{gel['id']}", "dialog.sheet h1")
    sec = pg.locator('[data-slot="item-manual"]')
    await sec.locator(".news-foot").wait_for(timeout=8000)
    antes = len(PEDIDOS)
    await sec.locator('[data-act="item-manual"][data-novo]').click()
    await pg.wait_for_function("() => (document.querySelector('[data-slot=item-manual] .news-foot') || {}).textContent?.startsWith('Pelo Claude')", timeout=8000)
    r.eq((len(PEDIDOS) - antes, json.loads(PEDIDOS[-1]).get("ia")), (1, "correria.claude"), "o pedido leva a IA de pesquisar")
    r.check(txt(await sec.locator(".news-foot").text_content()).startswith("Pelo Claude com a busca na web, "), "a ficha diz que foi o Claude")
    await sec.scroll_into_view_if_needed()
    await r.shot(pg, "manual-ficha-claude")
    await pg.go_back()
    await pg.wait_for_timeout(300)
    # a de pesquisar saiu da lista da busca: a frase da chave diz por quê; nada vai
    grava_central(["correria.gemini"])
    await r.open(pg, "#/config/integracoes", ".more-tabs")
    card = pg.locator("#p-busca")
    await card.scroll_into_view_if_needed()
    saiu = "O Claude pelo CorrerIA não está mais disponível. Ligue em Mais › Configurações › Integrações › CorrerIA e confira as Chaves para os apps no CorrerIA."
    span = card.locator("li:has([data-input=busca-on]) .ot > span")
    r.eq((txt(await span.text_content()), await span.get_attribute("class")), (saiu, "motivo"), "o porquê embaixo da chave")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    await r.shot(pg, "manual-ia-saiu")
    antes = len(PEDIDOS)
    st, _, out = r.app.request("POST", "api/manual", {"item": gel["id"], "de_novo": True})
    r.eq((st, out.get("error"), len(PEDIDOS)), (409, saiu, antes), "a busca recusa, sem outra IA no lugar")
    # sem a de pesquisar nem a de conversar pelo CorrerIA: a busca vai pelo padrão da central
    r.api("PUT", "/api/settings", {"ai_search": ""})
    await r.open(pg, "#/config/integracoes", ".more-tabs")
    r.eq(txt(await card.locator("li:has([data-input=busca-on]) .ot > span").text_content()), frase, "sem a escolhida que saiu, a frase de sempre")
    await ctx.close()
    # sem a central do CorrerIA: a chave desligada, sem tocar, e a frase diz o que fazer
    for correria, buscar, motivo in ((False, True, "Ligue o Usar com o CorrerIA, aqui em Integrações."),
                                     (True, False, "No CorrerIA, ligue Dividir com os outros apps em Configurações › Integrações › Chaves para os apps.")):
        r.api("PUT", "/api/settings", {"correria": correria})
        with open(central, "w", encoding="utf-8") as f:
            json.dump({"versao": 1, "url": url, "ip_url": None, **({"buscar": {"modelo": "gemini-2.5-flash", "rota": "/api/central/buscar"}} if buscar else {})}, f)
        ctx, pg = await r.page(b, "cel", "light", accent="verde")
        await r.open(pg, "#/config/integracoes", ".more-tabs")
        card = pg.locator("#p-busca")
        await card.scroll_into_view_if_needed()
        on = card.locator('[data-input="busca-on"]')
        r.check(not await on.is_checked() and await on.is_disabled(), f"sem a central ({motivo[:20]}): a chave desligada, sem tocar")
        r.eq(txt(await card.locator("li:has([data-input=busca-on]) .motivo").text_content()), motivo, "a frase diz o que fazer")
        r.eq(await card.locator('[data-input="recall-on"]').count(), 0, "sem a busca, sem a conferência de recall")
        r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
        await r.shot(pg, f"manual-sem-central-{'correria' if buscar else 'aqui'}")
        await ctx.close()
    await b.close()
    srv.shutdown()
    os.unlink(central)


main("manual", body)
