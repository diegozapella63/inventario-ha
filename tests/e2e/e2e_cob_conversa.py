"""Cobertura da tela (PADROES.md, «Toda mudança», item 3): a Conversa e o Falar, com o que quase nunca acontece. Pelo
Run.por_dentro (o window.INV_T) e a API trocada por dentro (o window.F): onde a pessoa está (o cômodo, a busca com os
filtros, os Dados, a ficha), as perguntas prontas guardadas de cada jeito e sem o armazenamento do aparelho, a resposta
vazia, o erro com o arquivo que volta, o PDF grande, o arquivo que não é foto, o microfone (sem ouvir nada, sem
permissão, fechado ouvindo), o Editar perguntas, os erros do microfone, o cartão do Falar e o separar o que foi falado.
Perguntas, itens e respostas inventados."""
from e2e_lib import INV_FAKE, main


async def body(r, p):
    r.start(search=False)
    r.app.request("PUT", "api/settings", {"consumiveis": True, "news": True})
    st, _, cons = r.app.request("POST", "api/rooms", {"kind": "consumiveis"})
    r.app.request("POST", "api/items", {"room": cons["room"]["id"], "name": "Detergente Exemplo", "dur": 30})
    b = await r.browser(p)
    ctx, pg = await r.page(b, "pc", "dark", sem_csp=True)
    await r.por_dentro(pg, "#/", "#view")
    r.check(await pg.evaluate(INV_FAKE), "a API trocada por dentro")

    async def js(expr, arg=None):
        return await pg.evaluate(f"async (arg) => {{ const T = window.INV_T; {expr} }}", arg)

    await js("""
      const oc = HTMLInputElement.prototype.click;
      HTMLInputElement.prototype.click = function () { if (this.type === 'file' && window.ESCOLHE) { const dt = new DataTransfer(); ESCOLHE.forEach((f) => dt.items.add(f)); this.files = dt.files; this.dispatchEvent(new Event('change')); return; } return oc.call(this); };
      window.chat = () => topo() && topo().classList.contains('chat') ? topo() : null;
      window.msgs = () => [...chat().querySelectorAll('[data-slot="msgs"] .msg')].map((m) => m.textContent.replace(/\\s+/g, ' ').trim());
      window.envia = async (t, ms = 150) => { const f = chat().querySelector('[data-chat]'); f.t.value = t; f.t.dispatchEvent(new Event('input', { bubbles: true })); f.requestSubmit(); await dorme(ms); };
      window.toca = async (sel, ms = 80) => { const b = chat().querySelector(sel); if (b) b.click(); await dorme(ms); return !!b; };
      window.pdf = (n, size = 10) => new File([new Uint8Array(size)], n, { type: 'application/pdf' });
      window.LSX = { get: Storage.prototype.getItem, set: Storage.prototype.setItem, rm: Storage.prototype.removeItem };
      window.semLS = (on) => { if (on) { const x = () => { throw new Error('sem armazenamento'); }; Storage.prototype.getItem = x; Storage.prototype.setItem = x; Storage.prototype.removeItem = x; }
        else { Storage.prototype.getItem = LSX.get; Storage.prototype.setItem = LSX.set; Storage.prototype.removeItem = LSX.rm; } };
      return true""")

    # -- onde a pessoa está, as ideias, as perguntas guardadas de cada jeito e sem o armazenamento do aparelho
    r.eq(await js("""const res = [], b0 = T.base, J = (x) => JSON.stringify(x);
        const sala = T.D.rooms[0];
        T.base = { name: 'room', id: sala.id }; let sc = T.chatScreen(); res.push(sc.room === sala.id, T.chatAbout(sc) === sala.name, T.chatAbout({ room: 'nao-ha' }));
        T.base = { name: 'search' }; sc = T.chatScreen(); res.push(sc.q, sc.filtros || '', T.chatAbout(sc));
        T.base = { name: 'search', q: { q: 'Ex', tipo: 'consumiveis', cat: 'c-outros' } }; sc = T.chatScreen(); res.push(sc.filtros, T.chatAbout(sc));
        T.base = { name: 'search', q: { tipo: 'itens', room: sala.id, cat: 'nao-ha' } }; sc = T.chatScreen(); res.push(sc.filtros);
        T.base = { name: 'data', tab: 'dados' }; sc = T.chatScreen(); res.push(sc.tab);
        res.push(T.chatAbout({ item: 'nao-ha' }), T.chatAbout({ view: 'news' }), T.chatAbout({ view: 'home' }));
        T.base = b0;
        res.push(T.chatIdeas({ view: 'news' }).slice(0, 3).join(' | '));
        const s = { ...T.S.settings }; T.S.settings.news = false; T.S.settings.consumiveis = false; T.derive();
        res.push(T.chatIdeas({ view: 'news' })[0]); Object.assign(T.S.settings, s); T.derive();
        const K = 'inv.perguntas';
        localStorage.setItem(K, 'nao json'); res.push(T.chatQuestions({}).length);
        localStorage.setItem(K, '{"a":1}'); res.push(T.chatQuestions({}).length);
        localStorage.setItem(K, J(['Pergunta Exemplo', ' ', 3])); res.push(J(T.chatQuestions({})));
        localStorage.setItem('inv.perguntas-fechadas', '{"a":1}'); res.push(T.edShut().size);
        semLS(true); res.push(T.chatQuestions({}).length); T.saveQuestions(null); T.saveQuestions(['x']); res.push(T.edShut().size); T.edToggle('mais'); semLS(false);
        localStorage.removeItem(K); localStorage.removeItem('inv.perguntas-fechadas');
        return res"""),
         [True, True, "este cômodo", "", "", "a busca", "Consumíveis · Outros", "a busca “Ex”", "Sala de estar", "dados",
          "este item", "as pesquisas da IA", "", "Alguma novidade importante? | Tem algum recall? | Qual consumível tem a melhor nota?",
          "Quais cômodos valem mais?", 6, 6, '["Pergunta Exemplo"]', 0, 6, 0],
         "chatScreen, chatAbout, chatIdeas e as perguntas guardadas (sem o armazenamento também)")

    # -- a Conversa: IA desligada, sem perguntas, a resposta vazia, o envio vazio e o repetido, o erro com o arquivo que volta
    r.eq(await js("""const res = [];
        T.S.settings.ai = false; T.openChat(); res.push(!!chat()); T.S.settings.ai = true;
        localStorage.setItem('inv.perguntas', '[]'); T.CHAT.msgs = []; T.openChat(); await dorme(100);
        res.push(!!chat().querySelector('.chat-ideas'), !!chat().querySelector('[data-ed-open]')); localStorage.removeItem('inv.perguntas');
        await envia('   '); res.push(msgs().length);
        F('POST', '^api/chat$', async () => { await dorme(200); return {}; });
        await envia('Primeira Exemplo', 20); await envia('Segunda Exemplo', 300); res.push(msgs().join(' / '));
        await toca('[data-clip]'); ESCOLHE = [pdf('nota.pdf')]; await toca('[data-op="arquivo"]', 150);
        res.push(chat().querySelectorAll('.chat-prev .chat-pdf').length);
        ESCOLHE = [pdf('grande.pdf', 15 * 1024 * 1024 + 1)]; await toca('[data-clip]'); await toca('[data-op="arquivo"]', 300); res.push(ultimo());
        ESCOLHE = [new File(['x'], 'b.txt', { type: 'text/plain' })]; await toca('[data-clip]'); await toca('[data-op="fotos"]', 150); res.push(ultimo());
        ESCOLHE = []; await toca('[data-clip]'); await toca('[data-op="arquivo"]', 50);
        F('POST', '^api/chat$', { __erro: 'A IA não respondeu' }); await envia('Com arquivo Exemplo', 200);
        res.push(msgs().slice(-1)[0], chat().querySelectorAll('.chat-prev').length);
        await toca('[data-file-rm="0"]'); res.push(chat().querySelectorAll('.chat-prev').length);
        F('POST', '^api/chat$', { reply: 'Resposta **Exemplo**' }); await toca('[data-retry]', 200); res.push(msgs().slice(-1)[0]);
        await toca('[data-clip]'); await toca('[data-op="camera"]', 300); res.push(!!document.querySelector('[data-cam="close"]') || ultimo().length > 0); await clica('[data-cam="close"]', 150);
        await toca('[data-new]'); res.push(msgs().length);
        await toca('[data-x]', 150); return res"""),
         [False, False, True, 0, "Primeira Exemplo / ", 1, "O arquivo passa de 15 MB, o máximo para anexar.", "Escolha uma foto ou um PDF.",
          "A IA não respondeuTentar de novo", 1, 0, "Resposta Exemplo", True, 0],
         "a Conversa: desligada, sem perguntas, a resposta vazia, os arquivos, o erro e o Tentar de novo")

    # -- o Editar perguntas: Mais perguntas fechado, o Adicionar vazio, o Enter, o Padrão e o Pronto
    r.eq(await js("""const res = [];
        F('POST', '^api/chat$', { reply: 'Ok' }); T.CHAT.msgs = []; T.openChat(); await dorme(100); await envia('Oi Exemplo', 200);
        await toca('[data-quick]'); await toca('[data-ed-open]'); res.push(!!chat().querySelector('[data-ed-in]'));
        await toca('[data-ed-fold="mais"]'); res.push(chat().querySelectorAll('[data-ed-put]').length);
        await toca('[data-ed-fold="mais"]'); res.push(chat().querySelectorAll('[data-ed-put]').length > 0);
        await toca('[data-ed-add]'); const n0 = chat().querySelectorAll('[data-ed-q]').length;
        const inp = chat().querySelector('[data-ed-in]'); inp.value = 'Nova Exemplo'; inp.dispatchEvent(new Event('input', { bubbles: true }));
        inp.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true })); await dorme(80); res.push(chat().querySelectorAll('[data-ed-q]').length - n0);
        const q0 = chat().querySelector('[data-ed-q]'); q0.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
        await toca('[data-ed-def]'); res.push(chat().querySelectorAll('[data-ed-q]').length);
        const inp2 = chat().querySelector('[data-ed-in]'); inp2.value = 'Rascunho Exemplo'; inp2.dispatchEvent(new Event('input', { bubbles: true }));
        await toca('[data-ed-ok]'); res.push(JSON.parse(localStorage.getItem('inv.perguntas') || '[]').slice(-1)[0]);
        await toca('[data-quick]'); await toca('[data-ed-open]'); await toca('[data-ed-def]'); await toca('[data-ed-ok]'); res.push(localStorage.getItem('inv.perguntas'));
        localStorage.removeItem('inv.perguntas-fechadas'); await toca('[data-x]', 150);
        return res"""), [True, 0, True, 1, 6, "Rascunho Exemplo",
          '["Quais cômodos valem mais?","Quantos itens tem cada categoria?","O que eu devia pôr no seguro?","Quanto vale a casa toda?","Quais são os 10 itens mais caros?","Quanto vale cada cômodo?","Rascunho Exemplo"]'], "o Editar perguntas: fechar as Mais, o Adicionar, o Enter, o Padrão e o Pronto")

    # -- o microfone da Conversa: sem ouvir nada, sem permissão, fechado ouvindo, o que foi falado
    r.eq(await js("""const res = [];
        T.S.voice = { ready: true, name: 'Fala Exemplo', engines: [] };
        let pcm = new Int16Array(10), falha = null;
        window.INV_RECORDER = class { constructor() {} async start() { if (falha) throw falha; } stop() { return pcm; } cancel() { res.push('cancel'); } };
        T.CHAT.msgs = []; T.openChat(); await dorme(100);
        await toca('[data-mic]'); await toca('[data-mic]', 150); res.push(ultimo());
        falha = Object.assign(new Error('x'), { name: 'NotAllowedError' }); await toca('[data-mic]', 150); res.push(ultimo().slice(0, 25)); falha = null;
        pcm = new Int16Array(16000); F('POST', '^api/chat$', { reply: 'Ouvi' });
        await toca('[data-mic]'); await toca('[data-mic]', 600); res.push(msgs().length > 0 || ultimo().length > 0);
        await toca('[data-mic]'); await toca('[data-mic-x]');
        await toca('[data-mic]'); await toca('[data-x]', 150);
        delete window.INV_RECORDER; return res"""),
         ["Não ouvi nada. Toque no microfone e fale.", "cancel", "O microfone está bloquead", True, "cancel"],
         "o microfone da Conversa: sem ouvir, sem permissão, o que foi falado, o Cancelar e fechar ouvindo")

    # -- os erros do microfone, o cartão do Falar, o separar o que foi falado
    r.eq(await js("""const res = [];
        for (const e of [{ name: 'SecurityError' }, { name: 'NotFoundError' }, { name: 'OverconstrainedError' }, { name: 'NotReadableError' }, { message: 'm' }, null, { name: 'Outro' }])
          res.push(T.micError(e).slice(0, 30));
        Object.defineProperty(navigator, 'mediaDevices', { value: undefined, configurable: true });
        try { await new T.Recorder(() => {}).start(); } catch (e) { res.push(e.name); } delete navigator.mediaDevices;
        F('GET', '^api/voice/status', { __erro: 'Fora' }); await T.loadVoice(true); res.push(T.S.voice.ready);
        const sl = document.createElement('div');
        T.S.voice = { ready: true, engine: 'stt.exemplo', missing: true, engines: [{ id: 'stt.exemplo', name: 'Exemplo' }], selected: '' };
        T.aiCache = { at: Date.now() + 1e9, data: { ready: false } }; T.renderVoicePanel(sl); res.push(sl.textContent.includes('O escolhido não foi encontrado'), sl.textContent.includes('vírgulas'), sl.querySelector('option').textContent);
        T.S.voice = { ready: false, reason: 'Sem fala Exemplo' }; T.renderVoicePanel(sl); res.push(sl.textContent.includes('Sem fala Exemplo') && !!sl.querySelector('.steps-box'));
        T.S.voice = { ready: false, fora: true, reason: 'Sem resposta Exemplo' }; T.renderVoicePanel(sl); res.push(sl.textContent.includes('Sem resposta Exemplo') && !sl.querySelector('.steps-box'));
        T.S.voice = null; T.renderVoicePanel(sl); res.push(sl.textContent.includes('Verificando'));
        T.aiCache = { at: Date.now() + 1e9, data: { ready: true, entities: [] } };
        const S = (t) => T.splitSpoken(t).map((x) => x.name + (x.value ? '=' + x.value : '') + (x.details ? '[' + x.details + ']' : '')).join(' | ');
        res.push(S(''), S('cafeteira por 499 reais, azul; sofá 2.499,90. e tapete de uns três mil reais e duas luminárias'), S('mesa, sem valor nenhum, x'));
        return res"""),
         ["O microfone está bloqueado par", "Não achei um microfone neste a", "Não achei um microfone neste a", "O microfone está sendo usado p",
          "Não consegui abrir o microfone", "Não consegui abrir o microfone", "Não consegui abrir o microfone", "NoApi", False, True, True,
          "Automático: stt.exemplo", True, True, True, "", "Cafeteira=499 | Azul | Sofá 2.499,90 | Tapete=3000 | Duas luminárias", "Mesa | Sem valor nenhum"],
         "os erros do microfone, o cartão do Falar e o separar o que foi falado")


main("e2e_cob_conversa", body)
