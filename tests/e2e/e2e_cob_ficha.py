"""Cobertura da tela (PADROES.md, «Toda mudança», item 3): a ficha do item e as janelas que saem dela, com o que quase
nunca acontece. Pelo Run.por_dentro (o window.INV_T) e a API trocada por dentro (o window.F): a câmera (sem câmera, sem
permissão, fechada no meio, o limite de fotos), o arrastar e soltar, as fotos do cômodo, a Buscar foto na internet (a
busca velha, o erro, os dados do produto, a foto que não baixa), os Recursos, o Parecer, a Tabela FIPE, as Novidades da
ficha e da janela, as Novidades de um app do celular, as Tarefas no ResolvIA e as Compras no EconomIA. Itens, respostas e
sites inventados."""
from e2e_lib import INV_FAKE, main


async def body(r, p):
    r.start(search=False)
    r.app.request("PUT", "api/settings", {"consumiveis": True, "news": True, "news_apps": True})
    st, _, area = r.app.request("POST", "api/rooms", {"kind": "bens"})
    r.app.request("POST", "api/items", {"room": area["room"]["id"], "name": "Carro Exemplo", "cat": "veiculos", "value": 50000,
                                        "fipe": "005340-6", "fipeYear": 2014})
    st, _, cons = r.app.request("POST", "api/rooms", {"kind": "consumiveis"})
    r.app.request("POST", "api/items", {"room": cons["room"]["id"], "name": "Detergente Exemplo", "dur": 30})
    b = await r.browser(p, camera=True)
    ctx, pg = await r.page(b, "cel", "dark", perms=["camera"], sem_csp=True)
    await r.por_dentro(pg, "#/", "#view")
    r.check(await pg.evaluate(INV_FAKE), "a API trocada por dentro")

    async def js(expr, arg=None):
        return await pg.evaluate(f"async (arg) => {{ const T = window.INV_T; {expr} }}", arg)

    await js("""
      window.I = { ele: T.D.items.find((i) => i.cat === 'eletronicos' && !T.isArea(i.room)).id, carro: T.D.bensItems[0].id,
        cons: T.D.consItems[0].id, casa: T.D.items.find((i) => !T.isArea(i.room) && i.cat !== 'eletronicos').id };
      window.it = (k) => T.D.itemById.get(I[k]);
      window.ficha = async (k) => { location.hash = '#/i/' + encodeURIComponent(I[k]); await dorme(300); return !!T.sheet; };
      window.fecha = async () => { location.hash = '#/'; await dorme(250); };
      window.fs = (s) => { const d = T.sheet && T.sheet.dlg, e = d && d.querySelector('[data-slot="' + s + '"]'); return e ? e.textContent.replace(/\\s+/g, ' ').trim() : null; };
      window.ts = (s) => { const e = topo() && topo().querySelector('[data-slot="' + s + '"]'); return e ? e.textContent.replace(/\\s+/g, ' ').trim() : null; };
      const img = (w, h, liso) => { const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d');
        g.fillStyle = '#888'; g.fillRect(0, 0, w, h); if (!liso) for (let k = 0; k < 9; k += 2) { g.fillStyle = '#fff'; g.fillRect(k * w / 9, 0, w / 9, h); g.fillStyle = '#000'; g.fillRect((k + 1) * w / 9, 0, w / 9, h); }
        return c.toDataURL('image/png'); };
      window.IMG = { a: img(90, 80), a2: img(180, 160), a3: img(9, 8), liso: img(90, 80, true) };
      return true""")

    # -- as ajudas das fotos da internet: o site, o que os dados preenchem, os arquivos de imagem, os 64 bits e as repetidas
    r.eq(await js("""const res = [], J = (x) => JSON.stringify(x);
        res.push(T.siteOf('nao url'), T.siteOf('https://www2.exemplo.com/x'), T.siteOf('https://m.exemplo.com'));
        res.push(J(T.webFills({ name: 'A' }, null, true)));
        res.push(J(T.webFills({ name: 'Aa', cat: 'outros', details: '' }, { name: 'Bb', details: 'D', cat: 'eletronicos', value: 10 }, true)));
        res.push(J(T.webFills({ name: 'Aa', value: 5, cat: 'eletronicos', details: 'x' }, { name: 'aa', details: 'D', cat: 'outros', value: 10 }, true)));
        res.push(J(T.webFills({ name: 'Aa' }, { name: 'Bb', details: 'D', cat: 'c-outros' }, true, true)));
        res.push(J(T.webFills({ name: 'Aa', cat: 'c-outros', details: 'y' }, { name: 'aa', cat: 'c-nao' }, true, true)));
        const k = Object.keys(T.CCAT).find((x) => x !== 'c-outros');
        res.push(T.webFills({ cat: 'outros' }, { cat: 'c-outros' }, false, true).cat, T.webFills({ cat: 'c-outros' }, { cat: k }, false, true).cat === k,
          J(T.webFills({ cat: 'c-outros' }, { cat: 'c-outros' }, false, true)));
        const f = (n, t) => new File(['x'], n, { type: t });
        res.push(T.imageFiles([f('a.png', 'image/png'), f('a.jpg', ''), f('semext', ''), f('a.pdf', ''), f('b.pdf', 'application/pdf')]).length, T.imageFiles(null).length);
        const b1 = await T.fotoBits(IMG.a); res.push(Array.isArray(b1) && b1.length, await T.fotoBits(IMG.liso), await T.fotoBits('data:image/png;base64,xx'));
        const l = await T.semRepetidas([{ n: 3, s: IMG.liso }, { n: 1, w: 90, h: 80, s: IMG.a }, { n: 2, w: 180, h: 160, s: IMG.a2 }, { n: 4, s: 'data:image/png;base64,xx' }, { n: 5, w: 9, h: 8, s: IMG.a3 }], (x) => x.s);
        res.push(l.map((x) => x.n).join());
        return res"""),
         ["", "exemplo.com", "exemplo.com", "{}", '{"name":"Bb","details":"D","cat":"eletronicos","value":10}', "{}",
          '{"name":"Bb","details":"D","cat":"c-outros"}', "{}", "c-outros", True, "{}", 3, 0, 64, None, None, "3,2,4"],
         "siteOf, webFills (casa e consumível), imageFiles, fotoBits e semRepetidas")

    # -- a câmera: sem câmera, sem permissão, fechada no meio, ocupada, várias fotos com o limite, a lanterna, o Escolher fotos
    r.eq(await js("""const res = [], md = navigator.mediaDevices, gum = md.getUserMedia;
        const msg = () => { const e = topo().querySelector('.cam-msg p'); return e ? e.textContent.slice(0, 20) : ''; };
        const cam = (a) => topo().querySelector('[data-cam="' + a + '"]');
        Object.defineProperty(navigator, 'mediaDevices', { value: undefined, configurable: true });
        let p = T.takePhotos(); await dorme(80); res.push(msg()); cam('pick').click(); res.push(await p);
        const seg = Object.getOwnPropertyDescriptor(window, 'isSecureContext');
        Object.defineProperty(window, 'isSecureContext', { value: false, configurable: true });
        p = T.takePhotos(); await dorme(80); res.push(msg()); cam('close').click(); res.push((await p).length);
        if (seg) Object.defineProperty(window, 'isSecureContext', seg); else delete window.isSecureContext;
        delete navigator.mediaDevices;
        const erro = (n) => async () => { throw Object.assign(new Error(n), { name: n }); };
        for (const n of ['NotAllowedError', 'NotReadableError', 'Outro']) { md.getUserMedia = erro(n); p = T.takePhotos(); await dorme(80); res.push(msg()); cam('close').click(); await p; }
        md.getUserMedia = async () => { await dorme(150); throw Object.assign(new Error('x'), { name: 'NotAllowedError' }); };
        p = T.takePhotos(); await dorme(20); cam('close').click(); await p; await dorme(200);
        let pare = 0; md.getUserMedia = async (c) => { await dorme(300); const s = await gum.call(md, c); s.getTracks().forEach((t) => { const st = t.stop.bind(t); t.stop = () => { pare++; st(); }; }); return s; };
        p = T.takePhotos(); await dorme(20); cam('close').click(); await p; await ate(() => pare > 0); res.push(pare > 0);
        md.getUserMedia = gum;
        let n = 0; const tira = async () => { await ate(() => !cam('shoot').disabled); cam('shoot').click(); n++;
          await ate(() => cam('done').textContent === 'Pronto (' + n + ')'); };
        p = T.takePhotos({ max: 4, title: 'Fotos Exemplo' }); await ate(() => !cam('shoot').disabled);
        topo().querySelector('video').click(); cam('torch').click(); await ate(() => cam('torch').hidden); res.push(cam('torch').hidden);
        Object.defineProperty(navigator, 'vibrate', { value: () => { throw new Error('x'); }, configurable: true });
        await tira(); Object.defineProperty(navigator, 'vibrate', { value: undefined, configurable: true });
        await tira(); await tira(); await tira(); delete navigator.vibrate;
        res.push(topo().querySelector('[data-cam-shots]').textContent, cam('done').textContent, topo().querySelector('[data-cam-hint]').textContent, cam('shoot').disabled);
        cam('done').click(); res.push((await p).length);
        md.getUserMedia = gum; return res"""),
         ["Este aparelho não de", "pick", "A câmera não abre aq", 0, "Sem permissão para a", "A câmera está sendo ", "Não consegui abrir a",
          True, True, "+1", "Pronto (4)", "Limite de fotos deste item.", True, 4],
         "a câmera: sem câmera, http, sem permissão, ocupada, fechada no meio, a lanterna e o limite")

    # -- arrastar e soltar, as fotos de um cômodo que não há
    r.eq(await js("""const res = [], el = document.createElement('div'), filho = document.createElement('span'); el.append(filho); document.body.append(el);
        let got = null; T.wireDrop({}, el, (f) => { got = f.length; });
        const dt = new DataTransfer(); dt.items.add(new File(['x'], 'a.png', { type: 'image/png' }));
        el.dispatchEvent(new DragEvent('dragover', { dataTransfer: dt, bubbles: true, cancelable: true })); res.push(el.classList.contains('over'));
        el.dispatchEvent(new DragEvent('dragleave', { dataTransfer: dt, bubbles: true, relatedTarget: filho })); res.push(el.classList.contains('over'));
        el.dispatchEvent(new DragEvent('dragleave', { dataTransfer: dt, bubbles: true, relatedTarget: document.body })); res.push(el.classList.contains('over'));
        el.dispatchEvent(new DragEvent('drop', { dataTransfer: new DataTransfer(), bubbles: true, cancelable: true })); res.push(got);
        el.dispatchEvent(new DragEvent('drop', { dataTransfer: dt, bubbles: true, cancelable: true })); res.push(got);
        el.dispatchEvent(new DragEvent('dragover', { dataTransfer: new DataTransfer(), bubbles: true })); res.push(el.classList.contains('over')); el.remove();
        const p = T.roomPhotoPicker('nao-ha'); await dorme(80); res.push(topo().querySelector('h2').textContent.trim(), topo().querySelector('.dlg-b p.muted').textContent.trim());
        await clica('[data-x]'); res.push((await p).length);
        return res"""),
         [True, True, False, None, 1, False, "Fotos de cômodo", "Este cômodo ainda não tem outras fotos.", 0],
         "o arrastar e soltar e as fotos de um cômodo que não há")

    # -- a Buscar foto na internet: IA desligada, o erro, a busca velha, o produto sem fotos, as fotos, a que não baixa
    r.eq(await js("""const res = [], web = () => ts('web') || '';
        T.S.settings.ai = false; res.push(await T.webPhotoSearch({ name: 'x' }), ultimo().slice(0, 20)); T.S.settings.ai = true;
        Flimpa(); F('POST', '^api/web-photos$', { __erro: 'Sem busca' });
        const p = T.webPhotoSearch({ name: 'Exemplo', details: 'd', fills: (pr) => T.webFills({ name: 'Exemplo' }, pr, true) }); await dorme(150);
        res.push(web());
        const q = () => topo().querySelector('#wq'), vai = () => topo().querySelector('[data-wq]').requestSubmit();
        q().value = '  '; vai(); await dorme(50); res.push(web());
        window.WJ = {}; let cnt = 0;
        Flimpa(); F('DELETE', '^api/web-photos/', { __erro: 'x' });
        F('POST', '^api/web-photos$', async () => { const k = ++cnt; if (k === 3) await dorme(200); return { id: 's' + k }; });
        F('GET', '^api/web-photos/s\\\\d+$', async (b, pth) => { const v = WJ[pth.split('/').pop()]; return typeof v === 'function' ? await v() : Array.isArray(v) ? (v.length > 1 ? v.shift() : v[0]) : v; });
        WJ.s1 = async () => { await dorme(250); return { stage: 'error', msg: 'velho' }; };
        WJ.s2 = () => ({ __erro: 'Caiu' });
        q().value = 'Outro'; vai(); await dorme(60); vai(); await dorme(400); res.push(web(), Fviu('DELETE api/web-photos/s1'));
        const prod = { name: 'Produto Exemplo', details: 'Det', cat: 'eletronicos', value: 99 };
        WJ.s4 = [{ stage: 'busy', msg: 'Procurando' }, { stage: 'error', msg: 'Sem fotos', product: prod }];
        vai(); await dorme(30); vai(); await dorme(1700); res.push(web().includes('Sem fotos'), web().includes('A IA achou estes dados'), web().includes('Valor'));
        window.INV_WEB_IMG = (job, n) => (n === 0 ? IMG.a : n === 1 ? IMG.liso : 'api/nao-ha/' + n);
        WJ.s5 = { stage: 'done', example: true, product: prod, results: [{ n: 0, site: 'exemplo.com', w: 90, h: 80, page: 'https://exemplo.com/p' }, { n: 1, site: 'loja.exemplo', image: 'https://loja.exemplo/f.png' }, { n: 2, site: 'outro.exemplo' }] };
        vai(); await dorme(500); res.push(web().includes('3 fotos encontradas'), web().includes('Exemplo simulado'), web().includes('nome, detalhes, categoria e valor'));
        const ok = topo().querySelector('[data-ok]'); ok.disabled = false; ok.click(); await dorme(50);
        topo().querySelector('.wimg[data-n="2"]').click(); await dorme(30); ok.click(); await dorme(300); res.push(ultimo(), ok.textContent);
        topo().querySelector('[data-fill]').checked = false;
        topo().querySelector('.wgrid').dispatchEvent(new MouseEvent('dblclick', { bubbles: true })); await dorme(30);
        await clica('[data-only]'); const got = await p; res.push(got.file, got.src, got.product.name);
        delete window.INV_WEB_IMG;
        return res"""),
         [None, "A IA está desligada.", "Sem busca", "Sem busca", "Caiu", True, True, True, True, True, True, True,
          "Esta busca terminou. Busque de novo.", "Usar foto", None, None, "Produto Exemplo"],
         "a Buscar foto na internet: o erro, a busca velha, o produto sem fotos, a foto que não baixa e a que vai")
    r.eq(await js("""const res = [];
        window.INV_WEB_IMG = () => IMG.a;
        Flimpa(); F('POST', '^api/web-photos$', { id: 'u1' }); F('DELETE', '^api/web-photos/', {});
        F('GET', '^api/web-photos/u1$', { stage: 'done', product: { x: 1 }, results: [{ n: 0, site: 'exemplo.com' }] });
        let p = T.webPhotoSearch({ name: 'Sabão', cons: true, fills: () => ({ details: 'D' }) }); await dorme(400);
        res.push(ts('web').includes('1 foto encontrada'), ts('web').includes('Preencher também detalhes'), ts('web').includes('Exemplo simulado'), Fviu('POST api/web-photos'));
        await clica('[data-only]'); let got = await p; res.push(got.file, got.product.x);
        Flimpa(); F('POST', '^api/web-photos$', { id: 'u2' }); F('DELETE', '^api/web-photos/', {}); F('GET', '^api/web-photos/u2$', { stage: 'error', msg: 'Nada' });
        p = T.webPhotoSearch({ name: 'Sabão' }); await dorme(300); res.push(ts('web')); await clica('[data-x]'); res.push(await p, Fviu('DELETE api/web-photos/u2'));
        delete window.INV_WEB_IMG; return res"""),
         [True, True, False, True, None, 1, "Nada", None, True], "um resultado só, os dados sem foto, o erro sem produto e o Fechar")

    # -- a foto da internet na ficha: fechada, sem nada novo, os dados preenchidos, o erro e o Desfazer que falha
    r.eq(await js("""const res = [];
        Flimpa(); F('POST', '^api/web-photos$', { id: 'w1' }); F('DELETE', '^api/web-photos/', {});
        F('GET', '^api/web-photos/w1$', { stage: 'error', msg: 'Sem fotos', product: { details: 'Detalhe Exemplo' } });
        const i0 = { ...it('casa') }, cur = T.D.itemById.get(I.casa); const det = cur.details; cur.details = '';
        let p = T.addWebPhoto(cur); await dorme(300); await clica('[data-x]'); await p;
        p = T.addWebPhoto(cur); await dorme(300); cur.details = 'x'; await clica('[data-only]'); await p; res.push(T.D.itemById.get(I.casa).details); cur.details = '';
        F('GET', '^api/web-photos/w1$', { stage: 'error', msg: 'Sem fotos', product: { details: 'Detalhe Exemplo' } });
        F('PUT', '^api/items/', { __erro: 'Não gravou' });
        p = T.addWebPhoto(cur); await dorme(300); res.push(ts('web').includes('Detalhes')); await clica('[data-only]'); await p; await dorme(100); res.push(ultimo());
        Flimpa(); F('POST', '^api/web-photos$', { id: 'w1' }); F('DELETE', '^api/web-photos/', {});
        F('GET', '^api/web-photos/w1$', { stage: 'error', msg: 'Sem fotos', product: { details: 'Detalhe Exemplo' } });
        T.D.itemById.get(I.casa).details = '';
        p = T.addWebPhoto(T.D.itemById.get(I.casa)); await dorme(300); await clica('[data-only]'); await p; await dorme(200); res.push(ultimo(), T.D.itemById.get(I.casa).details);
        F('PUT', '^api/items/', { __erro: 'Não voltou' }); await acao(200); res.push(ultimo());
        Flimpa(); return res"""),
         ["x", True, "Não gravou", "Dados do produto preenchidos", "Detalhe Exemplo", "Não voltou"],
         "a foto da internet na ficha: fechada, sem dados novos, o erro, os dados e o Desfazer que falha")

    # -- as novidades: a data, a lista de cada jeito
    r.eq(await js("""const res = [], it0 = { name: 'Rádio Exemplo' };
        res.push(T.newsDate(''), T.newsDate('2026'), T.newsDate('2026-03'), T.newsDate('2026-03-05'));
        const h = (r) => { const d = document.createElement('div'); d.innerHTML = T.newsListHtml(r, it0); return d.textContent.replace(/\\s+/g, ' ').trim(); };
        res.push(h({ at: '' }), h({ news: { apagadas: 1 }, example: true }));
        res.push(h({ news: { produto: 'rádio exemplo', novidades: [{ nova: true, tipo: 'recall', boato: true, data: '2026-03', titulo: 'Recall Exemplo', resumo: 'Resumo', fonte: 'https://www.exemplo.com/a' },
          { tipo: 'xx', titulo: 'Outra', fonte: 'https://b.exemplo/x', site: 'Site B' }] } }));
        res.push(h({ news: { produto: 'Outro Nome', novidades: [] } }).includes(', como Outro Nome'));
        return res"""),
         ["", "2026", "mar. 2026", "5 mar. 2026", "Nada novo nos últimos 12 meses. Buscado .",
          "Nada novo além do que você apagou. Exemplo simulado da prévia. Buscado .",
          "NovaRecallBoatomar. 2026 Recall ExemploResumo exemplo.com Novidade Outra Site B Buscado .", True],
         "newsDate e newsListHtml de cada jeito")

    # -- a ficha de um eletrônico: os Recursos e as Novidades (guardadas, a busca velha, os erros, a busca e o Apagar)
    r.eq(await js("""const res = [];
        Flimpa(); T.IREC.id = null; T.INEWS.id = null; T.S.resolvia = false;
        const nov = { news: { novidades: [{ nova: true, tipo: 'atualizacao', titulo: 'Versão Exemplo', fonte: 'https://exemplo.com' }] }, at: new Date().toISOString() };
        T.newsOv = { itens: { [I.ele]: nov }, grupos: {} };
        F('POST', '^api/news/visto$', {});
        F('GET', '^api/recursos\\\\?item=', async () => { await dorme(250); return { recursos: [{ nome: 'Velho' }] }; });
        F('GET', '^api/news\\\\?item=', async () => { await dorme(250); return { news: nov.news }; });
        F('POST', '^api/recursos$', { __erro: 'Sem recursos' });
        await ficha('ele'); res.push(fs('item-news').includes('Versão Exemplo'));
        // 1.217.6: conta como lida quando aparece na tela
        [...document.querySelectorAll('[data-slot="item-news"]')].pop().scrollIntoView({ block: 'center' }); await dorme(300); res.push(Fviu('POST api/news/visto'));
        T.searchItemRec(it('ele')); await dorme(50); res.push(fs('item-rec'));
        F('POST', '^api/news$', { __erro: 'Sem novidades' }); T.searchItemNews(it('ele')); await dorme(400); res.push(fs('item-rec'), fs('item-news'));
        T.IREC.id = null; T.INEWS.id = null; F('GET', '^api/recursos\\\\?item=', { __erro: 'x' }); F('GET', '^api/news\\\\?item=', { __erro: 'x' });
        T.newsOv = null; T.loadItemRec(it('ele')); T.loadItemNews(it('ele')); await dorme(80); res.push(fs('item-rec').includes('Ver recursos'), fs('item-news').includes('Buscar novidades'));
        T.IREC.id = null; F('GET', '^api/recursos\\\\?item=', { recursos: [{ nome: 'Só' }], site: 'Site Exemplo' }); T.loadItemRec(it('ele')); await dorme(80);
        res.push(fs('item-rec').includes('Só'), fs('item-rec').includes('Fonte'));
        T.S.settings.ai = false; T.searchItemRec(it('ele')); res.push(ultimo().slice(0, 12)); T.searchItemNews(it('ele')); res.push(ultimo().slice(0, 12)); T.S.settings.ai = true;
        let n = 0; F('POST', '^api/recursos$', async () => { n++; if (n === 1) await dorme(200); return { id: 'r' + n }; });
        F('DELETE', '^api/recursos/', { __erro: 'x' });
        Fseq('GET', '^api/recursos/r2$', [{ stage: 'busy' }, { stage: 'done', rec: { recursos: [{ nome: 'Wi-Fi', detalhe: '5 GHz' }, { nome: 'Bluetooth' }], fonte: 'https://exemplo.com/r' } }]);
        T.searchItemRec(it('ele')); await dorme(20); T.searchItemRec(it('ele')); await dorme(1700);
        res.push(fs('item-rec').includes('Wi-Fi5 GHz'), fs('item-rec').includes('Fonteexemplo.com'));
        F('POST', '^api/recursos$', { id: 'r9' }); F('GET', '^api/recursos/r9$', { __erro: 'Caiu' }); T.searchItemRec(it('ele')); await dorme(100); res.push(fs('item-rec'));
        F('GET', '^api/recursos/r9$', { stage: 'error', msg: 'A IA não achou' }); T.searchItemRec(it('ele')); await dorme(100); res.push(fs('item-rec'));
        let m = 0; F('POST', '^api/news$', async () => { m++; if (m === 1) await dorme(200); return { id: 'n' + m }; });
        F('DELETE', '^api/news/n', { __erro: 'x' });
        T.newsOv = { itens: {} };
        Fseq('GET', '^api/news/n2$', [{ stage: 'busy' }, { stage: 'done', example: true, news: { novidades: [{ tipo: 'sucessor', titulo: 'Modelo Exemplo', fonte: 'https://exemplo.com/m' }] } }]);
        T.searchItemNews(it('ele')); await dorme(20); T.searchItemNews(it('ele')); await dorme(1700);
        res.push(fs('item-news').includes('Modelo Exemplo'), !!T.newsOv.itens[I.ele]);
        F('POST', '^api/news$', { id: 'n9' }); F('GET', '^api/news/n9$', { __erro: 'Caiu' }); T.searchItemNews(it('ele')); await dorme(100); res.push(fs('item-news'));
        F('GET', '^api/news/n9$', { stage: 'error', msg: 'A IA não achou' }); T.searchItemNews(it('ele')); await dorme(100); res.push(fs('item-news'));
        return res"""),
         [True, True, "RecursosSem recursosBuscar de novo", "RecursosSem recursosBuscar de novo", "NovidadesSem novidadesBuscar de novo",
          True, True, True, False, "A IA está de", "A IA está de", True, True, "RecursosCaiuBuscar de novo",
          "RecursosA IA não achouBuscar de novo", True, True, "NovidadesCaiuBuscar de novo", "NovidadesA IA não achouBuscar de novo"],
         "a ficha de um eletrônico: os Recursos e as Novidades de cada jeito")
    r.eq(await js("""const res = [];
        Flimpa(); F('POST', '^api/news/visto$', {});
        const r0 = { news: { novidades: [{ titulo: 'Para apagar', fonte: 'https://exemplo.com' }] }, at: '' };
        T.INEWS.id = I.ele; T.INEWS.st = { r: r0 }; T.paintItemNews();
        let p = T.dismissNews(it('ele')); await resp('0'); res.push(await p);
        F('DELETE', '^api/news\\\\?item=', { __erro: 'Não apagou' }); p = T.dismissNews(it('ele')); await resp('1'); res.push(await p, ultimo());
        T.newsOv = { itens: {} }; F('DELETE', '^api/news\\\\?item=', { news: { novidades: [], apagadas: 1 } }); F('GET', '^api/news$', { __erro: 'x' });
        p = T.dismissNews(it('ele')); await resp('1'); res.push(!!(await p), fs('item-news').includes('Nada novo além'), ultimo());
        F('DELETE', '^api/news\\\\?item=', {}); F('GET', '^api/news$', { itens: {} }); T.INEWS.id = 'outro';
        p = T.dismissNews(it('ele')); await resp('1'); await p; res.push(T.newsOv.itens && true);
        T.INEWS.id = I.ele; p = T.dismissNews(it('ele')); await resp('1'); await p; res.push(T.INEWS.st);
        return res"""),
         [None, None, "Não apagou", True, True, "Novidades apagadas.", True, None],
         "o Apagar das novidades da ficha: Cancelar, o erro, a lista que não volta e as outras")

    # -- a janela das Novidades de um item
    r.eq(await js("""const res = [], n = () => ts('news') || '';
        Flimpa(); F('POST', '^api/news/visto$', {}); F('DELETE', '^api/news/', { __erro: 'x' });
        T.S.settings.ai = false; T.openNews(it('ele')); res.push(ultimo().slice(0, 12)); T.S.settings.ai = true;
        T.newsOv = null; F('GET', '^api/news$', { itens: { [I.ele]: { news: { novidades: [{ titulo: 'Guardada', fonte: 'https://exemplo.com' }] }, at: '' } } });
        T.openNews(it('ele')); await dorme(150); res.push(n().includes('Guardada'), !topo().querySelector('[data-apagar]').hidden); await clica('[data-x]', 150);
        let k = 0; F('POST', '^api/news$', async () => { k++; if (k === 1) await dorme(200); return { id: 'j' + k }; });
        T.newsOv = null; F('GET', '^api/news$', { itens: {} });
        Fseq('GET', '^api/news/j2$', [{ stage: 'busy' }, { stage: 'done', news: { novidades: [] } }]);
        T.openNews(it('ele')); await dorme(60); await clica('[data-again]', 1700); res.push(n().includes('Nada novo nos últimos 12 meses'), topo().querySelector('[data-apagar]').hidden);
        F('POST', '^api/news$', { __erro: 'Sem busca' }); await clica('[data-again]', 100); res.push(n());
        F('POST', '^api/news$', { id: 'j8' }); F('GET', '^api/news/j8$', { __erro: 'Caiu' }); await clica('[data-again]', 100); res.push(n());
        F('GET', '^api/news/j8$', { stage: 'error', msg: 'A IA não achou' }); await clica('[data-again]', 100); res.push(n());
        T.newsOv = { itens: {} }; F('GET', '^api/news/j8$', { stage: 'done', news: { novidades: [{ titulo: 'Nova Exemplo', fonte: 'https://exemplo.com' }] } });
        await clica('[data-again]', 150); res.push(n().includes('Nova Exemplo'), !!T.newsOv.itens[I.ele]);
        F('DELETE', '^api/news\\\\?item=', { news: { novidades: [] }, at: '' }); await clica('[data-apagar]'); await resp('1'); await dorme(100); res.push(n().slice(0, 12));
        await clica('[data-apagar]'); await resp('0');
        F('GET', '^api/news/j8$', async () => { await dorme(300); return { stage: 'busy' }; }); await clica('[data-again]', 50); await clica('[data-x]', 400); res.push(Fviu('DELETE api/news/j8'));
        T.newsOv = null; F('GET', '^api/news$', { __erro: 'x' }); F('POST', '^api/news$', { __erro: 'Sem rede' });
        T.openNews(it('ele')); await dorme(150); res.push(n()); await clica('[data-x]', 100);
        F('GET', '^api/news$', async () => { await dorme(200); return { itens: {} }; }); T.openNews(it('ele')); await dorme(30); await clica('[data-x]', 300);
        F('GET', '^api/news$', async () => { await dorme(200); throw new Error('x'); }); T.openNews(it('ele')); await dorme(30); await clica('[data-x]', 300);
        T.newsOv = { itens: { [I.ele]: { news: { novidades: [] }, at: '' } } }; T.openNews(it('ele')); await dorme(80); await clica('[data-item]', 300); res.push(location.hash.startsWith('#/i/'));
        await fecha(); return res"""),
         ["A IA está de", True, True, True, True, "Sem busca", "Caiu", "A IA não achou", True, True,
          "Nada novo no", True, "Sem rede", True],
         "a janela das Novidades: guardada, a busca velha, os erros, o Apagar, o fechar no meio e o Ver item")

    # -- as Novidades de um app do celular
    r.eq(await js("""const res = [], n = () => ts('news') || '';
        Flimpa(); F('POST', '^api/news/visto$', {}); F('DELETE', '^api/news/[a-z]', { __erro: 'x' });
        const s = T.S.settings.news_apps; T.S.settings.news_apps = false; res.push(T.openAppNews({ nome: 'X' }) === undefined && !topo()); T.S.settings.news_apps = s;
        const a = { pacote: 'com.exemplo.app', nome: 'App Exemplo', res: { news: { novidades: [{ titulo: 'Versão 2', fonte: 'https://exemplo.com' }] }, at: '' } };
        T.newsOv = null; T.openAppNews(a); await dorme(80); res.push(n().includes('Versão 2'), !topo().querySelector('[data-apagar]').hidden);
        await clica('[data-apagar]'); await resp('0');
        F('DELETE', '^api/news\\\\?pacote=', { __erro: 'Não apagou' }); await clica('[data-apagar]'); await resp('1'); await dorme(80); res.push(ultimo());
        F('DELETE', '^api/news\\\\?pacote=', { news: { novidades: [] }, at: '' }); await clica('[data-apagar]'); await resp('1'); await dorme(80); res.push(ultimo(), n().slice(0, 12));
        F('PUT', '^api/news/app$', { __erro: 'Não mudou' }); await clica('[data-fora]', 100); res.push(ultimo());
        T.newsOv = { apps: { lista: [{ ...a }] } };
        let k = 0; F('POST', '^api/news/app$', async () => { k++; if (k === 1) await dorme(200); return { id: 'a' + k }; });
        Fseq('GET', '^api/news/a2$', [{ stage: 'busy' }, { stage: 'done', example: true, news: { novidades: [{ titulo: 'Versão 3', fonte: 'https://exemplo.com' }] } }]);
        await clica('[data-again]', 30); await clica('[data-again]', 1700); res.push(n().includes('Versão 3'), T.newsOv.apps.lista[0].res.news.novidades[0].titulo);
        F('POST', '^api/news/app$', { __erro: 'Sem busca' }); await clica('[data-again]', 100); res.push(n());
        F('POST', '^api/news/app$', { id: 'a8' }); F('GET', '^api/news/a8$', { __erro: 'Caiu' }); await clica('[data-again]', 100); res.push(n());
        F('GET', '^api/news/a8$', { stage: 'error', msg: 'A IA não achou' }); await clica('[data-again]', 100); res.push(n());
        F('GET', '^api/news/a8$', async () => { await dorme(300); return { stage: 'busy' }; }); await clica('[data-again]', 50); await clica('[data-x]', 400); res.push(Fviu('DELETE api/news/a8'));
        T.newsOv = { apps: { lista: [{ pacote: 'com.exemplo.fora', nome: 'Fora Exemplo', conferir: false }] } };
        T.openAppNews({ pacote: 'com.exemplo.fora', nome: 'Fora Exemplo', conferir: false }); await dorme(80); res.push(n(), topo().querySelector('[data-dentro]').hidden);
        F('PUT', '^api/news/app$', (b) => ({ apps: { lista: [{ pacote: 'com.exemplo.fora', nome: 'Fora Exemplo', conferir: b.acompanhar }] } }));
        F('POST', '^api/news/app$', { id: 'a9' }); F('GET', '^api/news/a9$', { stage: 'error', msg: 'Nada' });
        await clica('[data-dentro]', 200); res.push(n());
        await clica('[data-fora]', 200); res.push(!!topo() && topo().querySelector('.news-of') ? 'aberta' : 'fechada', ultimo());
        F('POST', '^api/news/app$', { id: 'a7' }); F('GET', '^api/news/a7$', { stage: 'error', msg: 'Nada' });
        T.openAppNews({ pacote: 'com.exemplo.nao', nome: 'Novo Exemplo' }); await dorme(150); res.push(n()); await clica('[data-x]', 100);
        return res"""),
         [True, True, True, "Não apagou", "Novidades apagadas.", "Nada novo no", "Não mudou", True, "Versão 3", "Sem busca", "Caiu",
          "A IA não achou", True, "Deixado de fora das novidades.", False, "Nada", "fechada", "Fora Exemplo: deixado de fora", "Nada"],
         "as Novidades de um app: desligadas, o Apagar, o Deixar de fora, o Acompanhar, a busca velha e os erros")

    # -- a ficha de um bem com a Tabela FIPE: o valor, sem o ano, o erro, a mesma, o Usar este valor e o Desfazer
    r.eq(await js("""const res = [];
        const zera = () => { for (const k of Object.keys(T.IFIPE)) delete T.IFIPE[k]; }; Flimpa(); zera();
        F('GET', '^api/fipe\\\\?item=', { valor: 51000, mes: 'novembro de 2026' });
        await ficha('carro'); res.push(fs('fipe'));
        zera(); F('GET', '^api/fipe\\\\?item=', { valor: 50000 }); T.loadItemFipe(it('carro')); await dorme(80); res.push(fs('fipe'));
        zera(); F('GET', '^api/fipe\\\\?item=', {}); T.loadItemFipe(it('carro')); await dorme(80); res.push(fs('fipe'));
        zera(); F('GET', '^api/fipe\\\\?item=', () => { throw new Error(''); }); T.loadItemFipe(it('carro')); await dorme(80); res.push(fs('fipe'));
        zera(); F('GET', '^api/fipe\\\\?item=', { __erro: 'Fora do ar' }); T.loadItemFipe(it('carro')); await dorme(80); res.push(fs('fipe'));
        T.loadItemFipe(it('carro')); res.push(fs('fipe'));
        T.loadItemFipe({ ...it('carro'), id: 'outro-bem', fipeYear: undefined }); await dorme(80); res.push(T.IFIPE['outro-bem'].erro);
        await T.usarFipe({ id: 'nao-ha' });
        T.IFIPE[I.carro] = { valor: 51000, mes: 'nov.', de: 'x' }; F('PUT', '^api/items/', { __erro: 'Não gravou' }); await T.usarFipe(it('carro')); await dorme(80); res.push(ultimo());
        Flimpa(); await T.usarFipe(it('carro')); await dorme(300); res.push(ultimo().replace(/\s/g, ' '), it('carro').value);
        F('PUT', '^api/items/', { __erro: 'Não voltou' }); await acao(200); res.push(ultimo());
        await fecha(); zera(); F('GET', '^api/fipe\\\\?item=', { valor: 1 }); T.loadItemFipe(it('carro')); await dorme(80); res.push(Object.keys(T.IFIPE).length);
        return res"""),
         ["R$ 51.000 · novembro de 2026Usar este valor", "R$ 50.000 ·", "005340-6 · sem o ano 2014 na tabela",
          "005340-6 · 2014 · sem resposta agora", "005340-6 · 2014 · Fora do ar", "005340-6 · 2014 · Fora do ar", "Fora do ar",
          "Não gravou", "Valor: R$ 51.000", 51000, "Não voltou", 1],
         "a Tabela FIPE da ficha: o valor, o mesmo, sem o ano, os erros, o Usar este valor e o Desfazer")

    # -- a ficha de um consumível: o Parecer e as Compras no EconomIA; e as Tarefas no ResolvIA
    r.eq(await js("""const res = [];
        Flimpa(); T.IPAR.id = null; T.S.economia = true; T.S.resolvia = true; T.COMPRAS.id = null; T.TAREFAS.id = null;
        F('GET', '^api/parecer\\\\?item=', async () => { await dorme(250); return { resumo: 'Velho' }; });
        F('POST', '^api/parecer$', { __erro: 'Sem parecer' });
        F('GET', '^api/economia/compras', { __erro: 'EconomIA fora do ar' });
        F('GET', '^api/resolvia/tarefas', {});
        await ficha('cons'); T.avaliarItem(it('cons')); await dorme(400); res.push(fs('item-par'), fs('compras-lista'), fs('tarefas-lista'));
        T.IPAR.id = null; F('GET', '^api/parecer\\\\?item=', { __erro: 'x' }); T.loadItemPar(it('cons')); await dorme(80); res.push(fs('item-par').includes('Avaliar com IA'));
        T.S.settings.ai = false; T.avaliarItem(it('cons')); res.push(ultimo().slice(0, 12)); T.S.settings.ai = true;
        let n = 0; F('POST', '^api/parecer$', async () => { n++; if (n === 1) await dorme(200); return { id: 'p' + n }; });
        F('DELETE', '^api/parecer/', { __erro: 'x' });
        Fseq('GET', '^api/parecer/p2$', [{ stage: 'busy' }, { stage: 'done', parecer: { nota: 3.5, resumo: 'Bom Exemplo' } }]);
        T.avaliarItem(it('cons')); await dorme(20); T.avaliarItem(it('cons')); await dorme(1700);
        res.push(fs('item-par').includes('Bom Exemplo'), T.sheet.dlg.querySelectorAll('.par-nota .on').length, T.sheet.dlg.querySelectorAll('.par-nota .meia').length);
        F('POST', '^api/parecer$', { id: 'p9' }); F('GET', '^api/parecer/p9$', { __erro: 'Caiu' }); T.avaliarItem(it('cons')); await dorme(100); res.push(fs('item-par'));
        F('GET', '^api/parecer/p9$', { stage: 'error', msg: 'A IA não achou' }); T.avaliarItem(it('cons')); await dorme(100); res.push(fs('item-par'));
        T.IPAR.st = { busy: false }; T.paintItemPar(); res.push(fs('item-par').includes('Buscar de novo'));
        return res"""),
         ["Parecer da IASem parecerBuscar de novo", "EconomIA fora do arTentar de novo", None, True, "A IA está de", True, 3, 1,
          "Parecer da IACaiuBuscar de novo", "Parecer da IAA IA não achouBuscar de novo", True],
         "o Parecer da ficha de um consumível de cada jeito")
    r.eq(await js("""const res = [], c = it('cons'), d = (n) => { const x = new Date(); x.setDate(x.getDate() + n); return `${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, '0')}-${String(x.getDate()).padStart(2, '0')}`; };
        const H = () => { const e = document.createElement('div'); e.innerHTML = T.comprasHtml(c); return e.textContent.replace(/\\s+/g, ' ').trim(); };
        T.COMPRAS.id = c.id;
        T.COMPRAS.st = { c: { na_lista: true, item: 'Detergente Exemplo Grande', vezes: 2, ultima: '2026-11-01', reposicao: { texto: 'A cada 30 dias', na_hora: true } } }; res.push(H());
        T.COMPRAS.st = { c: { na_lista: false, item: 'detergente exemplo', vezes: 0, ultima: 'xx', reposicao: { texto: 'A cada 30 dias', proxima: '2026-12-10' } } }; res.push(H());
        T.COMPRAS.st = { c: { na_lista: false, item: 'Outro Exemplo', vezes: 1, ultima: '2026-11-01', reposicao: { texto: 'A cada 30 dias' } } }; res.push(H());
        T.COMPRAS.st = { c: { na_lista: true, vezes: 0, listas: ['Mercado', 'Feira'] }, escolher: true, nas: new Set(['Mercado']) }; res.push(H());
        res.push(T.diaBr(''), T.diaBr('2026-11-01'));
        const bt = (acao, lista, id = c.id) => { const b = document.createElement('button'); b.dataset.id = id; b.dataset.acao = acao; if (lista) b.dataset.lista = lista; return b; };
        await T.compraFazer(bt('lista', '', 'nao-ha'));
        // 1.203.0: o Pôr na lista já põe na lista padrão do EconomIA e abre o Em qual lista com ela marcada
        T.COMPRAS.st = { c: { na_lista: false, listas: ['Mercado', 'Feira'], lista_padrao: 'Mercado' } }; let pos = null;
        F('POST', '^api/economia/compras', (b) => { pos = b.lista; return { compras: { na_lista: true, listas: ['Mercado', 'Feira'], lista_padrao: 'Mercado' } }; });
        await T.compraFazer(bt('lista')); res.push(T.COMPRAS.st.escolher && pos === 'Mercado' && [...T.COMPRAS.st.nas].join() === 'Mercado');
        const b0 = bt('lista'); b0.disabled = true; await T.compraFazer(b0);
        Flimpa(); F('POST', '^api/economia/compras', { __erro: 'Sem chave' }); const b1 = bt('lista', 'Feira'); await T.compraFazer(b1); res.push(ultimo(), b1.disabled);
        F('POST', '^api/economia/compras', { compras: { na_lista: true, texto: '' } }); await T.compraFazer(bt('lista', 'Feira')); res.push(ultimo());
        T.COMPRAS.st = null; await T.compraFazer(bt('repor')); res.push(ultimo());
        F('POST', '^api/economia/compras', { compras: { na_lista: true, texto: 'Texto Exemplo' } }); await T.compraFazer(bt('lista')); res.push(ultimo());
        T.COMPRAS.id = null; F('GET', '^api/economia/compras', { compras: { na_lista: true } }); T.loadCompras(c); await dorme(80); res.push(fs('compras-lista').slice(0, 30));
        T.loadCompras(c); res.push(fs('compras-lista').slice(0, 30));
        T.COMPRAS.nome = 'Outro'; F('GET', '^api/economia/compras', async () => { await dorme(100); return { compras: {} }; }); T.loadCompras(c); T.COMPRAS.id = 'outro'; await dorme(200);
        F('GET', '^api/economia/compras', async () => { await dorme(100); throw new Error('x'); }); T.loadCompras(c); T.COMPRAS.id = 'outro'; await dorme(200);
        res.push(T.prazoCurto(''), T.prazoCurto(d(0)), T.prazoCurto(d(1)), T.prazoCurto(d(-3)).startsWith('atrasada desde'), T.prazoCurto(d(5)).startsWith('até'));
        await ficha('casa'); const t = it('casa'); T.TAREFAS.id = t.id; T.TAREFAS.st = { lista: [{ tarefa: 'Trocar Exemplo', nome_lista: 'Casa', prazo: d(0), iguais: 2 }, { tarefa: 'Sem prazo', nome_lista: 'Casa' }] };
        let e = document.createElement('div'); e.innerHTML = T.tarefasHtml(t); res.push(e.textContent.replace(/\\s+/g, ' ').trim());
        T.TAREFAS.st = { erro: new Error('ResolvIA fora do ar') }; e.innerHTML = T.tarefasHtml(t); res.push(e.textContent);
        T.loadTarefas(t); res.push(fs('tarefas-lista'));
        F('GET', '^api/resolvia/tarefas', async () => { await dorme(100); return { tarefas: [] }; }); T.loadTarefas(t, true); T.TAREFAS.id = 'outro'; await dorme(200);
        F('GET', '^api/resolvia/tarefas', async () => { await dorme(100); throw new Error('x'); }); T.loadTarefas(t, true); T.TAREFAS.id = 'outro'; await dorme(200);
        F('GET', '^api/resolvia/tarefas', { __erro: 'Sem lista' }); T.loadTarefas(t, true); await dorme(80); res.push(fs('tarefas-lista'));
        await fecha(); T.paintTarefas(t); T.paintCompras(c); T.paintItemPar(); T.paintItemRec(); T.paintItemNews();
        T.S.economia = false; T.S.resolvia = false; Flimpa();
        return res"""),
         ["Lista de comprasEstá na lista · Detergente Exemplo GrandeÚltima compra01/11/2026 · 2 comprasReposiçãoA cada 30 dias · na hora de repor Tirar da lista Tirar reposição",
          "Lista de comprasFora da listaÚltima compraReposiçãoA cada 30 dias · volta em 10/12/2026 Pôr na lista Tirar reposição",
          "Lista de comprasFora da lista · Outro ExemploÚltima compra01/11/2026ReposiçãoA cada 30 dias Pôr na lista Tirar reposição",
          "Lista de comprasEstá na listaÚltima compraNenhumaReposiçãoNão Tirar da lista Repor a cada 1 mês Em qual lista? MercadoFeira",
          "", "01/11/2026", True, "Sem chave", False, "Na lista de compras do EconomIA.", "Na Reposição do EconomIA.", "Texto Exemplo",
          "Lista de comprasEstá na listaÚ", "Lista de comprasEstá na listaÚ", "", "hoje", "amanhã", True, True,
          "Trocar ExemploCasa · hoje · 2 iguais na listaSem prazoCasa", "ResolvIA fora do arTentar de novo", "ResolvIA fora do arTentar de novo", "Sem listaTentar de novo"],
         "as Compras no EconomIA e as Tarefas no ResolvIA de cada jeito")


main("e2e_cob_ficha", body)
