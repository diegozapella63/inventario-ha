"""Apps do computador (1.176.0; o dono: "quero aba com apps do computador, com opção de criar via correria no chat,
pesquisar em lote, adicionar através de ia, adicionar manualmente"): a opção em Configurações › Opções (desligada de
início), o Novo app (o nome recusado vazio), o Encontrar com IA (o que já está e o do sistema), o Renomear, o cartão em
Pesquisas da IA › Novidades ao lado do dos apps do celular, a janela de um app (sem o Acompanhar e o Deixar de fora), o
Apagar, em 320 px sem rolar para o lado, e o Adicionar pelo CorrerIA (1.179.1, o dono: "Tirar app do computador aqui do
menu": o ?novo=app_pc&janela=1 não vale mais). 1.191.0: no cartão, só o Novo app (na cor normal, sem o laranja) e o
Encontrar com IA (saíram o Conferir todos e o Escolher quais); os apps do computador entram no Os que faltam e no Todos do
Conferir novidades (o Todos confere de novo os de há pouco); e o cartão Apps do celular ganha o mesmo par (o Novo app grava
nos apps do celular; o repetido dá o erro)."""
from e2e_lib import OVERFLOW, TEXTS, main

MOLDURA = """<!doctype html><meta charset="utf-8"><title>Moldura</title>
<body style="margin:0"><iframe id="q" style="display:block;width:100vw;height:100vh;border:0"></iframe>
<script>
window.msgs = [];
addEventListener("message", (e) => { if (e.source === document.getElementById("q").contentWindow) msgs.push(e.data); });
window.abrir = (u) => { msgs = []; const v = document.getElementById("q"), f = v.cloneNode(); f.src = u; v.replaceWith(f); };
</script>"""

DET = "#p-pc .pc-det"
# o resumo de uma lista dentro do cartão: como o .uso-ult (Últimos pedidos), na cor do app (--tag-text), com a seta e o ícone
RESUMO = """s => { const c = getComputedStyle(s), p = document.createElement('i'); p.style.color = 'var(--tag-text)'; s.appendChild(p);
  const cor = getComputedStyle(p).color; p.remove(); return [c.display, c.listStyleType, c.fontWeight, c.gap, c.color === cor, s.querySelectorAll('svg').length]; }"""
CARTAO = "#p-news-pc"


async def body(r, p):
    r.start(search=False)
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "dark", accent="azul")

    # a opção, desligada de início
    await r.open(pg, "#/config/opcoes", "#p-news-opts")
    sw = '[data-input="news-pc"]'
    r.check(not await pg.is_checked(sw), "Apps do computador começa desligado")
    r.eq((await pg.text_content("#p-pc h2")).strip(), "Apps do computador", "um cartão próprio, depois do dos apps do celular")
    r.eq(await pg.evaluate("document.querySelector('#p-apps').nextElementSibling.id"), "p-pc", "logo depois dos Apps do celular")
    await r.open(pg, "#/novidades", "#p-news")
    r.eq(await pg.locator(CARTAO).count(), 0, "desligada: sem o cartão em Novidades")
    r.check("computador" not in await pg.text_content("#p-news .lead"), "e o texto não fala deles")

    await r.open(pg, "#/config/opcoes", "#p-news-opts")
    await pg.click(f"label.switch:has({sw})")
    await pg.locator(".toast", has_text="Apps do computador ligados").wait_for(timeout=4000)
    r.check(r.data()["settings"]["news_pc"] is True, "fica gravado")
    await pg.wait_for_selector(DET, timeout=8000)
    r.check(await pg.eval_on_selector(DET, "d => d.open"), "a lista vem aberta")
    # 1.186.0 (o dono: "quem usou deve estar no mesmo padrão de como criar outra chave"): o resumo como o dos Últimos pedidos
    # 1.207.0: o cartão pode ser desenhado de novo entre achar o resumo e ler o estilo (o CI da 1.206.0 falhou só no GitHub, com
    # o estilo vazio de um resumo que já tinha saído da tela): espera o resumo na tela, com o estilo, e então lê
    # depois de esperar, o eval_on_selector ainda achava o resumo num passo e lia o estilo noutro, e entre os dois o cartão
    # era desenhado de novo (o CI depois da 1.208.0: o estilo vazio de um resumo fora da tela): acha e lê num passo só, até ter estilo
    lido = await pg.wait_for_function(f"() => {{ const s = document.querySelector('{DET} > summary'); if (!s) return false; const v = ({RESUMO})(s); return v[0] ? v : false; }}", timeout=5000)
    r.eq(await lido.json_value(), ["inline-flex", "none", "600", "6px", True, 2], "o resumo: a seta, o ícone e o título, na cor do app")
    r.check("Nenhum app do computador ainda." in await pg.text_content(DET), "vazia, diz que não há nenhum")
    r.eq(await pg.evaluate(TEXTS, f"{DET} .pc-acoes button"), ["Novo app", "Encontrar com IA"], "o Novo app e o Encontrar com IA")
    # 1.191.0 (o dono: "o Novo app não deve ficar em vermelho, deixa na cor normal")
    r.check(await pg.eval_on_selector(f"{DET} [data-act='pc-novo']", "b => !b.classList.contains('nova') && !b.classList.contains('primary')"), "o Novo app na cor normal, sem o laranja")

    # Novo app: o nome é obrigatório
    await pg.click(f"{DET} [data-act='pc-novo']")
    await pg.wait_for_selector("dialog.modal #pn-nome", timeout=4000)
    r.eq((await pg.text_content("dialog.modal .dlg-h h2")).strip(), "Novo app", "a janela")
    r.eq((await pg.text_content("dialog.modal [data-ok]")).strip(), "Adicionar", "o verde diz Adicionar")
    await pg.click("dialog.modal [data-ok]")
    r.eq((await pg.text_content("dialog.modal [data-err]")).strip(), "Escreva o nome do app.", "vazio: o aviso")
    r.eq(await pg.get_attribute("dialog.modal #pn-nome", "aria-invalid"), "true", "e a borda vermelha")
    await pg.fill("dialog.modal #pn-nome", "Editor Fácil")
    await pg.click("dialog.modal [data-ok]")
    await pg.locator(".toast", has_text="Editor Fácil adicionado").wait_for(timeout=4000)
    r.eq(await pg.locator("dialog.modal").count(), 0, "a janela fecha")
    r.eq(await pg.evaluate(TEXTS, f"{DET} .app-det b"), ["Editor Fácil"], "entra na lista")
    st, _, out = r.app.request("POST", "api/news/pc", {"nome": "editor facil"})
    r.eq((st, out.get("error")), (409, "Esse app já está na lista."), "o mesmo nome, sem acento nem maiúscula, é recusado")

    # Encontrar com IA: o que já está vem desligado; o do sistema, desmarcado
    await pg.click(f"{DET} [data-act='pc-ia']")
    await pg.wait_for_selector("dialog.modal #af-txt", timeout=4000)
    r.eq(await pg.get_attribute("dialog.modal #af-txt", "placeholder"), "Ex.: Editor Fácil, Planilha Lua", "o exemplo de apps do computador")
    await pg.fill("dialog.modal #af-txt", "Planilha Lua")
    await pg.click("dialog.modal [data-af-act='ler']")
    await pg.wait_for_selector("dialog.modal .apps-achados", timeout=10000)
    achados = await pg.evaluate("""[...document.querySelectorAll('dialog.modal .apps-achados li')].map(l => [l.querySelector('b').textContent,
      l.querySelector('input').checked, l.querySelector('input').disabled, (l.querySelector('small') || {}).textContent || ''])""")
    r.eq(achados, [["Editor Fácil", False, True, "já está na lista"], ["Planilha Lua", True, False, ""], ["Navegador Exemplo", True, False, ""],
                   ["Atualizador do sistema", False, False, "do sistema"]], "o que a IA leu")
    # 1.208.0 (o PADROES.md, «Proibido» 6): o círculo do Selecionar, não a caixinha do navegador
    circ = await pg.evaluate("""(sel) => [...document.querySelectorAll(sel)].map(w => { const p = w.querySelector('.pk'), i = w.querySelector('input'), s = getComputedStyle(p), r = p.getBoundingClientRect();
      return [Math.round(r.width), Math.round(r.height), s.borderTopLeftRadius, getComputedStyle(i).opacity, i.type]; })""", "dialog.modal .apps-achados .nfce-ck")
    r.eq(circ, [[26, 26, "50%", "0", "checkbox"]] * 4, "cada app com o círculo de 26 px (a caixinha invisível por cima)")
    await pg.click("dialog.modal [data-af-act='add']")
    await pg.locator(".toast", has_text="2 apps adicionados").wait_for(timeout=4000)
    r.eq(await pg.evaluate(TEXTS, f"{DET} .app-det b"), ["Editor Fácil", "Navegador Exemplo", "Planilha Lua"], "entram, em ordem de nome")
    r.check("pela IA" in await pg.text_content(f"{DET} li:has([data-id='pc.planilha_lua']) .nm"), "com pela IA")

    # Renomear
    await pg.click(f"{DET} [data-act='app-rename'][data-id='pc.navegador_exemplo']")
    await pg.wait_for_selector("dialog.modal #an-name", timeout=4000)
    await pg.fill("dialog.modal #an-name", "Navegador Rápido")
    await pg.click("dialog.modal [data-ok]")
    await pg.locator(".toast", has_text="Renomeado: Navegador Rápido").last.wait_for(timeout=4000)
    r.check("Navegador Rápido" in await pg.evaluate(TEXTS, f"{DET} .app-det b"), "o nome novo na lista")
    r.check(await pg.evaluate(OVERFLOW), "Opções: sem rolagem para o lado")
    await r.shot(pg, "opcoes")

    # Pesquisas da IA › Novidades: o cartão ao lado do dos apps do celular
    await r.open(pg, "#/novidades", "#p-news")
    await pg.wait_for_selector(f"{CARTAO} .nlist .nrow", timeout=8000)
    r.check("apps do computador" in await pg.text_content("#p-news .lead"), "o texto fala dos apps do computador")
    # 1.191.0 (o dono: "o conferir todos já aparece lá embaixo então esse botão pode sair, escolher quais pode sair também"):
    # no Conferir novidades, o Todos e o Os que faltam (o Só apps saiu); no cartão, só o Novo app e o Encontrar com IA
    r.eq(await pg.evaluate(TEXTS, "#p-news .oa .btn"), ["Todos", "Os que faltam"], "no Conferir novidades, o Todos e o Os que faltam")
    r.eq(await pg.locator("#p-news [data-act='news-all'][data-so='apps']").count(), 0, "sem o Só apps")
    r.eq(await pg.evaluate(TEXTS, f"{CARTAO} .pc-acoes button"), ["Novo app", "Encontrar com IA"], "no cartão, o Novo app e o Encontrar com IA")
    r.check(await pg.eval_on_selector(f"{CARTAO} [data-act='pc-novo']", "b => !b.classList.contains('nova') && !b.classList.contains('primary')"), "o Novo app do cartão na cor normal")
    r.eq(await pg.locator(f"{CARTAO} [data-act='news-all'], {CARTAO} [data-act='pc-escolher']").count(), 0, "sem o Conferir todos e o Escolher quais")
    r.eq(await pg.evaluate(TEXTS, f"{CARTAO} .nrow b"), ["Editor Fácil", "Navegador Rápido", "Planilha Lua"], "os apps")
    r.check(all("Ainda não conferido" in t for t in await pg.evaluate(TEXTS, f"{CARTAO} .nrow .nm")), "ainda não conferidos")
    FALTAM, TODOS = "#p-news [data-act='news-all'][data-so='']:not([data-todos])", "#p-news [data-act='news-all'][data-todos]"
    PARAR = "#p-news [data-act='news-cancel']"
    corpos = []
    pg.on("request", lambda q: corpos.append(q.post_data) if q.method == "POST" and q.url.endswith("/api/news/all") else None)
    await pg.click(FALTAM)
    await pg.wait_for_selector(PARAR, timeout=6000)
    await pg.wait_for_selector(PARAR, state="detached", timeout=60000)
    lista = r.api("GET", "api/news")["pc"]["lista"]
    r.eq(corpos, ['{"so":""}'], "Os que faltam: os equipamentos e os apps")
    r.check(len(lista) == 3 and all(a["res"] for a in lista), "conferidos os três apps do computador, no servidor")
    r.check(not any("Ainda não conferido" in t for t in await pg.evaluate(TEXTS, f"{CARTAO} .nrow .nm")), "e na tela")

    # o Todos: confere de novo, também os apps conferidos agora há pouco
    antes = {a["pacote"]: a["res"]["at"] for a in lista}
    corpos.clear()
    await pg.click(TODOS)
    await pg.wait_for_selector(PARAR, timeout=6000)
    r.check(await pg.is_disabled(TODOS) and await pg.is_disabled(FALTAM), "conferindo, o Todos e o Os que faltam ficam inativos")
    await pg.wait_for_selector(PARAR, state="detached", timeout=60000)
    r.eq(corpos, ['{"so":"","todos":true}'], "Todos: manda todos: true")
    depois = {a["pacote"]: (a["res"] or {}).get("at") for a in r.api("GET", "api/news")["pc"]["lista"]}
    r.check(set(depois) == set(antes) and all(depois[k] != antes[k] for k in antes), f"e confere de novo os três apps do computador ({antes} → {depois})")
    r.check(not await pg.is_disabled(TODOS) and not await pg.is_disabled(FALTAM), "acabada a conferência, os botões voltam")

    # a janela de um app: o guardado, com o Buscar de novo e o Apagar (um app da lista é sempre conferido)
    await pg.click(f"{CARTAO} [data-act='app-open'][data-id='pc.editor_facil']")
    await pg.wait_for_selector("dialog.modal [data-again]:not([hidden])", timeout=8000)
    r.eq(await pg.evaluate(TEXTS, "dialog.modal .dlg-f button:not([hidden])"), ["Buscar de novo", "Apagar"], "sem o Acompanhar e o Deixar de fora")
    # 1.179.4 (o dono: "Buscar deixa ocupando a largura inteira"): sozinho, sem nada para apagar, a largura toda; com o Apagar, meio a meio
    larg = await pg.evaluate("""() => { const f = document.querySelector('dialog.modal .dlg-f'), b = f.querySelector('[data-again]'), a = f.querySelector('[data-apagar]'), s = getComputedStyle(f);
      const w = (e) => Math.round(e.getBoundingClientRect().width), dois = [w(b), w(a)]; a.hidden = true; const um = w(b); a.hidden = false;
      return [um, Math.round(f.clientWidth - parseFloat(s.paddingLeft) - parseFloat(s.paddingRight)), dois]; }""")
    r.check(abs(larg[0] - larg[1]) <= 1, f"o Buscar de novo sozinho ocupa a largura toda do pé {larg}")
    r.check(abs(larg[2][0] - larg[2][1]) <= 1 and larg[2][0] * 2 + 8 >= larg[1] - 1, f"e divide o pé meio a meio com o Apagar {larg}")
    await pg.click("dialog.modal [data-x]")
    r.check(await pg.evaluate(OVERFLOW), "Novidades: sem rolagem para o lado")
    await r.shot(pg, "novidades")

    # Apagar (em Opções): sai da lista, com as novidades
    await r.open(pg, "#/config/opcoes", "#p-news-opts")
    await pg.wait_for_selector(f"{DET} .app-det", timeout=8000)
    # 1.179.4 (o dono: "devem ter o mesmo tamanho"): o Ver novidades na largura do Novo app, alinhados
    med = await pg.evaluate("""(det) => { const r = (s) => document.querySelector(det + ' ' + s).getBoundingClientRect();
      const v = r("[data-act='app-open']"), n = r("[data-act='pc-novo']"), e = r("[data-act='app-rename']"), a = r("[data-act='app-del']"), i = r("[data-act='pc-ia']");
      return [Math.round(v.width), Math.round(n.width), Math.round(v.left - n.left), Math.round(a.right - i.right), Math.round(e.height), Math.round(e.width - a.width)]; }""", DET)
    r.check(abs(med[0] - med[1]) <= 1 and abs(med[2]) <= 1 and abs(med[3]) <= 1, f"Ver novidades do tamanho do Novo app, nas mesmas bordas {med[:4]}")
    r.check(med[4] == 50 and abs(med[5]) <= 1, f"o Renomear e o Apagar dividem a outra metade, com 50 px de altura {med[4:]}")
    await pg.click(f"{DET} [data-act='app-del'][data-id='pc.editor_facil']")
    await pg.wait_for_selector("dialog.modal.narrow [data-r]", timeout=4000)
    r.check("com as novidades" in await pg.text_content("dialog.modal.narrow"), "diz que as novidades saem junto")
    await pg.click('dialog.modal.narrow [data-r="1"]')
    await pg.locator(".toast", has_text="Editor Fácil apagado").wait_for(timeout=4000)
    r.check("Editor Fácil" not in await pg.evaluate(TEXTS, f"{DET} .app-det b"), "sai da lista")
    r.check(all(a["pacote"] != "pc.editor_facil" for a in r.api("GET", "api/news")["pc"]["lista"]), "e do servidor")

    # 320 px
    ctx2, pg2 = await r.page(b, "estreito", "light")
    await r.open(pg2, "#/novidades", "#p-news")
    await pg2.wait_for_selector(f"{CARTAO} .nlist .nrow", timeout=8000)
    r.check(await pg2.evaluate(OVERFLOW), "320 px: sem rolagem para o lado")
    await r.shot(pg2, "320")
    await ctx2.close()

    # 1.191.0 (o dono: "essa opção de adicionar e encontrar com IA também existe no apps de celular, colocar também nele"): o
    # cartão Apps do celular com o mesmo par; o Novo app grava nos apps do celular, e o repetido dá o erro
    r.api("PUT", "api/settings", {"news_apps": True})
    CEL = "#p-news-apps"
    await r.open(pg, "#/novidades", CEL)
    await pg.wait_for_selector(f"{CEL} .pc-acoes", timeout=8000)
    cb = await pg.evaluate("""(s) => [...document.querySelectorAll(s + ' .pc-acoes button')].map((b) => { const q = b.getBoundingClientRect();
      return [b.textContent.trim(), b.dataset.act, !b.classList.contains('nova') && !b.classList.contains('primary'), Math.round(q.width), Math.round(q.height), Math.round(q.top)]; })""", CEL)
    r.eq([tuple(x[:3]) for x in cb], [("Novo app", "apps-novo", True), ("Encontrar com IA", "apps-ia", True)], "Apps do celular: o Novo app e o Encontrar com IA, na cor normal")
    r.check(len(cb) == 2 and cb[0][3:] == cb[1][3:], f"do mesmo tamanho, lado a lado ({cb})")
    await pg.click(f"{CEL} [data-act='apps-ia']")
    await pg.wait_for_selector("dialog.modal #af-txt", timeout=4000)
    r.eq((await pg.text_content("dialog.modal .dlg-h h2")).strip(), "Encontrar com IA", "o Encontrar com IA abre a janela de mesmo nome")
    r.eq((await pg.text_content("dialog.modal .news-of")).strip(), "Apps do celular", "que diz de quais apps")
    await pg.click("dialog.modal [data-x]")
    await pg.wait_for_selector("dialog.modal", state="detached", timeout=4000)
    await pg.click(f"{CEL} [data-act='apps-novo']")
    await pg.wait_for_selector("dialog.modal #pn-nome", timeout=4000)
    r.eq((await pg.text_content("dialog.modal .dlg-h h2")).strip(), "Novo app", "o Novo app abre a janela")
    await pg.fill("dialog.modal #pn-nome", "Rádio Exemplo")
    await pg.click("dialog.modal [data-ok]")
    await pg.locator(".toast", has_text="Rádio Exemplo adicionado").wait_for(timeout=4000)
    r.eq(await pg.locator("dialog.modal").count(), 0, "a janela fecha")
    r.check("Rádio Exemplo" in await pg.evaluate(TEXTS, f"{CEL} .nrow b"), "entra nos Apps do celular")
    nov = r.api("GET", "api/news")
    r.check(any(a["nome"] == "Rádio Exemplo" for a in nov["apps"]["lista"]) and all(a["nome"] != "Rádio Exemplo" for a in nov["pc"]["lista"]),
            "no servidor, nos apps do celular (não nos do computador)")
    await pg.click(f"{CEL} [data-act='apps-novo']")
    await pg.wait_for_selector("dialog.modal #pn-nome", timeout=4000)
    await pg.fill("dialog.modal #pn-nome", "Rádio Exemplo")
    await pg.click("dialog.modal [data-ok]")
    await pg.wait_for_selector("dialog.modal [data-err]:not([hidden])", timeout=4000)
    r.eq((await pg.text_content("dialog.modal [data-err]")).strip(), "Rádio Exemplo já está nos apps do celular.", "o repetido: o erro")
    r.eq(await pg.locator("dialog.modal").count(), 1, "e a janela fica aberta")
    r.check(await pg.evaluate(OVERFLOW), "Apps do celular: sem rolagem para o lado")
    await r.shot(pg, "celular-novo-app")
    await pg.click("dialog.modal [data-x]")
    await pg.wait_for_timeout(300)
    if await pg.locator("dialog.sair [data-r='descartar']").count():
        await pg.click("dialog.sair [data-r='descartar']")
    await pg.wait_for_selector("dialog.modal", state="detached", timeout=4000)
    r.eq(sum(a["nome"] == "Rádio Exemplo" for a in r.api("GET", "api/news")["apps"]["lista"]), 1, "um só no servidor")

    # Adicionar pelo CorrerIA: só a janela do Novo app, num quadro da mesma origem
    await ctx.route(r.base + "moldura.html", lambda rota: rota.fulfill(status=200, content_type="text/html; charset=utf-8", body=MOLDURA))
    await pg.goto(r.base + "moldura.html")
    await pg.evaluate("abrir('./?novo=app_pc&janela=1')")
    await pg.wait_for_function("() => msgs.some((m) => m.novo === 'pronto' || m.novo === 'fechou')", timeout=15000)
    r.eq(await pg.evaluate("msgs"), [{"novo": "fechou", "tipo": "app_pc", "erro": "tipo"}], "1.179.1: o App do computador fora do Adicionar do CorrerIA")
    await ctx.close()


if __name__ == "__main__":
    main("e2e_apps_computador", body)
