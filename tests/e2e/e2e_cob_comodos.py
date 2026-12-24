"""Cobertura da tela (PADROES.md, «Toda mudança», item 3): os cômodos, a foto do cômodo, o Adicionar, os backups, as
versões, o Apagar tudo e a cor, com o que quase nunca acontece. Pelo Run.por_dentro (o window.INV_T) e a API trocada por
dentro (o window.F): o servidor que falha, a lista vazia, a pasta share que não há, o Voltar que não volta. Cômodos e
itens da casa de teste (inventada)."""
from e2e_lib import INV_FAKE, main


async def body(r, p):
    r.start(search=False)
    r.app.request("PUT", "api/settings", {"consumiveis": True})
    b = await r.browser(p)
    ctx, pg = await r.page(b, "pc", "dark", sem_csp=True)
    await r.por_dentro(pg, "#/", "#view")
    r.check(await pg.evaluate(INV_FAKE), "a API trocada por dentro")

    async def js(expr, arg=None):
        return await pg.evaluate(f"async (arg) => {{ const T = window.INV_T; {expr} }}", arg)

    await js("""
      window.SALA = () => T.D.roomById.get('sala');
      // o PUT de um cômodo que dá certo sem ir ao servidor: o cômodo com o que mudou
      window.SALVA = (b, p) => ({ rev: T.S.rev, room: Object.assign({}, T.D.roomById.get(decodeURIComponent(p.split('/')[2])), b) });
      window.dlgTop = () => [...document.querySelectorAll('dialog[open]')].pop();
      return true""")

    # -- a foto do cômodo: a capa, a legenda, tirar do cômodo, as setas, o deslizar, os itens dela
    r.eq(await js("""const res = [];
        const fotos = SALA().photos.map((x) => ({ ...x }));
        T.openViewer({ photos: fotos, index: 9, roomId: 'sala' }); await dorme(120);
        const v = () => dlgTop().querySelector('.vwrap');
        res.push(v().querySelector('.pos').textContent);
        const tecla = (el, key) => el.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true }));
        tecla(v(), 'ArrowLeft'); res.push(v().querySelector('.pos').textContent); tecla(v(), 'ArrowRight'); tecla(v().querySelector('#v-label'), 'ArrowRight');
        res.push(v().querySelector('.pos').textContent);
        const img = v().querySelector('.vimg');
        img.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, clientX: 300 })); dlgTop().dispatchEvent(new PointerEvent('pointerup', { bubbles: true, clientX: 200 }));
        res.push(v().querySelector('.pos').textContent);
        img.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, clientX: 300 })); dlgTop().dispatchEvent(new PointerEvent('pointerup', { bubbles: true, clientX: 290 }));
        dlgTop().dispatchEvent(new PointerEvent('pointerup', { bubbles: true, clientX: 0 }));
        res.push(v().querySelector('.pos').textContent);
        await clica('[data-v="prev"]', 30); await clica('[data-v="next"]', 30); v().querySelector('.vtop').click();
        // a capa: o servidor que falha e o que dá certo
        await clica('[data-v="next"]', 30); F('PUT', '^api/rooms/', { __erro: 'Não salvou' }); await clica('[data-v="cover"]', 150); res.push(ultimo());
        F('PUT', '^api/rooms/', SALVA); await clica('[data-v="cover"]', 150); res.push(ultimo());
        // a legenda
        const lb = v().querySelector('#v-label'); lb.value = ' Estante Exemplo '; lb.dispatchEvent(new Event('change', { bubbles: true })); await dorme(150); res.push(ultimo());
        F('PUT', '^api/rooms/', { __erro: 'Sem legenda' }); lb.dispatchEvent(new Event('change', { bubbles: true })); await dorme(150); res.push(ultimo());
        dlgTop().dispatchEvent(new Event('change', { bubbles: true }));
        // tirar do cômodo: não; sim, com a capa antes, depois e na própria
        F('PUT', '^api/rooms/', SALVA);
        await clica('[data-v="remove"]', 120); await resp('0'); await dorme(80); res.push(SALA().photos.length);
        await clica('[data-v="remove"]', 120); await resp('1'); await dorme(200); res.push(ultimo(), SALA().photos.length);
        await clica('[data-v="remove"]', 120); await resp('1'); await dorme(200); await clica('[data-v="remove"]', 120); await resp('1'); await dorme(250);
        res.push(SALA().photos.length, !!document.querySelector('dialog.viewer[open]'));
        // a foto de um item (sem cômodo) e com a IA desligada: sem os botões do cômodo
        const it = T.D.items.find((x) => (x.photos || []).length);
        T.S.settings.ai = false; T.openViewer({ photos: it.photos.map((f) => ({ file: f, label: '' })) }); await dorme(120);
        res.push(!!v().querySelector('[data-v="cover"]'), !!v().querySelector('[data-v="catalog"]')); await clica('[data-v="close"]', 150); T.S.settings.ai = true;
        // os itens da foto, Adicionar item e Catalogar com ela
        const cz = T.D.roomById.get('cozinha');
        T.openViewer({ photos: cz.photos, roomId: 'cozinha' }); await dorme(120);
        const lk = v().querySelector('[data-v="item"]'); if (lk) { lk.click(); await dorme(400); res.push(location.hash.startsWith('#/i/')); } else res.push('sem itens');
        location.hash = '#/'; await dorme(200);
        T.openViewer({ photos: cz.photos, roomId: 'cozinha' }); await dorme(120); await clica('[data-v="additem"]', 400); res.push(!!dlgTop() && !!dlgTop().querySelector('[data-ed-form]'));
        await clica('[data-ed="cancel"]', 150); await dorme(100);
        T.openViewer({ photos: cz.photos, roomId: 'cozinha' }); await dorme(120); await clica('[data-v="catalog"]', 400); res.push(!!dlgTop() && !!dlgTop().querySelector('[data-ct]'));
        await clica('[data-ct="cancel"]', 150); await dorme(100); if (dlgTop()) { await resp('1'); await dorme(100); }
        Flimpa(); return res"""),
         ["3 de 3", "2 de 3", "3 de 3", "1 de 3", "1 de 3", "Não salvou", "Capa do cômodo atualizada", "Legenda salva", "Sem legenda", 3,
          "Foto retirada do cômodo", 2, 0, False, False, False, True, True, True], "a foto do cômodo: as setas, deslizar, a capa, a legenda, tirar do cômodo, os itens, Adicionar e Catalogar")

    # -- fechar e seguir: sem a entrada no histórico; o Voltar que não chega
    r.eq(await js("""const res = [];
        T.openViewer({ photos: T.D.roomById.get('quarto').photos, roomId: 'quarto' }); await dorme(120);
        history.replaceState(null, ''); await clica('[data-v="additem"]', 300); res.push(!!dlgTop() && !!dlgTop().querySelector('[data-ed-form]'));
        await clica('[data-ed="cancel"]', 150); await dorme(150);
        T.openViewer({ photos: T.D.roomById.get('quarto').photos, roomId: 'quarto' }); await dorme(120);
        const hb = history.back; history.back = () => {};
        try { await clica('[data-v="additem"]', 900); } finally { history.back = hb; }
        res.push(!!dlgTop() && !!dlgTop().querySelector('[data-ed-form]'));
        await clica('[data-ed="cancel"]', 150); await dorme(150);
        return res"""), [True, True], "fechar e seguir: sem a entrada no histórico e o Voltar que não chega")

    # -- Novo cômodo: o código sugerido, o código escrito, sem nome, o servidor que falha, o Enter cria
    r.eq(await js("""const res = [];
        T.openRoomNew(); await dorme(120);
        const f = dlgTop().querySelector('[data-rn]');
        f.name.value = 'Garagem Exemplo'; f.name.dispatchEvent(new Event('input', { bubbles: true })); res.push(f.code.value);
        f.code.value = 'GX'; f.code.dispatchEvent(new Event('input', { bubbles: true }));
        f.name.value = 'Garagem Exemplo 2'; f.name.dispatchEvent(new Event('input', { bubbles: true })); res.push(f.code.value);
        f.name.value = ' '; await clica('[data-ok]', 80); res.push(dlgTop().querySelector('[data-err]').textContent);
        f.name.value = 'Garagem Exemplo'; F('POST', '^api/rooms$', { __erro: 'Nome repetido' });
        f.code.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true })); await dorme(120); res.push(dlgTop().querySelector('[data-err]').textContent);
        f.code.dispatchEvent(new KeyboardEvent('keydown', { key: 'a', bubbles: true }));
        Flimpa(); f.code.value = ''; f.requestSubmit(); await dorme(600); res.push(ultimo(), location.hash.startsWith('#/c/'));
        T.openRoomNew(); await dorme(120); await clica('[data-x]', 150); res.push(!document.querySelector('[data-rn]'));
        return res"""), ["GAR", "GX", "Dê um nome ao cômodo.", "Nome repetido", "Garagem Exemplo criado", True, True],
         "Novo cômodo: o código sugerido e o escrito, sem nome, o erro do servidor, o Enter e o Criar")

    # -- Editar cômodo: as fotos (capa, apagar, legenda, a ordem), os arquivos que não são foto, sem nome, o erro, apagar
    r.eq(await js("""const res = [];
        T.openRoomEdit('nao-ha');
        const g = T.D.rooms.find((x) => x.name === 'Garagem Exemplo');
        T.openRoomEdit('escritorio'); await dorme(150);
        const d = () => dlgTop();
        const cl = async (s) => { d().querySelector(s).click(); await dorme(60); };
        const ordem = () => [...d().querySelectorAll('.rph img')].map((i) => i.getAttribute('src').split('/').pop().split('?')[0].replace('.jpg', '')).join();
        res.push(ordem());
        await cl('[data-re="cover"][data-i="1"]'); res.push(d().querySelector('[data-re="cover"][aria-pressed="true"]').dataset.i);
        const lab = d().querySelector('[data-re-label="0"]'); lab.value = 'Mesa Exemplo'; lab.dispatchEvent(new Event('input', { bubbles: true }));
        // a ordem pela alça: fora da lista, de verdade, pelo teclado
        const avisa = (de, para, teclado) => d().querySelector('.grip').dispatchEvent(new CustomEvent('arrastou', { bubbles: true, detail: { grupo: 'foto', de, para, teclado } }));
        avisa(0, 9); d().querySelector('.grip').dispatchEvent(new CustomEvent('arrastou', { bubbles: true, detail: { grupo: 'comodo', de: 0, para: 1 } }));
        avisa(1, 0, true); await dorme(40); res.push(ordem(), d().querySelector('[data-re="cover"][aria-pressed="true"]').dataset.i);
        // os arquivos que não são foto (um, depois dois)
        const solta = (fs) => { const dt = new DataTransfer(); fs.forEach((x) => dt.items.add(x)); const f = d().querySelector('[data-re-form]');
          f.dispatchEvent(new DragEvent('dragover', { bubbles: true, cancelable: true, dataTransfer: dt })); f.dispatchEvent(new DragEvent('drop', { bubbles: true, cancelable: true, dataTransfer: dt })); };
        solta([new File(['x'], 'a.txt', { type: 'text/plain' })]); await dorme(60); res.push(ultimo());
        solta([new File(['x'], 'a.txt', { type: 'text/plain' }), new File(['y'], 'b.pdf', { type: 'application/pdf' })]); await dorme(60); res.push(ultimo());
        // apagar a foto antes da capa e a da capa
        await cl('[data-re="cover"][data-i="1"]'); await cl('[data-re="rm"][data-i="0"]'); res.push(d().querySelectorAll('.rph').length, d().querySelector('[data-re="cover"][aria-pressed="true"]').dataset.i);
        await cl('[data-re="rm"][data-i="0"]'); res.push(d().querySelectorAll('.rph').length);
        // sem nome; o servidor que falha; salvar
        const nm = d().querySelector('#re-name'); nm.value = ' '; nm.dispatchEvent(new Event('input', { bubbles: true }));
        await cl('[data-re="save"]'); res.push(d().querySelector('[data-err]').textContent);
        nm.value = 'Escritório'; nm.dispatchEvent(new Event('input', { bubbles: true }));
        F('PUT', '^api/rooms/', { __erro: 'Não gravou' }); d().querySelector('[data-re-form]').requestSubmit(); await dorme(120); res.push(d().querySelector('[data-err]').textContent);
        F('PUT', '^api/rooms/', SALVA); await cl('[data-re="save"]'); await dorme(150); res.push(ultimo());
        // apagar: com itens não deixa; um vazio: não, o erro, sim
        T.openRoomEdit('sala'); await dorme(120); await cl('[data-re="delete"]'); res.push(ultimo().startsWith('Mova ou apague')); await cl('[data-re="cancel"]');
        T.openRoomEdit(g.id); await dorme(120);
        d().querySelector('[data-re]').closest('dialog').querySelector('.dlg-b').click();
        await cl('[data-re="delete"]'); await resp('0'); await dorme(80);
        F('DELETE', '^api/rooms/', { __erro: 'Não apagou' }); await cl('[data-re="delete"]'); await resp('1'); await dorme(150); res.push(ultimo());
        Flimpa(); await cl('[data-re="delete"]'); await resp('1'); await dorme(600); res.push(ultimo(), location.hash);
        return res"""), ["escritorio-1,escritorio-2", "1", "escritorio-2,escritorio-1", "0", "Escolha uma foto em JPG ou PNG.",
         "2 arquivos não são imagens e ficaram de fora.", 1, "0", 0, "Dê um nome ao cômodo.", "Não gravou", "Cômodo salvo", True, "Não apagou",
         "Cômodo apagado", "#/comodos"],
         "Editar cômodo: a capa, a legenda, a ordem pela alça, os arquivos que não são foto, apagar fotos, sem nome, o erro e Apagar cômodo")

    # -- o Adicionar: o que a tela diz (a busca com consumíveis, com bens, com um cômodo), um só tipo, o menu
    r.eq(await js("""const res = [];
        const onde = () => { const d = dlgTop(); if (!d) return null; const f = d.querySelector('[data-ed-form]'); const t = d.querySelector('h2') ? d.querySelector('h2').textContent.trim() : '';
          return t; };
        const fecha = async () => { const d = dlgTop(); if (!d) return; const c = d.querySelector('[data-ed="cancel"], [data-x], [data-re="cancel"], [data-ct="cancel"]'); if (c) c.click(); await dorme(150);
          };
        const ci = T.D.consItems, bi = T.D.bensItems; T.D.consItems = [T.D.items[0]]; T.D.bensItems = [T.D.items[0]];
        const abre = async (b) => { T.base = b; await T.openAddMenu(); await dorme(150); const t = onde(); await fecha(); return t; };
        res.push(await abre({ name: 'search', q: { tipo: 'consumiveis' } }));
        res.push(await abre({ name: 'search', q: { tipo: 'veiculos' } }));
        res.push(await abre({ name: 'search', q: { tipo: 'outros' } }));
        res.push(await abre({ name: 'search', q: { tipo: 'casa', room: 'sala', cat: 'eletronicos' } }));
        T.D.consItems = ci; T.D.bensItems = bi;
        res.push(await abre({ name: 'cons' }), await abre({ name: 'bens' }), await abre({ name: 'cats' }), await abre({ name: 'vendas' }));
        res.push(await abre({ name: 'room', id: 'sala' }));
        // o menu: cada linha
        for (const go of ['item', 'bem', 'cons', 'catalog']) {
          T.base = { name: 'home' }; await T.openAddMenu(); await dorme(150);
          const bt = dlgTop().querySelector('[data-go="' + go + '"]'); res.push(go + ':' + !!bt); if (bt) { bt.click(); await dorme(500); res.push(onde()); await fecha(); } else await fecha();
        }
        T.base = { name: 'home' }; await T.openAddMenu(); await dorme(150); dlgTop().querySelector('.dlg-b').click(); await clica('[data-x]', 150);
        // um tipo só: direto no editor
        const st = { ...T.S.settings }; Object.assign(T.S.settings, { bens: false, consumiveis: false, ai: false }); T.derive();
        T.base = { name: 'home' }; await T.openAddMenu(); await dorme(200); res.push(onde()); await fecha();
        Object.assign(T.S.settings, st); T.derive(); T.base = { name: 'home' };
        location.hash = '#/'; await dorme(200);
        return res"""), ["Novo consumível", "Novo bem", "Novo bem", "Adicionar", "Novo consumível", "Novo bem", "Nova categoria",
         "Pôr à venda", "Adicionar", "item:true", "Novo item", "bem:true", "Novo bem", "cons:true", "Novo consumível", "catalog:true",
         "Catalogar itens com IA", "Novo item"], "o Adicionar: o que a busca diz, cada tela, cada linha do menu e um tipo só")

    # -- backups e versões: o servidor que falha, a pasta share que não há, nenhum, restaurar com erro e certo
    # (1.174.1: o Abrir tudo no cabeçalho da janela, antes do X, e não mais no começo do corpo)
    r.eq(await js("""const res = [];
        const corpo = () => dlgTop().querySelector('.dlg-b').textContent.trim();
        F('GET', '^api/backups$', { __erro: 'Sem a pasta' }); T.openBackups(); await dorme(150); res.push(corpo()); await clica('[data-x]', 150);
        F('GET', '^api/backups$', { available: false }); T.openBackups(); await dorme(150); res.push(corpo()); await clica('[data-x]', 150);
        F('GET', '^api/backups$', {}); T.openBackups(); await dorme(150); res.push(corpo()); await clica('[data-x]', 150);
        F('GET', '^api/backups$', { backups: [{ name: 'inventario-exemplo.zip', date: '2026-11-04T10:00:00', size: 2048 }] }); T.openBackups(); await dorme(150);
        dlgTop().querySelector('.dlg-b').click();
        await clica('[data-bk="0"]', 120); await resp('0'); await dorme(80);
        F('POST', '^api/backups/restore$', { __erro: 'Backup estragado' }); await clica('[data-bk="0"]', 120); await resp('1'); await dorme(150); res.push(ultimo());
        F('POST', '^api/backups/restore$', {}); await clica('[data-bk="0"]', 120); await resp('1'); await dorme(400); res.push(ultimo(), !document.querySelector('[data-slot="bks"]'));
        F('GET', '^api/history$', { __erro: 'Sem versões' }); T.openVersions(); await dorme(150); res.push(corpo()); await clica('[data-x]', 150);
        F('GET', '^api/history$', {}); T.openVersions(); await dorme(150); res.push(corpo()); await clica('[data-x]', 150);
        F('GET', '^api/history$', { history: [{ name: 'v1', date: '2026-11-04T10:00:00', reason: 'import' }, { name: 'v2', date: '2026-11-03T10:00:00', items: 3, rooms: 2, reason: 'outra' }] });
        T.openVersions(); await dorme(150); res.push(corpo().replace(/\\s+/g, ' ').includes('antes de importar'), corpo().includes('automática'));
        dlgTop().querySelector('.dlg-b').click();
        F('POST', '^api/history/restore$', { __erro: 'Versão estragada' }); await clica('[data-ver="1"]', 120); await resp('1'); await dorme(150); res.push(ultimo());
        await clica('[data-ver="0"]', 120); await resp('0'); await dorme(80);
        F('POST', '^api/history/restore$', {}); await clica('[data-ver="0"]', 120); await resp('1'); await dorme(400); res.push(ultimo(), !document.querySelector('[data-slot="versions"]'));
        // criar backup com erro; baixar pela prévia
        const bt = document.createElement('button'); F('POST', '^api/backups$', { __erro: 'Disco cheio' }); await T.createBackup(bt); res.push(ultimo(), bt.disabled);
        window.INV_EXPORT = (k) => 'Na prévia: ' + k; T.download('csv'); res.push(ultimo()); delete window.INV_EXPORT;
        Flimpa(); return res"""), ["Sem a pastaTentar de novo", "O app não consegue gravar na pasta do Home Assistant onde ficam os backups. Confira se há espaço livre e "
         "reinicie o InventarIA em Configurações › Aplicativos do Home Assistant.", "Nenhum backup. Toque em Criar backup.",
         "Backup estragado", "Backup restaurado", True, "Sem versõesTentar de novo", "Nenhuma versão anterior. A primeira aparece depois que você mudar alguma coisa.", True, True,
         "Versão estragada", "Versão restaurada", True, "Disco cheio", False, "Na prévia: csv"], "backups e versões: o erro, sem a pasta share, nenhum, restaurar com erro e certo, criar com erro")

    # -- Apagar tudo: o que sai (cômodos, itens, bens, consumíveis), não, o erro; a cor que não grava
    r.eq(await js("""const res = [];
        T.eraseAll(); await dorme(120); res.push(dlgTop().textContent.replace(/\\s+/g, ' ').trim().slice(0, 60)); await resp('0'); await dorme(80);
        const it0 = T.S.items, ro0 = T.S.rooms;
        T.S.items = [T.S.items[0]]; T.S.rooms = T.S.rooms.filter((x) => x.id === T.S.items[0].room);
        T.eraseAll(); await dorme(120); res.push(dlgTop().textContent.replace(/\\s+/g, ' ').trim().slice(0, 40)); await resp('0'); await dorme(80);
        T.S.items = []; T.S.rooms = [];
        T.eraseAll(); await dorme(120); res.push(dlgTop().textContent.replace(/\\s+/g, ' ').trim().slice(0, 30));
        T.S.items = it0; T.S.rooms = ro0;
        F('POST', '^api/erase$', { __erro: 'Não apagou' }); await resp('1'); await dorme(150); res.push(ultimo());
        F('PUT', '^api/settings$', { __erro: 'Sem gravar' }); const antes = T.accentOf(); T.setAccent('azul'); await dorme(150); res.push(ultimo(), T.accentOf() === antes);
        Flimpa(); return res"""), ["Apagar tudo?Abrir tudo Saem 6 cômodos e 38 itens. As categor", "Apagar tudo?Abrir tudo Saem 1 cômodo e 1",
         "Apagar tudo?Abrir tudo As cate", "Não apagou", "Sem gravar", True], "Apagar tudo: o que sai, nada, o erro; a cor que não grava volta")


main("e2e_cob_comodos", body)
