"""Cobertura da tela (PADROES.md, «Toda mudança», item 3): os Preços de mercado (Mais › Pesquisas da IA › Preços de mercado:
a lista, Os que faltam, 1.191.0: o Todos no lugar do Escolher quais, a pesquisa andando, com erro e parada; a janela de um
item, o Apagar e o Usar este valor), o Preço de mercado na ficha do item e o Identificar com IA (um item da casa, um bem e um consumível; os erros, o nome
vazio, o Enter da dica e o Desfazer). 1.187.0: o tools/cobertura.py, certo agora no Windows (o \\r\\n do app.js), mostrou que
nenhum teste visual passava por eles. Pelo Run.por_dentro (o window.INV_T), com a API trocada por dentro (o window.F: método,
caminho e resposta; o resto vai ao servidor de teste). Itens e respostas inventados."""
from e2e_lib import INV_FAKE, main


async def body(r, p):
    r.start(search=False)
    r.api("PUT", "api/settings", {"consumiveis": True, "bens": True})
    cons = r.api("POST", "api/rooms", {"kind": "consumiveis"})["room"]["id"]
    r.api("POST", "api/items", {"room": cons, "name": "Detergente Exemplo", "cat": "c-limpeza", "dur": 30})
    bens = r.api("POST", "api/rooms", {"kind": "bens"})["room"]["id"]
    r.api("POST", "api/items", {"room": bens, "name": "Carro Exemplo", "cat": "veiculos", "value": 50000})
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "dark", sem_csp=True)
    await r.por_dentro(pg, "#/pesquisas/mercado", '[data-slot="merc-list"]')
    r.check(await pg.evaluate(INV_FAKE), "a API trocada por dentro")

    async def js(expr, arg=None):
        return await pg.evaluate(f"async (arg) => {{ const T = window.INV_T; {expr} }}", arg)

    await js("""
      const its = T.D.pat.filter((x) => ['eletronicos', 'utilidades'].includes(x.cat)).slice(0, 4);
      const itens = {}; its.forEach((x, i) => { itens[x.id] = i < 2 ? { at: '2026-11-0' + (i + 1) + 'T10:00:00', preco_medio: 300 + i * 100 } : null; });
      window.MERC = { itens, grupos: {} }; window.MI = { a: its[0].id, b: its[1].id, c: its[2].id };
      return true""")

    # -- a lista e a pesquisa de vários
    r.eq(await js("""Flimpa(); const res = [], sl = () => slot('merc-list');
        F('GET', '^api/mercado/todos$', { __erro: 'A lista caiu' }); T.mercJob = null; await T.loadMercAll(); res.push(sl().includes('A lista caiu'));
        Flimpa(); F('GET', '^api/mercado/todos$', MERC); await T.loadMercAll();
        res.push(document.querySelectorAll('#view [data-slot="merc-list"] .nlist > li').length, sl().includes('Ainda não pesquisado'), slot('merc-job'));
        return res"""), [True, 4, True, ""], "loadMercAll: o erro e a lista")
    r.eq(await js("""const res = [], j = () => slot('merc-job');
        T.renderMercJob({ stage: 'busy', progress: { feitos: 1, total: 4 } });
        const inativos = () => ['merc-todos', 'merc-faltam'].map((a) => document.querySelector('#view [data-act="' + a + '"]').disabled).join();
        res.push(j().includes('Pesquisando'), inativos(), document.querySelector('#view .njob [role="progressbar"]').getAttribute('aria-valuenow'));
        T.renderMercJob({ stage: 'busy', msg: 'Lendo os anúncios' }); res.push(j().includes('Lendo os anúncios'));
        T.renderMercJob({ stage: 'error', msg: 'Sem busca na web' }); res.push(j().includes('Sem busca na web'));
        T.renderMercJob(null); res.push(j(), inativos());
        return res"""), [True, "true,true", "25", True, True, "", "false,false"], "renderMercJob: andando (o Todos e o Os que faltam inativos), a mensagem, o erro e nada")
    r.eq(await js("""Flimpa(); const res = [];
        F('POST', '^api/mercado/lote$', { __erro: 'Sem busca' }); await T.startMercLote(null); res.push(ultimo().includes('Sem busca'));
        Flimpa(); F('POST', '^api/mercado/lote$', (b) => { window.LOTE = b; return { id: 'ml' }; }); F('DELETE', '^api/mercado/ml$', {}); F('GET', '^api/mercado/todos$', MERC);
        Fseq('GET', '^api/mercado/ml$', [{ stage: 'busy', progress: { feitos: 0, total: 3 } }, { stage: 'busy', progress: { feitos: 1, total: 3 } },
          { stage: 'busy', progress: { feitos: 1, total: 3 } }, { stage: 'busy' }, { stage: 'done', summary: { pesquisados: 1 } }]);
        await T.startMercLote([MI.c]); res.push(JSON.stringify(window.LOTE) === JSON.stringify({ itens: [MI.c] }));
        for (let i = 0; i < 4; i++) { await T.pollMercLote(); await dorme(30); } res.push(T.mercJob, ultimo());
        for (const [sm, stage] of [[{ pesquisados: 2, erros: 2 }, 'done'], [{}, 'done'], [null, 'error']]) {
          Flimpa(); F('GET', '^api/mercado/mm$', { stage, summary: sm, msg: 'Parou' }); F('DELETE', '^api/mercado/mm$', {}); F('GET', '^api/mercado/todos$', MERC);
          T.mercJob = 'mm'; await T.pollMercLote(); res.push(stage === 'done' ? ultimo() : slot('merc-job').includes('Parou'));
        }
        Flimpa(); F('GET', '^api/mercado/mn$', { __erro: 'Rede' }); T.mercJob = 'mn'; await T.pollMercLote(); res.push(slot('merc-job').includes('Rede'));
        T.mercJob = null; await T.pollMercLote();
        Flimpa(); F('GET', '^api/mercado/mo$', { stage: 'busy' });
        const s = document.querySelector('#view [data-slot="merc-job"]'); s.removeAttribute('data-slot');
        T.mercJob = 'mo'; await T.pollMercLote(); res.push(T.mercJob); s.setAttribute('data-slot', 'merc-job');
        T.mercJob = null; await T.cancelMercLote();
        Flimpa(); F('DELETE', '^api/mercado/mp$', { __erro: 'x' }); F('GET', '^api/mercado/todos$', MERC); T.mercJob = 'mp'; await T.cancelMercLote(); res.push(T.mercJob, ultimo().includes('parada'));
        Flimpa(); Fseq('GET', '^api/mercado/todos$', [{ ...MERC, job: { id: 'mq' } }, MERC]); F('GET', '^api/mercado/mq$', { stage: 'done', summary: { pesquisados: 3 } }); F('DELETE', '^api/mercado/mq$', {});
        T.mercJob = null; await T.loadMercAll(); await dorme(200); res.push(T.mercJob);
        return res"""),
         [True, True, None, "1 item pesquisado.", "2 itens pesquisados; 2 não deram.", "Nenhum item pesquisado.", True, True, None, None, True, None],
         "startMercLote e pollMercLote: o erro, andando, os resumos, a rede, fora da aba e Parar")
    # 1.191.0 (o dono: "ou é todos, ou é os que faltam"): o Todos manda os ids de todos da lista (um por grupo), também os
    # que já têm preço; sem a lista, só o aviso
    r.eq(await js("""Flimpa(); const res = [];
        T.mercOv = null; T.mercJob = null; T.mercTodos(); res.push(ultimo(), Fviu('POST api/mercado/lote'), !topo());
        F('POST', '^api/mercado/lote$', (b) => { window.LOTE = b; return { id: 'mr' }; }); F('GET', '^api/mercado/mr$', { stage: 'done', summary: { pesquisados: 4 } });
        F('DELETE', '^api/mercado/mr$', {}); F('GET', '^api/mercado/todos$', MERC);
        T.mercOv = MERC; T.mercTodos(); await dorme(300);
        res.push(JSON.stringify([...window.LOTE.itens].sort()) === JSON.stringify(Object.keys(MERC.itens).sort()), Object.keys(window.LOTE).join(), ultimo());
        return res"""), ["Nenhum item em Eletrônicos, Utilidades ou Veículos.", False, True, True, "itens", "4 itens pesquisados."],
         "mercTodos: sem lista, o aviso; com ela, os ids de todos, até os que já têm preço")

    # -- a janela do preço de um item
    r.eq(await js("""Flimpa(); const res = [], it = T.D.itemById.get(MI.a), sl = () => topo().querySelector('[data-slot="merc"]').textContent;
        const ai = T.S.settings.ai; T.S.settings.ai = false; T.openMerc(it); T.S.settings.ai = ai; res.push(!topo(), ultimo().includes('Ligue a IA ou o SerpApi'));
        F('GET', 'api/mercado\\\\?item=', { preco_medio: 777, preco_min: 600, preco_max: 900, resumo: 'Usados em bom estado', at: '2026-11-01T10:00:00',
          fontes: [{ url: 'https://exemplo.com.br/a', site: 'Exemplo' }, { url: 'https://b.exemplo.com.br' }] });
        T.openMerc(it); await dorme(80);
        res.push(sl().includes('Usados em bom estado'), sl().includes('Faixa encontrada') && sl().includes('preço médio de um usado no Brasil'), sl().includes('FontesExemplob.exemplo.com.br'), !topo().querySelector('[data-apagar]').hidden);
        await clica('[data-apagar]', 80); await resp(0); res.push(sl().includes('Usados'));
        F('DELETE', 'api/mercado\\\\?item=', { __erro: 'Não apagou' }); await clica('[data-apagar]', 80); await resp(1); res.push(sl().includes('Usados'));
        F('DELETE', 'api/mercado\\\\?item=', {}); F('GET', '^api/mercado/todos$', MERC); T.IMERC.id = it.id; await clica('[data-apagar]', 80); await resp(1); T.IMERC.id = null;
        res.push(sl().includes('apagado'));
        F('POST', '^api/mercado$', { id: 'mj' }); F('DELETE', '^api/mercado/mj$', {});
        Fseq('GET', '^api/mercado/mj$', [{ stage: 'busy' }, { stage: 'done', mercado: { preco_medio: it.value + 111, at: '2026-12-01T10:00:00' } }]);
        await clica('[data-again]', 1600); res.push(sl().includes('Pesquisado em'), !!topo().querySelector('[data-act="merc-usar"]'));
        await clica('[data-act="merc-usar"]', 400); res.push(T.D.itemById.get(it.id).value === it.value + 111, !!topo().querySelector('[data-merc-val]'));
        topo().querySelector('[data-merc-val]').value = '450,50'; await clica('[data-act="merc-usar"]', 400);
        const manualOk = T.D.itemById.get(it.id).value === 450.5;
        await acao(400); res.push(manualOk && T.D.itemById.get(it.id).value === it.value + 111);
        await clica('[data-x]', 400); res.push(!!topo());
        return res"""), [True, True, True, True, True, True, True, True, True, True, True, True, True, True, False],
         "openMerc: IA desligada, o guardado, o Apagar (Cancelar, erro e apagado), Buscar de novo, Usar este valor e Desfazer")
    r.eq(await js("""Flimpa(); const res = [], it = T.D.itemById.get(MI.b), sl = () => topo().querySelector('[data-slot="merc"]').textContent;
        F('GET', 'api/mercado\\\\?item=', {}); F('POST', '^api/mercado$', { __erro: 'Sem busca na web' });
        T.openMerc(it); await dorme(100); res.push(sl().includes('Sem busca na web')); await clica('[data-x]', 400);
        F('GET', 'api/mercado\\\\?item=', { __erro: 'x' }); F('POST', '^api/mercado$', { id: 'ms' }); F('GET', '^api/mercado/ms$', { __erro: 'Caiu' });
        T.openMerc(it); await dorme(100); res.push(sl().includes('Caiu')); await clica('[data-x]', 400);
        F('GET', '^api/mercado/ms$', { stage: 'error', msg: 'Sem anúncios' }); F('DELETE', '^api/mercado/ms$', {});
        T.openMerc(it); await dorme(100); res.push(sl().includes('Sem anúncios')); await clica('[data-x]', 400);
        F('GET', '^api/mercado/ms$', { stage: 'done' }); F('GET', '^api/mercado/todos$', MERC);
        T.openMerc(it); await dorme(100); res.push(!!topo().querySelector('[data-slot="merc"] .par')); await clica('[data-x]', 400);
        F('GET', '^api/mercado/ms$', async () => { await dorme(250); return { stage: 'busy' }; });
        T.openMerc(it); await dorme(80); await clica('[data-x]', 450); res.push(Fviu('DELETE api/mercado/ms'));
        F('GET', 'api/mercado\\\\?item=', async () => { await dorme(200); return {}; });
        T.openMerc(it); await dorme(30); await clica('[data-x]', 400);
        F('GET', 'api/mercado\\\\?item=', async () => { await dorme(200); throw new Error('x'); });
        T.openMerc(it); await dorme(30); await clica('[data-x]', 400);
        F('GET', 'api/mercado\\\\?item=', { preco_medio: 10 });
        T.openMerc(it); await dorme(80); await clica('[data-item]', 900); res.push(location.hash.startsWith('#/i/'));
        return res"""), [True, True, True, True, True, True], "openMerc: os erros, pronto sem nada, fechada no meio e Ver item")
    await js("history.back(); await dorme(400); location.hash = '#/pesquisas/mercado'; await dorme(600); return true")
    r.eq(await js("""Flimpa(); const res = [];
        F('GET', '^api/mercado/todos$', MERC); await T.loadMercAll();
        F('POST', '^api/mercado/lote$', { id: 'mt' }); F('GET', '^api/mercado/mt$', { stage: 'busy' }); F('DELETE', '^api/mercado/mt$', {});
        document.querySelector('#view [data-act="merc-faltam"]').click(); await dorme(100); res.push(T.mercJob);
        document.querySelector('#view [data-act="merc-cancel"]').click(); await dorme(100); res.push(T.mercJob);
        F('POST', '^api/mercado/lote$', (b) => { window.LOTE = b; return { id: 'mu' }; }); F('GET', '^api/mercado/mu$', { stage: 'busy' }); F('DELETE', '^api/mercado/mu$', {});
        document.querySelector('#view [data-act="merc-todos"]').click(); await dorme(100); res.push(T.mercJob, (window.LOTE.itens || []).length);
        document.querySelector('#view [data-act="merc-cancel"]').click(); await dorme(100); res.push(T.mercJob);
        F('GET', 'api/mercado\\\\?item=', { preco_medio: 10 }); document.querySelector('#view [data-act="merc-open"]').click(); await dorme(100);
        res.push(!!topo().querySelector('[data-slot="merc"]')); await clica('[data-x]', 400);
        const bts = [...document.querySelectorAll('#view #p-merc .oa .btn')].map((b) => { const q = b.getBoundingClientRect(); return [b.textContent.trim(), Math.round(q.width), Math.round(q.height), Math.round(q.top)]; });
        res.push(bts.map((b) => b[0]).join(), bts.length === 2 && bts[0].slice(1).join() === bts[1].slice(1).join());
        return res"""), ["mt", None, "mu", 4, None, True, "Todos,Os que faltam", True],
         "os botões da tela: Os que faltam, Parar, Todos (com os ids de todos), Parar e um item; o Todos e o Os que faltam do mesmo tamanho, lado a lado")

    # -- 1.226.0: os anúncios do SerpApi, com a condição, o preço e a loja; sem o preço ou o título, o que houver
    r.eq(await js("""Flimpa(); const it = T.D.itemById.get(MI.b);
        F('GET', 'api/mercado\\\\?item=', { preco_medio: 250, resumo: 'Preço de usado em 2 anúncios', at: '2026-11-01T10:00:00', fontes: [
          { url: 'https://produto.mercadolivre.com.br/MLB-1', site: 'produto.mercadolivre.com.br', titulo: 'Furadeira Exemplo', cond: 'usado', preco: 240, loja: 'Mercado Livre' },
          { url: 'https://loja.com.br/2', site: 'loja.com.br', cond: 'novo', preco: null, loja: 'Loja Ana' }] });
        T.openMerc(it); await dorme(80);
        const res = [topo().querySelector('.man-fontes-h').textContent, [...topo().querySelectorAll('.man-fontes li')].map((l) => l.textContent.replace(/\\s+/g, ' ').trim())];
        await clica('[data-x]', 400);
        const apis = T.S.apis; T.S.apis = { serpapi_mercado: true }; T.renderView(false); await dorme(50);
        res.push(document.querySelector('#p-merc .lead').textContent, T.itemMercHtml({ id: 'x' }).includes('pelos anúncios do Mercado Livre'));
        T.S.apis = apis; T.renderView(false); await dorme(50); res.push(document.querySelector('#p-merc .lead').textContent);
        return res"""), ["Anúncios", ["Furadeira Exemplo Usado · R$ 240 · Mercado Livre", "loja.com.br Novo · Loja Ana"],
                         "Preço médio de um usado no Brasil, pelos anúncios do Mercado Livre e do Google Shopping. Cada item usa de 2 a 4 buscas do SerpApi.", True,
                         "Preço médio de um usado no Brasil, pesquisado pela IA na internet."],
         "os anúncios com a etiqueta; o texto diz de onde vem o preço")

    # -- o Preço de mercado na ficha do item
    r.eq(await js("""Flimpa(); const res = [], it = T.D.itemById.get(MI.c), sl = () => document.querySelector('dialog[open] [data-slot="item-merc"]').textContent;
        F('GET', 'api/mercado\\\\?item=', {}); location.hash = '#/i/' + encodeURIComponent(it.id); await dorme(700);
        res.push(sl().includes('Buscar preço de mercado'));
        const ai = T.S.settings.ai; T.S.settings.ai = false; await T.searchItemMerc(it); T.S.settings.ai = ai; res.push(ultimo().includes('Ligue a IA ou o SerpApi'));
        F('POST', '^api/mercado$', { __erro: 'Sem busca na web' }); await T.searchItemMerc(it); await dorme(50); res.push(sl().includes('Sem busca na web'));
        F('POST', '^api/mercado$', { id: 'mf' }); F('GET', '^api/mercado/mf$', { __erro: 'Caiu' }); await T.searchItemMerc(it); await dorme(80); res.push(sl().includes('Caiu'));
        F('GET', '^api/mercado/mf$', { stage: 'error', msg: 'Sem anúncios' }); F('DELETE', '^api/mercado/mf$', {}); await T.searchItemMerc(it); await dorme(80); res.push(sl().includes('Sem anúncios'));
        Fseq('GET', '^api/mercado/mf$', [{ stage: 'busy' }, { stage: 'done', mercado: { preco_medio: (+it.value || 0) + 50, preco_min: 10, preco_max: 20, at: '2026-12-02T10:00:00' } }]);
        document.querySelector('dialog[open] [data-act="item-merc"]').click(); await dorme(60); res.push(sl().includes('Pesquisando'));
        await dorme(1500); res.push(sl().includes('Faixa encontrada'), !!document.querySelector('dialog[open] [data-act="merc-usar"]'));
        await T.usarMerc(it, 0); await T.usarMerc(null, 10);
        const v0 = it.value; document.querySelector('dialog[open] [data-act="merc-usar"]').click(); await dorme(400);
        res.push(T.D.itemById.get(it.id).value === (+v0 || 0) + 50, ultimo().startsWith('Valor:'));
        await acao(400); res.push(T.D.itemById.get(it.id).value === v0);
        F('PUT', '^api/items/', { __erro: 'Não gravou' }); await T.usarMerc(T.D.itemById.get(it.id), 99); res.push(ultimo().includes('Não gravou'));
        F('DELETE', 'api/mercado\\\\?item=', {}); document.querySelector('dialog[open] [data-act="item-merc-del"]').click(); await resp(1); await dorme(100);
        res.push(sl().includes('Buscar preço de mercado'));
        return res"""), [True, True, True, True, True, True, True, True, True, True, True, True, True],
         "na ficha: IA desligada, os erros, andando, pronto, Usar este valor, Desfazer, o erro ao gravar e Apagar")
    await js("history.back(); await dorme(500); return true")

    # -- Identificar com IA: um item da casa, um bem e um consumível
    r.eq(await js("""Flimpa(); const res = [], it = T.D.pat.find((x) => (x.photos || []).length && +x.value > 0 && !T.isCons(x.room));
        const ai = T.S.settings.ai; T.S.settings.ai = false; T.openIdentificar(it); T.S.settings.ai = ai; res.push(!topo());
        T.openIdentificar({ ...it, photos: [] }); res.push(!topo());
        F('POST', '^api/ai/item$', { __erro: 'A IA não respondeu' }); T.openIdentificar(it); await dorme(150);
        const d = topo(), err = d.querySelector('[data-id-err]');
        res.push(!err.hidden && err.textContent, d.querySelector('[data-id-again]').textContent.trim());
        F('POST', '^api/ai/item$', async (b) => { window.DICA = b.hint; await dorme(150); return { item: { name: 'Nome pela IA', details: 'Detalhes pela IA', cat: it.cat, value: it.value + 200,
          resumo: 'Primeiro parágrafo.\\n\\nSegundo\\ncom linha.' }, example: true }; });
        d.querySelector('[data-id-hint]').value = ' qual modelo? '; d.querySelector('[data-id-again]').click(); await dorme(20); d.querySelector('[data-id-again]').click();
        await dorme(300); res.push(window.DICA, d.querySelectorAll('.id-resumo p').length, !!d.querySelector('.help'), d.querySelector('[name="useVal"]').checked);
        d.querySelector('[data-id-hint]').dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true })); await dorme(30);
        d.querySelector('[data-id-save]').click(); await dorme(50); res.push(!!topo());
        await dorme(300); d.querySelector('[name="name"]').value = '  '; d.querySelector('[data-id-save]').click(); await dorme(50); res.push(err.textContent);
        d.querySelector('[name="name"]').value = 'Nome pela IA'; d.querySelector('[name="useVal"]').checked = true;
        F('PUT', '^api/items/', { __erro: 'Não gravou' }); d.querySelector('[data-id-save]').click(); await dorme(150); res.push(err.textContent, d.querySelector('[data-id-save]').disabled);
        Flimpa(); d.querySelector('[data-id-save]').click(); await dorme(700);
        const novo = T.D.itemById.get(it.id); res.push(!topo(), novo.name, novo.value === it.value + 200, ultimo());
        await acao(500); const volta = T.D.itemById.get(it.id); res.push(volta.name === it.name, volta.value === it.value);
        F('POST', '^api/ai/item$', async () => { await dorme(200); return { item: { name: 'X' } }; }); T.openIdentificar(it); await dorme(30); await clica('[data-x]', 400);
        F('POST', '^api/ai/item$', async () => { await dorme(200); throw new Error('x'); }); T.openIdentificar(it); await dorme(30); await clica('[data-x]', 400);
        res.push(!!topo());
        return res"""),
         [True, True, "A IA não respondeu", "Identificar de novo", "qual modelo?", 2, True, False, True, "Dê um nome ao item.", "Não gravou", False,
          True, "Nome pela IA", True, "Item atualizado pela IA", True, True, False],
         "Identificar com IA num item da casa: desligada, sem foto, o erro, a dica, o Enter no meio, o nome vazio, o erro ao gravar, Salvar e Desfazer")
    r.eq(await js("""Flimpa(); const res = [];
        const bem = T.D.pat.find((x) => x.name === 'Carro Exemplo'), con = T.D.consItems.find((x) => x.name === 'Detergente Exemplo');
        bem.photos = ['bem.jpg']; con.photos = ['con.jpg'];
        const grava = (b) => { window.CORPO = b; return { rev: T.S.rev, item: { ...T.D.itemById.get(window.ALVO), ...b } }; };
        F('PUT', '^api/items/', grava);
        F('POST', '^api/ai/item$', { item: { name: 'Carro pela IA', cat: 'veiculos', value: 48000 } });
        window.ALVO = bem.id; T.openIdentificar(bem); await dorme(150);
        res.push([...topo().querySelectorAll('#id-cat option')].map((o) => o.value).join(), topo().querySelector('#id-cat-l').textContent.trim(),
          [...topo().querySelectorAll('#id-cat-g button')].map((x) => [x.textContent.trim(), x.querySelector('use').getAttribute('href'), x.getAttribute('aria-pressed')].join(' ')).join());
        await clica('[data-id-save]', 600); res.push(window.CORPO.value, 'warranty' in window.CORPO, ultimo());
        await acao(400); res.push(window.CORPO.value);
        F('POST', '^api/ai/item$', { item: { name: 'Detergente pela IA', details: 'Para louça', cat: con.cat, dur: 45 } });
        window.ALVO = con.id; T.openIdentificar(con); await dorme(150);
        res.push(topo().querySelector('label[for="id-details"]').textContent.trim(), topo().querySelector('[name="useDur"]').checked, !topo().querySelector('[name="useVal"]'));
        await clica('[data-id-save]', 600); res.push(window.CORPO.dur, 'value' in window.CORPO);
        await acao(400); res.push(window.CORPO.dur);
        F('PUT', '^api/items/', { __erro: 'Não voltou' }); T.openIdentificar(con); await dorme(150);
        F('PUT', '^api/items/', grava); await clica('[data-id-save]', 600); F('PUT', '^api/items/', { __erro: 'Não voltou' }); await acao(400); res.push(ultimo());
        return res"""),
         ["imoveis,veiculos,outros", "Tipo", "Imóvel #i-home false,Veículo #i-car true,Outro #i-gem false", 50000, True, "Item atualizado pela IA", 50000, "O que é e para que serve", False, True, 30, False, 30, "Não voltou"],
         "Identificar com IA num bem (o Tipo em botões, como no cadastro; o valor sem mudar) e num consumível (a duração), com o Desfazer e o erro do Desfazer")
    await ctx.close()
    await b.close()


if __name__ == "__main__":
    main("e2e_cob_mercado", body)
