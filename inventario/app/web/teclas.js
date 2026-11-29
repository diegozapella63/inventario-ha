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
   - Atalhos (o dono: "se eu apertar f2 ele abrir o adicionar, f4 ele clica no salvar"): o F2 toca no Adicionar do app (a
     opção adicionar: o seletor do botão, ou uma função), com nenhuma janela aberta; o F4 toca no botão verde da janela de
     cima (o Salvar, o Adicionar: a opção principal, conferida pela cor verde) e, sem janela, no botão verde do cartão onde
     está o foco. Passando o mouse, os dois botões dizem a tecla («Salvar (F4)»). */
(function () {
  if (typeof window === "undefined" || window.tecladoComputador) return;
  const FOCAVEIS = 'a[href], button:not([disabled]), input:not([disabled]):not([type="hidden"]), select:not([disabled]), textarea:not([disabled]), [tabindex]';
  const SETAS = { ArrowLeft: -1, ArrowUp: -1, ArrowRight: 1, ArrowDown: 1, Home: -Infinity, End: Infinity };
  // o botão da ação principal (o Salvar, o Adicionar): o verde de todos os apps (PADROES.md, «A cor só no que importa»)
  const PRINCIPAL = ".btn.primary, .btn.pri, .sair-salvar, [data-principal]";
  const VERDE = "rgb(30, 142, 62)";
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

  window.tecladoComputador = function (op) {
    const o = Object.assign({ raiz: () => document, janelas: "", grupos: ".chip-row, .seg, [role=radiogroup], [role=group]", adicionar: "", principal: PRINCIPAL }, op || {});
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
    window.addEventListener(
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
    window.addEventListener(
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
        const pararEm = (volta, ronda = true) => {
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
          const ga = dentro(caixa, a) ? grupo(a) : null;
          let i = ga ? L.findIndex((x) => grupo(x) === ga) : L.indexOf(a);
          if (i < 0 && !dentro(caixa, a)) i = volta ? 0 : -1;
          if (!ronda && (volta ? i <= 0 : i >= L.length - 1)) return null;
          return volta ? L[(i <= 0 ? L.length : i) - 1] : L[(i + 1) % L.length];
        };
        if (e.key === "Tab") {
          if (!caixa) return;
          const prox = pararEm(e.shiftKey);
          if (!prox) return;
          e.preventDefault();
          prox.focus();
          return;
        }
        if (!(e.key in SETAS) || !a || !a.closest) return;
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
  };
})();
