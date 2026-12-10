/* Teclado no computador (o dono: "apertar enter já salva algo, daí fui tentando usar tab, mas o tab foca em
   expandir/retrair, quando nunca deveria; em partes de seleção no 'onde' 'prazo' a seta para o lado não mexe e não muda
   as opções da tela de adicionar, muda da tela atrás, focando nas opções da barra lateral").

   Arquivo igual em todos os apps (tools/iguais.py). Sem exportar nada: num app com módulos, `import "./teclas.js"`; numa
   página comum, <script src="teclas.js">. Os dois põem window.tecladoComputador, que cada app chama uma vez:

     tecladoComputador({ raiz: () => document ou o shadowRoot, janelas: ".sheet, .sair-caixa", grupos: ".chip-row, .seg",
                         adicionar: ".tab.fab" })

   O que faz, só com teclado de verdade (o celular não tem Tab nem setas):
   - Com uma janela aberta, o Tab fica dentro dela (a última aberta, a de cima): vai e volta entre os campos e os botões
     dela, nunca para a tela de trás nem para a barra lateral. Se o foco está fora (na tela de trás), o Tab entra na janela.
   - Os títulos que fecham e abrem (os cartões, os campos, os grupos, Filtros e Agrupar por) ficam fora do Tab: o app põe
     tabindex="-1" neles; aqui o Tab também pula o que tiver data-sem-tab.
   - Nas escolhas em botões (Onde, Prazo, Quem faz, a cor…), as setas andam entre as opções do campo, e o Enter ou o
     Espaço escolhe. A tela de trás não se mexe. Para o lado, a opção do lado (no fim da linha, a primeira da linha de
     baixo); para cima e para baixo (o dono: "tecla para cima e para baixo deveria de fato subir e descer a linha"), a opção
     da linha de cima ou de baixo, a mais perto na mesma coluna; sem linha ali, numa janela, o campo de antes ou o seguinte.
   - Busca com lista de resultados (o dono: "quando eu escrevo tipo balança e aperto para seta para baixo, deveria navegar
     entre os itens, o tab não pode navegar dentro deles e sim somente ir para a próxima"): a lista que o app marca com
     data-resultados, logo depois de um campo de busca (input type=search ou data-busca). No campo, a seta para baixo vai
     ao primeiro resultado; nos resultados, as setas sobem e descem (para cima no primeiro, volta ao campo), o Home e o
     End vão ao primeiro e ao último, e o Enter escolhe. O Tab pula os resultados: do campo ou de um resultado, vai para o
     que vem depois da lista (com o Shift, de um resultado volta ao campo).
   - Atalhos (o dono: "se eu apertar f2 ele abrir o adicionar, f4 ele clica no salvar"): o F2 toca no Adicionar do app (a
     opção adicionar: o seletor do botão, ou uma função), com nenhuma janela aberta; o F4 toca no botão verde da janela de
     cima (o Salvar, o Adicionar: a opção principal, conferida pela cor verde) e, sem janela, no botão verde do cartão onde
     está o foco. Passando o mouse, os dois botões dizem a tecla («Salvar (F4)»).
   - O contorno do foco só com o teclado (o dono: "percebi que o foco em vários campos fica muito estranho"): o jeito da
     última mexida fica no data-foco do <html> e do host do app (no Shadow DOM): «teclado» com o Tab e as teclas que andam
     (as setas, o Home, o End, o PageUp e o PageDown fora de um campo de texto), «ponteiro» com o mouse e o dedo. O CSS
     de cada app só desenha o contorno com data-foco="teclado": o foco que o app põe de volta depois de desenhar a tela
     (o mesmo botão, a linha) não mostra o contorno depois de um clique ou de um toque. */
(function () {
  if (typeof window === "undefined" || window.tecladoComputador) return;
  const FOCAVEIS = 'a[href], button:not([disabled]), input:not([disabled]):not([type="hidden"]), select:not([disabled]), textarea:not([disabled]), [tabindex]';
  const SETAS = { ArrowLeft: -1, ArrowUp: -1, ArrowRight: 1, ArrowDown: 1, Home: -Infinity, End: Infinity };
  // o botão da ação principal (o Salvar, o Adicionar): o verde de todos os apps (PADROES.md, «A cor só no que importa»)
  const PRINCIPAL = ".btn.primary, .btn.pri, .sair-salvar, [data-principal]";
  const VERDE = "rgb(26, 127, 55)";
  const CARTAO = "form, section, .panel, .card, .sec, [role=dialog]";

  // o elemento com o foco, também dentro do Shadow DOM
  function ativo() {
    let a = document.activeElement;
    while (a && a.shadowRoot && a.shadowRoot.activeElement) a = a.shadowRoot.activeElement;
    return a;
  }
  const visivel = (el) => !!el && el.getClientRects().length > 0 && getComputedStyle(el).visibility !== "hidden";
  function focaveis(caixa) {
    return [...caixa.querySelectorAll(FOCAVEIS)].filter((el) => el.tabIndex >= 0 && !el.hasAttribute("data-sem-tab") && !el.closest("[inert]") && visivel(el));
  }
  // a janela de cima: a última visível na ordem da página
  function janelaDeCima(raiz, sel) {
    if (!raiz || !sel) return null;
    const lista = [...raiz.querySelectorAll(sel)].filter(visivel);
    return lista.length ? lista[lista.length - 1] : null;
  }
  const dentro = (caixa, el) => {
    for (let n = el; n; n = n.parentNode || n.host) if (n === caixa) return true;
    return false;
  };
  // uma caixa de seleção do selectsheet.js aberta cuida das teclas dela
  const selecaoAberta = () => !!document.querySelector(".ss-wrap");
  // um campo onde as setas andam no texto (não mudam o jeito de mexer)
  const escrevendo = (el) => !!el && !!el.matches && el.matches('textarea, [contenteditable]:not([contenteditable="false"]), input:not([type="checkbox"]):not([type="radio"]):not([type="button"]):not([type="submit"]):not([type="reset"]):not([type="range"]):not([type="color"]):not([type="file"])');

  let raizFoco = null;
  const marcarFoco = (modo) => {
    const r = raizFoco ? raizFoco() : null;
    for (const el of [document.documentElement, r && r.host]) if (el && el.getAttribute("data-foco") !== modo) el.setAttribute("data-foco", modo);
  };

  window.tecladoComputador = function (op) {
    const o = Object.assign({ raiz: () => document, janelas: "", grupos: ".chip-row, .seg, [role=radiogroup], [role=group]", adicionar: "", principal: PRINCIPAL, resultados: "[data-resultados]" }, op || {});
    raizFoco = o.raiz;
    const offs = [];
    const on = (alvo, ev, fn, cap = true) => {
      if (!alvo || !alvo.addEventListener) return;
      alvo.addEventListener(ev, fn, cap);
      offs.push(() => alvo.removeEventListener(ev, fn, cap));
    };
    const porId = (r, id) => {
      if (!id) return null;
      if (r && typeof r.getElementById === "function") return r.getElementById(id) || document.getElementById?.(id) || null;
      const esc = typeof CSS !== "undefined" && CSS.escape ? CSS.escape(id) : String(id).replace(/[^a-zA-Z0-9_-]/g, "\\$&");
      try { return r?.querySelector?.(`#${esc}`) || document.getElementById?.(id) || null; } catch { return document.getElementById?.(id) || null; }
    };
    // o jeito da última mexida (o contorno do foco só com o teclado): no <html> e no host do app (uma única inscrição por página)
    if (!window.__teclasFoco) {
      window.__teclasFoco = true;
      window.addEventListener("pointerdown", () => marcarFoco("ponteiro"), true);
    }
    on(
      window,
      "keydown",
      (e) => {
        if (e.key === "Tab" || (/^(Arrow|Page)|^(Home|End)$/.test(e.key) && !escrevendo(ativo()))) marcarFoco("teclado");
      },
      true,
    );
    // a busca e a lista de resultados dela: a primeira lista marcada que vem depois do campo, na mesma janela (ou na tela)
    const ehBusca = (el) => !!el && !!el.matches && el.matches('input[type="search"], input[data-busca], [data-busca] input');
    const casaDe = (el) => (o.janelas && el.closest && el.closest(o.janelas)) || o.raiz();
    const listaDe = (campo) => {
      const casa = casaDe(campo);
      if (!casa) return null;
      return [...casa.querySelectorAll(o.resultados)].find((l) => campo.compareDocumentPosition(l) & Node.DOCUMENT_POSITION_FOLLOWING && itensDe(l).length) || null;
    };
    const buscaDe = (lista) => {
      const casa = casaDe(lista);
      const cs = casa ? [...casa.querySelectorAll('input[type="search"], input[data-busca], [data-busca] input')].filter((c) => visivel(c) && c.compareDocumentPosition(lista) & Node.DOCUMENT_POSITION_FOLLOWING) : [];
      return cs.length ? cs[cs.length - 1] : null;
    };
    // as linhas da lista (li, [role=option], tr ou o que o app marca com data-resultado); o resto dela (o Selecionar, o
    // Agrupar por, os títulos dos grupos) fica como está
    const LINHA = "li, [role=listitem], [role=option], tr, [data-resultado]";
    const nasLinhas = (lista) => [...lista.querySelectorAll(FOCAVEIS)].filter((el) => !!el.closest(LINHA) && dentro(lista, el.closest(LINHA)) && !el.matches("input, select, textarea"));
    // um resultado por linha (o primeiro botão ou link dela), na ordem da tela; o que já era tabindex=-1 (um título que
    // fecha) fica de fora
    const itensDe = (lista) => {
      const linhas = new Set();
      return nasLinhas(lista).filter((el) => {
        if (el.disabled || !visivel(el) || (el.tabIndex < 0 && !el.hasAttribute("data-res"))) return false;
        const linha = el.closest(LINHA);
        if (linhas.has(linha)) return false;
        linhas.add(linha);
        return true;
      });
    };
    // fora do Tab: os resultados ganham tabindex=-1 (as setas ainda os alcançam)
    const tirarDoTab = () => {
      const raiz = o.raiz();
      if (!raiz) return;
      for (const l of raiz.querySelectorAll(o.resultados)) for (const el of nasLinhas(l)) if (el.tabIndex >= 0) { el.tabIndex = -1; el.setAttribute("data-res", ""); }
    };
    // o F2: o botão do Adicionar (o que está à vista; senão, o da barra escondida no computador)
    const botaoAdicionar = () => {
      if (!o.adicionar || typeof o.adicionar !== "string") return null;
      const raiz = o.raiz();
      const todos = raiz ? [...raiz.querySelectorAll(o.adicionar)].filter((b) => !b.disabled) : [];
      return todos.find(visivel) || todos[0] || null;
    };
    // o F4: o botão verde da janela de cima ou, sem janela, o do cartão onde está o foco
    const botaoPrincipal = () => {
      const raiz = o.raiz();
      let onde = janelaDeCima(raiz, o.janelas);
      if (!onde) {
        const a = ativo();
        onde = a && a.closest && a !== document.body ? a.closest(CARTAO) : null;
        if (!onde || !dentro(raiz, onde)) return null;
      }
      const bts = [...onde.querySelectorAll(o.principal)].filter((b) => !b.disabled && b.getAttribute("aria-disabled") !== "true" && !b.closest("[inert]") && visivel(b));
      const verdes = bts.filter((b) => getComputedStyle(b).backgroundColor === VERDE);
      return verdes[verdes.length - 1] || (onde.matches(o.janelas || ":not(*)") ? bts[bts.length - 1] : null) || null;
    };
    const dica = (b, tecla) => {
      const nome = (b.getAttribute("aria-label") || b.textContent || "").replace(/\s+/g, " ").trim();
      const t = nome ? `${nome} (${tecla})` : tecla;
      if (b.title !== t) b.title = t;
    };
    on(
      window,
      "pointerover",
      (e) => {
        if (e.pointerType && e.pointerType !== "mouse") return;
        const b = e.composedPath().find((x) => x instanceof Element && x.matches("button, a[href], [role=button]"));
        if (!b) return;
        if (b === botaoAdicionar()) dica(b, "F2");
        else if (b === botaoPrincipal()) dica(b, "F4");
      },
      true,
    );
    on(
      window,
      "keydown",
      (e) => {
        if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey || selecaoAberta()) return;
        const raiz = o.raiz();
        const caixa = janelaDeCima(raiz, o.janelas);
        const a = ativo();
        if (e.key === "F2" || e.key === "F4") {
          if (e.shiftKey || e.repeat) return;
          if (e.key === "F2") {
            if (caixa || !o.adicionar) return;
            e.preventDefault();
            if (typeof o.adicionar === "function") o.adicionar();
            else { const b = botaoAdicionar(); if (b) b.click(); }
            return;
          }
          const b = botaoPrincipal();
          if (!b) return;
          e.preventDefault();
          e.stopPropagation();
          // o campo com o foco entrega o que foi escrito (o change) antes do toque
          if (a && a !== b && a.matches && a.matches("input, textarea, select, [contenteditable]")) a.blur();
          setTimeout(() => { const c = botaoPrincipal() || b; if (c.isConnected) c.click(); }, 0);
          return;
        }
        // uma parada por campo de escolhas (a escolhida, ou a primeira); dentro dele, as setas
        const grupo = (el) => (el && el.closest && el.matches("button, [role=radio]") ? el.closest(o.grupos) : null);
        // a próxima parada do Tab na janela (para trás com volta), o mesmo que o Tab; sem a ronda (as setas), não passa
        // do fim para o começo
        const pararEm = (volta, ronda = true, de = a) => {
          const vistos = new Set();
          const L = [];
          for (const el of focaveis(caixa)) {
            const g = grupo(el);
            if (!g) { L.push(el); continue; }
            if (vistos.has(g)) continue;
            vistos.add(g);
            const bts = focaveis(g).filter((x) => grupo(x) === g);
            L.push(bts.find((x) => x.classList.contains("on") || x.getAttribute("aria-checked") === "true" || x.getAttribute("aria-pressed") === "true") || bts[0] || el);
          }
          if (!L.length) return null;
          const ga = dentro(caixa, de) ? grupo(de) : null;
          let i = ga ? L.findIndex((x) => grupo(x) === ga) : L.indexOf(de);
          if (i < 0 && !dentro(caixa, de)) i = volta ? 0 : -1;
          if (!ronda && (volta ? i <= 0 : i >= L.length - 1)) return null;
          return volta ? L[(i <= 0 ? L.length : i) - 1] : L[(i + 1) % L.length];
        };
        // o resultado onde está o foco, e a lista dele
        const naLista = a && a.closest && a.closest(LINHA) ? a.closest(o.resultados) : null;
        if (e.key === "Tab") {
          tirarDoTab();
          if (naLista) {
            // de um resultado: com o Shift, o campo de busca; sem, o que vem depois da lista (o mesmo que o Tab do campo)
            const campo = buscaDe(naLista);
            if (e.shiftKey && campo) { e.preventDefault(); campo.focus(); return; }
            if (!caixa) return;
            const prox = pararEm(false, true, campo || a);
            if (!prox) return;
            e.preventDefault();
            prox.focus();
            return;
          }
          if (!caixa) return;
          const prox = pararEm(e.shiftKey);
          if (!prox) return;
          e.preventDefault();
          prox.focus();
          return;
        }
        if (!(e.key in SETAS) || !a || !a.closest) return;
        // a busca e os resultados: para baixo no campo, o primeiro; nos resultados, para cima e para baixo
        if (e.key === "ArrowDown" && ehBusca(a)) {
          const lista = listaDe(a);
          const L = lista ? itensDe(lista) : [];
          if (!L.length) return;
          tirarDoTab();
          e.preventDefault();
          e.stopPropagation();
          marcarFoco("teclado"); // do campo de busca à lista: agora é o teclado que anda
          L[0].focus();
          return;
        }
        if (naLista && (e.key === "ArrowUp" || e.key === "ArrowDown" || e.key === "Home" || e.key === "End")) {
          const L = itensDe(naLista);
          const i = L.findIndex((x) => x === a || x.contains(a));
          if (i < 0) return;
          e.preventDefault();
          e.stopPropagation();
          if (e.key === "Home") L[0].focus();
          else if (e.key === "End") L[L.length - 1].focus();
          else if (e.key === "ArrowDown") L[Math.min(L.length - 1, i + 1)].focus();
          else if (i > 0) L[i - 1].focus();
          else { const campo = buscaDe(naLista); if (campo) campo.focus(); }
          return;
        }
        if (a.matches('input:not([type="checkbox"]):not([type="radio"]), textarea, select, [contenteditable]')) return;
        const g = a.closest(o.grupos);
        if (!g || (caixa && !dentro(caixa, g))) return;
        const L = [...g.querySelectorAll("button:not([disabled]), [role=radio], [role=tab]")].filter((x) => visivel(x) && x.closest(o.grupos) === g);
        const i = L.indexOf(a);
        if (i < 0 || L.length < 2) return;
        if (e.key === "ArrowUp" || e.key === "ArrowDown") {
          // a linha de cima ou de baixo: a opção mais perto na mesma coluna
          const baixo = e.key === "ArrowDown";
          const r = a.getBoundingClientRect();
          const cy = r.top + r.height / 2;
          const cx = r.left + r.width / 2;
          const meio = (x) => { const q = x.getBoundingClientRect(); return [q.left + q.width / 2, q.top + q.height / 2]; };
          const outras = L.filter((x) => x !== a).map((x) => [x, ...meio(x)]).filter(([, , y]) => (baixo ? y > cy + r.height / 2 : y < cy - r.height / 2));
          if (outras.length) {
            const alvoY = baixo ? Math.min(...outras.map((v) => v[2])) : Math.max(...outras.map((v) => v[2]));
            const linha = outras.filter((v) => Math.abs(v[2] - alvoY) < r.height / 2);
            linha.sort((u, v) => Math.abs(u[1] - cx) - Math.abs(v[1] - cx));
            e.preventDefault();
            e.stopPropagation();
            linha[0][0].focus();
            return;
          }
          // sem linha ali: numa janela, o campo de antes ou o seguinte; fora dela, a página rola como sempre
          if (!caixa) return;
          const prox = pararEm(!baixo, false);
          e.preventDefault();
          e.stopPropagation();
          if (prox) prox.focus();
          return;
        }
        e.preventDefault();
        e.stopPropagation();
        const d = SETAS[e.key];
        const j = d === -Infinity ? 0 : d === Infinity ? L.length - 1 : Math.max(0, Math.min(L.length - 1, i + d));
        L[j].focus();
      },
      true,
    );

    // Fora da tela, as animações param: o CSS de cada app usa o data-offscreen que o content-visibility: auto avisa
    const bindRoot = (ev, fn, cap = true) => {
      on(window, ev, fn, cap);
      const r = o.raiz();
      if (r && r !== document) on(r, ev, fn, cap);
    };
    bindRoot("contentvisibilityautostatechange", (e) => {
      const t = e.target;
      if (t && t.setAttribute) t.setAttribute("data-offscreen", e.skipped ? "true" : "false");
    }, true);

    // O termo procurado fica marcado na lista (sem mexer no texto). Espera 150 ms sem tecla e só refaz quando o termo
    // muda. Nos apps em Lit (realce: false), quem marca é o app, depois de desenhar a lista.
    let realceT = 0;
    let realceQ = "";
    const atualizarBusca = (e) => {
      if (o.realce === false || !ehBusca(e.target)) return;
      const q = e.target.value || "";
      clearTimeout(realceT);
      realceT = setTimeout(() => {
        if (q === realceQ) return;
        realceQ = q;
        realcarBusca(o.raiz(), q);
      }, 150);
    };
    bindRoot("input", atualizarBusca, true);
    bindRoot("search", atualizarBusca, true);

    // closedby="any" onde o navegador ainda não tem: o toque fora da janela passa pelo cancel, e a pergunta de salvar vale
    bindRoot("click", (e) => {
      if (e.defaultPrevented || (typeof HTMLDialogElement !== "undefined" && "closedBy" in HTMLDialogElement.prototype)) return;
      const dlg = e.target;
      if (!dlg || dlg.localName !== "dialog" || !dlg.open || dlg.getAttribute("closedby") !== "any") return;
      const rect = dlg.getBoundingClientRect();
      const dentro = rect.top <= e.clientY && e.clientY <= rect.top + rect.height && rect.left <= e.clientX && e.clientX <= rect.left + rect.width;
      if (!dentro) {
        const cancelEv = typeof CustomEvent === "function" ? new CustomEvent("cancel", { cancelable: true }) : null;
        if (!cancelEv || dlg.dispatchEvent?.(cancelEv) !== false) dlg.close?.();
      }
    }, false);

    const stopRolagem = iniciarRolagemUI(o.raiz());
    return () => {
      if (raizFoco === o.raiz) raizFoco = null;
      for (const off of offs) off();
      offs.length = 0;
      clearTimeout(realceT);
      stopRolagem?.();
    };
  };

  // O «Ir para o começo» e a barra fina do quanto a tela já rolou (PADROES.md, «Ir para o começo»): nos apps em Lit, dentro
  // do <main> do Shadow DOM; nas páginas comuns, no <body>. O botão aparece depois de rolar, tem 44 px e some com uma
  // janela aberta; o toque leva ao começo e põe o foco no título da tela.
  function iniciarRolagemUI(raiz) {
    const ehShadow = !!(raiz && raiz.host);
    const scroller = ehShadow ? raiz.querySelector?.("main") : null;
    if (ehShadow && !scroller) return () => {};
    const styleParent = ehShadow ? raiz : document.head;
    const hostParent = ehShadow ? scroller : document.body;
    if (!hostParent || !styleParent || (ehShadow ? raiz.querySelector?.("#mwg-rolagem-css") : document.getElementById?.("mwg-rolagem-css"))) return () => {};
    const st = document.createElement("style");
    st.id = "mwg-rolagem-css";
    const mkSvg = (t) => (document.createElementNS ? document.createElementNS("http://www.w3.org/2000/svg", t) : document.createElement(t));
    const botao = (fundo, texto) => `.mwg-topo{position:fixed;right:16px;bottom:calc(78px + env(safe-area-inset-bottom,0px));z-index:25;width:44px;height:44px;border-radius:50%;border:1px solid color-mix(in srgb,currentColor 16%,${fundo});background:${fundo};color:${texto};box-shadow:0 4px 16px rgba(0,0,0,.16);display:grid;place-items:center;cursor:pointer;visibility:hidden;opacity:0;pointer-events:none;translate:0 12px;transition:visibility .22s,opacity .22s ease,translate .22s ease}`;
    const comum = [
      ".mwg-topo svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}",
      "@media (min-width:900px){.mwg-topo{bottom:24px;right:24px}}",
      "@media (prefers-reduced-motion:reduce){.mwg-topo{transition:none}}",
    ];
    st.textContent = ehShadow
      ? [
          ".mwg-prog{position:sticky;left:0;top:0;width:100%;height:2.5px;margin-bottom:-2.5px;pointer-events:none;z-index:20;transform-origin:0 50%;transform:scaleX(0);background:var(--rv-accent,#1a7f37)}",
          "@media (prefers-reduced-motion:no-preference){@supports (animation-timeline:scroll()){@keyframes mwg-grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}.mwg-prog{animation:mwg-grow auto linear both;animation-timeline:scroll(nearest block)}}}",
          ".mwg-sentinela{height:0;width:0;visibility:hidden;pointer-events:none}",
          botao("var(--rv-surface,#fff)", "var(--rv-text,#111)"),
          ...comum,
          ".mwg-topo:focus-visible{outline:2px solid var(--rv-accent,#1a7f37);outline-offset:2px}",
          "main[data-rolado='1'] .mwg-topo{visibility:visible;opacity:1;pointer-events:auto;translate:0 0}",
          ".root:has(.sheet,.sair-caixa,dialog[open]) .mwg-topo{visibility:hidden!important;opacity:0!important;pointer-events:none!important}",
        ].join("\n")
      : [
          ".mwg-prog{position:fixed;left:0;top:0;width:100%;height:2.5px;pointer-events:none;z-index:28;transform-origin:0 50%;transform:scaleX(0);background:var(--a,var(--accent,var(--verde,#1a7f37)))}",
          "@media (prefers-reduced-motion:no-preference){@supports (animation-timeline:scroll()){@keyframes mwg-grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}.mwg-prog{animation:mwg-grow auto linear both;animation-timeline:scroll(root block)}}}",
          "html{container-type:scroll-state}",
          ".mwg-sentinela{position:absolute;top:0;left:0;width:0;height:0;visibility:hidden;pointer-events:none}",
          botao("var(--surface,var(--card,#fff))", "var(--ink,var(--text,#111))"),
          ...comum,
          ".mwg-topo:focus-visible{outline:2px solid var(--a,var(--accent,#1a7f37));outline-offset:2px}",
          "html[data-rolado='1'] .mwg-topo{visibility:visible;opacity:1;pointer-events:auto;translate:0 0}",
          "@supports (container-type:scroll-state){@container scroll-state(scrollable:top){.mwg-topo{visibility:visible;opacity:1;pointer-events:auto;translate:0 0}}}",
          "body:has(dialog[open],.folha.on,.chat.on,.janela:not([hidden]),.jn-fundo:not([hidden]),.sair-fundo:not([hidden])) .mwg-topo{visibility:hidden!important;opacity:0!important;pointer-events:none!important}",
        ].join("\n");
    styleParent.appendChild(st);
    const prog = document.createElement("div");
    prog.className = "mwg-prog";
    prog.setAttribute("aria-hidden", "true");
    const sent = document.createElement("div");
    sent.className = "mwg-sentinela";
    sent.setAttribute("aria-hidden", "true");
    hostParent.insertBefore(sent, hostParent.firstChild || null);
    hostParent.insertBefore(prog, sent);
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "mwg-topo";
    btn.setAttribute("aria-label", "Ir para o começo");
    btn.setAttribute("title", "Ir para o começo");
    const svg = mkSvg("svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("aria-hidden", "true");
    const path = mkSvg("path");
    path.setAttribute("d", "M12 19V5M5 12l7-7 7 7");
    svg.appendChild(path);
    btn.appendChild(svg);
    const alvoRolagem = ehShadow ? scroller : window;
    const alvoEstado = ehShadow ? scroller : document.documentElement;
    // para onde vai o foco: o título da tela; sem ele, o <main>
    const destino = () => {
      const base = ehShadow ? scroller : document;
      return base.querySelector?.('h1, [role="heading"][aria-level="1"]') || (ehShadow ? scroller : document.querySelector?.('main, [role="main"], #view')) || null;
    };
    const focar = (dest) => {
      if (!dest) return;
      if (!dest.hasAttribute?.("tabindex")) dest.setAttribute("tabindex", "-1");
      dest.focus?.({ preventScroll: true });
    };
    btn.addEventListener("click", () => {
      const red = typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches;
      alvoRolagem.scrollTo?.({ top: 0, behavior: red ? "auto" : "smooth" });
      focar(destino());
    });
    // o botão some no começo da tela: o foco que ficou nele não se perde
    btn.addEventListener("focusout", (e) => {
      if (!e.relatedTarget) focar(destino() || document.body);
    });
    hostParent.appendChild(btn);
    let io = null;
    if ((ehShadow || !(typeof CSS !== "undefined" && CSS.supports?.("container-type", "scroll-state"))) && typeof IntersectionObserver === "function") {
      io = new IntersectionObserver((entries) => {
        for (const en of entries) alvoEstado?.setAttribute("data-rolado", en.isIntersecting ? "0" : "1");
      }, ehShadow ? { root: scroller } : undefined);
      io.observe(sent);
    }
    return () => {
      io?.disconnect?.();
      for (const el of [st, prog, sent, btn]) if (el.parentNode) el.parentNode.removeChild(el);
    };
  }

  // Marca o termo procurado na área da raiz, sem acento nem maiúscula (o CSS Custom Highlight, sem mexer no texto). Fica de
  // fora o que não é resultado: os campos, a barra lateral e o alto da tela.
  const FORA = "script, style, input, textarea, .busca-rapida, .busca, .search-box, [data-busca-fora], nav, aside, .side, #side, .brand-head, .top-acts, #tabbar";
  const plano = (t) => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  function realcarBusca(raiz, termo, nome = "busca-rapida") {
    if (typeof CSS === "undefined" || !CSS.highlights || typeof Highlight === "undefined" || typeof Range === "undefined") return 0;
    CSS.highlights.delete(nome);
    const q = plano(String(termo || "")).replace(/\s+/g, " ").trim();
    if (!q || !raiz || !document.createTreeWalker) return 0;
    const walker = document.createTreeWalker(raiz, 4);
    const ranges = [];
    for (let n = walker.nextNode(); n; n = walker.nextNode()) {
      const raw = n.nodeValue || "";
      // o texto inteiro de uma vez primeiro: quase todos não têm o termo e param aqui
      if (raw.length < q.length || !plano(raw).includes(q)) continue;
      const pai = n.parentElement;
      if (!pai || pai.closest(FORA)) continue;
      const norm = [], idx = [];
      for (let i = 0; i < raw.length; i++) {
        const ch = plano(raw[i]);
        for (let k = 0; k < ch.length; k++) { norm.push(ch[k]); idx.push(i); }
      }
      const hay = norm.join("");
      let pos = hay.indexOf(q);
      while (pos !== -1) {
        const r = new Range();
        r.setStart(n, idx[pos]);
        r.setEnd(n, idx[pos + q.length - 1] + 1);
        ranges.push(r);
        pos = hay.indexOf(q, pos + q.length);
      }
    }
    if (ranges.length) CSS.highlights.set(nome, new Highlight(...ranges));
    return ranges.length;
  }

  window.realcarBusca = realcarBusca;
})();
