/* semcorte.js: igual em todos os apps (tools/iguais.py; o PADROES.md, «O texto de um botão nunca é cortado»).
   O dono, com os prints do Lançamentos e do Recebimento cortados no celular: "os textos nunca devem cortar nos botões,
   em todos os apps, coloca no padrão". E (o dono, com o print do Adicionar e abrir outro sem o ícone: "Botões devem ter
   ícone"): o ícone fica até o fim. Numa fileira de botões (os do mesmo pai) em que um nome não cabe:
     1. o nome vai para a linha de baixo, entre as palavras, com o ícone, na altura de antes;
     2. se ainda não cabe (uma palavra sozinha, ou mais linhas do que a altura), a letra da fileira diminui aos poucos,
        até 80%, e nunca a menos de 12 px (a menor letra da família);
     3. se ainda não cabe, os botões da fileira perdem o ícone, todos juntos (ficam iguais), e a letra volta ao maior
        tamanho que cabe sem ele (a revisão da primeira versão: ficava em 11,2 px, num celular estreito, com lugar para 14);
        só aqui, para não partir uma palavra, ela pode passar dos 12 px, até 80%;
     4. e, se nem assim, a palavra quebra: nunca o «…» nem a letra comida pela borda.
   O nome que cabe mas encosta na borda (menos de 6 px de um lado, ou menos do que o respiro do botão, se for menor)
   também pede ajuda (a revisão da primeira versão: «Ler código de barras», «Recebimento» e «Vegetariano» colados nas
   duas bordas): vai para a linha de baixo ou perde até 10% da letra. Só por encostar, o ícone fica e a palavra não
   quebra. O botão sem borda nem fundo, que é só o texto, não conta.
   Antes disso, as duas colunas (o dono, com os prints do Caixa, do Novo benefício e do Relatório: "sem icones que é o
   padrão e fontes fora do padrão, parecem menores, deveria separar em duas linhas os botões"; "Textos se comendo
   tudo"): uma grade de 4 ou mais escolhas com 3 ou mais numa linha em que um nome não cabe (no celular, até 600 px,
   também o nome colado na borda, com menos de 6 px de cada lado) passa a 2 colunas (.sc-duas; a última sozinha ocupa a
   linha toda), com o ícone, a letra e a altura de sempre. Com 3 escolhas não: ficariam 2 e 1, de tamanhos diferentes. Só
   numa grade (display grid) ou num grupo de escolhas (role radiogroup ou group), só de botões; as abas ficam como estão.
   Quando a largura muda (a tela girou, o zoom), confere tudo do começo: o botão que voltou a caber volta ao de sempre.
   Quando a tela muda (o app desenhou de novo), só sobe: o botão novo de uma fileira ajudada fica igual aos outros, e a
   fileira que ainda corta passa ao passo seguinte. Assim nada fica indo e voltando.

   Numa linha quando cabe (o dono: "será que não valeria a pena, em telas maiores, onde esses botões cabem em uma linha
   só?… isso vale para todos os botões de todos os apps"): com 1000 px ou mais, uma grade de escolhas que quebrou em mais
   de uma linha (até LINHA_MAX botões, só botões à vista, sem o data-sc-grade) vira uma linha só (.sc-linha, com o
   --sc-n), se nenhum nome corta ou encosta na borda nem um botão fica mais alto; senão, fica como estava. A conferida do
   começo tira e confere de novo.

   A última sozinha (o dono: "botões devem ocupar a largura inteira da tela."): numa grade só de escolhas (não a dos botões
   de ação, .btn), a que sobra sozinha na última linha ocupa a linha toda (.sc-so), com qualquer número de colunas. O CSS de um
   app só sabe disso quando a grade tem um número certo delas.

   Uso: semCorte.observar(raiz, { botoes }) com a raiz do app (o document ou o shadowRoot); botoes são os seletores dos
   botões a conferir (de início, o SELETOR). semCorte.conferir(raiz) confere tudo na hora (os testes) e devolve quantas
   fileiras precisaram de ajuda. Um elemento com data-sc-fora (o botão ou o que está em volta) fica de fora. */
(function () {
  "use strict";
  if (typeof window === "undefined" || window.semCorte) return;
  var SELETOR = ".seg > button, .btn, .chip, .pick, .pk, .escolha";
  var MIN = 0.8, PASSO = 0.05;
  var MENOR = 12; // a menor letra, enquanto há outro jeito (o ícone que sai)
  var CLASSES = ["sc-sem-ic", "sc-quebra", "sc-parte"];
  var LINHA_MEDIA = "(min-width: 1000px)", LINHA_MAX = 8;
  var FOLGA = 6; // o mínimo de cada lado entre o nome e a borda
  var MIN_ENCOSTA = 0.9; // a letra que o nome encostado (que não corta) pode perder
  var ACAO = ".btn, .ghost, .ic-btn"; // os botões de ação: a grade deles é a de cada app
  var CSS = ".sc-linha { grid-template-columns: repeat(var(--sc-n), minmax(0, 1fr)) !important; }\n"
    + ".sc-duas { display: grid !important; grid-template-columns: repeat(2, minmax(0, 1fr)) !important; height: auto !important; }\n"
    + ".sc-duas > * { grid-column: auto !important; min-height: var(--sc-h, 0) !important; }\n"
    + ".sc-duas > :last-child:nth-child(odd) { grid-column: 1 / -1 !important; }\n"
    + ".sc-so { grid-column: 1 / -1 !important; }\n"
    + ".sc-sem-ic > svg, .sc-sem-ic > .ic, .sc-sem-ic > span > svg { display: none !important; }\n"
    // sem a transição: com ela (também a de 0,01 ms do «reduzir movimento»), a conferida media o tamanho de antes
    + ".sc-quebra { white-space: normal !important; height: auto !important; text-overflow: clip !important; line-height: 1.15 !important; transition: none !important; }\n"
    + ".sc-quebra * { white-space: normal !important; text-overflow: clip !important; transition: none !important; }\n"
    // o nome que passa uma fração de pixel do lugar dele não perde a ponta da última letra (a foto redonda continua cortada)
    + ".sc-quebra :not(svg, svg *, img):not(:has(img, svg)) { overflow: visible !important; }\n"
    + ".sc-parte, .sc-parte * { overflow-wrap: anywhere !important; word-break: break-word !important; }\n"
    + ".sc-mede::before { display: none !important; }\n";
  var ests = new WeakMap(); // a raiz → { botoes, pedido, tudo, mo, folha, tag, largura } (também a conferida sem observar)
  var raizes = new WeakSet(); // as raízes observadas
  var estado = new WeakMap(); // o botão → { n: o passo (1 a 4), k: a letra, letra: a de antes, antes: o estilo de antes, alto: a altura de antes }

  function temTexto(b) { return !!(b.textContent || "").trim(); }

  // o «…» aparece com uma fração de pixel a mais, que o scrollWidth arredonda («Catego…» com 59,4 px de texto em 59)
  function reticencias(e) {
    if (!e.ownerDocument || !e.ownerDocument.createRange) return false;
    var s = getComputedStyle(e);
    if (s.textOverflow !== "ellipsis" || s.overflowX === "visible" || s.whiteSpace === "normal" || /flex|grid/.test(String(s.display))) return false;
    var r = e.ownerDocument.createRange();
    r.selectNodeContents(e);
    if (!r.getBoundingClientRect) return false;
    var lados = ["paddingLeft", "paddingRight", "borderLeftWidth", "borderRightWidth"].reduce(function (t, k) { return t + (parseFloat(s[k]) || 0); }, 0);
    return r.getBoundingClientRect().width > e.getBoundingClientRect().width - lados + 0.05;
  }

  // o que passa da borda do botão. A área do toque (o ::before solto em volta de um botão pequeno) também passa, e não é
  // texto: com ela, mede de novo sem ela
  function sobra(b) {
    function passa() { return b.scrollWidth > b.clientWidth + 1 || b.scrollHeight > b.clientHeight + 2; }
    if (!passa()) return false;
    if (getComputedStyle(b, "::before").position !== "absolute") return true;
    b.classList.add("sc-mede");
    var r = passa();
    b.classList.remove("sc-mede");
    return r;
  }

  // o nome passa da borda do botão (ou de uma parte dele que corta, como o «…»)? Na linha de baixo, também quando o nome
  // pede mais linhas do que cabem na altura de antes (o botão cresceria)
  function corta(b) {
    if (!b.getClientRects().length) return false; // escondido
    if (sobra(b) || reticencias(b)) return true;
    var e = estado.get(b);
    if (e && e.alto && b.classList.contains("sc-quebra") && b.offsetHeight > e.alto + 1) return true;
    var dentro = b.querySelectorAll("*");
    for (var i = 0; i < dentro.length; i++) {
      var e = dentro[i];
      if (e.closest("svg") || e.closest("[data-sc-fora]")) continue;
      var cw = e.clientWidth;
      if (cw && (e.scrollWidth > cw + 1 || reticencias(e))) return true;
    }
    return false;
  }

  function vazia(c) { return !c || c === "transparent" || /^rgba\(.*,\s*0\)$/.test(c) || /\/\s*0\)$/.test(c); }
  // a borda ou o fundo que dá para ver: sem eles, o botão é só o texto e não há onde encostar
  function temBorda(s) {
    if (parseFloat(s.borderLeftWidth) > 0 && s.borderLeftStyle !== "none" && !vazia(s.borderLeftColor)) return true;
    return !vazia(s.backgroundColor) || (!!s.backgroundImage && s.backgroundImage !== "none");
  }
  // onde começa e onde acaba o que está escrito no botão: as linhas do texto e o ícone, não as caixas em volta deles; o que
  // é posto por cima (absolute) não conta
  function escrito(b) {
    var r = b.ownerDocument.createRange(), esq = Infinity, dir = -Infinity;
    function soma(q) {
      for (var i = 0; i < q.length; i++) {
        if (!(q[i].width > 0)) continue;
        esq = Math.min(esq, q[i].left);
        dir = Math.max(dir, q[i].right);
      }
    }
    function anda(p) {
      for (var n = p.firstChild; n; n = n.nextSibling) {
        if (n.nodeType === 3) {
          if (!String(n.nodeValue || "").trim() || !r.getClientRects) continue;
          r.selectNodeContents(n);
          soma(r.getClientRects());
        } else if (n.nodeType === 1) {
          var s = getComputedStyle(n);
          if (s.display === "none" || s.visibility === "hidden" || /absolute|fixed/.test(String(s.position))) continue;
          if (!n.firstChild || String(n.localName).toLowerCase() === "svg") soma([n.getBoundingClientRect()]);
          else anda(n);
        }
      }
    }
    anda(b);
    return dir > esq ? [esq, dir] : null;
  }
  // o nome cabe, mas está colado na borda? O respiro do próprio botão vale quando é menor do que a folga
  function encosta(b) {
    if (!b.getClientRects().length || !b.ownerDocument || !b.ownerDocument.createRange) return false;
    var s = getComputedStyle(b);
    if (!temBorda(s)) return false;
    var e = escrito(b);
    if (!e) return false;
    var c = b.getBoundingClientRect();
    var esq = Math.min(FOLGA, (parseFloat(s.paddingLeft) || 0) + (parseFloat(s.borderLeftWidth) || 0));
    var dir = Math.min(FOLGA, (parseFloat(s.paddingRight) || 0) + (parseFloat(s.borderRightWidth) || 0));
    return e[0] - c.left < esq - 0.5 || c.right - e[1] < dir - 0.5;
  }

  function guardar(b, e) {
    if (!e.antes) e.antes = ["font-size", "min-height"].map(function (k) { return [k, b.style.getPropertyValue(k), b.style.getPropertyPriority(k)]; });
  }

  // o botão volta ao de sempre
  function limpar(b) {
    var e = estado.get(b);
    if (!e) return;
    CLASSES.forEach(function (c) { if (b.classList.contains(c)) b.classList.remove(c); });
    if (e.antes) e.antes.forEach(function (a) {
      if (a[1]) b.style.setProperty(a[0], a[1], a[2]);
      else b.style.removeProperty(a[0]);
    });
    estado.delete(b);
  }

  // põe o botão no passo n (com a letra k no passo 3 em diante): só o que falta; h0 é a altura de antes, medida pelo
  // aplicar antes de a fileira mudar
  function por(b, n, k, h0) {
    var e = estado.get(b);
    if (!e) {
      e = { n: 0, k: 1, letra: 0, antes: null };
      estado.set(b, e);
    }
    if (n >= 1 && !b.classList.contains("sc-quebra")) {
      guardar(b, e);
      var h = h0 || b.offsetHeight;
      if (h) {
        b.style.setProperty("min-height", h + "px", "important");
        e.alto = h;
      }
      b.classList.add("sc-quebra");
    }
    if (n >= 2 && e.k !== k) {
      guardar(b, e);
      if (!e.letra) e.letra = parseFloat(getComputedStyle(b).fontSize) || 0;
      if (e.letra) b.style.setProperty("font-size", (e.letra * k).toFixed(2) + "px", "important");
      e.k = k;
    }
    if (n >= 3 && !b.classList.contains("sc-sem-ic")) b.classList.add("sc-sem-ic");
    if (n >= 4 && !b.classList.contains("sc-parte")) b.classList.add("sc-parte");
    if (n > e.n) e.n = n;
  }

  // as alturas de antes, todas medidas antes de mudar um botão: numa fileira esticada, o primeiro que vai para a linha de
  // baixo cresce os outros, e o seguinte guardava a altura já crescida (a fileira ficava presa nela e perdia o ícone e a
  // palavra à toa)
  function aplicar(f, n, k) {
    var hs = f.map(function (b) { return n >= 1 && !b.classList.contains("sc-quebra") ? b.offsetHeight : 0; });
    f.forEach(function (b, i) { por(b, n, k, hs[i]); });
  }
  function algum(f) { return f.some(corta); }
  function colado(f) { return f.some(encosta); }

  // ------------------------------------------------------------------ numa linha quando cabe
  function grande() { return typeof window.matchMedia === "function" && window.matchMedia(LINHA_MEDIA).matches; }
  function tirarLinha(p) {
    p.classList.remove("sc-linha");
    p.style.removeProperty("--sc-n");
  }
  function alta(f) { return Math.max.apply(null, f.map(function (b) { return b.offsetHeight; })); }
  // a fileira pode ir para uma linha só: a tela grande, uma grade só de botões à vista, de 2 a LINHA_MAX
  function podeLinha(p, f) {
    if (!grande() || f.length < 2 || f.length > LINHA_MAX || !p.classList || p.hasAttribute("data-sc-grade")) return false;
    var vis = Array.prototype.filter.call(p.children, function (c) { return c.getClientRects().length; });
    if (vis.length !== f.length || vis.some(function (c) { return f.indexOf(c) < 0; })) return false;
    var d = getComputedStyle(p).display;
    return d === "grid" || d === "inline-grid";
  }
  /* a fileira está (ou ficou) numa linha só? Já numa linha: continua enquanto pode e nada corta. Senão, tenta só quando
     ela quebrou em mais de uma linha, e volta se um nome corta ou encosta na borda ou um botão fica mais alto. */
  function linha(p, f) {
    var ja = p.classList && p.classList.contains("sc-linha");
    if (!podeLinha(p, f)) {
      if (ja) tirarLinha(p);
      return false;
    }
    if (ja) {
      p.style.setProperty("--sc-n", String(f.length));
      if (!algum(f) && !colado(f)) return true;
      tirarLinha(p);
      return false;
    }
    var tops = {};
    f.forEach(function (b) { tops[Math.round(b.getBoundingClientRect().top)] = 1; });
    if (Object.keys(tops).length < 2) return false;
    var antes = alta(f);
    p.style.setProperty("--sc-n", String(f.length));
    p.classList.add("sc-linha");
    if (!algum(f) && !colado(f) && alta(f) <= antes + 1) return true;
    tirarLinha(p);
    return false;
  }

  // ------------------------------------------------------------------ as duas colunas
  // o nome fica colado na borda? (o que está dentro do botão, com o ícone, mais a folga dos dois lados não cabe)
  function apertado(b) {
    if (!b.getClientRects().length || !b.ownerDocument || !b.ownerDocument.createRange) return false;
    var r = b.ownerDocument.createRange();
    r.selectNodeContents(b);
    var w = r.getBoundingClientRect().width;
    return w > 0 && w + 2 * FOLGA > b.getBoundingClientRect().width + 0.5;
  }
  function tirarDuas(p) { p.classList.remove("sc-duas"); p.style.removeProperty("--sc-h"); }
  // a fileira pode ir para duas colunas: 3 ou mais botões numa linha só, numa grade ou num grupo de escolhas, só de botões
  function podeDuas(p, f) {
    if (f.length < 4 || !p.classList || p.classList.contains("sc-linha") || p.hasAttribute("data-sc-grade")) return false;
    var papel = p.getAttribute("role") || "";
    if (papel === "tablist") return false;
    var d = getComputedStyle(p).display;
    if (!(d === "grid" || d === "inline-grid" || ((d === "flex" || d === "inline-flex") && (papel === "radiogroup" || papel === "group")))) return false;
    var vis = Array.prototype.filter.call(p.children, function (c) { return c.getClientRects().length; });
    if (vis.length !== f.length || vis.some(function (c) { return f.indexOf(c) < 0; })) return false;
    var t0 = Math.round(f[0].getBoundingClientRect().top), juntos = 0;
    f.forEach(function (b) { if (Math.abs(Math.round(b.getBoundingClientRect().top) - t0) <= 1) juntos++; });
    return juntos >= 3;
  }
  function duas(p, f) {
    if (p.classList && p.classList.contains("sc-duas")) return true;
    var cel = window.innerWidth <= 600;
    if (!podeDuas(p, f) || !f.some(function (b) { return corta(b) || (cel && apertado(b)); })) return false;
    var h = Math.round(f[0].getBoundingClientRect().height);
    if (h >= 30) p.style.setProperty("--sc-h", h + "px");
    p.classList.add("sc-duas");
    return true;
  }

  // ------------------------------------------------------------------ a última sozinha
  // a grade só de escolhas à vista, com 2 ou mais numa linha: a que ficou sozinha na última linha vai até a borda. A classe
  // fica enquanto os botões à vista são os mesmos (a largura que muda confere do começo)
  var sos = new WeakMap(); // o pai → quantos botões à vista na última conferida
  function sozinha(p, f) {
    var vis = f.filter(function (b) { return b.getClientRects().length; }), ult = vis[vis.length - 1];
    if (ult && sos.get(p) === vis.length && ult.classList.contains("sc-so")) return;
    f.forEach(function (b) { if (b.classList.contains("sc-so")) b.classList.remove("sc-so"); });
    if (vis.length < 3 || !p.classList || p.hasAttribute("data-sc-grade") || p.getAttribute("role") === "tablist") return;
    if (p.classList.contains("sc-linha") || p.classList.contains("sc-duas") || f.some(function (b) { return b.matches(ACAO); })) return;
    var d = getComputedStyle(p).display;
    if (d !== "grid" && d !== "inline-grid") return;
    if (Array.prototype.some.call(p.children, function (c) { return c.getClientRects().length && vis.indexOf(c) < 0; })) return;
    var y = vis.map(function (b) { return Math.round(b.getBoundingClientRect().top); }), fim = y[y.length - 1];
    if (Math.abs(y[1] - y[0]) > 1 || Math.abs(y[y.length - 2] - fim) <= 1) return;
    ult.classList.add("sc-so");
    sos.set(p, vis.length);
  }

  // o mínimo da letra da fileira com o ícone: 80%, e nunca a menos de MENOR px no botão de letra menor
  function minimo(f) {
    var px = Math.min.apply(null, f.map(function (b) { var e = estado.get(b); return (e && e.letra) || parseFloat(getComputedStyle(b).fontSize) || Infinity; }));
    return Math.min(1, Math.max(MIN, MENOR / px));
  }

  // a fileira sobe de passo até nenhum botão cortar (ou até o último): a linha de baixo, a letra até 80% ou 12 px, sem o
  // ícone (a letra recomeça do tamanho de sempre e desce só até caber) e a palavra que quebra. A que só encosta na borda para
  // na letra de 90%
  function subir(f, n, k) {
    var comIcone = minimo(f);
    aplicar(f, n, k);
    while (n < 4 && (algum(f) || (k - PASSO >= Math.max(MIN_ENCOSTA, comIcone) - 1e-9 && colado(f)))) {
      var chao = n < 3 ? comIcone : MIN;
      if (n === 1) {
        n = 2;
        if (k === 1) k = Math.max(1 - PASSO, chao);
      } else if (k > chao + 1e-9) k = Math.max(Math.round((k - PASSO) * 100) / 100, chao);
      else if (n === 2) {
        n = 3;
        k = 1;
      } else n = 4;
      aplicar(f, n, k);
    }
  }

  function estDe(raiz) {
    var est = ests.get(raiz);
    if (!est) {
      est = { botoes: SELETOR, pedido: false, tudo: true, mo: null, folha: null, tag: null, largura: -1 };
      ests.set(raiz, est);
    }
    return est;
  }

  function estilo(raiz, est) {
    if (raiz.nodeType !== 9 && "adoptedStyleSheets" in raiz && typeof CSSStyleSheet === "function") {
      if (est.folha && raiz.adoptedStyleSheets.indexOf(est.folha) >= 0) return;
      try {
        var f = est.folha || new CSSStyleSheet();
        if (!est.folha) f.replaceSync(CSS);
        est.folha = f;
        raiz.adoptedStyleSheets = raiz.adoptedStyleSheets.concat([f]);
        return;
      } catch (e) {
        est.folha = null; // sem as folhas de estilo de construir: a <style> de sempre
      }
    }
    var onde = raiz.nodeType === 9 ? raiz.head || raiz.documentElement : raiz;
    if (est.tag && est.tag.parentNode === onde) return;
    var doc = raiz.nodeType === 9 ? raiz : raiz.ownerDocument || document;
    est.tag = doc.createElement("style");
    est.tag.setAttribute("data-semcorte", "");
    est.tag.textContent = CSS;
    onde.appendChild(est.tag);
  }

  /* confere a raiz. tudo: do começo (a largura mudou); sem ele, só sobe. Devolve quantas fileiras estão ajudadas. */
  function conferir(raiz, tudo) {
    if (tudo === undefined) tudo = true;
    var est = estDe(raiz);
    estilo(raiz, est);
    if (tudo) {
      Array.prototype.forEach.call(raiz.querySelectorAll(".sc-linha"), tirarLinha);
      Array.prototype.forEach.call(raiz.querySelectorAll(".sc-duas"), tirarDuas);
      Array.prototype.forEach.call(raiz.querySelectorAll(".sc-so"), function (b) { b.classList.remove("sc-so"); });
    }
    var fileiras = new Map(); // os botões com o mesmo pai
    Array.prototype.forEach.call(raiz.querySelectorAll(est.botoes), function (b) {
      if (b.closest("[data-sc-fora]") || !temTexto(b)) return limpar(b);
      if (tudo) limpar(b);
      var p = b.parentNode;
      if (!fileiras.has(p)) fileiras.set(p, []);
      fileiras.get(p).push(b);
    });
    var ajudadas = 0;
    fileiras.forEach(function (f, p) {
      var n = 0, k = 1;
      f.forEach(function (b) {
        var e = estado.get(b);
        if (e && e.n > n) n = e.n;
        if (e && e.k < k) k = e.k;
      });
      if (!n && linha(p, f)) return;
      var emDuas = !n && duas(p, f);
      sozinha(p, f);
      if (n) subir(f, n, k);
      else if (algum(f) || (!emDuas && colado(f))) subir(f, 1, 1);
      else {
        if (emDuas) ajudadas++;
        return;
      }
      ajudadas++;
    });
    if (est.mo) est.mo.takeRecords(); // o que mudou aqui não pede outra conferida
    return ajudadas;
  }

  function observar(raiz, opc) {
    if (!raiz || raizes.has(raiz)) return;
    var est = estDe(raiz);
    if (opc && opc.botoes) est.botoes = opc.botoes;
    raizes.add(raiz);
    var quadro = window.requestAnimationFrame ? function (f) { window.requestAnimationFrame(f); } : function (f) { setTimeout(f, 16); };
    function agendar(tudo) {
      if (tudo) est.tudo = true;
      if (est.pedido) return;
      est.pedido = true;
      quadro(function () {
        var t = est.tudo;
        est.pedido = false;
        est.tudo = false;
        // a conta que dá erro (uma página que troca o getComputedStyle): nada escapa, e a próxima mudança confere tudo de novo
        try { conferir(raiz, t); } catch (e) { est.tudo = true; }
      });
    }
    if (typeof MutationObserver === "function") {
      est.mo = new MutationObserver(function () { agendar(false); });
      est.mo.observe(raiz, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ["class", "hidden", "open", "aria-pressed", "aria-expanded"] });
    }
    var alvo = raiz.host || raiz.documentElement;
    if (typeof ResizeObserver === "function" && alvo) {
      new ResizeObserver(function (es) {
        var w = Math.round(es[0].contentRect.width);
        if (w !== est.largura) {
          est.largura = w;
          agendar(true);
        }
      }).observe(alvo);
    }
    var doc = raiz.nodeType === 9 ? raiz : raiz.ownerDocument;
    if (doc && doc.fonts && doc.fonts.ready) doc.fonts.ready.then(function () { agendar(true); }, function () {});
    agendar(true);
  }

  window.semCorte = { observar: observar, conferir: conferir, corta: corta, encosta: encosta, SELETOR: SELETOR };
})();
