"""1.153.0, as anotações do MemorIA na ficha (o dono: "E com opção de ativar no inventaria eu poder ver anotações
associadas ao equipamento direto por aqui"). Um MemorIA de mentira (o share/memoria/integracao.json pelo INV_MEMORIA, a
rota das anotações com a chave): o cartão MemorIA em Integrações só aparece com o arquivo, a chave começa desligada e,
ligada, a ficha de um item da casa mostra os blocos ligados a ele, com a última folha no papel do bloco (1.156.0 e
1.157.0); um item sem bloco diz como ligar. Blocos e textos inventados."""
import json
import os
import tempfile
import threading
from urllib.parse import quote
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from e2e_lib import OVERFLOW, main

CHAVE = "chave-de-teste-memoria"


class MemoriaFalso(BaseHTTPRequestHandler):
    pedidos, por_item = [], {}

    def log_message(self, *a):
        pass

    def do_GET(self):
        item = self.path.split("item=", 1)[-1]
        type(self).pedidos.append((self.path, self.headers.get("Authorization")))
        ok = self.headers.get("Authorization") == "Bearer " + CHAVE
        dado = json.dumps({"versao": "1.89.0", "ligado": True, "anotacoes": type(self).por_item.get(item, [])} if ok else {"erro": "chave"}).encode()
        self.send_response(200 if ok else 401)
        self.send_header("Content-Length", str(len(dado)))
        self.end_headers()
        self.wfile.write(dado)


BLOCOS = "[...document.querySelectorAll('dialog.sheet [data-slot=item-anotacoes] .anota')].map(li => [li.querySelector('.atx b').textContent.trim(), li.querySelector('.folha') ? li.querySelector('.folha').className : ''])"


async def body(r, p):
    mem = ThreadingHTTPServer(("127.0.0.1", 0), MemoriaFalso)
    threading.Thread(target=mem.serve_forever, daemon=True).start()
    arq = os.path.join(tempfile.mkdtemp(prefix="inv-mem-"), "integracao.json")
    with open(arq, "w", encoding="utf-8") as f:
        json.dump({"app": "memoria", "nome": "MemorIA", "versao": "1.89.0", "url": f"http://127.0.0.1:{mem.server_address[1]}",
                   "chave": CHAVE, "anotacoes": "/api/integracao/anotacoes", "painel": "/app/memoria_dev"}, f)
    r.start(env={"INV_MEMORIA": arq})
    casa = [i for i in r.data()["items"] if not i.get("archived")][:2]
    com, sem = casa[0], casa[1]
    MemoriaFalso.por_item = {com["id"]: [
        {"bloco_id": "b-manut", "bloco": "Manutenção", "cor": "azul", "folhas": 3, "titulo": "Filtro", "texto": "Trocar a cada 6 meses\nAna comprou o refil",
         "atualizada": "2026-11-20T10:00:00-03:00", "papel": "quadriculado", "letra": "normal"},
        {"bloco_id": "b-ideias", "bloco": "Ideias da Ana", "cor": "rosa", "folhas": 1, "texto": "Pintar de azul", "papel": "liso"}]}
    b = await r.browser(p)

    ctx, pg = await r.page(b, "cel", "light")
    await r.open(pg, "#/config/integracoes", "#p-memoria-app")
    r.eq((await pg.text_content("#p-memoria-app h2")).strip(), "MemorIA", "o cartão MemorIA em Integrações")
    r.check(not await pg.is_checked('[data-input="memoria-on"]'), "de início, desligado (De início, o básico)")
    await r.open(pg, f"#/i/{com['id']}", "dialog.sheet h1")
    r.eq(await pg.locator('dialog.sheet [data-slot="item-anotacoes"]').count(), 0, "desligado, a ficha não tem as anotações")
    await pg.keyboard.press("Escape")
    await r.open(pg, "#/config/integracoes", "#p-memoria-app")
    await pg.click('label.switch:has([data-input="memoria-on"])')
    await pg.wait_for_function("() => document.querySelector('[data-input=\"memoria-on\"]').checked")
    await r.shot(pg, "integracoes")
    await pg.wait_for_timeout(300)
    r.eq(r.data()["settings"]["memoria"], True, "a chave liga no servidor")
    await ctx.close()

    for size, scheme in (("cel", "dark"), ("pc", "light")):
        tag = f"[{size} {scheme}]"
        ctx, pg = await r.page(b, size, scheme)
        await r.open(pg, f"#/i/{com['id']}", 'dialog.sheet [data-slot="item-anotacoes"] .anota')
        r.eq((await pg.text_content('dialog.sheet [data-slot="item-anotacoes"] h3')).strip(), "Anotações no MemorIA", f"{tag} o título")
        blocos = await pg.evaluate(BLOCOS)
        r.eq([x[0] for x in blocos], ["Manutenção", "Ideias da Ana"], f"{tag} os blocos ligados ao item")
        r.check("papel-quadriculado" in blocos[0][1] and " normal" in blocos[0][1], f"{tag} a folha no papel e na letra do bloco ({blocos[0][1]})")
        r.check("papel-liso" in blocos[1][1], f"{tag} o liso ({blocos[1][1]})")
        r.check("3 folhas" in await pg.text_content("dialog.sheet .anota .atx"), f"{tag} quantas folhas")
        r.check("Ana comprou o refil" in await pg.text_content("dialog.sheet .anota .folha"), f"{tag} o texto da última folha")
        r.check(await pg.evaluate(OVERFLOW), f"{tag} sem rolagem para o lado")
        await pg.locator('dialog.sheet [data-slot="item-anotacoes"]').scroll_into_view_if_needed()
        await r.shot(pg, f"ficha-{size}-{scheme}")
        await pg.keyboard.press("Escape")
        await r.open(pg, f"#/i/{sem['id']}", 'dialog.sheet [data-slot="anotacoes-lista"] p')
        r.check("Nenhum bloco ligado" in await pg.text_content('dialog.sheet [data-slot="anotacoes-lista"]'), f"{tag} sem bloco, diz como ligar")
        await ctx.close()
    # 1.169.0 (o dono, nas Anotações no MemorIA da ficha: "opção de nova folha aqui"): sem a tela do MemorIA, sem a Nova
    # folha; com ela (MemorIA 1.98.0), a Nova folha abre a janela de lá num quadro, com o id e o nome do item, e a lista vem
    # de novo depois de salvar
    ctx, pg = await r.page(b, "cel", "light", sem_csp=True)
    await r.open(pg, f"#/i/{sem['id']}", 'dialog.sheet [data-slot="anotacoes-lista"] p')
    r.eq(await pg.locator('dialog.sheet [data-act="folha-nova"]').count(), 0, "1.169.0: sem a tela do MemorIA, sem a Nova folha")
    await ctx.close()
    tela = "/api/hassio_ingress/MemTeste_123"
    with open(arq, "w", encoding="utf-8") as f:
        json.dump({"app": "memoria", "nome": "MemorIA", "versao": "1.98.0", "url": f"http://127.0.0.1:{mem.server_address[1]}",
                   "chave": CHAVE, "anotacoes": "/api/integracao/anotacoes", "painel": "/app/memoria_dev", "tela": tela}, f)
    ctx, pg = await r.page(b, "cel", "light", sem_csp=True)
    await r.open(pg, f"#/i/{sem['id']}", 'dialog.sheet [data-act="folha-nova"]')
    r.eq((await pg.text_content('dialog.sheet [data-act="folha-nova"]')).strip(), "Nova folha", "1.169.0: a Nova folha nas Anotações no MemorIA")
    r.check("Nenhuma anotação deste item ainda." in await pg.text_content('dialog.sheet [data-slot="anotacoes-lista"]'), "1.169.0: sem bloco, sem o como ligar (a Nova folha liga)")
    await pg.locator('dialog.sheet [data-act="folha-nova"]').scroll_into_view_if_needed()
    await r.shot(pg, "nova-folha")
    antes = len(MemoriaFalso.pedidos)
    await pg.click('dialog.sheet [data-act="folha-nova"]')
    await pg.wait_for_selector("dialog.rv-quadro iframe")
    seguro = "-_.!~*'()"
    esperado = f"{tela}/?novo=folha&janela=1&equipamento={quote(sem['id'], safe=seguro)}&nome={quote(sem['name'], safe=seguro)}"
    r.eq(await pg.get_attribute("dialog.rv-quadro iframe", "src"), esperado, "1.169.0: a janela Nova folha do MemorIA, com o item")
    r.check("Abrindo o MemorIA" in await pg.text_content("dialog.rv-quadro .rv-espera"), "1.169.0: o Abrindo o MemorIA… até o pronto")
    quadro = None
    for _ in range(50):
        quadro = next((f for f in pg.frames if "novo=folha" in f.url), None)
        if quadro:
            break
        await pg.wait_for_timeout(100)
    r.check(quadro is not None, "o quadro abriu")
    await quadro.wait_for_load_state()
    await quadro.evaluate("parent.postMessage({novo: 'pronto', tipo: 'folha'}, location.origin)")
    await pg.wait_for_selector("dialog.rv-quadro.pronto")
    await quadro.evaluate("parent.postMessage({novo: 'salvo', tipo: 'folha', nome: 'Revisão de teste'}, location.origin)")
    await pg.locator(".toast", has_text="Folha criada no MemorIA: Revisão de teste").wait_for(timeout=6000)
    await pg.wait_for_timeout(300)
    r.eq(await pg.locator("dialog.rv-quadro").count(), 0, "1.169.0: salvo, o quadro fecha")
    r.check(len(MemoriaFalso.pedidos) > antes, "1.169.0: e a lista das anotações vem de novo")
    await ctx.close()
    r.check(all(c == "Bearer " + CHAVE for _, c in MemoriaFalso.pedidos), "todo pedido ao MemorIA vai com a chave")
    await b.close()
    mem.shutdown()


main("e2e_memoria_anotacoes", body)
