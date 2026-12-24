"""Cobertura da tela (PADROES.md, «Toda mudança», item 3): as funções pequenas do começo do app.js com o que quase nunca
acontece. Pelo Run.por_dentro (o window.INV_T): a duração, as categorias e as cores, o campo recusado, as datas, os
valores, o que o derive faz com dados estranhos, a API quando o servidor falha e os campos que fecham."""
from e2e_lib import main


async def body(r, p):
    r.start(search=False)
    b = await r.browser(p)
    ctx, pg = await r.page(b, "cel", "dark", sem_csp=True)
    await r.por_dentro(pg, "#/", ".tag, .welcome, #view .empty, .sec")

    async def js(expr, arg=None):
        return await pg.evaluate(f"async (arg) => {{ const T = window.INV_T; {expr} }}", arg)

    # a duração
    r.eq(await js("return [T.durText(0), T.durText(7), T.durText(14), T.durText(60), T.durText(730)]"),
         ["", "1 semana", "2 semanas", "2 meses", "2 anos"], "durText: nada, pronta e as unidades")
    r.eq(await js("return [T.durFim({}), T.durFim({ dur: 1, durAt: '2020-01-01' })]"), [False, True], "durFim: sem duração e acabada")
    r.eq(await js("return [T.durData(null), T.durAte({ dur: 3, createdAt: '2026-01-01' })]"), [None, "04/01/2026"],
         "durData sem item; o Dura até pelo cadastro")
    r.eq(await js("return [T.durPartes(0), T.durPartes(730)]"), [["", 30], [2, 365]], "durPartes")
    r.eq(await js("const h = new Date(2026, 10, 4); return ['2026-11-01', '2026-11-05', '2026-11-12', '2026-11-20', '2026-12-10', '2027-03-01']"
                  ".map((d) => T.venceGrupo({ dur: 1, durAt: d }, h)).concat(T.venceGrupo({}, h))"),
         ["acabou", "semana", "semana-vem", "mes", "proximo", "depois", "sem"], "venceGrupo: todos os grupos")

    # as categorias e as cores
    r.eq(await js("T.applyCats(null, null); const c = [T.CATS.length > 5, T.CCATS.length > 5]; T.applyCats(null, []); await T.loadData(); return c"),
         [True, True], "applyCats sem lista: as padrão")
    r.eq(await js("return [T.corCat('nao-existe'), typeof T.corLivre(true), typeof T.corLivre(false)]"), ["grafite", "string", "string"],
         "corCat de uma que não existe; corLivre dos dois lados")
    r.eq(await js("const r = T.coresDe([['a'], ['b'], ['outros']], [{ id: 'a', cor: 'azul' }, { id: 'b', cor: 'naoexiste' }]); return [r.a, r.outros]"),
         ["azul", "grafite"], "coresDe: a dada e a de Outros")
    r.eq(await js("const muitos = Array.from({ length: 14 }, (_, i) => ['k' + i]); return Object.keys(T.coresDe(muitos, [])).length"), 14,
         "coresDe: acabadas as livres, a paleta recomeça")

    # o campo recusado
    r.eq(await js("""
        const fora = document.createElement('input'); fora.style.cssText = 'position:absolute;top:3000px'; document.body.append(fora);
        const perto = document.createElement('input'); perto.style.cssText = 'position:fixed;top:10px;left:0'; document.body.append(perto);
        const cel = { matchMedia: () => ({ matches: false }), innerHeight: 800 };
        const res = [T.recusar(null), T.recusar(fora, cel), T.recusar(perto, cel), T.recusar(perto, { innerHeight: 800 })];
        fora.remove(); perto.remove(); return res"""), ["", "rolou", "", ""], "recusar: sem campo, rolou, à vista, sem matchMedia")

    # textos, datas e valores
    r.eq(await js("return [T.esc(null), T.norm(undefined), T.qtyClean(undefined), T.qtyClean('~ '), T.parseMoney(undefined), T.parseMoney(5),"
                  " T.parseMoney('1.234'), Number.isNaN(T.parseMoney('abc')), T.snippet(null), T.snippet('a'.repeat(100), 10).length]"),
         ["", "", "1", "1", 0, 5, 1234, True, "", 10], "esc, norm, qtyClean, parseMoney e snippet")
    r.eq(await js("window.INV_PHOTO_URL = (f, k) => k + ':' + f; const a = T.src('x.jpg'); delete window.INV_PHOTO_URL; return [a, T.src('a b.jpg', 'photos')]"),
         ["thumbs:x.jpg", "photos/a%20b.jpg"], "src: pelo INV_PHOTO_URL e o padrão")
    r.eq(await js("return [T.shortDateTime(''), T.shortDateTime('2026-12-04T09:05:00'), T.ago(''), T.ago(new Date().toISOString())]"), ["", "04/12/2026 às 09:05", "", "agora"],
         "datas vazias e agora")
    r.eq(await js("const h = Date.now(); return [T.ago(new Date(h - 2 * 3600e3).toISOString()), T.ago(new Date(h - 3 * 86400e3).toISOString()),"
                  " T.ago(new Date(h - 30 * 86400e3).toISOString()).length > 5, T.ago(new Date(h - 5 * 60e3).toISOString())]"),
         ["há 2 horas", "há 3 dias", True, "há 5 minutos"], "ago: horas, dias, a data e minutos")
    r.eq(await js("return [T.qtyLabel('1'), T.qtyLabel('3'), T.qtyLabel('meio kg'), T.qtyShort('2'), T.qtyShort('x')]"),
         ["1 unidade", "3 unidades", "meio kg", "2 un.", "x"], "quantidades")
    r.eq(await js("""
        const g = Storage.prototype.getItem, s = Storage.prototype.setItem;
        Storage.prototype.getItem = () => { throw new Error('x'); }; Storage.prototype.setItem = () => { throw new Error('x'); };
        const v = T.LS.get('nada', 7); T.LS.set('nada', 1);
        Storage.prototype.getItem = g; Storage.prototype.setItem = s; return v"""), 7, "LS sem armazenamento: o padrão")
    r.eq(await js("return [T.hl(null, ['a']), T.hl('Mesa', []), T.hl('Mesa azul', ['mesa'])]"), ["", "Mesa", "<mark>Mesa</mark> azul"], "hl")

    # o Valor de hoje e o resto do estado
    r.eq(await js("""
        const g = T.S.gerencia, st = Object.assign({}, T.S.settings);
        T.S.gerencia = null; const a = T.taxaDe({});
        T.S.gerencia = { taxas: { moveis: 5 } }; const b = [T.taxaDe({ cat: 'moveis' }), T.taxaDe({ cat: 'x' })];
        T.S.settings.deprec = true;
        const v = [T.valorHoje({ value: 100, valueAt: '2026-01-01', cat: 'moveis' }, new Date(2027, 0, 1)) < 100, T.valorHoje({ value: 0 }), T.valorHoje({ value: 50 })];
        T.S.gerencia = g; T.S.settings = st;
        return [a, b, v, T.taxaTxt(-5), T.taxaTxt(0), T.taxaTxt(2.5), T.dataCurta(''), T.dataCurta('2026-03-04'), T.vl({ id: 'zz', value: 10 })]"""),
         [10, [5, 10], [True, 0, 50], "+5%", "0%", "−2,5%", "", "04/03/2026", 10], "taxaDe, valorHoje, taxaTxt, dataCurta e vl")
    r.eq(await js("""
        const st = Object.assign({}, T.S.settings);
        Object.assign(T.S.settings, { itens: false, bens: false, consumiveis: false }); const a = T.mainTab();
        Object.assign(T.S.settings, { bens: true }); const b = T.mainTab();
        T.S.settings = st; return [a, b]"""), ["cons", "bens"], "mainTab sem tipo e só com bens")
    r.eq(await js("""
        const st = Object.assign({}, T.S.settings);
        Object.assign(T.S.settings, { bens: true, consumiveis: true });
        T.S.rooms.push({ id: 'r-sem', name: 'Sem ordem', code: 'SEM' }, { id: 'bens', name: 'Bens', code: 'BEN', kind: 'bens', order: 90 },
          { id: 'cons', name: 'Consumíveis', code: 'CON', kind: 'consumiveis', order: 91 });
        T.S.items.push({ id: 'x1', name: 'Solto', room: 'nao-existe', value: 3, photos: ['a.jpg'] },
          { id: 'x2', name: 'Creme', room: 'cons', cat: 'nao-existe' }, { id: 'x3', name: 'Casa', room: 'bens', value: 9, photos: ['a.jpg'] },
          { id: 'x4', name: 'Outro', room: 'r-sem', seq: 2, cat: 'nao-existe' }, { id: 'x5', name: 'Primeiro', room: 'r-sem' });
        T.derive();
        const res = [T.D.byRoom.has('nao-existe'), T.D.catTotals.has('c-outros'), T.D.bensTotal, T.D.consItems.length, T.D.byRoom.get('r-sem')[0].id,
          T.tagOf({ room: 'nada' }), T.zonesOf('nada').length, T.isBens('bens'), T.isCons('cons'), T.bensId(), T.consId()];
        T.upsertRoom({ id: 'r-sem', name: 'Sem ordem 2' }); T.upsertRoom({ id: 'r-nova', name: 'Nova' });
        T.S.settings = st; await T.loadData(); return res"""),
         [True, True, 9, 1, "x5", "ITM-000", 0, True, True, "bens", "cons"], "derive com dados estranhos, tagOf, zonesOf e as áreas")

    # a API quando o servidor falha
    await pg.route("**/api/teste-*", lambda rt: (
        rt.abort() if "abort" in rt.request.url else
        rt.fulfill(status=401, body="") if "401" in rt.request.url else
        rt.fulfill(status=503, body="") if "503" in rt.request.url else
        rt.fulfill(status=500, content_type="application/json", body="{x") if "ruim" in rt.request.url else
        rt.fulfill(status=500, content_type="application/json", body='{"error": "Deu ruim aqui"}') if "erro" in rt.request.url else
        rt.fulfill(status=200, content_type="text/plain", body="oi")))
    r.eq(await js("""
        const tenta = async (f) => { try { return await f(); } catch (e) { return e.message; } };
        return [await tenta(() => T.API.get('api/teste-abort')), await tenta(() => T.API.get('api/teste-401')),
          await tenta(() => T.API.get('api/teste-503')), await tenta(() => T.API.get('api/teste-ruim')),
          await tenta(() => T.API.del('api/teste-erro')), await tenta(() => T.API.get('api/teste-texto')),
          await tenta(() => T.API.raw('POST', 'api/teste-abort', new Blob(['x']))), await tenta(() => T.API.raw('POST', 'api/teste-ruim', new Blob(['x']))),
          await tenta(() => T.API.raw('POST', 'api/teste-erro', new Blob(['x']))), await tenta(() => T.API.raw('POST', 'api/teste-texto', new Blob(['x'])))]"""),
         ["Sem conexão com o Home Assistant. Tente de novo.", "A sessão do Home Assistant expirou. Recarregue a página.",
          "O InventarIA não respondeu. Espere um pouco e tente de novo.", "Erro 500 no servidor.", "Deu ruim aqui",
          "O InventarIA não respondeu. Espere um pouco e tente de novo.",  # 1.216.0: uma página no lugar dos dados
          "A conexão caiu durante o envio.", "Erro 500 no envio.", "Deu ruim aqui", None], "API: sem rede, 401, 503, 500, o erro e o texto")
    r.eq(await js("""
        window.INV_BACKEND = async (m, p) => (p === 'api/data' ? {} : { ok: m });
        const a = await T.API.post('api/x'), b = await T.API.raw('PUT', 'api/y', null); await T.loadData();
        const vazio = [T.S.rooms.length, T.S.version, T.S.sold.length, T.S.gerenciaRecebe];
        delete window.INV_BACKEND; await T.loadData(); return [a, b, vazio]"""),
         [{"ok": "POST"}, {"ok": "PUT"}, [0, "", 0, False]], "INV_BACKEND (a prévia) e os dados vazios")

    # avisos
    r.eq(await js("document.getElementById('toasts')?.remove(); T.fail('Um erro'); T.fail(null); return !!document.getElementById('toasts')"), True,
         "o aviso sem a caixa: cria a caixa")

    # os campos que fecham (o que aparece ao lado do título)
    r.eq(await js("""
        const d = document.createElement('div'); d.innerHTML = `
          <div class="field dobravel" id="c1"><span class="lbl">Cor</span><button class="on" title="Azul escuro"></button></div>
          <div class="field dobravel" id="c2"><span class="lbl">Duração</span><label><input type="radio" checked value="outra"> Outra</label>
            <div class="sub-box"><input value="3"><select><option value="7">semanas</option></select></div></div>
          <div class="field dobravel" id="c3"><span class="lbl">Tipo</span><input type="radio" checked value="z"></div>
          <div class="field dobravel" id="c4"><span class="lbl">Lista</span><select><option value="">Escolha</option></select></div>
          <div class="field dobravel" id="c5"><span class="lbl">Notas</span><textarea>linha 1\nlinha 2</textarea></div>
          <div class="field dobravel" id="c6"><span class="lbl">Fotos</span><div class="phs"><img><img></div></div>
          <div class="field dobravel" id="c7"><span class="lbl">Muito</span><input value="${'x'.repeat(80)}"></div>
          <div class="field dobravel" id="c8"></div>
          <div class="field dobravel" id="c9"><span class="lbl">Outra</span><label><input type="radio" checked value="outra"> Outra coisa</label><div class="sub-box"><select></select></div></div>`;
        document.body.append(d); T.valoresCampos(d);
        const v = [...d.querySelectorAll('.lbl')].map((l) => l.getAttribute('data-val')); d.remove(); return v"""),
         ["Azul escuro", "3 semanas", "Nenhum", "Nenhum", "linha 1", "2 fotos", "x" * 47 + "…", "Outra coisa"],
         "valorCampo: o title, a Outra, o rádio solto, a caixa vazia, a primeira linha, as fotos, o longo e a Outra vazia")
    r.eq(await js("return [T.garIso('x'), T.garIso('31/02/2026'), T.garIso(''), T.garIso('10/02/2026'), T.garBr(null)]"),
         [None, None, "", "2026-02-10", ""], "garIso e garBr")
    r.eq(await js("""
        const st = Object.assign({}, T.S.settings); T.S.settings.garantia = true;
        // a data do aparelho (o toISOString é em UTC: perto da meia-noite, o mês de um e o dia do outro davam 51 dias)
        const p2 = (v) => String(v).padStart(2, '0');
        const dia = (n) => { const d = new Date(); d.setDate(d.getDate() + n); return `${d.getFullYear()}-${p2(d.getMonth() + 1)}-${p2(d.getDate())}`; };
        const res = [-3, 0, 1, 20, 200].map((n) => T.garTxt({ warranty: dia(n) }).replace(/^[\\d\\/]+/, ''));
        res.push(T.garDias({}));
        T.S.settings.garantia = false; res.push(T.garDias({ warranty: dia(3) }));
        T.S.settings = st; return res"""),
         [" · acabou", " · acaba hoje", " · falta 1 dia", " · faltam 20 dias", "", None, None], "garTxt: acabou, hoje, 1 dia, faltam e longe")
    r.eq(await js("""
        const d = document.createElement('div'); d.innerHTML = '<div class="field dobravel"><label>Zona</label><input></div>'; document.body.append(d);
        const l = d.querySelector('label'); l.classList.add('lbl'); T.alternarCampo(l); const a = T.camposFechados().has('Zona');
        T.alternarCampo(l); const b = T.camposFechados().has('Zona'); d.remove(); return [a, b]"""), [True, False], "alternarCampo fora de uma janela")

    await ctx.close()
    await b.close()


main("cob_base", body)
