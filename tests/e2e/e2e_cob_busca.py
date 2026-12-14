"""Cobertura da tela (PADROES.md, «Toda mudança», item 3): o Buscar e o Selecionar › Alterar, com o que quase nunca
acontece. Pelo Run.por_dentro (o window.INV_T) e a API trocada por dentro só para os erros (o window.F): os grupos da
busca de cada jeito, o Filtros fechado, as ordens, o segurar o dedo numa linha, e o Alterar dos itens da casa (o cômodo,
a zona Outra, a venda), dos bens (o Tipo e a Garantia até na Outra data) e dos consumíveis (a categoria, o cômodo onde é
usado e os dias), com o Nada mudou, o erro e o Desfazer. Itens inventados."""
from e2e_lib import INV_FAKE, main


async def body(r, p):
    r.start(search=False)
    r.app.request("PUT", "api/settings", {"consumiveis": True, "cons_comodo": True, "zones": True})
    st, _, area = r.app.request("POST", "api/rooms", {"kind": "bens"})
    for nome, cat in (("Carro Exemplo", "veiculos"), ("Apartamento Exemplo", "imoveis"), ("Barco Exemplo", "outros")):
        r.app.request("POST", "api/items", {"room": area["room"]["id"], "name": nome, "cat": cat, "value": 1000})
    st, _, cons = r.app.request("POST", "api/rooms", {"kind": "consumiveis"})
    sala = r.data()["rooms"][0]["id"]
    for nome, extra in (("Detergente Exemplo", {"dur": 30, "usedIn": [sala]}), ("Sabão Exemplo", {"dur": 15}), ("Esponja Exemplo", {}),
                        ("Pano Exemplo", {})):
        r.app.request("POST", "api/items", {"room": cons["room"]["id"], "name": nome, **extra})
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "dark", sem_csp=True)
    await r.por_dentro(pg, "#/buscar", ".sbar")
    r.check(await pg.evaluate(INV_FAKE), "a API trocada por dentro")

    async def js(expr, arg=None):
        return await pg.evaluate(f"async (arg) => {{ const T = window.INV_T; {expr} }}", arg)

    await js("""
      const casa = T.D.items.filter((i) => !T.isArea(i.room));
      window.B = { a: casa[0].id, b: casa.find((i) => i.room !== casa[0].room).id, sala: T.D.rooms[0].id, outro: T.D.rooms[1].id,
        carro: T.D.bensItems.find((i) => i.cat === 'veiculos').id, apto: T.D.bensItems.find((i) => i.cat === 'imoveis').id,
        barco: T.D.bensItems.find((i) => i.cat === 'outros').id,
        det: T.D.consItems.find((i) => i.name.startsWith('Detergente')).id, sab: T.D.consItems.find((i) => i.name.startsWith('Sabão')).id,
        esp: T.D.consItems.find((i) => i.name.startsWith('Esponja')).id, pano: T.D.consItems.find((i) => i.name.startsWith('Pano')).id };
      window.its = (...ids) => ids.map((id) => T.D.itemById.get(id));
      // espera os pedidos terminarem (no lugar de um tempo fixo: no CI um pedido passa de 600 ms)
      const req = T.API.req; window.__P = 0;
      T.API.req = async (...a) => { window.__P++; try { return await req(...a); } finally { window.__P--; } };
      window.quieto = async (max = 8000) => { const t0 = Date.now(); await dorme(30); while (window.__P > 0 && Date.now() - t0 < max) await dorme(20); await dorme(80); };
      return true""")

    # -- os grupos da busca
    r.eq(await js("""const res = [], g = (q, como) => { T.LS.set('busca-agrupar', como); return T.gruposDaBusca(q, T.searchItems(q).list).map((x) => x.k); };
        const c1 = g({ tipo: 'consumiveis' }, 'comodo'); res.push(c1.includes('r:' + B.sala), c1.includes('r:'));
        const c2 = g({}, 'comodo'); res.push(c2.includes('a:cons'), c2.includes('a:bens'));
        res.push(g({ tipo: 'consumiveis' }, 'cat').length > 0, g({ tipo: 'casa' }, 'cat').length > 0);
        const t = g({}, 'tipo'); res.push(t.includes('veiculos'), t.includes('outros'), t.includes('consumiveis'), t.includes('casa'));
        T.S.items.find((i) => i.id === B.esp).cat = 'nao-existe'; T.S.items.find((i) => i.id === B.a).cat = 'nao-existe'; T.derive();
        res.push(g({ tipo: 'consumiveis' }, 'cat').includes('c-outros'), g({ tipo: 'casa' }, 'cat').includes('outros'));
        T.LS.set('busca-agrupar', ''); return res"""), [True, True, True, True, True, True, True, True, True, True, True, True],
         "gruposDaBusca: por cômodo (o consumível usado num cômodo e o sem cômodo), por categoria (com Outros) e por tipo")
    r.eq(await js("""const res = [], TIPOS = T.tipos();
        res.push(T.filtrosVal({ room: 'nao-ha', cat: 'nao-ha' }, TIPOS, 'xx', T.filtrosDe('')).includes(TIPOS[0][1]));
        res.push(T.filtrosVal({ room: B.sala }, TIPOS, '', T.filtrosDe('')).includes(T.D.roomById.get(B.sala).name));
        res.push(T.filtrosVal({ cat: 'c-outros' }, TIPOS, 'consumiveis', T.filtrosDe('consumiveis')).includes('Outros'));
        res.push(T.filtrosVal({}, [], '', { room: false, cats: [] }).includes('Todos os itens'));
        return res"""), [True, True, True, True], "filtrosVal: o tipo que não há, o cômodo, a categoria e nada")
    r.eq(await js("""const res = [];
        res.push(T.searchItems({ tipo: 'consumiveis', cat: 'c-outros' }).list.length > 0, T.searchItems({ tipo: 'casa', cat: 'outros' }).list.length > 0);
        for (const ord of ['code', 'new', 'az', 'valasc', 'val', 'rel', 'xx']) res.push(T.searchItems({ ord, q: ord === 'rel' ? 'exemplo' : '' }).list.length > 0);
        return res"""), [True, True, True, True, True, True, True, True, True], "searchItems: a categoria dos consumíveis e da casa, as ordens")
    r.eq(await js("""const res = [];
        T.LS.set('busca-agrupar', 'tipo'); T.base.q = { tipo: 'consumiveis' }; T.LS.set('busca-agrupar', 'comodo');
        res.push(T.resultsHtml({ tipo: 'consumiveis' }).includes('consumíveis'));
        T.LS.set('busca-agrupar', ''); return res"""), [True], "resultsHtml: um grupo só de consumíveis diz consumíveis")

    # -- segurar o dedo numa linha, sair do Selecionar
    r.eq(await js("""const res = [];
        location.hash = '#/buscar'; await dorme(200); T.renderView(false); await dorme(50);
        const vib = navigator.vibrate; navigator.vibrate = () => { throw new Error('x'); };
        document.querySelector('.sbar').dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true })); res.push(!T.SEL);
        const row = document.querySelector('#results .irow'); row.dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true })); await dorme(50); res.push(!!T.SEL);
        row.dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true })); res.push(T.SEL.size);
        navigator.vibrate = vib;
        T.selEnd(); await dorme(300); res.push(T.SEL);
        T.SEL = new Set([B.a]); T.selEnd(); res.push(T.SEL);
        location.hash = '#/mais'; await dorme(200);
        document.querySelector('#view').dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true })); res.push(T.SEL);
        T.updateSearch({ ord: 'rel', q: '' }); res.push(T.base.q && T.base.q.ord);
        return res"""), [True, True, 1, None, None, None, None], "o segurar numa linha (com o vibrar que falha), o selEnd e o updateSearch")

    # -- o Alterar dos itens da casa
    r.eq(await js("""Flimpa(); location.hash = '#/buscar'; await dorme(200); const res = [];
        T.SEL = new Set(); T.SEL_TELA = 'vendas'; res.push(T.selEdit());
        T.SEL = new Set([B.carro, B.det]); T.SEL_TELA = 'search'; T.selEdit(); res.push(!topo());
        T.SEL = new Set([B.a, B.b]); T.selEdit(); await dorme(60); const d = topo();
        const room = d.querySelector('input[name="bk-room"][value="' + B.outro + '"]'); room.checked = true; room.dispatchEvent(new Event('change', { bubbles: true }));
        res.push(d.querySelector('#bk-help').hidden);
        const outra = d.querySelector('input[name="bk-zone"][value="__outra__"]'); outra.checked = true; outra.dispatchEvent(new Event('change', { bubbles: true })); await dorme(20);
        res.push(d.querySelector('#bk-zone-new').hidden, d.querySelector('[data-ok]').disabled);
        d.querySelector('#bk-zone-new').value = 'Canto Exemplo'; d.querySelector('#bk-zone-new').dispatchEvent(new Event('input', { bubbles: true })); res.push(d.querySelector('[data-ok]').disabled);
        const venda = d.querySelector('input[name="bk-venda"][value="sim"]'); venda.checked = true; venda.dispatchEvent(new Event('change', { bubbles: true }));
        F('POST', '^api/items/bulk$', { __erro: 'Não alterou os itens' }); await clica('[data-ok]', 0); await quieto(); res.push(ultimo());
        Flimpa(); d.querySelector('form[data-bk]').dispatchEvent(new Event('submit', { cancelable: true })); await quieto(); res.push(ultimo(), T.D.itemById.get(B.a).room === B.outro);
        F('POST', '^api/items/bulk$', { __erro: 'Não desfez os itens' }); await acao(0); await quieto(); res.push(ultimo());
        Flimpa(); await acao(0);
        T.SEL = new Set([B.a]); T.selEdit(); await dorme(60);
        const z = topo().querySelector('input[name="bk-venda"][value="sim"]'); z.checked = true; z.dispatchEvent(new Event('change', { bubbles: true }));
        await clica('[data-ok]', 0); await quieto(); res.push(ultimo());
        T.SEL = new Set([B.a]); T.selEdit(); await dorme(60);
        const v = topo().querySelector('input[name="bk-venda"][value="nao"]'); v.checked = true; v.dispatchEvent(new Event('change', { bubbles: true }));
        await clica('[data-ok]', 0); await quieto(); await acao(0); await quieto(); res.push(window.__H.filter((h) => h.includes('bulk')).length);
        T.SEL = new Set([B.a]); T.selEdit(); await dorme(60); await clica('[data-x]', 400); res.push(!topo());
        T.SEL = null; return res"""),
         [None, True, False, False, True, False, "Não alterou os itens", "2 itens alterados", True, "Não desfez os itens", "Nada mudou.", 2, True],
         "o Alterar dos itens: só áreas, o cômodo, a zona Outra, a venda, o erro, o Desfazer e o Nada mudou")

    # -- o Alterar dos bens
    r.eq(await js("""Flimpa(); const res = [];
        T.SEL = new Set([B.carro, B.barco]); T.SEL_TELA = 'bens'; T.selEdit(); await dorme(60); let d = topo();
        const o = d.querySelector('input[name="bk-tipo"][value="outro"]'); o.checked = true; o.dispatchEvent(new Event('change', { bubbles: true }));
        const g = d.querySelector('input[name="bk-gar"][value="outra"]'); g.checked = true; g.dispatchEvent(new Event('change', { bubbles: true })); await dorme(30);
        res.push(d.querySelector('[data-ok]').disabled);
        const dia = d.querySelector('[data-gar-cal] .tcal-d:not([disabled])'); dia.click(); await dorme(30); res.push(d.querySelector('[data-ok]').disabled);
        const g1 = d.querySelector('input[name="bk-gar"][value="12"]'); g1.checked = true; g1.dispatchEvent(new Event('change', { bubbles: true }));
        g.checked = true; g.dispatchEvent(new Event('change', { bubbles: true }));
        F('POST', '^api/items/bulk$', { __erro: 'Não alterou os bens' }); await clica('[data-ok]', 0); await quieto(); res.push(ultimo());
        Flimpa(); d.querySelector('form[data-bk]').dispatchEvent(new Event('submit', { cancelable: true })); await quieto(); res.push(ultimo());
        F('POST', '^api/items/bulk$', { __erro: 'Não desfez os bens' }); await acao(0); await quieto(); res.push(ultimo());
        Flimpa();
        T.SEL = new Set([B.barco]); T.selEdit(); await dorme(60); d = topo();
        const o2 = d.querySelector('input[name="bk-tipo"][value="outro"]'); o2.checked = true; o2.dispatchEvent(new Event('change', { bubbles: true }));
        await clica('[data-ok]', 0); await quieto(); res.push(ultimo());
        T.SEL = new Set([B.apto]); T.selEdit(); await dorme(60); d = topo();
        const g2 = d.querySelector('input[name="bk-gar"][value=""]'); g2.checked = true; g2.dispatchEvent(new Event('change', { bubbles: true }));
        const t2 = d.querySelector('input[name="bk-tipo"][value="veiculos"]'); t2.checked = true; t2.dispatchEvent(new Event('change', { bubbles: true }));
        await clica('[data-ok]', 0); await quieto(); await acao(0); await quieto(); res.push(window.__H.filter((h) => h.includes('bulk')).length);
        T.SEL = new Set([B.apto]); T.selEdit(); await dorme(60); await clica('[data-x]', 400);
        const ga = T.S.settings.garantia; T.S.settings.garantia = false; T.SEL = new Set([B.apto]); T.selEdit(); await dorme(60);
        res.push(!topo().querySelector('[data-f="gar"]')); await clica('[data-x]', 400); T.S.settings.garantia = ga;
        T.SEL = null; return res"""),
         [True, False, "Não alterou os bens", "2 bens alterados", "Não desfez os bens", "Nada mudou.", 2, True],
         "o Alterar dos bens: o Outro, a Outra data, o erro, o Desfazer, o Nada mudou e sem a Garantia")

    # -- o Alterar dos consumíveis
    r.eq(await js("""Flimpa(); const res = [];
        T.SEL = new Set([B.det, B.sab, B.esp]); T.SEL_TELA = 'cons'; T.selEdit(); await dorme(60); let d = topo();
        res.push(d.textContent.includes('Um sem duração'));
        const o = d.querySelector('#bk-dur-n'), ok = d.querySelector('[data-ok]');
        o.value = 'xx'; o.dispatchEvent(new Event('input', { bubbles: true })); res.push(o.getAttribute('aria-invalid'), ok.disabled);
        o.value = ''; o.dispatchEvent(new Event('input', { bubbles: true })); res.push(d.querySelector('input[name="bk-dur"]').checked, ok.disabled);
        o.value = '+5'; o.dispatchEvent(new Event('input', { bubbles: true })); res.push(ok.disabled);
        const s = d.querySelector('input[name="bk-dur"][value="7"]'); s.checked = true; s.dispatchEvent(new Event('change', { bubbles: true })); res.push(o.value);
        const u = d.querySelector('input[name="bk-usado"][value=""]'); u.checked = true; u.dispatchEvent(new Event('change', { bubbles: true }));
        F('POST', '^api/items/bulk$', { __erro: 'Não alterou os consumíveis' }); await clica('[data-ok]', 0); await quieto(); res.push(ultimo());
        Flimpa(); d.querySelector('form[data-bk]').dispatchEvent(new Event('submit', { cancelable: true })); await quieto(); res.push(ultimo());
        F('POST', '^api/items/bulk$', { __erro: 'Não desfez os consumíveis' }); await acao(0); await quieto(); res.push(ultimo());
        Flimpa();
        T.SEL = new Set([B.esp, B.pano]); T.selEdit(); await dorme(60); d = topo(); res.push(!d.querySelector('[data-f="dur"]'));
        const u2 = d.querySelector('input[name="bk-usado"][value="' + B.sala + '"]'); u2.checked = true; u2.dispatchEvent(new Event('change', { bubbles: true }));
        await clica('[data-ok]', 0); await quieto(); await acao(0); await quieto(); res.push(window.__H.filter((h) => h.includes('bulk')).length);
        T.SEL = new Set([B.esp, B.pano, B.det]); T.selEdit(); await dorme(60); d = topo(); res.push(d.textContent.includes('2 sem duração'));
        await clica('[data-x]', 400);
        T.SEL = new Set([B.det]); T.selEdit(); await dorme(60); d = topo();
        const u3 = d.querySelector('input[name="bk-usado"][value=""]'); u3.checked = true; u3.dispatchEvent(new Event('change', { bubbles: true }));
        await clica('[data-ok]', 0); await quieto(); res.push(ultimo());
        T.SEL = new Set([B.det]); T.selEdit(); await dorme(60); await clica('[data-x]', 400);
        T.SEL = null; return res"""),
         [True, "true", True, True, True, False, "", "Não alterou os consumíveis", "2 consumíveis alterados", "Não desfez os consumíveis", True, 2, True,
          "Nada mudou."],
         "o Alterar dos consumíveis: os sem duração, o Outro, o atalho, o Nenhum, o erro, o Desfazer e o Nada mudou")

    await ctx.close()
    await b.close()


main("cob_busca", body)
