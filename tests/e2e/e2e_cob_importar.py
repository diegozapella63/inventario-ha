"""Cobertura da tela (PADROES.md, «Toda mudança», item 3): o Importar, a Nova tarefa no ResolvIA, o mês da Outra data, os
links do painel e as telas com dados que quase nunca aparecem. Pelo Run.por_dentro (o window.INV_T) e a API trocada por
dentro (o window.F e o window.INV_BACKEND): o arquivo que não é backup, a conexão que oscila, o envio que para no meio,
cancelar e continuar, o servidor do ResolvIA sem listas, o cômodo sem foto, o vendido sem data. Nada é gravado de verdade:
o envio e o restaurar são de mentira. Itens, vendas e listas inventados."""
from e2e_lib import INV_FAKE, main


async def body(r, p):
    r.start(search=False)
    b = await r.browser(p)
    ctx, pg = await r.page(b, "pc", "dark", sem_csp=True)
    await r.por_dentro(pg, "#/", "#view")
    r.check(await pg.evaluate(INV_FAKE), "a API trocada por dentro")

    async def js(expr, arg=None):
        return await pg.evaluate(f"async (arg) => {{ const T = window.INV_T; {expr} }}", arg)

    await js("""
      window.abertas = () => document.querySelectorAll('dialog[open]').length;
      // o envio de mentira: cada arquivo diz o que o servidor responde; o resto vai ao servidor de verdade
      window.ENVIO = {};
      window.BACK = async (m, p, b) => {
        const e = window.ENVIO;
        if (m === 'POST' && p === 'api/upload') { const f = e.arquivos[b.name]; return { id: 'up-' + b.name, chunk: f.chunk || 4 }; }
        let x = /^api\\/upload\\/up-([^?/]+)(\\?offset=(\\d+))?(\\/restore)?$/.exec(p);
        if (x) {
          const f = e.arquivos[x[1]];
          if (m === 'PUT') { if (f.devagar) await dorme(f.devagar); const falha = (f.falhas || []).shift(); if (falha) throw falha; return { received: +x[3] + b.size }; }
          if (m === 'GET') return f.info;
          if (m === 'POST' && x[4]) return f.restaura;
          if (m === 'DELETE') { e.apagou = (e.apagou || 0) + 1; return {}; }
        }
        const r = await fetch(p, { method: m, headers: b !== undefined ? { 'Content-Type': 'application/json' } : undefined, body: b !== undefined ? JSON.stringify(b) : undefined });
        const d = await r.json().catch(() => null);
        if (!r.ok) throw Object.assign(new Error((d && d.error) || 'Erro'), { status: r.status, data: d });
        return d;
      };
      window.arq = (nome, n = 8, type = '') => new File(['x'.repeat(n)], nome, { type });
      window.trava = (v) => Object.defineProperty(navigator, 'wakeLock', { value: v, configurable: true });
      return true""")

    # -- o Importar: o arquivo que não é backup, cancelar no Trocar, a conexão que oscila, parar no meio, só fotos, trocar
    r.eq(await js("""const res = [];
        window.INV_BACKEND = BACK;
        T.importFiles([new Blob(['x'], { type: 'text/plain' })]); await dorme(80); res.push(ultimo());
        T.importFiles([arq('notas.txt'), arq('b.zip')]); await dorme(80); res.push(ultimo());
        // um só, com o inventário: Cancelar no Trocar o inventário atual (e a tela sem a trava de tela)
        trava(undefined);
        ENVIO = { arquivos: { 'casa.json': { info: { hasData: true, items: 3, rooms: 2 } } } };
        const p1 = T.importFiles([arq('casa.json', 8, 'application/json')]); await dorme(250); await resp('0'); await p1; await dorme(100);
        res.push(ultimo(), ENVIO.apagou, abertas());
        // dois arquivos: o 409 com o recebido, a conexão que oscila uma vez, só fotos; o segundo falha (o que chegou fica)
        trava({ request: async () => ({ release: async () => { throw new Error('x'); } }) });
        ENVIO = { arquivos: {
          'parte1.zip': { falhas: [Object.assign(new Error('Já tinha'), { status: 409, data: { received: 4 } }), Object.assign(new Error('Oscilou'), { status: 500 })],
            info: { hasData: false }, restaura: { photosAdded: 2 } },
          'parte2.zip': { falhas: [Object.assign(new Error('Arquivo grande demais'), { status: 413 })] } } };
        const p2 = T.importFiles([arq('parte2.zip'), arq('parte1.zip')]); await dorme(400); res.push(document.querySelector('dialog[open] [data-st]').textContent);
        await p2; await dorme(150); res.push(ultimo(), abertas());
        // parar no meio: Continuar e depois Cancelar importação
        trava({ request: async () => { throw new Error('sem trava'); } });
        ENVIO = { arquivos: { 'lento.zip': { devagar: 150, info: { hasData: false }, restaura: {} } } };
        const p3 = T.importFiles([arq('lento.zip', 40)]); await dorme(200);
        await clica('[data-x]', 60); await resp('0'); await dorme(100); res.push(abertas());
        await clica('[data-x]', 60); await resp('1'); await p3; await dorme(150); res.push(ultimo(), abertas());
        // trocar o inventário (sem trocar de verdade: o restaurar é de mentira), de fora do Agora
        trava(undefined);
        location.hash = '#/mais'; await dorme(300);
        ENVIO = { arquivos: { 'nova.json': { info: { hasData: true, items: 3, rooms: 2 }, restaura: { replaced: true, items: 3, rooms: 2, photosAdded: 1 } } } };
        const p4 = T.importFiles([arq('nova.json')]); await dorme(250); await resp('1'); await p4; await dorme(900); res.push(ultimo(), location.hash);
        ENVIO = { arquivos: { 'outra.json': { info: { hasData: true, items: 1, rooms: 1 }, restaura: { replaced: true, items: 1, rooms: 1 } } } };
        const p5 = T.importFiles([arq('outra.json')]); await dorme(250); await resp('1'); await p5; await dorme(900); res.push(ultimo());
        // só fotos, que já estavam
        ENVIO = { arquivos: { 'fotos.zip': { info: { hasData: false }, restaura: {} } } };
        await T.importFiles([arq('fotos.zip')]); await dorme(900); res.push(ultimo(), location.hash);
        delete window.INV_BACKEND;
        return res"""), ["Este arquivo não é um backup do InventarIA. Escolha o arquivo de um Exportar ou de um backup.",
         "notas.txt não é um backup do InventarIA. Escolha o arquivo de um Exportar ou de um backup.", "Importação cancelada. Nada mudou no inventário.", 1, 0,
         "A conexão oscilou. Tentando de novo…", "Arquivo grande demais", 0, 1, "Importação cancelada. Nada mudou no inventário.", 0,
         "Inventário importado: 3 itens em 2 cômodos, 1 foto", "#/", "Inventário importado: 1 item em 1 cômodo",
         "As fotos desse arquivo já estavam no inventário.", "#/"], "o Importar: o arquivo errado, cancelar, a conexão que oscila, parar no meio, só fotos e trocar")

    # -- a Nova tarefa no ResolvIA: o erro das listas, nenhuma lista, sem nome, a Outra data sem o dia, cada resposta
    r.eq(await js("""const res = [];
        const it = T.D.items[0];
        const err = () => (document.querySelector('dialog[open] [data-err]') || {}).textContent;
        const fecha = async () => { await clica('[data-x]', 200); };
        F('GET', '^api/resolvia/listas$', { __erro: 'ResolvIA fora do ar' }); T.openTarefaNova(it); await dorme(150); res.push(err()); await fecha();
        F('GET', '^api/resolvia/listas$', {}); T.openTarefaNova(it); await dorme(150); res.push(err()); await fecha();
        F('GET', '^api/resolvia/listas$', { listas: [{ id: 'l1', nome: 'Casa Exemplo', cor: '#3366cc', prazo: true }, { id: 'l2', nome: 'Mercado Exemplo', app: true }] });
        const abre = async () => { T.openTarefaNova(it); await dorme(150); return document.querySelector('dialog[open] [data-tn]'); };
        let f = await abre();
        f.tarefa.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true })); await dorme(60); res.push(err());
        f.tarefa.value = 'Trocar o filtro'; f.tarefa.dispatchEvent(new Event('input', { bubbles: true }));
        const outra = f.querySelector('input[name="prazo"][value="outra"]'); outra.checked = true; outra.dispatchEvent(new Event('change', { bubbles: true }));
        outra.click(); await dorme(30);
        const cal = document.querySelector('dialog[open] [data-tn-cal]');
        cal.querySelector('[data-cal="1"]').click(); cal.querySelector('[data-cal-meses]').click(); res.push(cal.querySelectorAll('[data-mes]').length);
        cal.querySelector('[data-cal="-12"]').click(); cal.querySelector('[data-mes]').click(); res.push(cal.querySelectorAll('[data-day]').length > 27);
        cal.hidden = true; await clica('[data-ok]', 80); res.push(err(), !cal.hidden);
        cal.querySelector('[data-day]').click(); res.push(cal.hidden, document.querySelector('dialog[open] [data-outra-l]').textContent.length > 0);
        outra.click(); res.push(!cal.hidden);
        const hoje = f.querySelector('input[name="prazo"][value="0"]'); hoje.checked = true; hoje.dispatchEvent(new Event('change', { bubbles: true }));
        F('POST', '^api/resolvia/tarefa$', { __erro: 'Lista cheia' }); await clica('[data-ok]', 120); res.push(err());
        for (const r of [{ ja_existia: true, tarefa: 'Trocar o filtro', nome_lista: 'Casa Exemplo', ligada: false }, { ja_existia: true, tarefa: 'Trocar o filtro', nome_lista: 'Casa Exemplo' },
                         { ligada: false, nome_lista: 'Mercado Exemplo' }]) {
          F('POST', '^api/resolvia/tarefa$', r); F('GET', '^api/resolvia/tarefas', { tarefas: [] });
          f = await abre(); f.tarefa.value = 'Trocar o filtro';
          const l2 = f.querySelector('input[name="lista"][value="l2"]'); l2.checked = true; l2.dispatchEvent(new Event('change', { bubbles: true }));
          f.requestSubmit(); await dorme(900); res.push(ultimo());
        }
        // o botão inativo (as listas ainda não chegaram)
        F('GET', '^api/resolvia/listas$', async () => { await dorme(400); return { listas: [] }; });
        f = await abre(); f.tarefa.value = 'X'; const inp = document.createElement('input'); f.append(inp);
        inp.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true })); await dorme(30); res.push(abertas());
        await dorme(450); await fecha();
        // o mês sozinho, sem quem escolha
        const d = document.createElement('div'); document.body.append(d); const c = T.calendario(d); c.valor = '2026-03-10'; c.valor = ''; c.abrir(); d.querySelector('[data-day]').click(); res.push(c.valor.length); d.remove();
        Flimpa(); return res"""), ["ResolvIA fora do ar", "Nenhuma lista do ResolvIA aceita tarefa nova.", "Dê um nome à tarefa.", 12, True,
         "Escolha a data.", True, True, True, True, "Lista cheia", "Trocar o filtro já estava em Casa Exemplo. O ResolvIA não respondeu: a ligação com o item vai depois.",
         "Trocar o filtro já estava em Casa Exemplo: agora ligada a este item também", "Tarefa criada em Mercado Exemplo. O ResolvIA não respondeu: a ligação com o item vai depois.", 1, 10],
         "a Nova tarefa: as listas, sem nome, a Outra data, cada resposta do ResolvIA, e o mês sozinho")

    # -- os links do painel: antes dos dados, o Adicionar de um tipo que não há, o cômodo pelo nome, o nome quebrado, a tela
    r.eq(await js("""const res = [];
        location.hash = '#/'; await dorme(300);
        T.S.loaded = false; T.haOpen('/c/sala'); await dorme(100); T.S.loaded = true; await dorme(400); res.push(location.hash);
        T.haOpen('/novo/nao_ha'); await dorme(100); res.push(abertas());
        location.hash = '#/'; await dorme(300);
        T.haOpen('/novo/item'); await dorme(500); res.push(abertas()); await clica('[data-ed="cancel"]', 250);
        T.haOpen('/comodo/%E0%A4'); await dorme(150); T.haOpen('/comodo/COZINHA'); await dorme(300); res.push(location.hash);
        T.haOpen('/comodo/nao-ha'); T.haOpen('/a/b/c/d'); await dorme(150); res.push(location.hash);
        const st = T.S.settings.consumiveis; T.S.settings.consumiveis = false; T.derive(); T.haOpen('/consumiveis'); await dorme(150); res.push(location.hash);
        T.S.settings.consumiveis = st; T.derive();
        location.hash = '#/'; await dorme(300);
        return res"""), ["#/c/sala", 0, 1, "#/c/cozinha", "#/c/cozinha", "#/c/cozinha"], "os links do painel: antes dos dados, um tipo que não há, o cômodo pelo nome e o que não abre")

    # -- as telas com o que quase nunca aparece: o cômodo sem foto e sem nada, o de um item só, os vendidos sem data
    r.eq(await js("""const res = [];
        const S0 = JSON.parse(JSON.stringify({ rooms: T.S.rooms, items: T.S.items, sold: T.S.sold || [] }));
        const txt = () => document.querySelector('#view').textContent.replace(/\\s+/g, ' ');
        T.S.rooms = T.S.rooms.concat([{ id: 'vazio-ex', name: 'Vazio Exemplo', code: 'VZE', order: 98 }, { id: 'um-ex', name: 'Um Exemplo', code: 'UME', order: 99 }]);
        T.S.items = T.S.items.map((x, i) => i === 0 ? { ...x, room: 'um-ex', zone: '', createdAt: '' } : x);
        T.S.items[1] = { ...T.S.items[1], sale: {} }; T.S.items[2] = { ...T.S.items[2], sale: { at: '2026-11-01', price: 80 } };
        T.S.sold = [{ id: 'vd-1', name: 'Vendido Exemplo', soldValue: 10 }, { id: 'vd-2', name: 'Outro Vendido', soldAt: '2026-11-01', soldTs: 5 },
          { id: 'vd-3', name: 'Mais Um Vendido', soldAt: '2026-11-01', soldTs: 9 }, { id: 'vd-4', name: 'Sem Hora', soldAt: '2026-11-01' }];
        T.derive();
        for (const h of ['#/c/vazio-ex', '#/c/um-ex', '#/comodos', '#/relatorio', '#/graficos']) { location.hash = h; await dorme(350); res.push(txt().length > 0); }
        location.hash = '#/c/um-ex'; await dorme(300); res.push(txt().includes('1 item'));
        const rf = document.querySelector('[data-input="room-filter"]'); if (rf) { rf.value = 'zzzz'; rf.dispatchEvent(new Event('input', { bubbles: true })); await dorme(250); res.push(txt().includes('Nada com')); } else res.push('sem o filtro');
        for (const v of ['cat', 'comodo', '']) { T.LS.set('vendas-agrupar', v); location.hash = '#/vendas'; await dorme(100); T.renderView(false); await dorme(250); res.push(document.querySelectorAll('#view .vend-l > li').length); location.hash = '#/'; await dorme(150); }
        // um item só, sem valor e sem data; e os de dois anos (o mês a mês passa de dezembro para janeiro)
        T.S.items = [{ ...S0.items[0], value: 0, createdAt: '' }]; T.S.sold = []; T.derive();
        for (const h of ['#/graficos', '#/relatorio']) { location.hash = h; await dorme(400); res.push(txt().length > 0); }
        T.S.items = S0.items.map((x, i) => ({ ...x, createdAt: i % 2 ? '2025-11-20T10:00:00' : '2026-02-10T10:00:00' })); T.derive();
        for (const h of ['#/graficos', '#/relatorio']) { location.hash = h; await dorme(400); res.push(txt().length > 0); }
        Object.assign(T.S, S0); T.derive(); location.hash = '#/'; await dorme(300); T.renderView(false);
        return res"""), [True, True, True, True, True, True, "sem o filtro", 4, 4, 4, True, True, True, True], "as telas com o cômodo vazio, o de um item, os vendidos sem data, um item só e dois anos")


main("e2e_cob_importar", body)
