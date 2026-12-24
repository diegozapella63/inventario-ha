"""1.140.0 (o dono: "na alteração em lote, poder estender ou diminuir a duração estimada"): Consumíveis › Selecionar ›
Alterar N consumíveis com a Duração estimada: começa em Manter; os atalhos (−30, −15, −7, +7, +15, +30) e o número escrito
somam ou tiram dias da duração de cada um, a partir da dele, e o Dura até anda junto; o sem duração fica como está; o
Desfazer volta tudo; um número errado não deixa aplicar. Em 384 e 320 px, claro e escuro. Consumíveis e datas inventados."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "unit"))
from e2e_lib import OVERFLOW, main  # noqa: E402

DESDE = "2026-11-20T09:00:00-03:00"


def txt(s):
    return " ".join((s or "").split())


async def body(r, p):
    r.start()
    r.api("PUT", "api/settings", {"consumiveis": True})
    area = r.api("POST", "api/rooms", {"kind": "consumiveis"})["room"]["id"]
    ids = {}
    for nome, dur in (("Detergente Exemplo", 30), ("Pasta Exemplo", 15), ("Sabão Exemplo", 0)):
        it = r.api("POST", "api/items", {"room": area, "name": nome, **({"dur": dur} if dur else {})})["item"]
        ids[nome] = it["id"]
        if dur:  # o dia de onde a duração conta, no passado: o Dura até tem que andar junto, não recomeçar de hoje
            r.api("POST", "api/items/bulk", {"items": [{"id": it["id"], "dur": dur, "durAt": DESDE}]})
    det, pas, sab = ids["Detergente Exemplo"], ids["Pasta Exemplo"], ids["Sabão Exemplo"]

    def durs():
        d = {i["id"]: i for i in r.data()["items"]}
        return [(d[k].get("dur", 0), d[k].get("durAt", "")) for k in (det, pas, sab)]

    b = await r.browser(p)
    for size, scheme in (("cel", "light"), ("estreito", "dark")):
        ctx, pg = await r.page(b, size, scheme)
        await r.open(pg, "#/consumiveis", ".mscreen.cons .ssum")

        async def alterar(*marcar):
            if await pg.locator('.mscreen.cons [data-act="sel-start"]').count():  # depois do Aplicar, a seleção continua, vazia
                await pg.click('.mscreen.cons [data-act="sel-start"]')
            await pg.wait_for_selector(".mscreen.cons .selbar")
            for k in marcar:
                await pg.click(f'.mscreen.cons .irow.selr[data-id="{k}"]')
            await pg.click('.mscreen.cons .selbar [data-act="sel-change"]')
            await pg.wait_for_selector("dialog.modal [data-bk]")

        await alterar(det, pas, sab)
        campo = pg.locator('dialog.modal .field[data-f="dur"]')
        r.check(await campo.count() == 1, f"{size}: o Alterar dos consumíveis tem a Duração estimada")
        r.eq(txt(await campo.locator(".lbl").text_content()), "Duração estimada", "o título do campo")
        r.eq(await pg.evaluate("[...document.querySelectorAll('dialog.modal input[name=\"bk-dur\"]')].map(i => i.closest('label').textContent.trim())"),
             ["Manter", "30 dias", "15 dias", "7 dias", "7 dias", "15 dias", "30 dias"], "Manter e os atalhos, dos que diminuem aos que estendem")
        # 1.216.0: o sinal é o ícone, uma vez só (como na Duração, 1.211.0); para quem ouve a tela, por extenso
        r.eq(await pg.evaluate("[...document.querySelectorAll('dialog.modal input[name=\"bk-dur\"]')].slice(1).map(i => [i.closest('label').querySelector('use').getAttribute('href'), i.getAttribute('aria-label')])"),
             [["#i-minus", "30 dias a menos"], ["#i-minus", "15 dias a menos"], ["#i-minus", "7 dias a menos"], ["#i-plus", "7 dias a mais"], ["#i-plus", "15 dias a mais"], ["#i-plus", "30 dias a mais"]], "o sinal no ícone, e por extenso para quem ouve")
        r.check("Soma ou tira dias da duração de cada um." in txt(await campo.locator(".help").text_content()), "a frase diz o que os dias fazem")
        r.check(await pg.is_checked('dialog.modal input[name="bk-dur"][value="__manter__"]'), "começa em Manter")
        r.check(await pg.is_disabled("dialog.modal [data-ok]"), "tudo em Manter: o Aplicar fica desligado")
        r.check("Um sem duração fica como está" in txt(await campo.locator(".help").text_content()), "a frase diz que o sem duração fica")
        r.check(await pg.evaluate(OVERFLOW), f"{size}: a janela cabe na largura")
        await r.shot(pg, f"alterar-duracao-{size}-{scheme}")
        if size == "cel":
            # +7: cada um a partir da duração dele; o Dura até anda junto (o dia de onde conta fica)
            await campo.locator(".chip", has=pg.locator('input[value="7"]')).click()
            r.check(not await pg.is_disabled("dialog.modal [data-ok]"), "escolhido o +7, o Aplicar liga")
            await pg.click("dialog.modal [data-ok]")
            await pg.locator(".toast", has_text="2 consumíveis alterados").wait_for(timeout=6000)
            r.eq(durs(), [(37, DESDE), (22, DESDE), (0, "")], "+7 em cada um com duração; o sem duração fica")
            linha = txt(await pg.text_content(f'.mscreen.cons li:has([data-id="{det}"]) .iv, .mscreen.cons li:has(> a[href$="{det}"]) .iv'))
            r.check("37 dias" in linha and "até 27/12" in linha, f"a linha mostra a duração e o Dura até novos ({linha})")
            # o Desfazer volta a duração e o dia de onde ela conta
            await pg.locator(".toast button", has_text="Desfazer").click()
            await pg.wait_for_timeout(600)
            r.eq(durs(), [(30, DESDE), (15, DESDE), (0, "")], "o Desfazer volta tudo como era")
            # o número escrito: desmarca os atalhos; um número errado não deixa aplicar; apagar volta ao Manter
            await alterar(det)
            outro = pg.locator("dialog.modal #bk-dur-n")
            await outro.fill("dez")
            r.check(not await pg.is_checked('dialog.modal input[name="bk-dur"][value="__manter__"]'), "escrever desmarca o Manter")
            r.eq(await outro.get_attribute("aria-invalid"), "true", "um número errado: a borda vermelha")
            r.check(await pg.is_disabled("dialog.modal [data-ok]"), "e o Aplicar desligado")
            await outro.fill("")
            r.check(await pg.is_checked('dialog.modal input[name="bk-dur"][value="__manter__"]'), "apagar volta ao Manter")
            await outro.fill("-40")
            r.check(await outro.get_attribute("aria-invalid") is None and not await pg.is_disabled("dialog.modal [data-ok]"), "-40 vale")
            await pg.click("dialog.modal [data-ok]")
            await pg.locator(".toast", has_text="1 consumível alterado").wait_for(timeout=6000)
            r.eq(durs()[0], (1, DESDE), "−40 em 30 dias: fica em 1 dia (nunca sem duração)")
            await pg.locator(".toast button", has_text="Desfazer").click()
            await pg.wait_for_timeout(600)
            r.eq(durs()[0], (30, DESDE), "o Desfazer volta os 30 dias")
            # um atalho depois do número: o campo do número esvazia
            await alterar(pas)
            await pg.locator("dialog.modal #bk-dur-n").fill("3")
            await pg.locator('dialog.modal .field[data-f="dur"] .chip', has=pg.locator('input[value="-7"]')).click()
            r.eq(await pg.input_value("dialog.modal #bk-dur-n"), "", "escolher um atalho limpa o número escrito")
            await pg.click("dialog.modal [data-ok]")
            await pg.locator(".toast", has_text="1 consumível alterado").wait_for(timeout=6000)
            r.eq(durs()[1], (8, DESDE), "−7 em 15 dias")
        await ctx.close()
    # só o que não tem duração: o campo nem aparece
    ctx, pg = await r.page(b, "cel", "light")
    await r.open(pg, "#/consumiveis", ".mscreen.cons .ssum")
    await pg.click('.mscreen.cons [data-act="sel-start"]')
    await pg.click(f'.mscreen.cons .irow.selr[data-id="{sab}"]')
    await pg.click('.mscreen.cons .selbar [data-act="sel-change"]')
    await pg.wait_for_selector("dialog.modal [data-bk]")
    r.eq(await pg.locator('dialog.modal .field[data-f="dur"]').count(), 0, "só um sem duração: sem o campo")
    await ctx.close()
    await b.close()


main("dur_lote", body)
