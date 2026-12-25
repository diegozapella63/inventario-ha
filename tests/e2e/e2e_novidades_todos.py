"""Novidades (no menu Mais): só Eletrônicos, sem escolher categorias; conferir todos (a IA escolhe, entre os eletrônicos, o que vale conferir),
progresso e Parar, a lista com recall primeiro, as novidades novas (1.62.0: o que não estava na conferência anterior, na cor do
app e antes das já vistas), abrir um item, os deixados de fora (no fim, recolhidos, com a contagem; abertos, ficam
abertos enquanto a tela está aberta), item de outra categoria fora da lista,
Limpar novidades com confirmação e a aba some com a IA desligada."""
import json
from e2e_lib import MEIO, OVERFLOW, main

ROWS = "[...document.querySelectorAll('#p-news-list > div > .nlist .nrow')].map(b => [b.querySelector('b').textContent, b.querySelector('.nm').textContent, [...b.querySelectorAll('.pill')].map(p => p.textContent)])"


async def body(r, p):
    r.start(search=False)
    for room, name in (("quarto", "Lâmpada inteligente Wi-Fi LX10"), ("sala", "Lâmpadas inteligentes Wi-Fi LX10")):  # o mesmo equipamento em 2 cômodos
        r.api("POST", "api/items", {"room": room, "name": name, "cat": "eletronicos", "value": 90})
    r.api("POST", "api/items", {"room": "quarto", "name": "Rádio relógio despertador", "cat": "eletronicos", "value": 60})  # mais um que a IA deixa de fora
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "dark", accent="laranja")
    await r.open(pg, "#/novidades", "#p-news")
    await pg.wait_for_selector('[data-slot="news-list"] p, #p-news-list .nlist', timeout=8000)
    r.eq((await pg.text_content(".page-title")).strip(), "Pesquisas da IA", "1.107.0: Pesquisas da IA, aberta pelo endereço de antes")
    r.eq(await pg.evaluate("[...document.querySelectorAll('#view .more-tabs [role=tab]')].map(t => [t.textContent.trim(), t.getAttribute('aria-selected')])"),
         [["Novidades", "true"], ["Recursos", "false"], ["Preços de mercado", "false"]], "as abas Novidades (a aberta), Recursos e Preços de mercado, sem as de Configurações")
    r.eq(await pg.locator("#view .chip, #p-news-cats").count(), 0, "sem escolher categorias")
    r.check("dos seus eletrônicos" in await pg.text_content("#p-news .lead"), "diz que é dos eletrônicos")
    r.check("Toque em Os que faltam: a IA escolhe os equipamentos." in await pg.text_content('[data-slot="news-list"]'), "antes da primeira vez, diz o que fazer")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    await r.shot(pg, "antes", full_page=True)

    # conferir todos
    await pg.click('#p-news [data-act="news-all"]:not([data-todos])')
    await pg.wait_for_selector(".njob .prog", timeout=8000)
    r.check(await pg.is_disabled('#p-news [data-act="news-all"]:not([data-todos])'), "enquanto confere, o botão fica desligado")
    await pg.wait_for_function("() => document.querySelector('.njob span:nth-child(2)') && /Conferindo \\d+ de \\d+/.test(document.querySelector('.njob').textContent)", timeout=10000)
    r.check(True, "mostra quantos já foram e qual está sendo conferido")
    await r.shot(pg, "conferindo")
    await pg.wait_for_selector("#p-news-list .nlist .nrow", timeout=60000)
    await pg.locator(".toast", has_text="Conferidos").wait_for(timeout=10000)
    rows = await pg.evaluate(ROWS)
    nomes = [x[0] for x in rows]
    r.check("Smart TV 55 polegadas" in nomes and "Notebook 14 polegadas" in nomes, f"a IA escolheu os aparelhos ({len(nomes)})")
    r.check(not any(n in nomes for n in ("Geladeira frost free inox", "Fruteira de madeira", "Sofá de 3 lugares cinza-azulado")),
            "só eletrônicos: sem geladeira, fruteira nem sofá")
    r.check(all(x[1].endswith(("3 novas de 3 · hoje " + x[1][-5:])) for x in rows), f"a primeira vez, tudo novo: quantas novas e quando ({rows[0][1]})")
    lx = [x for x in rows if "LX10" in x[0]]
    r.eq([x[0] for x in lx], ["Lâmpada inteligente Wi-Fi LX10"], "o mesmo equipamento em dois cômodos é uma linha só, com o nome no singular")
    r.check(lx and lx[0][1].startswith("2 cômodos · "), f"e diz em quantos cômodos está ({lx[0][1] if lx else ''})")
    r.eq(r.api("GET", "api/ai/usage")["today"]["kinds"].get("novidades"), len(rows), "uma busca por equipamento, não por item")
    lx_ids = [i["id"] for i in r.data()["items"] if "LX10" in i["name"]]
    r.check(all(r.api("GET", f"api/news?item={i}").get("news") for i in lx_ids), "e o resultado vale para os dois itens")
    r.check(all(x[2] == ["3"] for x in rows) and await pg.locator("#p-news-list > div > .nlist .nrow .pill.nova").count() == len(rows), f"quantas novas ao lado, na cor do app ({rows[0][2]})")
    meio = await pg.evaluate(MEIO, "#p-news-list .nrow .pill")
    r.check(meio and all(abs(d) <= 1.5 for _t, d in meio), f"1.216.0: o número no meio da etiqueta ({meio[:2]})")
    r.eq(await pg.evaluate("[...document.querySelectorAll('#p-news-list .nrow .nm')].filter(e => e.scrollWidth > e.clientWidth + 1 && !e.closest('.news-out')).map(e => e.textContent)"), [], "o quando inteiro, sem cortar")
    cor = await pg.evaluate("(() => { const d = document.createElement('i'); d.style.color = 'var(--a)'; document.body.append(d); const c = getComputedStyle(d).color; d.remove(); return [getComputedStyle(document.querySelector('.nrow .pill.nova')).borderTopColor, c]; })()")
    r.eq(cor[0], cor[1], "as novas na cor do app")
    fora = await pg.text_content(".news-out summary")
    r.check(fora.startswith("Deixados de fora pela IA ("), f"os que a IA deixou de fora ficam recolhidos ({fora.strip()})")
    foot = await pg.text_content('[data-slot="news-job"]')
    r.check("Conferido hoje" in foot and "com novidades" in foot, f"resumo da última conferência ({foot.strip()})")
    n_lista = len(rows)
    r.check(f"{n_lista} de {n_lista} com novidades" in foot, f"todos os da lista com novidades ({foot.strip()})")
    r.check(await pg.is_enabled('#p-news [data-act="news-all"]:not([data-todos])'), "o botão volta")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    await r.shot(pg, "depois", full_page=True)

    # 1.154.0 (o dono: "ele não está buscando todas as abas"): o Procurar no alto da tela, acima das
    # abas, procura nas listas de todas as abas (pelo nome, pelo código ou pelo cômodo, sem acento); a busca do cartão saiu
    busca = "#busca-pesq"
    r.eq(await pg.locator("#p-news-list [data-busca-de]").count(), 0, "sem a busca dentro do cartão Equipamentos")
    r.check(await pg.evaluate("(() => { const b = document.querySelector('#busca-pesq'), t = document.querySelector('#view .tabs-wrap');"
                              " return !!b && !!t && b.getBoundingClientRect().bottom <= t.getBoundingClientRect().top; })()"), "o Procurar no alto, acima das abas")
    r.eq((await pg.get_attribute(busca, "placeholder"), await pg.get_attribute(busca, "aria-label")), ("Procurar", "Procurar nas pesquisas"), "o nome da busca")
    r.eq(await pg.evaluate("document.querySelector('#busca-pesq').closest('.busca-linha').querySelector('.dobrar-tudo') !== null"), True,
         "o Abrir tudo e o Fechar tudo ao lado da busca")
    await pg.fill(busca, "lampada")
    await pg.wait_for_selector("#pp.pesq-tudo #p-news-list .nlist", timeout=8000)
    await pg.wait_for_selector("#pp.pesq-tudo #p-news-rec .nlist", timeout=8000)
    r.eq(await pg.locator("#view .tabs-wrap").count(), 0, "procurando: sem as abas")
    r.eq(await pg.evaluate("[...document.querySelectorAll('#pp > section.panel')].map(s => s.id).filter(i => i === 'p-news-list' || i === 'p-news-rec')"),
         ["p-news-list", "p-news-rec"], "as listas das Novidades e dos Recursos juntas")
    vis = await pg.evaluate("[...document.querySelectorAll('#p-news-list .nlist > li:not([hidden]) .nb b')].map(b => b.textContent)")
    r.eq(vis, ["Lâmpada inteligente Wi-Fi LX10"], "nas Novidades, pelo nome, sem acento")
    rec = await pg.evaluate("[...document.querySelectorAll('#p-news-rec .nlist > li:not([hidden]) .nb b')].map(b => b.textContent)")
    r.eq(rec, ["Lâmpada inteligente Wi-Fi LX10"], "e nos Recursos também")
    await pg.fill(busca, "radio")
    r.check(await pg.locator(".news-out").evaluate("d => d.open") and await pg.locator(".news-out .nlist > li:not([hidden])").count() == 1,
            "um deixado de fora que bate abre a lista dele")
    await pg.fill(busca, "zzz")
    r.check(await pg.locator('[data-busca-nada="pesq"]').is_visible() and await pg.locator("#pp > section.panel:not([hidden])").count() == 0,
            "nada: o aviso, e as listas somem")
    await r.shot(pg, "busca-pesquisas")
    await pg.fill(busca, "")
    await pg.wait_for_selector("#view .tabs-wrap", timeout=8000)
    await pg.wait_for_selector("#p-news-list .nlist", timeout=8000)
    r.eq(await pg.locator("#p-news-list .nlist > li[hidden]").count(), 0, "vazio: as abas e todos de novo")
    await pg.locator(".news-out").evaluate("d => d.open = true")
    await pg.evaluate("document.querySelector('.news-out').open = false")

    # abrir um da lista: o que já foi conferido, sem chamar a IA
    sent = []
    pg.on("request", lambda q: sent.append(q.url) if q.method == "POST" and "/api/news" in q.url and not q.url.endswith("/api/news/visto") else None)
    vistos = []
    pg.on("request", lambda q: vistos.append(q.post_data) if q.url.endswith("/api/news/visto") else None)
    await pg.locator(".nrow", has_text="Smart TV 55 polegadas").first.click()
    await pg.wait_for_selector("dialog.modal .news li", timeout=4000)
    r.eq(sent, [], "abrir um item mostra o resultado guardado, sem chamar a IA")
    r.check("Buscado hoje" in await pg.text_content(".news-foot"), "com a data")
    await r.shot(pg, "novidades-do-item")
    await pg.click("dialog.modal [data-item]")
    await pg.wait_for_selector("dialog.sheet h1", timeout=4000)
    r.eq((await pg.text_content("dialog.sheet h1")).strip(), "Smart TV 55 polegadas", "Ver item abre a ficha do item")
    r.eq(await pg.locator("dialog.modal").count(), 0, "e fecha as Novidades")
    await pg.go_back()
    await pg.wait_for_selector("dialog.sheet", state="detached", timeout=4000)
    await pg.wait_for_timeout(300)
    r.check(pg.url.endswith("/novidades") and await pg.locator("#p-news-list .nrow").count() > 0, "o Voltar volta para as Novidades")
    # 1.68.0: abriu, viu: deixa de ser nova na lista
    tvr = next(x for x in await pg.evaluate(ROWS) if x[0] == "Smart TV 55 polegadas")
    r.check(vistos and " · 3 novidades · hoje" in tvr[1] and await pg.locator(".nrow", has_text="Smart TV 55 polegadas").locator(".pill.nova").count() == 0,
            f"aberta, a TV deixa de ser nova na lista ({tvr}, {vistos[:1]})")

    # os deixados de fora: no fim da lista, recolhidos, com o nome e a contagem (o padrão dos apps); abrem num toque
    pos = await pg.evaluate("""(() => { const d = document.querySelector('#p-news-list .news-out'); return d ? [d.open, d === d.parentElement.lastElementChild,
      d.querySelectorAll('.nrow').length, d.querySelector('summary').textContent.trim()] : null; })()""")
    r.check(pos and pos[0] is False and pos[1] and pos[3] == f"Deixados de fora pela IA ({pos[2]})", f"deixados de fora: no fim, recolhidos, com a contagem ({pos})")
    await pg.click(".news-out summary")
    out_rows = pg.locator(".news-out .nrow")
    r.check(await out_rows.count() >= 1, "abre a lista dos deixados de fora")
    nome = (await out_rows.first.locator("b").text_content()).strip()
    r.check("Ainda não conferido" in await out_rows.first.text_content(), "ainda não conferido")
    await out_rows.first.click()
    await pg.wait_for_selector("dialog.modal .news li", timeout=10000)
    r.check(len(sent) == 1, f"um deixado de fora pode ser conferido sozinho ({nome})")
    await pg.click("dialog.modal .dlg-h [data-x]")
    await pg.wait_for_timeout(500)
    r.eq(await pg.locator(".news-out .nrow", has_text=nome).count(), 0, "conferido, sai dos deixados de fora")
    if pos[2] > 1:
        r.check(await pg.locator(".news-out[open]").count() == 1, "e a seção continua aberta, para conferir o próximo")
    r.check(" · 3 novidades · hoje" in await pg.locator("#p-news-list > div > .nlist .nrow", has_text=nome).first.text_content(), "e entra na lista, com o resultado (já vista)")

    # de novo na mesma semana: nada a conferir
    await pg.click('#p-news [data-act="news-all"]:not([data-todos])')
    await pg.locator(".toast", has_text="Tudo conferido nos últimos 7 dias").wait_for(timeout=15000)
    r.check(True, "conferir de novo na mesma semana não gasta a IA")

    # um item de outra categoria: nem a ficha confere (só eletrônicos)
    st, _, out = r.app.request("POST", "api/news", {"item": "coz-004"})
    r.eq((st, out.get("error")), (400, "As novidades são só dos eletrônicos."), "a geladeira (Cozinha) não é conferida")
    await r.open(pg, "#/novidades", "#p-news-list .nlist")
    if pos[2] > 1:
        r.eq(await pg.locator(".news-out:not([open])").count(), 1, "ao voltar à tela, os deixados de fora recolhidos de novo")
    todos = await pg.evaluate("[...document.querySelectorAll('#p-news-list .nrow b')].map(b => b.textContent)")
    r.check("Geladeira frost free inox" not in todos and "Smart TV 55 polegadas" in todos, "e não entra na lista: só eletrônicos")
    r.eq(await pg.locator("#view .chip").count(), 0, "e continua sem escolher categorias")

    # um item que deixa de ser eletrônico sai da lista: muda a categoria pela ficha (Ver item › Editar) e volta
    k_antes = await pg.evaluate("[...document.querySelectorAll('#p-news-list .nrow')].filter(b => !b.closest('.news-out')).length")
    rows = pg.locator("#p-news-list > div > .nlist .nrow")
    alvo = None
    for k in range(await rows.count()):
        b_, nm = (await rows.nth(k).locator("b").text_content()).strip(), await rows.nth(k).locator(".nm").text_content()
        if b_ != "Smart TV 55 polegadas" and "cômodos" not in nm:
            alvo = b_
            break
    await rows.filter(has_text=alvo).first.click()
    await pg.wait_for_selector("dialog.modal [data-item]", timeout=6000)
    await pg.click("dialog.modal [data-item]")
    await pg.wait_for_selector('dialog.sheet [data-act="item-edit"]', timeout=4000)
    await pg.click('dialog.sheet .acts [data-act="item-edit"], dialog.sheet [data-act="item-edit"].primary')
    await pg.wait_for_selector("#f-cat")
    await pg.select_option("#f-cat", "moveis")
    await pg.click('[data-ed="save"]')
    await pg.wait_for_selector("#f-cat", state="detached", timeout=6000)
    await pg.go_back()
    await pg.wait_for_selector("dialog.sheet", state="detached", timeout=4000)
    await pg.wait_for_timeout(500)
    todos = await pg.evaluate("[...document.querySelectorAll('#p-news-list .nrow b')].map(b => b.textContent)")
    r.check(alvo not in todos and "Smart TV 55 polegadas" in todos, f"deixou de ser eletrônico: sai das Novidades ({alvo})")
    # 1.49.1: o resumo conta os de agora (antes ficava o número do dia da conferência)
    k = await pg.evaluate("[...document.querySelectorAll('#p-news-list .nrow')].filter(b => !b.closest('.news-out')).length")
    foot = (await pg.text_content('[data-slot="news-job"]')).strip()
    r.check(f"{k - 2} de {k} com novidades novas" in foot and k == k_antes - 1, f"o resumo sem o que saiu, e sem as duas já vistas ({foot}, {k}, antes {k_antes})")

    # 1.62.0: conferido de novo sem nada que não estava antes: as mesmas 3, nenhuma nova; vai para depois dos que têm novas
    tv = next(i["id"] for i in r.data()["items"] if i["name"] == "Smart TV 55 polegadas")
    jid = r.api("POST", "api/news", {"item": tv})["id"]
    for _ in range(40):
        st_ = r.api("GET", f"api/news/{jid}")
        if st_["stage"] != "busy":
            break
        await pg.wait_for_timeout(250)
    r.eq([x.get("nova", False) for x in st_["news"]["novidades"]], [False, False, False], "buscar de novo: as que já estavam não são novas")
    await r.open(pg, "#/novidades", "#p-news-list .nlist")
    rows = await pg.evaluate(ROWS)
    linha = next(x for x in rows if x[0] == "Smart TV 55 polegadas")
    r.check(linha[1].startswith("Sala de estar · 3 novidades · hoje") and linha[2] == ["3"] and await pg.locator(".nrow", has_text="Smart TV 55 polegadas").locator(".pill.nova").count() == 0, f"sem nada novo: 3 novidades, o número sem a cor ({linha})")
    r.eq(rows[-1][0], "Smart TV 55 polegadas", "e vai para o fim, depois dos que têm novidades novas")
    await r.shot(pg, "lista-com-novas")
    foot = (await pg.text_content('[data-slot="news-job"]')).strip()
    r.check(f"{k - 2} de {k} com novidades novas" in foot, f"o resumo conta só os com novas ({foot})")
    await pg.locator(".nrow", has_text="Smart TV 55 polegadas").first.click()
    await pg.wait_for_selector("dialog.modal .news li", timeout=4000)
    r.eq(await pg.locator("dialog.modal .news .pill.nova").count(), 0, "na janela, nenhuma marcada Nova")
    await pg.click("dialog.modal .dlg-h [data-x]")
    await pg.wait_for_timeout(400)
    outro = rows[0][0]
    await pg.locator(".nrow", has_text=outro).first.click()
    await pg.wait_for_selector("dialog.modal .news li", timeout=4000)
    r.eq(await pg.locator("dialog.modal .news .pill.nova", has_text="Nova").count(), 3, f"e num com novas, cada uma marcada Nova ({outro})")
    await r.shot(pg, "novas-do-item")
    # 1.63.0: Apagar as novidades do equipamento: Buscar de novo e Apagar lado a lado, Ver item embaixo; pede confirmação
    f = await pg.evaluate("""[...document.querySelectorAll('dialog.modal .dlg-f .btn')].filter(b => !b.hidden).map(b => { const q = b.getBoundingClientRect();
      return [b.textContent.trim(), Math.round(q.width), Math.round(q.top)]; })""")
    r.check([x[0] for x in f] == ["Buscar de novo", "Apagar", "Ver item"] and f[0][1] == f[1][1] and f[0][2] == f[1][2] and f[2][2] > f[0][2] and f[2][1] > f[0][1] * 1.8,
            f"Buscar de novo e Apagar lado a lado, do mesmo tamanho; Ver item embaixo, na largura toda ({f})")
    await pg.click("dialog.modal [data-apagar]")
    await pg.wait_for_selector("dialog.modal.narrow [data-r]", timeout=4000)
    r.eq((await pg.text_content("dialog.modal.narrow h2")).strip(), "Apagar as novidades?", "pede confirmação")
    await pg.click('dialog.modal.narrow [data-r="1"]')
    await pg.locator(".toast", has_text="Novidades apagadas").wait_for(timeout=5000)
    await pg.wait_for_timeout(300)
    r.check("Nada novo além do que você apagou" in await pg.text_content("dialog.modal [data-slot=news]") and await pg.locator("dialog.modal [data-apagar]").is_hidden(),
            "a janela fica sem as novidades, sem o Apagar")
    await pg.click("dialog.modal .dlg-h [data-x]")
    await pg.wait_for_timeout(400)
    rows = await pg.evaluate(ROWS)
    linha = next(x for x in rows if x[0] == outro)
    r.check(" · Nada novo · hoje" in linha[1] and linha[2] == [] and rows[-1][0] == outro, f"na lista: Nada novo, sem o número, no fim ({linha}, {rows[-1][0]})")
    r.eq(r.api("GET", f"api/news?item={next(i['id'] for i in r.data()['items'] if i['name'] == outro)}")["news"]["apagadas"], 3, "e o servidor guarda quantas foram apagadas")
    # 1.217.6 (o dono, no OdisseIA: "tem que mostrar as novidades de jogos pendentes de leitura"; vale para todos): na ficha, a
    # novidade conta como lida quando a lista aparece na tela, não ao abrir a ficha com ela lá embaixo
    pid, tam = next(i["id"] for i in r.data()["items"] if i["name"] == rows[0][0]), pg.viewport_size
    await pg.set_viewport_size({"width": tam["width"], "height": 420})
    vistos.clear()
    await r.open(pg, f"#/i/{pid}", "dialog.sheet .inews .news li")
    await pg.wait_for_timeout(500)
    r.check(await pg.evaluate("document.querySelector('dialog.sheet .inews .news li').getBoundingClientRect().top > innerHeight") and not vistos,
            f"a ficha aberta com as novidades lá embaixo não dá elas como lidas ({vistos})")
    await pg.locator("dialog.sheet .inews .news li").first.scroll_into_view_if_needed()
    await pg.wait_for_timeout(500)
    r.eq([json.loads(v) for v in vistos], [{"item": pid}], "rolou até elas: lidas")
    r.eq(await pg.locator("dialog.sheet .inews .pill.nova").count(), 3, "e a ficha aberta ainda mostra o Nova desta vez")
    await pg.set_viewport_size(tam)
    # e pela ficha do item: Buscar de novo e Apagar lado a lado
    await r.open(pg, f"#/i/{tv}", "dialog.sheet h1")
    await pg.wait_for_selector('dialog.sheet [data-act="item-news-del"]', timeout=6000)
    b2 = await pg.evaluate("""[...document.querySelectorAll('dialog.sheet [data-slot="item-news"] .inews-acts .btn')].map(b => { const q = b.getBoundingClientRect(); return [b.textContent.trim(), Math.round(q.width), Math.round(q.top)]; })""")
    r.check([x[0] for x in b2] == ["Buscar de novo", "Apagar"] and b2[0][1:] == b2[1][1:], f"na ficha, Buscar de novo e Apagar lado a lado, do mesmo tamanho ({b2})")
    await r.shot(pg, "ficha-apagar")
    await pg.click('dialog.sheet [data-act="item-news-del"]')
    await pg.wait_for_selector("dialog.modal.narrow [data-r]", timeout=4000)
    await pg.click('dialog.modal.narrow [data-r="1"]')
    await pg.locator(".toast", has_text="Novidades apagadas").wait_for(timeout=5000)
    await pg.wait_for_timeout(300)
    r.check("Nada novo além do que você apagou" in await pg.text_content('dialog.sheet [data-slot="item-news"]') and await pg.locator('dialog.sheet [data-act="item-news-del"]').count() == 0,
            "na ficha também: sem as novidades, só o Buscar de novo")
    await pg.go_back()
    await pg.wait_for_selector("dialog.sheet", state="detached", timeout=4000)
    await r.open(pg, "#/novidades", "#p-news-list .nlist")

    # Apagar pesquisas › Apagar novidades, com confirmação
    await pg.wait_for_selector("#p-news-list .nlist .nrow", timeout=8000)
    clear = pg.locator('[data-act="news-clear"]')
    r.eq((await clear.text_content()).strip(), "Apagar novidades", "o botão Apagar novidades")
    w = await pg.evaluate("[...document.querySelectorAll('#p-news .oa .btn')].map(b => Math.round(b.getBoundingClientRect().width))")
    r.check(len(set(w)) == 1, f"os dois botões com a mesma largura ({w})")
    await clear.click()
    await pg.wait_for_selector("dialog.modal [data-r]", timeout=4000)
    r.eq((await pg.text_content("dialog.modal h2")).strip(), "Apagar as novidades?", "pede confirmação")
    await r.shot(pg, "limpar")
    await pg.click('dialog.modal [data-r="0"]')
    await pg.wait_for_timeout(400)
    r.check(len(r.api("GET", "api/news")["itens"]) > 0 and await pg.locator("#p-news-list .nlist .nrow").count() > 0, "Cancelar não apaga nada")
    rev = r.api("GET", "api/rev")["rev"]
    await clear.click()
    await pg.wait_for_selector("dialog.modal [data-r]", timeout=4000)
    await pg.click('dialog.modal [data-r="1"]')
    await pg.locator(".toast", has_text="Novidades apagadas").wait_for(timeout=5000)
    ov = r.api("GET", "api/news")
    r.check(ov["itens"] == {} and ov["triagem"] == {} and ov["ultima"] is None, "some tudo: as novidades e as escolhas da IA")
    r.eq(r.api("GET", "api/rev")["rev"], rev, "o inventário não muda")
    r.check("Toque em Os que faltam: a IA escolhe os equipamentos." in await pg.text_content('[data-slot="news-list"]'), "a lista volta ao começo")
    r.eq((await pg.text_content('[data-slot="news-job"]')).strip(), "", "sem o resumo da última conferência")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    await r.shot(pg, "limpo", full_page=True)
    await ctx.close()

    # Parar no meio: o que já foi conferido fica
    app2 = r.app
    r.app = None
    r.start(search=False)
    ctx, pg = await r.page(b, "estreito", "light", accent="verde")
    await r.open(pg, "#/novidades", '#p-news [data-act="news-all"]:not([data-todos])')
    r.check(await pg.evaluate(OVERFLOW), "no celular estreito, nada passa da largura")
    await pg.click('#p-news [data-act="news-all"]:not([data-todos])')
    await pg.wait_for_function("() => /Conferindo [2-9] de/.test(document.querySelector('.njob')?.textContent || '')", timeout=20000)
    await pg.click('[data-act="news-cancel"]')
    await pg.locator(".toast", has_text="Conferência parada").wait_for(timeout=5000)
    await pg.wait_for_timeout(1200)
    n = len(r.api("GET", "api/news")["itens"])
    r.check(n >= 1, f"Parar: o que já foi conferido ficou ({n})")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    await r.shot(pg, "parado", full_page=True)
    await ctx.close()

    # IA desligada: a aba some e o endereço volta para Dados
    r.api("PUT", "api/settings", {"ai": False})
    ctx, pg = await r.page(b, "cel", "light")
    await r.open(pg, "#/novidades", ".menu-list")
    r.check(pg.url.endswith("#/mais"), "IA desligada: o endereço de Novidades abre o menu Mais")
    r.check("Novidades" not in await pg.evaluate("[...document.querySelectorAll('.menu-row b')].map(b => b.textContent)"), "e o menu fica sem Novidades")
    await ctx.close()
    await b.close()
    app2.stop()


main("novidades_todos", body)
