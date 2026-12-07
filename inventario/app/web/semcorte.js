/* semcorte.js: igual em todos os apps (tools/iguais.py; o PADROES.md, «O texto de um botão nunca é cortado»).
   O dono, com os prints do Lançamentos e do Recebimento cortados no celular: "os textos nunca devem cortar nos botões,
   em todos os apps, coloca no padrão". Numa fileira de botões (os do mesmo pai) em que um nome não cabe:
     1. os botões da fileira perdem o ícone, todos juntos (ficam iguais);
     2. se ainda não cabe, o nome vai para a linha de baixo, entre as palavras;
     3. se ainda não cabe (uma palavra sozinha), a letra da fileira diminui aos poucos, até 80%;
     4. e, se nem assim, a palavra quebra: nunca o «…» nem a letra comida pela borda.
   Quando a largura muda (a tela girou, o zoom), confere tudo do começo: o botão que voltou a caber volta ao de sempre.
   Quando a tela muda (o app desenhou de novo), só sobe: o botão novo de uma fileira ajudada fica igual aos outros, e a
   fileira que ainda corta passa ao passo seguinte. Assim nada fica indo e voltando.

   Uso: semCorte.observar(raiz, { botoes }) com a raiz do app (o document ou o shadowRoot); botoes são os seletores dos
   botões a conferir (de início, o SELETOR). semCorte.conferir(raiz) confere tudo na hora (os testes) e devolve quantas
   fileiras precisaram de ajuda. Um elemento com data-sc-fora (o botão ou o que está em volta) fica de fora. */
(function () {
  "use strict";
  if (typeof window === "undefined" || window.semCorte) return;
  var SELETOR = ".seg > button, .btn, .chip, .pick, .pk, .escolha";
  var MIN = 0.8, PASSO = 0.05;
  var CLASSES = ["sc-sem-ic", "sc-quebra", "sc-parte"];
  var CSS = ".sc-sem-ic > svg, .sc-sem-ic > .ic { display: none !important; }\n"
    + ".sc-quebra { white-space: normal !important; height: auto !important; text-overflow: clip !important; line-height: 1.15 !important; }\n"
    + ".sc-quebra * { white-space: normal !important; text-overflow: clip !important; }\n"
    + ".sc-parte, .sc-parte * { overflow-wrap: anywhere !important; word-break: break-word !important; }\n";
  var ests = new WeakMap(); // a raiz → { botoes, pedido, tudo, mo, folha, tag, largura } (também a conferida sem observar)
  var raizes = new WeakSet(); // as raízes observadas
  var estado = new WeakMap(); // o botão → { n: o passo (1 a 4), k: a letra, letra: a de antes, antes: o estilo de antes }

  function temTexto(b) { return !!(b.textContent || "").trim(); }

  // o nome passa da borda do botão (ou de uma parte dele que corta, como o «…»)?
  function corta(b) {
    if (!b.getClientRects().length) return false; // escondido
    if (b.scrollWidth > b.clientWidth + 1 || b.scrollHeight > b.clientHeight + 2) return true;
    var dentro = b.querySelectorAll("*");
    for (var i = 0; i < dentro.length; i++) {
      var e = dentro[i];
      if (e.closest("svg") || e.closest("[data-sc-fora]")) continue;
      var cw = e.clientWidth;
      if (cw && e.scrollWidth > cw + 1) return true;
    }
    return false;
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

  // põe o botão no passo n (com a letra k no passo 3 em diante): só o que falta
  function por(b, n, k) {
    var e = estado.get(b);
    if (!e) {
      e = { n: 0, k: 1, letra: 0, antes: null };
      estado.set(b, e);
    }
    if (n >= 1 && !b.classList.contains("sc-sem-ic")) b.classList.add("sc-sem-ic");
    if (n >= 2 && !b.classList.contains("sc-quebra")) {
      guardar(b, e);
      var h = b.offsetHeight;
      if (h) b.style.setProperty("min-height", h + "px", "important");
      b.classList.add("sc-quebra");
    }
    if (n >= 3 && e.k !== k) {
      guardar(b, e);
      if (!e.letra) e.letra = parseFloat(getComputedStyle(b).fontSize) || 0;
      if (e.letra) b.style.setProperty("font-size", (e.letra * k).toFixed(2) + "px", "important");
      e.k = k;
    }
    if (n >= 4 && !b.classList.contains("sc-parte")) b.classList.add("sc-parte");
    if (n > e.n) e.n = n;
  }

  function aplicar(f, n, k) { f.forEach(function (b) { por(b, n, k); }); }
  function algum(f) { return f.some(corta); }

  // a fileira sobe de passo até nenhum botão cortar (ou até o último)
  function subir(f, n, k) {
    aplicar(f, n, k);
    while (n < 4 && algum(f)) {
      if (n < 3) n++;
      else if (k - PASSO >= MIN - 1e-9) k = Math.round((k - PASSO) * 100) / 100;
      else n = 4;
      if (n === 3 && k === 1) k = 1 - PASSO;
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
    var fileiras = new Map(); // os botões com o mesmo pai
    Array.prototype.forEach.call(raiz.querySelectorAll(est.botoes), function (b) {
      if (b.closest("[data-sc-fora]") || !temTexto(b)) return limpar(b);
      if (tudo) limpar(b);
      var p = b.parentNode;
      if (!fileiras.has(p)) fileiras.set(p, []);
      fileiras.get(p).push(b);
    });
    var ajudadas = 0;
    fileiras.forEach(function (f) {
      var n = 0, k = 1;
      f.forEach(function (b) {
        var e = estado.get(b);
        if (e && e.n > n) n = e.n;
        if (e && e.k < k) k = e.k;
      });
      if (n) subir(f, n, k);
      else if (algum(f)) subir(f, 1, 1);
      else return;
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
        conferir(raiz, t);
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

  window.semCorte = { observar: observar, conferir: conferir, corta: corta, SELETOR: SELETOR };
})();
