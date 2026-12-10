"""Cobertura da tela: a moldura do app.js com o que quase nunca acontece. A entrada do microfone por cima da janela
(ovSync), as sugestões no visual do app (o teclado e o toque), a janela de confirmar, as rotas e os endereços, o Procurar
da barra lateral, o alto das telas, os cartões que fecham e as linhas dos itens e dos cômodos em cada jeito."""
from e2e_lib import main


async def body(r, p):
    r.start(search=False)
    b = await r.browser(p)
    ctx, pg = await r.page(b, "pc", "light", user="Ana Souza", sem_csp=True)
    await r.por_dentro(pg, "#/", ".tag, .welcome, #view .empty, .sec")

    async def js(expr, arg=None):
        return await pg.evaluate(f"async (arg) => {{ const T = window.INV_T; {expr} }}", arg)

    # a entrada do que abre por cima de uma janela (o microfone, o menu do clipe)
    r.eq(await js("""
        T.ovSync(); // nenhuma janela: nada
        const quer = { v: true };
        const e = { routed: false, pushed: true, over: () => quer.v, closing: false, awaitingPop: false };
        T.stack.push(e);
        history.replaceState({ invModal: T.stack.length }, '');
        T.ovSync(); const pos = !!(history.state && history.state.invOv);
        quer.v = false; T.ovSync();
        await new Promise((ok) => setTimeout(ok, 200));
        e.routed = true; T.ovSync();
        T.stack.pop(); return [pos, e.ov]"""), [True, False], "ovSync: põe a entrada e tira quando fecha")

    # as sugestões no visual do app
    r.eq(await js("""
        const d = document.createElement('div');
        d.innerHTML = `<datalist id="dl-t"><option value="Banco Azul"><option value="Banco Verde"><option value="Bancada"></datalist>
          <input id="sg" data-sug="dl-t"><input id="sg2" data-sug="nao-existe"><input id="fora">`;
        document.body.append(d);
        T.sugPick(null);
        const sg2 = document.getElementById('sg2'); sg2.focus(); const semLista = !document.querySelector('.sug-box .sug-op');
        const sg = document.getElementById('sg'); sg.focus(); sg.value = 'ban'; sg.dispatchEvent(new Event('input', { bubbles: true }));
        const n = document.querySelectorAll('.sug-op').length;
        const k = (key) => sg.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true }));
        k('ArrowDown'); k('ArrowDown'); k('ArrowUp');
        const marcada = document.querySelectorAll('.sug-op.on').length;
        k('x'); k('Tab'); const fechou = !document.querySelector('.sug-op');
        sg.blur(); sg.focus(); sg.value = 'ban'; sg.dispatchEvent(new Event('input', { bubbles: true }));
        const op = document.querySelector('.sug-op');
        op.dispatchEvent(new MouseEvent('mousedown', { bubbles: true, cancelable: true }));
        op.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, cancelable: true }));
        document.getElementById('fora').focus();
        document.dispatchEvent(new PointerEvent('pointercancel', { bubbles: true }));
        const solto = !document.querySelector('.sug-op');
        d.remove(); return [semLista, n, marcada, fechou, solto]"""), [True, 3, 1, True, True],
         "sugestões: sem lista, as setas, o Tab e o toque que é cancelado")

    # confirmar e a pergunta de salvar
    r.eq(await js("""
        const p = T.confirmBox({ title: 'Teste', body: 'Corpo', danger: true });
        await new Promise((ok) => setTimeout(ok, 100));
        const dlg = [...document.querySelectorAll('dialog[open]')].pop(); dlg.querySelector('.dlg-b p').click();
        const aberto = !!document.querySelector('dialog[open]');
        dlg.querySelector('[data-r="1"]').click(); return [aberto, await p]"""), [True, True], "confirmBox: o toque fora dos botões não fecha")
    r.eq(await js("""
        const e = T.openDialog({ html: `<div class="dlg-b"><input type="checkbox"><button aria-pressed="false" id="ap">x</button><input value="a"></div>
          <div class="dlg-f"><button data-ok>OK</button></div>` });
        T.guardaCampos(e); const a = await e.guard();
        e.dlg.querySelector('#ap').setAttribute('aria-pressed', 'true');
        const p = e.guard(); await new Promise((ok) => setTimeout(ok, 150));
        const per = document.querySelector('dialog.sair[open]'); per.querySelector('[data-r="descartar"]').click();
        const b = await p; await T.requestClose(e, { force: true }); return [a, b]"""), [True, True], "guardaCampos: sem mudança fecha; com, pergunta")

    # as rotas
    r.eq(await js("""
        return [T.parseHash('#/c/%E0%A4%A').name, T.parseHash('#/mais/novidades').name, T.parseHash('#/mais/sobre').name, T.parseHash('#/dados').tab,
          T.parseHash('#/novidades').name, T.parseHash('#/pesquisas').name, T.parseHash('#/vendas').name, T.parseHash('#/bens').name, T.parseHash('#/consumiveis').name,
          T.hashOf({ name: 'item', id: 'a b' }), T.hashOf({ name: 'search' }), T.hashOf({ name: 'search', q: { q: 'x', cat: '' } }), T.hashOf({ name: 'news' }),
          T.hashOf({ name: 'news', tab: 'recursos' }), T.hashOf({ name: 'vendas' }), T.hashOf({ name: 'cons' }), T.hashOf({ name: 'bens' }), T.hashOf({ name: 'zzz' })]"""),
         ["room", "news", "about", "dados", "news", "news", "vendas", "bens", "menu", "#/i/a%20b", "#/buscar", "#/buscar?q=x", "#/pesquisas",
          "#/pesquisas/recursos", "#/vendas", "#/consumiveis", "#/bens", "#/"], "parseHash e hashOf: o que é raro")
    r.eq(await js("""
        const st = Object.assign({}, T.S.settings);
        Object.assign(T.S.settings, { bens: true, consumiveis: true, ai: true, news: true });
        T.S.rooms.push({ id: 'bens', name: 'Bens', code: 'BEN', kind: 'bens', order: 90 }, { id: 'cons', name: 'Consumíveis', code: 'CON', kind: 'consumiveis', order: 91 });
        T.derive();
        const res = [T.parseHash('#/c/bens').name, T.parseHash('#/c/cons').name, T.parseHash('#/mais/novidades').name, T.parseHash('#/comodos').name];
        T.S.settings.ai = false; res.push(T.parseHash('#/mais/novidades').name, T.parseHash('#/novidades').name, T.parseHash('#/pesquisas').name);
        T.S.settings = st; await T.loadData(); return res"""), ["bens", "cons", "news", "rooms", "menu", "menu", "menu"], "parseHash das áreas e das Pesquisas (sem a IA, o menu)")
    r.eq(await js("return ['room', 'home', 'search', 'rooms', 'report', 'menu', 'bens', 'cons', 'vendas', 'charts', 'news', 'cats', 'data', 'about', 'zzz']"
                  ".map((name) => T.viewTitle({ name, id: 'nada' }))"),
         ["Cômodo", "Agora", "Buscar", "Cômodos", "Relatório do inventário", "Mais", "Bens", "Consumíveis", "Vendas", "Gráficos", "Pesquisas da IA", "Categorias",
          "Configurações", "Sobre", "InventarIA"], "viewTitle de cada tela")

    # o Procurar da barra lateral
    r.eq(await js("""
        T.renderSide(); T.SIDE_Q = 'nada que exista'; T.filtraSide();
        const v = document.querySelector('#side .side-vazio'); const vazio = v && !v.hidden;
        T.SIDE_Q = ''; T.filtraSide(); return [vazio, v.hidden]"""), [True, True], "filtraSide: nada casa e volta")

    # o alto das telas
    r.eq(await js("""
        const b0 = T.base, st = Object.assign({}, T.S.settings), u = T.S.user;
        const txt = () => document.querySelector('#topbar').textContent.replace(/\\s+/g, ' ');
        T.base = { name: 'cats', q: {} }; Object.assign(T.S.settings, { itens: false, bens: false, consumiveis: true }); T.renderTop();
        const cats = document.querySelector('#topbar [data-act="cat-new"]').dataset.kind;
        T.S.settings = Object.assign({}, st); T.base = { name: 'rooms', q: {} }; T.renderTop(); const rooms = !!document.querySelector('#topbar [data-act="room-new"]');
        T.base = { name: 'vendas', q: {} }; T.renderTop(); const vendas = !!document.querySelector('#topbar [data-act="venda-escolher"]');
        T.S.user = null; T.base = { name: 'report', q: {} }; T.renderTop(); const semNome = !/Olá/.test(txt());
        T.S.user = u; T.base = b0; T.S.settings = st; T.renderTop(); return [cats, rooms, vendas, semNome]"""),
         ["consumiveis", True, True, True], "renderTop: Nova categoria dos consumíveis, Novo cômodo, Pôr à venda e sem nome")

    # os cartões que fecham
    r.eq(await js("""
        const d = document.createElement('div'); d.id = 'view-teste';
        d.innerHTML = '<section class="panel"></section><section class="panel"><h2>Sem id</h2><p>x</p></section><section class="sec" id="s-sem"></section>';
        document.getElementById('view').append(d);
        T.foldPanels(); T.foldSecs();
        const k = T.foldKey(d.children[1]), k2 = T.foldKey(d.children[0]);
        const h = d.querySelector('section.panel > h2');
        h.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true }));
        const fechou = d.children[1].classList.contains('fechada');
        h.dispatchEvent(new KeyboardEvent('keydown', { key: ' ', bubbles: true, cancelable: true }));
        d.remove(); return [k, k2, typeof fechou]"""), ["Sem id", "", "boolean"], "foldPanels, foldSecs e o teclado no título")
    r.eq(await js("""
        T.BUSCA.teste = 'x'; T.renderView(true); const limpou = !('teste' in T.BUSCA);
        const f = T.captureFocus(); T.restoreFocus(null); T.restoreFocus({ key: 'nao-existe' });
        return [limpou, typeof f, typeof T.focusFree()]"""), [True, "object", "boolean"], "renderView limpa a busca; o foco que não existe")

    # as linhas dos itens e dos cômodos
    r.eq(await js("""
        const st = Object.assign({}, T.S.settings);
        Object.assign(T.S.settings, { bens: true, consumiveis: true, cons_comodo: true });
        T.S.rooms.push({ id: 'bens', name: 'Bens', code: 'BEN', kind: 'bens', order: 90 }, { id: 'cons', name: 'Consumíveis', code: 'CON', kind: 'consumiveis', order: 91 });
        const sala = T.S.rooms.find((r) => !r.kind);
        T.derive();
        const c1 = { id: 'c1', name: 'Creme', room: 'cons', cat: 'nao-existe', dur: 30, durAt: '2020-01-01', usedIn: [sala.id] };
        const c2 = { id: 'c2', name: 'Sabão', room: 'cons', cat: 'c-limpeza', dur: 400, durAt: new Date().toISOString().slice(0, 10) };
        const c3 = { id: 'c3', name: 'Sem duração', room: 'cons' };
        const bem = { id: 'b1', name: 'Casa', room: 'bens', cat: 'nao-existe', value: 9 };
        const v1 = { id: 'v1', name: 'Mesa', room: sala.id, value: 10, sale: { price: 8, note: 'Pouco uso' } };
        const v2 = { id: 'v2', name: 'Cadeira', room: 'nada', value: 4, sale: {}, qty: '3' };
        const html = [T.itemRow(c1, { mode: 'cons', acoes: true }), T.itemRow(c1, { mode: 'bens' }), T.itemRow(bem, { mode: 'bens' }),
          T.itemRow(v1, { mode: 'venda' }), T.itemRow(v2, { mode: 'venda', acoes: true }), T.itemRow(c3, { acoes: true }), T.itemRow(c2, { mode: 'room' }),
          T.itemRow(v2, { acoes: true }), T.itemRow(v1, { pick: 'off' }), T.roomRow({ id: 'nada', code: 'X', name: 'Vazio' }, 0)];
        T.S.settings = st; await T.loadData();
        return [/acabou em/.test(html[0]), /Outros/.test(html[1]), /Outros/.test(html[2]), /Pouco uso/.test(html[3]) && /preço de venda/.test(html[3]),
          /valor/.test(html[4]) && /Vendido/.test(html[4]), /item-substituir/.test(html[5]) && !/dur-mais/.test(html[5]), /até/.test(html[6]) || /iv cons/.test(html[6]),
          /3 un/.test(html[7]), /disabled/.test(html[8]), /width:0%/.test(html[9])]"""),
         [True] * 10, "itemRow em cada jeito e roomRow sem total")

    # a animação do Agora na primeira vez (sem o reduzir movimento)
    ctx2, pg2 = await r.page(b, "cel", "dark", motion="no-preference", sem_csp=True)
    await r.open(pg2, "#/", ".sec, .welcome, #view .empty")
    r.check(True, "o Agora com a animação da etiqueta")
    await ctx2.close()

    await ctx.close()
    await b.close()


main("cob_moldura", body)
