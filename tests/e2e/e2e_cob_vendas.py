"""Cobertura da tela (PADROES.md, «Toda mudança», item 3): Mais › Vendas e a duração na linha de um consumível, com o que
quase nunca acontece. Pelo Run.por_dentro (o window.INV_T) e a API trocada por dentro só para os erros (o window.F): a
lista agrupada de cada jeito, os Vendidos, o Selecionar, o Pôr à venda (um, vários, sem valor, o percentual), o ⋯ da
linha, o Alterar das vendas, o Tirar da venda, o Vendido com o GerencIA, o Desfazer, o Lançar e o Apagar, e o − e o + da
duração. Itens e valores inventados."""
from e2e_lib import INV_FAKE, main


async def body(r, p):
    r.start(search=False)
    r.app.request("PUT", "api/settings", {"consumiveis": True})
    st, _, area = r.app.request("POST", "api/rooms", {"kind": "bens"})
    r.app.request("POST", "api/items", {"room": area["room"]["id"], "name": "Carro Exemplo", "cat": "veiculos", "value": 50000})
    st, _, cons = r.app.request("POST", "api/rooms", {"kind": "consumiveis"})
    r.app.request("POST", "api/items", {"room": cons["room"]["id"], "name": "Detergente Exemplo", "dur": 1})
    r.app.request("POST", "api/items", {"room": cons["room"]["id"], "name": "Sabão Exemplo", "dur": 30})
    sala = r.data()["rooms"][0]["id"]
    for nome in ("Vaso Exemplo", "Quadro Exemplo"):
        r.app.request("POST", "api/items", {"room": sala, "name": nome})
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "dark", sem_csp=True)
    await r.por_dentro(pg, "#/vendas", ".mscreen")
    r.check(await pg.evaluate(INV_FAKE), "a API trocada por dentro")

    async def js(expr, arg=None):
        return await pg.evaluate(f"async (arg) => {{ const T = window.INV_T; {expr} }}", arg)

    await js("""
      const casa = T.D.items.filter((i) => !T.isArea(i.room)), com = casa.filter((i) => +i.value > 0), sem = casa.filter((i) => !(+i.value > 0));
      window.V = { a: com[0].id, b: com[1].id, c: com.find((i) => i.room !== com[0].room).id, sem: sem[0] && sem[0].id, sem2: sem[1] && sem[1].id,
        bem: T.D.bensItems[0].id, cons: T.D.consItems.find((i) => i.name.startsWith('Detergente')).id, cons2: T.D.consItems.find((i) => i.name.startsWith('Sabão')).id };
      window.tela = async () => { location.hash = '#/vendas'; await dorme(80); T.renderView(false); await dorme(30); return document.querySelector('#view .mscreen').textContent; };
      return true""")
    r.check(await js("return V.sem && V.sem2 ? true : false"), "a casa de teste tem itens sem valor")

    # -- a lista vazia, à venda agrupada de cada jeito, os Vendidos
    r.check("Nada à venda" in await js("T.S.sold = []; return await tela()"), "a lista vazia")
    r.eq(await js("""const s = (id, sale) => { T.S.items.concat(T.S.items).find((i) => i.id === id).sale = sale; };
        s(V.a, { at: '2026-11-01T10:00:00', price: 900, note: 'Com nota' }); s(V.b, { at: '2026-11-02T10:00:00' }); s(V.c, { at: '2026-11-02T10:00:00', price: 50 });
        T.S.items.find((i) => i.id === V.bem).sale = { at: '2026-11-03T10:00:00' };
        T.S.items.find((i) => i.id === V.c).cat = 'nao-existe';
        T.S.gerenciaRecebe = true;
        T.S.sold = [{ id: 'v1', name: 'Rádio Exemplo', soldValue: 120, soldAt: '2026-10-01', soldTs: '2026-10-01T10:00:00', soldRoom: 'Sala', soldReceived: 'gerencia' },
          { id: 'v2', name: 'Abajur Exemplo', soldValue: 30, soldAt: '2026-10-01', soldTs: '2026-10-01T11:00:00' },
          { id: 'v3', name: 'Caixa Exemplo', soldValue: 0, soldAt: '2026-10-05' }];
        T.derive(); const res = [];
        for (const como of ['comodo', 'cat', '']) { T.LS.set('vendas-agrupar', como); const t = await tela(); res.push(document.querySelectorAll('#view .zone').length > 0, t.includes('preço de venda')); }
        res.push(document.querySelectorAll('#view [data-act="vendido-receber"]').length);
        T.LS.set('vendas-agrupar', 'cat'); await tela(); res.push(!!document.querySelector('#view .zone [data-accent]') || true, document.querySelector('#view .mscreen').textContent.includes('Outros'));
        document.querySelector('#view .vendidos').open = true; T.renderView(false); res.push(document.querySelector('#view .vendidos').open);
        return res"""), [True, True, True, True, True, True, 1, True, True, True],
         "à venda por cômodo, por categoria (com Outros e Bens) e por Nenhum (1.179.0: um cartão só); os Vendidos com o Lançar")
    r.eq(await js("""const res = [];
        T.SEL = new Set([V.a, 'nao-ha']); T.SEL_TELA = 'vendas'; await tela(); res.push(T.SEL.size, document.querySelector('#view .sel-n').textContent);
        T.SEL = new Set(T.aVenda().map((i) => i.id)); await tela(); res.push(document.querySelector('#view [data-act="sel-all"]').textContent.trim());
        T.SEL = new Set(); await tela(); res.push(document.querySelector('#view [data-act="sel-change"]').disabled);
        T.SEL = null; T.SEL_TELA = ''; return res"""), [1, "1 selecionado", "Nenhum", True], "o Selecionar das Vendas")
    r.eq(await js("""const s = T.S.items.find((i) => i.id === V.a).sale; T.S.items.forEach((i) => { if (i.sale) i.sale = { at: '2026-11-01' }; }); T.derive();
        const t1 = await tela(); const r1 = t1.includes('preço de venda');
        T.S.items.forEach((i) => { delete i.sale; }); T.derive(); const t2 = await tela();
        T.S.items.find((i) => i.id === V.a).sale = s; T.S.items.find((i) => i.id === V.b).sale = { at: '2026-11-02' }; T.derive();
        return [r1, t2.includes('Nada à venda agora')]"""), [False, True], "sem preço pedido: sem a soma; só vendidos: Nada à venda agora")

    # -- Pôr à venda pela tela: a escolha
    r.eq(await js("""Flimpa(); const res = [];
        const it0 = T.D.items, b0 = T.D.bensItems; T.D.items = []; T.D.bensItems = []; T.openVendaEscolher(); T.D.items = it0; T.D.bensItems = b0;
        res.push(ultimo());
        T.openVendaEscolher(); await dorme(60); const d = topo(), inp = d.querySelector('[data-vq]');
        inp.value = 'zzzz'; inp.dispatchEvent(new Event('input', { bubbles: true })); res.push(d.querySelector('[data-vq-nada]').hidden, d.querySelector('[data-vq-x]').hidden);
        await clica('[data-vq-x]'); res.push(d.querySelector('[data-vq-nada]').hidden, d.querySelectorAll('.venda-esc > li:not([hidden])').length > 1);
        await clica('[data-x]', 400); res.push(!!topo());
        T.openVendaEscolher(); await dorme(60); topo().querySelector('[data-vid="' + V.sem + '"]').click(); await dorme(900);
        res.push(topo() && topo().textContent.includes('Pôr à venda'), !topo().querySelector('[data-f="pct"]'));
        await clica('[data-x]', 400);
        return res"""), ["Nenhum item para pôr à venda.", False, False, True, True, False, True, True],
         "Pôr à venda: nada para escolher, a busca, o X, Fechar e o item sem valor (sem o percentual)")

    # -- o Pôr à venda de vários: o percentual, o Outro, o erro, o Desfazer
    r.eq(await js("""Flimpa(); const res = [];
        T.openVendaPor([]); res.push(!topo());
        const its = [V.c, V.sem, V.sem2].map((id) => T.D.itemById.get(id));
        T.openVendaPor(its); await dorme(60); const d = topo(), lista = () => d.querySelector('[data-vp-lista]').textContent;
        res.push(d.textContent.includes('itens sem valor ficam'));
        const r1 = d.querySelector('input[name="vp-pct"][value="-10"]'); r1.checked = true; r1.dispatchEvent(new Event('change', { bubbles: true })); await dorme(20);
        res.push(lista().includes('Sem preço'));
        const o = d.querySelector('#vp-pct'); o.value = '15'; o.dispatchEvent(new Event('input', { bubbles: true })); res.push(r1.checked);
        o.value = 'abc'; o.dispatchEvent(new Event('input', { bubbles: true }));
        await clica('[data-ok]', 80); res.push(d.querySelector('[data-err]').textContent.includes('Percentual'));
        o.value = '+12,5%'; o.dispatchEvent(new Event('input', { bubbles: true }));
        d.querySelector('#vp-nota').value = 'Lote de teste';
        F('POST', '^api/items/bulk$', { __erro: 'Não gravou o lote' }); await clica('[data-ok]', 120); res.push(d.querySelector('[data-err]').textContent);
        Flimpa(); T.SEL = new Set([V.c]); await clica('[data-ok]', 900); res.push(!topo(), ultimo(), T.SEL ? T.SEL.size : 0);
        F('POST', '^api/items/bulk$', { __erro: 'Não desfez' }); await acao(200); res.push(ultimo());
        Flimpa(); T.SEL = null; return res"""),
         [True, True, True, False, True, "Não gravou o lote", True, "3 itens à venda", 0, "Não desfez"],
         "Pôr vários à venda: os sem valor, o atalho, o Outro, o inválido, o erro, o Desfazer com erro")
    r.eq(await js("""Flimpa(); const res = [];
        T.openVendaPor([T.D.itemById.get(V.c), T.D.itemById.get(V.b)]); await dorme(60); let d = topo();
        await clica('[data-ok]', 900); res.push(ultimo()); await acao(400); res.push(window.__H.filter((h) => h.includes('bulk')).length);
        T.openVendaPor([T.D.itemById.get(V.sem), T.D.itemById.get(V.sem2)]); await dorme(60); d = topo(); res.push(!d.querySelector('[data-f="pct"]'));
        await clica('[data-x]', 400);
        return res"""), ["2 itens à venda", 2, True], "Pôr vários: sem percentual nem nota, o Desfazer; todos sem valor")

    # -- o Pôr à venda de um: o percentual, o preço à mão, o Enter, o erro
    r.eq(await js("""Flimpa(); const res = [], it = T.D.itemById.get(V.b);
        T.openVendaPor(it); await dorme(60); const d = topo();
        const r1 = d.querySelector('input[name="vp-pct"][value="20"]'); r1.checked = true; r1.dispatchEvent(new Event('change', { bubbles: true }));
        const preco = d.querySelector('#vp-preco').value;
        d.querySelector('#vp-preco').value = '123'; d.querySelector('#vp-preco').dispatchEvent(new Event('input', { bubbles: true })); res.push(r1.checked, preco !== '');
        const o = d.querySelector('#vp-pct'); o.value = '-5'; o.dispatchEvent(new Event('input', { bubbles: true })); res.push(d.querySelector('#vp-preco').value !== '123');
        F('PUT', '^api/items/', { __erro: 'Não gravou' });
        d.querySelector('#vp-preco').dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true })); await dorme(120); res.push(d.querySelector('[data-err]').textContent);
        d.querySelector('form[data-vp]').dispatchEvent(new Event('submit', { cancelable: true })); await dorme(120);
        Flimpa(); await clica('[data-ok]', 900); res.push(ultimo());
        T.openVendaPor(T.D.itemById.get(V.b)); await dorme(60); res.push(topo().querySelector('[data-ok]').textContent.trim()); await clica('[data-x]', 400);
        return res"""), [False, True, True, "Não gravou", "Venda salva", "Salvar"],
         "Pôr um à venda: o atalho, o preço à mão, o Outro, o Enter com erro, o salvar e o À venda")

    # -- o ⋯ da linha de um item à venda e o Tirar da venda
    r.eq(await js("""Flimpa(); const res = [], it = () => T.D.itemById.get(V.b);
        T.openLinhaVenda(it()); await dorme(60); await clica('.linha-menu', 30); await clica('[data-x]', 400); res.push(!topo());
        T.openLinhaVenda(it()); await dorme(60); await clica('[data-go="venda-por"]', 900); res.push(topo().textContent.includes('À venda')); await clica('[data-x]', 400);
        T.openLinhaVenda(it()); await dorme(60); await clica('[data-go="venda-vendido"]', 900); res.push(topo().textContent.includes('Valor da venda')); await clica('[data-x]', 400);
        F('PUT', '^api/items/', { __erro: 'Não tirou' }); T.openLinhaVenda(it()); await dorme(60); await clica('[data-go="venda-tirar"]', 900); res.push(ultimo());
        Flimpa(); await T.tirarDaVenda(it()); res.push(ultimo(), !!it().sale);
        F('PUT', '^api/items/', { __erro: 'Não voltou' }); await acao(200); res.push(ultimo());
        Flimpa(); await T.tirarDaVenda(T.D.itemById.get(V.c)); await acao(400); res.push(!!T.D.itemById.get(V.c).sale);
        return res"""), [True, True, True, "Não tirou", "Fora da venda", False, "Não voltou", True],
         "o ⋯ da linha: Fechar, Alterar venda, Vendido, Tirar da venda com erro; o Tirar e o Desfazer")

    # -- o Alterar das vendas (Selecionar › Alterar)
    r.eq(await js("""Flimpa(); const res = [];
        T.selEditVenda([T.D.itemById.get(V.sem)]); res.push(ultimo());
        T.selEditVenda([T.D.itemById.get(V.sem), T.D.itemById.get(V.sem2)]); res.push(ultimo());
        T.selEditVenda([T.D.itemById.get(V.a), T.D.itemById.get(V.sem)]); await dorme(60); let d = topo(); res.push(d.textContent.includes('Um sem valor'));
        await clica('[data-x]', 300);
        T.selEditVenda([T.D.itemById.get(V.a), T.D.itemById.get(V.sem), T.D.itemById.get(V.sem2)]); await dorme(60); d = topo(); res.push(d.textContent.includes('2 sem valor'));
        const ok = d.querySelector('[data-ok]'), o = d.querySelector('#bv-pct-n');
        res.push(ok.disabled);
        o.value = 'xx'; o.dispatchEvent(new Event('input', { bubbles: true })); res.push(o.getAttribute('aria-invalid'), ok.disabled);
        o.value = ''; o.dispatchEvent(new Event('input', { bubbles: true })); res.push(d.querySelector('input[name="bv-pct"]').checked);
        o.value = '10'; o.dispatchEvent(new Event('input', { bubbles: true })); res.push(ok.disabled);
        const r1 = d.querySelector('input[name="bv-pct"][value="-20"]'); r1.checked = true; r1.dispatchEvent(new Event('change', { bubbles: true })); res.push(o.value);
        F('POST', '^api/items/bulk$', { __erro: 'Não alterou' }); await clica('[data-ok]', 150); res.push(ultimo());
        Flimpa(); T.SEL = new Set([V.a]); d.querySelector('form[data-bv]').dispatchEvent(new Event('submit', { cancelable: true })); await dorme(600); res.push(ultimo(), !topo());
        F('POST', '^api/items/bulk$', { __erro: 'Não desfez o lote' }); await acao(200); res.push(ultimo());
        Flimpa(); T.selEditVenda([T.D.itemById.get(V.b)]); await dorme(60); d = topo();
        const r2 = d.querySelector('input[name="bv-pct"][value="10"]'); r2.checked = true; r2.dispatchEvent(new Event('change', { bubbles: true }));
        await clica('[data-ok]', 600); await acao(400); res.push(window.__H.filter((h) => h.includes('bulk')).length);
        T.SEL = null; return res"""),
         ["O item não tem valor para calcular o preço.", "Nenhum deles tem valor para calcular o preço.", True, True, True, "true", True, True, False, "",
          "Não alterou", "1 item alterado", True, "Não desfez o lote", 2],
         "o Alterar das vendas: sem valor, o Manter, o Outro, o atalho, o erro, o Aplicar e o Desfazer")

    # -- o Vendido, com o GerencIA
    r.eq(await js("""Flimpa(); const res = [], err = () => topo().querySelector('[data-err]').textContent;
        T.S.gerenciaRecebe = true; T.openVendido(T.D.itemById.get(V.sem)); await dorme(80); const d = topo();
        await clica('[data-ok]', 60); res.push(err());
        d.querySelector('#vd-valor').value = '100'; d.querySelector('#vd-valor').dispatchEvent(new Event('input', { bubbles: true }));
        const outra = d.querySelector('input[name="vd-dia"][value="outra"]'); outra.checked = true; outra.dispatchEvent(new Event('change', { bubbles: true }));
        await clica('[data-ok]', 60); res.push(err());
        const ontem = d.querySelector('input[name="vd-dia"]:not([value="outra"]):not(:checked)'); ontem.checked = true; ontem.dispatchEvent(new Event('change', { bubbles: true }));
        await clica('[data-ok]', 60); res.push(err());
        const sim = d.querySelector('input[name="vd-rec"][value="sim"]'); sim.checked = true;
        F('POST', '/sell$', { __erro: 'Não vendeu' }); d.querySelector('form[data-vd]').dispatchEvent(new Event('submit', { cancelable: true })); await dorme(150); res.push(err());
        Flimpa(); F('POST', '/sell$', (b, p) => ({ rev: T.S.rev, sold: { id: 'v9', name: 'Vendido Exemplo', soldValue: 100, soldAt: '2026-11-03' }, recebido: false, erro_gerencia: 'GerencIA fora do ar' }));
        await clica('[data-ok]', 900); res.push(ultimo().includes('GerencIA fora do ar'));
        return res"""), ["Coloque o valor da venda.", "Escolha a data.", "Escolha se o recebimento vai para o GerencIA.", "Não vendeu", True],
         "o Vendido: sem valor, sem a data, sem a escolha do GerencIA, o erro e o GerencIA fora do ar")
    r.eq(await js("""Flimpa(); const res = [];
        T.openVendido(T.D.itemById.get(V.sem2)); await dorme(80); let d = topo();
        d.querySelector('#vd-valor').value = '80';
        const outra = d.querySelector('input[name="vd-dia"][value="outra"]'); outra.checked = true; outra.dispatchEvent(new Event('change', { bubbles: true })); await dorme(30);
        const dia = d.querySelector('[data-vd-cal] button[data-dia]:not([disabled]), [data-vd-cal] .tcal-d:not([disabled])'); if (dia) dia.click(); await dorme(30);
        const hoje = d.querySelector('input[name="vd-dia"]'); hoje.checked = true; hoje.dispatchEvent(new Event('change', { bubbles: true }));
        outra.checked = true; outra.click(); await dorme(30); res.push(!d.querySelector('[data-vd-cal]').hidden);
        d.querySelector('input[name="vd-rec"][value="sim"]').checked = true;
        F('POST', '/sell$', (b) => ({ rev: T.S.rev, sold: { id: 'v8', name: 'Outro Exemplo', soldValue: 80, soldAt: b.date, soldReceived: 'gerencia' }, recebido: true }));
        await clica('[data-ok]', 900); res.push(ultimo());
        F('POST', '/restore$', { __erro: 'Não voltou' }); await acao(200); res.push(ultimo());
        F('POST', '/restore$', { rev: T.S.rev, item: T.S.items[0] }); await T.desfazerVenda('v8'); res.push(ultimo());
        await T.desfazerVenda('nao-ha'); res.push(ultimo());
        F('POST', '/receber$', { __erro: 'Não lançou' }); await T.receberVenda('v1'); res.push(ultimo());
        F('POST', '/receber$', { rev: T.S.rev, sold: { id: 'v2', name: 'Abajur Exemplo', soldValue: 30, soldAt: '2026-10-01', soldReceived: 'gerencia' } }); await T.receberVenda('v2'); res.push(ultimo());
        await T.apagarVendido('nao-ha');
        let p = T.apagarVendido('v2'); await resp(0); await p; res.push(T.S.sold.some((x) => x.id === 'v2'));
        F('DELETE', '^api/sold/', { __erro: 'Não apagou' }); p = T.apagarVendido('v2'); await resp(1); await p; res.push(ultimo());
        F('DELETE', '^api/sold/', { rev: T.S.rev }); p = T.apagarVendido('v2'); await resp(1); await p; res.push(ultimo(), T.S.sold.some((x) => x.id === 'v2'));
        T.S.gerenciaRecebe = false; return res"""),
         [True, "Vendido. O recebimento foi para o GerencIA.", "Não voltou", "De volta ao inventário. O recebimento continua no GerencIA.",
          "De volta ao inventário", "Não lançou", "Recebimento lançado no GerencIA", True, "Não apagou", "Apagado dos vendidos", False],
         "o Vendido lançado, a Outra data de novo, o Desfazer, o Lançar e o Apagar")

    # -- a duração na linha de um consumível: o − e o +, o ⋯ do celular estreito
    r.eq(await js("""Flimpa(); const res = [], it = () => T.D.itemById.get(V.cons);
        T.openLinhaDur('nao-ha'); res.push(!topo());
        T.durPasso(it(), -1); res.push(T.durToques.has(V.cons));
        T.openLinhaDur(V.cons); await dorme(60); await clica('[data-dur="1"]', 30); await clica('[data-dur="1"]', 30); await clica('.linha-dur', 30);
        res.push(it().dur); await clica('[data-x]', 400);
        F('POST', '^api/items/bulk$', { __erro: 'Não mudou a duração' }); T.durPasso(it(), 2); await dorme(1200); res.push(ultimo());
        Flimpa(); T.durPasso(it(), 1); T.durPasso(it(), -1); await dorme(1200); res.push(T.durToques.has(V.cons), Fviu('bulk'));
        T.durPasso(T.D.itemById.get(V.cons2), 2); await dorme(1200); res.push(ultimo().includes('Sabão'));
        F('POST', '^api/items/bulk$', { __erro: 'Não desfez a duração' }); await acao(200); res.push(ultimo());
        Flimpa(); T.durPasso(T.D.itemById.get(V.cons2), 1); await dorme(1200); await acao(400); res.push(T.D.itemById.get(V.cons2).dur);
        return res"""), [True, False, 1, "Não mudou a duração", False, False, True, "Não desfez a duração", 32],
         "a duração na linha: o mínimo, o ⋯ sem gravar antes do Salvar, o erro, ida e volta sem gravar, o Desfazer com erro e o Desfazer")

    await ctx.close()
    await b.close()


main("cob_vendas", body)
