"""Mais › Cômodos (o dono, com o print da lista: "campo de busca aqui"; "elimina o organizar e deixa o campo padrão de arrasta
e solta da organização e o botão de Editar o cômodo"; com o print do alto de um cômodo: "e daí tira o editar cômodo daqui"):
o Procurar no alto (pelo nome e pelo código, sem acento nem maiúscula; diz quando nada casa; o X limpa); sem o Organizar;
em cada linha, o lápis (Editar cômodo), que abre a janela sem sair da lista, e a alça, que arrasta e grava a ordem; o toque
no resto da linha abre o cômodo; procurando, a alça some; e o cômodo sem o Editar cômodo no alto. A casa de teste."""
from e2e_lib import OVERFLOW, main

ORDEM = "() => [...document.querySelectorAll('.ilist.rooms > li:not([hidden]) .nm')].map(e => e.textContent)"


async def body(r, p):
    r.start(search=False)
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "dark")
    await r.open(pg, "#/comodos", ".ilist.rooms")
    r.eq(await pg.locator('[data-act="rooms-organize"], .rooms-bar').count(), 0, "sem o Organizar")
    campo = pg.locator('.rooms-busca input[type="search"]')
    r.eq((await campo.get_attribute("placeholder"), await campo.get_attribute("aria-label")), ("Procurar", "Procurar cômodo"), "o Procurar no alto")
    linhas = pg.locator(".ilist.rooms > li")
    r.eq(await linhas.count(), 6, "os 6 cômodos")
    por_linha = await pg.evaluate("""() => [...document.querySelectorAll('.ilist.rooms > li')].map(li => [!!li.querySelector('a.croom-a'),
      li.querySelector('[data-act="room-edit"]')?.getAttribute('aria-label'), !!li.querySelector('.grip'), li.querySelector('.grip')?.tabIndex])""")
    r.check(all(x == [True, "Editar cômodo", True, -1] for x in por_linha), f"cada linha: o link, o lápis (Editar cômodo) e a alça fora do Tab ({por_linha[:2]})")
    r.eq(await pg.evaluate(ORDEM), ["Sala de estar", "Cozinha", "Quarto", "Escritório", "Lavanderia", "Varanda"], "na ordem da casa")
    await r.shot(pg, "lista")

    # -- o Procurar: pelo nome e pelo código, sem acento nem maiúscula; procurando, a alça some
    await campo.fill("ESCRITO")
    r.eq(await pg.evaluate(ORDEM), ["Escritório"], "pelo nome, sem acento nem maiúscula")
    r.eq(await pg.locator(".ilist.rooms > li:not([hidden]) .grip").evaluate_all("gs => gs.filter(g => g.offsetParent).length"), 0, "procurando, a alça some")
    await campo.fill("lav")
    r.eq(await pg.evaluate(ORDEM), ["Lavanderia"], "pelo código (LAV)")
    await campo.fill("garagem")
    r.check(await pg.locator('[data-busca-nada="comodos"]').is_visible(), "nada casa: diz que não há")
    r.eq(txt(await pg.inner_text('[data-busca-nada="comodos"] p')), "Nada com esse nome. Tente outra palavra.", "o texto de quando nada casa")
    await pg.click(".rooms-busca .busca-rapida .busca-x")
    r.eq(len(await pg.evaluate(ORDEM)), 6, "o X limpa e a lista volta inteira")
    r.check(await pg.locator(".ilist.rooms > li .grip").first.is_visible(), "a alça volta")

    # -- o lápis abre a janela, sem sair da lista; o resto da linha abre o cômodo
    await pg.click('[data-act="room-edit"][data-room="quarto"]')
    await pg.wait_for_selector("#re-name")
    r.eq(await pg.input_value("#re-name"), "Quarto", "o lápis abre Editar cômodo")
    r.check(pg.url.endswith("#/comodos"), "e a tela continua a lista")
    await pg.go_back()
    await pg.wait_for_selector("#re-name", state="detached")
    r.check(pg.url.endswith("#/comodos"), "o Voltar fecha a janela e fica na lista")
    await pg.click('.ilist.rooms > li[data-id="quarto"] a.croom-a .nm')
    await pg.wait_for_selector(".rhead")
    r.check(pg.url.endswith("#/c/quarto"), "o toque na linha abre o cômodo")
    r.eq(await pg.locator('.rhead [data-act="room-edit"], .rhead-actions').count(), 0, "o cômodo sem o Editar cômodo no alto")
    await r.shot(pg, "comodo-sem-editar")

    # -- a alça: arrastar a Varanda para o alto grava a ordem
    await r.open(pg, "#/comodos", ".ilist.rooms")
    await r.arrastar(pg, '.ilist.rooms > li[data-id="varanda"] .grip', '.ilist.rooms > li[data-id="sala"]')
    await pg.wait_for_timeout(600)
    r.eq([x["id"] for x in r.data()["rooms"]][:2], ["varanda", "sala"], "soltar no alto grava a ordem")
    r.eq((await pg.evaluate(ORDEM))[:2], ["Varanda", "Sala de estar"], "e a lista mostra a ordem nova")
    r.check(await pg.evaluate(OVERFLOW), "sem rolagem para o lado")
    await ctx.close()

    # -- 320 px e o computador: a linha cabe; o lápis e a alça à direita do valor
    for tam in ("estreito", "pc"):
        ctx, pg = await r.page(b, tam, "light")
        await r.open(pg, "#/comodos", ".ilist.rooms")
        r.check(await pg.evaluate(OVERFLOW), f"{tam}: sem rolagem para o lado")
        pos = await pg.evaluate("""() => { const li = document.querySelector('.ilist.rooms > li'), q = (s) => li.querySelector(s).getBoundingClientRect();
          return [q('.val').right, q('[data-act="room-edit"]').left, q('.grip').left, q('[data-act="room-edit"]').top - q('.grip').top, li.getBoundingClientRect().right, q('.grip').right]; }""")
        r.check(pos[0] <= pos[1] + 1 and pos[1] < pos[2] and abs(pos[3]) < 2 and pos[5] <= pos[4] + 1, f"{tam}: o valor, o lápis e a alça, nessa ordem, dentro da linha ({pos})")
        await r.shot(pg, f"lista-{tam}")
        await ctx.close()
    await b.close()


def txt(s):
    return " ".join((s or "").replace("\xa0", " ").split())


if __name__ == "__main__":
    main("e2e_comodos_lista", body)
