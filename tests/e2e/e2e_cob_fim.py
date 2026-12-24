"""Cobertura da tela (PADROES.md, «Toda mudança», item 3): o resto do que quase nunca acontece. O Falar com um pedaço sem
número e as observações que se juntam, o microfone sem a API, a Conversa aberta com a ficha de um item e com o item ou o
cômodo que sumiram, o PDF com a cor do app que não é um hexadecimal, a galeria sem fotos, o Mover sem mudar nada, a busca
num cômodo que não existe e o filtro de uma categoria que não existe mais. Pelo Run.por_dentro (o window.INV_T); nada é
gravado. Itens e falas inventados."""
from e2e_lib import INV_FAKE, main


async def body(r, p):
    r.start(search=False)
    b = await r.browser(p)
    ctx, pg = await r.page(b, "pc", "dark", sem_csp=True)
    await r.por_dentro(pg, "#/", "#view")
    r.check(await pg.evaluate(INV_FAKE), "a API trocada por dentro")

    async def js(expr, arg=None):
        return await pg.evaluate(f"async (arg) => {{ const T = window.INV_T; {expr} }}", arg)

    # -- o Falar e o microfone: o pedaço sem número, as observações que se juntam, sem a API
    r.eq(await js("""
        const a = T.splitSpoken('mesa, 300 reais, cadeira, mil reais, reais, real; estante, 2.499,90');
        return [a.map((x) => [x.name, x.value || 0, x.details || ''].join('|')).join(' / '), T.valueOf('reais'), T.micError({ name: 'NoApi' }).slice(0, 30), T.micError(null)]"""),
         ["Mesa|300| / Cadeira|1000|reais; real / Estante|2499.9|", 0, "Este navegador não deixa usar ", "Não consegui abrir o microfone. Tente de novo."], "o Falar: o pedaço sem número e as observações que se juntam; o microfone sem a API")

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


    # -- os dados da internet num item sem nome, a foto sem tipo e sem tamanho, o toggle fora de um elemento, as
    # Configurações procurando em todas as abas e o horário do aviso que não foi gravado
    r.eq(await js("""const res = [];
        res.push(JSON.stringify(T.webFills({}, { name: 'Abajur Exemplo' }, true, true)), JSON.stringify(T.webFills({}, { name: 'Abajur Exemplo' }, true, false)));
        const c = document.createElement('canvas'); c.width = 0; c.height = 0;
        try { await T.toJpeg(c, 100, 0.8); res.push('ok'); } catch (e) { res.push('erro'); }
        try { await T.uploadPhoto(new File(['x'], 'foto-sem-tipo')); res.push('enviou'); } catch (e) { res.push(e.message.length > 0); }
        document.dispatchEvent(new Event('toggle'));
        location.hash = '#/config'; await dorme(400); T.BUSCA.config = 'zona'; T.renderView(false); await dorme(500);
        res.push(!!document.querySelector('#view .config-tudo')); delete T.BUSCA.config;
        const st = { news: T.S.settings.news, hora: T.S.settings.news_hora, every: T.S.settings.news_every };
        T.S.settings.news = true; T.S.settings.news_every = 7; delete T.S.settings.news_hora; location.hash = '#/config/opcoes'; await dorme(400); T.renderView(false); await dorme(400);
        res.push(document.querySelector('#view').textContent.includes('10:00'));
        T.S.settings.news = st.news; T.S.settings.news_every = st.every; if (st.hora) T.S.settings.news_hora = st.hora;
        location.hash = '#/'; await dorme(300);
        return res"""), ['{"name":"Abajur Exemplo"}', '{"name":"Abajur Exemplo"}', "erro", True, True, True], "os dados da internet num item sem nome, a foto sem tipo, as Configurações em todas as abas e o horário padrão")


main("e2e_cob_fim", body)
