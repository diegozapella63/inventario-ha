"""Cobertura da tela (PADROES.md, «Toda mudança», item 3): os toques, as chaves e as teclas que a tela trata em um lugar só
(o `click`, o `change` e o `keydown` do documento), com o que quase nunca acontece: o botão de um item que não existe mais,
a seleção que já acabou, a chave que o servidor não gravou, o atalho com uma janela aberta. Pelo Run.por_dentro (o
window.INV_T) e a API trocada por dentro (o window.F). Itens da casa de teste (inventada)."""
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
      // um botão solto no documento, tocado e tirado: o que o `click` do documento faz com ele
      window.toca = async (attrs, ms = 60) => { const b = document.createElement('button'); b.type = 'button';
        Object.entries(attrs).forEach(([k, v]) => b.setAttribute(k, v)); document.body.append(b); b.click(); await dorme(ms); b.remove(); };
      window.muda = async (attrs, v, ms = 120) => { const i = document.createElement('input'); Object.entries(attrs).forEach(([k, x]) => i.setAttribute(k, x));
        if (i.type === 'checkbox') i.checked = v; else i.value = v; document.body.append(i); i.dispatchEvent(new Event('change', { bubbles: true })); await dorme(ms); const d = i.disabled; i.remove(); return d; };
      window.abertas = () => document.querySelectorAll('dialog[open]').length;
      return true""")

    # -- o botão de um item que não existe mais (apagado em outro aparelho): nada abre
    r.eq(await js("""
        const acts = ['viewer-item', 'gal', 'item-edit', 'web-photo', 'item-news', 'item-news-del', 'item-rec', 'item-par', 'item-rec-del',
          'item-par-del', 'fipe-usar', 'venda-por', 'venda-tirar', 'venda-vendido', 'linha-dur', 'dur-mais', 'dur-menos',
          'item-dup', 'item-devolvido', 'tarefa-nova', 'item-move', 'news-open', 'rec-open', 'par-open', 'app-del', 'app-rename', 'app-open'];
        for (const a of acts) await toca({ 'data-act': a, 'data-id': 'nao-ha' }, 20);
        await toca({ 'data-act': 'viewer-room', 'data-room': 'nao-ha', 'data-i': '0' });
        await toca({ 'data-act': 'sheet-close' }); await toca({ 'data-act': 'nao-existe' });
        // a seleção que já acabou
        T.SEL = null; for (const a of ['sel-toggle', 'sel-change', 'sel-venda', 'sel-juntar', 'sel-all']) await toca({ 'data-act': a, 'data-id': 'nao-ha' }, 20);
        // a barra do Uso da IA fora do cartão dela
        await toca({ 'data-usage-day': '2026-11-04' });
        return [abertas(), ultimo()]"""), [0, ""], "o botão de um item que não existe, a seleção que acabou e a barra solta: nada abre")

    # -- o Adicionar item e o Catalogar de cada tela, o Falar num cômodo, o PDF na prévia
    r.eq(await js("""const res = [];
        const h2 = () => { const d = [...document.querySelectorAll('dialog[open]')].pop(); return d ? d.querySelector('h2').textContent.trim() : null; };
        const fecha = async () => { const d = [...document.querySelectorAll('dialog[open]')].pop(); if (!d) return;
          const x = d.querySelector('[data-ed="cancel"], [data-ct="cancel"], [data-x]'); if (x) x.click(); await dorme(200); if (abertas()) { await resp('1'); await dorme(150); } };
        for (const bs of [{ name: 'room', id: 'sala' }, { name: 'bens' }, { name: 'cons' }, { name: 'home' }]) {
          T.base = bs; await toca({ 'data-act': 'item-new' }, 300); res.push(h2()); await fecha(); }
        T.base = { name: 'room', id: 'sala' }; await toca({ 'data-act': 'catalog' }, 300); res.push(h2()); await fecha();
        await toca({ 'data-act': 'catalog', 'data-room': 'cozinha' }, 300); res.push(h2()); await fecha();
        T.base = { name: 'home' };
        window.INV_PRINT = 'Na prévia não imprime'; await toca({ 'data-act': 'print' }); res.push(ultimo());
        const a = document.createElement('a'); a.href = 'api/relatorio.pdf'; a.dataset.act = 'rep-pdf'; document.body.append(a); a.click(); await dorme(60); a.remove();
        delete window.INV_PRINT; res.push(ultimo());
        return res"""), ["Novo item", "Novo bem", "Novo consumível", "Novo item", "Catalogar itens com IA", "Catalogar itens com IA",
         "Na prévia não imprime", "Na prévia não imprime"], "o Adicionar item e o Catalogar de cada tela, e o PDF na prévia")

    # -- as chaves das Opções: cada uma ligada e desligada, e o servidor que não grava
    r.eq(await js("""const res = [];
        F('PUT', '^api/settings$', {});
        const st = JSON.parse(JSON.stringify(T.S.settings));
        for (const k of ['ai-on', 'zones-on', 'sensors-on', 'news-on', 'bens-on', 'itens-on', 'cons-on', 'consc-on', 'correria-on', 'deprec-on', 'gar-on']) {
          await muda({ type: 'checkbox', 'data-input': k }, true, 80); const a = ultimo();
          await muda({ type: 'checkbox', 'data-input': k }, false, 80); res.push(a + ' / ' + ultimo());
        }
        Object.assign(T.S.settings, st); T.derive();
        F('PUT', '^api/settings$', { __erro: 'Não gravou' });
        const d = await muda({ type: 'checkbox', 'data-input': 'zones-on' }, true); res.push(ultimo(), d);
        for (const k of ['ai-entity', 'ai-chat', 'ai-search', 'voice-stt']) { await muda({ 'data-input': k }, 'ai_task.exemplo'); res.push(ultimo()); }
        Flimpa(); F('PUT', '^api/settings$', {});
        for (const k of ['ai-entity', 'ai-chat', 'ai-search']) { await muda({ 'data-input': k }, st[k.replace('-', '_')] || ''); res.push(ultimo()); }
        await muda({ type: 'checkbox', 'data-input': 'accent', value: 'azul' }, false); await muda({ 'data-input': 'nao-ha' }, 'x');
        Flimpa(); Object.assign(T.S.settings, st); T.derive(); T.renderView(false);
        return res"""), ["IA ligada / IA desligada", "Zonas ligadas / Zonas desligadas",
         "Sensores criados no Home Assistant / Sensores desligados: saíram do Home Assistant", "Novidades ligadas / Novidades desligadas",
         "Bens ligados / Bens desligados", "Itens da casa ligados / Itens da casa desligados", "Consumíveis ligados / Consumíveis desligados",
         "Consumíveis por cômodo ligados / Consumíveis por cômodo desligados", "CorrerIA ligado / CorrerIA desligado",
         "Valor de hoje ligado / Valor de hoje desligado", "Garantia ligada / Garantia desligada", "Não gravou", False, "Não gravou", "Não gravou",
         "Não gravou", "Não gravou", "IA para ler fotos e PDFs atualizada", "IA para conversar atualizada", "IA para pesquisar na internet atualizada"],
         "as chaves das Opções ligadas e desligadas, e o servidor que não grava")

    # -- as teclas: as abas do Mais (Home e End), o Ctrl+Enter numa janela, o / e o N
    r.eq(await js("""const res = [];
        const tecla = (el, key, o = {}) => el.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true, ...o }));
        location.hash = '#/config'; await dorme(400);
        const tab = () => document.querySelector('.more-tabs [role="tab"][aria-selected="true"]');
        tecla(tab(), 'End'); await dorme(200); res.push(tab().dataset.tab);
        tecla(tab(), 'Home'); await dorme(200); res.push(tab().dataset.tab);
        tecla(tab(), 'ArrowLeft'); await dorme(200); res.push(tab().dataset.tab);
        tecla(tab(), 'ArrowRight'); await dorme(200); res.push(tab().dataset.tab);
        tecla(tab(), 'a');
        // uma janela aberta: o Ctrl+Enter salva, as outras teclas ficam com ela
        T.openRoomNew(); await dorme(150); tecla(document.body, 'n'); res.push(abertas());
        tecla(document.body, 'Enter', { ctrlKey: true }); await dorme(100); res.push(abertas());
        await clica('[data-x]', 200);
        location.hash = '#/'; await dorme(300);
        tecla(document.body, 'n', { ctrlKey: true }); res.push(abertas());
        const hq = document.querySelector('[data-input="home-q"]');
        if (hq) { hq.value = ''; tecla(hq, '/'); await dorme(300); res.push(location.hash); location.hash = '#/'; await dorme(300); } else res.push('sem a busca do Agora');
        const inp = document.createElement('input'); document.body.append(inp); tecla(inp, 'n'); inp.remove(); res.push(abertas());
        tecla(document.body, '/'); await dorme(300); res.push(location.hash);
        tecla(document.body, '/'); await dorme(100); res.push(document.activeElement && document.activeElement.dataset.input);
        tecla(document.body, 'N'); await dorme(300); res.push(abertas());
        const d = [...document.querySelectorAll('dialog[open]')].pop(); d.querySelector('[data-ed="cancel"]').click(); await dorme(200);
        location.hash = '#/'; await dorme(300);
        return res"""), ["opcoes", "integracoes", "opcoes", "integracoes", 1, 1, 0, "#/buscar", 0, "#/buscar", "search-q", 1],
         "as teclas: as abas, o Ctrl+Enter numa janela, o / e o N")


main("e2e_cob_soltos", body)
