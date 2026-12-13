"""Cobertura da tela (PADROES.md, «Toda mudança», item 3): a ficha montada de cada jeito, o Mover e a janela do item
(Novo, Editar e Duplicar), com o que quase nunca acontece. Pelo Run.por_dentro (o window.INV_T) e a API trocada por
dentro (o window.F): o cômodo que não há, a zona lembrada, os cômodos onde é usado (Todos, Nenhum), a Outra duração sem o
número, a Tabela FIPE errada, a garantia, os arquivos que não são foto, as 12 fotos, a leitura da IA (sem nada, com o
exemplo, o Desfazer), a foto da internet, o conflito (a versão atual e a minha) e o Apagar de um item novo. Itens e
valores inventados."""
from e2e_lib import INV_FAKE, main


async def body(r, p):
    r.start(search=False)
    r.app.request("PUT", "api/settings", {"consumiveis": True, "cons_comodo": True, "zones": True, "garantia": True})
    st, _, area = r.app.request("POST", "api/rooms", {"kind": "bens"})
    r.app.request("POST", "api/items", {"room": area["room"]["id"], "name": "Carro Exemplo", "cat": "veiculos", "value": 50000})
    st, _, cons = r.app.request("POST", "api/rooms", {"kind": "consumiveis"})
    r.app.request("POST", "api/items", {"room": cons["room"]["id"], "name": "Detergente Exemplo", "dur": 30})
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "dark", sem_csp=True)
    await r.por_dentro(pg, "#/", "#view")
    r.check(await pg.evaluate(INV_FAKE), "a API trocada por dentro")

    async def js(expr, arg=None):
        return await pg.evaluate(f"async (arg) => {{ const T = window.INV_T; {expr} }}", arg)

    await js("""
      const casa = T.D.items.filter((i) => !T.isArea(i.room));
      window.I = { a: casa[0].id, b: casa.find((i) => i.room !== casa[0].room).id, carro: T.D.bensItems[0].id, cons: T.D.consItems[0].id };
      window.it = (k) => T.D.itemById.get(I[k]);
      window.campo = (n, v, ev = ['input', 'change']) => { const f = topo().querySelector('[data-ed-form]') || topo().querySelector('form'); const e = f.elements[n] || f.querySelector('[name="' + n + '"]');
        if (e instanceof RadioNodeList) { const x = [...e].find((o) => o.value === v); x.checked = true; ev.forEach((k) => x.dispatchEvent(new Event(k, { bubbles: true }))); return; }
        e.value = v; ev.forEach((k) => e.dispatchEvent(new Event(k, { bubbles: true }))); };
      window.ed = async (a, ms = 150) => { const b = topo().querySelector('[data-ed="' + a + '"]'); if (b) b.click(); await dorme(ms); return !!b; };
      window.erro = (n) => { const e = topo().querySelector('[data-err="' + n + '"]'); return e && !e.hidden ? e.textContent : ''; };
      window.solta = (files) => { const dt = new DataTransfer(); files.forEach((f) => dt.items.add(f)); topo().querySelector('[data-ed-form]').dispatchEvent(new DragEvent('drop', { dataTransfer: dt, bubbles: true, cancelable: true })); };
      window.arq = (n, t) => new File(['x'], n, { type: t });
      // espera até a conta dar certo (no GitHub, o salvar passa dos 400 ms e o aviso de antes ficava na tela)
      window.ate = async (f, ms = 4000) => { const t0 = Date.now(); while (!f() && Date.now() - t0 < ms) await dorme(30); return f(); };
      window.injeta = (a) => { topo().querySelector('.dlg-f').insertAdjacentHTML('beforeend', '<button type="button" data-ed="' + a + '">x</button>'); };
      T.aiCache = { at: Date.now() + 1e9, data: { ready: true, entities: [] } };
      return true""")

    # -- a ficha montada de cada jeito
    r.eq(await js("""const res = [], H = (x) => { const d = document.createElement('div'); d.innerHTML = T.itemSheetHtml(x); return d.textContent.replace(/\\s+/g, ' '); };
        const base = { id: 'fx', name: 'Ficha Exemplo', qty: '1', value: 0 };
        let t = H({ ...base, room: 'nao-ha' }); res.push(t.includes('Cadastro manual'), t.includes('Cadastrado'));
        t = H({ ...base, room: T.D.cons.id, cat: 'c-nao', dur: 1, durAt: '2020-01-01' }); res.push(t.includes('Dura até'), t.includes('Outros'));
        t = H({ ...base, room: T.D.bens.id, cat: 'veiculos', fipe: '005340-6' }); res.push(t.includes('Tabela FIPE'));
        t = H({ ...base, room: it('a').room, cat: 'nao', warranty: '2020-01-01', source: 'xx', createdAt: '2026-01-01T10:00:00', updatedAt: '2026-01-02T10:00:00', photos: ['a.jpg'] });
        res.push(t.includes('acabou'), t.includes('Cadastro manual'), t.includes('Alterado'));
        return res"""), [True, False, True, True, True, True, True, False], "a ficha: o cômodo que não há, a categoria que não há, a garantia que acabou")

    # -- o Mover: sem zonas e sem mudar, a zona, o erro, o Desfazer, outro cômodo
    r.eq(await js("""const res = [];
        T.S.settings.zones = false; T.moveItem(it('a')); await dorme(80); await clica('[data-ok]', 100); res.push(ultimo().startsWith('O item já está em'));
        T.S.settings.zones = true; T.moveItem(it('a')); await dorme(80); topo().querySelector('#mv-zone').value = 'Estante Exemplo';
        F('PUT', '^api/items/', { __erro: 'Não moveu' }); await clica('[data-ok]', 150); res.push(ultimo());
        Flimpa(); await clica('[data-ok]', 300); res.push(ultimo(), it('a').zone);
        F('PUT', '^api/items/', { __erro: 'Não voltou' }); await acao(200); res.push(ultimo()); Flimpa();
        T.moveItem(it('a')); await dorme(80); const f = topo().querySelector('[data-mv]');
        f.room.value = it('b').room; f.room.dispatchEvent(new Event('change', { bubbles: true })); res.push(f.zone.value);
        // no GitHub o mover para outro cômodo às vezes passava dos 300 ms: espera o aviso (até 4 s), e a janela de baixo fecha
        f.requestSubmit(); for (let i = 0; i < 40 && !ultimo().startsWith('Movido para'); i++) await dorme(100); await dorme(150);
        res.push(ultimo().startsWith('Movido para'), it('a').room === it('b').room);
        return res"""), [True, "Não moveu", "Zona atualizada", "Estante Exemplo", "Não voltou", "", True, True],
         "o Mover: o mesmo cômodo, a zona, os erros e outro cômodo")

    # -- um consumível novo: os cômodos onde é usado, a Outra duração sem o número, a categoria
    r.eq(await js("""const res = [];
        T.openEditor({ room: T.D.cons.id }); await dorme(150);
        const us = (v) => { topo().querySelector('[data-usado="' + v + '"]').click(); return [...topo().querySelectorAll('#f-usado .pk.on')].map((b) => b.dataset.usado).join(); };
        const sala = T.D.rooms[0].id;
        res.push(!!us('*'), us('*'), us(sala) === sala, us(''));
        topo().querySelector('#f-usado').dispatchEvent(new Event('input', { bubbles: true }));
        topo().querySelector('[data-ed-form]').dispatchEvent(new MouseEvent('click', { bubbles: true }));
        campo('name', 'Sabão Exemplo'); campo('dur', 'outra'); await dorme(50); res.push(!!topo().querySelector('#f-dur-n'));
        campo('durN', ''); await ed('save'); res.push(erro('dur'));
        campo('durN', '2'); campo('durU', '7'); us(sala); await ed('save', 50); await ate(() => T.D.consItems.some((i) => i.name === 'Sabão Exemplo') && ultimo() === 'Consumível adicionado'); res.push(ultimo());
        const n = T.D.consItems.find((i) => i.name === 'Sabão Exemplo'); res.push(n && n.dur, n && n.cat, n && (n.usedIn || []).join() === sala);
        return res"""), [True, "", True, "", True, "Diga quanto dura, até 10 anos.", "Consumível adicionado", 14, "c-outros", True],
         "um consumível novo: Todos e Nenhum, a Outra duração sem o número e com ele")

    # -- um bem novo e duplicado: o Tipo, a Tabela FIPE errada e certa
    r.eq(await js("""const res = [];
        T.openEditor({ room: T.D.bens.id }); await dorme(150);
        campo('name', 'Moto Exemplo'); topo().querySelector('[data-ed="tipo"][data-v="veiculos"]').click(); await dorme(30);
        res.push(topo().querySelector('#f-fipe-f').hidden);
        campo('fipe', 'abc'); await ed('save'); res.push(erro('fipe'));
        campo('fipe', '005340-6 2014'); await ed('save', 50); await ate(() => T.D.bensItems.some((i) => i.name === 'Moto Exemplo') && ultimo() === 'Bem adicionado'); res.push(ultimo());
        const m = T.D.bensItems.find((i) => i.name === 'Moto Exemplo'); res.push(m && m.fipe, m && String(m.fipeYear));
        T.openEditor({ dup: { ...m, fipeYear: undefined, source: undefined, name: 'Moto Exemplo 2' } }); await dorme(150);
        res.push(topo().querySelector('#f-fipe-f').classList.contains('shut'), topo().querySelector('#f-fipe').value);
        topo().querySelector('[data-ed="tipo"][data-v=""]').click(); await dorme(30); res.push(topo().querySelector('#f-fipe-f').hidden);
        await ed('save', 50); await ate(() => T.D.bensItems.some((i) => i.name === 'Moto Exemplo 2') && ultimo() === 'Bem adicionado'); res.push(ultimo());
        T.openEditor({ dup: { ...m, name: 'Moto Exemplo 3', source: 'ia' } }); await dorme(150); await ed('save', 50);
        await ate(() => T.D.bensItems.some((i) => i.name === 'Moto Exemplo 3') && ultimo() === 'Bem adicionado'); res.push(ultimo());
        return res"""), [False, "O código e o ano, como 005340-6 2014.", "Bem adicionado", "005340-6", "2014", False, "005340-6", True,
                         "Bem adicionado", "Bem adicionado"],
         "um bem novo: o Tipo, a Tabela FIPE errada e certa; duplicado sem o ano")

    # -- um item novo: o cômodo que não há, a zona, o nome e o valor errados, a quantidade vazia, o Ver, o again, o Apagar
    r.eq(await js("""const res = [];
        T.openEditor({ room: 'nao-ha', zone: 'Zona Exemplo' }); await dorme(150);
        res.push(topo().querySelector('#f-zone').value, !!topo().querySelector('#f-room').value);
        injeta('delete'); await ed('delete'); res.push(!!topo().querySelector('[data-ed-form]'));
        await ed('web'); res.push(erro('name'));
        campo('value', 'abc'); await ed('save'); res.push(erro('name'), erro('value'));
        campo('name', 'Vaso Exemplo'); campo('value', '1.200,50'); campo('qty', ''); await ed('save', 50);
        await ate(() => T.D.items.some((i) => i.name === 'Vaso Exemplo') && ultimo() === 'Item adicionado'); res.push(ultimo());
        const v = T.D.items.find((i) => i.name === 'Vaso Exemplo'); res.push(v && v.value, v && v.qty, v && v.zone);
        await acao(300); res.push(location.hash.startsWith('#/i/'));
        location.hash = '#/'; await dorme(250);
        T.openEditor({ room: it('a').room }); await dorme(150); campo('name', 'Copo Exemplo'); await ed('again', 50); await ate(() => ultimo() === 'Adicionado. Pode adicionar o próximo.');
        res.push(ultimo(), topo().querySelector('#f-name').value); await ed('cancel', 100);
        return res"""), ["Zona Exemplo", True, True, "Escreva o nome do item para buscar a foto.", "Dê um nome ao item.",
                         "Use só números, como 1200 ou 1.200,50.", "Item adicionado", 1200.5, "1", "Zona Exemplo", True,
                         "Adicionado. Pode adicionar o próximo.", ""],
         "um item novo: o cômodo que não há, a zona, os erros, o Ver e o salvar e adicionar outro")

    # -- os arquivos que não são foto, as 12 fotos, a leitura da IA e a foto da internet
    r.eq(await js("""const res = [];
        T.openEditor({ room: it('a').room }); await dorme(150);
        solta([arq('a.pdf', 'application/pdf')]); await dorme(80); res.push(ultimo());
        solta([arq('a.pdf', 'application/pdf'), arq('b.txt', 'text/plain')]); await dorme(80); res.push(ultimo());
        await ed('cancel', 100);
        T.openEditor({ dup: { name: 'Cheio Exemplo', room: it('a').room, photos: Array.from({ length: 12 }, (_, k) => 'nao-' + k + '.jpg') } }); await dorme(150);
        solta([arq('a.png', 'image/png')]); await dorme(80); res.push(ultimo());
        await ed('ai', 50); await ed('cancel', 100); await resp('descartar'); await dorme(100);
        T.openEditor({ dup: { name: 'Lido Exemplo', room: it('a').room, cat: 'outros', photos: ['nao.jpg'] } }); await dorme(150);
        campo('garEsc', '12', ['input']); await dorme(30);
        F('POST', '^api/ai/identify$', { items: [] }); await ed('ai', 200); res.push(ultimo().slice(0, 30));
        F('POST', '^api/ai/identify$', { example: true, items: [{ name: 'Rádio Exemplo', details: 'Det', cat: 'eletronicos', qty: '2', value: 300, zone: 'Zona IA' }] });
        await ed('ai', 200); res.push(ultimo().slice(0, 30), topo().querySelector('#f-name').value, topo().querySelector('#f-value').value,
          topo().querySelector('input[name="garEsc"]:checked').value);
        await acao(150); res.push(topo().querySelector('#f-name').value);
        campo('garEsc', '24', ['input']); F('POST', '^api/ai/identify$', { items: [{ name: 'Outro' }] }); await ed('ai', 200);
        res.push(topo().querySelector('input[name="garEsc"]:checked').value);
        Flimpa(); F('POST', '^api/web-photos$', { __erro: 'Sem busca' }); await ed('web', 150); await clica('[data-x]', 100);
        F('POST', '^api/web-photos$', { id: 'w1' }); F('DELETE', '^api/web-photos/', {});
        F('GET', '^api/web-photos/w1$', { stage: 'error', msg: 'Sem fotos', product: { details: 'Detalhe Web' } });
        campo('details', ''); await ed('web', 300); await clica('[data-only]', 150); res.push(ultimo().slice(0, 30), topo().querySelector('#f-details').value);
        await acao(100); res.push(topo().querySelector('#f-details').value);
        await ed('cancel', 100); await resp('descartar'); await dorme(100);
        return res"""), ["Escolha um arquivo de imagem (JPG ou PNG).", "2 arquivos não são imagens e ficaram de fora.", "O item já tem 12 fotos, o máximo.",
                         "A IA não reconheceu um item ne", "Exemplo simulado da prévia: no", "Rádio Exemplo", "300", "12", "Lido Exemplo",
                         "24", "Dados do produto preenchidos. ", "Detalhe Web", ""],
         "os arquivos que não são foto, as 12 fotos, a leitura da IA e os dados da internet")

    # -- a leitura da IA num consumível e num bem; o conflito ao salvar (a versão atual, a garantia errada, a minha)
    r.eq(await js("""const res = [];
        T.openEditor({ dup: { name: 'Cons Exemplo', room: T.D.cons.id, photos: ['nao.jpg'] } }); await dorme(150);
        F('POST', '^api/ai/identify$', { items: [{ name: 'Creme Exemplo', cat: 'c-outros', dur: 30 }] }); await ed('ai', 200);
        res.push(topo().querySelector('input[name="dur"]:checked').value); await ed('cancel', 100); await resp('descartar'); await dorme(100);
        T.openEditor({ dup: { name: 'Bem Exemplo', room: T.D.bens.id, cat: 'imoveis', photos: ['nao.jpg'] } }); await dorme(150);
        F('POST', '^api/ai/identify$', { items: [{ name: 'Casa Exemplo', value: 1000 }] }); await ed('ai', 200);
        res.push(topo().querySelector('[data-ed="tipo"][aria-pressed="true"]').dataset.v); await ed('cancel', 100); await resp('descartar'); await dorme(100);
        Flimpa();
        const c = it('b'); T.openEditor({ item: c }); await dorme(150); campo('name', 'Mudado Exemplo');
        F('PUT', '^api/items/', () => { throw Object.assign(new Error('Alguém mudou este item.'), { status: 409, data: { item: { ...c, name: 'Deles Exemplo', updatedAt: '2026-11-30T10:00:00', warranty: '2027-02-31', details: undefined, zone: undefined, flag: undefined, photos: undefined } } }); });
        await ed('save', 150); res.push(!!topo().querySelector('[data-ed="theirs"]'));
        await ed('theirs', 100); res.push(topo().querySelector('#f-name').value);
        await ed('save', 150); res.push(erro('warranty'));
        campo('garEsc', '', ['input']); await ed('save', 150); res.push(!!topo().querySelector('[data-ed="mine"]'));
        F('PUT', '^api/items/', { __erro: 'Outro erro' }); await ed('mine', 200); res.push(topo().querySelector('[data-slot="formerr"]').textContent);
        Flimpa(); await ed('cancel', 100); await resp('descartar'); await dorme(100);
        return res"""), ["30", "imoveis", True, "Deles Exemplo", "Uma data, como 31/12/2027.", True, "Outro erro"],
         "a IA num consumível e num bem; o conflito: a versão atual, a garantia errada e a minha")


main("e2e_cob_editor", body)
