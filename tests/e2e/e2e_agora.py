"""1.215.0: o que pede ação no Agora e o número vermelho ao lado do nome (o dono: «vamos entender aquele numero que aparece no agora em
vermelho por: tudo que eu preciso tomar alguma ação.»). Antes dos Cômodos, os Consumíveis acabando (os que já acabaram e os que
acabam em até 5 dias, sem os que já estão na lista de compras do EconomIA), as notas Pendentes de lançamento e as Novidades para
ler (o recall primeiro); o número é a soma das linhas, na barra lateral e na aba do celular. Cada linha sai quando a pessoa faz o
que ela pede: põe na lista, lança ou dispensa a nota, abre a novidade. Um cartão escondido ou uma parte desligada não conta. A
390, 320, 1000 e 1280 px, no claro e no escuro. O EconomIA é de mentira; loja, itens, notas e valores inventados."""
import json
import os
import sys
import tempfile
import threading
import time
from datetime import datetime, timedelta
from http.server import ThreadingHTTPServer
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "integration"))
from test_economia import CHAVE, EconomiaFalso  # noqa: E402  o mesmo EconomIA de mentira dos testes do servidor

from e2e_lib import CONTRASTE, OVERFLOW, SIZES, main  # noqa: E402

SIZES.update(c390=(390, 844, True), t1000=(1000, 800, False))

# os cartões na tela, os títulos deles, cada linha e o número nos dois menus
VER = """() => { const t = (e) => e.textContent.replace(/\\s+/g, ' ').trim(), linhas = (id, s) => [...document.querySelectorAll(`#home-${id} ${s}`)].map(t);
  const n = (s) => { const e = document.querySelector(s); return e ? t(e) : null; };
  return { cartoes: [...document.querySelectorAll('#view > section.sec')].map((s) => s.id.slice(5)),
    titulos: ['cons', 'notas', 'novas'].map((id) => n(`#home-${id} h2`)).filter(Boolean), cons: linhas('cons', '.irow .nm'), notas: linhas('notas', '.nrow b'), novas: linhas('novas', '.nrow b'),
    lado: n('#side .side-badge'), aba: n('#tabbar .badge'), nomes: ['#side .nav a[href="#/"]', '#tabbar [data-tab="home"]'].map((s) => document.querySelector(s).getAttribute('aria-label')) }; }"""
# o que passa da borda do cartão, e o que ficou cortado: o título, e o nome de cada consumível, loja e equipamento
CORTES = """() => [...document.querySelectorAll('#home-cons, #home-notas, #home-novas')].flatMap((c) => { const f = c.getBoundingClientRect();
  return [...c.querySelectorAll('button, a, b, .nm, .val, h2')].filter((e) => { const r = e.getBoundingClientRect(); return r.width && (r.right > f.right + 1 || r.left < f.left - 1); }).map((e) => `${c.id}: ${e.textContent.trim().slice(0, 30)}`)
    .concat([...c.querySelectorAll('h2 span')].filter((e) => e.scrollWidth > e.clientWidth + 1).map((e) => `${c.id}: título cortado`))
    .concat([...c.querySelectorAll('.irow .nm, .nrow b')].filter((e) => e.scrollHeight > e.clientHeight + 1 || e.scrollWidth > e.clientWidth + 1).map((e) => `${c.id}: ${e.textContent.trim()} cortado`)); })"""


def nfe(chave, loja, itens):
    """Uma nota inventada, no XML que o app lê."""
    dets = "".join(f'<det nItem="{i}"><prod><cProd>{i}</cProd><cEAN>SEM GTIN</cEAN><xProd>{n}</xProd><uCom>UN</uCom><qCom>1</qCom><vUnCom>{v:.2f}</vUnCom><vProd>{v:.2f}</vProd></prod></det>'
                   for i, (n, v) in enumerate(itens, 1))
    return (f'<?xml version="1.0" encoding="UTF-8"?><nfeProc xmlns="http://www.portalfiscal.inf.br/nfe" versao="4.00"><NFe><infNFe Id="NFe{chave}" versao="4.00">'
            f'<ide><nNF>1</nNF><serie>1</serie><dhEmi>2026-12-16T10:15:00-03:00</dhEmi></ide><emit><CNPJ>12345678000190</CNPJ><xNome>{loja}</xNome></emit>{dets}'
            f'<total><ICMSTot><vNF>{sum(v for _n, v in itens):.2f}</vNF></ICMSTot></total></infNFe></NFe></nfeProc>')


CHAVES = [f"4226121234567800019065002000012345{n}000123456" for n in (1, 2, 3)]
RECALL = {"tipo": "recall", "titulo": "Recall da fonte de energia", "resumo": "O fabricante chamou de volta o lote: a fonte pode esquentar.", "data": "2026-03-01", "fonte": "https://fab.exemplo/r", "boato": False, "nova": True}
NOVA = {"tipo": "atualizacao", "titulo": "Atualização do sistema melhora o som", "resumo": "Corrige o som pela barra.", "data": "2026-10-20", "fonte": "https://fab.exemplo/a", "boato": False, "nova": True}


async def body(r, p):
    eco = ThreadingHTTPServer(("127.0.0.1", 0), EconomiaFalso)
    threading.Thread(target=eco.serve_forever, daemon=True).start()
    EconomiaFalso.estado = {"na_lista": False, "vezes": 0, "ultima": None, "compras": [], "reposicao": None}
    EconomiaFalso.nomes = {"Detergente neutro"}
    arq = os.path.join(tempfile.mkdtemp(prefix="inv-agora-"), "integracao.json")
    with open(arq, "w", encoding="utf-8") as f:
        json.dump({"app": "economia", "nome": "EconomIA", "versao": "1.47.0", "url": f"http://127.0.0.1:{eco.server_address[1]}", "ip_url": None,
                   "chave": CHAVE, "compras": "/api/integracao/compras"}, f)
    # o servidor dos testes fixa o hoje (INV_HOJE); aqui, o hoje da tela, para as duas contas baterem
    hoje = datetime.now(ZoneInfo(os.environ.get("TZ") or "America/Sao_Paulo")).date()
    ambiente = {"INV_ECONOMIA": arq, "INV_HOJE": hoje.isoformat()}
    r.start(search=False, env=ambiente)
    r.api("PUT", "api/settings", {"consumiveis": True})
    r.api("POST", "api/rooms", {"kind": "consumiveis"})

    def cons(nome, dur=0, ha=0):
        """Um consumível com a duração contada de `ha` dias atrás."""
        return r.api("POST", "api/items", {"room": "consumiveis", "name": nome, "_restore": True,
                                           **({"dur": dur, "durAt": f"{(hoje - timedelta(days=ha)).isoformat()}T08:00:00"} if dur else {})})["item"]
    filtro = cons("Filtro de água da geladeira", 30, 40)  # acabou há 10 dias
    cons("Pilhas do controle", 5, 3)  # acaba em 2 dias
    cons("Sabão em pó", 5)  # acaba em 5 dias: o último que entra
    cons("Vela de citronela", 6)  # em 6 dias: ainda não
    cons("Detergente neutro", 2)  # acaba em 2 dias, e já está na lista de compras do EconomIA
    cons("Esponja de aço")  # sem duração
    tv = next(i for i in r.data()["items"] if i["id"] == "sal-007")
    outro = next(i for i in r.data()["items"] if i["cat"] == "eletronicos" and i["room"] != tv["room"] and i["name"] != tv["name"])

    def novidades(itens):
        with open(r.app.path("data", "novidades.json"), "w", encoding="utf-8") as fh:
            json.dump({"itens": {k: {"at": f"{hoje.isoformat()}T08:00:00-03:00", "news": {"produto": "x", "novidades": v}} for k, v in itens.items()}, "apps": {}}, fh, ensure_ascii=False)
    novidades({tv["id"]: [NOVA], outro["id"]: [NOVA, RECALL]})

    def ler(n, loja, itens):
        return r.api("POST", "api/nfce/ler", {"conteudo": nfe(CHAVES[n], loja, itens)})
    ler(0, "MERCADO EXEMPLO LTDA", [("CAFE TORRADO 500G", 24.5), ("JARRA DE VIDRO 1L", 32.9)])
    time.sleep(1.1)  # a hora da leitura é guardada em segundos: a segunda nota, depois da primeira
    ler(1, "COMERCIO DE ALIMENTOS ESTRELA DO EXEMPLO LTDA", [("SABONETE 90G", 3.5)])

    b = await r.browser(p)

    async def espera(pg, n):
        """O número dos dois menus chega a n (None: sem número)."""
        await pg.wait_for_function("(n) => { const v = (s) => { const e = document.querySelector(s); return e ? e.textContent : null; }; return v('#side .side-badge') === n && v('#tabbar .badge') === n; }",
                                   arg=None if n is None else str(n), timeout=8000)

    # -- as quatro larguras, no claro e no escuro: os três cartões antes dos Cômodos, o número e a soma dos títulos
    for size in ("c390", "estreito", "t1000", "pc"):
        for scheme in ("dark", "light"):
            tag = f"[{size} {scheme}]"
            ctx, pg = await r.page(b, size, scheme)
            await r.open(pg, "#/", "#home-cons")
            await espera(pg, 7)
            v = await pg.evaluate(VER)
            r.eq(v["cartoes"][:4], ["cons", "notas", "novas", "comodos"], f"{tag} o que pede ação antes dos Cômodos")
            r.eq(v["titulos"], ["Consumíveis acabando 3", "Pendentes de lançamento 2", "Novidades para ler 2"], f"{tag} cada título com a conta dele")
            r.eq(v["cons"], ["Filtro de água da geladeira", "Pilhas do controle", "Sabão em pó"], f"{tag} do que acabou há mais tempo ao que acaba em 5 dias, sem o da lista de compras")
            r.eq(v["notas"], ["Comercio de Alimentos Estrela do Exemplo Ltda", "Mercado Exemplo Ltda"], f"{tag} a nota lida por último primeiro")
            r.eq(v["novas"], [outro["name"], tv["name"]], f"{tag} o equipamento com recall primeiro")
            r.eq(v["nomes"], ["Agora: 7 itens precisam de atenção"] * 2, f"{tag} o que o leitor de tela diz")
            celular = SIZES[size][0] < 1000
            r.eq([await pg.locator(s).is_visible() for s in ("#side .side-badge", "#tabbar .badge")], [not celular, celular], f"{tag} o número no menu que aparece")
            c = await pg.evaluate(CONTRASTE, ["#tabbar .badge" if celular else "#side .side-badge", "#home-novas .nm.ruim", "#home-notas .val"])
            r.check(all(x and x >= 4.5 for x in c), f"{tag} o número, o recall e o total com contraste ({c})")
            r.eq(await pg.evaluate(CORTES), [], f"{tag} nada passa do cartão, nenhum título nem nome cortado")
            r.check(await pg.evaluate(OVERFLOW), f"{tag} sem rolagem para o lado")
            alvo = await pg.evaluate("[...document.querySelectorAll('#home-notas .nrow, #home-notas .nfce-pend-x, #home-novas .nrow')].map((e) => Math.round(e.getBoundingClientRect().height)).filter((h) => h < 40)")
            r.eq(alvo, [], f"{tag} as linhas e o X com altura para o dedo")
            await r.shot(pg, f"{size}-{scheme}", full_page=True)
            await ctx.close()

    # -- 1.217.2 (o dono: «os nomes principais de algo nunca podem ser retraidos»): o cômodo de nome comprido inteiro, na linha
    # do Agora e na barra do lado, também com a letra um pouco mais larga (a do iPhone)
    sala = next(q for q in r.data()["rooms"] if q["id"] == tv["room"])
    r.api("PUT", f"api/rooms/{sala['id']}", {"name": "Escritório e quarto de hóspedes do segundo andar"})
    for size in ("c390", "estreito", "t1000"):
        ctx, pg = await r.page(b, size, "dark")
        await r.open(pg, "#/", "#home-cons")
        await pg.wait_for_function("() => [...document.querySelectorAll('.rrow .rn')].some((e) => e.textContent.includes('Escritório e quarto'))")
        for larga in (False, True):
            if larga:
                await pg.add_style_tag(content="* { letter-spacing: .3px !important }")
            fora = await pg.evaluate("""() => [...document.querySelectorAll('.rrow .rn, .nrow b, .side-room .rn')].filter((e) => e.getClientRects().length && (e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 2)).map((e) => e.textContent.trim())""")
            r.eq(fora, [], f"[{size}] o nome inteiro em cada linha (letra larga: {larga})")
        r.check(await pg.evaluate(OVERFLOW), f"[{size}] sem rolagem para o lado")
        await r.shot(pg, f"nomes-{size}", full_page=True)
        await ctx.close()
    r.api("PUT", f"api/rooms/{sala['id']}", {"name": sala["name"]})

    # -- no celular: cada linha sai quando a pessoa faz o que ela pede, e o número cai junto
    ctx, pg = await r.page(b, "c390", "dark")
    await r.open(pg, "#/", "#home-cons")
    await espera(pg, 7)
    # o carrinho: vai para a lista de compras do EconomIA e deixa de ser pendência daqui
    cart = f'#home-cons [data-act="linha-compra"][data-id="{filtro["id"]}"]'
    await pg.click(cart)
    await espera(pg, 6)
    v = await pg.evaluate(VER)
    r.eq([v["titulos"][0], v["cons"]], ["Consumíveis acabando 2", ["Pilhas do controle", "Sabão em pó"]], "na lista de compras: sai do cartão e da conta")
    r.check("Filtro de água da geladeira" in EconomiaFalso.nomes, "e entra na lista do EconomIA")
    await pg.locator(".toast", has_text="na lista").wait_for(timeout=6000)
    # a novidade: o toque abre a janela dela e já conta como lida
    await pg.locator("#home-novas .nrow").first.click()
    await pg.wait_for_selector("dialog[open] .news li")
    r.eq(await pg.locator("dialog[open] .news li").count(), 2, "o toque abre as novidades daquele equipamento")
    r.check("Recall" in await pg.text_content("dialog[open] .news"), "com o recall")
    await espera(pg, 5)
    await pg.keyboard.press("Escape")
    await pg.wait_for_selector("dialog[open]", state="detached")
    v = await pg.evaluate(VER)
    r.eq([v["titulos"][2], v["novas"]], ["Novidades para ler 1", [tv["name"]]], "lida: a linha sai")
    # a nota dispensada, com o Desfazer
    x = '#home-notas [data-act="nota-dispensar"]'
    await pg.locator(x).first.click()
    await espera(pg, 4)
    aviso = pg.locator(".toast", has_text="Nota dispensada: Comercio de Alimentos Estrela do Exemplo Ltda")
    await aviso.wait_for(timeout=5000)
    r.eq((await pg.evaluate(VER))["notas"], ["Mercado Exemplo Ltda"], "o X tira a nota")
    await aviso.get_by_text("Desfazer").click()
    await espera(pg, 5)
    r.eq((await pg.evaluate(VER))["notas"], ["Comercio de Alimentos Estrela do Exemplo Ltda", "Mercado Exemplo Ltda"], "o Desfazer a põe de volta, no mesmo lugar")
    # ao abrir de novo, o mesmo: está tudo no servidor
    await r.open(pg, "#/", "#home-cons")
    await espera(pg, 5)
    # a nota lançada: o toque abre a revisão daquela
    await pg.locator("#home-notas .nrow", has_text="Mercado Exemplo").click()
    await pg.wait_for_selector("dialog[open] .nfce-li")
    r.eq(await pg.locator("dialog[open] .nfce-li").count(), 2, "o toque abre a revisão da nota, com os itens dela")
    r.check("Mercado Exemplo Ltda" in await pg.text_content("dialog[open]"), "a nota tocada")
    await r.shot(pg, "nota-revisao")
    n = len(r.data()["items"])
    await pg.click('dialog[open] [data-nfce="salvar"]')
    await espera(pg, 4)
    r.eq(len(r.data()["items"]), n + 2, "lançada: os itens entram")
    await pg.keyboard.press("Escape")
    await pg.wait_for_selector("dialog[open]", state="detached")
    r.eq((await pg.evaluate(VER))["notas"], ["Comercio de Alimentos Estrela do Exemplo Ltda"], "e a nota sai do Agora")

    # -- o gasto que não entrou no GerencIA: a nota continua, dizendo o que falta (aqui não há CorrerIA para lançar)
    await pg.route("**/api/nfce/estado", lambda rota: _com_gerencia(rota))
    await r.open(pg, "#/", "#home-notas")
    await pg.locator("#home-notas .nrow").click()
    await pg.click('dialog[open] [data-nfce="ir-fin"]')
    await pg.wait_for_selector("dialog[open] .nfce-ger")
    await pg.click('dialog[open] [data-nfce="salvar"]')
    await pg.wait_for_function("() => /o gasto não/.test(document.querySelector('dialog[open]').textContent) && !document.querySelector('dialog[open] [data-nfce=\"salvar\"]')", timeout=20000)
    await pg.keyboard.press("Escape")
    await pg.wait_for_selector("dialog[open]", state="detached")
    r.eq(await pg.evaluate("[...document.querySelectorAll('#home-notas .nrow .nm')].map((e) => e.textContent)"), ["16/12/2026 · 1 item", "Falta o gasto no GerencIA"], "os itens entraram, o gasto não: a linha diz o que falta")
    await espera(pg, 4)
    await r.shot(pg, "nota-falta-gasto")
    await pg.locator("#home-notas .nrow").click()
    await pg.wait_for_selector("dialog[open] .nfce-ger")
    r.check("Os itens desta nota já entraram no InventarIA. Falta o gasto no GerencIA." in await pg.text_content("dialog[open]"), "o toque abre só o passo do gasto")
    r.eq(await pg.locator("dialog[open] .nfce-li").count(), 0, "sem os itens para adicionar de novo")
    # 1.226.3: o app parou no meio do lançar: o gasto pode ter entrado, e a nota manda conferir antes
    arq = r.app.path("data", "nfce_cache.json")
    with open(arq, encoding="utf-8") as f:
        guardadas = json.load(f)
    guardadas[CHAVES[1]]["gasto_duvida"] = True
    with open(arq, "w", encoding="utf-8") as f:
        json.dump(guardadas, f)
    await pg.goto("about:blank")
    await r.open(pg, "#/", "#home-notas")
    r.eq(await pg.evaluate("[...document.querySelectorAll('#home-notas .nrow .nm')].map((e) => e.textContent)"), ["16/12/2026 · 1 item", "Confira o gasto no GerencIA"], "o gasto pode ter entrado: a linha manda conferir")
    await espera(pg, 4)
    await pg.locator("#home-notas .nrow").click()
    await pg.wait_for_selector("dialog[open] .nfce-ger")
    r.check("Os itens desta nota já entraram no InventarIA. Confira no GerencIA se o gasto entrou antes de lançar de novo." in await pg.text_content("dialog[open]"), "e a janela também, antes do Lançar")
    await r.shot(pg, "nota-confira-gasto-janela")
    n = len(r.data()["items"])
    corpos = []

    async def gasto(rota):
        corpos.append(rota.request.post_data_json)
        await rota.fulfill(json={"ok": True, "pendentes": [], "gerencia_ok": True, "gerencia_resumo": "R$ 3,50 · À vista", "gerencia_texto": ""})
    await pg.route("**/api/nfce/gasto", gasto)
    await pg.click('dialog[open] [data-nfce="salvar"]')
    await pg.locator(".toast", has_text="Gasto lançado no GerencIA").wait_for(timeout=6000)
    r.eq([(c["chave"], c["gerencia"]["valor"]) for c in corpos], [(CHAVES[1], 3.5)], "vai só o gasto daquela nota")
    r.eq(len(r.data()["items"]), n, "nenhum item em dobro")
    await espera(pg, 3)
    await pg.keyboard.press("Escape")
    await pg.wait_for_selector("dialog[open]", state="detached")
    r.eq((await pg.evaluate(VER))["cartoes"][:3], ["cons", "novas", "comodos"], "lançado: o cartão das notas sai")
    r.api("POST", "api/nfce/dispensar", {"chave": CHAVES[1]})
    await ctx.close()

    # -- no computador: a nota lida noutro aparelho aparece sozinha; escondido ou desligado não conta; 99+; sem número no zero
    ctx, pg = await r.page(b, "pc", "light", sem_csp=True)
    await r.por_dentro(pg, "#/", "#home-cons")
    await espera(pg, 3)
    ler(2, "PADARIA EXEMPLO LTDA", [("PAO DE FORMA", 9.9)])
    await pg.evaluate("window.INV_T.checkRev()")
    await espera(pg, 4)
    r.eq((await pg.evaluate(VER))["titulos"], ["Consumíveis acabando 2", "Pendentes de lançamento 1", "Novidades para ler 1"], "a nota lida noutro aparelho aparece sem recarregar")
    # o teclado: o foco fica no cartão depois que a linha sai
    await pg.focus('#home-cons [data-act="linha-compra"]')
    await pg.keyboard.press("Enter")
    await espera(pg, 3)
    r.check(await pg.evaluate("!!document.activeElement.closest('#home-cons')"), "pelo teclado, o foco fica no cartão")
    # escondido na Ordem dos cartões: sai do Agora e da conta
    r.api("PUT", "api/settings", {"agora_ocultos": ["notas"]})
    await r.por_dentro(pg, "#/", "#home-cons")
    await espera(pg, 2)
    r.eq([(await pg.evaluate(VER))["cartoes"][:3], await pg.get_attribute('#side .nav a[href="#/"]', "aria-label")], [["cons", "novas", "comodos"], "Agora: 2 itens precisam de atenção"], "o cartão escondido não conta")
    r.api("PUT", "api/settings", {"agora_ocultos": [], "news": False})
    await r.por_dentro(pg, "#/", "#home-cons")
    await espera(pg, 2)
    r.eq((await pg.evaluate(VER))["cartoes"][:3], ["cons", "notas", "comodos"], "com as Novidades desligadas, nada para ler")
    r.api("PUT", "api/settings", {"news": True, "ai": False})
    await r.por_dentro(pg, "#/", "#home-cons")
    await espera(pg, 2)
    r.eq(await pg.locator("#home-novas").count(), 0, "com a IA desligada, também não")
    r.api("PUT", "api/settings", {"ai": True, "consumiveis": False})
    await r.por_dentro(pg, "#/", "#home-novas")
    await espera(pg, 2)
    r.eq(await pg.locator("#home-cons").count(), 0, "sem os consumíveis, só as notas e as novidades")
    # muitas: o número cabe, com o total no nome
    await pg.evaluate("() => { const T = window.INV_T; T.S.notas = Array.from({ length: 120 }, (_, i) => ({ chave: 'x' + i, emitente: 'Loja ' + i, data: '', total: 1, qtd_itens: 1 })); T.pintaAgora(); }")
    r.eq([(await pg.evaluate(VER))["lado"], await pg.get_attribute('#side .nav a[href="#/"]', "aria-label")], ["99+", "Agora: 121 itens precisam de atenção"], "acima de 99, 99+")
    await r.shot(pg, "muitas")
    await pg.evaluate("() => { const T = window.INV_T; T.S.notas = []; T.S.novas = T.S.novas.slice(0, 1); T.pintaAgora(); }")
    r.eq(await pg.get_attribute('#side .nav a[href="#/"]', "aria-label"), "Agora: 1 item precisa de atenção", "um só")
    await pg.evaluate("() => { const T = window.INV_T; T.S.novas = []; T.pintaAgora(); }")
    v = await pg.evaluate(VER)
    r.eq([v["lado"], v["aba"], v["nomes"], v["cartoes"][0]], [None, None, [None, None], "comodos"], "nada pendente: sem número, e os Cômodos primeiro")
    await ctx.close()

    # -- o EconomIA fora do ar (o servidor ligado de novo, sem lembrar da lista): ninguém some e nada aparece na tela
    r.api("PUT", "api/settings", {"consumiveis": True})
    eco.shutdown()
    eco.server_close()
    raiz = r.app.root
    r.app.stop(clean=False)
    r.start(search=False, env=ambiente, root=raiz)
    ctx, pg = await r.page(b, "c390", "light")
    async with pg.expect_response("**/api/economia/na-lista") as resp:
        await r.open(pg, "#/", "#home-cons")
    r.eq(await (await resp.value).json(), {"na_lista": [], "na_lista_todos": False}, "sem o EconomIA, a resposta é nenhum")
    await pg.wait_for_timeout(300)
    r.eq([(await pg.evaluate(VER))["cons"], await pg.locator(".toast").count()], [["Filtro de água da geladeira", "Detergente neutro", "Pilhas do controle", "Sabão em pó"], 0],
         "o EconomIA fora do ar: todos na tela, sem aviso de erro")
    await ctx.close()
    await b.close()


async def _com_gerencia(rota):
    """O estado de verdade, com o GerencIA ligado (uma conta e uma categoria inventadas)."""
    resp = await rota.fetch()
    d = await resp.json()
    d["gerencia"] = {"ligado": True, "contas": [{"id": "banco-sol", "nome": "Banco Sol", "cartao": True}], "categorias": [{"id": "mercado", "nome": "Mercado"}]}
    await rota.fulfill(response=resp, json=d)


main("agora", body)
