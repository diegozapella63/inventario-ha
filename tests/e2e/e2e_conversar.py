"""Conversar com a IA: o botão ao lado do microfone, ideias de pergunta pela tela, enviar com Enter, a resposta formatada,
a conversa que continua, Nova conversa, da ficha do item, erro e Tentar de novo, ditar a pergunta e a IA desligada."""
import json

from e2e_lib import CONTRASTE, OVERFLOW, FakeHA, main

MSGS = "[...document.querySelectorAll('dialog.chat .msg:not(.typing)')].map(m => [m.classList.contains('me') ? 'eu' : 'ia', m.textContent.trim()])"


async def body(r, p):
    ha = FakeHA()
    r.start(search=False, mock_ai=False, ha=ha)
    asked = []

    def reply(kind, payload):
        asked.append(payload.get("instructions", ""))
        return "A sala vale **R$ 7.630**.\n- Sofá: R$ 1.800\n- TV: R$ 2.300\nMais em https://exemplo.com/dicas."
    ha.ai_reply = reply
    b = await r.browser(p, mic=True)
    ctx, pg = await r.page(b, "cel", "dark", accent="lilas", perms=["microphone"])
    await r.open(pg, "#/c/sala", ".rhead")
    pos = await pg.evaluate("[document.querySelector('.chat-top').getBoundingClientRect().right, document.querySelector('.mic-top').getBoundingClientRect().left]")
    r.check(pos[0] <= pos[1], "o botão Conversar fica ao lado do microfone")
    r.eq(round(pos[1] - pos[0]), 8, "1.120.0 (o PADROES.md: o alto das telas): 8 px entre os dois")
    await r.open(pg, "#/config", ".panel > h2")
    sec = await pg.evaluate("() => { const h = document.querySelector('.panel > h2'), c = getComputedStyle(h), q = h.querySelector('.sec-ic'); return [c.fontSize, c.fontWeight, q ? Math.round(q.getBoundingClientRect().width) : 0]; }")
    r.eq(sec, ["23px", "700", 38], "o cabeçalho das seções: 23 px, peso 700, o ícone num quadrado de 38 px")
    await r.open(pg, "#/c/sala", ".rhead")
    r.eq(await pg.get_attribute(".chat-top", "aria-label"), "Conversar com a IA", "com rótulo")
    await pg.click(".chat-top")
    await pg.wait_for_selector("dialog.chat .chat-ideas")
    r.eq((await pg.text_content(".chat-ctx")).strip(), "Sobre Sala de estar", "diz sobre o que é a conversa")
    ideas = await pg.evaluate("[...document.querySelectorAll('.chat-ideas .chip')].map(c => c.textContent)")
    # 1.80.0: as perguntas prontas no meio da largura, uma por linha, como no CorrerIA (igual em todos os apps)
    mid = await pg.evaluate("(() => { const x = document.querySelector('.chat-ideas'), b = x.getBoundingClientRect(), c = (b.left + b.right) / 2, rs = [...x.querySelectorAll('.chip')].map(p => p.getBoundingClientRect()); return { off: Math.max(...rs.map(r => Math.abs((r.left + r.right) / 2 - c))), lines: new Set(rs.map(r => Math.round(r.top))).size, n: rs.length }; })()")
    r.check(mid["off"] <= 1 and mid["lines"] == mid["n"], f"as perguntas no meio, uma por linha ({mid})")
    r.check("Qual o item mais caro daqui?" in ideas, f"ideias de pergunta pelo cômodo ({ideas})")
    r.check(await pg.is_hidden("[data-new]"), "sem conversa, sem Nova conversa")
    await r.shot(pg, "vazio")

    # uma ideia vira pergunta
    await pg.locator(".chat-ideas .chip", has_text="Qual o item mais caro daqui?").click()
    await pg.wait_for_selector("dialog.chat .msg.ai:not(.typing)", timeout=15000)
    msgs = await pg.evaluate(MSGS)
    r.eq(msgs[0], ["eu", "Qual o item mais caro daqui?"], "a pergunta aparece do lado de quem pergunta")
    r.check(msgs[1][0] == "ia" and "A sala vale R$ 7.630" in msgs[1][1], "e a resposta da IA")
    r.eq(await pg.evaluate("document.querySelector('dialog.chat .msg.ai b')?.textContent"), "R$ 7.630", "negrito")
    r.eq(await pg.locator("dialog.chat .msg.ai .li").count(), 2, "lista")
    link = pg.locator("dialog.chat .msg.ai a")
    r.check(await link.get_attribute("href") == "https://exemplo.com/dicas" and await link.get_attribute("target") == "_blank", "link abre fora do app")
    r.check("Cômodo na tela: SAL Sala de estar" in asked[-1], "a IA recebe os itens do cômodo da tela")
    r.check("SAL-001 Sofá de 3 lugares cinza-azulado" in asked[-1], "com cada item e valor")

    # 1.86.1: no celular (o teclado da tela), o Enter é uma linha nova e quem envia é o botão
    # (a tela do teste é a de um celular, com o dedo: vale o que o aparelho diz)
    antes = await pg.locator("dialog.chat .msg").count()
    await pg.fill("dialog.chat textarea", "linha um")
    await pg.press("dialog.chat textarea", "Enter")
    await pg.wait_for_timeout(200)
    r.check(await pg.input_value("dialog.chat textarea") == "linha um\n" and await pg.locator("dialog.chat .msg").count() == antes, "no celular, o Enter vai para a próxima linha e nada é enviado")
    # com teclado de verdade (um computador), o Enter envia
    await pg.evaluate('() => { window.__mm = window.__mm || window.matchMedia.bind(window); window.matchMedia = (q) => (q === "(hover: none) and (pointer: coarse)" ? { matches: false } : window.__mm(q)); }')
    await pg.fill("dialog.chat textarea", "")
    # Enter envia; Shift+Enter quebra a linha
    await pg.fill("dialog.chat textarea", "e o mais barato?")
    await pg.press("dialog.chat textarea", "Shift+Enter")
    r.eq(await pg.input_value("dialog.chat textarea"), "e o mais barato?\n", "Shift+Enter quebra a linha")
    await pg.press("dialog.chat textarea", "Enter")
    await pg.wait_for_function("() => document.querySelectorAll('dialog.chat .msg.ai:not(.typing)').length === 2", timeout=15000)
    r.check("Pessoa: Qual o item mais caro daqui?" in asked[-1] and "Pessoa: e o mais barato?" in asked[-1], "a conversa anterior vai junto")
    r.eq(await pg.input_value("dialog.chat textarea"), "", "o campo limpa depois de enviar")
    r.check(await pg.is_visible("[data-new]"), "Nova conversa aparece")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    await r.shot(pg, "conversa")

    # 1.69.0: o botão redondo da direita: vazio, o microfone; com texto, o Enviar
    r.eq(await pg.locator("dialog.chat .chat-in [data-mic]").count(), 1, "caixa vazia: o microfone")
    r.eq(await pg.locator('dialog.chat .chat-in button[type="submit"]').count(), 0, "sem o Enviar ao lado")
    await pg.fill("dialog.chat textarea", "oi")
    r.eq(await pg.locator('dialog.chat .chat-in button[type="submit"]').count(), 1, "escrevendo: o Enviar no lugar do microfone")
    await pg.fill("dialog.chat textarea", "")
    r.eq(await pg.locator("dialog.chat .chat-in [data-mic]").count(), 1, "apagou: o microfone de novo")

    # 1.69.0: as perguntas prontas a qualquer momento (✨), editáveis e guardadas no aparelho
    q = pg.locator("dialog.chat [data-quick]")
    r.check(await q.is_visible(), "com a conversa andando, o ✨ ao lado da caixa")
    await q.click()
    r.eq(await q.get_attribute("aria-expanded"), "true", "o ✨ abre as perguntas")
    ideas2 = await pg.evaluate("[...document.querySelectorAll('dialog.chat .chat-quick .chip')].map(c => c.textContent)")
    r.eq(ideas2, ideas, "as mesmas da conversa vazia")
    await pg.click("dialog.chat .chat-quick [data-ed-open]")
    r.eq(len(ideas), 6, "1.76.0: 6 perguntas prontas")
    mods = await pg.evaluate("[...document.querySelectorAll('dialog.chat .chat-ed-modelo')].map(b => b.textContent.trim())")
    r.check(len(mods) == 20 and not set(mods) & set(ideas), f"1.76.0: mais 20 modelos em Editar perguntas ({len(mods)})")
    r.eq((await pg.text_content("dialog.chat .chat-ed-mais")).strip(), "Mais perguntas (20)", "com a contagem")
    await pg.click("dialog.chat .chat-ed-modelo >> nth=0")
    r.eq(await pg.locator("dialog.chat .chat-ed-modelo").count(), 19, "um toque põe o modelo na lista")
    await pg.click("dialog.chat [data-ed-rm] >> nth=6")
    await pg.click("dialog.chat [data-ed-rm] >> nth=0")
    await pg.fill("dialog.chat [data-ed-in]", "Quanto vale a cozinha?")
    await pg.click("dialog.chat [data-ed-add]")
    r.eq(await pg.input_value("dialog.chat [data-ed-in]"), "", "Adicionar limpa a caixa")
    w = await pg.evaluate("[...document.querySelectorAll('dialog.chat .chat-ed-acts .btn')].map(b => Math.round(b.getBoundingClientRect().width))")
    r.check(len(set(w)) == 1, f"Padrão e Pronto do mesmo tamanho ({w})")
    r.check(await pg.evaluate(OVERFLOW), "editar: sem rolagem para o lado")
    # 1.77.0: um toque numa pergunta muda o texto; Perguntas prontas e Mais perguntas fecham pelo título
    txt = pg.locator("dialog.chat [data-ed-q]").first
    await txt.fill(ideas[1] + " Hoje")
    await txt.press("Enter")
    r.eq(await txt.input_value(), ideas[1] + " Hoje", "uma pergunta mudada (o Enter não quebra a linha)")
    heads = await pg.evaluate("[...document.querySelectorAll('dialog.chat [data-ed-fold]')].map(b => b.textContent.trim())")
    r.eq(heads, ["Perguntas prontas (6)", "Mais perguntas (20)"], "os dois títulos, com a contagem (o modelo tirado volta)")
    await pg.click('dialog.chat [data-ed-fold="mais"]')
    r.eq(await pg.locator("dialog.chat .chat-ed-modelo").count(), 0, "Mais perguntas fecha")
    await pg.click('dialog.chat [data-ed-fold="prontas"]')
    r.eq(await pg.locator("dialog.chat [data-ed-q]").count(), 0, "Perguntas prontas fecha")
    r.eq(sorted(await pg.evaluate("JSON.parse(localStorage.getItem('inv.perguntas-fechadas'))")), ["mais", "prontas"], "o aparelho lembra")
    await pg.click('dialog.chat [data-ed-fold="prontas"]')
    await pg.click('dialog.chat [data-ed-fold="mais"]')
    r.eq(await pg.locator("dialog.chat [data-ed-q]").first.input_value(), ideas[1] + " Hoje", "fechar e abrir não perde o que mudou")
    await r.shot(pg, "perguntas")
    await pg.click("dialog.chat [data-ed-ok]")
    novas = [ideas[1] + " Hoje"] + ideas[2:] + ["Quanto vale a cozinha?"]
    r.eq(await pg.evaluate("[...document.querySelectorAll('dialog.chat .chat-quick .chip')].map(c => c.textContent)"), novas, "Pronto: as perguntas novas")
    r.eq(await pg.evaluate("JSON.parse(localStorage.getItem('inv.perguntas'))"), novas, "guardadas no aparelho")
    await q.click()
    r.eq(await pg.locator("dialog.chat .chat-quick").count(), 0, "o mesmo botão fecha")

    # 1.69.0: o clipe: Tirar foto, Escolher fotos e Escolher arquivo; a foto vai junto com a pergunta
    await pg.click("dialog.chat [data-clip]")
    ops = await pg.evaluate("[...document.querySelectorAll('dialog.chat .chat-op')].map(b => b.textContent.trim())")
    r.eq(ops, ["Tirar foto", "Escolher fotos", "Escolher arquivo"], "o menu do clipe")
    r.eq(await pg.locator("dialog.chat .chat-op svg").count(), 3, "cada opção com o seu ícone")
    await r.shot(pg, "clipe")
    async with pg.expect_file_chooser() as fc:
        await pg.click('dialog.chat [data-op="fotos"]')
    chooser = await fc.value
    r.check(chooser.is_multiple(), "a galeria deixa escolher várias")
    png = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000" "1f15c4890000000d49444154789c6360f8cfc0f01f0005000201" "5a8a3b4b0000000049454e44ae426082")
    await chooser.set_files(files=[{"name": "etiqueta.png", "mimeType": "image/png", "buffer": png}])
    await pg.wait_for_selector("dialog.chat .chat-prev")
    r.eq((await pg.text_content("dialog.chat .chat-prev > span:not(.chat-pdf)")).strip(), "etiqueta.png", "a foto escolhida, antes de mandar")
    r.eq(await pg.locator('dialog.chat .chat-in button[type="submit"]').count(), 1, "com arquivo: o Enviar")
    # 1.159.0 (o dono: "se eu coloco uma foto mesmo assim puder mandar um áudio junto?"): com arquivo e a caixa vazia, o
    # Falar ao lado do Enviar; e (o dono: "pode enviar vários arquivos de uma vez") o Adicionar mais e os PDFs juntos
    r.eq(await pg.locator("dialog.chat .chat-in .chat-falar2[data-mic]").count(), 1, "com arquivo: o Falar ao lado do Enviar")
    r.eq(await pg.locator("dialog.chat [data-quick]:not([hidden])").count(), 0, "com arquivo, sem as perguntas prontas")
    # 1.216.0: na cor de ler do tema (no escuro, ele ficava com a tinta do claro)
    for tema in ("light", "dark"):
        await pg.emulate_media(color_scheme=tema)
        c = (await pg.evaluate(CONTRASTE, ["dialog.chat .chat-mais"]))[0]
        r.check(c >= 4.5, f"{tema}: dá para ler o Adicionar mais ({c}:1)")
    async with pg.expect_file_chooser() as fc:
        await pg.click("dialog.chat [data-mais]")
    chooser = await fc.value
    r.check(chooser.is_multiple() and await chooser.element.get_attribute("accept") == "image/*", "Adicionar mais: as fotos de novo, várias")
    await chooser.set_files(files=[])
    await pg.click("dialog.chat [data-clip]")
    async with pg.expect_file_chooser() as fc:
        await pg.click('dialog.chat [data-op="arquivo"]')
    chooser = await fc.value
    r.check(chooser.is_multiple(), "Escolher arquivo: vários de uma vez")
    await chooser.set_files(files=[{"name": "a.pdf", "mimeType": "application/pdf", "buffer": b"%PDF-1.4 a"}, {"name": "b.pdf", "mimeType": "application/pdf", "buffer": b"%PDF-1.4 b"}])
    await pg.wait_for_function("() => document.querySelectorAll('dialog.chat .chat-prev').length === 3")
    r.eq(await pg.evaluate("[...document.querySelectorAll('dialog.chat .chat-prev > span:not(.chat-pdf)')].map(x => x.textContent.trim())"), ["etiqueta.png", "a.pdf", "b.pdf"], "os PDFs junto com a foto")
    for _ in range(2):
        await pg.click('dialog.chat [data-file-rm="1"]')
    # 1.163.0 (o dono: "nas conversas não tem como o CTRL V anexar a foto que está no clipboard?"): o Ctrl+V com uma foto ou um
    # PDF copiado anexa como o clipe; o texto colado vai para a caixa
    colar = """async tipos => {
      const c = document.createElement('canvas'); c.width = c.height = 8; c.getContext('2d').fillRect(0, 0, 8, 8);
      const png = await new Promise(r => c.toBlob(r, 'image/png'));
      const dt = new DataTransfer();
      for (const t of tipos) {
        if (t === 'texto') dt.setData('text/plain', 'oi');
        else dt.items.add(t === 'pdf' ? new File(['%PDF-1.4 x'], 'colado.pdf', {type: 'application/pdf'}) : new File([png], 'image.png', {type: 'image/png'}));
      }
      const ev = new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true});
      document.querySelector('dialog.chat textarea').dispatchEvent(ev);
      return ev.defaultPrevented;
    }"""
    r.check(not await pg.evaluate(colar, ["texto"]), "colar só texto: a caixa recebe")
    r.check(await pg.evaluate(colar, ["foto", "pdf"]), "colar uma foto e um PDF: anexa")
    await pg.wait_for_function("() => document.querySelectorAll('dialog.chat .chat-prev').length === 3")
    r.eq(await pg.evaluate("[...document.querySelectorAll('dialog.chat .chat-prev > span:not(.chat-pdf)')].map(x => x.textContent.trim())"), ["etiqueta.png", "image.png", "colado.pdf"], "os colados depois da foto")
    for _ in range(2):
        await pg.click('dialog.chat [data-file-rm="1"]')
    await pg.fill("dialog.chat textarea", "o que diz?")
    r.eq(await pg.locator("dialog.chat .chat-falar2").count(), 0, "escrevendo, só o Enviar")
    ha.ai_reply = lambda kind, payload: (asked.append(payload.get("instructions", "")), f"Diz 220 V. ({len(payload.get('attachments') or [])} arquivo)")[1]
    await pg.press("dialog.chat textarea", "Enter")
    await pg.wait_for_function("() => document.querySelectorAll('dialog.chat .msg.ai:not(.typing)').length === 3", timeout=15000)
    r.eq(await pg.evaluate("[...document.querySelectorAll('dialog.chat .msg.me .msg-arq')].map(x => x.textContent.trim())"), ["etiqueta.png"], "o nome do arquivo na pergunta")
    r.check("Diz 220 V. (1 arquivo)" in (await pg.evaluate(MSGS))[-1][1], "a foto foi junto para a IA")
    r.check("Pessoa: [mandou etiqueta.png] o que diz?" in asked[-1], "a IA sabe que a pessoa mandou um arquivo")
    r.eq(await pg.locator("dialog.chat .chat-prev").count(), 0, "depois de mandar, a caixa limpa")
    ha.ai_reply = reply

    # fechar e abrir de novo: a conversa continua; Nova conversa limpa
    await pg.click("dialog.chat [data-x]")
    await pg.wait_for_timeout(300)
    await pg.click(".chat-top")
    await pg.wait_for_selector("dialog.chat .msg")
    r.eq(len(await pg.evaluate(MSGS)), 6, "abrir de novo: a conversa continua")
    await pg.click("[data-new]")
    r.eq(await pg.locator("dialog.chat .msg").count(), 0, "Nova conversa limpa")
    await pg.click("dialog.chat [data-x]")
    await pg.wait_for_timeout(300)

    # 1.138.0 (o dono: "tirar a opção de conversa lá de cima"): a ficha do item não tem mais o Conversar; de um cômodo, o
    # Conversar do alto leva o cômodo
    await r.open(pg, "#/i/sal-007", "dialog.sheet h1")
    r.eq(await pg.locator('dialog.sheet [data-act="chat"]').count(), 0, "1.138.0: a ficha do item sem o Conversar")
    await r.open(pg, "#/c/sala", ".rhead")
    await pg.click(".chat-top")
    await pg.wait_for_selector("dialog.chat .chat-ideas")
    r.eq((await pg.text_content(".chat-ctx")).strip(), "Sobre Sala de estar", "de um cômodo, a conversa é sobre ele")
    r.eq(await pg.evaluate("[...document.querySelectorAll('dialog.chat .chat-ideas .chip')].map(c => c.textContent)"), novas, "editadas, valem em todas as telas")
    await pg.fill("dialog.chat textarea", "vale pôr no seguro?")
    await pg.click('dialog.chat button[type="submit"]')
    await pg.wait_for_selector("dialog.chat .msg.ai:not(.typing)", timeout=15000)
    r.check("Cômodo na tela: SAL Sala de estar" in asked[-1], "a IA recebe o cômodo")
    await r.shot(pg, "comodo")

    # erro e Tentar de novo
    ha.ai_error = (429, "RESOURCE_EXHAUSTED: quota")
    await pg.fill("dialog.chat textarea", "e a garantia?")
    await pg.click('dialog.chat button[type="submit"]')  # no celular, quem envia é o botão
    await pg.wait_for_selector("dialog.chat .msg.err", timeout=15000)
    r.check("A IA chegou ao limite de uso por agora. Tente de novo mais tarde." in await pg.text_content("dialog.chat .msg.err"), "erro em português, na conversa")
    await r.shot(pg, "erro")
    ha.ai_error = None
    await pg.click("[data-retry]")
    await pg.wait_for_function("() => !document.querySelector('dialog.chat .msg.err') && document.querySelectorAll('dialog.chat .msg.ai:not(.typing)').length === 2", timeout=15000)
    r.check(True, "Tentar de novo pergunta outra vez")
    await pg.click("dialog.chat [data-x]")
    await pg.wait_for_timeout(300)
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(300)

    # ditar a pergunta (microfone de mentira do Chromium)
    ha.stt_text = "quantos itens tem a cozinha"
    await r.open(pg, "#/", ".tag")
    await pg.click(".chat-top")
    await pg.wait_for_selector("dialog.chat .chat-f")
    await pg.wait_for_timeout(350)  # a janela entra subindo
    r.eq(await pg.locator(".chat-ctx").count(), 0, "1.60.0: no Agora, sem o óbvio (Sobre o inventário)")
    g = await pg.evaluate("(() => { const d = document.querySelector('dialog.chat').getBoundingClientRect(); return [Math.round(d.bottom), innerHeight, Math.round(d.top), Math.round(d.width), innerWidth, getComputedStyle(document.querySelector('dialog.chat')).borderTopLeftRadius]; })()")
    r.check(abs(g[0] - g[1]) <= 1 and g[2] > g[1] * 0.15 and g[3] == g[4] and g[5] != "0px", f"1.60.0: no celular, uma janela que sobe de baixo, sem a tela toda, como nos outros apps ({g})")
    await pg.click("[data-new]") if await pg.is_visible("[data-new]") else None
    # 1.78.0: ouvindo, dá para cancelar (o clipe dá lugar ao Cancelar): o microfone para e nada é enviado
    r.check(await pg.is_hidden("dialog.chat [data-mic-x]") and await pg.is_visible("dialog.chat [data-clip]"), "sem ouvir: o clipe, sem o Cancelar")
    await pg.click("dialog.chat [data-mic]")
    await pg.wait_for_selector("dialog.chat [data-mic].on", timeout=8000)
    r.check(await pg.is_visible("dialog.chat [data-mic-x]") and await pg.is_hidden("dialog.chat [data-clip]"), "ouvindo: o Cancelar no lugar do clipe")
    r.eq(await pg.get_attribute("dialog.chat [data-mic-x]", "aria-label"), "Cancelar: não enviar o que falei", "com o nome")
    r.eq(await pg.evaluate("(t => [t.placeholder, t.disabled])(document.querySelector('dialog.chat textarea[name=t]'))"), ["Ouvindo…", True], "a caixa diz Ouvindo…")
    lado = await pg.evaluate("['[data-mic-x]', '[data-mic]'].map(s => { const b = document.querySelector('dialog.chat ' + s).getBoundingClientRect(); return [Math.round(b.width), Math.round(b.height)]; })")
    r.check(lado[0] == lado[1], f"o Cancelar e o Pronto do mesmo tamanho ({lado})")
    await pg.wait_for_timeout(600)
    await r.shot(pg, "ouvindo")
    await pg.click("dialog.chat [data-mic-x]")
    await pg.wait_for_timeout(600)
    r.eq(await pg.locator("dialog.chat .msg").count(), 0, "cancelado: nada foi enviado")
    r.check(await pg.is_hidden("dialog.chat [data-mic-x]") and await pg.is_visible("dialog.chat [data-clip]") and await pg.locator("dialog.chat [data-mic].on").count() == 0, "e a caixa volta ao normal, com o microfone")
    # 1.120.2 (o PADROES.md; o dono: "se eu clico em voltar enquanto está gravando não deve sair do app, só deve parar de gravar";
    # "se cliquei no botão anexos e clico em voltar, ele deve fechar a parte de anexos e não sair da tela")
    await pg.click("dialog.chat [data-mic]")
    await pg.wait_for_selector("dialog.chat [data-mic-x]:not([hidden])", timeout=4000)
    await pg.go_back()
    await pg.wait_for_selector("dialog.chat [data-clip]:not([hidden])", timeout=4000)
    r.check(await pg.locator("dialog.chat[open]").count() == 1 and await pg.locator("dialog.chat [data-mic].on").count() == 0, "Voltar ouvindo: o microfone para e a Conversa continua")
    await pg.click("dialog.chat [data-clip]")
    await pg.wait_for_timeout(200)
    await pg.go_back()
    await pg.wait_for_timeout(500)
    r.check(await pg.locator("dialog.chat[open]").count() == 1 and await pg.get_attribute("dialog.chat [data-clip]", "aria-expanded") == "false", "Voltar com o clipe aberto: fecha só o menu")
    r.eq(await pg.evaluate("(t => [t.placeholder, t.disabled])(document.querySelector('dialog.chat textarea[name=t]'))"), ["Pergunte o que quiser", False], "a caixa volta a aceitar texto")
    await pg.click("dialog.chat [data-mic]")
    await pg.wait_for_selector("dialog.chat [data-mic].on", timeout=8000)
    await pg.wait_for_timeout(900)
    await pg.click("dialog.chat [data-mic]")
    await pg.wait_for_function("() => [...document.querySelectorAll('dialog.chat .msg.me')].some(m => m.textContent.includes('quantos itens tem a cozinha'))", timeout=15000)
    r.check(True, "ditar: o que foi falado vira a pergunta")
    await ctx.close()

    # computador: 1.122.0 (o dono: "o botão de conversar deve abrir na lateral e não em tela nova"), na lateral direita, da
    # altura da tela
    ctx, pg = await r.page(b, "pc", "light")
    await r.open(pg, "#/buscar?q=geladeira", ".sbar")
    await pg.click(".chat-top")
    await pg.wait_for_selector("dialog.chat .chat-ideas")
    await pg.wait_for_timeout(300)  # a janela entra deslizando
    g = await pg.evaluate("(() => { const d = document.querySelector('dialog.chat').getBoundingClientRect(); return [Math.round(d.left + d.right), innerWidth, Math.round(d.width), Math.round(d.height), innerHeight]; })()")
    r.check(abs((g[0] + g[2]) / 2 - g[1]) <= 2 and g[2] <= 561 and abs(g[3] - g[4]) <= 2, f"1.122.0: no computador, na lateral direita, da altura da tela ({g})")
    r.eq((await pg.text_content(".chat-ctx")).strip(), "Sobre a busca “geladeira”", "da busca, a conversa é sobre a busca")
    try:
        await pg.wait_for_function("() => document.activeElement && document.activeElement.matches('dialog.chat textarea')", timeout=2000)
        focused = True
    except Exception:  # noqa: BLE001
        focused = False
    r.check(focused, "no computador, o cursor já está no campo")
    await r.shot(pg, "computador")
    # 1.75.0: a IA recebe o que a busca da tela achou (antes, ela buscava de novo, só no nome e nos detalhes)
    achados = await pg.evaluate("document.querySelectorAll('#results .ilist > li').length")
    await pg.fill("dialog.chat textarea", "quanto vale isso?")
    await pg.click('dialog.chat button[type="submit"]')  # no celular, quem envia é o botão
    await pg.wait_for_function("() => document.querySelectorAll('dialog.chat .msg.ai:not(.typing)').length === 1", timeout=15000)
    r.check(f'Busca na tela "geladeira": {achados} {"item" if achados == 1 else "itens"}' in asked[-1] and "Geladeira frost free inox" in asked[-1],
            f"a IA recebe a busca como a tela achou ({achados})")
    await ctx.close()

    # IA desligada: sem o botão
    r.api("PUT", "api/settings", {"ai": False})
    ctx, pg = await r.page(b, "cel", "light")
    await r.open(pg, "#/", ".tag")
    r.eq(await pg.locator(".chat-top").count(), 0, "IA desligada: sem Conversar")
    await r.open(pg, "#/i/sal-007", "dialog.sheet h1")
    r.eq(await pg.locator('[data-act="chat"]').count(), 0, "nem na ficha")
    await ctx.close()
    await b.close()
    ha.stop()


main("conversar", body)
