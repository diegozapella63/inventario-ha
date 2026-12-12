/* Abrir tudo e Fechar tudo (o dono: "Em todas as telas de configurações, algum atalho para expandir e retrair TUDO, no
   resolvia isso vale para dentro das listas, vale para o agora, o buscar"; no CorrerIA, os Quadros, as Rondas, os Gráficos
   e as janelas de editar).

   Arquivo igual em todos os apps (tools/iguais.py). Sem exportar nada: num app com módulos, `import "./dobrartudo.js"`;
   numa página comum, <script src="dobrartudo.js">. Os dois põem window.dobrarTudo, e o app chama uma vez:

     dobrarTudo.observar(raiz)     raiz: o document ou o shadowRoot do app

   O app desenha o botão vazio onde quiser (no alto da tela ou da janela, à direita), com os títulos que ele cuida:

     <button type="button" class="dobrar-tudo" data-cabecas=".panel > .mais-head" data-escopo=".page" hidden></button>

   data-cabecas: o seletor dos títulos que fecham e abrem (cada um diz se está aberto pelo aria-expanded, e o toque nele
   fecha ou abre, como sempre). data-escopo (opcional): onde procurar, um seletor a partir da raiz (sem ele, a raiz toda);
   começando por «^», o mais perto em volta do botão (data-escopo="^.sheet": a janela do botão).

   data-todas (as Configurações; o dono: "vale para todas as abas e não só a aba selecionada"): antes de tocar, o arquivo
   avisa o app na raiz com o evento «dobrartudo-todas» (detail.liga true), e o app desenha por um instante os cartões de
   todas as abas; depois (detail.liga false), só a aba de antes. Um app que desenha depois (Lit) põe em detail.espera a
   promessa de quando terminou. Tudo antes de o navegador pintar a tela: ninguém vê as outras abas.

   As janelas (o dono: "faltou o abrir tudo e fechar tudo dentro das telas de cadastro"; o modelo é o do CorrerIA): com
   observar(raiz, {janelas: [{janela: ".sheet", cabeca: ".sheet-head", cabecas: ".field > .flabel"}]}), o arquivo põe sozinho
   o botão no cabeçalho de cada janela aberta, à direita do título, logo antes do X (.dobrar-tudo.dt-cab), que só aparece
   com dois campos que fecham ou mais (o dono, com as duas linhas no alto de uma janela, a do cabeçalho e a fina do botão:
   "gostei da ideia 1, pode seguir"). cabeca: o cabeçalho dentro da janela; topo: o cabeçalho ao lado dela, no mesmo pai
   (observar(document, {janelas: [{janela: ".dlg-b", topo: ".dlg-h", cabecas: …}]})). Sem cabeçalho, a linha fina no começo
   da janela (.dobrar-linha.dt-janela). Uma janela que já tem o botão dela (no cabeçalho, ou a .dobrar-linha > .dobrar-tudo)
   ou o atributo data-sem-dobrar fica como está.
   O arquivo põe o ícone e o nome: com algum aberto, «Fechar tudo»; com todos fechados, «Abrir tudo». Com menos de dois
   títulos à vista, o botão fica escondido (data-min="1": com um já aparece, como nos grupos de uma lista; com o data-todas
   também, porque ele vale para as outras abas: o dono, na aba MCP do CorrerIA, com um cartão só: "A opção de abrir tudo some"). O toque toca em cada título que precisa mudar, e o app fecha, abre e guarda no
   aparelho como faria com o toque da pessoa. O Tab não para nele (o dono: "o tab nunca deve focar nestes caras, em todos
   os apps"): o arquivo põe tabindex="-1" em todo botão; o mouse e o dedo continuam iguais. */
(function () {
  if (typeof window === "undefined" || window.dobrarTudo) return;
  const SVG = (d) => `<svg class="dt-ic" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
  const FECHAR = SVG('<path d="m7 20 5-5 5 5"/><path d="m7 4 5 5 5-5"/>');
  const ABRIR = SVG('<path d="m7 15 5 5 5-5"/><path d="m7 9 5-5 5 5"/>');
  const visivel = (el) => el.getClientRects().length > 0;
  const aberto = (h) => h.getAttribute("aria-expanded") !== "false";
  const raizDe = (b) => b.getRootNode();
  // «^»: a janela do botão, em volta dele ou, com o botão no cabeçalho ao lado dela, no primeiro pai que a tem
  function janelaDe(b, sel) {
    for (let e = b.parentElement; e; e = e.parentElement) {
      if (e.matches(sel)) return e;
      const m = e.querySelector(":scope > " + sel);
      if (m) return m;
    }
    return null;
  }
  function cabecas(b, raiz = raizDe(b), perto = null) {
    const sel = b.getAttribute("data-escopo");
    const onde = sel && sel[0] === "^" ? perto || janelaDe(b, sel.slice(1)) : (sel && raiz.querySelector && raiz.querySelector(sel)) || raiz;
    if (!onde || !onde.querySelectorAll) return [];
    return [...onde.querySelectorAll(b.getAttribute("data-cabecas") || "[aria-expanded]")].filter((h) => h !== b && h.hasAttribute("aria-expanded") && visivel(h));
  }
  // o cabeçalho da janela: dentro dela (cabeca) ou ao lado, no mesmo pai (topo)
  function topoDe(j, r) {
    if (r.cabeca) return j.querySelector(r.cabeca);
    if (!r.topo || !j.parentElement) return null;
    return [...j.parentElement.children].find((e) => e !== j && e.matches(r.topo)) || null;
  }
  function botao(r) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "dobrar-tudo";
    b.tabIndex = -1;
    b.hidden = true;
    b.setAttribute("data-cabecas", r.cabecas);
    b.setAttribute("data-escopo", "^" + r.janela);
    return b;
  }
  // as janelas: o botão no cabeçalho, antes do X (o último botão dele); posto de novo quando o app desenha a janela outra vez
  function janelas(raiz) {
    for (const r of (regras.get(raiz) || [])) {
      for (const j of raiz.querySelectorAll(r.janela)) {
        if (j.hasAttribute("data-sem-dobrar")) continue;
        const tem = j.querySelector(".dobrar-linha > .dobrar-tudo");
        if (tem && !tem.parentElement.classList.contains("dt-janela")) continue;
        const cab = topoDe(j, r);
        if (cab) {
          if (tem) tem.parentElement.remove(); // a linha de antes
          for (const v of j.querySelectorAll(".dobrar-tudo.dt-cab")) if (v.parentElement !== cab) v.remove(); // fora do lugar
          if (cab.querySelector(":scope > .dobrar-tudo")) continue; // o daqui, ou o que o app pôs
          const b = botao(r);
          b.classList.add("dt-cab");
          const x = cab.children[cab.children.length - 1];
          if (x && x.tagName === "BUTTON") cab.insertBefore(b, x);
          else cab.appendChild(b);
          continue;
        }
        if (tem) {
          if (tem.parentElement.parentElement === j) continue;
          tem.parentElement.remove();
        }
        const linha = document.createElement("div");
        linha.className = "dobrar-linha dt-janela";
        linha.appendChild(botao(r));
        j.prepend(linha);
      }
    }
  }
  const regras = new WeakMap();
  function rotular(raiz) {
    if (!raiz || !raiz.querySelectorAll) return;
    janelas(raiz);
    for (const b of raiz.querySelectorAll(".dobrar-tudo")) {
      const hs = cabecas(b, raiz);
      const fechar = hs.some(aberto);
      const nome = fechar ? "Fechar tudo" : "Abrir tudo";
      // data-todas (as Configurações): o botão vale para todas as abas, então aparece já com um título na aba de agora
      const esconder = hs.length < (Number(b.getAttribute("data-min")) || (b.hasAttribute("data-todas") ? 1 : 2));
      if (b.hidden !== esconder) b.hidden = esconder;
      if (b.getAttribute("tabindex") !== "-1") b.setAttribute("tabindex", "-1");
      if (b.getAttribute("data-estado") !== (fechar ? "fechar" : "abrir")) {
        b.setAttribute("data-estado", fechar ? "fechar" : "abrir");
        b.innerHTML = `${fechar ? FECHAR : ABRIR}<span class="dt-l">${nome}</span>`;
      }
      if (b.title !== nome) b.title = nome;
      // no cabeçalho, numa tela estreita, só o ícone: o nome vai para o leitor de tela
      if (b.classList.contains("dt-cab") && b.getAttribute("aria-label") !== nome) b.setAttribute("aria-label", nome);
    }
  }
  // toca em cada título que precisa mudar; procura de novo a cada toque (um app que desenha a tela de novo troca os títulos).
  // quer: «abrir» ou «fechar» (o Ctrl+> e o Ctrl+< do teclas.js); sem ele, o que o botão diz
  async function alternar(b, quer) {
    const raiz = raizDe(b);
    // «^»: a janela do botão; um app que desenha a janela de novo a cada toque tira o botão dela, e a janela é achada de novo
    // pela posição entre as iguais
    const sel = b.getAttribute("data-escopo") || "";
    const em = sel[0] === "^" ? sel.slice(1) : "";
    const pos = em ? [...raiz.querySelectorAll(em)].indexOf(janelaDe(b, em)) : -1;
    const perto = () => (!em ? null : b.isConnected ? janelaDe(b, em) : raiz.querySelectorAll(em)[pos] || null);
    const fechar = quer === "fechar" || quer === "abrir" ? quer === "fechar" : cabecas(b, raiz).some(aberto);
    const todas = b.hasAttribute("data-todas");
    if (todas) await avisar(raiz, true);
    const tocados = new Set();
    for (let n = 0; n < 400; n++) {
      const onde = perto();
      if (em && !onde) break;
      const h = cabecas(b, raiz, onde).find((x) => aberto(x) === fechar && !tocados.has(x));
      if (!h) break;
      tocados.add(h);
      h.click();
    }
    if (todas) await avisar(raiz, false);
    rotular(raiz);
    setTimeout(() => rotular(raiz), 80);
  }
  // data-todas: o app desenha as outras abas (liga) e volta (desliga); detail.espera, a promessa de quando terminou
  async function avisar(raiz, liga) {
    const ev = new CustomEvent("dobrartudo-todas", { detail: { liga, espera: null } });
    raiz.dispatchEvent(ev);
    if (ev.detail.espera) await ev.detail.espera;
  }
  const vistas = new WeakSet();
  function observar(raiz, opcoes = {}) {
    if (!raiz) return;
    if (opcoes.janelas) regras.set(raiz, [...(regras.get(raiz) || []), ...opcoes.janelas]);
    if (vistas.has(raiz)) return rotular(raiz);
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
    // hidden="until-found": ao usar Ctrl+F dentro de seção fechada, abre automaticamente sincronizando o estado
    raiz.addEventListener("beforematch", (e) => {
      const h = e.target && e.target.closest && e.target.closest(".fechada")?.querySelector('[aria-expanded="false"]');
      if (h) h.click();
    });
    depois();
  }
  window.dobrarTudo = { observar, rotular, alternar };
})();
