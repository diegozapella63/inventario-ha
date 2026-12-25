"""Backups na pasta share (Mais › Configurações › Dados): Criar backup e Ver backups lado a lado (1.118.0); a lista na janela
Backups (vários, do mais novo ao mais antigo, até 10, com data e tamanho, sem outros arquivos da pasta), restaurar um antigo (pergunta antes, guarda uma cópia do atual), criar um novo; e a pasta
share indisponível (botão desligado, importar continua). 1.223.0: o Criar backup deixa os 10 últimos feitos pelo app; a chave
Criar backup sozinho e a frase de quando há menos de 2 GB livres."""
import copy
import json
import os
import re
import shutil
import tempfile
import time
import zipfile

from e2e_lib import OVERFLOW, TMP, AppServer, helpers, main

# cada linha (1.45.1, como no ResolvIA): a data e a hora; embaixo, o tamanho e o nome (inteiro no title)
ROWS = "[...document.querySelectorAll('dialog[aria-label=\"Backups\"] .bk-lista li')].map(li => [li.querySelector('.ot span').title, li.querySelector('b').textContent, li.querySelector('.ot span').textContent])"
LONG = "inventario-copia-da-casa-antes-da-mudanca-de-apartamento.zip"


def fmt_size(n):
    if n > 1048576:
        return f"{n / 1048576:.1f}".replace(".", ",").replace(",0", "") + " MB"
    return f"{max(1, round(n / 1024))} KB"


async def body(r, p):
    r.start(search=False)
    share = r.app.path("share")
    base = r.api("POST", "api/backups")["backup"]["name"]
    base_path = os.path.join(share, base)
    # um backup antigo com outro inventário (menos itens e um que hoje não existe)
    old = copy.deepcopy(helpers.fixture_data())
    old["items"] = [i for i in old["items"] if i["room"] != "varanda"] + [
        {"id": "sal-090", "room": "sala", "seq": 90, "name": "Item do backup antigo", "value": 250, "cat": "outros", "qty": "1", "photos": []}]
    now = time.time()
    made = []  # (nome, data)
    for k in range(1, 14):
        t = now - k * 86400 - 3600
        name = LONG if k == 2 else f"inventario-{time.strftime('%Y-%m-%d-%H%M', time.localtime(t))}.zip"
        path = os.path.join(share, name)
        if k == 6:  # o antigo, com outro inventário e um enchimento: mais de 1 MB
            with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as z:
                z.writestr("inventario.json", json.dumps(old, ensure_ascii=False))
                z.writestr("extra/enchimento.bin", os.urandom(2_300_000))
            old_name = name
        else:
            shutil.copyfile(base_path, path)
        os.utime(path, (t, t))
        made.append((name, t))
    os.unlink(base_path)
    for junk in ("anotacoes.txt", ".inventario-x.zip.tmp", "copia.ZIP.bak"):
        helpers.write_file(os.path.join(share, junk), "não é backup")
    sizes = {n: os.path.getsize(os.path.join(share, n)) for n, _ in made}

    b = await r.browser(p)
    ctx, pg = await r.page(b, "pc", "light", accent="grafite")
    await r.open(pg, "#/config/dados", ".more-tabs")
    await pg.wait_for_selector('[data-act="backups"]', timeout=10000)
    # 1.118.0 (PADROES.md): Criar backup (o único na cor do app) e Ver backups lado a lado, do mesmo tamanho; sem a lista no cartão
    dois = await pg.evaluate("[...document.querySelectorAll('#p-backup .sec-acao.dois > .btn')].map(b => { const r = b.getBoundingClientRect(); return [b.textContent.trim(), Math.round(r.top), Math.round(r.width), Math.round(r.height)]; })")
    r.check([x[0] for x in dois] == ["Criar backup", "Ver backups"] and dois[0][1:] == dois[1][1:] and dois[0][3] == 50, f"Criar backup e Ver backups lado a lado ({dois})")
    r.eq(await pg.locator("#p-backup .bk-lista li").count(), 0, "a lista não fica no cartão")

    async def ver(pagina):
        await pagina.click('[data-act="backups"]')
        await pagina.wait_for_selector('dialog[aria-label="Backups"] [data-bk]', timeout=10000)
    await ver(pg)
    rows = await pg.evaluate(ROWS)
    r.eq(len(rows), 10, "mostra os 10 backups mais novos (eram 13)")
    r.eq([x[0] for x in rows], [n for n, _ in made[:10]], "do mais novo ao mais antigo, sem os outros arquivos da pasta")
    dates = [time.strftime("%d/%m/%Y às %H:%M", time.localtime(t)) for _, t in made[:10]]
    r.eq([x[1] for x in rows], dates, "cada um com a data e a hora do arquivo, em destaque")
    r.eq([x[2] for x in rows], [f"{fmt_size(sizes[n])} · {n}" for n, _ in made[:10]], "embaixo, o tamanho e o nome do arquivo")
    r.eq(rows[5][2].split(" · ")[0], fmt_size(sizes[old_name]), f"um backup de mais de 1 MB mostra o tamanho em MB ({fmt_size(sizes[old_name])})")
    r.eq(rows[0][2].split(" · ")[0], fmt_size(sizes[made[0][0]]), f"um pequeno, em KB ({fmt_size(sizes[made[0][0]])})")
    btns = await pg.evaluate("[...document.querySelectorAll('dialog[aria-label=\"Backups\"] .oa .btn')].map(b => { const r = b.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height), Math.round(r.right)]; })")
    r.check(len({tuple(x) for x in btns}) == 1, f"os Restaurar do mesmo tamanho e alinhados ({sorted({tuple(x) for x in btns})})")
    await r.shot(pg, "lista", full_page=True)
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(300)
    # 1.44: os botões de Dados no padrão da família (o do GerencIA): na largura do cartão no celular, da mesma altura
    acoes = await pg.evaluate("[...document.querySelectorAll('#mp .sec-acao:not(.dois) > .btn, #p-export .oa > .btn')].map(b => { const r = b.getBoundingClientRect(), c = b.closest('section').getBoundingClientRect(); return [Math.round(r.height), Math.round(r.width), Math.round(c.width - r.width), innerWidth]; })")
    # o PADROES.md: os botões de ação com 280 px no computador
    r.check(len(acoes) >= 6 and all(h == 50 and (w == 280 if tela >= 1000 else sobra <= 60) for h, w, sobra, tela in acoes),
            f"Dados: 280 px no computador (na largura do cartão no celular), todos com 50 px de altura ({acoes[:2]})")
    # 1.45.1: o Restaurar ao lado do texto, como no ResolvIA (antes ficava embaixo, com 280 px): do tamanho do texto, com
    # 50 px de altura, alinhado pela direita com o Criar backup, no computador e no celular; o nome comprido cortado com …
    MEDE = """() => { const m = (e) => { const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right), Math.round(r.width), Math.round(r.height), Math.round(r.top)]; };
      const d = document.querySelector('dialog[aria-label="Backups"]');
      return { lista: m(d.querySelector('.bk-lista')), linhas: [...d.querySelectorAll('.bk-lista li')].map(li => ({ ot: m(li.querySelector('.ot')), bt: m(li.querySelector('.btn')),
        corta: (s => s.scrollWidth > s.clientWidth)(li.querySelector('.ot span')) })) }; }"""
    for tam in ("pc", "cel", "estreito"):
        c2, p2 = (None, pg) if tam == "pc" else await r.page(b, tam, "dark")
        if c2:
            await r.open(p2, "#/config/dados", ".more-tabs")
        await ver(p2)
        t = await p2.evaluate(MEDE)
        bts = [x["bt"] for x in t["linhas"]]
        r.check(len({(x[1], x[2], x[3]) for x in bts}) == 1 and bts[0][1] == t["lista"][1] and bts[0][2] < 160,
                f"[{tam}] os Restaurar do tamanho do texto, alinhados pela direita ({t['lista']}, {bts[0]})")
        r.check(all(x["bt"][0] > x["ot"][1] and abs(x["bt"][4] - x["ot"][4]) < 20 for x in t["linhas"]), f"[{tam}] ao lado do texto, não embaixo")
        if tam == "pc":
            await p2.keyboard.press("Escape")
            await p2.wait_for_timeout(300)
        else:
            r.check(any(x["corta"] for x in t["linhas"]), f"[{tam}] o nome comprido cortado com … (inteiro no title)")
            if tam == "cel":
                await r.shot(p2, "lista-celular")
            await c2.close()

    # -- restaurar um antigo: pergunta; Cancelar não muda nada
    rev = r.data()["rev"]
    btn = f'dialog[aria-label="Backups"] [data-bk="{[n for n, _ in made[:10]].index(old_name)}"]'
    await ver(pg)
    await pg.click(btn)
    ask = pg.locator('dialog[aria-label="Restaurar este backup?"]')
    await ask.wait_for(timeout=4000)
    r.eq(" ".join((await ask.locator(".dlg-b").inner_text()).split()), f"O inventário atual vira o de {old_name}. Antes, o app guarda uma cópia do atual.",
         "Restaurar pergunta antes, com o nome do backup")
    await r.shot(pg, "restaurar-pergunta")
    await ask.locator('[data-r="0"]').click()
    await pg.wait_for_timeout(300)
    r.eq(r.data()["rev"], rev, "Cancelar: nada muda")
    # PADROES.md: na confirmação, só o Apagar é vermelho
    await pg.click(btn)
    r.eq(await ask.locator('[data-r="1"].danger').count(), 0, "o Restaurar da confirmação não é vermelho")
    await ask.locator('[data-r="1"]').click()
    await pg.locator(".toast", has_text="Backup restaurado").wait_for(timeout=15000)
    d = r.data()
    r.check(len(d["items"]) == len(old["items"]) and r.item_named("Item do backup antigo") is not None, f"Restaurar: o inventário é o do backup antigo ({len(d['items'])} itens)")
    n_photos = len({f for i in old["items"] for f in i["photos"]} | {f["file"] for x in old["rooms"] for f in x["photos"]})
    # 1.122.0: sem a linha embaixo do título; o Início diz quantos itens (o Procurar entre N itens), sem carregar de novo
    await pg.evaluate("location.hash = '#/'")
    q = pg.locator('[data-input="home-q"]')
    await q.wait_for()
    r.eq(await q.get_attribute("aria-label"), f"Procurar entre {len(old['items'])} itens", f"a tela já mostra o restaurado ({n_photos} fotos)")
    await pg.go_back()
    await pg.wait_for_selector('[data-act="backups"]')
    await pg.wait_for_timeout(400)
    await ver(pg)
    await pg.wait_for_function("() => (e => e && e.title.startsWith('antes-de-restaurar-'))(document.querySelector('dialog[aria-label=\"Backups\"] .bk-lista li:nth-child(1) .ot span'))", timeout=8000)
    r.check(True, "a cópia de antes de restaurar aparece em primeiro na lista")
    hist = r.api("GET", "api/history")["history"]
    r.check(hist and hist[0]["reason"] == "restore" and hist[0]["items"] == 38, "e uma versão de antes de restaurar, com os 38 itens")

    # -- criar um backup agora (um segundo depois da cópia de antes de restaurar: a lista ordena pela hora, em segundos)
    await pg.keyboard.press("Escape")
    await pg.wait_for_timeout(1100)
    await pg.click('[data-act="backup-create"]')
    t = pg.locator(".toast", has_text="Backup salvo: inventario-")
    await t.wait_for(timeout=15000)
    created = (await t.text_content()).split("Backup salvo: ", 1)[1].strip()
    await ver(pg)
    await pg.wait_for_function(f"() => (e => e && e.title === {json.dumps(created)})(document.querySelector('dialog[aria-label=\"Backups\"] .bk-lista li:nth-child(1) .ot span'))", timeout=8000)
    r.check(True, f"Criar backup: o novo aparece em primeiro ({created})")
    with zipfile.ZipFile(os.path.join(share, created)) as z:
        names = z.namelist()
        inside = json.loads(z.read("inventario.json"))
    r.check(len(inside["items"]) == len(old["items"]) and {"inventario.csv", "LEIA-ME.txt"} <= set(names), "com o inventário de agora, a planilha e o LEIA-ME")
    # 1.223.0: ficam os 10 últimos feitos pelo app (eram 13); o posto à mão e a cópia de antes de restaurar continuam
    pasta = os.listdir(share)
    dele = sorted(n for n in pasta if re.fullmatch(r"inventario-\d{4}-\d{2}-\d{2}-\d{4}(-\d+)?\.zip", n))
    r.eq(dele, sorted([created] + [n for n, _ in made if n != LONG][:9]), "ficam os 10 últimos que o app criou")
    r.check(LONG in pasta and any(n.startswith("antes-de-restaurar-") for n in pasta), "o .zip posto à mão e a cópia de antes de restaurar ficam")
    await ctx.close()

    # -- 1.223.0, Criar backup sozinho: a chave ligada de início, embaixo dos botões; vale para a casa toda
    ctx, pg = await r.page(b, "cel", "light", accent="azul")
    await pg.set_viewport_size({"width": 390, "height": 844})
    sem = {"sem_espaco": False}

    async def disco(route):
        veio = await route.fetch()
        await route.fulfill(json={**await veio.json(), **({"sem_espaco": True} if sem["sem_espaco"] else {})})
    await pg.route("**/api/backups", disco)

    async def frase():
        await pg.wait_for_selector('#p-backup [data-act="backup-create"]')
        await pg.wait_for_timeout(200)
        return [" ".join(t.split()) for t in await pg.locator("#p-backup .help").all_text_contents()]
    await r.open(pg, "#/config/dados", ".more-tabs")
    linha = "document.querySelector('#p-backup .opts li')"
    r.eq(await frase(), [], "com espaço, nada a dizer")
    r.eq(await pg.evaluate(f"(l => [l.querySelector('b').textContent.trim(), l.querySelector('.ot > span').textContent.trim(), l.querySelector('input').checked, l.querySelector('input').getAttribute('role')])({linha})"),
         ["Criar backup sozinho", "Um por semana. Ficam os 10 últimos.", True, "switch"], "a chave Criar backup sozinho, ligada de início, com a frase")
    r.check(await pg.evaluate(f"(() => {{ const b = document.querySelector('#p-backup .sec-acao').getBoundingClientRect(), l = {linha}.getBoundingClientRect(), d = document.querySelector('#p-backup .opts li b').getBoundingClientRect().top - b.bottom; return d >= 16 && d <= 40 && Math.abs(b.width - l.width) < 2; }})()"),
            "embaixo dos botões, com o espaço de sempre e na mesma largura")
    sem["sem_espaco"] = True
    await r.open(pg, "#/config", ".more-tabs")
    await r.open(pg, "#/config/dados", ".more-tabs")
    SEM_ESPACO = "O backup sozinho está parado: há menos de 2 GB livres no Home Assistant. Libere espaço."
    r.eq(await frase(), [SEM_ESPACO], "com menos de 2 GB livres, a frase embaixo dos botões")
    r.check(await pg.is_enabled('[data-act="backup-create"]'), "e o Criar backup continua valendo")
    r.check(await pg.evaluate(OVERFLOW), "nada passa da largura")
    await r.shot(pg, "sem-espaco")
    await pg.uncheck('[data-input="bk-auto"]')
    await pg.wait_for_function("() => !document.querySelector('#p-backup .help')", timeout=8000)
    r.eq((await frase(), r.data()["settings"]["backup_auto"]), ([], False), "com a chave desligada, nada a dizer; e o servidor guarda")
    await pg.check('[data-input="bk-auto"]')
    await pg.wait_for_selector("#p-backup .help", timeout=8000)
    r.eq((await frase(), r.data()["settings"]["backup_auto"]), ([SEM_ESPACO], True), "ligada de novo, a frase volta")
    await ctx.close()

    # -- celular estreito: o nome comprido quebra sem passar da tela
    ctx, pg = await r.page(b, "estreito", "dark", accent="verde")
    await r.open(pg, "#/config/dados", ".more-tabs")
    r.check(await pg.evaluate(OVERFLOW), "celular de 320 px: Criar backup e Ver backups sem rolagem para o lado")
    await ver(pg)
    await pg.wait_for_selector(f'dialog[aria-label="Backups"] [title="{LONG}"]', timeout=10000)
    r.check(await pg.evaluate(OVERFLOW), "celular de 320 px: nome comprido sem rolagem para o lado")
    await r.shot(pg, "estreito-nome-comprido")
    await ctx.close()

    # -- pasta share indisponível: a pasta /share não está montada (o caminho até ela não leva a lugar nenhum)
    tmp = tempfile.mkdtemp(prefix="sem-share-", dir=TMP)
    os.symlink(os.path.join(tmp, "nao-montada"), os.path.join(tmp, "share"))
    app = AppServer(seed=True, env={"INV_SHARE": os.path.join(tmp, "share", "inventario")})
    try:
        ctx, pg = await r.page(b, "cel", "light", accent="azul")
        await pg.goto(app.base + "#/config/dados")
        await pg.wait_for_selector('[data-act="backup-create"]', timeout=10000)
        sem_share = ("O app não consegue gravar na pasta do Home Assistant onde ficam os backups. Confira se há espaço livre e "
                     "reinicie o InventarIA em Configurações › Aplicativos do Home Assistant.")  # 1.186.0: o texto da família
        r.eq(" ".join((await pg.text_content("#p-backup .help")).split()), sem_share, "sem a pasta share: diz o que fazer")
        r.check(await pg.is_disabled('[data-act="backup-create"]'), "e Criar backup fica desligado")
        r.eq(await pg.locator('[data-bk]').count(), 0, "sem backups na lista")
        st, _, out = app.post("api/backups")
        r.eq((st, out.get("error")), (500, sem_share), "o servidor também recusa criar backup")
        await r.shot(pg, "sem-share")
        # importar continua: a cópia de antes fica nas versões
        js = os.path.join(tmp, "inventario.json")
        helpers.write_file(js, json.dumps(old, ensure_ascii=False))
        async with pg.expect_file_chooser() as fc:
            await pg.click('[data-act="import-file"]')
        await (await fc.value).set_files(js)
        await pg.wait_for_selector('dialog[aria-label="Trocar o inventário atual?"] [data-r="1"]', timeout=15000)
        await pg.click('dialog[aria-label="Trocar o inventário atual?"] [data-r="1"]')
        await pg.locator(".toast", has_text="Inventário importado").wait_for(timeout=15000)
        hist = app.ok("GET", "api/history")["history"]
        r.check(len(app.data()["items"]) == len(old["items"]) and hist and hist[0]["reason"] == "import", "sem a pasta share, importar continua (a cópia fica nas versões)")
        await ctx.close()
    finally:
        app.stop()

    # -- share/inventario é um arquivo (e não uma pasta)
    helpers.write_file(os.path.join(tmp, "inventario"), "não é pasta")
    app = AppServer(seed=True, env={"INV_SHARE": os.path.join(tmp, "inventario")})
    try:
        ctx, pg = await r.page(b, "cel", "light")
        await pg.goto(app.base + "#/config/dados")
        await pg.wait_for_function("() => (e => e && !e.textContent.includes('Carregando'))(document.querySelector('[data-slot=backups]'))", timeout=10000)
        txt = " ".join((await pg.text_content('[data-slot="backups"]')).split())
        await r.shot(pg, "share-arquivo")
        r.check("Erro interno" not in txt, f"share/inventario sendo um arquivo: um aviso, sem Erro interno ({txt[:60]})")
        await ctx.close()
    finally:
        app.stop()
        shutil.rmtree(tmp, ignore_errors=True)
    await b.close()


main("backups", body)
