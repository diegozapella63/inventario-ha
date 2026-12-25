"""A régua da família (este arquivo é igual nos 8 apps: tools/iguais.py).

Abre cada tela do app com nomes de 60 letras, em 320, 390 e 1280 px, no claro e no escuro, e diz o que está errado:

  largura    a tela mais larga que o celular
  barra      um número da barra do lado para fora dela
  cortado    um texto cortado sem as reticências, ou o nome de um botão ou de um título com elas
  encostado  o nome de um botão a menos de 3 px da borda dele
  contraste  letra com menos de 4,5 de contraste (3 na letra grande), também nas 11 cores do dia
  coberto    um botão embaixo de outra coisa, sem dar para rolar até ele
  toque      no celular, um botão com menos de 40 px
  sozinho    o «R$» numa linha e o número na outra
  sem saída  um erro que manda tentar de novo, sem botão

Quem usa é o teste de cada app, que sobe a casa inventada e diz quais são as telas:

    TELAS = [("Agora", "() => …"), ("Mais", lambda pg: pg.click("…")), …]
    erros = Regua(url, TELAS, pronto="main", fora=["Ana", "Beto"], aceitos=[("cortado.*x-y", "por que pode")]).medir()

O nome comprido entra na página: o JSON que chega do servidor passa por `alongar`, que troca sempre o mesmo nome pelo mesmo
nome comprido (também onde ele é chave ou filtro). `fora` são os nomes que não mudam (as pessoas, os nomes fixos do app).
REGUA_FOTOS=<pasta> guarda a foto de cada tela."""
import json
import os
import re
import threading

from playwright.sync_api import sync_playwright

LARGURAS = ((320, 700), (390, 844), (1280, 860))
TEMAS = (("light", "claro"), ("dark", "escuro"))
CORES = ("vermelho", "coral", "laranja", "ouro", "verde", "menta", "turquesa", "azul", "índigo", "lilás", "rosa")
APPS = ["ResolvIA", "CronologIA", "MemorIA", "GerencIA", "InventarIA", "EconomIA", "OdisseIA", "CorrerIA", "Home Assistant"]

# Roda antes da página: alonga os nomes do JSON que chega e sabe derrubar a conexão (window.__regua.cair)
ANTES = r"""(cfg) => {
  const RESTO = ' da casa inteira para o ano todo com a família reunida na praia', CHAVES = new Set(cfg.chaves), fora = new Set(cfg.fora), mapa = new Map();
  const longo = (n) => (n + RESTO).slice(0, 60).trim();
  const serve = (n) => typeof n === 'string' && n.length > 2 && n.length < 60 && /^[A-ZÀ-Ú0-9]/.test(n) && /[a-zà-ú]{2}/.test(n) && !/^\d{4}-|^\d\d:|[<>{}\/@_]/.test(n) && !fora.has(n);
  const aprende = (n) => { if (serve(n) && !mapa.has(n)) mapa.set(n, longo(n)); };
  cfg.nomes.forEach(aprende);
  const junta = (o) => { if (Array.isArray(o)) o.forEach(junta); else if (o && typeof o === 'object') for (const [k, v] of Object.entries(o)) { if (typeof v === 'string') { if (CHAVES.has(k)) aprende(v); } else junta(v); } };
  const troca = (o) => { if (typeof o === 'string') return mapa.get(o) || o; if (Array.isArray(o)) return o.map(troca); if (!o || typeof o !== 'object') return o;
    const n = {}; for (const [k, v] of Object.entries(o)) n[mapa.get(k) || k] = troca(v); return n; };
  const alongar = (o) => { if (!cfg.alonga || !o || typeof o !== 'object') return o; junta(o); return troca(o); };
  const parse = JSON.parse; JSON.parse = function (t, r) { return alongar(parse.call(JSON, t, r)); };
  const json = Response.prototype.json; Response.prototype.json = async function () { return alongar(parse.call(JSON, await this.text())); }; void json;
  // a cor do dia parada em cfg.cor (0, o vermelho, a 10, o rosa): a mesma medida todo dia; pinta(c) troca a cor sem recarregar
  const utc = Date.UTC, relogios = [], marca = window.setInterval; let cor = cfg.cor;
  Date.UTC = function (...a) { const r = utc.apply(Date, a), h = new Date(); if (a.length !== 3 || a[0] !== h.getFullYear() || a[1] !== h.getMonth() || a[2] !== h.getDate() || !/corDoDia|numeroDoDia|colorOfDay|_accent/.test(new Error().stack)) return r;
    const n = Math.floor(r / 864e5); return (n - (n % 11) + cor) * 864e5; };
  window.setInterval = function (f, ms, ...a) { if (ms === 60000 && typeof f === 'function') relogios.push(f); return marca.call(window, f, ms, ...a); };
  const pinta = (c) => { cor = c; for (const f of relogios) { try { f(); } catch { /* o relógio de uma tela que saiu */ } } document.dispatchEvent(new Event('visibilitychange'));
    for (const e of document.querySelectorAll('resolvia-panel, cronologia-app, memoria-app')) e.requestUpdate(); };
  // a conexão que cai: os pedidos falham, como sem rede, e o WebSocket fecha
  let caiu = false; const pede = window.fetch, ligados = new Set(), WS = window.WebSocket;
  window.fetch = function (...a) { return caiu ? Promise.reject(new TypeError('Failed to fetch')) : pede.apply(this, a); };
  window.WebSocket = class extends WS { constructor(...a) { super(...a); ligados.add(this); if (caiu) super.close(); } };
  window.__regua = { alongar, pinta, nomes: () => [...mapa.keys()], cair: () => { caiu = true; ligados.forEach((w) => { try { w.close(); } catch { /* já fechado */ } }); } };
}"""

# O que se mede numa tela; devolve [tipo, elemento, texto]
MEDE = r"""(cfg) => {
  const W = document.documentElement.clientWidth, H = window.innerHeight, saida = [], ja = new Set(), todos = [];
  const anda = (r) => { for (const e of r.querySelectorAll('*')) { todos.push(e); if (e.shadowRoot) anda(e.shadowRoot); } }; anda(document);
  const pai = (e) => e.parentElement || (e.getRootNode() && e.getRootNode().host) || null;
  const guarda = new Map(), est = (e) => { let c = guarda.get(e); if (!c) { c = getComputedStyle(e); guarda.set(e, c); } return c; };
  const px = (s) => parseFloat(s) || 0;
  const visto = new Map(), vis = (e) => { if (visto.has(e)) return visto.get(e); let v = true;
    if (!e.getClientRects().length) v = false; else { const c = est(e); if (c.visibility === 'hidden' || Number(c.opacity) < 0.05) v = false; else { const p = pai(e); if (p && p !== document.documentElement && est(p).display !== 'contents') v = vis(p); } }
    visto.set(e, v); return v; };
  const janelas = todos.filter((e) => e.matches('dialog[open], [role=dialog], [aria-modal=true]') && vis(e)), capa = janelas[janelas.length - 1] || null;
  const dentro = (e, d) => { for (let p = e; p; p = pai(p)) if (p === d) return true; return false; };
  const usa = todos.filter((e) => !/^(SCRIPT|STYLE|HEAD|META|LINK|TITLE|NOSCRIPT|OPTION|OPTGROUP|BR|HTML|BODY)$/.test(e.tagName) && vis(e) && (!e.checkVisibility || e.checkVisibility()) && (!capa || dentro(e, capa)));  // o de um <details> fechado tem medida, mas não aparece
  const um = (e) => { const c = (typeof e.className === 'string' ? e.className : e.getAttribute('class') || '').trim().split(/\s+/).filter(Boolean).slice(0, 3).join('.'); return e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (c ? '.' + c : ''); };
  const sel = (e) => { const p = pai(e); return (p ? um(p) + ' > ' : '') + um(e); };
  const limpo = (s) => (s || '').replace(/\s+/g, ' ').trim();
  const diz = (tipo, e, txt) => { const l = [tipo, sel(e), limpo(txt).slice(0, 80)], k = l.join('|'); if (!ja.has(k)) { ja.add(k); saida.push(l); } };
  const letras = (e) => [...e.childNodes].filter((n) => n.nodeType === 3 && n.textContent.trim());
  const caixas = (nos) => { const g = document.createRange(); return nos.flatMap((n) => { g.selectNodeContents(n); return [...g.getClientRects()]; }).filter((r) => r.width > 0.5 && r.height > 0.5); };
  const comCaixa = (e) => { const c = est(e); return (px(c.borderTopWidth) > 0 && c.borderTopStyle !== 'none' && px(c.borderLeftWidth) > 0) || cor(c.backgroundColor)[3] > 0.02; };

  // cores
  const cx = Object.assign(document.createElement('canvas'), { width: 1, height: 1 }).getContext('2d', { willReadFrequently: true }), cores = new Map();
  const cor = (s) => { let v = cores.get(s); if (v) return v; const m = /^rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?\)$/.exec(s), k = m ? null : /^color\(srgb ([\d.e-]+) ([\d.e-]+) ([\d.e-]+)(?: \/ ([\d.e-]+))?\)$/.exec(s);
    if (m) v = [+m[1], +m[2], +m[3], m[4] === undefined ? 1 : +m[4]]; else if (k) v = [k[1] * 255, k[2] * 255, k[3] * 255, k[4] === undefined ? 1 : +k[4]];
    else { cx.clearRect(0, 0, 1, 1); cx.fillStyle = s; cx.fillRect(0, 0, 1, 1); const d = cx.getImageData(0, 0, 1, 1).data; v = [d[0], d[1], d[2], d[3] / 255]; }
    cores.set(s, v); return v; };
  const sobre = (a, b) => [0, 1, 2].map((i) => a[i] * a[3] + b[i] * (1 - a[3])).concat(1);
  const fundo = (e) => { const pilha = []; for (let p = e; p; p = pai(p)) { const c = est(p); if (c.backgroundImage !== 'none') return null; const b = cor(c.backgroundColor); if (b[3] > 0) { pilha.push(b); if (b[3] > 0.998) break; } }
    let f = pilha.length && pilha[pilha.length - 1][3] > 0.998 ? pilha.pop() : (matchMedia('(prefers-color-scheme: dark)').matches ? [18, 18, 18, 1] : [255, 255, 255, 1]); while (pilha.length) f = sobre(pilha.pop(), f); return f; };
  const luz = (c) => { const f = (x) => (x /= 255) <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
  const razao = (a, b) => { const x = luz(a), y = luz(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };

  const so = cfg.so;
  // a tela mais larga que o celular
  if (!so && document.documentElement.scrollWidth > W + 1) { const e = usa.filter((x) => { const b = x.getBoundingClientRect(); return b.right > W + 1 && b.width > 1 && est(x).position !== 'fixed'; }).pop(); diz('largura', e || document.body, 'passa ' + (document.documentElement.scrollWidth - W) + ' px'); }

  const BOTAO = 'button, a[href], [role=button], [role=tab], [role=switch], summary, select, input[type=checkbox], input[type=radio]';
  for (const e of usa) {
    const nos = letras(e); if (!nos.length) continue;
    const rs = caixas(nos); if (!rs.length) continue;
    const t = limpo(nos.map((n) => n.textContent).join(' ')), c = est(e), fs = px(c.fontSize); if (fs < 1) continue;
    // o texto cortado: sobe pelos pais que escondem o que passa; onde dá para rolar, não é corte
    const L = Math.min(...rs.map((r) => r.left)), R = Math.max(...rs.map((r) => r.right)), T = Math.min(...rs.map((r) => r.top)), B = Math.max(...rs.map((r) => r.bottom));
    if (!so && (c.position !== 'absolute' || px(c.width) > 2)) { let olhaX = true, olhaY = true, pontos = false;
      for (let p = e; p && (olhaX || olhaY); p = pai(p)) { const q = est(p); if (q.display === 'inline' || q.display === 'contents') continue;
        if (q.textOverflow === 'ellipsis' || (q.webkitLineClamp && q.webkitLineClamp !== 'none')) pontos = true;
        const b = p.getBoundingClientRect(), some = (o) => o === 'hidden' || o === 'clip';
        const x = olhaX && some(q.overflowX) && (R > b.right + 1.5 || L < b.left - 1.5), y = olhaY && some(q.overflowY) && (B > b.bottom + 0.3 * fs || T < b.top - 0.3 * fs);
        if ((x || y) && (R <= b.left + 1 || L >= b.right - 1 || B <= b.top + 1 || T >= b.bottom - 1)) break;  // fora da vista de propósito
        if (x || y) { const bt = e.closest('button, [role=button], [role=tab]'), nome = (bt && comCaixa(bt) && bt.getBoundingClientRect().height < 64) || e.closest('h1, h2, h3');
          if (b.width > 2 && b.height > 2 && (!pontos || nome)) diz('cortado', e, t + (pontos ? ' (reticências)' : '')); break; }
        if (/auto|scroll/.test(q.overflowX)) olhaX = false; if (/auto|scroll/.test(q.overflowY)) olhaY = false; if (q.position === 'fixed') break; } }
    // o nome cortado por número de letras, com lugar sobrando no botão
    if (!so && /\S…/.test(t) && cfg.longos.some((n) => t.includes(n.slice(0, 14)) && !t.includes(n))) { const bt = e.closest('button, [role=button]'); if (bt && comCaixa(bt)) { const b = bt.getBoundingClientRect(); if (b.width - (R - L) > 90) diz('cortado', e, t + ' (com lugar sobrando)'); } }
    // o contraste
    if (!e.closest('[disabled], [aria-disabled=true]') && /[\p{L}\p{N}]/u.test(t)) { const f = fundo(e); if (f) { let op = 1; for (let p = e; p; p = pai(p)) op *= Number(est(p).opacity); const k = cor(c.color).slice(); k[3] *= op;
      const z = razao(sobre(k, f), f), grande = fs >= 24 || (fs >= 18.66 && Number(c.fontWeight) >= 700); if (z < (grande ? 3 : 4.5) - 0.02) diz('contraste', e, z.toFixed(1).replace('.', ',') + ' «' + t.slice(0, 40) + '»'); } }
    if (so) continue;
    // o «R$» sozinho no fim da linha
    for (const n of nos) for (const m of n.textContent.matchAll(/(?:R|US)\$(\s?)(?=[-−]?\d)/g)) { const g = document.createRange(); g.setStart(n, m.index); g.setEnd(n, m.index + 2); const a = g.getBoundingClientRect(), i = m.index + m[0].length; g.setStart(n, i); g.setEnd(n, i + 1); const b = g.getBoundingClientRect();
      if (b.top > a.top + fs * 0.6) diz('sozinho', e, t); }
  }

  if (so) return saida;

  // a barra do lado: o número inteiro dentro dela, e nada para rolar de lado
  if (W >= 1000) for (const b of usa.filter((e) => e.matches('nav, aside, .side, .lado, #lado') && e.getBoundingClientRect().height > H * 0.6 && e.getBoundingClientRect().width < 420)) { const r = b.getBoundingClientRect();
    for (const e of usa) { if (!dentro(e, b)) continue; if (e.scrollWidth > e.clientWidth + 1 && /auto|scroll/.test(est(e).overflowX) && e.clientWidth > 60) diz('barra', e, 'rola de lado'); const nos = letras(e); if (!nos.length || !/^(R\$|US\$)?\s?[-−]?[\d.,]+\+?( mil| mi| bi)?$/.test(limpo(e.textContent))) continue;
      for (const q of caixas(nos)) if (q.right > r.right - 1 || q.left < r.left) diz('barra', e, e.textContent); } }

  // os botões
  const em = (x, y) => { let e = document.elementFromPoint(x, y); while (e && e.shadowRoot) { const d = e.shadowRoot.elementFromPoint(x, y); if (!d || d === e) break; e = d; } return e; };
  const alvo = (e) => (e.matches('input') && e.closest('label')) || e;
  const bate = (x, y, e) => { const q = em(x, y); return !!q && (dentro(q, alvo(e)) || dentro(e, q) && q.matches(BOTAO + ', label')); };
  const botoes = usa.filter((e) => { if (!e.matches(BOTAO) || e.closest('[disabled]')) return false; const b = alvo(e).getBoundingClientRect(); return b.width > 3 && b.height > 3; });
  for (const e of botoes) { const t = limpo(e.innerText); if (!t || e.matches('select, input') || !comCaixa(e)) continue; const b = e.getBoundingClientRect(); if (b.width > W * 0.97 || b.height > 66 || [e, ...e.querySelectorAll('*')].some((x) => est(x).textOverflow === 'ellipsis' && x.scrollWidth > x.clientWidth)) continue; const g = document.createRange(); g.selectNodeContents(e); const q = [...g.getClientRects()].filter((r) => r.width > 0.5); if (!q.length) continue;
    const l = Math.min(...q.map((r) => r.left)) - b.left, r = b.right - Math.max(...q.map((x) => x.right)); if ((l < 3 || r < 3) && t.length > 2 && est(e).overflowX !== 'auto') diz('encostado', e, t + ' (' + Math.round(Math.min(l, r)) + ' px)'); }
  const rolos = [document.scrollingElement, ...usa.filter((e) => /auto|scroll/.test(est(e).overflowY) && e.scrollHeight > e.clientHeight + 4 && e.clientHeight > H * 0.4)], onde = rolos.map((r) => r.scrollTop);
  for (const fim of [false, true]) { rolos.forEach((r) => { r.scrollTop = fim ? r.scrollHeight : 0; });
    for (const e of botoes) { const b = alvo(e).getBoundingClientRect(), x = b.left + b.width / 2, y = b.top + b.height / 2; if (x < 0 || x > W || y < 0 || y > H || (fim ? y < H / 2 : y > H / 2)) continue;
      const pontos = [[x, y], [x - b.width / 4, y], [x + b.width / 4, y]].filter(([a]) => a > 0 && a < W), ruins = pontos.filter(([a, d]) => { const q = em(a, d); if (!q || dentro(q, alvo(e)) || dentro(e, q)) return false; for (let p = q; p; p = pai(p)) if (/fixed|sticky/.test(est(p).position)) return !dentro(e, p); return false; });
      if (ruins.length) diz('coberto', e, (limpo(e.innerText) || e.getAttribute('aria-label') || '') + ' (por ' + um(em(...ruins[0])) + ')'); } }
  rolos.forEach((r, i) => { r.scrollTop = onde[i]; });
  if (W < 700) for (const e of botoes) { const b = alvo(e).getBoundingClientRect(); if (b.width > 39.4 && b.height > 39.4) continue; if (/^inline/.test(est(e).display) && e.matches('a, .link-in, .lnk') && (letras(pai(e) || e).length || (/^inline/.test(est(pai(e)).display) && letras(pai(pai(e)) || e).length))) continue;  // o link no meio de uma frase
    e.scrollIntoView({ block: 'center', inline: 'center', behavior: 'instant' }); const d = alvo(e).getBoundingClientRect(), x = d.left + d.width / 2, y = d.top + d.height / 2, vai = (dx, dy) => { let n = 0; while (n < 40 && bate(x + dx * (n + 1), y + dy * (n + 1), e)) n++; return n; };
    const [l, r, c, f] = [vai(-1, 0), vai(1, 0), vai(0, -1), vai(0, 1)], q = l + r < 38 ? [em(x - l - 1, y), em(x + r + 1, y)] : c + f < 38 ? [em(x, y - c - 1), em(x, y + f + 1)] : null;
    if (q) diz('toque', e, (limpo(e.innerText) || e.getAttribute('aria-label') || '') + ' ' + Math.round(d.width) + 'x' + Math.round(d.height) + ' (entre ' + q.map((z) => (z ? um(z) : 'nada')).join(' e ') + ')'); }
  rolos.forEach((r, i) => { r.scrollTop = onde[i]; });
  return saida;
}"""

# Sem conexão: cada erro à vista tem um botão perto
SAIDA = r"""() => { const todos = [], anda = (r) => { for (const e of r.querySelectorAll('*')) { todos.push(e); if (e.shadowRoot) anda(e.shadowRoot); } }; anda(document);
  const pai = (e) => e.parentElement || (e.getRootNode() && e.getRootNode().host) || null, vis = (e) => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden', out = [];
  for (const e of todos) { if (/^(SCRIPT|STYLE)$/.test(e.tagName) || !vis(e)) continue; const t = [...e.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join(' ').replace(/\s+/g, ' ').trim();
    if (!/tente de novo|tentar de novo|sem conexão|failed to fetch|não (consegui|deu)/i.test(t) || e.closest('button, .toast, #toast, [role=status], [role=alert]')) continue;
    // a saída: um botão no mesmo cartão (o Verificar de novo fica no fim dele)
    let p = e, ok = false; const cartao = (x) => x.matches('section, article, dialog, form, [role=dialog], .card, .panel, .sec');
    for (; p; p = pai(p)) { ok = [...p.querySelectorAll('button, a[href]')].some((b) => vis(b) && /de novo|atualizar|recarregar|verificar/i.test(b.innerText)); if (ok || cartao(p)) break; }
    const h = p && p.querySelector('h1, h2, h3'); if (!ok) out.push(['sem saída', e.tagName.toLowerCase() + (e.className ? '.' + String(e.className).split(' ')[0] : ''), t.slice(0, 80) + (h ? ' · em ' + h.innerText.trim().slice(0, 40) : '')]); }
  return out; }"""

CHAVES = ["nome", "name", "titulo", "title", "summary", "descricao", "item", "produto", "apelido", "friendly_name", "lista", "bloco", "comodo", "categoria", "conta", "banco", "loja", "marca"]


class Regua:
    def __init__(self, url, telas, *, pronto="main", fora=(), aceitos=(), antes=None, contexto=None, chaves=(), alonga=True, erro=True, espera=350, larguras=LARGURAS, temas=TEMAS, script="", cores=None):
        self.url, self.telas, self.pronto, self.aceitos, self.antes, self.contexto = url, telas, pronto, [(re.compile(a), b) for a, b in aceitos], antes, contexto or {}
        self.cfg = {"fora": [*APPS, *fora], "chaves": [*CHAVES, *chaves], "nomes": [], "alonga": alonga, "cor": 0}
        self.cores = cores if cores is not None else [n for n, _ in telas if n in ("Agora", "Mais", "Sobre", "Aparência", "Adicionar", "Conversa", "Gráficos")]
        self.porta = threading.Lock()
        self.erro, self.espera, self.larguras, self.temas, self.script, self.trava, self.vistos, self.falhas, self.usados = erro, espera, larguras, temas, script, threading.Lock(), {}, [], set()

    def _pagina(self, nav, largura, altura, tema):
        ctx = nav.new_context(viewport={"width": largura, "height": altura}, color_scheme=tema, reduced_motion="reduce", locale="pt-BR", has_touch=largura < 1000, **{"timezone_id": "America/Sao_Paulo", **self.contexto})
        ctx.add_init_script("(" + ANTES + ")(" + json.dumps(self.cfg) + ");" + self.script)
        pg = ctx.new_page()
        with self.porta:  # uma página de cada vez: o servidor dos testes recusa conexão quando várias abrem juntas
            pg.goto(self.url, timeout=30000)
            pg.wait_for_selector(self.pronto, timeout=30000)
        pg.set_default_timeout(9000)
        pg.wait_for_timeout(700)
        if self.antes:
            self.antes(pg)
        return ctx, pg

    def _vai(self, pg, nome, ir, onde):
        try:
            pg.evaluate(ir) if isinstance(ir, str) else ir(pg)
            pg.wait_for_timeout(self.espera)
            return True
        except Exception as e:  # noqa: BLE001
            with self.trava:
                self.falhas.append(f"{nome} ({onde}): não abri a tela: {str(e).splitlines()[0][:160]}")
            return False

    def _junta(self, nome, achados, onde):
        with self.trava:
            for tipo, elemento, texto in achados:
                linha = f"{tipo}: {elemento} «{texto}»"
                aceito = next((r.pattern for r, _ in self.aceitos if r.search(linha)), None)
                if aceito:
                    self.usados.add(aceito)
                else:
                    self.vistos.setdefault((nome, tipo, elemento, re.sub(r"\d+", "9", texto)[:40]), [linha, []])[1].append(onde)

    def _nomes(self):
        """A primeira volta: os nomes que a casa tem, para trocar todos desde o começo nas outras."""
        try:
            with sync_playwright() as p:
                nav = p.chromium.launch()
                ctx, pg = self._pagina(nav, 390, 844, "light")
                for nome, ir in self.telas:
                    self._vai(pg, nome, ir, "a primeira volta")
                self.cfg["nomes"] = pg.evaluate("() => window.__regua.nomes()")
                nav.close()
        except Exception as e:  # noqa: BLE001
            self.falhas.append(f"a primeira volta: {type(e).__name__}: {str(e)[:300]}")

    def _largura(self, largura, altura):
        try:
            with sync_playwright() as p:
                nav = p.chromium.launch()
                for tema, dito in self.temas:
                    ctx, pg = self._pagina(nav, largura, altura, tema)
                    longos = pg.evaluate("() => window.__regua.nomes()")
                    onde = f"{largura} {dito}"
                    for nome, ir in self.telas:
                        if self._vai(pg, nome, ir, onde):
                            self._junta(nome, pg.evaluate(MEDE, {"longos": longos}), onde)
                            if os.environ.get("REGUA_FOTOS"):
                                pg.screenshot(path=os.path.join(os.environ["REGUA_FOTOS"], re.sub(r"\W+", "-", nome) + f"-{onde.replace(' ', '-')}.png"), full_page=True)
                    ctx.close()
                if self.erro and largura == 390:  # a conexão cai com o app aberto
                    ctx, pg = self._pagina(nav, largura, altura, "light")
                    pg.evaluate("() => window.__regua.cair()")
                    for nome, ir in self.erro if isinstance(self.erro, list) else self.telas:
                        if self._vai(pg, nome, ir, "sem conexão"):
                            pg.wait_for_timeout(300)
                            self._junta(nome, pg.evaluate(SAIDA), "sem conexão")
                    ctx.close()
                nav.close()
        except Exception as e:  # noqa: BLE001
            with self.trava:
                self.falhas.append(f"{largura} px: {type(e).__name__}: {str(e)[:300]}")

    def _cores(self):
        """As 11 cores do dia, nos dois temas: só o contraste, nas telas de `cores`, no computador (a barra e a tela juntas)."""
        try:
            with sync_playwright() as p:
                nav = p.chromium.launch()
                ctx, pg = self._pagina(nav, 1280, 860, "light")
                for nome, ir in [t for t in self.telas if t[0] in self.cores]:
                    if not self._vai(pg, nome, ir, "as cores"):
                        continue
                    for tema, dito in self.temas:
                        pg.emulate_media(color_scheme=tema, reduced_motion="reduce")
                        pg.wait_for_timeout(300)
                        for i, cor in enumerate(CORES):
                            pg.evaluate("(c) => window.__regua.pinta(c)", i)
                            pg.wait_for_timeout(60)
                            self._junta(nome, pg.evaluate(MEDE, {"longos": [], "so": 1}), f"{cor} {dito}")
                nav.close()
        except Exception as e:  # noqa: BLE001
            with self.trava:
                self.falhas.append(f"as cores: {type(e).__name__}: {str(e)[:300]}")

    def medir(self):
        """As linhas do que está errado, uma por defeito, com as telas em que apareceu; [] quando está tudo certo."""
        primeira = threading.Thread(target=self._nomes)  # num fio dela: a turma de testes pode já ter um navegador aberto neste
        primeira.start()
        primeira.join()
        if self.falhas:  # uma tela que não abre não abre em largura nenhuma
            return self.falhas
        fios = [threading.Thread(target=self._largura, args=t) for t in self.larguras] + [threading.Thread(target=self._cores)]
        [f.start() for f in fios]
        [f.join() for f in fios]
        for a, _ in self.aceitos:  # só um recado: com as letras de outro sistema, um aceito pode não aparecer
            if a.pattern not in self.usados:
                print(f"aceito que não aparece mais: {a.pattern}")
        return self.falhas + [f"{nome} | {linha} | {', '.join(sorted(set(onde)))}" for (nome, *_), (linha, onde) in self.vistos.items()]
