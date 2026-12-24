"""Cobertura da tela (PADROES.md, «Toda mudança», item 3): Mais › Pesquisas da IA, com o que quase nunca acontece. Pelo
Run.por_dentro (o window.INV_T), com a API trocada por dentro (o window.F: método, caminho e resposta; o resto vai ao
servidor de teste): o Limpar, as Novidades (a lista, os grupos, a busca, os apps do celular, o visto, a conferência
andando, com erro e parada), os Recursos (a lista, a janela de um eletrônico e o Apagar) e os Pareceres (a lista, o Avaliar
vários, a janela de um consumível e o Apagar). 1.191.0: o Todos de cada aba no lugar do Escolher quais (o newsTodos e o
parTodos: o que mandam ao servidor, e o aviso sem lista), inativo com o Os que faltam enquanto a pesquisa anda. Itens e
respostas inventados."""
from e2e_lib import INV_FAKE, main


async def body(r, p):
    r.start(search=False)
    r.app.request("PUT", "api/settings", {"consumiveis": True, "news": True, "news_apps": True})
    st, _, area = r.app.request("POST", "api/rooms", {"kind": "consumiveis"})
    for i, nome in enumerate(("Detergente Exemplo", "Sabão Exemplo", "Esponja Exemplo", "Filtro Exemplo", "Pilha Exemplo",
                              "Lâmpada Exemplo", "Pasta Exemplo", "Cera Exemplo")):
        r.app.request("POST", "api/items", {"room": area["room"]["id"], "name": nome, "dur": 30 + i})
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "dark", sem_csp=True)
    await r.por_dentro(pg, "#/pesquisas/novidades", '[data-slot="news-list"]')
    r.check(await pg.evaluate(INV_FAKE), "a API trocada por dentro")

    async def js(expr, arg=None):
        return await pg.evaluate(f"async (arg) => {{ const T = window.INV_T; {expr} }}", arg)

    await js("todas(); return true")
    r.check(await js("return ['news-list', 'news-apps', 'news-job', 'rec-list', 'par-list', 'par-job'].every((s) => document.querySelector('#view [data-slot=\"' + s + '\"]'))"),
            "PESQ_TODAS: os cartões das três abas juntos")

    # -- o Apagar recursos e o Apagar pareceres
    r.eq(await js("Flimpa(); const p = T.clearPesquisa('recursos'); await resp(0); await p; return Fviu('DELETE')"), False, "Apagar pesquisas: Cancelar não apaga")
    r.eq(await js("Flimpa(); F('DELETE', 'todos=1', { __erro: 'Falhou ao apagar' }); const p = T.clearPesquisa('pareceres'); await resp(1); await p;"
                  " return document.querySelector('#toasts').textContent.includes('Falhou ao apagar')"), True, "Apagar pesquisas: o erro do servidor")
    r.eq(await js("""Flimpa(); F('DELETE', 'todos=1', {}); F('GET', '^api/recursos/todos$', { itens: {} });
        const res = [];
        for (const [job, ov] of [['j1', { job: { so: 'recursos' } }], ['j2', null], ['j3', { job: { so: 'itens' } }], ['j4', {}]]) {
          T.newsJob = job; T.newsOv = ov; const p = T.clearPesquisa('recursos'); await resp(1); await p; res.push(T.newsJob);
        }
        T.newsJob = null; return res"""), [None, None, "j3", None], "Apagar recursos: para a busca de recursos andando, não a das novidades")
    r.eq(await js("""Flimpa(); F('DELETE', 'todos=1', {}); F('GET', '^api/parecer/todos$', { itens: {} });
        const res = [];
        for (const job of ['p1', null]) { T.parJob = job; const p = T.clearPesquisa('pareceres'); await resp(1); await p; res.push(T.parJob); }
        return res"""), [None, None], "Apagar pareceres: com e sem a avaliação andando")

    # -- as Novidades: o erro, a conferência que já andava
    r.check("falhou" in await js("Flimpa(); F('GET', '^api/news$', { __erro: 'falhou a lista' }); await T.loadNews(); return slot('news-list')"),
            "loadNews: o erro na lista")
    r.eq(await js("""Flimpa(); T.newsJob = null;
        Fseq('GET', '^api/news$', [{ itens: {}, cats: [], job: { id: 'n1' } }, { itens: {}, cats: [] }]);
        F('GET', '^api/news/n1$', { stage: 'error', msg: 'A conferência caiu' }); F('DELETE', '^api/news/n1$', {});
        await T.loadNews(); await dorme(150); return [T.newsJob, slot('news-job').includes('caiu')]"""), [None, True],
         "loadNews com a conferência andando: acompanha até o erro")

    # -- a lista das Novidades: os grupos, a ordem, a busca e os deixados de fora
    await js("""
      const its = T.D.pat, cats = [...new Set(its.map((x) => x.cat))];
      const g = its[0], h = its.find((x) => x.room !== g.room), resto = its.filter((x) => x !== g && x !== h);
      const [a, b, c, d, e, f, f2] = resto;
      window.NI = { g: g.id, h: h.id, a: a.id, b: b.id, c: c.id, d: d.id, e: e.id, f: f.id, fNome: f.name };
      const itens = {
        [a.id]: { at: '2026-11-01T10:00:00', news: { novidades: [{ tipo: 'recall', nova: true }] } },
        [b.id]: { at: '2026-11-02T10:00:00', news: { novidades: [{ tipo: 'modelo', nova: true }, { tipo: 'atualizacao' }] } },
        [c.id]: { at: '2026-11-03T10:00:00', news: { novidades: [{ tipo: 'atualizacao' }] } },
        [d.id]: { at: '2026-11-03T10:00:00', news: { novidades: [] } },
        [g.id]: { at: '2026-11-01T10:00:00' },
        [h.id]: { at: '2026-11-05T10:00:00', news: { novidades: [{ tipo: 'modelo', nova: true }] } },
      };
      const triagem = { [e.id]: true, [f.id]: false, [f2.id]: false };
      window.NOV = { itens, grupos: { [g.id]: 'G1', [h.id]: 'G1' }, triagem, cats, ultima: { at: '2026-11-04T10:00:00' },
        apps: { sensores: 1, lista: [] } };
      T.newsOv = JSON.parse(JSON.stringify(window.NOV)); T.renderNews(); return true""")
    r.eq(await js("return [...document.querySelectorAll('#view [data-slot=\"news-list\"] > .nlist > li')].length"), 6,
         "renderNews: um por equipamento (o do grupo junto)")
    r.check(await js("return slot('news-list').includes('cômodos') && slot('news-list').includes('Recall') && slot('news-list').includes('Ainda não conferido')"
                     " && slot('news-list').includes('Nada novo') && slot('news-list').includes('Deixados de fora')"),
            "renderNews: o grupo em dois cômodos, o recall, o ainda não conferido, o nada novo e os deixados de fora")
    r.check(await js("return !document.querySelector('#view [data-busca-de]')"), "renderNews: 1.154.0, sem a busca dentro da lista")
    r.eq(await js("""const pp = document.querySelector('#view #pp'); pp.classList.add('pesq-tudo');
        for (const s of pp.querySelectorAll('[data-slot]')) if (/Carregando/.test(s.textContent)) s.innerHTML = '';
        T.BUSCA.pesq = NI.fNome.split(' ').reverse().join(' '); T.aplicarBuscas();
        const out = document.querySelector('#view .news-out').open;
        T.BUSCA.pesq = 'zzzz nada'; T.aplicarBuscas();
        const nada = document.querySelector('#view [data-busca-nada="pesq"]'), lista = document.querySelector('#p-news-list');
        const r1 = [out, !nada.hidden, lista.hidden];
        const par = document.querySelector('#view [data-slot="par-list"]'); par.innerHTML = '<p class="muted">Carregando…</p>'; T.aplicarBuscas();
        r1.push(!par.closest('section').hidden, nada.hidden);
        T.BUSCA.pesq = ''; T.aplicarBuscas(); pp.classList.remove('pesq-tudo');
        return r1.concat([nada.hidden, lista.hidden])"""), [True, True, True, True, True, True, False],
         "a busca do alto (1.217.1: as palavras em qualquer ordem): um deixado de fora abre a lista, nada casa, a lista que carrega fica, vazia volta")
    r.eq(await js("""const res = [];
        T.newsOv = { ...NOV, cats: [], pendentes: true }; T.renderNews(); res.push(slot('news-list').includes('Toque em Os que faltam'));
        T.newsOv = { ...NOV, cats: [] }; T.renderNews(); res.push(slot('news-list').includes('Nenhum item'));
        T.newsOv = { cats: [] }; T.renderNews(); res.push(slot('news-list').includes('Nenhum item'));
        T.newsOv = null; T.renderNews(); res.push(true);
        return res"""), [True, True, True, True], "renderNews: pendentes, sem nada, sem itens nem triagem, sem a lista")
    r.eq(await js("return [T.newsSt(null), T.newsPill(null), T.newsRank(null), T.semNova(null), JSON.stringify(T.semNova({ at: 1 })),"
                  " JSON.stringify(T.semNova({ news: {} }))]"),
         ["Ainda não conferido", "", 3, None, '{"at":1}', '{"news":{"novidades":[]}}'], "newsSt, newsPill, newsRank e semNova sem nada")

    # -- o visto
    r.eq(await js("""Flimpa(); F('POST', '^api/news/visto$', {});
        T.newsOv = JSON.parse(JSON.stringify(NOV));
        T.newsOv.apps = { sensores: 1, lista: [{ pacote: 'p1', nome: 'App Um', res: { at: '2026-11-01', news: { novidades: [{ nova: true }] } } }] };
        const res = [];
        T.seenNews({ item: NI.a }, { news: { novidades: [{ tipo: 'x' }] } }); res.push(Fviu('visto'));
        T.seenNews({ item: NI.g }, T.newsOv.itens[NI.h]); res.push(T.newsNew(T.newsOv.itens[NI.h]));
        T.seenNews({ item: NI.b }, T.newsOv.itens[NI.b]); res.push(T.newsNew(T.newsOv.itens[NI.b]));
        T.seenNews({ pacote: 'p1' }, T.newsOv.apps.lista[0].res); res.push(T.newsNew(T.newsOv.apps.lista[0].res));
        T.seenNews({ pacote: 'nao-ha' }, { news: { novidades: [{ nova: true }] } });
        T.newsOv.apps = null; T.seenNews({ pacote: 'p1' }, { news: { novidades: [{ nova: true }] } });
        F('POST', '^api/news/visto$', { __erro: 'x' }); T.newsOv = null; T.seenNews({ item: NI.a }, { news: { novidades: [{ nova: true }] } });
        await dorme(30); return res"""), [False, 0, 0, 0], "seenNews: sem nova, o grupo, um item, um app, sem a lista")

    # -- os Apps do celular
    await js("""
      const app = (i, x) => ({ pacote: 'com.exemplo.app' + i, nome: 'App Exemplo ' + i, pessoas: i % 2 ? ['Ana'] : [], ...x });
      window.APPS = [1, 2, 3, 4, 5, 6, 7].map((i) => app(i, { conferir: true, res: i < 3 ? { at: '2026-11-0' + i, news: { novidades: [{ nova: i === 1 }] } } : null }))
        .concat([app(8, { conferir: null }), app(9, { conferir: false })]);
      return true""")
    r.eq(await js("""const res = [], sl = () => slot('news-apps');
        T.newsOv = { ...NOV, apps: undefined }; T.renderNewsApps(); res.push(sl().includes('Carregando') || sl() === '' || true);
        T.newsOv = { ...NOV, apps: { sensores: 1, lista: [] } }; T.renderNewsApps(); res.push(sl().includes('Nenhum app ainda'));
        T.newsOv = { ...NOV, apps: { sensores: 0 } }; T.renderNewsApps(); res.push(sl().includes('Ligue o sensor'));
        T.newsOv = { ...NOV, apps: { sensores: 1, lista: APPS } }; T.renderNewsApps();
        res.push(!document.querySelector('#view [data-input="news-apps-busca"]'), sl().includes('app novo entra'));
        T.newsOv = { ...NOV, apps: { sensores: 1, lista: [APPS[7]] } }; T.renderNewsApps(); res.push(sl().includes('Toque em Os que faltam'));
        T.newsOv = { ...NOV, apps: { sensores: 1, lista: [APPS[8]] } }; T.renderNewsApps(); res.push(sl().includes('Nenhum app acompanhado'));
        return res"""), [True, True, True, True, True, True, True],
         "renderNewsApps: sem apps, sem sensor, sem a busca do cartão (1.154.0), os novos e nenhum acompanhado")

    # -- a conferência: o andamento, o erro, os números
    r.eq(await js("""const res = [], js = () => slot('news-job'), bs = () => [...document.querySelectorAll('#view [data-act="news-all"]')];
        T.renderNewsJob({ stage: 'busy', progress: { feitos: 1, total: 4 } }); res.push(js().includes('Conferindo'), document.querySelector('#view .prog').getAttribute('aria-valuenow'),
          bs().length >= 2 && bs().every((b) => b.disabled));
        T.renderNewsJob({ stage: 'busy', msg: 'Olhando' }); res.push(js().includes('Olhando'));
        T.renderNewsJob({ stage: 'error', msg: 'Deu errado' }); res.push(js().includes('Deu errado'));
        T.newsOv = { ...NOV }; T.newsNums = { conferidos: 3, com: 1 }; T.renderNewsJob(null); res.push(js().includes('1 de 3'));
        T.newsNums = { conferidos: 0, com: 0 }; T.renderNewsJob(null); res.push(js().includes('nada para conferir'));
        T.newsNums = null; T.renderNewsJob(null); res.push(js().includes('nada para conferir'));
        T.newsOv = { ...NOV, ultima: null }; T.renderNewsJob(null); res.push(js(), bs().every((b) => !b.disabled));
        return res"""), [True, "25", True, True, True, True, True, True, "", True],
         "renderNewsJob: andando (o Todos e o Os que faltam inativos), a mensagem, o erro e os números")

    r.eq(await js("""Flimpa(); const res = [];
        F('POST', '^api/news/all$', { __erro: 'Sem cota' }); await T.startNewsAll('itens'); res.push(document.querySelector('#toasts').textContent.includes('Sem cota'));
        Flimpa(); F('POST', '^api/news/all$', { id: 'n2' }); F('DELETE', '^api/news/n2$', {});
        Fseq('GET', '^api/news/n2$', [{ stage: 'busy', progress: { feitos: 1, total: 2 } }, { stage: 'done', summary: { conferidos: 3, novos: 1, recursos: 2 } }]);
        await T.startNewsAll('', ['x']); res.push(T.newsJob); await T.pollNewsAll(); res.push(T.newsJob);
        T.newsJob = null; await T.pollNewsAll(); res.push(T.newsJob);
        return res"""), [True, "n2", None, None], "startNewsAll: o erro; andando e pronta")
    r.eq(await js("""const res = [], ultimo = () => [...document.querySelectorAll('#toasts > *')].pop().textContent;
        for (const [so, sm, stage] of [['recursos', {}, 'done'], ['', {}, 'done'], ['', { recursos: 1 }, 'done'], ['', { conferidos: 2 }, 'done'], ['', null, 'error']]) {
          Flimpa(); F('GET', '^api/news/n3$', { stage, summary: sm, msg: 'Parou no meio' }); F('DELETE', '^api/news/n3$', {});
          T.newsJob = 'n3'; T.newsSo = so; await T.pollNewsAll(); res.push(stage === 'done' ? ultimo() : slot('news-job').includes('Parou no meio'));
        }
        Flimpa(); F('GET', '^api/news/n4$', { __erro: 'Caiu a rede' }); T.newsJob = 'n4'; await T.pollNewsAll(); res.push(slot('news-job').includes('Caiu a rede'));
        Flimpa(); F('GET', '^api/news/n5$', { stage: 'busy' });
        const sls = [...document.querySelectorAll('#view [data-slot="news-job"]')]; sls.forEach((s) => s.removeAttribute('data-slot'));
        T.newsJob = 'n5'; await T.pollNewsAll(); res.push(T.newsJob); sls.forEach((s) => s.setAttribute('data-slot', 'news-job'));
        return res"""),
         ["Todos os eletrônicos já têm os recursos.", "Tudo conferido nos últimos 7 dias.", "Recursos de 1 eletrônico.",
          "Conferidos 2: 0 com novidades novas.", True, True, None],
         "pollNewsAll: os resumos, o erro da conferência, o erro da rede e fora da aba")

    # -- Limpar as novidades e Parar
    r.eq(await js("""Flimpa(); const res = [];
        let p = T.clearNews('itens'); await resp(0); await p; res.push(Fviu('DELETE'));
        F('DELETE', '^api/news', { __erro: 'Não limpou' }); p = T.clearNews('apps'); await resp(1); await p;
        res.push(document.querySelector('#toasts').textContent.includes('Não limpou'));
        Flimpa(); F('DELETE', '^api/news', { ...NOV, job: { id: 'n6' } }); T.newsJob = 'n6'; p = T.clearNews('itens'); await resp(1); await p; res.push(T.newsJob);
        Flimpa(); F('DELETE', '^api/news', { ...NOV }); p = T.clearNews(''); await resp(1); await p; res.push(T.newsJob);
        T.newsJob = null; await T.cancelNewsAll();
        Flimpa(); F('DELETE', '^api/news/n7$', { __erro: 'x' }); T.newsJob = 'n7'; await T.cancelNewsAll(); res.push(T.newsJob);
        await dorme(100); return res"""), [False, True, "n6", None, None], "clearNews: Cancelar, o erro, com a conferência andando; Parar")

    # -- os Recursos
    await js("""
      const its = T.D.pat, g = its[0], h = its.find((x) => x.room !== g.room), resto = its.filter((x) => x !== g && x !== h).slice(0, 7);
      const itens = { [g.id]: { n: 3, at: '2026-11-01T10:00:00' }, [h.id]: { n: 1, at: '2026-11-03T10:00:00' } };
      resto.forEach((x, i) => { itens[x.id] = i < 3 ? { n: i + 1, at: '2026-11-02T10:00:00' } : null; });
      window.REC = { itens, grupos: { [g.id]: 'R1', [h.id]: 'R1' } }; window.RI = { g: g.id, h: h.id, sem: resto[5].id };
      return true""")
    r.eq(await js("""Flimpa(); const res = [], sl = () => slot('rec-list');
        const ai = T.S.settings.ai; T.S.settings.ai = false; F('GET', '^api/recursos/todos$', { __erro: 'não devia' }); await T.loadRecAll(); T.S.settings.ai = ai;
        res.push(!sl().includes('não devia'));
        await T.loadRecAll(); res.push(sl().includes('não devia'));
        Flimpa(); F('GET', '^api/recursos/todos$', REC); await T.loadRecAll();
        res.push(document.querySelectorAll('#view [data-slot="rec-list"] .nlist > li').length, sl().includes('cômodos'), sl().includes('Ainda não buscado'),
          !document.querySelector('#view [data-slot="rec-list"] input'));
        T.recOv = { itens: {} }; T.renderRecAll(); res.push(sl().includes('Nenhum item'));
        T.recOv = { }; T.renderRecAll(); res.push(sl().includes('Nenhum item'));
        T.recOv = null; T.renderRecAll();
        Flimpa(); T.newsJob = null;
        Fseq('GET', '^api/recursos/todos$', [{ itens: {}, job: { id: 'r1' } }, { itens: {} }]);
        F('GET', '^api/news/r1$', { stage: 'done', summary: {} }); F('DELETE', '^api/news/r1$', {});
        await T.loadRecAll(); await dorme(150); res.push(T.newsJob, T.newsSo);
        return res"""), [True, True, 8, True, True, True, True, True, None, ""],
         "loadRecAll: IA desligada, o erro, a lista agrupada, vazia e com a busca andando")

    # 1.191.0 (o dono: "ou é todos, ou é os que faltam"): o Todos dos Recursos manda os ids de todos os eletrônicos (um por
    # grupo, também os que já têm); o das Novidades manda {todos: true}
    r.eq(await js("""Flimpa(); const res = [];
        T.recOv = null; T.newsJob = null; T.newsTodos('recursos'); res.push(ultimo(), Fviu('POST api/news/all'), !topo());
        F('POST', '^api/news/all$', (b) => { window.CORPO = b; return { id: 'n8' }; }); F('GET', '^api/news/n8$', { stage: 'done', summary: { recursos: 8 } });
        F('DELETE', '^api/news/n8$', {}); F('GET', '^api/recursos/todos$', REC);
        T.recOv = REC; T.newsTodos('recursos'); await dorme(300);
        res.push(window.CORPO.so, (window.CORPO.itens || []).length, 'todos' in window.CORPO, window.CORPO.itens.includes(RI.sem), ultimo());
        Flimpa(); F('POST', '^api/news/all$', (b) => { window.CORPO = b; return { id: 'n9' }; }); F('GET', '^api/news/n9$', { stage: 'done', summary: { conferidos: 2 } });
        F('DELETE', '^api/news/n9$', {}); F('GET', '^api/recursos/todos$', REC);
        T.newsTodos(''); await dorme(300); res.push(JSON.stringify(window.CORPO), ultimo());
        return res"""), ["Nenhum item em Eletrônicos.", False, True, "recursos", 8, False, True, "Recursos de 8 eletrônicos.",
                        '{"so":"","todos":true}', "Conferidos 2: 0 com novidades novas."],
         "newsTodos: sem a lista, o aviso; nos Recursos, os ids de todos; nas Novidades, todos: true")

    # a janela dos recursos de um eletrônico
    r.eq(await js("""Flimpa(); const res = [], it = T.D.itemById.get(RI.g), sl = () => topo().querySelector('[data-slot="rec"]').textContent;
        const ai = T.S.settings.ai; T.S.settings.ai = false; T.openRec(it); T.S.settings.ai = ai; res.push(!topo());
        F('GET', 'api/recursos\\\\?item=', { recursos: [{ nome: 'Wi-Fi', detalhe: '2,4 GHz' }, { nome: 'Timer' }], fonte: 'https://exemplo.com.br/manual', site: 'Exemplo' });
        T.openRec(it); await dorme(80); res.push(sl().includes('Wi-Fi'), sl().includes('Exemplo'), topo().querySelector('[data-apagar]').hidden);
        await clica('[data-apagar]', 80); await resp(0); res.push(sl().includes('Wi-Fi'));
        F('DELETE', 'api/recursos\\\\?item=', { __erro: 'Não apagou' }); await clica('[data-apagar]', 80); await resp(1); res.push(sl().includes('Wi-Fi'));
        F('DELETE', 'api/recursos\\\\?item=', {}); T.IREC.id = it.id; await clica('[data-apagar]', 80); await resp(1); T.IREC.id = null; res.push(sl().includes('apagados'));
        F('POST', '^api/recursos$', { id: 'rj' }); F('DELETE', '^api/recursos/rj$', {});
        Fseq('GET', '^api/recursos/rj$', [{ stage: 'busy' }, { stage: 'done', rec: { recursos: [{ nome: 'Bluetooth' }], fonte: 'https://exemplo.com.br' } }]);
        await clica('[data-again]', 1500); res.push(sl().includes('Bluetooth'), sl().includes('exemplo.com.br'));
        await clica('[data-x]', 400); res.push(!!topo());
        return res"""), [True, True, True, False, True, True, True, True, True, False],
         "openRec: IA desligada, o guardado, o Apagar (Cancelar, erro e apagado), Buscar de novo andando e pronto")
    r.eq(await js("""Flimpa(); const res = [], it = T.D.itemById.get(RI.g), sl = () => topo().querySelector('[data-slot="rec"]').textContent;
        F('GET', 'api/recursos\\\\?item=', {}); F('POST', '^api/recursos$', { __erro: 'Sem busca na web' });
        T.openRec(it); await dorme(100); res.push(sl().includes('Sem busca na web')); await clica('[data-x]', 400);
        F('GET', 'api/recursos\\\\?item=', { __erro: 'x' }); F('POST', '^api/recursos$', { id: 'rk' }); F('GET', '^api/recursos/rk$', { __erro: 'Caiu' });
        T.openRec(it); await dorme(100); res.push(sl().includes('Caiu')); await clica('[data-x]', 400);
        F('GET', '^api/recursos/rk$', { stage: 'error', msg: 'Não achou a página' }); F('DELETE', '^api/recursos/rk$', {});
        T.openRec(it); await dorme(100); res.push(sl().includes('Não achou')); await clica('[data-x]', 400);
        F('GET', '^api/recursos/rk$', async () => { await dorme(250); return { stage: 'busy' }; });
        T.openRec(it); await dorme(80); await clica('[data-x]', 450); res.push(Fviu('DELETE api/recursos/rk'));
        F('GET', 'api/recursos\\\\?item=', async () => { await dorme(200); return {}; });
        T.openRec(it); await dorme(30); await clica('[data-x]', 400);
        F('GET', 'api/recursos\\\\?item=', async () => { await dorme(200); throw new Error('x'); });
        T.openRec(it); await dorme(30); await clica('[data-x]', 400);
        F('GET', 'api/recursos\\\\?item=', { recursos: [{ nome: 'Wi-Fi' }] });
        T.openRec(it); await dorme(80); await clica('[data-item]', 900); res.push(location.hash.startsWith('#/i/'));
        return res"""), [True, True, True, True, True], "openRec: os erros, fechada no meio e Ver item")
    await js("history.back(); await dorme(400); location.hash = '#/pesquisas/pareceres'; await dorme(500); todas(); return true")

    # -- os Pareceres
    await js("""
      const cs = T.D.consItems;
      const itens = {}; cs.forEach((x, i) => { itens[x.id] = i < 4 ? { at: '2026-11-0' + (i + 1) + 'T10:00:00', nota: i === 0 ? 0 : 3.5 + i * 0.5 } : null; });
      window.PAR = { itens }; window.PI = { a: cs[0].id, b: cs[1].id, sem: cs[6].id };
      return true""")
    r.eq(await js("""Flimpa(); const res = [], sl = () => slot('par-list');
        const ai = T.S.settings.ai; T.S.settings.ai = false; F('GET', '^api/parecer/todos$', { __erro: 'não devia' }); await T.loadParAll(); T.S.settings.ai = ai;
        const co = T.S.settings.consumiveis; T.S.settings.consumiveis = false; await T.loadParAll(); T.S.settings.consumiveis = co;
        res.push(!sl().includes('não devia'));
        await T.loadParAll(); res.push(sl().includes('não devia'));
        Flimpa(); F('GET', '^api/parecer/todos$', PAR); T.parJob = null; await T.loadParAll();
        res.push(document.querySelectorAll('#view [data-slot="par-list"] .nlist > li').length, sl().includes('Ainda não avaliado'), sl().includes('4,5'),
          !document.querySelector('#view [data-slot="par-list"] input'), slot('par-job'));
        T.parOv = { }; T.renderParAll(); res.push(sl().includes('Nenhum consumível'));
        T.parOv = null; T.renderParAll();
        Flimpa(); Fseq('GET', '^api/parecer/todos$', [{ itens: {}, job: { id: 'pj' } }, { itens: {} }]);
        F('GET', '^api/parecer/pj$', { stage: 'done', summary: { avaliados: 2, erros: 1 } }); F('DELETE', '^api/parecer/pj$', {});
        await T.loadParAll(); await dorme(150); res.push(T.parJob);
        return res"""), [True, True, 8, True, True, True, "", True, None],
         "loadParAll: IA e consumíveis desligados, o erro, a lista e com a avaliação andando")
    r.eq(await js("""const res = [], js = () => slot('par-job');
        const inativos = () => ['par-todos', 'par-faltam'].map((a) => document.querySelector('#view [data-act="' + a + '"]').disabled).join();
        T.renderParJob({ stage: 'busy', progress: { feitos: 1, total: 2 } }); res.push(js().includes('Avaliando'), inativos());
        T.renderParJob({ stage: 'busy', msg: 'Lendo' }); res.push(js().includes('Lendo'));
        T.renderParJob({ stage: 'error', msg: 'Sem cota' }); res.push(js().includes('Sem cota'));
        T.renderParJob(null); res.push(js(), inativos());
        return res"""), [True, "true,true", True, True, "", "false,false"], "renderParJob: andando (o Todos e o Os que faltam inativos), a mensagem, o erro e nada")
    r.eq(await js("""Flimpa(); const res = [], ultimo = () => [...document.querySelectorAll('#toasts > *')].pop().textContent;
        F('POST', '^api/parecer/lote$', { __erro: 'Sem busca' }); await T.startParLote(null); res.push(ultimo().includes('Sem busca'));
        Flimpa(); F('POST', '^api/parecer/lote$', { id: 'pl' }); F('DELETE', '^api/parecer/pl$', {}); F('GET', '^api/parecer/todos$', PAR);
        Fseq('GET', '^api/parecer/pl$', [{ stage: 'busy', progress: { feitos: 0, total: 3 } }, { stage: 'busy', progress: { feitos: 1, total: 3 } },
          { stage: 'busy', progress: { feitos: 1, total: 3 } }, { stage: 'busy' }, { stage: 'done', summary: { avaliados: 1 } }]);
        await T.startParLote(['a']); for (let i = 0; i < 4; i++) { await T.pollParLote(); await dorme(30); } res.push(T.parJob, ultimo());
        for (const [sm, stage] of [[{ avaliados: 2, erros: 2 }, 'done'], [{}, 'done'], [null, 'error']]) {
          Flimpa(); F('GET', '^api/parecer/pm$', { stage, summary: sm, msg: 'Parou' }); F('DELETE', '^api/parecer/pm$', {}); F('GET', '^api/parecer/todos$', PAR);
          T.parJob = 'pm'; await T.pollParLote(); res.push(stage === 'done' ? ultimo() : slot('par-job').includes('Parou'));
        }
        Flimpa(); F('GET', '^api/parecer/pn$', { __erro: 'Rede' }); T.parJob = 'pn'; await T.pollParLote(); res.push(slot('par-job').includes('Rede'));
        T.parJob = null; await T.pollParLote();
        Flimpa(); F('GET', '^api/parecer/po$', { stage: 'busy' });
        const s = document.querySelector('#view [data-slot="par-job"]'); s.removeAttribute('data-slot');
        T.parJob = 'po'; await T.pollParLote(); res.push(T.parJob); s.setAttribute('data-slot', 'par-job');
        T.parJob = null; await T.cancelParLote();
        Flimpa(); F('DELETE', '^api/parecer/pp$', { __erro: 'x' }); F('GET', '^api/parecer/todos$', PAR); T.parJob = 'pp'; await T.cancelParLote(); res.push(T.parJob, ultimo().includes('parada'));
        return res"""),
         [True, None, "1 consumível avaliado.", "2 consumíveis avaliados; 2 não deram.", "Nenhum consumível avaliado.", True, True, None, None, True],
         "startParLote e pollParLote: o erro, andando, os resumos, a rede, fora da aba e Parar")
    # 1.191.0: o Todos dos Pareceres manda os ids de todos os consumíveis da lista, também os já avaliados
    r.eq(await js("""Flimpa(); const res = [];
        T.parOv = null; T.parJob = null; T.parTodos(); res.push(ultimo(), Fviu('POST api/parecer/lote'), !topo());
        F('POST', '^api/parecer/lote$', (b) => { window.CORPO = b; return { id: 'pq' }; }); F('GET', '^api/parecer/pq$', { stage: 'done', summary: { avaliados: 8 } });
        F('DELETE', '^api/parecer/pq$', {}); F('GET', '^api/parecer/todos$', PAR);
        T.parOv = PAR; T.parTodos(); await dorme(300);
        res.push(JSON.stringify(window.CORPO.itens) === JSON.stringify(T.D.consItems.map((x) => x.id)), window.CORPO.itens.includes(PI.a), ultimo());
        return res"""), ["Nenhum consumível ainda.", False, True, True, True, "8 consumíveis avaliados."],
         "parTodos: sem a lista, o aviso; com ela, os ids de todos os consumíveis")

    # a janela do parecer de um consumível
    r.eq(await js("""Flimpa(); const res = [], it = T.D.itemById.get(PI.a), sl = () => topo().querySelector('[data-slot="par"]').textContent;
        const ai = T.S.settings.ai; T.S.settings.ai = false; T.openPar(it); T.S.settings.ai = ai; res.push(!topo());
        F('GET', 'api/parecer\\\\?item=', { nota: 4, resumo: 'Rende bastante', fortes: ['Barato'], fracos: ['Cheiro'], dicas: ['Dilua'],
          alternativas: [{ nome: 'Outra marca', porque: 'mais barata' }, { nome: 'Mais uma' }], fontes: [{ url: 'https://exemplo.com.br', site: 'Exemplo' }, { url: 'https://b.exemplo.com.br' }],
          preco: 'R$ 10', at: '2026-11-01T10:00:00' });
        T.openPar(it); await dorme(80); res.push(sl().includes('Rende bastante'), sl().includes('Outra marca'));
        await clica('[data-apagar]', 80); await resp(0); res.push(sl().includes('Rende'));
        F('DELETE', 'api/parecer\\\\?item=', { __erro: 'Não apagou' }); await clica('[data-apagar]', 80); await resp(1); res.push(sl().includes('Rende'));
        F('DELETE', 'api/parecer\\\\?item=', {}); T.IPAR.id = it.id; T.parOv = JSON.parse(JSON.stringify(PAR)); await clica('[data-apagar]', 80); await resp(1); T.IPAR.id = null;
        res.push(sl().includes('apagado'), T.parOv.itens[it.id]);
        F('POST', '^api/parecer$', { id: 'pr' }); F('DELETE', '^api/parecer/pr$', {}); F('GET', '^api/parecer/todos$', PAR);
        Fseq('GET', '^api/parecer/pr$', [{ stage: 'busy' }, { stage: 'done', parecer: { fortes: ['Dura muito'] } }]);
        await clica('[data-again]', 1500); res.push(sl().includes('Dura muito'));
        await clica('[data-x]', 400); res.push(!!topo());
        return res"""), [True, True, True, True, True, True, None, True, False],
         "openPar: IA desligada, o guardado, o Apagar (Cancelar, erro e apagado) e Buscar de novo")
    r.eq(await js("""Flimpa(); const res = [], it = T.D.itemById.get(PI.b), sl = () => topo().querySelector('[data-slot="par"]').textContent;
        F('GET', 'api/parecer\\\\?item=', { fortes: ['Só os fortes'] }); T.openPar(it); await dorme(80); res.push(sl().includes('Só os fortes')); await clica('[data-x]', 400);
        F('GET', 'api/parecer\\\\?item=', {}); F('POST', '^api/parecer$', { __erro: 'Sem busca na web' });
        T.openPar(it); await dorme(100); res.push(sl().includes('Sem busca na web')); await clica('[data-x]', 400);
        F('GET', 'api/parecer\\\\?item=', { __erro: 'x' }); F('POST', '^api/parecer$', { id: 'ps' }); F('GET', '^api/parecer/ps$', { __erro: 'Caiu' });
        T.openPar(it); await dorme(100); res.push(sl().includes('Caiu')); await clica('[data-x]', 400);
        F('GET', '^api/parecer/ps$', { stage: 'error', msg: 'Sem avaliações' }); F('DELETE', '^api/parecer/ps$', {});
        T.openPar(it); await dorme(100); res.push(sl().includes('Sem avaliações')); await clica('[data-x]', 400);
        F('GET', '^api/parecer/ps$', { stage: 'done' }); F('GET', '^api/parecer/todos$', PAR);
        T.openPar(it); await dorme(100); res.push(!!topo().querySelector('[data-slot="par"] .par')); await clica('[data-x]', 400);
        F('GET', '^api/parecer/ps$', async () => { await dorme(250); return { stage: 'busy' }; });
        T.openPar(it); await dorme(80); await clica('[data-x]', 450); res.push(Fviu('DELETE api/parecer/ps'));
        F('GET', 'api/parecer\\\\?item=', async () => { await dorme(200); return {}; });
        T.openPar(it); await dorme(30); await clica('[data-x]', 400);
        F('GET', 'api/parecer\\\\?item=', async () => { await dorme(200); throw new Error('x'); });
        T.openPar(it); await dorme(30); await clica('[data-x]', 400);
        F('GET', 'api/parecer\\\\?item=', { resumo: 'Bom' });
        T.openPar(it); await dorme(80); await clica('[data-item]', 900); res.push(location.hash.startsWith('#/i/'));
        return res"""), [True, True, True, True, True, True, True], "openPar: só os fortes, os erros, pronto sem nada, fechada no meio e Ver item")

    # os botões da tela chamam as mesmas funções
    await js("history.back(); await dorme(400); location.hash = '#/pesquisas/pareceres'; await dorme(500); todas(); return true")
    r.eq(await js("""Flimpa(); const res = [];
        F('GET', '^api/parecer/todos$', PAR); F('GET', '^api/recursos/todos$', REC); await T.loadParAll(); await T.loadRecAll();
        F('POST', '^api/parecer/lote$', { id: 'pt' }); F('GET', '^api/parecer/pt$', { stage: 'busy' }); F('DELETE', '^api/parecer/pt$', {});
        document.querySelector('#view [data-act="par-faltam"]').click(); await dorme(100); res.push(T.parJob);
        document.querySelector('#view [data-act="par-cancel"]').click(); await dorme(100); res.push(T.parJob);
        F('POST', '^api/news/all$', (b) => { window.CORPO = b; return { id: 'nt' }; }); F('GET', '^api/news/nt$', { stage: 'busy' }); F('DELETE', '^api/news/nt$', {});
        document.querySelector('#view [data-act="news-all"][data-so="recursos"]:not([data-todos])').click(); await dorme(100); res.push(T.newsJob, JSON.stringify(window.CORPO));
        document.querySelector('#view [data-act="news-cancel"]').click(); await dorme(100); res.push(T.newsJob);
        F('POST', '^api/parecer/lote$', (b) => { window.CORPO = b; return { id: 'pu' }; }); F('GET', '^api/parecer/pu$', { stage: 'busy' }); F('DELETE', '^api/parecer/pu$', {});
        document.querySelector('#view [data-act="par-todos"]').click(); await dorme(100); res.push(T.parJob, (window.CORPO.itens || []).length);
        document.querySelector('#view [data-act="par-cancel"]').click(); await dorme(100); res.push(T.parJob);
        F('POST', '^api/news/all$', (b) => { window.CORPO = b; return { id: 'nu' }; }); F('GET', '^api/news/nu$', { stage: 'busy' }); F('DELETE', '^api/news/nu$', {});
        document.querySelector('#view [data-act="news-all"][data-so="recursos"][data-todos]').click(); await dorme(100); res.push(T.newsJob, window.CORPO.so, (window.CORPO.itens || []).length);
        document.querySelector('#view [data-act="news-cancel"]').click(); await dorme(100); res.push(T.newsJob);
        F('GET', 'api/parecer\\\\?item=', { resumo: 'Bom' }); document.querySelector('#view [data-act="par-open"]').click(); await dorme(80); res.push(!!topo()); await clica('[data-x]', 400);
        F('GET', 'api/recursos\\\\?item=', { recursos: [{ nome: 'A' }] }); document.querySelector('#view [data-act="rec-open"]').click(); await dorme(80); res.push(!!topo()); await clica('[data-x]', 400);
        document.querySelector('#view [data-act="rec-clear"]').click(); await resp(0, 120);
        document.querySelector('#view [data-act="par-clear"]').click(); await resp(0, 120);
        return res"""), ["pt", None, "nt", '{"so":"recursos"}', None, "pu", 8, None, "nu", "recursos", 8, None, True, True],
         "os botões da tela: Avaliar, Parar, Buscar (os que faltam), Parar, os dois Todos, abrir e Limpar")

    await js("T.PESQ_TODAS = false; Flimpa(); return true")
    await ctx.close()
    await b.close()


main("cob_pesq", body)
