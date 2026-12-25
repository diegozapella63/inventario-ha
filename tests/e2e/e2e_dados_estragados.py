"""1.216.0: o arquivo dos dados estragado, na tela. Com uma versão boa, o app volta sozinho a ela e o Agora avisa no alto, até alguém
da casa tocar em Entendi (vale para todos os aparelhos). Sem nenhuma, nada é gravado por cima: as telas dos dados mostram só o
cartão, com o Ver backups; o Exportar e o Criar backup ficam desligados, com o porquê em cima; o Adicionar diz a frase em vez de
abrir; importar resolve. A 390, 320, 1000 e 1280 px, no claro e no escuro. Itens e valores inventados."""
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import helpers  # noqa: E402

from e2e_lib import OVERFLOW, SIZES, main  # noqa: E402

SIZES.update(c390=(390, 844, True), t1000=(1000, 800, False))
JEITOS = (("c390", "dark"), ("estreito", "light"), ("t1000", "dark"), ("pc", "light"))
FRASE = "Não consegui abrir os dados guardados. Nada foi apagado. Restaure um backup ou importe um arquivo."
# o cartão do aviso: onde está, o que diz, os botões (nome, x, largura, altura) e o que passa da borda dele
CARTAO = """(s) => { const c = document.querySelector(s); if (!c) return null; const f = c.getBoundingClientRect(), t = (e) => e.textContent.replace(/\\s+/g, ' ').trim();
  return { primeiro: c === document.querySelector('#view section, #view .hero, #mp > *'), titulo: t(c.querySelector('h2')), textos: [...c.querySelectorAll('p')].map(t),
    botoes: [...c.querySelectorAll('.btn')].map((b) => { const r = b.getBoundingClientRect(); return [t(b), Math.round(r.x - f.x), Math.round(r.width), Math.round(r.height)]; }), largura: Math.round(f.width),
    fora: [...c.querySelectorAll('button, p, h2')].filter((e) => { const r = e.getBoundingClientRect(); return r.right > f.right + 1 || e.scrollWidth > e.clientWidth + 1; }).map(t) }; }"""


async def body(r, p):
    b = await r.browser(p)

    def estraga(raiz):
        helpers.write_file(os.path.join(raiz, "data", "inventario.json"), '{"rooms": [{"id": "sala", "name": "Sala de es')

    async def botoes_do(cartao, tam, nomes):
        r.eq([x[0] for x in cartao["botoes"]], nomes, f"{tam}: os botões do aviso")
        r.check(not cartao["fora"], f"{tam}: nada cortado no aviso ({cartao['fora']})")
        larg = {x[2] for x in cartao["botoes"]}
        r.check(len(larg) == 1 and all(x[3] == 50 for x in cartao["botoes"]), f"{tam}: os botões do mesmo tamanho ({cartao['botoes']})")
        if tam in ("c390", "estreito"):  # no celular, na largura do cartão
            x0, xn = cartao["botoes"][0], cartao["botoes"][-1]
            r.check(abs(x0[1] - (cartao["largura"] - xn[1] - xn[2])) <= 1 and x0[1] <= 20, f"{tam}: de uma borda à outra ({cartao['botoes']}, {cartao['largura']})")

    # 1. há uma versão boa: o app volta a ela e avisa
    r.start(search=False)
    r.api("POST", "api/items", {"room": "sala", "name": "Luminária de mesa"})  # a primeira mudança guarda a versão de antes
    raiz = r.app.root
    r.app.stop(clean=False)
    estraga(raiz)
    r.start(search=False, root=raiz)
    versao = r.api("GET", "api/history")["history"][0]["date"]
    dia = f"{versao[8:10]}/{versao[5:7]}/{versao[:4]}, {versao[11:16]}"
    for tam, tema in JEITOS:
        ctx, pg = await r.page(b, tam, tema)
        await r.open(pg)
        c = await pg.evaluate(CARTAO, "#home-dados")
        r.eq((c["primeiro"], c["titulo"], c["textos"]), (True, "Os dados não abriram", [f"O arquivo dos dados estragou. Voltei à versão de {dia}. O que mudou depois dela se perdeu."]), f"{tam}: o aviso no alto do Agora")
        await botoes_do(c, tam, ["Ver versões", "Entendi"])
        r.check(await pg.evaluate(OVERFLOW), f"{tam}: sem rolagem para o lado")
        r.eq(await pg.locator("#home-comodos .rrow").count(), 6, f"{tam}: a casa da versão continua embaixo")
        await r.shot(pg, f"voltou-{tam}-{tema}")
        await pg.click('#home-dados [data-act="versions"]')
        await pg.wait_for_selector('dialog [data-slot="versions"] li')
        r.check("38 itens" in await pg.inner_text('dialog [data-slot="versions"] li >> nth=0'), f"{tam}: o Ver versões abre a lista")
        await ctx.close()
    # o Entendi de um aparelho tira o aviso dos outros
    (ctx, pg), (ctx2, outro) = await r.page(b, "c390"), await r.page(b, "pc")
    await r.open(pg)
    await r.open(outro)
    await pg.click('[data-act="dados-entendi"]')
    await pg.wait_for_selector("#home-dados", state="detached")
    r.eq(r.data()["voltou"], "", "o Entendi fica gravado para a casa")
    await outro.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    await outro.wait_for_selector("#home-dados", state="detached", timeout=10000)
    r.check(await outro.locator("#home-comodos").count() == 1, "no outro aparelho o aviso saiu e o Agora continua")
    await ctx.close()
    await ctx2.close()

    # 2. nenhuma versão boa: nada é gravado por cima
    r.app.stop(clean=False)
    shutil.rmtree(os.path.join(raiz, "data", "history"))
    estraga(raiz)
    ruim = open_bytes(os.path.join(raiz, "data", "inventario.json"))
    r.start(search=False, root=raiz)
    r.api("PUT", "api/settings", {"consumiveis": True, "bens": True})
    for tam, tema in JEITOS:
        ctx, pg = await r.page(b, tam, tema)
        await r.open(pg, "#/", "#home-dados")
        c = await pg.evaluate(CARTAO, "#home-dados")
        r.eq((c["titulo"], c["textos"]), ("Os dados não abriram", [FRASE]), f"{tam}: o aviso, sem prometer o que não há")
        await botoes_do(c, tam, ["Ver backups"])
        r.eq(await pg.evaluate("[document.querySelectorAll('#view > *').length, document.querySelectorAll('.side-badge, #tabbar .badge').length]"), [1, 0], f"{tam}: só o aviso, sem o convite de casa nova nem o número")
        await r.shot(pg, f"nao-abriu-{tam}-{tema}")
        # o Adicionar diz por que não abre
        await pg.click(".tab-add" if tam in ("c390", "estreito") else '.top-actions [data-act="add-menu"]')
        await pg.wait_for_selector("#toasts .err")
        r.eq((await pg.inner_text("#toasts .err .tmsg"), await pg.locator("dialog[open]").count()), (FRASE, 0), f"{tam}: o Adicionar diz a frase e não abre a janela")
        # a aba Dados: o porquê em cima, e o que guardaria a casa vazia desligado
        await r.open(pg, "#/config/dados", '[data-act="backup-create"]')
        c = await pg.evaluate(CARTAO, "#p-nao-abriu")
        r.eq((c["primeiro"], c["titulo"], c["textos"]), (True, "Os dados não abriram", [FRASE, "Até lá, o Exportar e o Criar backup ficam desligados, para não guardar uma cópia vazia."]), f"{tam}: o aviso no alto da aba Dados")
        r.check(not c["fora"] and await pg.evaluate(OVERFLOW), f"{tam}: a aba Dados inteira na tela ({c['fora']})")
        r.eq(await pg.evaluate("""[...document.querySelectorAll('#mp [data-act]')].filter((e) => e.matches('.btn')).map((e) => [e.dataset.act, e.disabled])"""),
             [["export", True], ["export", True], ["export", True], ["backup-create", True], ["backups", False], ["apagados", False], ["import-file", False], ["versions", False], ["erase-all", False]], f"{tam}: o que fica desligado")
        # 1.224.0: o Ver apagados diz a frase (o que volta não teria onde entrar)
        await pg.wait_for_selector("#toasts .err", state="detached")
        await pg.click('[data-act="apagados"]')
        await pg.wait_for_selector("#toasts .err")
        r.eq((await pg.inner_text("#toasts .err .tmsg"), await pg.locator("dialog[open]").count()), (FRASE, 0), f"{tam}: o Ver apagados também")
        await r.shot(pg, f"dados-{tam}-{tema}", full_page=True)
        await pg.click('[data-act="backups"]')
        await pg.wait_for_selector('[data-slot="bks"]:has-text("Nenhum")')
        r.eq(await pg.inner_text('[data-slot="bks"]'), "Nenhum backup. Importe um arquivo em Mais › Configurações › Dados.", f"{tam}: sem backup, o próximo passo é o que existe")
        await ctx.close()
    # as outras telas: só o aviso onde há dados; o Mais, as Configurações e o Sobre como sempre
    ctx, pg = await r.page(b, "pc")
    for h in ("#/buscar", "#/itens", "#/bens", "#/consumiveis", "#/amados", "#/vendas", "#/comodos", "#/c/sala", "#/graficos", "#/relatorio", "#/categorias", "#/pesquisas"):
        await r.open(pg, h, "#home-dados")
        r.eq(await pg.evaluate("document.querySelectorAll('#view > *').length"), 1, f"{h}: só o aviso")
    for h, s in (("#/mais", ".menu-list"), ("#/config", ".more-tabs"), ("#/sobre", ".about")):
        await r.open(pg, h, s)
        r.eq(await pg.locator("#home-dados").count(), 0, f"{h}: abre como sempre")
    await r.open(pg, "#/i/sal-001", "#home-dados")
    r.eq((await pg.locator("#toasts .toast").count(), await pg.evaluate("location.hash")), (0, "#/"), "o link de um item não diz que ele não existe mais")
    # o Conversar e o Falar também não veem uma casa vazia
    st, _, out = r.app.post("api/chat", {"messages": [{"role": "user", "text": "O que tem na sala?"}]})
    r.check(st == 409 and out["error"].startswith("Não consegui abrir os dados guardados"), f"a Conversa não responde por uma casa vazia ({st}, {out})")
    r.eq(open_bytes(os.path.join(raiz, "data", "inventario.json")), ruim, "o arquivo estragado continua como estava")
    # importar resolve, sem perguntar se troca o que não abriu
    await r.open(pg, "#/config/dados", '[data-act="import-file"]')
    await pg.set_input_files("#pick-import", {"name": "casa.json", "mimeType": "application/json", "buffer": json.dumps(helpers.fixture_data()).encode()})
    await pg.wait_for_selector("#p-nao-abriu", state="detached", timeout=20000)
    r.eq(await pg.evaluate("[...document.querySelectorAll('#p-export .btn')].some((e) => e.disabled)"), False, "importado: o Exportar volta")
    r.eq((r.data()["nao_abriu"], len(r.data()["items"])), (False, 38), "e a casa volta inteira")
    r.check(any(re.fullmatch(r"inventario\.json\.corrompido-\d{8}-\d{6}", n) for n in os.listdir(os.path.join(raiz, "data"))), "a cópia do arquivo estragado fica ao lado")
    await b.close()


def open_bytes(p):
    with open(p, "rb") as f:
        return f.read()


main("dados_estragados", body)
