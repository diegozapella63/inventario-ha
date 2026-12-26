"""1.216.0 (a revisão da primeira versão), a Nota fiscal com o servidor de verdade: o IMEI que a loja escreve no nome do produto não
entra; o consumível que a casa já tem (pelo nome ou pelo código de barras) é renovado em vez de entrar repetido, e a chave da
linha desligada cria outro; a mesma nota lida de novo diz quando entrou, com tudo desmarcado. As palavras da janela e do menu
Adicionar, as escolhas marcadas iguais às outras, o nome comprido do produto inteiro e a frase do gasto que não entrou no
GerencIA. Loja, produtos, códigos e valores inventados."""
import json
import os
import re
import tempfile
from datetime import date

import e2e_lib
from e2e_lib import INV_FAKE, main

e2e_lib.SIZES.update(c360=(360, 780, True), c390=(390, 844, True), t1000=(1000, 800, False))
IMEI = "352099001761481"  # inventado, com o último dígito certo
EAN = "7891000200308"
CHAVE = "43261112345678000195550010000123451123456787"
LONGO = "MANGUEIRA DE JARDIM TRANCADA 30 METROS COM ESGUICHO REGULAVEL E SUPORTE DE PAREDE"
PRODUTOS = [("CAFE TORRADO 500G", "", 1, 18.9), ("SABON NEUTRO 90G", EAN, 2, 3.5), (f"CELULAR LUA G85 PRETO IMEI {IMEI}", "", 1, 1899.9),
            ("LEITE INTEGRAL 1L", "", 3, 5.2), (LONGO, "", 1, 89.9)]


def xml(itens, chave=CHAVE):
    det = "".join(f'<det nItem="{i}"><prod><cProd>{i}</cProd><cEAN>{e or "SEM GTIN"}</cEAN><xProd>{n}</xProd><NCM>00000000</NCM><uCom>UN</uCom><qCom>{q}</qCom>'
                  f'<vUnCom>{v}</vUnCom><vProd>{q * v:.2f}</vProd></prod></det>' for i, (n, e, q, v) in enumerate(itens, 1))
    total = sum(q * v for _, _, q, v in itens)
    return (f'<nfeProc xmlns="http://www.portalfiscal.inf.br/nfe"><NFe><infNFe Id="NFe{chave}"><ide><dhEmi>2026-11-03T10:00:00-03:00</dhEmi><nNF>12345</nNF>'
            f'<mod>55</mod></ide><emit><xNome>Loja da Praca</xNome></emit>{det}<total><ICMSTot><vNF>{total:.2f}</vNF></ICMSTot></total></infNFe></NFe></nfeProc>')


# cada linha: o nome, marcada, com a chave do renovar à vista (e ligada), o texto dela, o Quando repor à vista e o selo Já entrou
LINHAS = """() => [...document.querySelectorAll('dialog[open] .nfce-li')].map((l) => { const v = (e) => !!e && e.getClientRects().length > 0, t = l.querySelector('.nfce-tem');
  return [l.querySelector('.nfce-nome').value, l.querySelector('.nfce-chk').checked, v(t) ? [t.innerText.trim(), t.querySelector('input').checked] : null,
    v(l.querySelector('.nfce-dur')), /Já entrou/.test(l.querySelector('.nfce-meta').innerText)]; })"""
# o que tem de caber: as três escolhas e a chave com 50 px, o nome inteiro, os ícones à vista, nada fora da linha
MEDE = """() => { const d = document.querySelector('dialog[open]'), out = [], v = (e) => e.getClientRects().length > 0;
  for (const l of d.querySelectorAll('.nfce-li')) { const L = l.getBoundingClientRect();
    for (const e of l.querySelectorAll('.nfce-dest, .nfce-dur, .nfce-tem, .nfce-nome')) { if (!v(e)) continue; const r = e.getBoundingClientRect(), n = e.className.split(' ').slice(-2).join('.');
      if (r.left < L.left - 0.5 || r.right > L.right + 0.5) out.push([n, 'fora da linha']);
      if (e.scrollWidth > e.clientWidth + 1) out.push([n, 'cortado']);
      if (e.matches('.nfce-nome') ? e.scrollHeight > e.clientHeight + 1 : Math.abs(r.height - 50) > 0.6) out.push([n, r.height, e.scrollHeight, e.clientHeight]); }
    for (const b of l.querySelectorAll('.nfce-dest')) { const s = b.querySelector('svg'), t = b.querySelector('span');
      if (!v(s)) out.push([t.textContent, 'sem o ícone']);
      const rg = document.createRange(); rg.selectNodeContents(t); if (new Set([...rg.getClientRects()].map((x) => Math.round(x.top))).size > 1) out.push([t.textContent, 'quebrou']); } }
  if (d.scrollWidth > d.clientWidth + 1 || document.documentElement.scrollWidth > innerWidth) out.push('sobra para o lado');
  return out; }"""
COR = "(s) => [...document.querySelectorAll('dialog[open] ' + s)].map((e) => getComputedStyle(e).backgroundColor)"


async def ler(pg, arq):
    if not await pg.locator("dialog[open] #nfce-arq").count():
        await pg.evaluate("() => window.INV_T.openCupomFiscal()")
        await pg.wait_for_selector("dialog[open] #nfce-arq", state="attached")
        await pg.wait_for_timeout(300)
    await pg.set_input_files("dialog[open] #nfce-arq", arq)
    await pg.wait_for_selector("dialog[open] .nfce-li")
    await pg.wait_for_timeout(350)


def itens_de(r, comodo):
    return [i for i in r.data()["items"] if i["room"] == comodo]


async def body(r, p):
    inicio = date.today().isoformat()  # a compra conta do relógio de verdade
    r.start(search=False)
    r.app.request("PUT", "api/settings", {"consumiveis": True, "nfce_ignorar": []})
    r.api("POST", "api/rooms", {"kind": "consumiveis"})
    r.api("POST", "api/items", {"room": "consumiveis", "name": "Café Torrado 500g", "dur": 30, "durAt": "2026-10-01T08:00:00", "_restore": True})
    r.api("POST", "api/items", {"room": "consumiveis", "name": "Sabonete da visita", "details": f"2 UN · EAN {EAN} · Loja da Praca"})
    n0 = len(itens_de(r, "consumiveis"))
    pasta = tempfile.mkdtemp()
    arq = os.path.join(pasta, "nota.xml")
    with open(arq, "w", encoding="utf-8") as f:
        f.write(xml(PRODUTOS))
    b = await r.browser(p)

    # -- a conferência: a casa já tem dois; o IMEI saiu do nome; as palavras
    ctx, pg = await r.page(b, "c390", "dark", sem_csp=True)
    await r.por_dentro(pg, "#/", "#view")
    await ler(pg, arq)
    r.check("Tirei o IMEI do nome." in await pg.text_content("#toasts"), "ao ler, a tela diz o que saiu do nome")
    ls = await pg.evaluate(LINHAS)
    r.eq([x[0] for x in ls][2], "Celular Lua G85 Preto", "o nome do celular sem o IMEI")
    r.eq([x[2] for x in ls][:2], [["Você já tem: renovar", True], ["Você já tem: renovar Sabonete da visita", True]],
         "o café pelo nome e o sabonete pelo código de barras: a chave ligada, com o nome do que a casa tem quando é outro")
    r.eq([x[2] for x in ls][2:], [None, None, None], "os outros sem a chave")
    r.eq([x[3] for x in ls], [False, True, False, True, False],
         "o Quando repor some no café (já tem a duração) e fica no sabonete (sem duração)")
    txt = await pg.locator("dialog[open]").inner_text()
    r.eq(re.findall(r"NFC?-e|SEFAZ|dígitos|\bEAN\b|cupom", txt, re.I), [], "nenhuma palavra de contador na conferência")
    pe = pg.locator('dialog[open] .nfce-pe [data-nfce="salvar"]')
    r.eq((await pe.inner_text()).strip(), "Adicionar 3 e renovar 2", "o botão conta os novos e os renovados")
    # desligar a chave: entra outro, com o Quando repor
    await pg.locator('dialog[open] [data-nfce-li="0"] .nfce-tem').click()
    r.eq([(await pg.evaluate(LINHAS))[0][2:4], (await pe.inner_text()).strip()], [[["Você já tem: renovar", False], True], "Adicionar 4 e renovar 1"],
         "a chave desligada: o Quando repor aparece e o botão muda")
    await pg.locator('dialog[open] [data-nfce-li="0"] .nfce-tem').click()
    # escrever o nome de um que a casa já tem mostra a chave na hora, com o cursor no lugar
    nome = pg.locator('dialog[open] [data-nfce-nome="3"]')
    antes = await nome.input_value()
    await nome.fill("café torrado 500G")
    r.eq([(await pg.evaluate(LINHAS))[3][2], await nome.evaluate("(e) => e === document.activeElement")], [["Você já tem: renovar", True], True],
         "o nome escrito igual ao de um da casa: a chave aparece, sem perder o cursor")
    await nome.fill(antes)
    r.eq((await pg.evaluate(LINHAS))[3][2], None, "de volta ao nome da nota: a chave some")

    # -- nada cortado, em cada largura e tema, com as escolhas marcadas na cor cheia
    await ctx.close()
    for size in ("estreito", "c360", "c390", "tablet", "t1000", "pc", "largo"):
        for tema in ("light", "dark"):
            ctx, pg = await r.page(b, size, tema, sem_csp=True)
            await r.por_dentro(pg, "#/", "#view")
            await ler(pg, arq)
            await pg.locator('dialog[open] [data-nfce-li="0"] .nfce-tem').click()  # um com a chave e o Quando repor
            await pg.wait_for_timeout(200)
            r.eq(await pg.evaluate(MEDE), [], f"[{size} {tema}] a conferência: 50 px, os ícones à vista, o nome inteiro, nada fora da linha")
            cheia = await pg.evaluate("() => { const e = document.createElement('i'); e.style.background = 'var(--tag)'; document.querySelector('dialog[open]').append(e); const c = getComputedStyle(e).backgroundColor; e.remove(); return c; }")
            r.eq(set(await pg.evaluate(COR, ".nfce-dest.on")), {cheia}, f"[{size} {tema}] o destino marcado na cor do app, cheia")
            await r.shot(pg, f"conferir-{size}-{tema}")
            await ctx.close()

    # -- gravar: renova os dois, cria os outros; nada com o IMEI
    ctx, pg = await r.page(b, "c390", "light", sem_csp=True)
    await r.por_dentro(pg, "#/", "#view")
    await ler(pg, arq)
    await pg.locator('dialog[open] .nfce-pe [data-nfce="salvar"]').click()
    await pg.wait_for_selector('dialog[open] .nfce-alert.ok', timeout=15000)
    fim = await pg.locator("dialog[open] .nfce-corpo").inner_text()
    r.check("Renovados: 2 consumíveis." in fim and "Adicionados no InventarIA:" in fim, f"o fim diz os novos e os renovados ({fim[:120]!r})")
    r.eq((await pg.locator('dialog[open] .nfce-pe [data-nfce="voltar"]').inner_text()).strip(), "Ler outra nota", "o fim: Ler outra nota")
    cons_d = itens_de(r, "consumiveis")
    cafe = [i for i in cons_d if i["name"] == "Café Torrado 500g"]
    r.eq([len(cafe), str(cafe[0].get("durAt"))[:10] >= inicio, cafe[0].get("dur")], [1, True, 30], "um café só, com a duração contando de hoje")
    r.eq(len([i for i in cons_d if "sabon" in i["name"].lower()]), 1, "um sabonete só")
    r.check(len(cons_d) > n0, "o que a casa não tinha entrou")
    r.check(IMEI not in json.dumps(r.data(), ensure_ascii=False), "o IMEI não está em nenhum item")
    cache = r.app.path("data", "nfce_cache.json")
    r.check(os.path.exists(cache) and IMEI not in open(cache, encoding="utf-8").read(), "nem na nota guardada")

    # -- a mesma nota de novo: diz quando entrou, tudo desmarcado, com o selo
    await pg.locator('dialog[open] .nfce-pe [data-nfce="voltar"]').click()
    await ler(pg, arq)
    aviso = (await pg.locator("dialog[open] .nfce-alert").first.inner_text()).strip()
    r.check(re.fullmatch(r"Esta nota já entrou em \d\d/\d\d/\d{4}\. Marque só o que faltou\.", aviso), f"a mesma nota lida de novo diz quando entrou ({aviso})")
    ls = await pg.evaluate(LINHAS)
    r.eq([{x[1] for x in ls}, {x[4] for x in ls}], [{False}, {True}], "nada marcado, e cada linha com o selo Já entrou")
    r.eq([(await pe_txt(pg)), await pg.locator('dialog[open] .nfce-pe [data-nfce="salvar"]').is_disabled()], ["Marque os itens", True], "o botão espera a pessoa marcar")
    antes = len(r.data()["items"])
    # 1.226.4: com algo mudado, o X pergunta; Continuar fica na nota, com a mudança; sem mudança, fecha direto
    await pg.locator('dialog[open] .nfce-barra [data-nfce="marcar"][data-v="1"]').click()
    await pg.locator('dialog[open] [data-nfce="fechar"]').first.click()
    await pg.wait_for_selector("dialog[open] [data-r='0']")
    r.eq((await pg.locator("dialog[open] h2").last.inner_text()).strip(), "Descartar as mudanças?", "o X com a nota mexida: a pergunta")
    await pg.click("dialog[open] [data-r='0']")
    await pg.wait_for_selector("dialog[open] [data-r='0']", state="detached")
    r.check(any(x[1] for x in await pg.evaluate(LINHAS)), "Continuar: a nota aberta, com o que foi marcado")
    await pg.locator('dialog[open] [data-nfce="fechar"]').first.click()
    await pg.click("dialog[open] [data-r='1']")
    await pg.wait_for_selector("dialog[open]", state="detached")
    await pg.evaluate("() => window.INV_T ? 1 : 0")
    await ler(pg, arq)
    await pg.locator('dialog[open] [data-nfce="fechar"]').first.click()
    await pg.wait_for_selector("dialog[open]", state="detached")
    r.eq(len(r.data()["items"]), antes, "e nada entrou de novo")
    await ctx.close()

    # -- o menu Adicionar: a frase inteira; o começo da janela sem as siglas
    for size in ("estreito", "c390", "pc", "largo"):
        ctx, pg = await r.page(b, size, "dark", sem_csp=True)
        await r.por_dentro(pg, "#/", "#view")
        await pg.evaluate("() => window.INV_T.openAddMenu()")
        await pg.wait_for_selector('dialog[open] [data-go="cupom"]')
        r.eq(await pg.evaluate("""() => [...document.querySelectorAll('dialog[open] .rrow-op .rn')].filter((e) => e.scrollWidth > e.clientWidth + 1
              || [...e.querySelectorAll('small')].some((s) => s.scrollWidth > s.clientWidth + 1)).map((e) => e.textContent)"""), [], f"[{size}] o menu Adicionar: nenhuma linha cortada")
        r.eq((await pg.locator('dialog[open] [data-go="cupom"] .rn').inner_text()).split("\n"), ["Nota fiscal", "A câmera lê o cupom e os itens entram sozinhos"], f"[{size}] a linha da Nota fiscal")
        await r.shot(pg, f"menu-{size}")
        await pg.click('dialog[open] [data-go="cupom"]')
        await pg.wait_for_selector("dialog[open] #nfce-url")
        await pg.wait_for_timeout(300)
        r.eq([(await pg.locator("dialog[open] h2").inner_text()).strip(), (await pg.locator('dialog[open] label[for="nfce-url"]').inner_text()).strip()],
             ["Nota fiscal", "Link do QR Code ou os 44 números da nota"], f"[{size}] o título e o campo")
        r.eq(re.findall(r"NFC?-e|SEFAZ|dígitos", await pg.locator("dialog[open]").inner_html()), [], f"[{size}] nenhuma sigla no começo da janela")
        await r.shot(pg, f"inicio-{size}")
        await ctx.close()

    # -- o gasto no GerencIA: as escolhas iguais e a frase de cada erro (as respostas trocadas por dentro)
    nota = {"emitente": "Loja da Praça", "data": "03/11/2026", "total": 100, "chave": CHAVE, "modelo": "55", "itens": [{"nome": "Vela Exemplo", "qtd": 1, "un": "UN", "preco_total": 100, "destino": "consumivel"}]}
    ger = {"ligado": True, "contas": [{"id": "b1", "nome": "Banco Lua", "cartao": True}, {"id": "b2", "nome": "Banco Sol"}], "categorias": [{"id": "c1", "nome": "Casa"}]}
    for size, tema in (("c390", "dark"), ("pc", "light")):
        ctx, pg = await r.page(b, size, tema, sem_csp=True)
        await r.por_dentro(pg, "#/", "#view")
        r.check(await pg.evaluate(INV_FAKE), f"[{size}] a API trocada por dentro")
        await pg.evaluate("""([nota, ger]) => { window.F('POST', '^api/nfce/ler$', { nota });
          window.F('GET', '^api/nfce/estado$', { chrome: { disponivel: false }, gerencia: ger, pendentes: [], ia_on: false });
          window.F('POST', '^api/nfce/salvar$', () => ({ ok: true, items: [], consumiveis: 1, gerencia_ok: false, ...window.GER })); }""", [nota, ger])
        for duvida, erro, quer in ((True, "O GerencIA não respondeu a tempo. Confira lá se o gasto entrou antes de lançar de novo.", "Os itens entraram. O GerencIA não respondeu a tempo. Confira lá se o gasto entrou antes de lançar de novo."),
                                   (False, "O CorrerIA não respondeu. Abra o CorrerIA e lance de novo.", "Os itens entraram, mas o gasto não. O CorrerIA não respondeu. Abra o CorrerIA e lance de novo.")):
            await pg.evaluate("(g) => { window.GER = g; }", {"gerencia_duvida": duvida, "gerencia_erro": erro})
            await ler(pg, arq)
            await pg.click('dialog[open] [data-nfce="ir-fin"]')
            await pg.wait_for_selector("dialog[open] .nfce-ger-forma")
            await pg.wait_for_timeout(250)
            formas = pg.locator("dialog[open] .nfce-ger-forma > .pk")
            r.eq([await formas.count(), await formas.locator("nth=0").get_attribute("aria-pressed")], [2, "true"], f"[{size}] a forma de pagamento: os botões das outras escolhas")
            cores = await pg.evaluate(COR, ".pk.on")
            r.eq(len(set(cores)), 1, f"[{size}] tudo o que está marcado na mesma cor ({cores})")
            await r.shot(pg, f"gasto-{size}-{tema}")
            await pg.click('dialog[open] [data-nfce="salvar"]')
            await pg.wait_for_selector("dialog[open] .nfce-alert.erro")
            r.eq((await pg.locator("dialog[open] .nfce-alert.erro").inner_text()).strip(), quer, f"[{size}] o gasto que não entrou: {'na dúvida' if duvida else 'o CorrerIA parado'}")
            await pg.locator('dialog[open] [data-nfce="fechar"]').last.click()
            await pg.wait_for_selector("dialog[open]", state="detached")
        await ctx.close()


async def pe_txt(pg):
    return (await pg.locator('dialog[open] .nfce-pe [data-nfce="salvar"]').inner_text()).strip()


if __name__ == "__main__":
    main("nfce_1216", body)
