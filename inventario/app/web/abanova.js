/* A tela numa aba nova (o dono: "Só pressionar Scroll do meio no menu lateral deveria abrir uma nova página, mas nada
   acontece"): o mesmo arquivo em todos os apps da família (tools/iguais.py).

   Uma linha da barra lateral (ou qualquer botão) com data-caminho="/buscar" abre, com o botão do meio do mouse ou com
   Ctrl (⌘ no Mac) + clique, o app numa aba nova, já naquela tela. O endereço é o do painel do app no Home Assistant, o
   mesmo da página em volta: /<slug>/<caminho> (o app aberto pela barra lateral do Home Assistant) ou /app/<slug>/<caminho>
   (os links dos avisos); o Home Assistant passa o caminho ao app (home-assistant/properties). O clique comum continua
   dentro do app. data-caminho="/" é o app no começo.

   window.abaNova.ligar(raiz): uma vez, com o documento ou a raiz da tela (o shadowRoot dos apps em Lit).
   window.abaNova.endereco(caminho): o endereço da aba nova, ou null fora do Home Assistant. */
(function () {
  if (typeof window === "undefined" || window.abaNova) return;

  /* o painel do app na página em volta (ou na de cima):
     - /<slug>: o app na barra lateral do Home Assistant (o painel tem o nome do app, como a1b2c3d4_correria ou local_correria);
     - /app/<slug>: o painel geral dos apps (Home Assistant 2026.2 ou mais novo), o dos links dos avisos;
     - /hassio/ingress/<slug>: o de antes.
     O dono ("fizemos o recurso de com o clique do scroll abrir nova janela, não está funcionando"): só valiam os dois
     últimos, e o app aberto pela barra lateral do Home Assistant (o jeito de sempre) não abria nada. */
  const PAINEL = /^\/(?:(?:app|hassio\/ingress)\/[^/]+|[a-z0-9]+_[a-z0-9_.-]+(?=\/|$))/;
  // a página em volta é outro app (o painel da CronologIA dentro da Tela cheia do CorrerIA): o painel de cima é o dele
  const OUTRO_APP = /^\/api\/hassio_ingress\//;
  function base() {
    const janelas = [];
    try { if (window.parent && window.parent !== window) janelas.push(window.parent); } catch (e) { /* outra origem */ }
    try { if (window.top && window.top !== window && window.top !== window.parent) janelas.push(window.top); } catch (e) { /* outra origem */ }
    for (const w of janelas) {
      let p;
      try { p = String(w.location.pathname); } catch (e) { continue; /* outra origem */ }
      if (OUTRO_APP.test(p)) return null;
      const m = PAINEL.exec(p);
      if (m) return w.location.origin + m[0];
    }
    return null;
  }

  function endereco(caminho) {
    const b = base();
    if (!b) return null;
    const c = String(caminho || "").trim();
    return !c || c === "/" ? b : b + (c[0] === "/" ? c : "/" + c);
  }

  function alvo(e) {
    const caminho = e.composedPath ? e.composedPath() : [];
    for (const el of caminho) {
      if (el && el.nodeType === 1 && el.hasAttribute("data-caminho")) return el;
    }
    return null;
  }

  function abrir(el) {
    const u = endereco(el.getAttribute("data-caminho"));
    if (!u) return false;
    window.open(u, "_blank", "noopener");
    return true;
  }

  function ligar(raiz) {
    raiz = raiz || document;
    if (raiz.__abaNova) return;
    raiz.__abaNova = true;
    // o botão do meio sobre uma linha: sem a rolagem automática do navegador
    raiz.addEventListener("mousedown", (e) => {
      if (e.button === 1 && alvo(e) && base()) e.preventDefault();
    }, true);
    raiz.addEventListener("auxclick", (e) => {
      if (e.button !== 1) return;
      const el = alvo(e);
      if (el && abrir(el)) { e.preventDefault(); e.stopPropagation(); }
    }, true);
    // Ctrl ou ⌘ + clique: a aba nova, e o app fica onde estava
    raiz.addEventListener("click", (e) => {
      if (e.button !== 0 || !(e.ctrlKey || e.metaKey)) return;
      const el = alvo(e);
      if (el && abrir(el)) { e.preventDefault(); e.stopImmediatePropagation(); }
    }, true);
  }

  window.abaNova = { ligar, endereco };
})();
