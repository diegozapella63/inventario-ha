"""Tarefas no ResolvIA (1.47.0), na ficha do item: só aparece com Usar equipamentos ligado no ResolvIA (o arquivo dele na
pasta share); mostra as tarefas abertas ligadas ao item e a Nova tarefa (nome, lista, prazo em botões, sem a janela do
celular). Criar põe a tarefa na lista e manda o evento resolvia_comodo com o item e o cômodo; a lista escolhida fica
lembrada; uma lista sem prazo esconde o prazo. 1.48.0: as tarefas acima das Novidades, os botões do mesmo tamanho; as
listas como o ResolvIA mostra (as que ele publica, com os nomes e as cores de lá, todas à vista em botões) e o prazo só
com Controlar prazos ligado lá. Listas, tarefas e itens inventados."""
import json
import os
from datetime import date, timedelta

import e2e_lib
from e2e_lib import OVERFLOW, TMP, FakeHA, main

# 1.186.0: o botão de adicionar de uma seção: a cor (e a de um .btn de prova no mesmo lugar), a largura, a da seção e a altura
BOTAO_SECAO = """(sel) => { const b = document.querySelector(sel), box = b.parentElement, t = document.createElement('button'); t.className = 'btn'; t.textContent = 'x';
  box.appendChild(t); const ref = getComputedStyle(t).backgroundColor; t.remove(); const cs = getComputedStyle(box);
  return [getComputedStyle(b).backgroundColor, ref, Math.round(b.getBoundingClientRect().width), Math.round(box.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight)),
    Math.round(b.getBoundingClientRect().height), b.classList.contains('nova'), !!b.querySelector('use[href="#i-plus"]')]; }"""

# 1.216.0: o contraste do nome da lista escolhida com o fundo dela, como o WCAG manda
CONTRASTE = """(s) => { const cor = (v) => { const c = document.createElement('canvas').getContext('2d', { willReadFrequently: true }); c.fillStyle = v; c.fillRect(0, 0, 1, 1); return [...c.getImageData(0, 0, 1, 1).data]; };
  const lum = ([r, g, b]) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const e = getComputedStyle(document.querySelector(s)), [a, b] = [lum(cor(e.color)), lum(cor(e.backgroundColor))].sort((x, y) => y - x); return Math.round((a + 0.05) / (b + 0.05) * 10) / 10; }"""

e2e_lib.SIZES.setdefault("cel390", (390, 844, True))
LISTAS = [{"entity_id": "todo.casa", "state": "0", "attributes": {"friendly_name": "Casa", "supported_features": 1 | 16}},
          {"entity_id": "todo.mercado", "state": "0", "attributes": {"friendly_name": "Mercado", "supported_features": 1}},
          {"entity_id": "todo.guardada", "state": "0", "attributes": {"friendly_name": "Guardada", "supported_features": 1 | 16}}]
# o que o ResolvIA publica: a Guardada está desmarcada lá (fica de fora); o nome e a cor de cada uma são os de lá
PUBLICADAS = [{"id": "todo.casa", "nome": "Minha casa", "cor": "#4ED3A6", "prazo": True},
              {"id": "todo.mercado", "nome": "Mercado", "cor": "#FF5A4F", "prazo": False}]


async def body(r, p):
    arq = os.path.join(TMP, "resolvia-e2e.json")
    ha = FakeHA()
    ha.states += [dict(x) for x in LISTAS]
    r.start(search=False, ha=ha, env={"INV_RESOLVIA": arq})
    it = next(i for i in r.data()["items"] if i.get("room") and i.get("cat") == "eletronicos")

    def resolvia(**mais):
        with open(arq, "w", encoding="utf-8") as f:
            json.dump({"app": "ResolvIA", "nome": "ResolvIA", "prazos": True, "listas": PUBLICADAS,
                       "equipamentos": {"lista": [], "tarefas": {"todo.casa": {"limpar o filtro": it["id"]}}}, **mais}, f)

    def recebe(_tipo, d):
        """O ResolvIA aberto: guarda o item (e o prazo da lista sem datas) e publica na hora."""
        with open(arq, encoding="utf-8") as f:
            info = json.load(f)
        chave = d["tarefa"].lower()
        info["equipamentos"]["tarefas"].setdefault(d["entity_id"], {})[chave] = d["equipamento"]
        if d.get("prazo"):
            info.setdefault("prazos_app", {}).setdefault(d["entity_id"], {})[chave] = d["prazo"]
        with open(arq, "w", encoding="utf-8") as f:
            json.dump(info, f)
    ha.ao_evento = recebe
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel390", "dark")
    await r.open(pg, f"#/i/{it['id']}", ".ihead")
    r.eq(await pg.locator('[data-slot="item-tarefas"]').count(), 0, "sem o ResolvIA: nada de tarefas")
    # o ResolvIA com Usar equipamentos: uma tarefa aberta já ligada ao item
    # (1.48.1: duas iguais na lista são uma tarefa só no ResolvIA: aparece uma vez)
    ha.todo_items = {"todo.casa": [{"summary": "Limpar o filtro", "uid": "a", "status": "needs_action", "due": (date.today() + timedelta(days=1)).isoformat()},
                                   {"summary": "Limpar o filtro", "uid": "b", "status": "needs_action"}]}
    resolvia()
    await r.open(pg, f"#/i/{it['id']}", ".ihead")
    sec = pg.locator('[data-slot="item-tarefas"]')
    await sec.locator(".tlist li").first.wait_for(timeout=8000)
    r.eq(" ".join((await sec.locator(".tlist").inner_text()).split()), "Limpar o filtro Minha casa · amanhã · 2 iguais na lista",
         "a tarefa aberta do item, uma vez só, a lista (o nome do ResolvIA) e o prazo")
    # as tarefas acima das Novidades, e os botões das duas do mesmo tamanho
    blocos = await pg.locator(".dlg-b > .inews").evaluate_all("es => es.map(e => e.dataset.slot)")
    r.eq(blocos, ["item-venda", "item-tarefas", "item-merc", "item-rec", "item-news"], "Venda (1.115.0), Tarefas no ResolvIA, Preço de mercado (1.165.0), Recursos (1.54.0) e Novidades, nesta ordem")
    await pg.locator('[data-slot="item-news"] .btn').first.wait_for(timeout=8000)
    tam = await pg.locator(".dlg-b > .inews > .btn").evaluate_all("es => es.map(e => { const b = e.getBoundingClientRect(); return [Math.round(b.width), Math.round(b.height)]; })")
    r.check(len(tam) == 4 and all(t == tam[0] for t in tam), f"Nova tarefa, Preço de mercado, Ver recursos e Buscar novidades do mesmo tamanho ({tam})")
    # 1.186.0 (o dono: "tira os botões vermelhos dali, deixa em cor normal esses 3 botoes"): a Nova tarefa no botão de sempre, na largura da seção
    bg, ref, bw, larg, bh, nova, mais = await pg.evaluate(BOTAO_SECAO, '[data-slot="item-tarefas"] [data-act="tarefa-nova"]')
    r.check(bg == ref and bg != "rgb(200, 60, 10)" and not nova, f"1.186.0: a Nova tarefa na cor de um botão de sempre ({bg})")
    r.check(abs(bw - larg) <= 1 and bh == 50 and mais, f"1.186.0: na largura da seção, com o +, da altura de sempre ({bw} de {larg}, {bh})")
    await sec.scroll_into_view_if_needed()
    await r.shot(pg, "ficha")
    # Nova tarefa: as listas do ResolvIA, todas à vista, com a cor de lá
    await sec.locator('[data-act="tarefa-nova"]').click()
    dlg = pg.locator("dialog.modal", has_text="Nova tarefa")
    chips = dlg.locator('[data-slot="tn-listas"] .chip')
    await chips.first.wait_for(timeout=8000)
    r.eq([t.strip() for t in await chips.all_inner_texts()], ["Minha casa", "Mercado"], "as listas do ResolvIA, sem a desmarcada lá")
    r.eq(await dlg.locator("select").count(), 0, "sem caixa de seleção: as listas direto na tela")
    cores = await chips.locator(".dot").evaluate_all("es => es.map(e => getComputedStyle(e).backgroundColor)")
    r.eq(cores, ["rgb(78, 211, 166)", "rgb(255, 90, 79)"], "a bolinha na cor de cada lista no ResolvIA")
    r.eq(await dlg.locator('input[name="lista"]:checked').input_value(), "todo.casa", "a primeira já escolhida")
    for tema in ("light", "dark"):
        await pg.emulate_media(color_scheme=tema)
        ct = await pg.evaluate(CONTRASTE, "dialog[open] .lchip:has(input:checked)")
        r.check(ct >= 4.5, f"1.216.0: [{tema}] o nome da lista escolhida se lê ({ct})")
    r.eq([t.strip() for t in await dlg.locator("[data-tn-prazo] .chip").all_text_contents()], ["Sem prazo", "Hoje", "Amanhã", "Em 7 dias", "Em 30 dias", "Outra data"],
         "o prazo em botões, sem a janela do celular")
    hs = await dlg.locator('#tn-nome, [data-slot="tn-listas"] .chip, [data-tn-prazo] .chip, .dlg-f .btn').evaluate_all("es => es.map(e => Math.round(e.getBoundingClientRect().height))")
    r.check(all(h == 50 for h in hs), f"tudo com 50 px ({hs})")
    ws = await chips.evaluate_all("es => es.map(e => Math.round(e.getBoundingClientRect().width))")
    r.check(len(set(ws)) == 1, f"as listas do mesmo tamanho, lado a lado ({ws})")
    # 1.61.2: os títulos com o ícone, os prazos com o deles; Lista e Prazo fecham pelo título (o aparelho lembra)
    r.check(await dlg.evaluate("d => [...d.querySelectorAll('.field > label, .field > .lbl')].every(l => l.querySelector('svg'))"), "Tarefa, Lista e Prazo com o ícone")
    r.check(await dlg.locator("[data-tn-prazo] .chip svg").count() == 6, "cada prazo com o ícone")
    lab = dlg.locator("#tn-l-lista")
    await lab.click(); await pg.wait_for_timeout(150)
    r.check(await lab.get_attribute("aria-expanded") == "false" and not await dlg.locator('[data-slot="tn-listas"]').is_visible(), "Lista fecha pelo título")
    await lab.click(); await pg.wait_for_timeout(150)
    r.check(await lab.get_attribute("aria-expanded") == "true" and await dlg.locator('[data-slot="tn-listas"]').is_visible(), "e abre de novo")
    await dlg.locator("[data-ok]").click()
    r.eq((await dlg.locator("[data-err]").text_content()).strip(), "Dê um nome à tarefa.", "sem nome, pede o nome")
    await dlg.locator("#tn-nome").fill("Trocar o filtro")
    r.check(await dlg.locator("[data-err]").is_hidden(), "ao escrever, o aviso some")
    await dlg.locator("[data-tn-prazo] .chip", has_text="Em 7 dias").click()
    await r.shot(pg, "nova")
    r.check(await pg.evaluate(OVERFLOW), "nada passa da largura")
    await dlg.locator("[data-ok]").click()
    await pg.locator(".toast", has_text="Tarefa criada em Minha casa").wait_for(timeout=8000)
    r.eq(ha.todo_items["todo.casa"][-1], {"summary": "Trocar o filtro", "uid": "u3", "status": "needs_action", "due": (date.today() + timedelta(days=7)).isoformat()},
         "a tarefa na lista, com o prazo")
    r.eq(ha.events[-1], ("resolvia_comodo", {"entity_id": "todo.casa", "tarefa": "Trocar o filtro", "equipamento": it["id"], "origem": "InventarIA", "comodo": it["room"]}),
         "o evento liga a tarefa ao item e ao cômodo no ResolvIA")
    # a lista lembrada; o Mercado não aceita prazo
    await sec.locator('[data-act="tarefa-nova"]').click()
    await chips.first.wait_for(timeout=8000)
    r.eq(await dlg.locator('input[name="lista"]:checked').input_value(), "todo.casa", "a última lista fica escolhida")
    await chips.filter(has_text="Mercado").click()
    r.check(await dlg.locator("[data-tn-prazo]").is_hidden(), "lista sem prazo: o prazo some")
    await dlg.locator("#tn-nome").fill("Comprar pilhas")
    await dlg.locator("#tn-nome").press("Enter")
    await pg.locator(".toast", has_text="Tarefa criada em Mercado").wait_for(timeout=8000)
    r.eq(ha.todo_items["todo.mercado"][-1].get("due"), None, "sem prazo")
    # 1.179.1 (o dono: "Já falei 200x que vale pra tudo"): o Adicionar e abrir outro adiciona e deixa a janela aberta,
    # limpa, com a mesma lista
    await sec.locator('[data-act="tarefa-nova"]').click()
    await chips.first.wait_for(timeout=8000)
    outro = dlg.locator("[data-outro]")
    bx = await dlg.locator(".dlg-f .btn").evaluate_all("es => es.map(e => [e.textContent.trim(), Math.round(e.getBoundingClientRect().width), !!e.querySelector('svg')])")
    r.check([b[0] for b in bx] == ["Adicionar e abrir outro", "Adicionar"] and abs(bx[0][1] - bx[1][1]) <= 1 and all(b[2] for b in bx),
            f"o Adicionar e abrir outro à esquerda do Adicionar, do mesmo tamanho, com o ícone ({bx})")
    await dlg.locator("#tn-nome").fill("Comprar velas")
    await outro.click()
    await pg.locator(".toast", has_text="Adicionado. Pode adicionar o próximo.").wait_for(timeout=8000)
    r.check(ha.todo_items["todo.mercado"][-1]["summary"] == "Comprar velas" and await dlg.is_visible() and await dlg.locator("#tn-nome").input_value() == ""
            and await dlg.locator('input[name="lista"]:checked').input_value() == "todo.mercado", "gravou, e a janela fica aberta, limpa, com a mesma lista")
    await dlg.locator("[data-x]").click()
    await dlg.wait_for(state="hidden", timeout=8000)
    # 1.48.1: o mesmo nome de uma aberta na lista: não cria outra igual, liga este item a ela junto dos que já estavam
    n = len(ha.todo_items["todo.casa"])
    await sec.locator('[data-act="tarefa-nova"]').click()
    await chips.first.wait_for(timeout=8000)
    await chips.filter(has_text="Minha casa").click()
    await dlg.locator("#tn-nome").fill("limpar o filtro")
    await dlg.locator("[data-ok]").click()
    await pg.locator(".toast", has_text="Limpar o filtro já estava em Minha casa: agora ligada a este item também").wait_for(timeout=8000)
    r.eq(len(ha.todo_items["todo.casa"]), n, "nada de tarefa repetida")
    r.eq(ha.events[-1][1]["equipamento"], it["id"], "o item, que já estava ligado, uma vez só")
    # 1.49.1: Outra data, no visual do app: o mês, com hoje marcado; escolhido o dia, ele fica no botão e o mês fecha
    await sec.locator('[data-act="tarefa-nova"]').click()
    await chips.first.wait_for(timeout=8000)
    await chips.filter(has_text="Minha casa").click()
    r.eq(await dlg.locator('input[type="date"]').count(), 0, "nada da janela de data do celular")
    await dlg.locator("[data-outra]").click()
    cal = dlg.locator("[data-tn-cal]")
    r.check(await cal.is_visible() and await cal.locator(".tcal-d.hoje").count() == 1, "Outra data: o mês, com hoje marcado")
    hs = await cal.locator(".tcal-d").evaluate_all("es => es.map(e => Math.round(e.getBoundingClientRect().height))")
    r.check(min(hs) >= 40, f"os dias fáceis de tocar ({min(hs)} px)")
    await dlg.locator("#tn-nome").fill("Limpar as grades")
    await dlg.locator("[data-ok]").click()
    r.eq((await dlg.locator("[data-err]").text_content()).strip(), "Escolha a data.", "sem o dia, pede o dia")
    await cal.locator('[data-cal="1"]').click()
    await r.shot(pg, "outra-data-mes")
    alvo = (date.today().replace(day=1) + timedelta(days=40)).replace(day=15)
    await cal.locator(f'[data-day="{alvo.isoformat()}"]').click()
    r.check(await cal.is_hidden() and (await dlg.locator("[data-outra-l]").inner_text()).strip() == alvo.strftime("%d/%m/%Y"), "o dia escolhido no botão, o mês fecha")
    r.check(await dlg.locator("[data-err]").is_hidden(), "e o aviso some")
    await r.shot(pg, "outra-data")
    await dlg.locator("[data-ok]").click()
    await pg.locator(".toast", has_text="Tarefa criada em Minha casa").wait_for(timeout=8000)
    r.eq(ha.todo_items["todo.casa"][-1].get("due"), alvo.isoformat(), "o prazo é o dia escolhido")
    # 1.49.0: uma lista sem data com o prazo guardado no ResolvIA 2.59.0: o prazo aparece e vai no evento (1.186.0, T12: sem o
    # aviso «Guardado no ResolvIA: a lista não aceita data.»)
    resolvia(listas=[PUBLICADAS[0], {**PUBLICADAS[1], "prazo_app": True}])
    await sec.locator('[data-act="tarefa-nova"]').click()
    await chips.first.wait_for(timeout=8000)
    await chips.filter(has_text="Mercado").click()
    r.check(await dlg.locator("[data-tn-prazo]").is_visible(), "Mercado: o prazo, guardado no ResolvIA")
    r.check("Guardado no ResolvIA" not in await dlg.text_content(), "1.186.0: sem o aviso de que a lista não aceita data")
    await chips.filter(has_text="Minha casa").click()
    r.check(await dlg.locator("[data-tn-prazo]").is_visible(), "Minha casa: o prazo vai para a lista")
    await chips.filter(has_text="Mercado").click()
    await dlg.locator("[data-tn-prazo] .chip", has_text="Amanhã").click()
    await dlg.locator("#tn-nome").fill("Comprar pilhas AA")
    await dlg.locator("[data-ok]").click()
    await pg.locator(".toast", has_text="Tarefa criada em Mercado").wait_for(timeout=8000)
    r.eq(ha.todo_items["todo.mercado"][-1].get("due"), None, "sem data no Home Assistant")
    r.eq(ha.events[-1][1].get("prazo"), (date.today() + timedelta(days=1)).isoformat(), "o prazo vai para o ResolvIA no evento")
    pilhas = sec.locator(".tlist li", has_text="Comprar pilhas AA")
    await pilhas.wait_for(timeout=8000)
    r.check("amanhã" in await pilhas.inner_text(), "1.226.1: o prazo que o ResolvIA guarda aparece na ficha")
    # 1.226.1: com o ResolvIA fechado, a tarefa entra na lista e a ficha já mostra o item e o prazo, que vão para lá depois
    ha.ao_evento = None
    await sec.locator('[data-act="tarefa-nova"]').click()
    await chips.first.wait_for(timeout=8000)
    await chips.filter(has_text="Mercado").click()
    await dlg.locator("[data-tn-prazo] .chip", has_text="Hoje").click()
    await dlg.locator("#tn-nome").fill("Lavar o filtro")
    await dlg.locator("[data-outro]").click()
    await pg.locator(".toast", has_text="Tarefa criada em Mercado. O ResolvIA não respondeu: a ligação com o item e o prazo vão depois.").wait_for(timeout=12000)
    await r.shot(pg, "resolvia-fechado")
    await dlg.locator("[data-x]").first.click()
    await dlg.wait_for(state="hidden", timeout=8000)
    lavar = sec.locator(".tlist li", has_text="Lavar o filtro")
    await lavar.wait_for(timeout=8000)
    r.check("hoje" in await lavar.inner_text(), f"a ficha já mostra, com o prazo ({await lavar.inner_text()})")
    ha.ao_evento = recebe
    # Controlar prazos desligado no ResolvIA: nenhuma lista pede prazo
    resolvia(prazos=False, listas=[{**x, "prazo": False} for x in PUBLICADAS])
    await sec.locator('[data-act="tarefa-nova"]').click()
    await chips.first.wait_for(timeout=8000)
    await chips.filter(has_text="Minha casa").click()
    r.check(await dlg.locator("[data-tn-prazo]").is_hidden(), "Controlar prazos desligado no ResolvIA: sem prazo")
    await dlg.locator("[data-x]").first.click()
    await ctx.close()
    ctx, pg = await r.page(b, "estreito", "light")
    await r.open(pg, f"#/i/{it['id']}", ".ihead")
    await pg.locator('[data-slot="item-tarefas"] .tlist li').first.wait_for(timeout=8000)
    await pg.locator('[data-act="tarefa-nova"]').click()
    await pg.locator('[data-slot="tn-listas"] .chip').first.wait_for(timeout=8000)
    r.check(await pg.evaluate(OVERFLOW), "320 px, claro: nada passa da largura")
    await r.shot(pg, "nova-320")
    await b.close()


if __name__ == "__main__":
    main("e2e_resolvia", body)
