# Medidas: as classes, os tokens, a referência de cada papel e a régua

Medido no CSS dos 8 apps em 18/12/2026. A tabela de medidas fica no `SKILL.md`; aqui está **como** cada app escreve cada
papel. Antes de criar uma classe, procure a do papel aqui e no app (`grep -n` no CSS).

## Os tokens de cada app

| | CorrerIA, OdisseIA, GerencIA | InventarIA | EconomIA | ResolvIA, CronologIA, MemorIA |
|---|---|---|---|---|
| Onde está o CSS | `*/app/www/styles.css` | `inventario/app/web/style.css` | `<style>` do `economia/pagina/painel.html` | `frontend/src/styles.js` (e `cal-styles.js` no CronologIA) |
| Texto | `--text` | `--ink` | `--ink` | `--rv-text` |
| Cor secundária | `--text-2` | `--ink-2` | `--muted` (não há `-2`) | `--rv-text-2` |
| Cinza | `--muted` | `--muted` | `--muted` | `--rv-muted` |
| Cor do app (ícone, texto) | `--accent-text` | `--tag-text` | `--accent` | `--rv-accent-ink` |
| Marcado (fundo + texto) | `--accent` + `--on-accent` | `--tag` + `--tag-ink` | `--accent` + `--on-accent` | `--rv-accent` + `--rv-on-accent` |
| Borda forte (controles) | `--line-2` | `--line-2` | `color-mix(in srgb,var(--surface) 81%,var(--ink))` | `--rv-line-strong` |
| Linha fina, borda do cartão | `--line` | `--line` | `--line` | `--rv-line` |
| Fundo do campo | `--bg` | `--surface` | `--bg` | `--rv-bg` |
| Altura | `--altura` (50px) | `--altura` (50px) | `--altura` (50px) | `50px` |
| Cantos dos controles | `--r-ctl` (12) | `--r` (8) no botão e no campo, 12 na `.seg`, 14 no `.pk` | 9 no botão e no campo, 12 na escolha | 12 na escolha, 14 no campo, 15 no botão |
| Cantos do cartão | `--r-card` (20) | 18 (`.sec`) | 14 (`.panel`) | 22 (`.panel`) |
| Letra / condensada | `--font` / `--font-d` | `--font` / `--font-c` | `--font-body` / `--font-display` | `--rv-body` / `--rv-display` |
| Verde / laranja | `--acao` `#1a7f37` / `--nova` `#c83c0a` (iguais nos 8) | | | |

Os cantos e o fundo do campo ainda variam de um grupo para o outro: num app, use sempre o token dele, nunca um número novo.

## As classes de cada papel

| Papel | CorrerIA / OdisseIA / GerencIA | InventarIA | EconomIA | ResolvIA / CronologIA / MemorIA |
|---|---|---|---|---|
| Cartão | `.card` | `.sec`, `.panel` | `.panel` | `.panel` |
| Título do cartão | `.rot` + `.rot-ic` + `h2` | `.sec-h h2` + `.sec-ic` | `.sec-head h2` | `.mais-head h2` + `.sec-ic` |
| Título de campo ou grupo | `.campo > label`, `.lbl` + `.ic-s` (GerencIA: `.g-fil-g > .lbl`, `.ben-lote > .lbl`) | `.field > .lbl` + `.ot-ic` | `.jn-campo > .jn-tit`, `.group > h3` | `.field > .flabel` + `.lbl-ic` |
| Campo que fecha | `.campo > .dobra-campo` (GerencIA `.dobra-c > .lbl`) | `.field.dobravel > .lbl` | `.jn-campo.dobravel > .jn-tit` | `.field.dobravel > .flabel` |
| Linha que dobra | `.agrupar-l` (OdisseIA também `.filtros-h`) | `.agrupar-l`, `.filtros-h` | `.agrupar-l` | `.agrupar-l`, `.filters-label` |
| Botão de escolha | CorrerIA `.chips-tempo .chip`; OdisseIA `.escolhas > .escolha`; GerencIA `.seg button` | `.pick-grid .pk`, `.seg button` | `.picks .pick`, `.seg button` | `.seg button`, `.chip-row > .pick` |
| Agrupar por | `.agrupar-seg` | `.seg.agrupar-seg` | `.seg.agrupar-seg` | `.seg.agrupar-seg` |
| Botão de ação | `.btn`, `.btn.out`, `.btn.pri`, `button.btn.nova` | `.btn`, `.btn.primary`, `button.btn.nova`, `.btn.danger` | `.btn` (verde), `.ghost.big`, `button.btn.nova` | `.btn.outline`, `.btn.primary`, `.btn.nova`, `.btn.danger` |
| Campo | `.inp`, `select.inp` | `.input`, `.select`, `.textarea` | `.field` | `.field input`, `.field textarea`, `.select`, `.pickf` |
| Chave | `.sw` (58×34) na `.linha-sw` | `.switch` (50×30), `.check.sw-linha` | `.switch` (46×28) | `.switch` (50×30) na `.row.switch-row` |
| Opção (nome e frase) | `.linha-sw b` / `.linha-sw span` | `.opts .ot b` / `.opts .ot > span` | `.opts .ot b` / `.opts .ot span` | `.opts .ot b` / `.opts .ot span` |

## A referência de cada papel (o elemento que já está certo)

| Papel | Referência | Valores |
|---|---|---|
| Título de grupo no cartão | GerencIA `.g-fil-g > .lbl` e `.ben-lote > .lbl` (1.184.1); ResolvIA `.field > .flabel` | flex, gap 8; ícone 18 na cor do app; 500 14px/1.3 `--text-2`; 8 px até os botões |
| Título de campo da janela | CorrerIA `#janela .campo > label` | flex, gap 8, margin-bottom 8; 500 14px/1.5 `--text-2`; `.ic-s` 18 `--accent-text` |
| Botão de escolha | ResolvIA `.seg button` / `.seg button.on` | `.seg{display:flex;gap:8px;min-height:50px;align-items:stretch}`; botão flex:1, gap 6, padding 0 6px, borda 1.5px `--rv-line-strong`, cantos 12, 500 14px `--rv-text-2`, ícone 17; marcado `--rv-accent`/`--rv-on-accent` 600 |
| Escolha com cor própria | InventarIA `.pick-grid .pk.pk-cor` | pontinho `.dot` 10 px na `--c`; marcado `color-mix(in srgb, var(--c) 18%, var(--surface))`, borda `var(--c)` |
| Botão de ação | CorrerIA `.btn` + `.btn.out` | inline-flex, gap 9, padding 12px 18px, `--r-ctl`, 500 15px/1.2, borda 1.5px `--line-2`, 50 px |
| Campo | CorrerIA `.inp` | 100%, borda 1.5px `--line-2`, fundo `--bg`, `--r-ctl`, padding 12px 14px, 400 16px/1.4, 50 px |
| Campo de número | InventarIA `#nfce-ger-parc-n` (1.207.0) | `type="text" inputmode="numeric"`, a classe `.input`, o que não é número sai no `input` |
| Linha que dobra | `.agrupar-l` (qualquer app) | flex, gap 8, min-height 40, padding 0 2px, 500 15px/1.2, cor do texto |
| Opção das Configurações | ResolvIA `.opts .ot b` / `.opts .ot span` | 600 15px / 400 13.5px/1.4 `--rv-muted`, margin-top 2; com ícone, a frase recua 26 px |
| Cartão | CorrerIA `.card` | borda 1px `--line`, `--r-card`, padding 20px 18px, margin-bottom 18 |
| Marca de selecionar | InventarIA `.irow .pk` | círculo 26 px, borda 2px `--line-2`, à esquerda |

## A régua (para o teste de tela)

Os três trechos são expressões: vão inteiros no `self.js(...)` (GerencIA, CorrerIA), no `pg.evaluate(...)` (InventarIA,
EconomIA, OdisseIA, os `e2e` dos apps em Lit) ou no `page.evaluate` dos `.mjs`. O `acha` entra no Shadow DOM dos apps em Lit.
Troque só os seletores do fim. Rode o arquivo de teste da tela, nunca a bateria inteira (o lock dos testes de tela).

**Régua**: o elemento novo contra a referência do mesmo papel. Devolve `[]` quando são iguais.

```js
((novo, ref) => {
  const acha = (s, r = document) => { const e = r.querySelector(s); if (e) return e;
    for (const h of r.querySelectorAll('*')) if (h.shadowRoot) { const x = acha(s, h.shadowRoot); if (x) return x; }
    return null; };
  const P = ['font-size', 'font-weight', 'line-height', 'font-family', 'text-transform', 'letter-spacing', 'padding-top',
    'padding-bottom', 'border-top-width', 'border-top-left-radius', 'column-gap', 'flex-direction'];
  const med = (e) => { const c = getComputedStyle(e), o = {}; for (const p of P) o[p] = c.getPropertyValue(p);
    o.altura = Math.round(e.getBoundingClientRect().height); const i = e.querySelector('svg');
    o.icone = i ? Math.round(i.getBoundingClientRect().width) : 0; return o; };
  const a = acha(novo), b = acha(ref);
  if (!a || !b) return ['não achei ' + (a ? ref : novo)];
  const A = med(a), B = med(b);
  return Object.keys(A).filter(k => A[k] !== B[k]).map(k => `${k}: ${A[k]} ≠ ${B[k]} (referência)`);
})('#tela-nova .seg button', '#configuracoes .seg button')
```

**Vãos** de um cartão: do título ao conteúdo e o respiro de cima e de baixo, até o que se vê (texto, ícone, campo).
Espere `{titulo: 7 ou 8, cima: X, baixo: X ± 2}`.

```js
((cartao, titulo, conteudo) => {
  const acha = (s, r = document) => { const e = r.querySelector(s); if (e) return e;
    for (const h of r.querySelectorAll('*')) if (h.shadowRoot) { const x = acha(s, h.shadowRoot); if (x) return x; }
    return null; };
  const c = acha(cartao), R = c.getBoundingClientRect(), vis = (e) => e.getClientRects().length > 0;
  const folhas = [...c.querySelectorAll('*')].filter(e => vis(e) && getComputedStyle(e).visibility !== 'hidden'
    && (e.matches('button, input, select, textarea, svg, img') || ![...e.children].some(vis)));
  const topo = Math.min(...folhas.map(e => e.getBoundingClientRect().top));
  const fim = Math.max(...folhas.map(e => e.getBoundingClientRect().bottom));
  const t = titulo && acha(titulo, c), k = conteudo && acha(conteudo, c);
  return { titulo: t && k ? Math.round(k.getBoundingClientRect().top - t.getBoundingClientRect().bottom) : null,
    cima: Math.round(topo - R.top), baixo: Math.round(R.bottom - fim) };
})('#app .g-filtros', '.g-fil-g > .lbl', '.g-fil-g > .chips')
```

**Largura**: com a janela em 390 px e em 320 px (`set_viewport_size`). Espere `{passa: false, fora: [], cortados: []}`.
O que rola de lado de propósito (as abas, uma fileira com rolagem) fica de fora sozinho.

```js
(() => {
  const W = document.documentElement.clientWidth, fora = [], cortados = [];
  const rola = (e) => { for (let p = e.parentElement; p; p = p.parentElement || p.getRootNode().host)
    if (/(auto|scroll|hidden)/.test(getComputedStyle(p).overflowX)) return true; return false; };
  const anda = (r) => { for (const e of r.querySelectorAll('*')) {
    if (e.shadowRoot) anda(e.shadowRoot);
    if (!e.getClientRects().length) continue;
    if (e.getBoundingClientRect().right > W + 1 && !rola(e)) fora.push(e.className || e.tagName);
    if (e.matches('button, .btn') && e.scrollWidth > e.clientWidth + 1) cortados.push(e.textContent.trim().slice(0, 30)); } };
  anda(document);
  return { passa: document.documentElement.scrollWidth > W, fora: fora.slice(0, 10), cortados };
})()
```

Exemplo num teste do GerencIA (`tests/test_tela_*.py`), com a régua guardada num texto `REGUA` do teste e `%r` no lugar
dos dois seletores: `self.assertEqual(self.js(REGUA % ("#app .g-fil-g .seg button", "#app .agrupar .seg button")), [])`
(o botão de escolha novo contra o do Agrupar por da mesma tela). Testada no Chromium em 18/12/2026: acha o 13.5px e o
ícone em cima, entra no Shadow DOM e mede os vãos.
