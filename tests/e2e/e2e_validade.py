"""1.226.0, IN-R46 (a validade de um consumível): «vence em 30/12», com «faltam 5 dias» embaixo, e «venceu em 20/12» no Agora e nos
Consumíveis, junto do que está acabando; vale a data que vem antes, o Dura até ou a validade. O campo Validade no Editar, com os atalhos e a Outra data; o Comprei
hoje tira a da embalagem antiga, e o Desfazer devolve; a ficha, o Buscar, o Vencimento, os Gráficos e o Relatório. Itens e datas
inventados, contados do dia de hoje. O código da embalagem está no e2e_validade_codigo.py."""
import os
from calendar import monthrange
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from e2e_lib import OVERFLOW, SIZES, main

SIZES.update(c390=(390, 844, True))
# cada linha: o nome, a data, o que está embaixo dela, o que o toque nela muda e os botões da compra e da duração
LINHAS = """(raiz) => [...document.querySelectorAll(raiz + ' li.ia-li')].map((li) => { const t = (s) => li.querySelector(s)?.textContent.trim() || '';
  return [t('.nm'), t('.iv-btn .val'), t('.iv-btn .qty'), li.querySelector('.iv-btn')?.dataset.act || '', [...li.querySelectorAll('.iacts .ia-b')].filter((b) => b.offsetParent).map((b) => b.dataset.act).filter((a) => /^dur-|comprei/.test(a)).join(' ')]; })"""
CAMPO = """[document.querySelector('[name=valEsc]:checked').value, document.querySelector('[data-val-l]').textContent, document.querySelector('#f-lote-f').hidden ? '' : document.querySelector('#f-lote').value]"""
AVISO = ".toast"
# os consumíveis com a data por cima do nome (numa tela de 320 px, a palavra comprida passa para a segunda linha)
COBERTOS = """[...document.querySelectorAll('.mscreen.cons li.ia-li')].filter((li) => { const d = li.querySelector('.iv-btn .val'), r = document.createRange();
  if (!d) return false; r.selectNodeContents(li.querySelector('.nm')); return [...r.getClientRects()].some((x) => x.right > d.getBoundingClientRect().left); }).map((li) => li.querySelector('.nm').textContent.trim())"""


async def body(r, p):
    hoje = datetime.now(ZoneInfo(os.environ.get("TZ") or "America/Sao_Paulo")).date()

    def iso(n):
        return (hoje + timedelta(days=n)).isoformat()

    def br(d, ano=False):
        return d.strftime("%d/%m/%Y" if ano or d.year != hoje.year else "%d/%m")

    def em(n):
        return br(hoje + timedelta(days=n))

    def meses(n):
        a, m = divmod(hoje.month - 1 + n, 12)
        return date(hoje.year + a, m + 1, min(hoje.day, monthrange(hoje.year + a, m + 1)[1]))

    r.start(search=False, env={"INV_HOJE": hoje.isoformat()})
    r.api("PUT", "api/settings", {"consumiveis": True})
    r.api("POST", "api/rooms", {"kind": "consumiveis"})

    def cons(nome, dur=0, ha=0, **mais):
        return r.api("POST", "api/items", {"room": "consumiveis", "name": nome, "cat": "c-despensa", "_restore": True, **({"valAt": f"{iso(-20)}T08:00:00"} if mais else {}), **mais,
                                           **({"dur": dur, "durAt": f"{iso(-ha)}T08:00:00"} if dur else {})})["item"]["id"]

    def item(k):
        return next(i for i in r.data()["items"] if i["id"] == k)
    filtro = cons("Filtro de água", 30, 40)
    protetor = cons("Protetor solar", validade=iso(-5), lote="P91")
    iogurte = cons("Iogurte natural", 30, validade=iso(1))
    arroz = cons("Arroz", 3, validade=iso(200))
    leite = cons("Leite em pó", 60, validade=iso(5), lote="L20")
    cons("Azeite", validade=iso(300))
    cons("Desengordurante", validade=iso(800))
    cons("Esponja de aço")
    tudo = "dur-menos dur-mais linha-comprei"
    agora = [["Filtro de água", f"acabou em {em(-10)}", "1 mês", "linha-dur", tudo], ["Protetor solar", f"venceu em {em(-5)}", "", "linha-val", "linha-comprei"],
             ["Iogurte natural", f"vence em {em(1)}", "falta 1 dia", "linha-val", "linha-comprei"], ["Arroz", f"até {em(3)}", "3 dias", "linha-dur", tudo],
             ["Leite em pó", f"vence em {em(5)}", "faltam 5 dias", "linha-val", "linha-comprei"]]
    b = await r.browser(p)

    # -- o Agora e os Consumíveis, em três larguras
    for size, scheme in (("c390", "light"), ("estreito", "dark"), ("pc", "light")):
        tag = f"[{size} {scheme}]"
        ctx, pg = await r.page(b, size, scheme)
        await r.open(pg, "#/", "#home-cons .iacts")
        r.eq(await pg.evaluate(LINHAS, "#home-cons"), agora, f"{tag} no Agora, do que passou há mais tempo ao que vence por último")
        r.eq([(await pg.text_content("#home-cons .cnt")).strip(), (await pg.locator("#tabbar .badge, #side .side-badge").first.text_content()).strip()], ["5", "5"], f"{tag} o vencido entra no número")
        r.eq(await pg.get_attribute(f'#home-cons .iv-btn[data-id="{leite}"]', "aria-label"), "Alterar validade de Leite em pó", f"{tag} o nome do toque na data")
        r.check(await pg.locator(f'#home-cons .iv-btn[data-id="{protetor}"] .val.fim').count() == 1, f"{tag} o vencido em vermelho")
        r.check(await pg.evaluate(OVERFLOW), f"{tag} o Agora cabe")
        await r.shot(pg, f"agora-{size}")
        await r.open(pg, "#/consumiveis", ".mscreen.cons .ia-li")
        await pg.click('.agrupar [data-v="vence"]')
        await pg.wait_for_function("() => document.querySelector('.mscreen.cons li.ia-li .nm').textContent.trim() === 'Filtro de água'")
        linhas = await pg.evaluate(LINHAS, ".mscreen.cons")
        r.eq(linhas[:5], agora, f"{tag} nos Consumíveis, a mesma data e os mesmos botões, na mesma ordem")
        r.eq(linhas[5:], [["Azeite", f"vence em {em(300)}", "", "linha-val", "linha-comprei"], ["Desengordurante", f"vence em {em(800)}", "", "linha-val", "linha-comprei"], ["Esponja de aço", "", "", "", ""]], f"{tag} longe, o dia; sem data, sem o Comprei hoje")
        r.eq((await pg.locator(".mscreen.cons :is(h2, h3, .gh-n, .cg-n)", has_text="Já acabou ou venceu").count()) > 0, True, f"{tag} o grupo diz que há o que venceu")
        r.check(await pg.evaluate(OVERFLOW), f"{tag} os Consumíveis cabem")
        r.eq(await pg.evaluate(COBERTOS), [], f"{tag} a data não cobre nenhum nome")
        await ctx.close()

    # -- no Editar: a data, os atalhos, a Outra data e o Sem validade
    ctx, pg = await r.page(b, "c390", "light")

    async def salva():
        await pg.click('dialog.modal [data-ed="save"]')
        await pg.wait_for_selector("dialog.modal", state="detached")
    await r.open(pg, "#/consumiveis", ".mscreen.cons .ia-li")
    await pg.click(f'.mscreen.cons .iv-btn[data-id="{leite}"]')
    await pg.wait_for_selector("#f-val-f:not(.shut)")
    await pg.wait_for_function("() => { const x = document.querySelector('#f-val-f').getBoundingClientRect(); return x.top >= 0 && x.bottom <= innerHeight; }")
    r.eq(await pg.evaluate(CAMPO), ["outra", br(hoje + timedelta(days=5), True), "L20"], "o toque na data abre o Editar na Validade, com a data e o lote")
    r.eq(await pg.evaluate("[...document.querySelectorAll('#f-val-f .chip')].map((x) => x.textContent.trim())"),
         ["Sem validade", "Em 1 mês", "Em 6 meses", "Em 1 ano", "Em 2 anos", br(hoje + timedelta(days=5), True)], "os atalhos e a data")
    await pg.click('#f-val-f .chip:has(input[value="6"])')
    r.eq((await pg.evaluate(CAMPO))[:2], ["6", "Outra data"], "o atalho marcado; a Outra data sem data")
    await salva()
    r.eq(item(leite)["validade"], meses(6).isoformat(), "gravou daqui a 6 meses")
    r.eq((await pg.evaluate(LINHAS, ".mscreen.cons"))[-1][0] != "", True, "a lista se refez")
    await r.open(pg, f"#/i/{leite}", '[data-slot="validade"]')
    r.eq([(await pg.text_content('[data-slot="validade"]')).strip(), (await pg.text_content('[data-slot="lote"]')).strip()], [br(meses(6), True), "L20"], "a ficha mostra a validade e o lote")
    await pg.click('dialog.sheet [data-act="item-edit"].primary')
    await pg.wait_for_selector("#f-val-f")
    r.eq((await pg.evaluate(CAMPO))[:2], ["outra", br(meses(6), True)], "ao abrir de novo, a data")
    outro = meses(6).replace(day=15 if meses(6).day != 15 else 16)
    await pg.click("#f-val-f [data-val-outra]")
    await pg.wait_for_selector("#f-val-f [data-val-cal] .tcal-d")
    r.eq(await pg.locator(f'#f-val-f .tcal-d.on[data-day="{meses(6).isoformat()}"]').count(), 1, "a Outra data abre o mês da data gravada")
    await pg.click(f'#f-val-f .tcal-d[data-day="{outro.isoformat()}"]')
    r.eq([await pg.is_hidden("#f-val-f [data-val-cal]"), await pg.evaluate(CAMPO)], [True, ["outra", br(outro, True), "L20"]], "o dia escolhido fica no botão, e o mês fecha")
    await pg.fill("#f-lote", "L21")
    await salva()
    r.eq([item(leite)[k] for k in ("validade", "lote")], [outro.isoformat(), "L21"], "gravou o dia e o lote")
    await pg.click('dialog.sheet [data-act="item-edit"].primary')
    await pg.click('#f-val-f .chip:has(input[value=""])')
    await pg.fill("#f-lote", "")
    await salva()
    r.eq([item(leite).get(k) for k in ("validade", "lote", "valAt")], [None] * 3, "o Sem validade tira")
    await pg.wait_for_function("() => !document.querySelector('dialog.sheet [data-slot=\"validade\"]')")
    r.api("PUT", f"api/items/{leite}", {"validade": iso(5), "lote": "L20"})
    for k, n, fim in ((leite, 5, "faltam 5 dias"), (protetor, -5, "venceu")):
        await r.open(pg, f"#/i/{k}", '[data-slot="validade"]')
        r.eq((await pg.text_content('[data-slot="validade"]')).strip(), f"{br(hoje + timedelta(days=n), True)} · {fim}", f"na ficha, {fim}")

    # -- o − e o + são da duração: somem quando a validade passa a vir antes, mas só depois do último toque
    pao = cons("Pão de forma", 2, validade=iso(3))
    await r.open(pg, "#/", "#home-cons .iacts")
    linha = next(x for x in await pg.evaluate(LINHAS, "#home-cons") if x[0] == "Pão de forma")
    r.eq(linha, ["Pão de forma", f"até {em(2)}", "2 dias", "linha-dur", tudo], "antes, a duração")
    for _ in range(2):
        await pg.click(f'#home-cons [data-act="dur-mais"][data-id="{pao}"]')
    linha = next(x for x in await pg.evaluate(LINHAS, "#home-cons") if x[0] == "Pão de forma")
    r.eq(linha, ["Pão de forma", f"vence em {em(3)}", "faltam 3 dias", "linha-val", tudo], "a validade veio para a frente; os botões ficam debaixo do dedo")
    await pg.locator(AVISO, has_text="Pão de forma: 4 dias").wait_for()
    linha = next(x for x in await pg.evaluate(LINHAS, "#home-cons") if x[0] == "Pão de forma")
    r.eq([linha, item(pao)["dur"]], [["Pão de forma", f"vence em {em(3)}", "faltam 3 dias", "linha-val", "linha-comprei"], 4], "gravado, a linha é a da validade")
    r.api("PUT", f"api/items/{pao}", {"validade": iso(0)})
    await r.open(pg, "#/consumiveis", ".mscreen.cons .ia-li")
    linha = next(x for x in await pg.evaluate(LINHAS, ".mscreen.cons") if x[0] == "Pão de forma")
    r.eq(linha[1:3], [f"vence em {em(0)}", "é hoje"], "no dia")
    r.api("DELETE", f"api/items/{pao}")

    # -- o Comprei hoje: a validade e o lote da embalagem antiga saem; o Desfazer devolve
    await r.open(pg, "#/", "#home-cons .iacts")
    antes = item(protetor)
    await pg.click(f'#home-cons [data-act="linha-comprei"][data-id="{protetor}"]')
    t = pg.locator(AVISO, has_text="Compra registrada: Protetor solar")
    await t.wait_for()
    r.eq((await t.inner_text()).split("\n")[0].strip().endswith("Protetor solar"), True, "sem duração, o aviso não diz até quando")
    r.eq([item(protetor).get(k) for k in ("validade", "lote", "valAt")], [None] * 3, "a validade e o lote da embalagem antiga saíram")
    await pg.wait_for_function("() => document.querySelectorAll('#home-cons li').length === 4")
    await t.locator("button", has_text="Desfazer").click()
    await pg.wait_for_function("() => document.querySelectorAll('#home-cons li').length === 5")
    r.eq({k: item(protetor)[k] for k in ("validade", "lote", "valAt")}, {k: antes[k] for k in ("validade", "lote", "valAt")}, "o Desfazer devolve a validade, o lote e a data deles")

    # -- alterado noutro aparelho com o Editar aberto: o Carregar a versão atual traz tudo do consumível, e o Salvar não o desfaz
    await r.open(pg, "#/consumiveis", ".mscreen.cons .ia-li")
    await pg.click(f'.mscreen.cons .iv-btn[data-id="{iogurte}"]')
    await pg.wait_for_selector("#f-val-f")
    r.api("PUT", f"api/items/{iogurte}", {"dur": 90, "usedIn": ["cozinha"], "validade": iso(40), "lote": "Y7", "name": "Iogurte de morango"})
    await pg.click('dialog.modal [data-ed="save"]')
    await pg.wait_for_selector('[data-ed="theirs"]')
    await pg.click('[data-ed="theirs"]')
    r.eq([await pg.input_value("#f-name"), await pg.input_value('[name="dur"]:checked'), await pg.evaluate(CAMPO)],
         ["Iogurte de morango", "90", ["outra", br(hoje + timedelta(days=40), True), "Y7"]], "o nome, a duração, a validade e o lote de agora")
    await salva()
    r.eq({k: item(iogurte)[k] for k in ("dur", "usedIn", "validade", "lote")}, {"dur": 90, "usedIn": ["cozinha"], "validade": iso(40), "lote": "Y7"}, "e o Salvar guarda os de agora")
    r.api("PUT", f"api/items/{iogurte}", {"validade": iso(1), "dur": 30, "lote": ""})

    # -- o Buscar acha pelo lote; os Gráficos e o Relatório dizem a mesma data
    await r.open(pg, "#/buscar?q=l20", "#view .ilist .nm")
    r.eq(await pg.evaluate("[...document.querySelectorAll('#view .ilist .nm')].map((e) => e.textContent.trim())"), ["Leite em pó"], "o Buscar acha pelo lote")
    await r.open(pg, "#/graficos", ".kpis, .graf")
    r.check("2 consumíveis já acabaram ou venceram: hora de comprar de novo." in " ".join((await pg.text_content("#view")).split()), "nos Gráficos, O que acaba e quando")
    await r.open(pg, "#/relatorio?itens=1", ".report")
    if not await pg.locator(".rep-cons-sec").count():
        await pg.evaluate("[...document.querySelectorAll('#view label')].find((l) => /consumíveis/i.test(l.textContent))?.click()")
        await pg.wait_for_selector(".rep-cons-sec")
    rel = await pg.evaluate("[...document.querySelectorAll('.rep-cons-sec tbody tr')].map((tr) => [tr.querySelector('.n, .nm, td:nth-child(2)').textContent.trim(), tr.querySelector('td.v').textContent.trim()])")
    fim = {n.split("\n")[0]: v for n, v in rel}
    achei = lambda nome: next((v for n, v in fim.items() if n.startswith(nome)), None)  # noqa: E731
    r.eq([achei("Protetor solar"), achei("Leite em pó"), achei("Arroz")], [f"–venceu em {em(-5)}", f"2 mesesvence em {em(5)}", f"3 diasaté {em(3)}"], "no Relatório, sempre o dia")
    await ctx.close()


if __name__ == "__main__":
    main("validade", body)
