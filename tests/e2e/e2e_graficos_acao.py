"""1.181.0 (o dono: «gráficos que realmente importam, que tragam coisas boas ou ruins»; «Gostei de todas as sugestões, faça
todas»): os Gráficos e o Relatório (390 e 1280 px) com os gráficos que levam a uma ação, no começo: O que acaba e quando,
Garantias vencendo (com o Baixar do anexo), Amados × odiados e Valor dos bens daqui a um ano (com o Valor de hoje, a previsão
tracejada). Cada um com a frase do sinal, a mesma do graficos.py (a ferramenta indicadores do CorrerIA), na cor dele; o
Categorias dos consumíveis saiu; o PDF com os mesmos; cada chave desligada tira o gráfico dela. 1.182.0: os quatro primeiro e,
no fim, «Onde está o valor» (fechado de início; no Relatório e no PDF, aberto); no indicadores, as garantias de 30 dias, o
consumo do mês e o mensal dos 12 meses. 1.185.0: os Valiosos sem foto ou nota (depois das garantias; cada linha abre o
item; sem os Anexos, Valiosos sem foto; sem os itens da casa, sai). 1.190.0 (o dono: «aqui deve ser valiosos sem foto, esquece
esse de NOTA»; «popde tirar fora esse nos gráfricos e relatório»): os Valiosos só pela foto, e o Amados × odiados saiu dos
Gráficos, do Relatório, do PDF e do indicadores. Casa e nomes inventados."""
import json
import os
import re
import zlib
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from e2e_lib import OVERFLOW, TMP, main

PDF = b"%PDF-1.4\n% nota fiscal inventada\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
TAXAS = {"veiculos": 10, "eletronicos": 20, "moveis": 10}
IDS = ["g-acaba", "g-garantias", "g-valiosos"]

# as barras à vista: o nome, se ele foi cortado, o segundo texto (inteiro, cortado ou fora da vista), o valor por cima do nome
BARRAS = """() => [...document.querySelectorAll('.hbar')].filter((a) => a.getClientRects().length).map((a) => { const r = (e) => e.getBoundingClientRect(), t = r(a.querySelector('.hb-t')), n = a.querySelector('.hb-n b'), s = a.querySelector('.hb-s'), v = r(a.querySelector('.hb-v b')), q = r(s);
  return { nome: n.textContent, itens: !!a.closest('.itens'), cortado: n.scrollWidth > n.clientWidth + 1, largura: Math.round(t.width), segundo: !s.textContent || q.top >= t.bottom - 1 ? '' : q.right <= t.right + 0.5 && s.scrollWidth <= s.clientWidth + 1 ? 'inteiro' : 'cortado',
    junto: v.left < r(n).right && v.top < r(n).bottom - 3 && v.bottom > r(n).top + 3 }; })"""


def txt(s):
    return " ".join((s or "").replace("\xa0", " ").split())


async def body(r, p):
    arq = os.path.join(TMP, "gerencia-graficos.json")
    os.makedirs(TMP, exist_ok=True)
    with open(arq, "w", encoding="utf-8") as f:
        json.dump({"app": "gerencia", "nome": "GerencIA", "depreciacao": TAXAS}, f)
    # o servidor dos testes fixa o hoje (INV_HOJE, 2026-11-04); aqui, o hoje da tela, para as frases baterem
    hoje = datetime.now(ZoneInfo(os.environ.get("TZ") or "America/Sao_Paulo")).date()
    r.start(search=False, env={"INV_GERENCIA": arq, "INV_HOJE": hoje.isoformat()})
    r.api("PUT", "api/settings", {"consumiveis": True, "garantia": True, "anexos": True, "deprec": True, "correria": True})
    cons = r.api("POST", "api/rooms", {"kind": "consumiveis"})["room"]["id"]
    bens = r.api("POST", "api/rooms", {"kind": "bens"})["room"]["id"]
    pil = r.api("POST", "api/items", {"room": cons, "name": "Pilhas da Ana", "cat": "c-limpeza", "dur": 2})["item"]
    sab = r.api("POST", "api/items", {"room": cons, "name": "Sabão Sol", "cat": "c-limpeza", "dur": 60})["item"]
    r.api("POST", "api/items", {"room": cons, "name": "Vela de citronela", "cat": "c-limpeza"})
    r.app.request("POST", f"api/items/{pil['id']}/gosto", {"gosto": "odiei", "porque": "Duram pouco"})
    r.app.request("POST", f"api/items/{sab['id']}/gosto", {"gosto": "amei"})
    carro = r.api("POST", "api/items", {"room": bens, "name": "Carro do Beto", "cat": "veiculos", "value": 41000})["item"]
    r.api("PUT", f"api/items/{carro['id']}", {"valueAt": "2025-06-01", "_base": carro["updatedAt"]})
    tv = next(i for i in r.data()["items"] if i["id"] == "sal-001")
    r.api("PUT", "api/items/sal-001", {"warranty": (hoje + timedelta(days=20)).isoformat(), "_base": tv["updatedAt"]})
    tv2 = next(i for i in r.data()["items"] if i["id"] == "sal-002")
    r.api("PUT", "api/items/sal-002", {"warranty": (hoje + timedelta(days=200)).isoformat(), "_base": tv2["updatedAt"]})
    st, _, out = r.app.request("POST", "api/items/sal-001/anexos?nome=Nota%20do%20sof%C3%A1.pdf", raw=PDF, headers={"Content-Type": "application/octet-stream"})
    r.eq(st, 201, "o anexo da garantia")
    anexo = out["item"]["anexos"][0]

    with open(r.app.path("share", "correria.json"), encoding="utf-8") as f:
        chave = {"Authorization": "Bearer " + json.load(f)["chave"], "X-App": "CorrerIA"}

    def indicadores():
        res = r.app.ok("POST", "api/integracao/ferramentas", {"nome": "indicadores", "argumentos": {"graficos": True}, "pessoa": {"id": "person.ana", "nome": "Ana"},
                                                              "cliente": "CorrerIA"}, headers=chave)
        return {g["id"]: g for g in json.loads(res["texto"])["graficos"]}
    ind = indicadores()
    r.eq(list(ind), ["o_que_acaba", "garantias_vencendo", "valiosos_sem_foto", "depreciacao"], "o indicadores com os quatro")
    sem = json.loads(r.app.ok("POST", "api/integracao/ferramentas", {"nome": "indicadores", "argumentos": {}, "pessoa": {"id": "person.ana", "nome": "Ana"},
                                                                     "cliente": "CorrerIA"}, headers=chave)["texto"])
    its = {x["id"]: x for x in sem["itens"]}
    r.eq((its["garantias_30_dias"]["valor"], its["garantias_30_dias"]["sinal"]), (1, "ruim"), "1.182.0: a garantia de 20 dias entre as de 30")
    r.eq((its["consumo_mes"]["valor"], its["consumo_mes"]["sinal"]), (3, "neutro"), "os 3 consumíveis comprados hoje, ainda sem a média")
    r.check(len(sem["mensal"]) == 12 and sem["mensal"][-1]["mes"] == hoje.isoformat()[:7] and sem["mensal"][-1]["parcial"]
            and "garantias_30_dias" in sem["mensal"][0], f"o mensal: 12 meses pelas datas, o de agora parcial ({[m['mes'] for m in sem['mensal']]})")
    par = {"g-acaba": "o_que_acaba", "g-garantias": "garantias_vencendo", "g-valiosos": "valiosos_sem_foto", "g-deprec": "depreciacao"}
    val = ind["valiosos_sem_foto"]
    r.check(val["sinal"] == "ruim" and len(val["serie"]) >= 2 and all("falta" not in x for x in val["serie"]) and "nota" not in val["frase"],
            f"os valiosos sem foto ({val['frase']})")

    b = await r.browser(p)
    for size, scheme, w in (("cel", "dark", 390), ("pc", "light", 1280)):
        tag = f"[{w} {scheme}]"
        ctx, pg = await r.page(b, size, scheme)
        if size == "cel":
            await pg.set_viewport_size({"width": 390, "height": 844})
        await r.open(pg, "#/graficos", "#g-deprec .area svg")
        ordem = await pg.evaluate("[...document.querySelectorAll('.charts .mosaico > section.panel')].map(s => s.id)")
        r.eq(ordem[:4], IDS, f"{tag} os novos no começo do mosaico")
        r.eq(await pg.locator("#g-cons").count(), 0, f"{tag} sem o Categorias dos consumíveis")
        tela = await pg.evaluate("[...document.querySelectorAll('.charts section.panel')].map(s => s.id)")
        r.eq([i for i in tela if i != "g-time"], ["g-kpis", *IDS, "g-deprec", "g-valor"], f"{tag} os três primeiro; Onde está o valor no fim")
        r.check("fechada" in (await pg.get_attribute("#g-valor", "class")).split() and await pg.locator("#g-bands").count() == 0,
                f"{tag} Onde está o valor fechado de início; sem as Faixas de valor")
        for gid, iid in par.items():
            lead = pg.locator(f"#{gid} > p.lead")
            r.eq(txt(await lead.text_content()), ind[iid]["frase"], f"{tag} {gid}: a frase do graficos.py")
            r.check(ind[iid]["sinal"] in (await lead.get_attribute("class")).split(), f"{tag} {gid}: a cor do sinal ({ind[iid]['sinal']})")
        cor = await pg.evaluate("getComputedStyle(document.querySelector('#g-garantias > p.lead')).color")
        verm = await pg.evaluate("(() => { const d = document.createElement('i'); d.style.color = 'var(--danger)'; document.body.append(d); const c = getComputedStyle(d).color; d.remove(); return c; })()")
        r.eq(cor, verm, f"{tag} a frase ruim em vermelho")
        nomes = [txt(t) for t in await pg.locator("#g-acaba .hbar .hb-t b").all_text_contents()]
        r.check(len(nomes) >= 1 and set(nomes) <= {"Já acabou", "Esta semana", "Semana que vem", "Este mês", "Mês que vem", "Depois"}, f"{tag} os grupos do Vencimento ({nomes})")
        r.eq(txt(await pg.text_content("#g-acaba .bands-cap")), "1 consumível está sem duração.", f"{tag} os sem duração")
        g = pg.locator("#g-garantias li")
        r.eq(await g.count(), 1, f"{tag} só a dos próximos 90 dias")
        r.eq(txt(await g.locator(".hb-s").text_content()), "Nota do sofá.pdf", f"{tag} o nome do anexo")
        r.eq(txt(await g.locator(".hb-v span").text_content()), "20 dias", f"{tag} quantos dias faltam")
        baixar = g.locator('[data-act="anexo-baixar"]')
        r.check((await baixar.get_attribute("href")).endswith(f"/anexos/{anexo['file']}"), f"{tag} o Baixar do anexo")
        r.eq(await pg.locator("#g-gostos").count(), 0, f"{tag} 1.190.0: sem o Amados × odiados")
        # 1.216.0: o nome do item inteiro, na largura toda no celular, e o segundo texto só quando cabe inteiro
        await pg.click("#g-valor > h2")
        for larg in ((320, 360, 390) if w == 390 else (1000, 1280)):
            await pg.set_viewport_size({"width": larg, "height": 844})
            await pg.wait_for_timeout(250)
            bs = await pg.evaluate(BARRAS)
            r.eq([x["nome"] for x in bs if x["segundo"] == "cortado" or x["junto"]], [], f"{tag} {larg} px: nenhum segundo texto cortado e nenhum valor por cima do nome")
            r.check(any(x["segundo"] == "inteiro" for x in bs), f"{tag} {larg} px: o segundo texto aparece onde cabe")
            if w == 390:
                r.eq([x["nome"] for x in bs if x["itens"] and x["cortado"] and len(x["nome"]) < 30], [], f"{tag} {larg} px: os nomes dos itens inteiros")
                r.check(all(x["largura"] >= larg - 100 for x in bs if x["itens"]), f"{tag} {larg} px: na largura toda do cartão")
        await pg.set_viewport_size({"width": w, "height": 844 if w == 390 else 900})
        await pg.click("#g-valor > h2")
        await pg.wait_for_timeout(250)
        # 1.185.0: os valiosos, o mais caro primeiro; a linha abre o item. 1.190.0: só a foto conta, também com os Anexos
        r.eq(txt(await pg.text_content("#g-valiosos > h2")), "Valiosos sem foto", f"{tag} o título com os Anexos")
        linhas = await pg.evaluate("[...document.querySelectorAll('#g-valiosos .hbar')].map(a => [a.querySelector('.hb-t b').textContent, a.querySelector('.hb-v span').textContent, a.getAttribute('href')])")
        r.eq([(n[:40], f) for n, f, _h in linhas], [(x["rotulo"], "") for x in val["serie"]][:10], f"{tag} as linhas do graficos.py, sem o que falta (o título diz)")
        r.check(all(h.startswith("#/i/") for _n, _f, h in linhas), f"{tag} cada linha abre o item")
        r.eq(await pg.locator("#g-deprec .area path.ln.prev").count(), 1, f"{tag} a previsão tracejada")
        r.eq(await pg.locator("#g-deprec details.area-tab tbody tr").count(), 24, f"{tag} o mês a mês")
        r.check(await pg.evaluate(OVERFLOW), f"{tag} nada passa da largura")
        await pg.locator("#g-deprec").screenshot(path=r.shot_path(f"deprec-{w}"))  # antes da página toda (que redesenha a área)
        await r.shot(pg, f"graficos-{w}", full_page=True)
        if w == 390:  # 1.216.0: ao escolher o que vai à venda, o valor de hoje, o mesmo da lista
            await r.open(pg, "#/bens", ".mscreen .irow")
            hoje_vale = txt(await pg.text_content(".mscreen .irow .val"))
            await r.open(pg, "#/vendas", ".mscreen")
            await pg.click('.mscreen [data-act="venda-escolher"]')
            linha = txt(await pg.locator("dialog.modal .venda-esc > li", has_text="Carro do Beto").text_content())
            r.check(hoje_vale.startswith("R$ ") and hoje_vale != "R$ 41.000" and linha.endswith(hoje_vale), f"{tag} Pôr à venda: o valor de hoje ({linha}; na lista, {hoje_vale})")
        # o Relatório: os mesmos, com as mesmas frases
        await r.open(pg, "#/relatorio", "#rg-deprec .area svg")
        for gid, iid in par.items():
            r.eq(txt(await pg.text_content(f"#r{gid} > p.lead")), ind[iid]["frase"], f"{tag} Relatório {gid}")
        r.eq(await pg.locator("#rg-cons").count(), 0, f"{tag} Relatório sem o Consumíveis")
        rep = await pg.evaluate("[...document.querySelectorAll('.report .rep-g')].map(s => s.id)")
        r.eq(rep, ["rg-acaba", "rg-garantias", "rg-valiosos", "rg-deprec", "rg-valor"], f"{tag} Relatório: os mesmos, na mesma ordem")
        r.check(await pg.locator("#rg-rooms").is_visible(), f"{tag} Relatório: Onde está o valor aberto")
        r.check(await pg.evaluate(OVERFLOW), f"{tag} Relatório: nada passa da largura")
        await r.shot(pg, f"relatorio-{w}")
        await ctx.close()

    # o PDF com os mesmos gráficos
    st, _, raw = r.app.get("api/relatorio.pdf?fotos=0")
    t = b"\n".join(zlib.decompress(m.group(1)) for m in re.finditer(rb"stream\n(.*?)\nendstream", raw, re.S))
    r.check(st == 200 and all(x in t for x in (b"O que acaba e quando", b"Garantias vencendo", b"Valor dos bens daqui a um ano", b"com anexo", b"Valiosos sem foto")) and b"Amados" not in t and b"sem nota" not in t,
            "o PDF com os gráficos novos (a garantia com anexo), sem o Amados × odiados e sem a nota")
    r.check(t.index(b"Valor dos bens daqui a um ano") < t.index(b"Onde est") < t.index(b"Itens mais valiosos") and b"Faixas de valor" not in t,
            "o PDF: os quatro primeiro, depois Onde está o valor; sem as Faixas de valor")

    # cada chave desligada tira o gráfico dela
    ctx, pg = await r.page(b, "pc", "light")
    for chave_off, some in (({"anexos": False}, None), ({"deprec": False}, "g-deprec"), ({"garantia": False}, "g-garantias"), ({"consumiveis": False}, "g-acaba"),
                          ({"itens": False}, "g-valiosos")):
        r.api("PUT", "api/settings", chave_off)
        await r.open(pg, "#/graficos", ".kpis")
        if some:
            r.eq(await pg.locator(f"#{some}").count(), 0, f"{list(chave_off)[0]} desligado: sem o {some}")
        else:
            r.eq(await pg.locator('#g-garantias [data-act="anexo-baixar"]').count(), 0, "anexos desligados: sem o Baixar")
            r.eq(txt(await pg.text_content("#g-valiosos > h2")), "Valiosos sem foto", "anexos desligados: só a foto conta")
    await ctx.close()
    await b.close()


if __name__ == "__main__":
    main("e2e_graficos_acao", body)
