"""Novidades › Apps do celular (1.56.0): a opção em Configurações › Opções (desligada de início), a seção Apps do celular
em Mais › Novidades (sem o Home Assistant, os apps de exemplo de um celular de teste), conferir todos com os apps, a janela
de um app (o guardado, sem chamar a IA), Deixar de fora (sai das Novidades e vai para Inativos, nas Opções) e Acompanhar
(volta e busca); 1.58.0: Todas as novidades, Só equipamentos e Só apps; Apps detectados como sub-opção, com Ver novidades e
os desligados em Inativos (n); no celular de 320 px e no computador, no escuro e no claro. 1.64.0: Limpar novidades,
Só equipamentos e Só apps. 1.66.0: Renomear um app. 1.67.0: Buscar app. 1.68.0: Apagar um app; Só eletrônicos; um botão por linha.
1.191.0: no Conferir novidades, só o Todos e o Os que faltam (saíram Todas as novidades, Só equipamentos e Só apps), lado a
lado, do mesmo tamanho: o Os que faltam pula os conferidos na semana; o Todos manda {todos: true} e confere de novo."""
import os
import re

from e2e_lib import OVERFLOW, TEXTS, helpers, main

APPS = "[...document.querySelectorAll('#p-news-apps [data-slot=\"news-apps\"] > .nlist .nrow')].map(b => [b.querySelector('b').textContent, b.querySelector('.nm').textContent, [...b.querySelectorAll('.pill')].map(p => p.textContent)])"


async def body(r, p):
    r.start(search=False)
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "dark", accent="laranja")

    # a opção, desligada de início
    await r.open(pg, "#/config/opcoes", "#p-news-opts")
    sw = '[data-input="news-apps"]'
    r.check(not await pg.is_checked(sw), "Apps do celular começa desligado")
    txt = await pg.text_content("#p-apps")
    # 1.186.0 (a skill textos, o IN5): sem o texto de cima; a frase da chave diz o que a IA faz (o sensor fica na Documentação)
    r.check("Apps do celular" in txt and "A IA também confere as novidades dos apps que vocês usam no celular." in txt
            and await pg.locator("#p-apps > .lead").count() == 0, "a frase da chave diz o que a IA faz, sem o texto de cima")
    r.eq((await pg.text_content("#p-apps h2")).strip(), "Apps do celular", "1.61.0: uma seção própria, depois de Novidades")
    await r.open(pg, "#/novidades", "#p-news")
    r.eq(await pg.locator("#p-news-apps").count(), 0, "desligada: sem a seção dos apps")
    r.check("apps" not in await pg.text_content("#p-news .lead"), "e o texto fala só dos eletrônicos")

    await r.open(pg, "#/config/opcoes", "#p-news-opts")
    await pg.click(f'label.switch:has({sw})')
    await pg.locator(".toast", has_text="Apps do celular ligados").wait_for(timeout=4000)
    r.check(await pg.is_checked(sw), "liga")
    r.check(r.data()["settings"]["news_apps"] is True, "fica gravado")
    r.check("eletrônicos e os apps" in await pg.text_content("#p-news-opts"), "o Conferir sozinho também fala dos apps")
    # 1.56.1: logo abaixo da opção, os apps detectados, recolhidos
    det = "#p-apps .apps-det"
    await pg.wait_for_selector(det, timeout=8000)
    pos = await pg.evaluate("""(() => { const li = document.querySelector('#p-apps .apps-det').closest('li'); const prev = li.previousElementSibling;
      return [!!prev.querySelector('[data-input="news-apps"]'), document.querySelector('#p-apps .apps-det').open]; })()""")
    r.eq(pos, [True, False], "Apps detectados logo abaixo da opção, recolhido")
    r.eq((await pg.text_content(f"{det} summary")).strip(), "Apps detectados (5)", "com a contagem")
    await pg.click(f"{det} summary")
    r.eq((await pg.text_content(f"{det} .help")).strip(), "Com o sensor: Pessoa de Teste.", "os celulares com o sensor ligado")
    linhas = await pg.evaluate(TEXTS, f"{det} .app-det .nm")
    r.eq(len(linhas), 5, "todos os apps que o sensor achou")
    r.check(all(x.startswith("Pessoa de Teste · usado hoje") and x.endswith("· novo") for x in linhas), f"de quem, quando foi usado e novo antes da IA escolher ({linhas[0]})")
    r.eq((await pg.evaluate(TEXTS, f"{det} .app-det b"))[:2], ["Casa Conectada", "Configurações"], "em ordem de nome")
    # 1.58.0: uma sub-opção de Apps do celular: um quadro recuado, sem a linha entre os dois
    sub = await pg.evaluate("""(() => { const o = document.querySelector('#p-apps [data-input="news-apps"]').closest('li'), d = document.querySelector('#p-apps .apps-det');
      const a = o.querySelector('.ot').getBoundingClientRect(), b = d.getBoundingClientRect();
      return [Math.round(b.left - a.left), getComputedStyle(o).borderBottomStyle, getComputedStyle(d).borderTopStyle, getComputedStyle(d).borderRadius]; })()""")
    r.check(sub[0] >= 12 and sub[1] == "none" and sub[2] == "solid" and sub[3] != "0px", f"Apps detectados recuado num quadro, logo abaixo de Apps do celular ({sub})")
    # o Ver novidades: um botão como os outros dos apps (no lugar da lupa), embaixo do nome e da chave; 1.68.0: com o
    # Renomear e o Apagar só com o ícone ao lado, na largura toda da linha
    bts = await pg.evaluate(f"""[...document.querySelectorAll("{det} .app-det-b")].map(b => {{ const li = b.closest('li').getBoundingClientRect(), r = b.getBoundingClientRect();
      const bs = [...b.querySelectorAll('.btn')], q = bs.map(x => x.getBoundingClientRect());
      return [bs.map(x => x.textContent.trim() || x.getAttribute('aria-label').split(' ')[0]), Math.round(q[0].height), Math.round(li.width - r.width),
        r.top > b.closest('li').querySelector('.switch').getBoundingClientRect().bottom - 1, q.every(x => Math.round(x.top) === Math.round(q[0].top)),
        Math.round(q[1].width), Math.round(q[2].width), bs[0].scrollWidth <= bs[0].clientWidth + 1, Math.round(q[0].width)]; }})""")
    r.check(all(x[0] == ["Ver novidades", "Renomear", "Apagar"] for x in bts), f"cada app com Ver novidades, Renomear e Apagar ({bts[0][0]})")
    # 1.179.4 (o dono: "devem ter o mesmo tamanho"): o Ver novidades com a metade da linha, como o Novo app de baixo; o
    # Renomear e o Apagar, só com o ícone, dividem a outra metade (vão de 10 px)
    r.check(all(x[1] == 50 and x[2] <= 1 and x[3] and x[4] and abs(x[5] - x[6]) <= 1 and abs(x[8] - (x[5] + x[6] + 10)) <= 2 and x[7] for x in bts),
            f"numa linha, na largura toda, embaixo do nome e da chave; Ver novidades com a metade, Renomear e Apagar só com o ícone dividindo a outra ({bts[0]})")
    r.eq(await pg.locator(f"{det} .app-det .ic use[href='#i-search']").count(), 0, "sem a lupa")
    chaves = f"{det} [data-input='app-considerar']"
    r.eq(await pg.evaluate(f"[...document.querySelectorAll(\"{chaves}\")].map(i => i.checked)"), [True] * 5, "1.57.0: cada um com a sua chave, ligada de início")
    # 1.57.0: buscar as novidades de um app só, pela linha dele (um novo busca na hora)
    await pg.click(f"{det} [data-act='app-open'][data-id='com.exemplo.musicaja']")
    await pg.wait_for_selector("dialog.modal .news li", timeout=10000)
    r.eq((await pg.text_content("dialog.modal .news-of")).strip(), "Música Já", "a linha abre as novidades do app")
    await pg.click("dialog.modal [data-x]")
    musica = await pg.text_content(f"{det} li:has([data-id='com.exemplo.musicaja']) .nm")
    r.check("novo" not in musica, f"depois de buscar, não é mais novo ({musica.strip()})")
    # 1.66.0: Renomear: o nome novo vale na lista e nas Novidades; vazio volta ao de antes
    await pg.click(f"{det} [data-act='app-rename'][data-id='com.exemplo.musicaja']")
    await pg.wait_for_selector("dialog.modal #an-name", timeout=4000)
    r.eq(((await pg.text_content("dialog.modal .dlg-h h2")).strip(), await pg.input_value("dialog.modal #an-name")), ("Renomear app", "Música Já"), "a janela, com o nome de agora")
    await pg.fill("dialog.modal #an-name", "Música Já Premium")
    await pg.click("dialog.modal [data-ok]")
    await pg.locator(".toast", has_text="Renomeado: Música Já Premium").last.wait_for(timeout=4000)
    r.check("Música Já Premium" in await pg.evaluate(TEXTS, f"{det} .app-det b"), "o nome novo na lista")
    musica = next(a for a in r.api("GET", "api/news")["apps"]["lista"] if a["pacote"] == "com.exemplo.musicaja")
    r.eq((musica["nome"], musica.get("renomeado")), ("Música Já Premium", True), "fica gravado")
    await pg.click(f"{det} [data-act='app-rename'][data-id='com.exemplo.musicaja']")
    await pg.wait_for_selector("dialog.modal #an-name", timeout=4000)
    await pg.fill("dialog.modal #an-name", "")
    await pg.click("dialog.modal [data-ok]")
    await pg.locator(".toast", has_text=re.compile(r"Renomeado: Música Já$")).last.wait_for(timeout=4000)
    r.eq(next(a for a in r.api("GET", "api/news")["apps"]["lista"] if a["pacote"] == "com.exemplo.musicaja")["nome"], "Música Já", "vazio: volta ao nome de antes")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    await r.shot(pg, "opcoes")
    await pg.click('label.switch:has([data-input="news-auto"])')  # mexer em outra opção não fecha a lista
    await pg.wait_for_selector(f"{det}[open]", timeout=4000)
    r.check(True, "aberto, fica aberto enquanto a tela está aberta")
    await pg.click('label.switch:has([data-input="news-auto"])')
    await pg.locator(".toast", has_text="Conferir sozinho desligado").wait_for(timeout=4000)

    # a seção na tela das Novidades, antes da primeira conferência
    await r.open(pg, "#/novidades", "#p-news-apps")
    await pg.wait_for_selector('[data-slot="news-apps"] p', timeout=8000)
    r.check("dos seus eletrônicos e dos apps do celular" in await pg.text_content("#p-news .lead"), "o texto do alto fala dos apps")
    r.eq((await pg.text_content("#p-news-apps h2")).strip(), "Apps do celular", "a seção depois dos equipamentos")
    sl = await pg.text_content('[data-slot="news-apps"]')
    r.check("Música Já" in sl and "4 apps novos entram na próxima conferência." in sl, f"o buscado sozinho já está na lista; os outros, na próxima ({sl.strip()[:80]})")

    # 1.191.0 (o dono: "padronizar os botoes"; "ou é todos, ou é os que faltam"): o Todos e o Os que faltam, lado a lado, do
    # mesmo tamanho (saíram Todas as novidades, Só equipamentos e Só apps)
    bts = await pg.evaluate("""[...document.querySelectorAll('#p-news .oa .btn')].map(b => { const q = b.getBoundingClientRect();
      return [b.textContent.trim(), b.dataset.act, b.dataset.so, !!b.dataset.todos, Math.round(q.width), Math.round(q.height), Math.round(q.top), !!b.querySelector('svg')]; })""")
    r.eq([tuple(x[:4]) for x in bts], [("Todos", "news-all", "", True), ("Os que faltam", "news-all", "", False)], "o Todos e o Os que faltam, nessa ordem")
    r.check(len(bts) == 2 and bts[0][4:7] == bts[1][4:7] and all(x[7] for x in bts), f"do mesmo tamanho, na mesma linha, com o ícone ({bts})")
    # Os que faltam, a primeira vez: os equipamentos e os apps
    FALTAM, TODOS = '#p-news [data-act="news-all"][data-so=""]:not([data-todos])', '#p-news [data-act="news-all"][data-todos]'
    await pg.click(FALTAM)
    await pg.locator(".toast", has_text="Conferidos").wait_for(timeout=60000)
    await pg.wait_for_selector("#p-news-apps .nlist .nrow", timeout=8000)
    rows = await pg.evaluate(APPS)
    r.eq([x[0] for x in rows], ["Casa Conectada", "Mercadinho", "Música Já"], "os apps que a IA escolheu, em ordem")
    r.check(all(x[1].startswith("Pessoa de Teste · 2 novas de 2 · hoje") for x in rows if x[0] != "Música Já"), f"de quem é o celular, quantas novidades novas e quando ({rows[0][1]})")
    r.check(next(x for x in rows if x[0] == "Música Já")[1].startswith("Pessoa de Teste · 2 novidades · hoje"), "1.68.0: o Música Já, aberto antes, já foi visto")
    r.check(all(x[2] == ["2"] for x in rows) and await pg.locator("#p-news-apps .nrow .pill.nova").count() == len(rows) - 1, "quantas novas ao lado, na cor do app (1.62.0: a primeira vez, tudo novo; o visto, sem a cor)")
    r.eq(await pg.locator("#p-news-apps .news-out").count(), 0, "1.58.0: sem os deixados de fora aqui (ficam nas Opções, em Inativos)")
    # 1.154.0: a busca do cartão saiu; o Procurar do alto das Pesquisas da IA acha os apps
    r.eq(await pg.locator('[data-input="news-apps-busca"]').count(), 0, "sem a busca dentro do cartão")
    r.api("POST", "/api/news/apps/adicionar", {"apps": [{"pacote": f"com.exemplo.extra{i}", "nome": n} for i, n in enumerate(["Ônibus Já", "Padaria", "Farmácia", "Banco Azul", "Clima"])]})
    await r.open(pg, "#/novidades", "#p-news-apps")
    await pg.wait_for_selector("#p-news-apps .nlist", timeout=8000)
    r.eq(await pg.locator('[data-input="news-apps-busca"]').count(), 0, "nem com mais de 6")
    await pg.fill("#busca-pesq", "onibus")
    await pg.wait_for_selector("#pp.pesq-tudo #p-news-apps .nlist", timeout=8000)
    await pg.wait_for_timeout(300)
    vis = await pg.evaluate("[...document.querySelectorAll('#p-news-apps .nlist > li:not([hidden]) b')].map(b => b.textContent)")
    r.eq(vis, ["Ônibus Já"], "a busca deixa só o que bate, sem acento")
    await pg.fill("#busca-pesq", "zzz")
    r.check(await pg.locator('[data-busca-nada="pesq"]').is_visible() and await pg.locator("#p-news-apps .nlist > li:not([hidden])").count() == 0, "nada: o aviso")
    await pg.fill("#busca-pesq", "")
    await pg.wait_for_selector("#p-news-apps .nlist", timeout=8000)
    r.check(await pg.locator("#p-news-apps .nlist > li:not([hidden])").count() >= 7, "vazia: todos de novo")
    for i in range(5):  # os de mentira saem (o resto do teste conta os apps de antes)
        r.api("DELETE", f"/api/news/app?pacote=com.exemplo.extra{i}")
    await r.open(pg, "#/novidades", "#p-news-apps")
    await pg.wait_for_selector("#p-news-apps .nlist .nrow", timeout=8000)
    foot = await pg.text_content('[data-slot="news-job"]')
    r.check("com novidades" in foot, f"o resumo conta os apps também ({foot.strip()})")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    await r.shot(pg, "depois", full_page=True)

    # a janela de um app: o que já foi conferido, sem chamar a IA
    sent = []
    pg.on("request", lambda q: sent.append(q.url) if q.method in ("POST", "PUT") and "/api/news" in q.url and not q.url.endswith("/api/news/visto") else None)
    await pg.locator("#p-news-apps .nrow", has_text="Casa Conectada").click()
    await pg.wait_for_selector("dialog.modal .news li", timeout=4000)
    r.eq(sent, [], "abre o guardado, sem chamar a IA")
    r.eq((await pg.text_content("dialog.modal .news-of")).strip(), "Casa Conectada", "o nome do app")
    r.eq(await pg.evaluate(TEXTS, "dialog.modal .dlg-f button:not([hidden])"), ["Buscar de novo", "Apagar", "Deixar de fora"], "Buscar de novo, Apagar e Deixar de fora")
    await r.shot(pg, "janela")

    # Deixar de fora: fecha e o app sai das Novidades
    await pg.click("dialog.modal [data-fora]")
    await pg.locator(".toast", has_text="Casa Conectada: deixado de fora").wait_for(timeout=4000)
    r.eq(await pg.locator("dialog.modal").count(), 0, "a janela fecha")
    r.eq([x[0] for x in await pg.evaluate(APPS)], ["Mercadinho", "Música Já"], "sai da lista")
    r.eq(await pg.locator("#p-news-apps .news-out").count(), 0, "sem os deixados de fora aqui")

    # Os que faltam de novo: os da semana já estão em dia, termina sem buscar nada
    corpos = []
    pg.on("request", lambda q: corpos.append(q.post_data) if q.method == "POST" and q.url.endswith("/api/news/all") else None)
    await pg.click(FALTAM)
    await pg.locator(".toast", has_text="Tudo conferido nos últimos 7 dias.").wait_for(timeout=30000)
    r.eq(corpos, ['{"so":""}'], "Os que faltam: pula os conferidos na semana")
    # o Todos: confere de novo os equipamentos e os apps, também os de há pouco
    await pg.wait_for_selector('#p-news [data-act="news-cancel"]', state="detached", timeout=10000)
    corpos.clear()
    await pg.click(TODOS)
    await pg.wait_for_selector('#p-news [data-act="news-cancel"]', timeout=6000)
    r.check(await pg.is_disabled(TODOS) and await pg.is_disabled(FALTAM), "conferindo, o Todos e o Os que faltam ficam inativos")
    await pg.locator(".toast", has_text="Conferidos").wait_for(timeout=60000)
    r.eq(corpos, ['{"so":"","todos":true}'], "Todos: manda todos: true")
    conf = int(re.search(r"Conferidos (\d+)", await pg.locator("#toasts .tmsg", has_text="Conferidos").last.inner_text()).group(1))
    r.check(conf >= 3, f"e confere de novo, até os da semana ({conf})")
    await pg.wait_for_selector('#p-news [data-act="news-cancel"]', state="detached", timeout=10000)
    r.check(not await pg.is_disabled(TODOS) and not await pg.is_disabled(FALTAM), "acabada a conferência, os dois voltam")
    await pg.click("#p-news-apps [data-act='app-open'][data-id='com.exemplo.mercadinho']")
    await pg.wait_for_selector("dialog.modal .news li", timeout=10000)
    # 1.70.0: Apagar as novidades do app, como as de um equipamento: pede confirmação, somem e não voltam ao buscar de novo
    r.check(await pg.locator("dialog.modal .dlg-f [data-apagar]").is_visible(), "1.70.0: Apagar, no pé da janela, como nas outras pesquisas (1.216.0)")
    await r.shot(pg, "app-apagar")
    await pg.click("dialog.modal [data-apagar]")
    await pg.click("dialog.modal.narrow [data-r='1']")
    await pg.locator(".toast", has_text="Novidades apagadas.").last.wait_for(timeout=4000)
    r.eq(await pg.locator("dialog.modal .news li").count(), 0, "as novidades do app somem")
    merc = next(a for a in r.api("GET", "api/news")["apps"]["lista"] if a["pacote"] == "com.exemplo.mercadinho")
    r.eq((merc["res"]["news"]["novidades"], merc["res"]["news"]["apagadas"] > 0), ([], True), "gravado no servidor")
    await pg.click("dialog.modal [data-again]")
    await pg.wait_for_function("() => !document.querySelector('dialog.modal .wbusy')", timeout=15000)
    r.eq(await pg.locator("dialog.modal .news li").count(), 0, "buscar de novo: as apagadas não voltam")
    await pg.click("dialog.modal [data-x]")

    # Acompanhar: nas Opções, em Inativos, o Ver novidades do app deixado de fora; volta e busca
    await r.open(pg, "#/config/opcoes", "#p-news-opts")
    await pg.wait_for_selector(det, timeout=8000)
    if not await pg.eval_on_selector(det, "d => d.open"):
        await pg.click(f"{det} summary")
    inat = f"{det} .apps-inativos"
    r.eq((await pg.text_content(f"{inat} > summary")).strip(), "Inativos (3)", "os desligados no fim, em Inativos, com a contagem")
    r.check(not await pg.eval_on_selector(inat, "d => d.open"), "recolhidos")
    r.eq(await pg.evaluate(TEXTS, f"{inat} .app-det b"), ["Casa Conectada", "Configurações", "Tela inicial"], "o deixado de fora e os que a IA deixou")
    await pg.click(f"{inat} > summary")
    await pg.click(f"{inat} [data-act='app-open'][data-id='com.exemplo.casaconectada']")
    await pg.wait_for_selector("dialog.modal [data-dentro]:not([hidden])", timeout=4000)
    r.check("Deixado de fora das novidades." in await pg.text_content("dialog.modal .dlg-b"), "um deixado de fora diz isso")
    r.eq(await pg.evaluate(TEXTS, "dialog.modal .dlg-f button:not([hidden])"), ["Acompanhar"], "e só oferece Acompanhar")
    sent.clear()
    await pg.click("dialog.modal [data-dentro]")
    await pg.wait_for_selector("dialog.modal .news li", timeout=10000)
    r.check(any("/api/news/app" in u for u in sent), "Acompanhar busca as novidades")
    await pg.click("dialog.modal [data-x]")
    r.check("Casa Conectada" not in await pg.evaluate(TEXTS, f"{inat} .app-det b"), "sai dos Inativos")
    r.check(await pg.locator(f"{inat}[open]").count() == 1, "Inativos continua aberto enquanto a tela está aberta")
    await r.open(pg, "#/novidades", "#p-news-apps")
    await pg.wait_for_selector("#p-news-apps .nlist .nrow", timeout=8000)
    r.check("Casa Conectada" in [x[0] for x in await pg.evaluate(APPS)], "volta para a lista das Novidades")

    # celular pequeno, claro, e computador
    ctx2, pg2 = await r.page(b, "estreito", "light", accent="verde")
    await r.open(pg2, "#/novidades", "#p-news-apps")
    await pg2.wait_for_selector("#p-news-apps .nlist .nrow", timeout=8000)
    r.check(await pg2.evaluate(OVERFLOW), "320 px: sem rolagem para o lado")
    await r.shot(pg2, "320-claro", full_page=True)
    await r.open(pg2, "#/config/opcoes", "#p-news-opts")
    await pg2.wait_for_selector(det, timeout=8000)
    await pg2.click(f"{det} summary")
    cort = await pg2.evaluate(f"""[...document.querySelectorAll("{det} .app-det-b .btn")].filter(b => b.scrollWidth > b.clientWidth + 1 || b.getBoundingClientRect().height > 60).map(b => b.textContent.trim())""")
    r.eq(cort, [], "320 px: Ver novidades sem cortar o texto")
    ctx3, pg3 = await r.page(b, "pc", "dark")
    await r.open(pg3, "#/novidades", "#p-news-apps")
    await pg3.wait_for_selector("#p-news-apps .nlist .nrow", timeout=8000)
    await r.shot(pg3, "computador", full_page=True)

    # nas Opções, depois da conferência: quem é acompanhado e quem ficou de fora
    await r.open(pg, "#/config/opcoes", "#p-news-opts")
    await pg.wait_for_selector(det, timeout=8000)
    await pg.click(f"{det} summary")
    if not await pg.eval_on_selector(inat, "d => d.open"):
        await pg.click(f"{inat} > summary")
    estados = dict(await pg.evaluate(f"""[...document.querySelectorAll("{det} .app-det")].map(r => [r.querySelector('b').textContent, r.querySelector('input').checked])"""))
    r.eq(estados, {"Casa Conectada": True, "Configurações": False, "Mercadinho": True, "Música Já": True, "Tela inicial": False},
         "acompanhados ligados, os que a IA deixou de fora desligados")
    r.eq(await pg.evaluate(TEXTS, f"{det} > .app-det-l .app-det b"), ["Casa Conectada", "Mercadinho", "Música Já"], "os ligados primeiro")
    r.check("a IA deixou de fora" in await pg.text_content(f"{det} li:has([data-id='com.android.settings']) .nm"), "com o porquê")
    cortados = await pg.evaluate(f"""[...document.querySelectorAll("{det} .app-det b, {det} .app-det .nm")].filter(e => e.scrollWidth > e.clientWidth + 1).length""")
    r.eq(cortados, 0, "nenhum texto cortado")
    # desconsiderar um app: desligado, sai da pesquisa e vai para Inativos
    await pg.click(f"{det} li:has([data-id='com.exemplo.mercadinho']) label.switch")
    await pg.locator(".toast", has_text="Mercadinho: deixado de fora").wait_for(timeout=4000)
    r.check(await pg.locator(f"{det}[open]").count() == 1, "a lista continua aberta")
    r.check("Mercadinho" in await pg.evaluate(TEXTS, f"{inat} .app-det b"), "vai para Inativos")
    merc = next(a for a in r.api("GET", "api/news")["apps"]["lista"] if a["pacote"] == "com.exemplo.mercadinho")
    r.eq((merc["conferir"], merc["manual"], merc["res"]), (False, True, None), "fica fora da pesquisa, pela escolha da pessoa")
    r.check("a IA deixou de fora" not in await pg.text_content(f"{det} li:has([data-id='com.exemplo.mercadinho']) .nm"), "sem dizer que foi a IA")
    # e trazer de volta um que a IA deixou de fora
    await pg.click(f"{det} li:has([data-id='com.android.launcher3']) label.switch")
    await pg.locator(".toast", has_text="Tela inicial: acompanhado").wait_for(timeout=4000)
    tela = next(a for a in r.api("GET", "api/news")["apps"]["lista"] if a["pacote"] == "com.android.launcher3")
    r.eq((tela["conferir"], tela["manual"]), (True, True), "a escolha da pessoa vale sobre a da IA")
    r.check("Tela inicial" in await pg.evaluate(TEXTS, f"{det} > .app-det-l .app-det b"), "ligado, sai de Inativos")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    await r.shot(pg, "opcoes-depois")
    # 1.59.0: Encontrar com IA: um print (e os nomes colados), a IA lê, a pessoa marca e eles entram em Apps detectados
    await pg.click(f"{det} [data-act='apps-ia']")
    await pg.wait_for_selector("dialog.modal [data-af-act='fotos']", timeout=4000)
    r.eq((await pg.text_content("dialog.modal .dlg-h h2")).strip(), "Encontrar com IA", "a janela")
    r.check(await pg.is_disabled("dialog.modal [data-af-act='ler']"), "sem print nem texto, nada a ler")
    async with pg.expect_file_chooser() as fc:
        await pg.click("dialog.modal [data-af-act='fotos']")
    await (await fc.value).set_files(os.path.join(helpers.FIXTURE, "thumbs", "sala-1.jpg"))
    await pg.wait_for_selector("dialog.modal .af-foto img", timeout=4000)
    await pg.fill("dialog.modal #af-txt", "Banco Lua, Mapa Fácil")
    await pg.click("dialog.modal [data-af-act='ler']")
    await pg.wait_for_selector("dialog.modal .apps-achados", timeout=10000)
    achados = await pg.evaluate("""[...document.querySelectorAll('dialog.modal .apps-achados li')].map(l => [l.querySelector('b').textContent, l.querySelector('input').checked, l.querySelector('input').disabled, (l.querySelector('small') || {}).textContent || ''])""")
    r.eq(achados, [["Casa Conectada", False, True, "já está em Apps detectados"], ["Banco Lua", True, False, ""], ["Mapa Fácil", True, False, ""],
                   ["Configurações", False, True, "já está em Apps detectados"]], "o que já está vem marcado e desligado; o resto, marcado")
    r.eq((await pg.text_content("dialog.modal [data-af-act='add']")).strip(), "Adicionar 2 apps", "Adicionar com a contagem")
    await r.shot(pg, "encontrar")
    await pg.click("dialog.modal [data-af-act='add']")
    await pg.locator(".toast", has_text="2 apps adicionados").wait_for(timeout=4000)
    r.eq(await pg.locator("dialog.modal").count(), 0, "a janela fecha")
    nomes = await pg.evaluate(TEXTS, f"{det} > .app-det-l .app-det b")
    r.check("Banco Lua" in nomes and "Mapa Fácil" in nomes, f"entram em Apps detectados, ligados ({nomes})")
    r.check("pela IA" in await pg.text_content(f"{det} li:has([data-id='ia.mapa_facil']) .nm"), "com pela IA")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    # 1.67.0: Buscar app (com mais de 6 apps): pelo nome ou pelo pacote, sem acento; um que está em Inativos abre a lista
    busca = f"{det} [data-input='apps-busca']"
    VIS = f"""[...document.querySelectorAll("{det} .app-det")].filter(l => !l.hidden && l.offsetParent).map(l => l.querySelector('b').textContent)"""
    r.check(await pg.locator(busca).is_visible(), "Buscar app aparece")
    hb = await pg.evaluate(f"""(() => {{ const i = document.querySelector("{busca}"); return [Math.round(i.getBoundingClientRect().height), !!i.parentNode.querySelector('svg')]; }})()""")
    r.eq(hb, [50, True], "da altura dos outros campos, com a lupa")
    # 1.169.0 (o dono: "parece que os espaçamentos estão fora do padrão"): o texto, o Encontrar com IA, o Procurar e a
    # linha do primeiro app com o mesmo vão
    vaos = await pg.evaluate(f"""(() => {{ const d = document.querySelector("{det}"), r = (s) => d.querySelector(s).getBoundingClientRect();
      const h = d.querySelector(':scope > .help'), b = r(':scope > .app-det-ia'), s = r(':scope > .busca-rapida'), l = r(':scope > .app-det-l > .app-det');
      return [h ? Math.round(b.top - h.getBoundingClientRect().bottom) : 12, Math.round(s.top - b.bottom), Math.round(l.top - s.bottom)]; }})()""")
    r.eq(vaos, [12, 12, 12], "o texto, o Encontrar com IA, o Procurar e a lista: 12 px entre um e outro")
    await pg.fill(busca, "MAPA facil")
    r.eq(await pg.evaluate(VIS), ["Mapa Fácil"], "pelo nome, sem acento nem maiúsculas")
    await pg.fill(busca, "launcher")
    r.eq(await pg.evaluate(VIS), ["Tela inicial"], "pelo pacote")
    await pg.fill(busca, "mercad")
    r.check(await pg.evaluate(VIS) == ["Mercadinho"] and await pg.eval_on_selector(inat, "d => d.open"), "um de Inativos: a lista abre")
    await pg.fill(busca, "xyz")
    r.check(await pg.evaluate(VIS) == [] and await pg.locator(f"{det} [data-apps-nada]").is_visible()
            and "Nada com esse nome. Tente outra palavra." in await pg.text_content(f"{det} [data-apps-nada]"), "nada: diz que não achou")
    await r.shot(pg, "buscar-app")
    await pg.fill(busca, "")
    r.check(len(await pg.evaluate(VIS)) >= 7 and await pg.locator(f"{det} [data-apps-nada]").is_hidden(), "vazio: todos de novo")
    # 1.68.0: Apagar um app: pede confirmação, sai da lista (e do que foi achado)
    await pg.click(f"{det} [data-act='app-del'][data-id='ia.mapa_facil']")
    await pg.wait_for_selector("dialog.modal.narrow [data-r]", timeout=4000)
    r.eq((await pg.text_content("dialog.modal.narrow h2")).strip(), "Apagar Mapa Fácil?", "pede confirmação")
    await pg.click('dialog.modal.narrow [data-r="1"]')
    await pg.locator(".toast", has_text="Mapa Fácil apagado").wait_for(timeout=4000)
    r.check("Mapa Fácil" not in await pg.evaluate(TEXTS, f"{det} .app-det b"), "sai de Apps detectados")
    r.check(all(a["pacote"] != "ia.mapa_facil" for a in r.api("GET", "api/news")["apps"]["lista"]), "e do servidor")

    await r.open(pg, "#/novidades", "#p-news-apps")
    await pg.wait_for_selector("#p-news-apps .nlist .nrow", timeout=8000)
    r.check("Mercadinho" not in [x[0] for x in await pg.evaluate(APPS)], "nas Novidades, o desconsiderado sai da lista")

    # 1.64.0: Apagar pesquisas: todas, só as dos equipamentos e só as dos apps; 1.68.0: um por linha, do mesmo tamanho
    bl = await pg.evaluate("""[...document.querySelectorAll('#p-news-clear .oa .btn')].map(b => { const q = b.getBoundingClientRect();
      return [b.textContent.trim(), Math.round(q.width), Math.round(q.top), !!b.querySelector('svg')]; })""")
    r.check([x[0] for x in bl] == ["Apagar todas", "Apagar as dos equipamentos", "Apagar as dos apps"] and all(x[3] for x in bl) and len({x[1] for x in bl}) == 1
            and bl[0][2] < bl[1][2] < bl[2][2], f"Apagar pesquisas: um por linha, do mesmo tamanho ({bl})")
    verm = await pg.evaluate("[...document.querySelectorAll('#p-news-clear .oa .btn')].map(b => b.classList.contains('danger') && !!b.querySelector('use[href=\"#i-trash\"]'))")
    r.check(len(verm) == 3 and all(verm), f"1.122.8: os três em vermelho, com a lixeira ({verm})")
    await r.shot(pg, "limpar")
    eq_antes = r.api("GET", "api/news")["itens"]
    antes = [x for x in await pg.evaluate(APPS) if "não conferido" not in x[1]]
    r.check(antes and eq_antes, f"há apps e equipamentos com novidades antes de apagar ({antes[:2]})")
    # as dos apps: os apps sem novidades, os equipamentos como estavam
    await pg.click('#p-news-clear [data-act="news-clear"][data-so="apps"]')
    await pg.wait_for_selector("dialog.modal.narrow [data-r]", timeout=4000)
    r.eq((await pg.text_content("dialog.modal.narrow h2")).strip(), "Apagar as novidades dos apps?", "a confirmação diz o quê")
    await pg.click('dialog.modal.narrow [data-r="1"]')
    await pg.locator(".toast", has_text="Novidades dos apps apagadas").wait_for(timeout=5000)
    await pg.wait_for_timeout(300)
    depois = await pg.evaluate(APPS)
    r.check(all("Ainda não conferido" in x[1] and x[2] == [] for x in depois), f"as dos apps: nenhum app com novidades ({depois[:3]})")
    r.eq(r.api("GET", "api/news")["itens"], eq_antes, "e os equipamentos ficam")
    await pg.reload()
    await pg.wait_for_selector("#p-news-apps .nlist .nrow", timeout=8000)
    r.check(all("Ainda não conferido" in x[1] for x in await pg.evaluate(APPS)), "e continuam apagadas ao abrir de novo")
    # as dos equipamentos: os equipamentos sem novidades
    await pg.click('#p-news-clear [data-act="news-clear"][data-so="itens"]')
    await pg.wait_for_selector("dialog.modal.narrow [data-r]", timeout=4000)
    r.eq((await pg.text_content("dialog.modal.narrow h2")).strip(), "Apagar as novidades dos equipamentos?", "a confirmação dos equipamentos")
    await pg.click('dialog.modal.narrow [data-r="1"]')
    await pg.locator(".toast", has_text="Novidades dos equipamentos apagadas").wait_for(timeout=5000)
    r.eq(r.api("GET", "api/news")["itens"], {}, "as dos equipamentos: nenhum com novidades")

    # desligada de novo: some da tela, e a API recusa
    r.api("PUT", "api/settings", {"news_apps": False})
    await r.open(pg, "#/novidades", "#p-news")
    await pg.wait_for_timeout(300)
    r.eq(await pg.locator("#p-news-apps").count(), 0, "desligada: a seção some")
    st, _, out = r.app.request("POST", "api/news/app", {"pacote": "com.exemplo.casaconectada"})
    r.eq(st, 409, "e conferir um app é recusado")


if __name__ == "__main__":
    main("e2e_novidades_apps", body)
