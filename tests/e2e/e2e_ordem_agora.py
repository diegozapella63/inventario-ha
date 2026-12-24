"""1.193.0: Agora › Ordem dos cartões (o dono: «no agora do inventaria e gerencia, colocar ordem dos cards, igual tem no
cronologia, resolvia»): o botão no fim do Agora, a mesma janela dos Gráficos com a frase do Agora, arrastar, desligar um
cartão (sai do Agora e fica apagado na janela), o Voltar à ordem de sempre (volta só a ordem) e a ordem dos Gráficos sem
mudar. O alto (o Procurar e o Resumo) fica em cima. Casa e nomes inventados (Ana, Beto)."""
import sys
import time

from e2e_lib import OVERFLOW, main
import helpers

sys.path.insert(0, helpers.APP)
import graficos as G  # noqa: E402

IDS = list(G.AGORA_CARTOES)
TELA = "[...document.querySelectorAll('#view section.sec[id^=\"home-\"]:not(#home-resumo)')].map(s => s.id.slice(5))"
LINHAS = "[...document.querySelectorAll('dialog[open] .ord-linha')].map(l => l.dataset.id)"


def mover(ordem, de, para):
    o = list(ordem)
    j = o.index(para)
    o.remove(de)
    o.insert(j, de)
    return o


async def body(r, p):
    r.start(search=False)
    r.api("PUT", "api/settings", {"consumiveis": True})
    cons = r.api("POST", "api/rooms", {"kind": "consumiveis"})["room"]["id"]
    r.api("POST", "api/items", {"room": cons, "name": "Pilhas da Ana", "cat": "c-limpeza", "dur": 3})  # acaba nos próximos 5 dias (1.215.0)

    def servidor():
        s = r.data()["settings"]
        return s.get("agora_ordem", []), s.get("agora_ocultos", [])

    def espera_servidor(quer, label):
        fim = time.time() + 5
        while servidor() != quer and time.time() < fim:
            time.sleep(0.1)
        r.eq(servidor(), quer, label)

    async def janela(pg):
        await pg.click("#view > .ordem-fim")
        await pg.wait_for_selector("dialog[open] .ord-lista li")
        await pg.wait_for_timeout(300)

    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "light")
    await pg.set_viewport_size({"width": 390, "height": 844})
    await r.open(pg, "#/", ".tag")
    tela = await pg.evaluate(TELA)
    CARTOES = [x for x in IDS if x in tela]
    r.eq(tela, CARTOES, "de início, a ordem de sempre")
    r.check({"comodos", "cons", "recentes"} <= set(tela), f"a casa com três cartões ou mais ({tela})")
    r.eq(await pg.evaluate("""(b => [b.tagName, b.textContent.trim(), b.querySelector('use').getAttribute('href'), b === b.parentElement.lastElementChild])(document.querySelector('#view > .ordem-fim'))"""),
         ["BUTTON", "Ordem dos cartões", "#i-sliders-horizontal", True], "o botão Ordem dos cartões no fim do Agora, com o ícone")
    r.check(await pg.evaluate("!!document.querySelector('.hero #home-resumo')"), "o Resumo fica no alto, fora da ordem")

    await janela(pg)
    r.eq((await pg.text_content("dialog[open] .ord-nota")).strip(), "A ordem do Agora e quais cartões aparecem, para todos da casa.", "a frase do Agora")
    r.eq(await pg.evaluate(LINHAS), CARTOES, "uma linha por cartão do Agora, na ordem dele")
    r.eq(await pg.evaluate("document.querySelector('dialog[open] .ord-voltar').disabled"), True, "na ordem de sempre, o Voltar desativado")
    r.check(await pg.evaluate(OVERFLOW), "nada passa da largura")

    # arrastar: os Últimos cadastros no lugar dos Cômodos
    await r.arrastar(pg, 'dialog[open] .ord-linha[data-id="recentes"] .grip', 'dialog[open] .ord-linha[data-id="comodos"]')
    ordem = mover(IDS, "recentes", "comodos")
    vistos = [x for x in ordem if x in CARTOES]
    r.eq(await pg.evaluate(LINHAS), vistos, "arrastar e soltar: a linha vai para o lugar da outra")
    r.eq(await pg.evaluate(TELA), vistos, "o Agora atrás já na ordem nova")
    espera_servidor((ordem, []), "a ordem do Agora no servidor")
    # desligar os Consumíveis: sai do Agora e fica apagado na janela
    await pg.click('dialog[open] input[data-mostrar="cons"]')
    await pg.wait_for_function("document.querySelector('dialog[open] .ord-linha[data-id=\"cons\"]').classList.contains('off')")
    r.eq(await pg.evaluate(TELA), [x for x in vistos if x != "cons"], "o desligado sai do Agora")
    espera_servidor((ordem, ["cons"]), "o escondido no servidor")
    # Voltar à ordem de sempre: só a ordem
    await pg.click("dialog[open] .ord-voltar")
    await pg.wait_for_function("document.querySelector('dialog[open] .ord-voltar').disabled")
    espera_servidor(([], ["cons"]), "volta só a ordem; o escondido continua")
    r.eq(await pg.evaluate(TELA), [x for x in CARTOES if x != "cons"], "o Agora na ordem de sempre, sem o escondido")
    s = r.data()["settings"]
    r.eq((s.get("graficos_ordem", []), s.get("graficos_ocultos", [])), ([], []), "a ordem dos Gráficos não muda")
    await pg.keyboard.press("Escape")
    await pg.wait_for_selector("dialog[open]", state="detached")
    r.api("PUT", "api/settings", {"agora_ocultos": ["x", "comodos", "comodos"], "agora_ordem": list(IDS)})
    espera_servidor(([], ["comodos"]), "o servidor guarda só os cartões que existem; a ordem de sempre fica vazia")
    await b.close()


if __name__ == "__main__":
    main("e2e_ordem_agora", body)
