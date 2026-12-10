"""Cobertura da tela (PADROES.md, «Toda mudança», item 3): o abrir e fechar das janelas quando o navegador falha ou faz
diferente. O histórico que não aceita entrada, a janela fechada pelo próprio navegador com um aviso dentro, o close que
falha, o foco que volta para um botão que sumiu ou que não aceita foco, o cursor da busca que não anda, as teclas e a
rolagem das abas das Configurações, apagar uma categoria com itens, a categoria nova sem cor e quem recebe o aviso. Pelo Run.por_dentro (o window.INV_T); nada é gravado."""
from e2e_lib import INV_FAKE, main


async def body(r, p):
    r.start(search=False)
    b = await r.browser(p)
    ctx, pg = await r.page(b, "pc", "dark", sem_csp=True)
    await r.por_dentro(pg, "#/", "#view")
    r.check(await pg.evaluate(INV_FAKE), "a API trocada por dentro")

    async def js(expr, arg=None):
        return await pg.evaluate(f"async (arg) => {{ const T = window.INV_T; {expr} }}", arg)

    r.eq(await js("""const res = [];
        const abertas = () => document.querySelectorAll('dialog[open]').length;
        // o histórico que não aceita entrada: a janela abre e fecha sem ela
        const ps = history.pushState; history.pushState = () => { throw new Error('sem histórico'); };
        T.openRoomNew(); await dorme(100); history.pushState = ps; res.push(abertas()); await clica('[data-x]', 150); res.push(abertas());
        // fechada pelo navegador, com o aviso dentro
        T.openRoomNew(); await dorme(100); T.toast('Aviso Exemplo'); await dorme(50);
        const d = [...document.querySelectorAll('dialog[open]')].pop(); res.push(d.contains(document.querySelector('#toasts')));
        d.close(); await dorme(200); res.push(abertas(), !!document.querySelector('#toasts') && !d.contains(document.querySelector('#toasts')));
        // o close que falha
        T.openRoomNew(); await dorme(100); const d2 = [...document.querySelectorAll('dialog[open]')].pop(); d2.close = () => { throw new Error('x'); };
        await clica('[data-x]', 900); res.push(document.contains(d2));
        // o foco volta para um botão que sumiu (com e sem o data-act) e para um que não aceita foco
        for (const at of [{ 'data-act': 'nao-ha-exemplo' }, {}]) {
          const bt = document.createElement('button'); Object.entries(at).forEach(([k, v]) => bt.setAttribute(k, v)); document.body.append(bt); bt.focus();
          T.openRoomNew(); await dorme(100); bt.remove(); await clica('[data-x]', 900); res.push(abertas());
        }
        const bt = document.createElement('button'); document.body.append(bt); bt.focus();
        T.openRoomNew(); await dorme(100); bt.focus = () => { throw new Error('sem foco'); }; await clica('[data-x]', 900); bt.remove(); res.push(abertas());
        return res"""), [1, 0, True, 0, True, False, 0, 0, 0], "as janelas: sem histórico, fechada pelo navegador, o close que falha e o foco que não volta")

    r.eq(await js("""const res = [];
        // o cursor da busca que não anda
        const ssr = HTMLInputElement.prototype.setSelectionRange; HTMLInputElement.prototype.setSelectionRange = () => { throw new Error('x'); };
        T.focusSearch = true; location.hash = '#/buscar?q=abajur'; await dorme(500); HTMLInputElement.prototype.setSelectionRange = ssr;
        res.push(document.activeElement && document.activeElement.dataset.input);
        // as Configurações: o Enter e o Espaço no título de um cartão, a rolagem da barra das abas
        location.hash = '#/config'; await dorme(500);
        const h = document.querySelector('#view section.panel.dobra > h2');
        const fechada = () => h.closest('section').classList.contains('fechada');
        const a = fechada(); h.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true })); await dorme(80); res.push(fechada() !== a);
        h.dispatchEvent(new KeyboardEvent('keydown', { key: ' ', bubbles: true, cancelable: true })); await dorme(80); res.push(fechada() === a);
        const tabs = document.querySelector('.more-tabs'); tabs.dispatchEvent(new Event('scroll')); res.push(!!tabs);
        location.hash = '#/'; await dorme(300);
        return res"""), ["search-q", True, True, True], "a busca com o cursor que não anda, o Enter no título e a rolagem das abas")

    r.eq(await js("""const res = [];
        // a barra das abas: sem a barra; a aba escolhida antes e depois do que está à vista
        location.hash = '#/'; await dorme(300); T.showMoreTab();
        location.hash = '#/config'; await dorme(500);
        const bar = document.querySelector('#view .more-tabs'); bar.style.width = '60px'; bar.style.overflowX = 'auto';
        bar.scrollLeft = 0; T.showMoreTab(); res.push(bar.scrollLeft > 0);
        bar.style.paddingLeft = '400px'; bar.scrollLeft = 2000; T.showMoreTab(); res.push(bar.scrollLeft < 2000);
        bar.style.cssText = '';
        // apagar uma categoria com itens (da casa e dos consumíveis): não; uma que não existe
        T.deleteCat('nao-ha');
        const cat = [...T.D.catTotals.keys()].find((k) => T.D.catTotals.get(k).count > 0);
        T.deleteCat(cat); await dorme(120); res.push(document.querySelector('dialog[open]').textContent.includes('para')); await resp('0');
        const S0 = { rooms: T.S.rooms, items: T.S.items, cons: T.S.settings.consumiveis }, cc = T.CCATS[0][0];
        T.S.settings.consumiveis = true; T.S.rooms = S0.rooms.concat([{ id: 'cons-ex', name: 'Consumíveis', code: 'CON', kind: 'consumiveis', order: 901 }]);
        T.S.items = S0.items.concat([{ id: 'c1', room: 'cons-ex', name: 'Pilha Exemplo', cat: cc }]); T.derive();
        T.deleteCat(cc); await dorme(120); res.push(!!document.querySelector('dialog[open]')); await resp('0');
        T.S.rooms = S0.rooms; T.S.items = S0.items; T.S.settings.consumiveis = S0.cons; T.derive();
        // a categoria nova sem cor escolhida e o servidor que não grava
        T.openCatName(null, ''); await dorme(150);
        const d = [...document.querySelectorAll('dialog[open]')].pop();
        d.querySelectorAll('input[name=cor]').forEach((x) => { x.checked = false; }); d.querySelector('[name=name]').value = 'Ferramentas Exemplo';
        F('POST', '^api/cats$', { __erro: 'Nome repetido' }); d.querySelector('[data-ok]').click(); await dorme(150);
        res.push(d.querySelector('[data-err]').textContent); T.requestClose(T.stack[T.stack.length - 1], { force: true }); await dorme(900);
        // quem recebe o aviso: a lista que não veio, uma pessoa que não está nela
        F('PUT', '^api/settings$', {}); F('GET', '^api/news/people$', { __erro: 'x' });
        const n0 = T.S.settings.news; T.S.settings.news = true; T.newsPeople = null; await T.loadNewsTargets(); res.push(T.newsPeople.length);
        T.newsPeople = null; T.toggleNewsPessoa('person.nao_ha'); await dorme(150); res.push(ultimo());
        T.toggleNewsPessoa('person.nao_ha'); await dorme(150); res.push(ultimo()); T.S.settings.news = n0;
        // o Uso da IA sem os dias
        const u = document.createElement('div'); T.usageData = { today: { calls: 1 } }; T.renderUsage(u); res.push(u.textContent.trim()); T.usageData = null;
        Flimpa(); location.hash = '#/'; await dorme(300);
        return res"""), [True, True, True, True, "Nome repetido", 0, "A pessoa recebe o aviso", "A pessoa não recebe o aviso",
         "Sem dados de uso ainda."], "a barra das abas, apagar categoria com itens, a categoria sem cor, quem recebe e o Uso sem os dias")


    r.eq(await js("""const res = [];
        // a barra lateral com um cômodo sem o texto da busca
        let box = document.querySelector('#side .side-rooms'); if (!box) { box = document.createElement('div'); box.className = 'side-rooms'; document.querySelector('#side').append(box); }
        const a = document.createElement('a'); a.className = 'side-room'; a.href = '#/';
        box.append(a); T.SIDE_Q = 'sala'; T.filtraSide(); res.push(a.hidden); a.remove(); T.SIDE_Q = ''; T.filtraSide();
        // segurar uma linha da busca sem o id nem o endereço, e uma de um item que não existe: nenhuma começa a seleção
        location.hash = '#/buscar?q=a'; await dorme(600);
        const row = document.querySelector('#results .irow'); const id = row.dataset.id; delete row.dataset.id;
        row.dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true })); await dorme(100); res.push(!!T.SEL && T.SEL.has(id));
        T.selEnd(); await dorme(150);
        const r2 = document.querySelector('#results .irow'); r2.dataset.id = 'nao-ha';
        r2.dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true })); await dorme(100); res.push(!!T.SEL);
        // um cartão sem título numa tela
        location.hash = '#/graficos'; await dorme(500);
        const sc = document.querySelector('#view .mscreen'); const sec = document.createElement('section'); sec.className = 'panel'; sc.append(sec); T.foldPanels(); res.push(!sec.querySelector('.fold-ic')); sec.remove();
        location.hash = '#/'; await dorme(300);
        return res"""), [True, False, False, True], "a barra lateral sem o texto, segurar uma linha sem o id ou de um item que sumiu, e o cartão sem título")


main("e2e_cob_janelas", body)
