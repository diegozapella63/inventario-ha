"""1.226.0, IN-R05 (a etiqueta de um cômodo ou de uma zona): o Imprimir etiqueta do cômodo, com o que, o tamanho, quantas e o
endereço do Home Assistant que vai no QR Code; o PDF baixado; sem o endereço, o que fazer; e o que o QR Code abre: a tela só com os
itens da zona. Casa e endereços inventados."""
import json
import re

import e2e_lib
from e2e_lib import OVERFLOW, main
from fake_ha import FakeHA

e2e_lib.SIZES.setdefault("c390", (390, 844, True))
J = "dialog.modal"
OPS = "[...document.querySelectorAll('[data-etq-z]')].map((x) => [x.textContent.trim(), x.getAttribute('aria-pressed') === 'true'])"
CHIPS = """(nome) => [...document.querySelectorAll(`[name="${nome}"]`)].map((x) => [x.closest('.chip').innerText.replace(/\\s+/g, ' ').trim(), x.checked])"""
NOMES = "[...document.querySelectorAll('#zones .ilist .nm')].map((x) => x.textContent.trim())"
# o dedo da esquerda para a direita, o gesto de voltar
ARRASTA = """() => { const t = (x) => new Touch({ identifier: 1, target: document.querySelector('.rhead h1'), clientX: x, clientY: 200 }), h = document.querySelector('.rhead h1');
  h.dispatchEvent(new TouchEvent('touchstart', { bubbles: true, touches: [t(60)], changedTouches: [t(60)] }));
  h.dispatchEvent(new TouchEvent('touchend', { bubbles: true, touches: [], changedTouches: [t(220)] })); }"""
# os botões à vista: a altura de cada um e se o texto cabe
BOTOES = """(raiz) => [...document.querySelectorAll(raiz)].filter((b) => b.offsetParent).map((b) => [b.offsetHeight, b.scrollWidth <= b.clientWidth + 1])"""


async def body(r, p):
    ha = FakeHA()
    ha.config.update(external_url="https://casa.exemplo.com.br", internal_url="http://homeassistant.local:8123")
    r.start(search=False, env={"INV_HOST": "a1b2c3d4-inventario", **ha.env()})
    r.api("PUT", "api/settings", {"zones": True})
    itens = r.data()["items"]
    da_zona = [i["name"] for i in itens if i["room"] == "cozinha" and i.get("zone") == "Geladeira"]
    zonas = list(dict.fromkeys(i["zone"] for i in sorted(itens, key=lambda i: i["seq"]) if i["room"] == "cozinha" and i.get("zone")))
    r.check(0 < len(da_zona) < sum(i["room"] == "cozinha" for i in itens) and len(zonas) >= 3, f"a casa de exemplo tem a zona Geladeira na Cozinha ({zonas})")
    b = await r.browser(p)
    conta = lambda pg: pg.text_content("[data-etq-conta]")  # noqa: E731

    async def abre(pg, hash_="#/c/cozinha"):
        await r.open(pg, hash_, ".rhead-acts")
        await pg.click('.rhead-acts [data-act="etiqueta"]')
        await pg.wait_for_selector(f"{J} [data-etq-ok]")

    async def baixa(pg):
        async with pg.expect_download(timeout=30000) as dl:  # o arquivo é feito no servidor e pode passar dos 8 s
            await pg.click(f"{J} [data-etq-ok]")
        d = await dl.value
        with open(await d.path(), "rb") as f:
            raw = f.read()
        await pg.wait_for_selector(J, state="detached")
        return d.suggested_filename, raw[:5], len(re.findall(rb"/Type /Page\b(?!s)", raw))

    # -- a janela, em três larguras: tudo à vista, em botões de 50 px, e nada passa da largura
    for size, scheme in (("c390", "light"), ("estreito", "dark"), ("pc", "light")):
        tag = f"[{size} {scheme}]"
        ctx, pg = await r.page(b, size, scheme)
        await r.open(pg, "#/c/cozinha", ".rhead-acts")
        r.eq(await pg.evaluate(BOTOES, ".rhead-acts .btn"), [[50, True]] * 2, f"{tag} o Conferir e o Imprimir etiqueta no alto do cômodo")
        r.check(await pg.evaluate(OVERFLOW), f"{tag} o cômodo cabe")
        await abre(pg)
        r.eq(await pg.evaluate(OPS), [["O cômodo todo", True], *[[z, False] for z in zonas], ["Todas", False]], f"{tag} de onde: o cômodo, cada zona e todas")
        r.eq(await pg.evaluate(CHIPS, "etq-tam"), [["Pequena 6 × 4 cm", False], ["Média 10 × 7 cm", True], ["Grande 20 × 14 cm", False]], f"{tag} o tamanho")
        r.eq(await pg.evaluate(CHIPS, "etq-n"), [["1", True], ["2", False], ["4", False], ["Outro", False]], f"{tag} quantas")
        r.eq(await pg.evaluate(CHIPS, "etq-end"), [["casa.exemplo.com.br", True], ["homeassistant.local:8123", False]], f"{tag} os endereços, o de fora de casa primeiro")
        r.eq(await conta(pg), "1 etiqueta em 1 folha A4.", f"{tag} a conta")
        r.check(all(h >= 50 and cabe for h, cabe in await pg.evaluate(BOTOES, f"{J} :is(.chip, .pk, .dlg-f .btn)")), f"{tag} os botões com 50 px e o texto inteiro")
        r.check(await pg.evaluate(OVERFLOW), f"{tag} a janela cabe")
        await r.shot(pg, f"janela-{size}")
        if size == "pc":
            await pg.click(f'{J} .chip:has([name="etq-n"][value="outra"])')
            r.eq(await pg.evaluate("document.activeElement.id"), "etq-n-n", f"{tag} no computador, o cursor já no campo do Outro")
        await ctx.close()

    # -- as escolhas e o PDF, num aparelho em que o Relatório ficou em Para o seguro
    ctx, pg = await r.page(b, "c390", "light", init="try { localStorage.setItem('inv:reportTipo', '\"seguro\"'); } catch (e) {}")
    await abre(pg)
    await pg.click('[data-etq-z="Geladeira"]')
    await pg.click('[data-etq-z=""]')
    await pg.click(f'[data-etq-z="{next(z for z in zonas if z != "Geladeira")}"]')
    await pg.click(f'{J} .chip:has([name="etq-n"][value="4"])')
    await pg.click(f'{J} .chip:has([name="etq-tam"][value="pequena"])')
    r.eq(await conta(pg), "8 etiquetas em 1 folha A4. São 4 de cada.", "duas zonas, quatro de cada")
    await pg.click(f'{J} .chip:has([name="etq-tam"][value="grande"])')
    r.eq(await conta(pg), "8 etiquetas em 4 folhas A4. São 4 de cada.", "na grande, mais folhas")
    await pg.click('[data-etq-z="*"]')
    r.check(all(on for _, on in await pg.evaluate(OPS)), "Todas marca o cômodo e cada zona")
    await pg.click('[data-etq-z="*"]')
    r.eq([n for n, on in await pg.evaluate(OPS) if on], ["O cômodo todo"], "e desmarca de novo")
    await pg.click('[data-etq-z=""]')
    r.eq([await conta(pg), await pg.locator(f"{J} [data-etq-ok]").count(), await pg.is_disabled(f"{J} .dlg-f .primary")], ["Marque de onde é a etiqueta.", 0, True], "sem nada marcado, não baixa")
    await pg.click('[data-etq-z="Geladeira"]')
    r.eq(await pg.is_visible("#etq-n-n"), False, "o campo do Outro só com ele")
    await pg.click(f'{J} .chip:has([name="etq-n"][value="outra"])')
    r.eq([await conta(pg), await pg.is_disabled(f"{J} .dlg-f .primary")], ["Quantas etiquetas?", True], "o Outro sem número")
    r.eq(await pg.evaluate("document.activeElement.id"), "", "no celular, o teclado não abre sozinho")
    await pg.fill("#etq-n-n", "300")
    r.eq([await conta(pg), await pg.get_attribute("#etq-n-n", "aria-invalid")], ["No máximo 200 etiquetas por vez.", "true"], "mais do que dá")
    await pg.fill("#etq-n-n", "3")
    r.eq([await conta(pg), await pg.get_attribute("#etq-n-n", "aria-invalid")], ["3 etiquetas em 2 folhas A4.", None], "três da mesma")
    r.eq((await pg.text_content("[data-etq-end] .help")).strip(), "O QR Code abre em casa e fora.", "o endereço de fora")
    await pg.click(f'{J} .chip:has([name="etq-end"][value="http://homeassistant.local:8123"])')
    r.eq((await pg.text_content("[data-etq-end] .help")).strip(), "O QR Code só abre no Wi-Fi de casa.", "o de dentro de casa")
    r.eq(await baixa(pg), ("etiqueta-geladeira.pdf", b"%PDF-", 2), "o PDF, com duas folhas; e a janela fecha")
    await pg.click('.rhead-acts [data-act="etiqueta"]')
    await pg.wait_for_selector(f"{J} [data-etq-ok]")
    r.eq([[t for t, on in await pg.evaluate(CHIPS, k) if on] for k in ("etq-tam", "etq-end", "etq-n")], [["Grande 20 × 14 cm"], ["homeassistant.local:8123"], ["1"]], "o aparelho lembra o tamanho e o endereço")
    await pg.click('[data-etq-z="Geladeira"]')
    r.eq((await baixa(pg))[0], "etiqueta-cozinha.pdf", "o cômodo e a zona no mesmo arquivo")

    # -- o endereço fecha e abre como os outros campos; fechado, diz qual é
    await pg.click('.rhead-acts [data-act="etiqueta"]')
    await pg.wait_for_selector(f"{J} [data-etq-ok]")
    ends = "[data-etq-campo] > .lbl"
    await pg.click(ends)
    r.eq([await pg.get_attribute(ends, "data-val"), await pg.is_visible("[data-etq-end]"), await pg.locator(f"{J} [data-etq-ok]").count()], ["homeassistant.local:8123", False, 1], "o endereço fechado diz qual é")
    await pg.click(f"{J} .dlg-h [data-x]")
    await pg.wait_for_selector(J, state="detached")

    # -- o endereço não veio: a frase e o Tentar de novo, também com o campo fechado; sem nenhum endereço, o que fazer no Home Assistant
    ruim = lambda rota: rota.fulfill(status=502, content_type="application/json", body=json.dumps({"error": "O app não respondeu."}))  # noqa: E731
    await pg.route("**/api/etiqueta?*", ruim)
    await pg.click('.rhead-acts [data-act="etiqueta"]')
    await pg.wait_for_selector(f"{J} .nao-veio")
    r.eq([(await pg.text_content(f"{J} .nao-veio p")).strip(), await pg.is_disabled(f"{J} .dlg-f .primary")], ["O app não respondeu.", True], "o endereço não veio")
    await pg.unroute("**/api/etiqueta?*", ruim)
    await pg.click("[data-etq-de-novo]")
    await pg.wait_for_selector(f"{J} [data-etq-ok]")
    r.eq(await pg.locator(f"{J} .nao-veio").count(), 0, "o Tentar de novo traz")
    if await pg.is_hidden("[data-etq-end]"):
        await pg.click(ends)
    await pg.click(f"{J} .dlg-h [data-x]")
    await pg.wait_for_selector(J, state="detached")
    ha.config.update(external_url=None, internal_url=None)
    await pg.click('.rhead-acts [data-act="etiqueta"]')
    await pg.wait_for_selector(f"{J} b:has-text('Configurações › Sistema › Rede')")
    r.eq([await pg.locator(f"{J} :is(.chip, .pk)").count(), await pg.evaluate("[...document.querySelectorAll('dialog.modal .dlg-f .btn')].map((x) => x.textContent.trim())")], [0, ["Entendi"]], "sem o endereço, só o que fazer")
    await r.shot(pg, "sem-endereco")
    ha.config.update(external_url="https://casa.exemplo.com.br", internal_url="")
    await pg.click(f"{J} .dlg-f [data-x]")
    await pg.wait_for_selector(J, state="detached")
    await abre(pg)
    r.eq([await pg.evaluate(CHIPS, "etq-end"), (await pg.text_content(".etq-end")).strip()], [[], "casa.exemplo.com.br"], "um endereço só: não há o que escolher")
    await ctx.close()

    # -- o QR Code da etiqueta: a tela da zona
    for size, scheme in (("c390", "dark"), ("estreito", "light"), ("pc", "dark")):
        tag = f"[{size} {scheme}]"
        ctx, pg = await r.page(b, size, scheme, init="window.INV_TESTE = true")
        await r.open(pg, "#/")
        await pg.evaluate("__haOpen('/comodo/cozinha/zona/Geladeira')")
        await pg.wait_for_selector(".rhead h1:has-text('Geladeira')")
        r.eq([await pg.evaluate("location.hash"), await pg.evaluate(NOMES)], ["#/c/cozinha?zona=Geladeira", da_zona], f"{tag} só os itens da zona")
        r.check((await pg.inner_text(".rhead .stats")).split("\n")[0].strip().startswith("Cozinha"), f"{tag} de que cômodo é")
        r.eq(await pg.evaluate(BOTOES, ".rhead-acts .btn"), [[50, True]] * 2, f"{tag} o Ver o cômodo e o Imprimir etiqueta")
        r.check(await pg.evaluate(OVERFLOW), f"{tag} a zona cabe")
        await r.shot(pg, f"zona-{size}")
        if size == "pc":
            await pg.keyboard.press("n")
            await pg.wait_for_selector("#f-zone")
            r.eq([await pg.input_value("[name=room]"), await pg.input_value("#f-zone")], ["cozinha", "Geladeira"], "a tecla N também adiciona na zona")
        if size == "c390":
            await pg.click('.rhead-acts [data-act="etiqueta"]')
            await pg.wait_for_selector(f"{J} [data-etq-ok]")
            r.eq([n for n, on in await pg.evaluate(OPS) if on], ["Geladeira"], "na tela da zona, a etiqueta é dela")
            await pg.click(f"{J} .dlg-h [data-x]")
            await pg.wait_for_selector(J, state="detached")
            await r.adicionar(pg)
            await pg.wait_for_selector("#f-zone")
            r.eq([await pg.input_value("[name=room]"), await pg.input_value("#f-zone")], ["cozinha", "Geladeira"], "o Adicionar já vem na zona")
            await pg.click(f'{J} [data-ed="cancel"]')
            await pg.wait_for_selector(J, state="detached")
            await r.adicionar(pg, "catalog")
            await pg.wait_for_selector("#c-zone")
            r.eq(await pg.input_value("#c-zone"), "Geladeira", "o Catalogar com IA também")
            await pg.click(f'{J} .dlg-h [data-ct="cancel"]')
            await pg.wait_for_selector(J, state="detached")
            await pg.evaluate(ARRASTA)
            await pg.wait_for_selector(".rhead h1:has-text('Cozinha')")
            r.eq(await pg.evaluate("location.hash"), "#/c/cozinha", "arrastar para voltar vai ao cômodo, como o ‹ do alto")
            await pg.evaluate("__haOpen('/comodo/cozinha/zona/Geladeira')")
            await pg.wait_for_selector(".rhead h1:has-text('Geladeira')")
            await pg.click('.rhead-acts a[href="#/c/cozinha"]')
            await pg.wait_for_selector(".rhead h1:has-text('Cozinha')")
            r.eq(len(await pg.evaluate(NOMES)), sum(i["room"] == "cozinha" for i in itens), "o Ver o cômodo abre todos")
            await pg.evaluate("__haOpen('/comodo/cozinha/zona/geladeira')")
            await pg.wait_for_selector(".rhead h1:has-text('Geladeira')")
            await pg.evaluate("__haOpen('/comodo/cozinha/zona/Prateleira%20de%20cima')")
            await pg.locator(".toast", has_text="A zona «Prateleira de cima» não tem itens. Este é o cômodo todo.").wait_for()
            r.eq(await pg.evaluate("location.hash"), "#/c/cozinha", "a zona que não há mais abre o cômodo, e o aviso diz")
            await pg.evaluate("__haOpen('/comodo/sotao')")
            await pg.locator(".toast", has_text="Este cômodo não existe mais.").wait_for()
            r.eq(await pg.evaluate("location.hash"), "#/c/cozinha", "o cômodo que não há mais: o aviso, na tela onde estava")
        await ctx.close()
    ha.stop()


if __name__ == "__main__":
    main("etiqueta", body)
