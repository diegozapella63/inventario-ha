"""1.217.0 (o combinado dos 8 apps; o dono: "sim para todos"): só quem administra o Home Assistant importa, restaura e apaga tudo.
Quem não administra não vê o Importar, as Versões anteriores, o Começar do zero, o Ver backups nem o Importar backup do Vamos
começar; o Criar backup, sozinho, fica como os outros botões da aba; o aviso dos dados que não abriram diz a quem pedir. Quem
administra, e quando o app não sabe quem é, vê tudo; aí o servidor confere, e a tela mostra a frase dele, sem mudar nada. O Home
Assistant e o app ficam na mesma origem (http://ha.test), como no Ingress. Casa, pessoas e itens inventados."""
import json
import os
import shutil

import e2e_lib
import helpers
from e2e_lib import FakeHA, main

e2e_lib.SIZES.update(c390=(390, 844, True), t1000=(1000, 800, False))
ANA, BETO = {"id": "u-ana", "is_admin": True}, {"id": "u-beto", "is_admin": False}
TODOS = ["p-export", "p-backup", "p-apagados", "p-import", "p-history", "p-where", "p-zero"]
SO = "Só quem administra o Home Assistant "
NAO_ABRIU = "Não consegui abrir os dados guardados. Nada foi apagado. "
RESTAURE, PEDE = "Restaure um backup ou importe um arquivo.", "Quem administra o Home Assistant pode restaurar uma versão."
DADOS = """() => { const v = (e) => !!(e && e.getClientRects().length), t = (e) => e.textContent.replace(/\\s+/g, ' ').trim(), c = document.querySelector('[data-act="backup-create"]'), s = c.closest('section'), e = getComputedStyle(s),
    p = parseFloat(e.paddingLeft) + parseFloat(e.borderLeftWidth), r = c.getBoundingClientRect(), k = s.getBoundingClientRect(), nao = document.querySelector('#p-nao-abriu');
  return { cartoes: [...document.querySelectorAll('#mp > section')].filter(v).map((x) => x.id), bk: [...s.querySelectorAll('.sec-acao .btn')].map(t), texto: document.querySelector('#mp').innerText,
    largura: Math.round(r.width), dentro: Math.round(k.width - 2 * p), direita: Math.round(k.right - p - r.right), aviso: nao ? [...nao.querySelectorAll('p')].map(t) : [], sobra: document.documentElement.scrollWidth - innerWidth }; }"""
AGORA = """() => { const t = (e) => e.textContent.replace(/\\s+/g, ' ').trim(), c = document.querySelector('#home-dados'), w = document.querySelector('.welcome');
  const f = c && c.getBoundingClientRect(), u = c && [...c.children].at(-1).getBoundingClientRect();
  return { texto: c ? t(c.querySelector('.lead')) : '', botoes: c ? [...c.querySelectorAll('.btn')].map(t) : [], embaixo: c ? Math.round(f.bottom - u.bottom) : 0,
    convite: w ? t(w.querySelector('.welcome-text > p')) : '', comecar: w ? [...w.querySelectorAll('.comeco-acts .btn')].map(t) : [], sobra: document.documentElement.scrollWidth - innerWidth }; }"""


async def na_casa(r, b, tam, tema, usuario, quem, hash_="#/", espera="#view section"):
    """O InventarIA dentro do Home Assistant: usuario é o hass.user da página em volta; quem, a pessoa que o Ingress diz ao servidor."""
    ctx, pg = await r.page(b, tam, tema)
    volta = f"""<!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"></head><body style="margin:0"><home-assistant></home-assistant><iframe src="/app/{hash_}" style="position:fixed;inset:0;width:100%;height:100%;border:0"></iframe>
<script>document.querySelector("home-assistant").hass = {{ themes: {{ darkMode: {json.dumps(tema == "dark")} }}, user: {json.dumps(usuario)} }};</script></body></html>"""

    async def servir(route):
        url = route.request.url
        if url.rstrip("/") == "http://ha.test":
            await route.fulfill(body=volta, content_type="text/html")
        elif url.startswith("http://ha.test/app/"):
            res = await route.fetch(url=r.base.rstrip("/") + "/" + url[len("http://ha.test/app/"):], headers={**route.request.headers, "x-remote-user-id": quem})
            await route.fulfill(response=res)
        else:
            await route.fulfill(status=404, body="")

    await ctx.route("http://ha.test/**", servir)
    await pg.goto("http://ha.test/")
    fr = pg.frames[1]
    await fr.wait_for_selector(espera, timeout=15000)
    await pg.wait_for_timeout(250)
    return ctx, pg, fr


async def fecha(ctx):
    await ctx.unroute_all(behavior="ignoreErrors")  # um pedido que ainda estava no ar não derruba o teste
    await ctx.close()


async def os_cartoes(r, b):
    for tam, tema in (("estreito", "light"), ("c390", "dark"), ("t1000", "dark"), ("pc", "light")):
        for usuario, dono in ((BETO, False), (ANA, True), (None, True)):
            if usuario is None and tam != "c390":
                continue
            quem = f"[{tam}] " + ("quem administra" if usuario and dono else "sem saber quem é" if dono else "quem não administra")
            ctx, pg, fr = await na_casa(r, b, tam, tema, usuario, (usuario or ANA)["id"], "#/config/dados", '[data-act="backup-create"]')
            d = await fr.evaluate(DADOS)
            r.eq(d["cartoes"], TODOS if dono else ["p-export", "p-backup", "p-apagados", "p-where"], f"{quem}: os cartões")
            r.eq([d["bk"], max(d["sobra"], 0)], [["Criar backup", "Ver backups"] if dono else ["Criar backup"], 0], f"{quem}: os botões do Backup")
            if not dono:
                r.eq([t for t in ("Importar", "Versões anteriores", "Ver versões", "Começar do zero", "Apagar tudo", "Ver backups") if t in d["texto"]], [], f"{quem}: nada na aba fala do que a pessoa não vê")
                r.eq([d["largura"], d["direita"]], [min(280, d["dentro"]) if tam in ("t1000", "pc") else d["dentro"], 0], f"{quem}: o Criar backup sozinho, como os outros botões")
                await r.shot(pg, f"dados-{tam}")
            await fecha(ctx)


async def o_servidor_recusa(r, b):
    """Sem saber quem é, os botões aparecem; o servidor diz não, e a tela mostra a frase dele, sem mudar nada."""
    nova = {"rooms": [{"id": "r", "name": "Só um"}], "items": [{"id": "i", "room": "r", "name": "Item de exemplo"}]}
    arq = {"name": "casa.json", "mimeType": "application/json", "buffer": json.dumps(nova).encode()}
    ctx, pg, fr = await na_casa(r, b, "c390", "light", None, "u-beto", "#/config/dados", '[data-act="backup-create"]')

    async def frase():
        await fr.wait_for_selector("#toasts .err .tmsg")
        txt = await fr.inner_text("#toasts .err .tmsg")
        await fr.evaluate("document.querySelectorAll('#toasts > *').forEach((x) => x.remove())")
        return txt

    await fr.set_input_files("#pick-import", arq)
    r.eq(await frase(), SO + "importa dados.", "o Importar: a frase do servidor")
    await fr.wait_for_selector("dialog[open]", state="detached")
    await fr.click('[data-act="erase-all"]')
    await fr.click('dialog[aria-label="Apagar tudo?"] [data-r="1"]')
    r.eq(await frase(), SO + "apaga tudo.", "o Apagar tudo")
    for act, lista, titulo in (("versions", "[data-ver='0']", "Restaurar esta versão?"), ("backups", "[data-bk='0']", "Restaurar este backup?")):
        await fr.click(f'#mp [data-act="{act}"]')
        await fr.click(lista)
        await fr.click(f'dialog[aria-label="{titulo}"] [data-r="1"]')
        r.eq(await frase(), SO + "restaura uma cópia.", titulo)
        await fr.click("dialog[open] [data-x]")
        await fr.wait_for_selector("dialog[open]", state="detached")
    r.eq((len(r.data()["items"]), len(r.data()["rooms"])), (39, 6), "e a casa continua a mesma")
    await fecha(ctx)
    ctx, pg, fr = await na_casa(r, b, "c390", "light", ANA, "u-ana", "#/config/dados", '[data-act="backup-create"]')
    await fr.set_input_files("#pick-import", arq)
    await fr.click('dialog[aria-label="Trocar o inventário atual?"] [data-r="1"]')
    await fr.wait_for_selector("#toasts .toast:has-text('Inventário importado')")
    r.eq((len(r.data()["items"]), len(r.data()["rooms"])), (1, 1), "quem administra importa")
    await fecha(ctx)


async def o_agora(r, b, ha):
    r.app.stop()
    r.start(seed=False, search=False, ha=ha)  # a casa nova: o Vamos começar
    for usuario in (BETO, ANA):
        dono = usuario["is_admin"]
        for tam in ("estreito", "pc"):
            ctx, pg, fr = await na_casa(r, b, tam, "light", usuario, usuario["id"], "#/", ".welcome")
            v = await fr.evaluate(AGORA)
            r.eq([v["convite"], v["comecar"], max(v["sobra"], 0)], ["Crie o primeiro cômodo." + (" Se você já tem um backup, importe." if dono else ""), ["Criar o primeiro cômodo"] + (["Importar backup"] if dono else []), 0],
                 f"[{tam}] Vamos começar, administra {dono}")
            await r.shot(pg, f"comecar-{tam}-{usuario['id']}")
            await fecha(ctx)
    # o arquivo dos dados estragado: com uma versão boa, o app volta a ela
    r.app.stop()
    r.start(search=False, ha=ha)
    r.api("POST", "api/items", {"room": "sala", "name": "Luminária de mesa"})
    raiz = r.app.root
    for com_versao in (True, False):
        r.app.stop(clean=False)
        if not com_versao:
            shutil.rmtree(os.path.join(raiz, "data", "history"))
        helpers.write_file(os.path.join(raiz, "data", "inventario.json"), '{"rooms": [{"id": "sala", "name": "Sala de es')
        r.start(search=False, ha=ha, root=raiz)
        for usuario in (BETO, ANA):
            dono = usuario["is_admin"]
            for tam, tema in (("c390", "dark"), ("pc", "light")):
                ctx, pg, fr = await na_casa(r, b, tam, tema, usuario, usuario["id"], "#/", "#home-dados")
                v = await fr.evaluate(AGORA)
                if com_versao:
                    r.check("Voltei à versão de" in v["texto"], f"[{tam}] voltou a uma versão ({v['texto']})")
                    r.eq(v["botoes"], (["Ver versões"] if dono else []) + ["Entendi"], f"[{tam}] voltou a uma versão, administra {dono}: os botões")
                else:
                    r.eq([v["texto"], v["botoes"]], [NAO_ABRIU + (RESTAURE if dono else PEDE), ["Ver backups"] if dono else []], f"[{tam}] não abriram, administra {dono}")
                r.check(14 <= v["embaixo"] <= 34 and v["sobra"] <= 0, f"[{tam}] o cartão com o respiro de baixo ({v['embaixo']} px)")
                await r.shot(pg, f"{'voltou' if com_versao else 'nao-abriu'}-{tam}-{usuario['id']}")
                await fecha(ctx)
    for usuario in (BETO, ANA):
        ctx, pg, fr = await na_casa(r, b, "c390", "dark", usuario, usuario["id"], "#/config/dados", '[data-act="backup-create"]')
        d = await fr.evaluate(DADOS)
        r.eq([d["aviso"], d["cartoes"]], [[NAO_ABRIU + (RESTAURE if usuario["is_admin"] else PEDE), "Até lá, o Exportar e o Criar backup ficam desligados, para não guardar uma cópia vazia."],
                                          ["p-nao-abriu"] + (TODOS if usuario["is_admin"] else ["p-export", "p-backup", "p-apagados", "p-where"])], f"a aba Dados sem abrir, administra {usuario['is_admin']}")
        await fr.click(".tab-add")
        await fr.wait_for_selector("#toasts .err .tmsg")
        r.eq(await fr.inner_text("#toasts .err .tmsg"), NAO_ABRIU + (RESTAURE if usuario["is_admin"] else PEDE), "e o Adicionar diz a mesma frase")
        await fecha(ctx)


async def body(r, p):
    ha = FakeHA()
    r.start(search=False, ha=ha)
    r.api("POST", "api/items", {"room": "sala", "name": "Luminária"})  # a primeira mudança guarda a versão de antes
    r.api("POST", "api/backups", {})
    b = await r.browser(p)
    await os_cartoes(r, b)
    await o_servidor_recusa(r, b)
    await o_agora(r, b, ha)
    await b.close()
    ha.stop()


main("quem_administra", body)
