"""1.180.0 (o dono: «Pode fazer conforme todas suas sugestões»): os Anexos na ficha de um item (390 e 1280 px). Liga em
Opções; Adicionar arquivo (um PDF inventado), a linha com o nome, o tipo, o tamanho e a data; Ler com a IA (simulada: só
sugestões, marcadas para usar, e o item muda só com o Usar); Mandar ao Gemini Notebook (aparece só com o estado.json do
CorrerIA dizendo conectado: o arquivo vai para a pasta de entrada); Apagar com a confirmação; o Editar com a seção; o recibo
de um vendido. Documentos inventados.

1.186.0: sem a nota do número de série (o dono: "pode deletar essa info inutil"), na ficha e no Editar; o Adicionar arquivo
no botão de sempre, na largura da seção (o dono: "adicionar arquivo deixa o botão na largura total, igual tarefas e
anotações"; "tira os botões vermelhos dali, deixa em cor normal esses 3 botoes"); a linha do anexo pela largura
da lista (o dono: "em telas grandes, deixa os botoes ali na mesma linha do nome do arquivo alinhados na direita"; "em telas
grandes aqui deixar os botões em 2 linhas"): com 720 px ou mais, os botões à direita, na linha do nome; de 480 a 719, em
duas colunas iguais embaixo do nome; menos, embaixo do nome, como no celular."""
import json
import os

from e2e_lib import OVERFLOW, main

PDF = b"%PDF-1.4\n% nota fiscal inventada\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
# a linha do anexo: a largura da lista, o nome e cada botão (esquerda, direita, alto, baixo, largura, o nome cabe)
LINHA = """(sel) => { const ul = document.querySelector(sel + ' .anx-l'), li = ul.querySelector('.anx'), R = (e) => e.getBoundingClientRect();
  const cs = getComputedStyle(li), n = R(li.querySelector('.anx-n b'));
  return { w: Math.round(ul.clientWidth), aperta: ul.classList.contains('anx-aperta'), dir: R(li).right - parseFloat(cs.paddingRight) - parseFloat(cs.borderRightWidth),
    nome: [n.top, n.bottom, n.right], bs: [...li.querySelectorAll('.anx-b > .btn')].map((b) => { const r = R(b); return [r.left, r.right, r.top, r.bottom, r.width, b.scrollWidth <= b.clientWidth + 1]; }) }; }"""
# o botão de adicionar da seção: a cor, a largura e a altura, com as de um .btn de prova no mesmo lugar; com o Tirar foto
# (o app do Android, o celular dos testes), os dois lado a lado, do mesmo tamanho, a linha na largura da seção
ADD = """(sel) => { const b = document.querySelector(sel + ' [data-act="anexo-add"]'), box = b.closest('[data-anexos], [data-slot="anx-novos"]');
  const t = document.createElement('button'); t.className = 'btn'; t.textContent = 'x'; box.appendChild(t);
  const ref = [getComputedStyle(t).backgroundColor, Math.round(t.getBoundingClientRect().height)]; t.remove();
  const cs = getComputedStyle(box), larg = box.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
  return { bg: getComputedStyle(b).backgroundColor, ref: ref[0], h: Math.round(b.getBoundingClientRect().height), refH: ref[1],
    w: Math.round(b.parentElement.getBoundingClientRect().width), larg: Math.round(larg), nova: b.classList.contains('nova'), mais: !!b.querySelector('use[href="#i-plus"]'),
    bs: [...b.parentElement.querySelectorAll(':scope > .btn')].map((x) => Math.round(x.getBoundingClientRect().width)) }; }"""


def jeito(r, tag, m, quer):
    """confere o jeito da linha do anexo (quer: "linha", "colunas" ou "embaixo") pela medida m do LINHA"""
    bs, (nt, nb, nr) = m["bs"], m["nome"]
    r.check(all(b[5] for b in bs), f"{tag} o nome de cada botão cabe, sem quebrar")
    if quer == "linha":
        r.check(m["w"] >= 720 and not m["aperta"], f"{tag} a lista com 720 px ou mais ({m['w']})")
        r.check(max(b[2] for b in bs) - min(b[2] for b in bs) < 1.5, f"{tag} os botões numa linha só")
        r.check(bs[0][2] < nb and bs[0][3] > nt, f"{tag} os botões na linha do nome ({[round(b[2]) for b in bs]}, o nome {round(nt)}-{round(nb)})")
        r.check(abs(bs[-1][1] - m["dir"]) < 1.5, f"{tag} o último botão encostado no espaço de dentro, à direita ({round(bs[-1][1])} de {round(m['dir'])})")
        r.check(nr <= bs[0][0], f"{tag} o nome antes dos botões")
    elif quer == "colunas":
        r.check(480 <= m["w"] < 720 and not m["aperta"], f"{tag} a lista entre 480 e 719 px ({m['w']}, {m['aperta']})")
        r.eq(len(bs), 4, f"{tag} os quatro botões")
        if len(bs) == 4:
            r.check(abs(bs[0][2] - bs[1][2]) < 1.5 and abs(bs[2][2] - bs[3][2]) < 1.5 and bs[2][2] >= bs[0][3] - 1, f"{tag} duas linhas de dois ({[[round(x) for x in b[:4]] for b in bs]}, {m['w']})")
            r.check(max(b[4] for b in bs) - min(b[4] for b in bs) < 1.5, f"{tag} os quatro da mesma largura ({[round(b[4]) for b in bs]})")
            r.check(abs(bs[0][0] - bs[2][0]) < 1.5 and abs(bs[1][1] - bs[3][1]) < 1.5, f"{tag} em duas colunas ({[[round(x) for x in b[:4]] for b in bs]})")
        r.check(bs[0][2] >= nb, f"{tag} os botões embaixo do nome")
    else:
        r.check(m["w"] < 480, f"{tag} a lista estreita ({m['w']})")
        r.check(min(b[2] for b in bs) >= nb, f"{tag} os botões embaixo do nome")
        # 1.211.0 (o dono: "padronizar os botões dentro do card de anexos"): duas colunas iguais também no celular
        if len(bs) >= 2:
            r.check(abs(bs[0][2] - bs[1][2]) < 1.5 and abs(bs[0][4] - bs[1][4]) < 1.5, f"{tag} duas colunas iguais ({[round(b[4]) for b in bs]})")


async def body(r, p):
    r.start(search=False)
    estado = r.app.path("correria", "notebook", "estado.json")
    pdf = r.app.path("Nota fiscal da TV.pdf")
    with open(pdf, "wb") as f:
        f.write(PDF)
    r.api("PUT", "api/settings", {"ai": True, "garantia": True})
    b = await r.browser(p)
    for size, scheme, w in (("cel", "dark", 390), ("pc", "light", 1280)):
        tag = f"[{w} {scheme}]"
        r.api("PUT", "api/settings", {"anexos": False})
        ctx, pg = await r.page(b, size, scheme)
        if size == "cel":
            await pg.set_viewport_size({"width": 390, "height": 844})
        # desligados de início: a ficha não tem a seção; ligados em Opções
        await r.open(pg, "#/i/sal-001", "dialog.sheet .ivenda")
        r.eq(await pg.locator("dialog.sheet .ianx").count(), 0, f"{tag} desligados, sem a seção")
        await pg.keyboard.press("Escape")
        await r.open(pg, "#/config/opcoes", "#p-anexos")
        await pg.click('#p-anexos [data-input="anx-on"]')
        await pg.wait_for_function("() => document.querySelector('[data-input=\"anx-on\"]').checked")
        await r.open(pg, "#/i/sal-001", "dialog.sheet .ianx")
        sec = pg.locator("dialog.sheet .ianx")
        r.eq((await sec.locator(".inews-h").text_content()).strip(), "Anexos", f"{tag} o título")
        r.eq(await sec.locator(".anx-nota").count(), 0, f"{tag} 1.186.0: sem a nota do número de série")
        a = await pg.evaluate(ADD, "dialog.sheet .ianx")
        r.check(a["bg"] == a["ref"] and a["bg"] != "rgb(200, 60, 10)" and not a["nova"], f"{tag} o Adicionar arquivo na cor de um botão de sempre ({a['bg']})")
        r.check(abs(a["w"] - a["larg"]) <= 1 and a["h"] == a["refH"] == 50 and a["mais"], f"{tag} na largura da seção, com o +, da altura de sempre ({a['w']} de {a['larg']}, {a['h']})")
        r.check(max(a["bs"]) - min(a["bs"]) <= 1, f"{tag} com o Tirar foto, os dois do mesmo tamanho ({a['bs']})")
        async with pg.expect_file_chooser() as fc:
            await sec.locator('[data-act="anexo-add"]').click()
        await (await fc.value).set_files(pdf)
        await pg.wait_for_selector("dialog.sheet .ianx .anx")
        linha = " ".join((await sec.locator(".anx .anx-n").text_content()).split())
        r.check(linha.startswith("Nota fiscal da TV.pdf PDF · 1 KB · "), f"{tag} o nome, o tipo, o tamanho e a data ({linha})")
        r.eq((await sec.locator(".inews-h").text_content()).strip(), "Anexos (1)", f"{tag} quantos no título")
        r.eq(await sec.locator('[data-act="anexo-nb"]').count(), 0, f"{tag} sem o CorrerIA conectado, sem o Mandar")
        r.check(await pg.evaluate(OVERFLOW), f"{tag} nada passa da largura")
        await sec.scroll_into_view_if_needed()
        await r.shot(pg, f"ficha-{w}")
        # Ler com a IA: as sugestões, marcadas; o Usar muda o item (e o Desfazer volta)
        await sec.locator('[data-act="anexo-ler"]').click()
        await pg.wait_for_selector("dialog.modal .anx-sug")
        sug = [" ".join(t.split()) for t in await pg.locator("dialog.modal .anx-sug-t").all_text_contents()]
        r.eq([t.strip() for t in await pg.locator("dialog.modal .anx-sug-t b").all_text_contents()], ["Comprado em", "Valor", "Loja", "Garantia até"], f"{tag} as quatro sugestões")
        v = await pg.evaluate("[...document.querySelectorAll('dialog.modal .anx-sug .nfce-chk:checked + .pk')].map((k) => getComputedStyle(k.querySelector('.ic')).color === getComputedStyle(k).color)")
        r.eq(v, [True] * 4, f"{tag} 1.216.0: o visto na cor que se lê em cima da cor do app")
        r.check(not any("SN4455667788" in s or "111111111111111" in s for s in sug), f"{tag} sem número de série nem IMEI")
        await r.shot(pg, f"ler-{w}")
        await pg.locator("dialog.modal input.fcheck[value='loja']").uncheck()
        antes = next(i for i in r.data()["items"] if i["id"] == "sal-001")
        await pg.click("dialog.modal [data-ok]")
        await pg.wait_for_selector("dialog.modal .anx-sug", state="detached")
        it = next(i for i in r.data()["items"] if i["id"] == "sal-001")
        r.eq((it["value"], it["valueAt"][:10], it.get("warranty")), (1899.9, "2026-03-14", "2027-03-14"), f"{tag} o valor, a data e a garantia")
        r.check("Loja:" not in (it.get("details") or ""), f"{tag} a loja desmarcada não entrou")
        await pg.click("#toasts .toast button")
        await pg.wait_for_function("() => [...document.querySelectorAll('#toasts .toast')].some(t => t.textContent.includes('Desfeito'))")
        it = next(i for i in r.data()["items"] if i["id"] == "sal-001")
        r.eq((it["value"], it["valueAt"]), (antes["value"], antes.get("valueAt") or antes["createdAt"]), f"{tag} o Desfazer volta o valor e a data dele, com a hora (1.225.0)")
        # o Mandar ao Gemini Notebook: com o CorrerIA conectado
        os.makedirs(os.path.dirname(estado), exist_ok=True)
        with open(estado, "w", encoding="utf-8") as f:
            json.dump({"conectado": True}, f)
        r.api("PUT", "api/settings", {"correria": True})
        await r.open(pg, "#/i/sal-001", "dialog.sheet .ianx .anx")
        sec = pg.locator("dialog.sheet .ianx")
        await pg.wait_for_timeout(200)
        # a linha do anexo na ficha: no celular, os botões embaixo do nome; no computador (a ficha de 560 px), em duas colunas
        jeito(r, f"{tag} ficha:", await pg.evaluate(LINHA, "dialog.sheet .ianx"), "embaixo" if size == "cel" else "colunas")
        await sec.locator(".anx").scroll_into_view_if_needed()
        await r.shot(pg, "anexos-390" if size == "cel" else "anexos-media")
        await sec.locator('[data-act="anexo-nb"]').click()
        await pg.click('dialog.modal [data-r="1"]')
        await pg.wait_for_selector("dialog.sheet .anx-nb")
        r.eq((await sec.locator(".anx-nb").text_content()).strip(), "Na fila para o Gemini Notebook", f"{tag} o status")
        entrada = r.app.path("share", "notebook", "entrada")
        r.eq(len([n for n in os.listdir(entrada) if n.endswith(".pdf")]), 1, f"{tag} o arquivo na pasta de entrada")
        for n in os.listdir(entrada):
            os.unlink(os.path.join(entrada, n))
        os.unlink(estado)
        r.api("PUT", "api/settings", {"correria": False})
        # o Editar: a seção com a nota
        await sec.locator('[data-act="anexo-apagar"]').scroll_into_view_if_needed()
        await pg.click('dialog.sheet [data-act="item-edit"]')
        await pg.wait_for_selector('[data-f="anexos"]')
        r.eq(await pg.locator('[data-f="anexos"] .anx-nota').count(), 0, f"{tag} o Editar sem a nota")
        r.eq(await pg.locator('[data-f="anexos"] .anx').count(), 1, f"{tag} o Editar mostra o anexo")
        await pg.locator('[data-f="anexos"]').scroll_into_view_if_needed()
        await pg.wait_for_timeout(200)
        a = await pg.evaluate(ADD, '[data-f="anexos"]')
        r.check(a["bg"] == a["ref"] and not a["nova"] and abs(a["w"] - a["larg"]) <= 1 and a["h"] == 50, f"{tag} Editar: o Adicionar arquivo como na ficha ({a})")
        # no computador, a janela larga: os botões à direita, na linha do nome
        jeito(r, f"{tag} Editar:", await pg.evaluate(LINHA, '[data-f="anexos"]'), "embaixo" if size == "cel" else "linha")
        await r.shot(pg, f"editar-{w}")
        if size == "pc":
            await r.shot(pg, "anexos-1280")
        await pg.click('dialog.modal [data-ed="save"]')
        await pg.wait_for_selector('[data-f="anexos"]', state="detached")
        # Apagar, com a confirmação
        await r.open(pg, "#/i/sal-001", "dialog.sheet .ianx .anx")
        await pg.click('dialog.sheet [data-act="anexo-apagar"]')
        await pg.click('dialog.modal [data-r="1"]')
        await pg.wait_for_selector("dialog.sheet .ianx .anx", state="detached")
        r.eq(next(i for i in r.data()["items"] if i["id"] == "sal-001").get("anexos"), None, f"{tag} apagado")
        await ctx.close()
    # o vendido: o recibo
    r.api("POST", "api/items/sal-002/sell", {"value": 120, "when": "2026-11-01"})
    ctx, pg = await r.page(b, "cel", "light")
    await pg.set_viewport_size({"width": 390, "height": 844})
    await r.open(pg, "#/vendas", ".mscreen.vendas")
    await pg.click(".vendidos summary")
    await pg.click('[data-act="vendido-anexos"]')
    await pg.wait_for_selector("dialog.modal .anx-vend")
    r.eq((await pg.text_content("dialog.modal .anx-vazio")).strip(), "O recibo da venda, em PDF ou foto.", "[vendido] o recibo")
    async with pg.expect_file_chooser() as fc:
        await pg.click('dialog.modal [data-act="anexo-add"]')
    await (await fc.value).set_files(pdf)
    await pg.wait_for_selector("dialog.modal .anx")
    r.eq(await pg.locator('dialog.modal [data-act="anexo-ler"]').count(), 0, "[vendido] sem o Ler com a IA")
    r.check(await pg.evaluate(OVERFLOW), "[vendido] nada passa da largura")
    await r.shot(pg, "vendido-390")
    await ctx.close()
    await b.close()


if __name__ == "__main__":
    main("e2e_anexos", body)
