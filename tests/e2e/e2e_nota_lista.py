"""1.228.0 (a ideia aprovada EC-N01, A nota fiscal marca a lista e o preço pago), com o servidor de verdade e um EconomIA de mentira:
depois do Adicionar da Nota fiscal, os itens da lista de compras que estão na nota vêm marcados, os que podem ser têm os botões para a
pessoa escolher, o Marcar como comprados manda o preço, a loja e o dia, e o Desfazer volta. Sem o EconomIA novo, nada aparece; sem
resposta, a tela diz e tenta de novo. Loja, produtos, códigos e valores inventados."""
import json
import os
import sys
import tempfile
import threading
from http.server import ThreadingHTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "integration"))
from test_economia import CHAVE, EconomiaFalso  # noqa: E402  o mesmo EconomIA de mentira dos testes do servidor

import e2e_lib  # noqa: E402
from e2e_lib import main  # noqa: E402
from e2e_nfce_1216 import ler, xml  # noqa: E402

e2e_lib.SIZES.update(c320=(320, 700, True), c390=(390, 844, True), t1280=(1280, 900, False))
PRODUTOS = [("LEITE INTEGRAL AURORA 1L", "", 2, 4.99), ("LEITE INTEGRAL LUME 1L", "", 1, 5.29), ("CAFE LUME 500G", "", 1, 18.9), ("SAB PO LUME 800G", "", 1, 12.5),
            ("LTE DESN AURORA 1L", "", 1, 5.1), ("SACOLA PLASTICA", "", 1, 0.2)]
VER = {"certos": [{"produto": "Leite integral", "linhas": [0, 1]}, {"produto": "Café", "linhas": [2, 99, "x"]}, {"produto": "", "linhas": [1]}, "x"],
       "duvidas": [{"linha": 3, "opcoes": ["Sabão em pó"]}, {"linha": 4, "opcoes": ["Leite condensado para o pudim de domingo da vovó Beatriz", "Leite"]}, {"linha": 50, "opcoes": ["Pão"]}]}
SOBRA = """() => { const d = document.querySelector('dialog[open]'), out = [];
  if (d.scrollWidth > d.clientWidth + 1 || document.documentElement.scrollWidth > innerWidth) out.push('sobra para o lado');
  for (const b of d.querySelectorAll('.nfce-quais .pk, .nfce-lista-bt')) { const r = b.getBoundingClientRect(); if (r.height < 49.5) out.push([b.innerText, r.height]); if (b.scrollWidth > b.clientWidth + 1) out.push([b.innerText, 'cortado']); }
  for (const l of d.querySelectorAll('.nfce-na-lista .nrow')) if (l.getBoundingClientRect().height < 50) out.push('linha baixa');
  return out; }"""


class EconomiaDaNota(EconomiaFalso):
    notas = []
    cai = False

    def do_POST(self):
        corpo = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        if not str(corpo.get("acao")).startswith("nota_"):
            return self._responde(corpo)
        type(self).notas.append(corpo)
        if type(self).cai:
            return self._manda(400, {"erro": "Estes itens não estão mais na lista do EconomIA."})
        return self._manda(200, {"nota_ver": VER, "nota_comprei": {"marcados": [i.get("produto") for i in corpo.get("itens") or []][:3], "id": "abc123"}, "nota_desfazer": {"ok": True}}[corpo["acao"]])


async def body(r, p):
    def ve(nome, cond, veio=None):
        r.check(cond, nome + ("" if cond or veio is None else f": {veio}"))

    eco = ThreadingHTTPServer(("127.0.0.1", 0), EconomiaDaNota)
    threading.Thread(target=eco.serve_forever, daemon=True).start()
    pasta = tempfile.mkdtemp(prefix="inv-nota-lista-")
    integ = os.path.join(pasta, "integracao.json")

    def grava(**mais):
        with open(integ, "w", encoding="utf-8") as f:
            json.dump({"app": "economia", "nome": "EconomIA", "versao": "1.158.0", "url": f"http://127.0.0.1:{eco.server_address[1]}", "ip_url": None, "chave": CHAVE,
                       "compras": "/api/integracao/compras", "compras_de": ["InventarIA"], **mais}, f)
    grava(nota=True)
    r.start(search=False, env={"INV_ECONOMIA": integ})
    r.app.request("PUT", "api/settings", {"consumiveis": True, "nfce_ignorar": ["sacola"]})
    r.api("POST", "api/rooms", {"kind": "consumiveis"})

    def nota(n):
        arq = os.path.join(pasta, f"nota{n}.xml")
        with open(arq, "w", encoding="utf-8") as f:
            f.write(xml(PRODUTOS, chave="422612" + "12345678000190" + f"65002000012345{n}000123456"))
        return arq

    async def adiciona(pg, n):
        await ler(pg, nota(n))
        await pg.click('dialog[open] [data-nfce="salvar"]')
        await pg.wait_for_selector('dialog[open] [data-nfce="fechar"]')
    b = await r.browser(p)
    ctx, pg = await r.page(b, "c390", "dark", sem_csp=True)
    await r.por_dentro(pg, "#/", "#view")
    await adiciona(pg, 1)
    await pg.wait_for_selector("dialog[open] .nfce-na-lista")
    ver = EconomiaDaNota.notas[-1]
    ve("nota: vai a nota inteira, também o que está no Nunca controlar, com o dia", [i["original"] for i in ver["itens"]] == [n for n, *_ in PRODUTOS] and ver["data"] == "2026-11-03", ver)
    ve("nota: só o nome, o da nota e a unidade", sorted(ver["itens"][0]) == ["nome", "original", "un"], ver["itens"][0])
    tela = await pg.evaluate("""() => { const d = document.querySelector('dialog[open]'); return { titulos: [...d.querySelectorAll('.field > .lbl')].map((e) => e.innerText.trim()),
      certos: [...d.querySelectorAll('.nfce-na-lista li')].map((l) => [l.querySelector('.anx-sug-t > span').innerText, l.querySelectorAll('small').length, l.querySelector('input').checked]),
      linha: d.querySelector('.nfce-na-lista small').innerText.replace(/\\s+/g, ' '), quais: [...d.querySelectorAll('.nfce-quais li')].map((l) => [...l.querySelectorAll('.pk')].map((x) => x.getAttribute('aria-pressed'))),
      botao: [d.querySelector('[data-nfce="lista-comprei"]').innerText.trim(), d.querySelector('[data-nfce="lista-comprei"]').disabled] }; }""")
    ve("tela: quantos da lista estão na nota e a pergunta dos outros", tela["titulos"] == ["2 itens da lista estão na nota", "Quais itens da lista são estes?"], tela["titulos"])
    ve("tela: os certos marcados, com as linhas da nota de cada um", tela["certos"] == [["Leite integral", 2, True], ["Café", 1, True]], tela["certos"])
    ve("tela: a linha diz o nome, a quantidade e o valor", tela["linha"] == "Leite Integral Aurora 1L · 2 UN · R$ 9,98", tela["linha"])
    ve("tela: os que podem ser, nada escolhido", tela["quais"] == [["false"], ["false", "false"]], tela["quais"])
    ve("tela: Marcar como comprados, ligado", tela["botao"] == ["Marcar como comprados", False], tela["botao"])
    ve("tela: 390 px, nada cortado nem para o lado", (s := await pg.evaluate(SOBRA)) == [], s)
    await r.shot(pg, "nota_lista_390")
    await pg.click('dialog[open] .nfce-na-lista li:nth-child(2) label')
    await pg.click('dialog[open] [data-nfce="lista-qual"][data-d="Sabão em pó"]')
    await pg.click('dialog[open] [data-nfce="lista-qual"][data-d="Leite"]')
    await pg.click('dialog[open] [data-nfce="lista-qual"][data-d="Leite"]')
    ve("escolher: o botão que põe também tira", await pg.evaluate("() => [...document.querySelectorAll('dialog[open] .nfce-quais .pk')].map((x) => x.getAttribute('aria-pressed'))") == ["true", "false", "false"])
    EconomiaDaNota.cai = True
    await pg.click('dialog[open] [data-nfce="lista-comprei"]')
    await pg.wait_for_selector("dialog[open] .nfce-alert.erro")
    ve("recusa: diz o porquê e guarda as escolhas", "não estão mais na lista" in await pg.inner_text("dialog[open] .nfce-alert.erro") and await pg.locator("dialog[open] .nfce-quais .pk.on").count() == 1)
    EconomiaDaNota.cai = False
    await pg.click('dialog[open] [data-nfce="lista-comprei"]')
    await pg.wait_for_selector('dialog[open] [data-nfce="lista-desfazer"]')
    foi = EconomiaDaNota.notas[-1]
    ve("comprei: o preço de cada linha, a loja, o dia e o total", foi["itens"] == [{"produto": "Leite integral", "valor": 9.98, "qtd": 2}, {"produto": "Leite integral", "valor": 5.29, "qtd": 1},
                                                                                         {"produto": "Sabão em pó", "valor": 12.5, "qtd": 1}] and (foi["loja"], foi["data"], round(foi["total"], 2)) == ("Loja da Praca", "2026-11-03", 51.97), foi)
    ve("comprei: a tela diz quantos", "Comprado na lista do EconomIA: 3 itens." in " ".join((await pg.inner_text("dialog[open] .nfce-corpo")).split()))
    await r.shot(pg, "nota_lista_feito")
    await pg.click('dialog[open] [data-nfce="lista-desfazer"]')
    await pg.wait_for_selector('dialog[open] [data-nfce="lista-comprei"]:not([disabled])')
    ve("desfazer: volta com as escolhas de antes", EconomiaDaNota.notas[-1] == {"acao": "nota_desfazer", "id": "abc123"} and await pg.locator("dialog[open] .nfce-na-lista input:checked").count() == 1)
    await pg.click('dialog[open] [data-nfce="lista-qual"][data-d="Sabão em pó"]')
    ve("um só: Marcar como comprado", (await pg.inner_text('dialog[open] [data-nfce="lista-comprei"]')).strip() == "Marcar como comprado")
    await pg.click('dialog[open] .nfce-na-lista li:nth-child(1) label')
    ve("nenhum: o botão espera", await pg.is_disabled('dialog[open] [data-nfce="lista-comprei"]'))
    await pg.click('dialog[open] [data-nfce="voltar"]')
    ve("outra nota: o cartão sai", await pg.locator("dialog[open] .nfce-na-lista").count() == 0)

    # -- o EconomIA não respondeu: a tela diz e tenta de novo
    EconomiaDaNota.cai = True
    await adiciona(pg, 2)
    await pg.wait_for_selector('dialog[open] [data-nfce="lista-ver"]')
    ve("sem resposta: diz que não viu a lista", "Não consegui ver a lista de compras." in await pg.inner_text("dialog[open] .nfce-alert.erro"))
    EconomiaDaNota.cai = False
    await pg.click('dialog[open] [data-nfce="lista-ver"]')
    await pg.wait_for_selector("dialog[open] .nfce-na-lista")
    await ctx.close()

    for tam, tema in (("c320", "light"), ("t1280", "light")):
        ctx, pg = await r.page(b, tam, tema, sem_csp=True)
        await r.por_dentro(pg, "#/", "#view")
        await adiciona(pg, 3 if tam == "c320" else 4)
        await pg.wait_for_selector("dialog[open] .nfce-na-lista")
        ve(f"tela: {tam}, nada cortado nem para o lado", (s := await pg.evaluate(SOBRA)) == [], s)
        if tam == "t1280":
            cols = await pg.evaluate("() => ['.nfce-na-lista', '.nfce-quais'].map((s) => new Set([...document.querySelectorAll('dialog[open] ' + s + ' > li')].map((l) => Math.round(l.getBoundingClientRect().left))).size)")
            ve("computador: em duas colunas", cols == [2, 2], cols)
        await r.shot(pg, f"nota_lista_{tam}")
        await ctx.close()

    # -- um EconomIA de antes, ou a lista sem nada da nota: a janela é a de sempre
    n = len(EconomiaDaNota.notas)
    grava()
    ctx, pg = await r.page(b, "c390", "light", sem_csp=True)
    await r.por_dentro(pg, "#/", "#view")
    await adiciona(pg, 5)
    await pg.wait_for_timeout(500)
    ve("um EconomIA de antes: nada aparece nem é pedido", len(EconomiaDaNota.notas) == n and await pg.locator("dialog[open] .nfce-lista-bt").count() == 0)
    await ctx.close()
    grava(nota=True)
    VER.update(certos=[], duvidas=[])
    ctx, pg = await r.page(b, "c390", "light", sem_csp=True)
    await r.por_dentro(pg, "#/", "#view")
    async with pg.expect_response("**/api/nfce/lista"):
        await adiciona(pg, 6)
    await pg.wait_for_timeout(300)
    ve("nada da lista na nota: nada aparece", await pg.locator("dialog[open] :is(.nfce-lista-bt, .nfce-busy)").count() == 0)
    await ctx.close()
    eco.shutdown()


if __name__ == "__main__":
    main("nota_lista", body)
