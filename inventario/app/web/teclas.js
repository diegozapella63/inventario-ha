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
   - O ‹ Voltar do alto de uma janela (o Esc faz o mesmo) e o Ver mais de uma lista («Ver mais (13)», «Mais 53») também
     ficam fora do Tab (o dono: "tab nunca deve focar nesse botão de voltar"; "foco no tab nunca deve ir para esses ver mais
     aqui, em todos os apps"): aqui eles ganham tabindex="-1" a cada Tab; o mouse e o dedo continuam iguais.
   - Nas escolhas em botões (Onde, Prazo, Quem faz, a cor…), o Tab para uma vez só no campo (na escolhida, ou na
     primeira) e vai para o que vem depois dele (o dono: "o tab aqui deve ir para o proximo item (no caso o adicionar) e não
     para cada cor"; "o tab nesses campos deve ir para a proxima parte e não ir para a direita… isso vale para TODOS os
     APPS"), também nas escolhas que são rádios (a cor, a Duração estimada) e fora de uma janela (lá, as outras opções do
     campo ganham tabindex="-1"); as setas andam entre as opções do campo, e o Enter ou o
     Espaço escolhe (num rádio, a seta já escolhe, como no navegador). A tela de trás não se mexe. Para o lado, a opção do lado (no fim da linha, a primeira da linha de
     baixo); para cima e para baixo (o dono: "tecla para cima e para baixo deveria de fato subir e descer a linha"), a opção
     da linha de cima ou de baixo, a mais perto na mesma coluna; sem linha ali, numa janela, o campo de antes ou o seguinte.
   - Busca com lista de resultados (o dono: "quando eu escrevo tipo balança e aperto para seta para baixo, deveria navegar
     entre os itens, o tab não pode navegar dentro deles e sim somente ir para a próxima"): a lista que o app marca com
     data-resultados, logo depois de um campo de busca (input type=search ou data-busca). No campo, a seta para baixo vai
     ao primeiro resultado; nos resultados, as setas sobem e descem (para cima no primeiro, volta ao campo), o Home e o
     End vão ao primeiro e ao último, e o Enter escolhe. O Tab pula os resultados: do campo ou de um resultado, vai para o
     que vem depois da lista (com o Shift, de um resultado volta ao campo). Com os resultados em vários cartões (um por
     grupo), o app marca cada um, e a seta passa de um para o outro. Numa linha com mais de um botão, as setas para os lados
     vão aos outros (o círculo de resolver, o lápis); o que abre a linha é o primeiro, ou o que tiver data-abre.
   - Atalhos (o dono: "se eu apertar f2 ele abrir o adicionar, f4 ele clica no salvar"): o F2 toca no Adicionar do app (a
     opção adicionar: o seletor do botão, ou uma função), com nenhuma janela aberta; o F4 toca no botão verde da janela de
     cima (o Salvar, o Adicionar: a opção principal, conferida pela cor verde) e, sem janela, no botão verde do cartão onde
     está o foco. Passando o mouse, os dois botões dizem a tecla («Salvar (F4)»). O F1 (o dono: "F1 focar no campo
     'PROCURAR' quando ele existir na tela ou aba que estou focado") põe o foco no campo de busca da janela de cima ou, sem
     janela, no da tela (o da barra lateral só quando a tela não tem), com o texto já escolhido; sem busca, nada. O F3 (o
     dono: "em todos os apps o F3 deve abrir a conversa") toca no Conversar do alto (a opção conversar: o seletor, ou uma
     função), sem janela aberta. O Ctrl+> abre tudo e o Ctrl+< fecha tudo; o F6 faz o que o botão diz (o dono: "o CTRL > e
     o CTRL < deve rapidamente acionar os botões de abrir tudo e fechar tudo, o F6 também"): o .dobrar-tudo da janela de
     cima ou, sem janela, o do cartão onde está o foco, senão o primeiro da tela.
   - No computador, o clique numa aba (a barra lateral, as abas das Configurações, a barra de baixo: a opção abas) põe o
     foco no Procurar da tela nova, quando ela tem um (o dono: "no computador, ao clicar nas abas com o campo procurar, já
     deve sempre estar focado no campo PROCURAR"). Nunca no celular (o teclado abriria) nem com uma janela aberta.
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
  // o Conversar do alto (o balão), em todos os apps
  const CONVERSAR = 'button[aria-label^="Conversar"], [data-conversar]';
  // as abas: as linhas da barra lateral (data-caminho), as abas das Configurações e das telas, a barra de baixo
  const ABAS = "[data-caminho], [role=tab], .tabs > button, .tabbar > button, #nav button";
  // a barra lateral: a busca dela não é a da tela
  const LATERAL = "nav, aside, .side, #side, #lado";
  // fora do Tab: o Ver mais de uma lista (o texto do botão) e, numa janela, o ‹ Voltar do alto dela
  const VER_MAIS = /^\s*(?:(?:ver|mostrar) (?:mais|menos)\b|mais \d+\s*$)/i;
  const VOLTAR = '[aria-label="Voltar"], [data-voltar]';
  // a opção escolhida de um campo de escolhas
  const escolhido = (x) => x.checked === true || x.classList.contains("on") || x.getAttribute("aria-checked") === "true" || x.getAttribute("aria-pressed") === "true" || x.getAttribute("aria-selected") === "true";
  // o campo de um rádio sem um campo de escolhas em volta: o menor que tem todos os rádios de mesmo nome
  function radioCasa(el) {
    if (!el.name) return null;
    const r = el.getRootNode();
    const irmaos = [...r.querySelectorAll('input[type="radio"]')].filter((x) => x.name === el.name && x.form === el.form);
    let g = el.parentElement;
    while (g && !irmaos.every((x) => g.contains(x))) g = g.parentElement;
    return g;
  }
  const computador = () => typeof matchMedia === "function" && matchMedia("(hover: hover) and (pointer: fine)").matches;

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
    const o = Object.assign({ raiz: () => document, janelas: "", grupos: ".chip-row, .seg, [role=radiogroup], [role=group]", adicionar: "", principal: PRINCIPAL, resultados: "[data-resultados]", conversar: CONVERSAR, abas: ABAS }, op || {});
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
    // a busca e a lista de resultados dela, na mesma janela (ou na tela): a busca de uma lista é a última antes dela
    const ehBusca = (el) => !!el && !!el.matches && el.matches('input[type="search"], input[data-busca], [data-busca] input');
    const casaDe = (el) => (o.janelas && el.closest && el.closest(o.janelas)) || o.raiz();
    // (a da barra lateral só serve às listas da barra)
    const buscaDe = (lista) => {
      const casa = casaDe(lista);
      const lado = lista.closest(LATERAL);
      const cs = casa ? [...casa.querySelectorAll('input[type="search"], input[data-busca], [data-busca] input')].filter((c) => visivel(c) && c.closest(LATERAL) === lado && c.compareDocumentPosition(lista) & Node.DOCUMENT_POSITION_FOLLOWING) : [];
      return cs.length ? cs[cs.length - 1] : null;
    };
    // as linhas da lista (li, [role=option], tr ou o que o app marca com data-resultado); o resto dela (o Selecionar, o
    // Agrupar por, os títulos dos grupos) fica como está
    const LINHA = "li, [role=listitem], [role=option], tr, [data-resultado]";
    const nasLinhas = (lista) => [...lista.querySelectorAll(FOCAVEIS)].filter((el) => !!el.closest(LINHA) && dentro(lista, el.closest(LINHA)) && !el.matches("input, select, textarea"));
    // os botões e links das linhas que as setas alcançam; o que já era tabindex=-1 (um título que fecha) fica de fora
    const alcanca = (lista) => nasLinhas(lista).filter((el) => !el.disabled && visivel(el) && (el.tabIndex >= 0 || el.hasAttribute("data-res")));
    // um resultado por linha (o data-abre, ou o primeiro botão ou link dela), na ordem da tela
    const itensDe = (lista) => {
      const linhas = new Map();
      for (const el of alcanca(lista)) {
        const linha = el.closest(LINHA);
        if (!linhas.has(linha) || (el.hasAttribute("data-abre") && !linhas.get(linha).hasAttribute("data-abre"))) linhas.set(linha, el);
      }
      return [...linhas.values()];
    };
    // os resultados de um campo: os das listas marcadas que têm nele a busca mais perto (um cartão por grupo), senão os da
    // primeira lista depois dele
    const resultadosDe = (campo) => {
      const casa = casaDe(campo);
      const listas = casa ? [...casa.querySelectorAll(o.resultados)].filter((l) => campo.compareDocumentPosition(l) & Node.DOCUMENT_POSITION_FOLLOWING) : [];
      const L = [...new Set(listas.filter((l) => buscaDe(l) === campo).flatMap(itensDe))];
      if (L.length) return L;
      const outra = listas.find((l) => itensDe(l).length);
      return outra ? itensDe(outra) : [];
    };
    // fora do Tab: os resultados ganham tabindex=-1 (as setas ainda os alcançam; o data-res guarda o de antes); também o
    // Ver mais e o ‹ Voltar de uma janela. Sem a busca à vista (uma lista de um item só), a lista é uma lista comum
    const tirarDoTab = () => {
      const raiz = o.raiz();
      if (!raiz) return;
      for (const l of raiz.querySelectorAll(o.resultados)) {
        const busca = buscaDe(l);
        for (const el of nasLinhas(l)) {
          if (busca && el.tabIndex >= 0) {
            el.setAttribute("data-res", el.getAttribute("tabindex") || "");
            el.tabIndex = -1;
          } else if (!busca && el.hasAttribute("data-res")) {
            const antes = el.getAttribute("data-res");
            if (antes) el.setAttribute("tabindex", antes);
            else el.removeAttribute("tabindex");
            el.removeAttribute("data-res");
          }
        }
      }
      for (const el of raiz.querySelectorAll("button, a[href], [role=button]")) {
        if (el.tabIndex < 0) continue;
        if (VER_MAIS.test(el.textContent || "") || (o.janelas && el.matches(VOLTAR) && el.closest(o.janelas))) el.tabIndex = -1;
      }
    };
    // o campo de escolhas de um botão ou de um rádio
    const grupo = (el) => {
      if (el.matches('input[type="radio"]')) return el.closest(o.grupos) || radioCasa(el);
      return el.matches("button, [role=radio]") ? el.closest(o.grupos) : null;
    };
    // as opções do campo: os rádios de mesmo nome, ou os botões do campo
    const membros = (g, a) => (a && a.matches && a.matches('input[type="radio"]')
      ? [...g.querySelectorAll('input[type="radio"]')].filter((x) => !x.disabled && x.name === a.name && visivel(x))
      : [...g.querySelectorAll("button:not([disabled]), [role=radio], [role=tab]")].filter((x) => visivel(x) && x.closest(o.grupos) === g));
    // fora de uma janela, o Tab é o do navegador: em cada campo de escolhas fica uma parada só (a do foco, a escolhida ou a
    // primeira) e as outras ganham tabindex=-1 (data-rod guarda o de antes); os rádios o navegador já agrupa
    const rodizio = (a) => {
      const raiz = o.raiz();
      if (!raiz) return;
      for (const g of raiz.querySelectorAll(o.grupos)) {
        const bts = [...g.querySelectorAll("button, [role=radio]")].filter((x) => x.closest(o.grupos) === g && !x.disabled && (x.tabIndex >= 0 || x.hasAttribute("data-rod")));
        if (bts.length < 2) continue;
        const fica = bts.includes(a) ? a : bts.find(escolhido) || bts[0];
        for (const x of bts) {
          if (x === fica) {
            if (!x.hasAttribute("data-rod")) continue;
            const antes = x.getAttribute("data-rod");
            if (antes) x.setAttribute("tabindex", antes);
            else x.removeAttribute("tabindex");
            x.removeAttribute("data-rod");
          } else if (!x.hasAttribute("data-rod")) {
            x.setAttribute("data-rod", x.getAttribute("tabindex") || "");
            x.tabIndex = -1;
          }
        }
      }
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
    // o F1 (o dono: "F1 focar no campo 'PROCURAR' quando ele existir na tela ou aba que estou focado"): o campo de busca da
    // janela de cima ou, sem janela, o da tela à vista (antes o da tela que o da barra lateral)
    const BUSCAS = 'input[type="search"], input[data-busca], [data-busca] input';
    const buscasEm = (onde) => (onde ? [...onde.querySelectorAll(BUSCAS)].filter((c) => !c.disabled && !c.closest("[inert]") && visivel(c)) : []);
    const campoBusca = () => {
      const raiz = o.raiz();
      const cs = buscasEm(janelaDeCima(raiz, o.janelas) || raiz);
      return cs.find((c) => !c.closest(LATERAL)) || cs[0] || null;
    };
    // a busca da tela (a da barra lateral não conta), sem janela aberta: a do clique numa aba
    const buscaDaTela = () => {
      const raiz = o.raiz();
      if (!raiz || janelaDeCima(raiz, o.janelas)) return null;
      return buscasEm(raiz).find((c) => !c.closest(LATERAL)) || null;
    };
    // o F3: o Conversar à vista (o da barra escondida também serve)
    const botaoConversar = () => {
      if (!o.conversar || typeof o.conversar !== "string") return null;
      const raiz = o.raiz();
      const todos = raiz ? [...raiz.querySelectorAll(o.conversar)].filter((b) => !b.disabled && !b.closest("[inert]")) : [];
      return todos.find(visivel) || null;
    };
    // o Ctrl+>, o Ctrl+< e o F6: o Abrir tudo e Fechar tudo da janela de cima ou, sem janela, o do cartão do foco ou o
    // primeiro da tela (o da barra lateral por último)
    const botaoDobrar = () => {
      const raiz = o.raiz();
      const caixa = janelaDeCima(raiz, o.janelas);
      const onde = caixa || raiz;
      const bs = onde ? [...onde.querySelectorAll(".dobrar-tudo")].filter((b) => !b.hidden && !b.disabled && !b.closest("[inert]") && visivel(b)) : [];
      if (!bs.length) return null;
      const a = ativo();
      const cartao = !caixa && a && a.closest && a !== document.body ? a.closest(CARTAO) : null;
      return (cartao && bs.find((b) => dentro(cartao, b))) || bs.find((b) => !b.closest(LATERAL)) || bs[0];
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
        const campo = e.composedPath().find((x) => x instanceof Element && x.matches("input") && ehBusca(x));
        if (campo) return campo === campoBusca() && dica(campo, "F1");
        const b = e.composedPath().find((x) => x instanceof Element && x.matches("button, a[href], [role=button]"));
        if (!b) return;
        if (b === botaoAdicionar()) dica(b, "F2");
        else if (b === botaoPrincipal()) dica(b, "F4");
        else if (b === botaoConversar()) dica(b, "F3");
        else if (b.matches(".dobrar-tudo") && b === botaoDobrar()) dica(b, b.getAttribute("data-estado") === "fechar" ? "F6 ou Ctrl+<" : "F6 ou Ctrl+>");
      },
      true,
    );
    // o clique numa aba, no computador: o foco no Procurar da tela nova (procura por meio segundo: a tela pode chegar depois)
    let vezAba = 0;
    on(
      window,
      "click",
      (e) => {
        if (!e.detail || !o.abas || !computador()) return;
        const aba = e.composedPath().find((x) => x instanceof Element && x.matches(o.abas));
        if (!aba || aba.matches(".fab, .tab-add, [data-sem-procurar], input, textarea, select")) return;
        if (typeof o.adicionar === "string" && o.adicionar && aba.matches(o.adicionar)) return;
        if (o.janelas && aba.closest(o.janelas)) return;
        const n = ++vezAba;
        let vezes = 0;
        const tentar = () => {
          if (n !== vezAba) return;
          const raiz = o.raiz();
          const a = ativo();
          // a pessoa já está em outro lugar (escrevendo, outro botão): fica
          if (a && a !== document.body && a !== aba && a !== (raiz && raiz.host) && a.isConnected && !aba.contains(a) && !(a.closest && a.closest(o.abas))) return;
          const c = buscaDaTela();
          if (c) {
            if (ativo() !== c) c.focus({ preventScroll: true });
            return;
          }
          if (++vezes < 10) setTimeout(tentar, 60);
        };
        setTimeout(tentar, 0);
      },
      true,
    );
    on(
      window,
      "keydown",
      (e) => {
        if (e.defaultPrevented || e.altKey || selecaoAberta()) return;
        // o Ctrl+> e o Ctrl+< (o ponto e a vírgula, com ou sem o Shift)
        if (e.ctrlKey || e.metaKey) {
          const quer = e.key === ">" || e.code === "Period" ? "abrir" : e.key === "<" || e.code === "Comma" ? "fechar" : "";
          if (!quer || e.repeat) return;
          const b = botaoDobrar();
          if (!b || !window.dobrarTudo) return;
          e.preventDefault();
          e.stopPropagation();
          window.dobrarTudo.alternar(b, quer);
          return;
        }
        const raiz = o.raiz();
        const caixa = janelaDeCima(raiz, o.janelas);
        const a = ativo();
        if (e.key === "F6") {
          const b = e.shiftKey || e.repeat ? null : botaoDobrar();
          if (!b) return;
          e.preventDefault();
          e.stopPropagation();
          b.click();
          return;
        }
        if (e.key === "F3") {
          if (e.shiftKey || e.repeat || caixa || !o.conversar) return;
          const b = typeof o.conversar === "function" ? null : botaoConversar();
          if (typeof o.conversar !== "function" && !b) return;
          e.preventDefault();
          e.stopPropagation();
          if (b) b.click();
          else o.conversar();
          return;
        }
        if (e.key === "F1") {
          const c = e.shiftKey || e.repeat ? null : campoBusca();
          if (!c) return;
          e.preventDefault();
          e.stopPropagation();
          marcarFoco("teclado");
          c.focus();
          c.select?.();
          return;
        }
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
            L.push(bts.find(escolhido) || bts[0] || el);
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
          if (!caixa) { rodizio(a); return; }
          const prox = pararEm(e.shiftKey);
          if (!prox) return;
          e.preventDefault();
          prox.focus();
          return;
        }
        if (!(e.key in SETAS) || !a || !a.closest) return;
        // a busca e os resultados: para baixo no campo, o primeiro; nos resultados, para cima e para baixo
        if (e.key === "ArrowDown" && ehBusca(a)) {
          const L = resultadosDe(a);
          if (!L.length) return;
          tirarDoTab();
          e.preventDefault();
          e.stopPropagation();
          marcarFoco("teclado"); // do campo de busca à lista: agora é o teclado que anda
          L[0].focus();
          return;
        }
        if (naLista && (e.key === "ArrowUp" || e.key === "ArrowDown" || e.key === "Home" || e.key === "End")) {
          const linha = a.closest(LINHA);
          const daLinha = (x) => x.closest(LINHA) === linha;
          const campo = buscaDe(naLista);
          const todos = campo ? resultadosDe(campo) : [];
          const L = todos.some(daLinha) ? todos : itensDe(naLista);
          const i = L.findIndex(daLinha);
          if (i < 0) return;
          e.preventDefault();
          e.stopPropagation();
          if (e.key === "Home") L[0].focus();
          else if (e.key === "End") L[L.length - 1].focus();
          else if (e.key === "ArrowDown") L[Math.min(L.length - 1, i + 1)].focus();
          else if (i > 0) L[i - 1].focus();
          else if (campo) campo.focus();
          return;
        }
        if (a.matches('input:not([type="checkbox"]):not([type="radio"]), textarea, select, [contenteditable]')) return;
        const g = grupo(a) || a.closest(o.grupos);
        // para os lados, os outros botões da mesma linha (o Tab passa por fora da lista)
        if (naLista && !g) {
          const B = alcanca(naLista).filter((x) => x.closest(LINHA) === a.closest(LINHA));
          const vai = B.includes(a) && B[B.indexOf(a) + SETAS[e.key]];
          if (!vai) return;
          e.preventDefault();
          e.stopPropagation();
          vai.focus();
          return;
        }
        if (!g || (caixa && !dentro(caixa, g))) return;
        const L = membros(g, a);
        const i = L.indexOf(a);
        if (i < 0 || L.length < 2) return;
        // num rádio, a seta já escolhe (como no navegador)
        const ir = (x) => { x.focus(); if (x.matches('input[type="radio"]') && !x.checked) x.click(); };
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
            ir(linha[0][0]);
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
        ir(L[j]);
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

    // O termo procurado fica marcado na lista (sem mexer no texto). Espera 150 ms sem tecla. Enquanto há um termo, a tela que
    // se desenha de novo (um dado que chega, a leitura de cada minuto) é marcada outra vez no mesmo quadro; o campo que
    // esvazia (o X, o Limpar) ou some (a janela que fecha) tira a marca. Nos apps em Lit (realce: false), quem marca é o
    // app, depois de desenhar a lista.
    let realceT = 0;
    let realceQuadro = 0;
    let realceCampo = null;
    let realceQ = "";
    const realceObs = o.realce !== false && typeof MutationObserver === "function" && typeof requestAnimationFrame === "function"
      ? new MutationObserver(() => { if (!realceT && !realceQuadro) realceQuadro = requestAnimationFrame(() => refazerRealce()); })
      : null;
    const refazerRealce = (soSeMudou) => {
      realceT = realceQuadro = 0;
      const raiz = o.raiz();
      // a tela desenhada de novo traz outro campo no lugar do que a pessoa usou: o do mesmo id ou, sem ele, o da tela
      if (realceCampo && !realceCampo.isConnected) realceCampo = (realceCampo.id && raiz && [...raiz.querySelectorAll(BUSCAS)].find((c) => c.id === realceCampo.id)) || campoBusca();
      const q = realceCampo && visivel(realceCampo) ? realceCampo.value || "" : "";
      if (soSeMudou && q === realceQ) return;
      realceQ = q;
      realcarBusca(raiz, q);
      if (!realceObs) return;
      realceObs.disconnect();
      if (q.trim() && raiz) realceObs.observe(raiz, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ["hidden"] });
    };
    const atualizarBusca = (e) => {
      if (o.realce === false || !ehBusca(e.target)) return;
      realceCampo = e.target;
      clearTimeout(realceT);
      realceT = setTimeout(() => refazerRealce(true), 150);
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

    const stopRolagem = vigiarRolagem(o.raiz());
    return () => {
      if (raizFoco === o.raiz) raizFoco = null;
      for (const off of offs) off();
      offs.length = 0;
      clearTimeout(realceT);
      realceObs?.disconnect();
      stopRolagem?.();
    };
  };

  // O «Ir para o começo» e a barra fina do quanto a tela já rolou (PADROES.md, «Ir para o começo»): nos apps em Lit, dentro
  // do <main> do Shadow DOM; nas páginas comuns, no <body>. O botão aparece depois de rolar, tem 44 px e some com uma
  // janela aberta; o toque leva ao começo e põe o foco no título da tela.
  // Na Conversa com a IA (o dono: "não faz sentido a seta de subir em conversas com a IA… o certo é ao contrário, sempre
  // vale para baixo se eu subi"): com a lista das mensagens à vista na mesma rolagem (o app marca com
  // data-rolagem="fim"), o botão é o «Ir para o fim»: a seta para baixo, aparece quando a pessoa sobe (mais de LONGE px
  // do fim) e leva à última mensagem; fica no meio da lista, logo acima da caixa de escrever (data-rolagem-pe).
  // Nos apps em Lit, o <main> chega depois (o ResolvIA não desenha nada antes de ligar ao Home Assistant) ou é trocado (o
  // «Abrindo…» da CronologIA e do MemorIA vira outro <main>): o botão e a barra vão sempre para o <main> de agora (o
  // dono: "alguns lugares não mostram o botão de voltar quando baixa do scroll… parece que nada do resolvia tem").
  function vigiarRolagem(raiz) {
    if (!(raiz && raiz.host)) return iniciarRolagemUI(raiz);
    let main = null;
    let parar = null;
    const ver = () => {
      const m = raiz.querySelector?.("main") || null;
      if (m === main) return;
      parar?.();
      parar = null;
      main = m;
      if (m) parar = iniciarRolagemUI(raiz);
    };
    const mo = typeof MutationObserver === "function" ? new MutationObserver(ver) : null;
    mo?.observe(raiz, { childList: true, subtree: true });
    ver();
    return () => {
      mo?.disconnect?.();
      parar?.();
    };
  }
  const SETA_CIMA = "M12 19V5M5 12l7-7 7 7";
  const SETA_BAIXO = "M12 5v14M19 12l-7 7-7-7";
  const LONGE = 160;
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
    const botao = (fundo, texto) => `.mwg-topo{position:fixed;right:16px;bottom:var(--mwg-baixo,calc(16px + env(safe-area-inset-bottom,0px)));z-index:25;width:44px;height:44px;border-radius:50%;border:1px solid color-mix(in srgb,currentColor 16%,${fundo});background:${fundo};color:${texto};box-shadow:0 4px 16px rgba(0,0,0,.16);display:grid;place-items:center;cursor:pointer;visibility:hidden;opacity:0;pointer-events:none;translate:0 12px;transition:visibility .22s,opacity .22s ease,translate .22s ease}`;
    const comum = [
      ".mwg-topo svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}",
      "@media (min-width:900px){.mwg-topo{bottom:var(--mwg-baixo,24px);right:24px}}",
      "@media (prefers-reduced-motion:reduce){.mwg-topo{transition:none}}",
    ];
    // na Conversa: o lugar (no meio da lista, acima da caixa de escrever) e só longe do fim
    const fim = (e) => [
      `${e}[data-rolagem-modo='fim'] .mwg-topo{left:calc(var(--mwg-fim-x,50%) - 22px);right:auto;bottom:var(--mwg-fim-y,24px)}`,
      `${e}[data-rolagem-modo='fim']:not([data-longe='1']) .mwg-topo{visibility:hidden;opacity:0;pointer-events:none;translate:0 12px}`,
      `${e}[data-rolagem-modo='fim'][data-longe='1'] .mwg-topo{visibility:visible;opacity:1;pointer-events:auto;translate:0 0}`,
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
          ...fim("main"),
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
          ...fim("html"),
          "body:has(dialog[open],.veu,.folha.on,.chat.on,.janela:not([hidden]),.jn-fundo:not([hidden]),.sair-fundo:not([hidden])) .mwg-topo{visibility:hidden!important;opacity:0!important;pointer-events:none!important}",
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
    path.setAttribute("d", SETA_CIMA);
    svg.appendChild(path);
    btn.appendChild(svg);
    const alvoRolagem = ehShadow ? scroller : window;
    const alvoEstado = ehShadow ? scroller : document.documentElement;
    const base = ehShadow ? scroller : document;
    // a Conversa à vista (a lista das mensagens), ou null
    let conversa = null;
    // para onde vai o foco: o título da tela (na Conversa, a lista); sem ele, o <main>
    const destino = () => conversa || base.querySelector?.('h1, [role="heading"][aria-level="1"]') || (ehShadow ? scroller : document.querySelector?.('main, [role="main"], #view')) || null;
    const focar = (dest) => {
      if (!dest) return;
      if (!dest.hasAttribute?.("tabindex")) dest.setAttribute("tabindex", "-1");
      dest.focus?.({ preventScroll: true });
    };
    // quanto falta para o fim da rolagem; a lista da Conversa que rola dentro dela (a Conversa do CorrerIA no computador)
    // é a rolagem dela
    const rolaSozinha = (l) => !!l && (l.scrollHeight || 0) > (l.clientHeight || 0) + 1 && /auto|scroll/.test(String(getComputedStyle(l).overflowY));
    const rolagem = () => (ehShadow ? scroller : document.scrollingElement || document.documentElement);
    const falta = () => {
      if (rolaSozinha(conversa)) return conversa.scrollHeight - (conversa.scrollTop || 0) - conversa.clientHeight;
      const el = rolagem();
      const topo = ehShadow ? el.scrollTop || 0 : window.scrollY || 0;
      return (el.scrollHeight || 0) - topo - ((ehShadow ? el.clientHeight : window.innerHeight) || 0);
    };
    // o lugar embaixo (o dono: "O voltar proctop sempre deve ficar bem no finalzinho"): logo acima da barra de baixo do app
    // (nos apps em Lit, a barra vem depois do <main> que rola: o que sobra embaixo dele; nos outros, o elemento fixo que
    // encosta no fim da tela, no meio dela), e acima da barra presa no fim da lista (a do Selecionar: a seta cobria o
    // Alterar); sem barra, 0, e o botão fica no fim da tela; a conta que dá erro (uma página
    // que troca o elementFromPoint ou o getComputedStyle), null: o botão fica onde estava
    const barraDeBaixo = () => {
      try {
        return porCimaDaPresa(medirBarra());
      } catch {
        return null;
      }
    };
    const medirBarra = () => {
      const h = window.innerHeight || 0;
      const w = window.innerWidth || 0;
      if (!h || !w) return 0;
      if (ehShadow) {
        const r = scroller.getBoundingClientRect?.();
        return r && r.height ? Math.max(0, Math.round(h - r.bottom)) : 0;
      }
      if (typeof getComputedStyle !== "function") return 0;
      for (let n = document.elementFromPoint?.(Math.round(w / 2), h - 2); n && n.nodeType === 1 && n !== document.body && n !== document.documentElement; n = n.parentElement) {
        if (!/fixed|sticky/.test(String(getComputedStyle(n).position))) continue;
        const r = n.getBoundingClientRect();
        if (r.height > 0 && r.height < h * 0.4 && r.bottom >= h - 4) return Math.max(0, Math.round(h - r.top));
      }
      return 0;
    };
    // o elemento preso no fim (sticky, com o bottom) que passa por baixo da seta, em três alturas dela: a seta vai para
    // cima dele. Só o sticky: a mensagem que aparece e some (fixed) não mexe a seta
    const presaEm = (x, y, h) => {
      for (const e of (ehShadow ? raiz : document).elementsFromPoint?.(x, y) || []) {
        if (e === btn || btn.contains?.(e)) continue;
        for (let n = e; n && n.nodeType === 1 && n !== scroller && n !== document.body; n = n.parentElement) {
          const s = getComputedStyle(n);
          if (s.position !== "sticky" || !s.bottom || s.bottom === "auto") continue;
          const r = n.getBoundingClientRect();
          if (r.height > 0 && r.height < h * 0.4) return r.top;
        }
      }
      return null;
    };
    const porCimaDaPresa = (baixo) => {
      const h = window.innerHeight || 0;
      const w = window.innerWidth || 0;
      if (!h || !w || typeof getComputedStyle !== "function") return baixo;
      const lado = w >= 900 ? 24 : 16;
      for (let i = 0; i < 2; i++) {
        const pe = h - (baixo ? baixo + 12 : lado);
        const topo = [2, 22, 42].map((d) => presaEm(w - lado - 22, pe - d, h)).filter((t) => t !== null);
        if (!topo.length) return baixo;
        baixo = Math.max(baixo, Math.round(h - Math.min(...topo)));
      }
      return baixo;
    };
    let baixoAntes = null;
    const olhar = () => {
      const baixo = barraDeBaixo();
      if (baixo !== null && baixo !== baixoAntes) {
        baixoAntes = baixo;
        if (baixo > 0) btn.style.setProperty("--mwg-baixo", baixo + 12 + "px");
        else btn.style.removeProperty("--mwg-baixo");
      }
      // o Lit, ao trocar a tela, limpa o <main> depois da marca dele: o que foi posto aqui volta para o começo do <main>
      if (hostParent.isConnected !== false && !(btn.parentNode && sent.parentNode && prog.parentNode)) {
        hostParent.insertBefore(btn, hostParent.firstChild || null);
        hostParent.insertBefore(sent, btn);
        hostParent.insertBefore(prog, sent);
        io?.observe?.(sent);
      }
      const l = base.querySelector?.('[data-rolagem="fim"]');
      const agora = l && l.getClientRects().length ? l : null;
      if (agora !== conversa) {
        conversa = agora;
        const texto = agora ? "Ir para o fim" : "Ir para o começo";
        btn.setAttribute("aria-label", texto);
        btn.setAttribute("title", texto);
        path.setAttribute("d", agora ? SETA_BAIXO : SETA_CIMA);
        if (agora) alvoEstado.setAttribute("data-rolagem-modo", "fim");
        else alvoEstado.removeAttribute("data-rolagem-modo");
      }
      if (!conversa) return alvoEstado.removeAttribute("data-longe");
      alvoEstado.setAttribute("data-longe", falta() > LONGE ? "1" : "0");
      const r = conversa.getBoundingClientRect();
      const pe = base.querySelector?.("[data-rolagem-pe]");
      const rp = pe && pe.getClientRects().length ? pe.getBoundingClientRect() : null;
      btn.style.setProperty("--mwg-fim-x", Math.round(r.left + r.width / 2) + "px");
      btn.style.setProperty("--mwg-fim-y", (rp ? Math.max(0, Math.round((window.innerHeight || 0) - rp.top)) + 12 : 24) + "px");
    };
    let quadro = false;
    const agendar = () => {
      if (quadro) return;
      quadro = true;
      const vai = () => {
        quadro = false;
        olhar();
      };
      if (typeof requestAnimationFrame === "function") requestAnimationFrame(vai);
      else vai();
    };
    btn.addEventListener("click", () => {
      const red = typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches;
      const comportamento = red ? "auto" : "smooth";
      if (conversa) {
        if (rolaSozinha(conversa)) conversa.scrollTo?.({ top: conversa.scrollHeight, behavior: comportamento });
        else alvoRolagem.scrollTo?.({ top: rolagem().scrollHeight || 0, behavior: comportamento });
        return focar(conversa);
      }
      alvoRolagem.scrollTo?.({ top: 0, behavior: comportamento });
      focar(destino());
    });
    // o botão some no começo da tela: o foco que ficou nele não se perde
    btn.addEventListener("focusout", (e) => {
      if (!e.relatedTarget) focar(destino() || document.body);
    });
    // no começo do <main> (fixo na tela, o lugar no DOM não aparece): o Lit não mexe no que vem antes da marca dele
    hostParent.insertBefore(btn, sent.nextSibling || null);
    let io = null;
    if ((ehShadow || !(typeof CSS !== "undefined" && CSS.supports?.("container-type", "scroll-state"))) && typeof IntersectionObserver === "function") {
      io = new IntersectionObserver((entries) => {
        for (const en of entries) alvoEstado?.setAttribute("data-rolado", en.isIntersecting ? "0" : "1");
      }, ehShadow ? { root: scroller } : undefined);
      io.observe(sent);
    }
    // a Conversa aparece e some com a tela; a rolagem e a largura mudam o lugar e o longe do fim
    const mo = typeof MutationObserver === "function" ? new MutationObserver(agendar) : null;
    mo?.observe(ehShadow ? raiz : document.body, { childList: true, subtree: true });
    const rolante = ehShadow ? scroller : window;
    rolante.addEventListener?.("scroll", agendar, { passive: true });
    // a rolagem de dentro de um elemento (a lista da Conversa) não sobe: a captura pega
    const captura = ehShadow ? raiz : document;
    captura.addEventListener?.("scroll", agendar, { passive: true, capture: true });
    window.addEventListener?.("resize", agendar);
    agendar();
    return () => {
      io?.disconnect?.();
      mo?.disconnect?.();
      rolante.removeEventListener?.("scroll", agendar, { passive: true });
      captura.removeEventListener?.("scroll", agendar, { passive: true, capture: true });
      window.removeEventListener?.("resize", agendar);
      alvoEstado.removeAttribute?.("data-rolagem-modo");
      alvoEstado.removeAttribute?.("data-longe");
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
