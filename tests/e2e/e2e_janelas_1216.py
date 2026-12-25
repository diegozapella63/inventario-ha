"""1.216.0 (a revisão final), as janelas e os cartões: o pé de toda janela com os botões do mesmo tamanho, na largura toda, com o
ícone e o nome; o cômodo do Mover e a categoria do Identificar em botões; o Tirar do cômodo em vermelho e o Capa igual aos outros
botões de escolha; as quatro abas das Configurações inteiras no celular, só com o texto; a aba aberta das Pesquisas da IA à vista;
o mesmo respiro em cima e embaixo de cada cartão; a palavra procurada com a cor de ler. Tudo com dados inventados."""
import e2e_lib
from e2e_lib import OVERFLOW, adicionar, main

e2e_lib.SIZES.update(c390=(390, 844, True), c600=(600, 900, True), t1000=(1000, 800, False))
CELS = ("estreito", "c390")
# o pé da janela de cima: os botões à vista, o tamanho de cada um e o que sobra dos lados
PE = """() => { const d = [...document.querySelectorAll('dialog[open]')].at(-1), f = d.querySelector('.dlg-f'), s = getComputedStyle(f), q = f.getBoundingClientRect(), r = (b) => b.getBoundingClientRect();
  const bs = [...f.children].filter((b) => b.getClientRects().length);
  return { nomes: bs.map((b) => b.textContent.trim() || '(' + b.getAttribute('aria-label') + ')'), larguras: bs.map((b) => Math.round(r(b).width)), alturas: [...new Set(bs.map((b) => Math.round(r(b).height)))],
    linhas: new Set(bs.map((b) => Math.round(r(b).top))).size, esq: Math.round(r(bs[0]).left - q.left - parseFloat(s.paddingLeft)),
    dir: Math.round(q.right - parseFloat(s.paddingRight) - Math.max(...bs.map((b) => r(b).right))),
    semIcone: bs.filter((b) => !b.querySelector('svg') || !b.querySelector('svg').getClientRects().length).length,
    cortados: bs.filter((b) => b.scrollWidth > b.clientWidth + 1 || b.scrollHeight > b.clientHeight + 1).map((b) => b.textContent.trim()) }; }"""
# a janela que ainda sobe é medida menor do que é (1.223.0: sem a linha do pé, que anda com a rolagem e nunca acaba)
PARADA = "() => Promise.allSettled([...document.querySelectorAll('dialog[open]')].flatMap((d) => d.getAnimations({ subtree: true })).filter((a) => a.animationName !== 'pe-linha').map((a) => a.finished))"
ABAS = """() => { const b = document.querySelector('.more-tabs'), q = b.getBoundingClientRect(), ts = [...b.querySelectorAll('[role=tab]')], s = b.querySelector('[aria-selected="true"]').getBoundingClientRect();
  return { icones: ts.filter((t) => t.querySelector('.ic').getClientRects().length).length, letra: [...new Set(ts.map((t) => getComputedStyle(t).fontSize))].join(), rola: b.scrollWidth > b.clientWidth + 1,
    cortadas: ts.filter((t) => t.scrollWidth > t.clientWidth + 1).length, aVista: s.left >= q.left - 1 && s.right <= q.right + 1, n: ts.length }; }"""
# em cada cartão aberto: o espaço em cima da primeira coisa à vista e o que fica embaixo da última (as letras contam, não a caixa delas)
RESPIRO = """() => [...document.querySelectorAll('#view .panel')].filter((c) => c.offsetParent && !c.classList.contains('fechada')).map((c) => { const q = c.getBoundingClientRect(); let a = 1e9, z = -1e9;
  const soma = (r) => { if (r.width > 2 && r.height > 2) { a = Math.min(a, r.top); z = Math.max(z, r.bottom); } };
  const anda = (n) => { for (const x of n.childNodes) {
    if (x.nodeType === 3) { if (x.textContent.trim()) { const g = document.createRange(); g.selectNode(x); for (const r of g.getClientRects()) soma(r); } continue; }
    if (x.nodeType !== 1 || !x.getClientRects().length || x.matches('select.fora, .sr, .sr-only') || (x.checkVisibility && !x.checkVisibility())) continue;
    const s = getComputedStyle(x), pinta = x.matches('svg, button, input, textarea, summary, .switch') || s.backgroundColor !== 'rgba(0, 0, 0, 0)' || (parseFloat(s.borderBottomWidth) > 0 && s.borderBottomStyle !== 'none');
    if (pinta) soma(x.getBoundingClientRect()); if (!x.matches('svg')) anda(x); } };
  anda(c); return [c.id || c.querySelector('h2').textContent.trim(), Math.round(a - q.top), Math.round(q.bottom - z)]; })"""


async def pe(r, pg, tag, nomes, so_icone=False):
    """O pé da janela de cima: os botões na ordem, com o ícone, numa linha só, do mesmo tamanho, até as bordas."""
    await pg.evaluate(PARADA)
    m = await pg.evaluate(PE)
    r.eq(m["nomes"], nomes, f"{tag}: os botões do pé")
    larg = m["larguras"][1:] if so_icone else m["larguras"]
    r.check(m["linhas"] == 1 and m["alturas"] == [50] and max(larg) - min(larg) <= 1 and abs(m["esq"]) <= 1 and abs(m["dir"]) <= 1, f"{tag}: do mesmo tamanho, numa linha, na largura toda da janela ({m})")
    r.check(not m["semIcone"] and not m["cortados"] and (not so_icone or m["larguras"][0] == 58), f"{tag}: com o ícone, e o nome inteiro")


async def janelas(r, b):
    for tam, tema in (("estreito", "dark"), ("c390", "light"), ("t1000", "light"), ("pc", "dark")):
        ctx, pg = await r.page(b, tam, tema)
        tag = f"[{tam} {tema}]"
        await r.open(pg, "#/i/sal-002", "dialog.sheet h1")
        await pe(r, pg, f"{tag} a ficha", ["Mover", "Duplicar", "Editar"])
        # o Mover: os cômodos em botões, com o de agora marcado, como no cadastro
        await pg.click('dialog.sheet [data-act="item-move"]')
        await pg.wait_for_selector("#mv-room-g .pk")
        await pe(r, pg, f"{tag} o Mover", ["Mover"])
        r.eq([(await pg.text_content("#mv-room-l")).strip(), [t.strip() for t in await pg.locator('#mv-room-g .pk[aria-pressed="true"]').all_inner_texts()]], ["Para o cômodo", ["Sala de estar"]], f"{tag} o Mover: o cômodo de agora marcado")
        r.eq(await pg.locator("#mv-room-g .pk").count(), await pg.locator("#mv-room option").count(), f"{tag} o Mover: um botão para cada cômodo")
        await pg.locator("#mv-room-g .pk", has_text="Cozinha").click()
        r.eq([await pg.input_value("#mv-room"), [t.strip() for t in await pg.locator("#mv-room-g .pk.on").all_inner_texts()]], ["cozinha", ["Cozinha"]], f"{tag} o Mover: um toque escolhe")
        r.check(await pg.evaluate(OVERFLOW), f"{tag} o Mover: nada passa da largura")
        await r.shot(pg, f"mover-{tam}")
        await pg.click("dialog.modal .dlg-h [data-x]")
        if await pg.locator("dialog.sair[open]").count():  # mudou o cômodo sem mover: pergunta
            await pe(r, pg, f"{tag} Salvar as mudanças?", ["Descartar", "Salvar"])
            await pg.click('dialog.sair [data-r="descartar"]')
        await pg.wait_for_selector("dialog.modal", state="detached")
        # o Identificar com IA: a dica com o nome dela, a categoria em botões e o Salvar
        await pg.click('dialog.sheet [data-act="item-identificar"]')
        await pg.wait_for_selector("#id-cat-g .pk", timeout=15000)
        await pe(r, pg, f"{tag} o Identificar", ["Salvar"])
        r.eq([(await pg.text_content('label[for="id-dica"]')).strip(), await pg.locator("#id-cat-g .pk").count(), await pg.locator("#id-cat-g .pk.on").count()], ["Dica para a IA", await pg.locator("#id-cat option").count(), 1], f"{tag} o Identificar: a dica com o nome em cima, e a categoria marcada entre todas")
        await pg.locator("#id-cat-g .pk", has_text="Livros").click()
        r.eq(await pg.input_value("#id-cat"), "livros", f"{tag} o Identificar: um toque escolhe a categoria")
        r.check(await pg.evaluate(OVERFLOW), f"{tag} o Identificar: nada passa da largura")
        await r.shot(pg, f"identificar-{tam}")
        await r.open(pg, "#/i/sal-007", "dialog.sheet h1")
        await pg.click('dialog.sheet [data-act="item-edit"].primary')
        await pg.wait_for_selector("#f-name")
        await pe(r, pg, f"{tag} o Editar", ["(Apagar)", "Salvar"], so_icone=True)
        await pg.click('dialog.modal [data-ed="delete"]')
        await pg.wait_for_selector('dialog[open] [data-r="1"]')
        await pe(r, pg, f"{tag} a confirmação", ["Cancelar", "Apagar"])
        await pg.click('dialog[open] [data-r="0"]')
        await r.open(pg, "#/c/escritorio", "#zones .irow")
        await adicionar(pg)
        await pg.wait_for_selector("#f-name")
        await pe(r, pg, f"{tag} o Novo item", ["Adicionar e abrir outro", "Adicionar"])
        for hash_, toque, nome, botoes in (("#/categorias", '#p-cats .catrow[data-cat="livros"]', "Editar categoria", ["(Apagar)", "Salvar"]), ("#/categorias", '#p-cats .catrow[data-cat="eletronicos"]', "Editar categoria", ["Salvar"]),
                                           ("#/comodos", '[data-act="room-edit"][data-room="sala"]', "Editar cômodo", ["(Apagar cômodo)", "Salvar"])):
            await r.open(pg, hash_, toque)
            await pg.click(toque)
            await pg.wait_for_selector("dialog.modal .dlg-f .btn")
            r.eq((await pg.text_content("dialog.modal .dlg-h h2")).strip(), nome, f"{tag} o nome da janela")
            await pe(r, pg, f"{tag} {nome}", botoes, so_icone=len(botoes) > 1)
        # as fotos do cômodo: o Capa é um botão de escolha, e o que apaga é vermelho
        cor = await pg.evaluate("""() => { const c = document.querySelector('.rph [data-re="cover"][aria-pressed="true"]'), o = document.querySelector('.rph [data-re="cover"][aria-pressed="false"]'), g = getComputedStyle, k = document.createElement('button');
          k.className = 'chip'; k.setAttribute('aria-pressed', 'true'); c.parentElement.append(k); const cheio = g(k).backgroundColor; k.remove();
          return [c.textContent.trim(), g(c).backgroundColor === cheio, o && o.textContent.trim(), o && g(o).backgroundColor !== cheio, [...document.querySelectorAll('.rph [data-re="rm"]')].every((x) => x.classList.contains('danger'))]; }""")
        r.eq(cor, ["Capa", True, "Usar como capa", True, True], f"{tag} as fotos do cômodo: o Capa na cor do app, os outros sem cor e a lixeira em vermelho")
        await r.open(pg, "#/c/sala", ".strip")
        await pg.locator(".strip button, .strip a").first.click()
        await pg.wait_for_selector("dialog.viewer[open] [data-v='remove']")
        r.eq(await pg.evaluate("() => { const b = document.querySelector('dialog.viewer [data-v=\"remove\"]'); return [b.textContent.trim(), b.classList.contains('danger'), b.querySelector('use').getAttribute('href')]; }"), ["Tirar do cômodo", True, "#i-trash"], f"{tag} a foto grande: o Tirar do cômodo em vermelho, com a lixeira")
        await ctx.close()


async def abas(r, b):
    for tam in ("estreito", "c390", "c600", "tablet", "pc"):
        ctx, pg = await r.page(b, tam, "dark")
        cel = tam in CELS + ("c600",)
        for aba in ("integracoes", "opcoes"):
            await r.open(pg, f"#/config/{aba}", ".more-tabs")
            m = await pg.evaluate(ABAS)
            r.eq([m["n"], m["icones"], m["rola"], m["cortadas"], m["aVista"]], [4, 0 if cel else 4, False, 0, True], f"[{tam}] Configurações: as quatro abas inteiras, {'só com o texto' if cel else 'com o ícone'} ({m})")
            r.check(m["letra"] == "13px" if cel else m["letra"] != "13px", f"[{tam}] a letra das abas ({m['letra']})")
        await r.shot(pg, f"abas-{tam}")
        # as das Pesquisas da IA ficam com o ícone, e a aberta fica à vista (a última começava fora da tela)
        for aba in ("novidades", "pareceres"):
            await r.open(pg, f"#/pesquisas/{aba}", ".more-tabs")
            await pg.wait_for_function("() => { const b = document.querySelector('.more-tabs'), q = b.getBoundingClientRect(), s = b.querySelector('[aria-selected=\"true\"]').getBoundingClientRect(); return s.left >= q.left - 1 && s.right <= q.right + 1; }", timeout=3000)
            m = await pg.evaluate(ABAS)
            r.check(m["aVista"] and m["icones"] == m["n"], f"[{tam}] Pesquisas da IA, {aba}: a aba aberta à vista, com os ícones ({m})")
        await ctx.close()


async def cartoes(r, b):
    for tam, tema in (("c390", "light"), ("estreito", "dark")):
        ctx, pg = await r.page(b, tam, tema)
        ruins, n = [], 0
        for tela in ("#/config/integracoes", "#/config/dados", "#/config/aparencia", "#/config/opcoes", "#/pesquisas/novidades", "#/pesquisas/recursos", "#/pesquisas/mercado", "#/pesquisas/pareceres", "#/categorias"):
            await r.open(pg, tela)
            await pg.wait_for_function("() => !document.querySelector('#view .skeleton')", timeout=10000)
            ms = await pg.evaluate(RESPIRO)
            n += len(ms)
            ruins += [(tela, *m) for m in ms if abs(m[1] - m[2]) > 7]
        r.check(n > 25 and not ruins, f"[{tam} {tema}] {n} cartões com o mesmo espaço em cima e embaixo ({ruins})")
        await ctx.close()


async def realce(r, b):
    """A palavra procurada: a letra é a cor de ler do tema (a do botão verde ou a de uma linha apagada não se lia no fundo do realce)."""
    for tema in ("dark", "light"):
        ctx, pg = await r.page(b, "c390", tema)
        await r.open(pg, "#/config/dados", 'input[data-busca="config"]')
        await pg.fill('#view input[data-busca="config"]', "backup")
        await pg.wait_for_function("() => window.CSS && CSS.highlights && CSS.highlights.get('busca-rapida') && CSS.highlights.get('busca-rapida').size > 1", timeout=5000)
        m = await pg.evaluate("""() => { const p = document.createElement('i'); p.style.color = 'var(--ink)'; document.body.append(p); const ink = getComputedStyle(p).color; p.remove();
          return [ink, [...new Set([...document.querySelectorAll('#view .btn, #view p, #view h2')].filter((e) => e.getClientRects().length).map((e) => getComputedStyle(e, '::highlight(busca-rapida)').color))]]; }""")
        r.eq(m[1], [m[0]], f"[{tema}] a palavra procurada com a mesma cor de ler no botão verde, na frase e no título")
        await r.shot(pg, f"realce-{tema}")
        await ctx.close()


async def body(r, p):
    r.start()
    b = await r.browser(p)
    await janelas(r, b)
    await abas(r, b)
    await cartoes(r, b)
    await realce(r, b)
    await b.close()


main("janelas_1216", body)
