"""1.153.0, as anotações do MemorIA na ficha (o dono: "E com opção de ativar no inventaria eu poder ver anotações
associadas ao equipamento direto por aqui"). Um MemorIA de mentira (o share/memoria/integracao.json pelo INV_MEMORIA, a
rota das anotações com a chave): o cartão MemorIA em Integrações só aparece com o arquivo, a chave começa desligada e,
ligada, a ficha de um item da casa mostra os blocos ligados a ele, com a última folha no papel do bloco (1.156.0 e
1.157.0); um item sem bloco diz como ligar. Blocos e textos inventados."""
import json
import os
import tempfile
import threading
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
    r.check(all(c == "Bearer " + CHAVE for _, c in MemoriaFalso.pedidos), "todo pedido ao MemorIA vai com a chave")
    await b.close()
    mem.shutdown()


main("e2e_memoria_anotacoes", body)
