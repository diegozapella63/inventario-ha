"""Cobertura da tela (PADROES.md, «Toda mudança», item 3): o que sobrou, cada um com dados que quase nunca aparecem. A
casa sem cômodos, a de um item e um bem, a área dos bens e a dos consumíveis sem nada, o cômodo sem ordem, os
consumíveis sem duração e com a categoria que não existe mais, o Uso da IA quase vazio, a IA sem nenhuma entidade, a
Tabela FIPE com erro e sem o ano, as listas dos sensores e do aviso com a IA e as Novidades desligadas, o movimento
reduzido do aparelho. Tudo muda só na tela (o window.INV_T), nada é gravado; no fim, os dados voltam. Itens inventados."""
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
      window.S0 = JSON.parse(JSON.stringify({ rooms: T.S.rooms, items: T.S.items, sold: T.S.sold || [], settings: T.S.settings }));
      window.volta = () => { T.S.rooms = S0.rooms; T.S.items = S0.items; T.S.sold = S0.sold; T.S.settings = { ...S0.settings }; T.derive(); };
      window.vai = async (h, ms = 350) => { location.hash = h; await dorme(ms); T.renderView(false); await dorme(150); return document.querySelector('#view').textContent.replace(/\\s+/g, ' '); };
      return true""")

    # -- as funções pequenas com o que quase nunca chega
    r.eq(await js("""const res = [];
        const el = document.createElement('input'); el.style.cssText = 'position:fixed;top:-500px'; document.body.append(el);
        res.push(T.recusar(null), T.recusar(el, { matchMedia: () => ({ matches: false }), innerHeight: 900 }), T.recusar(el, { matchMedia: () => ({ matches: false }) }));
        el.style.top = '10px'; el.style.height = '20px'; res.push(T.recusar(el, { innerHeight: 900 })); el.remove();
        res.push(T.imageFiles(undefined).length, T.imageFiles([{ name: 'a.JPG' }, { name: 'semext' }, { name: 'nota.txt' }, { type: 'image/png' }, {}]).length);
        res.push(T.pctDe('-100'), T.pctDe('600'), T.pctDe('20'), T.diasDe('abc'), T.diasDe(null), T.diasDe('+ 30'));
        try { await T.uploadPhoto(new File(['x'], 'nota.txt', { type: 'text/plain' })); } catch (e) { res.push(e.message); }
        try { await T.uploadPhoto(null); } catch (e) { res.push(e.message); }
        T.S.sold = undefined; for (const f of ['desfazerVenda', 'apagarVendido', 'receberVenda']) { try { await T[f]('nao-ha'); } catch (e) { res.push(f + ': ' + e.message); } }
        await dorme(100); res.push(document.querySelectorAll('dialog[open]').length); T.S.sold = S0.sold;
        return res"""), ["", "rolou", "rolou", "", 0, 4, None, None, 20, None, None, 30, "Escolha uma foto em JPG ou PNG.",  # o quarto: a 10 px do alto, já à vista
         "Escolha uma foto em JPG ou PNG.", 0], "as funções pequenas: o campo fora da tela, os arquivos sem tipo, os percentuais, as vendas sem lista")

    # -- o Uso da IA quase vazio, a IA sem entidades, a Tabela FIPE com erro, sem o ano e com o mesmo valor
    r.eq(await js("""const res = [];
        const d = document.createElement('div'); d.setAttribute('data-slot', 'usage'); document.body.append(d);
        T.usageData = null; T.renderUsage(d); res.push(d.textContent.trim());
        T.usageData = { today: { calls: 1 }, days: [{ day: '2026-11-03' }, { day: '2026-11-04', calls: 2, errors: 1 }], week: { calls: 2, quota: 2 }, month: { calls: 3, quota: 1 } };
        T.usageSel = 'nao-ha';
        try { T.renderUsage(d); res.push(d.querySelectorAll('[data-usage-day]').length); } catch (e) { res.push('erro: ' + e.message); }
        T.usageData = null; d.remove();
        const a = document.createElement('div'); document.body.append(a);
        T.renderAiPanel(a, { ready: false, reason: 'no_vision' }); res.push(a.querySelectorAll('option').length);
        T.renderAiPanel(a, { ready: true, entities: [{ id: 'ai_task.exemplo', name: 'IA Exemplo' }], agents: [{ id: 'conversation.exemplo', name: 'Assistente Exemplo' }] });
        res.push(a.querySelectorAll('optgroup').length > 0); a.remove();
        const f = document.createElement('div'); f.setAttribute('data-slot', 'fipe'); document.body.append(f);
        const it = { id: 'fipe-ex', name: 'Carro Exemplo', fipe: '001234-5', fipeYear: 2020, value: 50000 };
        for (const r of [{ erro: 'Código não encontrado' }, {}, { valor: 50000, mes: 'novembro de 2026' }, { valor: 48000 }]) {
          T.IFIPE['fipe-ex'] = { de: '001234-5 2020', ...r }; T.loadItemFipe(it); res.push(f.textContent.replace(/\\s+/g, ' ').trim()); }
        T.IFIPE['fipe-ex'] = { de: '001234-5 2020', erro: 'x' }; T.loadItemFipe({ ...it, fipeYear: '' });
        f.remove(); delete T.IFIPE['fipe-ex'];
        return res"""), ["Sem dados de uso ainda.", 2, 0, True, "001234-5 · 2020 · Código não encontrado",
         "001234-5 · sem o ano 2020 na tabela", "R$ 50.000 · novembro de 2026", "R$ 48.000 · Usar este valor"], "o Uso da IA quase vazio, a IA sem entidades e a Tabela FIPE com erro, sem o ano e com o mesmo valor")

    # -- a casa sem cômodos, a de um item e um bem, as áreas vazias, o cômodo sem ordem, a ordem pelo código
    r.eq(await js("""const res = [];
        const it0 = S0.items[0];
        T.S.rooms = S0.rooms.map((x, i) => i === 1 ? { ...x, order: undefined } : x).concat([{ id: 'bens-ex', name: 'Bens', code: 'BEN', kind: 'bens', order: 900 },
          { id: 'cons-ex', name: 'Consumíveis', code: 'CON', kind: 'consumiveis', order: 901 }]);
        T.derive(); res.push(T.D.bensItems.length, T.D.consItems.length);
        T.S.items = [it0, { ...it0, id: 'bem-ex', name: 'Casa de Praia Exemplo', room: 'bens-ex', cat: 'imoveis', seq: undefined }];
        T.derive(); res.push((await vai('#/')).includes('1 item'));
        // a ordem pelo código: o item de um cômodo que não existe, sem número
        T.S.items = S0.items.slice(0, 4).map((x, i) => i === 1 ? { ...x, room: 'nao-ha', seq: undefined } : i === 2 ? { ...x, seq: undefined } : x); T.derive();
        res.push(T.searchItems({ ord: 'code' }).list.length);
        T.S.rooms = []; T.S.items = []; T.derive(); res.push((await vai('#/')).includes('Novo cômodo'));
        // nenhum tipo: sem os itens da casa e nada nas áreas; depois só consumíveis
        T.S.settings.itens = false; T.derive(); res.push(T.tipoDaBusca({}));
        T.S.settings.consumiveis = true;
        T.S.rooms = [{ id: 'cons-ex', name: 'Consumíveis', code: 'CON', kind: 'consumiveis', order: 901 }];
        T.S.items = [{ id: 'c1', room: 'cons-ex', name: 'Pilha Exemplo', cat: 'c-outros', dur: 30, durAt: '2026-11-01T10:00:00' }, { id: 'c2', room: 'cons-ex', name: 'Creme Exemplo', cat: 'c-nao-ha' },
          { id: 'c3', room: 'cons-ex', name: 'Álcool Exemplo', cat: 'c-nao-ha' }];
        T.derive(); res.push(T.tipoDaBusca({}));
        T.SEL = new Set(['c1', 'sumiu']); T.SEL_TELA = 'cons';
        for (const v of ['vence', 'cat']) { T.LS.set('cons-agrupar', v); res.push((await vai('#/consumiveis')).includes('Creme Exemplo')); }
        T.SEL = null; T.SEL_TELA = '';
        volta(); await vai('#/');
        return res"""), [0, 0, True, 4, False, "casa", "consumiveis", True, True], "a casa sem cômodos, a de um item e um bem, as áreas vazias, a ordem pelo código e os consumíveis sem duração")

    # -- os sensores e o aviso das Novidades com as Novidades desligadas, a hora fora da lista, ninguém escolhido
    r.eq(await js("""const res = [];
        Object.assign(T.S.settings, { ha_sensors: true, ai: true, news: false, garantia: false }); T.derive();
        res.push((await vai('#/config', 600)).includes('Sensores no Home Assistant'), document.querySelectorAll('.sensor-row').length);
        // 1.192.0: sem a IA, sem os consumíveis e sem a garantia, nenhum sensor: o cartão some
        Object.assign(T.S.settings, { ai: false }); T.derive();
        res.push((await vai('#/config', 600)).includes('Sensores no Home Assistant'));
        Object.assign(T.S.settings, { ai: true, garantia: true }); T.derive();
        Object.assign(T.S.settings, { ai: true, news: true, news_hora: '10:15', news_para: undefined, news_aviso: true, news_every: 7 }); T.derive();
        const t = await vai('#/config/opcoes', 600); res.push(t.includes('10:15'));
        volta(); await vai('#/');
        return res"""), [True, 1, False, True], "os sensores e o aviso das Novidades com o que vem faltando")

    # -- o movimento reduzido do aparelho e a tela sem animação: a troca de tela sem o deslizar
    await pg.emulate_media(reduced_motion="reduce")
    r.eq(await js("""const res = [];
        res.push((await vai('#/mais')).length > 0, (await vai('#/')).length > 0);
        return res"""), [True, True], "o movimento reduzido: a troca de tela sem animação")
    await pg.emulate_media(reduced_motion="no-preference")
    r.eq(await js("""const an = HTMLElement.prototype.animate; HTMLElement.prototype.animate = undefined;
        const res = [(await vai('#/mais')).length > 0, (await vai('#/')).length > 0]; HTMLElement.prototype.animate = an; return res"""),
         [True, True], "a tela sem o animate: a troca de tela sem animação")


main("e2e_cob_restos", body)
