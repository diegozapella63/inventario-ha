"""1.187.0: Gráficos › Ordem dos cartões, a do ResolvIA 2.165.3 e do GerencIA 1.172.0 (o dono: «falei para você fazer a ordem dos
cards igual do resolvia que fica direto na aba lá embaixo num botão ordem dos cards»; «Tem que ficar na aba no botão lá debaixo»;
«No resolvia também opção de inativar um card»; «E em todos os apps onde fizemos a ordem dos cards também deve ter o botão voltar
ao original, o mesmo do resolvia»): o botão no fim da tela Gráficos (nada em Configurações), a janela com o ícone, o nome, a
alça e a chave Mostrar de cada cartão, arrastar (o mouse, como o dedo; e as setas na alça) e abrir de novo com a mesma ordem,
desligar um cartão (sai dos Gráficos e fica apagado na janela), o Voltar à ordem de sempre (desativado na ordem de sempre; volta
só a ordem), os cartões em mosaico entre os da largura toda, todos escondidos, o erro ao gravar e o espelho do graficos.py.
Prints da janela em 390 e 1280 px (com E2E_PRINTS, também nessa pasta). Casa e nomes inventados (Ana, Beto)."""
import os
import shutil
import sys
import time
from datetime import date, timedelta

from e2e_lib import INV_FAKE, OVERFLOW, main
import helpers

sys.path.insert(0, helpers.APP)
import graficos as G  # noqa: E402

IDS = list(G.GRAF_CARTOES)
NOMES = {"kpis": "Resumo", "acaba": "O que acaba e quando", "garantias": "Garantias vencendo", "valiosos": "Valiosos sem foto",
         "gostos": "Amados × odiados", "deprec": "Depreciação dos bens", "time": "Patrimônio mês a mês", "valor": "Onde está o valor"}
TELA = "[...document.querySelectorAll('.mscreen.charts section.panel')].map(s => s.id.slice(2))"
LINHAS = "[...document.querySelectorAll('dialog[open] .ord-linha')].map(l => l.dataset.id)"
# a tela por blocos: um mosaico (a lista dos cartões dele) ou um cartão na largura toda
BLOCOS = """[...document.querySelectorAll('.mscreen.charts > *')].map(e => e.classList.contains('chart-pair') ? [...e.children].map(c => c.id.slice(2))
  : e.matches('section.panel') ? e.id.slice(2) : e.className)"""
VOLTAR = """(b => [b.disabled, b.textContent.trim(), b.querySelector('use').getAttribute('href'), getComputedStyle(b).opacity, b.classList.contains('btn'),
  b === b.parentElement.lastElementChild, Math.abs(b.getBoundingClientRect().width - document.querySelector('dialog[open] .ord-lista').getBoundingClientRect().width) < 1,
  parseFloat(getComputedStyle(b).borderTopWidth) > 0])(document.querySelector('dialog[open] .ord-voltar'))"""


def mover(ordem, de, para):
    """O moverGrafico do app.js: o cartão solto no lugar do outro."""
    o = list(ordem)
    j = o.index(para)
    o.remove(de)
    o.insert(j, de)
    return o


async def body(r, p):
    r.start(search=False)
    r.api("PUT", "api/settings", {"consumiveis": True, "garantia": True})
    cons = r.api("POST", "api/rooms", {"kind": "consumiveis"})["room"]["id"]
    pil = r.api("POST", "api/items", {"room": cons, "name": "Pilhas da Ana", "cat": "c-limpeza", "dur": 7})["item"]
    r.app.request("POST", f"api/items/{pil['id']}/gosto", {"gosto": "amei"})
    r.api("POST", "api/items", {"room": cons, "name": "Sabão do Beto", "cat": "c-limpeza", "dur": 60})
    tv = next(i for i in r.data()["items"] if i["id"] == "sal-001")
    r.api("PUT", "api/items/sal-001", {"warranty": (date.today() + timedelta(days=40)).isoformat(), "_base": tv["updatedAt"]})
    prints = os.environ.get("E2E_PRINTS")

    def servidor():
        s = r.data()["settings"]
        return s["graficos_ordem"], s["graficos_ocultos"]

    def espera_servidor(quer, label):
        fim = time.time() + 5
        while servidor() != quer and time.time() < fim:
            time.sleep(0.1)
        r.eq(servidor(), quer, label)

    async def janela(pg):
        await pg.click(".mscreen.charts > .ordem-fim")
        await pg.wait_for_selector("dialog[open] .ord-lista li")
        await pg.wait_for_timeout(300)

    async def foto(pg, nome):
        await r.shot(pg, nome)
        if prints:
            os.makedirs(prints, exist_ok=True)
            shutil.copyfile(r.shot_path(nome), os.path.join(prints, f"inventaria-{nome}.png"))

    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "dark")
    await pg.set_viewport_size({"width": 390, "height": 844})
    await r.open(pg, "#/graficos", ".mscreen.charts")
    tela = await pg.evaluate(TELA)
    CARTOES = [x for x in IDS if x in tela]
    r.eq(tela, CARTOES, "de início, a ordem de sempre")
    r.check({"kpis", "acaba", "garantias", "valiosos", "gostos", "valor"} <= set(tela), f"a casa com seis cartões ou mais ({tela})")
    r.eq(await pg.evaluate(BLOCOS), ["dobrar-linha", "kpis", ["acaba", "garantias", "valiosos", "gostos"], *[x for x in CARTOES if x not in ("kpis", "acaba", "garantias", "valiosos", "gostos")], "ordem-fim"],
         "na ordem de sempre, a tela de antes: o Resumo, os quatro em mosaico, os outros na largura toda e, no fim, o botão")
    r.eq(await pg.evaluate("""(b => [b.tagName, b.textContent.trim(), b.querySelector('use').getAttribute('href'), b === b.parentElement.lastElementChild,
      getComputedStyle(b).minHeight])(document.querySelector('.mscreen.charts .ordem-fim'))"""),
         ["BUTTON", "Ordem dos cartões", "#i-sliders-horizontal", True, "50px"], "o botão Ordem dos cartões no fim da própria tela, com o ícone")
    for h in ("#/", "#/config", "#/config/dados", "#/config/aparencia", "#/config/opcoes"):
        await r.open(pg, h, ".tag, .more-tabs")
        r.check("Ordem dos cartões" not in await pg.evaluate("document.querySelector('#view').innerText"), f"nada da Ordem dos cartões em {h}")

    # a janela
    await r.open(pg, "#/graficos", ".mscreen.charts")
    await janela(pg)
    r.eq(await pg.evaluate("(h => [h.textContent.trim(), h.querySelector('.dlg-ic use').getAttribute('href')])(document.querySelector('dialog[open] .dlg-h h2'))"),
         ["Ordem dos cartões", "#i-grip"], "o título com o ícone grip-vertical")
    r.eq((await pg.text_content("dialog[open] .ord-nota")).strip(), "A ordem dos Gráficos e quais cartões aparecem, para todos da casa.", "a frase do ResolvIA")
    r.eq(await pg.evaluate(LINHAS), CARTOES, "uma linha por cartão da tela, na ordem dela")
    linhas = await pg.evaluate("""[...document.querySelectorAll('dialog[open] .ord-linha')].map(l => {
      const g = l.querySelector('.grip'), s = l.querySelector('input[data-mostrar]');
      return [l.querySelector('.ord-nome').textContent, !!l.querySelector('.sec-ic svg'), g.getAttribute('tabindex'), g.getAttribute('aria-label'), g.title,
        g.querySelector('use').getAttribute('href'), s.getAttribute('role'), s.getAttribute('aria-label'), s.checked, l.classList.contains('off')]; })""")
    for c, l in zip(CARTOES, linhas):
        n = NOMES[c]
        r.eq(l, [n, True, "-1", f"Arrastar {n}", "Arrastar para mudar a ordem", "#i-grip", "switch", f"Mostrar {n}", True, False], f"a linha de {n}")
    r.eq(await pg.evaluate(VOLTAR), [True, "Voltar à ordem de sempre", "#i-rotate-ccw", "0.5", True, True, True, True],
         "Voltar à ordem de sempre: no fim, de contorno, na largura toda; na ordem de sempre, desativado e apagado")
    r.check(await pg.evaluate(OVERFLOW), "nada passa da largura")
    await foto(pg, "ordem-390")

    # arrastar para cima: o Onde está o valor no lugar do O que acaba e quando
    await r.arrastar(pg, 'dialog[open] .ord-linha[data-id="valor"] .grip', 'dialog[open] .ord-linha[data-id="acaba"]')
    ordem = mover(IDS, "valor", "acaba")
    vistos = [x for x in ordem if x in CARTOES]
    r.eq(await pg.evaluate(LINHAS), vistos, "arrastar e soltar: a linha vai para o lugar da outra")
    r.eq(await pg.evaluate(TELA), vistos, "a tela atrás já na ordem nova")
    espera_servidor((ordem, []), "a ordem inteira no servidor; os cartões que a tela não tem ficam no lugar deles")
    r.eq((await pg.evaluate(VOLTAR))[0], False, "fora da ordem de sempre, o Voltar à ordem de sempre vale")
    # as setas na alça: o Resumo desce uma linha, e o foco fica na alça dele
    await pg.focus('dialog[open] .ord-linha[data-id="kpis"] .grip')
    await pg.keyboard.press("ArrowDown")
    await pg.wait_for_timeout(200)
    ordem = mover(ordem, "kpis", "valor")
    vistos = [x for x in ordem if x in CARTOES]
    r.eq(await pg.evaluate(LINHAS), vistos, "a seta para baixo na alça desce o cartão uma linha")
    r.eq(await pg.evaluate("document.activeElement.closest('.ord-linha').dataset.id"), "kpis", "o foco continua na alça do cartão que andou")
    espera_servidor((ordem, []), "a ordem do teclado no servidor")
    await pg.keyboard.press("Escape")
    await pg.wait_for_selector("dialog[open]", state="detached")
    # abrir de novo (como em outro aparelho): a mesma ordem
    await r.open(pg, "#/graficos", ".mscreen.charts")
    r.eq(await pg.evaluate(TELA), vistos, "ao abrir de novo, a tela na ordem guardada")
    r.eq(await pg.evaluate(BLOCOS), ["dobrar-linha", "valor", "kpis", ["acaba", "garantias", "valiosos", "gostos"], *[x for x in vistos if x not in ("valor", "kpis", "acaba", "garantias", "valiosos", "gostos")], "ordem-fim"],
         "os da largura toda no lugar deles, os quatro ainda em mosaico")
    await janela(pg)
    r.eq(await pg.evaluate(LINHAS), vistos, "e a janela também")

    # desligar um cartão: sai dos Gráficos e fica apagado na janela
    await pg.click('dialog[open] input[data-mostrar="gostos"]')
    await pg.wait_for_timeout(200)
    r.eq(await pg.locator("#g-gostos").count(), 0, "o Amados × odiados saiu dos Gráficos")
    r.eq(await pg.evaluate(LINHAS), vistos, "e continua na janela, no lugar dele")
    sub = 'dialog[open] .ord-linha[data-id="gostos"]'
    r.eq(await pg.evaluate(f"(l => [l.classList.contains('off'), l.querySelector('input').checked])(document.querySelector('{sub}'))"), [True, False], "a linha desligada")
    cor = "(s => getComputedStyle(document.querySelector(s)).color)"
    apagado = await pg.evaluate("""(() => { const e = document.createElement('b'); e.style.color = 'var(--muted)'; document.querySelector('dialog[open]').append(e);
      const c = getComputedStyle(e).color; e.remove(); return c; })()""")
    r.eq(await pg.evaluate(f"{cor}('{sub} .ord-nome')"), apagado, "o nome apagado")
    r.check(await pg.evaluate(f"{cor}('{sub} .ord-nome')") != await pg.evaluate(f"{cor}('dialog[open] .ord-linha[data-id=\"acaba\"] .ord-nome')"), "diferente dos ligados")
    espera_servidor((ordem, ["gostos"]), "o escondido no servidor")
    r.eq((await pg.evaluate(VOLTAR))[0], False, "esconder não mexe no Voltar à ordem de sempre")
    await foto(pg, "ordem-390-desligado")
    # o Voltar à ordem de sempre volta só a ordem: o escondido continua escondido
    await pg.click("dialog[open] .ord-voltar")
    await pg.wait_for_timeout(200)
    r.eq(await pg.evaluate(LINHAS), CARTOES, "Voltar à ordem de sempre: a janela na ordem de sempre")
    r.eq(await pg.evaluate(TELA), [x for x in CARTOES if x != "gostos"], "a tela também, ainda sem o escondido")
    r.eq(await pg.evaluate(f"document.querySelector('{sub} input').checked"), False, "o escondido continua desligado")
    espera_servidor(([], ["gostos"]), "no servidor, a ordem vazia (a de sempre) e o escondido")
    r.eq((await pg.evaluate(VOLTAR))[0], True, "de novo desativado")
    r.eq(await pg.locator("dialog[open] .ord-lista").count(), 1, "a janela continua aberta")
    await pg.click(f"{sub} input")
    espera_servidor(([], []), "ligado de novo")
    r.eq(await pg.evaluate(TELA), CARTOES, "e o cartão volta para o lugar dele")
    await ctx.close()

    # no computador: a janela no meio; um da largura toda entre os do mosaico os separa em dois
    ctx, pg = await r.page(b, "pc", "light")
    await r.open(pg, "#/graficos", ".mscreen.charts")
    await janela(pg)
    await r.arrastar(pg, 'dialog[open] .ord-linha[data-id="valor"] .grip', 'dialog[open] .ord-linha[data-id="garantias"]')
    ordem = mover(IDS, "valor", "garantias")
    vistos = [x for x in ordem if x in CARTOES]
    r.eq(await pg.evaluate(LINHAS), vistos, "[1280] arrastar com o mouse")
    espera_servidor((ordem, []), "[1280] a ordem no servidor")
    await r.open(pg, "#/graficos", ".mscreen.charts")
    blocos = await pg.evaluate(BLOCOS)
    r.eq(blocos[:5], ["dobrar-linha", "kpis", ["acaba"], "valor", ["garantias", "valiosos", "gostos"]], "[1280] o Onde está o valor entre dois mosaicos")
    await pg.wait_for_timeout(300)
    r.eq(await pg.evaluate("[...document.querySelectorAll('.mscreen.charts .chart-pair')].map(m => m.classList.contains('mos-on'))"), [True, True], "[1280] os dois em mosaico")
    r.check(await pg.evaluate(OVERFLOW), "[1280] nada passa da largura")
    await janela(pg)
    r.eq(await pg.evaluate("(d => { const r = d.getBoundingClientRect(); return Math.abs((r.left + r.right) / 2 - innerWidth / 2) < 2 && r.width <= 461; })(document.querySelector('dialog[open]'))"),
         True, "[1280] a janela estreita, no meio")
    await foto(pg, "ordem-1280")
    await ctx.close()

    # todos escondidos: a frase e o botão para mostrar algum
    r.api("PUT", "api/settings", {"graficos_ordem": [], "graficos_ocultos": IDS})
    ctx, pg = await r.page(b, "cel", "light")
    await r.open(pg, "#/graficos", ".mscreen.charts")
    r.eq(await pg.evaluate(TELA), [], "todos escondidos: nenhum cartão")
    r.eq((await pg.text_content(".mscreen.charts .ordem-vazio")).strip(), "Todos os cartões estão escondidos. Mostre algum em Ordem dos cartões.", "a frase diz o que fazer")
    r.eq(await pg.locator(".mscreen.charts > .ordem-fim").count(), 1, "e o botão continua no fim")
    await ctx.close()
    r.api("PUT", "api/settings", {"graficos_ocultos": []})

    # o espelho do graficos.py e o erro ao gravar (a API trocada por dentro)
    ctx, pg = await r.page(b, "cel", "dark", sem_csp=True)
    await r.por_dentro(pg, "#/graficos", ".mscreen.charts")
    r.check(await pg.evaluate(INV_FAKE), "a API trocada por dentro")
    r.eq(await pg.evaluate("window.INV_T.GRAF_IDS"), IDS, "os mesmos cartões do graficos.py, na mesma ordem")
    casos = [{}, {"graficos_ordem": ["valor", "x", "valor", "kpis"], "graficos_ocultos": ["acaba", "y"]},
             {"graficos_ordem": "valor", "graficos_ocultos": None}, {"graficos_ordem": IDS[::-1]}]
    for aj in casos:
        r.eq(await pg.evaluate("a => window.INV_T.graficosAMostrar(a)", aj), G.graficos_a_mostrar(aj), f"graficosAMostrar = graficos_a_mostrar ({aj})")
        r.eq(await pg.evaluate("a => window.INV_T.ordemGraficos(a.graficos_ordem)", aj), G.ordem_graficos(aj.get("graficos_ordem")), f"ordemGraficos = ordem_graficos ({aj})")
    todos = IDS + ["novo"]
    r.eq(await pg.evaluate("a => window.INV_T.graficosAMostrar(a[0], a[1])", [casos[1], todos]), G.graficos_a_mostrar(casos[1], todos), "um cartão novo no fim, nos dois")
    r.eq(await pg.evaluate("window.INV_T.moverGrafico(['a', 'b', 'c'], 'a', 'x')"), ["a", "b", "c"], "soltar num que não está: nada muda")
    await pg.evaluate("window.F('PUT', '^api/settings', { __erro: 'Não consegui gravar a ordem. Tente de novo.' })")
    await janela(pg)
    await pg.click('dialog[open] input[data-mostrar="acaba"]')
    await pg.wait_for_function("document.querySelector('dialog[open] input[data-mostrar=\"acaba\"]').checked")
    r.eq(await pg.evaluate("window.ultimo()"), "Não consegui gravar a ordem. Tente de novo.", "o erro ao gravar aparece")
    r.check(await pg.locator("#g-acaba").count() == 1 and servidor() == ([], []), "e tudo volta como estava")
    await ctx.close()
    await b.close()


if __name__ == "__main__":
    main("e2e_ordem_cartoes", body)
