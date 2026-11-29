"""Organizar cômodos: a alça de cada cômodo (1.132.0, arrastar e soltar no lugar das setas), soltar grava a ordem, as setas
do teclado na alça andam uma posição (as seguidas entram na fila) e o foco fica na alça, Concluir, e a mesma ordem no Início,
na barra lateral, no relatório, na busca, no cadastro e em outro aparelho."""
from e2e_lib import main

ROWS = "[...document.querySelectorAll('.ilist.rooms [data-room-row]')].map(e => e.dataset.roomRow)"
GRIP = '.ilist.rooms li[data-id="{}"] .grip'
LINHA = '.ilist.rooms li[data-id="{}"]'
NAMES = {"sala": "Sala de estar", "cozinha": "Cozinha", "quarto": "Quarto", "escritorio": "Escritório", "lavanderia": "Lavanderia", "varanda": "Varanda"}


def order(r):
    return [x["id"] for x in sorted(r.data()["rooms"], key=lambda x: x.get("order", 0))]


async def wait_order(r, pg, want, timeout=6000):
    for _ in range(timeout // 100):
        if order(r) == want and await pg.evaluate(ROWS) == want:
            return True
        await pg.wait_for_timeout(100)
    return False


async def body(r, p):
    r.start(search=False)
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "dark", accent="laranja")
    await r.open(pg, "#/comodos", ".ilist.rooms")
    r.eq(await pg.locator(".ilist.rooms a.croom").count(), 6, "fora do Organizar, cada cômodo é um link")
    await pg.click('[data-act="rooms-organize"]')
    await pg.wait_for_selector(".rooms-hint")
    r.check((await pg.text_content('[data-act="rooms-organize"]')).strip() == "Concluir" and await pg.locator(".ilist.rooms a.croom").count() == 0,
            "Organizar: o botão vira Concluir e as linhas deixam de ser links")
    r.eq((await pg.text_content(".rooms-hint")).strip(), "A ordem vale também para o relatório.", "explica onde a ordem vale")
    r.eq(await pg.locator(".ilist.rooms .grip").count(), 6, "cada cômodo com a alça")
    r.eq(await pg.locator('[data-act="room-up"], [data-act="room-down"]').count(), 0, "sem as setas de subir e descer")
    r.eq(await pg.get_attribute(GRIP.format("quarto"), "aria-label"), "Arrastar Quarto", "a alça diz com qual cômodo")
    await r.shot(pg, "organizar")

    # -- arrastar e soltar
    await r.arrastar(pg, GRIP.format("sala"), LINHA.format("cozinha"), acima=False)
    want = ["cozinha", "sala", "quarto", "escritorio", "lavanderia", "varanda"]
    r.check(await wait_order(r, pg, want), "soltar a Sala depois da Cozinha grava a ordem nova")
    # pelo teclado: a seta na alça anda uma posição e o foco fica na alça
    await pg.focus(GRIP.format("varanda"))
    await pg.keyboard.press("ArrowUp")
    want = ["cozinha", "sala", "quarto", "escritorio", "varanda", "lavanderia"]
    r.check(await wait_order(r, pg, want), "a seta para cima na alça sobe a Varanda")
    r.eq(await pg.evaluate("[document.activeElement.classList.contains('grip'), document.activeElement.closest('li').dataset.id]"), [True, "varanda"],
         "o foco continua na alça da Varanda, para andar de novo")
    # as seguidas entram na fila
    await pg.evaluate(f"""(() => {{ const g = document.querySelector('{GRIP.format("sala")}');
      for (let i = 0; i < 3; i++) g.dispatchEvent(new KeyboardEvent('keydown', {{key: 'ArrowDown', bubbles: true}})); }})()""")
    want = ["cozinha", "quarto", "escritorio", "varanda", "sala", "lavanderia"]
    r.check(await wait_order(r, pg, want), f"três setas seguidas descem três posições ({order(r)})")
    # o lápis abre o cômodo para editar
    await pg.click('[data-act="room-edit"][data-room="quarto"]')
    await pg.wait_for_selector("#re-name")
    r.eq(await pg.input_value("#re-name"), "Quarto", "o lápis abre Editar cômodo")
    await pg.click('[data-re="cancel"]')
    await pg.wait_for_selector("#re-name", state="detached")
    await pg.click('[data-act="rooms-organize"]')
    await pg.wait_for_selector(".rooms-hint", state="detached")
    names = await pg.evaluate("[...document.querySelectorAll('.ilist.rooms .croom .nm')].map(e => e.textContent)")
    r.eq(names, [NAMES[k] for k in want], "Concluir: a lista volta a ser de links, na ordem nova")
    # sair e voltar: não fica no Organizar
    await pg.click('[data-act="rooms-organize"]')
    await pg.click('.tabbar [data-tab="home"]')
    await pg.wait_for_selector(".tag")
    home = await pg.evaluate("[...document.querySelector('.sec .rows').querySelectorAll('.rrow .rn')].map(e => e.firstChild.textContent.trim())")
    r.eq(home, [NAMES[k] for k in want], "Início: os cômodos na ordem nova")
    await pg.click('.tabbar [data-tab="rooms"]')
    await pg.wait_for_selector(".ilist.rooms")
    r.eq(await pg.locator(".rooms-hint").count(), 0, "sair de Cômodos no meio do Organizar e voltar: lista normal")

    # -- vale para o relatório, a busca e o cadastro
    await r.open(pg, "#/relatorio", ".report")
    rep = await pg.evaluate("[...document.querySelectorAll('.rep-room h2')].map(h => h.lastChild.textContent)")
    r.check(rep == [NAMES[k] for k in want], f"relatório: as seções na ordem nova ({rep[:2]})")
    await r.open(pg, "#/buscar", ".sbar")
    opts = await pg.evaluate("[...document.querySelectorAll('[data-input=search-room] option')].map(o => o.value).slice(1)")
    r.eq(opts, want, "Buscar: os cômodos do filtro na ordem nova")
    await pg.click(".tabbar .plus")
    await pg.click('[data-go="item"]')
    await pg.wait_for_selector("#f-room")
    r.eq(await pg.evaluate("[...document.querySelectorAll('#f-room option')].map(o => o.value)"), want + ["@bens"], "cadastro: os cômodos na ordem nova (e Bens no fim)")
    await pg.click('[data-ed="cancel"]')
    await pg.wait_for_selector("#f-room", state="detached")

    # -- outro aparelho (outro navegador, sem nada guardado) vê a mesma ordem
    ctx2, pc = await r.page(b, "pc", "light", accent="azul", user="Ana")
    await r.open(pc, "#/", ".tag")
    side = await pc.evaluate("[...document.querySelectorAll('.side .side-room .rn')].map(e => e.textContent.trim())")
    r.eq(side[:6], [NAMES[k] for k in want], "outro aparelho, no computador: a barra lateral na ordem nova")
    r.eq(await pc.evaluate("document.querySelector('.side .side-room .mt').textContent"), "COZ", "com o código de cada cômodo")
    # e quando o outro aparelho muda a ordem, este atualiza ao voltar para o app
    await r.open(pg, "#/comodos", ".ilist.rooms")
    await r.open(pc, "#/comodos", ".ilist.rooms")
    await pc.click('[data-act="rooms-organize"]')
    await r.arrastar(pc, GRIP.format("sala"), LINHA.format("varanda"))
    want = ["cozinha", "quarto", "escritorio", "sala", "varanda", "lavanderia"]
    r.check(await wait_order(r, pc, want), "no computador, a Sala arrastada para antes da Varanda")
    await pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    await pg.wait_for_function(f"[...document.querySelectorAll('.ilist.rooms [data-room-row]')].map(e => e.dataset.roomRow).join() === '{','.join(want)}'", timeout=5000)
    r.check(True, "o celular, ao voltar para o app, mostra a ordem que o computador gravou")
    await r.shot(pg, "outro-aparelho")
    await ctx2.close()
    await ctx.close()
    await b.close()


main("organizar", body)
