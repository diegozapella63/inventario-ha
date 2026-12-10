"""Cobertura da tela (PADROES.md, «Toda mudança», item 3): o Catalogar itens com IA e o Falar, com o que quase nunca
acontece. Pelo Run.por_dentro (o window.INV_T) e a API trocada por dentro (o window.F): a IA desligada ou sem responder,
o arquivo que não é foto, a leitura velha, o erro com o texto da IA, a revisão (o item sem nome, o valor errado, sem
cômodo, cada um no seu, desmarcar, a categoria), o Adicionar que falha e o que vai, o Falar sem microfone, sem ouvir
nada, com a IA e sem ela. Itens e falas inventados."""
from e2e_lib import INV_FAKE, main


async def body(r, p):
    r.start(search=False)
    r.app.request("PUT", "api/settings", {"zones": True})
    b = await r.browser(p)
    ctx, pg = await r.page(b, "pc", "dark", sem_csp=True)
    await r.por_dentro(pg, "#/", "#view")
    r.check(await pg.evaluate(INV_FAKE), "a API trocada por dentro")

    async def js(expr, arg=None):
        return await pg.evaluate(f"async (arg) => {{ const T = window.INV_T; {expr} }}", arg)

    await js("""
      const oc = HTMLInputElement.prototype.click;
      HTMLInputElement.prototype.click = function () { if (this.type === 'file' && window.ESCOLHE) { const dt = new DataTransfer(); ESCOLHE.forEach((f) => dt.items.add(f)); this.files = dt.files; this.dispatchEvent(new Event('change', { bubbles: true })); return; } return oc.call(this); };
      window.ct = async (a, ms = 120) => { const b = topo().querySelector('[data-ct="' + a + '"]'); if (b) b.click(); await dorme(ms); return !!b; };
      window.corpo = () => topo().querySelector('[data-slot="body"]').textContent.replace(/\\s+/g, ' ').trim();
      window.muda = (sel, v, ev = 'change') => { const e = topo().querySelector(sel); if (e.type === 'checkbox') e.checked = v; else e.value = v; e.dispatchEvent(new Event(ev, { bubbles: true })); };
      window.PRONTA = { at: Date.now() + 1e9, data: { ready: true, entities: [] } };
      window.R = T.D.rooms.map((x) => x.id);
      window.LOTE = (b) => ({ rev: T.S.rev, items: b.items.map((x, i) => Object.assign({}, x, { id: 'lote-ex-' + i + '-' + Date.now(), photos: [] })) });
      return true""")

    # -- a IA desligada, a IA que não responde, o arquivo que não é foto, a foto do cômodo
    r.eq(await js("""const res = [];
        T.S.settings.ai = false; await T.openCatalog(); res.push(ultimo().slice(0, 12)); T.S.settings.ai = true;
        T.aiCache = { at: Date.now() + 1e9, data: { ready: false, reason: 'error', message: 'Sem resposta Exemplo', entities: [] } };
        await T.openCatalog(); await dorme(80); res.push(!!(topo() && topo().querySelector('[data-ct]')));
        T.aiCache = PRONTA;
        T.openCatalog({ room: 'nao-ha' }); await dorme(150);
        ESCOLHE = [new File(['x'], 'a.pdf', { type: 'application/pdf' })]; await ct('upload', 150); res.push(ultimo());
        ESCOLHE = []; await ct('upload', 80);
        await ct('roomphoto', 150); await clica('[data-x]', 120); res.push(!!topo().querySelector('[data-ct]'));
        await ct('cancel', 150); return res"""),
         ["A IA está de", False, "Escolha um arquivo de imagem (JPG ou PNG).", True], "a IA desligada, sem responder, o arquivo que não é foto")

    # -- a leitura: a velha, o erro com o texto, o Voltar, os itens e a revisão
    r.eq(await js("""const res = [];
        T.openCatalog({ file: 'nao.jpg' }); await dorme(150);
        let k = 0; F('POST', '^api/ai/identify$', async () => { k++; if (k === 1) { await dorme(200); return { items: [{ name: 'Velho' }] }; } throw Object.assign(new Error('A IA não leu'), { status: 500, data: { raw: 'texto da IA' } }); });
        muda('[data-ct-in="hint"]', 'Dica Exemplo', 'input');
        topo().querySelector('[data-ct-in="hint"]').dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true })); await dorme(20);
        await ct('stop', 20); await ct('read', 400); res.push(corpo().includes('A IA não leu'), corpo().includes('texto da IA'), corpo().includes('Velho'));
        await ct('back', 100); res.push(!!topo().querySelector('[data-ct="read"]'));
        F('POST', '^api/ai/identify$', { example: true, entity: 'ai_task.exemplo', items: [
          { name: 'Copo Exemplo', room: R[1], cat: 'outros', value: 10, existing: 'Copo velho', confidence: 'baixa' },
          { name: 'Prato Exemplo', zone: 'Zona IA', qty: '2' }, { name: 'Panela Exemplo', room: 'nao-ha', value: 50 }] });
        muda('[data-ct-in="zone"]', 'Zona Exemplo', 'input');
        await ct('read', 300); res.push(corpo().includes('Exemplo simulado'), corpo().includes('Parece'), topo().querySelectorAll('[data-rf="on"]:checked').length);
        muda('[data-ri="0"][data-rf="on"]', true); muda('[data-ri="0"][data-rf="name"]', '  ', 'input'); await ct('add', 100); res.push(ultimo());
        muda('[data-ri="0"][data-rf="name"]', 'Copo Exemplo', 'input'); muda('[data-ri="1"][data-rf="value"]', 'abc', 'input'); await ct('add', 100); res.push(ultimo());
        muda('[data-ri="1"][data-rf="value"]', '20', 'input');
        const cat = topo().querySelector('[data-ri="1"][data-rf="cat"]'); if (cat) muda('[data-ri="1"][data-rf="cat"]', cat.options[1].value);
        await ct('add', 100); res.push(ultimo().startsWith('Escolha o cômodo'));
        const rs = topo().querySelector('[data-ri="2"][data-rf="room"]'); if (rs) muda('[data-ri="2"][data-rf="room"]', R[0]); else muda('#c-room', R[0]);
        F('POST', '^api/items/batch$', { __erro: 'Não adicionou' }); await ct('add', 150); res.push(ultimo());
        Flimpa(); F('POST', '^api/items/batch$', LOTE); await ct('add', 400); res.push(ultimo().includes('itens adicionados'));
        return res"""),
         [True, True, False, True, True, True, 2, "Um dos itens está sem nome.", "Valor inválido em Prato Exemplo.", True, "Não adicionou", True],
         "a leitura: a velha, o erro com o texto da IA, o Voltar, a revisão e o Adicionar")

    # -- a revisão com um cômodo só: o de todos, a foto do cômodo, o Ver
    r.eq(await js("""const res = [];
        T.openCatalog({ room: R[0], file: 'nao.jpg' }); await dorme(150);
        F('POST', '^api/ai/identify$', { items: [{ name: 'Livro Exemplo', value: 30 }, { name: 'Caneta Exemplo', existing: 'Caneta' }] });
        await ct('read', 300); muda('#c-room', 'nao-ha'); muda('#c-room', R[1]);
        const keep = topo().querySelector('[data-ct-in="keep"]'); if (keep) muda('[data-ct-in="keep"]', false);
        topo().querySelector('[data-ct-pick="' + R[1] + '"]')?.click(); topo().querySelector('[data-ct-pick="' + R[0] + '"]')?.click(); await dorme(50);
        Flimpa(); F('POST', '^api/items/batch$', LOTE); await ct('add', 400); res.push(ultimo() === '1 item adicionado em ' + T.D.rooms.find((x) => x.id === R[0]).name); await acao(300); res.push(location.hash.startsWith('#/c/'));
        location.hash = '#/'; await dorme(250);
        T.openCatalog({ file: 'nao.jpg' }); await dorme(150); await ct('change', 80); res.push(!!topo().querySelector('[data-ct="upload"]'));
        await ct('cancel', 150); return res"""), [True, True, True],
         "a revisão com um cômodo só, o Ver e o Trocar a foto")

    # -- o Falar: sem microfone, sem ouvir nada, o que foi falado com a IA e sem ela, o erro, o Voltar
    r.eq(await js("""const res = [];
        let pcm = new Int16Array(10), falha = null;
        window.INV_RECORDER = class { constructor(cb) { this.cb = cb; } async start() { if (falha) throw falha; this.cb(0.5); } stop() { return pcm; } cancel() {} seconds() { return 1; } };
        falha = Object.assign(new Error('x'), { name: 'NotFoundError' });
        T.openCatalog({ voice: true }); await dorme(200); res.push(corpo().includes('Não achei um microfone')); falha = null;
        await ct('mic', 200); await ct('mic', 150); res.push(corpo().includes('Não ouvi nada'));
        pcm = new Int16Array(16000);
        window.INV_BACKEND = async () => { throw Object.assign(new Error('Fala não entendida'), { status: 500 }); };
        await ct('mic', 200); await ct('done', 300); res.push(corpo().includes('Fala não entendida'));
        window.INV_BACKEND = async () => ({ text: 'um copo de 10 reais e um prato' });
        F('POST', '^api/ai/text$', { __erro: 'A IA não separou' });
        await ct('mic', 200); await ct('done', 400); res.push(corpo().includes('A IA não separou'));
        F('POST', '^api/ai/text$', { room: R[0], items: [{ name: 'Copo Exemplo', value: 10 }, { name: 'Prato Exemplo', existing: 'Prato' }] });
        await ct('back', 200); await ct('done', 400); res.push(topo().querySelectorAll('[data-rf="on"]').length);
        await ct('back', 150); await ct('stop', 150); res.push(!!topo().querySelector('[data-ct="mic"]'));
        delete window.INV_BACKEND; await ct('cancel', 150); await resp('1'); await dorme(100);
        T.aiCache = { at: Date.now() + 1e9, data: { ready: false, entities: [] } };
        window.INV_BACKEND = async () => ({ text: 'mesa 300 reais, cadeira' });
        T.openCatalog({ voice: true, room: R[0] }); await dorme(200); await ct('mic', 150); await ct('done', 400);
        res.push(corpo().includes('Sem IA: separado pelas vírgulas'), topo().querySelectorAll('[data-rf="on"]').length);
        delete window.INV_BACKEND; delete window.INV_RECORDER; T.aiCache = PRONTA;
        await ct('cancel', 150); await resp('1'); await dorme(100);
        return res"""), [True, True, True, True, 2, True, True, 2],
         "o Falar: sem microfone, sem ouvir nada, o erro da fala, o erro da IA, os itens, sem a IA")


main("e2e_cob_catalogar", body)
