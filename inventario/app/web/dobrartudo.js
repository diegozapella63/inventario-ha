/* Abrir tudo e Fechar tudo (o dono: "Em todas as telas de configurações, algum atalho para expandir e retrair TUDO, no
   resolvia isso vale para dentro das listas, vale para o agora, o buscar"; no CorrerIA, os Quadros, as Rondas, os Gráficos
   e as janelas de editar).

   Arquivo igual em todos os apps (tools/iguais.py). Sem exportar nada: num app com módulos, `import "./dobrartudo.js"`;
   numa página comum, <script src="dobrartudo.js">. Os dois põem window.dobrarTudo, e o app chama uma vez:

     dobrarTudo.observar(raiz)     raiz: o document ou o shadowRoot do app

   O app desenha o botão vazio onde quiser (no alto da tela ou da janela, à direita), com os títulos que ele cuida:

     <button type="button" class="dobrar-tudo" data-cabecas=".panel > .mais-head" data-escopo=".page" hidden></button>

   data-cabecas: o seletor dos títulos que fecham e abrem (cada um diz se está aberto pelo aria-expanded, e o toque nele
   fecha ou abre, como sempre). data-escopo (opcional): onde procurar, um seletor a partir da raiz (sem ele, a raiz toda).
   O arquivo põe o ícone e o nome: com algum aberto, «Fechar tudo»; com todos fechados, «Abrir tudo». Com menos de dois
   títulos à vista, o botão fica escondido (data-min="1": com um já aparece, como nos grupos de uma lista). O toque toca em cada título que precisa mudar, e o app fecha, abre e guarda no
   aparelho como faria com o toque da pessoa. */
(function () {
  if (typeof window === "undefined" || window.dobrarTudo) return;
  const SVG = (d) => `<svg class="dt-ic" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
  const FECHAR = SVG('<path d="m7 20 5-5 5 5"/><path d="m7 4 5 5 5-5"/>');
  const ABRIR = SVG('<path d="m7 15 5 5 5-5"/><path d="m7 9 5-5 5 5"/>');
  const visivel = (el) => el.getClientRects().length > 0;
  const aberto = (h) => h.getAttribute("aria-expanded") !== "false";
  const raizDe = (b) => b.getRootNode();
  function cabecas(b, raiz = raizDe(b)) {
    const sel = b.getAttribute("data-escopo");
    const onde = (sel && raiz.querySelector && raiz.querySelector(sel)) || raiz;
    if (!onde || !onde.querySelectorAll) return [];
    return [...onde.querySelectorAll(b.getAttribute("data-cabecas") || "[aria-expanded]")].filter((h) => h !== b && h.hasAttribute("aria-expanded") && visivel(h));
  }
  function rotular(raiz) {
    if (!raiz || !raiz.querySelectorAll) return;
    for (const b of raiz.querySelectorAll(".dobrar-tudo")) {
      const hs = cabecas(b, raiz);
      const fechar = hs.some(aberto);
      const nome = fechar ? "Fechar tudo" : "Abrir tudo";
      const esconder = hs.length < (Number(b.getAttribute("data-min")) || 2);
      if (b.hidden !== esconder) b.hidden = esconder;
      if (b.getAttribute("data-estado") !== (fechar ? "fechar" : "abrir")) {
        b.setAttribute("data-estado", fechar ? "fechar" : "abrir");
        b.innerHTML = `${fechar ? FECHAR : ABRIR}<span class="dt-l">${nome}</span>`;
      }
      if (b.title !== nome) b.title = nome;
    }
  }
  // toca em cada título que precisa mudar; procura de novo a cada toque (um app que desenha a tela de novo troca os títulos)
  function alternar(b) {
    const raiz = raizDe(b);
    const fechar = cabecas(b, raiz).some(aberto);
    const tocados = new Set();
    for (let n = 0; n < 200; n++) {
      const h = cabecas(b, raiz).find((x) => aberto(x) === fechar && !tocados.has(x));
      if (!h) break;
      tocados.add(h);
      h.click();
    }
    rotular(raiz);
    setTimeout(() => rotular(raiz), 80);
  }
  const vistas = new WeakSet();
  function observar(raiz) {
    if (!raiz || vistas.has(raiz)) return;
    vistas.add(raiz);
    let agendado = false;
    const depois = () => {
      if (agendado) return;
      agendado = true;
      requestAnimationFrame(() => {
        agendado = false;
        rotular(raiz);
      });
    };
    new MutationObserver(depois).observe(raiz, { subtree: true, childList: true, attributes: true, attributeFilter: ["aria-expanded", "hidden"] });
    raiz.addEventListener("click", (e) => {
      const b = e.target && e.target.closest && e.target.closest(".dobrar-tudo");
      if (!b) return;
      e.preventDefault();
      alternar(b);
    });
    depois();
  }
  window.dobrarTudo = { observar, rotular, alternar };
})();
