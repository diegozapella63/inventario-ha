"""Cobertura da tela (PADROES.md, «Toda mudança», item 3): o resto do que quase nunca acontece. O Falar com um pedaço sem
número e as observações que se juntam, o microfone sem a API, a Conversa aberta com a ficha de um item e com o item ou o
cômodo que sumiram, o PDF com a cor do app que não é um hexadecimal, a galeria sem fotos, o Mover sem mudar nada, a busca
num cômodo que não existe e o filtro de uma categoria que não existe mais. Pelo Run.por_dentro (o window.INV_T); nada é
gravado. Itens e falas inventados."""
from e2e_lib import INV_FAKE, main


async def body(r, p):
    r.start(search=False)
    b = await r.browser(p)
    ctx, pg = await r.page(b, "pc", "dark")
    await r.por_dentro(pg, "#/", "#view")
    r.check(await pg.evaluate(INV_FAKE), "a API trocada por dentro")

    async def js(expr, arg=None):
        return await pg.evaluate(f"async (arg) => {{ const T = window.INV_T; {expr} }}", arg)

    # -- o Falar e o microfone: o pedaço sem número, as observações que se juntam, sem a API
    r.eq(await js("""
        const a = T.splitSpoken('mesa, 300 reais, cadeira, mil reais, reais, real; estante, 2.499,90');
        return [a.map((x) => [x.name, x.value || 0, x.details || ''].join('|')).join(' / '), T.valueOf('reais'), T.micError({ name: 'NoApi' }).slice(0, 30), T.micError(null)]"""),
         ["Mesa|300| / Cadeira|1000|reais; real / Estante|2499.9|", 0, "Este navegador não deixa usar ", "Não consegui abrir o microfone (erro)."], "o Falar: o pedaço sem número e as observações que se juntam; o microfone sem a API")

    # -- a Conversa com a ficha aberta, com o item e o cômodo que sumiram; as ideias de um item
    r.eq(await js("""const res = [];
        const it = T.D.items[0];
        location.hash = '#/i/' + encodeURIComponent(it.id); await dorme(500);
        const sc = T.chatScreen(); res.push(sc.view, sc.item === it.id);
        res.push(T.chatAbout({ item: 'nao-ha' }), T.chatAbout({ room: 'nao-ha' }), T.chatIdeas({ item: it.id }).length > 0);
        location.hash = '#/'; await dorme(400);
        return res"""), ["item", True, "este item", "este cômodo", True], "a Conversa com a ficha aberta e com o item e o cômodo que sumiram")

    # -- o PDF com a cor que não é hexadecimal, a galeria sem fotos, a busca num cômodo que sumiu, o filtro de uma categoria que sumiu
    r.eq(await js("""const res = [];
        const h = document.documentElement; h.style.setProperty('--a', 'red'); h.style.setProperty('--a-text', 'blue');
        res.push(T.reportPdfHref(true, false)); h.style.removeProperty('--a'); h.style.removeProperty('--a-text');
        res.push(T.galleryHtml({ id: 'sem-fotos' }).length > 0);
        res.push(T.matches({ name: 'Abajur Exemplo', details: '', room: 'nao-ha', cat: 'nao-ha' }, ['abajur']));
        res.push(T.filtrosVal({ cat: 'nao-ha', room: 'sala' }, T.tipos(), 'casa', T.filtrosDe('casa')));
        return res"""), ["api/relatorio.pdf?fotos=1&itens=0", True, True, '<span class="filtros-val"> · Sala de estar</span>'], "o PDF com a cor que não é hexadecimal, a galeria sem fotos, a busca e o filtro do que sumiu")

    # -- o Mover sem mudar nada (sem zonas), fecha com o aviso
    r.eq(await js("""const res = [];
        const z = T.S.settings.zones; T.S.settings.zones = false;
        const it = T.D.items[0];
        for (const x of [it]) { T.moveItem(x); await dorme(150); await clica('[data-ok]', 200); res.push(ultimo()); }
        T.S.settings.zones = z;
        return res"""), ["O item já está em Sala de estar."], "o Mover sem mudar nada")


main("e2e_cob_fim", body)
