"""1.210.0 (o dono: "igual fizemos nas cores dos comodos, também termos cores para as pessoas e pets e os botões se entenderem
nessas cores em todos os apps"): no Quem recebe, a pessoa achada pelo nome no `pessoas` do integracao.json da CronologIA
(o arquivo de mentira, INV_CRONOLOGIA) tem o pontinho na cor dela e, marcada, o fundo clarinho nessa cor; a sem cor fica
com o ícone e a cor do app. A régua contra o botão da pessoa sem cor (o mesmo papel); a cor do app não muda. Pessoas
inventadas (Ana, Beto, Carla) e o Home Assistant de mentira."""
import json
import os

from e2e_lib import OVERFLOW, TMP, FakeHA, main

ANA = "person.ana"
REGUA = """([novo, ref]) => {
  const P = ['font-size', 'font-weight', 'line-height', 'font-family', 'text-transform', 'letter-spacing', 'padding-top',
    'padding-bottom', 'border-top-width', 'border-top-left-radius', 'column-gap', 'flex-direction'];
  const med = (e) => { const c = getComputedStyle(e), o = {}; for (const p of P) o[p] = c.getPropertyValue(p);
    return o; };  // sem a altura: a grade estica a fileira da Ana e do Beto («sem celular» na segunda linha)
  const a = document.querySelector(novo), b = document.querySelector(ref);
  if (!a || !b) return ['não achei ' + (a ? ref : novo)];
  const A = med(a), B = med(b);
  return Object.keys(A).filter(k => A[k] !== B[k]).map(k => `${k}: ${A[k]} ≠ ${B[k]} (referência)`);
}"""
BOTAO = """(sel) => { const e = document.querySelector(sel); if (!e) return null; const d = e.querySelector('.cat-dot'), s = getComputedStyle(e);
  return { cor: e.dataset.accent || '', ponto: d ? getComputedStyle(d).backgroundColor : '', icone: !!e.querySelector('svg'),
    fundo: s.backgroundColor, borda: s.borderTopColor }; }"""
TINTA = """([k, perto]) => { const t = document.createElement('span'); t.dataset.accent = k;
  t.style.cssText = 'display:block;color:var(--a);border-top:1px solid var(--a-edge);background:color-mix(in srgb, var(--a) 18%, var(--surface))';
  document.querySelector(perto).append(t); const s = getComputedStyle(t), o = [s.color, s.borderTopColor, s.backgroundColor]; t.remove(); return o; }"""
APP = """() => getComputedStyle(document.documentElement).getPropertyValue('--tag').trim()"""


async def body(r, p):
    arq = os.path.join(TMP, "cronologia-pessoas.json")
    with open(arq, "w", encoding="utf-8") as f:
        json.dump({"app": "cronologia", "pessoas": [{"nome": "Ana Souza", "pet": False, "cor": "rosa"}, {"nome": "Beto", "pet": False, "cor": "azul"},
                                                    {"nome": "Rex", "pet": True, "cor": "ouro"}]}, f)
    ha = FakeHA()
    r.start(search=False, ha=ha, env={"INV_CRONOLOGIA": arq})
    r.api("PUT", "api/settings", {"news_every": 7, "news_aviso": True, "news_para": [ANA]})
    b = await r.browser(p)
    for size, tema, w in (("cel", "light", 390), ("cel", "dark", 390), ("pc", "light", 1280)):
        ctx, pg = await r.page(b, size, tema, user="Ana", user_id="u-ana")
        if size == "cel":
            await pg.set_viewport_size({"width": w, "height": 860})
        await r.open(pg, "#/config/opcoes", "#p-news-opts")
        await pg.wait_for_selector('.quem-p[data-id="person.carla"]', timeout=8000)
        app0 = await pg.evaluate(APP)
        rosa = await pg.evaluate(TINTA, ["rosa", ".quem"])
        azul = await pg.evaluate(TINTA, ["azul", ".quem"])
        ana, beto, carla = [await pg.evaluate(BOTAO, f'.quem-p[data-id="{i}"]') for i in (ANA, "person.beto", "person.carla")]
        r.eq([ana["cor"], ana["ponto"], ana["icone"]], ["rosa", rosa[0], False], f"{w} {tema}: a Ana (Ana Souza lá) com o pontinho rosa no lugar do ícone")
        r.eq([ana["fundo"], ana["borda"]], [rosa[2], rosa[1]], f"{w} {tema}: a Ana marcada no fundo rosa a 18% e a borda rosa")
        r.eq([beto["cor"], beto["ponto"]], ["azul", azul[0]], f"{w} {tema}: o Beto com o pontinho azul")
        r.eq([carla["cor"], carla["icone"]], ["", True], f"{w} {tema}: a Carla, sem cor lá, com o ícone de sempre")
        # 1.216.0: o Beto, também sem marcar (o nome marcado, como em toda escolha, fica em 600)
        r.eq(await pg.evaluate(REGUA, ['.quem-p[data-id="person.beto"]', '.quem-p[data-id="person.carla"]']), [], f"{w} {tema}: o botão com cor igual ao sem cor (a régua)")
        await pg.click('.quem-p[data-id="person.beto"]')
        await pg.wait_for_selector('.quem-p.on[data-id="person.beto"]')
        beto = await pg.evaluate(BOTAO, '.quem-p[data-id="person.beto"]')
        r.eq([beto["fundo"], beto["borda"], await pg.evaluate(APP)], [azul[2], azul[1], app0], f"{w} {tema}: tocar no Beto pinta o botão dele; a cor do app não muda")
        await pg.click('.quem-p[data-id="person.beto"]')
        await pg.wait_for_selector('.quem-p:not(.on)[data-id="person.beto"]')
        r.check(await pg.evaluate(OVERFLOW), f"{w} {tema}: nada passa da largura")
        await pg.locator(".quem").scroll_into_view_if_needed()
        await r.shot(pg, f"quem-{tema}-{w}")
        await ctx.close()
    await b.close()


main("pessoas_cor", body)
