/* Teclado no computador (o dono: "apertar enter já salva algo, daí fui tentando usar tab, mas o tab foca em
   expandir/retrair, quando nunca deveria; em partes de seleção no 'onde' 'prazo' a seta para o lado não mexe e não muda
   as opções da tela de adicionar, muda da tela atrás, focando nas opções da barra lateral").

   Arquivo igual em todos os apps (tools/iguais.py). Sem exportar nada: num app com módulos, `import "./teclas.js"`; numa
   página comum, <script src="teclas.js">. Os dois põem window.tecladoComputador, que cada app chama uma vez:

     tecladoComputador({ raiz: () => document ou o shadowRoot, janelas: ".sheet, .sair-caixa", grupos: ".chip-row, .seg" })

   O que faz, só com teclado de verdade (o celular não tem Tab nem setas):
   - Com uma janela aberta, o Tab fica dentro dela (a última aberta, a de cima): vai e volta entre os campos e os botões
     dela, nunca para a tela de trás nem para a barra lateral. Se o foco está fora (na tela de trás), o Tab entra na janela.
   - Os títulos que fecham e abrem (os cartões, os campos, os grupos, Filtros e Agrupar por) ficam fora do Tab: o app põe
     tabindex="-1" neles; aqui o Tab também pula o que tiver data-sem-tab.
   - Nas escolhas em botões (Onde, Prazo, Quem faz, a cor…), as setas andam entre as opções do campo, e o Enter ou o
     Espaço escolhe. A tela de trás não se mexe. Para o lado, a opção do lado (no fim da linha, a primeira da linha de
     baixo); para cima e para baixo (o dono: "tecla para cima e para baixo deveria de fato subir e descer a linha"), a opção
     da linha de cima ou de baixo, a mais perto na mesma coluna; sem linha ali, numa janela, o campo de antes ou o seguinte. */
(function () {
  if (typeof window === "undefined" || window.tecladoComputador) return;
  const FOCAVEIS = 'a[href], button:not([disabled]), input:not([disabled]):not([type="hidden"]), select:not([disabled]), textarea:not([disabled]), [tabindex]';
  const SETAS = { ArrowLeft: -1, ArrowUp: -1, ArrowRight: 1, ArrowDown: 1, Home: -Infinity, End: Infinity };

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
    const o = Object.assign({ raiz: () => document, janelas: "", grupos: ".chip-row, .seg, [role=radiogroup], [role=group]" }, op || {});
    window.addEventListener(
      "keydown",
      (e) => {
        if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey || selecaoAberta()) return;
        const raiz = o.raiz();
        const caixa = janelaDeCima(raiz, o.janelas);
        const a = ativo();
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
