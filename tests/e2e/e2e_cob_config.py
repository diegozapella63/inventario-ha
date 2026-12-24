"""Cobertura da tela (PADROES.md, «Toda mudança», item 3): Mais › Configurações e Categorias, com o que quase nunca
acontece. Pelo Run.por_dentro (o window.INV_T) e a API trocada por dentro (o window.F): o uso do CorrerIA, o Uso da IA
(os provedores, os erros, a cota), o Quem recebe, os Apps detectados (a busca, os inativos, Renomear, Apagar, Encontrar
apps com IA, a chave), o Copiar, a janela da categoria e o Apagar, a Memória da IA, os cartões que não carregam e o
cartão da IA de cada jeito. Pessoas, apps e respostas inventados."""
from e2e_lib import INV_FAKE, main


async def body(r, p):
    r.start(search=False)
    r.app.request("PUT", "api/settings", {"consumiveis": True, "news": True, "news_apps": True})
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "dark", sem_csp=True)
    await r.por_dentro(pg, "#/config", ".more-tabs")
    r.check(await pg.evaluate(INV_FAKE), "a API trocada por dentro")

    async def js(expr, arg=None):
        return await pg.evaluate(f"async (arg) => {{ const T = window.INV_T; {expr} }}", arg)

    # -- o uso do CorrerIA, os tokens, a hora curta, o nome da IA
    r.eq(await js("""const res = [], dia = (n) => new Date(Date.now() - n * 864e5).toISOString();
        for (const u of [null, { em: 'xx' }, { em: dia(0), app: 'Claude' }, { em: dia(1) }, { em: dia(5), app: 'WhatsApp' }]) { T.S.correriaUso = u; res.push(T.correriaUsoTxt().split(' ')[0] + (T.correriaUsoTxt().includes('ontem') ? ' ontem' : T.correriaUsoTxt().includes('hoje') ? ' hoje' : '')); }
        T.S.correriaUso = null;
        res.push(T.milTokens(0), T.milTokens(500), T.milTokens(1500), T.milTokens(2.5e6), T.whenShort('xx'), T.whenShort(dia(1)).startsWith('ontem'));
        T.aiCache = { at: Date.now(), data: { entities: [{ id: 'ai_task.claude_exemplo', name: 'Claude Exemplo' }], agents: [{ id: 'conversation.gpt', name: 'GPT Exemplo' }] } };
        res.push(T.aiName(''), T.aiName('padrão do Home Assistant'), T.aiName('ai_task.claude_exemplo'), T.aiName('conversation.gpt'), T.aiName('ai_task.simulado'), T.aiName('ai_task.outra_ia'));
        return res"""),
         ["Nenhum", "Nenhum", "Claude hoje", "CorrerIA ontem", "WhatsApp", "0", "500", "2 mil", "2,5 mi", "", True,
          "Padrão do Home Assistant", "Padrão do Home Assistant", "Claude Exemplo", "GPT Exemplo", "IA simulada (teste)", "outra ia"],
         "correriaUsoTxt, milTokens, whenShort e aiName")

    # -- o Uso da IA
    r.eq(await js("""const res = [], sl = document.createElement('div');
        T.usageData = null; T.renderUsage(sl); res.push(sl.textContent.includes('Sem dados'));
        T.usageData = { today: {}, days: [] }; T.renderUsage(sl); res.push(sl.textContent.includes('Sem dados'));
        const u = T.usageExample(); u.today.quota = 2; u.week.quota = 0; u.week.errors = 3; u.month.quota = 0; u.month.errors = 0;
        u.recent.push({ at: new Date().toISOString(), kind: 'outro', entity: 'ai_task.claude_exemplo', result: 'estranho', seconds: 1.5, tokens: 10, images: 0 });
        u.week.kinds = { foto: 2, outro: 1 }; u.month.entities = { 'ai_task.claude_exemplo': 1 }; u.days[6].errors = 1;
        T.usageData = u; T.usageSel = '2000-01-01'; T.renderUsage(sl);
        res.push(sl.textContent.includes('2 recusados pelo limite'), sl.textContent.includes('3 com erro'), sl.textContent.includes('estranho'), sl.textContent.includes('Claude:'), sl.textContent.includes('outro'));
        const sett = { ...T.S.settings }; T.S.settings.ai_entity = ''; T.S.settings.ai_search = ''; T.S.settings.ai_chat = '';
        const u2 = T.usageExample(); u2.recent = []; u2.week.entities = {}; u2.week.kinds = {};
        T.aiCache = { at: Date.now(), data: { entities: [{ id: 'ai_task.gemini_x', name: 'Gemini X' }] } }; T.usageData = u2; T.renderUsage(sl);
        res.push(sl.textContent.includes('Gemini:'), sl.textContent.includes('Nenhum pedido'));
        T.aiCache = { at: Date.now(), data: { entities: [] } }; T.renderUsage(sl); res.push(!sl.querySelector('.help') && !sl.textContent.includes('painel do provedor'));
        T.aiCache = { at: Date.now(), data: null }; T.renderUsage(sl);
        const u3 = T.usageExample(); u3.week.entities = { 'conversation.openai_x': 1 }; T.usageData = u3; T.renderUsage(sl); res.push(sl.textContent.includes('OpenAI:'));
        Object.assign(T.S.settings, sett); return res"""), [True, True, True, True, True, True, True, True, True, True, True],
         "renderUsage: sem dados, a cota, os erros, o resultado estranho, os provedores e nenhum")

    # -- o Quem recebe e o Testar
    r.eq(await js("""const res = [];
        T.newsPeople = null; T.S.settings.news_para = ['todos']; res.push(T.newsPara().length, T.newsTestWhy());
        res.push(T.quemRecebe().includes('Procurando'));
        T.newsPeople = []; res.push(T.quemRecebe().includes('Nenhuma pessoa'), T.newsTestWhy());
        T.newsPeople = [{ id: 'person.ana', name: 'Ana', phone: true, eu: true }, { id: 'person.beto', name: 'Beto', phone: false }];
        res.push(T.newsPara().join(), T.newsTestWhy());
        T.S.settings.news_para = ['person.beto']; res.push(T.quemRecebe().includes('Sem celular para Beto'));
        T.S.settings.news_para = []; res.push(!T.quemRecebe().includes('Escolha quem recebe'));
        T.newsPeople = [{ id: 'person.beto', name: 'Beto', phone: false, eu: true }]; res.push(T.newsTestWhy());
        T.S.settings.news_every = 7; T.S.settings.news_hora = '10:15'; T.S.settings.news_aviso = true;
        res.push(T.moreNewsOptions().includes('10:15'));
        const ai = T.S.settings.ai; T.S.settings.ai = false; res.push(T.moreNewsOptions()); T.S.settings.ai = ai;
        Flimpa(); F('PUT', '^api/settings$', { __erro: 'Não salvou' }); res.push(await T.saveNews({ news_para: [] }, 'x'), ultimo());
        Flimpa(); F('PUT', '^api/settings$', { news_para: ['person.beto'] }); T.toggleNewsPessoa('person.nao-ha'); await dorme(100); res.push(ultimo());
        T.newsPeople = null; T.S.settings.news_every = 0; T.S.settings.news_aviso = false; T.S.settings.news_para = [];
        Flimpa(); F('GET', '^api/news/people$', { __erro: 'x' }); await T.loadNewsTargets(); res.push(T.newsPeople);
        return res"""),
         [0, "", True, True, "Sua conta não está ligada a uma pessoa no Home Assistant (Configurações › Pessoas).", "person.ana", "", True, True, "Nenhum celular ligado a você no Home Assistant.",
          True, "", False, "Não salvou", "A pessoa recebe o aviso", None],
         "o Quem recebe: procurando, ninguém, sem celular, ninguém escolhido; o Testar; o horário fora da lista; os erros")

    # -- os Apps detectados
    await js("""
      const app = (i, x) => ({ pacote: 'com.exemplo.app' + i, nome: 'App Exemplo ' + i, pessoas: i % 2 ? ['Ana'] : [], ...x });
      window.APPS = [app(1, { conferir: true, ultimo: new Date().toISOString() }), app(2, { conferir: null }), app(3, { conferir: false }),
        app(4, { conferir: false, manual: true }), app(5, { res: { at: '2026-11-01' } }), app(6, { ia: true, conferir: null, manual: true }),
        app(7, { conferir: true }), app(8, { conferir: true })];
      window.monta = () => { document.querySelectorAll('#view [data-slot="apps-det"]').forEach((x) => x.remove());
        document.querySelector('#view').insertAdjacentHTML('beforeend', '<div data-slot="apps-det">' + T.appsDetHtml() + '</div>'); };
      return true""")
    r.eq(await js("""const res = [], sl = () => document.querySelector('#view [data-slot="apps-det"]').textContent;
        T.newsOv = null; monta(); res.push(sl().includes('Procurando'));
        T.newsOv = { apps: { lista: [], sensores: 1 } }; monta(); res.push(sl().includes('Nenhum app ainda'));
        T.newsOv = { apps: { lista: [] } }; monta(); res.push(sl().includes('Ligue o sensor'));
        const ai = T.S.settings.ai; T.S.settings.ai = false; monta(); res.push(!sl().includes('Encontrar apps')); T.S.settings.ai = ai;
        T.newsOv = { apps: { lista: APPS, sensores: 1, celulares: ['Celular da Ana', 'Celular do Beto'] } };
        T.appsDetBusca = 'App Exemplo 3'; monta(); res.push(document.querySelector('#view .apps-inativos').open, sl().includes('Com o sensor'));
        T.appsDetBusca = 'App Exemplo 1'; monta(); res.push(document.querySelector('#view .apps-inativos').hidden);
        T.appsDetBusca = 'zzz'; monta(); res.push(!document.querySelector('#view [data-apps-nada]').hidden);
        T.appsDetBusca = '4 exemplo'; T.filtraAppsDet(); res.push(document.querySelector('#view .apps-inativos').open);
        T.appsDetBusca = 'zzz'; T.filtraAppsDet(); res.push(document.querySelector('#view .apps-inativos').hidden, !document.querySelector('#view [data-apps-nada]').hidden);
        T.appsDetBusca = ''; T.filtraAppsDet(); monta();
        res.push(sl().includes('pela IA'), sl().includes('novo'), sl().includes('a IA deixou de fora'));
        const det = document.querySelector('#view .apps-det'); det.open = true; await dorme(30); res.push(T.appsDetAberto);
        const inat = document.querySelector('#view .apps-inativos'); inat.open = true; await dorme(30); res.push(T.appsInatAberto);
        T.appsDetAberto = false; T.appsInatAberto = false;
        document.querySelectorAll('#view [data-slot="apps-det"]').forEach((x) => x.remove()); T.filtraAppsDet();
        return res"""), [True, True, True, True, True, True, True, True, True, True, True, True, True, True, True, True],
         "appsDetHtml: procurando, sem apps, sem sensor, sem a IA, a busca nos inativos (1.217.1: em qualquer ordem), nada, os estados e o abrir")
    r.eq(await js("""const res = []; T.newsOv = { apps: { lista: APPS, sensores: 1 } }; monta();
        const a = APPS[0];
        T.openAppName(a); await dorme(80); await clica('[data-ok]', 400); res.push(!topo());
        Flimpa(); F('PUT', '^api/news/app/nome$', { __erro: 'Não renomeou' });
        T.openAppName(a); await dorme(80); topo().querySelector('#an-name').value = 'Banco Exemplo'; await clica('[data-ok]', 120); res.push(topo().querySelector('[data-err]').textContent);
        Flimpa(); F('PUT', '^api/news/app/nome$', { apps: { lista: [{ ...a, nome: 'Banco Exemplo' }] } });
        topo().querySelector('form[data-an]').dispatchEvent(new Event('submit', { cancelable: true })); await dorme(900); res.push(ultimo());
        F('PUT', '^api/news/app/nome$', { apps: { lista: [] } });
        T.openAppName(a); await dorme(80); topo().querySelector('#an-name').value = 'Outro Nome'; await clica('[data-ok]', 900); res.push(ultimo());
        T.openAppName(a); await dorme(80); await clica('[data-x]', 400);
        Flimpa(); let p = T.removeApp(a); await resp(0); await p; res.push(Fviu('DELETE'));
        F('DELETE', '^api/news/app', { __erro: 'Não apagou o app' }); p = T.removeApp(a); await resp(1); await p; res.push(ultimo());
        F('DELETE', '^api/news/app', { apps: { lista: APPS.slice(1), sensores: 1 } }); p = T.removeApp(a); await resp(1); await p; res.push(ultimo());
        const t = document.createElement('input'); t.type = 'checkbox'; t.dataset.pkg = 'nao-ha'; await T.considerarApp(t); res.push(t.disabled);
        T.newsOv = { apps: { lista: APPS } }; t.dataset.pkg = APPS[2].pacote; t.checked = true;
        F('PUT', '^api/news/app$', { __erro: 'Não mudou o app' }); await T.considerarApp(t); res.push(ultimo());
        F('PUT', '^api/news/app$', { apps: { lista: APPS } }); t.checked = false; await T.considerarApp(t); res.push(ultimo());
        Flimpa(); T.newsOv = null; F('GET', '^api/news$', { __erro: 'x' }); await T.loadAppsDet(); res.push(document.querySelector('#view [data-slot="apps-det"]').textContent.trim(), T.newsOv);
        const na = T.S.settings.news_apps; T.S.settings.news_apps = false; await T.loadAppsDet(); T.S.settings.news_apps = na;
        Flimpa(); document.querySelectorAll('#view [data-slot="apps-det"]').forEach((x) => x.remove());
        return res"""),
         [True, "Não renomeou", "Renomeado: Banco Exemplo", "Renomeado: Outro Nome", False, "Não apagou o app", "App Exemplo 1 apagado", False,
          "Não mudou o app", "App Exemplo 3: deixado de fora", "xTentar de novo", None],
         "Renomear (o mesmo nome, o erro, renomeado), Apagar (Cancelar, erro, apagado), a chave e o erro ao carregar")
    r.eq(await js("""Flimpa(); const res = []; T.newsOv = { apps: { lista: [], sensores: 1 } };
        T.openAppsFinder(); await dorme(80); const d = topo(), ler = () => d.querySelector('[data-af-act="ler"]');
        res.push(ler().disabled);
        const t = d.querySelector('[data-af-in]'); t.value = 'Banco Lua, Mapa Fácil'; t.dispatchEvent(new Event('input', { bubbles: true })); res.push(ler().disabled);
        await clica('.form', 20);
        F('POST', '^api/news/apps/ler$', { __erro: 'A IA não leu' }); await clica('[data-af-act="ler"]', 150); res.push(d.textContent.includes('A IA não leu'));
        F('POST', '^api/news/apps/ler$', async () => { await dorme(150); return { apps: [] }; });
        await clica('[data-af-act="ler"]', 40); res.push(d.textContent.includes('Lendo')); await dorme(200); res.push(d.textContent.includes('não achou apps'));
        await clica('[data-af-act="voltar"]', 40);
        F('POST', '^api/news/apps/ler$', { apps: [{ id: 'a', nome: 'Banco Lua', pacote: 'p.a' }, { id: 'b', nome: 'Mapa Fácil', pacote: 'p.b' }, { id: 'c', nome: 'Já Tem', ja: true }, { id: 'd', nome: 'Do Sistema', sistema: true }] });
        await clica('[data-af-act="ler"]', 150); res.push(d.querySelector('[data-af-act="add"]').textContent.trim());
        const c = d.querySelector('[data-af="1"]'); c.checked = false; c.dispatchEvent(new Event('change', { bubbles: true })); res.push(d.querySelector('[data-af-act="add"]').textContent.trim());
        const c0 = d.querySelector('[data-af="0"]'); c0.checked = false; c0.dispatchEvent(new Event('change', { bubbles: true })); res.push(d.querySelector('[data-af-act="add"]').disabled);
        await clica('[data-af-act="add"]', 40);
        const c1 = d.querySelector('[data-af="0"]'); c1.checked = true; c1.dispatchEvent(new Event('change', { bubbles: true }));
        F('POST', '^api/news/apps/adicionar$', { __erro: 'Não adicionou' }); await clica('[data-af-act="add"]', 150); res.push(ultimo());
        F('POST', '^api/news/apps/adicionar$', { adicionados: 1, apps: { lista: [], sensores: 1 } }); await clica('[data-af-act="add"]', 400); res.push(ultimo(), !topo());
        T.openAppsFinder(); await dorme(80);
        const t2 = topo().querySelector('[data-af-in]'); t2.value = 'X'; t2.dispatchEvent(new Event('input', { bubbles: true }));
        F('POST', '^api/news/apps/ler$', { apps: [{ id: 'a', nome: 'A', pacote: 'p.a' }, { id: 'b', nome: 'B', pacote: 'p.b' }] });
        await clica('[data-af-act="ler"]', 150);
        F('POST', '^api/news/apps/adicionar$', { apps: { lista: [] } }); await clica('[data-af-act="add"]', 400); res.push(ultimo());
        T.openAppsFinder(); await dorme(80); await clica('[data-x]', 400); res.push(!topo());
        T.appsDetAberto = false; Flimpa(); return res"""),
         [True, False, True, True, True, "Adicionar 2 apps", "Adicionar 1 app", True, "Não adicionou", "1 app adicionado", True, "0 apps adicionados", True],
         "Encontrar com IA: o texto, o erro, lendo, nenhum, a revisão, Voltar, o erro ao adicionar e adicionados")

    # -- Copiar, as categorias
    r.eq(await js("""const res = [];
        await T.copyField('nao-ha');
        const i = document.createElement('input'); i.id = 'copia-teste'; i.value = 'abc'; document.body.append(i);
        const desc = Object.getOwnPropertyDescriptor(Navigator.prototype, 'clipboard');
        Object.defineProperty(navigator, 'clipboard', { value: undefined, configurable: true }); await T.copyField('copia-teste'); res.push(ultimo());
        Object.defineProperty(navigator, 'clipboard', { value: { writeText: async () => {} }, configurable: true }); await T.copyField('copia-teste'); res.push(ultimo());
        delete navigator.clipboard; i.remove(); return res"""), ["Toque e segure no texto para copiar", "Copiado"], "copyField: sem área de transferência e copiado")
    r.eq(await js("""Flimpa(); const res = []; location.hash = '#/categorias'; await dorme(300);
        const fixa = T.FIXED_CATS[0];
        T.openCatName(fixa); await dorme(80); let d = topo(); res.push(!d.querySelector('#cn-name'), !d.querySelector('[data-del]'));
        const cor = [...d.querySelectorAll('input[name=cor]')].find((x) => !x.checked); cor.checked = true;
        F('PUT', '^api/cats/', { __erro: 'Não salvou a cor' }); await clica('[data-ok]', 150); res.push(d.querySelector('[data-err]').textContent);
        Flimpa(); await clica('[data-ok]', 900); res.push(ultimo());
        T.openCatName('outros'); await dorme(80); d = topo(); res.push(!d.querySelector('[data-del]')); await clica('[data-ok]', 400); res.push(!topo());
        T.openCatName(null, 'consumiveis'); await dorme(80); d = topo(); d.querySelector('#cn-name').value = '';
        d.querySelector('form[data-cn]').dispatchEvent(new Event('submit', { cancelable: true })); await dorme(60); res.push(d.querySelector('[data-err]').textContent);
        d.querySelector('#cn-name').value = 'Piscina Exemplo'; await clica('[data-ok]', 900); res.push(ultimo());
        const nova = T.CCATS.find(([, v]) => v === 'Piscina Exemplo')[0];
        T.openCatName(nova); await dorme(80); d = topo(); d.querySelector('#cn-name').value = 'Piscina Exemplo 2'; await clica('[data-ok]', 900); res.push(ultimo());
        T.openCatName(nova); await dorme(80); await clica('[data-del]', 900); await resp(0, 100); res.push(!!T.CCAT[nova]);
        await T.deleteCat('nao-ha');
        F('DELETE', '^api/cats/', { __erro: 'Não apagou a categoria' }); let p = T.deleteCat(nova); await resp(1); await p; res.push(ultimo());
        Flimpa(); p = T.deleteCat(nova); await resp(1); await p; res.push(ultimo(), !!T.CCAT[nova]);
        const usada = T.CATS.find(([k]) => (T.D.catTotals.get(k) || {}).count > 0 && !T.FIXED_CATS.includes(k) && k !== 'outros')[0];
        p = T.deleteCat(usada); await dorme(100); res.push(topo().textContent.includes('vão para') || topo().textContent.includes('vai para')); await resp(0); await p;
        const cc = T.S.settings.consumiveis; const it = T.S.settings.itens; const be = T.S.settings.bens;
        T.S.settings.itens = false; T.S.settings.bens = false; T.renderView(false); res.push(document.querySelectorAll('#view .nova-cat').length);
        T.S.settings.itens = it; T.S.settings.bens = be; T.renderView(false);
        return res"""),
         [True, True, "Não salvou a cor", "Categoria salva", True, True, "Dê um nome à categoria.", "Piscina Exemplo criada", "Categoria renomeada", True,
          "Não apagou a categoria", "Piscina Exemplo 2 apagada", False, True, 0],
         "a janela da categoria: a fixa (a cor, o erro), Outros, a nova vazia e criada, renomeada, o Apagar e só os consumíveis")

    # -- a Memória da IA e os cartões que não carregam
    r.eq(await js("""Flimpa(); const res = []; location.hash = '#/config'; await dorme(300);
        const sl = document.createElement('div'); document.querySelector('#view').append(sl);
        T.renderMemoria(sl, { lista: [{ id: 'm1', texto: 'Creme é Higiene', em: '2026-11-01T10:00:00', app: 'InventarIA', quem: 'Ana' }, { id: 'm2', texto: 'Pilha é Casa', em: '' }] });
        res.push(!!sl.querySelector('[data-busca="mem"]') || !!sl.querySelector('input[type=search]'));
        T.renderMemoria(sl, null); res.push(sl.querySelectorAll('.mem-lista li').length); sl.remove();
        F('POST', '^api/memoria-ia$', () => { throw new Error(''); }); await T.memoriaAcao({ acao: 'nova', texto: 'x' }, 'ok'); res.push(ultimo());
        F('POST', '^api/memoria-ia$', { __erro: 'Cheia' }); await T.memoriaAcao({ acao: 'nova', texto: 'x' }, 'ok'); res.push(ultimo());
        F('POST', '^api/memoria-ia$', { lista: [] }); await T.memoriaAcao({ acao: 'nova', texto: 'x' }, 'Lembrado'); res.push(ultimo());
        Flimpa(); F('GET', '^api/memoria-ia$', { __erro: 'x' }); F('GET', '^api/ai/usage$', { __erro: 'Sem uso' });
        T.renderView(false); await T.loadDataPanels(); await dorme(100);
        res.push(slot('memoria-ia').includes('xTentar de novo'), slot('usage').includes('Sem uso'));
        Flimpa(); F('GET', '^api/backups$', { __erro: 'Sem backups' }); location.hash = '#/config/dados'; await dorme(300); await T.loadDataPanels(); await dorme(50);
        res.push(slot('backups').includes('Sem backups'));
        F('GET', '^api/backups$', { available: false }); await T.loadDataPanels(); await dorme(50); res.push(slot('backups').includes('Confira se há espaço livre'));
        Flimpa(); return res"""), [True, 0, "Não consegui salvar.", "Cheia", "Lembrado", True, True, True, True],
         "a Memória da IA (a busca, vazia, os erros) e os cartões que não carregam")

    # -- o cartão da IA e o needAi
    r.eq(await js("""Flimpa(); const res = [], sl = document.createElement('div');
        for (const st of [{ reason: 'no_api' }, { reason: 'no_entity' }, { reason: 'no_vision', selected: 'x' }, { reason: 'no_vision' }, { reason: 'error' }, { reason: 'error', message: 'Caiu' },
          { reason: 'preview' }, { ready: true, entities: [{ id: 'a', name: 'IA A' }], selected: 'a' }, { ready: true, chat: 'b', missing: true }]) res.push(T.aiReasonText(st));
        T.renderAiPanel(sl, { preview: true }); res.push(sl.textContent.includes('prévia'));
        T.renderAiPanel(sl, { ready: false, reason: 'no_vision', agents: [{ id: 'conversation.x', name: 'Agente X' }] }); res.push(sl.textContent.includes('Agente X'), sl.textContent.includes('Como configurar'));
        T.renderAiPanel(sl, { ready: true, entities: [{ id: 'a', name: 'IA A', attachments: true }, { id: 'b', name: 'IA B' }], agents: [{ id: 'c', name: 'Agente C' }], chat: 'a', selected: 'a', search: 'c' });
        res.push(sl.textContent.includes('não lê fotos'));
        F('GET', '^api/ai/status$', { __erro: 'Sem resposta' }); const st = await T.aiStatus(true); res.push(st.reason, await T.needAi(), ultimo());
        F('GET', '^api/ai/status$', { ready: false, reason: 'no_vision', entities: [] }); await T.aiStatus(true);
        res.push(await T.needAi(), !!topo()); await clica('.btn.primary[data-x]', 400);
        F('GET', '^api/ai/status$', { ready: true, entities: [] }); await T.aiStatus(true); res.push(await T.needAi());
        Flimpa(); await T.aiStatus(true); return res"""),
         ["O app não consegue falar com o Home Assistant. Reinicie o InventarIA em Configurações › Aplicativos do Home Assistant.", "Nenhuma integração de IA encontrada no Home Assistant.",
          "A IA escolhida não aceita fotos. Escolha outra para ler fotos.", "As IAs configuradas não aceitam fotos.",
          "Não consegui consultar o Home Assistant.", "Caiu", "Na prévia, a leitura é simulada.", "Usando IA A.",
          "Usando a IA preferida do Home Assistant. A escolhida saiu do Home Assistant.", True, True, True, True, "error", False, "Sem resposta", False, True, True],
         "aiReasonText de cada jeito, o cartão da IA (prévia, só assistentes, não lê fotos) e o needAi")

    # -- a foto: não é imagem, HEIC que não abre
    r.eq(await js("""const res = [];
        try { await T.uploadPhoto(new File(['x'], 'a.txt', { type: 'text/plain' })); } catch (e) { res.push(e.message.slice(0, 20)); }
        try { await T.uploadPhoto(new File(['x'], 'a.heic', { type: 'image/heic' })); } catch (e) { res.push(e.message.slice(0, 12)); }
        try { await T.uploadPhoto(new File(['x'], 'a.png', { type: 'image/png' })); } catch (e) { res.push(e.message.slice(0, 12)); }
        try { await T.uploadPhoto(null); } catch (e) { res.push(e.message.slice(0, 20)); }
        return res"""), ["Escolha uma foto em ", "Foto em HEIC", "Não consegui", "Escolha uma foto em "],
         "uploadPhoto: não é imagem, HEIC, imagem que não abre e sem arquivo")

    await ctx.close()
    await b.close()


main("cob_config", body)
