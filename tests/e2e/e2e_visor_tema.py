"""1.186.0 (o dono, com o print do visor de fotos: "esta tela não deveria respeitar o tema claro escuro igual os outros
apps?"): o visor de fotos de um cômodo com as cores do tema, em 390 e 1280 px, claro e escuro. O fundo do visor é o da
página (o --paper), o painel é um cartão (o --surface, com a linha de sempre), os botões são os de sempre; as setas ficam
legíveis por cima da foto (o fundo do cartão). A casa de teste."""
from e2e_lib import OVERFLOW, main

# a cor de cada coisa e a luminância (0 a 1), e a de um elemento de prova com a variável do tema
MEDE = """() => {
  const lum = (c) => { const m = c.match(/[\\d.]+/g).map(Number); const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
    return 0.2126 * f(m[0]) + 0.7152 * f(m[1]) + 0.0722 * f(m[2]); };
  const prova = (css) => { const t = document.createElement('button'); t.style.cssText = css; document.querySelector('dialog.viewer').appendChild(t);
    const bg = getComputedStyle(t).backgroundColor; t.remove(); return bg; };
  const ref = (cls) => { const t = document.createElement('button'); t.className = cls; document.querySelector('dialog.viewer .vside').appendChild(t);
    const cs = getComputedStyle(t), out = [cs.backgroundColor, cs.color]; t.remove(); return out; };
  const d = document.querySelector('dialog.viewer'), s = d.querySelector('.vside'), b = s.querySelector('.vacts .btn:not(.primary)'), nav = d.querySelector('.vnav');
  const cs = (e) => getComputedStyle(e);
  return { dlg: cs(d).backgroundColor, paper: prova('background: var(--paper)'), side: cs(s).backgroundColor, surface: prova('background: var(--surface)'),
    borda: cs(s).borderLeftWidth !== '0px' ? cs(s).borderLeftColor : cs(s).borderTopColor, line: (() => { const t = document.createElement('i'); t.style.cssText = 'border: 1px solid var(--line)'; d.appendChild(t); const c = getComputedStyle(t).borderTopColor; t.remove(); return c; })(),
    btn: b ? [cs(b).backgroundColor, cs(b).color] : null, btnRef: ref('btn'), prim: cs(s.querySelector('.btn.primary')).backgroundColor,
    texto: cs(d).color, pos: d.querySelector('.pos') ? cs(d.querySelector('.pos')).color : null, muted: (() => { const t = document.createElement('i'); t.style.color = 'var(--muted)'; d.appendChild(t); const c = getComputedStyle(t).color; t.remove(); return c; })(),
    nav: nav ? [cs(nav).backgroundColor, cs(nav).color] : null,
    lumDlg: lum(cs(d).backgroundColor), lumSide: lum(cs(s).backgroundColor), lumTexto: lum(cs(d).color) };
}"""


async def body(r, p):
    r.start(search=False)
    b = await r.browser(p)
    for size, w in (("cel", 390), ("pc", 1280)):
        for scheme in ("light", "dark"):
            tag = f"[{w} {scheme}]"
            ctx, pg = await r.page(b, size, scheme)
            if size == "cel":
                await pg.set_viewport_size({"width": 390, "height": 844})
            await r.open(pg, "#/c/sala", ".rhead")
            await pg.click(".strip .ph")
            await pg.wait_for_selector("dialog.viewer .vside .vacts")
            await pg.wait_for_timeout(300)
            m = await pg.evaluate(MEDE)
            r.eq(m["dlg"], m["paper"], f"{tag} o fundo do visor é o da página")
            r.eq(m["side"], m["surface"], f"{tag} o painel é um cartão")
            r.eq(m["borda"], m["line"], f"{tag} com a linha de sempre")
            r.eq(m["btn"], m["btnRef"], f"{tag} os botões como no resto do app")
            r.eq(m["prim"], "rgb(26, 127, 55)", f"{tag} o Adicionar item com esta foto no verde da ação")
            r.check(m["pos"] is None or m["pos"] == m["muted"], f"{tag} o contador no cinza do texto apagado ({m['pos']})")
            r.check(m["nav"] is not None and m["nav"][0] != "rgba(0, 0, 0, 0)", f"{tag} as setas com o fundo do cartão por cima da foto ({m['nav']})")
            if scheme == "light":
                r.check(m["lumDlg"] > 0.8 and m["lumSide"] > 0.8 and m["lumTexto"] < 0.2, f"{tag} claro: fundo e painel claros, o texto escuro ({m['lumDlg']:.2f}, {m['lumSide']:.2f}, {m['lumTexto']:.2f})")
            else:
                r.check(m["lumDlg"] < 0.1 and m["lumSide"] < 0.1 and m["lumTexto"] > 0.6, f"{tag} escuro: fundo e painel escuros, o texto claro ({m['lumDlg']:.2f}, {m['lumSide']:.2f}, {m['lumTexto']:.2f})")
            r.check(await pg.evaluate(OVERFLOW), f"{tag} nada passa da largura")
            await r.shot(pg, f"visor-{w}-{'claro' if scheme == 'light' else 'escuro'}")
            await ctx.close()
    await b.close()


main("e2e_visor_tema", body)
