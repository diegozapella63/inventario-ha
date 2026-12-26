/* InventarIA: interface do app de inventário da casa para o Home Assistant.
   JavaScript puro, sem dependências nem etapa de build. Fala com o servidor em api/... (URLs relativas, por causa do Ingress). */
// 1.141.0 (o dono, no CorrerIA: "não queria escrever as telas do zero no correria para inserir, ele deveria abrir a tela do
// próprio app"): com ?novo=<tipo>&janela=1 (o Adicionar do CorrerIA, num quadro da mesma origem), só a janela de cadastro
// (abrirJanelaNovo). O Voltar é do CorrerIA: nada entra no histórico, da janela nem das caixas de seleção, e o back daqui
// manda um popstate de mentira, que fecha a caixa de seleção (o selectsheet.js) sem sair da página.
const JANELA = new URLSearchParams(location.search).get("janela") === "1";
if (JANELA) {
  const h = window.history;
  h.pushState = h.replaceState = h.go = h.forward = () => {};
  h.back = () => { setTimeout(() => window.dispatchEvent(new PopStateEvent("popstate", { state: null })), 0); };
  document.documentElement.dataset.janela = "1";
}
(() => {
  "use strict";

  // ------------------------------------------------------------------ constantes
  // categorias: a lista padrão até a casa editar (Mais > Categorias); a lista da casa vem com os dados
  const DEFAULT_CATS = [
    ["eletronicos", "Eletrônicos"], ["moveis", "Móveis"], ["decoracao", "Decoração e arte"],
    ["colecao", "Colecionáveis"], ["cozinha", "Cozinha e bar"], ["texteis", "Tapetes e têxteis"],
    ["plantas", "Plantas"], ["livros", "Livros e jogos"], ["pets", "Pets"], ["saude", "Saúde"],
    ["vestuario", "Roupas e calçados"], ["utilidades", "Utilidades"], ["imoveis", "Imóveis"], ["veiculos", "Veículos"], ["outros", "Outros"],
  ];
  let CATS = DEFAULT_CATS, CAT = Object.fromEntries(CATS);
  // 1.82.0: os consumíveis têm as categorias deles (os ids começam por "c-") e a duração estimada, em dias
  const DEFAULT_CCATS = [
    ["c-limpeza", "Limpeza"], ["c-higiene", "Higiene e cuidados"], ["c-despensa", "Cozinha e despensa"], ["c-farmacia", "Farmácia"],
    ["c-pets", "Pets"], ["c-papelaria", "Escritório e papelaria"], ["c-manutencao", "Manutenção e reparos"], ["c-eletronicos", "Pilhas e eletrônicos"],
    ["c-carro", "Carro"], ["c-jardim", "Jardim"], ["c-outros", "Outros"],
  ];
  let CCATS = DEFAULT_CCATS, CCAT = Object.fromEntries(CCATS);
  const DURS = [[7, "1 semana"], [15, "15 dias"], [30, "1 mês"], [90, "3 meses"], [180, "6 meses"], [365, "1 ano"]];
  const durNum = (d) => { const n = Math.trunc(+d); return n > 0 && n <= 3650 ? n : 0; };
  // 1.83.0: a duração escolhida à mão, numa conta redonda, diz a unidade ("2 anos", "4 meses", "3 semanas"); a regra do dur_text do server.py
  const DUR_UN = [[365, "ano", "anos"], [30, "mês", "meses"], [7, "semana", "semanas"], [1, "dia", "dias"]];
  const durText = (d) => {
    const n = durNum(d);
    if (!n) return "";
    const pronto = DURS.find(([k]) => k === n);
    if (pronto) return pronto[1];
    const [tam, um, varios] = DUR_UN.find(([t]) => n % t === 0);
    return `${n / tam} ${n / tam === 1 ? um : varios}`;
  };
  // 1.87.0: já passou do Dura até (hora de comprar de novo)
  const durFim = (it) => { const a = durAte(it); if (!a) return false; const h = new Date(); h.setHours(0, 0, 0, 0); return new Date(+a.slice(6), +a.slice(3, 5) - 1, +a.slice(0, 2)) < h; };
  // a duração em número e unidade, para o Outra do formulário (730 → [2, 365])
  const durPartes = (d) => { const n = durNum(d); if (!n) return ["", 30]; const [tam] = DUR_UN.find(([t]) => n % t === 0); return [n / tam, tam]; };
  // até quando dura: a duração contada do dia em que foi informada (durAt; num de antes, o do cadastro); "21/11/2027"
  // o dia em que o consumível acaba (a duração contada de quando foi informada), ou null sem duração
  const durData = (it) => {
    const n = durNum(it && it.dur), m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String((it && (it.durAt || it.createdAt)) || ""));
    return n && m ? new Date(+m[1], +m[2] - 1, +m[3] + n) : null;
  };
  // 1.226.0, IN-R46: a validade (a data da embalagem). O dia em que um consumível pede outro é o Dura até ou a validade, o que
  // vem antes (o fim_de do server.py): a data da linha, do Agora, do Vencimento e do gráfico O que acaba e quando
  const valData = (it) => diaLocal((it && it.validade) || "");
  const fimData = (it) => { const d = durData(it), v = valData(it); return v && (!d || v < d) ? v : d; };
  const pelaValidade = (it) => { const d = durData(it), v = valData(it); return !!v && (!d || v < d); };
  // 1.215.0: quantos dias faltam para uma data (0 hoje; negativo, já passou); null sem data
  const faltam = (d, hoje = new Date()) => (d ? Math.round((d - new Date(hoje.getFullYear(), hoje.getMonth(), hoje.getDate())) / 864e5) : null);
  const durAte = (it) => {
    const d = durData(it), p = (x) => String(x).padStart(2, "0");
    return d ? `${p(d.getDate())}/${p(d.getMonth() + 1)}/${d.getFullYear()}` : "";
  };
  // 1.102.0 (o dono: "agrupar por vencimento, onde mostra o que está vencendo essa semana, esse mês, mês que vem"): o grupo
  // do Dura até, pelo dia de hoje (a semana vai até o domingo). 1.139.0 (o dono: "ao agrupar por data ter a opção Essa Semana e
  // Semana que vem"): a Semana que vem (de segunda a domingo) antes do Este mês, que fica com o resto do mês; o vence_grupo
  // do ferramentas.py faz a mesma conta
  const VENCE = [["acabou", "Já acabou"], ["semana", "Esta semana"], ["semana-vem", "Semana que vem"], ["mes", "Este mês"], ["proximo", "Mês que vem"], ["depois", "Depois"], ["sem", "Sem duração"]];
  const venceGrupo = (it, hoje = new Date()) => grupoDaData(fimData(it), hoje);
  function grupoDaData(d, hoje) {
    if (!d) return "sem";
    const h = new Date(hoje.getFullYear(), hoje.getMonth(), hoje.getDate());
    if (d < h) return "acabou";
    const domingo = new Date(h.getFullYear(), h.getMonth(), h.getDate() + ((7 - h.getDay()) % 7));
    if (d <= domingo) return "semana";
    if (d <= new Date(domingo.getFullYear(), domingo.getMonth(), domingo.getDate() + 7)) return "semana-vem";
    if (d.getFullYear() === h.getFullYear() && d.getMonth() === h.getMonth()) return "mes";
    const prox = new Date(h.getFullYear(), h.getMonth() + 1, 1);
    if (d.getFullYear() === prox.getFullYear() && d.getMonth() === prox.getMonth()) return "proximo";
    return "depois";
  }
  // 1.155.0 (o dono, nos Consumíveis: "criar parte de filtros e adicionar: Vencendo esta semana, vencendo este mês, vencendo
  // mês que vem"): de hoje até o domingo, de hoje até o fim do mês (com esta semana) e o mês que vem inteiro; o que já acabou
  // fica fora dos três
  // 1.178.0: e os Amados e os Odiados (o coração da linha e o Vocês gostaram? da ficha)
  const VENCE_FILTRO = [["", "Todos", "drop"], ["semana", "Vence esta semana", "clock"], ["mes", "Vence este mês", "calendar"], ["proximo", "Vence mês que vem", "calendar"],
    ["amei", "Amados", "heart"], ["odiei", "Odiados", "thumbs-down"], ["periodo", "Outro período", "edit"]];
  // 1.215.0 (o dono: "filtros por data também precisam de um Outro"): o Outro período, com o De e o Até (o aparelho lembra); de
  // início, de hoje a 30 dias
  function consPeriodo() {
    const p = LS.get("cons-periodo", null) || {}, dia = (s, n) => (diaLocal(s) ? String(s) : diaMais(n));
    return { de: dia(p.de, 0), ate: dia(p.ate, 30) };
  }
  // «01/12 a 15/12», «28/12 a 05/01/2027»: o ano só quando não é o de hoje (uma vez, se é o mesmo dos dois); de um dia só, o dia
  function periodoTxt(de, ate) {
    const ano = (s) => s.slice(0, 4), hoje = ano(diaMais(0)), dia = (s, comAno) => dataCurta(s).slice(0, comAno ? 10 : 5);
    return de === ate ? dia(de, ano(de) !== hoje) : `${dia(de, ano(de) !== ano(ate) && ano(de) !== hoje)} a ${dia(ate, ano(ate) !== hoje)}`;
  }
  // 1.178.0 (o dono: "Nos consumíveis poder indicar com amei em um consumível… e também poder registrar porque gostamos"):
  // o gosto de um consumível, {v: "amei" ou "odiei", por, at, by}
  const GOSTO_NOME = { amei: "Amei", odiei: "Odiei" };
  const amadosVer = () => (LS.get("amados-ver", "amei") === "odiei" ? "odiei" : "amei"); // o que a tela Amados e odiados mostra
  const AMADOS_ABAS = [["amei", "Amados", "heart"], ["odiei", "Odiados", "thumbs-down"]];
  // 1.179.0: trocar de aba mantém as abas no alto e o foco na aba (como o setMoreTab das Configurações)
  function setAmadosVer(k) {
    k = k === "odiei" ? "odiei" : "amei";
    if (amadosVer() === k) return;
    const y = window.scrollY, anchor = $("#view .more-anchor"), tabs = $("#view .more-tabs");
    const natural = anchor && tabs ? anchor.getBoundingClientRect().top + window.scrollY + (parseFloat(getComputedStyle(tabs).marginTop) || 0) : 0;
    LS.set("amados-ver", k);
    renderView(false);
    window.scrollTo(0, Math.min(y, natural));
    $(`#am-${k}`)?.focus({ preventScroll: true });
  }
  const gostoDe = (it) => (it && it.gosto && GOSTO_NOME[it.gosto.v] ? it.gosto : null);
  function venceNo(it, f, hoje = new Date()) {
    if (!f) return true;
    if (GOSTO_NOME[f]) return (gostoDe(it) || {}).v === f;
    const d = fimData(it);
    if (!d) return false;
    if (f === "periodo") { const p = consPeriodo(); return d >= diaLocal(p.de) && d <= diaLocal(p.ate); } // também os que já acabaram
    const h = new Date(hoje.getFullYear(), hoje.getMonth(), hoje.getDate());
    if (d < h) return false;
    if (f === "semana") return d <= new Date(h.getFullYear(), h.getMonth(), h.getDate() + ((7 - h.getDay()) % 7));
    if (f === "mes") return d.getFullYear() === h.getFullYear() && d.getMonth() === h.getMonth();
    const prox = new Date(h.getFullYear(), h.getMonth() + 1, 1);
    return f === "proximo" && d.getFullYear() === prox.getFullYear() && d.getMonth() === prox.getMonth();
  }
  const consFiltro = () => { const f = LS.get("cons-filtro", ""); return VENCE_FILTRO.some(([k]) => k === f) ? f : ""; };
  function consFiltrosHtml(f) {
    const shut = altoFechado("cons-filtros");
    const p = consPeriodo();
    const nome = f === "periodo" ? periodoTxt(p.de, p.ate) : VENCE_FILTRO.find(([k]) => k === f)[1];
    const lado = (k, t) => `<button type="button" class="chip" id="cons-per-${k}" data-act="cons-per" data-v="${k}" aria-expanded="false">${icTxt("calendar", `${t} ${dataCurta(p[k])}`)}</button>`;
    return `<button type="button" class="filtros-h" id="cons-filtros-h" tabindex="-1" data-act="cons-filtros" aria-expanded="${!shut}">${ic("sliders", "sm")}<span>Filtros${shut ? `<span class="filtros-val"> · ${esc(nome)}</span>` : ""}</span>${ic("chev", "sm seta")}</button>
      <div class="seg agrupar-seg cons-vence" role="group" aria-labelledby="cons-filtros-h" style="--n:2"${shut ? " hidden" : ""}>${VENCE_FILTRO.map(([k, v, i]) => `<button type="button" data-act="cons-filtro" data-v="${k}" aria-pressed="${f === k}">${ic(i, "sm")}<span>${v}</span></button>`).join("")}</div>
      ${f === "periodo" ? `<div class="sub-box cons-periodo"${shut ? " hidden" : ""}><div class="chips colunas" role="group" aria-label="Período">${lado("de", "De")}${lado("ate", "Até")}</div><div data-slot="cons-cal"></div></div>` : ""}`;
  }
  function applyCats(list, clist) {
    CATS = Array.isArray(list) && list.length ? list.map((c) => [c.id, c.name]) : DEFAULT_CATS;
    CAT = Object.fromEntries(CATS);
    CORES_CAT.casa = coresDe(CATS, Array.isArray(list) ? list : []);
    if (clist !== undefined) {
      CCATS = Array.isArray(clist) && clist.length ? clist.map((c) => [c.id, c.name]) : DEFAULT_CCATS; CCAT = Object.fromEntries(CCATS);
      CORES_CAT.cons = coresDe(CCATS, Array.isArray(clist) ? clist : []);
    }
  }
  // 1.100.0: cada categoria tem uma cor da paleta (a de Outros, Grafite). A que veio sem (a lista padrão) ganha a primeira que
  // nenhuma outra usa, na ordem: a mesma conta do com_cores do server.py
  const CORES_CAT = { casa: {}, cons: {} };
  function coresDe(pares, lista) {
    const cores = ACCENTS.map(([k]) => k), dada = Object.fromEntries(lista.filter((c) => cores.includes(c.cor)).map((c) => [c.id, c.cor]));
    const livres = cores.slice(0, -1).filter((k) => !Object.values(dada).includes(k));
    let volta = 0;
    return Object.fromEntries(pares.map(([k]) => [k, dada[k] || (k === "outros" || k === "c-outros" ? "grafite" : livres.shift() || cores[volta++ % (cores.length - 1)])]));
  }
  const corCat = (k) => CORES_CAT.casa[k] || CORES_CAT.cons[k] || "grafite";
  // a cor de uma categoria nova: a menos usada (a primeira, no empate), sem o Grafite
  const corLivre = (cons) => {
    const usadas = Object.values(cons ? CORES_CAT.cons : CORES_CAT.casa), n = (k) => usadas.filter((u) => u === k).length;
    return ACCENTS.map(([k]) => k).slice(0, -1).reduce((a, k) => (n(k) < n(a) ? k : a));
  };
  const pontoCat = (k) => `<span class="cat-dot" data-accent="${esc(corCat(k))}" aria-hidden="true"></span>`;
  // 1.209.0 (o dono: "no cadastro de comodos também temos que ter o recurso de informar uma cor, igual as categorias, e essa
  // cor deve refletir nos botões dos comodos em todos os apps"): a cor do cômodo (rooms[].cor, a conta do comodos_com_cor do
  // server.py). As áreas (Bens, Consumíveis) ficam sem: o botão delas continua com o ícone. Como nas categorias, a cor vai só
  // no pontinho e no botão marcado; a tela continua na cor do app
  const corRoom = (rid) => { const r = D && D.roomById.get(rid); return r && !r.kind && ACCENTS.some(([k]) => k === r.cor) ? r.cor : ""; };
  const pontoRoom = (rid) => { const c = corRoom(rid); return c ? `<span class="cat-dot" data-accent="${esc(c)}" aria-hidden="true"></span>` : ""; };
  // o botão de um cômodo: com a cor, o pk-acc e o pontinho no lugar do ícone; sem, o ícone
  const roomPk = (rid, icone = "rooms") => { const c = corRoom(rid); return c ? { cls: " pk-acc", attr: ` data-accent="${esc(c)}"`, ico: pontoRoom(rid) } : { cls: "", attr: "", ico: ic(icone, "sm") }; };
  // a escolha de um cômodo nas janelas de alterar vários (as .chip com o rádio)
  const chipRoom = (chip, name, r) => (corRoom(r.id) ? chip(name, r.id, pontoRoom(r.id) + esc(r.name)).replace('<label class="chip">', `<label class="chip pk-acc" data-accent="${esc(corRoom(r.id))}">`) : chip(name, r.id, esc(r.name), false, "rooms"));
  // a cor de um cômodo novo: a menos usada (a primeira, no empate), sem o Grafite, como a de uma categoria nova
  const corLivreRoom = () => {
    const usadas = D.rooms.map((r) => r.cor), n = (k) => usadas.filter((u) => u === k).length;
    return ACCENTS.map(([k]) => k).slice(0, -1).reduce((a, k) => (n(k) < n(a) ? k : a));
  };
  // o campo Cor (as 12 da paleta), o mesmo na categoria e no cômodo
  const campoCor = (id, cor0) => `<div class="field"><span class="lbl" id="${id}-l">Cor</span><div class="swatches cn-cores" role="radiogroup" aria-labelledby="${id}-l">${ACCENTS.map(([k, v]) => `<label class="sw" data-accent="${k}"><input type="radio" name="cor" value="${k}"${k === cor0 ? " checked" : ""}>${SWATCH}<span>${v}</span></label>`).join("")}</div></div>`;
  const SOURCES = { foto: "Catalogado por foto", informado: "Valor informado", ia: "Leitura por IA", voz: "Cadastro por voz", manual: "Cadastro manual", correria: "Pelo CorrerIA" };
  const ORDERS = [["rel", "Mais relevantes"], ["val", "Maior valor"], ["valasc", "Menor valor"], ["az", "Nome, de A a Z"], ["new", "Mais recentes"], ["code", "Código"]];
  const PREVIEW = !!window.INV_PREVIEW;
  const COARSE = window.matchMedia("(pointer: coarse)").matches;
  /* 1.216.0: a janela abriu, e o cursor vai para o primeiro campo (marcar: com o que já está escrito selecionado). Numa máquina
     lenta isso vem atrasado: quem já tocou em outro campo dela fica nele (antes, o que a pessoa digitava ia para o Nome) */
  const cursorNo = (campo, marcar = false) => setTimeout(() => {
    const a = document.activeElement;
    if (a && a !== campo && a.matches("input, textarea, select") && a.closest("dialog") === campo.closest("dialog")) return;
    campo.focus();
    if (marcar) campo.select();
  }, 50);
/* 1.137.0 (o PADROES.md, «Campo obrigatório»; o dono: "o foco deve ir para o campo obrigatório quando rodado em desktop, no
   celular nunca ir para o campo automático, pois isso iria disparar o teclado do celular"): o campo que o Salvar recusou
   ganha a borda vermelha (aria-invalid, que sai assim que a pessoa escreve); no computador, o foco nele, já à vista; no
   celular, nunca o foco (abriria o teclado): só a rolagem até ele, quando está fora da tela. Devolve "foco", "rolou" ou "". */
function recusar(campo, win = window) {
  if (!campo) return "";
  campo.setAttribute("aria-invalid", "true");
  campo.addEventListener("input", () => campo.removeAttribute("aria-invalid"), { once: true });
  if (win.matchMedia && win.matchMedia("(hover: hover) and (pointer: fine)").matches) {
    campo.focus({ preventScroll: true });
    campo.scrollIntoView({ block: "center" });
    return "foco";
  }
  const r = campo.getBoundingClientRect();
  if (r.top < 0 || r.bottom > (win.innerHeight || 0)) { campo.scrollIntoView({ block: "center" }); return "rolou"; }
  return "";
}
  // Dentro do app do Home Assistant no Android (WebView), o botão de câmera abre a galeria
  // e a seleção de vários arquivos pode não voltar para a página: lá usamos um arquivo por vez.
  const UA = navigator.userAgent || "";
  const ANDROID_APP = /Android/i.test(UA) && (/Home ?Assistant\//i.test(UA) || /; wv\)/.test(UA));
  const CAMERA_DIRECT = COARSE && !ANDROID_APP;
  // o app do Home Assistant no Android ignora o "capture" e abre a galeria: lá a câmera é a do próprio app (como no ResolvIA)
  const CAMERA = CAMERA_DIRECT || ANDROID_APP;
  const MULTI_PICK = !ANDROID_APP;
  // O ícone do app (o mesmo desenho do ícone do app no Home Assistant: a etiqueta com R$ e o fio), na cor
  // escolhida em Mais > Configurações > Aparência. O fio fica na cor do texto, para aparecer no tema escuro.
  const APP_ICON = `<svg class="app-ic" viewBox="0 0 32 32" aria-hidden="true"><g transform="rotate(-12 17 19)"><path d="M10 10h18a2.5 2.5 0 0 1 2.5 2.5v13a2.5 2.5 0 0 1-2.5 2.5H10l-7-7v-4z" style="fill:var(--tag);stroke:var(--tag-edge)" stroke-width="1"/><path d="M12.6 12.6v12.8" style="stroke:var(--tag-ink)" stroke-opacity=".32" stroke-width="1.1" stroke-dasharray="1.7 1.5"/><circle cx="8" cy="19" r="2.3" style="fill:var(--paper);stroke:var(--tag-ring)" stroke-width="1.3"/><text x="21.8" y="23.3" text-anchor="middle" class="tag-rs" font-size="10.5">R$</text></g><path d="M8.2 20.9C6.6 15 5.7 8.6 7 2.6" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg>`;
  const BRAND = APP_ICON;

  // ------------------------------------------------------------------ utilidades
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const norm = (s) => String(s ?? "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
  const nf0 = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 0 });
  const nf2 = new Intl.NumberFormat("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const nf1 = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 1 });
  const numTxt = (v) => { v = +v || 0; return Number.isInteger(v) ? nf0.format(v) : nf2.format(v); };
  const RS = "R$\u00a0"; // o espaço que não quebra; 1.216.0: também nos eixos, nas frases e no dólar (o «R$» sozinho no fim da linha)
  const money = (v) => RS + numTxt(v);
  const moneyR = (v) => money(Math.round(+v || 0));
  const int = (n) => nf0.format(n || 0);
  const plural = (n, one, many) => `${int(n)} ${n === 1 ? one : many}`;
  const pct = (v, t) => (t > 0 ? (v / t) * 100 : 0);
  const pctFmt = (p) => (p === 0 ? "0%" : p < 1 ? "<1%" : `${Math.round(p)}%`);
  const ic = (n, cls = "") => `<svg class="ic ${cls}" aria-hidden="true"><use href="#i-${n}"/></svg>`;
  // 1.190.0 (o dono, com o print da Duração estimada: «nao temos algum padrão que todos os botões tem que ter icones?»): o
  // ícone pequeno e o nome de uma escolha em botões, como as que já tinham (o Hoje, o Lançar, a Garantia)
  const icTxt = (n, t) => `${ic(n, "sm")}<span>${t}</span>`;
  const src = (f, kind = "thumbs") => (window.INV_PHOTO_URL && window.INV_PHOTO_URL(f, kind)) || `${kind}/${encodeURIComponent(f)}`;
  const parseDate = (s) => { const t = Date.parse(s || ""); return Number.isNaN(t) ? 0 : t; };
  const dfDate = new Intl.DateTimeFormat("pt-BR", { day: "numeric", month: "short", year: "numeric" });
  const dfLong = new Intl.DateTimeFormat("pt-BR", { day: "numeric", month: "long", year: "numeric" });
  const rtf = new Intl.RelativeTimeFormat("pt-BR", { numeric: "auto" });
  // a data e a hora de um backup e de uma versão, curta como no ResolvIA: "09/11/2026 às 21:17"
  const shortDateTime = (s) => {
    const t = parseDate(s), d = new Date(t), p = (n) => String(n).padStart(2, "0");
    return t ? `${p(d.getDate())}/${p(d.getMonth() + 1)}/${d.getFullYear()} às ${p(d.getHours())}:${p(d.getMinutes())}` : "";
  };
  function ago(s) {
    const t = parseDate(s);
    if (!t) return "";
    const d = (t - Date.now()) / 1000, a = Math.abs(d);
    if (a < 60) return "agora";
    if (a < 3600) return rtf.format(Math.round(d / 60), "minute");
    if (a < 86400) return rtf.format(Math.round(d / 3600), "hour");
    if (a < 86400 * 7) return rtf.format(Math.round(d / 86400), "day");
    return dfDate.format(t);
  }
  const qtyClean = (q) => String(q ?? "1").replace(/^~\s*/, "").trim() || "1";
  const qtyNum = (q) => (/^\d+$/.test(qtyClean(q)) ? parseInt(qtyClean(q), 10) : null);
  const qtyLabel = (q) => { const n = qtyNum(q); return n != null ? `${int(n)} ${n === 1 ? "unidade" : "unidades"}` : qtyClean(q); };
  const qtyShort = (q) => { const n = qtyNum(q); return n != null ? `${int(n)} un.` : qtyClean(q); };
  function parseMoney(s) {
    if (typeof s === "number") return s;
    s = String(s ?? "").trim().replace(/R\$|\s| /g, "");
    if (!s) return 0;
    if (s.includes(",")) s = s.replace(/\./g, "").replace(",", ".");
    else if (/^\d{1,3}(\.\d{3})+$/.test(s)) s = s.replace(/\./g, "");
    const v = Number(s);
    return Number.isFinite(v) && v >= 0 ? Math.round(v * 100) / 100 : NaN;
  }
  const moneyInput = (v) => (+v ? numTxt(v) : "");
  const LS = {
    get(k, d) { try { const v = localStorage.getItem("inv:" + k); return v == null ? d : JSON.parse(v); } catch { return d; } },
    set(k, v) { try { localStorage.setItem("inv:" + k, JSON.stringify(v)); } catch { /* sem armazenamento */ } },
  };
  /* 1.216.0 (o PADROES.md, «O alto das listas»; a revisão da primeira versão: no celular, a primeira linha dos Itens ficava uma
     tela e meia abaixo): na primeira vez, o Filtros, o Agrupar por e o Ordenar por do alto de uma lista começam fechados no
     celular (sem a barra do lado), com o escolhido ao lado do nome; no computador, abertos. Depois do primeiro toque, vale o que
     o aparelho guardou. O Agrupar por do Uso da IA fica dentro do cartão dele, sem lista atrás: aberto */
  const altoFechado = (key) => LS.get(`${key}-fechado`, null) ?? !matchMedia("(min-width: 1000px)").matches;
  const dobraAlto = (key) => { const shut = !altoFechado(key); LS.set(`${key}-fechado`, shut); return shut; };
  // Cor do app (as cores ficam no style.css, em [data-accent]): a paleta da família, as mesmas 12 cores do CronologIA, com o
  // preenchimento de cada uma (a conta da mais próxima usa ele). Vale para a casa toda (gravada no servidor, em settings.accent
  // e settings.accent_daily); o aparelho guarda uma cópia só para pintar a tela antes de carregar (o index.html).
  const ACCENTS = [["vermelho", "Vermelho", "#ff5a4f"], ["coral", "Coral", "#ff8a65"], ["laranja", "Laranja", "#ffa23e"], ["ouro", "Ouro", "#f2c14e"],
    ["verde", "Verde", "#8bd45f"], ["menta", "Menta", "#4ed3a6"], ["turquesa", "Turquesa", "#3ccbda"], ["azul", "Azul", "#62b5ff"],
    ["indigo", "Índigo", "#8f9bff"], ["lilas", "Lilás", "#b99bff"], ["rosa", "Rosa", "#ff77a9"], ["grafite", "Grafite", "#b5b9c2"]];
  const ACCENT0 = "ouro"; // a cor do app quando ninguém escolheu (a etiqueta do ícone)
  // as cores de antes da paleta da família (até a 1.41): uma gravada vira a mais próxima
  const OLD_ACCENTS = { amarelo: "#f5c400", kraft: "#caa377", cinza: "#acb2b9" };
  function nearestAccent(a) {
    if (ACCENTS.some(([k]) => k === a)) return a;
    const hex = OLD_ACCENTS[a] || (/^#[0-9a-f]{6}$/i.test(a || "") ? a : null);
    if (!hex) return ACCENT0;
    const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
    const c = rgb(hex);
    const dist = (h) => { const [r, g, b] = rgb(h), m = (r + c[0]) / 2; return (2 + m / 256) * (r - c[0]) ** 2 + 4 * (g - c[1]) ** 2 + (2 + (255 - m) / 256) * (b - c[2]) ** 2; };
    return ACCENTS.reduce((best, x) => (dist(x[2]) < dist(best[2]) ? x : best))[0];
  }
  // a da casa (depois de carregar: settings.accent e accent_daily) ou a cópia do aparelho
  let HOUSE_LOOK = {};
  const houseSet = (k) => HOUSE_LOOK[k] != null;
  const pickedAccent = () => nearestAccent(houseSet("accent") ? HOUSE_LOOK.accent : LS.get("accent", ACCENT0));
  // Cor do dia (Mais > Configurações > Aparência): ligada até a pessoa desligar ou escolher uma cor. Uma cor por dia, pela data
  // local, a mesma em todos os apps da família: as 11 cores da paleta sem o Grafite, na ordem, pelo número do dia desde
  // 01/01/1970 (Date.UTC do dia local). O index.html faz a mesma conta antes de pintar a tela.
  const DAY_ACCENTS = ACCENTS.map(([k]) => k).filter((k) => k !== "grafite");
  function colorOfDay(d = new Date()) {
    const day = Math.floor(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 86400000), n = DAY_ACCENTS.length;
    return DAY_ACCENTS[((day % n) + n) % n];
  }
  const accentDaily = () => (houseSet("accent_daily") ? HOUSE_LOOK.accent_daily !== false : LS.get("accentDaily", true) !== false);
  const accentOf = () => (accentDaily() ? colorOfDay() : pickedAccent());
  // Mais é um menu (#/mais): Novidades (#/novidades), Categorias (#/categorias), Relatório, Configurações e, por último, Sobre (#/sobre). Configurações em abas,
  // na ordem da família (Integrações › Dados › Aparência › Opções), abrindo em Integrações: #/config (Integrações), #/config/dados (com Exportar no
  // alto), #/config/aparencia e #/config/opcoes.
  const ALL_TABS = [["integracoes", "Integrações", "blocks"], ["dados", "Dados", "archive"], ["aparencia", "Aparência", "palette"], ["opcoes", "Opções", "toggle"]];
  const moreTabs = () => ALL_TABS;
  const moreTab = (t) => (ALL_TABS.some(([k]) => k === t) ? t : ALL_TABS[0][0]);
  const IN_MORE = ["menu", "rooms", "itens", "bens", "cons", "amados", "vendas", "charts", "news", "cats", "data", "report", "about"]; // telas que ficam embaixo de Mais
  function applyAccent(a) {
    if (a === ACCENT0) delete document.documentElement.dataset.accent;
    else document.documentElement.dataset.accent = a;
    // Aparência aberta: a cor que está valendo fica marcada
    document.querySelectorAll('[data-input="accent"]').forEach((r) => { r.checked = r.value === a; });
  }
  applyAccent(accentOf());
  // passou da meia-noite com o app aberto: a cor do dia novo, sem recarregar
  const refreshAccent = () => { if (accentDaily()) applyAccent(colorOfDay()); };
  setInterval(refreshAccent, 60000);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) refreshAccent(); });
  window.addEventListener("focus", refreshAccent);
  const debounce = (fn, ms) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; };
  const tokens = (q) => norm(q).split(/\s+/).filter(Boolean);
  function hl(text, toks) {
    text = String(text ?? "");
    if (!toks || !toks.length) return esc(text);
    let ns = "";
    const map = [];
    for (let i = 0; i < text.length; i++) for (const ch of norm(text[i])) { ns += ch; map.push(i); }
    const marks = new Uint8Array(text.length);
    for (const t of toks) {
      let p = 0;
      while ((p = ns.indexOf(t, p)) !== -1) { for (let k = p; k < p + t.length; k++) marks[map[k]] = 1; p += t.length; }
    }
    let out = "", open = false;
    for (let i = 0; i < text.length; i++) {
      if (marks[i] && !open) { out += "<mark>"; open = true; } else if (!marks[i] && open) { out += "</mark>"; open = false; }
      out += esc(text[i]);
    }
    return open ? out + "</mark>" : out;
  }
  const snippet = (s, n = 90) => { s = String(s || "").replace(/\s+/g, " ").trim(); return s.length > n ? s.slice(0, n - 1).trimEnd() + "…" : s; };

  // ------------------------------------------------------------------ estado
  const S = { rooms: [], items: [], rev: 0, updatedAt: null, user: null, version: "", features: {}, settings: {}, loaded: false, error: null, stale: false };
  // Opções da casa (Mais), iguais em todos os aparelhos: a IA vem ligada; as zonas, desligadas.
  // Desligar só esconde: nada do que já foi gravado se perde.
  const aiOn = () => S.settings.ai !== false;
  const zonesOn = () => S.settings.zones === true;
  // 1.124.0 (o dono: "Criar na tela de config a opção de controlar garantia"): desligada, a Garantia até some da ficha e do
  // editor; a data gravada fica guardada
  const garOn = () => S.settings.garantia !== false && (itensOn() || bensOn());
  // 1.180.0: Anexos (Opções), desligados de início: os arquivos dos itens da casa, dos bens e dos vendidos
  const anxOn = () => S.settings.anexos === true && (itensOn() || bensOn());
  const newsOn = () => aiOn() && S.settings.news !== false; // Novidades: precisa da IA e pode ser desligada em Opções
  const appsOn = () => newsOn() && S.settings.news_apps === true; // Apps do celular nas Novidades (1.56.0): desligado de início
  // 1.176.0: os apps do computador nas Novidades (a lista que a pessoa escreve ou que a IA lê dos prints): desligado de início
  const pcOn = () => newsOn() && S.settings.news_pc === true;
  const algumApp = () => appsOn() || pcOn();
  // 1.107.0 (o dono: "uma central mesmo de coisas que eu vou buscar de novidades, recursos, avaliações"): Mais › Pesquisas da
  // IA, em abas: Novidades (com as Novidades ligadas), Recursos (os eletrônicos) e Pareceres (com os consumíveis)
  // 1.226.0, EC-R45: com a IA desligada, o Preço de mercado do SerpApi segue valendo: a tela fica só com ele, e com o nome dele
  const pesqOn = () => aiOn() || (serpMercOn() && (itensOn() || bensOn()));
  const pesqNome = () => (aiOn() ? "Pesquisas da IA" : "Preços de mercado");
  // 1.189.0: Recalls e Manuais, com a busca com fonte ligada (o Manual e recall das Integrações)
  const manPesqOn = () => aiOn() && !!S.busca && S.busca.modo !== "desligado" && (itensOn() || bensOn());
  const pesqTabs = () => [newsOn() && ["novidades", "Novidades", "spark"], aiOn() && ["recursos", "Recursos", "sliders"], (itensOn() || bensOn()) && ["mercado", "Preços de mercado", "wallet"],
    manPesqOn() && ["recalls", "Recalls", "alert"], manPesqOn() && ["manuais", "Manuais", "book"], aiOn() && consOn() && ["pareceres", "Pareceres", "star"]].filter(Boolean);
  const pesqTab = (t) => { const T = pesqTabs(); return (T.find(([k]) => k === t) || T[0])[0]; };
  const pesqDesc = () => { const t = joinE(pesqTabs().map(([, l]) => l.toLowerCase())); return `${t[0].toUpperCase()}${t.slice(1)}, pela internet.`; };
  const sensorsOn = () => S.settings.ha_sensors === true; // sensores no Home Assistant: só com a opção ligada
  let D = null;
  const roomFilter = {};
  let firstHome = true;
  let focusSearch = false;

  // Bens: o que tem valor e fica fora de casa (casa, terreno, carro). Uma área do sistema (kind "bens"), fora da lista
  // de cômodos: conta no patrimônio, nos gráficos e na busca; o relatório mostra à parte.
  const BENS_NEW = "@bens"; // a área ainda não existe: é criada ao gravar o primeiro bem
  const BENS_GROUPS = [["imoveis", "Imóveis"], ["veiculos", "Veículos"], ["", "Outros"]];
  const bensGroup = (it) => (it.cat === "imoveis" || it.cat === "veiculos" ? it.cat : "");
  // 1.151.0 (o dono, nos Bens: "Opção de agrupar por tipo e garantia"): pela garantia, a que acabou, a que acaba em até 60
  // dias, «Acaba em breve» (a conta do garTxt da ficha), a que vale e os sem garantia
  const BENS_GAR = [["acabou", "Garantia acabou"], ["breve", "Acaba em breve"], ["valendo", "Na garantia"], ["sem", "Sem garantia"]];
  const bensGar = (it) => { const n = garDias(it); return n == null ? "sem" : n < 0 ? "acabou" : n <= 60 ? "breve" : "valendo"; };
  const bensOn = () => S.settings.bens !== false; // Mais > Configurações > Opções > Usar bens (desligar não apaga)
  // 1.78.0: o inventário guarda três tipos, cada um com a sua chave (Opções; pelo menos um ligado; desligar não apaga):
  // os itens da casa (os cômodos e o que há neles), os bens (fora de casa) e os consumíveis (o que se gasta e se compra de
  // novo: pasta térmica, creme de massagem). Os consumíveis são outra área do sistema (kind "consumiveis"), sem cômodo nem
  // zona, e não contam no patrimônio, nos gráficos nem no relatório; aparecem na tela deles, no Agora e na busca.
  const CONS_NEW = "@consumiveis"; // a área ainda não existe: é criada ao gravar o primeiro consumível
  const itensOn = () => S.settings.itens !== false;
  const consOn = () => S.settings.consumiveis === true;
  // 1.88.0: Consumíveis por cômodo: cada consumível pode dizer em que cômodo é usado (it.usedIn), para a Ronda da casa do CorrerIA
  const consComodoOn = () => consOn() && itensOn() && S.settings.cons_comodo === true;
  // 1.91.0: mais de um cômodo (uma lista de ids; o gravado antes, um id só, vale como uma lista de um). usadoEm: os cômodos, na ordem da casa
  const usadoIds = (it) => (it && it.usedIn ? [].concat(it.usedIn) : []);
  const usadoEm = (it) => (consComodoOn() && usadoIds(it).length ? S.rooms.filter((r) => !r.kind && usadoIds(it).includes(r.id)) : []);
  const usadoNomes = (it) => usadoEm(it).map((r) => r.name).join(", ");
  const tiposOn = () => [itensOn(), bensOn(), consOn()].filter(Boolean).length;
  // a tela principal de cada tipo: a dos itens da casa é a aba Cômodos; sem eles, a aba vira Bens (ou Consumíveis).
  // 1.126.0 (o dono: "Se consumíveis está ativo, trocar pelo cômodo aqui na tela principal"): com os consumíveis ligados,
  // a aba é Consumíveis, e Cômodos vai para o Mais (o Agora continua com os cômodos)
  // 1.155.0 (o dono: "no inventaria a parte de comodos deve ir para o mais e dar lugar a parte de itens, já que temos bens e
  // consumiveis, nada mais justo que ter a parte de itens. Seria basicamente a parte do buscar, mas sem as possibilidades de
  // filtrar por consumiveis, bens, etc."): o tipo dos itens da casa é a tela Itens (#/itens, o Buscar só com eles); Cômodos
  // fica no Mais
  const mainTab = () => (consOn() ? "cons" : itensOn() ? "itens" : bensOn() ? "bens" : "cons");
  const TIPO = { itens: ["#/itens", "package", "Itens"], bens: ["#/bens", "home", "Bens"], cons: ["#/consumiveis", "drop", "Consumíveis"] };
  const eBusca = (n) => n === "search" || n === "itens"; // a tela Itens é o Buscar com os itens da casa
  const correriaOn = () => S.settings.correria === true; // Mais > Configurações > Integrações > CorrerIA (desligado de início)
  const visionOn = () => !!(S.apis && S.apis.vision);
  const serpFotosOn = () => !!(S.apis && S.apis.serpapi_fotos);
  const serpMercOn = () => !!(S.apis && S.apis.serpapi_mercado);
  // Valor de hoje (Mais > Configurações > Integrações > GerencIA, desligado de início): com a depreciação que o GerencIA
  // publica (a perda por ano, em %, de cada categoria; negativa: valoriza), o valor perde a taxa por ano, composta, desde
  // a data do valor (valueAt). A mesma conta do bens.valor_hoje do GerencIA e do valor_hoje do server.py. Só na tela: o
  // valor gravado (e o da ficha, ao editar) não muda.
  const deprecOn = () => S.settings.deprec === true && !!(S.gerencia && S.gerencia.taxas);
  // 1.153.0: Anotações no MemorIA (Integrações › MemorIA, desligado de início; o cartão só com o MemorIA oferecendo)
  const memoriaOn = () => S.settings.memoria === true && S.memoria === true;
  const taxaDe = (it) => { const t = (S.gerencia && S.gerencia.taxas) || {}, c = it.cat || "outros"; return c in t ? +t[c] : 10; };
  const diaLocal = (s) => { const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(s || "")); return m ? new Date(+m[1], +m[2] - 1, +m[3]) : null; };
  function valorHoje(it, hoje = new Date()) {
    const v = +it.value || 0, d0 = diaLocal(it.valueAt || it.createdAt);
    if (!v || !deprecOn() || !d0) return v;
    const h = new Date(hoje.getFullYear(), hoje.getMonth(), hoje.getDate());
    return v * (1 - taxaDe(it) / 100) ** (Math.max(0, Math.round((h - d0) / 864e5)) / 365.25);
  }
  const taxaTxt = (t) => (t > 0 ? `−${String(+t).replace(".", ",")}%` : t < 0 ? `+${String(-t).replace(".", ",")}%` : "0%");
  const dataCurta = (s) => { const d = diaLocal(s); return d ? `${String(d.getDate()).padStart(2, "0")}/${String(d.getMonth() + 1).padStart(2, "0")}/${d.getFullYear()}` : ""; };
  const vl = (it) => (D && D.vh && D.vh.has(it.id) ? D.vh.get(it.id) : valorHoje(it));
  function derive() {
    const sorted = S.rooms.toSorted((a, b) => (a.order ?? 0) - (b.order ?? 0));
    const area = sorted.find((r) => r.kind === "bens") || null, bens = bensOn() ? area : null;
    const areaC = sorted.find((r) => r.kind === "consumiveis") || null, cons = consOn() ? areaC : null;
    const rooms = itensOn() ? sorted.filter((r) => !r.kind) : [], all = [...rooms, ...(bens ? [bens] : []), ...(cons ? [cons] : [])];
    const hid = new Set(sorted.filter((r) => !all.includes(r)).map((r) => r.id));
    // 1.157.0: os consumíveis arquivados (o Substituir) ficam fora de tudo; só na lista deles (D.arqItems), na busca e na ficha
    const vivos = S.items.filter((i) => !i.archived), arqItems = cons ? S.items.filter((i) => i.archived && i.room === cons.id) : [];
    const items = hid.size ? vivos.filter((i) => !hid.has(i.room)) : vivos; // os itens que aparecem (sem os de um tipo desligado)
    const pat = cons ? items.filter((i) => i.room !== cons.id) : items; // os que contam no patrimônio: sem os consumíveis
    const roomById = new Map(all.map((r) => [r.id, r]));
    const byRoom = new Map(all.map((r) => [r.id, []]));
    const photoItems = new Map();
    const catTotals = new Map();
    const vh = new Map(S.items.map((it) => [it.id, valorHoje(it)]));
    let total = 0;
    for (const it of items) {
      if (!byRoom.has(it.room)) byRoom.set(it.room, []);
      byRoom.get(it.room).push(it);
      const v = vh.get(it.id) || 0;
      if (!cons || it.room !== cons.id) total += v;
      // 1.82.0: um consumível conta na categoria dele (a dos consumíveis; uma de antes, em Outros)
      const c = cons && it.room === cons.id ? (CCAT[it.cat] ? it.cat : "c-outros") : CAT[it.cat] ? it.cat : "outros";
      const ct = catTotals.get(c) || { value: 0, count: 0 };
      ct.value += v; ct.count += 1;
      catTotals.set(c, ct);
      for (const p of it.photos || []) { if (!photoItems.has(p)) photoItems.set(p, []); photoItems.get(p).push(it); }
    }
    const roomTotals = new Map();
    for (const [rid, list] of byRoom) {
      list.sort((a, b) => (a.seq || 0) - (b.seq || 0));
      roomTotals.set(rid, list.reduce((s, i) => s + (vh.get(i.id) || 0), 0));
    }
    const files = new Set();
    for (const it of items) for (const p of it.photos || []) files.add(p);
    for (const r of rooms) for (const p of r.photos || []) files.add(p.file);
    const bensItems = bens ? byRoom.get(bens.id) || [] : [], bensTotal = bens ? roomTotals.get(bens.id) || 0 : 0;
    const consItems = cons ? byRoom.get(cons.id) || [] : [];
    // 1.224.0: o id de quem o Juntar pôs num item (o link de uma tarefa, de uma anotação, de uma mensagem) abre esse item
    const todos = [...items, ...arqItems], porId = new Map(todos.flatMap((i) => (i.joined || []).map((x) => [x.id, i])));
    for (const i of todos) porId.set(i.id, i);
    D = { vh, rooms, allRooms: all, bens, bensItems, bensTotal, cons, consItems, arqItems, pat, houseTotal: total - bensTotal, houseCount: pat.length - bensItems.length, items,
      roomById, byRoom, roomTotals, catTotals, photoItems, total, photoCount: files.size, itemById: porId };
  }
  const isBens = (rid) => rid === BENS_NEW || (!!D.bens && rid === D.bens.id);
  const isCons = (rid) => rid === CONS_NEW || (!!D.cons && rid === D.cons.id);
  const isArea = (rid) => isBens(rid) || isCons(rid); // fora dos cômodos: sem zona, sem a seleção da busca
  const bensId = () => D.bens?.id || BENS_NEW, consId = () => D.cons?.id || CONS_NEW;
  // as opções de cômodo de um item: os cômodos e, no fim, Bens e Consumíveis
  const roomOptions = (sel) => [...D.rooms, ...(bensOn() ? [D.bens || { id: BENS_NEW, name: "Bens" }] : []), ...(consOn() ? [D.cons || { id: CONS_NEW, name: "Consumíveis" }] : [])]
    .map((r) => `<option value="${esc(r.id)}"${r.id === sel ? " selected" : ""}>${esc(r.name)}</option>`).join("");
  async function realRoom(rid) { // "@bens" ou "@consumiveis": cria a área (uma vez) e devolve o id dela
    if (rid !== BENS_NEW && rid !== CONS_NEW) return rid;
    const res = await API.post("api/rooms", { kind: rid.slice(1) });
    setRev(res.rev); S.rooms = res.rooms; if (res.cats) { S.cats = res.cats; applyCats(res.cats); } derive();
    return res.room.id;
  }
  const tagOf = (it) => `${D.roomById.get(it.room)?.code || "ITM"}-${String(it.seq || 0).padStart(3, "0")}`;
  const nomesDeAntes = (it) => [...new Set((it.joined || []).map((x) => x.name))].filter((n) => n && norm(n) !== norm(it.name)); // 1.224.0: os dos que entraram nele no Juntar
  const zonesOf = (rid) => [...new Set((D.byRoom.get(rid) || []).map((i) => i.zone).filter(Boolean))];
  const lastRoom = () => { const r = LS.get("lastRoom", null); return D.rooms.some((x) => x.id === r) ? r : D.rooms[0]?.id || ""; };
  function upsertItem(it) { const i = S.items.findIndex((x) => x.id === it.id); if (i >= 0) S.items[i] = it; else S.items.push(it); }
  function removeItem(id) { S.items = S.items.filter((x) => x.id !== id); }
  function upsertRoom(r) { const i = S.rooms.findIndex((x) => x.id === r.id); if (i >= 0) S.rooms[i] = r; else S.rooms.push(r); }
  const setRev = (rev) => { if (rev) S.rev = rev; };

  // ------------------------------------------------------------------ API
  /* 1.216.0 (a revisão final dos 8 apps): o que houve e o que fazer, com as mesmas palavras em todos. Onde a tela não
     carregou, só o começo (o curto), com o Tentar de novo embaixo (o naoVeio); na volta, ela carrega sozinha (o conferirVolta) */
  const FORA_DO_AR = { rede: ["Sem conexão com o Home Assistant.", "Tente de novo."], app: ["O InventarIA não respondeu.", "Espere um pouco e tente de novo."] };
  const foraDoAr = (k, status) => Object.assign(new Error(FORA_DO_AR[k].join(" ")), { status, semRede: true, curto: FORA_DO_AR[k][0] });
  const naoVeio = (e, attr = 'data-act="de-novo"') => `<div class="nao-veio" role="status"${e.semRede ? " data-volta" : ""}><p class="muted">${esc(e.curto || e.message)}</p><button type="button" class="btn" ${attr}>${ic("refresh")}Tentar de novo</button></div>`;
  const deNovo = (b) => { b.disabled = true; b.innerHTML = `<span class="spin"></span>Carregando`; };
  const naoCarregou = (e, ...quais) => quais.forEach((k) => $$(`#view [data-slot="${k}"]`).forEach((el) => { el.innerHTML = naoVeio(e); }));
  const API = {
    async req(method, path, body) {
      if (window.INV_BACKEND) return window.INV_BACKEND(method, path, body);
      let res;
      try {
        res = await fetch(path, {
          method, cache: "no-store", credentials: "same-origin",
          headers: body !== undefined ? { "Content-Type": "application/json" } : undefined,
          body: body !== undefined ? JSON.stringify(body) : undefined,
        });
      } catch {
        throw foraDoAr("rede", 0);
      }
      let data = null;
      if ((res.headers.get("content-type") || "").includes("json")) { try { data = await res.json(); } catch { data = null; } }
      if (!res.ok) {
        if (!(data && data.error) && [502, 503, 504].includes(res.status)) throw foraDoAr("app", res.status); // o app reiniciando
        const msg = data?.error || (res.status === 401 || res.status === 403
          ? "A sessão do Home Assistant expirou. Recarregue a página." : `Erro ${res.status} no servidor.`);
        throw Object.assign(new Error(msg), { status: res.status, data });
      }
      if (data === null) throw foraDoAr("app", res.status); // uma página no lugar dos dados: o app reiniciando
      if (data.tirei) toast(data.tirei, { ms: 7000 }); // 1.216.0: «Tirei o IMEI do nome.», venha de que tela vier
      return data;
    },
    async raw(method, path, blob) {
      if (window.INV_BACKEND) return window.INV_BACKEND(method, path, blob);
      let res;
      try {
        res = await fetch(path, { method, body: blob, cache: "no-store", credentials: "same-origin", headers: { "Content-Type": "application/octet-stream" } });
      } catch {
        throw Object.assign(new Error("A conexão caiu durante o envio."), { status: 0 });
      }
      let data = null;
      try { data = await res.json(); } catch { data = null; }
      if (!res.ok) throw Object.assign(new Error(data?.error || `Erro ${res.status} no envio.`), { status: res.status, data });
      return data;
    },
    get: (p) => API.req("GET", p),
    post: (p, b = {}) => API.req("POST", p, b),
    put: (p, b = {}) => API.req("PUT", p, b),
    del: (p) => API.req("DELETE", p),
  };

  async function loadData() {
    const desde = Date.now(), d = await API.get("api/data");
    Object.assign(S, {
      rooms: d.rooms || [], items: d.items || [], rev: d.rev || 0, updatedAt: d.updatedAt, user: d.user || null,
      version: d.version || "", features: d.features || {}, settings: d.settings || {}, loaded: true, error: null, stale: false,
      correriaUso: d.correria_uso || null, busca: d.busca || null, gerencia: d.gerencia || null, resolvia: d.resolvia === true, resolviaTela: d.resolvia_tela || null, cronologiaTela: d.cronologia_tela || null, economia: d.economia === true,
      memoria: d.memoria === true, memoriaPainel: d.memoria_painel || null, memoriaTela: d.memoria_tela || null, atalho: d.atalho || null,
      sold: d.sold || [], gerenciaRecebe: d.gerencia_recebe === true, // 1.115.0: Vendas
      motivos: d.motivos || {}, // 1.179.5: por que o que depende de outro app não aparece (valor_hoje, receber, compras)
      notebook: d.notebook || { conectado: false, envios: {} }, // 1.180.0: o Mandar ao Gemini Notebook dos anexos
      odiados: Array.isArray(d.odiados) ? d.odiados : [], // 1.178.0: as marcas e os produtos odiados
      amados: Array.isArray(d.amados) ? d.amados : [], // 1.179.3: e os amados de fora do inventário (do EconomIA)
      naoAbriu: d.nao_abriu === true, voltou: d.voltou || "", // 1.216.0: o arquivo dos dados que estragou
      lentNames: Array.isArray(d.lentNames) ? d.lentNames : [], // 1.224.0: os últimos nomes do Emprestado para
      apis: d.apis || null, // 1.226.0: as chaves do SerpApi e do Google Cloud Vision (antes, a tela só sabia delas depois de abrir as Integrações)
    });
    applyCats(d.cats, d.consCats || null);
    derive();
    usaLista(d.na_lista, desde, d.na_lista_todos); // 1.215.0: quem já está na lista de compras, do que o EconomIA disse por último
    usaPend("novas", d.novas, desde); // e as novidades que ninguém leu
    usaPend("notas", d.notas, desde); // e as notas fiscais por lançar
    syncLook();
  }

  // ------------------------------------------------------------------ avisos
  function toastBox() {
    let box = document.getElementById("toasts");
    if (!box) {
      box = document.createElement("div");
      box.className = "toasts"; box.id = "toasts";
      box.setAttribute("role", "status"); box.setAttribute("aria-live", "polite");
      document.body.append(box);
    }
    return box;
  }
  function toast(msg, opts = {}) {
    const box = toastBox();
    const el = document.createElement("div");
    el.className = "toast" + (opts.error ? " err" : "");
    el.innerHTML = `<span class="tmsg">${esc(msg)}</span>${opts.action ? `<button type="button">${ic(opts.icon || "back", "sm")}${esc(opts.action)}</button>` : ""}`;
    let done = false;
    const close = () => { if (!done) { done = true; el.remove(); } };
    if (opts.action) el.querySelector("button").addEventListener("click", () => { close(); opts.onAction && opts.onAction(); });
    box.append(el);
    while (box.children.length > 3) box.firstElementChild.remove();
    showToasts();
    setTimeout(close, opts.ms || (opts.action ? 8000 : 3800));
    return close;
  }
  const fail = (e) => toast(e?.message || String(e), { error: true, ms: 7000 });
  // 1.223.0: quem rola numa janela: o miolo ou, na tela baixa (o teclado aberto), a janela inteira, com o pé junto (o style.css)
  const rolaDaJanela = (dlg) => { const d = $(".dlg", dlg); return d && /auto|scroll/.test(getComputedStyle(d).overflowY) ? d : $(".dlg-b", dlg); };
  function showToasts() {
    // Janelas abertas ficam numa camada acima da página; os avisos vão para dentro da janela de cima
    // para aparecer (e o botão "Desfazer" funcionar) mesmo com o editor aberto.
    const box = toastBox();
    const host = (stack.length && stack[stack.length - 1].dlg) || document.body;
    if (box.parentElement !== host) host.append(box);
  }

  // ------------------------------------------------------------------ janelas (dialog) com botão voltar do celular
  const stack = [];
  // 1.61.2 (padrão da família): numa janela, cada campo de escolhas (.field.dobravel) fecha e abre num toque no título,
  // com a seta; fechado, só o título. O aparelho lembra os fechados (inv:campos), pelo título.
  const camposFechados = () => new Set(LS.get("campos", []));
  // e o título de cada campo com o ícone pelas palavras dele, quando não traz o seu (o padrão da família)
  const ICONE_CAMPO = [[/^Fotos/, "image"], [/^Nome|^Tarefa|^Título/, "edit"], [/^Detalhes|^Observa/, "report"], [/^Tipo|^Categoria/, "grid"],
    [/^Cômodo|^Onde/, "rooms"], [/^Zona/, "pin"], [/^Quantidade/, "layers"], [/^Duração/, "clock"], [/^Valor|^Preço/, "wallet"], [/^Código/, "tag"], [/^Lista/, "checks"],
    [/^Prazo|^Data|^Quando|^Garantia|^Validade|^Desde/, "calendar"], [/^Hor/, "clock"], [/^Cor/, "palette"], [/^Mensagem|^Texto/, "chat"], [/^Link|^Endereço|^Página/, "external"],
    [/^Quem|^Pessoa|^Emprestado/, "user"], [/^Ícone/, "spark"], [/^Opções/, "toggle"],
    // 1.216.0 (a revisão da primeira versão): o lápis é só de um nome; cada campo, com o ícone do assunto dele
    [/^Quanto\b|^Unidade/, "clock"], [/^No lugar/, "swap"], [/^Conta|^Lançar/, "wallet"], [/^Cartão|^Parcelas/, "receipt"], [/^Percentual/, "sliders"],
    [/^À venda|^Marca|^Modelo/, "tag"], [/^Gosto/, "heart"], [/^Por quê|^O que é|^Descrição/, "report"], [/^Tabela FIPE/, "car"], [/^Dica/, "spark"], [/^Legenda/, "image"]];
  const iconeCampo = (t) => (ICONE_CAMPO.find(([re]) => re.test(t)) || [0, "edit"])[1];
  // 1.215.0 (o dono: "os nomes principais de algo nunca podem ser retraidos, pois eles são o minimo básico, revisar em todos os
  // APPS"): o nome do que se cria ou se edita fica fora das três regras de baixo, mesmo com escolhas ou um texto longo no campo
  const nomePrincipal = (l, campo) => /^(nome|item|t[ií]tulo|tarefa|o que foi|descri[cç][aã]o)\b/i.test(l.textContent.trim()) || /-(name|nome)$/.test((campo && campo.id) || "");
  // 1.215.0 (o dono, com o Pular feriados do CronologIA: "deve ser retraivel, colocar em um retraivel Opções no final da tela"): as
  // chaves de uma janela que não são de um campo ficam no campo Opções, o último antes dos botões do pé; fechado, o nome das ligadas
  const campoOpcoes = (...chaves) => { const l = chaves.filter(Boolean); return l.length ? `<div class="field dobravel" data-f="opcoes" data-vazio="Nenhuma"><span class="lbl">Opções</span>${l.join("")}</div>` : ""; };
  function iconesCampos(root) {
    for (const l of root.querySelectorAll(".field > label:not(.sr):not(.switch):not(.chip), .field > .lbl")) {
      if (l.querySelector("svg, input") || !l.textContent.trim()) continue; // 1.215.0: uma chave dentro do campo não é o título dele
      l.insertAdjacentHTML("afterbegin", oti(iconeCampo(l.textContent.trim())));
    }
    // os campos de escolhas (as fotos, as listas, o prazo) fecham pelo título
    for (const f of root.querySelectorAll(".field")) {
      const l = f.querySelector(":scope > .lbl");
      // 1.105.0: e as opções lado a lado (o Tipo de um bem: Imóvel, Veículo, Outro)
      // 1.105.1 (o dono: "quantidade e valor deve ficar em um retrair só"): e o bloco da Quantidade e do Valor total
      // 1.150.3 (o dono, na janela da categoria: "e ter a opção de abrir tudo e de retrair"): e a Cor (as amostras)
      // 1.165.0 (o dono, no Substituir: "opção de retrair tudo aqui"): e o Trazer de mensagem ou foto (.imp-tiles)
      if (l && !nomePrincipal(l) && f.querySelector(":scope > .phs, :scope > .chips, :scope > .pick-grid, :scope > .seg, :scope > .row3, :scope > .swatches, :scope > .imp-tiles, :scope > [data-slot='rphotos']")) f.classList.add("dobravel");
    }
    // 1.83.0 (como nos outros apps): na janela do item, o texto longo e as caixas de seleção também fecham pelo título
    for (const f of root.querySelectorAll("form[data-ed-form] .form > .field, form[data-ed-form] .form > .row2 > .field")) {
      const l = f.querySelector(":scope > label:not(.sr)");
      const campo = f.querySelector(":scope > textarea.textarea, :scope > select");
      if (l && campo && !nomePrincipal(l, campo)) { l.classList.add("lbl"); f.classList.add("dobravel"); }
    }
    // 1.129.0 (o dono, no Pôr à venda: "Cadê as opções de retrair?"): em toda janela, cada campo de uma linha só (o texto, o
    // valor, a caixa de seleção) também fecha pelo título; o nome do que se cria (Nome, Item, Título, Tarefa) não fecha
    for (const f of root.querySelectorAll(".dlg-b .form > .field")) {
      if (f.classList.contains("dobravel") || f.hasAttribute("data-sem-dobra")) continue;
      const l = f.querySelector(":scope > label:not(.sr):not(.switch):not(.chip)");
      const campo = f.querySelector(":scope > textarea, :scope > select, :scope > .money, :scope > input.input:not([type='search'])");
      if (!l || !campo || !l.textContent.trim()) continue;
      if (nomePrincipal(l, campo)) continue;
      l.classList.add("lbl"); f.classList.add("dobravel");
    }

  }
  function dobrarCampos(root) {
    const shut = camposFechados();
    for (const f of root.querySelectorAll(".field.dobravel")) {
      const l = f.querySelector(":scope > .lbl, :scope > label");
      if (!l) continue;
      const k = l.textContent.trim();
      // 1.100.0: a Observação (data-lembra="nao") começa fechada quando vazia e aberta com texto, sem guardar no aparelho
      if (f.dataset.lembra !== "nao") f.classList.toggle("shut", shut.has(k));
      else if (f.dataset.lembraFeito) continue;
      else f.dataset.lembraFeito = "1";
      l.setAttribute("role", "button");
      l.tabIndex = -1; // 1.122.0: os títulos que fecham ficam fora do Tab
      l.setAttribute("aria-expanded", f.classList.contains("shut") ? "false" : "true");
    }
    valoresCampos(root);
    linhasFixas(root);
  }
  // 1.165.0 (padrão do GerencIA): numa janela, os campos que nunca retraem (como Nome) entre campos que retraem ganham a linha fina acima (.fixo-ini) e abaixo (.fixo-fim)
  function linhasFixas(root) {
    const forms = root.matches && root.matches(".dlg-b .form") ? [root] : [...root.querySelectorAll(".dlg-b .form")];
    for (const form of forms) {
      const filhos = [...form.children].filter((e) => !e.matches("datalist, .dobrar-linha, script, template, .formerr") && !e.hidden && getComputedStyle(e).display !== "none");
      for (const e of filhos) e.classList.remove("fixo-ini", "fixo-fim");
      const dobra = (e) => e.classList.contains("dobravel");
      const borda = (e, lado) => parseFloat(getComputedStyle(e)[lado]) > 0;
      filhos.forEach((e, i) => {
        if (dobra(e) || !e.matches(".field")) return;
        let a = i, z = i;
        while (a > 0 && !dobra(filhos[a - 1])) a--;
        while (z < filhos.length - 1 && !dobra(filhos[z + 1])) z++;
        if (a > 0 && dobra(filhos[a - 1]) && !borda(filhos[a - 1], "borderBottomWidth")) filhos[a].classList.add("fixo-ini");
        if (z < filhos.length - 1 && dobra(filhos[z + 1]) && !borda(filhos[z + 1], "borderTopWidth")) filhos[z].classList.add("fixo-fim");
      });
    }
  }
  // 1.104.0 (o dono: "esse adicionar com essas opçõezinhas de retrair tem que mostrar o que foi selecionado do ladinho"):
  // fechado, o escolhido ou o escrito vem ao lado do título (o data-val do título, que o CSS desenha), como nos outros apps
  const SUB_CAMPO = "small, .sub, .badge, .count, .ajuda";
  const textoBotao = (b) => [...b.childNodes].filter((n) => n.nodeType === 3 || (n.nodeType === 1 && !n.matches(SUB_CAMPO) && n.tagName !== "svg"))
    .map((n) => n.textContent).join(" ").replace(/\s+/g, " ").trim();
  function valorCampo(f) {
    if (f.dataset.valFixo) return f.dataset.valFixo;  // 1.214.0: o campo diz o que mostrar fechado (o Ignorados: quantos)
    // o bloco com dois campos lado a lado (Valores: a quantidade e o valor): o de cada um, separados
    const lado = [...f.querySelectorAll(":scope > .row3 > .field")];
    if (lado.length) return lado.map(valorCampo).filter(Boolean).join(" · ");
    const meu = (el) => el.closest(".field") === f && !el.closest(".lbl");
    const marcados = [...f.querySelectorAll(".on, .sel, [aria-pressed='true'], [aria-checked='true']")]
      .filter((b) => meu(b) && b.matches("button, .chip, .pk, [role='radio'], [role='checkbox']"))
      .map((b) => textoBotao(b) || b.getAttribute("title") || b.getAttribute("aria-label") || "").filter(Boolean);
    // 1.105.0: as escolhas que são um rádio dentro do chip (a Duração estimada); a Outra diz o número e a unidade
    const outra = () => [...f.querySelectorAll(".sub-box input, .sub-box select")]
      .map((c) => (c.tagName === "SELECT" ? (c.selectedOptions[0] || {}).textContent || "" : c.value || "").trim()).filter(Boolean).join(" ");
    for (const c of f.querySelectorAll("input[type='radio']:checked, input[type='checkbox']:checked")) {
      if (!meu(c) || !c.closest("label")) continue;
      const l = c.closest("label");
      marcados.push(c.value === "outra" && outra() ? outra() : ($("b", l) || {}).textContent || textoBotao(l)); // 1.215.0: a chave com uma frase embaixo, só o nome
    }
    // 1.169.0: o campo pode dizer mais do que o escolhido (o Como ajustar da duração: «Total · até 11/12»), no data-val-mais
    if (marcados.length) return [[...new Set(marcados.filter(Boolean))].join(", "), f.dataset.valMais || ""].filter(Boolean).join(" · ");
    const fotos = [...f.querySelectorAll(".phs img, [data-slot='rphotos'] img")].filter(meu).length;
    if (fotos) return fotos === 1 ? "1 foto" : `${fotos} fotos`;
    const escrito = [...f.querySelectorAll("textarea, input:not([type='checkbox']):not([type='radio']):not([type='file']):not([type='hidden']), select")]
      .filter(meu)
      .map((c) => (c.tagName === "SELECT" ? (c.value ? (c.selectedOptions[0] || {}).textContent || "" : "") : (c.value || "").split("\n")[0]).replace(/\s+/g, " ").trim())
      .filter(Boolean).join(" ");
    // o valor em reais diz que é em reais
    return escrito && f.querySelector(".money") ? RS + escrito : escrito;
  }
  const CAMPO_FEM = /^(fotos?|categoria|observaç|zona|dica|nota|cor\b|duraç|marca|loja|data|garantia)/i;
  // 1.113.0: a Garantia até (os itens da casa e os bens): guardada AAAA-MM-DD, escrita DD/MM/AAAA
  const garBr = (iso) => { const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(iso || "")); return m ? `${m[3]}/${m[2]}/${m[1]}` : ""; };
  // "" sem nada; null numa data que não existe
  function garIso(br) {
    const t = String(br || "").trim();
    if (!t) return "";
    const m = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(t);
    if (!m) return null;
    const d = new Date(+m[3], +m[2] - 1, +m[1]);
    return d.getFullYear() === +m[3] && d.getMonth() === +m[2] - 1 && d.getDate() === +m[1] && +m[3] >= 2000 && +m[3] <= 2100 ? `${m[3]}-${m[2]}-${m[1]}` : null;
  }
  // quantos dias faltam para a garantia acabar (negativo: acabou); null sem garantia
  function garDias(it) {
    if (!garOn()) return null;
    const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String((it && it.warranty) || ""));
    if (!m) return null;
    const h = new Date();
    return Math.round((new Date(+m[1], +m[2] - 1, +m[3]) - new Date(h.getFullYear(), h.getMonth(), h.getDate())) / 864e5);
  }
  const garTxt = (it) => { const n = garDias(it); return n == null ? "" : garBr(it.warranty) + (n < 0 ? " · acabou" : n === 0 ? " · acaba hoje" : n <= 60 ? ` · ${n === 1 ? "falta 1 dia" : `faltam ${n} dias`}` : ""); };
  function valoresCampos(root) {
    for (const f of root.querySelectorAll(".field.dobravel")) {
      const l = f.querySelector(":scope > .lbl");
      if (!l) continue;
      // 1.110.3 (o dono: "quando retraído sem selecionar nada deve estar como nenhum… em todos os apps"): sem nada, «Nenhum»
      // (ou «Nenhuma», de uma palavra feminina; o campo pode dizer outra coisa no data-vazio)
      const t = l.textContent.trim();
      let v = valorCampo(f) || f.dataset.vazio || (/^categoria/i.test(t) ? "Sem categoria" : CAMPO_FEM.test(t) ? "Nenhuma" : "Nenhum");
      if (v.length > 48) v = v.slice(0, 47) + "…";
      if (l.getAttribute("data-val") !== v) l.setAttribute("data-val", v);
    }
  }
  function alternarCampo(l) {
    const f = l.closest(".field");
    if (f && f.dataset.lembra === "nao") {
      f.classList.toggle("shut");
      l.setAttribute("aria-expanded", f.classList.contains("shut") ? "false" : "true");
      if (!f.classList.contains("shut")) $("textarea, input", f)?.focus();
      valoresCampos(f);
      return;
    }
    const k = l.textContent.trim(), shut = camposFechados();
    if (shut.has(k)) shut.delete(k); else shut.add(k);
    LS.set("campos", [...shut]);
    dobrarCampos(l.closest("dialog") || document);
  }
  /** 1.172.0: uma janela «modal» com dois campos ou mais (fora a Conversa, o quadro do ResolvIA e a pergunta de sair). */
  function janelaLarga(dlg) {
    return dlg.classList.contains("modal") && !/\b(chat|rv-quadro|sair|curta)\b/.test(dlg.className) && dlg.querySelectorAll(".field").length >= 2;
  }

  function openDialog({ cls = "modal", html, routed = false, guard = null, onClose = null, label = "", over = null, backOver = null }) {
    const dlg = document.createElement("dialog");
    dlg.className = cls;
    dlg.setAttribute("closedby", "any");
    if (label) dlg.setAttribute("aria-label", label);
    dlg.innerHTML = html;
    iconesCampos(dlg);
    dobrarCampos(dlg);
    // 1.172.0 (o dono: "essas telas de adicionar de todos os apps poderiam ter largura pelo menos o dobro maior"; o
    // PADROES.md, «Janelas largas»): a janela de adicionar ou de editar (dois campos ou mais) vai até 1280 px no
    // computador; as confirmações, as escolhas curtas, a Conversa e o quadro do ResolvIA ficam com a largura delas
    dlg.classList.toggle("larga", /\blarga\b/.test(cls) || janelaLarga(dlg));  // 1.205.0: ou a janela que já pede (a Nota fiscal)
    dlg.addEventListener("click", (e) => { const l = e.target.closest(".field.dobravel > .lbl"); if (l) { if (l.tagName === "LABEL") e.preventDefault(); alternarCampo(l); } });
    dlg.addEventListener("keydown", (e) => { const l = (e.key === "Enter" || e.key === " ") && e.target.closest(".field.dobravel > .lbl"); if (l) { e.preventDefault(); alternarCampo(l); } });
    // what a closed field shows follows what is chosen or written (also by the AI filling the form)
    let vez = 0;
    const seguir = () => { if (!vez) vez = requestAnimationFrame(() => { vez = 0; valoresCampos(dlg); }); };
    for (const ev of ["click", "input"]) dlg.addEventListener(ev, seguir);
    dlg.addEventListener("change", seguir);
    document.body.append(dlg);
    const entry = { dlg, routed, guard, onClose, over, backOver, closing: false, awaitingPop: false };
    stack.push(entry);
    if (!routed && herdar && history.state && history.state.invModal === stack.length) {
      // 1.211.0: a janela que abre no lugar de outra (finalizeTroca) fica com a entrada dela, posta num toque
      herdar = false;
      try { history.replaceState({ invModal: stack.length }, ""); entry.pushed = true; } catch { entry.pushed = false; }
    } else if (!routed) { try { history.pushState({ invModal: stack.length }, ""); entry.pushed = true; } catch { entry.pushed = false; } }
    dlg.addEventListener("cancel", (e) => { if (e.target !== dlg) return; e.preventDefault(); requestClose(entry); });
    dlg.addEventListener("close", () => {
      // fechada pelo navegador (ex.: Esc duas vezes seguidas no Chrome): limpa o que ficou para trás
      if (!stack.includes(entry)) return;
      stack.splice(stack.indexOf(entry), 1);
      const box = $("#toasts");
      if (box && dlg.contains(box)) ((stack.length && stack[stack.length - 1].dlg) || document.body).append(box);
      dlg.remove();
      entry.onClose && entry.onClose();
      if (entry.routed) { entry.onRouteClose && entry.onRouteClose(); }
      else if (entry.pushed && !entry.awaitingPop && history.state && history.state.invModal) { ignorePops++; history.back(); }
    });
    if (!("closedBy" in HTMLDialogElement.prototype)) {
      dlg.addEventListener("pointerdown", (e) => { entry.downOnBackdrop = e.target === dlg; });
      dlg.addEventListener("click", (e) => { if (e.target === dlg && entry.downOnBackdrop) requestClose(entry); });
    }
    entry.opener = document.activeElement && document.activeElement !== document.body ? document.activeElement : null; // antes de abrir: depois, o foco já está na janela
    entry.openerKey = openerKey(entry.opener);
    entry.openerSec = entry.opener && entry.opener.closest("#view section[id]")?.id;
    dlg.showModal();
    showToasts(); // os avisos (com o Desfazer) vão para a janela nova, à mão
    return entry;
  }
  // a janela fecha depois de a tela ser redesenhada: o foco volta para o botão equivalente, não para o começo da página
  function openerKey(el) {
    if (!el || !el.dataset || !el.dataset.act) return "";
    const q = (k) => (el.dataset[k] ? `[data-${k}="${CSS.escape(el.dataset[k])}"]` : "");
    return `[data-act="${CSS.escape(el.dataset.act)}"]${q("room")}${q("id")}`;
  }
  function focusBack(entry) {
    setTimeout(() => {
      if (stack.length) return;
      const a = document.activeElement;
      if (a && a !== document.body && a.isConnected) return;
      const el = (entry.opener && entry.opener.isConnected ? entry.opener : entry.openerKey ? $(entry.openerKey) : null)
        || (entry.openerSec && $(`#${CSS.escape(entry.openerSec)} li :is(button, a)`)); // 1.215.0: a linha saiu (foi lida): a primeira do cartão
      if (el) try { el.focus({ preventScroll: true }); } catch { /* ok */ }
    }, 0);
  }
  async function requestClose(entry, { force = false } = {}) {
    if (entry.closing || !stack.includes(entry)) return;
    if (!force && entry.guard) {
      entry.closing = true;
      let ok = false;
      try { ok = await entry.guard(); } finally { entry.closing = false; }
      if (!ok) return;
    }
    entry.closing = true;
    if (entry.routed) { entry.onRouteClose && entry.onRouteClose(); return; }
    if (entry.pushed && !entry.jaSaiu && history.state && history.state.invModal) {
      entry.awaitingPop = true;
      // a entrada do microfone ou do menu do clipe (ovSync) sai junto
      if (entry.ov) { entry.ov = false; history.go(-2); } else history.back();
      // se o navegador não devolver o "voltar" (navegação concorrente), fecha mesmo assim
      setTimeout(() => { if (stack.includes(entry)) finalize(entry); }, 700);
    } else finalize(entry);
  }
  function finalize(entry) {
    const i = stack.indexOf(entry);
    if (i >= 0) stack.splice(i, 1);
    const box = $("#toasts");
    if (box && entry.dlg.contains(box)) ((stack.length && stack[stack.length - 1].dlg) || document.body).append(box);
    try { entry.dlg.close(); } catch { /* já fechado */ }
    entry.dlg.remove();
    entry.onClose && entry.onClose();
    focusBack(entry);
  }
  let ignorePops = 0;
  let herdar = false; // 1.211.0: a próxima janela herda a entrada do histórico (finalizeTroca)
  window.addEventListener("popstate", () => {
    if (JANELA) return; // 1.141.0: o popstate de mentira é só da caixa de seleção
    if (ignorePops > 0) { ignorePops--; return; }
    const top = stack[stack.length - 1];
    // 1.130.0 (o dono: "O voltar deve fechar a tela"): com a pergunta de salvar aberta (ela não tem entrada), o Voltar fecha a
    // janela sem salvar; a entrada dela já saiu
    if (top && top.pergunta) {
      const baixo = stack[stack.length - 2];
      if (baixo) baixo.jaSaiu = true;
      top.responder("descartar");
      return;
    }
    if (!top || top.routed) return;
    if (top.awaitingPop) { finalize(top); return; }
    // 1.120.2 (o PADROES.md; o dono: "se eu clico em voltar enquanto está gravando não deve sair do app, só deve parar de
    // gravar"): saiu a entrada do microfone ou do menu do clipe (ovSync): só para a gravação ou fecha o menu
    if (top.ov && !(history.state && history.state.invOv === stack.length)) {
      top.ov = false;
      top.backOver && top.backOver();
      // o Chrome pode pular também a entrada da janela (posta no mesmo toque): aí a janela fecha junto
      if (!(history.state && history.state.invModal >= stack.length)) finalize(top);
      return;
    }
    // a janela com guard: o Voltar volta para a entrada dela (history.forward(), sem entrada nova) e pergunta
    // 1.141.0: o requestClose espera o forward chegar: antes, sem mudança, a janela fechava ainda na entrada de baixo, o forward
    // chegava depois e a entrada da janela ficava sobrando (o Voltar seguinte não fazia nada)
    if (top.guard) {
      ignorePops++;
      let feito = false;
      const depois = () => { if (feito) return; feito = true; window.removeEventListener("popstate", depois); requestClose(top); };
      window.addEventListener("popstate", depois);
      history.forward();
      setTimeout(depois, 400); // sem o popstate do forward, segue assim mesmo
      return;
    }
    finalize(top);
  });
  const topEntry = () => stack[stack.length - 1];
  /* 1.120.3 (o dono: "na primeira vez que eu clico em voltar até funciona, na segunda ele sai"): o que abre por cima de uma
     janela (o microfone, o menu do clipe, as perguntas prontas) ganha uma entrada no histórico quando abre, no toque, e a
     perde quando fecha pelo botão. Pôr a entrada depois do Voltar não serve: o Chrome pula a entrada posta sem um toque, e
     o Voltar seguinte sairia do app. A janela diz o que está aberto (over) e chama isto a cada mudança. */
  function ovSync() {
    const top = stack[stack.length - 1];
    if (!top || top.routed || !top.over || !top.pushed || top.closing || top.awaitingPop) return;
    const quer = !!top.over();
    if (quer && !top.ov && history.state && history.state.invModal === stack.length && !history.state.invOv) {
      try { history.pushState({ invModal: stack.length, invOv: stack.length }, ""); top.ov = true; } catch { /* ok */ }
    } else if (!quer && top.ov) {
      top.ov = false;
      if (history.state && history.state.invOv === stack.length) { ignorePops++; history.back(); }
    }
  }

  // ------------------------------------------------------------------ sugestões no visual do app
  // No lugar da lista do celular (<datalist>, que no Android abre fora do padrão), como no GerencIA: o campo com
  // data-sug="<id do datalist>" mostra logo abaixo, dentro da janela, até 6 sugestões que combinam com o que foi
  // digitado (sem acento); ao entrar num campo que já tem uma delas, as outras. Tocar numa preenche o campo (com os
  // eventos input e change de sempre); sair do campo, Esc ou escolher fecha. No teclado, as setas marcam uma e o Enter escolhe.
  let SUG = null; // {inp, box, at, press}
  function sugClose() { if (SUG) { SUG.box.remove(); SUG = null; } }
  function sugShow(inp, entering = false) {
    const dl = document.getElementById(inp.dataset.sug), cur = norm(inp.value.trim());
    const all = dl ? [...new Set([...dl.options].map((o) => o.value))].filter(Boolean) : [];
    const q = entering && all.some((v) => norm(v) === cur) ? "" : cur;
    const ops = all.filter((v) => norm(v) !== cur && (!q || norm(v).includes(q))).slice(0, 6);
    if (!ops.length) { sugClose(); return; }
    const fresh = !SUG || SUG.inp !== inp || !SUG.box.isConnected;
    if (fresh) {
      sugClose();
      const box = document.createElement("div");
      box.className = "sug-box";
      box.setAttribute("role", "listbox");
      if (inp.id) box.id = `${inp.id}-sug`;
      // embaixo do campo (ou da linha dele, quando o campo divide a linha com outros, como no Catalogar)
      (inp.closest(".frow2") || inp).insertAdjacentElement("afterend", box);
      SUG = { inp, box, at: -1, press: false };
    }
    SUG.at = -1;
    SUG.box.innerHTML = ops.map((v) => `<button type="button" class="sug-op" role="option" tabindex="-1" data-sugv="${esc(v)}">${esc(v)}</button>`).join("");
    if (fresh) requestAnimationFrame(() => { if (SUG && SUG.box.isConnected) SUG.box.scrollIntoView({ block: "nearest" }); });
  }
  function sugPick(b) {
    if (!SUG) return;
    const inp = SUG.inp;
    inp.value = b.dataset.sugv;
    sugClose();
    inp.dispatchEvent(new Event("input", { bubbles: true }));
    inp.dispatchEvent(new Event("change", { bubbles: true }));
    sugClose(); // o input acima mostraria as que ainda combinam: escolher fecha
  }
  const isSug = (t) => t && t.matches && t.matches("input[data-sug]");
  document.addEventListener("focusin", (e) => { if (isSug(e.target)) sugShow(e.target, true); });
  document.addEventListener("input", (e) => { if (isSug(e.target) && document.activeElement === e.target) sugShow(e.target); });
  document.addEventListener("focusout", (e) => {
    if (!SUG || e.target !== SUG.inp) return;
    setTimeout(() => { if (SUG && !SUG.press && document.activeElement !== SUG.inp) sugClose(); }, 150);
  });
  // o toque na sugestão não tira o foco do campo (o teclado do celular fica); arrastar para rolar não escolhe
  document.addEventListener("pointerdown", (e) => {
    const b = e.target.closest && e.target.closest(".sug-op");
    if (!b || !SUG) return;
    e.preventDefault();
    SUG.press = true;
  }, true);
  document.addEventListener("mousedown", (e) => { if (e.target.closest && e.target.closest(".sug-op")) e.preventDefault(); }, true);
  const sugRelease = () => { if (SUG) { SUG.press = false; if (document.activeElement !== SUG.inp) sugClose(); } };
  document.addEventListener("pointercancel", sugRelease, true);
  document.addEventListener("pointerup", () => { if (SUG && SUG.press) setTimeout(sugRelease, 300); }, true); // depois do clique
  document.addEventListener("click", (e) => {
    const b = e.target.closest && e.target.closest(".sug-op");
    if (!b || !SUG || !SUG.box.contains(b)) return;
    e.preventDefault();
    e.stopPropagation();
    sugPick(b);
  }, true);
  document.addEventListener("keydown", (e) => {
    if (!SUG || e.target !== SUG.inp) return;
    const ops = [...SUG.box.querySelectorAll(".sug-op")];
    if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); sugClose(); return; } // só a lista, não a janela
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      SUG.at = Math.max(-1, Math.min(ops.length - 1, SUG.at + (e.key === "ArrowDown" ? 1 : -1)));
      ops.forEach((o, i) => { o.classList.toggle("on", i === SUG.at); o.setAttribute("aria-selected", i === SUG.at ? "true" : "false"); });
      if (ops[SUG.at]) ops[SUG.at].scrollIntoView({ block: "nearest" });
      return;
    }
    if (e.key === "Enter" && ops[SUG.at] && !e.isComposing) { e.preventDefault(); e.stopPropagation(); sugPick(ops[SUG.at]); }
    else if (e.key === "Tab") sugClose();
  }, true);

  // o pé da janela de uma pesquisa da IA: perguntar outra vez, apagar o que foi achado e abrir a ficha (os dois primeiros, com resposta)
  const pePesq = (ultimo = `<button type="button" class="btn primary" data-item>${ic("external")}Ver item</button>`) =>
    `<div class="dlg-f news-f"><button type="button" class="btn" data-again hidden>${ic("refresh")}Buscar de novo</button>
          <button type="button" class="btn danger" data-apagar hidden>${ic("trash")}Apagar</button>${ultimo}</div>`;
  function confirmBox({ title, body = "", ok = "Confirmar", cancel = "Cancelar", danger = false }) {
    return new Promise((resolve) => {
      let answer = false;
      const entry = openDialog({
        cls: "modal narrow", label: title,
        html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT(danger ? "trash" : "info", `${esc(title)}`)}</h2></div>
          ${body ? `<div class="dlg-b"><p style="margin:0">${body}</p></div>` : ""}
          <div class="dlg-f"><button type="button" class="btn" data-r="0">${ic("close")}${esc(cancel)}</button>
          <button type="button" class="btn ${danger ? "danger" : "primary"}" data-r="1">${ic(danger ? "trash" : "check")}${esc(ok)}</button></div></div>`,
        onClose: () => resolve(answer),
      });
      entry.dlg.addEventListener("click", (e) => {
        const b = e.target.closest("[data-r]");
        if (!b) return;
        answer = b.dataset.r === "1";
        requestClose(entry, { force: true });
      });
      setTimeout(() => $(`[data-r="${danger ? 0 : 1}"]`, entry.dlg)?.focus(), 30);
    });
  }

  /* 1.121.0 (o PADROES.md, «Mudanças sem salvar»; o dono: "se eu altero algo e clico em fechar ou voltar, deve perguntar
     se quero mesmo descartar sem salvar ou salvar as alterações"): numa janela com Salvar, mudou algo e tocou no X, no
     Cancelar, fora da janela, no Esc ou no Voltar, a pergunta «Salvar as mudanças?», com Descartar (vermelho) e Salvar. A
     pergunta não ocupa uma entrada no histórico: tocar fora dela continua editando; o Voltar de novo fecha sem salvar. Devolve
     "descartar", "salvar" ou "ficar". */
  function perguntaSalvar() {
    return new Promise((resolve) => {
      let answer = "ficar";
      const entry = openDialog({
        cls: "modal narrow sair", label: "Salvar as mudanças?", routed: true,
        html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("info", "Salvar as mudanças?")}</h2></div>
          <div class="dlg-b"><p style="margin:0">Você mudou e ainda não salvou.</p></div>
          <div class="dlg-f"><button type="button" class="btn danger" data-r="descartar">${ic("close")}Descartar</button>
          <button type="button" class="btn primary" data-r="salvar">${ic("check")}Salvar</button></div></div>`,
        onClose: () => resolve(answer),
      });
      entry.pergunta = true;
      entry.responder = (r) => { answer = r; finalize(entry); };
      entry.onRouteClose = () => finalize(entry);
      entry.dlg.addEventListener("click", (e) => {
        const b = e.target.closest("[data-r]");
        if (!b) return;
        answer = b.dataset.r;
        finalize(entry);
      });
    });
  }
  /** O guard de uma janela com Salvar: sem mudança, fecha; com, a pergunta (Salvar chama salvar, que fecha a janela). */
  function guardaPor(mudou, salvar) {
    return async () => {
      if (!mudou()) return true;
      const r = await perguntaSalvar();
      if (r === "descartar") return true;
      if (r === "salvar") salvar();
      return false;
    };
  }
  /** Uma janela de campos simples: mudou é o que está nos campos agora contra o que estava ao abrir; Salvar toca no OK. */
  function guardaCampos(entry, ok = "[data-ok]") {
    const foto = () => JSON.stringify([...entry.dlg.querySelectorAll("input, textarea, select, [aria-pressed], [aria-checked]")].filter((x) => x.type !== "file")
      .map((x) => (x.matches("input, textarea, select") ? (x.type === "checkbox" || x.type === "radio" ? x.checked : x.value) : x.getAttribute("aria-pressed") || x.getAttribute("aria-checked"))));
    const antes = foto();
    entry.guard = guardaPor(() => foto() !== antes, () => { const b = $(ok, entry.dlg); if (b && !b.disabled) b.click(); });
  }

  // ------------------------------------------------------------------ rotas
  function parseHash(h = location.hash) {
    const raw = h.replace(/^#\/?/, "");
    const [path, qs = ""] = raw.split("?");
    const parts = path.split("/").filter(Boolean).map((p) => { try { return decodeURIComponent(p); } catch { return p; } });
    const q = Object.fromEntries(new URLSearchParams(qs));
    switch (parts[0]) {
      case "c": return D && D.bens && parts[1] === D.bens.id ? { name: "bens", q } : D && D.cons && parts[1] === D.cons.id ? { name: "cons", q } : { name: "room", id: parts[1], q, conferir: parts[2] === "conferir" }; // 1.225.0: #/c/<id>/conferir
      case "bens": return bensOn() ? { name: "bens", q } : { name: "menu" }; // bens desligados: o menu Mais
      case "consumiveis": return consOn() ? { name: "cons", q } : { name: "menu" };
      case "vendas": return { name: "vendas", q }; // 1.115.0
      case "amados": return consOn() ? { name: "amados", q } : { name: "menu" }; // 1.178.0
      case "i": return { name: "item", id: parts[1], q };
      case "buscar": return { name: "search", q };
      case "itens": return itensOn() ? { name: "itens", q: { ...q, tipo: "casa" } } : { name: mainTab(), q }; // 1.155.0
      case "relatorio": return { name: "report", q };
      case "comodos": return { name: itensOn() ? "rooms" : mainTab(), q }; // sem os itens da casa, a aba é Bens (ou Consumíveis)
      case "mais": // #/mais é o menu; #/mais/<aba> é o endereço antigo de Configurações (e de Novidades)
        if (!parts[1]) return { name: "menu", q };
        if (parts[1] === "novidades") return aiOn() ? { name: "news", tab: pesqTab("novidades"), q } : { name: "menu", q };
        if (parts[1] === "sobre") return { name: "about", q }; // como no CronologIA (#/mais/sobre)
        return { name: "data", tab: moreTab(parts[1]), q };
      case "config": return { name: "data", tab: moreTab(parts[1]), q };
      case "dados": return { name: "data", tab: "dados", q }; // o endereço antigo dos Dados
      case "novidades": return aiOn() ? { name: "news", tab: pesqTab("novidades"), q } : { name: "menu", q }; // o endereço de antes (e o do aviso no celular)
      case "pesquisas": return pesqOn() ? { name: "news", tab: parts[1] ? pesqTab(parts[1]) : "", q } : { name: "menu", q }; // usa a IA (ou o SerpApi): desligada, fica o menu
      case "categorias": return { name: "cats", q };
      case "graficos": return { name: "charts", q };
      case "sobre": return { name: "about", q };
      default: return { name: "home", q };
    }
  }
  function hashOf(r) {
    switch (r.name) {
      case "room": return `#/c/${encodeURIComponent(r.id)}${r.conferir ? "/conferir" : r.q && r.q.zona ? `?zona=${encodeURIComponent(r.q.zona)}` : ""}`; // 1.226.0: uma zona só
      case "item": return `#/i/${encodeURIComponent(r.id)}`;
      case "search": {
        const q = Object.fromEntries(Object.entries(r.q || {}).filter(([, v]) => v));
        const qs = new URLSearchParams(q).toString();
        return "#/buscar" + (qs ? "?" + qs : "");
      }
      case "itens": { // 1.155.0: o tipo é sempre o dos itens da casa (não vai no endereço)
        const q = Object.fromEntries(Object.entries(r.q || {}).filter(([k, v]) => v && k !== "tipo"));
        const qs = new URLSearchParams(q).toString();
        return "#/itens" + (qs ? "?" + qs : "");
      }
      case "report": return "#/relatorio";
      case "rooms": return "#/comodos";
      case "menu": return "#/mais";
      case "news": return "#/pesquisas" + (r.tab ? `/${r.tab}` : "");
      case "cats": return "#/categorias";
      case "charts": return "#/graficos";
      case "bens": return "#/bens";
      case "cons": return "#/consumiveis";
      case "vendas": return "#/vendas";
      case "amados": return "#/amados";
      case "about": return "#/sobre";
      case "data": { const t = moreTab(r.tab); return t === ALL_TABS[0][0] ? "#/config" : `#/config/${t}`; }
      default: return "#/";
    }
  }
  let base = { name: "home", q: {} };
  let rendered = null;
  let inAppNavs = 0;
  let sheet = null;
  const scrollMemo = new Map();

  function onRoute() {
    if (!S.loaded) return;
    const r = parseHash();
    if (r.name === "item") {
      const it = D.itemById.get(r.id);
      if (!it) {
        if (sheet) finalize(sheet);
        if (!S.naoAbriu) toast("Este item não existe mais.");
        location.replace(rendered ? hashOf(base) : "#/");
        return;
      }
      if (!rendered) { base = isBens(it.room) ? { name: "bens", q: {} } : isCons(it.room) ? { name: "cons", q: {} } : { name: "room", id: it.room, q: {} }; renderView(true); }
      showItemSheet(it);
      return;
    }
    if (IN_MORE.includes(r.name) && location.hash.split("?")[0] !== hashOf(r)) { // endereço antigo: troca pelo de agora
      try { history.replaceState(history.state, "", hashOf(r)); } catch { /* ok */ }
    }
    const hadSheet = !!sheet;
    if (sheet) finalize(sheet);
    if (rendered && rendered === hashOf(r) && (hadSheet || eBusca(r.name))) { base = r; return; }
    if (rendered) scrollMemo.set(rendered, window.scrollY);
    base = r;
    renderView(true);
  }
  function nav(hash) { inAppNavs++; location.hash = hash; }

  // ------------------------------------------------------------------ moldura: lateral, topo, abas
  // 1.136.0 (o dono, com o print da barra lateral: "opção de busca aqui"; "igual do correria e resolvia"): o Procurar dos
  // cômodos, sempre à vista, pelo nome, pelo código e pelos itens de dentro (sem acento nem maiúscula); filtra sem desenhar a barra de novo
  let SIDE_Q = "";
  function filtraSide() {
    const q = dobra(SIDE_Q);
    let n = 0;
    for (const a of $$("#side .side-rooms a.side-room")) {
      const ok = !q || temTudo(a.dataset.busca || "", q);
      a.hidden = !ok;
      n += ok ? 1 : 0;
    }
    const v = $("#side .side-vazio");
    if (v) v.hidden = !q || n > 0;
  }
  /* 1.218.0 (o dono: "os menus dos 8 apps com opção de retrair o menu da direita quando aberto em tela grande"): o botão ao lado do
     nome recolhe a barra para só os ícones das telas, e a tela ganha a largura; o aparelho lembra. O lado-curto do body só vale
     com a barra à vista (style.css) */
  let CURTO = LS.get("ladoCurto", false) === true;
  const vestirLado = () => document.body.classList.toggle("lado-curto", CURTO);
  const dicaLado = (nome) => (CURTO ? ` title="${nome}"` : "");
  const dobraLado = () => { const n = CURTO ? "Abrir o menu" : "Recolher o menu"; return `<button type="button" class="side-dobra" data-act="lado-dobrar" tabindex="-1" aria-label="${n}" title="${n}">${ic(CURTO ? "panel-left-open" : "panel-left-close")}</button>`; };
  function dobrarLado() {
    CURTO = !CURTO;
    LS.set("ladoCurto", CURTO);
    vestirLado(); renderSide(); pintaConta();
    window.dispatchEvent(new Event("resize")); // o mosaico, as abas e os gráficos na largura nova
  }
  vestirLado();
  function renderSide() {
    const el = $("#side");
    const cur = base;
    const cr = (name) => (cur.name === name ? ' aria-current="page"' : "");
    // 1.128.0 (o dono: "Só pressionar Scroll do meio no menu lateral deveria abrir uma nova página"): cada link leva o
    // data-caminho do abanova.js (a rota sem o #), que abre a tela no painel do Home Assistant numa aba nova
    el.innerHTML = `
      <div class="side-alto"><a class="brand" href="#/" tabindex="-1" aria-label="Ir para o Agora" title="Agora">${BRAND}${CURTO ? "" : `<span class="brand-name">Inventar<span>IA</span></span>`}</a>${dobraLado()}</div>
      <nav class="nav" aria-label="Seções">
        <a href="#/"${cr("home")}${dicaLado("Agora")}>${ic("clock")}<span>Agora</span></a>
        <a href="#/buscar"${cr("search")}${dicaLado("Buscar")}>${ic("search")}<span>Buscar</span><kbd>/</kbd></a>
        ${Object.keys(TIPO).filter((k) => ({ itens: itensOn(), bens: bensOn(), cons: consOn() })[k]).map((k) => `<a href="${TIPO[k][0]}"${cr(k)}${dicaLado(TIPO[k][2])}>${ic(TIPO[k][1])}<span>${TIPO[k][2]}</span></a>`).join("")}
        <a href="#/graficos"${cr("charts")}${dicaLado("Gráficos")}>${ic("bars")}<span>Gráficos</span></a>
        <a href="#/relatorio"${cr("report")}${dicaLado("Relatório")}>${ic("relatorio")}<span>Relatório</span></a>
        <a href="#/mais"${inMore(cur.name) && cur.name !== "report" && cur.name !== "charts" && !(cur.name in TIPO) ? ' aria-current="page"' : ""}${dicaLado("Mais")}>${ic("menu")}<span>Mais</span></a>
      </nav>
      ${itensOn() ? `<div class="side-h"><h2>Cômodos</h2><span>${int(D.rooms.length)}</span></div>` : ""}
      ${itensOn() ? `<label class="side-busca">${ic("search", "sm")}<input type="search" id="side-busca" placeholder="Procurar" aria-label="Procurar cômodo" autocomplete="off" enterkeyhint="search" value="${esc(SIDE_Q)}"></label>` : ""}
      <div class="side-rooms" data-resultados${itensOn() ? "" : " hidden"}>
        <p class="side-vazio" hidden>${BUSCA_NADA}</p>
        ${D.rooms.map((r) => `<a class="side-room" data-resultado href="#/c/${encodeURIComponent(r.id)}" data-busca="${esc(dobra(`${r.name} ${r.code} ${D.items.filter((it) => it.room === r.id).map((it) => it.name).join(" ")}`))}"${cur.name === "room" && cur.id === r.id ? ' aria-current="page"' : ""}>
          <span class="mt soft">${esc(r.code)}</span><span class="rn">${pontoRoom(r.id)}${esc(r.name)}</span><span class="rv">${numTxt(Math.round(D.roomTotals.get(r.id) || 0))}</span></a>`).join("")}
        <button type="button" class="side-room" data-act="room-new">${ic("plus", "sm")}<span class="rn">Novo cômodo</span></button>
      </div>
      <div class="side-foot">${PREVIEW ? "Prévia do app do Home Assistant" : `Versão ${esc(S.version)}`}</div>`;
    el.querySelectorAll('a[href^="#/"]').forEach((a) => a.setAttribute("data-caminho", a.getAttribute("href").slice(1)));
    filtraSide();
  }

  function viewTitle(r) {
    if (r.name === "room") return r.conferir ? "Conferir" : zonaDe(r.id, r.q && r.q.zona) || D.roomById.get(r.id)?.name || "Cômodo";
    return { home: "Agora", search: "Buscar", itens: "Itens", rooms: "Cômodos", report: "Relatório", menu: "Mais", bens: "Bens", cons: "Consumíveis", amados: "Gostos", vendas: "Vendas", charts: "Gráficos", news: pesqNome(), cats: "Categorias", data: "Configurações", about: "Sobre" }[r.name] || "InventarIA";
  }
  // Topo de cada tela, igual nos apps da família (EconomIA, ResolvIA): nome do app com "IA" na cor
  // do app, saudação ao usuário do Home Assistant e o título grande da tela.
  // 1.59.1: o título de cada tela com o ícone (o mesmo da linha do Mais ou da aba de baixo), como as seções
  const PAGE_IC = { home: "clock", search: "search", itens: "package", rooms: "rooms", menu: "more", bens: "home", cons: "drop", amados: "heart", vendas: "tag", charts: "bars", news: "spark", cats: "grid", data: "gear", about: "info", report: "relatorio" };
  const TAB_OF = { home: "home", search: "search", itens: "data", rooms: "rooms", room: "rooms", menu: "data", bens: "data", cons: "data", amados: "data", vendas: "data", charts: "data", news: "data", cats: "data", data: "data", report: "data", about: "data" };
  const inMore = (name) => IN_MORE.includes(name) && name !== mainTab(); // a tela do tipo que está na aba não fica embaixo do Mais
  function renderTop() {
    const el = $("#topbar");
    const r = base;
    const first = (S.user || "").trim().split(/\s+/)[0];
    const up = r.name === "room" ? (r.conferir ? [hashOf({ ...r, conferir: false }), esc(D.roomById.get(r.id)?.name || "Cômodo")] : zonaAqui() ? [`#/c/${encodeURIComponent(r.id)}`, esc(D.roomById.get(r.id).name)] : ["#/comodos", "Cômodos"]) : inMore(r.name) && r.name !== "menu" ? ["#/mais", "Mais"] : null;
    // 1.155.0 (o dono: "os relatórios também não mostram o titulo, devem mostrar igual as outras abas"): o Relatório com o
    // título; e (o dono: "pq o gráfico mostra o mais, se ele não veio da sessão mais? veja se tem mais casos assim") o ‹ Mais
    // das telas que a barra lateral do computador abre (os tipos e o Relatório) só no celular (.na-lateral)
    const title = r.name === "room" && !r.conferir ? "" : viewTitle(r), icone = r.conferir ? "conferir" : r.name === "news" && !aiOn() ? "wallet" : PAGE_IC[r.name];
    const naLateral = up && (r.name === "report" || r.name === "charts" || r.name in TIPO);
    const aq = addAqui(r);
    // 1.122.0 (o dono: "pode eliminar para sempre essa linha… ocupa espaço desnecessário, em todos os apps"): sem a linha
    // embaixo do título
    el.innerHTML = `
      <div class="mh-row">
        <p class="eyebrow"><a class="brand-word" href="#/" tabindex="-1" aria-label="Ir para o Agora" title="Agora">${APP_ICON}Inventar<span>IA</span></a>${first ? `<span class="hello"><span class="sep"> · </span>Olá, ${esc(first)}</span>` : ""}</p>
        <div class="top-acts">
        ${aiOn() ? `<button type="button" class="chat-top" data-act="chat" aria-label="Conversar com a IA" title="Conversar">${ic("chat")}<span class="top-lbl">Conversar</span></button>` : ""}
        ${voiceReady() && itensOn() ? `<button type="button" class="mic-top" data-act="voice" aria-label="Falar: adicionar itens falando" title="Falar">${ic("mic")}<span class="top-lbl">Falar</span></button>` : ""}
        ${/* 1.165.0 (o dono: "catalogar itens com IA deve estar dentro do adicionar item"): o Adicionar do alto abre o menu Adicionar (que já traz Adicionar item, Catalogar itens com IA e Falar os itens), como o + da barra */ ""}
        <div class="top-actions">
          <button type="button" class="btn nova wide" data-act="${aq.act}"${aq.kind ? ` data-kind="${aq.kind}"` : ""}${aq.act === "add-menu" && r.name === "room" ? ` data-room="${esc(r.id)}"` : ""} ${addRotulo(aq)}>${ic("plus")}Adicionar</button></div>
        </div>
      </div>
      ${up ? `<a class="uplink${naLateral ? " na-lateral" : ""}" href="${up[0]}">${ic("back", "sm")}${up[1]}</a>` : ""}
      ${title ? `<h1 class="page-title">${icone ? `<span class="sec-ic" aria-hidden="true">${ic(icone)}</span>` : ""}${esc(title)}</h1>` : ""}
`;
    // a 3ª aba é a tela do tipo principal: Cômodos; sem os itens da casa, Bens (ou Consumíveis)
    const mt = mainTab(), tab3 = $('.tabbar [data-tab="rooms"]');
    if (tab3 && tab3.dataset.tipo !== mt) { tab3.dataset.tipo = mt; tab3.href = TIPO[mt][0]; tab3.innerHTML = `${ic(TIPO[mt][1])}${TIPO[mt][2]}`; }
    const cur = r.name === mt ? "rooms" : r.name === "rooms" || (r.name === "room" && mt !== "rooms") ? "data" : TAB_OF[r.name]; // 1.126.0: Cômodos fora da aba fica no Mais
    $$(".tabbar [data-tab]").forEach((a) => {
      if (a.dataset.tab === cur) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
    });
    const add = $(".tabbar .tab-add");
    if (add) { add.setAttribute("aria-label", aq.coisa ? `Adicionar: ${aq.leitor}` : "Adicionar"); add.title = aq.coisa || "Adicionar"; }
  }
  // 1.186.0 (o dono: "na verdade em todos os apps o botão de adicionar lá do topo não pode ficar sendo renomeado, deve sempre
  // se chamar Adicionar"): o botão laranja do alto diz sempre Adicionar, e o + da barra também; o que cada tela cria fica no
  // aria-label («Adicionar: novo cômodo») e no title («Novo cômodo»), como o botaoAdicionar do CorrerIA. A ação é a de cada
  // tela (1.138.1, o PADROES.md: «O Adicionar sabe onde está»): em Categorias, uma categoria; em Cômodos, um cômodo; em
  // Vendas, pôr à venda; em Amados e odiados, amar ou odiar uma marca ou um produto; nas outras, o menu Adicionar
  function addAqui(r = base) {
    const so = (act, coisa, leitor = coisa.toLowerCase(), kind = "") => ({ act, coisa, leitor, kind });
    if (r.name === "cats") return so("cat-new", "Nova categoria", undefined, itensOn() || bensOn() ? "" : "consumiveis");
    if (r.name === "rooms" && itensOn()) return so("room-new", "Novo cômodo");
    if (r.name === "vendas") return so("venda-escolher", "Pôr à venda", "item à venda");
    if (r.name === "amados") return amadosVer() === "odiei" ? so("odiar-nova", "Odiar marca ou produto", "marca ou produto odiado")
      : so("amar-nova", "Amar marca ou produto", "marca ou produto amado"); // 1.186.0: o Amar, o espelho do Odiar
    if (r.name === "bens") return so("add-menu", "Novo bem"); // nos Bens e nos Consumíveis, o menu abre direto o editor
    if (r.name === "cons") return so("add-menu", "Novo consumível");
    return { act: "add-menu", coisa: "", leitor: "", kind: "" };
  }
  const addRotulo = (aq) => (aq.coisa ? `aria-label="Adicionar: ${esc(aq.leitor)}" title="${esc(aq.coisa)}"` : `aria-label="Adicionar" title="Adicionar"`);

  // ------------------------------------------------------------------ renderização das telas
  // 1.61.0 (padrão da família): toda seção (cartão) contrai e expande num toque no cabeçalho, com a seta no canto; o
  // aparelho lembra as que ficaram fechadas (pela seção: o id dela ou o título)
  const foldKey = (sec) => sec.id || ((sec.querySelector(":scope > h2") || {}).textContent || "").trim();
  // 1.182.0: um cartão com data-recolhida (o «Onde está o valor» dos Gráficos) começa fechado; aberto, o aparelho lembra (na
  // mesma lista, pela chave com «:aberta»)
  const fechadaDe = (sec, shut) => (sec.hasAttribute("data-recolhida") ? !shut.has(`${foldKey(sec)}:aberta`) : shut.has(foldKey(sec)));
  function foldPanels() {
    const shut = new Set(LS.get("fechadas", []));
    $$("#view .more-panel > section.panel, #view .mscreen > section.panel, #view .mscreen .chart-pair > section.panel").forEach((sec) => {
      const h = sec.querySelector(":scope > h2");
      if (!h) return;
      if (!h.querySelector(".fold-ic")) h.insertAdjacentHTML("beforeend", `<span class="fold-ic" aria-hidden="true">${ic("chev", "sm")}</span>`);
      const closed = fechadaDe(sec, shut);
      sec.classList.add("dobra");
      sec.classList.toggle("fechada", closed);
      h.setAttribute("role", "button");
      h.setAttribute("tabindex", "-1"); // 1.122.0 (o dono: "o tab foca em expandir/retrair, quando nunca deveria")
      h.setAttribute("aria-expanded", String(!closed));
    });
  }
  // 1.128.0 (o dono, no Agora: "Falta opção de retrair aqui"): os cartões do Agora (Cômodos, Bens, Consumíveis, Últimos
  // cadastros) fecham e abrem pelo título, como os de Mais; o aparelho lembra (a mesma lista "fechadas", pelo id)
  function foldSecs() {
    const shut = new Set(LS.get("fechadas", []));
    $$("#view section.sec[id]").forEach((sec) => {
      const hd = sec.querySelector(":scope > .sec-h");
      if (!hd) return;
      if (!hd.querySelector(".fold-ic")) hd.insertAdjacentHTML("beforeend", `<span class="fold-ic" aria-hidden="true">${ic("chev", "sm")}</span>`);
      const closed = shut.has(sec.id);
      sec.classList.add("dobra");
      sec.classList.toggle("fechada", closed);
      const h = hd.querySelector("h2");
      h.setAttribute("role", "button");
      h.setAttribute("tabindex", "-1");
      h.setAttribute("aria-expanded", String(!closed));
    });
  }
  function toggleSec(hd) {
    const sec = hd.closest("section.sec"), shut = new Set(LS.get("fechadas", []));
    const closed = !sec.classList.contains("fechada");
    if (closed) shut.add(sec.id); else shut.delete(sec.id);
    LS.set("fechadas", [...shut]);
    sec.classList.toggle("fechada", closed);
    hd.querySelector("h2").setAttribute("aria-expanded", String(!closed));
  }
  function toggleFold(h) {
    const sec = h.closest("section.panel"), key = foldKey(sec), shut = new Set(LS.get("fechadas", []));
    const closed = !sec.classList.contains("fechada");
    if (sec.hasAttribute("data-recolhida")) { if (closed) shut.delete(`${key}:aberta`); else shut.add(`${key}:aberta`); }
    else if (closed) shut.add(key); else shut.delete(key);
    LS.set("fechadas", [...shut]);
    sec.classList.toggle("fechada", closed);
    h.setAttribute("aria-expanded", String(!closed));
    // a altura dele mudou (num mosaico) ou o mosaico de dentro (o do «Onde está o valor») apareceu
    if ((sec.parentElement && sec.parentElement.classList.contains("mosaico")) || sec.querySelector(".mosaico")) mosaicoDepois();
  }
  document.addEventListener("click", (e) => {
    const h = e.target.closest && e.target.closest("section.panel.dobra > h2");
    if (h && !e.target.closest("button, a, input, label, select, summary")) toggleFold(h);
    const hd = e.target.closest && e.target.closest("section.sec.dobra > .sec-h");
    if (hd && !e.target.closest("button, a, input, label, select, summary")) toggleSec(hd);
  });
  document.addEventListener("keydown", (e) => {
    if ((e.key === "Enter" || e.key === " ") && e.target.matches && e.target.matches("section.panel.dobra > h2")) { e.preventDefault(); toggleFold(e.target); }
    if (e.key === "Enter" && !e.isComposing && e.target.id === "nfce-ign-in") { e.preventDefault(); nfceIgnorarAdd(); }  // 1.212.0
  });
  // 1.60.0 (padrão da família): quando as abas não cabem, a ponta de onde há mais some aos poucos, com uma seta
  function markTabs() {
    const t = $("#view .tabs-wrap > .more-tabs");
    if (!t) return;
    t.parentElement.classList.toggle("tem-esq", t.scrollLeft > 2);
    t.parentElement.classList.toggle("tem-dir", t.scrollLeft + t.clientWidth < t.scrollWidth - 2);
    // 1.60.1: a largura das abas muda quando a fonte do app termina de carregar: o tamanho de cada uma é acompanhado
    if (window.ResizeObserver && (!markTabs.ro || markTabs.t !== t)) {
      if (markTabs.ro) markTabs.ro.disconnect();
      markTabs.ro = new ResizeObserver(() => markTabs());
      markTabs.ro.observe(t);
      t.querySelectorAll("button").forEach((b) => markTabs.ro.observe(b));
      markTabs.t = t;
    }
  }
  document.addEventListener("scroll", (e) => { if (e.target.classList && e.target.classList.contains("more-tabs")) markTabs(); }, true);
  window.addEventListener("resize", () => markTabs());
  function renderView(navigated) {
    const view = $("#view");
    const key = hashOf(base);
    const focus = navigated ? null : captureFocus();
    const y = window.scrollY;
    let html;
    if (navigated) { for (const k of Object.keys(BUSCA)) delete BUSCA[k]; cadaOutro = ""; confSai(); } // a busca (e o Outro sem número) é da tela de onde se saiu
    try {
      if (base.name !== SEL_TELA || (base.name === "room" && (base.id !== SEL_ROOM || base.conferir))) SEL = null; // 1.125.0: a seleção é da tela onde começou (o Buscar ou os Consumíveis)
      switch (S.naoAbriu && !/^(menu|data|about)$/.test(base.name) ? "sem-dados" : base.name) {
        case "sem-dados": html = avisoDados(); break; // 1.216.0
        case "room": html = base.conferir ? viewConferir(base.id) : viewRoom(base.id, zonaAqui()); break;
        case "search": case "itens": html = viewSearch(base.q, base.name === "itens"); break;
        case "report": html = viewReport(); break;
        case "rooms": html = viewRooms(); break;
        case "menu": html = viewMenu(); break;
        case "news": html = viewPesq(); break;
        case "cats": html = `<div class="mscreen cats">${viewCats()}</div>`; break;
        case "charts": html = viewCharts(); break;
        case "bens": html = viewBens(); break;
        case "cons": html = viewCons(); break;
        case "vendas": html = viewVendas(); break;
        case "amados": html = viewAmados(); break; // 1.178.0
        case "data": html = viewData(); break;
        case "about": html = viewAbout(); break;
        default: html = viewHome();
      }
    } catch (e) {
      console.error(e);
      html = `<div class="empty"><h2>Algo deu errado nesta tela</h2><p>Recarregue a página para tentar de novo.</p><div class="acts"><a class="btn" href="#/">${ic("home")}Voltar ao início</a></div></div>`;
    }
    view.innerHTML = html;
    rendered = key;
    renderSide();
    renderTop();
    pintaConta(); // 1.215.0: o número ao lado do Agora
    conferirLista();
    markTabs();
    foldPanels();
    foldSecs();
    document.title = base.name === "home" ? "InventarIA" : `InventarIA – ${viewTitle(base)}`;
    if (navigated) {
      const memo = scrollMemo.get(key);
      window.scrollTo(0, memo || 0);
    } else {
      window.scrollTo(0, y);
      restoreFocus(focus);
    }
    if (navigated) navCount++;
    afterRender(navigated);
    aplicarBuscas();
  }
  // No computador, abrir pelo menu uma tela que tem busca já deixa o cursor nela, pronto para digitar
  // (Buscar, a busca do Início e o filtro do cômodo). A primeira tela, ao abrir o app, não puxa o cursor.
  let navCount = 0;
  const focusFree = () => { const a = document.activeElement; return !a || a === document.body || !!a.closest("#side, #tabbar"); };
  function refreshAll() { if (S.loaded) renderView(false); if (sheet) { const it = D.itemById.get(parseHash().id); if (it) showItemSheet(it); } }
  // o foco do teclado, que a tela redesenhada perderia: o campo (com o cursor) e, 1.223.0, o botão de uma linha (o − e o + de um
  // consumível redesenham a cada toque). Num cartão do Agora, a linha que saiu passa o foco à seguinte
  function captureFocus() {
    const a = document.activeElement;
    if (!a || !a.dataset || !$("#view").contains(a)) return null;
    if (a.dataset.input) return { key: a.dataset.input, start: a.selectionStart, end: a.selectionEnd };
    const li = a.closest(".ilist > li, .nlist > li"), sec = li && li.closest("section.sec[id]");
    return li ? { act: a.dataset.act || "", id: a.dataset.id || "", v: a.dataset.v || "", sec: sec ? sec.id : "", n: [...li.parentElement.children].indexOf(li) } : null;
  }
  function restoreFocus(f) {
    if (!f) return;
    if ("act" in f) {
      const mesmo = f.act && f.id ? $(`#view [data-act="${f.act}"][data-id="${CSS.escape(f.id)}"]${f.v ? `[data-v="${CSS.escape(f.v)}"]` : ""}`) : null, lis = f.sec ? $$(`#${f.sec} li`) : [];
      const li = lis[Math.min(f.n, lis.length - 1)], b = mesmo || (li && ((f.act && li.querySelector(`[data-act="${f.act}"]`)) || li.querySelector("button, a")));
      if (b) b.focus({ preventScroll: true });
      return;
    }
    const el = $(`#view [data-input="${f.key}"]`);
    if (!el) return;
    el.focus({ preventScroll: true });
    try { el.setSelectionRange(f.start, f.end); } catch { /* select */ }
  }
  function afterRender(navigated = false) {
    if (base.name === "home" && firstHome) {
      firstHome = false;
      const t = $(".tagswing");
      if (t && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
        t.classList.add("go");
        t.addEventListener("animationend", () => t.classList.remove("go"), { once: true });
      }
    }
    if (eBusca(base.name)) {
      const inp = $('#view [data-input="search-q"]');
      if (inp && (focusSearch || (!COARSE && focusFree()))) {
        inp.focus({ preventScroll: true });
        try { inp.setSelectionRange(inp.value.length, inp.value.length); } catch { /* ok */ }
      }
      focusSearch = false;
    } else if (navigated && navCount > 1 && !COARSE && focusFree() && !document.querySelector("dialog[open]")) {
      const box = base.name === "home" ? $('#view [data-input="home-q"]') : base.name === "room" ? $('#view [data-input="room-filter"]') : null;
      box?.focus({ preventScroll: true });
    }
    if (base.name === "data") loadDataPanels();
    if (base.name === "about") loadNovidadesVersao();
    if (base.name === "charts") { loadExtApis(); loadUsoGraf(); }  // 1.207.0: e o Uso da IA
    if (base.name === "news") loadPesq();
    if (base.name === "charts" || base.name === "report") drawArea();
    if (base.name === "charts" || base.name === "report") mosaico();
    if (base.name === "data") cfgPares(); // 1.175.0
    if (navigated && slideFrom) { // a tela nova entra pelo lado para onde o dedo foi
      const dir = slideFrom;
      slideFrom = 0;
      if (!window.matchMedia("(prefers-reduced-motion: reduce)").matches && $("#view").animate) {
        $("#view").animate([{ opacity: 0, transform: `translateX(${dir > 0 ? 40 : -40}px)` }, { opacity: 1, transform: "none" }], { duration: 280, easing: "cubic-bezier(0.2, 0.8, 0.2, 1)" });
      }
    }
  }

  // -- linhas reutilizáveis
  // a data final de um consumível em destaque (negrito) e a duração embaixo (1.168.0)
  const durIv = (it) => {
    if (!durNum(it.dur)) return "";
    const ate = durAte(it);
    if (!ate) return `<span class="iv cons"><span class="val">${esc(durText(it.dur))}</span></span>`;
    return `<span class="iv cons"><span class="val ate${durTom(it) ? ` ${durTom(it)}` : ""}">${durFim(it) ? "acabou em" : "até"} ${esc(ateCurto(it))}</span><span class="qty">${esc(durText(it.dur))}</span></span>`;
  };
  // 1.172.2 (o dono: "vermelho é o que acabou, coloca amarelo o que acaba essa semana, coloca outra cor no que acaba este
  // mês"): a cor da data: fim (já acabou), semana (até o domingo, o Esta semana do Agrupar por) ou mes (até o fim do mês)
  const tomDaData = (d, hoje = new Date()) => {
    const g = grupoDaData(d, hoje);
    if (g === "acabou") return "fim";
    if (g === "semana") return "semana";
    return d && d.getFullYear() === hoje.getFullYear() && d.getMonth() === hoje.getMonth() ? "mes" : "";
  };
  const durTom = (it, hoje) => tomDaData(durData(it), hoje);
  const semAno = (br) => (br.slice(6) === String(new Date().getFullYear()) ? br.slice(0, 5) : br); // sem o ano, neste ano
  const ateCurto = (it) => semAno(durAte(it));
  // 1.226.0, IN-R46: a validade, no desenho das Garantias vencendo: o dia em destaque («vence em 30/12», «venceu em 20/12») e quanto
  // falta embaixo, nos últimos 60 dias, como a garantia na ficha
  const valTxt = (it) => `${faltam(valData(it)) < 0 ? "venceu em" : "vence em"} ${semAno(garBr(it.validade))}`;
  const valFalta = (it) => { const n = faltam(valData(it)); return n === null || n < 0 || n > 60 ? "" : n === 0 ? "é hoje" : n === 1 ? "falta 1 dia" : `faltam ${n} dias`; };
  // o que vem antes na linha: o Dura até, com a duração embaixo, ou a validade
  const fimIv = (it) => {
    if (!pelaValidade(it)) return durIv(it);
    const tom = tomDaData(valData(it)), falta = valFalta(it);
    return `<span class="iv cons"><span class="val ate${tom ? ` ${tom}` : ""}">${esc(valTxt(it))}</span>${falta ? `<span class="qty">${falta}</span>` : ""}</span>`;
  };
  // 1.224.0: até quando vale a garantia e quantos dias faltam, no lugar do valor (as Garantias vencendo do Agora)
  const garIv = (it) => {
    const n = garDias(it);
    return `<span class="iv cons"><span class="val ate">até ${esc(semAno(garBr(it.warranty)))}</span><span class="qty">${n === 0 ? "acaba hoje" : n === 1 ? "falta 1 dia" : `faltam ${n} dias`}</span></span>`;
  };
  // 1.224.0, IN-R04: Emprestado: com quem está, na linha («com Beto») e na ficha («Com Beto desde 20/12»)
  const empTag = (it) => (it.lentTo && !isCons(it.room) ? `<span class="emp-tag">${ic("user", "sm")}<span>com ${esc(it.lentTo)}</span></span>` : "");
  function emprestadoHtml(it) {
    return `<h3 class="inews-h">${ic("user")}Emprestado</h3>
      <p class="venda-l" data-slot="emp-l"><b>Com ${esc(it.lentTo)}</b> desde ${esc(semAno(garBr(it.lentAt)))}</p>
      <div class="venda-b"><button type="button" class="btn primary" data-act="item-devolvido" data-id="${esc(it.id)}">${ic("check")}Devolvido</button></div>`;
  }
  async function devolvido(it) {
    const url = `api/items/${encodeURIComponent(it.id)}`, antes = { lentTo: it.lentTo, lentAt: it.lentAt };
    const grava = async (corpo) => { const r = await API.put(url, { ...corpo, _base: D.itemById.get(it.id)?.updatedAt }); setRev(r.rev); upsertItem(r.item); derive(); refreshAll(); };
    try {
      await grava({ lentTo: "" });
      toast("Devolvido", { action: "Desfazer", onAction: () => grava(antes).catch(fail) });
    } catch (e) { fail(e); }
  }
  function itemRow(it, { toks = [], mode = "global", pick = null, acoes = false, editar = acoes, pe = "" } = {}) { // pe: 1.225.0, os botões do Conferir
    const ph = it.photos && it.photos[0];
    const room = D.roomById.get(it.room);
    let where;
    if (mode === "room") where = [usadoEm(it).length ? `<b class="usado">${esc(usadoNomes(it))}</b>` : "", it.details ? hl(snippet(it.details), toks) : ""].filter(Boolean).join(" · "); // 1.88.0: o cômodo onde o consumível é usado
    // a categoria com o pontinho na cor dela (o PADROES.md: "Categorias com cor")
    else if (mode === "cons" || (mode === "bens" && isCons(it.room))) where = `${pontoCat(CCAT[it.cat] ? it.cat : "c-outros")}${esc([CCAT[it.cat] || "Outros", usadoNomes(it)].filter(Boolean).join(" · "))}`;
    else if (mode === "bens") where = `${pontoCat(CAT[it.cat] ? it.cat : "outros")}${esc(CAT[it.cat] || "Outros")}`;
    else if (mode === "venda") where = pontoRoom(it.room) + esc([room?.name, (it.sale || {}).note].filter(Boolean).join(" · "));
    else if (mode === "gosto") where = ""; // 1.178.0: Mais › Amados: o porquê numa linha dele, embaixo (no celular, o .z some)
    else where = pontoRoom(it.room) + hl([room?.name, zonesOn() ? it.zone : ""].filter(Boolean).join(", "), toks); // 1.209.0: o pontinho na cor do cômodo
    const qty = qtyClean(it.qty);
    // 1.178.0: a etiqueta do Odiei; a do Amei, onde a linha não tem o coração (os arquivados, a busca)
    const g = isCons(it.room) && mode !== "gosto" ? gostoDe(it) : null;
    const gTag = (g && !(acoes && g.v === "amei" && pick === null) ? `<span class="gosto-tag ${g.v}">${ic(g.v === "amei" ? "heart" : "thumbs-down", "sm")}${GOSTO_NOME[g.v]}</span>` : "")
      + (mode === "gosto" && it.archived ? `<span class="arq-tag">Arquivado</span>` : "");
    const porL = mode === "gosto" && (gostoDe(it) || {}).por ? `<span class="gosto-por-l">${esc(gostoDe(it).por)}</span>` : "";
    const thumb = ph ? `<img class="thumb" src="${esc(src(ph))}" alt="" loading="lazy" decoding="async" width="56" height="56">` : `<span class="thumb">${ic("tag")}</span>`;
    const head = `${pick === null ? "" : `<span class="pk" aria-hidden="true">${ic("check", "sm")}</span>`}${thumb}
      <span class="ib"><span class="nm">${hl(it.name, toks)}</span>
        <span class="meta"><span class="mt soft">${esc(tagOf(it))}</span>${it.sale && mode !== "venda" ? `<span class="venda-tag">À venda</span>` : ""}${empTag(it)}${gTag}${where ? `<span class="z">${where}</span>` : ""}</span>${porL}</span>`;
    if (pe) return `<li class="conf-li" data-busca="${esc([it.name, tagOf(it), it.zone, it.details, it.brand, it.model].filter(Boolean).join(" "))}"><a class="irow" href="#/i/${encodeURIComponent(it.id)}">${head}</a>${pe}</li>`;
    const cons = isCons(it.room);
    // 1.186.0 (o dono: "tirar a info de acabou em xxx aqui no amados e odiados e colocar o botão de deletar de amei aqui do
    // amados, igual odiados"): em Mais › Amados e odiados, sem o estado (acabou em, a duração) e com a lixeira das marcas,
    // que tira o Amei ou o Odiei (como na ficha), com o Desfazer; o toque no nome continua abrindo a ficha
    // 1.215.0 (o dono: "faltou o botão editar para eu poider editar um produto amado ou odiado, colocar ao lado do exlcuir"): o
    // lápis à esquerda da lixeira; o gosto de um consumível mora na ficha: abre nela, já no Vocês gostaram?
    if (mode === "gosto") {
      const lista = (gostoDe(it) || {}).v === "odiei" ? "odiados" : "amados";
      return `<li class="ia-li gosto-li"><a class="irow" href="#/i/${encodeURIComponent(it.id)}">${head}</a><div class="iacts">
        <button type="button" class="btn icon" data-act="gosto-editar" data-id="${esc(it.id)}" aria-label="Editar ${esc(it.name)}" title="Editar">${ic("edit")}</button>
        <button type="button" class="btn icon od-tirar" data-act="gosto-tirar" data-id="${esc(it.id)}" tabindex="-1" aria-label="Tirar ${esc(it.name)} dos ${lista}" title="Tirar dos ${lista}">${ic("trash")}</button></div></li>`;
    }
    const iv = cons ? fimIv(it) // 1.82.0: um consumível: quanto dura (estimado); sem quantidade e sem valor
      : mode === "garantia" ? garIv(it)
      : mode === "venda" // 1.115.0: em Vendas, o preço pedido (sem ele, o valor gravado)
        ? `<span class="iv"><span class="val">${money((it.sale || {}).price || vl(it))}</span><span class="qty">${(it.sale || {}).price ? "preço de venda" : "valor"}</span></span>`
        : `<span class="iv"><span class="val">${money(vl(it))}</span>${qty !== "1" ? `<span class="qty">${esc(qtyShort(it.qty))}</span>` : ""}</span>`;
    if (pick !== null) return `<li><button type="button" class="irow selr" data-act="sel-toggle" data-id="${esc(it.id)}" aria-pressed="${pick === true}"${pick === "off" ? " disabled" : ""}>${head}${iv}</button></li>`;
    const href = `#/i/${encodeURIComponent(it.id)}`;
    const bt = (act, icone, txt, cls = "") => `<button type="button" class="ia-b${cls}" data-act="${act}" data-id="${esc(it.id)}" aria-label="${esc(txt)}" title="${esc(txt)}">${ic(icone)}<span class="ia-t">${esc(txt)}</span></button>`;
    // 1.172.0 (o dono, com o print das Rotinas do CronologIA: "adicionar lá no canto direito um botão para abrir a edição";
    // "mesma coisa na aba itens, na aba buscar, na aba bens, e consumíveis"): o lápis no fim da linha abre o Editar do item
    const lapis = editar ? bt("item-edit", "edit", `Editar ${it.name}`, " ia-edit so-ic") : "";
    // 1.169.0: o carrinho diz se está na lista (e o toque tira)
    const naL = NA_LISTA.has(it.id), cart = !cons || !S.economia ? "" : bt("linha-compra", "cart", naL ? "Tirar da lista de compras" : "Pôr na lista de compras", ` ia-compra so-ic${naL ? " na-lista" : ""}`)
      .replace("<button ", `<button aria-pressed="${naL}" `);
    if (!acoes) return lapis ? `<li class="ia-li"><a class="irow" href="${href}">${head}${iv}</a><div class="iacts">${lapis}</div></li>` : `<li><a class="irow" href="${href}">${head}${iv}</a></li>`;
    // os botões da linha, fora do link (o toque no nome continua abrindo a ficha): num consumível com duração, o Dura até e,
    // à direita dele, o − e o + de um dia, lado a lado (1.172.0, o dono: "deixa o - ao lado do + e o texto ao lado esquerdo do -");
    // num item da casa ou num bem, o Pôr à venda e, à venda, o Vendido, o Alterar venda e o Tirar da venda (no celular, os três
    // num menu: o ⋯ da linha); por último, o lápis
    if (cons) {
      const subst = bt("item-substituir", "swap", "Substituir", " ia-subst so-ic");
      const compra = cart
        // 1.178.0: o coração, depois do carrinho: um toque marca o Amei, outro tira (com o Desfazer)
        + bt("linha-amei", "heart", g && g.v === "amei" ? "Tirar o Amei" : "Amei", ` ia-amei so-ic${g && g.v === "amei" ? " on" : ""}`).replace("<button ", `<button aria-pressed="${!!(g && g.v === "amei")}" `);
      if (!iv) return `<li class="ia-li"><a class="irow" href="${href}">${head}</a><div class="iacts durs sem-dur">${subst}${compra}${lapis}</div></li>`;
      // 1.226.0, IN-R46: o toque muda a data que está à vista: a duração ou a validade
      const ivBtn = pelaValidade(it) ? `<button type="button" class="iv-btn" data-act="linha-val" data-id="${esc(it.id)}" aria-label="Alterar validade de ${esc(it.name)}" title="Alterar validade">${iv}</button>`
        : `<button type="button" class="iv-btn" data-act="linha-dur" data-id="${esc(it.id)}" aria-label="Alterar duração de ${esc(it.name)}" title="Alterar duração">${iv}</button>`;
      // o − e o + são da duração: na linha da validade não há (menos durante os toques, para o botão não sumir debaixo do dedo)
      const passos = durNum(it.dur) && (!pelaValidade(it) || durToques.has(it.id)) ? bt("dur-menos", "minus", "Um dia a menos", " so-ic") + bt("dur-mais", "plus", "Um dia a mais", " so-ic") : "";
      // 1.174.2 (o dono: "o acabou em dd/mm deve ficar na mesma linha do nome em cima. e o '2 semnas' logo abaixo, mas deve
      // ficar na mesma linha do nome e do código"): o .iv-btn sai dos botões e fica ao lado do link, na grade da linha
      // (.dur-li): a data na linha do nome e o quanto dura na linha do código
      // 1.223.0, IN-R02: o Comprei hoje, a duração contada de hoje outra vez, sem abrir a ficha
      return `<li class="ia-li dur-li"><a class="irow" href="${href}">${head}</a>${ivBtn}<div class="iacts durs">${passos}${bt("linha-comprei", "comprei", "Comprei hoje", " ia-comprei so-ic")}${subst}${compra}${bt("linha-dur", "more", "Duração", " ia-dmenu so-ic")}${lapis}</div></li>`;
    }
    const acts = it.sale
      // 1.211.0 (o dono: "Deixar as opções embaixo, nada de três pontinhos"): sem o ⋯; no celular, os três embaixo do item
      ? `${bt("venda-vendido", "check", "Vendido", " ia-lg")}${bt("venda-por", "tag", "Alterar venda", " ia-lg")}${bt("venda-tirar", "close", "Tirar da venda", " ia-lg")}`
      : bt("venda-por", "tag", "Pôr à venda", " ia-venda");
    return `<li class="ia-li"><a class="irow" href="${href}">${head}${iv}</a><div class="iacts${it.sale ? " vacts" : ""}">${acts}${lapis}</div></li>`;
  }
  function roomRow(r, max) {
    const v = D.roomTotals.get(r.id) || 0;
    const n = (D.byRoom.get(r.id) || []).length;
    return `<li><a class="rrow" href="#/c/${encodeURIComponent(r.id)}">
      <span class="mt">${esc(r.code)}</span>
      <span class="rn">${pontoRoom(r.id)}${esc(r.name)}<small>${plural(n, "item", "itens")}</small></span>
      <span class="rv">${moneyR(v)}</span>
      <span class="bar"><i style="width:${max > 0 ? ((v / max) * 100).toFixed(2) : 0}%"></i></span>
      <span class="pct">${pctFmt(pct(v, D.houseTotal))}</span></a></li>`;
  }

  // -- início
  const secIc = (name) => `<span class="sec-ic" aria-hidden="true">${ic(name)}</span>`;
// 1.172.0 (o dono, com o print do alto do Relatório: "deixar em forma de cards separados com icones"; com os dos Gráficos:
// "faltou uns icones nesses cards de resumo, de todos os apps"): o cartão de um número do resumo, com o ícone ao lado do nome
const kpiN = (...valores) => `--n:${Math.max(7, ...valores.map((v) => [...String(v)].length))}`; // 1.216.0: as letras do número mais comprido do quadro
const kpiCard = (icone, nome, valor, sub = "", cls = "", roda = "") => `<div class="kpi${cls ? ` ${cls}` : ""}${roda ? " com-anel" : ""}"><span class="kpi-ic" aria-hidden="true">${ic(icone)}</span><span class="kpi-t">${nome}</span><b>${valor}</b>${roda}${sub ? `<small>${sub}</small>` : ""}</div>`;
  // 1.172.0 (o dono, com a Rotina da casa do CronologIA: "deixa aquela mesma vibe ali do 3/5 do remédios… isso vale para
  // todos esses cards que tem quantidade X de X"): o anel dos Remédios de hoje, com «feitos/total» no meio (verde com todos)
  const anel = (feitos, total, tom = "") => {
    const c = 2 * Math.PI * 15, v = total ? Math.min(1, feitos / total) : 1, rot = `${int(feitos)}/${int(total)}`;
    return `<span class="anel${tom ? ` ${tom}` : v >= 1 ? " ok" : ""}${rot.length > 5 ? " longo" : ""}" role="img" aria-label="${int(feitos)} de ${int(total)}"><svg viewBox="0 0 36 36" aria-hidden="true"><circle class="a-bg" cx="18" cy="18" r="15"/>${v > 0 ? `<circle class="a-fg" cx="18" cy="18" r="15" stroke-dasharray="${(v * c).toFixed(2)} ${c.toFixed(2)}"/>` : ""}</svg><b>${rot}</b></span>`;
  };
  // 1.59.1: a janela de uma caixa de seleção (selectsheet.js) abre com o ícone do que se escolhe, como as seções
  const SS_IC = { "search-tipo": "layers", "search-room": "rooms", "search-cat": "grid", "search-emp": "eye", "ai-entity": "camera", "ai-search": "search", "ai-chat": "chat",
    "voice-stt": "mic", room: "rooms", cat: "grid", "news-hora": "clock", "recall-hora": "clock" };
  if (window.__selectSheet) window.__selectSheet.icon = (sel) => {
    const k = SS_IC[sel.dataset.input] || SS_IC[sel.dataset.rf] || SS_IC[sel.dataset.ctIn] || SS_IC[sel.name];
    return k ? ic(k) : null;
  };
  // 1.59.1: o título de toda janela com o ícone, como as seções (Novo cômodo, Novo item, Mover item…)
  const dlgT = (icone, titulo) => `<span class="dlg-ic" aria-hidden="true">${ic(icone)}</span><span class="dlg-tt">${titulo}</span>`;
  // 1.59.0: o ícone pequeno antes do título de cada linha de Mais e de Configurações (padrão da família)
  const oti = (name) => `<span class="ot-ic" aria-hidden="true">${ic(name)}</span>`;
  // 1.216.0 (a revisão final dos 8 apps): o arquivo dos dados estragou. O app volta sozinho à versão mais nova que abre (o cartão
  // fica no alto do Agora até alguém da casa tocar em Entendi) ou, sem nenhuma, não grava nada por cima até restaurar, importar
  // ou começar do zero: as telas dos dados mostram só o cartão, e nada abre para cadastrar o que não ficaria guardado
  /* 1.217.0 (o combinado dos 8 apps; o dono: "sim para todos"): importar, restaurar e começar do zero são de quem administra o
     Home Assistant. Para os outros, esses cartões e botões não aparecem; sem saber quem é, aparecem, e o servidor decide */
  function administra() {
    for (const w of [window.parent, window.top]) {
      try {
        const ha = w && w !== window && w.document.querySelector("home-assistant");
        if (ha && ha.hass && ha.hass.user && ha.hass.user.is_admin === false) return false;
      } catch { /* fora do Home Assistant */ }
    }
    return true;
  }
  const naoAbriu = () => `Não consegui abrir os dados guardados. Nada foi apagado. ${administra() ? "Restaure um backup ou importe um arquivo." : "Quem administra o Home Assistant pode restaurar uma versão."}`;
  function avisoDados() {
    if (!S.naoAbriu && !S.voltou) return "";
    const dono = administra();
    return `<section class="sec" id="home-dados">
      <div class="sec-h"><h2>${secIc("alert")}Os dados não abriram</h2></div>
      <p class="lead">${S.naoAbriu ? naoAbriu() : `O arquivo dos dados estragou. Voltei à versão de ${esc(shortDateTime(S.voltou).replace(" às", ","))}. O que mudou depois dela se perdeu.`}</p>
      ${S.naoAbriu ? (dono ? `<div class="sec-acao"><button type="button" class="btn" data-act="backups">${ic("archive-restore")}Ver backups</button></div>` : "")
        : `<div class="sec-acao${dono ? " dois" : ""}">${dono ? `<button type="button" class="btn" data-act="versions">${ic("archive-restore")}Ver versões</button>` : ""}
        <button type="button" class="btn" data-act="dados-entendi">${ic("check")}Entendi</button></div>`}
    </section>`;
  }
  async function dadosEntendi() {
    try { await API.post("api/dados/entendi"); S.voltou = ""; renderView(false); }
    catch (e) { fail(e); }
  }
  // o fio da etiqueta: vai do alto até o furo (a metade da altura dela), seja qual for a altura (1.216.0)
  const FIO = `<svg class="string" viewBox="0 0 120 132" preserveAspectRatio="none" aria-hidden="true"><path d="M36 132 C 35 104, 28 50, 25 0"/></svg>`;
  function viewHome() {
    if (itensOn() && !D.rooms.length) {
      const dono = administra(); // 1.217.0: importar um backup é de quem administra
      return `${avisoDados()}<section class="hero welcome">
        <div class="tagwrap">
          <div class="tagswing">
            ${FIO}
            <div class="tag" role="img" aria-label="Bem-vindo ao InventarIA">
              <div class="tag-body"><p class="tag-label">Bem-vindo ao</p><p class="tag-value">InventarIA</p><p class="tag-sub">Cômodos, itens, fotos e valores</p></div>
            </div>
          </div>
        </div>
        <section class="panel comeco welcome-text" id="comeco">
          <h2>${secIc("flag")}Vamos começar</h2>
          <p>Crie o primeiro cômodo.${dono ? " Se você já tem um backup, importe." : ""}</p>
          <div class="comeco-acts" data-sc-grade><button type="button" class="btn nova" data-act="room-new">${ic("plus")}Criar o primeiro cômodo</button>${dono ? `
            <button type="button" class="btn" data-act="import-file">${ic("upload")}Importar backup</button>` : ""}</div>
          ${"" /* 1.216.0: a frase das partes aparece com o toque no Importar (quem começa não tem um backup) */}<p class="muted bk-dica" hidden>${MULTI_PICK ? "Backup em partes: escolha todas de uma vez." : "Backup em partes: uma de cada vez, começando pela parte 1."}</p>
        </section>
      </section>`;
    }
    const n = D.items.length;
    const byValue = D.pat.toSorted((a, b) => vl(b) - vl(a)); // o patrimônio: sem os consumíveis
    const recent = D.items.toSorted((a, b) => parseDate(b.createdAt) - parseDate(a.createdAt)).slice(0, 6);
    const maxRoom = Math.max(0, ...D.rooms.map((r) => D.roomTotals.get(r.id) || 0));
    const bigRoom = D.rooms.find((r) => (D.roomTotals.get(r.id) || 0) === maxRoom);
    const top = byValue[0], last = recent[0];
    // o que conta no patrimônio, numa linha: os itens da casa e os bens (os consumíveis ficam de fora)
    const conta = [itensOn() && `${plural(D.houseCount, "item", "itens")} em ${plural(D.rooms.length, "cômodo", "cômodos")}`,
      D.bensItems.length && plural(D.bensItems.length, "bem", "bens")].filter(Boolean).join(" e ") || "Nada com valor ainda";
    // 1.78.0: com mais de um tipo ligado, um quadro para cada (itens da casa, bens, consumíveis), lado a lado: a contagem,
    // o total e um toque para abrir
    const tile = (k, n1, n2, sub) => `<a class="tipo" href="${TIPO[k][0]}" data-tipo="${k}"><span class="sec-ic" aria-hidden="true">${ic(TIPO[k][1])}</span>
      <b>${k === "itens" ? "Itens da casa" : TIPO[k][2]}</b><span class="tn">${n1}</span><span class="ts">${n2}</span>${sub ? `<span class="tv">${sub}</span>` : ""}</a>`;
    // (só com os consumíveis ligados ou com mais de um tipo em uso: quem só tem os itens da casa fica como antes)
    const emUso = [itensOn() && D.houseCount, D.bensItems.length, D.consItems.length].filter(Boolean).length;
    const tiles = tiposOn() > 1 && (consOn() || emUso > 1) ? `<nav class="tipos n${tiposOn()}" aria-label="O que o inventário guarda">
      ${itensOn() ? tile("itens", int(D.houseCount), D.houseCount === 1 ? "item" : "itens", moneyR(D.houseTotal)) : ""}
      ${bensOn() ? tile("bens", int(D.bensItems.length), D.bensItems.length === 1 ? "bem" : "bens", moneyR(D.bensTotal)) : ""}
      ${consOn() ? tile("cons", int(D.consItems.length), D.consItems.length === 1 ? "consumível" : "consumíveis", "") : ""}</nav>` : "";
    return `${avisoDados()}
    <section class="hero">
      <div class="tagwrap">
        <div class="tagswing">
          ${FIO}
          <div class="tag" role="img" aria-label="Patrimônio: ${esc(money(D.total))} em ${esc(plural(D.pat.length, "item", "itens"))}">
            <div class="tag-body">
              <p class="tag-label">${deprecOn() ? "Patrimônio hoje" : "Patrimônio"}</p>
              <p class="tag-value" style="--n:${numTxt(Math.round(D.total)).length}"><span class="cur">R$</span>${numTxt(Math.round(D.total))}</p>
              <p class="tag-sub">${conta}</p>
            </div>
          </div>
        </div>
      </div>
      ${/* 1.148.0 (o dono: "O abrir tudo e fechar tudo deve ficar do lado do procurar e deve ter opção de retrair os cards e as
        infos de cima do card, pode ser um retrair só para os dois"): a busca com o Abrir tudo e o Fechar tudo à direita, e
        os números de cima (Mais valioso…) com os quadros dos tipos num cartão só, o Resumo, que fecha pelo título.
        1.216.0 (a revisão final dos 8 apps): no computador, a busca numa linha inteira em cima; embaixo, a etiqueta e o Resumo
        lado a lado, com a mesma altura (no celular, a etiqueta, a busca e o Resumo, como antes) */ ""}
      <div class="busca-linha home-busca">
      <form data-form="homesearch" role="search">${procurar(`name="q" data-input="home-q"`, `Procurar entre ${plural(n, "item", "itens")}`)}</form>
      <button type="button" class="dobrar-tudo" data-cabecas="section.sec[id] > .sec-h h2" data-escopo="#view" data-min="1" hidden></button>
      </div>
      ${n ? "" : (() => { const c = primeiroItem(); return `<section class="sec home-primeiro"><div class="sec-h"><h2>${secIc(c.icone)}Cadastre o primeiro ${c.nome}</h2></div>
        <p class="muted">${c.frase}</p><div class="acts">${c.acts}</div></section>`; })()}
      ${n ? `<section class="sec home-resumo" id="home-resumo">
      <div class="sec-h"><h2>${secIc("pie")}Resumo</h2></div>
      <dl class="facts">
        ${top && vl(top) > 0 ? `<div><dt>${secIc("gem")}Mais valioso</dt><dd><a href="#/i/${encodeURIComponent(top.id)}">${esc(top.name)}</a></dd><dd class="fv">${money(vl(top))}</dd></div>` : ""}
        ${bigRoom && maxRoom > 0 ? `<div><dt>${secIc("pie")}Maior cômodo</dt><dd><a href="#/c/${encodeURIComponent(bigRoom.id)}">${esc(bigRoom.name)}</a></dd><dd class="fv">${pctFmt(pct(maxRoom, D.houseTotal))}</dd></div>` : ""}
        ${last ? `<div><dt>${secIc("clock")}Último cadastro</dt><dd><a href="#/i/${encodeURIComponent(last.id)}">${esc(last.name)}</a></dd><dd class="fv muted">${esc(ago(last.createdAt))}</dd></div>` : ""}
        <div><dt>${secIc("images")}Fotos</dt><dd>${plural(D.photoCount, "foto guardada", "fotos guardadas")}</dd><dd class="fv"></dd></div>
      </dl>
      ${tiles}
      </section>` : ""}
    </section>
    ${cartoesAgora({ cons: acabandoCard(), notas: notasCard(), novas: novasCard(), garantias: garantiasCard(), comodos: itensOn() ? `<section class="sec" id="home-comodos">
      <div class="sec-h"><h2>${secIc("rooms")}Cômodos</h2></div>
      <ul class="rows">${D.rooms.map((r) => roomRow(r, maxRoom)).join("")}</ul>
      ${D.rooms.length ? "" : `<div class="nova-fim"><button type="button" class="btn nova room-nova" data-act="room-new">${ic("plus")}Novo cômodo</button></div>`}
    </section>` : "",
    bens: D.bensItems.length ? `<section class="sec" id="home-bens">
      <div class="sec-h"><h2>${secIc("home")}Bens</h2><a class="aside" href="#/bens">Ver todos</a></div>
      <ul class="ilist">${D.bensItems.toSorted((a, b) => vl(b) - vl(a)).slice(0, 5).map((it) => itemRow(it, { mode: "bens" })).join("")}</ul>
    </section>` : "",
    recentes: recent.length ? `<section class="sec" id="home-recentes">
      <div class="sec-h"><h2>${secIc("clock")}Últimos cadastros</h2><a class="aside" href="#/buscar?ord=new">Ver todos</a></div>
      <ul class="ilist">${recent.map((it) => itemRow(it)).join("")}</ul>
    </section>` : "" })}`;
  }
  /* 1.215.0: o que pede ação no Agora, em três cartões antes dos Cômodos, e o número vermelho ao lado do nome (o dono: «no lado
     do agora pode mostrar em vermelho o numero que importa: quantios acabaram e quantos acabam hoje ou nos próximos 5 dias.»;
     «vamos entender aquele numero que aparece no agora em vermelho por: tudo que eu preciso tomar alguma ação.»). Cada linha
     conta 1: o número é a soma das contagens dos títulos.
     Consumíveis acabando: os que já acabaram e os que acabam em até ACABA_LOGO dias, do que acabou há mais tempo ao que acaba
     depois (sem data ou arquivado não entra; 1.226.0: também pela validade, se vem antes do Dura até). O que já está na lista de compras do EconomIA sai (o dono: «se ele acaba daqui 5
     dias, mas já está na lista de compras do economia, pq ndai já não é uma 'pendencia' do inventaria»). 1.223.0, IN-R02: a
     linha é a da tela Consumíveis, com os mesmos botões; enquanto a pessoa toca no − ou no +, ela fica onde estava.
     Pendentes de lançamento: as notas fiscais lidas e não lançadas, as da janela da Nota fiscal (o dono: «no agora também deve
     mostrar em vermelho e mostrar no agora as nfces pendentes de lançamento»); o toque abre a revisão daquela, o X dispensa.
     Novidades para ler: as que ninguém abriu ainda (o novas do servidor), uma linha por equipamento ou app, os recalls primeiro
     (o dono: «tem que mostrar no agora também as novidades pendentes de leitura lá das pesquisas por IA»). */
  const ACABA_LOGO = 5;
  const acabamAte = (dias) => D.consItems.map((it) => [faltam(fimData({ ...it, ...(durToques.get(it.id) || {}).antes })), it]).filter(([n]) => n !== null && n <= dias)
    .sort((a, b) => a[0] - b[0] || a[1].name.localeCompare(b[1].name, "pt-BR")).map((x) => x[1]);
  const acabando = () => acabamAte(ACABA_LOGO).filter((it) => !(S.economia && NA_LISTA.has(it.id)));
  const novasLer = () => (newsOn() ? (S.novas || []).filter((n) => (n.tipo === "app" ? (n.pc ? pcOn() : appsOn()) : D.itemById.has(n.id))) : []);
  const notasLancar = () => (itensOn() || consOn() ? S.notas || [] : []);
  const AGORA_ACAO = { cons: acabando, notas: notasLancar, novas: novasLer }; // as linhas de cada cartão do que pede ação
  function acaoCard(id, n, lista, ver = "") {
    const [, icone, nome] = AGORA_CARTOES.find((x) => x[0] === id);
    return n ? `<section class="sec" id="home-${id}">
      <div class="sec-h"><h2>${secIc(icone)}<span>${nome}&nbsp;<span class="cnt">${int(n)}</span></span></h2>${ver}</div>
      ${lista}
    </section>` : "";
  }
  function acabandoCard() {
    const its = acabando();
    return acaoCard("cons", its.length, `<ul class="ilist">${its.map((it) => itemRow(it, { mode: "cons", acoes: true })).join("")}</ul>`,
      `<a class="aside" href="#/consumiveis">Ver todos</a>`);
  }
  const notaQtd = (p) => plural(p.qtd_itens, "item", "itens");
  const notaGasto = (p) => (p.gasto_duvida ? "Confira o gasto no GerencIA" : "Falta o gasto no GerencIA"); // 1.226.3: o gasto pode ter entrado lá
  function notasCard() {
    const ns = notasLancar();
    return acaoCard("notas", ns.length, `<ul class="nlist">${ns.map((p) => `<li><button type="button" class="nrow" data-act="nota-ver" data-id="${esc(p.chave)}"><span class="nb"><b>${esc(p.emitente)}</b>
        <span class="nm">${[p.data, notaQtd(p)].filter(Boolean).map(esc).join(" · ")}</span>${p.falta_gasto ? `<span class="nm nt ruim">${notaGasto(p)}</span>` : ""}</span><span class="val">${esc(money(p.total))}</span></button>
        <button type="button" class="btn ghost icon nfce-pend-x" data-act="nota-dispensar" data-id="${esc(p.chave)}" tabindex="-1" aria-label="Dispensar ${esc(p.emitente)}" title="Dispensar">${ic("close", "sm")}</button></li>`).join("")}</ul>`);
  }
  function novasCard() {
    const ns = novasLer();
    return acaoCard("novas", ns.length, `<ul class="nlist">${ns.map((n) => `<li><button type="button" class="nrow" data-act="nova-ver" data-id="${esc(n.id)}"><span class="nb"><b>${esc(n.nome)}</b>
        <span class="nm">${esc(n.onde)}</span><span class="nm nt${n.recall ? " ruim" : ""}">${esc(n.titulo)}</span></span>${ic("chev", "sm")}</button></li>`).join("")}</ul>`,
      `<a class="aside" href="#/pesquisas/novidades">Ver todas</a>`);
  }
  /* 1.224.0, IN-R01: as garantias que acabam de hoje a GAR_LOGO dias (o do graficos.py), a que acaba primeiro antes; o toque abre
     a ficha. Só informa: sem a contagem no título e fora do número vermelho. */
  const GAR_LOGO = 30;
  function garantiasCard() {
    const its = garOn() ? D.pat.map((it) => [garDias(it), it]).filter(([n]) => n !== null && n >= 0 && n <= GAR_LOGO)
      .sort((a, b) => a[0] - b[0] || a[1].name.localeCompare(b[1].name, "pt-BR")).map((x) => x[1]) : [];
    return its.length ? `<section class="sec" id="home-garantias">
      <div class="sec-h"><h2>${secIc("calendar")}Garantias vencendo</h2></div>
      <ul class="ilist">${its.map((it) => itemRow(it, { mode: "garantia" })).join("")}</ul>
    </section>` : "";
  }
  /* o número, na barra lateral e na aba do celular (o .side-badge e o .badge do ResolvIA), com a frase do CronologIA para quem
     usa o leitor de tela. Um cartão escondido na Ordem dos cartões não conta, nem com o Agora no Vamos começar (sem cartões);
     zero, sem número */
  let contaDia = "";
  function pintaConta() {
    const oc = cartoesGraf(S.settings.agora_ocultos, AGORA_IDS);
    const n = S.naoAbriu || (itensOn() && !D.rooms.length) ? 0 : Object.keys(AGORA_ACAO).reduce((s, id) => s + (oc.includes(id) ? 0 : AGORA_ACAO[id]().length), 0);
    const txt = `Agora: ${plural(n, "item precisa", "itens precisam")} de atenção`;
    contaDia = new Date().toDateString();
    for (const [sel, cls] of [['#side .nav a[href="#/"]', "side-badge"], ['#tabbar [data-tab="home"]', "badge"]]) {
      const a = $(sel);
      if (!a) continue;
      a.querySelector(`.${cls}`)?.remove();
      if (n) { a.setAttribute("aria-label", txt); a.insertAdjacentHTML("beforeend", `<span class="${cls}" title="${txt}">${n > 99 ? "99+" : n}</span>`); }
      else a.removeAttribute("aria-label");
    }
  }
  // os três cartões e o número mudam no lugar: a resposta do EconomIA chega depois da tela, e quem já escreve no Procurar não
  // perde nada (1.224.0: na virada do dia, também as Garantias vencendo)
  function pintaAgora() {
    pintaConta();
    if (base.name !== "home" || !$("#view > .hero")) return;
    const t = document.createElement("template");
    t.innerHTML = viewHome(); // a tela como ela fica agora (e as linhas da Ordem dos cartões)
    if ([".ordem-fim", ".ordem-vazio"].some((s) => !!t.content.querySelector(s) !== !!$(`#view > ${s}`))) { renderView(false); return; }
    const naTela = (el) => $(el.id ? `#${el.id}` : "#view > .ordem-fim");
    for (const id of [...Object.keys(AGORA_ACAO), "garantias"]) {
      const novo = t.content.querySelector(`#home-${id}`), velho = $(`#home-${id}`);
      if (novo && velho) {
        const foco = captureFocus();
        velho.querySelector(".cnt")?.replaceWith(novo.querySelector(".cnt"));
        velho.querySelector("ul").replaceWith(novo.querySelector("ul"));
        if (foco && foco.sec === velho.id) restoreFocus(foco); // o do teclado fica no cartão
      } else if (velho) velho.remove();
      else if (novo) {
        let depois = novo.nextElementSibling;
        while (!naTela(depois)) depois = depois.nextElementSibling;
        naTela(depois).before(novo);
        foldSecs();
      }
    }
  }
  /* Quem já está na lista de compras: o servidor pergunta ao EconomIA (e lembra por alguns minutos). A tela pede depois de
     desenhar, quando os consumíveis mudam e, aberta, a cada LISTA_VALE. Sem resposta, ninguém some e nada aparece na tela.
     1.226.1: de todos, e não só dos que acabam: o carrinho dizia Pôr do que já estava na lista, e o toque tirava. */
  const LISTA_VALE = 180000;
  let listaDe = "", listaEm = 0, listaPedida = false;
  function conferirLista() {
    const de = S.economia && !JANELA ? D.consItems.map((it) => `${it.id} ${it.name}`).join("\n") : "";
    if (!de || listaPedida || (de === listaDe && Date.now() - listaEm < LISTA_VALE)) return;
    listaPedida = true; listaDe = de; listaEm = Date.now();
    API.get("api/economia/na-lista").then((r) => { if (usaLista(r.na_lista, listaEm, r.na_lista_todos)) pintaAgora(); })
      .catch(() => { /* fica como está; pergunta de novo depois */ }).finally(() => { listaPedida = false; });
  }
  // marca os consumíveis com o que o servidor disse (todos ou, com um EconomIA de antes, os que acabam); um toque no carrinho depois
  // da pergunta (desde) vale mais. true: mudou quem aparece no Agora
  function usaLista(ids, desde, todos = false) {
    const na = new Set(Array.isArray(ids) ? ids : []), quais = () => acabando().map((it) => it.id).join(), antes = quais();
    for (const it of todos ? D.consItems : acabamAte(ACABA_LOGO)) if ((LISTA_EM.get(it.id) || 0) < desde && NA_LISTA.has(it.id) !== na.has(it.id)) marcaCompra(it.id, na.has(it.id), false);
    return quais() !== antes;
  }
  // as novidades por ler (novas) e as notas por lançar (notas) que o servidor mandou; a resposta de um pedido de antes da última
  // mudança daqui (desde) não traz de volta o que saiu. true: mudou
  const PEND_EM = { novas: 0, notas: 0 };
  function usaPend(k, lista, desde = Date.now()) {
    if (!Array.isArray(lista) || desde < PEND_EM[k]) return false;
    const mudou = JSON.stringify(lista) !== JSON.stringify(S[k] || []);
    S[k] = lista;
    return mudou;
  }
  // as notas mudaram: no Agora e, aberta, na janela da Nota fiscal (o notasJanela dela)
  let notasJanela = null;
  function poeNotas(lista, desde) {
    if (!usaPend("notas", lista, desde)) return;
    PEND_EM.notas = Date.now();
    pintaAgora();
    if (notasJanela) notasJanela();
  }
  // o X da linha, no Agora e na janela: a nota sai das Pendentes de lançamento; o Desfazer a põe de volta
  async function dispensarNota(chave, volta = false) {
    const n = (S.notas || []).find((x) => x.chave === chave);
    try {
      poeNotas((await API.post("api/nfce/dispensar", { chave, dispensada: !volta })).pendentes);
      if (!volta) toast(n ? `Nota dispensada: ${n.emitente}` : "Nota dispensada", { action: "Desfazer", onAction: () => dispensarNota(chave, true) });
    } catch (e) { fail(e); }
  }
  // alguém abriu as novidades daquele equipamento ou app (seenNews): a linha sai
  function novaLida({ item, pacote }) {
    const fica = (S.novas || []).filter((n) => (item ? !(n.itens || []).includes(item) : n.id !== pacote));
    PEND_EM.novas = Date.now();
    if (fica.length === (S.novas || []).length) return;
    S.novas = fica;
    pintaAgora();
  }
  // a linha abre a mesma janela da tela Pesquisas da IA, com o que está guardado no servidor
  function abrirNova(id) {
    const n = novasLer().find((x) => x.id === id);
    if (n && n.tipo === "app") openAppNews({ pacote: n.id, nome: n.nome, pc: n.pc === true }, true);
    else if (n) openNews(D.itemById.get(n.id), true);
  }
  // 1.193.0: os cartões do Agora na Ordem dos cartões, sem os escondidos, e no fim o botão dela (o mesmo dos Gráficos)
  function cartoesAgora(C) {
    const st = S.settings || {};
    AGORA_VISTOS = AGORA_CARTOES.filter(([id]) => C[id]);
    AGORA_VISTOS = ordemGraficos(st.agora_ordem, AGORA_IDS).map((id) => AGORA_VISTOS.find((x) => x[0] === id)).filter(Boolean);
    const h = graficosAMostrar(st, AGORA_IDS, "agora").map((id) => C[id] || "").join("");
    return (h || (AGORA_VISTOS.length ? `<p class="muted ordem-vazio">Todos os cartões estão escondidos. Mostre algum em Ordem dos cartões.</p>` : ""))
      + (AGORA_VISTOS.length ? `<button type="button" class="ordem-fim" data-act="agora-ordem">${ic("sliders-horizontal")}Ordem dos cartões</button>` : "");
  }
  const emptyMark = () => '<svg class="empty-mark" viewBox="0 0 74 50" aria-hidden="true"><path d="M18 2h52a2 2 0 0 1 2 2v42a2 2 0 0 1-2 2H18L2 33V17z" fill="none" stroke="currentColor" stroke-width="2.5"/><circle cx="17" cy="25" r="5" fill="none" stroke="currentColor" stroke-width="2.5"/></svg>';

  /* 1.216.0 (a revisão da primeira versão: sem nada cadastrado, os Itens e o Buscar falavam em filtros, e o Agora mostrava
     números zerados): o convite para o primeiro, o mesmo no Agora, nos Itens, no Buscar e nos Gráficos: o que cadastrar, e os
     botões (os itens moram num cômodo: sem nenhum, ele vem antes) */
  const catalogarBtn = (rid = "") => (aiOn() ? `<button type="button" class="btn" data-act="catalog"${rid ? ` data-room="${esc(rid)}"` : ""}>${ic("scan")}Catalogar itens com IA</button>` : "");
  const novoBtn = (rot, rid = "") => `<button type="button" class="btn nova" data-act="item-new"${rid ? ` data-room="${esc(rid)}"` : ""}>${ic("plus")}Adicionar ${rot}</button>`;
  const SO_NOME = "Basta o nome: a foto e o valor podem ficar para depois.";
  function primeiroItem() {
    if (itensOn() && !D.rooms.length) return { nome: "item", icone: "package", frase: "Os itens ficam dentro dos cômodos. Comece por um.",
      acts: `<button type="button" class="btn nova" data-act="room-new">${ic("plus")}Criar o primeiro cômodo</button>` };
    if (itensOn()) return { nome: "item", icone: "package", frase: `Sofá, geladeira, furadeira: o que fica dentro de casa. ${SO_NOME}`, acts: novoBtn("item") + catalogarBtn() };
    if (bensOn()) return { nome: "bem", icone: "home", frase: BENS_FRASE, acts: novoBtn("bem", bensId()) };
    return { nome: "consumível", icone: "drop", frase: CONS_FRASE, acts: novoBtn("consumível", consId()) };
  }
  const BENS_FRASE = "Casa, apartamento, terreno, carro, moto: o que tem valor e fica fora de casa.";
  const CONS_FRASE = "Pasta térmica, creme de massagem, pilhas: o que se gasta e se compra de novo.";
  function nadaAinda() {
    const c = primeiroItem();
    return `<div class="mscreen"><div class="empty">${emptyMark()}<h2>Nenhum ${c.nome} ainda</h2><p>${c.frase}</p><div class="acts">${c.acts}</div></div></div>`;
  }

  // -- cômodo
  // 1.226.0, IN-R05: a zona de um endereço (o nome como está ou sem os acentos); "" se o cômodo não tem mais
  const zonaDe = (id, nome) => { const zs = nome ? zonesOf(id) : []; return zs.find((z) => z === nome) || zs.find((z) => norm(z).trim() === norm(nome).trim()) || ""; };
  const zonaAqui = () => (base.name === "room" ? zonaDe(base.id, base.q && base.q.zona) : "");
  // a tela de uma zona (o QR Code da etiqueta): o nome dela, o cômodo e só os itens dela
  function viewZona(r, zona) {
    const list = (D.byRoom.get(r.id) || []).filter((i) => i.zone === zona), total = list.reduce((t, i) => t + vl(i), 0);
    return `
    <section class="rhead">
      <div class="rhead-top">
        <div class="rhead-name"><span class="mt lg">${esc(r.code)}</span>${pontoRoom(r.id)}<h1>${esc(zona)}</h1>
          <div class="stats"><span>${esc(r.name)}</span><span><b>${int(list.length)}</b> ${list.length === 1 ? "item" : "itens"}</span></div>
        </div>
        <div class="rhead-val"><div class="big">${moneyR(total)}</div><div class="small">${pctFmt(pct(total, D.roomTotals.get(r.id) || 0))} do cômodo</div></div>
      </div>
      <div class="rhead-acts"><a class="btn" href="#/c/${encodeURIComponent(r.id)}">${ic("rooms")}Ver o cômodo</a>
        <button type="button" class="btn" data-act="etiqueta" data-room="${esc(r.id)}" data-zona="${esc(zona)}">${ic("printer")}Imprimir etiqueta</button></div>
    </section>
    <div id="zones">${zonesHtml(r.id)}</div>`;
  }
  function viewRoom(id, zona = "") {
    const r = D.roomById.get(id);
    if (!r) return `<div class="empty">${emptyMark()}<h2>Cômodo não encontrado</h2><p>Ele pode ter sido apagado ou renomeado.</p><div class="acts"><a class="btn" href="#/comodos">${ic("rooms")}Ver os cômodos</a></div></div>`;
    if (zona) return viewZona(r, zona);
    const list = D.byRoom.get(id) || [];
    const total = D.roomTotals.get(id) || 0;
    const photos = r.photos || [];
    const zones = new Set(list.map((i) => i.zone || "Sem zona"));
    return `
    <section class="rhead">
      <div class="rhead-top">
        <div class="rhead-name"><span class="mt lg">${esc(r.code)}</span>${pontoRoom(id)}<h1>${esc(r.name)}</h1>
          <div class="stats"><span><b>${int(list.length)}</b> ${list.length === 1 ? "item" : "itens"}</span>${zonesOn() ? `<span><b>${int(zones.size)}</b> ${zones.size === 1 ? "zona" : "zonas"}</span>` : ""}<span><b>${int(photos.length)}</b> ${photos.length === 1 ? "foto" : "fotos"}</span>${confQuando(id)}</div>
        </div>
        <div class="rhead-val"><div class="big">${moneyR(total)}</div><div class="small">${pctFmt(pct(total, D.houseTotal))} ${D.bensItems.length ? "da casa" : "do patrimônio"}</div></div>
      </div>
      ${/* 1.139.0 (o dono, com o print do alto do cômodo: "e daí tira o editar cômodo daqui"): o Editar cômodo é o lápis da
        linha do cômodo em Mais › Cômodos (a aba Cômodos no celular; a barra lateral no computador). 1.225.0 e 1.226.0: o que se
        faz com o cômodo, em botões à vista (o dono: "Deixar as opções embaixo, nada de três pontinhos") */
      list.length ? `<div class="rhead-acts"><a class="btn" href="${hashOf({ name: "room", id, conferir: true })}">${ic("conferir")}Conferir</a>
        <button type="button" class="btn" data-act="etiqueta" data-room="${esc(id)}">${ic("printer")}Imprimir etiqueta</button></div>` : ""}
    </section>
    ${/* 1.138.0 (o dono: "agrupar por coloca abaixo do filtrar neste comodo"; "criar opção abrir e fechar tudo nesta tela"):
      a busca, com o Abrir tudo e o Fechar tudo dos grupos à direita (sem a busca, no fim da linha fina), e logo embaixo o
      Agrupar por (o «O alto das listas» do PADROES.md); as fotos do cômodo vêm depois */ ""}
    ${list.length > 6 ? `<div class="busca-linha">${procurar(`data-input="room-filter" data-room="${esc(id)}"`, "Procurar neste cômodo", roomFilter[id])}${dobrarGrupos("#zones")}</div>` : ""}
    ${list.length ? agruparHtml("comodo-agrupar", comodoOpcoes(), comodoComo(), "comodo-agrupar") : ""}
    <div class="strip" role="list" aria-label="Fotos do cômodo">
      ${photos.map((p, i) => {
        const n = (D.photoItems.get(p.file) || []).length;
        return `<div class="phi" role="listitem" aria-label="${esc(p.label || `Foto ${i + 1}`)}"><button type="button" class="ph" data-act="viewer-room" data-room="${esc(id)}" data-i="${i}" aria-label="${esc(p.label || `Foto ${i + 1}`)}">
          <img src="${esc(src(p.file))}" alt="" width="72" height="72" loading="lazy" decoding="async">${n ? `<span class="cnt">${plural(n, "item", "itens")}</span>` : ""}</button></div>`;
      }).join("")}
      <div class="phi" role="listitem"><button type="button" class="ph add" data-act="room-photo-add" data-room="${esc(id)}">${ic("plus")}Foto do cômodo</button></div>
    </div>
    <div id="zones">${zonesHtml(id)}</div>`;
  }
  function zonesHtml(id) {
    const zona = zonaAqui(), todos = D.byRoom.get(id) || [], all = zona ? todos.filter((i) => i.zone === zona) : todos;
    if (!all.length) {
      return `<div class="empty">${emptyMark()}<h2>Nenhum item aqui ainda</h2><p>${SO_NOME}</p>
        <div class="acts">${novoBtn("item", id)}${catalogarBtn(id)}</div></div>`;
    }
    const toks = tokens((!zona && roomFilter[id]) || ""); // a tela de uma zona não tem a busca nem o Agrupar por
    const list = toks.length ? all.filter((it) => matches(it, toks)) : all;
    if (!list.length) return buscaNada("room-filter");
    // 1.109.0 (o dono: "cadê a opção de agrupar?", no cômodo): Agrupar por Zona (com as zonas ligadas), Categoria ou Nenhum;
    // cada grupo com o ícone, o nome, quantos e o valor, que fecha pelo nome (o aparelho lembra)
    // 1.138.0: o Agrupar por saiu daqui para logo embaixo da busca (viewRoom), antes das fotos do cômodo
    const como = zona ? "" : comodoComo();
    // 1.142.0 (o dono: "dentro dos itens da parte de cômodos poder selecionar vários e alterar, abrir a mesma de alteração em
    // lote do Buscar"): a linha da contagem (quantos e a soma, o Fechar tudo e o Selecionar, como nos Consumíveis); marcados,
    // o Pôr à venda e o Alterar do Buscar (o selEdit)
    const sel = SEL && SEL_TELA === "room" && SEL_ROOM === id ? SEL : null;
    if (sel) { const ok = new Set(all.map((i) => i.id)); for (const k of [...sel]) if (!ok.has(k)) sel.delete(k); }
    const n = sel ? sel.size : 0;
    const topo = sel
      ? `<div class="ssum sel"><button type="button" class="btn ghost icon sm" data-act="sel-end" aria-label="Cancelar seleção">${ic("close")}</button>
        <span class="sel-n">${n ? plural(n, "selecionado", "selecionados") : "Selecionar"}</span>
        <button type="button" class="btn ghost sm" data-act="sel-all">${ic("checks", "sm")}${n && list.length && list.every((i) => sel.has(i.id)) ? "Nenhum" : "Todos"}</button></div>`
      : `<div class="ssum"><span class="ssum-n">${plural(list.length, "item", "itens")} · <b>${moneyR(list.reduce((t, i) => t + vl(i), 0))}</b></span>${all.length > 6 ? "" : dobrarGrupos("#zones")}<button type="button" class="sel-go" data-act="sel-start">${ic("checks", "sm")}Selecionar</button></div>`;
    const pe = sel ? selBarra(n, plural(n, "item", "itens"), "sel-venda", "tag", "Pôr à venda") : "";
    const linhas = (its) => `<ul class="ilist">${its.map((it) => itemRow(it, { toks, mode: "room", ...(sel ? { pick: sel.has(it.id) } : { acoes: true }) })).join("")}</ul>`;
    // 1.179.0 (o dono: "Abrir e fechar tudo deve sempre aparecer, mesmo quando marcado nenhum, padrão, todos os apps"): o Nenhum é um grupo só, Itens, que fecha, com o Abrir tudo
    if (!como) return `${topo}${grupoHtml("comodo-fechados", `${id}::${zona || "todos"}`, "Itens", "grid", `${plural(list.length, "item", "itens")}<b>${moneyR(list.reduce((s, i) => s + vl(i), 0))}</b>`, linhas(list))}${pe}`;
    const groups = new Map();
    for (const it of list) {
      const k = como === "zona" ? it.zone || "Sem zona" : CAT[it.cat] ? it.cat : "outros";
      if (!groups.has(k)) groups.set(k, []);
      groups.get(k).push(it);
    }
    const ordered = como === "zona"
      ? [...groups.entries()].sort((a, b) => Math.min(...a[1].map((i) => i.seq || 0)) - Math.min(...b[1].map((i) => i.seq || 0)))
      : CATS.map(([k]) => k).filter((k) => groups.has(k)).map((k) => [k, groups.get(k)]);
    return topo + ordered.map(([k, its]) => grupoHtml("comodo-fechados", `${id}:${como}:${k}`, como === "zona" ? k : CAT[k] || "Outros", como === "zona" ? "pin" : "grid",
      `${plural(its.length, "item", "itens")}<b>${moneyR(its.reduce((s, i) => s + vl(i), 0))}</b>`, linhas(its), "", como === "zona" ? "" : corCat(k))).join("") + pe;
  }
  const comodoOpcoes = () => [...(zonesOn() ? [["zona", "Zona", "pin"]] : []), ["cat", "Categoria", "grid"], ["", "Nenhum", "sort"]];
  const comodoComo = () => { const k = LS.get("comodo-agrupar", null); const ops = comodoOpcoes(); return ops.some(([o]) => o === k) ? k : ops[0][0]; };
  // -- 1.225.0, IN-R44: Conferir um cômodo (#/c/<id>/conferir): em cada item, Está aqui ou Não achei, e o mesmo toque tira. A marca
  // pinta na hora e vai para o servidor (o conferencia.py, em room.conf), para parar aqui e continuar noutro aparelho. Terminada,
  // ficam o dia e, para cada um que não achou, o que fazer com o item.
  // CONF, por cômodo: marcas (as que faltam mandar), indo (as que estão indo; um pedido por vez) e nova (o Conferir de novo: o fim da
  // conferência que estava na tela; se outra pessoa já começou a nova, vale a dela)
  const CONF = {};
  const confItens = (id) => (D.byRoom.get(id) || []).filter((it) => !it.lentTo); // o emprestado está com outra pessoa
  function confDe(id) { // o estado() do conferencia.py, já com as marcas que faltam mandar
    const f = CONF[id] || {}, r = (D.roomById.get(id) || {}).conf || {}, c = f.nova && f.nova === r.fim ? {} : r, its = confItens(id);
    const m = new Map([...(c.aqui || []).map((i) => [i, "aqui"]), ...(c.nao || []).map((i) => [i, "nao"]), ...Object.entries({ ...f.indo, ...f.marcas })]);
    const nao = its.filter((it) => m.get(it.id) === "nao");
    return { fim: c.fim || "", ultima: c.fim || c.antes || "", n: c.n || 0, its, nao, feitos: nao.length + its.filter((it) => m.get(it.id) === "aqui").length, marca: (iid) => m.get(iid) || "" };
  }
  // no alto do cômodo: «Conferindo: 12 de 30» ou «Conferido em 25/12/2026»
  function confQuando(id) {
    const e = confDe(id);
    if (!e.fim && e.feitos) return `<span>Conferindo: <b>${int(e.feitos)}</b> de ${int(e.its.length)}</span>`;
    return e.ultima ? `<span>Conferido em <b>${dataCurta(e.ultima)}</b></span>` : "";
  }
  const confBarra = (e) => `<b>${int(e.feitos)}</b> de ${int(e.its.length)}`;
  function viewConferir(id) {
    if (!D.roomById.has(id)) return viewRoom(id); // o Cômodo não encontrado
    const e = confDe(id), emp = (D.byRoom.get(id) || []).filter((it) => it.lentTo);
    if (e.fim) return confFim(id, e);
    if (!e.its.length) {
      return `<div class="mscreen conferir"><div class="empty">${emptyMark()}<h2>Nenhum item para conferir</h2>${emp.length ? "<p>Os emprestados ficam de fora.</p>" : ""}
        <div class="acts"><a class="btn" href="${hashOf({ name: "room", id })}">${ic("rooms")}Ver o cômodo</a></div></div></div>`;
    }
    const linha = (it) => itemRow(it, { mode: "room", pe: `<div class="pick-grid" role="group" aria-label="${esc(it.name)}">${[["aqui", "check", "Está aqui"], ["nao", "close", "Não achei"]].map(([v, icone, nome]) => {
      const on = e.marca(it.id) === v;
      return `<button type="button" class="pk${on ? " on" : ""}" data-act="conf-marca" data-id="${esc(it.id)}" data-v="${v}" aria-pressed="${on}">${ic(icone, "sm")}${nome}</button>`;
    }).join("")}</div>` });
    const grupo = (k, nome, icone, its) => grupoHtml("conferir-fechados", `${id}:${k}`, nome, icone,
      `<span data-slot="conf-g">${int(its.filter((it) => e.marca(it.id)).length)} de ${int(its.length)}</span>`, `<ul class="ilist">${its.map(linha).join("")}</ul>`);
    // quem anda pelo cômodo vai de zona em zona: com as zonas ligadas, um grupo para cada uma
    const zona = (it) => it.zone || "Sem zona", zonas = zonesOn() ? [...new Set(e.its.map(zona))] : [];
    return `<div class="mscreen conferir">
      <p class="muted">Dá para parar e continuar depois.</p>
      ${e.its.length > 6 ? campoBusca("conf", "Procurar neste cômodo", dobrarGrupos(".mscreen.conferir")) : ""}
      ${zonas.length ? zonas.map((z) => grupo(`z:${z}`, z, "pin", e.its.filter((it) => zona(it) === z))).join("") : grupo("todos", "Itens", "grid", e.its)}
      ${emp.length ? grupoHtml("conferir-fechados", `${id}:emp`, "Emprestados", "user", plural(emp.length, "item", "itens"), `<ul class="ilist">${emp.map((it) => itemRow(it, { mode: "room" })).join("")}</ul>`) : ""}
      <div class="selbar conf-pe"><p class="conf-n" role="status" data-slot="conf-n">${confBarra(e)}</p><button type="button" class="btn primary" data-act="conf-terminar">${ic("check")}Terminar</button></div>
    </div>`;
  }
  // terminada: o dia, quantos estavam aqui e os que não achou, cada um com o que fazer
  function confFim(id, e) {
    const bt = (it, act, icone, nome) => `<button type="button" class="btn${act === "item-apagar" ? " danger" : ""}" data-act="${act}" data-id="${esc(it.id)}">${ic(icone)}${nome}</button>`;
    const linha = (it) => itemRow(it, { mode: "room", pe: `<div class="conf-acts" role="group" aria-label="${esc(it.name)}">${bt(it, "conf-achei", "achei", "Achei")}${bt(it, "item-move", "move", "Mudar de lugar")}${bt(it, "venda-vendido", "check", "Vendido")}${bt(it, "item-apagar", "trash", "Apagar")}</div>` });
    return `<div class="mscreen conferir">
      <section class="panel" id="conf-fim"><h2>${secIc("conferir")}Conferido em ${dataCurta(e.fim)}</h2>
        <p class="lead">${!e.n ? "Nenhum item estava aqui." : e.n === 1 ? "1 item estava aqui." : `${e.nao.length ? "" : "Os "}${int(e.n)} itens estavam aqui.`}</p>
        <div class="sec-acao"><button type="button" class="btn" data-act="conf-nova">${ic("refresh")}Conferir de novo</button></div></section>
      ${e.nao.length ? grupoHtml("conferir-fechados", `${id}:nao`, "Não achei", "close", plural(e.nao.length, "item", "itens"), `<ul class="ilist">${e.nao.map(linha).join("")}</ul>`) : ""}
    </div>`;
  }
  // as marcas e as contas no lugar, sem desenhar a lista de novo: a linha tocada não sai de baixo do dedo
  function confPinta(id) {
    const e = confDe(id);
    for (const b of $$('#view [data-act="conf-marca"]')) {
      const on = e.marca(b.dataset.id) === b.dataset.v;
      b.classList.toggle("on", on); b.setAttribute("aria-pressed", String(on));
    }
    for (const z of $$("#view .conferir .zone")) { const n = $('[data-slot="conf-g"]', z); if (n) n.textContent = `${int($$(".pk.on", z).length)} de ${int($$(".conf-li", z).length)}`; }
    const n = $('#view [data-slot="conf-n"]');
    if (n) n.innerHTML = confBarra(e);
  }
  const confFila = (id) => (CONF[id] ||= { marcas: {}, indo: null, nova: false, vez: Promise.resolve() });
  // o que falta mandar fica também no aparelho: recarregar a tela sem conexão não perde a marca, que vai quando o app abre de novo
  const confGuarda = () => LS.set("conferir-fila", Object.fromEntries(Object.entries(CONF)
    .map(([id, f]) => [id, { em: f.em, nova: f.nova, marcas: { ...f.indo, ...f.marcas } }]).filter(([, f]) => Object.keys(f.marcas).length)));
  function confVolta() {
    const velhas = [];
    for (const [id, f] of Object.entries(LS.get("conferir-fila", {}))) {
      const r = D.roomById.get(id);
      if (CONF[id] || !r) continue;
      if (!(Date.now() - f.em < 864e5)) { velhas.push(r.name); continue; } // 1.226.0: com mais de um dia, mudaria uma conferência que já terminou
      Object.assign(confFila(id), f);
      confManda(id);
    }
    if (!velhas.length) return;
    confGuarda();
    toast(`As marcas feitas sem conexão em ${joinE(velhas)} têm mais de um dia e não entraram. Confira de novo.`, { error: true, ms: 9000 });
  }
  function confMarca(id, iid, v) {
    const f = confFila(id);
    f.marcas[iid] = confDe(id).marca(iid) === v ? "" : v;
    f.em = Date.now();
    confGuarda();
    confPinta(id);
    confManda(id);
  }
  // um pedido por vez, com tudo o que foi marcado até ali; mais: o terminar
  const confManda = (id, mais = null) => { const f = confFila(id); return (f.vez = f.vez.then(() => confEnvia(id, f, mais))); };
  async function confEnvia(id, f, mais) {
    const vao = f.marcas, tem = Object.keys(vao).length > 0;
    if (!tem && !mais) return;
    f.marcas = {}; f.indo = vao;
    try {
      const res = await API.post(`api/rooms/${encodeURIComponent(id)}/conferir`, { ...(f.nova ? { de_novo: f.nova } : {}), ...(tem ? { marcas: vao } : {}), ...mais });
      Object.assign(f, { indo: null, nova: false, avisou: false });
      confGuarda();
      confChegou(id, res);
      if (base.name !== "room" || base.id !== id) return;
      if (base.conferir && !res.room.conf.fim) { confPinta(id); return; }
      renderView(false);
      if (base.conferir) window.scrollTo(0, 0); // terminou, aqui ou noutro aparelho
    } catch (e) {
      f.indo = null;
      if (e.semRede || e.status === 401 || e.status === 403 || e.status >= 500) { // as marcas ficam na tela e vão quando ele voltar
        f.marcas = { ...vao, ...f.marcas };
        clearTimeout(f.espera);
        if (tem) f.espera = setTimeout(() => confManda(id), e.semRede ? 5000 : 20000);
        if (mais) fail(e); else if (f.avisou !== e.message) { f.avisou = e.message; toast(`${e.curto || e.message} As marcas vão sozinhas quando voltar.`, { error: true, ms: 7000 }); } // cada motivo, uma vez
        return;
      }
      f.nova = false; confGuarda();
      fail(e);
      try { await loadData(); refreshAll(); } catch { /* o checkRev tenta de novo */ }
    }
  }
  function confChegou(id, res) {
    const r = D.roomById.get(id);
    if (r) r.conf = res.room.conf;
    if (res.rev <= S.rev + 1) setRev(res.rev); // mais que isso, outro aparelho gravou no meio: o checkRev traz o resto
  }
  async function confTerminar(id, b) {
    const e = confDe(id), falta = e.its.length - e.feitos, resto = falta ? await confResto(falta) : "";
    if (falta && !resto) return; // fechou a janela: continua conferindo
    b.disabled = true;
    await confManda(id, { terminar: true, resto });
    b.disabled = false;
  }
  // na hora de terminar, o que vale para os que ficaram sem marca: "aqui", "nao" ou "" (fechou a janela)
  function confResto(n) {
    return new Promise((resolve) => {
      let r = "";
      const entry = openDialog({
        cls: "modal narrow", label: "Terminar a conferência",
        html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("conferir", "Terminar a conferência")}</h2><button type="button" class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
          <div class="dlg-b"><p class="muted dlg-intro">${n === 1 ? "1 item ficou sem marca. Está aqui?" : `${int(n)} itens ficaram sem marca. Estão aqui?`}</p></div>
          <div class="dlg-f"><button type="button" class="btn" data-r="nao">${ic("close")}Não achei</button><button type="button" class="btn primary" data-r="aqui">${ic("check")}${n === 1 ? "Está aqui" : "Estão aqui"}</button></div></div>`,
        onClose: () => resolve(r),
      });
      entry.dlg.addEventListener("click", (e) => {
        const b = e.target.closest("[data-r], [data-x]");
        if (b) { r = b.dataset.r || ""; requestClose(entry, { force: true }); }
      });
    });
  }
  async function confAchei(it) { // depois de terminada, a marca vai direto; com o Desfazer
    const grava = async (v) => { confChegou(it.room, await API.post(`api/rooms/${encodeURIComponent(it.room)}/conferir`, { marcas: { [it.id]: v } })); refreshAll(); };
    try {
      await grava("aqui");
      toast(`${it.name}: está aqui`, { action: "Desfazer", onAction: () => grava("nao").catch(fail) });
    } catch (e) { fail(e); }
  }
  function confNova(id) { // a nova só começa na primeira marca: quem sai sem marcar nada fica com a de antes
    confFila(id).nova = ((D.roomById.get(id) || {}).conf || {}).fim || false;
    LS.set("conferir-fechados", LS.get("conferir-fechados", []).filter((k) => !k.startsWith(`${id}:`))); // os grupos começam abertos
    renderView(false);
    window.scrollTo(0, 0);
  }
  const confSai = () => { for (const [id, f] of Object.entries(CONF)) if (f.nova && !f.indo && !Object.keys(f.marcas).length && !(base.conferir && base.id === id)) f.nova = false; };
  // -- Bens (Mais > Bens): Imóveis, Veículos e Outros, cada grupo com o total
  function viewBens() { // com bens, adicionar é o + de baixo (ou o Adicionar do alto, no computador): sem botão repetido
    const rid = D.bens ? D.bens.id : BENS_NEW;
    const add = `<button type="button" class="btn nova" data-act="item-new" data-room="${esc(rid)}">${ic("plus")}Adicionar bem</button>`;
    if (!D.bensItems.length) {
      return `<div class="mscreen"><div class="empty">${emptyMark()}<h2>Nenhum bem ainda</h2>
        <p>${BENS_FRASE}</p><div class="acts">${add}</div></div></div>`;
    }
    // 1.151.0: o Agrupar por, com o Tipo (de início), a Garantia (com a garantia ligada) e o Nenhum por último
    const opcoes = [["tipo", "Tipo", "layers"], ...(garOn() ? [["garantia", "Garantia", "calendar"]] : []), ["", "Nenhum", "sort"]];
    const pedido = LS.get("bens-agrupar", "tipo"), como = opcoes.some(([k]) => k === pedido) ? pedido : "tipo";
    const porValor = (a, b) => vl(b) - vl(a);
    const porGar = (a, b) => String(a.warranty || "9").localeCompare(String(b.warranty || "9")) || porValor(a, b);
    const groups = como === "garantia"
      ? BENS_GAR.map(([k, name]) => [name, D.bensItems.filter((it) => bensGar(it) === k).sort(k === "sem" ? porValor : porGar), k === "acabou" ? "acabou" : ""])
      : BENS_GROUPS.map(([k, name]) => [name, D.bensItems.filter((it) => bensGroup(it) === k).sort(porValor)]);
    const cheios = groups.filter(([, its]) => its.length);
    const linhas = (its) => `<ul class="ilist">${its.map((it) => itemRow(it, { mode: it.cat === "imoveis" || it.cat === "veiculos" ? "room" : "bens", ...(sel ? { pick: sel.has(it.id) } : { acoes: true }) })).join("")}</ul>`;
    // 1.139.0 (o dono, com o print do grupo Imóveis: "opção para selecionar vários e alterar as informações, deixar alterar o tipo a
    // garantia"): a linha da contagem (quantos e a soma), com o Fechar tudo e o Selecionar, como nos Consumíveis; marcados, o
    // Alterar muda o Tipo e a Garantia até (o selEditBens)
    const sel = SEL && SEL_TELA === "bens" ? SEL : null;
    if (sel) { const ok = new Set(D.bensItems.map((i) => i.id)); for (const id of [...sel]) if (!ok.has(id)) sel.delete(id); }
    const n = sel ? sel.size : 0;
    const topo = sel
      ? `<div class="ssum sel"><button type="button" class="btn ghost icon sm" data-act="sel-end" aria-label="Cancelar seleção">${ic("close")}</button>
        <span class="sel-n">${n ? plural(n, "selecionado", "selecionados") : "Selecionar"}</span>
        <button type="button" class="btn ghost sm" data-act="sel-all">${ic("checks", "sm")}${n && n === D.bensItems.length ? "Nenhum" : "Todos"}</button></div>`
      : `<div class="ssum"><span class="ssum-n">${plural(D.bensItems.length, "bem", "bens")} · <b>${moneyR(D.bensTotal)}</b></span><button type="button" class="sel-go" data-act="sel-start">${ic("checks", "sm")}Selecionar</button></div>`;
    return `<div class="mscreen bens">
      ${campoBusca("bens", "Procurar bem", dobrarGrupos(".mscreen.bens"))}
      ${agruparHtml("bens-agrupar", opcoes, como, "bens-agrupar")}
      ${topo}
      ${como ? cheios.map(([name, its, cls]) => grupoHtml("bens-fechados", name, name, como === "garantia" ? "calendar" : { "Imóveis": "home", "Veículos": "car" }[name] || "gem",
        `${plural(its.length, "bem", "bens")}<b>${moneyR(its.reduce((t, i) => t + vl(i), 0))}</b>`, linhas(its), cls || "")).join("")
        : grupoHtml("bens-fechados", "-", "Bens", "home", `${plural(D.bensItems.length, "bem", "bens")}<b>${moneyR(D.bensItems.reduce((t, i) => t + vl(i), 0))}</b>`, linhas(D.bensItems.toSorted(porValor)))}
      ${sel ? selBarra(n, plural(n, "bem", "bens")) : ""}
    </div>`;
  }
  // 1.108.0, o padrão da família (o dono: "deixa tudo bem bonito nesse padrão"; o modelo é o dos Consumíveis): o Agrupar por
  // num bloco dele, que fecha pelo título (fechado, o escolhido ao lado; o aparelho lembra), com as escolhas do mesmo tamanho
  // numa linha; e cada grupo com o ícone, o nome, a contagem e a seta, que fecha pelo título (o aparelho lembra).
  // 1.132.0 (o dono: "colocar os filtros e o agrupar por dentro de algum card para ficar com as bordas padrões dos apps"):
  // o bloco vem dentro do cartão `.alto-lista`; no Buscar (`solto`), o cartão é um só para o Filtros e o Agrupar por
  function agruparHtml(key, opcoes, atual, act, solto = false) {
    if (opcoes.length < 2) return "";  // o PADROES.md: só com duas escolhas ou mais (com uma só, os grupos dela ficam)
    const shut = altoFechado(key);
    const nome = (opcoes.find(([k]) => k === atual) || opcoes.find(([k]) => k === "") || opcoes[0])[1];
    return `${solto ? "" : `<div class="alto-lista">`}<div class="agrupar${shut ? " fechado" : ""}">
      <button type="button" class="agrupar-l" id="${key}-l" tabindex="-1" data-act="agrupar-dobra" data-k="${key}" aria-expanded="${!shut}">${ic("layers", "sm")}<span>Agrupar por</span>${shut ? `<span class="agrupar-val">· ${esc(nome)}</span>` : ""}${ic("chev", "sm seta")}</button>
      <div class="seg agrupar-seg" role="group" aria-labelledby="${key}-l" style="--n:${opcoes.length}"${shut ? " hidden" : ""}>${opcoes.map(([k, v, i]) => `<button type="button" data-act="${act}" data-v="${k}" aria-pressed="${atual === k}">${ic(i, "sm")}<span>${v}</span></button>`).join("")}</div></div>${solto ? "" : "</div>"}`;
  }
  // 1.134.0 (o dono, com o print das Vendas: "opção de abrir e fechar tudo"): o Abrir tudo e o Fechar tudo dos grupos de uma
  // lista (o grupoHtml), ao lado da busca; com um grupo, já aparece (data-min="1")
  const dobrarGrupos = (escopo) => `<button type="button" class="dobrar-tudo" data-cabecas="section.zone > .zone-h" data-escopo="${escopo}" data-min="1" hidden></button>`;
  function grupoHtml(ls, key, name, icone, conta, corpo, cls = "", cor = "") { // cor: a da categoria do grupo
    const shut = new Set(LS.get(ls, [])).has(key);
    return `<section class="zone dobra-z${shut ? " fechada" : ""}${cls ? ` ${cls}` : ""}" data-zk="${esc(key)}" data-ls="${ls}" data-resultados>
        <button type="button" class="zone-h" tabindex="-1" data-act="grupo-dobra" aria-expanded="${!shut}"><h3><span class="zone-ic"${cor ? ` data-accent="${esc(cor)}"` : ""} aria-hidden="true">${ic(icone)}</span>${esc(name)}</h3><span class="zs">${conta}</span>${ic("chev", "sm seta")}</button>
        ${corpo}</section>`;
  }
  // -- 1.115.0 (o dono: "criar nova aba na parte mais chamada vendas, e criar a possibilidade de marcar itens para venda";
  // "Ao marcar como vendido solicitar se quer adicionar este recebido"): Mais › Vendas. O que está à venda (agrupado, com
  // o preço pedido) e, no fim, recolhidos, os Vendidos (com o Desfazer, o recebimento no GerencIA e o Apagar).
  const aVenda = () => D.items.concat(D.bensItems || []).filter((it, i, a) => it.sale && a.findIndex((x) => x.id === it.id) === i);
  // ------------------------------------------------------------------ Anexos (1.180.0)
  // o dono: «Pode fazer conforme todas suas sugestões»: a nota fiscal, a garantia e o manual de um item da casa ou de um
  // bem; a escritura, o IPVA, o seguro e o CRLV de um bem; o recibo de um vendido. PDF ou foto, até 6 por item, até 15 MB
  // cada. Cada um: Baixar, Ler com a IA (só com Usar IA: sugestões que a pessoa confere), Mandar ao Gemini Notebook (só com o
  // CorrerIA conectado) e Apagar. O número de série do arquivo não é lido nem guardado (1.186.0, o dono: "pode deletar essa
  // info inutil": sem a nota que dizia isso na ficha e no Editar).
  const ANX_MAX = 6, ANX_MB = 15;
  const anxTipo = (t) => ({ "application/pdf": "PDF", "image/jpeg": "JPG", "image/png": "PNG", "image/webp": "WebP" }[t] || "Arquivo");
  const anxTam = (n) => (n >= 1048576 ? `${nf1.format(n / 1048576)} MB` : `${int(Math.max(1, Math.round((+n || 0) / 1024)))} KB`);
  const anxUrl = (id, a) => `api/items/${encodeURIComponent(id)}/anexos/${encodeURIComponent(a.file)}`;
  const anxDono = (id) => D.itemById.get(id) || (S.sold || []).find((v) => v.id === id) || null;
  const anxDe = (id, file) => ((anxDono(id) || {}).anexos || []).find((a) => a.file === file) || null;
  function anxStatus(a) {
    const s = ((S.notebook || {}).envios || {})[a.file];
    if (!s) return a.nb ? { txt: "Na fila para o Gemini Notebook" } : null;
    if (s.estado === "enviado") return { txt: `Enviado ao Gemini Notebook em ${dataCurta(s.em).slice(0, 5) || "?"}` };
    if (s.estado === "repetido") return { txt: "Já estava no Gemini Notebook" };
    if (s.estado === "erro") return { txt: `Não foi ao Gemini Notebook${s.motivo ? `: ${s.motivo}` : ""}`, erro: true };
    return { txt: "Na fila para o Gemini Notebook" };
  }
  function anexoLinha(it, a, vendido) {
    const st = anxStatus(a), fid = esc(it.id), ff = esc(a.file);
    return `<li class="anx" data-file="${ff}"><div class="anx-t">${ic(a.tipo === "application/pdf" ? "file" : "image")}<span class="anx-n"><b>${esc(a.nome)}</b>
        <span>${anxTipo(a.tipo)} · ${anxTam(a.tam)}${a.em ? ` · ${esc(dataCurta(a.em))}` : ""}</span>${st ? `<span class="anx-nb${st.erro ? " fim" : ""}">${esc(st.txt)}</span>` : ""}</span></div>
      <div class="anx-b" data-sc-grade><a class="btn sm" data-act="anexo-baixar" href="${esc(anxUrl(it.id, a))}" download="${esc(a.nome)}">${ic("download", "sm")}Baixar</a>
        ${aiOn() && !vendido ? `<button type="button" class="btn sm tema" data-act="anexo-ler" data-id="${fid}" data-file="${ff}">${ic("spark", "sm")}Ler com a IA</button>` : ""}
        ${(S.notebook || {}).conectado ? `<button type="button" class="btn sm" data-act="anexo-nb" data-id="${fid}" data-file="${ff}">${ic("send", "sm")}Mandar ao Gemini Notebook</button>` : ""}
        <button type="button" class="btn sm danger" data-act="anexo-apagar" data-id="${fid}" data-file="${ff}">${ic("trash", "sm")}Apagar</button></div></li>`;
  }
  // 1.186.0 (o dono: "em telas grandes, deixa os botoes ali na mesma linha do nome do arquivo alinhados na direita"; "em telas
  // grandes aqui deixar os botões em 2 linhas"): a linha do anexo segue a largura da lista (container query no style.css): com
  // 720 px ou mais, uma linha; de 480 a 719, os botões em duas colunas iguais; menos, como no celular. Nas duas colunas, um
  // nome de botão que não cabe leva a lista ao jeito do celular (.anx-aperta): o nome do botão nunca quebra
  const anxRO = window.ResizeObserver ? new ResizeObserver((es) => { for (const e of es) anxAperta(e.target); }) : null;
  function anxAperta(ul) {
    if (!ul.isConnected) { anxRO.unobserve(ul); return; }
    ul.classList.remove("anx-aperta");
    const w = ul.clientWidth;
    if (w >= 480 && w < 720 && $$(".anx-b > .btn", ul).some((b) => b.scrollWidth > b.clientWidth + 1)) ul.classList.add("anx-aperta");
  }
  let anxPedido = false;
  if (anxRO && window.MutationObserver) new MutationObserver(() => {
    if (anxPedido) return;
    anxPedido = true;
    requestAnimationFrame(() => { anxPedido = false; for (const ul of $$(".anx-l:not([data-anx-obs])")) { ul.dataset.anxObs = "1"; anxRO.observe(ul); } });
  }).observe(document.documentElement, { childList: true, subtree: true });
  // o miolo da seção (a ficha, o Editar e os vendidos usam o mesmo; o data-anexos é redesenhado a cada mudança)
  function anexosMiolo(it, { vendido = false } = {}) {
    const ls = it.anexos || [], fid = esc(it.id);
    const dica = vendido ? "O recibo da venda, em PDF ou foto." : isBens(it.room) ? "A escritura, o IPVA, o seguro, o CRLV: em PDF ou foto."
      : "A nota fiscal, a garantia, o manual: em PDF ou foto.";
    return `${ls.length ? `<ul class="anx-l">${ls.map((a) => anexoLinha(it, a, vendido)).join("")}</ul>` : `<p class="muted anx-vazio">${dica}</p>`}
      ${ls.length < ANX_MAX ? `<div class="anx-add"><button type="button" class="btn" data-act="anexo-add" data-id="${fid}">${ic("plus")}Adicionar arquivo</button>
        ${CAMERA ? `<button type="button" class="btn" data-act="anexo-cam" data-id="${fid}">${ic("camera")}Tirar foto</button>` : ""}</div>`
        : `<p class="muted anx-vazio">Já são ${ANX_MAX} anexos, o máximo. Apague um para pôr outro.</p>`}`;
  }
  function anexosHtml(it, opts = {}) {
    const n = (it.anexos || []).length;
    return `<h3 class="inews-h">${ic("clip")}Anexos${n ? ` (${int(n)})` : ""}</h3><div data-anexos="${esc(it.id)}"${opts.vendido ? " data-vendido" : ""}>${anexosMiolo(it, opts)}</div>`;
  }
  function anxRedesenhar(id) {
    const it = anxDono(id);
    for (const el of $$(`[data-anexos="${CSS.escape(id)}"]`)) {
      if (!it) { el.innerHTML = ""; continue; }
      el.innerHTML = anexosMiolo(it, { vendido: el.hasAttribute("data-vendido") });
      const h = el.previousElementSibling;
      if (h && h.matches(".inews-h")) h.innerHTML = `${ic("clip")}Anexos${(it.anexos || []).length ? ` (${int(it.anexos.length)})` : ""}`;
    }
  }
  function anxGuardar(it, rev) {
    setRev(rev);
    if (it.soldAt) S.sold = (S.sold || []).map((v) => (v.id === it.id ? it : v));
    else { upsertItem(it); derive(); }
    refreshAll();
    anxRedesenhar(it.id);
  }
  function anexoEscolher(id, foto = false) {
    const it = anxDono(id);
    if (!it) return;
    const cabem = ANX_MAX - (it.anexos || []).length;
    if (cabem <= 0) { toast(`Já são ${ANX_MAX} anexos, o máximo.`); return; }
    if (foto) { camera((fs) => anexoEnviar(id, fs), { max: 1, title: "Foto do documento" }); return; }
    const inp = document.createElement("input");
    inp.type = "file"; inp.accept = "application/pdf,image/jpeg,image/png,image/webp"; inp.multiple = MULTI_PICK && cabem > 1; inp.hidden = true;
    inp.addEventListener("change", () => { const fs = [...(inp.files || [])]; inp.remove(); if (fs.length) anexoEnviar(id, fs); });
    inp.addEventListener("cancel", () => inp.remove());
    document.body.appendChild(inp); inp.click();
  }
  async function anexoEnviar(id, files) {
    const it = anxDono(id);
    if (!it) return;
    const cabem = ANX_MAX - (it.anexos || []).length;
    if (files.length > cabem) toast(cabem > 0 ? `Cabem mais ${plural(cabem, "anexo", "anexos")}: os outros ficaram de fora.` : `Já são ${ANX_MAX} anexos, o máximo.`);
    let foram = 0;
    for (const f of files.slice(0, Math.max(0, cabem))) {
      if (f.size > ANX_MB * 1048576) { toast(`${f.name || "O arquivo"} passa de ${ANX_MB} MB.`, { error: true }); continue; }
      try {
        const res = await API.raw("POST", `api/items/${encodeURIComponent(id)}/anexos?nome=${encodeURIComponent(f.name || "")}`, f);
        anxGuardar(res.item, res.rev); foram++;
      } catch (e) { fail(e); }
    }
    if (foram) toast(foram === 1 ? "Anexo guardado" : `${int(foram)} anexos guardados`);
  }
  async function anexoApagar(id, file) {
    const a = anxDe(id, file);
    if (!a) return;
    const ok = await confirmBox({ title: "Apagar o anexo?", body: `<b>${esc(a.nome)}</b> sai do item e o arquivo é apagado de vez.`, ok: "Apagar", danger: true });
    if (!ok) return;
    try { const res = await API.del(anxUrl(id, a)); anxGuardar(res.item, res.rev); toast("Anexo apagado"); }
    catch (e) { fail(e); }
  }
  async function anexoNotebook(id, file) {
    const a = anxDe(id, file);
    if (!a) return;
    const ok = await confirmBox({ title: "Mandar ao Gemini Notebook?", ok: "Mandar",
      body: `<b>${esc(a.nome)}</b> vai pelo CorrerIA para o Gemini Notebook. Se o arquivo tiver o número de série, o número vai junto.` });
    if (!ok) return;
    try {
      const res = await API.post(`${anxUrl(id, a)}/notebook`);
      setRev(res.rev); a.nb = new Date().toISOString();
      S.notebook = { ...(S.notebook || {}), envios: { ...((S.notebook || {}).envios || {}), [file]: res.status } };
      anxRedesenhar(id);
      toast("Na fila: o CorrerIA manda ao Gemini Notebook");
    } catch (e) { fail(e); }
  }
  // o status dos que foram mandados, de novo ao abrir a ficha (o CorrerIA escreve como foi)
  async function loadNotebook(id) {
    try { S.notebook = await API.get("api/notebook"); anxRedesenhar(id); } catch { /* fica o de antes */ }
  }
  // Ler com a IA: a data da compra, o valor, a loja e o fim da garantia; a pessoa marca o que usar (nada é gravado sozinho)
  function anexoLer(id, file) {
    const it0 = D.itemById.get(id), a = anxDe(id, file);
    if (!it0 || !a || !aiOn()) return;
    let sug = null;
    const entry = openDialog({
      cls: "modal", label: "Ler com a IA",
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("spark", "Ler com a IA")}</h2><button type="button" class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <div class="dlg-b"><p class="muted anx-lendo" data-slot="anx-ler" aria-live="polite"><span class="spin"></span>Lendo ${esc(a.nome)}…</p></div>
        <div class="dlg-f"><button type="button" class="btn primary" data-ok disabled>${ic("check")}Usar os marcados</button></div></div>`,
    });
    const slot = $('[data-slot="anx-ler"]', entry.dlg), okB = $("[data-ok]", entry.dlg);
    const atual = (k) => (k === "comprado_em" ? (+it0.value ? `o valor é de ${dataCurta(it0.valueAt || it0.createdAt)}` : "")
      : k === "valor" ? (+it0.value ? `agora ${money(+it0.value)}` : "agora sem valor")
      : k === "garantia_ate" ? (it0.warranty ? `agora ${dataCurta(it0.warranty)}` : "agora sem garantia") : "vai para os Detalhes");
    const mostra = (k, v) => (k === "valor" ? money(v) : k === "loja" ? v : dataCurta(v));
    const NOMES = [["comprado_em", "Comprado em"], ["valor", "Valor"], ["loja", "Loja"], ...(garOn() ? [["garantia_ate", "Garantia até"]] : [])];
    API.post(`${anxUrl(id, a)}/ler`).then((r) => {
      if (!document.contains(slot)) return;
      sug = r.sugestoes || {};
      const ks = NOMES.filter(([k]) => sug[k] !== undefined && sug[k] !== "");
      slot.classList.remove("muted");
      slot.outerHTML = ks.length
        ? `<div data-slot="anx-ler"><p class="help">Marque o que a IA acertou e toque em Usar os marcados.</p>
          <ul class="nlist anx-sug">${ks.map(([k, t]) => `<li><label class="nrow"><span class="nfce-ck"><input type="checkbox" class="fcheck nfce-chk" value="${k}" checked><span class="pk" aria-hidden="true">${ic("check", "sm")}</span></span>
            <span class="anx-sug-t"><b>${t}</b><span>${esc(mostra(k, sug[k]))}</span><small>${esc(atual(k))}</small></span></label></li>`).join("")}</ul></div>`
        : `<p class="muted" data-slot="anx-ler">A IA não achou a data da compra, o valor, a loja nem a garantia neste arquivo.</p>`;
      okB.disabled = !ks.length;
    }).catch((e) => { if (document.contains(slot)) { slot.className = "formerr"; slot.textContent = e.message; } });
    entry.dlg.addEventListener("click", async (e) => {
      if (e.target.closest("[data-x]")) { requestClose(entry, { force: true }); return; }
      if (!e.target.closest("[data-ok]") || !sug) return;
      const marcados = $$("input.fcheck:checked", entry.dlg).map((x) => x.value);
      if (!marcados.length) { requestClose(entry, { force: true }); return; }
      const it = D.itemById.get(id) || it0, body = { _base: it.updatedAt }, antes = { value: +it.value || 0, valueAt: it.valueAt || it.createdAt, warranty: it.warranty || "", details: it.details || "" };
      if (marcados.includes("valor")) body.value = sug.valor;
      if (marcados.includes("comprado_em")) body.valueAt = sug.comprado_em;
      if (marcados.includes("garantia_ate")) body.warranty = sug.garantia_ate;
      if (marcados.includes("loja")) body.details = [antes.details, `Loja: ${sug.loja}`].filter(Boolean).join("\n");
      okB.disabled = true;
      try {
        const res = await API.put(`api/items/${encodeURIComponent(id)}`, body);
        setRev(res.rev); upsertItem(res.item); derive(); refreshAll();
        requestClose(entry, { force: true });
        toast("Item atualizado com o anexo", { action: "Desfazer", onAction: async () => {
          const volta = { _base: res.item.updatedAt, value: antes.value, details: antes.details, ...(garOn() ? { warranty: antes.warranty } : {}) };
          if (marcados.includes("comprado_em") || marcados.includes("valor")) volta.valueAt = antes.valueAt;
          try { const r2 = await API.put(`api/items/${encodeURIComponent(id)}`, volta); setRev(r2.rev); upsertItem(r2.item); derive(); refreshAll(); toast("Desfeito"); }
          catch (er) { fail(er); }
        } });
      } catch (er) { okB.disabled = false; fail(er); }
    });
  }
  // os vendidos: o recibo da venda numa janela (a linha não tem ficha)
  function openAnexosVendido(id) {
    const v = (S.sold || []).find((x) => x.id === id);
    if (!v) return;
    const entry = openDialog({
      cls: "modal", label: `Anexos de ${v.name}`,
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("clip", esc(v.name))}</h2><button type="button" class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <div class="dlg-b"><div class="inews anx-vend">${anexosHtml(v, { vendido: true })}</div></div></div>`,
    });
    entry.dlg.addEventListener("click", (e) => { if (e.target.closest("[data-x]")) requestClose(entry, { force: true }); });
  }
  function vendaHtml(it) {
    const s = it.sale, bt = (act, icone, txt, cls = "") => `<button type="button" class="btn${cls}" data-act="${act}" data-id="${esc(it.id)}">${ic(icone)}${txt}</button>`;
    return `<h3 class="inews-h">${ic("tag")}Venda</h3>
      ${s ? `<p class="venda-l" data-slot="venda-l"><b>À venda</b>${s.price ? ` · pedindo ${esc(money(s.price))}` : ""}${s.note ? ` · ${esc(s.note)}` : ""}</p>` : ""}
      <div class="venda-b">${s ? bt("venda-vendido", "check", "Vendido", " primary") + bt("venda-por", "tag", "Alterar venda") + bt("venda-tirar", "close", "Tirar da venda")
        : bt("venda-por", "tag", "Pôr à venda") + bt("venda-vendido", "check", "Vendido")}</div>`;
  }
  function viewVendas() {
    const its = aVenda().sort((a, b) => String((b.sale || {}).at || "").localeCompare(String((a.sale || {}).at || "")));
    const vendidos = (S.sold || []).toSorted((a, b) => String(b.soldAt || "").localeCompare(String(a.soldAt || "")) || String(b.soldTs || "").localeCompare(String(a.soldTs || "")));
    if (!its.length && !vendidos.length) {
      // 1.123.0 (o dono: "Opção aqui para adicionar um item a venda direto por essa tela"): com a lista vazia, o Pôr à venda (o + também)
      return `<div class="mscreen"><div class="empty">${emptyMark()}<h2>Nada à venda</h2><p>Escolha um item da casa ou um bem.</p>
        <div class="acts"><button type="button" class="btn" data-act="venda-escolher">${ic("tag")}Pôr à venda</button></div></div></div>`;
    }
    const como = LS.get("vendas-agrupar", "comodo");
    const chave = (it) => como === "cat" ? (isArea(it.room) ? "Bens" : CAT[it.cat] || "Outros") : como === "comodo" ? (D.roomById.get(it.room) || {}).name || "Outros" : "";
    const nomes = [...new Set(its.map(chave))].sort((a, b) => a.localeCompare(b, "pt-BR"));
    const pedido = its.reduce((t, i) => t + (+(i.sale || {}).price || 0), 0);
    // 1.140.0 (o dono, com o print de Vendas: "criar recurso de selecionar vários e permitir alterar o percentual do preço que
    // quero vender - igual do cadastro"): o Selecionar da família, como nos Consumíveis: na linha da contagem (o Fechar tudo à
    // esquerda dele) ou segurando o dedo numa linha; em cima o X, quantos e o Todos; embaixo o Alterar (o selEditVenda)
    const sel = SEL && SEL_TELA === "vendas" ? SEL : null;
    if (sel) { const ok = new Set(its.map((i) => i.id)); for (const id of [...sel]) if (!ok.has(id)) sel.delete(id); }
    const ns = sel ? sel.size : 0;
    const lista = (ls) => `<ul class="ilist">${ls.map((it) => itemRow(it, { mode: "venda", ...(sel ? { pick: sel.has(it.id) } : { acoes: true }) })).join("")}</ul>`;
    const linhaV = (v) => `<li class="vend" data-vid="${esc(v.id)}"><div class="vend-t"><b>${esc(v.name)}</b>
        <span>${esc(money(v.soldValue || 0))} · ${esc(dataCurta(v.soldAt))}${v.soldRoom ? ` · ${esc(v.soldRoom)}` : ""}${v.soldReceived ? " · no GerencIA" : ""}</span></div>
      <div class="vend-b"><button type="button" class="btn sm" data-act="vendido-desfazer" data-id="${esc(v.id)}">${ic("history", "sm")}Desfazer</button>
        ${S.gerenciaRecebe && !v.soldReceived && +v.soldValue ? `<button type="button" class="btn sm" data-act="vendido-receber" data-id="${esc(v.id)}">${ic("wallet", "sm")}Lançar no GerencIA</button>` : ""}
        ${anxOn() ? `<button type="button" class="btn sm" data-act="vendido-anexos" data-id="${esc(v.id)}">${ic("clip", "sm")}Anexos${(v.anexos || []).length ? ` (${int(v.anexos.length)})` : ""}</button>` : ""}
        <button type="button" class="btn sm danger" data-act="vendido-apagar" data-id="${esc(v.id)}">${ic("trash", "sm")}Apagar</button></div></li>`;
    return `<div class="mscreen vendas">
      ${campoBusca("vendas", "Procurar item", dobrarGrupos(".mscreen.vendas"))}
      ${its.length ? `${agruparHtml("vendas-agrupar", [["comodo", "Cômodo", "rooms"], ["cat", "Categoria", "grid"], ["", "Nenhum", "sort"]], como, "vendas-agrupar")}
        ${sel ? `<div class="ssum sel"><button type="button" class="btn ghost icon sm" data-act="sel-end" aria-label="Cancelar seleção">${ic("close")}</button>
          <span class="sel-n">${ns ? plural(ns, "selecionado", "selecionados") : "Selecionar"}</span>
          <button type="button" class="btn ghost sm" data-act="sel-all">${ic("checks", "sm")}${ns && ns === its.length ? "Nenhum" : "Todos"}</button></div>`
        : `<div class="ssum"><span class="ssum-n">${plural(its.length, "item à venda", "itens à venda")}${pedido ? ` · <b>${esc(money(pedido))}</b>` : ""}</span><button type="button" class="sel-go" data-act="sel-start">${ic("checks", "sm")}Selecionar</button></div>`}
        ${como ? nomes.map((n) => { const ls = its.filter((i) => chave(i) === n); const ck = como === "cat" && (CATS.find(([, v]) => v === n) || [])[0]; return grupoHtml("vendas-fechados", n, n, isBens(ls[0].room) ? "home" : como === "cat" ? "grid" : "rooms", plural(ls.length, "item", "itens"), lista(ls), "", ck ? corCat(ck) : como === "comodo" ? corRoom(ls[0].room) : ""); }).join("") : grupoHtml("vendas-fechados", "-", "À venda", "tag", plural(its.length, "item", "itens"), lista(its))}
        ${sel ? selBarra(ns, plural(ns, "item", "itens"), "sel-tirar-venda", "close", "Tirar da venda") : ""}`
        : `<p class="muted vendas-nada">Nada à venda agora.</p>`}
      ${vendidos.length ? `<details class="news-out vendidos"${document.querySelector(".vendidos[open]") ? " open" : ""}><summary>${ic("chev", "sm")}${oti("archive")}Vendidos (${int(vendidos.length)})</summary>
        <p class="vend-soma">${esc(money(vendidos.reduce((t, v) => t + (+v.soldValue || 0), 0)))} no total</p><ul class="vend-l">${vendidos.map(linhaV).join("")}</ul></details>` : ""}
    </div>`;
  }
  // 1.123.0: Pôr à venda por Mais › Vendas (o + da barra e o botão da lista vazia): os itens da casa e os bens que não estão à
  // venda, com a busca no alto; o toque abre o preço pedido e a observação, como na ficha
  function openVendaEscolher() {
    const its = D.items.concat(D.bensItems || []).filter((it, i, a) => !it.sale && !isCons(it.room) && a.findIndex((x) => x.id === it.id) === i)
      .sort((a, b) => a.name.localeCompare(b.name, "pt-BR"));
    if (!its.length) { toast("Nenhum item para pôr à venda."); return; }
    const onde = (it) => [(D.roomById.get(it.room) || {}).name || "", vl(it) > 0 ? money(vl(it)) : ""].filter(Boolean).join(" · "); // 1.216.0: o valor de hoje, como nas outras telas
    const entry = openDialog({
      cls: "modal", label: "Pôr à venda",
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("tag", "Pôr à venda")}</h2><button type="button" class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <div class="dlg-b">${procurar('data-vq data-input="venda-q"', "Procurar item")}
          ${buscaNada("venda-q", " data-vq-nada hidden")}
          <ul class="nlist venda-esc" data-resultados>${its.map((it) => `<li data-t="${esc(dobra(`${it.name} ${onde(it)}`))}"><button type="button" class="nrow" data-vid="${esc(it.id)}"><span class="nb"><b>${esc(it.name)}</b><span class="nm">${esc(onde(it))}</span></span>${ic("chev", "sm")}</button></li>`).join("")}</ul></div></div>`,
    });
    const dlg = entry.dlg, inp = $("[data-vq]", dlg), nada = $("[data-vq-nada]", dlg);
    const filtra = () => {
      const q = dobra(inp.value);
      let algum = false;
      $$(".venda-esc > li", dlg).forEach((li) => { const v = !q || temTudo(li.dataset.t, q); li.hidden = !v; if (v) algum = true; });
      nada.hidden = algum;
    };
    inp.addEventListener("input", filtra);
    dlg.addEventListener("click", (e) => {
      if (e.target.closest("[data-x]")) { requestClose(entry, { force: true }); return; }
      const b = e.target.closest("[data-vid]"), it = b && D.itemById.get(b.dataset.vid);
      if (it) finalizeThen(entry, () => openVendaPor(it));
    });
  }
  // 1.129.0 (o dono: "Poder colocar um percentual, exemplo -20% ou 20% onde o preço será vendido com base neste valor
  // calculado"; "Poder colocar vários itens a venda"): o Percentual sobre o valor (o de cada item, o de hoje com o Valor de
  // hoje ligado) calcula o preço pedido; com vários itens (Buscar › Selecionar › Pôr à venda), cada um pelo seu valor
  const PCTS = [-30, -20, -10, 10, 20, 30];
  const pctDe = (t) => {
    const m = /^\s*([+\-−–]?)\s*(\d{1,3}(?:[.,]\d{1,2})?)\s*%?\s*$/.exec(String(t || ""));
    if (!m) return null;
    const p = parseFloat(m[2].replace(",", ".")) * (m[1] && m[1] !== "+" ? -1 : 1);
    return p > -100 && p <= 500 ? p : null;
  };
  const comPct = (v, p) => Math.round(v * (1 + p / 100) * 100) / 100;
  const pctRotulo = (p) => `${p > 0 ? "+" : "−"}${numTxt(Math.abs(p))}%`;
  function openVendaPor(arg) {
    const its = (Array.isArray(arg) ? arg : [arg]).filter(Boolean);
    if (!its.length) return;
    const um = its.length === 1, it = its[0], s = um ? it.sale || {} : {}, editar = um && !!it.sale;
    const base = new Map(its.map((i) => [i.id, Math.round((vl(i) || 0) * 100) / 100]));
    const comValor = its.filter((i) => base.get(i.id) > 0).length;
    const titulo = editar ? "À venda" : um ? "Pôr à venda" : `Pôr ${plural(its.length, "item", "itens")} à venda`;
    const pctCampo = comValor ? `<div class="field" data-f="pct"><span class="lbl" id="vp-pct-l">Percentual sobre o valor</span>
            <p class="help">${um ? `O valor do item: ${esc(money(base.get(it.id)))}.` : `Sobre o valor de cada um.${comValor < its.length ? ` ${plural(its.length - comValor, "item sem valor fica", "itens sem valor ficam")} sem preço.` : ""}`}</p>
            <div class="chips vp-pcts" role="radiogroup" aria-labelledby="vp-pct-l">${PCTS.map((p) => `<label class="chip"><input type="radio" name="vp-pct" value="${p}">${icTxt("tag", pctRotulo(p))}</label>`).join("")}</div>
            <div class="vp-outro"><input id="vp-pct" class="input" name="pct" inputmode="text" placeholder="Outro: -15 ou 15" autocomplete="off" aria-label="Outro percentual"><span aria-hidden="true">%</span></div></div>` : "";
    const podeMerc = um && (aiOn() || serpMercOn());
    let mercJob = null, mercTimer = null, mercGen = 0;
    const entry = openDialog({
      cls: "modal narrow", label: titulo,
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("tag", titulo)}</h2><button class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <form class="dlg-b" data-vp><div class="form">
          ${pctCampo}
          ${"" /* 1.138.2 (o dono, no Pôr à venda: "sugerir o valor atual do item"): o preço pedido começa no valor (a base do
                  percentual, o de hoje com o Valor de hoje ligado); À venda (editar) mostra o gravado; sem valor, vazio */}
          ${um ? `<div class="field"><label for="vp-preco">Preço de venda</label><div class="money"><input id="vp-preco" class="input" name="preco" inputmode="decimal" value="${esc(moneyInput(editar ? s.price : base.get(it.id)))}" placeholder="Opcional" autocomplete="off"></div>${podeMerc ? `<div class="vp-merc" data-vp-merc></div>` : ""}</div>`
            : `<ul class="vp-lista" data-vp-lista></ul>`}
          <div class="field"><label for="vp-nota">Observação</label><textarea id="vp-nota" class="input grow" rows="1" name="nota" maxlength="200" placeholder="Opcional" autocomplete="off">${esc(s.note || "")}</textarea></div>
          <div class="formerr" data-err hidden></div>
        </div></form>
        <div class="dlg-f"><button class="btn primary" data-ok>${ic("check")}${editar ? "Salvar" : "Pôr à venda"}</button></div></div>`,
      onClose: () => { mercGen++; clearTimeout(mercTimer); if (mercJob) API.del(`api/mercado/${mercJob}`).catch(() => {}); mercJob = null; },
    });
    const form = $("[data-vp]", entry.dlg), err = $("[data-err]", entry.dlg);
    const mercSlot = $("[data-vp-merc]", entry.dlg);
    const pintaVpMerc = (m) => {
      if (!mercSlot) return;
      if (m && m.preco_medio) {
        const faixa = m.preco_min && m.preco_max && m.preco_min !== m.preco_max ? ` (entre ${money(m.preco_min)} e ${money(m.preco_max)})` : "";
        mercSlot.innerHTML = `<p class="help">Preço de mercado: <b>${esc(money(m.preco_medio))}</b>${esc(faixa)}.</p>
          <div class="vp-merc-bts"><button type="button" class="btn" data-vp-usar="${m.preco_medio}">${ic("check")}Usar este preço</button>
            <button type="button" class="btn" data-vp-buscar>${ic("refresh")}Buscar de novo</button></div>`;
      } else {
        mercSlot.innerHTML = `<div class="vp-merc-bts"><button type="button" class="btn" data-vp-buscar>${ic("search")}Buscar preço de mercado</button></div>`;
      }
    };
    const buscaVpMerc = async () => {
      if (!mercSlot) return;
      const my = ++mercGen;
      clearTimeout(mercTimer);
      if (mercJob) { API.del(`api/mercado/${mercJob}`).catch(() => {}); mercJob = null; }
      mercSlot.innerHTML = `<p class="help">Pesquisando preço de mercado…</p>`;
      try { mercJob = (await API.post("api/mercado", { item: it.id })).id; }
      catch (e) { if (my === mercGen) mercSlot.innerHTML = `<p class="formerr">${esc(e.message)}</p><div class="sec-acao"><button type="button" class="btn" data-vp-buscar>${ic("search")}Buscar preço de mercado</button></div>`; return; }
      const poll = async () => {
        if (my !== mercGen) return;
        let st;
        try { st = await API.get(`api/mercado/${mercJob}`); }
        catch (e) { if (my === mercGen) mercSlot.innerHTML = `<p class="formerr">${esc(e.message)}</p>`; return; }
        if (my !== mercGen) return;
        if (st.stage === "busy") { mercTimer = setTimeout(poll, 1000); return; }
        API.del(`api/mercado/${mercJob}`).catch(() => {}); mercJob = null;
        if (st.stage === "error") { mercSlot.innerHTML = `<p class="formerr">${esc(st.msg || "Não consegui pesquisar.")}</p><div class="sec-acao"><button type="button" class="btn" data-vp-buscar>${ic("search")}Buscar preço de mercado</button></div>`; return; }
        pintaVpMerc(st.mercado || {});
      };
      poll();
    };
    if (mercSlot) {
      pintaVpMerc(null);
      API.get(`api/mercado?item=${encodeURIComponent(it.id)}`).then((r) => { if (document.contains(entry.dlg) && r && r.preco_medio) pintaVpMerc(r); }).catch(() => {});
      mercSlot.addEventListener("click", (e) => {
        const usar = e.target.closest("[data-vp-usar]");
        if (usar) {
          form.preco.value = moneyInput(+usar.dataset.vpUsar);
          $$('input[name="vp-pct"]', entry.dlg).forEach((r) => (r.checked = false));
          if (form.pct) form.pct.value = "";
          return;
        }
        if (e.target.closest("[data-vp-buscar]")) buscaVpMerc();
      });
    }
    const pct = () => { const r = $('input[name="vp-pct"]:checked', entry.dlg); return r ? +r.value : form.pct ? pctDe(form.pct.value) : null; };
    const lista = () => {
      const ul = $("[data-vp-lista]", entry.dlg);
      if (!ul) return;
      const p = pct();
      ul.innerHTML = its.map((i) => {
        const b = base.get(i.id), preco = p != null && b > 0 ? comPct(b, p) : (i.sale || {}).price || 0;
        return `<li><span class="vp-n">${esc(i.name)}</span><span class="vp-v">${preco ? esc(money(preco)) : "Sem preço"}</span></li>`;
      }).join("");
    };
    const aplicarPct = () => {
      const p = pct();
      if (um && p != null && base.get(it.id) > 0) form.preco.value = moneyInput(comPct(base.get(it.id), p));
      lista();
    };
    lista();
    entry.dlg.addEventListener("change", (e) => {
      if (e.target.name === "vp-pct") { if (form.pct) form.pct.value = ""; aplicarPct(); }
    });
    entry.dlg.addEventListener("input", (e) => {
      if (e.target === form.pct) { $$('input[name="vp-pct"]', entry.dlg).forEach((r) => (r.checked = false)); if (pctDe(form.pct.value) != null) aplicarPct(); else lista(); }
      else if (um && e.target === form.preco) { $$('input[name="vp-pct"]', entry.dlg).forEach((r) => (r.checked = false)); if (form.pct) form.pct.value = ""; } // o preço escrito à mão vale
    });
    const go = async () => {
      if (form.pct && form.pct.value.trim() && pctDe(form.pct.value) == null) { err.hidden = false; err.textContent = "Percentual: um número de -99 a 500, como -20 ou 20."; return; }
      const nota = form.nota.value.trim();
      try {
        if (um) {
          const res = await API.put(`api/items/${encodeURIComponent(it.id)}`, { sale: { price: form.preco.value.trim(), note: nota }, _base: it.updatedAt });
          setRev(res.rev); upsertItem(res.item); derive();
          finalizeThen(entry, () => { refreshAll(); toast(editar ? "Venda salva" : "À venda"); });
          return;
        }
        const p = pct();
        const todo = its.map((i) => ({ id: i.id, sale: { ...(p != null && base.get(i.id) > 0 ? { price: comPct(base.get(i.id), p) } : {}), ...(nota ? { note: nota } : {}) } }));
        const antes = its.map((i) => ({ id: i.id, sale: i.sale || false }));
        const res = await API.post("api/items/bulk", { items: todo });
        if (SEL) SEL = new Set(); // feita a mudança, os itens ficam desmarcados (como no Alterar)
        setRev(res.rev); res.items.forEach(upsertItem); derive();
        finalizeThen(entry, () => {
          refreshAll();
          toast(`${plural(res.items.length, "item", "itens")} à venda`, { action: "Desfazer", onAction: async () => {
            try { const back = await API.post("api/items/bulk", { items: antes }); setRev(back.rev); back.items.forEach(upsertItem); derive(); refreshAll(); }
            catch (er) { fail(er); }
          } });
        });
      } catch (e) { err.hidden = false; err.textContent = e.message; }
    };
    form.addEventListener("submit", (e) => { e.preventDefault(); go(); });
    // 1.140.3 (o PADROES.md: "O Enter salva quando o campo é de uma linha só"): o formulário tem dois campos de texto e o botão
    // fora dele, então o navegador não envia sozinho; o Enter num campo de uma linha (o Preço pedido, o Outro percentual) salva
    form.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.isComposing && e.target.matches("input:not([type=radio]):not([type=checkbox])")) { e.preventDefault(); go(); } });
    guardaCampos(entry); // 1.121.0: «Salvar as mudanças?»
    entry.dlg.addEventListener("click", (e) => { if (e.target.closest("[data-x]")) requestClose(entry); if (e.target.closest("[data-ok]")) go(); });
  }
  // -- 1.157.0: Substituir e Arquivar (os consumíveis). O dono: "eu fui no mercado e comprei outra marca de sabonete, não quer
  // dizer que a que tinha nunca mais vai ser comprada… eu quero substituir mas posso ficar transicionando entre os
  // consumíveis": o antigo vai para os arquivados (o parecer fica guardado) e pode voltar, substituindo o que estiver em uso.
  function arqHtml(it) {
    const bt = (act, icone, txt, cls = "") => `<button type="button" class="btn${cls}" data-act="${act}" data-id="${esc(it.id)}">${ic(icone)}${txt}</button>`;
    if (it.archived) {
      const nv = it.replacedBy ? D.itemById.get(it.replacedBy) : null;
      return `<h3 class="inews-h">${ic("archive")}Arquivado</h3>
        <p class="venda-l" data-slot="arq-l"><b>Desde ${esc(dataCurta(it.archived))}</b>${nv ? ` · no lugar: <a href="#/i/${encodeURIComponent(nv.id)}">${esc(nv.name)}</a>` : ""}</p>
        <div class="venda-b">${bt("item-reativar", "archive-restore", "Voltar a usar", " primary")}</div>`;
    }
    return `<h3 class="inews-h">${ic("swap")}Trocar de produto</h3>
      <div class="venda-b">${bt("item-substituir", "swap", "Substituir") + bt("item-arquivar", "archive", "Arquivar")}</div>`;
  }
  // -- 1.178.0: o Amei e o Odiei. Na ficha, Vocês gostaram?, os dois botões (um toque marca e pergunta o porquê; o
  // marcado, outro toque tira) e o porquê, com quem marcou e quando; na linha, o coração. Tudo com o Desfazer.
  function gostoHtml(it) {
    const g = gostoDe(it);
    const bt = (v, icone) => `<button type="button" class="btn gosto-b ${v}" data-act="item-gosto" data-v="${v}" data-id="${esc(it.id)}" aria-pressed="${!!(g && g.v === v)}">${ic(icone)}${GOSTO_NOME[v]}</button>`;
    const quem = g ? [g.by, g.at ? dataCurta(g.at) : ""].filter(Boolean).join(", ") : "";
    return `<h3 class="inews-h">${ic("heart")}Vocês gostaram?</h3>
      <div class="venda-b gosto-bs">${bt("amei", "heart")}${bt("odiei", "thumbs-down")}</div>
      ${g ? `<p class="venda-l gosto-l" data-slot="gosto-l">${g.por ? `<b>Por quê:</b> ${esc(g.por)}` : "Sem o porquê."}${quem ? `<small> · ${esc(quem)}</small>` : ""}</p>
      <div class="venda-b"><button type="button" class="btn" data-act="gosto-por" data-id="${esc(it.id)}">${ic("edit")}${g.por ? "Mudar o porquê" : "Escrever o porquê"}</button></div>` : ""}`;
  }
  // o Desfazer volta o gosto de antes (com o porquê, o quando e o quem) ou tira
  function desfazGosto(it, antes, msg) {
    toast(msg, { action: "Desfazer", onAction: async () => {
      try {
        const r = await API.post(`api/items/${encodeURIComponent(it.id)}/gosto`, antes ? { gosto: antes.v, porque: antes.por || "", at: antes.at, by: antes.by } : { gosto: "" });
        setRev(r.rev); upsertItem(r.item); derive(); refreshAll();
      } catch (e) { fail(e); }
    } });
  }
  async function mudarGosto(it, v, { perguntar = false, aviso = "" } = {}) {
    const antes = gostoDe(it) ? { ...it.gosto } : null;
    const msg = aviso || (v ? (v === "amei" ? "Amado" : "Odiado: o EconomIA não sugere mais") : antes && antes.v === "amei" ? "Sem o Amei" : "Sem o Odiei");
    try {
      const res = await API.post(`api/items/${encodeURIComponent(it.id)}/gosto`, { gosto: v });
      setRev(res.rev); upsertItem(res.item); derive(); refreshAll();
      // da ficha, marcado, pergunta o porquê; o aviso com o Desfazer vem quando a janela fecha (aberto junto, cobria o campo)
      if (perguntar && v) abrirPorque(res.item, () => desfazGosto(it, antes, msg));
      else desfazGosto(it, antes, msg);
    } catch (e) { fail(e); }
  }
  function abrirPorque(it, fim = null) {
    const g = gostoDe(it);
    if (!g) return;
    const antes = { ...g };
    let salvo = false;
    const amei = g.v === "amei", titulo = amei ? "Por que vocês amam?" : "Por que vocês odeiam?";
    const entry = openDialog({
      cls: "modal narrow", label: titulo, onClose: () => { if (!salvo && fim) fim(); },
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT(amei ? "heart" : "thumbs-down", titulo)}</h2><button class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <form class="dlg-b" data-gp><div class="form">
          <p class="help gosto-nome">${esc(it.name)}</p>
          <div class="field"><label for="gp-por">Por quê</label><textarea id="gp-por" class="input grow" rows="2" name="por" maxlength="300" autocomplete="off"
            placeholder="${amei ? "Ex.: não resseca a pele, cheiro suave, rende bem" : "Ex.: cheiro forte demais, acaba rápido"}">${esc(g.por || "")}</textarea></div>
          <div class="formerr" data-err hidden></div>
        </div></form>
        <div class="dlg-f"><button class="btn primary" data-ok>${ic("check")}Salvar</button></div></div>`,
    });
    const form = $("[data-gp]", entry.dlg), err = $("[data-err]", entry.dlg);
    const go = async () => {
      try {
        const res = await API.post(`api/items/${encodeURIComponent(it.id)}/gosto`, { gosto: g.v, porque: form.por.value.trim() });
        setRev(res.rev); upsertItem(res.item); derive();
        salvo = true;
        finalizeThen(entry, () => { refreshAll(); if (fim) fim(); else desfazGosto(it, antes, "Porquê guardado"); });
      } catch (e) { err.hidden = false; err.textContent = e.message; }
    };
    form.addEventListener("submit", (e) => { e.preventDefault(); go(); });
    guardaCampos(entry);
    entry.dlg.addEventListener("click", (e) => { if (e.target.closest("[data-x]")) requestClose(entry); if (e.target.closest("[data-ok]")) go(); });
  }
  // 1.178.0 (o dono: "tinha que ter algum lugar como consultar os produtos que amei separados pela categoria"; "Amados e
  // odiados… numa aba nova também e eu poder odiar uma marca um produto para nunca sugerir"): Mais › Amados e odiados. Os
  // consumíveis amados (ou, no seletor, os odiados), também os arquivados, por categoria, cada um com o porquê; nos Odiados,
  // também as marcas e os produtos odiados (fora do inventário), com o Odiar marca ou produto
  function viewAmados() {
    const todos = D.consItems.concat(D.arqItems || []).filter((it) => gostoDe(it));
    const odiados = S.odiados || [];
    const amados = S.amados || []; // 1.179.3: as marcas e os produtos amados no Escolher a marca do EconomIA
    if (!todos.length && !odiados.length && !amados.length) {
      return `<div class="mscreen"><div class="empty">${emptyMark()}<h2>Nada amado nem odiado ainda</h2>
        <p>Toque no coração de um consumível, ou em Amei e Odiei na ficha, e escreva o porquê. Uma marca ou um produto que vocês odeiam o EconomIA nunca sugere.</p>
        <div class="acts"><a class="btn" href="#/consumiveis">${ic("drop")}Ver os consumíveis</a><button type="button" class="btn nova" data-act="odiar-nova">${ic("thumbs-down")}Odiar marca ou produto</button></div></div></div>`;
    }
    const n = (k) => todos.filter((it) => gostoDe(it).v === k).length + (k === "odiei" ? odiados.length : amados.length);
    const v = amadosVer();
    const lista = todos.filter((it) => gostoDe(it).v === v);
    const porNome = (a, b) => a.name.localeCompare(b.name, "pt-BR");
    const groups = CCATS.map(([k, name]) => [`c:${k}`, name, lista.filter((it) => (CCAT[it.cat] ? it.cat : "c-outros") === k)]).filter((x) => x[2].length);
    // 1.179.0 (o dono, com o print: "se é uma aba o amados e odiados deixa no padrão das configs as abas"): a barra de abas
    // das Configurações (.more-tabs, role tab), não as escolhas em botões
    const abas = AMADOS_ABAS.map(([k, t, i]) =>
      `<button type="button" role="tab" id="am-${k}" aria-controls="am-painel" aria-selected="${k === v}" tabindex="${k === v ? 0 : -1}" data-act="amados-ver" data-v="${k}" data-tab="${k}">${ic(i, "sm")}<span>${t} (${int(n(k))})</span></button>`).join("");
    // 1.186.0 (o dono: "separar aba e produto em 2 cards"): Marcas e Produtos, cada um com o ícone, a contagem e o fechado dele.
    // Nos Odiados, os dois sempre, com a frase de vazio e sem o botão (o dono: "tirar esse botão daqui ele já aparece lá em
    // cima": o Adicionar do alto e o + da barra já odeiam uma); nos Amados (1.179.3: os do EconomIA e o Amar), só o que tem algum
    const marcas = marcasCartoes(v === "odiei" ? odiados : amados, v);
    return `<div class="mscreen amados">
      <div class="more-anchor" aria-hidden="true"></div>
      ${campoBusca("amados", "Procurar", dobrarGrupos(".mscreen.amados"))}
      <div class="tabs-wrap"><div class="more-tabs amados-abas" role="tablist" aria-label="Gostos">${abas}</div></div>
      <div class="more-panel" id="am-painel" role="tabpanel" aria-labelledby="am-${v}">
      ${/* 1.216.0: a conta da aba (com as marcas e os produtos); a de cada tipo, no cartão dele */ n(v) ? `<div class="ssum"><span class="ssum-n">${v === "odiei" ? plural(n(v), "odiado", "odiados") : plural(n(v), "amado", "amados")}</span></div>`
        // 1.195.0: só mostra frase de vazio quando não há consumível nem marca/produto na aba
        : (!marcas ? `<div class="ssum am-nada"><span class="ssum-n">${v === "amei" ? "Nenhum item amado ainda." : "Nenhum item odiado."}</span></div>` : "")}
      ${groups.map(([key, name, its]) => grupoHtml("amados-fechados", key, name, "drop", plural(its.length, "consumível", "consumíveis"),
        `<ul class="ilist">${its.sort(porNome).map((it) => itemRow(it, { mode: "gosto" })).join("")}</ul>`, "", corCat(key.slice(2)))).join("")}
      ${marcas}
    </div></div>`;
  }
  const TIPO_ODIADO = { marca: ["Marca", "tag"], produto: ["Produto", "package"] };
  // 1.186.0: os cartões Marcas e Produtos de uma aba (v: "amei" ou "odiei"); as chaves do fechado: marcas e produtos nos
  // Odiados, marcas-amadas e produtos-amados nos Amados
  const MARCAS_CARTOES = [["marca", "Marcas", ["amada", "amadas"], ["odiada", "odiadas"], "Nenhuma marca odiada."],
    ["produto", "Produtos", ["amado", "amados"], ["odiado", "odiados"], "Nenhum produto odiado."]];
  function marcasCartoes(lista, v) {
    migraFechados();
    const odeia = v === "odiei";
    return MARCAS_CARTOES.map(([tipo, titulo, am, od]) => {
      const os = lista.filter((o) => (TIPO_ODIADO[o.tipo] ? o.tipo : "marca") === tipo).toSorted((a, b) => a.nome.localeCompare(b.nome, "pt-BR"));
      // 1.195.0 (o dono: "adicionei um item já existente e ele disse que nenhuma marca ou produto? ta errado"): só mostra Marcas e Produtos quando tiver algum, igual nos Amados
      if (!os.length) return "";
      const [um, varios] = odeia ? od : am, chave = `${tipo}s${odeia ? "" : tipo === "marca" ? "-amadas" : "-amados"}`;
      return grupoHtml("amados-fechados", chave, titulo, TIPO_ODIADO[tipo][1], plural(os.length, um, varios),
        `<ul class="ilist odlist">${os.map((o) => odiadoRow(o, odeia ? "odiados" : "amados")).join("")}</ul>`);
    }).join("");
  }
  // o fechado de antes (1.178.0, um cartão Marcas e produtos: «marcas» e «marcas-amadas») fecha os dois cartões de agora
  function migraFechados() {
    if (LS.get("amados-fechados-2", false)) return;
    const s = new Set(LS.get("amados-fechados", []));
    if (s.has("marcas")) s.add("produtos");
    if (s.has("marcas-amadas")) s.add("produtos-amados");
    LS.set("amados-fechados", [...s]);
    LS.set("amados-fechados-2", true);
  }
  // 1.179.3: a mesma linha para os amados de fora do inventário (lista "amados"); «pelo EconomIA» quando veio de lá
  // 1.186.0: sem o tipo (o título do cartão diz); sem o EconomIA nem o porquê, só o nome
  function odiadoRow(o, lista = "odiados") {
    const icone = (TIPO_ODIADO[o.tipo] || TIPO_ODIADO.marca)[1];
    const meta = [o.by === "EconomIA" ? "pelo EconomIA" : "", o.por ? esc(o.por) : ""].filter(Boolean).join(" · ");
    return `<li class="od-li"><span class="od-ic" aria-hidden="true">${ic(icone)}</span>
      <span class="od-b"><b class="od-n">${esc(o.nome)}</b>${meta ? `<span class="od-m">${meta}</span>` : ""}</span>
      <div class="iacts"><button type="button" class="btn icon" data-act="odiado-editar" data-lista="${lista}" data-id="${esc(o.id)}" aria-label="Editar ${esc(o.nome)}" title="Editar">${ic("edit")}</button>
        <button type="button" class="btn icon od-tirar" data-act="odiado-tirar" data-lista="${lista}" data-id="${esc(o.id)}" tabindex="-1" aria-label="Tirar ${esc(o.nome)} dos ${lista}" title="Tirar dos ${lista}">${ic("trash")}</button></div></li>`;
  }
  // o Desfazer: o que saiu volta com o mesmo id, o porquê, o quando e o quem; o que mudou só o porquê volta ao de antes
  async function voltaOdiado(o, lista = "odiados") {
    try {
      const r = await API.post(`api/${lista}`, { id: o.id, tipo: o.tipo, nome: o.nome, porque: o.por || "", at: o.at, by: o.by });
      const v = r.odiado || r.amado;
      setRev(r.rev); S[lista] = (S[lista] || []).filter((x) => x.id !== v.id).concat([v]); refreshAll();
    } catch (e) { fail(e); }
  }
  async function tirarOdiado(id, lista = "odiados") {
    const o = (S[lista] || []).find((x) => x.id === id);
    if (!o) return;
    try {
      const r = await API.del(`api/${lista}/${encodeURIComponent(id)}`);
      setRev(r.rev); S[lista] = (S[lista] || []).filter((x) => x.id !== id); refreshAll();
      toast(`${o.nome} saiu dos ${lista}`, { action: "Desfazer", onAction: () => voltaOdiado(o, lista) });
    } catch (e) { fail(e); }
  }
  // 1.215.0: o lápis muda o mesmo registro (o id e o «pelo EconomIA» ficam), que com o outro gosto passa para a outra aba; o
  // Desfazer é o mesmo caminho com o de antes. de: a lista em que ele está; corpo: {lista, tipo, nome, porque}
  async function mudaOdiado(id, de, corpo) {
    const r = await API.put(`api/${de}/${encodeURIComponent(id)}`, corpo), v = r.odiado || r.amado;
    setRev(r.rev);
    S[de] = (S[de] || []).filter((x) => x.id !== id);
    S[corpo.lista] = (S[corpo.lista] || []).concat([v]);
    if (base.name === "amados") LS.set("amados-ver", corpo.lista === "amados" ? "amei" : "odiei");
    return v;
  }
  // 1.186.0 (o dono: "lá em cima deve aparecer adicionar amados igual aparece no adicionar odiados"): a mesma janela para os
  // amados (lista "amados"): Amar marca ou produto, com o coração, pelo POST /api/amados; o EconomIA mostra no Escolher a marca
  // 1.203.0 (o dono, com o print da janela: "ao clicar em adicionar tem que ter antes do tipo a opção de selecionar se quer
  // adicionar um amei ou odiei"): o Gosto (Amei ou Odiei) vem antes do Tipo; a lista de entrada é só a escolha de início
  const OD_TXT = {
    amados: { titulo: "Amar marca ou produto", ic: "heart", help: "O EconomIA mostra primeiro, com o coração, ao escolher a marca.", por: "Ex.: rende muito, cheiro bom" },
    odiados: { titulo: "Odiar marca ou produto", ic: "thumbs-down", help: "O EconomIA nunca sugere uma oferta com ela, e a IA também não.", por: "Ex.: cheiro forte demais, acaba rápido" },
  };
  // 1.215.0: ed, a marca ou o produto do lápis: a mesma janela já preenchida, com o Salvar
  function openOdiar(lista = "odiados", ed = null) {
    const de = lista, exemplo = () => (tipo === "marca" ? "Ex.: Rex" : "Ex.: Sabão Rex 1 kg");
    let amar = lista === "amados";
    let tipo = ed ? ed.tipo : "marca";
    const titulo = ed ? "Editar gosto" : OD_TXT[lista].titulo;
    const entry = openDialog({
      cls: "modal narrow", label: titulo,
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT(amar ? "heart" : "thumbs-down", titulo)}</h2><button class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <form class="dlg-b" data-od><div class="form">
          ${/* 1.215.0 (o dono: "deixar o nome por primeiro"): o Nome antes; o que a escolha faz, dentro do Gosto */ ""}
          <div class="field" data-sem-dobra><label for="od-nome">Nome</label><input id="od-nome" class="input" name="nome" maxlength="80" autocomplete="off" aria-required="true" placeholder="${exemplo()}" value="${esc(ed ? ed.nome : "")}"></div>
          <div class="field" data-f="gosto"><span class="lbl" id="od-gosto-l">Gosto</span><div class="seg agrupar-seg od-gosto" role="group" aria-labelledby="od-gosto-l" style="--n:2">
            <button type="button" data-od-gosto="amados" aria-pressed="${amar}">${ic("heart", "sm")}Amei</button><button type="button" data-od-gosto="odiados" aria-pressed="${!amar}">${ic("thumbs-down", "sm")}Odiei</button></div>
            <p class="help" data-od-help>${OD_TXT[lista].help}</p></div>
          <div class="field" data-f="tipo"><span class="lbl" id="od-tipo-l">Tipo</span><div class="seg agrupar-seg od-tipo" role="group" aria-labelledby="od-tipo-l" style="--n:2">
            ${Object.entries(TIPO_ODIADO).map(([k, [t, i]]) => `<button type="button" data-od-tipo="${k}" aria-pressed="${k === tipo}">${ic(i, "sm")}${t}</button>`).join("")}</div></div>
          <div class="field" data-f="por"><label for="od-por">Por quê</label><textarea id="od-por" class="input grow" rows="2" name="por" maxlength="300" autocomplete="off" placeholder="${OD_TXT[lista].por}">${esc((ed && ed.por) || "")}</textarea></div>
          <div class="formerr" data-err hidden></div>
        </div></form>
        ${ed ? `<div class="dlg-f"><button class="btn primary" data-ok>${ic("check")}Salvar</button></div>`
          : `<div class="dlg-f"><button type="button" class="btn outro" data-outro>${ic("plus")}Adicionar e abrir outro</button><button class="btn primary" data-ok>${ic("plus")}Adicionar</button></div>`}</div>`,
    });
    const form = $("[data-od]", entry.dlg), err = $("[data-err]", entry.dlg);
    cursorNo(form.nome); // 1.215.0: no computador, o cursor no Nome (no celular, o foco do app não vale)
    const foi = (nome) => (amar ? `${nome}: amado` : `${nome}: odiado. O EconomIA não sugere mais.`);
    const salvar = async (nome, porque) => {
      if (lista === de && tipo === ed.tipo && nome === ed.nome && porque === (ed.por || "")) { requestClose(entry, { force: true }); return; }
      const o = await mudaOdiado(ed.id, de, { lista, tipo, nome, porque });
      finalizeThen(entry, () => {
        refreshAll();
        toast(lista !== de ? foi(o.nome) : tipo === "marca" ? "Marca salva" : "Produto salvo", { action: "Desfazer", onAction: async () => {
          try { await mudaOdiado(o.id, lista, { lista: de, tipo: ed.tipo, nome: ed.nome, porque: ed.por || "" }); refreshAll(); } catch (e) { fail(e); }
        } });
      });
    };
    // 1.179.0: o outro odeia e deixa a janela limpa, com o mesmo tipo (marca ou produto)
    const go = async (outro = false) => {
      const nome = form.nome.value.trim();
      if (!nome) { err.hidden = false; err.textContent = "Escreva o nome da marca ou do produto."; recusar(form.nome); return; }
      const antes = (S[lista] || []).find((x) => x.tipo === tipo && dobra(x.nome) === dobra(nome));
      try {
        if (ed) { await salvar(nome, form.por.value.trim()); return; }
        const r = await API.post(`api/${lista}`, { tipo, nome, porque: form.por.value.trim() });
        const o = r.odiado || r.amado;
        setRev(r.rev); S[lista] = (S[lista] || []).filter((x) => x.id !== o.id).concat([o]);
        if (outro) {
          refreshAll();
          form.nome.value = ""; form.por.value = ""; err.hidden = true;
          janelaAdicionou(o.nome); // 1.186.0: na janela do CorrerIA, o adicionado
          toast("Adicionado. Pode adicionar o próximo.");
          return;
        }
        JAN.salvo = o.nome;
        finalizeThen(entry, () => {
          const aba = amar ? "amei" : "odiei";
          if (amadosVer() !== aba && base.name === "amados") LS.set("amados-ver", aba);
          refreshAll();
          toast(foi(o.nome), { action: "Desfazer", onAction: () => (antes ? voltaOdiado(antes, lista) : tirarOdiado(o.id, lista)) });
        });
      } catch (e) { err.hidden = false; err.textContent = e.message; }
    };
    form.addEventListener("submit", (e) => { e.preventDefault(); go(); });
    form.nome.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.isComposing && e.keyCode !== 229) { e.preventDefault(); go(); } });
    guardaCampos(entry);
    entry.dlg.addEventListener("click", (e) => {
      const gb = e.target.closest("[data-od-gosto]");
      if (gb && gb.dataset.odGosto !== lista) {
        lista = gb.dataset.odGosto; amar = lista === "amados";
        const t = OD_TXT[lista];
        $$("[data-od-gosto]", entry.dlg).forEach((x) => x.setAttribute("aria-pressed", String(x === gb)));
        $(".dlg-h h2", entry.dlg).innerHTML = dlgT(t.ic, ed ? titulo : t.titulo);
        entry.dlg.setAttribute("aria-label", ed ? titulo : t.titulo);
        $("[data-od-help]", entry.dlg).textContent = t.help;
        form.por.placeholder = t.por;
      }
      const tb = e.target.closest("[data-od-tipo]");
      if (tb) {
        tipo = tb.dataset.odTipo;
        $$("[data-od-tipo]", entry.dlg).forEach((x) => x.setAttribute("aria-pressed", String(x === tb)));
        form.nome.placeholder = exemplo();
      }
      if (e.target.closest("[data-x]")) requestClose(entry);
      if (e.target.closest("[data-ok]")) go();
      if (e.target.closest("[data-outro]")) go(true);
    });
  }
  const irPara = (id) => { if (sheet) location.replace(`#/i/${encodeURIComponent(id)}`); }; // a ficha aberta passa para o outro, sem entrada nova
  async function arquivarItem(it, on) {
    try {
      const res = await API.post(`api/items/${encodeURIComponent(it.id)}/archive`, { on });
      setRev(res.rev); upsertItem(res.item); derive(); refreshAll();
      toast(on ? "Arquivado" : "De volta aos consumíveis", { action: "Desfazer", onAction: async () => {
        try { const r = await API.post(`api/items/${encodeURIComponent(it.id)}/archive`, { on: !on }); setRev(r.rev); upsertItem(r.item); derive(); refreshAll(); }
        catch (e) { fail(e); }
      } });
    } catch (e) { fail(e); }
  }
  // antes (1.226.0): o arquivado que voltou, como estava; sem ele, o Desfazer deixava a duração contando de hoje
  async function desfazSubst(res, antes) {
    try {
      const enc = encodeURIComponent;
      let r = await API.post(`api/items/${enc(res.antigo.id)}/archive`, { on: false });
      setRev(r.rev); upsertItem(r.item);
      if (res.criado) { r = await API.del(`api/items/${enc(res.novo.id)}?desfazer=1`); setRev(r.rev); removeItem(res.novo.id); } // (não vai para os Apagados)
      else if (antes) { r = await API.post("api/items/bulk", { items: [antes] }); setRev(r.rev); r.items.forEach(upsertItem); }
      derive();
      if (sheet && sheet.itemId === res.novo.id) irPara(res.antigo.id);
      refreshAll();
    } catch (e) { fail(e); }
  }
  function openSubstituir(it) {
    const porNome = (a, b) => a.name.localeCompare(b.name, "pt-BR");
    // 1.161.0: a câmera do app do Home Assistant no Android só abre em https
    const camOk = !ANDROID_APP || window.isSecureContext !== false;
    const L = { lido: null, fotos: [], lendo: false }; // o que a IA leu e as fotos que vão para o novo
    const arq = D.arqItems.filter((i) => i.id !== it.id).sort(porNome);
    const entry = openDialog({
      // 1.174.2 (o dono: "o nome xxxx deve ficar no titulo, igual quando clica em alterar a duração"): o nome do
      // consumível no título, como no openLinhaDur; embaixo, só o que acontece com ele
      cls: "modal narrow", label: `Substituir ${it.name}`,
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("swap", esc(it.name))}</h2><button class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <form class="dlg-b" data-sb><div class="form">
          ${/* 1.178.0: trocar um amado (ou um odiado) mostra o porquê antes */ gostoDe(it) ? `<p class="sb-gosto ${gostoDe(it).v}">${ic(gostoDe(it).v === "amei" ? "heart" : "thumbs-down", "sm")}<span><b>${gostoDe(it).v === "amei" ? "Vocês amam este" : "Vocês odeiam este"}</b>${gostoDe(it).por ? `: ${esc(gostoDe(it).por)}` : "."}</span></p>` : ""}
          ${arq.length ? `<div class="field"><span class="lbl" id="sb-qual-l">O que entra no lugar</span>
            <div class="chips grid sb-qual" role="radiogroup" aria-labelledby="sb-qual-l"><label class="chip"><input type="radio" name="sb-qual" value="" checked>${icTxt("plus", "Um novo")}</label>${arq.map((a) => `<label class="chip"><input type="radio" name="sb-qual" value="${esc(a.id)}">${(gostoDe(a) || {}).v === "amei" ? `${ic("heart", "sm amei-ic")}<span class="sr">Amado: </span><span>${esc(a.name)}</span>` : icTxt("archive", esc(a.name))}</label>`).join("")}</div></div>` : ""}
          <div class="field" data-sb-novo><label for="sb-nome">Nome do novo</label><input id="sb-nome" class="input" name="nome" maxlength="200" autocomplete="off" aria-required="true"></div>
          ${aiOn() ? `<div class="field imp-field" data-sb-ler><span class="lbl">${oti("scan")}Trazer de mensagem ou foto</span>
            <div class="imp-tiles">
              <button type="button" class="imp-tile" data-sb-imp="texto">${ic("paste")}<span>Colar mensagem</span></button>
              <button type="button" class="imp-tile" data-sb-imp="arquivos">${ic("images")}<span>Escolher fotos ou PDF</span></button>
              <button type="button" class="imp-tile${camOk ? "" : " no-cam"}" data-sb-imp="camera"${camOk ? "" : " disabled"}>${ic("scan")}<span>Digitalizar com\u00a0IA</span>${camOk ? "" : "<small>Precisa de endereço seguro</small>"}</button>
            </div>
            <p class="sb-lendo" data-sb-lendo hidden><span class="spin"></span>Lendo com IA…</p></div>` : ""}
          <div class="field" data-sb-fotos hidden><span class="lbl">Fotos do novo</span><div class="sb-fotos" data-slot="sb-fotos"></div></div>
          <div class="field"><span class="lbl" id="sb-dur-l">Duração estimada</span>
            <div class="chips grid durs sb-dur" data-sc-grade role="radiogroup" aria-labelledby="sb-dur-l"><label class="chip"><input type="radio" name="sb-dur" value="" checked>${icTxt("check", "A mesma")}</label>${DURS.map(([d, t]) => `<label class="chip"><input type="radio" name="sb-dur" value="${d}">${icTxt("calendar", t)}</label>`).join("")}<label class="chip sb-dur-outra-c"><input type="radio" name="sb-dur" value="outra">${icTxt("edit", "Outra")}</label></div>
            <div class="sub-box dur-outra" data-sb-dur-outra hidden><div class="row2">
              <div class="field"><label for="sb-dur-n">Quanto</label><input id="sb-dur-n" class="input" name="sbDurN" inputmode="numeric" maxlength="4" placeholder="Ex.: 45"></div>
              <div class="field"><label for="sb-dur-u">Unidade</label><select id="sb-dur-u" class="select" name="sbDurU"><option value="1">dias</option><option value="7">semanas</option><option value="30" selected>meses</option><option value="365">anos</option></select></div>
            </div></div></div>
          <div class="formerr" data-err hidden></div>
        </div></form>
        <div class="dlg-f"><button class="btn primary" data-ok>${ic("swap")}Substituir</button></div></div>`,
    });
    const form = $("[data-sb]", entry.dlg), err = $("[data-err]", entry.dlg), novo = $("[data-sb-novo]", entry.dlg);
    const ler = $("[data-sb-ler]", entry.dlg), fotosF = $("[data-sb-fotos]", entry.dlg), ok = $("[data-ok]", entry.dlg);
    const alvo = () => { const r = $('input[name="sb-qual"]:checked', entry.dlg); return r ? r.value : ""; };
    const pintaFotos = () => {
      fotosF.hidden = !L.fotos.length || !!alvo();
      $('[data-slot="sb-fotos"]', entry.dlg).innerHTML = L.fotos.map((f, i) => `<div class="sb-foto"><img src="${f.url}" alt="Foto ${i + 1}" loading="lazy" decoding="async"><button type="button" class="btn ghost icon" data-sb-rm="${i}" tabindex="-1" aria-label="Tirar a foto ${i + 1}">${ic("close", "sm")}</button></div>`).join("");
    };
    const mostra = () => { const outro = !!alvo(); novo.hidden = outro; if (ler) ler.hidden = outro; pintaFotos(); };
    if (!novo.hidden) cursorNo(form.nome); // 1.215.0
    const durOutraBox = $("[data-sb-dur-outra]", entry.dlg);
    const mostraDurOutra = (focar = false) => {
      const r = $('input[name="sb-dur"]:checked', entry.dlg);
      const on = !!(r && r.value === "outra");
      if (durOutraBox) durOutraBox.hidden = !on;
      if (on) { iconesCampos(entry.dlg); if (focar && form.sbDurN) form.sbDurN.focus(); }
    };
    entry.dlg.addEventListener("change", (e) => {
      if (e.target.name === "sb-qual") mostra(); // um arquivado: sem o nome
      else if (e.target.name === "sb-dur") { err.hidden = true; mostraDurOutra(true); }
    });
    const lendo = (on) => {
      L.lendo = on;
      if (ler) { $("[data-sb-lendo]", ler).hidden = !on; ler.querySelectorAll("[data-sb-imp]").forEach((b) => { b.disabled = on || (b.dataset.sbImp === "camera" && !camOk); }); }
      ok.disabled = on;
    };
    // 1.161.0 (o dono: "devo poder substituir através de fotos, pdfs ou mensagens do whatsapp"): a IA lê o produto novo
    async function lerCom({ texto = "", files = [] }) {
      const anexos = [];
      for (const f of files) {
        if (anexos.length >= 6) { toast("Até 6 arquivos de cada vez."); break; }
        const pdf = f.type === "application/pdf" || /\.pdf$/i.test(f.name || "");
        try {
          if (pdf) {
            if (f.size > 15 * 1024 * 1024) throw new Error("O arquivo passa de 15 MB, o máximo para anexar.");
            anexos.push({ nome: f.name || "arquivo.pdf", b64: "data:application/pdf;base64," + await b64(f) });
            continue;
          }
          if (!imageFiles([f]).length) throw new Error("Escolha uma foto ou um PDF.");
          let img, url;
          try {
            try { img = await createImageBitmap(f, { imageOrientation: "from-image" }); } catch { url = URL.createObjectURL(f); img = await loadImg(url); }
            const blob = await toJpeg(img, 1600, 0.85);
            anexos.push({ nome: f.name || `Foto ${anexos.length + 1}.jpg`, b64: "data:image/jpeg;base64," + await b64(blob), blob });
          } finally { if (url) URL.revokeObjectURL(url); if (img && img.close) img.close(); }
        } catch (e) { fail(e); }
      }
      if (!texto && !anexos.length) return;
      err.hidden = true; lendo(true);
      try {
        const r = await API.post("api/ai/consumivel", { texto, antigo: it.id, anexos: anexos.map(({ nome, b64: dado }) => ({ nome, b64: dado })) });
        if (!document.contains(entry.dlg)) return;
        const x = r.item || {};
        L.lido = { name: x.name || "", details: x.details || "", cat: x.cat || "" };
        form.nome.value = x.name || "";
        form.nome.dispatchEvent(new Event("input", { bubbles: true }));
        const chip = x.dur ? $(`input[name="sb-dur"][value="${+x.dur}"]`, entry.dlg) : null;
        if (chip) { chip.checked = true; chip.dispatchEvent(new Event("change", { bubbles: true })); }
        else if (durNum(x.dur)) {
          const oc = $('input[name="sb-dur"][value="outra"]', entry.dlg);
          const [qn, qu] = durPartes(+x.dur);
          if (oc) { oc.checked = true; if (form.sbDurN) form.sbDurN.value = String(qn); if (form.sbDurU) form.sbDurU.value = String(qu); mostraDurOutra(false); }
        }
        // as fotos (os PDFs não) vão para o novo; a pessoa tira a que não for do produto (um print da conversa, a nota)
        const novas = anexos.filter((a) => a.blob).map((a) => ({ blob: a.blob, url: URL.createObjectURL(a.blob) }));
        if (novas.length) { L.fotos.forEach((f) => URL.revokeObjectURL(f.url)); L.fotos = novas.slice(0, 6); }
        pintaFotos();
        toast("Preenchido pela IA: confira e toque em Substituir");
      } catch (e) { if (document.contains(entry.dlg)) { err.hidden = false; err.textContent = e.message; } }
      finally { if (document.contains(entry.dlg)) lendo(false); }
    }
    function colarMensagem() {
      const sub = openDialog({
        cls: "modal narrow", label: "Colar mensagem",
        html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("paste", "Colar mensagem")}</h2><button class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
          <form class="dlg-b" data-sb-msg><div class="form">
            <div class="field"><label for="sb-msg">Mensagem</label><textarea id="sb-msg" class="input grow" rows="4" maxlength="4000" aria-required="true"></textarea></div></div></form>
          <div class="dlg-f"><button class="btn primary" data-ok>${ic("spark")}Ler com IA</button></div></div>`,
      });
      const ta = $("#sb-msg", sub.dlg);
      const vai = () => {
        const t = ta.value.trim();
        if (!t) { recusar(ta); return; }
        finalizeThen(sub, () => lerCom({ texto: t }));
      };
      sub.dlg.addEventListener("click", (e) => { if (e.target.closest("[data-x]")) requestClose(sub, { force: true }); if (e.target.closest("[data-ok]")) vai(); });
      $("[data-sb-msg]", sub.dlg).addEventListener("submit", (e) => { e.preventDefault(); vai(); });
    }
    function escolherArquivos() {
      const inp = document.createElement("input");
      inp.type = "file"; inp.accept = "image/*,application/pdf"; inp.multiple = MULTI_PICK; inp.hidden = true;
      inp.addEventListener("change", () => { const fs = [...(inp.files || [])]; inp.remove(); if (fs.length) lerCom({ files: fs }); });
      inp.addEventListener("cancel", () => inp.remove());
      document.body.appendChild(inp); inp.click();
    }
    const go = async () => {
      if (L.lendo) return;
      const id = alvo(), nome = form.nome.value.trim(), d = $('input[name="sb-dur"]:checked', entry.dlg);
      let dur = 0;
      if (d && d.value === "outra") {
        const q = Math.trunc(+String((form.sbDurN && form.sbDurN.value) || "").replace(/\D+/g, "")), u = +(form.sbDurU && form.sbDurU.value) || 1;
        dur = q > 0 ? q * u : 0;
        if (!dur || dur > 3650) { err.hidden = false; err.textContent = "Diga quanto dura, até 10 anos."; if (form.sbDurN) recusar(form.sbDurN); return; }
      } else {
        dur = d && d.value ? +d.value : 0;
      }
      if (!id && !nome) { err.hidden = false; err.textContent = "Escreva o nome do novo."; recusar(form.nome); return; }
      try {
        const extra = {};
        if (!id && L.lido) { extra.details = L.lido.details; if (L.lido.cat) extra.cat = L.lido.cat; extra.source = "ia"; }
        if (!id && L.fotos.length) {
          ok.disabled = true;
          try { extra.photos = []; for (const f of L.fotos) extra.photos.push(await uploadPhoto(new File([f.blob], "foto.jpg", { type: "image/jpeg" }))); }
          finally { ok.disabled = false; }
        }
        const volta = arq.find((x) => x.id === id), antes = volta && { ...comoEsta(volta), archived: volta.archived || undefined, replacedBy: volta.replacedBy };
        const res = await API.post(`api/items/${encodeURIComponent(it.id)}/substitute`, { ...(id ? { id } : { name: nome, ...extra }), ...(dur ? { dur } : {}) });
        setRev(res.rev); upsertItem(res.antigo); upsertItem(res.novo); derive();
        finalizeThen(entry, () => {
          if (sheet && sheet.itemId === it.id) irPara(res.novo.id);
          refreshAll();
          toast(res.reativado ? `${res.novo.name} de volta, no lugar de ${it.name}` : `${res.novo.name} no lugar de ${it.name}`, { action: "Desfazer", onAction: () => desfazSubst(res, antes) });
        });
      } catch (e) { err.hidden = false; err.textContent = e.message; }
    };
    form.addEventListener("submit", (e) => { e.preventDefault(); go(); });
    form.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.isComposing && e.target === form.nome) { e.preventDefault(); go(); } });
    guardaCampos(entry);
    entry.onClose = () => L.fotos.forEach((f) => URL.revokeObjectURL(f.url));
    entry.dlg.addEventListener("click", (e) => {
      if (e.target.closest("[data-x]")) requestClose(entry);
      if (e.target.closest("[data-ok]")) go();
      const rm = e.target.closest("[data-sb-rm]");
      if (rm) { const [f] = L.fotos.splice(+rm.dataset.sbRm, 1); if (f) URL.revokeObjectURL(f.url); pintaFotos(); }
      const imp = e.target.closest("[data-sb-imp]");
      if (!imp || imp.disabled || L.lendo) return;
      const k = imp.dataset.sbImp;
      if (k === "texto") colarMensagem();
      else if (k === "arquivos") escolherArquivos();
      else camera((files) => lerCom({ files }), { max: 6, title: "Digitalizar com IA" });
    });
  }
  // 1.165.0 / 1.166.0: tocar no período (ou no ⋯ no celular estreito) abre a janela de duração flexível com 3 modos:
  // Duração total, Ainda dura… («Ainda dura quanto tempo?») e Acaba em… (calendário padrão do app, calculando a duração
  // exata pela data final); só grava ao tocar em Salvar no rodapé (com Desfazer)
  function openLinhaDur(id) {
    const it0 = D.itemById.get(id);
    if (!it0) return;
    const orig = durNum(it0.dur);
    const baseD = diaLocal(it0.durAt || it0.createdAt) || (() => { const d = new Date(); d.setHours(0, 0, 0, 0); return d; })();
    const hoje0 = new Date(); hoje0.setHours(0, 0, 0, 0);
    const decorridos = Math.max(0, Math.round((hoje0 - baseD) / 864e5));
    const isoDe = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
    const dataFimDe = (dias) => { const d = new Date(baseD.getFullYear(), baseD.getMonth(), baseD.getDate() + dias); return isoDe(d); };
    let draft = orig, modo = "total", restante = Math.max(1, orig - decorridos), saving = false;
    const passo = (go, txt, icone) => `<button type="button" class="ia-b so-ic" data-dur="${go}" aria-label="${txt}" title="${txt}">${ic(icone)}</button>`;
    const [q0, u0] = durPartes(orig);
    const entry = openDialog({
      cls: "modal narrow", label: it0.name,
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("drop", esc(it0.name))}</h2><button class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <div class="dlg-b"><div class="form linha-dur">
          <div class="field" data-dur-campo><span class="lbl">${oti("sliders")}Como ajustar</span>
            <div class="seg dur-modo" role="group" aria-label="Como ajustar a duração">
              <button type="button" data-dur-modo="total" aria-pressed="true">${ic("clock", "sm")}<span>Total</span></button>
              <button type="button" data-dur-modo="falta" aria-pressed="false">${ic("hourglass", "sm")}<span>Ainda dura</span></button>
              <button type="button" data-dur-modo="data" aria-pressed="false">${ic("calendar", "sm")}<span>Data final</span></button>
            </div>
            <div class="dur-hero">
              <p class="help" data-dur-lbl>Duração estimada</p>
              <div class="iacts durs grande" data-slot="dur"></div>
              <p class="help dur-calc" data-slot="hoje-sub" hidden></p>
            </div>
          </div>
          <div class="field dobravel" data-dur-nums><span class="lbl">${oti("clock")}Ajuste rápido</span>
            <div class="chips grid dur-saltos" role="group" aria-label="Ajuste rápido">
              <button type="button" class="chip" data-dur="-30">${icTxt("minus", "30 dias")}</button>
              <button type="button" class="chip" data-dur="-7">${icTxt("minus", "7 dias")}</button>
              <button type="button" class="chip" data-dur="7">${icTxt("plus", "7 dias")}</button>
              <button type="button" class="chip" data-dur="30">${icTxt("plus", "30 dias")}</button>
            </div>
          </div>
          <div class="field dobravel" data-dur-nums><span class="lbl">${oti("calendar")}Duração pronta</span>
            <div class="chips grid durs dur-prontas" data-slot="prontas"></div>
          </div>
          <div class="field dobravel" data-dur-nums><span class="lbl">${oti("edit")}Outra duração</span>
            <form class="row2 dur-livre" data-dur-form>
              <div class="field"><label for="ld-qtd">Quanto</label><input id="ld-qtd" type="text" class="input" name="qtd" inputmode="numeric" maxlength="4" value="${esc(String(q0 || ""))}" placeholder="Ex.: 45"></div>
              <div class="field"><label for="ld-un">Unidade</label><select id="ld-un" class="select" name="un">
                <option value="1"${u0 === 1 ? " selected" : ""}>dias</option>
                <option value="7"${u0 === 7 ? " selected" : ""}>semanas</option>
                <option value="30"${u0 === 30 ? " selected" : ""}>meses</option>
                <option value="365"${u0 === 365 ? " selected" : ""}>anos</option>
              </select></div>
            </form>
          </div>
          <div class="field" data-dur-cal-f hidden><span class="lbl">${oti("calendar")}Dia em que acaba</span>
            <div class="dur-cal" data-dur-cal></div>
          </div>
        </div></div>
        <div class="dlg-f"><button type="button" class="btn primary" data-dur-ok>${ic("check")}Salvar</button></div></div>`,
      guard: guardaPor(() => totalAtual() !== orig && !saving, () => salvar()),
    });
    const form = $("[data-dur-form]", entry.dlg), okBtn = $("[data-dur-ok]", entry.dlg);
    const hojeSub = $('[data-slot="hoje-sub"]', entry.dlg), durLbl = $("[data-dur-lbl]", entry.dlg);
    const numsBoxes = $$("[data-dur-nums]", entry.dlg), calField = $("[data-dur-cal-f]", entry.dlg), calBox = $("[data-dur-cal]", entry.dlg);
    const totalAtual = () => (modo === "falta" ? Math.min(3650, Math.max(1, decorridos + restante)) : draft);
    const valorAtivo = () => (modo === "falta" ? restante : draft);
    const setAtivo = (v) => {
      if (modo === "falta") { restante = Math.min(Math.max(1, 3650 - decorridos), Math.max(1, v)); draft = totalAtual(); }
      else { draft = Math.min(3650, Math.max(1, v)); restante = Math.max(1, draft - decorridos); }
    };
    const cal = calendario(calBox, {
      aoEscolher: (iso) => {
        const alvo = diaLocal(iso);
        if (!alvo) return;
        const dias = Math.round((alvo - baseD) / 864e5);
        draft = Math.min(3650, Math.max(1, dias));
        restante = Math.max(1, draft - decorridos);
        cal.valor = dataFimDe(draft);
        cal.abrir();
        pinta(true);
      },
    });
    const pinta = (syncInputs = true) => {
      const it = D.itemById.get(id) || it0;
      const box = $("[data-slot=dur]", entry.dlg);
      const pr = $("[data-slot=prontas]", entry.dlg);
      const tot = totalAtual(), ativo = valorAtivo();
      const preview = { ...it, dur: tot };
      $$("[data-dur-modo]", entry.dlg).forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.durModo === modo)));
      if (durLbl) durLbl.textContent = modo === "falta" ? "Ainda dura quanto tempo?" : modo === "data" ? "Escolha o dia em que acaba" : "Duração estimada";
      numsBoxes.forEach((el) => { el.hidden = modo === "data"; });
      if (calField) calField.hidden = modo !== "data";
      if (modo === "data") { cal.valor = dataFimDe(tot); if (!cal.aberto) cal.abrir(); }
      else if (cal.aberto) cal.fechar();
      if (box) {
        const meio = modo === "falta"
          ? `<span class="iv cons"><span class="val ate">até ${esc(ateCurto(preview))}</span><span class="qty">ainda ${esc(durText(restante))}</span></span>`
          : durIv(preview);
        box.innerHTML = `${passo("-1", "Um dia a menos", "minus")}${meio}${passo("1", "Um dia a mais", "plus")}`;
      }
      // 1.169.0 (o dono: "o duração estimada deve ficar dentro do como ajustar"; "e ser retraivel por ele"): fechado, o
      // Como ajustar diz o modo e até quando («Total · até 11/12»)
      const campoModo = $("[data-dur-campo]", entry.dlg);
      if (campoModo) { campoModo.dataset.valMais = ((box && $(".val", box)) || {}).textContent || ""; valoresCampos(entry.dlg); }
      if (hojeSub) {
        hojeSub.hidden = modo === "total";
        if (modo === "falta") hojeSub.textContent = decorridos
          ? `Já passaram ${durText(decorridos)} · nova duração estimada: ${durText(tot)}`
          : `Nova duração estimada: ${durText(tot)}`;
        else if (modo === "data") hojeSub.textContent = `Acaba em ${durAte(preview)} · duração estimada: ${durText(tot)}`;
      }
      if (pr) pr.innerHTML = DURS.map(([d, t]) => `<button type="button" class="chip${ativo === d ? " on" : ""}" data-dur-set="${d}" aria-pressed="${ativo === d}">${icTxt("calendar", t)}</button>`).join("");
      if (syncInputs && form) {
        const [q, u] = durPartes(ativo);
        form.qtd.value = String(q || "");
        form.un.value = String(u || 1);
      }
    };
    const lerLivre = () => {
      const q = Math.trunc(+String(form.qtd.value || "").replace(/\D+/g, "")), u = +form.un.value || 1;
      if (q > 0) { setAtivo(q * u); pinta(false); }
    };
    const salvar = async () => {
      if (saving) return;
      const it = D.itemById.get(id);
      if (!it) { requestClose(entry, { force: true }); return; }
      if (modo !== "data") {
        const q = Math.trunc(+String(form.qtd.value || "").replace(/\D+/g, "")), u = +form.un.value || 1;
        if (!(q > 0)) { recusar(form.qtd); return; }
        setAtivo(q * u);
      }
      const tot = totalAtual();
      const delta = tot - durNum(it.dur);
      if (!delta) { requestClose(entry, { force: true }); return; }
      const antes = { id: it.id, dur: durNum(it.dur), durAt: it.durAt || "" };
      saving = true; okBtn.disabled = true;
      try {
        const res = await API.post("api/items/bulk", { items: [{ id: it.id, durMais: delta }] });
        setRev(res.rev); res.items.forEach(upsertItem); derive(); refreshAll();
        const x = res.items[0];
        finalizeThen(entry, () => {
          toast(`${x.name}: ${durText(x.dur)}, até ${ateCurto(x)}`, { action: "Desfazer", onAction: async () => {
            try { const back = await API.post("api/items/bulk", { items: [antes] }); setRev(back.rev); back.items.forEach(upsertItem); derive(); refreshAll(); }
            catch (er) { fail(er); }
          } });
        });
      } catch (e) { saving = false; okBtn.disabled = false; fail(e); }
    };
    pinta(true);
    form.addEventListener("input", lerLivre);
    form.addEventListener("change", lerLivre);
    form.addEventListener("submit", (e) => { e.preventDefault(); salvar(); });
    entry.dlg.addEventListener("click", (e) => {
      if (e.target.closest("[data-x]")) { requestClose(entry); return; }
      if (e.target.closest("[data-dur-ok]")) { salvar(); return; }
      const md = e.target.closest("[data-dur-modo]");
      if (md) {
        const want = md.dataset.durModo;
        if (want !== modo) {
          draft = totalAtual();
          modo = want;
          if (modo === "falta") restante = Math.max(1, draft - decorridos);
          pinta(true);
        }
        return;
      }
      const b = e.target.closest("[data-dur]");
      if (b) { setAtivo(valorAtivo() + +b.dataset.dur); if (modo === "data") { cal.valor = dataFimDe(totalAtual()); cal.abrir(); } pinta(true); return; }
      const s = e.target.closest("[data-dur-set]");
      if (s) { setAtivo(+s.dataset.durSet); pinta(true); }
    });
  }
  // o − e o + da linha de um consumível: um dia a menos ou a mais na duração (o Dura até anda junto); a linha muda na hora e
  // o app grava um pouco depois do último toque, uma vez só, com o Desfazer
  const durToques = new Map();
  function durPasso(it, n) {
    const t = durToques.get(it.id) || { soma: 0, antes: { id: it.id, dur: durNum(it.dur), durAt: it.durAt || "" }, timer: 0 };
    const novo = Math.min(3650, Math.max(1, durNum(it.dur) + n));
    if (novo === durNum(it.dur)) return;
    t.soma += novo - durNum(it.dur);
    it.dur = novo;
    clearTimeout(t.timer);
    durToques.set(it.id, t);
    refreshAll();
    t.grava = async () => {
      clearTimeout(t.timer);
      durToques.delete(it.id);
      if (!t.soma) { refreshAll(); return; }
      try {
        const res = await API.post("api/items/bulk", { items: [{ id: it.id, durMais: t.soma }] });
        setRev(res.rev); res.items.forEach(upsertItem); derive(); refreshAll();
        const x = res.items[0];
        toast(`${x.name}: ${durText(x.dur)}, até ${ateCurto(x)}`, { action: "Desfazer", onAction: () => voltaDur(t.antes) });
      } catch (e) { fail(e); try { await loadData(); refreshAll(); } catch { /* fora do ar: o aviso já diz */ } } // a linha volta ao que está gravado
    };
    t.timer = setTimeout(t.grava, 900);
  }
  // 1.226.0: um consumível como está antes do Comprei hoje ou do Substituir, para o Desfazer: a duração e a embalagem
  const comoEsta = (x) => ({ id: x.id, dur: durNum(x.dur), durAt: x.durAt || "", ...(x.validade || x.lote ? { validade: x.validade || "", lote: x.lote || "", valAt: x.valAt || "" } : {}) });
  async function voltaDur(antes) {
    try { const back = await API.post("api/items/bulk", { items: [antes] }); setRev(back.rev); back.items.forEach(upsertItem); derive(); refreshAll(); }
    catch (e) { fail(e); }
  }
  // 1.223.0, IN-R02: o Comprei hoje da linha: a mesma duração, contada de hoje (o comprei do CorrerIA faz igual), com o Desfazer
  const COMPREI = new Set(); // as que estão gravando: dois toques seguidos valem um (o botão desligado perderia o foco do teclado)
  async function compreiHoje(it) {
    if (COMPREI.has(it.id)) return;
    COMPREI.add(it.id);
    try {
      const toque = durToques.get(it.id);
      if (toque) await toque.grava(); // os dias que a pessoa acabou de pôr no − e no + valem antes
      const x = D.itemById.get(it.id) || it, antes = comoEsta(x);
      const res = await API.put(`api/items/${encodeURIComponent(x.id)}`, { _comprado: true });
      setRev(res.rev); upsertItem(res.item); derive(); refreshAll();
      toast(`Compra registrada: ${res.item.name}${durAte(res.item) ? `, até ${ateCurto(res.item)}` : ""}`, { action: "Desfazer", onAction: () => voltaDur(antes) });
    } catch (e) { fail(e); } finally { COMPREI.delete(it.id); }
  }
  // 1.140.0: Vendas › Selecionar › Alterar N itens: o Percentual sobre o valor (os PCTS e o Outro, como no Pôr à venda),
  // começando em Manter; o preço pedido de cada um sai do valor dele (o vl: o de hoje com o Valor de hoje ligado). Sem a
  // Observação (o dono: "observação nao deve entrar na alteração em lote"); por último, antes do Aplicar, **Como vão ficar**
  // (o preço de cada um), que fecha pelo título (o dono: "deve ficar por ultimo antes de salvar, em uma parte que pode ser
  // retraida/expandida"); o Desfazer volta o preço de antes
  function selEditVenda(its) {
    const n = plural(its.length, "item", "itens");
    const base = new Map(its.map((i) => [i.id, Math.round((vl(i) || 0) * 100) / 100]));
    const semValor = its.filter((i) => !(base.get(i.id) > 0)).length;
    if (semValor === its.length) { toast(its.length === 1 ? "O item não tem valor para calcular o preço." : "Nenhum tem valor para calcular o preço."); return; }
    const chip = (name, value, label, on = false, icone = "") => `<label class="chip"><input type="radio" name="${name}" value="${esc(value)}"${on ? " checked" : ""}>${icone ? icTxt(icone, label) : label}</label>`;
    const entry = openDialog({
      cls: "modal narrow", label: `Alterar ${n}`,
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("edit", `Alterar ${n}`)}</h2><button class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <form class="dlg-b" data-bv><div class="form">
          <div class="field" data-f="pct"><span class="lbl" id="bv-l-pct">Percentual sobre o valor</span>
            <p class="help">O preço de venda sai do valor de cada um.${semValor ? ` ${semValor === 1 ? "Um sem valor fica com o preço de antes." : `${int(semValor)} sem valor ficam com o preço de antes.`}` : ""}</p>
            <div class="chips vp-pcts" role="radiogroup" aria-labelledby="bv-l-pct">${chip("bv-pct", KEEP, "Manter", true, "check")}${PCTS.map((p) => chip("bv-pct", p, pctRotulo(p), false, "tag")).join("")}</div>
            <div class="vp-outro"><input id="bv-pct-n" class="input" inputmode="text" placeholder="Outro: -15 ou 15" autocomplete="off" aria-label="Outro percentual"><span aria-hidden="true">%</span></div></div>
          <div class="field dobravel" data-f="previa"><span class="lbl" id="bv-l-previa">${oti("tag")}Como vão ficar</span><ul class="vp-lista" data-vp-lista aria-labelledby="bv-l-previa"></ul></div>
        </div></form>
        <div class="dlg-f"><button class="btn primary" data-ok disabled>${ic("check")}Aplicar</button></div></div>`,
    });
    const dlg = entry.dlg, outro = $("#bv-pct-n", dlg), ul = $("[data-vp-lista]", dlg), previa = $('[data-f="previa"]', dlg);
    const val = (name) => { const r = $(`input[name="${name}"]:checked`, dlg); return r ? r.value : KEEP; };
    // o percentual: o atalho marcado ou o número escrito (escrever desmarca os atalhos; apagar volta ao Manter)
    const pct = () => (val("bv-pct") !== KEEP ? +val("bv-pct") : outro && outro.value.trim() ? pctDe(outro.value) : KEEP);
    const preco = (i, p) => (typeof p === "number" && base.get(i.id) > 0 ? comPct(base.get(i.id), p) : +(i.sale || {}).price || 0);
    const sync = () => {
      const p = pct();
      if (p === null) outro.setAttribute("aria-invalid", "true"); else outro.removeAttribute("aria-invalid");
      ul.innerHTML = its.map((i) => `<li><span class="vp-n">${esc(i.name)}</span><span class="vp-v">${preco(i, p) ? esc(money(preco(i, p))) : "Sem preço"}</span></li>`).join("");
      // fechado, ao lado do título: quantos e a soma dos preços pedidos
      previa.dataset.vazio = `${plural(its.length, "item", "itens")} · ${money(its.reduce((t, i) => t + preco(i, p), 0))}`;
      valoresCampos(dlg);
      $("[data-ok]", dlg).disabled = p === null || p === KEEP;
    };
    dlg.addEventListener("change", (e) => { if (e.target.name === "bv-pct") outro.value = ""; sync(); });
    dlg.addEventListener("input", (e) => {
      if (e.target === outro) {
        $$('input[name="bv-pct"]', dlg).forEach((r) => (r.checked = false));
        if (!outro.value.trim()) $('input[name="bv-pct"]', dlg).checked = true; // vazio: Manter
      }
      sync();
    });
    sync();
    let busy = false;
    const go = async () => {
      if (busy || $("[data-ok]", dlg).disabled) return;
      busy = true;
      try {
        const p = pct();
        const todo = its.filter((i) => base.get(i.id) > 0).map((i) => ({ id: i.id, sale: { price: comPct(base.get(i.id), p) } }));
        // o Desfazer: o preço de antes ("" tira; a observação fica como está)
        const antes = todo.map((x) => ({ id: x.id, sale: { price: ((D.itemById.get(x.id) || {}).sale || {}).price || "" } }));
        const res = await API.post("api/items/bulk", { items: todo });
        if (SEL) SEL = new Set(); // feita a mudança, os itens ficam desmarcados (como no Alterar)
        setRev(res.rev); res.items.forEach(upsertItem); derive(); requestClose(entry, { force: true }); refreshAll();
        toast(plural(res.items.length, "item alterado", "itens alterados"), { action: "Desfazer", onAction: async () => {
          try { const back = await API.post("api/items/bulk", { items: antes }); setRev(back.rev); back.items.forEach(upsertItem); derive(); refreshAll(); }
          catch (er) { fail(er); }
        } });
      } catch (e) { fail(e); }
      finally { busy = false; }
    };
    $("[data-bv]", dlg).addEventListener("submit", (e) => { e.preventDefault(); go(); });
    guardaCampos(entry); // 1.121.0: «Salvar as mudanças?»
    dlg.addEventListener("click", (e) => { if (e.target.closest("[data-x]")) requestClose(entry); if (e.target.closest("[data-ok]")) go(); });
  }
  /* 1.174.0 (o dono: "na seleção em massa de consumiveis e vendas, ter o recurso do caso vendas de tirar do vendas em lote e
     de consumiveis, arquivar em lote"): no Selecionar, o Tirar da venda (Vendas) e o Arquivar (Consumíveis), de uma vez pelo
     POST api/items/bulk, com o Desfazer (a venda volta com o preço, a observação e o desde quando de cada um) */
  async function emLote(its, mudar, volta, aviso) {
    if (!its.length) return;
    try {
      const res = await API.post("api/items/bulk", { items: its.map((i) => ({ id: i.id, ...mudar })) });
      if (SEL) SEL = new Set(); // feita a mudança, os itens ficam desmarcados (como no Alterar)
      setRev(res.rev); res.items.forEach(upsertItem); derive(); refreshAll();
      toast(aviso(res.items.length), { action: "Desfazer", onAction: async () => {
        try { const back = await API.post("api/items/bulk", { items: its.map(volta) }); setRev(back.rev); back.items.forEach(upsertItem); derive(); refreshAll(); }
        catch (e) { fail(e); }
      } });
    } catch (e) { fail(e); }
  }
  const tirarDaVendaLote = (its) => emLote(its, { sale: false }, (i) => ({ id: i.id, sale: i.sale }),
    (n) => (n === 1 ? "Fora da venda" : `${plural(n, "item", "itens")} fora da venda`));
  const arquivarLote = (its) => emLote(its, { archived: true }, (i) => ({ id: i.id, archived: false }),
    (n) => plural(n, "consumível arquivado", "consumíveis arquivados"));
  async function tirarDaVenda(it) {
    const antes = it.sale;
    try {
      const res = await API.put(`api/items/${encodeURIComponent(it.id)}`, { sale: false, _base: it.updatedAt });
      setRev(res.rev); upsertItem(res.item); derive(); refreshAll();
      toast("Fora da venda", { action: "Desfazer", onAction: async () => {
        try { const now = D.itemById.get(it.id); const back = await API.put(`api/items/${encodeURIComponent(it.id)}`, { sale: antes, _base: now?.updatedAt }); setRev(back.rev); upsertItem(back.item); derive(); refreshAll(); }
        catch (e) { fail(e); }
      } });
    } catch (e) { fail(e); }
  }
  // Vendido: o valor, o dia e, com o GerencIA ligado, a pergunta do recebimento (a pessoa escolhe: lançar ou não)
  function openVendido(it) {
    const chip = (name, value, label, on = false, icone = "") => `<label class="chip"${value === "outra" ? " data-outra" : ""}><input type="radio" name="${name}" value="${esc(value)}"${on ? " checked" : ""}>${icone ? `${ic(icone, "sm")}<span${value === "outra" ? " data-outra-l" : ""}>${label}</span>` : label}</label>`;
    const hojeIso = diaMais(0), ontemIso = diaMais(-1);
    const entry = openDialog({
      cls: "modal narrow", label: "Vendido",
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("check", "Vendido")}</h2><button class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <form class="dlg-b" data-vd><div class="form">
          <p class="help">${esc(it.name)} sai do inventário e fica em Vendas › Vendidos.</p>
          <div class="field"><label for="vd-valor">Valor da venda</label><div class="money"><input id="vd-valor" class="input" name="valor" aria-required="true" inputmode="decimal" value="${esc(moneyInput((it.sale || {}).price))}" autocomplete="off"></div></div>
          <div class="field"><span class="lbl" id="vd-dia-l">Quando</span><div class="chips grid" role="radiogroup" aria-labelledby="vd-dia-l">${chip("vd-dia", hojeIso, "Hoje", true, "sun")}${chip("vd-dia", ontemIso, "Ontem", false, "history")}${chip("vd-dia", "outra", "Outra data", false, "calendar")}</div>
            <div data-vd-cal hidden></div></div>
          ${S.gerenciaRecebe ? `<div class="field" data-f="receber"><span class="lbl" id="vd-rec-l">Lançar o recebimento no GerencIA?</span>
            <div class="chips grid" role="radiogroup" aria-labelledby="vd-rec-l">${chip("vd-rec", "sim", "Lançar", false, "wallet")}${chip("vd-rec", "nao", "Não lançar", false, "close")}</div></div>`
            : (S.motivos || {}).receber ? `<p class="help motivo" data-slot="vd-rec-motivo">${esc(S.motivos.receber)}</p>` : ""}
          <div class="formerr" data-err hidden></div>
        </div></form>
        <div class="dlg-f"><button class="btn primary" data-ok>${ic("check")}Vendido</button></div></div>`,
    });
    const dlg = entry.dlg, form = $("[data-vd]", dlg), err = $("[data-err]", dlg);
    const val = (name) => (form.querySelector(`input[name="${name}"]:checked`) || {}).value || "";
    // 1.134.0 (o dono, com o print do Quando: "campos de data deve ser no padrão"): a Outra data abre o mês no visual do app,
    // como o Prazo da Nova tarefa (o calHtml); escolhido o dia, ele fica no botão e o mês fecha. Até amanhã, como o servidor
    const cal = calendario($("[data-vd-cal]", dlg), { ate: diaMais(1), aoEscolher: (d) => { $("[data-outra-l]", dlg).textContent = dataCurta(d); err.hidden = true; } });
    dlg.addEventListener("change", (e) => { if (e.target.name === "vd-dia") { if (e.target.value === "outra") cal.abrir(); else cal.fechar(); } err.hidden = true; });
    // o aviso sai enquanto a pessoa escreve o valor: no celular, sair do campo (o change) no toque numa data encolhia a janela
    // (presa embaixo) e o toque caía fora da data
    form.valor.addEventListener("input", () => { err.hidden = true; });
    $("[data-outra]", dlg).addEventListener("click", (e) => { if (e.target.matches("input") && e.target.checked && !cal.aberto && cal.valor) cal.abrir(); });
    cursorNo(form.valor);
    let busy = false;
    const go = async () => {
      if (busy) return;
      const erro = (m, campo) => { err.hidden = false; err.textContent = m; if (campo) recusar(campo); };
      if (!form.valor.value.trim()) return erro("Coloque o valor da venda.", form.valor);
      const dia = val("vd-dia") === "outra" ? cal.valor : val("vd-dia");
      if (!dia) { cal.abrir(); return erro("Escolha a data."); }
      const rec = val("vd-rec");
      if (S.gerenciaRecebe && !rec) return erro("Escolha se o recebimento vai para o GerencIA.");
      busy = true;
      try {
        const res = await API.post(`api/items/${encodeURIComponent(it.id)}/sell`, { value: form.valor.value.trim(), date: dia, receber: rec === "sim" });
        setRev(res.rev); removeItem(it.id); S.sold = (S.sold || []).filter((x) => x.id !== res.sold.id).concat([res.sold]); derive();
        finalizeThen(entry, () => {
          if (sheet && sheet.itemId === it.id) requestClose(sheet, { force: true });
          refreshAll();
          if (res.erro_gerencia) fail(new Error(`Vendido. O recebimento não foi para o GerencIA: ${res.erro_gerencia}`));
          else toast(res.recebido ? "Vendido. O recebimento foi para o GerencIA." : "Vendido", { action: "Desfazer", onAction: () => desfazerVenda(res.sold.id) });
        });
      } catch (e) { erro(e.message); }
      finally { busy = false; }
    };
    form.addEventListener("submit", (e) => { e.preventDefault(); go(); });
    guardaCampos(entry); // 1.226.4: «Salvar as mudanças?»
    dlg.addEventListener("click", (e) => { if (e.target.closest("[data-x]")) requestClose(entry); if (e.target.closest("[data-ok]")) go(); });
  }
  async function desfazerVenda(id) {
    const v = (S.sold || []).find((x) => x.id === id);
    try {
      const res = await API.post(`api/sold/${encodeURIComponent(id)}/restore`, {});
      setRev(res.rev); S.sold = (S.sold || []).filter((x) => x.id !== id); upsertItem(res.item); derive(); refreshAll();
      toast(v && v.soldReceived ? "De volta ao inventário. O recebimento continua no GerencIA." : "De volta ao inventário");
    } catch (e) { fail(e); }
  }
  async function receberVenda(id) {
    try {
      const res = await API.post(`api/sold/${encodeURIComponent(id)}/receber`, {});
      setRev(res.rev); S.sold = (S.sold || []).map((x) => (x.id === id ? res.sold : x)); refreshAll();
      toast("Recebimento lançado no GerencIA");
    } catch (e) { fail(e); }
  }
  async function apagarVendido(id) {
    const v = (S.sold || []).find((x) => x.id === id);
    if (!v) return;
    const ok = await confirmBox({ title: "Apagar dos vendidos?", body: `<b>${esc(v.name)}</b> sai dos vendidos. Dá para trazer de volta por 30 dias, em Configurações › Dados.`, ok: "Apagar", danger: true });
    if (!ok) return;
    try {
      const res = await API.del(`api/sold/${encodeURIComponent(id)}`);
      setRev(res.rev); S.sold = (S.sold || []).filter((x) => x.id !== id); refreshAll();
      toast("Apagado dos vendidos");
    } catch (e) { fail(e); }
  }

  // -- Consumíveis (1.78.0, Mais > Consumíveis): o que se gasta e se compra de novo, por categoria, com a quantidade
  // 1.157.0: os consumíveis arquivados, no fim, recolhidos (o PADROES.md: "Inativos no fim, recolhidos")
  function arquivadosHtml() {
    if (!D.arqItems.length) return "";
    const its = D.arqItems.toSorted((a, b) => a.name.localeCompare(b.name, "pt-BR"));
    return `<details class="news-out arquivados"${document.querySelector(".arquivados[open]") ? " open" : ""}><summary>${ic("chev", "sm")}${oti("archive")}Arquivados (${int(its.length)})</summary>
      <ul class="ilist">${its.map((it) => itemRow(it, { mode: "room" })).join("")}</ul></details>`;
  }
  function viewCons() {
    if (!D.consItems.length) {
      return `<div class="mscreen"><div class="empty">${emptyMark()}<h2>Nenhum consumível ainda</h2>
        <p>${CONS_FRASE}</p>
        <div class="acts"><button type="button" class="btn nova" data-act="item-new" data-room="${esc(consId())}">${ic("plus")}Adicionar consumível</button></div></div>${arquivadosHtml()}</div>`;
    }
    // 1.91.0 (o dono: "agrupamento por cômodo e categoria e opção de retrair"): Agrupar por Categoria ou, com Consumíveis por
    // cômodo, por Cômodo (o de vários cômodos aparece em cada um; os sem cômodo, no fim); cada grupo fecha pelo título e o aparelho lembra.
    const porNome = (a, b) => a.name.localeCompare(b.name, "pt-BR");
    // 1.102.0: e por Vencimento (o Dura até ou a validade), o que acaba primeiro no alto de cada grupo
    const pedido = LS.get("cons-agrupar", "cat");
    const como = pedido === "comodo" && consComodoOn() ? "comodo" : pedido === "vence" ? "vence" : "cat";
    const porData = (a, b) => (fimData(a) || 0) - (fimData(b) || 0) || porNome(a, b);
    const hoje = new Date();
    const filtro = consFiltro(), lista = D.consItems.filter((it) => venceNo(it, filtro, hoje));
    const groups = (como === "comodo"
      ? [...D.rooms.map((r) => [`r:${r.id}`, r.name, "rooms", lista.filter((it) => usadoEm(it).some((x) => x.id === r.id))]),
        ["r:", "Sem cômodo", "drop", lista.filter((it) => !usadoEm(it).length)]]
      : como === "vence"
        ? VENCE.map(([k, name]) => [`v:${k}`, name, k === "sem" ? "drop" : "clock", lista.filter((it) => venceGrupo(it, hoje) === k)])
          .map(([k, name, i, its]) => [k, k === "v:acabou" && its.some(pelaValidade) ? "Já acabou ou venceu" : name, i, its]) // 1.226.0
        : CCATS.map(([k, name]) => [`c:${k}`, name, "drop", lista.filter((it) => (CCAT[it.cat] ? it.cat : "c-outros") === k)])
    ).filter((g) => g[3].length);
    const opcoes = [["cat", "Categoria", "grid"], ["vence", "Vencimento", "clock"], ...(consComodoOn() ? [["comodo", "Cômodo", "rooms"]] : [])];
    // 1.125.0 (o dono: "Opção de seleção em lote para poder alterar cômodo e categoria"): o Selecionar do Buscar também aqui,
    // na linha da contagem; marcados, o Alterar muda a categoria e, com Consumíveis por cômodo, onde são usados
    const sel = SEL && SEL_TELA === "cons" ? SEL : null;
    if (sel) { const ok = new Set(lista.map((i) => i.id)); for (const id of [...sel]) if (!ok.has(id)) sel.delete(id); }
    const n = sel ? sel.size : 0;
    const topo = sel
      ? `<div class="ssum sel"><button type="button" class="btn ghost icon sm" data-act="sel-end" aria-label="Cancelar seleção">${ic("close")}</button>
        <span class="sel-n">${n ? plural(n, "selecionado", "selecionados") : "Selecionar"}</span>
        <button type="button" class="btn ghost sm" data-act="sel-all">${ic("checks", "sm")}${n && n === lista.length ? "Nenhum" : "Todos"}</button></div>`
      : `<div class="ssum"><span class="ssum-n">${plural(lista.length, "consumível", "consumíveis")}</span><button type="button" class="sel-go" data-act="sel-start">${ic("checks", "sm")}Selecionar</button></div>`;
    return `<div class="mscreen cons">
      ${campoBusca("cons", "Procurar consumível", dobrarGrupos(".mscreen.cons"))}
      <div class="alto-lista">${consFiltrosHtml(filtro)}${agruparHtml("cons-agrupar", opcoes, como, "cons-agrupar", true)}</div>
      ${lista.length ? topo : `<p class="empty-line" data-slot="cons-nada">${filtro === "amei" ? "Nenhum consumível amado em uso. Os arquivados ficam em Mais › Gostos." : filtro === "odiei" ? "Nenhum consumível odiado em uso." : "Nenhum consumível vence nesse período."}</p>`}
      ${groups.map(([key, name, icone, its]) => grupoHtml("cons-fechados", key, name, icone, plural(its.length, "consumível", "consumíveis"),
        `<ul class="ilist">${its.sort(como === "vence" ? porData : porNome).map((it) => itemRow(it, { mode: como === "comodo" ? "cons" : "room", ...(sel ? { pick: sel.has(it.id) } : { acoes: true }) })).join("")}</ul>`, key === "v:acabou" ? "acabou" : "", como === "cat" ? corCat(key.slice(2)) : como === "comodo" ? corRoom(key.slice(2)) : "")).join("")}
      ${sel ? selBarra(n, plural(n, "consumível", "consumíveis"), "sel-arquivar", "archive", "Arquivar") : arquivadosHtml()}
    </div>`;
  }
  function matches(it, toks) {
    const room = D.roomById.get(it.room);
    const hay = norm(`${it.name} ${it.details} ${it.brand || ""} ${it.model || ""} ${zonesOn() ? it.zone : ""} ${room?.name || ""} ${tagOf(it)} ${(isCons(it.room) ? CCAT[it.cat] : CAT[it.cat]) || ""} ${(gostoDe(it) || {}).por || ""} ${it.lentTo || ""} ${nomesDeAntes(it).join(" ")} ${it.lote || ""}`); // 1.178.0: e o porquê do Amei; 1.224.0: com quem está e os nomes de antes do Juntar; 1.226.0: e o lote
    return toks.every((t) => hay.includes(t));
  }

  // -- busca
  // o tipo, na busca (só quando há bens): os itens da casa ou um grupo de Mais > Bens; num tipo de bem, sem cômodo e categoria
  // 1.78.0: só os tipos que há (os itens da casa, os grupos dos bens e os consumíveis); com um só, sem o filtro
  const tipos = () => { const t = [itensOn() && ["casa", "Itens da casa"], ...(D.bensItems.length ? [["imoveis", "Imóveis"], ["veiculos", "Veículos"], ["outros", "Outros bens"]] : []),
    D.consItems.length && ["consumiveis", "Consumíveis"], D.arqItems.length && ["arquivados", "Consumíveis arquivados"]].filter(Boolean); return t.length > 1 ? [["", "Todos os tipos"], ...t] : []; };
  const tipoBens = (t) => t === "imoveis" || t === "veiculos" || t === "outros";
  // 1.157.0 (o dono: "na parte de busca eu vou poder filtrar pelo arquivados e deve mostrar esse sabonete velho"): o tipo
  // Consumíveis arquivados, com os filtros dos consumíveis; nos outros tipos, os arquivados não aparecem
  const tipoCons = (t) => t === "consumiveis" || t === "arquivados";
  const tipoArea = (t) => tipoBens(t) || tipoCons(t); // fora dos cômodos
  // 1.105.3 (o dono: "as categorias são individuais"): cada tipo tem as suas categorias. Os itens da casa usam as da
  // casa sem Imóveis e Veículos (que são o tipo de um bem; só se um item da casa já usa); os consumíveis, as deles; os bens e
  // Todos os tipos, nenhuma. Com um tipo só, o filtro do tipo não aparece e vale o que há.
  const BENS_CATS = new Set(["imoveis", "veiculos"]);
  const catsCasa = (...manter) => CATS.filter(([k]) => !BENS_CATS.has(k) || manter.includes(k));
  function tipoDaBusca(q) {
    const T = tipos();
    if (!T.length) return itensOn() || !D.consItems.length ? "casa" : "consumiveis";
    if (q.tipo && T.some(([k]) => k === q.tipo)) return q.tipo;
    if (q.cat && BENS_CATS.has(q.cat) && !D.items.some((i) => !isArea(i.room) && i.cat === q.cat) && T.some(([k]) => k === q.cat)) return q.cat; // um link antigo de um bem
    if (q.cat && CAT[q.cat] && T.some(([k]) => k === "casa")) return "casa"; // o link de uma categoria (os Gráficos, a ficha)
    if (q.cat && CCAT[q.cat] && T.some(([k]) => k === "consumiveis")) return "consumiveis";
    return "";
  }
  // o que cada tipo filtra: o cômodo (o do item; num consumível, onde é usado, com Consumíveis por cômodo) e as categorias
  function filtrosDe(tipo) {
    const room = tipoCons(tipo) ? consComodoOn() : !tipoArea(tipo) && itensOn();
    const cats = tipo === "casa" ? catsCasa(...D.items.filter((i) => !isArea(i.room)).map((i) => i.cat)) : tipoCons(tipo) ? CCATS : [];
    // 1.224.0, IN-R04: o Mostrar › Emprestados, só com algum
    return { room, cats, falta: base.name === "itens", emp: base.name === "itens" && D.items.some((i) => i.lentTo && !isArea(i.room)) };
  }
  /* 1.223.0, IN-R03, o que falta preencher: o Falta dos Filtros da tela Itens. Pode marcar mais de um, e aparece quem tem
     qualquer uma das faltas marcadas (o endereço guarda: falta=foto,nota). O app não guarda o que é cada anexo: a nota se
     conhece pelo nome do arquivo, e um nome que não diz nada vale como nota (a mesma conta do tem_nota do ferramentas.py) */
  const FALTA = [["foto", "Sem foto", "image"], ["valor", "Sem valor", "wallet"], ["nota", "Sem nota", "receipt"]];
  const D_NOTA = "\\b(?:nota fiscal|cupom fiscal|nfc?-?e)\\b"; // nos detalhes: o que a leitura de uma nota escreve (e o que escrevia antes)
  const COM_NOTA = new RegExp(D_NOTA), SEM_NOTA = new RegExp(`sem (?:a |o )?${D_NOTA}`, "g");
  const E_NOTA = /\b(nota[a-z]*|nf[ce]{0,2}\d*|danfe\d*|cupo[mn]s?|recibos?|faturas?|comprovantes?|invoice)\b/;
  const E_OUTRO = /\b(garantia|manual|manuais|certificado|seguro|apolice|etiqueta|contrato|escritura|laudo|guia)\b/;
  const notasDe = (it) => (it.anexos || []).filter((x) => { const n = x && norm(x.nome).replace(/[^a-z0-9]+/g, " "); return x && (E_NOTA.test(n) || !E_OUTRO.test(n)); });
  const temNota = (it) => COM_NOTA.test(norm(it.details).replace(SEM_NOTA, "")) || notasDe(it).length > 0;
  const FALTA_NO = { foto: (it) => !(it.photos || []).length, valor: (it) => !(+it.value > 0), nota: (it) => !temNota(it) };
  const faltasDe = (q) => { const v = String(q.falta || "").split(","); return FALTA.filter(([k]) => v.includes(k)); };
  function faltaGrupo(q) { // de marcar mais de um: sem a caixa do sfGrupo, que guarda uma escolha só
    const on = faltasDe(q).map(([k]) => k);
    return `<div class="field sf-grupo"><span class="lbl sf-t" id="sf-falta-l">${oti("alert")}Falta</span>
      <div class="pick-grid sf-pick" role="group" aria-labelledby="sf-falta-l">${FALTA.map(([k, v, icone]) => `<button type="button" class="pk${on.includes(k) ? " on" : ""}" data-act="search-falta" data-v="${k}" aria-pressed="${on.includes(k)}">${ic(icone, "sm")}<span>${v}</span></button>`).join("")}</div></div>`;
  }
  const noComodo = (it, rid) => it.room === rid || (isCons(it.room) && usadoEm(it).some((r) => r.id === rid));
  // 1.108.0: Buscar › Agrupar por (o padrão dos Consumíveis, fora dos Filtros): Nenhum, Cômodo (os itens da casa pelo cômodo,
  // os consumíveis pelos cômodos onde são usados, os bens e os outros consumíveis à parte), Categoria (com um tipo que as tem) e,
  // em Todos os tipos, Tipo. As escolhas seguem os filtros do tipo; a de antes que não vale mais vira Nenhum.
  function buscaOpcoes(q) {
    const tipo = tipoDaBusca(q), F = filtrosDe(tipo);
    // 1.110.0 (PADROES.md, "O alto das listas"): o Nenhum (de início) por último
    return [...(F.room ? [["comodo", "Cômodo", "rooms"]] : []), ...(F.cats.length ? [["cat", "Categoria", "grid"]] : []),
      ...(tipo === "" && tipos().length ? [["tipo", "Tipo", "layers"]] : []), ["", "Nenhum", "sort"]];
  }
  const buscaComo = (q) => { const k = LS.get("busca-agrupar", ""); return buscaOpcoes(q).some(([o]) => o === k) ? k : ""; };
  const buscaAgrupar = (q) => (buscaOpcoes(q).length > 1 ? agruparHtml("busca-agrupar", buscaOpcoes(q), buscaComo(q), "busca-agrupar", true) : "");
  function gruposDaBusca(q, list) {
    const como = buscaComo(q), tipo = tipoDaBusca(q);
    let ordem;
    if (como === "comodo") ordem = [...D.rooms.map((r) => [`r:${r.id}`, r.name, "rooms"]), ["a:bens", "Bens", "home"], ["a:cons", "Consumíveis", "drop"], ["r:", "Sem cômodo", "rooms"]];
    else if (como === "cat") ordem = tipoCons(tipo) ? CCATS.map(([k, v]) => [k, v, "drop"]) : CATS.map(([k, v]) => [k, v, "grid"]);
    else ordem = tipos().filter(([k]) => k).map(([k, v]) => [k, v, { casa: "package", imoveis: "home", veiculos: "car", outros: "gem", consumiveis: "drop" }[k] || "tag"]);
    const by = new Map(ordem.map(([k]) => [k, []]));
    const por = (it) => {
      if (como === "cat") return [isCons(it.room) ? (CCAT[it.cat] ? it.cat : "c-outros") : CAT[it.cat] ? it.cat : "outros"];
      if (como === "tipo") return [isBens(it.room) ? bensGroup(it) || "outros" : isCons(it.room) ? "consumiveis" : "casa"];
      if (isBens(it.room)) return ["a:bens"];
      if (isCons(it.room)) { const us = usadoEm(it); return us.length ? us.map((r) => `r:${r.id}`) : [tipoCons(tipo) ? "r:" : "a:cons"]; }
      return [`r:${it.room}`];
    };
    for (const it of list) for (const k of por(it)) if (by.has(k)) by.get(k).push(it);
    return ordem.map(([k, nome, icone]) => ({ k, nome, icone, cor: como === "cat" ? corCat(k) : como === "comodo" && k.startsWith("r:") ? corRoom(k.slice(2)) : "", its: by.get(k) })).filter((g) => g.its.length);
  }
  function viewSearch(q, itens = false) { // itens (1.155.0): a tela Itens, sem o filtro do tipo
    if (itens ? !D.houseCount : !D.items.length && !(D.arqItems || []).length) return nadaAinda(); // 1.216.0: sem nada para achar, sem a busca e os filtros
    const ord = q.ord || (q.q ? "rel" : "val");
    const filtrosShut = altoFechado("busca-filtros");
    const TIPOS = itens ? [] : tipos(), tipo = tipoDaBusca(q), F = filtrosDe(tipo);
    const n = (TIPOS.length ? 1 : 0) + (F.room ? 1 : 0) + (F.cats.length ? 1 : 0) + (F.falta ? 1 : 0) + (F.emp ? 1 : 0);  // 1.207.0: sem a Ordem (o Ordenar por)
    return `
    <section class="sbar">
      <div class="busca-linha">
      <form data-form="search" role="search">${procurar(`name="q" data-input="search-q"`, zonesOn() ? "Procurar por nome, marca, detalhe ou zona" : "Procurar por nome, marca ou detalhe", q.q)}</form>
      ${dobrarGrupos("#results")}
      </div>
      <div class="alto-lista">
      ${n ? `<button type="button" class="filtros-h" id="filtros-h" tabindex="-1" data-act="search-filtros" aria-expanded="${!filtrosShut}">${ic("sliders", "sm")}<span>Filtros${filtrosShut ? filtrosVal(q, TIPOS, tipo, F) : ""}</span>${ic("chev", "sm seta")}</button>
      <div class="sfilters n${n}" role="group" aria-labelledby="filtros-h"${filtrosShut ? " hidden" : ""}>
        ${TIPOS.length ? sfGrupo("search-tipo", "Tipo", TIPOS, tipo) : ""}
        ${F.room ? sfGrupo("search-room", "Cômodo", [["", "Todos os cômodos"], ...D.rooms.map((r) => [r.id, r.name])], q.room || "", "", "room") : ""}
        ${F.cats.length ? sfGrupo("search-cat", "Categoria", [["", "Todas as categorias"], ...F.cats], q.cat || "", "", true) : ""}
        ${F.falta ? faltaGrupo(q) : ""}
        ${F.emp ? sfGrupo("search-emp", "Mostrar", [["", "Todos os itens"], ["1", "Emprestados"]], q.emp ? "1" : "") : ""}
      </div>` : ""}
      ${buscaAgrupar(q)}
      ${ordenarHtml(ord)}
      </div>
    </section>
    <div id="results" data-resultados>${resultsHtml(q, itens)}</div>`;
  }
  /* 1.203.0 (o dono, com os prints dos Filtros: "mesma coisa aqui", "mesmo aqui", depois de "trazer em forma de botões mesmo,
     igual os outros padrões"): cada filtro é um grupo de botões (o pick-grid do Cômodo), não uma caixa de seleção. A caixa fica
     fora da vista e guarda o valor: o botão muda ela e avisa (o change de sempre), como no campo Cômodo (1.110.3). */
  /* 1.206.0 (o dono, com o print dos Filtros: "filtros fora do padrão, sem ícones padrões deles"; da Categoria: "mesma coisa
     aqui sem as cores"): cada opção com o ícone dela (o tipo, o cômodo, a ordem; o «Todos» com o de todos) e cada categoria
     com o pontinho na cor dela e, marcada, o fundo e a borda na cor dela (como no Cadastro); o resto na cor do app */
  const SF_OP_IC = {
    "search-tipo": { "": "layers", casa: "package", imoveis: "home", veiculos: "car", outros: "gem", consumiveis: "drop", arquivados: "archive" },
    "search-room": { "": "layers" },
    "search-cat": { "": "layers" },
    "search-emp": { "": "layers", 1: "user" },
  };
  /* 1.207.0 (o dono, com o print do Buscar › Filtros: "ordem não deve estar dentro do cômodo, do filtros, deve estar abaixo do
     agrupar por com uma nova sessão retrátil chamado Ordenar por"): a Ordem sai dos Filtros e vira o Ordenar por, logo
     embaixo do Agrupar por e feito como ele (o agruparHtml): fecha pelo título (fechado, a escolhida ao lado; o aparelho
     lembra, em busca-ordem-fechado) e as escolhas são as de antes, com os mesmos ícones. A escolhida continua no endereço
     (o ord); digitar passa para Mais relevantes, como antes (o updateSearch marca). */
  const ORD_IC = { rel: "star", val: "down", valasc: "up", az: "sort", new: "clock", code: "tag" };
  const ordNome = (ord) => (ORDERS.find(([k]) => k === ord) || ORDERS[1])[1];
  function ordenarHtml(ord) {
    const key = "busca-ordem", shut = altoFechado(key);
    return `<div class="agrupar ordenar${shut ? " fechado" : ""}">
      <button type="button" class="agrupar-l" id="${key}-l" tabindex="-1" data-act="agrupar-dobra" data-k="${key}" aria-expanded="${!shut}">${ic("sort", "sm")}<span>Ordenar por</span>${shut ? `<span class="agrupar-val">· ${esc(ordNome(ord))}</span>` : ""}${ic("chev", "sm seta")}</button>
      <div class="seg agrupar-seg" role="group" aria-labelledby="${key}-l" style="--n:3"${shut ? " hidden" : ""}>${ORDERS.map(([k, v]) => `<button type="button" data-act="busca-ordem" data-v="${k}" aria-pressed="${ord === k}">${ic(ORD_IC[k], "sm")}<span>${v}</span></button>`).join("")}</div></div>`;
  }
  const sfIcone = (input, k) => (SF_OP_IC[input] || {})[k] || (input === "search-room" ? "rooms" : "tag");
  function sfGrupo(input, rot, ops, sel, cls = "", cores = false) { // cores: true (a cor da categoria) ou "room" (1.209.0, a do cômodo)
    const id = `sf-${input}`;
    const bt = (k, v) => {
      const cor = !cores || !k ? "" : cores === "room" ? corRoom(k) : corCat(k);
      return `<button type="button" class="pk${k === sel ? " on" : ""}${cor ? " pk-acc" : ""}" data-sf="${esc(k)}" aria-pressed="${k === sel}"${cor ? ` data-accent="${esc(cor)}"` : ""}>${cor ? (cores === "room" ? pontoRoom(k) : pontoCat(k)) : ic(sfIcone(input, k), "sm")}<span>${esc(v)}</span></button>`;
    };
    return `<div class="field sf-grupo"><span class="lbl sf-t" id="${id}-l">${oti(SS_IC[input] || "sliders")}${rot}</span>
      <select class="select fora${cls ? ` ${cls}` : ""}" data-input="${input}" tabindex="-1" aria-hidden="true" aria-label="${rot}">${ops.map(([k, v]) => `<option value="${esc(k)}"${k === sel ? " selected" : ""}>${esc(v)}</option>`).join("")}</select>
      <div class="pick-grid sf-pick" role="group" aria-labelledby="${id}-l">${ops.map(([k, v]) => bt(k, v)).join("")}</div></div>`;
  }
  function sfMarcar(grupo, v) {
    $$("[data-sf]", grupo).forEach((x) => { const on = x.dataset.sf === v; x.classList.toggle("on", on); x.setAttribute("aria-pressed", String(on)); });
  }
  document.addEventListener("click", (e) => {
    const b = e.target.closest && e.target.closest("[data-sf]");
    if (!b) return;
    const grupo = b.closest(".sf-grupo"), sel = grupo && $("select", grupo);
    if (!sel || sel.value === b.dataset.sf) return;
    sel.value = b.dataset.sf;
    sfMarcar(grupo, b.dataset.sf);
    sel.dispatchEvent(new Event("change", { bubbles: true }));
  });
  /** 1.110.0 (PADROES.md): o Filtros fechado diz o que está escolhido (o tipo, o cômodo, a categoria e o que falta; a ordem não). */
  function filtrosVal(q, TIPOS, tipo, F) {
    const v = [];
    // o tipo sempre (também o «Todos os tipos» do começo); o cômodo e a categoria quando escolhidos
    if (TIPOS.length) v.push((TIPOS.find(([k]) => k === tipo) || TIPOS[0])[1]);
    if (F.room && q.room) v.push((D.rooms.find((r) => r.id === q.room) || {}).name || "");
    if (F.cats.length && q.cat) v.push((F.cats.find(([k]) => k === q.cat) || [, ""])[1]);
    if (F.falta) v.push(...faltasDe(q).map(([, nome]) => nome));
    if (F.emp && q.emp) v.push("Emprestados");
    const t = v.filter(Boolean);
    return `<span class="filtros-val"> · ${esc(t.length ? t.join(", ") : "Todos os itens")}</span>`;
  }
  function searchItems(q) {
    const toks = tokens(q.q || "");
    let list = D.items;
    const tipo = tipoDaBusca(q), F = filtrosDe(tipo);
    if (tipo === "casa") list = list.filter((i) => !isArea(i.room));
    else if (tipoBens(tipo)) list = list.filter((i) => isBens(i.room) && (bensGroup(i) || "outros") === tipo);
    else if (tipo === "consumiveis") list = list.filter((i) => isCons(i.room));
    else if (tipo === "arquivados") list = D.arqItems;
    if (F.room && q.room && D.rooms.some((r) => r.id === q.room)) list = list.filter((i) => noComodo(i, q.room)); // cômodo de um link antigo: vale Todos, como diz a seleção
    if (q.cat && F.cats.some(([k]) => k === q.cat)) {
      list = tipoCons(tipo) ? list.filter((i) => (CCAT[i.cat] ? i.cat : "c-outros") === q.cat)
        : list.filter((i) => !isArea(i.room) && (CAT[i.cat] ? i.cat : "outros") === q.cat);
    }
    const faltas = F.falta ? faltasDe(q) : [];
    if (faltas.length) list = list.filter((i) => faltas.some(([k]) => FALTA_NO[k](i)));
    if (F.emp && q.emp) list = list.filter((i) => i.lentTo);
    if (toks.length) list = list.filter((i) => matches(i, toks));
    const ord = q.ord || (toks.length ? "rel" : "val");
    const score = (it) => {
      const n = norm(it.name);
      let s = 0;
      for (const t of toks) { if (n.startsWith(t) || n.includes(" " + t)) s += 3; else if (n.includes(t)) s += 2; else s += 0.5; }
      return s;
    };
    const cmp = {
      rel: (a, b) => score(b) - score(a) || vl(b) - vl(a),
      val: (a, b) => vl(b) - vl(a),
      valasc: (a, b) => vl(a) - vl(b),
      az: (a, b) => a.name.localeCompare(b.name, "pt-BR"),
      new: (a, b) => parseDate(b.createdAt) - parseDate(a.createdAt),
      code: (a, b) => (D.roomById.get(a.room)?.order ?? 99) - (D.roomById.get(b.room)?.order ?? 99) || (a.seq || 0) - (b.seq || 0),
    }[ord] || ((a, b) => vl(b) - vl(a));
    return { list: list.toSorted(cmp), toks };
  }
  /* 1.216.0 (a revisão da primeira versão: com 3 mil itens, cada letra da busca travava um celular simples): até 300 itens,
     todas as linhas de uma vez (o dono, na 1.109.0: "ódio mortal pelo mostrar mais 120… buscar tudo por padrão"). Acima
     disso, as primeiras 60 na hora e o resto conforme a pessoa rola, sempre antes de a lista acabar e sem botão nenhum. A
     folga cobre até onde a tela está rolada (o Voltar, o marcar lá embaixo); um grupo fechado ganha as linhas ao abrir. */
  const TUDO = 300, PRIMEIRAS = 60, LEVA = 40, PERTO = 2400; // PERTO: os px que faltam para o fim da lista, para pôr mais
  let RESTO = [], folga = 0, restoT = 0;
  function linhasHtml(its, row, fechado = false) {
    const n = fechado && folga < Infinity ? 0 : Math.min(its.length, folga);
    folga -= n;
    if (n < its.length) RESTO.push({ its, row, de: n, k: RESTO.length });
    return `<ul class="ilist"${n < its.length ? ` data-resto="${RESTO.length - 1}"` : ""}>${its.slice(0, n).map(row).join("")}</ul>`;
  }
  function maisLinhas() {
    restoT = 0;
    for (const r of RESTO) {
      const ul = $(`#results [data-resto="${r.k}"]`);
      while (ul && ul.offsetParent && r.de < r.its.length && ul.getBoundingClientRect().bottom < window.innerHeight + PERTO) {
        ul.insertAdjacentHTML("beforeend", r.its.slice(r.de, r.de + LEVA).map(r.row).join(""));
        r.de += LEVA;
      }
      if (ul && r.de >= r.its.length) ul.removeAttribute("data-resto");
    }
    RESTO = RESTO.filter((r) => $(`#results [data-resto="${r.k}"]`));
  }
  const conferirResto = () => { if (RESTO.length && !restoT) restoT = requestAnimationFrame(maisLinhas); };
  window.addEventListener("scroll", conferirResto, { passive: true });
  window.addEventListener("resize", conferirResto);
  // 1.170.0 (o dono, na tela Itens: "botão de por a venda igual o bens ja faz"): na tela Itens (`itens`), as linhas com os
  // botões da venda, como nos Bens e no cômodo (o `acoes` do itemRow); o Buscar continua só com os links
  function resultsHtml(q, itens = false) {
    const { list, toks } = searchItems(q);
    const sum = list.reduce((s, i) => s + vl(i), 0);
    if (!list.length) {
      const semFiltros = q.room || q.cat || (itens ? faltasDe(q).length || q.emp : q.tipo) ? `<button type="button" class="btn" data-act="search-reset">${ic("sliders")}Limpar filtros</button>` : "";
      return q.q ? buscaNada("search-q", "", semFiltros) : `<div class="empty">${emptyMark()}<h2>Nenhum item com esses filtros</h2>${semFiltros ? `<div class="acts">${semFiltros}</div>` : ""}</div>`;
    }
    const shown = list; // 1.109.0 (o dono: "ódio mortal pelo mostrar mais 120… buscar tudo por padrão"): tudo, sem botão
    RESTO = [];
    folga = list.length > TUDO ? PRIMEIRAS + Math.ceil(Math.max(window.scrollY, scrollMemo.get(hashOf(base)) || 0) / 25) : Infinity; // 1.216.0
    setTimeout(conferirResto, 0);
    // os bens não têm cômodo: ficam de fora. 1.89.0: os consumíveis entram (a categoria e o cômodo onde são usados), mas
    // uma seleção é de um lado só: marcado um consumível, os itens da casa ficam de fora, e o contrário
    const podem = list.filter((i) => !isArea(i.room) || isCons(i.room));
    if (SEL) { const ok = new Set(podem.map((i) => i.id)); for (const id of [...SEL]) if (!ok.has(id)) SEL.delete(id); } // só o que está na lista
    const lado = SEL && SEL.size ? isCons(D.itemById.get([...SEL][0]).room) : podem.length ? isCons(podem[0].room) : false;
    const pickable = SEL && (SEL.size || !podem.some((i) => isCons(i.room) !== lado)) ? podem.filter((i) => isCons(i.room) === lado) : podem;
    const soCons = list.every((i) => isCons(i.room)); // só consumíveis: sem a soma (eles não têm valor)
    // 1.108.0: com o Agrupar por, um grupo por cômodo, categoria ou tipo, cada um com a contagem (e a soma) e que fecha
    const lista = (row) => {
      const gs = buscaComo(q) ? gruposDaBusca(q, shown) : null, fechados = new Set(LS.get("busca-fechados", []));
      // 1.179.0: com o Agrupar por Nenhum, um grupo só, que fecha, com o Abrir tudo (sem o Agrupar por, a lista solta)
      if (!gs) return buscaOpcoes(q).length > 1 ? grupoHtml("busca-fechados", "-", itens ? "Itens" : "Resultados", itens ? "package" : "search",
        shown.every((i) => isCons(i.room)) ? plural(shown.length, "consumível", "consumíveis") : `${plural(shown.length, "item", "itens")}<b>${moneyR(shown.reduce((t, i) => t + vl(i), 0))}</b>`, linhasHtml(shown, row, fechados.has("-")), "busca-g") : linhasHtml(shown, row);
      return gs.map((g) => grupoHtml("busca-fechados", g.k, g.nome, g.icone,
        g.its.every((i) => isCons(i.room)) ? plural(g.its.length, "consumível", "consumíveis") : `${plural(g.its.length, "item", "itens")}<b>${moneyR(g.its.reduce((t, i) => t + vl(i), 0))}</b>`,
        linhasHtml(g.its, row, fechados.has(g.k)), "busca-g", g.cor)).join("");
    };
    if (!SEL) {
      // 1.109.0 (o dono: "o padrão é na direita"): a contagem e a soma à esquerda, o Selecionar à direita, como nos outros apps
      // 1.148.0 (o dono: "Em todos os buscar e selecionar que tem padroniza o fechar e abrir ao lado do campo procurar"): o
      // Abrir tudo e o Fechar tudo dos grupos ficam ao lado do Procurar, no alto (saíram da linha da contagem)
      return `<div class="ssum"><span class="ssum-n">${plural(list.length, "item", "itens")}${soCons ? "" : ` · <b>${moneyR(sum)}</b>`}</span>${pickable.length ? `<button type="button" class="sel-go" data-act="sel-start">${ic("checks", "sm")}Selecionar</button>` : ""}</div>
      ${lista((it) => itemRow(it, { toks, acoes: itens, editar: true }))}`;
    }
    const n = SEL.size, all = n > 0 && n === podem.filter((i) => isCons(i.room) === lado).length, marca = new Set(pickable);
    const selSum = pickable.reduce((s, i) => s + (SEL.has(i.id) ? vl(i) : 0), 0);
    return `<div class="ssum sel"><button type="button" class="btn ghost icon sm" data-act="sel-end" aria-label="Cancelar seleção">${ic("close")}</button>
        <span class="sel-n">${n ? plural(n, "selecionado", "selecionados") : "Selecionar"}</span>${n && !lado ? `<b>${moneyR(selSum)}</b>` : ""}
        <button type="button" class="btn ghost sm" data-act="sel-all">${ic("checks", "sm")}${all ? "Nenhum" : "Todos"}</button></div>
      ${lista((it) => itemRow(it, { toks, pick: marca.has(it) ? !!SEL && SEL.has(it.id) : "off" }))}
      ${lado ? selBarra(n, plural(n, "consumível", "consumíveis")) : selBarra(n, plural(n, "item", "itens"), "sel-venda", "tag", "Pôr à venda")}`;
  }
  // Buscar › Selecionar: marcar vários itens e alterar de uma vez o cômodo, a categoria e a zona (com Desfazer), como no
  // ResolvIA. A seleção vale só para o que está na lista (mudou o filtro, sai o que sumiu); o Voltar do celular sai.
  let SEL = null, SEL_TELA = "", SEL_ROOM = ""; // SEL_ROOM: o cômodo da seleção (1.142.0)
  function selRender() {
    if (base.name === "room") { const z = $("#zones"); if (z) z.innerHTML = zonesHtml(base.id); return; } // 1.142.0
    if (base.name === "cons" || base.name === "bens" || base.name === "vendas") { renderView(false); return; } // 1.125.0: o Selecionar dos Consumíveis; 1.139.0: e dos Bens; 1.140.0: e de Vendas
    const el = $("#results");
    if (el && eBusca(base.name)) el.innerHTML = resultsHtml(base.q, base.name === "itens");
  }
  function selStart(first = null) {
    SEL = new Set(first ? [first] : []);
    SEL_TELA = base.name;
    SEL_ROOM = base.name === "room" ? base.id : "";
    try { history.pushState({ ...(history.state || {}), invSel: 1 }, ""); } catch { /* sem histórico */ }
    selRender();
  }
  // segurar o dedo num item do Buscar começa o Selecionar com ele marcado, como no ResolvIA (no celular, segurar é o
  // contextmenu; o menu do link não abre)
  document.addEventListener("contextmenu", (e) => {
    if (!eBusca(base.name) && base.name !== "cons" && base.name !== "bens" && base.name !== "vendas" && base.name !== "room") return;
    const row = e.target.closest && e.target.closest("#results .irow, #view .mscreen.cons .irow, #view .mscreen.bens .irow, #view .mscreen.vendas .irow, #zones .irow");
    if (!row) return;
    const id = row.dataset.id || decodeURIComponent((row.getAttribute("href") || "").split("/").pop());
    const it = D.itemById.get(id);
    if (!it || (isArea(it.room) && !isCons(it.room) && base.name !== "bens" && base.name !== "vendas")) return; // os bens, só na tela deles (1.140.0: e em Vendas, os à venda)
    e.preventDefault();
    try { navigator.vibrate && navigator.vibrate(12); } catch { /* sem vibração */ }
    if (!SEL) selStart(id); // já selecionando, o toque marca e desmarca
  });
  // 1.224.0 (IN-R45): os marcados que dá para juntar: de 2 a 6 do mesmo tipo (da casa, bens ou consumíveis)
  const JUNTA_MAX = 6;
  function juntaveis() {
    const its = SEL && SEL.size >= 2 && SEL.size <= JUNTA_MAX ? [...SEL].map((id) => D.itemById.get(id)).filter(Boolean) : [];
    const tipo = (i) => (isCons(i.room) ? "c" : isBens(i.room) ? "b" : "");
    return its.length >= 2 && its.every((i) => tipo(i) === tipo(its[0])) ? its : [];
  }
  // a barra do Selecionar, a mesma nas cinco telas: o botão da tela (Pôr à venda, Arquivar), o Juntar, só quando dá, e o Alterar
  function selBarra(n, nome, act = "", icone = "", txt = "") {
    const bts = [act ? `<button type="button" class="btn" data-act="${act}"${n ? "" : " disabled"}>${ic(icone)}${txt}</button>` : "",
      juntaveis().length ? `<button type="button" class="btn" data-act="sel-juntar">${ic("merge")}Juntar</button>` : ""].filter(Boolean);
    return `<div class="selbar${["", " dois", " tres"][bts.length]}">${bts.join("")}<button type="button" class="btn primary" data-act="sel-change"${n ? "" : " disabled"}>${ic("edit")}${n ? `Alterar ${nome}` : "Alterar"}</button></div>`;
  }
  function selEnd() {
    if (history.state && history.state.invSel) { history.back(); return; } // o popstate abaixo sai
    SEL = null; selRender();
  }
  window.addEventListener("popstate", () => { if (SEL && !(history.state && history.state.invSel) && !stack.length) { SEL = null; selRender(); } });
  // Alterar N itens: cada campo começa em Manter (nada muda até escolher outra coisa), como no ResolvIA; dá para mudar o
  // cômodo, a categoria e a zona juntos. Em outro cômodo, o item ganha um código novo e fica sem zona (ou na zona escolhida).
  const KEEP = "__manter__", OTHER = "__outra__";
  function selEdit() {
    const todos = [...SEL].map((id) => D.itemById.get(id)).filter(Boolean);
    if (SEL_TELA === "vendas") return todos.length ? selEditVenda(todos) : undefined; // 1.140.0
    if (todos.length && todos.every((i) => isCons(i.room))) return selEditCons(todos); // 1.89.0
    if (todos.length && todos.every((i) => isBens(i.room))) return selEditBens(todos); // 1.139.0
    const its = todos.filter((i) => i && !isArea(i.room));
    if (!its.length) return;
    const n = plural(its.length, "item", "itens"), zOn = zonesOn();
    const chip = (name, value, label, on = false, icone = "") => `<label class="chip"><input type="radio" name="${name}" value="${esc(value)}"${on ? " checked" : ""}>${icone ? icTxt(icone, label) : label}</label>`;
    const zoneChips = (rid) => {
      const zl = (rid ? zonesOf(rid) : [...new Set(its.flatMap((i) => zonesOf(i.room)))]).sort((a, b) => a.localeCompare(b, "pt-BR"));
      return chip("bk-zone", KEEP, "Manter", true, "check") + chip("bk-zone", "", "Sem zona", false, "close") + zl.map((z) => chip("bk-zone", z, esc(z), false, "pin")).join("") + chip("bk-zone", OTHER, "Outra", false, "edit");
    };
    const entry = openDialog({
      cls: "modal narrow", label: `Alterar ${n}`,
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("edit", `Alterar ${n}`)}</h2><button class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <form class="dlg-b" data-bk><div class="form">
          <div class="field" data-f="room"><span class="lbl" id="bk-l-room">Cômodo</span>
            <div class="chips colunas" role="radiogroup" aria-labelledby="bk-l-room">${chip("bk-room", KEEP, "Manter", true, "check")}${D.rooms.map((r) => chipRoom(chip, "bk-room", r)).join("")}</div>
            <p class="help" id="bk-help" hidden>Em outro cômodo, o item ganha um código novo${zOn ? " e fica sem zona, se não escolher uma" : ""}.</p></div>
          <div class="field" data-f="cat"><span class="lbl" id="bk-l-cat">Categoria</span>
            <div class="chips colunas" role="radiogroup" aria-labelledby="bk-l-cat">${chip("bk-cat", KEEP, "Manter", true, "check")}${catsCasa(...its.map((i) => i.cat)).map(([k, v]) => chip("bk-cat", k, pontoCat(k) + esc(v)).replace('<label class="chip">', `<label class="chip pk-acc" data-accent="${esc(corCat(k))}">`)).join("")}</div></div>
          ${zOn ? `<div class="field" data-f="zone"><span class="lbl" id="bk-l-zone">Zona</span>
            <div class="chips colunas" id="bk-zones" role="radiogroup" aria-labelledby="bk-l-zone">${zoneChips("")}</div>
            <input id="bk-zone-new" class="input" placeholder="Nome da zona" maxlength="120" autocomplete="off" aria-label="Nome da zona" hidden></div>` : ""}
          <div class="field" data-f="venda"><span class="lbl" id="bk-l-venda">À venda</span>
            <div class="chips colunas" role="radiogroup" aria-labelledby="bk-l-venda">${chip("bk-venda", KEEP, "Manter", true, "check")}${chip("bk-venda", "sim", "Sim", false, "tag")}${chip("bk-venda", "nao", "Não", false, "close")}</div></div>
        </div></form>
        <div class="dlg-f"><button class="btn primary" data-ok disabled>${ic("check")}Aplicar</button></div></div>`,
    });
    const dlg = entry.dlg;
    const val = (name) => { const r = $(`input[name="${name}"]:checked`, dlg); return r ? r.value : KEEP; };
    const zoneOf = () => { const z = zOn ? val("bk-zone") : KEEP; return z === OTHER ? $("#bk-zone-new", dlg).value.trim() : z; };
    const sync = () => {
      const room = val("bk-room"), z = zOn ? val("bk-zone") : KEEP;
      $("#bk-help", dlg).hidden = room === KEEP;
      if (zOn) $("#bk-zone-new", dlg).hidden = z !== OTHER;
      $("[data-ok]", dlg).disabled = (room === KEEP && val("bk-cat") === KEEP && z === KEEP && val("bk-venda") === KEEP) || (z === OTHER && !zoneOf());
    };
    dlg.addEventListener("change", (e) => {
      if (zOn && e.target.name === "bk-room") $("#bk-zones", dlg).innerHTML = zoneChips(e.target.value === KEEP ? "" : e.target.value); // as zonas do cômodo novo
      if (e.target.value === OTHER) setTimeout(() => $("#bk-zone-new", dlg).focus(), 0);
      sync();
    });
    dlg.addEventListener("input", sync);
    let busy = false;
    const go = async () => {
      if (busy || $("[data-ok]", dlg).disabled) return;
      busy = true;
      try {
        const room = val("bk-room"), cat = val("bk-cat"), zone = zoneOf(), venda = val("bk-venda");
        const todo = [];
        for (const i of its) {
          const c = {};
          if (room !== KEEP && room !== i.room) { c.room = room; c.zone = zone !== KEEP ? zone : ""; }
          else if (zone !== KEEP && zone !== (i.zone || "")) c.zone = zone;
          if (cat !== KEEP && cat !== i.cat) c.cat = cat;
          if (venda !== KEEP && (venda === "sim") !== !!i.sale) c.sale = venda === "sim"; // 1.115.0: pôr ou tirar da venda
          if (Object.keys(c).length) todo.push({ id: i.id, ...c });
        }
        if (!todo.length) { requestClose(entry, { force: true }); toast("Nada mudou."); return; }
        const before = todo.map((t) => { const i = D.itemById.get(t.id); return { id: i.id, room: i.room, seq: i.seq, zone: i.zone || "", cat: i.cat, ...("sale" in t ? { sale: i.sale || false } : {}) }; });
        const res = await API.post("api/items/bulk", { items: todo });
        if (SEL) SEL = new Set(); // 1.84.0: feita a alteração, os itens ficam desmarcados
        setRev(res.rev); res.items.forEach(upsertItem); derive(); requestClose(entry, { force: true }); refreshAll();
        toast(plural(res.items.length, "item alterado", "itens alterados"), { action: "Desfazer", onAction: async () => {
          try { const back = await API.post("api/items/bulk", { items: before }); setRev(back.rev); back.items.forEach(upsertItem); derive(); refreshAll(); }
          catch (er) { fail(er); }
        } });
      } catch (e) { fail(e); }
      finally { busy = false; }
    };
    $("[data-bk]", dlg).addEventListener("submit", (e) => { e.preventDefault(); go(); });
    guardaCampos(entry); // 1.121.0: «Salvar as mudanças?»
    dlg.addEventListener("click", (e) => { if (e.target.closest("[data-x]")) requestClose(entry); if (e.target.closest("[data-ok]")) go(); });
  }

  // 1.224.0 (IN-R45): Juntar N itens, os cadastrados mais de uma vez: a pessoa diz qual fica (o mais completo já vem marcado) e a
  // janela mostra o que vem dos outros. O servidor junta tudo (juntar.py) e guarda o que o Desfazer precisa; os outros vão para os Apagados.
  // 1.225.0: a Quantidade: Somar (duas cadeiras iguais) ou É o mesmo item (cadastrado duas vezes: a quantidade e o valor do que fica)
  async function openJuntar(its, bt) {
    const cons = isCons(its[0].room), dois = its.length === 2;
    const titulo = `Juntar ${plural(its.length, ...(cons ? ["consumível", "consumíveis"] : isBens(its[0].room) ? ["bem", "bens"] : ["item", "itens"]))}`;
    const era = bt.innerHTML;
    bt.disabled = true; bt.innerHTML = `<span class="spin"></span>Juntar`;
    let p;
    try { p = await API.get(`api/items/juntar?ids=${its.map((i) => encodeURIComponent(i.id)).join(",")}`); }
    catch (e) { fail(e); return; }
    finally { bt.disabled = false; bt.innerHTML = era; }
    if (!SEL || its.some((i) => !SEL.has(i.id))) return; // saiu do Selecionar enquanto a conta vinha
    let fica = p.fica, soma = true;
    const nf = (i) => (i.photos || []).length;
    const resumo = (i) => [tagOf(i), isArea(i.room) ? "" : (D.roomById.get(i.room) || {}).name, cons ? durText(i.dur) : "", nf(i) ? plural(nf(i), "foto", "fotos") : ""].filter(Boolean).join(" · ");
    const entry = openDialog({
      cls: "modal narrow curta", label: titulo,
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("merge", titulo)}</h2><button type="button" class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <div class="dlg-b"><div class="form">
          <div class="field" data-f="jt"><span class="lbl" id="jt-l">${oti("check")}Qual fica?</span>
            <div class="pick-grid jt" role="radiogroup" aria-labelledby="jt-l">${its.map((i) => `<button type="button" class="pk" role="radio" data-jt="${esc(i.id)}">
              ${nf(i) ? `<img class="thumb" src="${esc(src(i.photos[0]))}" alt="" decoding="async" width="48" height="48">` : `<span class="thumb">${ic("tag")}</span>`}
              <span class="jt-t"><b>${esc(i.name)}</b><span>${esc(resumo(i))}</span></span></button>`).join("")}</div></div>
          ${cons ? "" : `<div class="field" data-f="jq"><span class="lbl" id="jq-l">${oti("layers")}Quantidade</span>
            <div class="pick-grid jq" role="radiogroup" aria-labelledby="jq-l"><button type="button" class="pk" role="radio" data-jq="soma">${ic("plus", "sm")}Somar</button>
              <button type="button" class="pk" role="radio" data-jq="mesmo">${ic("tag", "sm")}É o mesmo item</button></div></div>`}
          <div class="jt-r" data-slot="jt" aria-live="polite"></div>
        </div></div>
        <div class="dlg-f"><button type="button" class="btn primary" data-ok>${ic("merge")}Juntar</button></div></div>`,
    });
    const dlg = entry.dlg, ok = $("[data-ok]", dlg);
    const pinta = () => {
      const marca = (b, on) => { b.classList.toggle("on", on); b.setAttribute("aria-checked", String(on)); };
      $$("[data-jt]", dlg).forEach((b) => marca(b, b.dataset.jt === fica));
      $$("[data-jq]", dlg).forEach((b) => marca(b, (b.dataset.jq === "soma") === soma));
      $('[data-f="jt"]', dlg).dataset.valFixo = its.find((i) => i.id === fica).name;
      const o = p.opcoes[fica], conta = soma ? o : o.mesmo, linha = (t, v) => (v ? `<li><span class="vp-n">${t}</span><span class="vp-v">${esc(v)}</span></li>` : "");
      const linhas = linha(dois ? "Vem do outro" : "Vem dos outros", o.vem) + linha("Quantidade", conta.qtd) + linha("Valor total", conta.valor ? money(conta.valor) : "");
      $('[data-slot="jt"]', dlg).innerHTML = `${linhas ? `<ul class="vp-lista">${linhas}</ul>` : ""}
        <p class="help">${o.fora ? `${esc(o.fora)} ` : ""}${dois ? "O outro vai" : "Os outros vão"} para Configurações › Dados › Apagados, por 30 dias.</p>`;
    };
    pinta();
    const go = async () => {
      if (ok.disabled) return;
      ok.disabled = true; ok.innerHTML = `<span class="spin"></span>Juntando`;
      try {
        const r = await API.post("api/items/juntar", { fica, ids: its.map((i) => i.id), mesmo: !soma });
        if (SEL) SEL = new Set(); // feita a mudança, os itens ficam desmarcados (como no Alterar)
        await loadData();
        finalizeThen(entry, () => {
          refreshAll();
          toast(`Juntados em ${r.item.name}`, { action: "Desfazer", onAction: async () => {
            try { await API.post("api/items/juntar/desfazer", { codigo: r.codigo }); await loadData(); refreshAll(); } catch (er) { fail(er); }
          } });
        });
      } catch (e) { fail(e); ok.disabled = false; ok.innerHTML = `${ic("merge")}Juntar`; }
    };
    dlg.addEventListener("click", (e) => {
      const b = e.target.closest("[data-jt]"), q = e.target.closest("[data-jq]");
      if (b) { fica = b.dataset.jt; pinta(); }
      else if (q) { soma = q.dataset.jq === "soma"; pinta(); }
      else if (e.target.closest("[data-x]")) requestClose(entry);
      else if (e.target.closest("[data-ok]")) go();
    });
  }

  // 1.139.0: Alterar N bens: o Tipo (Imóvel, Veículo, Outro: a categoria, como no cadastro do bem; um Outro continua com a
  // categoria dele) e, com a Garantia ligada, a Garantia até (Sem garantia, Em 1 ano, Em 2 anos, a partir de hoje, ou a Outra
  // data, que abre o mês, como no cadastro); cada campo começa em Manter, com o Desfazer
  function selEditBens(its) {
    const n = plural(its.length, "bem", "bens"), gar = garOn();
    const chip = (name, value, label, on = false, icone = "") => `<label class="chip"><input type="radio" name="${name}" value="${esc(value)}"${on ? " checked" : ""}>${icone ? icTxt(icone, label) : label}</label>`;
    const TIPOS = [["imoveis", "Imóvel", "home"], ["veiculos", "Veículo", "car"], ["outro", "Outro", "gem"]];
    const entry = openDialog({
      cls: "modal narrow", label: `Alterar ${n}`,
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("edit", `Alterar ${n}`)}</h2><button class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <form class="dlg-b" data-bk><div class="form">
          <div class="field" data-f="tipo"><span class="lbl" id="bk-l-tipo">Tipo</span>
            <div class="chips grid" role="radiogroup" aria-labelledby="bk-l-tipo">${chip("bk-tipo", KEEP, "Manter", true, "check")}${TIPOS.map(([k, t, i]) => chip("bk-tipo", k, `${ic(i, "sm")}<span>${t}</span>`)).join("")}</div></div>
          ${gar ? `<div class="field" data-f="gar"><span class="lbl" id="bk-l-gar">Garantia até</span>
            <div class="chips grid" role="radiogroup" aria-labelledby="bk-l-gar">${chip("bk-gar", KEEP, "Manter", true, "check")}${GARANTIAS.map(([v, t, i]) => chip("bk-gar", v, `${ic(i, "sm")}<span${v === "outra" ? " data-gar-l" : ""}>${t}</span>`)).join("")}</div>
            <div data-gar-cal hidden></div></div>` : ""}
        </div></form>
        <div class="dlg-f"><button class="btn primary" data-ok disabled>${ic("check")}Aplicar</button></div></div>`,
    });
    const dlg = entry.dlg;
    const val = (name) => { const r = $(`input[name="${name}"]:checked`, dlg); return r ? r.value : KEEP; };
    let outra = ""; // a Outra data escolhida no mês (AAAA-MM-DD)
    const garVal = () => { const g = val("bk-gar"); return g === KEEP ? KEEP : g === "outra" ? outra : g ? emMeses(+g) : ""; };
    const sync = () => { $("[data-ok]", dlg).disabled = (val("bk-tipo") === KEEP && val("bk-gar") === KEEP) || (val("bk-gar") === "outra" && !outra); };
    const cal = gar ? calendario($("[data-gar-cal]", dlg), { aoEscolher: (d) => { outra = d; $("[data-gar-l]", dlg).textContent = garBr(d); sync(); } }) : null;
    dlg.addEventListener("change", (e) => {
      if (e.target.name === "bk-gar" && cal) { if (e.target.value === "outra") cal.abrir(); else cal.fechar(); }
      sync();
    });
    let busy = false;
    const go = async () => {
      if (busy || $("[data-ok]", dlg).disabled) return;
      busy = true;
      try {
        const tipo = val("bk-tipo"), g = garVal(), todo = [];
        for (const i of its) {
          const c = {};
          if (tipo !== KEEP) { const novo = tipo === "outro" ? (bensGroup(i) ? "outros" : i.cat) : tipo; if (novo !== i.cat) c.cat = novo; }
          if (g !== KEEP && g !== (i.warranty || "")) c.warranty = g;
          if (Object.keys(c).length) todo.push({ id: i.id, ...c });
        }
        if (!todo.length) { requestClose(entry, { force: true }); toast("Nada mudou."); return; }
        const before = todo.map((t) => { const i = D.itemById.get(t.id); return { id: i.id, ...("cat" in t ? { cat: i.cat } : {}), ...("warranty" in t ? { warranty: i.warranty || "" } : {}) }; });
        const res = await API.post("api/items/bulk", { items: todo });
        if (SEL) SEL = new Set();
        setRev(res.rev); res.items.forEach(upsertItem); derive(); requestClose(entry, { force: true }); refreshAll();
        toast(plural(res.items.length, "bem alterado", "bens alterados"), { action: "Desfazer", onAction: async () => {
          try { const back = await API.post("api/items/bulk", { items: before }); setRev(back.rev); back.items.forEach(upsertItem); derive(); refreshAll(); }
          catch (er) { fail(er); }
        } });
      } catch (e) { fail(e); }
      finally { busy = false; }
    };
    $("[data-bk]", dlg).addEventListener("submit", (e) => { e.preventDefault(); go(); });
    guardaCampos(entry); // «Salvar as mudanças?»
    dlg.addEventListener("click", (e) => { if (e.target.closest("[data-x]")) requestClose(entry); if (e.target.closest("[data-ok]")) go(); });
  }

  // 1.89.0: Alterar N consumíveis: a categoria (as dos consumíveis) e, com Consumíveis por cômodo ligado, o cômodo onde são
  // usados; cada campo começa em Manter, com o Desfazer, como nos itens da casa
  // 1.140.0 (o dono: "na alteração em lote, poder estender ou diminuir a duração estimada"): a Duração estimada, dias a mais
  // ou a menos na de cada um (o durMais do POST api/items/bulk: o Dura até anda junto), pelos atalhos ou pelo número escrito
  const DIAS_LOTE = [-30, -15, -7, 7, 15, 30];
  const diasDe = (t) => {
    const m = /^\s*([+\-−–]?)\s*(\d{1,4})\s*$/.exec(String(t || ""));
    const n = m ? +m[2] * (m[1] && m[1] !== "+" ? -1 : 1) : 0;
    return n && n >= -3650 && n <= 3650 ? n : null;
  };
  const diasRotulo = (n) => `${Math.abs(n)} dias`; // 1.216.0: o sinal é o ícone (o dono, na Duração, 1.211.0: "se o icone já tem o - e + não precisa ter no texto")
  function selEditCons(its) {
    const n = plural(its.length, "consumível", "consumíveis"), porComodo = consComodoOn();
    const semDur = its.filter((i) => !durNum(i.dur)).length;
    const chip = (name, value, label, on = false, icone = "") => `<label class="chip"><input type="radio" name="${name}" value="${esc(value)}"${on ? " checked" : ""}>${icone ? icTxt(icone, label) : label}</label>`;
    const entry = openDialog({
      cls: "modal narrow", label: `Alterar ${n}`,
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("edit", `Alterar ${n}`)}</h2><button class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <form class="dlg-b" data-bk><div class="form">
          <div class="field" data-f="cat"><span class="lbl" id="bk-l-cat">Categoria</span>
            <div class="chips colunas" role="radiogroup" aria-labelledby="bk-l-cat">${chip("bk-cat", KEEP, "Manter", true, "check")}${CCATS.map(([k, v]) => chip("bk-cat", k, pontoCat(k) + esc(v)).replace('<label class="chip">', `<label class="chip pk-acc" data-accent="${esc(corCat(k))}">`)).join("")}</div></div>
          ${porComodo ? `<div class="field" data-f="usado"><span class="lbl" id="bk-l-usado">Cômodo onde é usado</span>
            <div class="chips colunas" role="radiogroup" aria-labelledby="bk-l-usado">${chip("bk-usado", KEEP, "Manter", true, "check")}${chip("bk-usado", "", "Nenhum", false, "close")}${D.rooms.map((r) => chipRoom(chip, "bk-usado", r)).join("")}</div></div>` : ""}
          ${semDur < its.length ? `<div class="field" data-f="dur"><span class="lbl" id="bk-l-dur">Duração estimada</span>
            <p class="help">Soma ou tira dias da duração de cada um. A data em que acaba muda junto.${semDur ? ` ${semDur === 1 ? "Um sem duração fica como está." : `${int(semDur)} sem duração ficam como estão.`}` : ""}</p>
            <div class="chips passos" role="radiogroup" aria-labelledby="bk-l-dur">${chip("bk-dur", KEEP, "Manter", true, "check")}${DIAS_LOTE.map((d) => chip("bk-dur", d, diasRotulo(d), false, d > 0 ? "plus" : "minus").replace("<input ", `<input aria-label="${diasRotulo(d)} a ${d > 0 ? "mais" : "menos"}" `)).join("")}</div>
            <div class="vp-outro"><input id="bk-dur-n" class="input" name="dur" inputmode="text" placeholder="Outro: -10 ou 10" autocomplete="off" aria-label="Outro número de dias"><span aria-hidden="true">dias</span></div></div>` : ""}
        </div></form>
        <div class="dlg-f"><button class="btn primary" data-ok disabled>${ic("check")}Aplicar</button></div></div>`,
    });
    const dlg = entry.dlg, outro = $("#bk-dur-n", dlg);
    const val = (name) => { const r = $(`input[name="${name}"]:checked`, dlg); return r ? r.value : KEEP; };
    // os dias: o atalho marcado ou o número escrito (escrever desmarca os atalhos; apagar volta ao Manter)
    const dias = () => (val("bk-dur") !== KEEP ? +val("bk-dur") : outro && outro.value.trim() ? diasDe(outro.value) : KEEP);
    const sync = () => {
      const d = dias();
      if (outro) { if (d === null) outro.setAttribute("aria-invalid", "true"); else outro.removeAttribute("aria-invalid"); }
      $("[data-ok]", dlg).disabled = d === null || (val("bk-cat") === KEEP && val("bk-usado") === KEEP && d === KEEP);
    };
    dlg.addEventListener("change", (e) => { if (e.target.name === "bk-dur" && outro) outro.value = ""; sync(); });
    if (outro) {
      outro.addEventListener("input", () => {
        $$('input[name="bk-dur"]', dlg).forEach((r) => (r.checked = false));
        if (!outro.value.trim()) $('input[name="bk-dur"]', dlg).checked = true; // vazio: Manter
        sync();
      });
    }
    let busy = false;
    const go = async () => {
      if (busy || $("[data-ok]", dlg).disabled) return;
      busy = true;
      try {
        const cat = val("bk-cat"), usado = val("bk-usado"), d = dias(), todo = [];
        for (const i of its) {
          const c = {};
          if (cat !== KEEP && cat !== i.cat) c.cat = cat;
          if (usado !== KEEP && usadoIds(i).join("|") !== usado) c.usedIn = usado ? [usado] : [];
          if (d !== KEEP && durNum(i.dur) && Math.min(3650, Math.max(1, durNum(i.dur) + d)) !== durNum(i.dur)) c.durMais = d;
          if (Object.keys(c).length) todo.push({ id: i.id, ...c });
        }
        if (!todo.length) { requestClose(entry, { force: true }); toast("Nada mudou."); return; }
        // o Desfazer volta a duração e o dia de onde ela conta ("" num de antes: conta do cadastro)
        const before = todo.map((t) => { const i = D.itemById.get(t.id); return { id: i.id, cat: i.cat, usedIn: usadoIds(i), ...("durMais" in t ? { dur: durNum(i.dur), durAt: i.durAt || "" } : {}) }; });
        const res = await API.post("api/items/bulk", { items: todo });
        if (SEL) SEL = new Set();
        setRev(res.rev); res.items.forEach(upsertItem); derive(); requestClose(entry, { force: true }); refreshAll();
        toast(plural(res.items.length, "consumível alterado", "consumíveis alterados"), { action: "Desfazer", onAction: async () => {
          try { const back = await API.post("api/items/bulk", { items: before }); setRev(back.rev); back.items.forEach(upsertItem); derive(); refreshAll(); }
          catch (er) { fail(er); }
        } });
      } catch (e) { fail(e); }
      finally { busy = false; }
    };
    $("[data-bk]", dlg).addEventListener("submit", (e) => { e.preventDefault(); go(); });
    guardaCampos(entry); // 1.121.0: «Salvar as mudanças?»
    dlg.addEventListener("click", (e) => { if (e.target.closest("[data-x]")) requestClose(entry); if (e.target.closest("[data-ok]")) go(); });
  }

  function updateSearch(patch) {
    base.q = { ...base.q, ...patch };
    if (!base.q.q && base.q.ord === "rel") delete base.q.ord;
    try { history.replaceState(history.state, "", hashOf(base)); } catch { /* sem histórico */ }
    rendered = hashOf(base);
    selRender();
    // digitar passa para Mais relevantes: o Ordenar por diz o mesmo (1.207.0: fora dos Filtros)
    const ord = base.q.ord || (base.q.q ? "rel" : "val");
    $$('#view [data-act="busca-ordem"]').forEach((x) => x.setAttribute("aria-pressed", String(x.dataset.v === ord)));
    const ordVal = $("#view .ordenar .agrupar-val");
    if (ordVal) ordVal.textContent = `· ${ordNome(ord)}`;
  }

  // -- relatório: o padrão dos relatórios dos apps (o do ResolvIA e do GerencIA): o cabeçalho (a faixa na cor do app, o
  // ícone, o app, o título, a contagem e quando), os números, os gráficos da tela Gráficos, um cômodo depois do outro e, no
  // fim, a marca da CorrerIA Code (como no Mais > Sobre). Baixar PDF: o servidor faz o mesmo relatório como arquivo (o
  // app do Home Assistant no Android não imprime a página). 1.223.0: os cartões na Ordem dos cartões, na tela e no PDF.
  const RAIO = "M13 2L3 14L12 14L11 22L21 10L12 10Z";
  const MARCA = `<footer class="marca"><span class="raio" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="${RAIO}"/></svg></span><span><b class="nome">Correr<i>IA</i> Code</b><small>desenvolvimento de softwares</small></span></footer>`;
  const repCab = (linha) => `<header class="rcab">${APP_ICON}<div><div class="rapp"><span class="wm">Inventar<b>IA</b></span> · inventário da casa</div>
        <h2 class="rtit">Relatório</h2><p class="rmeta">${linha}</p></div></header>`;
  function repCores(q) { // a cor do app e a do texto em destaque, para o PDF sair como a tela
    const cs = getComputedStyle(document.documentElement);
    const hex = (v) => (/^#[0-9a-f]{6}$/i.test((v || "").trim()) ? v.trim() : "");
    if (hex(cs.getPropertyValue("--a"))) q.set("cor", hex(cs.getPropertyValue("--a")));
    if (hex(cs.getPropertyValue("--a-text"))) q.set("tinta", hex(cs.getPropertyValue("--a-text")));
    return q;
  }
  function reportPdfHref(withPhotos, withItems = true, withCons = false) {
    const q = new URLSearchParams({ fotos: withPhotos ? "1" : "0" });
    if (!withItems) q.set("itens", "0"); // 1.139.0: o Mostrar itens desligado, o PDF sem as tabelas dos cômodos
    if (withCons) q.set("consumiveis", "1"); // 1.165.0: Mostrar consumíveis ligado, o PDF inclui os consumíveis
    return `api/relatorio.pdf?${repCores(q)}`;
  }

  /* 1.225.0, IN-R43 (num roubo ou incêndio, a seguradora pede a lista com a foto, o valor e a nota): nos Filtros, o Tipo: o Completo,
     de sempre, e o Para o seguro: só os itens da casa a partir de um valor, do mais caro para o mais barato, o total e, no fim, as
     notas anexadas em imagem (as que são PDF, só o nome). O PDF é do seguro.py, com estas mesmas contas. */
  const SEG_MAX = 1e7;
  const repSeguro = () => D.houseCount > 0 && LS.get("reportTipo", "") === "seguro";
  const segMin = () => { const n = Math.round(+LS.get("reportMin", 500)); return n >= 1 && n <= SEG_MAX ? n : 500; };
  const segValor = (it) => Math.round(vl(it) * 100) / 100;
  const segItens = () => D.items.filter((it) => !isArea(it.room) && segValor(it) >= segMin()).sort((x, y) => segValor(y) - segValor(x) || (tagOf(x) < tagOf(y) ? -1 : 1));
  // a loja e o dia da compra, do que a leitura de uma nota e o Ler com a IA de um anexo escrevem no item. O valor digitado leva a
  // hora em que foi digitado: só o do anexo fica à meia-noite, o dia da compra (a conta do seguro.compra)
  const NOTA_LINHA = /^(?:Nota fiscal|Cupom fiscal|NF-e)(?: · EAN \d+)?(?: · (.+?))??(?: · (\d{2}\/\d{2}\/\d{4}))?\s*$/m, LOJA_LINHA = /^Loja: (.+?)\s*$/m;
  function compraDe(it) {
    const em = String(it.valueAt || ""), n = NOTA_LINHA.exec(it.details || "") || [], l = LOJA_LINHA.exec(it.details || "") || [];
    return { loja: (n[1] !== "Estabelecimento" && n[1]) || l[1] || "", dia: n[2] || (em.slice(11, 19) === "00:00:00" ? garBr(em) : "") };
  }
  const segNotas = (it) => (anxOn() ? notasDe(it) : []);
  const segImagens = (its) => its.flatMap((it) => segNotas(it).filter((x) => x.tipo !== "application/pdf").map((x) => ({ it, a: x })));
  const repTipo = (seg) => `<div class="field"><span class="lbl" id="rep-tipo-l">${oti("layers")}Tipo</span>
      <div class="chips colunas" role="group" aria-labelledby="rep-tipo-l">${[["completo", "Completo", "relatorio"], ["seguro", "Para o seguro", "seguro"]].map(([k, v, i]) =>
    `<button type="button" class="chip" id="rep-tipo-${k}" data-act="rep-tipo" data-v="${k}" aria-pressed="${seg === (k === "seguro")}">${icTxt(i, v)}</button>`).join("")}</div></div>`;
  let segFazendo = "", segEspera; // o que o Baixar PDF diz enquanto as notas são preparadas; a tela que espera o toque acabar
  const segHref = () => `api/relatorio/seguro.pdf?${repCores(new URLSearchParams({ min: segMin() }))}`;
  function segPdf() {
    const p2 = (n) => String(n).padStart(2, "0"), d = new Date(), ico = ic("download");
    if (segFazendo) return `<button type="button" class="btn primary rep-pdf" disabled><span class="spin"></span>${segFazendo}</button>`;
    if (!segItens().length) return `<button type="button" class="btn primary rep-pdf" disabled>${ico}Baixar PDF</button>`;
    return `<a class="btn primary rep-pdf" data-act="rep-pdf" href="${esc(segHref())}" download="inventario-seguro-${d.getFullYear()}-${p2(d.getMonth() + 1)}-${p2(d.getDate())}.pdf">${ico}Baixar PDF</a>`;
  }
  function viewSeguro(when) {
    const min = segMin(), its = segItens(), total = its.reduce((s, it) => s + segValor(it), 0), shut = altoFechado("rep-filtros");
    const semFoto = its.filter(FALTA_NO.foto).length, semNota = its.filter(FALTA_NO.nota).length, pdfs = its.reduce((s, it) => s + segNotas(it).length, 0) - segImagens(its).length;
    const linha = (it) => {
      const f = (it.photos || [])[0], c = compraDe(it), q = qtyClean(it.qty), notas = segNotas(it).map((x) => x.nome), v = segValor(it);
      const pares = [["Marca", it.brand], ["Modelo", it.model], ["Comprado em", c.dia], ["Loja", c.loja], ["Quantidade", q === "1" ? "" : q], [notas.length > 1 ? "Notas" : "Nota", notas.join(", ")]].filter((x) => x[1]);
      return `<li class="rsg"><span class="rsg-ft">${f ? `<img src="${esc(src(f))}" alt="" width="104" height="104" loading="lazy" decoding="async">` : ic("image")}</span>
        <div class="rsg-h"><b>${esc(it.name)}</b><span class="rsg-v">${money(v)}${Math.abs(+it.value - v) >= 0.005 ? `<small>${money(+it.value)} em ${garBr(it.valueAt || it.createdAt)}</small>` : ""}</span><p>${esc(tagOf(it))} · ${esc((D.roomById.get(it.room) || {}).name || "")}</p></div>
        ${pares.length ? `<dl class="rsg-d">${pares.map(([k, x]) => `<div${/^Nota/.test(k) ? ' class="toda"' : ""}><dt>${k}</dt><dd>${esc(x)}</dd></div>`).join("")}</dl>` : ""}
        ${f && (it.photoSrc || {})[f] ? `<p class="rsg-il">Foto ilustrativa, de ${esc(siteOf(it.photoSrc[f]))}</p>` : ""}</li>`;
    };
    const falta = [semFoto && "foto", semNota && "nota"].filter(Boolean);
    const quantos = [semFoto && `${plural(semFoto, "item", "itens")} sem foto`, semNota && (semFoto ? `${int(semNota)} sem nota` : `${plural(semNota, "item", "itens")} sem nota`)].filter(Boolean).map((t) => t.replace(/ /g, "\u00a0")).join(", ");
    return `
    <div class="rep-tools no-print">
      <div class="alto-lista"><button type="button" class="filtros-h" id="rep-filtros-h" tabindex="-1" data-act="rep-filtros" aria-expanded="${!shut}">${ic("sliders", "sm")}<span>Filtros${shut ? `<span class="filtros-val"> · Para o seguro, a partir de ${money(min)}</span>` : ""}</span>${ic("chev", "sm seta")}</button>
      <div class="sfilters rep-esc"${shut ? " hidden" : ""}>${repTipo(true)}${cadaHtml("rep-min")}</div></div>
      ${falta.length ? `<div class="rsg-avisos"><a class="nfce-alert rsg-falta" href="#/itens?falta=${falta.join(",")}">${ic("alert", "sm")}<span>${quantos}</span><b>Completar</b>${ic("chev", "sm")}</a>
        ${semNota && !anxOn() ? `<p class="muted">Para guardar as notas, ligue Anexos em Mais › Configurações › Opções.</p>` : ""}</div>` : ""}
      ${pdfs ? `<p class="muted rsg-pdfs">${pdfs === 1 ? "1 nota em PDF não entra no relatório: baixe no item e mande junto." : `${int(pdfs)} notas em PDF não entram no relatório: baixe nos itens e mande junto.`}</p>` : ""}
      ${segPdf()}
    </div>
    <article class="report">
      ${repCab(`Para o seguro · a partir de ${money(min)}${deprecOn() ? " · valor de hoje" : ""} · ${when}`)}
      ${its.length ? `<div class="kpis rtotal" style="${kpiN(moneyR(total), int(its.length))}">${kpiCard("wallet", "Total", moneyR(total))}${kpiCard("package", "Itens", int(its.length))}</div>
      <ul class="rsg-l">${its.map(linha).join("")}</ul>
      <p class="rsg-tot"><span>Total</span><b>${money(total)}</b></p>
      ${segImagens(its).map(({ it, a: x }) => `<figure class="rsg-nota"><figcaption><b>${esc(it.name)}</b><span>${esc(tagOf(it))} · ${esc(x.nome)}</span></figcaption><img src="${esc((window.INV_ANEXO_URL && window.INV_ANEXO_URL(x.file)) || `${anxUrl(it.id, x)}/menor`)}" alt="Nota: ${esc(x.nome)}" loading="lazy" decoding="async"></figure>`).join("")}`
    : `<p class="muted rsg-vazio">Nenhum item a partir de ${money(min)}. ${D.houseTotal >= 1 ? "Escolha um valor menor em Filtros." : "Ponha o valor na ficha de cada item."}</p>`}
      ${MARCA}
    </article>`;
  }
  /* O servidor não mexe em imagem: antes de baixar, a tela faz a cópia menor de cada nota que ainda não tem uma (em pé, em JPG, do
     tamanho das fotos do app) e a guarda lá. Só na primeira vez de cada nota; a que não abre vai só com o nome. Uma nota comprida
     (o cupom, a captura rolada de um pedido) tem os mesmos pontos, mais alta: em 1600 de altura, a letra dela sumia. */
  async function segMenor(it, x) {
    const r = await fetch(anxUrl(it.id, x), { cache: "no-store", credentials: "same-origin" });
    if (!r.ok) throw Object.assign(new Error("Este anexo não existe mais."), { status: r.status });
    const [img, solta] = await abreFoto(await r.blob()), l = [img.width, img.height].sort((a, b) => b - a);
    try { await API.raw("POST", `${anxUrl(it.id, x)}/menor`, await toJpeg(img, Math.min(4000, Math.max(1600, Math.sqrt(1600 * 1200 * l[0] / l[1]))), 0.8)); } finally { solta(); }
  }
  async function segBaixar(nome) {
    if (segFazendo) return;
    const diz = (t) => { segFazendo = t; const b = base.name === "report" && repSeguro() && $("#view .rep-pdf"); if (b) b.outerHTML = segPdf(); };
    const todas = segImagens(segItens()), href = new URL(segHref(), location.href).href; // o PDF do toque, mesmo que o valor mude no meio
    let falhas = 0;
    if (todas.length) {
      diz("Preparando as notas");
      try {
        const prontas = new Set((await API.get("api/relatorio/notas")).prontas), faltam = todas.filter((n) => !prontas.has(n.a.file));
        for (const [k, n] of faltam.entries()) {
          diz(`Preparando as notas: ${int(k + 1)} de ${int(faltam.length)}`);
          try { await segMenor(n.it, n.a); } catch (e) {
            const st = e instanceof TypeError ? 0 : e.status;
            if (st === 0 || st === 401 || st === 403 || st >= 500) throw foraDoAr(st ? "app" : "rede", st); // a nota está boa: nada de um PDF sem ela
            falhas++;
          }
        }
      } catch (e) { fail(e); return; } finally { diz(""); if (document.activeElement === document.body) $("#view .rep-pdf")?.focus({ preventScroll: true }); }
    }
    if (!baixarNoTopo(href, nome)) baixarAqui(document, href, nome);
    toast(falhas ? `Baixando o PDF… ${plural(falhas, "nota não abriu e vai só com o nome", "notas não abriram e vão só com o nome")}.` : "Baixando o PDF…");
  }
  // 1.139.0 / 1.165.0: Mostrar itens, Mostrar consumíveis e Mostrar fotos no padrão .switch (como Configurações)
  const repItens = () => LS.get("reportItems", true);
  const repCons = () => LS.get("reportCons", false);
  function viewReport() {
    const now = new Date();
    const p2 = (n) => String(n).padStart(2, "0");
    const when = `${p2(now.getDate())}/${p2(now.getMonth() + 1)}/${now.getFullYear()} às ${p2(now.getHours())}:${p2(now.getMinutes())}`;
    if (repSeguro()) return viewSeguro(when);
    const withItems = repItens();
    const nc = consOn() && D.consItems.length > 0;
    const withCons = nc && repCons();
    const withPhotos = (withItems || withCons) && LS.get("reportPhotos", true);
    const nb = D.bensItems.length > 0; // os bens (fora de casa) vêm numa seção à parte, com o total deles
    const day = `${now.getFullYear()}-${p2(now.getMonth() + 1)}-${p2(now.getDate())}`;
    // os gráficos da tela Gráficos: os que levam a uma ação (1.181.0) e, no fim, «Onde está o valor» (1.182.0; aberto: o
    // relatório é para ler e imprimir, e o PDF sai igual)
    const graf = (id, icon, title, body) => `<section class="rep-g" id="rg-${id}"><h2>${secIc(icon)}${title}</h2>${body}</section>`;
    const charts = Object.fromEntries(graficosNovos().map((g) => [g.id, graf(g.id, g.icon, g.title, leadSinal(g) + g.body)]));
    const partes = D.pat.length ? ondeValor(chartData(), "rg", false) : "";
    // 1.171.1 (o dono: "não faz o mostrar fotos ficar oculto no inventaria, faz ele só ficar somente leitura"): sem os itens e
    // sem os consumíveis, o Mostrar fotos fica à vista, com a escolha guardada, só de leitura (`leitura`: o porquê no title)
    const swBtn = (cls, inp, icon, label, on, leitura = "") => `<label class="btn rep-sw ${cls}${leitura ? " so-leitura" : ""}"${leitura ? ` aria-disabled="true" title="${esc(leitura)}"` : ""}>${ic(icon, "sm")}<span class="rep-sw-l">${label}</span><span class="switch"><input type="checkbox" role="switch" switch data-input="${inp}"${on ? " checked" : ""}${leitura ? " disabled" : ""}><span class="track"></span></span></label>`;
    const nTools = 3 + (nc ? 1 : 0);
    // 1.216.0: a coluna da foto só quando algum item tem uma; as classes das colunas são do bloco do celular (style.css) e dão
    // a largura de cada uma, a mesma em todos os cômodos (o cols)
    const fotoDe = (it) => (withPhotos && it.photos && it.photos[0]) || "", thFoto = `<th class="t"><span class="sr">Foto</span></th>`;
    const tdFoto = (it) => `<td class="t">${fotoDe(it) ? `<img src="${esc(src(fotoDe(it)))}" alt="" width="44" height="44" loading="lazy" decoding="async">` : ""}</td>`;
    const tdNome = (it) => `<td class="c">${esc(tagOf(it))}</td><td class="n">${esc(it.name)}${it.details ? `<span class="d">${esc(snippet(it.details, 140))}</span>` : ""}${fotoDe(it) && (it.photoSrc || {})[fotoDe(it)] ? `<span class="d">Foto ilustrativa, de ${esc(siteOf(it.photoSrc[fotoDe(it)]))}</span>` : ""}</td>`;
    const cf = D.pat.some(fotoDe), cols = (zona) => `<colgroup>${cf ? '<col class="t">' : ""}<col class="c"><col>${zona ? '<col class="z">' : ""}<col class="q"><col class="v"></colgroup>`;
    const semFotos = withItems || withCons ? "" : nc ? "Ligue o Mostrar itens ou o Mostrar consumíveis para escolher." : "Ligue o Mostrar itens para escolher.";
    // 1.217.6 (o dono, com o print do Relatório: "cade opção de retrair? só dos filtros no caso dos relatórios"; "e o baixar pdf deve estar fora do retrair"; "igual o gerencia"):
    // o que se mostra fica no Filtros, que fecha pelo título, e só o Baixar PDF fora
    const repShut = altoFechado("rep-filtros"), repMostra = [withItems && "itens", withCons && "consumíveis", withPhotos && "fotos"].filter(Boolean).join(", ");
    const repVal = `${D.houseCount ? "Completo, " : ""}${repMostra ? `${D.houseCount ? "com" : "Com"} ${repMostra}` : `${D.houseCount ? "só" : "Só"} os números e os gráficos`}`;
    // cada cartão da Ordem dos cartões; um sem nada para mostrar não entra
    const lista = (r) => {
      const its = D.byRoom.get(r.id) || [];
      if (!withItems || !its.length) return "";
      const bens = r === D.bens, zc = zonesOn() && !bens;
      return `<section class="rep-room${bens ? " rep-bens" : ""}"><h2><span class="mt">${esc(r.code)}</span>${esc(r.name)}</h2>
          <p class="rs">${bens ? `${plural(its.length, "bem", "bens")} fora de casa` : plural(its.length, "item", "itens")}, ${money(D.roomTotals.get(r.id) || 0)}</p>
          <table class="rtable rcols">${cols(zc)}<thead><tr>${cf ? thFoto : ""}<th>Código</th><th>Item</th>${zc ? "<th>Zona</th>" : ""}<th class="r">Qtd.</th><th class="r">Valor</th></tr></thead><tbody>
          ${its.map((it) => `<tr>${cf ? tdFoto(it) : ""}${tdNome(it)}${zc ? `<td class="z">${esc(it.zone || "")}</td>` : ""}
            <td class="r q${qtyClean(it.qty) === "1" ? " um" : ""}">${esc(qtyClean(it.qty))}</td><td class="r v">${money(vl(it))}</td></tr>`).join("")}
          </tbody><tfoot><tr>${cf ? '<td class="t"></td>' : ""}<td colspan="${zc ? 4 : 3}">${bens ? "Total dos bens" : "Subtotal"}</td><td class="r">${money(D.roomTotals.get(r.id) || 0)}</td></tr></tfoot></table></section>`;
    };
    // «até 05/01», «acabou em 20/12»; 1.226.0: pela validade, «vence em 05/01», «venceu em 20/12» (sempre o dia: o papel não anda)
    const fimRel = (it) => (pelaValidade(it) ? `${faltam(valData(it)) < 0 ? "venceu em" : "vence em"} ${semAno(garBr(it.validade))}` : `${durFim(it) ? "acabou em" : "até"} ${ateCurto(it)}`);
    const listaCons = () => {
      const cr = D.cons || { code: "CON", name: "Consumíveis" };
      const its = D.consItems, cf = its.some(fotoDe);
      return `<section class="rep-room rep-cons-sec"><h2><span class="mt">${esc(cr.code)}</span>${esc(cr.name)}</h2>
          <p class="rs">${plural(its.length, "consumível", "consumíveis")}</p>
          <table class="rtable"><thead><tr>${cf ? thFoto : ""}<th>Código</th><th>Consumível</th><th>Categoria</th><th class="r">Duração</th></tr></thead><tbody>
          ${its.map((it) => `<tr>${cf ? tdFoto(it) : ""}${tdNome(it)}
            <td class="z">${esc(CCAT[it.cat] || "Outros")}</td><td class="r v">${durNum(it.dur) ? esc(durText(it.dur)) : "–"}${fimData(it) ? `<span class="d">${esc(fimRel(it))}</span>` : ""}</td></tr>`).join("")}
          </tbody><tfoot><tr>${cf ? '<td class="t"></td>' : ""}<td colspan="3">Total dos consumíveis</td><td class="r">${plural(its.length, "consumível", "consumíveis")}</td></tr></tfoot></table></section>`;
    };
    const C = {
      kpis: `<div class="kpis rtotal" style="${kpiN(moneyR(D.houseTotal), nb ? moneyR(D.bensTotal) : "")}">
        ${kpiCard("wallet", nb ? "Na casa" : "Patrimônio", moneyR(D.houseTotal))}
        ${kpiCard("package", "Itens", int(D.houseCount))}
        ${kpiCard("rooms", "Cômodos", int(D.rooms.length))}
        ${nb ? kpiCard("home", "Bens", moneyR(D.bensTotal)) : ""}
        ${nc ? kpiCard("drop", "Consumíveis", int(D.consItems.length)) : ""}
      </div>`,
      ...charts,
      valor: partes ? `<section class="rep-g rep-valor" id="rg-valor"><h2>${secIc("wallet")}Onde está o valor</h2><div class="valor-partes">${partes}</div></section>` : "",
      comodos: D.rooms.map(lista).join(""), bens: nb ? lista(D.bens) : "", cons: withCons ? listaCons() : "",
    };
    const st = S.settings || {};
    REL_VISTOS = ordemGraficos(st.relatorio_ordem, REL_IDS).filter((id) => C[id]).map((id) => REL_CARTOES.find((x) => x[0] === id));
    // 1.191.0 (o dono: "no inventaria os cards tão sem bordas, igual os outros exemplos que te mandei"): os gráficos em cartões
    // com borda, como no ResolvIA, os de uma linha com a altura do maior; sem o mosaico, que deixava cada um com a sua altura.
    // Os seguidos na ordem ficam no mesmo quadro
    let corpo = "", quadro = "";
    const fecha = () => { if (quadro) corpo += `<div class="rep-graf">${quadro}</div>`; quadro = ""; };
    for (const id of graficosAMostrar(st, REL_IDS, "relatorio").filter((x) => C[x])) {
      if (charts[id]) quadro += C[id];
      else { fecha(); corpo += C[id]; }
    }
    fecha();
    return `
    <div class="rep-tools no-print">
      <div class="alto-lista"><button type="button" class="filtros-h" id="rep-filtros-h" tabindex="-1" data-act="rep-filtros" aria-expanded="${!repShut}">${ic("sliders", "sm")}<span>Filtros${repShut ? `<span class="filtros-val"> · ${repVal}</span>` : ""}</span>${ic("chev", "sm seta")}</button>
      <div class="sfilters rep-esc"${repShut ? " hidden" : ""}>${D.houseCount ? repTipo(false) : ""}
      <div class="rep-fil" style="--n:${nTools - 1}">
      ${swBtn("rep-itens", "rep-items", "list", "Mostrar itens", withItems)}
      ${nc ? swBtn("rep-cons", "rep-cons", "drop", "Mostrar consumíveis", withCons) : ""}
      ${swBtn("rep-fotos", "rep-photos", "image", "Mostrar fotos", withItems || withCons ? withPhotos : LS.get("reportPhotos", true), semFotos)}
      </div></div></div>
      ${/* 1.224.0: com todos os cartões escondidos não há o que baixar */ corpo || !(D.pat.length || nc) ? `<a class="btn primary rep-pdf" data-act="rep-pdf" href="${esc(reportPdfHref(withPhotos, withItems, withCons))}" download="inventario-${day}.pdf">${ic("download")}Baixar PDF</a>` : `<button type="button" class="btn primary rep-pdf" disabled>${ic("download")}Baixar PDF</button>`}
    </div>
    <article class="report">
      ${repCab(`${plural(D.houseCount, "item", "itens")} em ${plural(D.rooms.length, "cômodo", "cômodos")}${nc ? ` · ${plural(D.consItems.length, "consumível", "consumíveis")}` : ""}${deprecOn() ? " · valor de hoje" : ""} · ${when}`)}
      ${corpo || (D.pat.length || nc ? `<p class="muted ordem-vazio">Todos os cartões estão escondidos. Mostre algum em Ordem dos cartões.</p>` : "")}
      ${D.pat.length || nc ? "" : `<p class="muted">Nenhum item cadastrado.</p>`}
      ${MARCA}
    </article>
    <button type="button" class="ordem-fim no-print" data-act="rel-ordem">${ic("sliders-horizontal")}Ordem dos cartões</button>`;
  }

  // -- cômodos (aba própria): lista para abrir cada cômodo. 1.139.0 (o dono, com o print de Mais › Cômodos: "campo de busca aqui";
  // "elimina o organizar e deixa o campo padrão de arrasta e solta da organização e o botão de Editar o cômodo"): o Procurar
  // no alto (o campoBusca, pelo nome e pelo código) e, em cada linha, o link do cômodo, o lápis (Editar cômodo) e a alça
  // (arrastar e soltar grava a ordem); procurando, a alça some (o .buscando do aplicarBuscas)
  function roomThumb(r) {
    const ps = r.photos || [];
    const p = ps.length ? ps[Math.min(Math.max(r.cover || 0, 0), ps.length - 1)] : null;
    return p ? `<img class="thumb" src="${esc(src(p.file))}" alt="" loading="lazy" decoding="async" width="56" height="56">` : `<span class="thumb">${ic("rooms")}</span>`;
  }
  function viewRooms() {
    if (!D.rooms.length) {
      return `<div class="empty">${emptyMark()}<h2>Nenhum cômodo ainda</h2><p>Sala, cozinha, quarto: onde ficam os itens.</p>
        <div class="acts"><button type="button" class="btn nova" data-act="room-new">${ic("plus")}Novo cômodo</button></div></div>`;
    }
    const last = D.rooms.length - 1;
    const rows = D.rooms.map((r, i) => {
      const n = (D.byRoom.get(r.id) || []).length;
      const id = esc(r.id), name = esc(r.name);
      const body = `<span class="ib"><span class="nm">${pontoRoom(r.id)}${name}</span><span class="meta"><span class="mt soft">${esc(r.code)}</span><span class="rc">${plural(n, "item", "itens")}</span></span></span>`;
      // 1.132.0: a alça (arrastar e soltar, `alca`/`arrastar`); o toque no resto da linha abre o cômodo
      return `<li data-ordem="${i}" data-id="${id}" data-busca="${esc(`${r.name} ${r.code}`)}"><div class="irow croom" data-room-row="${id}">
        <a class="croom-a" href="#/c/${encodeURIComponent(r.id)}">${roomThumb(r)}${body}<span class="iv"><span class="val">${moneyR(D.roomTotals.get(r.id) || 0)}</span></span></a>
        <span class="ra"><button type="button" class="btn sm icon" data-act="room-edit" data-room="${id}" aria-label="Editar cômodo" title="Editar cômodo">${ic("edit", "sm")}</button>${last > 0 ? alca("comodo", r.name) : ""}</span></div></li>`;
    }).join("");
    return `
    <div class="rooms-busca">${campoBusca("comodos", "Procurar cômodo")}</div>
    <section class="zone"><ul class="ilist rooms" data-resultados>${rows}</ul></section>`;
  }

  // -- dados e ajustes
  const SW_TAG = "M8 0h20a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H8L0 13V7z";
  const SWATCH = `<svg viewBox="-5 -5 40 30" aria-hidden="true"><path class="sw-ring" d="${SW_TAG}"/><path class="sw-gap" d="${SW_TAG}"/><path class="sw-fill" d="${SW_TAG}M9.7 10a2.7 2.7 0 1 0-5.4 0a2.7 2.7 0 1 0 5.4 0z"/><path class="sw-check" d="m14.6 10.3 3.2 3.2 6.5-6.9"/></svg>`;
  // -- Mais: um menu com o que não cabe na barra (Novidades, Relatório), Configurações e, por último, Sobre
  // 1.132.0 (o dono: "se as opções aparecem na barra lateral na tela, não faz sentido aparecer no mais, ajustar isto em todos
  // os apps"): as linhas que a barra lateral do computador já tem (os tipos e o Relatório) levam o `.na-lateral`, que o CSS
  // esconde a partir de 1000 px; no celular, o Mais tem tudo
  // 1.171.0 (o dono, com o print da barra lateral: "gráficos deve estar acima de relatório no inventaria"): os Gráficos
  // também na barra, logo acima do Relatório, e fora do Mais no computador
  const NA_LATERAL = ["#/itens", "#/bens", "#/consumiveis", "#/graficos", "#/relatorio"]; // 1.155.0: os Cômodos ficam no Mais
  function viewMenu() {
    const rows = [
      itensOn() && mainTab() !== "itens" && ["#/itens", "package", "Itens", "Os itens da casa, com a busca e os filtros."], // 1.155.0
      itensOn() && ["#/comodos", "rooms", "Cômodos", "Os cômodos e o que há em cada um."], // 1.126.0; 1.155.0: sempre no Mais
      bensOn() && mainTab() !== "bens" && ["#/bens", "home", "Bens", "Casa, terreno, carro: o que fica fora de casa."],
      consOn() && mainTab() !== "cons" && ["#/consumiveis", "drop", "Consumíveis", "Pasta térmica, creme, pilhas: o que se gasta."],
      consOn() && ["#/amados", "heart", "Gostos", "O que vocês amam e o que odeiam: consumíveis, marcas e produtos."], // 1.178.0; 1.191.0 (o dono: "o nome da aba renomeia para Gostos")
      ["#/vendas", "tag", "Vendas", "O que está à venda e o que já foi vendido."], // 1.149.1: a linha diz o que é a tela, não quantos
      ["#/graficos", "bars", "Gráficos", "O que pede atenção e onde está o valor."], // 1.182.0
      pesqOn() && (aiOn() ? ["#/pesquisas", "spark", pesqNome(), pesqDesc()] : ["#/pesquisas", "wallet", pesqNome(), "De itens usados, pelos anúncios da internet."]),
      ["#/categorias", "grid", "Categorias", "Para agrupar os itens, cada uma com a sua cor."],
      ["#/relatorio", "relatorio", "Relatório", repSeguro() ? `Para o seguro, com as fotos${anxOn() ? " e as notas" : ""}. Baixa em PDF.` : repItens() ? `Por cômodo, com ${LS.get("reportPhotos", true) ? "fotos e " : ""}gráficos. Baixa em PDF.` : "Os números e os gráficos. Baixa em PDF."], // sem Mostrar fotos, não promete fotos; sem Mostrar itens, nem os cômodos
      ["#/config", "gear", "Configurações", "Integrações, dados e backup, aparência e opções."],
      ["#/sobre", "info", "Sobre", "CorrerIA Code, os apps e o GitHub."],
    ].filter(Boolean);
    return `<nav aria-label="Mais"><ul class="menu-list">${rows.map(([h, i, t, d]) => `<li${NA_LATERAL.includes(h) ? ' class="na-lateral"' : ""}><a class="menu-row" href="${h}">${secIc(i)}
        <span class="mb"><b>${t}</b><span>${d}</span></span>${ic("chev", "sm")}</a></li>`).join("")}</ul></nav>
    <p class="foot"><b>Inventar<span class="ia">IA</span></b><br>${PREVIEW ? "Prévia" : `v${esc(S.version)}`} · Inventário da casa: cômodos, itens e valores.</p>`; // 1.122.4 (o dono: "Coloca a versão e objetivo e não coisas técnicas")
  }
  // -- Sobre: quem faz o app (CorrerIA Code), os apps da família, cada um com uma linha e o link para o GitHub, e Meu GitHub.
  // A mesma página em todos os apps da família (o about.js do CronologIA): aqui o InventarIA fica marcado, com a versão.
  const GITHUB = "https://github.com/diegozapella63";
  const PRODUCTS = [ // [nome, repositório, ícone, a linha sobre ele], nesta ordem
    ["CronologIA", "cronologia-ha", "calendar", "Agenda da família, remédios, rotinas e placar."],
    ["ResolvIA", "resolvia-ha", "checks", "Listas de tarefas com prazos, pontos e repetição."],
    ["GerencIA", "gerencia-ha", "wallet", "Finanças da casa: caixa, cartões e investimentos."],
    ["InventarIA", "inventario-ha", "package", "Inventário da casa: cômodos, itens e valores."],
    ["EconomIA", "economia-ha", "receipt", "Lista de compras com o melhor preço perto de casa."],
    ["MemorIA", "memoria-ha", "book", "Cadernos de anotação que abrem na hora certa."],
    ["OdisseIA", "odisseia", "clapperboard", "Filmes, séries, jogos e livros da casa."],
    ["CorrerIA", "correria-ha", "chat", "Pergunte e peça a qualquer app, na Conversa ou no WhatsApp."],
  ];
  const wordmark = (n) => `<span class="ab-wm">${esc(n.slice(0, -2))}<span>${esc(n.slice(-2))}</span></span>`; // o "IA" na cor do app, sem quebrar o nome
  const outLink = (href, body, cls) => `<a class="${cls}" href="${href}" target="_blank" rel="noopener">${body}</a>`;
  /* 1.223.0, Novidades da versão (o novidadesCard do CronologIA): o que o CHANGELOG.md diz da versão que está rodando e, numa linha
     que dobra, das de antes. O servidor manda uma vez, ao abrir o Sobre; sem versões, sem cartão. */
  let novVersoes = null, novPedido = false, novAntes = false;
  // «**Nome**: o que mudou», com o nome em negrito; um ** sem par sai como veio
  const rico = (t) => { const p = esc(t).split("**"); return p.length % 2 ? p.map((x, i) => (i % 2 ? `<b>${x}</b>` : x)).join("") : esc(t); };
  function novidadesCard(versoes) {
    const [esta, ...antes] = versoes || [];
    const versao = (v) => `<h3 class="nov-v">Versão ${esc(v.versao)}</h3><ul class="nov-l">${v.itens.map((t) => `<li>${rico(t)}</li>`).join("")}</ul>`;
    return !esta ? "" : `<section class="panel about-nov">
      <h2>${secIc("megaphone")}Novidades da versão</h2>
      ${versao(esta)}${antes.length ? `
      <div class="nov-antes agrupar${novAntes ? "" : " fechado"}"><button type="button" class="agrupar-l" tabindex="-1" data-act="nov-antes" aria-expanded="${novAntes}">${ic("archive-restore", "sm")}<span>Versões anteriores</span>${ic("chev", "sm seta")}</button>
        <div class="nov-velhas">${antes.map(versao).join("")}</div></div>` : ""}
    </section>`;
  }
  function loadNovidadesVersao() {
    if (novVersoes || novPedido) return;
    novPedido = true;
    API.get("api/novidades").then((r) => { novVersoes = r.versoes || []; if (base.name === "about") renderView(false); })
      .catch(() => { /* fora do ar: sem o cartão, e pede de novo ao abrir */ }).finally(() => { novPedido = false; });
  }
  function viewAbout() {
    return `<div class="mscreen about">
    <div class="dobrar-linha"><button type="button" class="dobrar-tudo" data-cabecas="section.panel > h2" data-escopo=".mscreen.about" data-min="1" hidden></button></div>
    <div class="about-hero">
      <span class="ab-mark" aria-hidden="true">${ic("flash")}</span>
      <h2 class="ab-name">Correr<span>IA</span> Code</h2>
      <p class="ab-what">desenvolvimento de softwares</p>
      <p class="ab-tag">Feito na correria, rodado pela IA.</p>
    </div>
    ${novidadesCard(novVersoes)}
    <section class="panel about-why">
      <h2>${secIc("hourglass")}Por que CorrerIA?</h2>
      <p>Porque eu sou um programador sem tempo: vivo na correria. Então eu uso a IA para rodar tudo isso aqui. Ela escreve, testa e publica; eu dou as ideias e reclamo dos botões tortos.</p>
    </section>
    <section class="panel">
      <h2>${secIc("layers")}Os apps</h2>
      <ul class="about-apps" aria-label="Os apps">${PRODUCTS.map(([n, repo, i, line]) => {
        const here = n === "InventarIA";
        return `<li>${outLink(`${GITHUB}/${repo}`, `${secIc(i)}
          <span class="mb"><b>${wordmark(n)}${here ? `<em class="ab-here">Este app · v${esc(S.version)}</em>` : ""}</b><span>${line}</span></span>${ic("external", "sm")}`,
          `ab-row${here ? " here" : ""}`)}</li>`;
      }).join("")}</ul>
    </section>
    ${outLink(GITHUB, `${ic("external")}Meu GitHub`, "btn primary ab-github")}
    </div>`;
  }
  // -- Gráficos: os que levam a uma ação (o graficosNovos) e onde está o valor da casa. Barras de uma cor só (a do app), da
  // maior para a menor, com o valor escrito (o gráfico não depende do toque), e o patrimônio mês a mês.
  const MES_C = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];
  const moneyK = (v) => { // eixo e colunas: R$ 900, R$ 12 mil, R$ 1,2 mi
    v = Math.round(+v || 0);
    if (v >= 1e6) return `${RS}${nf1.format(v / 1e6)} mi`;
    if (v >= 1e4) return `${RS}${int(Math.round(v / 1000))} mil`;
    if (v >= 1000) return `${RS}${nf1.format(v / 1000)} mil`;
    return RS + int(v);
  };
  const pctTxt = (v, t) => { const p = pct(v, t); return `${p >= 10 || p === 0 ? int(Math.round(p)) : nf1.format(p)}%`; };
  // os gráficos da casa (cômodos, categorias, mais valiosos) são só dos itens da casa; os bens (fora de casa) têm o deles.
  // O patrimônio (o número do alto e o mês a mês) soma tudo.
  function chartData() {
    const total = D.houseTotal;
    const house = D.pat.filter((i) => !isBens(i.room)); // o patrimônio: sem os consumíveis
    const rooms = D.rooms.map((r) => ({ r, v: D.roomTotals.get(r.id) || 0, n: (D.byRoom.get(r.id) || []).length })).filter((x) => x.n).sort((a, b) => b.v - a.v || b.n - a.n);
    const ct = new Map();
    for (const i of house) { const k = CAT[i.cat] ? i.cat : "outros", t = ct.get(k) || { value: 0, count: 0 }; t.value += vl(i); t.count++; ct.set(k, t); }
    const cats = [...ct].map(([k, t]) => ({ k, name: CAT[k] || "Outros", v: t.value, n: t.count })).sort((a, b) => b.v - a.v || b.n - a.n);
    const items = house.toSorted((a, b) => vl(b) - vl(a));
    const valued = items.filter((i) => vl(i) > 0);
    const top10 = items.slice(0, 10).reduce((s, i) => s + vl(i), 0);
    let acc = 0, half = 0; // quantos cômodos somam metade
    for (const x of rooms) { if (acc * 2 >= total) break; acc += x.v; half++; }
    // patrimônio mês a mês, pela data de cadastro, do primeiro mês até hoje
    const ym = (d) => String(d || "").slice(0, 7);
    const months = [...new Set(D.pat.map((i) => ym(i.createdAt)).filter(Boolean))].sort();
    let series = [];
    if (months.length >= 2) {
      const now = new Date(), last = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}`;
      const add = new Map();
      for (const i of D.pat) { const m = ym(i.createdAt) || months[0]; add.set(m, (add.get(m) || 0) + vl(i)); }
      let [y, mo] = months[0].split("-").map(Number), sum = 0;
      for (let k = 0; k < 120; k++) { // até 10 anos
        const key = `${y}-${String(mo).padStart(2, "0")}`;
        sum += add.get(key) || 0;
        series.push({ key, label: `${MES_C[mo - 1]}/${String(y).slice(2)}`, v: sum, add: add.get(key) || 0 });
        if (key >= last && key >= months[months.length - 1]) break;
        mo++; if (mo > 12) { mo = 1; y++; }
      }
    }
    const bens = D.bensItems.toSorted((a, b) => vl(b) - vl(a));
    const groups = BENS_GROUPS.map(([k, name]) => ({ k, name, v: bens.filter((i) => bensGroup(i) === k).reduce((s, i) => s + vl(i), 0) })).filter((g) => g.v > 0).sort((a, b) => b.v - a.v);
    return { total, rooms, cats, items, valued, top10, half, series, bens, groups, photos: house.filter((i) => (i.photos || []).length).length };
  }
  // 1.217.6 (o dono: "gráfico é gráfico"): nenhuma linha abre outra tela. x.vt: o texto no lugar do valor (a data de uma garantia);
  // max: a escala; itens (1.216.0): uma linha por item, com o nome comprido (na barra estreita, o nome em cima e o valor embaixo)
  function hbars(rows, conta = false, max = Math.max(...rows.map((x) => x.v), 1), itens = false) { // barras de uma cor, da maior para a menor (conta: quantos, não reais)
    const fmt = conta ? int : moneyR;
    // x.cor: a cor da categoria (o pontinho e a barra nela; o PADROES.md: "Categorias com cor")
    return `<ul class="hbars${itens ? " itens" : ""}">${rows.map((x) => `<li><div class="hbar"${x.cor ? ` data-accent="${esc(x.cor)}"` : ""}>
        <span class="hb-t"><span class="hb-n">${x.cor ? `<span class="cat-dot" aria-hidden="true"></span>` : ""}${x.tag || ""}<b>${esc(x.name)}</b></span><span class="hb-s">${esc(x.sub)}</span></span>
        <span class="hb-v"><b>${x.vt != null ? esc(x.vt) : fmt(x.v)}</b><span>${esc(x.share)}</span></span>
        <span class="hb-bar" aria-hidden="true"><i style="width:${Math.max(0.6, (x.v / max) * 100).toFixed(2)}%"></i></span></div></li>`).join("")}</ul>`;
  }
  // 1.181.0 (o dono: «gráficos que realmente importam, que tragam coisas boas ou ruins»; «Gostei de todas as sugestões, faça
  // todas»): os gráficos que levam a uma ação, cada um com a frase que diz se a notícia é boa ou ruim (na cor do sinal). As
  // mesmas contas do graficos.py (o PDF e a ferramenta indicadores do CorrerIA; o e2e_graficos_acao confere as frases). O
  // Categorias dos consumíveis saiu: só contava.
  const GAR_JANELA = 90;
  const cmpTxt = (a, b) => (a < b ? -1 : a > b ? 1 : 0); // a ordem do Python (pelos códigos), não a do idioma
  const diaIso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  const dm = (d) => `${String(d.getDate()).padStart(2, "0")}/${String(d.getMonth() + 1).padStart(2, "0")}`;
  // O que acaba e quando: os consumíveis pelo Dura até ou pela validade, o que vem antes, nos grupos do Vencimento
  function acabaData() {
    if (!consOn()) return null;
    const its = D.consItems || [];
    const com = its.filter((it) => fimData(it)).map((it) => [it, diaIso(fimData(it))]).sort((a, b) => cmpTxt(a[1], b[1]) || cmpTxt(a[0].name || "", b[0].name || ""));
    if (!com.length) return null;
    const hoje = new Date(), h = diaIso(hoje);
    const grupos = VENCE.filter(([k]) => k !== "sem").map(([k, nome]) => { const itens = com.filter(([it]) => venceGrupo(it, hoje) === k).map(([it]) => it); return { k, nome, itens, n: itens.length }; });
    const acabou = grupos[0].n, semana = grupos[1].n, prox = com.find(([, f]) => f >= h);
    const [passou, chega] = grupos.map((g) => g.itens.some(pelaValidade)); // 1.226.0: algum pela validade
    const [frase, sinal] = acabou ? [`${plural(acabou, `consumível já acabou${passou ? " ou venceu" : ""}`, `consumíveis já acabaram${passou ? " ou venceram" : ""}`)}: hora de comprar de novo.`, "ruim"]
      : semana ? [`${plural(semana, `consumível acaba${chega ? " ou vence" : ""}`, `consumíveis acabam${chega ? " ou vencem" : ""}`)} esta semana.`, "ruim"]
        : prox ? [`Nada acaba esta semana: o próximo, ${prox[0].name || ""}, ${pelaValidade(prox[0]) ? "vence em" : "dura até"} ${dm(fimData(prox[0]))}.`, "bom"] : ["Nada acaba esta semana.", "bom"];
    return { grupos, total: com.length, sem: its.length - com.length, frase, sinal };
  }
  // Garantias vencendo: as que acabam nos próximos 90 dias, a mais perto primeiro, com o anexo do item (o Baixar)
  function garantiasData() {
    if (!garOn()) return null;
    const com = D.pat.map((it) => [it, garDias(it)]).filter(([, n]) => n != null);
    if (!com.length) return null;
    const linhas = com.filter(([, n]) => n >= 0 && n <= GAR_JANELA).sort((a, b) => a[1] - b[1] || cmpTxt(a[0].name || "", b[0].name || ""))
      .map(([it, n]) => ({ it, n, anexo: (anxOn() && (it.anexos || [])[0]) || null }));
    const p = linhas[0], um = linhas.length === 1;
    const [frase, sinal] = p ? [`${plural(linhas.length, "garantia acaba", "garantias acabam")} nos próximos ${GAR_JANELA} dias${um ? ": " : "; a primeira, "}${p.it.name || ""}, ${p.n === 0 ? "hoje" : `em ${dm(diaLocal(p.it.warranty))}`}.`, "ruim"]
      : [`Nenhuma garantia acaba nos próximos ${GAR_JANELA} dias.`, "bom"];
    return { linhas, total: com.length, frase, sinal };
  }
  // 1.185.0 (o dono: o gráfico «valiosos sem foto ou nota»): os itens da casa de R$ 1 mil ou mais (o valor de hoje, como nos
  // outros gráficos; os bens e os consumíveis não entram) sem foto ou, com os Anexos, sem nenhum anexo (a nota fiscal), o mais
  // caro primeiro; cada linha abre o item. A mesma conta do graficos.valiosos (o PDF e a ferramenta indicadores do CorrerIA).
  // 1.190.0 (o dono: «aqui deve ser valiosos sem foto, esquece esse de NOTA»): só a foto conta.
  const VALIOSO = 1000;
  function valiososData() {
    const caros = D.pat.filter((it) => !isBens(it.room)).map((it) => [it, vl(it)]).filter(([, v]) => v >= VALIOSO)
      .sort((a, b) => b[1] - a[1] || cmpTxt(a[0].name || "", b[0].name || ""));
    if (!caros.length) return null;
    const linhas = caros.filter(([it]) => !(it.photos || []).length).map(([it, v]) => ({ it, v })), p = linhas[0];
    const soma = linhas.reduce((s, x) => s + Math.round(x.v * 100) / 100, 0);
    const [frase, sinal] = linhas.length === 1 ? [`${p.it.name || ""}, de ${moneyR(p.v)}, está sem foto.`, "ruim"]
      : linhas.length ? [`${plural(linhas.length, "item", "itens")} de ${RS}1 mil ou mais estão sem foto, ${moneyR(soma)} ao todo; o mais caro, ${p.it.name || ""}.`, "ruim"]
        : [caros.length === 1 ? `O item de ${RS}1 mil ou mais tem foto.` : `Os ${plural(caros.length, "item", "itens")} de ${RS}1 mil ou mais têm foto.`, "bom"];
    return { linhas, total: caros.length, frase, sinal };
  }
  // Valor dos bens daqui a um ano (a Depreciação dos bens até a 1.215.0; com o Valor de hoje): o valor dos bens de 11 meses atrás a daqui a 12 (o 12º ponto é hoje); um bem
  // conta do dia do valor dele
  function deprecData() {
    if (!deprecOn() || !bensOn()) return null;
    const com = (D.bensItems || []).filter((it) => +it.value > 0 && diaLocal(it.valueAt || it.createdAt));
    if (!com.length) return null;
    const h = new Date(), serie = [];
    for (let k = -11; k <= 12; k++) {
      const d = new Date(h.getFullYear(), h.getMonth() + k, 1);
      d.setDate(Math.min(h.getDate(), new Date(d.getFullYear(), d.getMonth() + 1, 0).getDate()));
      const v = com.reduce((s, it) => (d >= diaLocal(it.valueAt || it.createdAt) ? s + valorHoje(it, d) : s), 0);
      serie.push({ label: `${MES_C[d.getMonth()]}/${String(d.getFullYear()).slice(2)}`, v: Math.round(v * 100) / 100, prev: k > 0 });
    }
    const agora = serie[11].v, ano = serie[23].v, dif = ano - agora;
    const [frase, sinal] = Math.round(dif) < 0 ? [`Os bens perdem ${moneyR(-dif)} (${pctTxt(-dif, agora)}) nos próximos 12 meses: de ${moneyR(agora)} para ${moneyR(ano)}.`, "ruim"]
      : Math.round(dif) > 0 ? [`Os bens ganham ${moneyR(dif)} (${pctTxt(dif, agora)}) nos próximos 12 meses: de ${moneyR(agora)} para ${moneyR(ano)}.`, "bom"]
        : ["Os bens não perdem valor nos próximos 12 meses.", "neutro"];
    return { serie, frase, sinal };
  }
  // os gráficos novos, na ordem: o que acaba, as garantias, os valiosos sem foto (1.185.0) e a depreciação (o Amados ×
  // odiados saiu na 1.190.0: «popde tirar fora esse nos gráfricos e relatório»). A tela Gráficos e o
  // Relatório usam os mesmos
  function graficosNovos() {
    const out = [], cap = (t) => `<p class="muted bands-cap">${t}</p>`;
    const a = acabaData();
    if (a) out.push({ id: "acaba", icon: "hourglass", title: "O que acaba e quando", d: a,
      body: hbars(a.grupos.filter((g) => g.n).map((g) => ({ name: g.nome, sub: g.itens.slice(0, 2).map((it) => it.name).join(", ") + (g.n > 2 ? "…" : ""), v: g.n, share: pctTxt(g.n, a.total) })), true)
        + (a.sem ? cap(`${plural(a.sem, "consumível está", "consumíveis estão")} sem duração.`) : "") });
    const g = garantiasData();
    if (g) out.push({ id: "garantias", icon: "calendar", title: "Garantias vencendo", d: g,
      body: g.linhas.length ? hbars(g.linhas.slice(0, 10).map(({ it, n, anexo }) => ({ name: it.name, sub: anexo ? anexo.nome : "",
        v: n, vt: dm(diaLocal(it.warranty)), share: n === 0 ? "hoje" : plural(n, "dia", "dias") })), true, GAR_JANELA, true)
        + (g.linhas.length > 10 ? cap(`E mais ${plural(g.linhas.length - 10, "garantia", "garantias")}.`) : "") : "" });
    const v = valiososData();
    if (v) out.push({ id: "valiosos", icon: "image", title: "Valiosos sem foto", d: v,
      body: v.linhas.length ? hbars(v.linhas.slice(0, 10).map(({ it, v: val }) => ({ name: it.name,
        sub: D.roomById.get(it.room)?.name || "", v: val, share: "" })), false, undefined, true)
        + (v.linhas.length > 10 ? cap(`E mais ${plural(v.linhas.length - 10, "item", "itens")}.`) : "") : "" });
    const dp = deprecData();
    if (dp) out.push({ id: "deprec", icon: "clock", title: "Valor dos bens daqui a um ano", d: dp,
      body: `<div class="area" data-slot="area" data-serie="deprec" role="img" aria-label="${esc(`Valor dos bens mês a mês, de ${dp.serie[0].label} a ${dp.serie[23].label}, com a previsão a partir de ${dp.serie[12].label}: de ${moneyR(dp.serie[0].v)} a ${moneyR(dp.serie[23].v)}`)}"></div>` });
    return out;
  }
  const leadSinal = (g) => `<p class="lead ${g.d.sinal}">${esc(g.d.frase)}</p>`;
  const painelNovo = (g) => `<section class="panel" id="g-${g.id}"><h2>${secIc(g.icon)}${g.title}</h2>${leadSinal(g)}${g.body}</section>`;
  /* 1.182.0 (o estudo dos gráficos; o dono: «pode fazer o 1, 2, 3, 4, 5, 6»): os gráficos que só repartem o valor (os cômodos,
     as categorias, os mais valiosos e os bens) não dizem se a notícia é boa ou ruim nem levam a uma ação: ficam juntos em
     «Onde está o valor», no fim, fechado de início nos Gráficos (data-recolhida; o Relatório e o PDF mostram aberto). As
     Faixas de valor saíram. pre: o começo dos ids (g nos Gráficos, rg no Relatório); leads: a frase de cada um (só nos
     Gráficos, como antes). */
  function ondeValor(c, pre, leads) {
    const T = c.total, nb = c.bens.length, of = nb ? "do que há em casa" : "do patrimônio";
    const lead = (t) => (leads ? `<p class="lead">${t}</p>` : "");
    const parte = (id, icon, title, body) => `<div class="valor-parte" id="${pre}-${id}"><h3>${secIc(icon)}${title}</h3>${body}</div>`;
    const top = c.valued.slice(0, 10);
    return [
      c.rooms.length ? parte("rooms", "rooms", "Cômodos", (c.rooms.length > 1 ? lead(c.half === 1 ? `${esc(c.rooms[0].r.name)} tem ${pctTxt(c.rooms[0].v, T)} ${of}.` : `${int(c.half)} cômodos somam metade ${of}.`) : "")
        + hbars(c.rooms.map((x) => ({ tag: `<span class="mt soft">${esc(x.r.code)}</span>`, cor: corRoom(x.r.id), name: x.r.name, sub: plural(x.n, "item", "itens"), v: x.v, share: pctTxt(x.v, T) })))) : "",
      c.cats.length ? parte("cats", "grid", "Categorias", (c.cats.length > 1 ? lead(`${esc(c.cats[0].name)} vale ${pctTxt(c.cats[0].v, T)} do total.`) : "")
        + hbars(c.cats.map((x) => ({ cor: corCat(x.k), name: x.name, sub: plural(x.n, "item", "itens"), v: x.v, share: pctTxt(x.v, T) })))) : "",
      top.length ? parte("top", "gem", "Itens mais valiosos", (c.items.length >= 10 ? lead(`Os 10 itens mais caros somam ${pctTxt(c.top10, T)} ${of}.`) : "")
        + hbars(top.map((i) => ({ name: i.name, sub: D.roomById.get(i.room)?.name || "", v: vl(i), share: pctTxt(vl(i), T) })), false, undefined, true)) : "",
      nb ? parte("bens", "home", "Bens", lead(c.groups.length > 1 ? `${esc(c.groups[0].name)} são ${pctTxt(c.groups[0].v, D.bensTotal)} dos bens.` : `${plural(nb, "bem", "bens")} fora de casa, ${moneyR(D.bensTotal)}.`)
        + hbars(c.bens.slice(0, 10).map((i) => ({ name: i.name, sub: { imoveis: "Imóvel", veiculos: "Veículo" }[i.cat] || CAT[i.cat] || "Outro", v: vl(i), share: pctTxt(vl(i), D.bensTotal) })), false, undefined, true)) : "",
    ].join("");
  }
  function viewCharts() {
    // 1.187.0: um cartão por id (a Ordem dos cartões); nomes: o título de cada um que muda (o dos valiosos), para a janela
    const C = {}, nomes = {};
    for (const g of graficosNovos()) { C[g.id] = painelNovo(g); nomes[g.id] = g.title; }
    const usoH = cardUsoIAG(usoGraf);  // 1.207.0: o Uso da IA, só com custo neste mês (com ou sem patrimônio)
    if (usoH) C.uso_ia = usoH;
    const dobrar = `<div class="dobrar-linha"><button type="button" class="dobrar-tudo" data-cabecas="section.panel > h2" data-escopo=".mscreen.charts" hidden></button></div>`;
    if (!D.pat.length) {
      delete C.deprec; // sem patrimônio, só os gráficos que levam a uma ação (como antes)
      if (!Object.keys(C).length) return `<div class="empty">${emptyMark()}<h2>Nada para mostrar ainda</h2><p>Cadastre itens com valor para ver os gráficos.</p><div class="acts">${primeiroItem().acts}</div></div>`;
      return `<div class="mscreen charts">${dobrar}${cartoesGraficos(C, nomes)}</div>`;
    }
    const c = chartData(), T = c.total, nb = c.bens.length;
    const lead = (t) => `<p class="lead">${t}</p>`;
    // 1.156.0 (o dono: os números do alto num cartão que fecha, com o Abrir tudo logo abaixo do título da tela)
    C.kpis = `<section class="panel" id="g-kpis">
      <h2>${secIc("gauge")}Resumo</h2>
      <div class="kpis" style="${kpiN(moneyR(D.total))}">
      ${kpiCard("wallet", "Patrimônio", moneyR(D.total), nb ? `${moneyR(D.bensTotal)} em bens` : "")}
      ${kpiCard("package", "Itens", int(c.items.length), plural(D.rooms.length, "cômodo", "cômodos"))}
      ${kpiCard("tag", "Valor médio", moneyR(c.valued.length ? T / c.valued.length : 0), "por item com valor")}
      ${kpiCard("image", "Com foto", pctTxt(c.photos, c.items.length), "", "", anel(c.photos, c.items.length))}
      </div>
    </section>`;
    if (c.series.length >= 2) {
      C.time = `<section class="panel" id="g-time">
      <h2>${secIc("history")}Patrimônio mês a mês</h2>
      ${lead(`Pela data de cadastro: ${moneyR(c.series[c.series.length - 1].v)} em ${esc(c.series[c.series.length - 1].label)}.`)}
      <div class="area" data-slot="area" role="img" aria-label="${esc(`Patrimônio cadastrado mês a mês, de ${c.series[0].label} a ${c.series[c.series.length - 1].label}: de ${moneyR(c.series[0].v)} a ${moneyR(c.series[c.series.length - 1].v)}`)}"></div>
    </section>`;
    }
    C.valor = `<section class="panel valor" id="g-valor" data-recolhida>
      <h2>${secIc("wallet")}Onde está o valor</h2>
      <div class="valor-partes mosaico">${ondeValor(c, "g", true)}</div>
    </section>`;
    const cotasH = cotasGraficoHtml(extInteg);
    if (cotasH) C.cotas = cotasH;
    return `<div class="mscreen charts">
    ${dobrar}
    ${cartoesGraficos(C, nomes)}
    </div>`;
  }
  /* 1.207.0 (o dono: "no inventaria como ele tem uso de ias próprias também precisamos nos gráficos ter o Uso da IA igual você
     tá fazendo no Correria"): o cartão Uso da IA dos Gráficos, o do CorrerIA 1.152.2 (o cardUsoIAG). Em cima, o custo do mês
     (com a previsão até o fim do mês), os tokens com os pedidos ao CorrerIA e o de hoje (com os 7 dias); embaixo, meio a meio
     (numa tela estreita, um embaixo do outro), o Custo por tipo (no lugar do Custo por app do CorrerIA: aqui é um app só) e o
     Claude e o Gemini; o Tokens por tipo sozinho embaixo dos dois, na largura do cartão, com o nome inteiro (o dono, no
     CorrerIA: "tokens por tipo deixa sozinho abaixo dos dois para não cortar os nomes"). Os nomes são os do custo do Uso da
     IA («InventarIA: …» e o Agrupar por › IA); as cores, só as do tema. Sem custo neste mês (ou com o Usar IA desligado), sem o
     cartão. Os números vêm do /api/ai/usage (o mesmo do Uso da IA), lido ao abrir os Gráficos (loadUsoGraf). */
  let usoGraf = null, usoGrafEm = 0, usoGrafPedido = false;
  function cardUsoIAG(u) {
    const m = u && u.month, tipos = Object.entries((m && m.custo_tipos) || {});
    if (!aiOn() || !m || !(+m.custo_usd > 0) || !tipos.length) return "";
    const agora = new Date(), nDias = new Date(agora.getFullYear(), agora.getMonth() + 1, 0).getDate();
    const tokens = tipos.reduce((s, [, t]) => s + (+t.tokens || 0), 0);
    // os pedidos ao CorrerIA neste mês (as entidades dele, também pelo nome, como as do Manual e recall)
    const central = (e) => !!IA_CENTRAL[e] || Object.values(IA_CENTRAL).includes(e);
    const pedidos = Object.entries(m.entities || {}).reduce((s, [e, n]) => s + (central(e) ? +n || 0 : 0), 0);
    const tile = (k, v, s) => `<div class="uso-tile din"><span class="k">${k}</span><span class="v">${esc(v)}</span><span class="s">${s}</span></div>`;
    const soma = (val) => Object.entries(tipos.reduce((g, [k, t]) => { const n = `InventarIA: ${USAGE_KIND[k] || k}`; g[n] = (g[n] || 0) + val(t); return g; }, {}))
      .filter(([, v]) => v > 0).sort((a, b) => b[1] - a[1]);
    const barra = (n, max) => `<span class="iag-bar" aria-hidden="true"><i style="width:${max > 0 ? Math.max(n > 0 ? 3 : 0, Math.round((n / max) * 100)) : 0}%"></i></span>`;
    const nomeIAG = (k) => esc(k).replace(/\S*-\S*/g, (w) => `<span class="iag-nq">${w}</span>`);  // o que tem hífen fica inteiro
    const barras = (rot, lin, fmt) => `<ul class="iag-barras" aria-label="${rot}">${lin.map(([k, v]) => `<li><span class="iag-n">${nomeIAG(k)}</span>${barra(v, lin[0][1])}<span class="iag-v">${fmt(v)}</span></li>`).join("")}</ul>`;
    // cada bloco com o título de um grupo dentro do cartão (o .field > .lbl com o ícone, o PADROES.md)
    const bloco = (icone, titulo, corpo, cls = "") => `<div class="iag-b field${cls}"><div class="lbl"><span class="ot-ic" aria-hidden="true">${ic(icone)}</span>${titulo}</div>${corpo}</div>`;
    const porIA = linhasCustoUso(tipos, (k) => k, "ia").filter((x) => x.usd > 0), totIA = porIA.reduce((s, x) => s + x.usd, 0) || 1;
    const corIA = (n) => (n.startsWith("Claude") ? "iag-c" : n.startsWith("Gemini") ? "iag-gem" : "iag-o");
    const mes = +m.custo_usd || 0;
    return `<section class="panel uso-ia-g" id="g-uso-ia">
      <h2>${secIc("spark")}Uso da IA</h2>
      <div class="uso-tiles iag-ts">${tile("Custo do mês", usdCurto(mes), `previsão: ${usdCurto((mes / agora.getDate()) * nDias)}`)}${tile("Tokens do mês", milTokens(tokens), plural(pedidos, "pedido", "pedidos"))}${tile("Hoje", usdCurto(+(u.today && u.today.custo_usd) || 0), `7 dias: ${usdCurto(+(u.week && u.week.custo_usd) || 0)}`)}</div>
      <div class="iag-graf">
        ${bloco("wallet", "Custo por tipo", barras("Custo por tipo", soma((t) => +t.usd || 0), usdCurto))}
        ${bloco("spark", "Claude e Gemini", `<div class="iag-div" aria-hidden="true">${porIA.map((x) => `<i class="${corIA(x.nome)}" style="flex:${Math.max(1, Math.round((x.usd / totIA) * 100))}"></i>`).join("")}</div>
          <ul class="iag-leg">${porIA.map((x) => `<li><i class="${corIA(x.nome)}" aria-hidden="true"></i><span>${esc(x.nome)} · ${usdCurto(x.usd)} (${Math.round((x.usd / totIA) * 100)}%)</span></li>`).join("")}</ul>`)}
        ${bloco("bars", "Tokens por tipo", barras("Tokens por tipo", soma((t) => +t.tokens || 0), milTokens), " iag-larga")}
      </div>
    </section>`;
  }
  // lê o uso ao abrir os Gráficos (de novo depois de 30 s); o cartão que mudou desenha a tela de novo, no mesmo lugar
  function loadUsoGraf() {
    if (PREVIEW || !aiOn() || usoGrafPedido || Date.now() - usoGrafEm < 30000) return;
    usoGrafPedido = true;
    API.get("api/ai/usage").then((u) => {
      const antes = cardUsoIAG(usoGraf);
      usoGraf = u;
      if (base.name === "charts" && cardUsoIAG(u) !== antes) renderView(false);
    }).catch(() => { /* sem os números, sem o cartão */ }).finally(() => { usoGrafPedido = false; usoGrafEm = Date.now(); });
  }
  const GRAF_CARTOES = [["kpis", "gauge", "Resumo"], ["acaba", "hourglass", "O que acaba e quando"], ["garantias", "calendar", "Garantias vencendo"],
    ["valiosos", "image", "Valiosos sem foto"], ["deprec", "clock", "Valor dos bens daqui a um ano"],
    ["time", "history", "Patrimônio mês a mês"], ["valor", "wallet", "Onde está o valor"],
    ["cotas", "gauge", "Cotas das integrações"], ["uso_ia", "spark", "Uso da IA"]];
  const GRAF_IDS = GRAF_CARTOES.map((x) => x[0]);
  // 1.193.0: os cartões do Agora que mudam de ordem (o alto, com o Procurar e o Resumo, fica em cima); AGORA_VISTOS: os que a
  // tela tem agora, escondidos também (as linhas da janela)
  // 1.215.0: primeiro os três que pedem ação (AGORA_ACAO); 1.224.0, IN-R01: depois deles, as Garantias vencendo (só informam)
  const AGORA_CARTOES = [["cons", "drop", "Consumíveis acabando"], ["notas", "receipt", "Pendentes de lançamento"], ["novas", "spark", "Novidades para ler"],
    ["garantias", "calendar", "Garantias vencendo"], ["comodos", "rooms", "Cômodos"], ["bens", "home", "Bens"], ["recentes", "clock", "Últimos cadastros"]];
  const AGORA_IDS = AGORA_CARTOES.map((x) => x[0]);
  let AGORA_VISTOS = [];
  // 1.223.0 (o dono: «RELATORIOS DEIXAR TER ORDEM DOS CARTÕES EM TODOS OS APPS»): os do Relatório: os números, cada gráfico, o
  // Onde está o valor e cada lista (o CARTOES do relatorio.py: o PDF segue a mesma ordem)
  const REL_CARTOES = [["kpis", "gauge", "Resumo"], ["acaba", "hourglass", "O que acaba e quando"], ["garantias", "calendar", "Garantias vencendo"],
    ["valiosos", "image", "Valiosos sem foto"], ["deprec", "clock", "Valor dos bens daqui a um ano"], ["valor", "wallet", "Onde está o valor"],
    ["comodos", "rooms", "Itens por cômodo"], ["bens", "home", "Bens"], ["cons", "drop", "Consumíveis"]];
  const REL_IDS = REL_CARTOES.map((x) => x[0]);
  let REL_VISTOS = [];
  const GRAF_PAR = "acaba garantias valiosos".split(" "); // os que ficam dois a dois, em mosaico; os outros, na largura toda
  // os ids guardados que existem, sem repetir (um desconhecido sai)
  const cartoesGraf = (lista, todos = GRAF_IDS) => (Array.isArray(lista) ? lista.filter((id, i, a) => todos.includes(id) && a.indexOf(id) === i) : []);
  // a ordem guardada primeiro; um cartão que ela não tem (um novo) vai para o fim
  function ordemGraficos(salva, todos = GRAF_IDS) {
    const fica = cartoesGraf(salva, todos);
    return fica.concat(todos.filter((id) => !fica.includes(id)));
  }
  // na ordem da casa, sem os escondidos (um novo entra ligado); tela: graficos, agora ou relatorio
  function graficosAMostrar(st, todos = GRAF_IDS, tela = "graficos") {
    const oc = new Set(cartoesGraf(st && st[`${tela}_ocultos`], todos));
    return ordemGraficos(st && st[`${tela}_ordem`], todos).filter((id) => !oc.has(id));
  }
  // o cartão solto no lugar de outro, na ordem inteira (os que a tela não tem agora ficam no lugar deles)
  function moverGrafico(ordem, id, para) {
    const ids = ordem.slice(), i = ids.indexOf(id), j = ids.indexOf(para);
    if (i < 0 || j < 0 || i === j) return ids;
    ids.splice(i, 1);
    ids.splice(j, 0, id);
    return ids;
  }
  /* A tela: os cartões na Ordem dos cartões, sem os escondidos; um cartão sem nada para mostrar segue a regra dele (C não o
     tem). Os gráficos que levam a uma ação (GRAF_PAR) seguidos ficam juntos, em mosaico; os outros, na largura toda, entre um
     mosaico e outro (na ordem de sempre, a tela de antes). No fim, o botão da Ordem dos cartões (o .now-order do ResolvIA).
     GRAF_VISTOS: [id, ícone, nome] dos que a tela tem, escondidos também, na ordem da casa (as linhas da janela). */
  let GRAF_VISTOS = [];
  function cartoesGraficos(C, nomes) {
    const st = S.settings || {};
    GRAF_VISTOS = ordemGraficos(st.graficos_ordem).filter((id) => C[id]).map((id) => {
      const [, icone, nome] = GRAF_CARTOES.find((x) => x[0] === id);
      return [id, icone, nomes[id] || nome];
    });
    let h = "", par = "";
    const fecha = () => { if (par) h += `<div class="chart-pair mosaico">${par}</div>`; par = ""; };
    for (const id of graficosAMostrar(st).filter((x) => C[x])) {
      if (GRAF_PAR.includes(id)) par += C[id];
      else { fecha(); h += C[id]; }
    }
    fecha();
    return (h || `<p class="muted ordem-vazio">Todos os cartões estão escondidos. Mostre algum em Ordem dos cartões.</p>`)
      + `<button type="button" class="ordem-fim" data-act="graf-ordem">${ic("sliders-horizontal")}Ordem dos cartões</button>`;
  }
  /* A janela: a frase do ResolvIA, uma linha por cartão (o ícone, o nome, a alça e a chave Mostrar; o desligado fica apagado)
     e, no pé, sempre à vista (1.223.0), o Voltar à ordem de sempre (na ordem de sempre, desativado), que volta só a ordem.
     Arrastar é o alca e o arrastar dos cômodos (o evento arrastou, do grupo graf). */
  let ordemPinta = null;
  // 1.193.0 (o dono: «no agora do inventaria e gerencia, colocar ordem dos cards, igual tem no cronologia, resolvia»): a mesma
  // janela serve ao Agora (q = "agora"), com os cartões e os ajustes dele (agora_ordem, agora_ocultos); 1.223.0: e ao Relatório
  const ordCfg = (q) => (q === "agora"
    ? { ids: AGORA_IDS, vistos: AGORA_VISTOS, ordem: "agora_ordem", ocultos: "agora_ocultos", nota: "A ordem do Agora e quais cartões aparecem, para todos da casa." }
    : q === "relatorio"
    ? { ids: REL_IDS, vistos: REL_VISTOS, ordem: "relatorio_ordem", ocultos: "relatorio_ocultos", nota: "A ordem do Relatório e do PDF e quais cartões aparecem, para todos da casa." }
    : { ids: GRAF_IDS, vistos: GRAF_VISTOS, ordem: "graficos_ordem", ocultos: "graficos_ocultos", nota: "A ordem dos Gráficos e quais cartões aparecem, para todos da casa." });
  function abrirOrdemGraficos(q = "graficos") {
    const cfg = ordCfg(q);
    const entry = openDialog({
      cls: "modal narrow ordem-graf", label: "Ordem dos cartões", onClose: () => { ordemPinta = null; },
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("grip", "Ordem dos cartões")}</h2><button type="button" class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <div class="dlg-b"><p class="muted ord-nota">${cfg.nota}</p><ol class="ord-lista" data-slot="ord"></ol></div>
        <div class="dlg-f"><button type="button" class="btn ord-voltar" data-ord-voltar>${ic("rotate-ccw")}Voltar à ordem de sempre</button></div></div>`,
    });
    const dlg = entry.dlg, lista = $('[data-slot="ord"]', dlg), voltar = $("[data-ord-voltar]", dlg);
    ordemPinta = (foco) => {
      const st = S.settings || {}, vistos = ordCfg(q).vistos, oc = new Set(cartoesGraf(st[cfg.ocultos], cfg.ids)), n = vistos.length;
      lista.innerHTML = vistos.map(([id, icone, nome], i) => `<li class="ord-linha${oc.has(id) ? " off" : ""}" data-ordem="${i}" data-id="${id}">${secIc(icone)}<b class="ord-nome">${esc(nome)}</b>
        ${n > 1 ? alca("graf", nome) : ""}<label class="switch"><input type="checkbox" role="switch" switch data-mostrar="${id}" aria-label="${esc(`Mostrar ${nome}`)}"${oc.has(id) ? "" : " checked"}><span class="track" aria-hidden="true"></span></label></li>`).join("");
      voltar.disabled = ordemGraficos(st[cfg.ordem], cfg.ids).join() === cfg.ids.join();
      if (foco) $(`[data-id="${foco}"] .grip`, lista)?.focus({ preventScroll: true });
    };
    ordemPinta();
    dlg.addEventListener("click", (e) => {
      if (e.target.closest("[data-x]")) requestClose(entry, { force: true });
      else if (e.target.closest("[data-ord-voltar]")) salvarGraficos({ [cfg.ordem]: [] }); // só a ordem: o escondido continua escondido
    });
    dlg.addEventListener("change", (e) => { const t = e.target.closest("[data-mostrar]"); if (t) mostrarGrafico(t.dataset.mostrar, t.checked, q); });
    dlg.addEventListener("arrastou", (e) => {
      const alvo = ordCfg(q).vistos[e.detail.para];
      if (e.detail.grupo === "graf" && alvo) soltarGrafico(e.detail.id, alvo[0], e.detail.teclado, q);
    });
  }
  function mostrarGrafico(id, on, q = "graficos") {
    const cfg = ordCfg(q), oc = cartoesGraf((S.settings || {})[cfg.ocultos], cfg.ids).filter((x) => x !== id);
    salvarGraficos({ [cfg.ocultos]: on ? oc : oc.concat(id) });
  }
  function soltarGrafico(id, para, teclado = false, q = "graficos") {
    const cfg = ordCfg(q), nova = moverGrafico(ordemGraficos((S.settings || {})[cfg.ordem], cfg.ids), id, para);
    salvarGraficos({ [cfg.ordem]: nova.join() === cfg.ids.join() ? [] : nova }, teclado ? id : null);
  }
  // a tela e a janela mudam na hora; o servidor grava um pedido por vez (os seguidos entram na fila); se falhar, volta
  let grafFila = Promise.resolve();
  function salvarGraficos(patch, foco = null) {
    const antes = Object.fromEntries(Object.keys(patch).map((k) => [k, S.settings[k]]));
    const pinta = (f) => { refreshAll(); if (ordemPinta) ordemPinta(f); };
    Object.assign(S.settings, patch);
    pinta(foco);
    grafFila = grafFila.then(() => API.put("api/settings", patch)).catch((e) => { Object.assign(S.settings, antes); pinta(); fail(e); });
    return grafFila;
  }
  // a área do patrimônio: desenhada depois, com a largura de verdade; a linha vertical segue o dedo ou o mouse
  function drawArea() {
    for (const box of $$('#view [data-slot="area"]')) desenhaArea(box, box.dataset.serie === "deprec" ? (deprecData() || { serie: [] }).serie : chartData().series);
  }
  function desenhaArea(box, series) {
    if (series.length < 2) return;
    const W = Math.max(240, Math.round(box.clientWidth)), H = 190, L = 62, R = 8, Tp = 14, B = 26;
    const max = Math.max(...series.map((x) => x.v), 1);
    const nice = (() => { const e = 10 ** Math.floor(Math.log10(max)), f = max / e; return (f <= 2 ? 2 : f <= 5 ? 5 : 10) * e; })();
    const x = (i) => L + (i / (series.length - 1)) * (W - L - R), y = (v) => Tp + (1 - v / nice) * (H - Tp - B);
    const pts = series.map((s, i) => [x(i), y(s.v)]);
    const line = pts.map(([a, b], i) => `${i ? "L" : "M"}${a.toFixed(1)} ${b.toFixed(1)}`).join("");
    const grid = [0.5, 1].map((f) => `<line class="g" x1="${L}" x2="${W - R}" y1="${y(nice * f).toFixed(1)}" y2="${y(nice * f).toFixed(1)}"/><text class="gt" x="${L - 8}" y="${(y(nice * f) + 4).toFixed(1)}" text-anchor="end">${esc(moneyK(nice * f))}</text>`).join("");
    // 1.191.0 (o dono: "depreciação dos bens bugado, comeu os anos ali"): um mês a cada 60 px no mínimo, e nenhum a menos de
    // 60 px do último (que termina no fim do gráfico, alinhado à direita): o dez/27 não cobre mais o out/27
    const passo = (W - L - R) / (series.length - 1), every = Math.max(1, Math.ceil(60 / passo));
    const ticks = series.map((s, i) => i === series.length - 1 || (i % every === 0 && (series.length - 1 - i) * passo >= 60)
      ? `<text class="xt" x="${x(i).toFixed(1)}" y="${H - 8}" text-anchor="${i === 0 ? "start" : i === series.length - 1 ? "end" : "middle"}">${esc(s.label)}</text>` : "").join("");
    const iHoje = series.findIndex((s) => s.prev) - 1; // 1.181.0: a depreciação, depois de hoje, tracejada
    const solida = iHoje > 0 ? pts.slice(0, iHoje + 1).map(([a, b], i) => `${i ? "L" : "M"}${a.toFixed(1)} ${b.toFixed(1)}`).join("") : line;
    const prevista = iHoje > 0 ? pts.slice(iHoje).map(([a, b], i) => `${i ? "L" : "M"}${a.toFixed(1)} ${b.toFixed(1)}`).join("") : "";
    const [ex, ey] = pts[iHoje > 0 ? iHoje : pts.length - 1];
    box.innerHTML = `<svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" aria-hidden="true">
      ${grid}<line class="base" x1="${L}" x2="${W - R}" y1="${y(0)}" y2="${y(0)}"/>
      <path class="fill" d="${line}L${(W - R).toFixed(1)} ${y(0)}L${L} ${y(0)}Z"/><path class="ln" d="${solida}"/>${prevista ? `<path class="ln prev" d="${prevista}"/>` : ""}
      <circle class="end" cx="${ex.toFixed(1)}" cy="${ey.toFixed(1)}" r="4.5"/>${ticks}
      <line class="cross" x1="0" x2="0" y1="${Tp}" y2="${y(0)}" visibility="hidden"/><circle class="dot" r="4.5" visibility="hidden"/></svg>
      <div class="ctip" hidden></div>`;
    const svg = $("svg", box), tip = $(".ctip", box), cross = $(".cross", svg), dot = $(".dot", svg);
    const show = (clientX) => {
      const rx = clientX - svg.getBoundingClientRect().left;
      const i = Math.max(0, Math.min(series.length - 1, Math.round(((rx - L) / (W - L - R)) * (series.length - 1))));
      const [px, py] = pts[i];
      cross.setAttribute("x1", px); cross.setAttribute("x2", px); cross.setAttribute("visibility", "visible");
      dot.setAttribute("cx", px); dot.setAttribute("cy", py); dot.setAttribute("visibility", "visible");
      tip.hidden = false;
      tip.replaceChildren();
      const b = document.createElement("b"); b.textContent = moneyR(series[i].v);
      const sp = document.createElement("span"); sp.textContent = series[i].add != null ? `${series[i].label} · +${moneyR(series[i].add)}` : series[i].prev ? `${series[i].label} · previsão` : series[i].label;
      tip.append(b, sp);
      tip.style.left = `${Math.max(0, Math.min(W - tip.offsetWidth, px - tip.offsetWidth / 2))}px`;
    };
    const hide = () => { tip.hidden = true; cross.setAttribute("visibility", "hidden"); dot.setAttribute("visibility", "hidden"); };
    svg.addEventListener("pointermove", (e) => show(e.clientX));
    svg.addEventListener("pointerdown", (e) => show(e.clientX));
    svg.addEventListener("pointerleave", (e) => { if (e.pointerType === "mouse") hide(); }); // no toque, o valor fica até tocar fora
  }
  let areaTimer = null;
  window.addEventListener("resize", () => { clearTimeout(areaTimer); areaTimer = setTimeout(() => { if (base.name === "charts" || base.name === "report") drawArea(); }, 150); });
  /* 1.139.0 (o dono, com o print do relatório no computador: "os bens cabiam abaixo ali no lado esquerdo, pq ele foi para o
     final?"): os cartões em duas colunas (os gráficos do relatório e os da tela Gráficos, o .mosaico) são um mosaico, como o
     mosaico() dos Gráficos do CorrerIA 1.79.0. As linhas da grade têm 2 px e cada cartão ocupa as linhas da altura dele (com
     o vão, --mos-vao, na margem de baixo), então o seguinte entra na coluna mais curta, logo embaixo do que acabou, na ordem
     de leitura. No fim, o último de cada coluna estica até o fim do mais comprido (as bordas de baixo alinhadas); o fechado
     não estica. Só com as duas colunas: no celular, uma, como sempre. */
  const MOSAICO_LINHA = 2;
  function mosaico() {
    for (const g of $$("#view .mosaico")) {
      const cards = [...g.children];
      cards.forEach((c) => c.style.removeProperty("--mos"));
      g.classList.remove("mos-on");
      // escondido (o «Onde está o valor» fechado) não tem altura: mede quando abrir
      if (!g.getClientRects().length || getComputedStyle(g).gridTemplateColumns.split(" ").length < 2) continue;
      g.classList.add("mos-on", "medindo"); // as alturas sem esticar
      const vao = parseFloat(getComputedStyle(g).getPropertyValue("--mos-vao")) || 0;
      const span = cards.map((c) => Math.max(1, Math.ceil((c.getBoundingClientRect().height + vao) / MOSAICO_LINHA)));
      g.classList.remove("medindo");
      cards.forEach((c, i) => c.style.setProperty("--mos", span[i]));
      const ult = new Map(); // o último de cada coluna
      cards.forEach((c, i) => {
        const r = c.getBoundingClientRect(), x = Math.round(r.left);
        if (!ult.has(x) || r.bottom > ult.get(x).b) ult.set(x, { i, b: r.bottom });
      });
      const max = Math.max(...[...ult.values()].map((u) => u.b));
      ult.forEach(({ i, b }) => {
        const n = Math.round((max - b) / MOSAICO_LINHA);
        if (n > 0 && !cards[i].classList.contains("fechada")) cards[i].style.setProperty("--mos", span[i] + n);
      });
    }
  }
  /* 1.175.0 (o dono: "amei a ideia de duas colunas nas config. faz em TODOS os apps na config."; "deixar os cards sempre
     alinhados igual fizemos no ronda… eles sempre 'encerram' junto"): as Configurações (o #mp, .cfg-pares) em linhas de dois,
     como as Rondas do CorrerIA (o CSS: os dois de uma linha com a altura do maior); aqui só o .mos-um, o cartão que a busca
     deixou sozinho usa a largura toda. */
  function cfgPares() {
    for (const g of $$("#view .cfg-pares")) g.classList.toggle("mos-um", [...g.children].filter((c) => !c.hidden).length < 2);
  }
  let mosaicoAgendado = false;
  function mosaicoDepois() {
    if (mosaicoAgendado) return;
    mosaicoAgendado = true;
    requestAnimationFrame(() => { mosaicoAgendado = false; mosaico(); });
  }
  window.addEventListener("resize", mosaicoDepois);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(mosaicoDepois);
  // o que muda dentro de um cartão (o título de um que fecha) acaba de mudar no fim da transição: o mosaico mede de novo (com o
  // «reduzir movimento» do aparelho não há transição, e a medida feita na hora já vale)
  document.addEventListener("transitionend", (e) => { if (e.target.closest && e.target.closest("#view .mosaico")) mosaicoDepois(); });
  /* 1.121.0 (o PADROES.md, «Busca rápida»; o dono: "busca rápida de uma config, vale para todos os apps"; "busca rápida de
     memórias cadastradas"; "deixar o buscar igual os outros apps, direto num campo em cima"): o campo fica sempre no alto da
     lista e filtra enquanto se escreve, sem acento nem maiúscula; o X limpa. BUSCA: o que está escrito em cada busca. */
  const BUSCA = {};
  const dobra = (t) => String(t == null ? "" : t).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/\s+/g, " ").trim();
  // 1.217.1: as palavras em qualquer ordem («chave casa» acha «Chave da casa»), como nos outros apps; txt e q já dobrados
  const temTudo = (txt, q) => q.split(" ").every((p) => txt.includes(p));
  const temBusca = (k) => !!dobra(BUSCA[k]);
  /* 1.216.0 (a revisão final dos 8 apps; o PADROES.md, «Toda busca é igual»): um desenho só para a busca de toda tela e janela (a
     lupa dentro, só «Procurar» escrito e o X, com algo no campo) e uma frase só quando nada casa, com o Limpar embaixo. O X e o
     Limpar (o busca-x) esvaziam o campo como quem apaga: o input dele refaz a lista */
  const BUSCA_NADA = "Nada com esse nome. Tente outra palavra.";
  const procurar = (campo, rot, v = "") => `<div class="busca-rapida">${ic("search", "sm")}<input class="input" type="search" ${campo} autocomplete="off" enterkeyhint="search" placeholder="Procurar" aria-label="${esc(rot)}" value="${esc(v)}"><kbd aria-hidden="true">/</kbd>
      <button type="button" class="busca-x" data-act="busca-x" aria-label="Limpar a busca"${v ? "" : " hidden"}>${ic("close", "sm")}</button></div>`;
  const buscaNada = (campo, attr = "", mais = "") => `<div class="busca-nada" role="status"${attr}><p>${BUSCA_NADA}</p><button type="button" class="btn" data-act="busca-x" data-campo="${campo}">${ic("close")}Limpar</button>${mais}</div>`;
  /** 1.130.0 (o dono: "Deixa o abrir e o fechar ao lado da busca"): lado, o que vai na mesma linha, à direita do campo */
  function campoBusca(k, ph, lado = "") {
    const campo = procurar(`id="busca-${k}" data-input="busca-${k}" data-busca="${k}"`, ph, BUSCA[k]);
    return `${lado ? `<div class="busca-linha">${campo}${lado}</div>` : campo}
      ${buscaNada(`busca-${k}`, ` data-busca-nada="${k}" hidden`)}`;
  }
  /** Esconde o que não casa (sem desenhar de novo: o teclado não fecha). Configurações: os cartões; Memória: as frases. */
  function aplicarBuscas() {
    for (const inp of $$("#view input[data-busca]")) {
      const k = inp.dataset.busca, q = dobra(BUSCA[k]);
      // 1.123.0 (o dono: "Campo para pesquisar categorias"): em Categorias, as linhas das duas listas; procurando, a lista
      // fechada abre e a que não tem nenhuma some (o campo vazio volta como estava)
      if (k === "cats") {
        const shut = new Set(LS.get("fechadas", []));
        let algum = false;
        for (const sec of $$("#p-cats, #p-cats-cons")) {
          let n = 0;
          for (const r of $$(".catrow", sec)) { const v = !q || temTudo(dobra(r.textContent), q); r.hidden = !v; n += v ? 1 : 0; }
          const nova = $(".nova-fim", sec);
          if (nova) nova.hidden = !!q;
          sec.hidden = !!q && !n;
          sec.classList.toggle("fechada", !q && shut.has(foldKey(sec)));
          if (n) algum = true;
        }
        const nada = $('#view [data-busca-nada="cats"]');
        if (nada) nada.hidden = !q || algum;
        continue;
      }
      // 1.123.0 (o dono: "Campo buscar nos 3"): Bens, Consumíveis e Vendas, as linhas dos itens; procurando, o grupo fechado
      // abre, o que não tem nenhum some e os Vendidos abrem com o que casa (o campo vazio volta como estava)
      // 1.139.0: Mais › Cômodos, pelo nome e pelo código; procurando, a alça some (arrastar com a lista filtrada confunde)
      if (k === "comodos") {
        let algum = false;
        for (const li of $$("#view .ilist.rooms > li")) { const v = !q || temTudo(dobra(li.dataset.busca || ""), q); li.hidden = !v; if (v) algum = true; }
        const ul = $("#view .ilist.rooms");
        if (ul) ul.classList.toggle("buscando", !!q);
        const nada = $('#view [data-busca-nada="comodos"]');
        if (nada) nada.hidden = !q || algum;
        continue;
      }
      if (k === "bens" || k === "cons" || k === "vendas" || k === "amados" || k === "conf") {
        let algum = false;
        for (const li of $$("#view .mscreen .ilist > li, #view .mscreen .vend-l > li")) { const v = !q || temTudo(dobra(li.dataset.busca || li.textContent), q); li.hidden = !v; if (v) algum = true; }
        for (const z of $$("#view .mscreen .zone.dobra-z")) {
          const n = $$(".ilist > li:not([hidden])", z).length;
          z.hidden = !!q && !n;
          z.classList.toggle("fechada", !q && new Set(LS.get(z.dataset.ls, [])).has(z.dataset.zk));
        }
        const vend = $("#view .vendidos");
        if (vend) { const n = $$(".vend-l > li:not([hidden])", vend).length; vend.hidden = !!q && !n; if (q && n) vend.open = true; }
        const ssum = $("#view .mscreen .ssum:not(.sel)"), nada0 = $("#view .vendas-nada");
        if (ssum) ssum.hidden = !!q;
        if (nada0) nada0.hidden = !!q;
        const nada = $(`#view [data-busca-nada="${k}"]`);
        if (nada) nada.hidden = !q || algum;
        continue;
      }
      // 1.154.0: as Pesquisas da IA, as linhas das listas de todas as abas; a lista sem nenhuma some, a que ainda carrega
      // fica, e os Deixados de fora abrem com o que casa
      if (k === "pesq") {
        let algum = false;
        for (const sec of $$("#view #pp.pesq-tudo > section.panel")) {
          const lis = $$(".nlist > li[data-busca]", sec);
          let n = 0;
          for (const li of lis) { const v = !q || temTudo(dobra(li.dataset.busca || ""), q); li.hidden = !v; n += v ? 1 : 0; }
          const out = $(".news-out", sec);
          if (out && q && $$(".nlist > li[data-busca]:not([hidden])", out).length) out.open = true;
          const carregando = !lis.length && /Carregando/.test(sec.textContent);
          sec.hidden = !!q && !n && !carregando;
          if (n || carregando) algum = true;
        }
        const nada = $('#view [data-busca-nada="pesq"]');
        if (nada) nada.hidden = !q || algum;
        continue;
      }
      const alvos = k === "config" ? $$("#mp > section.panel, #mp > .more-panel > section.panel") : k === "mem" ? $$('#view [data-slot="memoria-ia"] .mem-lista > li') : [];
      let algum = false;
      for (const a of alvos) {
        const v = !q || temTudo(dobra(a.textContent), q);
        a.hidden = !v;
        if (v) algum = true;
      }
      const nada = $(`#view [data-busca-nada="${k}"]`);
      if (nada) nada.hidden = !q || algum;
    }
    cfgPares(); // 1.175.0: o cartão que a busca deixou sozinho, na largura toda
  }
  document.addEventListener("input", (e) => {
    const inp = e.target.closest && e.target.closest("#view input[data-busca]");
    if (!inp) return;
    const k = inp.dataset.busca, antes = temBusca(k);
    BUSCA[k] = inp.value;
    // nas Configurações, o primeiro caractere (e o campo vazio de novo) troca a aba pelos cartões de todas: a tela é desenhada
    // de novo e o cursor volta para o campo (o captureFocus pelo data-input)
    if ((k === "config" || k === "pesq") && antes !== temBusca(k)) { renderView(false); return; }
    aplicarBuscas();
  });

  const DOBRAR_CONFIG = `<button type="button" class="dobrar-tudo" data-cabecas="section.panel > h2" data-escopo="#mp" data-todas hidden></button>`;
  let CFG_TODAS = false;
  function viewData() {
    const tab = moreTab(base.tab);
    const label = ALL_TABS.find(([k]) => k === tab)[1];
    const bodies = { dados: () => moreNaoAbriu() + moreExport() + moreData(), integracoes: moreIntegrations, aparencia: moreLook, opcoes: moreOptions };
    // 1.121.0: com algo escrito no campo, os cartões de todas as abas, um embaixo do outro, sem as abas
    if (temBusca("config") || CFG_TODAS) return `<div class="more-anchor" aria-hidden="true"></div>
    ${campoBusca("config", "Procurar", DOBRAR_CONFIG)}
    <div class="more-panel config-tudo cfg-pares" id="mp">${ALL_TABS.map(([k]) => bodies[k]()).join("")}</div>`;
    return `<div class="more-anchor" aria-hidden="true"></div>
    ${campoBusca("config", "Procurar", DOBRAR_CONFIG)}
    <div class="tabs-wrap"><div class="more-tabs" role="tablist" aria-label="Seções de Configurações">
      ${moreTabs().map(([k, l, i]) => `<button type="button" role="tab" id="mt-${k}" aria-controls="mp" aria-selected="${k === tab}" tabindex="${k === tab ? 0 : -1}" data-act="more-tab" data-tab="${k}">${ic(i, "sm")}<span>${l}</span></button>`).join("")}
    </div><span class="tabs-fim esq" aria-hidden="true">${ic("back", "sm")}</span><span class="tabs-fim dir" aria-hidden="true">${ic("chev", "sm")}</span></div>
    <div class="more-panel cfg-pares" id="mp" role="tabpanel" aria-labelledby="mt-${tab}" aria-label="${label}">${bodies[tab]()}</div>`;
  }
  // 1.216.0: com os dados sem abrir, o Exportar e o Criar backup guardariam uma casa vazia: desligados, com o porquê em cima
  const moreNaoAbriu = () => (S.naoAbriu ? `<section class="panel" id="p-nao-abriu">
      <h2>${secIc("alert")}Os dados não abriram</h2>
      <p class="lead">${naoAbriu()}</p>
      <p class="lead">Até lá, o Exportar e o Criar backup ficam desligados, para não guardar uma cópia vazia.</p>
    </section>` : "");
  function moreExport() {
    const nao = S.naoAbriu ? " disabled" : "";
    return `
    <section class="panel" id="p-export">
      <h2>${secIc("download")}Exportar</h2>
      <ul class="opts">
        <li><div class="ot"><b>${oti("grid")}Planilha (CSV)</b><span>Abre no Excel e no Google Planilhas.</span></div><div class="oa"><button class="btn" data-act="export" data-kind="csv"${nao}>${ic("download")}Baixar CSV</button></div></li>
        <li><div class="ot"><b>${oti("report")}Dados completos (JSON)</b><span>Todos os campos.</span></div><div class="oa"><button class="btn" data-act="export" data-kind="json"${nao}>${ic("download")}Baixar JSON</button></div></li>
        <li><div class="ot"><b>${oti("archive")}Tudo com fotos (ZIP)</b><span>JSON, CSV e fotos. As chaves das Integrações não vão junto.</span></div><div class="oa"><button class="btn" data-act="export" data-kind="zip"${nao}>${ic("download")}Baixar ZIP</button></div></li>
      </ul>
    </section>`;
  }
  // -- Pesquisas da IA (1.107.0; antes, Novidades): uma aba para cada coisa que a IA busca na internet, cada uma com o que
  // foi achado e o botão de buscar todos. Com uma aba só, sem a barra.
  let PESQ_TODAS = false;
  function viewPesq() {
    const T = pesqTabs(), tab = pesqTab(base.tab), label = T.find(([k]) => k === tab)[1];
    const bodies = { novidades: pesqNovidades, recursos: pesqRecursos, mercado: pesqMercado, recalls: pesqRecalls, manuais: pesqManuais, pareceres: pesqPareceres };
    const bar = T.length > 1 ? `<div class="more-anchor" aria-hidden="true"></div>
    <div class="tabs-wrap"><div class="more-tabs" role="tablist" aria-label="Seções das Pesquisas da IA">
      ${T.map(([k, l, i]) => `<button type="button" role="tab" id="pt-${k}" aria-controls="pp" aria-selected="${k === tab}" tabindex="${k === tab ? 0 : -1}" data-act="pesq-tab" data-tab="${k}">${ic(i, "sm")}<span>${l}</span></button>`).join("")}
    </div><span class="tabs-fim esq" aria-hidden="true">${ic("back", "sm")}</span><span class="tabs-fim dir" aria-hidden="true">${ic("chev", "sm")}</span></div>` : "";
    // 1.134.0 (o dono, com o print das Pesquisas da IA: "opção para abrir tudo e fechar tudo"): no fim de uma linha fina.
    // 1.136.0 (o dono: "o fechar tudo deve estar acima da parte de novidades e recursos e deve fechar e abrir tudo de todas
    // as abas"): acima das abas, com o data-todas (como nas Configurações: o PESQ_TODAS desenha por um instante os cartões
    // de todas as abas, e o dobrartudo.js toca em cada título)
    // 1.150.3 (o dono, com o print das Pesquisas da IA: "Cadê o procurar daqui no topo da tela? E do lado dele o abrir tudo"):
    // o Procurar no alto, com o Abrir tudo ao lado; com algo escrito, os cartões de todas as abas, sem as abas (como nas
    // Configurações)
    const dobrar = `<button type="button" class="dobrar-tudo" data-cabecas="section.panel > h2" data-escopo="#pp"${T.length > 1 ? " data-todas" : ""} hidden></button>`;
    const busca = campoBusca("pesq", "Procurar nas pesquisas", dobrar);
    // 1.154.0 (o dono: "ele não está buscando todas as abas… só trás da aba focada"): procurando, só as listas de todas as
    // abas (pesqListas: sem os cartões de conferir e de limpar), e o aplicarBuscas deixa em cada uma só as linhas que casam
    if (temBusca("pesq")) return `<div class="mscreen pesq">${busca}<div class="more-panel pesq-tudo" id="pp" aria-label="${pesqNome()}">${pesqListas(T)}</div></div>`;
    const corpo = PESQ_TODAS ? T.map(([k]) => bodies[k]()).join("") : bodies[tab]();
    return `<div class="mscreen pesq">${busca}${bar}<div class="more-panel" id="pp" role="tabpanel"${T.length > 1 ? ` aria-labelledby="pt-${tab}"` : ""} aria-label="${label}">${corpo}</div></div>`;
  }
  // 1.154.0: as listas de cada aba (as de Novidades: Equipamentos e Apps do celular), que a busca do alto mostra juntas
  function pesqListas(T) {
    const ks = T.map(([k]) => k);
    return `${ks.includes("novidades") ? pesqNovListas() : ""}${ks.includes("recursos") ? pesqRecLista() : ""}${ks.includes("mercado") ? pesqMercLista() : ""}${ks.includes("recalls") ? pesqRecallLista() : ""}${ks.includes("manuais") ? pesqManLista() : ""}${ks.includes("pareceres") ? pesqParLista() : ""}`;
  }
  function loadPesq() {
    showMoreTab();
    // 1.150.3: procurando, todas as abas (os cartões de todas as abas estão na tela); a busca passa de novo no que chegou
    const LOAD = { novidades: loadNews, recursos: loadRecAll, mercado: loadMercAll, recalls: loadManAll, manuais: loadManAll, pareceres: loadParAll };
    const abas = temBusca("pesq") ? pesqTabs().map(([k]) => k) : [pesqTab(base.tab)];
    Promise.all(abas.map((k) => LOAD[k]())).then(aplicarBuscas, aplicarBuscas);
  }
  function setPesqTab(k) {
    k = pesqTab(k);
    if (base.name !== "news" || pesqTab(base.tab) === k) return;
    const y = window.scrollY;
    const anchor = $("#view .more-anchor"), tabs = $("#view .more-tabs");
    const natural = anchor && tabs ? anchor.getBoundingClientRect().top + window.scrollY + (parseFloat(getComputedStyle(tabs).marginTop) || 0) : 0;
    base = { ...base, tab: k };
    try { history.replaceState(history.state, "", hashOf(base)); } catch { /* ok */ }
    renderView(false);
    window.scrollTo(0, Math.min(y, natural));
    $(`#pt-${k}`)?.focus({ preventScroll: true });
    loadPesq();
  }
  // Novidades: o que foi achado (Equipamentos, Apps do celular), depois Conferir novidades e, por último, Limpar (1.61.2)
  function pesqNovListas() {
    return `
    <section class="panel" id="p-news-list">
      <h2>${secIc("tag")}Equipamentos</h2>
      <div data-slot="news-list"><p class="sr-only">Carregando…</p><div class="skeleton" aria-busy="true" aria-hidden="true"><div class="skel-bar" style="width:52%"></div><div class="skel-bar" style="width:86%"></div></div></div>
    </section>
    ${appsOn() ? `<section class="panel" id="p-news-apps">
      <h2>${secIc("phone")}Apps do celular</h2>
      <div data-slot="news-apps"><p class="sr-only">Carregando…</p><div class="skeleton" aria-busy="true" aria-hidden="true"><div class="skel-bar" style="width:46%"></div><div class="skel-bar" style="width:82%"></div></div></div>
    </section>` : ""}
    ${pcOn() ? `<section class="panel" id="p-news-pc">
      <h2>${secIc("monitor")}Apps do computador</h2>
      <div data-slot="news-pc"><p class="sr-only">Carregando…</p><div class="skeleton" aria-busy="true" aria-hidden="true"><div class="skel-bar" style="width:46%"></div><div class="skel-bar" style="width:82%"></div></div></div>
    </section>` : ""}`;
  }
  // 1.191.0 (o dono: "padronizar os botoes, no novidades tem um tamanho, no buscar recursos de outros"; "essas opções de
  // escolher quais pode tirar fora de todas as abas"; "ou é todos, ou é os que faltam"): em toda aba das Pesquisas da IA, o
  // mesmo par, do mesmo tamanho: Todos (pesquisa de novo todos) e Os que faltam. 1.193.2 (o dono, com o print: "Os que faltam não
  // deve ficar em verde na tela de pesquisas da ia"): os dois de contorno, na cor normal
  // 1.216.0: antes de começar, o que os dois fazem; o que o Parar guarda só aparece com o lote andando
  const loteHtml = (todos, faltam, verbo, ia = true) => `<ul class="opts"><li><div class="ot"><b>${oti("checks")}Vários de uma vez</b><span>${ia ? `A IA ${verbo}` : "Busca"} todos de uma vez, ou só os que faltam.</span></div>
        <div class="oa lote-dois"><button type="button" class="btn" ${todos}>${ic("checks")}Todos</button><button type="button" class="btn" ${faltam}>${ic(ia ? "spark" : "search")}Os que faltam</button></div></li></ul>`;
  // o lote andando, igual nas abas: em que ponto está, a barra, o que o Parar guarda e o Parar
  const loteAndando = (st, msg, parar) => {
    const p = st.progress || {}, pct = p.total ? Math.round((p.feitos / p.total) * 100) : 0;
    return `<div class="njob"><p aria-live="polite"><span class="spin"></span><span>${esc(st.msg || msg)}</span></p>
        <div class="prog" role="progressbar" aria-label="Progresso" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${pct}"><i style="width:${pct}%"></i></div>
        <p class="help">Se parar, o que já foi feito fica guardado.</p>
        <button type="button" class="btn sm" data-act="${parar}">${ic("close", "sm")}Parar</button></div>`;
  };
  const appsTxt = () => (appsOn() && pcOn() ? " e dos apps do celular e do computador" : appsOn() ? " e dos apps do celular" : pcOn() ? " e dos apps do computador" : "");
  function pesqNovidades() {
    return `${pesqNovListas()}
    <section class="panel" id="p-news">
      <h2>${secIc("spark")}Conferir novidades</h2>
      <p class="lead">A IA avisa de atualização, modelo novo, recall e fim de suporte dos seus eletrônicos${appsTxt()}.</p>
      ${loteHtml('data-act="news-all" data-so="" data-todos="1"', 'data-act="news-all" data-so=""', "confere")}
      <div data-slot="news-job"></div>
    </section>
    <section class="panel" id="p-news-clear">
      <h2>${secIc("trash")}Apagar pesquisas</h2>
      <ul class="opts"><li><div class="ot"><b>${oti("spark")}Novidades</b><span>As que a IA achou e o que ela escolheu conferir.</span></div>
        ${algumApp() ? `<div class="oa news-tres"><button type="button" class="btn danger" data-act="news-clear" data-so="">${ic("trash")}Apagar todas</button>
          <button type="button" class="btn danger" data-act="news-clear" data-so="itens">${ic("trash")}Apagar as dos equipamentos</button><button type="button" class="btn danger" data-act="news-clear" data-so="apps">${ic("trash")}Apagar as dos apps</button></div>`
          : `<div class="oa limpar-um"><button type="button" class="btn danger" data-act="news-clear" data-so="">${ic("trash")}Apagar novidades</button></div>`}</li></ul>
    </section>`;
  }
  // Recursos: os eletrônicos (Novidades › Eletrônicos até a 1.106) e Buscar recursos (antes, Conferir novidades › Só eletrônicos)
  const pesqRecLista = () => `
    <section class="panel" id="p-news-rec">
      <h2>${secIc("sliders")}Eletrônicos</h2>
      <div data-slot="rec-list"><p class="sr-only">Carregando…</p><div class="skeleton" aria-busy="true" aria-hidden="true"><div class="skel-bar" style="width:50%"></div><div class="skel-bar" style="width:88%"></div></div></div>
    </section>`;
  function pesqRecursos() {
    return `${pesqRecLista()}
    <section class="panel" id="p-rec">
      <h2>${secIc("spark")}Buscar recursos</h2>
      <p class="lead">Funções, modos e conexões de cada eletrônico, pela página do fabricante.</p>
      ${loteHtml('data-act="news-all" data-so="recursos" data-todos="1"', 'data-act="news-all" data-so="recursos"', "busca")}
      <div data-slot="news-job"></div>
    </section>
    ${limparHtml("p-rec-clear", "sliders", "Recursos", "De todos os eletrônicos.", "rec-clear", "Apagar recursos")}`;
  }
  // 1.109.0 (o dono: "criar opção para apagar todos"): o cartão Apagar pesquisas de cada aba (1.216.0: chamava-se Limpar); o botão
  // diz o que sai
  function limparHtml(id, icone, nome, sub, act, rot) {
    return `<section class="panel" id="${id}">
      <h2>${secIc("trash")}Apagar pesquisas</h2>
      <ul class="opts"><li><div class="ot"><b>${oti(icone)}${nome}</b><span>${sub}</span></div>
        <div class="oa limpar-um"><button type="button" class="btn danger" data-act="${act}">${ic("trash")}${rot}</button></div></li></ul>
    </section>`;
  }
  async function clearPesquisa(qual) {
    const rec = qual === "recursos", merc = qual === "mercado";
    const ok = await confirmBox({ title: rec ? "Apagar os recursos?" : merc ? "Apagar os preços de mercado?" : "Apagar os pareceres?", body: "O inventário não muda, e dá para buscar de novo.", ok: "Apagar", danger: true });
    if (!ok) return;
    try { await API.del(rec ? "api/recursos?todos=1" : merc ? "api/mercado?todos=1" : "api/parecer?todos=1"); }
    catch (e) { fail(e); return; }
    // a busca ou a avaliação em andamento parou no servidor
    if (rec) { if (newsJob && (newsOv && newsOv.job ? newsOv.job.so : "recursos") === "recursos") { newsJob = null; clearTimeout(newsTimer); renderNewsJob(null); } IREC.st = null; loadRecAll(); }
    else if (merc) { if (mercJob) { mercJob = null; clearTimeout(mercTimer); renderMercJob(null); } IMERC.st = null; loadMercAll(); }
    else { if (parJob) { parJob = null; clearTimeout(parTimer); renderParJob(null); } IPAR.st = null; loadParAll(); }
    toast(rec ? "Recursos apagados." : merc ? "Preços de mercado apagados." : "Pareceres apagados.");
  }
  // 1.189.0: o Limpar dos Recalls e dos Manuais (a mesma busca acha os dois); o link guardado na ficha fica
  // 1.190.0 (o dono: «a aba é de manuais mas o botão mostra limpar manuais e recalls, wtf? mesma coisa na aba recalls»): o
  // Limpar de cada aba apaga só o dela (so: manual ou recall)
  async function clearManuais(so) {
    const man = so === "manual";
    const ok = await confirmBox({ title: man ? "Apagar os manuais?" : "Apagar os recalls?",
      body: man ? "O link guardado na ficha de cada item fica, e dá para buscar de novo." : "Dá para buscar de novo.", ok: "Apagar", danger: true });
    if (!ok) return;
    try { await API.del(`api/manual?todos=1&so=${so}`); }
    catch (e) { fail(e); return; }
    if (manJob) { manJob = null; clearTimeout(manTimer); renderManJob(null); } // o lote parou no servidor
    IMAN.id = null; IMAN.st = null;
    loadManAll();
    toast(man ? "Manuais apagados." : "Recalls apagados.");
  }
  // Pareceres: os consumíveis, com a nota de cada um, e Avaliar consumíveis (os sem parecer, ou os escolhidos)
  const pesqParLista = () => `
    <section class="panel" id="p-par-list">
      <h2>${secIc("drop")}Consumíveis</h2>
      <div data-slot="par-list"><p class="sr-only">Carregando…</p><div class="skeleton" aria-busy="true" aria-hidden="true"><div class="skel-bar" style="width:48%"></div><div class="skel-bar" style="width:84%"></div></div></div>
    </section>`;
  function pesqPareceres() {
    return `${pesqParLista()}
    <section class="panel" id="p-par">
      <h2>${secIc("star")}Avaliar consumíveis</h2>
      <p class="lead">Nota, pontos fortes e fracos, dicas e outras opções, pelas avaliações na internet.</p>
      ${loteHtml('data-act="par-todos"', 'data-act="par-faltam"', "avalia")}
      <div data-slot="par-job"></div>
    </section>
    ${limparHtml("p-par-clear", "star", "Pareceres", "De todos os consumíveis.", "par-clear", "Apagar pareceres")}`;
  }
  // 1.165.0: Preços de mercado (venda de usados no Brasil): os itens das categorias fixas (Eletrônicos, Utilidades e Veículos)
  const pesqMercLista = () => `
    <section class="panel" id="p-merc-list">
      <h2>${secIc("wallet")}Eletrônicos, utilidades e veículos</h2>
      <div data-slot="merc-list"><p class="sr-only">Carregando…</p><div class="skeleton" aria-busy="true" aria-hidden="true"><div class="skel-bar" style="width:54%"></div><div class="skel-bar" style="width:80%"></div></div></div>
    </section>`;
  function pesqMercado() {
    return `${pesqMercLista()}
    <section class="panel" id="p-merc">
      <h2>${secIc(serpMercOn() ? "search" : "spark")}Buscar preços de mercado</h2>
      <p class="lead">${mercDe()}${serpMercOn() ? " Cada item usa de 2 a 4 buscas do SerpApi." : ""}</p>
      ${loteHtml('data-act="merc-todos"', 'data-act="merc-faltam"', "busca", !serpMercOn())}
      <div data-slot="merc-job"></div>
    </section>
    ${limparHtml("p-merc-clear", "wallet", "Preços de mercado", "De todos os itens.", "merc-clear", "Apagar preços")}`;
  }
  // 1.189.0: Recalls e Manuais (a busca com fonte): os itens com marca e modelo, Buscar e Limpar, como os Preços de mercado
  const manListaHtml = (id, icone, slot, titulo) => `
    <section class="panel" id="${id}">
      <h2>${secIc(icone)}${titulo}</h2>
      <div data-slot="${slot}"><p class="sr-only">Carregando…</p><div class="skeleton" aria-busy="true" aria-hidden="true"><div class="skel-bar" style="width:52%"></div><div class="skel-bar" style="width:84%"></div></div></div>
    </section>`;
  const pesqRecallLista = () => manListaHtml("p-recall-list", "alert", "recall-list", "Recalls dos itens");
  const pesqManLista = () => manListaHtml("p-manual-list", "book", "manual-list", "Manuais dos itens");
  const manBuscarHtml = (id, titulo, lead) => `
    <section class="panel" id="${id}">
      <h2>${secIc("spark")}${titulo}</h2>
      <p class="lead">${lead}</p>
      ${loteHtml('data-act="man-todos"', 'data-act="man-faltam"', "busca")}
      <div data-slot="man-job"></div>
    </section>`;
  const pesqRecalls = () => `${pesqRecallLista()}${manBuscarHtml("p-recall", "Buscar recalls", "Avisos de recall no Brasil, com as fontes.")}
    ${limparHtml("p-recall-clear", "alert", "Recalls", "De todos os itens.", "recall-clear", "Apagar recalls")}`;
  const pesqManuais = () => `${pesqManLista()}${manBuscarHtml("p-manual", "Buscar manuais", "O manual oficial de cada item, com as fontes.")}
    ${limparHtml("p-manual-clear", "book", "Manuais", "De todos os itens.", "man-clear", "Apagar manuais")}`;
  let newsOv = null, newsJob = null, newsTimer = null, newsNums = null;
  // o que o servidor mandou das novidades; 1.215.0: com as que ninguém leu, do Agora
  function poeNews(ov, desde) { newsOv = ov; if (ov && usaPend("novas", ov.novas, desde)) pintaAgora(); }
  async function loadNews() {
    const desde = Date.now();
    try { poeNews(await API.get("api/news"), desde); }
    catch (e) { naoCarregou(e, "news-list", "news-apps", "news-pc"); return; }
    renderNews();
    if (newsOv.job && !newsJob) { newsJob = newsOv.job.id; pollNewsAll(); }
  }
  const newsCount = (r) => ((r && r.news && r.news.novidades) || []).length;
  const newsRecall = (r) => ((r && r.news && r.news.novidades) || []).some((x) => x.tipo === "recall");
  // 1.62.0: as novidades que não estavam na conferência anterior (o servidor marca nova), para achar o que mudou
  const newsNew = (r) => ((r && r.news && r.news.novidades) || []).filter((x) => x.nova).length;
  // 1.68.0: abriu as novidades (a janela ou a ficha): o que era novo foi visto e deixa de ser novo na lista. A tela que
  // está aberta continua mostrando o Nova desta vez.
  const semNova = (r) => (r && r.news ? { ...r, news: { ...r.news, novidades: (r.news.novidades || []).map(({ nova, ...x }) => x) } } : r);
  function seenNews(alvo, r) {
    if (!newsNew(r)) return;
    API.post("api/news/visto", alvo).catch(() => {});
    novaLida(alvo); // 1.215.0: sai do Agora
    if (!newsOv) return;
    if (alvo.item) {
      const g = (newsOv.grupos || {})[alvo.item];
      for (const [id, v] of Object.entries(newsOv.itens || {})) if (id === alvo.item || (g && (newsOv.grupos || {})[id] === g)) newsOv.itens[id] = semNova(v);
    } else {
      const a = ((newsOv.apps && newsOv.apps.lista) || []).find((x) => x.pacote === alvo.pacote);
      if (a) a.res = semNova(a.res);
    }
    renderNews();
  }
  const newsSt = (r) => {
    const n = newsCount(r), k = newsNew(r);
    return !r ? "Ainda não conferido" : `${k ? `${plural(k, "nova", "novas")} de ${int(n)}` : n ? plural(n, "novidade", "novidades") : "Nada novo"} · ${whenShort(r.at)}`;
  };
  const newsPill = (r) => {
    const n = newsCount(r), k = newsNew(r);
    return newsRecall(r) ? `<span class="pill warn">Recall</span>` : k ? `<span class="pill nova" title="${plural(k, "nova", "novas")}">${int(k)}</span>` : n ? `<span class="pill">${int(n)}</span>` : "";
  };
  // a ordem: recall, com novidades novas, com novidades (já vistas), ainda não conferido, nada novo
  const newsRank = (r) => (newsRecall(r) ? 0 : newsNew(r) ? 1 : newsCount(r) ? 2 : !r ? 3 : 4);
  // uma linha por equipamento: o mesmo em vários cômodos (ou no plural) fica junto, com o nome mais curto
  // 1.73.0: Buscar também em Equipamentos e Eletrônicos (com mais de 6), como nos Apps do celular: pelo nome, pelo
  // código ou pelo cômodo, sem acento; um deixado de fora que bate abre a lista dele
  // 1.154.0 (o dono: "ele não está buscando todas as abas"): a busca de cada lista (com mais de 6) saiu;
  // o campoBusca("pesq") do alto filtra as listas de todas as abas, pelo data-busca de cada linha (o aplicarBuscas)
  const buscaDe = (items) => esc(items.map((x) => `${x.name} ${tagOf(x)} ${D.roomById.get(x.room)?.name || ""}`).join(" "));
  function newsRow(g) {
    const { it, r, items, open } = g;
    const rooms = [...new Set(items.map((x) => x.room))];
    const where = rooms.length > 1 ? plural(rooms.length, "cômodo", "cômodos") : (D.roomById.get(rooms[0])?.name || "");
    return `<li data-busca="${buscaDe(items)}"><button type="button" class="nrow${newsNew(r) ? " tem-nova" : ""}" data-act="news-open" data-id="${esc(open.id)}">
        <span class="nb"><b>${esc(it.name)}</b><span class="nm">${esc(where)} · ${esc(newsSt(r))}</span></span>
        ${newsPill(r)}${ic("chev", "sm")}</button></li>`;
  }
  function newsGroups(list, ov) {
    const res = ov.itens || {}, grp = ov.grupos || {}, by = new Map();
    for (const it of list) {
      const k = grp[it.id] || it.id;
      if (!by.has(k)) by.set(k, []);
      by.get(k).push(it);
    }
    return [...by.values()].map((items) => {
      const it = items.toSorted((a, b) => a.name.length - b.name.length || a.name.localeCompare(b.name, "pt-BR"))[0];
      const r = items.map((x) => res[x.id]).filter(Boolean).sort((a, b) => String(b.at).localeCompare(String(a.at)))[0];
      return { it, r, items, open: items.find((x) => r && res[x.id] === r) || it }; // abre o que tem o resultado mais novo
    });
  }
  function renderNews() {
    const ov = newsOv;
    const ls = $('#view [data-slot="news-list"]');
    if (!ov || !ls) return;
    const res = ov.itens || {}, tri = ov.triagem || {};
    const sortG = (a, b) => newsRank(a.r) - newsRank(b.r) || newsNew(b.r) - newsNew(a.r) || newsCount(b.r) - newsCount(a.r) || a.it.name.localeCompare(b.it.name, "pt-BR");
    // na lista: os que a IA escolheu e os já conferidos (um deixado de fora conferido sai de lá); embaixo, os deixados de fora
    const chosen = newsGroups(D.pat.filter((it) => ov.cats.includes(it.cat) && (tri[it.id] === true || res[it.id])), ov).sort(sortG);
    const vistos = chosen.filter((g) => g.r);
    newsNums = { conferidos: vistos.length, com: vistos.filter((g) => newsNew(g.r) > 0).length };
    const out = newsGroups(D.pat.filter((it) => tri[it.id] === false && !res[it.id] && ov.cats.includes(it.cat)), ov).sort(sortG);
    const appsVistos = ((ov.apps && ov.apps.lista) || []).filter((a) => a.res);
    newsNums.conferidos += appsVistos.length;
    newsNums.com += appsVistos.filter((a) => newsNew(a.res) > 0).length;
    const pcVistos = ((ov.pc && ov.pc.lista) || []).filter((a) => a.res);
    newsNums.conferidos += pcVistos.length;
    newsNums.com += pcVistos.filter((a) => newsNew(a.res) > 0).length;
    renderNewsApps();
    renderNewsPc();
    // os deixados de fora no fim, recolhidos (o padrão dos apps para o que fica de fora): abertos, ficam abertos
    // enquanto a tela está aberta (conferir um por um não fecha a lista); ao voltar à tela, recolhidos de novo
    const wasOpen = !!$(".news-out[open]", ls);
    ls.innerHTML = `${chosen.length ? `<ul class="nlist" data-resultados>${chosen.map(newsRow).join("")}</ul>`
        : `<p class="muted">${ov.pendentes ? "Toque em Os que faltam: a IA escolhe os equipamentos." : "Nenhum item em Eletrônicos."}</p>`}
      ${out.length ? `<details class="news-out"${wasOpen ? " open" : ""}><summary>${ic("chev", "sm")}${oti("archive")}Deixados de fora pela IA (${int(out.length)})</summary><ul class="nlist" data-resultados>${out.map(newsRow).join("")}</ul></details>` : ""}`;
    aplicarBuscas();
    if (!newsJob) renderNewsJob(null);
  }
  // Apps do celular (1.56.0): os que a IA (ou a pessoa) escolheu e os já conferidos, com de quem é o celular; os novos
  // entram na próxima conferência; embaixo, recolhidos, os deixados de fora (pela IA ou pela pessoa)
  const APPS_SEM_SENSOR = "Ligue o sensor Último app usado no app Home Assistant de cada celular: Configurações › Aplicativo complementar › Gerenciar sensores.";
  const APPS_NENHUM = "Nenhum app ainda: abra no celular os apps que quer acompanhar.";
  function appRow(a) {
    const r = a.res;
    return `<li data-busca="${esc(`${a.nome} ${a.pacote}`)}"><button type="button" class="nrow${newsNew(r) ? " tem-nova" : ""}" data-act="app-open" data-id="${esc(a.pacote)}">
        <span class="nb"><b>${esc(a.nome)}</b><span class="nm">${esc([joinE(a.pessoas || []), newsSt(r)].filter(Boolean).join(" · "))}</span></span>
        ${newsPill(r)}${ic("chev", "sm")}</button></li>`;
  }
  function renderNewsApps() {
    const sl = $('#view [data-slot="news-apps"]'), A = newsOv && newsOv.apps;
    if (!sl || !A) return;
    const L = A.lista || [];
    const sortA = (x, y) => newsRank(x.res) - newsRank(y.res) || newsNew(y.res) - newsNew(x.res) || newsCount(y.res) - newsCount(x.res) || x.nome.localeCompare(y.nome, "pt-BR");
    const chosen = L.filter((a) => a.conferir === true || a.res).sort(sortA);
    const novos = L.filter((a) => a.conferir == null && !a.res).length;
    if (!L.length) {
      sl.innerHTML = `<p class="muted">${A.sensores ? APPS_NENHUM : APPS_SEM_SENSOR}</p>${pcBotoes(true)}`;
      return;
    }
    sl.innerHTML = `${chosen.length ? `<ul class="nlist" data-resultados>${chosen.map(appRow).join("")}</ul>` : ""}
      ${novos ? `<p class="muted">${chosen.length ? `${plural(novos, "app novo entra", "apps novos entram")} na próxima conferência.` : "Toque em Os que faltam: a IA escolhe os apps."}</p>` : ""}
      ${!chosen.length && !novos ? `<p class="muted">Nenhum app acompanhado. Ligue os apps em Configurações › Opções › Apps detectados.</p>` : ""}${pcBotoes(true)}`;
    aplicarBuscas();
  }
  // 1.176.0 (o dono: "quero aba com apps do computador… pesquisar em lote, adicionar através de ia, adicionar manualmente"):
  // o cartão Apps do computador, ao lado do dos apps do celular: a lista (todos são conferidos pelo Todos e pelo Os que
  // faltam das Novidades), o Novo app (o nome escrito) e o Encontrar com IA (os prints); 1.191.0: os mesmos dois no celular
  const PC_NENHUM = "Nenhum app do computador ainda.";
  const pcLista = () => (newsOv && newsOv.pc && newsOv.pc.lista) || [];
  // 1.191.0 (o dono: "o conferir todos já aparece lá embaixo então esse botão pode sair, escolher quais pode sair também";
  // "essa opção de adicionar e encontrar com IA também existe no apps de celular, colocar também nele, e o Novo app não deve
  // ficar em vermelho, deixa na cor normal"): só o Novo app e o Encontrar com IA, nos dois cartões
  const pcBotoes = (cel = false) => `<div class="sec-acao dois pc-acoes"><button type="button" class="btn" data-act="${cel ? "apps-novo" : "pc-novo"}">${ic("plus")}Novo app</button>
      <button type="button" class="btn" data-act="${cel ? "apps-ia" : "pc-ia"}">${ic("spark")}Encontrar com IA</button></div>`;
  function renderNewsPc() {
    const sl = $('#view [data-slot="news-pc"]');
    if (!sl || !newsOv || !newsOv.pc) return;
    const sortA = (x, y) => newsRank(x.res) - newsRank(y.res) || newsNew(y.res) - newsNew(x.res) || newsCount(y.res) - newsCount(x.res) || x.nome.localeCompare(y.nome, "pt-BR");
    const L = pcLista().toSorted(sortA);
    sl.innerHTML = `${L.length ? `<ul class="nlist" data-resultados>${L.map(appRow).join("")}</ul>` : `<p class="muted">${PC_NENHUM}</p>`}${pcBotoes()}`;
    aplicarBuscas();
  }
  // o app de uma das duas listas, pelo pacote (no computador, pc.<nome>)
  const appDe = (id) => ((newsOv && newsOv.apps && newsOv.apps.lista) || []).find((x) => x.pacote === id) || pcLista().find((x) => x.pacote === id);
  function renderNewsJob(st) {
    const js = $('#view [data-slot="news-job"]');
    if (!js) return;
    for (const btn of $$('#view [data-act="news-all"]')) btn.disabled = !!(st && st.stage === "busy");
    if (st && st.stage === "busy") {
      js.innerHTML = loteAndando(st, "Conferindo…", "news-cancel");
      return;
    }
    if (st && st.stage === "error") { js.innerHTML = `<p class="formerr njob">${esc(st.msg)}</p>`; return; }
    // os números de agora (1.49.1): os equipamentos que estão na lista e já foram conferidos; um item apagado (ou que
    // saiu de Eletrônicos) depois de conferir não conta mais
    const u = $("#view #p-news") && newsOv && newsOv.ultima, c = newsNums; // o Conferido é das Novidades (não da aba Recursos)
    js.innerHTML = u ? `<p class="muted njob">Conferido ${esc(whenShort(u.at))}: ${c && c.conferidos ? `${int(c.com)} de ${int(c.conferidos)} com novidades novas` : "nada para conferir agora"}.</p>` : "";
  }
  let newsSo = "";
  async function startNewsAll(so = "", itens = null, todos = false) {
    newsSo = so;
    try { const r = await API.post("api/news/all", { so, ...(itens ? { itens } : {}), ...(todos ? { todos: true } : {}) }); newsJob = r.id; renderNewsJob({ stage: "busy", msg: "Começando…" }); pollNewsAll(); }
    catch (e) { fail(e); }
  }
  async function pollNewsAll() {
    clearTimeout(newsTimer);
    if (!newsJob) return;
    let st;
    try { st = await API.get(`api/news/${newsJob}`); }
    catch (e) { newsJob = null; renderNewsJob({ stage: "error", msg: e.message }); return; }
    if (st.stage === "busy") {
      renderNewsJob(st);
      if ($('#view [data-slot="news-job"]')) newsTimer = setTimeout(pollNewsAll, 1500); else newsJob = null; // saiu da aba: segue no servidor
      return;
    }
    API.del(`api/news/${newsJob}`).catch(() => {});
    newsJob = null;
    renderNewsJob(null); // os botões voltam (na aba Recursos não há a lista das novidades, que fazia isso)
    const sm = st.summary || {};
    const rec = sm.recursos ? ` Recursos de ${plural(sm.recursos, "eletrônico", "eletrônicos")}.` : "";
    if (st.stage === "done") toast(sm.conferidos ? `Conferidos ${int(sm.conferidos)}: ${int(sm.novos || 0)} com novidades novas.${rec}` : rec ? rec.trim() : newsSo === "recursos" ? "Todos os eletrônicos já têm os recursos." : "Tudo conferido nos últimos 7 dias.");
    loadRecAll();
    if (newsOn()) await loadNews();
    if (st.stage === "error") renderNewsJob(st);
  }
  // -- Novidades › Eletrônicos (1.65.0): os recursos de cada eletrônico (o mesmo em vários cômodos numa linha só); um
  // toque abre os recursos, como na ficha. Conferir novidades › Só eletrônicos (1.68.0) busca os que ainda não têm
  let recOv = null;
  async function loadRecAll() {
    if (!aiOn()) return;
    try { recOv = await API.get("api/recursos/todos"); }
    catch (e) { naoCarregou(e, "rec-list"); return; }
    renderRecAll();
    if (recOv.job && !newsJob && $('#view [data-slot="news-job"]')) { newsJob = recOv.job.id; newsSo = recOv.job.so || ""; pollNewsAll(); } // uma busca andando: acompanha
  }
  function recGroups() {
    const res = (recOv && recOv.itens) || {}, grp = (recOv && recOv.grupos) || {}, by = new Map();
    for (const it of D.pat.filter((x) => x.id in res)) {
      const k = grp[it.id] || it.id;
      if (!by.has(k)) by.set(k, []);
      by.get(k).push(it);
    }
    return [...by.values()].map((items) => {
      const it = items.toSorted((a, b) => a.name.length - b.name.length || a.name.localeCompare(b.name, "pt-BR"))[0];
      const r = items.map((x) => res[x.id]).filter(Boolean).sort((a, b) => String(b.at).localeCompare(String(a.at)))[0] || null;
      return { it, r, items, open: items.find((x) => r && res[x.id] === r) || it };
    });
  }
  function renderRecAll() {
    const sl = $('#view [data-slot="rec-list"]');
    if (!sl || !recOv) return;
    const gs = recGroups().sort((a, b) => Number(!a.r) - Number(!b.r) || a.it.name.localeCompare(b.it.name, "pt-BR"));
    sl.innerHTML = gs.length ? `<ul class="nlist" data-resultados>${gs.map(({ r, items, it, open }) => {
      const rooms = [...new Set(items.map((x) => x.room))];
      const where = rooms.length > 1 ? plural(rooms.length, "cômodo", "cômodos") : (D.roomById.get(rooms[0])?.name || "");
      const st = r ? `${plural(r.n, "recurso", "recursos")} · ${whenShort(r.at)}` : "Ainda não buscado";
      return `<li data-busca="${buscaDe(items)}"><button type="button" class="nrow" data-act="rec-open" data-id="${esc(open.id)}">
        <span class="nb"><b>${esc(it.name)}</b><span class="nm">${esc(where)} · ${esc(st)}</span></span>
        ${r ? `<span class="pill">${int(r.n)}</span>` : ""}${ic("chev", "sm")}</button></li>`;
    }).join("")}</ul>` : `<p class="muted">Nenhum item em Eletrônicos.</p>`;
    aplicarBuscas();
  }
  // 1.191.0: os Todos das abas (no lugar do Escolher quais): a mesma lista, toda
  function newsTodos(so) {
    if (so !== "recursos") { startNewsAll(so, null, true); return; }
    const gs = recOv ? recGroups() : [];
    if (!gs.length) { toast("Nenhum item em Eletrônicos."); return; }
    startNewsAll("recursos", gs.map((g) => g.open.id));
  }
  function parTodos() {
    const res = (parOv && parOv.itens) || {}, ids = D.consItems.filter((it) => it.id in res).map((it) => it.id);
    if (!ids.length) { toast("Nenhum consumível ainda."); return; }
    startParLote(ids);
  }
  function mercTodos() {
    const gs = mercOv ? mercGroups() : [];
    if (!gs.length) { toast("Nenhum item em Eletrônicos, Utilidades ou Veículos."); return; }
    startMercLote(gs.map((g) => g.open.id));
  }
  function manTodos() {
    const gs = manOv ? manGroups() : [];
    if (!gs.length) { toast("Nenhum item com marca e modelo. Escreva os dois no Editar do item."); return; }
    startManLote(gs.map((g) => g.it.id));
  }
  // a janela dos recursos de um eletrônico: o guardado, sem chamar a IA; sem nada guardado, busca
  function openRec(it) {
    if (!aiOn()) { toast("A IA está desligada. Para usar, ligue em Mais › Configurações › Integrações."); return; }
    let job = null, timer = null, gen = 0;
    const entry = openDialog({
      cls: "modal", label: "Recursos",
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("sliders", "Recursos")}</h2><button type="button" class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <div class="dlg-b"><p class="news-of">${esc(it.name)}</p><div data-slot="rec" aria-live="polite"></div></div>
        ${pePesq()}</div>`,
      onClose: () => { gen++; clearTimeout(timer); if (job) API.del(`api/recursos/${job}`).catch(() => {}); job = null; },
    });
    const dlg = entry.dlg, slot = $('[data-slot="rec"]', dlg), again = $("[data-again]", dlg), apagar = $("[data-apagar]", dlg);
    const show = (html, done, tem = false) => { slot.innerHTML = html; again.hidden = !done; apagar.hidden = !tem; };
    const render = (r) => show(`<ul class="rec-list">${(r.recursos || []).map((x) => `<li><b>${esc(x.nome)}</b>${x.detalhe ? `<span>${esc(x.detalhe)}</span>` : ""}</li>`).join("")}</ul>
      ${fontesHtml(r.fonte ? [{ url: r.fonte, site: r.site }] : [])}`, true, !!(r.recursos || []).length);
    async function poll(my) {
      let st;
      try { st = await API.get(`api/recursos/${job}`); }
      catch (e) { if (my === gen) show(`<p class="formerr">${esc(e.message)}</p>`, true); return; }
      if (my !== gen) return;
      if (st.stage === "busy") { timer = setTimeout(() => poll(my), 1200); return; }
      API.del(`api/recursos/${job}`).catch(() => {});
      job = null;
      if (st.stage === "error") { show(`<p class="formerr">${esc(st.msg)}</p>`, true); return; }
      render(st.rec || {});
      loadRecAll();
    }
    async function start() {
      const my = ++gen;
      show(`<div class="wbusy"><span class="spin"></span><p><b>Procurando os recursos…</b><span>Pode levar até um minuto.</span></p></div>`, false);
      try { job = (await API.post("api/recursos", { item: it.id })).id; }
      catch (e) { if (my === gen) show(`<p class="formerr">${esc(e.message)}</p>`, true); return; }
      poll(my);
    }
    dlg.addEventListener("click", async (e) => {
      if (e.target.closest("[data-x]")) { requestClose(entry, { force: true }); return; } // 1.108.1: o X fechava só pelo Voltar
      if (e.target.closest("[data-again]")) start();
      if (e.target.closest("[data-apagar]") && await dismissRec(it)) show(`<p class="muted">Recursos apagados.</p>`, true);
      if (e.target.closest("[data-item]")) { finalizeThen(entry, () => nav(`#/i/${encodeURIComponent(it.id)}`)); return; } // a ficha; o Voltar volta para as Pesquisas da IA
    });
    dlg.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && e.target && e.target.matches("[data-merc-val]")) {
        e.preventDefault();
        const btn = $("[data-act='merc-usar']", slot);
        if (btn) btn.click();
      }
    });
    const my0 = gen;
    API.get(`api/recursos?item=${encodeURIComponent(it.id)}`).then((r) => { if (my0 === gen) { if (r && r.recursos && r.recursos.length) render(r); else start(); } }).catch(() => { if (my0 === gen) start(); });
  }
  // -- Pesquisas da IA › Pareceres (1.107.0): os consumíveis com a nota de cada um (os avaliados primeiro); um toque abre o
  // parecer (sem ele, avalia). Avaliar consumíveis: os que ainda não têm, ou os escolhidos, um por um, com o Parar.
  let parOv = null, parJob = null, parTimer = null, parFeitos = -1;
  const notaTxt = (n) => String(n).replace(".", ",");
  async function loadParAll() {
    if (!aiOn() || !consOn()) return;
    try { parOv = await API.get("api/parecer/todos"); }
    catch (e) { naoCarregou(e, "par-list"); return; }
    renderParAll();
    if (parOv.job && !parJob) { parJob = parOv.job.id; pollParLote(); }
    else if (!parJob) renderParJob(null);
  }
  function renderParAll() {
    const sl = $('#view [data-slot="par-list"]');
    if (!sl || !parOv) return;
    const res = parOv.itens || {};
    const its = D.consItems.filter((it) => it.id in res).sort((a, b) => Number(!res[a.id]) - Number(!res[b.id]) || a.name.localeCompare(b.name, "pt-BR"));
    const linha = (it) => {
      const r = res[it.id];
      return `<li data-busca="${esc(`${it.name} ${CCAT[it.cat] || ""} ${usadoEm(it).map((x) => x.name).join(" ")}`)}"><button type="button" class="nrow" data-act="par-open" data-id="${esc(it.id)}">
        <span class="nb"><b>${esc(it.name)}</b><span class="nm">${esc(CCAT[it.cat] || "Outros")} · ${esc(r ? `Avaliado ${whenShort(r.at)}` : "Ainda não avaliado")}</span></span>
        ${r && r.nota ? `<span class="pill par-pill" aria-label="Nota ${notaTxt(r.nota)}">${ic("star", "sm")}${notaTxt(r.nota)}</span>` : ""}${ic("chev", "sm")}</button></li>`;
    };
    // 1.157.0 (o dono: "os produtos avaliados devem ir para arquivados também (não remover a avaliação, que vai servir pro
    // futuro para nós)"): os arquivados com parecer, no fim, recolhidos; o parecer abre como o dos outros
    const arq = D.arqItems.filter((it) => res[it.id]).sort((a, b) => a.name.localeCompare(b.name, "pt-BR"));
    sl.innerHTML = (its.length ? `<ul class="nlist" data-resultados>${its.map(linha).join("")}</ul>` : `<p class="muted">Nenhum consumível ainda.</p>`)
      + (arq.length ? `<details class="news-out par-arq"${document.querySelector(".par-arq[open]") ? " open" : ""}><summary>${ic("chev", "sm")}${oti("archive")}Arquivados (${int(arq.length)})</summary>
        <ul class="nlist" data-resultados>${arq.map(linha).join("")}</ul></details>` : "");
    aplicarBuscas();
  }
  function renderParJob(st) {
    const js = $('#view [data-slot="par-job"]');
    if (!js) return;
    for (const b of $$('#view [data-act="par-faltam"], #view [data-act="par-todos"]')) b.disabled = !!(st && st.stage === "busy");
    if (st && st.stage === "busy") {
      js.innerHTML = loteAndando(st, "Avaliando…", "par-cancel");
      return;
    }
    js.innerHTML = st && st.stage === "error" ? `<p class="formerr njob">${esc(st.msg)}</p>` : "";
  }
  async function startParLote(itens) {
    try { parJob = (await API.post("api/parecer/lote", itens ? { itens } : {})).id; parFeitos = -1; renderParJob({ stage: "busy", msg: "Começando…" }); pollParLote(); }
    catch (e) { fail(e); }
  }
  async function pollParLote() {
    clearTimeout(parTimer);
    if (!parJob) return;
    let st;
    try { st = await API.get(`api/parecer/${parJob}`); }
    catch (e) { parJob = null; renderParJob({ stage: "error", msg: e.message }); return; }
    if (st.stage === "busy") {
      renderParJob(st);
      if (!$('#view [data-slot="par-job"]')) { parJob = null; return; } // saiu da aba: segue no servidor
      const f = (st.progress || {}).feitos;
      if (f !== parFeitos) { parFeitos = f; if (f > 0) API.get("api/parecer/todos").then((r) => { parOv = { ...r, job: null }; renderParAll(); }).catch(() => {}); } // o que já foi avaliado aparece na lista
      parTimer = setTimeout(pollParLote, 1500);
      return;
    }
    API.del(`api/parecer/${parJob}`).catch(() => {});
    parJob = null;
    const sm = st.summary || {};
    if (st.stage === "done") toast(sm.avaliados ? `${plural(sm.avaliados, "consumível avaliado", "consumíveis avaliados")}${sm.erros ? `; ${plural(sm.erros, "não deu", "não deram")}` : ""}.` : "Nenhum consumível avaliado.");
    await loadParAll();
    if (st.stage === "error") renderParJob(st);
  }
  async function cancelParLote() {
    if (!parJob) return;
    const j = parJob;
    parJob = null;
    clearTimeout(parTimer);
    await API.del(`api/parecer/${j}`).catch(() => {});
    toast("Avaliação parada. Os já avaliados ficaram salvos.");
    loadParAll();
  }
  // a janela do parecer de um consumível: o guardado, sem chamar a IA; sem nada guardado, avalia
  function openPar(it) {
    if (!aiOn()) { toast("A IA está desligada. Para usar, ligue em Mais › Configurações › Integrações."); return; }
    let job = null, timer = null, gen = 0;
    const entry = openDialog({
      cls: "modal", label: "Parecer da IA",
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("star", "Parecer da IA")}</h2><button type="button" class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <div class="dlg-b"><p class="news-of">${esc(it.name)}</p><div data-slot="par" aria-live="polite"></div></div>
        ${pePesq()}</div>`,
      onClose: () => { gen++; clearTimeout(timer); if (job) API.del(`api/parecer/${job}`).catch(() => {}); job = null; },
    });
    const dlg = entry.dlg, slot = $('[data-slot="par"]', dlg), again = $("[data-again]", dlg), apagar = $("[data-apagar]", dlg);
    const show = (html, done, tem = false) => { slot.innerHTML = html; again.hidden = !done; apagar.hidden = !tem; };
    async function poll(my) {
      let st;
      try { st = await API.get(`api/parecer/${job}`); }
      catch (e) { if (my === gen) show(`<p class="formerr">${esc(e.message)}</p>`, true); return; }
      if (my !== gen) return;
      if (st.stage === "busy") { timer = setTimeout(() => poll(my), 1200); return; }
      API.del(`api/parecer/${job}`).catch(() => {});
      job = null;
      if (st.stage === "error") { show(`<p class="formerr">${esc(st.msg)}</p>`, true); return; }
      show(parBody(st.parecer || {}), true, true);
      loadParAll();
    }
    async function start() {
      const my = ++gen;
      show(`<div class="wbusy"><span class="spin"></span><p><b>Avaliando…</b><span>Pode levar até um minuto.</span></p></div>`, false);
      try { job = (await API.post("api/parecer", { item: it.id })).id; }
      catch (e) { if (my === gen) show(`<p class="formerr">${esc(e.message)}</p>`, true); return; }
      poll(my);
    }
    dlg.addEventListener("click", async (e) => {
      if (e.target.closest("[data-x]")) { requestClose(entry, { force: true }); return; }
      if (e.target.closest("[data-again]")) start();
      if (e.target.closest("[data-apagar]") && await dismissPar(it)) show(`<p class="muted">Parecer apagado.</p>`, true);
      if (e.target.closest("[data-item]")) { finalizeThen(entry, () => nav(`#/i/${encodeURIComponent(it.id)}`)); return; } // a ficha; o Voltar volta para as Pesquisas da IA
    });
    dlg.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && e.target && e.target.matches("[data-merc-val]")) {
        e.preventDefault();
        const btn = $("[data-act='merc-usar']", slot);
        if (btn) btn.click();
      }
    });
    const my0 = gen;
    API.get(`api/parecer?item=${encodeURIComponent(it.id)}`).then((r) => { if (my0 === gen) { if (r && (r.resumo || (r.fortes || []).length)) show(parBody(r), true, true); else start(); } }).catch(() => { if (my0 === gen) start(); });
  }
  // 1.107.0 (o dono: "todos esses caras que a gente buscou da IA, ele tem que ter uma opção para poder apagar"): Apagar os
  // recursos e o parecer, na ficha e nas janelas das Pesquisas da IA, como as novidades
  async function dismissRec(it) {
    const ok = await confirmBox({ title: "Apagar os recursos?", body: "Dá para buscar de novo quando quiser.", ok: "Apagar", danger: true });
    if (!ok) return false;
    try { await API.del(`api/recursos?item=${encodeURIComponent(it.id)}`); }
    catch (e) { fail(e); return false; }
    if (IREC.id === it.id) { IREC.st = null; paintItemRec(); }
    if (recOv) loadRecAll();
    toast("Recursos apagados.");
    return true;
  }
  async function dismissPar(it) {
    const ok = await confirmBox({ title: "Apagar o parecer?", body: "Dá para buscar de novo quando quiser.", ok: "Apagar", danger: true });
    if (!ok) return false;
    try { await API.del(`api/parecer?item=${encodeURIComponent(it.id)}`); }
    catch (e) { fail(e); return false; }
    if (IPAR.id === it.id) { IPAR.st = null; paintItemPar(); }
    if (parOv && parOv.itens && it.id in parOv.itens) { parOv.itens[it.id] = null; renderParAll(); }
    toast("Parecer apagado.");
    return true;
  }
  // -- Pesquisas da IA › Preços de mercado (1.165.0): preço médio de venda de usados no Brasil (Eletrônicos, Utilidades e Veículos)
  let mercOv = null, mercJob = null, mercTimer = null, mercFeitos = -1;
  async function loadMercAll() {
    if (!(aiOn() || serpMercOn()) || !(itensOn() || bensOn())) return;
    try { mercOv = await API.get("api/mercado/todos"); }
    catch (e) { naoCarregou(e, "merc-list"); return; }
    renderMercAll();
    if (mercOv.job && !mercJob) { mercJob = mercOv.job.id; pollMercLote(); }
    else if (!mercJob) renderMercJob(null);
  }
  function mercGroups() {
    const res = (mercOv && mercOv.itens) || {}, grp = (mercOv && mercOv.grupos) || {}, by = new Map();
    for (const it of D.pat.filter((x) => x.id in res)) {
      const k = grp[it.id] || it.id;
      if (!by.has(k)) by.set(k, []);
      by.get(k).push(it);
    }
    return [...by.values()].map((items) => {
      const it = items.toSorted((a, b) => a.name.length - b.name.length || a.name.localeCompare(b.name, "pt-BR"))[0];
      const r = items.map((x) => res[x.id]).filter(Boolean).sort((a, b) => String(b.at).localeCompare(String(a.at)))[0] || null;
      return { it, r, items, open: items.find((x) => r && res[x.id] === r) || it };
    });
  }
  function renderMercAll() {
    const sl = $('#view [data-slot="merc-list"]');
    if (!sl || !mercOv) return;
    const gs = mercGroups().sort((a, b) => Number(!a.r) - Number(!b.r) || a.it.name.localeCompare(b.it.name, "pt-BR"));
    sl.innerHTML = gs.length ? `<ul class="nlist" data-resultados>${gs.map(({ r, items, it, open }) => {
      const rooms = [...new Set(items.map((x) => x.room))];
      const where = rooms.length > 1 ? plural(rooms.length, "cômodo", "cômodos") : (D.roomById.get(rooms[0])?.name || "");
      const st = r ? `Usado · ${whenShort(r.at)}` : "Ainda não pesquisado";
      return `<li data-busca="${buscaDe(items)}"><button type="button" class="nrow" data-act="merc-open" data-id="${esc(open.id)}">
        <span class="nb"><b>${esc(it.name)}</b><span class="nm">${esc(where)} · ${esc(st)}</span></span>
        ${r && r.preco_medio ? `<span class="pill">${esc(money(r.preco_medio))}</span>` : ""}${ic("chev", "sm")}</button></li>`;
    }).join("")}</ul>` : `<p class="muted">Nenhum item em Eletrônicos, Utilidades ou Veículos.</p>`;
    aplicarBuscas();
  }
  function renderMercJob(st) {
    const js = $('#view [data-slot="merc-job"]');
    if (!js) return;
    for (const b of $$('#view [data-act="merc-faltam"], #view [data-act="merc-todos"]')) b.disabled = !!(st && st.stage === "busy");
    if (st && st.stage === "busy") {
      js.innerHTML = loteAndando(st, "Pesquisando…", "merc-cancel");
      return;
    }
    js.innerHTML = st && st.stage === "error" ? `<p class="formerr njob">${esc(st.msg)}</p>` : "";
  }
  async function startMercLote(itens) {
    try { mercJob = (await API.post("api/mercado/lote", itens ? { itens } : {})).id; mercFeitos = -1; renderMercJob({ stage: "busy", msg: "Começando…" }); pollMercLote(); }
    catch (e) { fail(e); }
  }
  async function pollMercLote() {
    clearTimeout(mercTimer);
    if (!mercJob) return;
    let st;
    try { st = await API.get(`api/mercado/${mercJob}`); }
    catch (e) { mercJob = null; renderMercJob({ stage: "error", msg: e.message }); return; }
    if (st.stage === "busy") {
      renderMercJob(st);
      if (!$('#view [data-slot="merc-job"]')) { mercJob = null; return; }
      const f = (st.progress || {}).feitos;
      if (f !== mercFeitos) { mercFeitos = f; if (f > 0) API.get("api/mercado/todos").then((r) => { mercOv = { ...r, job: null }; renderMercAll(); }).catch(() => {}); }
      mercTimer = setTimeout(pollMercLote, 1500);
      return;
    }
    API.del(`api/mercado/${mercJob}`).catch(() => {});
    mercJob = null;
    const sm = st.summary || {};
    if (st.stage === "done") toast(sm.pesquisados ? `${plural(sm.pesquisados, "item pesquisado", "itens pesquisados")}${sm.erros ? `; ${plural(sm.erros, "não deu", "não deram")}` : ""}.` : "Nenhum item pesquisado.");
    await loadMercAll();
    if (st.stage === "error") renderMercJob(st);
  }
  async function cancelMercLote() {
    if (!mercJob) return;
    const j = mercJob;
    mercJob = null;
    clearTimeout(mercTimer);
    await API.del(`api/mercado/${j}`).catch(() => {});
    toast("Pesquisa parada. Os já pesquisados ficaram salvos.");
    loadMercAll();
  }
  function openMerc(it) {
    if (!(aiOn() || serpMercOn())) { toast("Ligue a IA ou o SerpApi em Mais › Configurações › Integrações."); return; }
    let job = null, timer = null, gen = 0, atual = null;
    const entry = openDialog({
      cls: "modal", label: "Preço de mercado",
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("wallet", "Preço de mercado")}</h2><button type="button" class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <div class="dlg-b"><p class="news-of">${esc(it.name)}</p><div data-slot="merc" aria-live="polite"></div></div>
        ${pePesq()}</div>`,
      onClose: () => { gen++; clearTimeout(timer); if (job) API.del(`api/mercado/${job}`).catch(() => {}); job = null; },
    });
    const dlg = entry.dlg, slot = $('[data-slot="merc"]', dlg), again = $("[data-again]", dlg), apagar = $("[data-apagar]", dlg);
    const show = (html, done, tem = false) => { slot.innerHTML = html; again.hidden = !done; apagar.hidden = !tem; };
    const pintar = (m) => { atual = m; const cur = D.itemById.get(it.id) || it; show(mercBody(m || {}, cur), true, !!(m && m.preco_medio)); };
    async function poll(my) {
      let st;
      try { st = await API.get(`api/mercado/${job}`); }
      catch (e) { if (my === gen) show(`<p class="formerr">${esc(e.message)}</p>`, true); return; }
      if (my !== gen) return;
      if (st.stage === "busy") { timer = setTimeout(() => poll(my), 1200); return; }
      API.del(`api/mercado/${job}`).catch(() => {});
      job = null;
      if (st.stage === "error") { show(`<p class="formerr">${esc(st.msg)}</p>`, true); return; }
      pintar(st.mercado || {});
      loadMercAll();
    }
    async function start() {
      const my = ++gen;
      show(`<div class="wbusy"><span class="spin"></span><p><b>Pesquisando preço de mercado…</b><span>Pode levar até um minuto.</span></p></div>`, false);
      try { job = (await API.post("api/mercado", { item: it.id })).id; }
      catch (e) { if (my === gen) show(`<p class="formerr">${esc(e.message)}</p>`, true); return; }
      poll(my);
    }
    dlg.addEventListener("click", async (e) => {
      if (e.target.closest("[data-x]")) { requestClose(entry, { force: true }); return; }
      if (e.target.closest("[data-again]")) start();
      if (e.target.closest("[data-apagar]") && await dismissMerc(it)) { atual = null; show(`<p class="muted">Preço de mercado apagado.</p>`, true); }
      if (e.target.closest("[data-act='merc-usar']")) {
        const cur = D.itemById.get(it.id) || it;
        const inp = $("[data-merc-val]", slot);
        const v = inp ? parseMercValor(inp.value) : (atual && atual.preco_medio);
        if (!v) { toast("Digite um valor maior que zero."); if (inp) inp.focus(); return; }
        await usarMerc(cur, v);
        pintar(atual);
        return;
      }
      if (e.target.closest("[data-item]")) { finalizeThen(entry, () => nav(`#/i/${encodeURIComponent(it.id)}`)); return; }
    });
    dlg.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && e.target && e.target.matches("[data-merc-val]")) {
        e.preventDefault();
        const btn = $("[data-act='merc-usar']", slot);
        if (btn) btn.click();
      }
    });
    const my0 = gen;
    API.get(`api/mercado?item=${encodeURIComponent(it.id)}`).then((r) => { if (my0 === gen) { if (r && r.preco_medio) pintar(r); else start(); } }).catch(() => { if (my0 === gen) start(); });
  }
  async function dismissMerc(it) {
    const ok = await confirmBox({ title: "Apagar o preço de mercado?", body: "Dá para buscar de novo quando quiser.", ok: "Apagar", danger: true });
    if (!ok) return false;
    try { await API.del(`api/mercado?item=${encodeURIComponent(it.id)}`); }
    catch (e) { fail(e); return false; }
    if (IMERC.id === it.id) { IMERC.st = null; paintItemMerc(); }
    if (mercOv) loadMercAll();
    toast("Preço de mercado apagado.");
    return true;
  }
  // -- Pesquisas da IA › Recalls e Manuais (1.189.0; o dono: «Ter aqui também os recalls e manuais com opção de buscar
  // apagar, buscar os que faltam.. enfim igual as outras abas»): como os Preços de mercado. Os itens da casa e os bens com
  // marca e modelo, um por marca e modelo; a mesma busca com fonte acha o manual e o recall, então as duas abas usam a mesma
  // lista (manOv), o mesmo lote (manJob) e o mesmo Limpar; cada aba mostra o seu lado da resposta.
  let manOv = null, manJob = null, manTimer = null, manFeitos = -1;
  async function loadManAll() {
    if (!manPesqOn()) return;
    try { manOv = await API.get("api/manual/todos"); }
    catch (e) { naoCarregou(e, "recall-list", "manual-list"); return; }
    renderManAll();
    if (manOv.job && !manJob) { manJob = manOv.job.id; pollManLote(); }
    else if (!manJob) renderManJob(null);
  }
  function manGroups() {
    const res = (manOv && manOv.itens) || {}, grp = (manOv && manOv.grupos) || {}, by = new Map();
    for (const it of D.pat.filter((x) => x.id in res)) {
      const k = grp[it.id] || it.id;
      if (!by.has(k)) by.set(k, []);
      by.get(k).push(it);
    }
    return [...by.values()].map((items) => {
      const it = items.toSorted((a, b) => a.name.length - b.name.length || a.name.localeCompare(b.name, "pt-BR"))[0];
      return { it, r: res[it.id] || null, items, naFicha: items.some((x) => x.manual) };
    });
  }
  const MAN_VAZIA = `<p class="muted">Nenhum item com marca e modelo. Escreva os dois no Editar do item.</p>`;
  const manOnde = (items) => { const rooms = [...new Set(items.map((x) => x.room))]; return rooms.length > 1 ? plural(rooms.length, "cômodo", "cômodos") : (D.roomById.get(rooms[0])?.name || ""); };
  const manLinha = (g, st, pill) => `<li data-busca="${buscaDe(g.items)}"><button type="button" class="nrow" data-act="man-open" data-id="${esc(g.it.id)}">
        <span class="nb"><b>${esc(g.it.name)}</b><span class="nm">${esc(manOnde(g.items))} · ${esc(st)}</span></span>${pill}${ic("chev", "sm")}</button></li>`;
  function renderManAll() {
    if (!manOv) return;
    const gs = manGroups(), nome = (a, b) => a.it.name.localeCompare(b.it.name, "pt-BR");
    const rec = $('#view [data-slot="recall-list"]');
    if (rec) {
      // o recall primeiro, depois os buscados, e por último os que faltam
      // 1.190.0: a parte apagada pelo Limpar da aba volta a faltar
      const feito = (g) => !!g.r && !(g.r.limpo || []).includes("recall");
      const ordem = (g) => (!feito(g) ? 2 : g.r.recall && g.r.recall.ha ? 0 : 1);
      rec.innerHTML = gs.length ? `<ul class="nlist" data-resultados>${gs.toSorted((a, b) => ordem(a) - ordem(b) || nome(a, b)).map((g) => {
        const ha = feito(g) && g.r.recall ? g.r.recall.ha : null;
        const st = !feito(g) ? "Ainda não buscado" : `${ha ? "Recall" : ha === false ? "Sem recall" : "Sem informação"} · ${whenShort(g.r.em)}`;
        return manLinha(g, st, ha ? `<span class="pill warn">Recall</span>` : "");
      }).join("")}</ul>` : MAN_VAZIA;
    }
    const man = $('#view [data-slot="manual-list"]');
    if (man) {
      const feito = (g) => !!g.r && !(g.r.limpo || []).includes("manual");
      const ordem = (g) => (!feito(g) ? 2 : g.r.manual ? 0 : 1);
      man.innerHTML = gs.length ? `<ul class="nlist" data-resultados>${gs.toSorted((a, b) => ordem(a) - ordem(b) || nome(a, b)).map((g) => {
        const st = !feito(g) ? "Ainda não buscado" : `${g.r.manual ? "Manual achado" : "Sem manual"} · ${whenShort(g.r.em)}`;
        return manLinha(g, st, g.naFicha ? `<span class="pill">Guardado na ficha</span>` : "");
      }).join("")}</ul>` : MAN_VAZIA;
    }
    aplicarBuscas();
  }
  function renderManJob(st) {
    const slots = $$('#view [data-slot="man-job"]');
    for (const b of $$('#view [data-act="man-faltam"], #view [data-act="man-todos"]')) b.disabled = !!(st && st.stage === "busy");
    let html = st && st.stage === "error" ? `<p class="formerr njob">${esc(st.msg)}</p>` : "";
    if (st && st.stage === "busy") html = loteAndando(st, "Buscando…", "man-cancel");
    for (const js of slots) js.innerHTML = html;
  }
  async function startManLote(itens) {
    try { manJob = (await API.post("api/manual/lote", itens ? { itens } : {})).id; manFeitos = -1; renderManJob({ stage: "busy", msg: "Começando…" }); pollManLote(); }
    catch (e) { fail(e); }
  }
  async function pollManLote() {
    clearTimeout(manTimer);
    if (!manJob) return;
    let st;
    try { st = await API.get(`api/manual/${manJob}`); }
    catch (e) { manJob = null; renderManJob({ stage: "error", msg: e.message }); return; }
    if (st.stage === "busy") {
      renderManJob(st);
      if (!$('#view [data-slot="man-job"]')) { manJob = null; return; }
      const f = (st.progress || {}).feitos;
      if (f !== manFeitos) { manFeitos = f; if (f > 0) API.get("api/manual/todos").then((r) => { manOv = { ...r, job: null }; renderManAll(); }).catch(() => {}); }
      manTimer = setTimeout(pollManLote, 1500);
      return;
    }
    API.del(`api/manual/${manJob}`).catch(() => {});
    manJob = null;
    const sm = st.summary || {};
    if (st.stage === "done") toast(sm.buscados ? `${plural(sm.buscados, "item buscado", "itens buscados")}${sm.erros ? `; ${plural(sm.erros, "não deu", "não deram")}` : ""}.` : "Nenhum item buscado.");
    await loadManAll();
    if (st.stage === "error") renderManJob(st);
  }
  async function cancelManLote() {
    if (!manJob) return;
    const j = manJob;
    manJob = null;
    clearTimeout(manTimer);
    await API.del(`api/manual/${j}`).catch(() => {});
    toast("Busca parada. Os já buscados ficaram salvos.");
    loadManAll();
  }
  // a janela de um item: a mesma resposta da ficha (manualCorpo), com Buscar de novo, Apagar e Ver item
  function openManual(it) {
    if (!buscaOn()) { toast("A busca com fonte está desligada. Ligue em Mais › Configurações › Integrações › Manual e recall."); return; }
    let gen = 0, atual = null;
    const entry = openDialog({
      cls: "modal", label: "Manual e recall",
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("book", "Manual e recall")}</h2><button type="button" class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <div class="dlg-b"><p class="news-of">${esc(it.name)}</p><div class="iman" data-slot="man" aria-live="polite"></div></div>
        ${pePesq()}</div>`,
      onClose: () => { gen++; },
    });
    const dlg = entry.dlg, slot = $('[data-slot="man"]', dlg), again = $("[data-again]", dlg), apagar = $("[data-apagar]", dlg);
    const show = (html, done, tem = false) => { slot.innerHTML = html; again.hidden = !done; apagar.hidden = !tem; };
    const pintar = (st) => { atual = st; show(manualCorpo(D.itemById.get(it.id) || it, st), true, true); };
    async function start() {
      const my = ++gen;
      show(`<div class="wbusy"><span class="spin"></span><p><b>Procurando o manual e os recalls…</b><span>Pode levar até um minuto.</span></p></div>`, false);
      let st;
      try { st = await API.post("api/manual", { item: it.id, de_novo: true }); }
      catch (e) { if (my === gen) show(`<p class="formerr">${esc(e.message)}</p>`, true); return; }
      if (my !== gen) return;
      if (IMAN.id === it.id) IMAN.st = st;
      pintar(st);
      loadManAll();
    }
    dlg.addEventListener("click", async (e) => {
      if (e.target.closest("[data-x]")) { requestClose(entry, { force: true }); return; }
      if (e.target.closest("[data-again]")) start();
      if (e.target.closest("[data-apagar]") && await apagarManual(it)) { atual = null; show(`<p class="muted">Manual e recall apagados.</p>`, true); }
      if (e.target.closest("[data-act='item-manual-guardar']")) { if (atual && atual.r && atual.r.manual && await guardarManual(it, false, atual.r.manual)) { pintar(atual); renderManAll(); } return; }
      if (e.target.closest("[data-item]")) { finalizeThen(entry, () => nav(`#/i/${encodeURIComponent(it.id)}`)); return; }
    });
    dlg.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && e.target && e.target.matches("[data-merc-val]")) {
        e.preventDefault();
        const btn = $("[data-act='merc-usar']", slot);
        if (btn) btn.click();
      }
    });
    const my0 = gen;
    API.get(`api/manual?item=${encodeURIComponent(it.id)}`).then((r) => { if (my0 === gen) { if (r && r.r) pintar(r); else start(); } }).catch(() => { if (my0 === gen) start(); });
  }
  async function apagarManual(it) {
    const ok = await confirmBox({ title: "Apagar o manual e o recall?", body: "O link guardado na ficha fica, e dá para buscar de novo.", ok: "Apagar", danger: true });
    if (!ok) return false;
    try { await API.del(`api/manual?item=${encodeURIComponent(it.id)}`); }
    catch (e) { fail(e); return false; }
    IMAN.id = null; IMAN.st = null; // a ficha busca de novo a guardada (os itens da mesma marca e modelo também)
    if (manOv) loadManAll();
    toast("Manual e recall apagados.");
    return true;
  }
  // 1.64.0: Limpar todas, só as dos equipamentos ou só as dos apps do celular
  async function clearNews(so = "") {
    const de = { itens: " dos equipamentos", apps: " dos apps" }[so] || "";
    const ok = await confirmBox({ title: `Apagar as novidades${de}?`, body: so === "apps" ? "Os apps que você acompanha continuam." : "O inventário não muda.", ok: "Apagar", danger: true });
    if (!ok) return;
    try {
      poeNews(await API.del(so ? `api/news?so=${so}` : "api/news"));
      const corre = newsOv && newsOv.job;  // uma conferência que não mexe no que foi limpo continua
      if (!corre) { newsJob = null; clearTimeout(newsTimer); }
      renderNews();
      if (!corre) renderNewsJob(null);
      paintAppsDet();
      toast(`Novidades${de} apagadas.`);
    } catch (e) { fail(e); }
  }
  async function cancelNewsAll() {
    if (!newsJob) return;
    const j = newsJob;
    newsJob = null;
    clearTimeout(newsTimer);
    await API.del(`api/news/${j}`).catch(() => {});
    toast("Conferência parada. O que já foi conferido ficou salvo.");
    loadNews();
  }

  // chave liga/desliga (um checkbox com papel de switch), rotulada pelo título da linha
  const switchHtml = (key, on, labelledby) => `<label class="switch"><input type="checkbox" role="switch" switch data-input="${key}" aria-labelledby="${labelledby}"${on ? " checked" : ""}><span class="track" aria-hidden="true"></span></label>`;
  function moreIntegrations() {
    const on = aiOn();
    // na ordem da família: os outros apps (o GerencIA) › CorrerIA › IA › Falar › Uso da IA › Sensores. 1.179.5 (o dono:
    // «Sim, todos», na revisão das configurações): sem o GerencIA compartilhar a depreciação, o cartão fica, com o porquê no
    // lugar da chave (antes, ele sumia calado)
    const taxas = !!(S.gerencia && S.gerencia.taxas), semGer = (S.motivos || {}).valor_hoje;
    const sensores = [
      // 1.116.1 (o PADROES.md: sem a IA, some tudo o que é dela): o sensor de IA só com o Usar IA ligado
      ...(on ? [["sensor.inventaria_ia_hoje", "pedidos à IA hoje, com erros, limite e tokens estimados"]] : []),
      ...(newsOn() ? [["binary_sensor.inventaria_recall", "ligado com um recall nas Novidades"]] : []),
      // 1.192.0 (sensores.md, SE-IN1 e SE-IN2): sem depender da IA, cada um com a chave do seu recurso; com algum sensor, o
      // cartão aparece também com a IA desligada
      ...(consOn() ? [["sensor.inventaria_consumiveis_acabaram", "consumíveis que já acabaram ou venceram e os desta semana"]] : []),
      ...(garOn() ? [["sensor.inventaria_garantias_30_dias", "garantias que acabam nos próximos 30 dias"]] : []),
    ];
    return `
    ${taxas || semGer ? `<section class="panel" id="p-gerencia">
      <h2>${secIc("wallet")}GerencIA</h2>
      <ul class="opts"><li><div class="ot"><b id="deprec-h">${oti("wallet")}Valor de hoje</b><span${taxas ? "" : ' class="motivo"'}>${taxas ? "Os valores perdem, por ano, a taxa de cada categoria do GerencIA." : esc(semGer)}</span></div>
        ${taxas ? `<div class="oa">${switchHtml("deprec-on", deprecOn(), "deprec-h")}</div>` : ""}</li></ul>
    </section>` : ""}
    ${S.memoria || (S.motivos || {}).memoria ? `<section class="panel" id="p-memoria-app">
      <h2>${secIc("book")}MemorIA</h2>
      <ul class="opts"><li><div class="ot"><b id="memoria-h">${oti("book")}Anotações na ficha</b><span${S.memoria ? "" : ' class="motivo"'}>${S.memoria ? "A ficha de um item mostra os blocos do MemorIA ligados a ele." : esc(S.motivos.memoria)}</span></div>
        ${S.memoria ? `<div class="oa">${switchHtml("memoria-on", memoriaOn(), "memoria-h")}</div>` : ""}</li></ul>
    </section>` : ""}
    <section class="panel" id="p-correria">
      <h2>${secIc("flash")}CorrerIA</h2>
      <ul class="opts"><li><div class="ot"><b id="correria-h">${oti("chat")}Usar com o CorrerIA</b><span>Veja e mude o inventário pela Conversa do CorrerIA, pelo WhatsApp ou por outra IA.</span></div>
        <div class="oa">${switchHtml("correria-on", correriaOn(), "correria-h")}</div></li></ul>
      ${correriaOn() ? `<p class="help" data-slot="correria-uso">${esc(correriaUsoTxt())}</p>` : ""}
    </section>
    <section class="panel" id="p-ai">
      <h2>${secIc("spark")}IA</h2>
      <p class="lead">Usa a IA do Home Assistant ou o Claude e o Gemini pelo CorrerIA.</p>
      <ul class="opts"><li${on ? ' class="tem-sub"' : ""}><div class="ot"><b id="ai-on-h">${oti("spark")}Usar IA</b><span>A IA lê fotos, cataloga os itens, pesquisa na internet e conversa com você.</span></div>
        <div class="oa">${switchHtml("ai-on", on, "ai-on-h")}</div></li></ul>
      ${on ? `<div class="sub-op"><div class="sub-box" data-slot="ai-panel"><p class="muted">Verificando…</p></div></div>` : ""}
    </section>
    ${on ? `<section class="panel" id="p-memoria">
      <h2>${secIc("spark")}Memória da IA</h2>
      <p class="lead">O que você escreve aqui a IA lembra em toda conversa, em todos os apps.</p>
      <div data-slot="memoria-ia"><p class="muted">Carregando…</p></div>
    </section>` : ""}
    ${on ? `<section class="panel" id="p-voice">
      <h2>${secIc("mic")}Falar</h2>
      <p class="lead">Quem transforma a sua fala em texto, na Conversa.</p>
      <div data-slot="voice-panel"><p class="muted">Verificando…</p></div>
    </section>
    <section class="panel" id="p-usage">
      <h2>${secIc("bars")}Uso da IA</h2>
      <p class="lead">Quantas vezes o app usou a IA, dia a dia.</p>
      <div data-slot="usage"><p class="muted">Carregando…</p></div>
    </section>
    <section class="panel" id="p-busca">
      <h2>${secIc("search")}Manual e recall</h2>
      <p class="lead">A IA do CorrerIA procura na internet e mostra as fontes.</p>
      <div data-slot="busca-panel">${buscaPanel()}</div>
    </section>` : ""}
    <section class="panel" id="p-vision">
      <h2>${secIc("scan")}Google Cloud Vision</h2>
      <p class="lead">Ajuda a reconhecer marca e modelo nas fotos. Até 1.000 fotos grátis por mês em <a class="site" href="https://console.cloud.google.com/apis/library/vision.googleapis.com" target="_blank" rel="noopener noreferrer">console.cloud.google.com</a>.</p>
      <div data-slot="vision-panel"><p class="muted">Carregando…</p></div>
    </section>
    <section class="panel" id="p-serpapi">
      <h2>${secIc("search")}SerpApi (Google Shopping e Imagens)</h2>
      <p class="lead">Busca preços no Google Shopping, no Mercado Livre e na Amazon, e fotos no Google Imagens. Até 250 buscas grátis por mês em <a class="site" href="https://serpapi.com/users/sign_up?plan=free" target="_blank" rel="noopener noreferrer">serpapi.com</a>.</p>
      <div data-slot="serpapi-panel"><p class="muted">Carregando…</p></div>
    </section>
    <section class="panel" id="p-si5">
      <h2>${secIc("scan")}SI5 Global (códigos de barras)</h2>
      <p class="lead">Identifica produtos brasileiros pelo código de barras nas notas fiscais. Até 30 consultas grátis por dia em <a class="site" href="https://global.si5.com.br/" target="_blank" rel="noopener noreferrer">global.si5.com.br</a>.</p>
      <div data-slot="si5-panel"><p class="muted">Carregando…</p></div>
    </section>
    ${sensores.length ? `<section class="panel" id="p-sensors">
      <h2>${secIc("activity")}Sensores no Home Assistant</h2>
      <ul class="opts"><li${sensorsOn() ? ' class="tem-sub"' : ""}><div class="ot"><b id="sensors-h">${oti("activity")}Criar sensores</b><span>O que o InventarIA acompanha aparece no Home Assistant, para usar em painéis e automações.</span></div>
        <div class="oa">${switchHtml("sensors-on", sensorsOn(), "sensors-h")}</div></li>
        ${sensorsOn() ? `<li class="sub"><div class="sub-box sensor-list">${sensores.map(([e, o]) => `<div class="sensor-row"><code>${e.replace(/_/g, "_<wbr>")}</code><span>${o}</span></div>`).join("")}</div></li>` : ""}</ul>
    </section>` : ""}
`;
  }
  /* 1.183.0 (o dono aprovou o «Manual e recall»): a busca com fonte. 1.186.0 (o dono: "pode tirar fora, ou usa do correria ou
     não usa"): a chave da família no lugar das três escolhas (saiu a chave do Gemini colada aqui); sem a central do CorrerIA, ela fica
     desligada e a frase diz o que fazer. Com a busca valendo, a conferência de recall no componente das Novidades (o dono:
     "troca o recalls todo mes pelo nosso outro padrão de conferir recalls … igual nossos padrões"): Conferir recalls sozinho,
     o Horário e o A cada lado a lado e o limite do mês; Avisar no celular, Quem recebe e Testar no meu celular. */
  function buscaPanel() {
    const b = S.busca || {}, on = b.modo === "correria", every = on ? +b.recall_every || 0 : 0, aviso = !!b.recall_aviso;
    // 1.188.0 (o dono: «Sim, Claude ou Gemini»): o Claude ou o Gemini pelo CorrerIA (buscar.ia). 1.190.0 (o dono: «pq voce
    // nao tirou ainda a ia da busca aqui do recall? para considerar o padrão?»): a caixa embaixo da chave saiu; a
    // busca usa a IA Para pesquisar na internet (Configurações › IA), e a escolhida que saiu diz por quê embaixo da chave
    const sw = switchHtml("busca-on", on, "busca-h");
    let h = `<ul class="opts"><li><div class="ot"><b id="busca-h">${oti("search")}Usar a busca com fonte</b><span${b.central && !(on && b.ia_saiu) ? "" : ' class="motivo"'}>${!b.central ? esc(b.motivo || "") : on && b.ia_saiu ? esc(b.ia_saiu) : "A ficha de um item com marca e modelo mostra o manual e os recalls."}</span></div>
      <div class="oa">${b.central ? sw : sw.replace("<input ", "<input disabled ")}</div></li>`;
    if (on) {
      h += `<li${every ? ' class="tem-sub"' : ""}><div class="ot"><b id="recall-h">${oti("alert")}Conferir recalls sozinho</b><span>A busca confere os itens com marca e modelo de tempos em tempos.</span></div>
        <div class="oa">${switchHtml("recall-on", !!every, "recall-h")}</div></li>
      ${every ? `<li class="sub"><div class="sub-box aviso-quando">
          ${horaHtml("recall-hora", b.recall_hora || "10:00")}
          ${cadaHtml("recall-every")}
          ${cadaHtml("recall-max", `<p class="help" data-slot="recall-mes">${b.recall_mes ? `${plural(b.recall_mes, "busca", "buscas")} este mês.` : "Nenhuma busca este mês."}</p>`)}</div></li>
        <li${aviso ? ' class="tem-sub"' : ""}><div class="ot"><b id="recall-aviso-h">${oti("send")}Avisar no celular</b><span>Quando a busca acha um recall.</span></div>
          <div class="oa">${switchHtml("recall-aviso", aviso, "recall-aviso-h")}</div></li>
        ${aviso ? `<li class="sub"><div class="sub-box aviso-quem" data-slot="recall-quem">${quemRecebe("recall")}</div></li>` : ""}` : ""}`;
    }
    return `${h}</ul>`;
  }
  function paintBusca() {
    const slot = $('#view [data-slot="busca-panel"]');
    if (slot) slot.innerHTML = buscaPanel();
  }
  async function saveBusca(fazer, msg) {
    try {
      await fazer();
      S.busca = await API.get("api/busca");
      paintBusca(); // só o cartão: a tela fica onde estava
      if (msg) toast(msg(S.busca));
      return true;
    } catch (e) { fail(e); paintBusca(); return false; }
  }
  // 1.186.0: o Quem recebe da conferência de recall (as pessoas são as mesmas das Novidades: api/news/people)
  async function loadPeople() {
    if (newsPeople) return;
    try { newsPeople = (await API.get("api/news/people")).people || []; }
    catch (e) { naoCarregou(e, "news-quem", "recall-quem", "gar-quem"); return; } // 1.216.0: sem resposta não é «Nenhuma pessoa da casa»
    for (const [slot, tipo] of [["news-quem", "news"], ["recall-quem", "recall"], ["gar-quem", "garantia"]]) {
      const el = $(`#view [data-slot="${slot}"]`);
      if (el) el.innerHTML = quemRecebe(tipo);
    }
  }
  function toggleRecallPessoa(id) {
    const para = new Set((S.busca && S.busca.recall_para) || []);
    if (para.has(id)) para.delete(id); else para.add(id);
    const p = (newsPeople || []).find((x) => x.id === id);
    saveBusca(() => API.put("api/settings", { recall_para: [...para] }), () => `${p ? p.name : "A pessoa"} ${para.has(id) ? "recebe" : "não recebe"} o aviso`);
  }
  // CorrerIA (o WhatsApp e qualquer IA com MCP) usa as ferramentas do servidor (ferramentas.py),
  // sem a IA daqui: não depende do Usar IA. A linha diz quem usou por último (o cliente do último pedido) e quando.
  function correriaUsoTxt() {
    const u = S.correriaUso, d = u && u.em ? new Date(u.em) : null;
    if (!d || Number.isNaN(d.getTime())) return "Nenhum pedido. Faça um pedido na Conversa do CorrerIA.";  // 1.186.0: o texto da família
    const k = ymd(d), dia = k === ymd(new Date()) ? "hoje" : k === ymd(new Date(Date.now() - 864e5)) ? "ontem" : `em ${ddmm(k)}`;
    return `${u.app || "CorrerIA"} usou ${dia} às ${d.toLocaleTimeString("pt-BR", { hour: "numeric", minute: "2-digit" })}.`;
  }

  // -- uso da IA (igual ao do EconomIA): hoje, 7 dias e o mês, gráfico por dia e as últimas chamadas
  let usageData = null, usageSel = null;
  // 1.205.0 (o dono: "tudo que chama a IA precisa ter um nome claro do que é. Anexos de Itens, Anexos de Bens, Leitura de
  // NFC-e/NF-e"; "IA é custo, quando o custo ficar alto precisaremos saber o que mais gera custo"): cada tipo diz o que é,
  // e o que juntava duas coisas (as novidades, a escolha, a foto do consumível) agora conta cada uma
  const USAGE_KIND = { foto: "Digitalizar com IA", identificar: "Identificar item pela foto", catalogo: "Catalogar itens", busca: "Buscar foto na internet",
    parecer: "Avaliar item com IA", mercado: "Preço de mercado do item", fala: "Falar os itens", novidades: "Novidades dos equipamentos",
    novidades_app: "Novidades dos apps", triagem: "Escolher equipamentos", triagem_apps: "Escolher apps", chat: "Conversa por chat",
    recursos: "Recursos dos equipamentos", apps: "Encontrar apps", manual: "Manual e recall", anexo: "Anexos de itens", anexo_bem: "Anexos de bens",
    consumivel: "Ler foto do consumível", cupom: "Leitura de NFC-e/NF-e", voz: "Passar a fala para texto" };
  const USAGE_RES = { ok: "", cota: "recusado pelo limite", formato: "fora do formato", sem_busca: "sem busca na web", erro: "erro" };
  const WEEKDAY = ["dom", "seg", "ter", "qua", "qui", "sex", "sáb"];
  const ymd = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  const weekday = (day) => WEEKDAY[new Date(`${day}T12:00:00`).getDay()];
  const ddmm = (day) => `${day.slice(8, 10)}/${day.slice(5, 7)}`;
  const milTokens = (n) => { n = +n || 0; return n >= 1e6 ? `${(n / 1e6).toLocaleString("pt-BR", { maximumFractionDigits: 1 })} mi` : n >= 1000 ? `${Math.round(n / 1000)} mil` : String(Math.round(n)); };
  function whenShort(iso) {
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return "";
    const hm = d.toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });
    const k = ymd(d), today = ymd(new Date()), yest = ymd(new Date(Date.now() - 864e5));
    return k === today ? `hoje ${hm}` : k === yest ? `ontem ${hm}` : `${ddmm(k)} ${hm}`;
  }
  function aiName(id) {
    if (!id || id === "padrão do Home Assistant") return "Padrão do Home Assistant";
    if (IA_CENTRAL[id]) return IA_CENTRAL[id];
    const all = [...(aiCache.data?.entities || []), ...(aiCache.data?.agents || [])];
    const x = all.find((e) => e.id === id);
    return x ? x.name : id === "ai_task.simulado" ? "IA simulada (teste)" : id.replace(/^[a-z_]+\./, "").replace(/_/g, " ");
  }
  // todos os provedores das IAs (pelo id e pelo nome de cada uma), cada um uma vez
  const aiProviders = (words) => { const j = norm(words.join(" ")); return [["google", /google|gemini/], ["openai", /openai|chatgpt|gpt/], ["anthropic", /anthropic|claude/]].filter(([, re]) => re.test(j)).map(([k]) => k); };
  function usageExample() {
    const day = (i) => ymd(new Date(Date.now() - (6 - i) * 864e5));
    const recent = [["catalogo", "ok", 8.4, 2100, 1], ["foto", "ok", 5.1, 1300, 1], ["busca", "ok", 31.0, 1900, 0], ["foto", "cota", 1.2, 900, 1]]
      .map(([kind, result, seconds, tokens, images], i) => ({ at: new Date(Date.now() - (i * 9 + 4) * 60000).toISOString(), kind, entity: "ai_task.google_ai_task", result, seconds, tokens, images }));
    return { today: { calls: 4, errors: 0, quota: 1, tokens: 6200, images: 3, kinds: { foto: 2, catalogo: 1, busca: 1 }, entities: {} },
      week: { calls: 19, errors: 1, quota: 1, tokens: 31000, images: 14, kinds: { foto: 9, catalogo: 6, busca: 4 }, entities: { "ai_task.google_ai_task": 19 } },
      month: { calls: 47, errors: 2, quota: 1, tokens: 78000, images: 36, kinds: {}, entities: {} },
      days: [2, 0, 5, 3, 0, 5, 4].map((calls, i) => ({ day: day(i), calls, errors: i === 2 ? 1 : 0, quota: i === 6 ? 1 : 0 })), recent, sensor: "sensor.inventaria_ia_hoje" };
  }
  // 1.186.0 (o dono, com o print do Uso da IA do CorrerIA: "organizar isso aqui, olha a zona"; "gostei, pode seguir assim no
  // uso da ia para todos os apps"): o custo dos pedidos pelo CorrerIA em três quadros, como os de cima, e a lista do mês por
  // tipo em linhas, como o custoUso do CorrerIA e do OdisseIA; sem custo, nada. 1.205.0 (o dono: "A lista é deste mês. O
  // CorrerIA estima o custo… pode tirar isso de todos os apps"; "tem que aparecer Inventaria: XXX"): sem a nota embaixo, e
  // cada linha com o nome do app, como no CorrerIA
  const usdCurto = (n) => (n > 0 && n < 0.01 ? "menos de US$\u00a00,01" : `US$\u00a0${(Math.round(n * 100) / 100).toFixed(2).replace(".", ",")}`);
  // 1.206.0 (o dono, com o print do Custo pelo CorrerIA: "as opções de agrupar que ficaram excelentes no correria também precisam estar aqui, porque aqui também temos uso de IA específicos no inventaria, claro que aqui onde for por App não precisa"): as linhas do mês, uma por tipo e IA (os pedidos de antes, sem a IA, ficam como «IA não anotada»), e o
  // Agrupar por do CorrerIA sem o App (já é o próprio app): Tipo e IA, Tipo ou IA
  const USO_IA_NOME = { claude: 'Claude', gemini: 'Gemini' };
  function linhasCustoUso(tipos, nomeTipo, por) {
    const g = {};
    const somar = (k, ia, usd, tokens, chamadas) => {
      const nome = por === 'ia' ? (USO_IA_NOME[ia] ? `${USO_IA_NOME[ia]} pelo CorrerIA` : 'IA não anotada')
        : por === 'tipo' || !ia ? nomeTipo(k) : `${nomeTipo(k)} (${USO_IA_NOME[ia] || ia})`;
      const x = g[nome] || (g[nome] = { nome, usd: 0, tokens: 0, chamadas: 0 });
      x.usd += usd; x.tokens += tokens; x.chamadas += chamadas;
    };
    for (const [k, t] of tipos) {
      let u = +t.usd || 0, tk = +t.tokens || 0, ch = +t.chamadas || 0;
      for (const [ia, x] of Object.entries(t.ias || {})) {
        somar(k, ia, +x.usd || 0, +x.tokens || 0, +x.chamadas || 0);
        u -= +x.usd || 0; tk -= +x.tokens || 0; ch -= +x.chamadas || 0;
      }
      if (u > 0.0000005 || tk > 0) somar(k, '', Math.max(0, u), Math.max(0, tk), Math.max(0, ch));
    }
    return Object.values(g).sort((a, b) => b.usd - a.usd);
  }
  const USO_AGRUPAR = [['linha', 'Tipo e IA', 'checks'], ['tipo', 'Tipo', 'tag'], ['ia', 'IA', 'spark']];
  const pedidosUso = n => (n > 0 ? ` · ${n} ${n === 1 ? 'pedido' : 'pedidos'}` : '');
  function custoUso(u) {
    const v = [u.today, u.week, u.month].map((t) => +(t && t.custo_usd) || 0);
    if (!v.some((n) => n > 0)) return "";
    const quadro = (k, n) => `<div class="uso-tile din"><span class="k">${k}</span>${n > 0 && n < 0.01 ? '<span class="v">US$&nbsp;0</span><span class="s">menos de 1 centavo</span>' : `<span class="v">${usdCurto(n)}</span>`}</div>`;
    const tipos = Object.entries((u.month && u.month.custo_tipos) || {});
    const por = USO_AGRUPAR.some(([k]) => k === LS.get("inv-uso-por", "linha")) ? LS.get("inv-uso-por", "linha") : "linha";
    const shut = LS.get("inv-uso-por-fechado", false) === true, nomePor = USO_AGRUPAR.find(([k]) => k === por)[1];
    const linhas = linhasCustoUso(tipos, (k) => `InventarIA: ${USAGE_KIND[k] || k}`, por).map((x) => (por === "ia" ? x : { ...x, nome: x.nome }));
    const agrupar = tipos.length ? `<div class="alto-lista uso-agrupar"><div class="agrupar${shut ? " fechado" : ""}">
      <button type="button" class="agrupar-l" id="uso-por-l" data-uso-dobra aria-expanded="${!shut}">${ic("layers", "sm")}<span>Agrupar por</span>${shut ? `<span class="agrupar-val">· ${esc(nomePor)}</span>` : ""}${ic("chev", "sm seta")}</button>
      <div class="seg agrupar-seg" role="group" aria-labelledby="uso-por-l" style="--n:${USO_AGRUPAR.length}"${shut ? " hidden" : ""}>${USO_AGRUPAR.map(([k, n, i]) => `<button type="button" data-uso-por="${k}" aria-pressed="${por === k}">${ic(i, "sm")}<span>${n}</span></button>`).join("")}</div></div></div>` : "";
    return `<div class="uso-sec">${ic("wallet", "sm")}Custo pelo CorrerIA</div>
      <div class="uso-tiles">${quadro("Hoje", v[0])}${quadro("7 dias", v[1])}${quadro("Este mês", v[2])}</div>${agrupar}
      ${linhas.length ? `<ul class="uso-custo" aria-label="Custo neste mês">${linhas.map((x) => `<li><b>${esc(x.nome)}</b><span class="v">${usdCurto(x.usd)}</span><span class="t">${milTokens(x.tokens)} tokens${pedidosUso(x.chamadas)}</span></li>`).join("")}</ul>` : ""}`;
  }
  // 1.186.0: a seta e o relógio dos Últimos pedidos, os mesmos do CorrerIA (a seta gira ao abrir)
  // 1.212.0: no computador, os Últimos pedidos ficam na coluna da direita do Uso da IA, abertos de início
  let usageOpen = null, usageOndeOpen = false;  // 1.206.0: sem o Em 7 dias (o dono: "agora que tem o agrupar que mostra token e número de pedidos, isso aqui me pareceu desnecessário… tirar fora esse em 7 dias de todos os apps")
  const ULT_SETA = '<svg class="ic sm" viewBox="0 0 24 24" aria-hidden="true"><path d="m9 18 6-6-6-6"/></svg>';
  const ULT_RELOGIO = '<svg class="ic sm" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>';
  function renderUsage(slot) {
    const u = usageData;
    if (!u || !u.today || !(u.days || []).length) { slot.innerHTML = `<p class="muted">Sem dados de uso ainda.</p>`; return; }
    const today = u.days[u.days.length - 1].day;
    if (!usageSel || !u.days.some((d) => d.day === usageSel)) usageSel = today;
    const dayLong = (day) => (day === today ? "Hoje" : `${weekday(day).replace(/^./, (c) => c.toUpperCase())}, ${ddmm(day)}`);
    const sub = (t) => (t.quota ? `<span class="s alerta">${int(t.quota)} ${t.quota > 1 ? "recusados" : "recusado"} pelo limite</span>`
      : t.errors ? `<span class="s alerta">${int(t.errors)} com erro</span>` : `<span class="s">≈ ${milTokens(t.tokens)} tokens</span>`);
    const tile = (k, t) => `<div class="uso-tile"><span class="k">${k}</span><span class="v">${int(t.calls || 0)}</span>${sub(t)}</div>`;
    const max = Math.max(1, ...u.days.map((d) => d.calls || 0));
    const bars = u.days.map((d) => {
      const h = d.calls ? Math.max(4, Math.round((d.calls / max) * 100)) : 0;
      const lab = `${dayLong(d.day)}: ${plural(d.calls || 0, "pedido", "pedidos")}${d.errors ? `, ${d.errors} com erro` : ""}${d.quota ? `, ${d.quota} ${d.quota > 1 ? "recusados" : "recusado"} pelo limite` : ""}`;
      return `<button type="button" class="uso-bar" data-usage-day="${esc(d.day)}" aria-pressed="${d.day === usageSel}" aria-label="${esc(lab)}" title="${esc(lab)}"><i style="height:${h}%"></i></button>`;
    }).join("");
    const sel = u.days.find((d) => d.day === usageSel);
    const recent = (u.recent || []).map((c) => {
      const res = USAGE_RES[c.result] ?? c.result;
      return `<li><b>${esc(USAGE_KIND[c.kind] || c.kind)}</b><span>${esc(aiName(c.entity))}</span>${res ? `<span class="r-erro">${esc(res)}</span>` : ""}
        <span class="t">${esc(String(c.seconds).replace(".", ","))} s · ${IA_CENTRAL[c.entity] ? "" : "≈ "}${milTokens(c.tokens)} tokens${c.images ? ` · ${plural(c.images, "imagem", "imagens")}` : ""}${c.custo_usd > 0 ? ` · ${usd(c.custo_usd)}` : ""} · ${esc(whenShort(c.at))}</span>${c.error ? `<span class="uso-motivo">${esc(c.error)}</span>` : ""}</li>`;
    }).join("");
    // 1.184.0: o Claude e o Gemini pelo CorrerIA usam a chave de lá: o consumo e o limite de cada app ficam no CorrerIA.
    // 1.186.0 (o dono: "quando coloquei as opções DIRETO na ia ele deixou somente aquele informativo lá embaixo, que é o
    // certo … ajustar em todos os apps"): as IAs em uso são as de cada uso, como o chat_entity, o photo_entity e o
    // search_entity do servidor (a de fotos e a de pesquisar vazias são a de conversar). Todas pelo CorrerIA: só a nota do
    // CorrerIA (as do mês e da semana não contam). A nota de cada provedor só para a IA que o app chama pelo Home Assistant
    const conv = S.settings.ai_chat || "", emUso = [conv, S.settings.ai_entity || conv, S.settings.ai_search || conv];
    const todos = emUso.every((id) => IA_CENTRAL[id]) ? emUso : [...Object.keys(u.month.entities || {}), ...Object.keys(u.week.entities || {}), ...emUso];
    // 1.188.0: a busca com fonte (o Manual e recall) entra no uso com o nome, «Claude pelo CorrerIA»: também é do CorrerIA
    const doCorreria = (id) => !!IA_CENTRAL[id] || Object.values(IA_CENTRAL).includes(id);
    const ids = todos.filter((id) => !doCorreria(id)), central = todos.some(doCorreria);
    // 1.79.0: uma linha para cada provedor das IAs em uso (a de conversar, a de ler fotos e a de pesquisar podem ser de
    // provedores diferentes), com o endereço que cada um documenta: a API do Gemini no Google AI Studio (Dashboard >
    // Usage; os créditos, em Billing), a do Claude no Claude Console (Usage; o saldo dos créditos, em Settings > Billing)
    let provs = ids.length ? aiProviders([...ids, ...ids.filter(Boolean).map(aiName)]) : [];
    if (!provs.length && ids.length) { // usou a padrão do Home Assistant: o provedor das IAs de lá, se for um só
      const ps = new Set([...(aiCache.data?.entities || []).filter((e) => !e.central), ...(aiCache.data?.agents || [])].flatMap((e) => aiProviders([e.id, e.name])));
      if (ps.size === 1) provs = [...ps];
    }
    const link = (href, txt) => `<a href="${href}" target="_blank" rel="noopener noreferrer">${txt}</a>`;
    const NOTES = {
      google: `Gemini: veja o consumo e o limite no ${link("https://aistudio.google.com/", "Google AI Studio")}, em Dashboard › Usage. O saldo fica em Billing.`,  // 1.186.0 (T4)
      openai: `OpenAI: veja o consumo e o custo em ${link("https://platform.openai.com/usage", "platform.openai.com/usage")}.`,  // 1.186.0: como no CorrerIA
      anthropic: `Claude: veja o consumo e o custo no ${link("https://platform.claude.com/usage", "Claude Console")}. O saldo fica em ${link("https://platform.claude.com/settings/billing", "Billing")}.`,
    };
    const notaCentral = "Claude e Gemini pelo CorrerIA: o consumo e o custo ficam no Uso da IA do CorrerIA; o limite de cada app, em Chaves para os apps.";
    // 1.186.0 (T5): sem a nota que não diz onde; cada nota no seu parágrafo, todas no mesmo jeito (.uso-nota, como no CorrerIA)
    const notas0 = [...(central ? [notaCentral] : []), ...provs.map((k) => NOTES[k])].map((t) => `<p class="uso-nota">${t}</p>`).join("");
    // 1.206.0 (o dono: "coloca isso dentro de uma sessão de informação retrátil para não aparecer sempre sem necessidade"): numa dobra, fechada de início
    const notas = notas0 ? `<details class="uso-onde"${usageOndeOpen ? " open" : ""}><summary>${ULT_SETA}${ic("info", "sm")}Onde ver o consumo e o saldo</summary>${notas0}</details>` : "";
    // 1.212.0 (o dono: "Uso da IA nas configurações deixar em uma linha só ela inteira separando histórico e consultas em 2
    // colunas para melhor organização, vale para todos os apps"): o cartão na largura toda das Configurações e, no computador,
    // o histórico (os números, as barras, o custo e as notas) à esquerda e os Últimos pedidos à direita
    const ultAberto = usageOpen ?? matchMedia("(min-width: 1000px)").matches;
    slot.innerHTML = `<div class="uso-cols"><div class="uso-hist"><div class="uso-tiles">${tile("Hoje", u.today)}${tile("7 dias", u.week)}${tile("Este mês", u.month)}</div>
      <div class="uso-chart" role="group" aria-label="Pedidos à IA nos últimos 7 dias">${bars}</div>
      <div class="uso-dias" aria-hidden="true">${u.days.map((d) => `<span>${d.day === today ? "hoje" : weekday(d.day)}</span>`).join("")}</div>
      <p class="uso-cap" aria-live="polite">${dayLong(sel.day)}: <b>${plural(sel.calls || 0, "pedido", "pedidos")}</b>${sel.errors ? `, ${int(sel.errors)} com erro` : ""}${sel.quota ? `, ${int(sel.quota)} ${sel.quota > 1 ? "recusados" : "recusado"} pelo limite` : ""}.</p>
      ${custoUso(u)}
      ${notas}</div>
      <div class="uso-cons"><details class="uso-ult"${ultAberto ? " open" : ""}><summary>${ULT_SETA}${ULT_RELOGIO}Últimos pedidos${(u.recent || []).length ? ` (${u.recent.length})` : ""}</summary><ul>${recent || "<li>Nenhum pedido.</li>"}</ul></details></div></div>`;
    // 1.186.0 (o dono: "esse ultimas chamadas está fora do padrão do correria, alem disso deixa ele lá no final, abaixo do
    // ultimo texto informativo"): os Últimos pedidos por último no cartão, depois das notas, como no CorrerIA. Depois (o dono,
    // com o print do Uso da IA do CorrerIA: "organizar isso aqui, olha a zona"), a ordem do cardUso do CorrerIA: os números,
    // as barras com o dia, o título Em 7 dias com os tipos, o Custo pelo CorrerIA (só com custo), as notas e os Últimos pedidos
  }
  // 1.186.0 (os textos da família, o dono: «sim, pode seguir»): os mesmos do servidor (SEM_SHARE, NAO_E_BACKUP)
  const NO_API = "O app não consegue falar com o Home Assistant. Reinicie o InventarIA em Configurações › Aplicativos do Home Assistant.";
  const SEM_SHARE = "O app não consegue gravar na pasta do Home Assistant onde ficam os backups. Confira se há espaço livre e reinicie o InventarIA em Configurações › Aplicativos do Home Assistant.";
  const SEM_ESPACO = "O backup sozinho está parado: há menos de 2 GB livres no Home Assistant. Libere espaço."; // 1.223.0
  const NAO_E_BACKUP = "Este arquivo não é um backup do InventarIA. Escolha o arquivo de um Exportar ou de um backup.";
  function moreData() {
    const dono = administra(); // 1.217.0: o Importar, as Versões anteriores e o Começar do zero
    return `
    <section class="panel" id="p-backup">
      <h2>${secIc("archive")}Backup na pasta share</h2>
      <p class="lead">Cópia completa, com fotos, em <span class="codepath">share/inventario</span>. Os backups do Home Assistant também incluem o InventarIA.</p>
      <div data-slot="backups"><p class="muted">Carregando backups…</p></div>
      <ul class="opts"><li><div class="ot"><b id="bk-auto-h">${oti("calendar-clock")}Criar backup sozinho</b><span>Um por semana. Ficam os 10 últimos.</span></div><div class="oa">${switchHtml("bk-auto", S.settings.backup_auto !== false, "bk-auto-h")}</div></li></ul>
    </section>
    <section class="panel" id="p-apagados">
      <h2>${secIc("rotate-ccw")}Apagados</h2>
      <p class="lead">Os itens e os cômodos apagados ficam aqui por 30 dias.</p>
      <div class="sec-acao"><button type="button" class="btn" data-act="apagados">${ic("rotate-ccw")}Ver apagados</button></div>
    </section>${dono ? `
    <section class="panel" id="p-import">
      <h2>${secIc("upload")}Importar</h2>
      <p class="lead">Um .zip, com fotos, ou .json exportado pelo InventarIA. Antes, o app guarda uma cópia do que existe hoje. ${MULTI_PICK ? "Backup em partes: escolha todas de uma vez." : "Backup em partes: uma de cada vez, começando pela parte 1."}</p>
      <div class="sec-acao"><button class="btn" data-act="import-file">${ic("upload")}Escolher arquivo</button></div>
    </section>
    <section class="panel" id="p-history">
      <h2>${secIc("archive-restore")}Versões anteriores</h2>
      <p class="lead">O app guarda uma cópia sozinho enquanto você usa e antes de importar, restaurar ou começar do zero.</p>
      <div class="sec-acao"><button class="btn" data-act="versions">${ic("archive-restore")}Ver versões</button></div>
    </section>` : ""}
    <section class="panel" id="p-where">
      <h2>${secIc("database")}Onde ficam os dados</h2>
      <p class="lead">Itens em <span class="codepath">inventario.json</span> e fotos em JPG, dentro do app, no backup do Home Assistant.</p>
    </section>${dono ? `
    <section class="panel" id="p-zero">
      <h2>${secIc("trash")}Começar do zero</h2>
      <p class="lead">Apaga os cômodos, os itens, os bens, os consumíveis e as vendas. As configurações ficam. Antes, o app guarda uma cópia em Versões anteriores.</p>
      <div class="sec-acao"><button type="button" class="btn danger" data-act="erase-all"${S.items.length || S.rooms.length || S.naoAbriu ? "" : " disabled"}>${ic("trash")}Apagar tudo</button></div>
    </section>` : ""}`;
  }
  function moreLook() {
    const theme = LS.get("theme", "auto");
    const accent = accentOf();
    return `
    <section class="panel" id="p-look">
      <h2>${secIc("contrast")}Tema</h2>
      <p class="lead">Cada aparelho guarda a sua escolha.</p>
      <div class="seg themes" role="group" aria-label="Tema">
        ${[["auto", "Sistema", "phone"], ["light", "Claro", "sun"], ["dark", "Escuro", "moon"]].map(([k, v, i]) => `<button type="button" data-act="theme" data-theme="${k}" aria-pressed="${theme === k}">${ic(i)}<span>${v}</span></button>`).join("")}
      </div>
    </section>
    <section class="panel" id="p-accent">
      <h2 id="accent-h">${secIc("palette")}Cor do app</h2>
      <p class="lead">Vale para todos os aparelhos.</p>
      <ul class="opts"><li><div class="ot"><b id="daily-h">${oti("calendar")}Cor do dia</b><span>Muda a cor do app todo dia.</span></div>
        <div class="oa">${switchHtml("accent-daily", accentDaily(), "daily-h")}</div></li></ul>
      <div class="swatches" role="radiogroup" aria-labelledby="accent-h">${ACCENTS.map(([k, v]) => `<label class="sw" data-accent="${k}"><input type="radio" name="accent" value="${k}" data-input="accent"${k === accent ? " checked" : ""}>${SWATCH}<span>${v}</span></label>`).join("")}</div>
    </section>`;
  }
  // Opções: o que muda o jeito de cadastrar e de ver o inventário, para a casa toda
  // Novidades › o aviso no celular, o mesmo componente dos apps da família (o modelo é o do GerencIA): Conferir sozinho,
  // o Horário (uma caixa do app, de meia em meia hora, sem o AM/PM do celular) e A cada, lado a lado; Avisar no celular;
  // Quem recebe (um botão por pessoa da casa, do mesmo tamanho, lado a lado; nunca um aparelho: os celulares de cada
  // pessoa são os ligados a ela no Home Assistant) e Testar no meu celular, na largura toda, embaixo.
  // 1.215.0 (o dono: "todos esses casos deve ter uma opção 'Outros' para que a pessoa tenha a libverdade total de indicar a cada
  // quantos dias ela quer fazer/ quantas horas, etc..."): um número com as opções prontas em botões (eram caixas de seleção) e o
  // Outro, com o lápis, no fim: marcado, o número fica logo abaixo, no mesmo campo. O guardado que não é um dos prontos abre
  // com o Outro marcado; fora da faixa, a frase embaixo diz qual é, e nada é gravado
  const CADA = {
    "news-every": { nome: "A cada", ic: "refresh", prontos: [7, 15, 30], botao: (n) => `${n} dias`, antes: "A cada", un: ["dia", "dias"], max: 365, faixa: "De 1 a 365 dias.",
      agora: () => +S.settings.news_every || 0, pinta: () => renderView(false),
      salvar: (n) => saveNews({ news_every: n }, n === 1 ? "Conferir todo dia" : `Conferir a cada ${n} dias`) },
    "recall-every": { nome: "A cada", ic: "refresh", prontos: [7, 15, 30], botao: (n) => `${n} dias`, antes: "A cada", un: ["dia", "dias"], max: 365, faixa: "De 1 a 365 dias.",
      agora: () => +(S.busca || {}).recall_every || 0, pinta: () => paintBusca(),
      salvar: (n) => saveBusca(() => API.put("api/settings", { recall_every: n }), (x) => (x.recall_every === 1 ? "Conferir recalls todo dia" : `Conferir recalls a cada ${x.recall_every} dias`)) },
    "recall-max": { nome: "Itens por mês", ic: "calendar", prontos: [5, 10, 20, 50], botao: (n) => `Até ${n}`, antes: "Até", un: ["item", "itens"], max: 100, faixa: "De 1 a 100 itens por mês.",
      agora: () => +(S.busca || {}).recall_max || 0, pinta: () => paintBusca(),
      salvar: (n) => saveBusca(() => API.put("api/settings", { recall_max: n }), (x) => `Até ${plural(x.recall_max, "item", "itens")} por mês`) },
    // 1.225.0: o Relatório para o seguro (fica no aparelho, como as outras escolhas do Relatório). Digitado, a tela só muda depois do
    // toque que tirou o foco do campo: senão, o Baixar PDF tocado sumia antes do clique
    "rep-min": { nome: "A partir de", ic: "wallet", prontos: [500, 1000, 5000], botao: (n) => money(n), antes: "R$", digitos: 13, max: SEG_MAX, faixa: "De R$ 1 a R$ 10.000.000.", linha: true,
      agora: () => segMin(), pinta: () => renderView(false),
      salvar: (n, digitado) => {
        LS.set("reportMin", n); clearTimeout(segEspera);
        if (digitado) segEspera = setTimeout(() => {
          const foco = base.name === "report" && [".rep-pdf", ".rsg-falta"].find((s) => document.activeElement.matches(s));
          if (base.name === "report") renderView(false);
          if (foco) $(`#view ${foco}`)?.focus({ preventScroll: true });
        }, 300);
        else { renderView(false); $(`#rep-min-${n}`)?.focus({ preventScroll: true }); }
      } },
  };
  let cadaOutro = ""; // o campo com o Outro aberto e ainda com um dos números prontos
  function cadaHtml(k, depois = "") {
    const c = CADA[k], n = c.agora(), outro = cadaOutro === k || !c.prontos.includes(n);
    const bt = (v, i, t, on) => `<button type="button" class="chip" id="${k}-${v}" data-act="cada" data-k="${k}" data-v="${v}" aria-pressed="${on}">${icTxt(i, t)}</button>`;
    return `<div class="field"><span class="lbl" id="${k}-l">${oti(c.ic)}${c.nome}</span>
      <div class="chips colunas"${c.linha ? "" : " data-sc-grade"} role="group" aria-labelledby="${k}-l">${c.prontos.map((v) => bt(v, c.ic, c.botao(v), !outro && v === n)).join("")}${bt("outro", "edit", "Outro", outro)}</div>
      ${outro ? `<div class="vp-outro"><span aria-hidden="true">${c.antes}</span><input id="${k}" class="input" type="text" inputmode="${c.un ? "numeric" : "decimal"}" maxlength="${c.digitos || 3}" autocomplete="off" enterkeyhint="done" data-input="${k}" value="${n}" aria-label="${c.un ? `${c.antes} quantos ${c.un[1]}` : `${c.nome} quantos reais`}" aria-describedby="${k}-err">${c.un ? `<span aria-hidden="true" data-cada-un>${n === 1 ? c.un[0] : c.un[1]}</span>` : ""}</div>
      <p class="err" id="${k}-err" role="alert" hidden>${c.faixa}</p>` : ""}${depois}</div>`;
  }
  // o Outro: só os números entram (nos reais, também a vírgula e o ponto); ao sair do campo (ou no Enter), grava
  function cadaMudou(t) {
    const c = CADA[t.dataset.input], n = c.un ? +t.value : Math.floor(parseMoney(t.value)); // 1500,50 vale R$ 1.500: para cima, o item desse valor ficava fora
    if (!(n >= 1 && n <= c.max)) { $(`#${t.id}-err`).hidden = false; recusar(t); return; }
    cadaOutro = "";
    if (n === c.agora()) c.pinta(); else c.salvar(n, true);
  }
  const NEWS_HORAS = Array.from({ length: 48 }, (_, k) => `${String(k >> 1).padStart(2, "0")}:${k % 2 ? "30" : "00"}`);
  // o Horário dos avisos: de meia em meia hora; o guardado que não é um deles entra na lista
  const horaHtml = (id, hora) => `<div class="field"><label for="${id}">${oti("clock")}Horário</label><select id="${id}" class="select" data-input="${id}">${(NEWS_HORAS.includes(hora) ? NEWS_HORAS : [...NEWS_HORAS, hora].sort())
    .map((x) => `<option value="${esc(x)}"${x === hora ? " selected" : ""}>${esc(x)}</option>`).join("")}</select></div>`;
  let newsPeople = null;
  const joinE = (l) => (l.length > 1 ? `${l.slice(0, -1).join(", ")} e ${l[l.length - 1]}` : l[0] || "");
  // quem recebe; do jeito antigo (até a 1.42), "todos" marca todas as pessoas com celular
  function newsPara() {
    const p = S.settings.news_para || [];
    return p.includes("todos") ? (newsPeople || []).filter((x) => x.phone).map((x) => x.id) : p;
  }
  function moreNewsOptions() {
    if (!aiOn()) return "";
    const on = newsOn(), every = +S.settings.news_every || 0, aviso = !!S.settings.news_aviso;
    return `
    <section class="panel" id="p-news-opts">
      <h2>${secIc("spark")}Novidades</h2>
      <ul class="opts"><li><div class="ot"><b id="news-h">${oti("spark")}Usar novidades</b><span>A IA procura atualizações e recalls dos eletrônicos.</span></div>
        <div class="oa">${switchHtml("news-on", on, "news-h")}</div></li>
      ${on ? `<li${every ? ' class="tem-sub"' : ""}><div class="ot"><b id="news-auto-h">${oti("clock")}Conferir sozinho</b><span>A IA confere os eletrônicos${algumApp() ? " e os apps" : ""} de tempos em tempos.</span></div>
        <div class="oa">${switchHtml("news-auto", !!every, "news-auto-h")}</div></li>` : ""}
      ${on && every ? `<li class="sub"><div class="sub-box aviso-quando">
          ${horaHtml("news-hora", S.settings.news_hora || "10:00")}
          ${cadaHtml("news-every")}</div></li>
        <li${aviso ? ' class="tem-sub"' : ""}><div class="ot"><b id="news-aviso-h">${oti("send")}Avisar no celular</b><span>Quando a IA acha uma novidade.</span></div>
          <div class="oa">${switchHtml("news-aviso", aviso, "news-aviso-h")}</div></li>
        ${aviso ? `<li class="sub"><div class="sub-box aviso-quem" data-slot="news-quem">${quemRecebe()}</div></li>` : ""}` : ""}
      </ul>
    </section>
    ${on ? `<section class="panel" id="p-apps">
      <h2>${secIc("phone")}Apps do celular</h2>
      <ul class="opts"><li${appsOn() ? ' class="tem-sub"' : ""}><div class="ot"><b id="news-apps-h">${oti("phone")}Usar os apps do celular</b><span>A IA também confere as novidades dos apps que vocês usam no celular.</span></div>
        <div class="oa">${switchHtml("news-apps", appsOn(), "news-apps-h")}</div></li>
      ${appsOn() ? `<li class="apps-det-li" data-slot="apps-det">${appsDetHtml()}</li>` : ""}</ul>
    </section>
    <section class="panel" id="p-pc">
      <h2>${secIc("monitor")}Apps do computador</h2>
      <ul class="opts"><li${pcOn() ? ' class="tem-sub"' : ""}><div class="ot"><b id="news-pc-h">${oti("monitor")}Usar os apps do computador</b><span>A IA também confere versões novas, mudanças de plano e fim de suporte dos apps da sua lista.</span></div>
        <div class="oa">${switchHtml("news-pc", pcOn(), "news-pc-h")}</div></li>
      ${pcOn() ? `<li class="apps-det-li" data-slot="pc-det">${pcDetHtml()}</li>` : ""}</ul>
    </section>` : ""}`;
  }
  // Testar no meu celular: o aviso vai para o celular de quem está na tela (como nos outros apps); sem celular, fica inativo
  function newsTestWhy() {
    if (!newsPeople) return "";
    const me = newsPeople.find((x) => x.eu);
    // 1.186.0: os textos do CorrerIA e do OdisseIA (o Testar no meu celular é igual nos 8 apps)
    return !me ? "Sua conta não está ligada a uma pessoa no Home Assistant (Configurações › Pessoas)." : me.phone ? "" : "Nenhum celular ligado a você no Home Assistant.";
  }
  // 1.186.0: também o da conferência de recall (tipo "recall": os ajustes dela, recall_para, e o Testar dela); 1.224.0: e o da
  // garantia que vence (garantia_para)
  const avisoPara = (tipo) => (tipo === "recall" ? (S.busca && S.busca.recall_para) || [] : tipo === "garantia" ? S.settings.garantia_para || [] : newsPara());
  function quemRecebe(tipo = "news") {
    const P = newsPeople, para = new Set(avisoPara(tipo)), lid = tipo === "news" ? "quem-l" : `quem-l-${tipo}`;
    let h = `<div class="field"><span class="lbl" id="${lid}">${oti("user")}Quem recebe</span>`;
    if (!P) h += `<p class="help">Procurando as pessoas da casa…</p>`;
    else if (!P.length) h += `<p class="help">Nenhuma pessoa da casa no Home Assistant.</p>`;
    else {
      // 1.210.0: a pessoa com a cor do CronologIA (p.cor, achada pelo nome no servidor): o pontinho no lugar do ícone e, marcada,
      // o fundo clarinho na cor dela, como a categoria; sem cor, o ícone e a cor do app
      const corP = (p) => (ACCENTS.some(([k]) => k === p.cor) ? p.cor : "");
      h += `<div class="quem" role="group" aria-labelledby="${lid}">${P.map((p) => `<button type="button" class="quem-p${para.has(p.id) ? " on" : ""}${p.phone ? "" : " sem"}${corP(p) ? " pk-acc" : ""}" data-act="${tipo}-pessoa" data-id="${esc(p.id)}" aria-pressed="${para.has(p.id)}"${corP(p) ? ` data-accent="${esc(corP(p))}"` : ""}>${corP(p) ? `<span class="cat-dot" data-accent="${esc(corP(p))}" aria-hidden="true"></span>` : ic("user", "sm")}<b>${esc(p.name)}</b>${p.phone ? "" : "<span>sem celular</span>"}</button>`).join("")}</div>`;
      const sem = P.filter((p) => para.has(p.id) && !p.phone).map((p) => p.name);
      if (sem.length) h += `<p class="help">Sem celular para ${esc(joinE(sem))}: ligue o celular à pessoa no Home Assistant (Configurações › Pessoas).</p>`;
    }
    const why = newsTestWhy();
    return `${h}</div><button type="button" class="btn block aviso-testar" data-act="${tipo}-notify-test"${why ? " disabled" : ""}>${ic("send")}Testar no meu celular</button>${why ? `<p class="help">${esc(why)}</p>` : ""}`;
  }
  // Opções › Novidades (1.56.1): logo abaixo de Apps do celular, os apps que o sensor achou, recolhidos em Apps detectados (n),
  // com os celulares que têm o sensor ligado e, de cada app, de quem, quando foi usado e se é acompanhado; sem app, o que fazer
  let appsDetAberto = false, appsInatAberto = false, appsDetBusca = "";
  // 1.67.0: Buscar app, pelo nome ou pelo pacote, sem acento; mostra só os que batem (e abre Inativos se um estiver lá)
  const appBate = (a, q) => !q.trim() || temTudo(norm(`${a.nome} ${a.pacote}`), norm(q.trim()));
  function filtraAppsDet() {
    const box = $('#view .apps-det');
    if (!box) return;
    const q = appsDetBusca;
    let n = 0;
    for (const li of $$(".app-det", box)) { const ok = !q.trim() || temTudo(norm(li.dataset.busca || ""), norm(q.trim())); li.hidden = !ok; n += ok ? 1 : 0; }
    const inat = $(".apps-inativos", box);
    if (inat) {
      const vis = $$(".app-det:not([hidden])", inat).length;
      inat.hidden = !!q.trim() && !vis;
      if (q.trim() && vis) inat.open = true;
    }
    const nada = $("[data-apps-nada]", box);
    if (nada) nada.hidden = !q.trim() || n > 0;
  }
  function appsDetHtml() {
    const A = newsOv && newsOv.apps;
    if (!A) return `<p class="help">Procurando os apps dos celulares…</p>`;
    const L = (A.lista || []).toSorted((x, y) => x.nome.localeCompare(y.nome, "pt-BR"));
    if (!L.length) return `<p class="help">${A.sensores ? APPS_NENHUM : APPS_SEM_SENSOR}</p>${encontrarBtn()}`;
    // 1.57.0: cada app com a sua chave: desligada, fica fora da pesquisa das novidades (a escolha da pessoa vale sobre a da
    // IA); ligada, é conferido. Um novo vem ligado (a IA ainda vai escolher); um que a IA deixou de fora vem desligado, com o porquê.
    const on = (a) => a.conferir === true || !!a.res || (a.conferir == null && !a.manual);
    const quando = (a) => (a.res ? "" : a.conferir == null ? "novo" : a.conferir === false && !a.manual ? "a IA deixou de fora" : "");
    const row = (a) => {
      const id = "app-det-" + a.pacote.replace(/[^a-z0-9]/gi, "-");
      // 1.58.1: o Ver novidades na largura toda, embaixo do nome e da chave (como os outros botões dos apps)
      return `<li class="app-det" data-busca="${esc(`${a.nome} ${a.pacote}`)}"${appBate(a, appsDetBusca) ? "" : " hidden"}><div class="app-det-t"><b id="${id}">${esc(a.nome)}</b>
        <span class="nm">${esc([joinE(a.pessoas || []), a.ultimo ? `usado ${whenShort(a.ultimo)}` : a.ia ? "pela IA" : "", quando(a)].filter(Boolean).join(" · "))}</span></div>
        <label class="switch"><input type="checkbox" role="switch" switch data-input="app-considerar" data-pkg="${esc(a.pacote)}" aria-labelledby="${id}"${on(a) ? " checked" : ""}><span class="track" aria-hidden="true"></span></label>
        <div class="app-det-b"><button type="button" class="btn" data-act="app-open" data-id="${esc(a.pacote)}" aria-label="Ver novidades de ${esc(a.nome)}">${ic("spark", "sm")}Ver novidades</button>
          <button type="button" class="btn icon" data-act="app-rename" data-id="${esc(a.pacote)}" aria-label="Renomear ${esc(a.nome)}" title="Renomear">${ic("edit")}</button>
          <button type="button" class="btn icon" data-act="app-del" data-id="${esc(a.pacote)}" tabindex="-1" aria-label="Apagar ${esc(a.nome)}" title="Apagar">${ic("trash")}</button></div></li>`;
    };
    const ativos = L.filter(on), inativos = L.filter((a) => !on(a));
    const busca = appsDetBusca.trim(), bate = (a) => appBate(a, busca);
    return `<details class="news-out apps-det"${appsDetAberto ? " open" : ""}><summary>${ic("chev", "sm")}${oti("phone")}Apps detectados (${int(L.length)})</summary>
      ${(A.celulares || []).length ? `<p class="help">Com o sensor: ${esc(joinE(A.celulares))}.</p>` : ""}${encontrarBtn()}
      ${L.length > 6 ? procurar(`data-input="apps-busca"`, "Procurar app", appsDetBusca)
        + buscaNada("apps-busca", ` data-apps-nada${busca && !L.some(bate) ? "" : " hidden"}`) : ""}
      ${ativos.length ? `<ul class="app-det-l" data-resultados>${ativos.map(row).join("")}</ul>` : ""}
      ${inativos.length ? `<details class="news-out apps-inativos"${appsInatAberto || (busca && inativos.some(bate)) ? " open" : ""}${busca && !inativos.some(bate) ? " hidden" : ""}><summary>${ic("chev", "sm")}${oti("archive")}Inativos (${int(inativos.length)})</summary>
        <ul class="app-det-l" data-resultados>${inativos.map(row).join("")}</ul></details>` : ""}</details>`;
  }
  // 1.176.0: os apps do computador em Opções: cada um com o Ver novidades, o Renomear e o Apagar; embaixo, o Novo app e o
  // Encontrar com IA. Abertos de início.
  let pcDetAberto = true;
  function pcDetHtml() {
    const P = newsOv && newsOv.pc;
    if (!P) return `<p class="help">Carregando…</p>`;
    const L = (P.lista || []).toSorted((x, y) => x.nome.localeCompare(y.nome, "pt-BR"));
    const row = (a) => `<li class="app-det" data-busca="${esc(a.nome)}"><div class="app-det-t"><b>${esc(a.nome)}</b><span class="nm">${esc([a.ia ? "pela IA" : "", newsSt(a.res)].filter(Boolean).join(" · "))}</span></div>
        <div class="app-det-b"><button type="button" class="btn" data-act="app-open" data-id="${esc(a.pacote)}" aria-label="Ver novidades de ${esc(a.nome)}">${ic("spark", "sm")}Ver novidades</button>
          <button type="button" class="btn icon" data-act="app-rename" data-id="${esc(a.pacote)}" aria-label="Renomear ${esc(a.nome)}" title="Renomear">${ic("edit")}</button>
          <button type="button" class="btn icon" data-act="app-del" data-id="${esc(a.pacote)}" tabindex="-1" aria-label="Apagar ${esc(a.nome)}" title="Apagar">${ic("trash")}</button></div></li>`;
    return `<details class="news-out apps-det pc-det"${pcDetAberto ? " open" : ""}><summary>${ic("chev", "sm")}${oti("monitor")}Seus apps (${int(L.length)})</summary>
      ${L.length ? `<ul class="app-det-l">${L.map(row).join("")}</ul>` : `<p class="help">${PC_NENHUM}</p>`}${pcBotoes(false)}</details>`;
  }
  // o Novo app: o nome, como na loja do computador
  function openPcNovo(cel = false) {
    const entry = openDialog({
      cls: "modal narrow", label: "Novo app",
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT(cel ? "phone" : "monitor", "Novo app")}</h2><button class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <form class="dlg-b" data-pn><div class="form">
          <div class="field"><label for="pn-nome">Nome</label><textarea id="pn-nome" class="input grow" rows="1" name="nome" aria-required="true" maxlength="60" placeholder="${cel ? "Ex.: Rádio da Cidade" : "Ex.: Editor Fácil"}" autocomplete="off"></textarea>
            <p class="help">A IA confere as novidades deste app junto com as dos outros.</p></div>
          <div class="formerr" data-err hidden></div>
        </div></form>
        <div class="dlg-f"><button type="button" class="btn outro" data-outro>${ic("plus")}Adicionar e abrir outro</button><button class="btn primary" data-ok>${ic("plus")}Adicionar</button></div></div>`,
    });
    const form = $("[data-pn]", entry.dlg), err = $("[data-err]", entry.dlg);
    cursorNo(form.nome); // 1.215.0
    let indo = false;
    // 1.179.0: o outro adiciona e deixa a janela limpa (na janela do CorrerIA, o adicionado)
    const go = async (outro = false) => {
      if (indo) return;
      const nome = form.nome.value.trim();
      if (!nome) { err.hidden = false; err.textContent = "Escreva o nome do app."; recusar(form.nome); return; }
      indo = true;
      try {
        const r = cel ? await API.post("api/news/apps/adicionar", { apps: [{ nome }] }) : await API.post("api/news/pc", { nome });
        if (cel && !r.adicionados) throw new Error(`${nome} já está nos apps do celular.`);
        const salvo = r.nome || nome;
        delete r.id; delete r.nome; delete r.adicionados;
        poeNews(r);
        pcDetAberto = true;
        if (outro) {
          paintAppsDet(); renderNews();
          form.nome.value = ""; err.hidden = true;
          janelaAdicionou(salvo);
          toast("Adicionado. Pode adicionar o próximo.");
          return;
        }
        JAN.salvo = salvo;
        finalizeThen(entry, () => { paintAppsDet(); renderNews(); toast(`${salvo} adicionado`); });
      } catch (e) { err.hidden = false; err.textContent = e.message; }
      finally { indo = false; }
    };
    form.addEventListener("submit", (e) => { e.preventDefault(); go(); });
    guardaCampos(entry);
    entry.dlg.addEventListener("click", (e) => { if (e.target.closest("[data-x]")) requestClose(entry); if (e.target.closest("[data-ok]")) go(); if (e.target.closest("[data-outro]")) go(true); });
  }
  // 1.66.0: Renomear um app de Apps detectados (vale na tela, nas buscas da IA e nos avisos); vazio volta ao nome de antes
  function openAppName(a) {
    const entry = openDialog({
      cls: "modal narrow", label: "Renomear app",
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("edit", "Renomear app")}</h2><button class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <form class="dlg-b" data-an><div class="form">
          <div class="field"><label for="an-name">Nome</label><textarea id="an-name" class="input grow" rows="1" name="nome" maxlength="60" placeholder="${esc(a.nome)}" autocomplete="off">${esc(a.nome)}</textarea></div>
          <div class="formerr" data-err hidden></div>
        </div></form>
        <div class="dlg-f"><button class="btn primary" data-ok>${ic("check")}Salvar</button></div></div>`,
    });
    const form = $("[data-an]", entry.dlg), err = $("[data-err]", entry.dlg);
    cursorNo(form.nome, true);
    const go = async () => {
      const nome = form.nome.value.trim();
      if (nome === a.nome) { requestClose(entry, { force: true }); return; }
      try {
        poeNews(await API.put("api/news/app/nome", { pacote: a.pacote, nome }));
        const novo = appDe(a.pacote);
        finalizeThen(entry, () => { paintAppsDet(); renderNews(); toast(`Renomeado: ${novo ? novo.nome : nome}`); });
      } catch (e) { err.hidden = false; err.textContent = e.message; }
    };
    form.addEventListener("submit", (e) => { e.preventDefault(); go(); });
    guardaCampos(entry); // 1.121.0: «Salvar as mudanças?»
    entry.dlg.addEventListener("click", (e) => { if (e.target.closest("[data-x]")) requestClose(entry); if (e.target.closest("[data-ok]")) go(); });
  }
  // 1.68.0: Apagar um app de Apps detectados (com o que foi achado dele); volta se for usado de novo no celular
  async function removeApp(a) {
    const ok = await confirmBox({ title: `Apagar ${a.nome}?`, body: a.pc ? "Sai da lista, com as novidades achadas." : "Sai da lista. Volta se for usado de novo no celular.", ok: "Apagar", danger: true });
    if (!ok) return;
    try {
      poeNews(await API.del(`api/news/app?pacote=${encodeURIComponent(a.pacote)}`));
      paintAppsDet(); filtraAppsDet(); renderNews();
      toast(`${a.nome} apagado`);
    } catch (e) { fail(e); }
  }
  // Encontrar apps com IA (1.59.0): prints da lista de apps do celular ou os nomes colados; a IA lê, a pessoa marca quais
  // entram em Apps detectados (acompanhados). Só com a IA ligada.
  const encontrarBtn = () => (aiOn() ? `<button type="button" class="btn block app-det-ia" data-act="apps-ia">${ic("spark")}Encontrar com IA</button>` : "");
  function openAppsFinder(pc = false) {
    const F = { fotos: [], texto: "", step: "entrada", lidos: [], erro: "", lendo: false };
    const rota = pc ? "api/news/pc" : "api/news/apps";
    const entry = openDialog({
      cls: "modal", label: "Encontrar com IA",
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("spark", "Encontrar com IA")}</h2><button type="button" class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <div class="dlg-b"><p class="news-of">Apps do ${pc ? "computador" : "celular"}</p><div data-slot="af"></div></div><div class="dlg-f" data-slot="af-f"></div></div>`,
    });
    const dlg = entry.dlg, body = $('[data-slot="af"]', dlg), foot = $('[data-slot="af-f"]', dlg);
    const pode = () => F.fotos.length > 0 || F.texto.trim().length > 0;
    function render() {
      if (F.step === "lendo") {
        body.innerHTML = `<div class="ai-wait"><span class="spin lg"></span><b>Lendo com IA…</b><span>Pode levar até um minuto.</span></div>`;
        foot.replaceChildren();
        return;
      }
      if (F.step === "revisao") {
        const n = F.lidos.filter((x) => x.on).length;
        body.innerHTML = F.lidos.length ? `<ul class="apps-achados">${F.lidos.map((x, i) => `<li><label class="check${x.ja ? " ja" : ""}"><span class="nfce-ck"><input type="checkbox" class="nfce-chk" data-af="${i}"${x.on ? " checked" : ""}${x.ja ? " disabled" : ""}><span class="pk" aria-hidden="true">${ic("check", "sm")}</span></span>
            <span><b>${esc(x.nome)}</b>${x.ja ? `<small>${pc ? "já está na lista" : "já está em Apps detectados"}</small>` : x.sistema ? "<small>do sistema</small>" : ""}</span></label></li>`).join("")}</ul>`
          : `<p class="muted">A IA não achou apps.</p>`;
        foot.innerHTML = `<button type="button" class="btn" data-af-act="voltar">${ic("back")}Voltar</button>
          <button type="button" class="btn primary" data-af-act="add"${n ? "" : " disabled"}>${ic("plus")}${n === 1 ? "Adicionar 1 app" : n ? `Adicionar ${n} apps` : "Adicionar"}</button>`;
        return;
      }
      body.innerHTML = `<div class="form">
          ${F.fotos.length ? `<div class="af-fotos">${F.fotos.map((f, i) => `<div class="af-foto"><img src="${f}" alt="Print ${i + 1}" loading="lazy" decoding="async"><button type="button" class="btn ghost icon" data-af-rm="${i}" aria-label="Tirar o print ${i + 1}">${ic("close", "sm")}</button></div>`).join("")}</div>` : ""}
          <button type="button" class="btn block" data-af-act="fotos"${F.fotos.length >= 6 ? " disabled" : ""}>${ic("image")}Escolher fotos</button>
          <div class="field"><label for="af-txt">${oti("chat")}Colar mensagem</label><textarea id="af-txt" class="input grow" rows="2" data-af-in maxlength="4000" placeholder="${pc ? "Ex.: Editor Fácil, Planilha Lua" : "Ex.: Banco Lua, Mapa Fácil"}">${esc(F.texto)}</textarea></div>
          ${F.erro ? `<p class="formerr">${esc(F.erro)}</p>` : ""}</div>`;
      foot.innerHTML = `<button type="button" class="btn primary" data-af-act="ler"${pode() ? "" : " disabled"}>${ic("spark")}Ler com IA</button>`;
    }
    async function addFiles(files) {
      for (const f of imageFiles(files).slice(0, 6 - F.fotos.length)) {
        let img, url;
        try {
          try { img = await createImageBitmap(f); } catch { url = URL.createObjectURL(f); img = await loadImg(url); }
          F.fotos.push("data:image/jpeg;base64," + await b64(await toJpeg(img, 1600, 0.85)));
        } catch (e) { fail(e); }
        finally { if (url) URL.revokeObjectURL(url); if (img && img.close) img.close(); }
      }
      if (document.contains(dlg)) render();
    }
    async function ler() {
      F.erro = ""; F.step = "lendo"; render();
      try {
        const r = await API.post(`${rota}/ler`, { fotos: F.fotos, texto: F.texto.trim() });
        F.lidos = (r.apps || []).map((x) => ({ ...x, on: !x.ja && !x.sistema }));
        F.step = "revisao";
      } catch (e) { F.erro = e.message; F.step = "entrada"; }
      if (document.contains(dlg)) render();
    }
    async function adicionar() {
      const esc_ = F.lidos.filter((x) => x.on).map(({ id, nome, pacote }) => ({ id, nome, pacote }));
      try {
        const r = await API.post(`${rota}/adicionar`, { apps: esc_ });
        const n = r.adicionados || 0;
        delete r.adicionados;
        poeNews(r);
        requestClose(entry, { force: true });
        toast(n === 1 ? "1 app adicionado" : `${n} apps adicionados`);
        if (pc) pcDetAberto = true; else appsDetAberto = true;
        paintAppsDet(); renderNews();
      } catch (e) { fail(e); }
    }
    dlg.addEventListener("click", (e) => {
      const t = e.target;
      if (t.closest("[data-x]")) { requestClose(entry, { force: true }); return; }
      const rm = t.closest("[data-af-rm]");
      if (rm) { F.fotos.splice(+rm.dataset.afRm, 1); render(); return; }
      const a = t.closest("[data-af-act]");
      if (!a || a.disabled) return;
      const act = a.dataset.afAct;
      if (act === "fotos") pickFiles((files) => addFiles(files), { multiple: true });
      else if (act === "ler") ler();
      else if (act === "voltar") { F.step = "entrada"; render(); }
      else if (act === "add") adicionar();
    });
    dlg.addEventListener("input", (e) => {
      if (e.target.matches("[data-af-in]")) { F.texto = e.target.value; const b = $('[data-af-act="ler"]', dlg); if (b) b.disabled = !pode(); }
    });
    dlg.addEventListener("change", (e) => {
      const c = e.target.closest("[data-af]");
      if (c) { F.lidos[+c.dataset.af].on = c.checked; render(); }
    });
    render();
  }
  // a chave de um app: Acompanhar ou Deixar de fora (a mesma escolha da janela do app em Mais › Novidades)
  async function considerarApp(t) {
    const a = ((newsOv && newsOv.apps && newsOv.apps.lista) || []).find((x) => x.pacote === t.dataset.pkg);
    if (!a) return;
    t.disabled = true;
    try {
      poeNews(await API.put("api/news/app", { pacote: a.pacote, acompanhar: t.checked }));
      toast(`${a.nome}: ${t.checked ? "acompanhado" : "deixado de fora"}`);
    } catch (er) { fail(er); }
    paintAppsDet();
  }
  function paintAppsDet() {
    const slot = $('#view [data-slot="apps-det"]');
    if (slot) slot.innerHTML = appsDetHtml();
    const pc = $('#view [data-slot="pc-det"]');
    if (pc) pc.innerHTML = pcDetHtml();
  }
  async function loadAppsDet() {
    if (!algumApp()) return;
    try { poeNews(await API.get("api/news")); }
    catch (e) { if (!newsOv) { naoCarregou(e, "apps-det", "pc-det"); return; } } // 1.216.0: sem resposta não é «nenhum app»
    paintAppsDet();
  }
  document.addEventListener("toggle", (e) => {
    if (!e.target.classList) return;
    if (e.target.classList.contains("pc-det")) pcDetAberto = e.target.open;
    else if (e.target.classList.contains("apps-det")) appsDetAberto = e.target.open;
    else if (e.target.classList.contains("uso-onde")) usageOndeOpen = e.target.open;  // 1.206.0
    else if (e.target.classList.contains("uso-ult")) usageOpen = e.target.open;  // 1.186.0: como o S.usoAberto do CorrerIA
    if (e.target.classList.contains("apps-inativos")) appsInatAberto = e.target.open;
  }, true);
  async function loadNewsTargets() { if (newsOn() || garAvisoOn()) await loadPeople(); }
  async function saveNews(patch, msg) {
    try {
      const out = await API.put("api/settings", patch);
      Object.assign(S.settings, patch);
      if (out && Array.isArray(out.news_para)) S.settings.news_para = out.news_para;
      renderView(false);
      if (patch.news_apps || patch.news_pc) checkRev(); // 1.215.0: as por ler dos apps que voltaram
      if (msg) toast(msg);
      return true;
    } catch (er) { fail(er); renderView(false); return false; }
  }
  function toggleNewsPessoa(id, tipo = "news") {
    const para = new Set(avisoPara(tipo));
    if (para.has(id)) para.delete(id); else para.add(id);
    const p = (newsPeople || []).find((x) => x.id === id);
    saveNews({ [`${tipo}_para`]: [...para] }, `${p ? p.name : "A pessoa"} ${para.has(id) ? "recebe" : "não recebe"} o aviso`);
  }
  function moreOptions() {
    return `${moreNewsOptions()}
    <section class="panel" id="p-tipos">
      <h2>${secIc("package")}Inventário</h2>
      <ul class="opts">${[["itens-on", "itens-h", "package", "Usar itens da casa", "Os cômodos e o que há em cada um.", itensOn()],
        ["bens-on", "bens-h", "home", "Usar bens", "Casa, terreno, carro: o que fica fora de casa.", bensOn()],
        ["cons-on", "cons-h", "drop", "Usar consumíveis", "Pasta térmica, creme, pilhas: o que se gasta.", consOn()]]
        // o único ligado fica preso: pelo menos um tipo
        .map(([k, h, i, t, d, on]) => { const so = on && tiposOn() === 1; return `<li><div class="ot"><b id="${h}">${oti(i)}${t}</b><span>${so ? "Pelo menos um fica ligado." : d}</span></div>
        <div class="oa">${so ? switchHtml(k, on, h).replace("<input ", "<input disabled ") : switchHtml(k, on, h)}</div></li>${k === "cons-on" && on && itensOn() ? `<li class="sub"><div class="sub-box"><ul class="opts"><li>
          <div class="ot"><b id="consc-h">${oti("rooms")}Consumíveis por cômodo</b><span>Cada consumível diz em que cômodo é usado.</span></div>
          <div class="oa">${switchHtml("consc-on", S.settings.cons_comodo === true, "consc-h")}</div></li></ul></div></li>` : ""}`; }).join("")}</ul>
    </section>
    ${itensOn() ? `<section class="panel" id="p-zones">
      <h2>${secIc("pin")}Zonas</h2>
      <ul class="opts"><li><div class="ot"><b id="zones-h">${oti("pin")}Usar zonas</b><span>Divide cada cômodo em partes, como Estante ou Rack da TV.</span></div>
        <div class="oa">${switchHtml("zones-on", zonesOn(), "zones-h")}</div></li></ul>
    </section>` : ""}
    ${itensOn() || bensOn() ? `${garantiaPanel()}
    <section class="panel" id="p-anexos">
      <h2>${secIc("clip")}Anexos</h2>
      <ul class="opts"><li><div class="ot"><b id="anx-h">${oti("clip")}Usar anexos</b><span>Cada item ou bem guarda a nota fiscal, a garantia, o manual ou os documentos, em PDF ou foto.</span></div>
        <div class="oa">${switchHtml("anx-on", S.settings.anexos === true, "anx-h")}</div></li></ul>
    </section>` : ""}
    ${nfceIgnorarPanel()}
    ${moreShortcut()}`;
  }
  // 1.224.0, IN-R01: embaixo do Controlar garantia, o aviso no celular (desligado de início), com o Horário, o Quem recebe e o
  // Testar no meu celular dos outros avisos; não depende da IA
  const garAvisoOn = () => (itensOn() || bensOn()) && garOn() && S.settings.garantia_aviso === true;
  function garantiaPanel() {
    const on = garOn(), aviso = garAvisoOn(), hora = S.settings.garantia_hora || "10:00";
    return `<section class="panel" id="p-garantia">
      <h2>${secIc("calendar")}Garantia</h2>
      <ul class="opts"><li><div class="ot"><b id="gar-h">${oti("calendar")}Controlar garantia</b><span>Cada item ou bem guarda até quando vale a garantia.</span></div>
        <div class="oa">${switchHtml("gar-on", on, "gar-h")}</div></li>
      ${on ? `<li${aviso ? ' class="tem-sub"' : ""}><div class="ot"><b id="gar-aviso-h">${oti("send")}Avisar a garantia que vence</b><span>Uma mensagem no celular, 30 dias antes.</span></div>
        <div class="oa">${switchHtml("gar-aviso", aviso, "gar-aviso-h")}</div></li>` : ""}
      ${aviso ? `<li class="sub"><div class="sub-box aviso-quando">${horaHtml("gar-hora", hora)}
          <div class="aviso-quem" data-slot="gar-quem">${quemRecebe("garantia")}</div></div></li>` : ""}</ul>
    </section>`;
  }
  // 1.212.0 (o dono: "Na leitura NFce recurso de deixar fora alguns ncms e tipos por padrão, tipo alface, nunca vou querer
  // controlar… ou pelo NCM ou pelo nome… (talvez nas configurações?)"): a lista do Nunca controlar; ao ler a nota, o que casa
  // vem desmarcado (o servidor confere: nfce.ignorado)
  const ehNcm = (r) => /^\d{2,8}$/.test(r), ehEan = (r) => /^\d{12,14}$/.test(r);  // 1.214.0: e o EAN
  // 1.223.0: os 8 números do NCM aparecem com os pontos, como na nota (0705.19.00); guardado, só os números
  const ncmTxt = (r) => String(r).replace(/^(\d{4})(\d\d)(\d\d)$/, "$1.$2.$3");
  function nfceIgnorarPanel() {
    const l = S.settings.nfce_ignorar || [];
    return `<section class="panel" id="p-nfce">
      <h2>${secIc("receipt")}Nota fiscal</h2>
      <p class="lead">O que você nunca vai controlar, como alface ou pão, vem desmarcado ao ler a nota. Escreva um pedaço do nome, o NCM ou o código de barras do produto.</p>
      <div class="nfce-ign-add"><input id="nfce-ign-in" class="input" type="text" maxlength="60" autocomplete="off" enterkeyhint="done" placeholder="Nome, NCM ou código de barras" aria-label="Nome, NCM ou código de barras para nunca controlar">
        <button type="button" class="btn" data-act="nfce-ign-add">${ic("plus", "sm")}Adicionar</button></div>
      ${l.length ? `<ul class="nfce-ign-l" aria-label="Nunca controlar">${l.map((r, i) => `<li><span class="nfce-ign-t">${ic(ehNcm(r) || ehEan(r) ? "receipt" : "tag", "sm")}<span>${esc(ncmTxt(r))}${ehNcm(r) ? ' <small class="muted">NCM</small>' : ehEan(r) ? ' <small class="muted">código de barras</small>' : ""}</span></span>
        <button type="button" class="btn ghost icon" data-act="nfce-ign-x" data-v="${i}" aria-label="${esc(`Tirar ${ncmTxt(r)}`)}" title="Tirar">${ic("close", "sm")}</button></li>`).join("")}</ul>` : '<p class="muted nfce-ign-vazio">Nada na lista.</p>'}
    </section>`;
  }
  async function nfceIgnorar(lista, msg) {
    try {
      const out = await API.put("api/settings", { nfce_ignorar: lista });
      S.settings.nfce_ignorar = (out && out.nfce_ignorar) || lista;
      renderView(false);
      toast(msg);
      const i = $("#nfce-ign-in");
      if (i && /Adicionado/.test(msg)) i.focus();
    } catch (er) { fail(er); }
  }
  function nfceIgnorarAdd() {
    const i = $("#nfce-ign-in"), t = String((i && i.value) || "").replace(/\s+/g, " ").trim();
    if (!t) { if (i) i.focus(); return; }
    const l = S.settings.nfce_ignorar || [], so = t.replace(/[\s.]/g, "");
    if (l.some((r) => norm(r) === norm(so) || norm(r) === norm(t))) { toast("Já está na lista."); return; }
    nfceIgnorar([...l, t], `Adicionado: ${/^\d+$/.test(so) ? ncmTxt(so) : t}`);
  }
  // Atalho no celular (igual em todos os apps da família): o caminho do app no Home Assistant, para um ícone na tela inicial
  // que abre o app direto (Atalho fixado do app do Home Assistant no Android). Fora do Home Assistant, não aparece.
  function moreShortcut() {
    if (!S.atalho) return "";
    return `<section class="panel" id="p-atalho">
      <h2>${secIc("phone")}Atalho no celular</h2>
      <p class="lead">Um ícone na tela inicial do celular que abre o InventarIA direto.</p>
      <ol class="steps"><li>No app do Home Assistant: <b>Configurações › Aplicativo complementar › Gerenciar atalhos</b>.</li><li>Em <b>Atalho fixado</b>, escolha o tipo <b>Painel</b> e cole o <b>Caminho</b> abaixo.</li></ol>
      <div class="field atalho-f"><label for="atalho-c">${oti("external")}Caminho</label><div class="copy-row"><input id="atalho-c" class="input" readonly value="${esc(S.atalho)}">
        <button type="button" class="btn" data-act="copy-field" data-target="atalho-c">${ic("copy")}Copiar</button></div></div>
    </section>`;
  }
  // Copiar: em http o navegador não deixa (sem área de transferência): o texto fica selecionado e o aviso explica
  async function copyField(id) {
    const inp = document.getElementById(id);
    if (!inp) return;
    inp.focus(); inp.select();
    try {
      if (!navigator.clipboard) throw new Error("sem área de transferência");
      await navigator.clipboard.writeText(inp.value);
      toast("Copiado");
    } catch { toast("Toque e segure no texto para copiar"); }
  }
  // -- Categorias: uma tela própria, no menu Mais. 1.100.0 (o dono: "colocar cores nas categorias" e "padronizar as categorias
  // igual os outros, o do OdisseIA ficou bom"): uma linha por categoria, com o ícone na cor dela e quantos itens; o toque abre a
  // janela com o nome e a cor; no fim, Nova categoria
  function viewCats() {
    // 1.122.1 (o dono: "O + da barra também cria nessas telas. Tiro de todas?" "Sim"): a Nova categoria só na lista em que o +
    // da barra não cria (o openAddMenu: a da casa; só com os consumíveis, a deles), ou numa lista vazia
    // 1.169.0 (o dono, com o print das duas listas: "tirar nova categoria daqui, já que está lá em cima já"): a Nova categoria
    // fica só no alto (o + da barra, o Adicionar do computador e o F2), que pergunta de qual lista (openCatName); no fim, só
    // numa lista vazia. Desfaz a 1.122.8 (a Nova categoria no fim das duas listas)
    const linhas = (pares, cons) => pares.map(([k, v]) => {
      const n = D.catTotals.get(k)?.count || 0;
      return `<button type="button" class="catrow" data-resultado data-act="cat-open" data-cat="${esc(k)}"><span class="cat-tile" data-accent="${esc(corCat(k))}">${ic("tag")}</span>
        <span class="mb"><b>${esc(v)}</b><span>${n ? plural(n, cons ? "consumível" : "item", cons ? "consumíveis" : "itens") : cons ? "Nenhum consumível" : "Nenhum item"}</span></span>${ic("chev", "sm")}</button>`;
    }).join("") + (!pares.length ? `<div class="nova-fim"><button type="button" class="btn nova nova-cat" data-act="cat-new"${cons ? ' data-kind="consumiveis"' : ""}>${ic("plus")}Nova categoria</button></div>` : "");
    // 1.134.0 (o dono, com o print das Categorias: "criar opção para abrir tudo e fechar tudo"): ao lado da busca; com um cartão
    // só (sem os consumíveis), aparece também (data-min="1")
    const dobrar = `<button type="button" class="dobrar-tudo" data-cabecas="section.panel > h2" data-escopo=".mscreen.cats" data-min="1" hidden></button>`;
    return `${campoBusca("cats", "Procurar categoria", dobrar)}
    <section class="panel" id="p-cats">
      <h2>${secIc("tag")}Categorias de itens <span class="cnt">${CATS.length}</span></h2>
      <div class="catlist" data-resultados>${linhas(CATS, false)}</div>
    </section>
    ${consOn() ? `<section class="panel" id="p-cats-cons">
      <h2>${secIc("drop")}Categorias dos consumíveis <span class="cnt">${CCATS.length}</span></h2>
      <div class="catlist">${linhas(CCATS, true)}</div>
    </section>` : ""}`;
  }
  // a janela de uma categoria (nova, ou a que foi tocada): o nome e a cor; Apagar fica embaixo, à esquerda. As fixas (Eletrônicos,
  // Utilidades e Veículos: as novidades e os recursos) mudam só a cor; Outros não se apaga. kind "consumiveis": uma dos consumíveis
  function openCatName(id = null, kind = "") {
    let cons = kind === "consumiveis" || !!(id && CCAT[id]);
    const old = id ? CAT[id] || CCAT[id] : "", fixa = !!id && FIXED_CATS.includes(id), outros = id === "outros" || id === "c-outros";
    const cor0 = id ? corCat(id) : corLivre(cons);
    // 1.169.0: a nova, com os itens (ou os bens) e os consumíveis em uso, escolhe a lista (o Tipo); de início, a do kind
    const escolhe = !id && consOn() && (itensOn() || bensOn());
    const tipoBtns = () => [["", "tag", "Itens"], ["consumiveis", "drop", "Consumíveis"]].map(([k, i, t]) =>
      `<button type="button" data-cn-tipo="${k}" aria-pressed="${(k === "consumiveis") === cons}">${ic(i, "sm")}<span>${t}</span></button>`).join("");
    const entry = openDialog({
      cls: "modal narrow", label: id ? "Editar categoria" : "Nova categoria",
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("tag", id ? "Editar categoria" : "Nova categoria")}</h2><button class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <form class="dlg-b" data-cn><div class="dobrar-linha dt-janela"><button type="button" class="dobrar-tudo" data-cabecas=".field.dobravel > [aria-expanded]" data-escopo="^.dlg-b" data-min="1" tabindex="-1" hidden></button></div><div class="form">
          ${fixa ? `<div><p class="news-of">${esc(old)}</p><p class="help">As novidades e os recursos usam esta categoria: o nome não muda.</p></div>`
            : `<div class="field"><label for="cn-name">Nome</label><textarea id="cn-name" class="input grow" rows="1" name="name" aria-required="true" maxlength="60" placeholder="${cons ? "Ex.: Piscina" : "Ex.: Ferramentas"}" autocomplete="off">${esc(old)}</textarea></div>`}
          ${escolhe ? `<div class="field"><span class="lbl" id="cn-tipo-l">Tipo</span><div class="seg cn-tipo" role="group" aria-labelledby="cn-tipo-l">${tipoBtns()}</div></div>` : ""}
          ${campoCor("cn-cor", cor0)}
          <div class="formerr" data-err hidden></div>
        </div></form>
        <div class="dlg-f">${id && !fixa && !outros ? `<button class="btn danger so-ic" data-del aria-label="Apagar" title="Apagar">${ic("trash")}</button>` : ""}${id ? "" : `<button type="button" class="btn outro" data-outro>${ic("plus")}Adicionar e abrir outro</button>`}<button class="btn primary" data-ok>${ic(id ? "check" : "plus")}${id ? "Salvar" : "Adicionar"}</button></div></div>`,
    });
    const form = $("[data-cn]", entry.dlg), err = $("[data-err]", entry.dlg);
    if (!fixa) cursorNo(form.name, !id);
    // 1.179.0 (o dono: "Cadê os adicionar e abrir outra?"): na nova, o outro grava e deixa a janela limpa, com a próxima cor livre
    const go = async (outro = false) => {
      const name = fixa ? old : form.name.value.trim(), cor = (form.querySelector("input[name=cor]:checked") || {}).value || cor0;
      if (!name) { err.hidden = false; err.textContent = "Dê um nome à categoria."; recusar(form.name); return; }
      if (id && name === old && cor === cor0) { requestClose(entry, { force: true }); return; }
      try {
        const corpo = fixa ? { cor } : { name, cor };
        const res = id ? await API.put(`api/cats/${encodeURIComponent(id)}`, corpo) : await API.post("api/cats", { ...corpo, ...(cons ? { kind: "consumiveis" } : {}) });
        setRev(res.rev); applyCats(res.cats, res.consCats || null); derive();
        if (outro && !id) {
          refreshAll();
          form.name.value = ""; err.hidden = true;
          const livre = form.querySelector(`input[name=cor][value="${corLivre(cons)}"]`);
          if (livre) livre.checked = true;
          janelaAdicionou(res.cat.name);
          toast("Adicionado. Pode adicionar o próximo.");
          return;
        }
        if (!id) JAN.salvo = res.cat.name; // 1.226.3: o Adicionar do CorrerIA diz «Salvo no InventarIA»
        finalizeThen(entry, () => { refreshAll(); toast(!id ? `${res.cat.name} criada` : name !== old ? "Categoria renomeada" : "Categoria salva"); });
      } catch (e) { err.hidden = false; err.textContent = e.message; }
    };
    form.addEventListener("submit", (e) => { e.preventDefault(); go(); });
    guardaCampos(entry); // 1.121.0: «Salvar as mudanças?»
    // 1.169.0: trocar o Tipo muda o exemplo do nome e, se a cor não foi escolhida, a cor (a menos usada daquela lista)
    let corMexida = false;
    form.addEventListener("change", (e) => { if (e.target.name === "cor") corMexida = true; });
    entry.dlg.addEventListener("click", (e) => {
      const tb = e.target.closest("[data-cn-tipo]");
      if (tb) {
        cons = tb.dataset.cnTipo === "consumiveis";
        $$("[data-cn-tipo]", entry.dlg).forEach((b) => b.setAttribute("aria-pressed", String(b === tb)));
        form.name.placeholder = cons ? "Ex.: Piscina" : "Ex.: Ferramentas";
        if (!corMexida) { const r = form.querySelector(`input[name=cor][value="${corLivre(cons)}"]`); if (r) r.checked = true; }
        valoresCampos(entry.dlg);
      }
      if (e.target.closest("[data-x]")) requestClose(entry);
      if (e.target.closest("[data-ok]")) go();
      if (e.target.closest("[data-outro]")) go(true);
      if (e.target.closest("[data-del]")) finalizeThen(entry, () => deleteCat(id));
    });
  }
  async function deleteCat(id) {
    const name = CAT[id] || CCAT[id], n = D.catTotals.get(id)?.count || 0;
    if (!name) return;
    const ok = await confirmBox({ title: `Apagar ${name}?`, body: n ? `${plural(n, "item vai", "itens vão")} para ${esc((CCAT[id] ? CCAT["c-outros"] : CAT.outros) || "Outros")}.` : "", ok: "Apagar categoria", danger: true });
    if (!ok) return;
    try {
      await API.del(`api/cats/${encodeURIComponent(id)}`);
      await loadData(); refreshAll();
      toast(`${name} apagada`);
    } catch (e) { fail(e); }
  }
  // Trocar de aba substitui o endereço (não enche o histórico: Voltar sai de Mais) e mantém as abas no alto.
  function setMoreTab(k) {
    k = moreTab(k);
    if (base.name !== "data" || moreTab(base.tab) === k) return;
    const y = window.scrollY;
    const anchor = $("#view .more-anchor"), tabs = $("#view .more-tabs");
    const natural = anchor && tabs ? anchor.getBoundingClientRect().top + window.scrollY + (parseFloat(getComputedStyle(tabs).marginTop) || 0) : 0;
    base = { ...base, tab: k };
    try { history.replaceState(history.state, "", hashOf(base)); } catch { /* ok */ }
    renderView(false);
    window.scrollTo(0, Math.min(y, natural));
    $(`#mt-${k}`)?.focus({ preventScroll: true });
    showMoreTab();
  }
  // a barra de abas rola para o lado no celular estreito: a aba escolhida fica à vista
  function showMoreTab() {
    const bar = $("#view .more-tabs"), on = bar && $('[aria-selected="true"]', bar);
    if (!on) return;
    const l = on.offsetLeft, r = l + on.offsetWidth;
    if (l < bar.scrollLeft) bar.scrollLeft = l - 8;
    else if (r > bar.scrollLeft + bar.clientWidth) bar.scrollLeft = r - bar.clientWidth + 8;
  }

  // 1.96.0: a Memória da IA (Integrações, depois do IA): uma lista só, de todos os apps da casa, na pasta share
  function renderMemoria(slot, r) {
    const lista = (r && r.lista) || [];
    slot.innerHTML = `<label class="field mem-campo"><span class="lbl">${oti("edit")}O que lembrar</span>
        <textarea class="input" id="mem-texto" rows="1" maxlength="240" placeholder="Creme é sempre da categoria Higiene"></textarea></label>
      <div class="sec-acao"><button class="btn nova" data-act="mem-add">${ic("plus")}Adicionar na memória</button></div>
      ${lista.length > 1 ? campoBusca("mem", "Procurar na memória") : ""}
      ${lista.length ? `<ul class="opts mem-lista">${lista.map((x) => `<li><div class="ot"><b>${esc(x.texto)}</b><span>${esc([shortDateTime(x.em), x.app, x.quem].filter(Boolean).join(" · "))}</span></div>
        <div class="oa"><button class="btn icon" data-act="mem-del" data-mid="${esc(x.id)}" tabindex="-1" aria-label="Apagar">${ic("trash")}</button></div></li>`).join("")}</ul>` : ""}`;
    aplicarBuscas();
  }
  async function memoriaAcao(corpo, ok) {
    const slot = $('#view [data-slot="memoria-ia"]');
    try {
      const r = await API.post("api/memoria-ia", corpo);
      if (slot && document.contains(slot)) renderMemoria(slot, r);
      toast(ok);
    } catch (err) { toast(err.message || "Não consegui salvar."); }
  }

  async function loadDataPanels() {
    // 1.121.0: procurando, todas as abas estão na tela (e os cartões que se carregam depois também)
    const tab = temBusca("config") ? "tudo" : moreTab(base.tab), em = (t) => tab === t || tab === "tudo";
    const mslot = em("integracoes") ? $('#view [data-slot="memoria-ia"]') : null;
    if (mslot) API.get("api/memoria-ia").then((r) => { if (document.contains(mslot)) renderMemoria(mslot, r); })
      .catch((e) => { if (document.contains(mslot)) mslot.innerHTML = naoVeio(e); });
    if (em("opcoes")) { loadNewsTargets(); loadAppsDet(); }
    if (em("integracoes") && S.busca && S.busca.recall_aviso) loadPeople(); // 1.186.0: o Quem recebe da conferência de recall
    const bslot = em("dados") ? $('#view [data-slot="backups"]') : null;
    const aslot = em("integracoes") ? $('#view [data-slot="ai-panel"]') : null;
    if (bslot) try {
      const b = await API.get("api/backups");
      if (document.contains(bslot)) {
        // 1.118.0 (PADROES.md: "o restaurar backup deve estar dentro de um botão de backups, igual o ver versões")
        // 1.217.0: o Ver backups é de quem administra; sozinho, o Criar backup fica como os outros botões da aba
        const dono = administra();
        bslot.innerHTML = `<div class="sec-acao${dono ? " dois" : ""}"><button class="btn primary" data-act="backup-create"${b.available === false || S.naoAbriu ? " disabled" : ""}>${ic("archive")}Criar backup</button>${dono ? `
          <button class="btn" data-act="backups">${ic("archive-restore")}Ver backups</button>` : ""}</div>
          ${b.available === false ? `<p class="help">${esc(SEM_SHARE)}</p>` : b.sem_espaco && S.settings.backup_auto !== false ? `<p class="help">${esc(SEM_ESPACO)}</p>` : ""}`;
      }
    } catch (e) { bslot.innerHTML = naoVeio(e); }
    if (aslot) { const st = await aiStatus(true); if (document.contains(aslot)) { renderAiPanel(aslot, st); paintVoiceLead(); } }
    showMoreTab();
    const vslot = em("integracoes") ? $('#view [data-slot="voice-panel"]') : null;
    if (vslot) { renderVoicePanel(vslot); }
    const uslot = em("integracoes") ? $('#view [data-slot="usage"]') : null;
    if (uslot) {
      try { usageData = PREVIEW ? usageExample() : await API.get("api/ai/usage"); if (document.contains(uslot)) renderUsage(uslot); }
      catch (e) { if (document.contains(uslot)) uslot.innerHTML = naoVeio(e); }
    }
    if (em("integracoes")) loadExtApis();
    aplicarBuscas(); // 1.121.0: os cartões que chegaram depois também passam pela busca
  }
  const OCULTO_CHAVE = "••••••••••••••••";
  let extInteg = null;
  function faixaCotaApi(rot, usadas, limite, restam, unid) {
    const u = Math.max(0, Number(usadas) || 0), lim = Math.max(1, Number(limite) || 1);
    const r = Math.max(0, Number(restam != null ? restam : lim - u) || 0);
    const pct = Math.min(100, Math.round((u * 100) / lim));
    const cls = pct >= 90 || r === 0 ? " erro" : pct >= 70 ? " aviso" : "";
    return `<div class="api-cota${cls}">
      <div class="api-cota-top"><span class="api-cota-k">${esc(rot)}</span><b class="api-cota-v">${u.toLocaleString("pt-BR")} de ${lim.toLocaleString("pt-BR")} ${esc(unid)}</b><span class="api-cota-r">restam ${r.toLocaleString("pt-BR")}</span></div>
      <div class="api-cota-bar" aria-hidden="true"><i style="width:${pct}%"></i></div>
    </div>`;
  }
  // 1.197.0 (o dono: "no inventaria ter nos graficos as cotas de integrações das integrações do inventaria";
  // "tirar da tela de config, deve ir para gráficos, no mesmo padrão do correria"): barras iguais ao CorrerIA
  function cotasGraficoHtml(j) {
    if (!j) return "";
    const vis = j.vision || {}, sp = j.serpapi || {}, si5 = j.si5 || {}, rows = [];
    if (vis.tem_chave) {
      const c = vis.cota || { usadas: 0, limite: 1000, restam: 1000 };
      const u = Number(c.usadas) || 0, lim = Number(c.limite) || 1000, r = Number(c.restam != null ? c.restam : Math.max(0, lim - u));
      const pct = Math.min(100, Math.round((u * 100) / Math.max(1, lim)));
      rows.push({ nome: "Google Cloud Vision", val: `${u.toLocaleString("pt-BR")}/${lim.toLocaleString("pt-BR")}`, pct, sub: `restam ${r.toLocaleString("pt-BR")} fotos no mês`, alerta: pct >= 80 || r === 0 });
    }
    if (sp.tem_chave) {
      const c = sp.cota;
      if (c && c.mes) {
        const u = Number(c.usadas) || 0, lim = Number(c.mes) || 250, r = Number(c.restam != null ? c.restam : Math.max(0, lim - u));
        const pct = Math.min(100, Math.round((u * 100) / Math.max(1, lim)));
        rows.push({ nome: "SerpApi (Google Shopping e Imagens)", val: `${u.toLocaleString("pt-BR")}/${lim.toLocaleString("pt-BR")}`, pct, sub: `restam ${r.toLocaleString("pt-BR")} buscas no mês`, alerta: pct >= 80 || r === 0 });
      } else {
        rows.push({ nome: "SerpApi (Google Shopping e Imagens)", val: "Ligado", pct: 0, sub: "Toque em Testar em Configurações › Integrações para ver o limite.", alerta: false });
      }
    }
    if (si5.tem_chave) {
      const c = si5.cota || { usadas: 0, limite: 30, restam: 30 };
      const u = Number(c.usadas) || 0, lim = Number(c.limite) || 30, r = Number(c.restam != null ? c.restam : Math.max(0, lim - u));
      const pct = Math.min(100, Math.round((u * 100) / Math.max(1, lim)));
      rows.push({ nome: "SI5 Global (códigos de barras)", val: `${u.toLocaleString("pt-BR")}/${lim.toLocaleString("pt-BR")}`, pct, sub: `restam ${r.toLocaleString("pt-BR")} consultas hoje`, alerta: pct >= 80 || r === 0 });
    }
    if (!rows.length) return "";
    rows.sort((a, b) => b.pct - a.pct);
    const nAl = rows.filter((x) => x.alerta).length;
    const resumo = nAl ? `${nAl} perto do limite` : `${rows.length} ${rows.length === 1 ? "integração configurada" : "integrações configuradas"}`;
    return `<section class="panel" id="g-cotas">
      <h2>${secIc("gauge")}Cotas das integrações</h2>
      <p class="lead">${esc(resumo)}.</p>
      <ul class="vis-bar">${rows.map((x) => `<li${x.alerta ? ' class="atrasado"' : ""}>
        <div class="vis-b-l"><span>${esc(x.nome)}</span><b>${esc(x.val)}</b></div>
        <span class="vis-b-t"><i style="width:${x.pct}%"></i></span>
        <small>${esc(x.sub)}</small>
      </li>`).join("")}</ul>
    </section>`;
  }
  function renderExtApis(j) {
    const tinhaCotas = !!cotasGraficoHtml(extInteg);
    extInteg = j || { vision: {}, serpapi: {}, si5: {} };
    const vis = extInteg.vision || {}, sp = extInteg.serpapi || {}, si5 = extInteg.si5 || {};
    S.apis = { vision: !!vis.tem_chave, serpapi_fotos: !!sp.tem_chave && sp.fotos !== false, serpapi_mercado: !!sp.tem_chave && sp.mercado !== false, si5: !!si5.tem_chave };
    if (base.name === "charts") {
      const temAgora = !!cotasGraficoHtml(extInteg);
      const sec = $("#g-cotas");
      if (temAgora !== tinhaCotas || (temAgora && !sec)) { renderView(false); return; }
      if (sec && temAgora) {
        const tmp = document.createElement("div");
        tmp.innerHTML = cotasGraficoHtml(extInteg);
        if (tmp.firstElementChild) {
          const fechado = sec.classList.contains("fechada");
          sec.replaceWith(tmp.firstElementChild);
          foldPanels();
          if (fechado) $("#g-cotas")?.classList.add("fechada");
        }
      }
    }
    const vslot = $('#view [data-slot="vision-panel"]');
    if (vslot) {
      const vc = vis.cota || (vis.tem_chave ? { usadas: 0, limite: 1000, restam: 1000 } : null);
      const vst = PREVIEW ? "No Home Assistant, cole aqui a chave do Google Cloud Vision."
        : vis.tem_chave ? "Ligado · usado como pista para a IA nas fotos." : "Desligado.";
      vslot.innerHTML = `<p class="api-st${vis.tem_chave ? " ok" : ""}" id="vis-st">${esc(vst)}</p>
        ${vis.tem_chave && vc ? faixaCotaApi("Usado neste mês", vc.usadas, vc.limite, vc.restam, "fotos") : ""}
        <div class="field"><label for="vis-key">${oti("key")}Chave${vis.tem_chave ? ' <span class="api-badge">Guardada</span>' : ""}</label>
          <input id="vis-key" class="input" type="password" autocomplete="off" spellcheck="false" value="${vis.tem_chave ? OCULTO_CHAVE : ""}" placeholder="${vis.tem_chave ? "" : "Cole aqui"}"></div>
        <div class="api-acoes"><button type="button" class="btn primary" data-api-act="vis-save">${ic("check")}Salvar e testar</button>
          <button type="button" class="btn" data-api-act="vis-test">${ic("refresh")}Testar</button>
          ${vis.tem_chave ? `<button type="button" class="btn danger" data-api-act="vis-del">${ic("trash")}Apagar</button>` : ""}</div>`;
      const vk = $("#vis-key", vslot);
      if (vk) {
        vk.addEventListener("focus", () => { if (vk.value === OCULTO_CHAVE) vk.value = ""; });
        vk.addEventListener("blur", () => { if (!vk.value && vis.tem_chave) vk.value = OCULTO_CHAVE; });
      }
    }
    const sslot = $('#view [data-slot="serpapi-panel"]');
    if (sslot) {
      const sc = sp.cota, ft = sp.fotos !== false, mc = sp.mercado !== false;
      const sst = PREVIEW ? "No Home Assistant, cole aqui a chave do SerpApi."
        : sp.tem_chave ? `Ligado (${ft && mc ? "Preço de mercado e Fotos" : mc ? "Preço de mercado" : ft ? "Fotos" : "nenhuma opção ligada"}).` : "Desligado.";
      sslot.innerHTML = `<p class="api-st${sp.tem_chave && (ft || mc) ? " ok" : ""}" id="serp-st">${esc(sst)}</p>
        ${sp.tem_chave && sc && sc.mes ? faixaCotaApi("Usado neste mês", sc.usadas || 0, sc.mes, sc.restam, "buscas") : ""}
        <div class="field"><label for="serp-key">${oti("key")}Chave${sp.tem_chave ? ' <span class="api-badge">Guardada</span>' : ""}</label>
          <input id="serp-key" class="input" type="password" autocomplete="off" spellcheck="false" value="${sp.tem_chave ? OCULTO_CHAVE : ""}" placeholder="${sp.tem_chave ? "" : "Cole aqui"}"></div>
        ${sp.tem_chave ? `<div class="sub-box api-sub"><p class="sub-tit">${oti("search")}Onde o SerpApi é usado no InventarIA</p><ul class="opts">
          <li><div class="ot"><b id="serp-mc-h">${oti("wallet")}Preço de mercado (usados)</b><span>Pesquisa anúncios novos e usados na ficha do item, em Pôr à venda e em ${pesqNome()}. Cada item usa de 2 a 4 buscas.</span></div>
            <div class="oa">${switchHtml("serp-mercado", mc, "serp-mc-h")}</div></li>
          <li><div class="ot"><b id="serp-ft-h">${oti("image")}Fotos da internet</b><span>Busca fotos no Google Imagens na ficha do item.</span></div>
            <div class="oa">${switchHtml("serp-fotos", ft, "serp-ft-h")}</div></li>
        </ul></div>` : ""}
        <div class="api-acoes"><button type="button" class="btn primary" data-api-act="serp-save">${ic("check")}Salvar e testar</button>
          <button type="button" class="btn" data-api-act="serp-test">${ic("refresh")}Testar</button>
          ${sp.tem_chave ? `<button type="button" class="btn danger" data-api-act="serp-del">${ic("trash")}Apagar</button>` : ""}</div>`;
      const sk = $("#serp-key", sslot);
      if (sk) {
        sk.addEventListener("focus", () => { if (sk.value === OCULTO_CHAVE) sk.value = ""; });
        sk.addEventListener("blur", () => { if (!sk.value && sp.tem_chave) sk.value = OCULTO_CHAVE; });
      }
    }
    const islot = $('#view [data-slot="si5-panel"]');
    if (islot) {
      const ic5 = si5.cota || (si5.tem_chave ? { usadas: 0, limite: 30, restam: 30 } : null);
      const ist = PREVIEW ? "No Home Assistant, cole aqui a chave da SI5 Global."
        : si5.tem_chave ? "Ligado · usado nas notas fiscais." : "Desligado.";
      islot.innerHTML = `<p class="api-st${si5.tem_chave ? " ok" : ""}" id="si5-st">${esc(ist)}</p>
        ${si5.tem_chave && ic5 ? faixaCotaApi("Usado hoje", ic5.usadas, ic5.limite, ic5.restam, "consultas") : ""}
        <div class="field"><label for="si5-key">${oti("key")}Chave${si5.tem_chave ? ' <span class="api-badge">Guardada</span>' : ""}</label>
          <input id="si5-key" class="input" type="password" autocomplete="off" spellcheck="false" value="${si5.tem_chave ? OCULTO_CHAVE : ""}" placeholder="${si5.tem_chave ? "" : "Cole aqui"}"></div>
        <div class="api-acoes"><button type="button" class="btn primary" data-api-act="si5-save">${ic("check")}Salvar e testar</button>
          <button type="button" class="btn" data-api-act="si5-test">${ic("refresh")}Testar</button>
          ${si5.tem_chave ? `<button type="button" class="btn danger" data-api-act="si5-del">${ic("trash")}Apagar</button>` : ""}</div>`;
      const ik = $("#si5-key", islot);
      if (ik) {
        ik.addEventListener("focus", () => { if (ik.value === OCULTO_CHAVE) ik.value = ""; });
        ik.addEventListener("blur", () => { if (!ik.value && si5.tem_chave) ik.value = OCULTO_CHAVE; });
      }
    }
  }
  async function loadExtApis() {
    if (PREVIEW) { renderExtApis({ vision: { tem_chave: false }, serpapi: { tem_chave: false, fotos: true, mercado: true }, si5: { tem_chave: false } }); return; }
    try { renderExtApis(await API.get("api/integracoes")); }
    catch (e) { naoCarregou(e, "vision-panel", "serpapi-panel", "si5-panel"); } // 1.216.0: antes, «Carregando…» para sempre
  }
  document.addEventListener("click", async (e) => {
    const btn = e.target.closest && e.target.closest("[data-api-act]");
    if (!btn) return;
    if (PREVIEW) { toast("Só no Home Assistant."); return; }
    const act = btn.dataset.apiAct;
    const setSt = (id, msg, ok) => { const el = $(id); if (!el) return; el.className = "api-st" + (ok === true ? " ok" : ok === false ? " bad" : ""); el.textContent = msg; };
    if (act === "vis-save") {
      const k = ($("#vis-key")?.value || "").trim();
      if (!k) { setSt("#vis-st", "Cole a chave do Google Cloud Vision.", false); return; }
      try {
        if (k !== OCULTO_CHAVE) renderExtApis(await API.put("api/integracoes", { vision: { key: k.replace(/\s/g, "") } }));
        setSt("#vis-st", "Testando com o Google Cloud Vision…");
        const r = await API.post("api/integracoes/testar", { servico: "vision" });
        if (r.cota && extInteg) { extInteg.vision = { ...extInteg.vision, cota: r.cota }; renderExtApis(extInteg); }
        setSt("#vis-st", r.msg || "Sem resposta.", !!r.ok);
      } catch (err) { setSt("#vis-st", err.message, false); }
    } else if (act === "vis-test") {
      setSt("#vis-st", "Testando com o Google Cloud Vision…");
      try {
        const r = await API.post("api/integracoes/testar", { servico: "vision" });
        if (r.cota && extInteg) { extInteg.vision = { ...extInteg.vision, cota: r.cota }; renderExtApis(extInteg); }
        setSt("#vis-st", r.msg || "Sem resposta.", !!r.ok);
      } catch (err) { setSt("#vis-st", err.message, false); }
    } else if (act === "vis-del") {
      try { renderExtApis(await API.put("api/integracoes", { vision: null })); toast("Chave do Google Cloud Vision apagada."); }
      catch (err) { toast(err.message); }
    } else if (act === "serp-save") {
      const k = ($("#serp-key")?.value || "").trim();
      if (!k) { setSt("#serp-st", "Cole a chave do SerpApi.", false); return; }
      try {
        if (k !== OCULTO_CHAVE) renderExtApis(await API.put("api/integracoes", { serpapi: { key: k.replace(/\s/g, "") } }));
        setSt("#serp-st", "Testando com o SerpApi…");
        const r = await API.post("api/integracoes/testar", { servico: "serpapi" });
        if (r.cota && extInteg) { extInteg.serpapi = { ...extInteg.serpapi, cota: r.cota }; renderExtApis(extInteg); }
        setSt("#serp-st", r.msg || "Sem resposta.", !!r.ok);
      } catch (err) { setSt("#serp-st", err.message, false); }
    } else if (act === "serp-test") {
      setSt("#serp-st", "Testando com o SerpApi…");
      try {
        const r = await API.post("api/integracoes/testar", { servico: "serpapi" });
        if (r.cota && extInteg) { extInteg.serpapi = { ...extInteg.serpapi, cota: r.cota }; renderExtApis(extInteg); }
        setSt("#serp-st", r.msg || "Sem resposta.", !!r.ok);
      } catch (err) { setSt("#serp-st", err.message, false); }
    } else if (act === "serp-del") {
      try { renderExtApis(await API.put("api/integracoes", { serpapi: null })); toast("Chave do SerpApi apagada."); }
      catch (err) { toast(err.message); }
    } else if (act === "si5-save") {
      const k = ($("#si5-key")?.value || "").trim();
      if (!k) { setSt("#si5-st", "Cole a chave da SI5 Global.", false); return; }
      try {
        if (k !== OCULTO_CHAVE) renderExtApis(await API.put("api/integracoes", { si5: { key: k.replace(/\s/g, "") } }));
        setSt("#si5-st", "Testando com a SI5 Global…");
        const r = await API.post("api/integracoes/testar", { servico: "si5" });
        if (r.cota && extInteg) { extInteg.si5 = { ...extInteg.si5, cota: r.cota }; renderExtApis(extInteg); }
        setSt("#si5-st", r.msg || "Sem resposta.", !!r.ok);
      } catch (err) { setSt("#si5-st", err.message, false); }
    } else if (act === "si5-test") {
      setSt("#si5-st", "Testando com a SI5 Global…");
      try {
        const r = await API.post("api/integracoes/testar", { servico: "si5" });
        if (r.cota && extInteg) { extInteg.si5 = { ...extInteg.si5, cota: r.cota }; renderExtApis(extInteg); }
        setSt("#si5-st", r.msg || "Sem resposta.", !!r.ok);
      } catch (err) { setSt("#si5-st", err.message, false); }
    } else if (act === "si5-del") {
      try { renderExtApis(await API.put("api/integracoes", { si5: null })); toast("Chave da SI5 Global apagada."); }
      catch (err) { toast(err.message); }
    }
  });
  document.addEventListener("change", async (e) => {
    const t = e.target;
    if (!t || !t.dataset || (t.dataset.input !== "serp-fotos" && t.dataset.input !== "serp-mercado")) return;
    if (PREVIEW) return;
    const patch = t.dataset.input === "serp-fotos" ? { fotos: !!t.checked } : { mercado: !!t.checked };
    try { renderExtApis(await API.put("api/integracoes", { serpapi: patch })); } catch (err) { toast(err.message); }
  });
  const fmtSize = (n) => (n > 1048576 ? `${(n / 1048576).toLocaleString("pt-BR", { maximumFractionDigits: 1 })} MB` : `${Math.max(1, Math.round(n / 1024))} KB`);

  // ------------------------------------------------------------------ IA
  let aiCache = { at: 0, data: null };
  // 1.184.0: o Claude e o Gemini do CorrerIA (central_ia.py): o mesmo nome em todos os apps
  const IA_CENTRAL = { "correria.claude": "Claude pelo CorrerIA", "correria.gemini": "Gemini pelo CorrerIA" };
  const usd = (v) => `US$\u00a0${(v >= 0.01 ? v.toFixed(2) : v.toFixed(4)).replace(".", ",")}`;
  async function aiStatus(force = false) {
    if (!force && aiCache.data && Date.now() - aiCache.at < 60000) return aiCache.data;
    try { aiCache = { at: Date.now(), data: await API.get("api/ai/status") }; } catch (e) { aiCache = { at: Date.now(), data: { ready: false, reason: "error", message: e.message, entities: [] } }; }
    return aiCache.data;
  }
  // Falar: quem separa os itens é a IA, se houver uma pronta (como no openCatalog); sem ela, o app, pelas vírgulas
  const voiceSplit = (st) => (st && !st.ready ? "o app separa pelas vírgulas" : "a IA separa os itens");
  // 1.80.0: o cartão Falar tem o texto dos outros apps; quem separa os itens aparece na linha de quem transcreve
  function paintVoiceLead() { const slot = $('#view [data-slot="voice-panel"]'); if (slot && S.voice) renderVoicePanel(slot); }
  function aiReasonText(st) {
    switch (st.reason) {
      case "no_api": return NO_API;  // 1.186.0: sem «API» (o texto do servidor)
      case "no_entity": return "Nenhuma integração de IA encontrada no Home Assistant.";
      case "no_vision": return st.selected || st.chat ? "A IA escolhida não aceita fotos. Escolha outra para ler fotos." : "As IAs configuradas não aceitam fotos.";
      case "error": return st.message || "Não consegui consultar o Home Assistant.";
      case "preview": return "Na prévia, a leitura é simulada.";
      case "gone": return st.gone; // 1.184.0: o Claude ou o Gemini do CorrerIA que saiu (fica escolhido, sem outra no lugar)
      default: { const e = (st.entities || []).find((x) => x.id === (st.selected || st.chat)); return (e ? `Usando ${e.name}.` : "Usando a IA preferida do Home Assistant.") + (st.missing ? " A escolhida saiu do Home Assistant." : "") + (st.gone ? ` ${st.gone}` : ""); }
    }
  }
  const AI_STEPS = `<ol class="steps">
    <li>No Home Assistant, abra Configurações › Dispositivos e serviços › Adicionar integração.</li>
    <li>Escolha a IA: Anthropic para o Claude, OpenAI, Google Gemini ou Ollama, que roda em casa e é de graça. Cole a chave quando o Home Assistant pedir.</li>
    <li>Na integração, adicione uma tarefa de IA. Para ler fotos, escolha um modelo que entenda imagens.</li>
    <li>Escolha essa IA aqui, em Mais › Configurações › Integrações.</li></ol>`;
  function renderAiPanel(slot, st) {
    if (st.preview) {
      slot.innerHTML = `<ul class="opts"><li><div class="ot"><b><span class="status warn"><i></i>Exemplo simulado na prévia</span></b><span>Na prévia, a leitura é simulada.</span></div></li></ul><div class="ai-como"><b>Como configurar no Home Assistant</b>${AI_STEPS}</div>`;
      return;
    }
    const ents = st.entities || [], agents = st.agents || [];
    const cls = st.ready ? "ok" : st.reason === "no_vision" ? "warn" : "bad";
    const opt = (e, sel) => `<option value="${esc(e.id)}"${e.id === sel ? " selected" : ""}>${esc(e.name)}</option>`;
    // 1.184.0: o Claude ou o Gemini do CorrerIA que saiu fica na caixa só com o nome (o porquê vai no alto do cartão: um
    // sufixo depois do nome cortava no celular de 390 px)
    const saiu = (sel, lista = ents) => (sel && IA_CENTRAL[sel] && !lista.some((e) => e.id === sel) ? `<option value="${esc(sel)}" selected>${esc(IA_CENTRAL[sel])}</option>` : "");
    // 1.188.0 (o dono: «no inventaria não deveria aparecer no para pesquisar na internet o Claude pelo Correria?»; «Sim,
    // Claude ou Gemini»): na de pesquisar, as do CorrerIA só com o CorrerIA que pesquisa (o pesquisar das entidades, do
    // central.json); com o CorrerIA antigo, ficam fora dela, e a escolhida que perdeu o pesquisar é a que saiu
    const paraPesquisar = ents.filter((e) => !e.central || e.pesquisar), correriaPesquisa = ents.some((e) => e.central && e.pesquisar);
    // 1.186.0 (o dono: "no inventaria a IA deixa igual aqui, o titulo 'para conversar' em cima e o campo embaixo"): como no
    // GerencIA e no OdisseIA, o nome em cima e a caixa embaixo, na largura do quadro, sem a dica de cada uma; embaixo da de
    // pesquisar, uma linha só (os passos da busca na web ficam na Documentação)
    const nota = correriaPesquisa ? "Para pesquisar, as IAs do Home Assistant precisam da busca na web ligada lá."
      : IA_CENTRAL[st.chat] && !st.search ? `Para o ${IA_CENTRAL[st.chat]} pesquisar na internet, atualize o CorrerIA. Ou escolha aqui uma IA do Home Assistant com a busca na web.`
      : "Para pesquisar, a IA precisa da busca na web ligada no Home Assistant.";
    slot.innerHTML = `<ul class="opts">
      <li><div class="ot"><b><span class="status ${cls}"><i></i>${st.ready ? "Pronta para ler fotos" : "Não configurada"}</span></b><span>${esc(aiReasonText(st))}</span></div>
</li></ul>
      ${ents.length || agents.length ? `<div class="ia-campos">
      ${ents.length ? `<div class="field"><label for="ai-chat">${oti("chat")}Para conversar</label><select id="ai-chat" class="select" data-input="ai-chat">
          <option value="">Padrão do Home Assistant</option>
          ${ents.map((e) => opt(e, st.chat)).join("")}${saiu(st.chat)}
        </select></div>
      <div class="field"><label for="ai-entity">${oti("camera")}Para ler fotos e PDFs</label><select id="ai-entity" class="select" data-input="ai-entity">
          <option value="">Igual à de conversar</option>
          ${ents.map((e) => `<option value="${esc(e.id)}"${e.id === st.selected ? " selected" : ""}${e.attachments ? "" : " disabled"}>${esc(e.name)}${e.attachments ? "" : " (não lê fotos)"}</option>`).join("")}${saiu(st.selected)}
        </select></div>` : ""}
      <div class="field"><label for="ai-search">${oti("search")}Para pesquisar na internet</label><select id="ai-search" class="select" data-input="ai-search">
          <option value="">Igual à de conversar</option>
          ${paraPesquisar.length ? `<optgroup label="Tarefas de IA">${paraPesquisar.map((e) => opt(e, st.search)).join("")}</optgroup>` : ""}
          ${agents.length ? `<optgroup label="Assistentes de conversa">${agents.map((e) => opt(e, st.search)).join("")}</optgroup>` : ""}${saiu(st.search, paraPesquisar)}
        </select><p class="help">${esc(nota)}</p></div></div>` : ""}
      <ul class="opts"><li class="oa-fim"><div class="oa"><button class="btn" data-act="ai-refresh">${ic("refresh")}Verificar de novo</button></div></li>
    </ul>${st.ready ? "" : `<div class="ai-como"><b>Como configurar</b>${AI_STEPS}</div>`}`;
  }
  async function needAi() {
    const st = await aiStatus();
    if (st.ready) return true;
    const fora = st.reason === "error" || st.reason === "gone"; // a IA está configurada, o Home Assistant (ou o CorrerIA) só não deixou
    if (fora && !JANELA) { toast(aiReasonText(st), { error: true }); return false; } // 1.226.2: na janela do CorrerIA, o aviso fechava junto com ela
    const entry = openDialog({
      cls: "modal narrow", label: "Leitura por IA",
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("scan", `Leitura por IA`)}</h2><button class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <div class="dlg-b"><p style="margin-top:0"><span class="status ${st.reason === "no_vision" ? "warn" : "bad"}"><i></i>${esc(aiReasonText(st))}</span></p>
        ${fora ? "" : `<p>Configure no Home Assistant:</p>${AI_STEPS}`}</div>
        <div class="dlg-f">${JANELA ? "" : `<a class="btn" href="#/config/integracoes" data-x>${ic("gear")}Abrir Integrações</a>`}<button class="btn primary" data-x>${ic("check")}Entendi</button></div></div>`,
    });
    entry.dlg.addEventListener("click", (e) => { if (e.target.closest("[data-x]")) requestClose(entry, { force: true }); });
    return false;
  }

  // ------------------------------------------------------------------ fotos: processamento e envio
  function loadImg(url) {
    return new Promise((res, rej) => { const im = new Image(); im.onload = () => res(im); im.onerror = () => rej(new Error("Não consegui abrir esta imagem. Use JPG ou PNG.")); im.src = url; });
  }
  function toJpeg(img, max, q) {
    const w0 = img.width || img.naturalWidth, h0 = img.height || img.naturalHeight;
    const k = Math.min(1, max / Math.max(w0, h0));
    const c = document.createElement("canvas");
    c.width = Math.max(1, Math.round(w0 * k)); c.height = Math.max(1, Math.round(h0 * k));
    const g = c.getContext("2d");
    g.fillStyle = "#fff"; g.fillRect(0, 0, c.width, c.height);
    g.imageSmoothingQuality = "high";
    g.drawImage(img, 0, 0, c.width, c.height);
    return new Promise((res, rej) => c.toBlob((b) => (b ? res(b) : rej(new Error("Não consegui processar a foto."))), "image/jpeg", q));
  }
  // a tela fica num quadro da página do Home Assistant, e o app do Home Assistant no Android só baixa o que a página de cima pede: o
  // link vai para lá e é clicado, como o Home Assistant faz com os backups (mesma origem, pelo ingress). Noutra origem, false: o
  // link baixa sozinho
  function baixarAqui(d, href, nome) {
    const a = d.createElement("a");
    a.href = href; a.download = nome; a.target = "_blank"; a.style.display = "none";
    d.body.appendChild(a); a.dispatchEvent(new MouseEvent("click")); d.body.removeChild(a);
  }
  function baixarNoTopo(href, nome) { try { baixarAqui(window.top.document, href, nome); return true; } catch { return false; } }
  // uma imagem em pé, como foi tirada: [a imagem, o que chamar quando acabar]
  async function abreFoto(file) {
    try { const img = await createImageBitmap(file, { imageOrientation: "from-image" }); return [img, () => img.close()]; }
    catch {
      const url = URL.createObjectURL(file), solta = () => URL.revokeObjectURL(url);
      try { return [await loadImg(url), solta]; } catch (e) { solta(); throw e; }
    }
  }
  const b64 = (blob) => new Promise((res, rej) => { const r = new FileReader(); r.onload = () => res(String(r.result).split(",")[1]); r.onerror = () => rej(r.error); r.readAsDataURL(blob); });
  async function uploadPhoto(file) {
    if (!file || !/^image\//.test(file.type || "image/")) throw new Error("Escolha uma foto em JPG ou PNG.");
    let img, solta;
    try { [img, solta] = await abreFoto(file); }
    catch (e) {
      if (/hei[cf]/i.test(file.type || "") || /\.hei[cf]$/i.test(file.name || "")) {
        throw new Error("Foto em HEIC, que o navegador não abre. Escolha outra ou desligue o HEIF nas configurações da câmera.");
      }
      throw e;
    }
    try {
      const full = await toJpeg(img, 1600, 0.85);
      const thumb = await toJpeg(img, 480, 0.78);
      const res = await API.post("api/photos", { full: await b64(full), thumb: await b64(thumb) });
      if (window.INV_PHOTO_STORE) window.INV_PHOTO_STORE(res.file, full, thumb);
      return res.file;
    } finally { solta(); }
  }
  let pickCb = null;
  function pickFiles(cb, { camera = false, multiple = true } = {}) {
    pickCb = cb;
    const inp = camera ? $("#pick-camera") : $("#pick-files");
    inp.multiple = multiple && !camera && MULTI_PICK;
    inp.value = "";
    inp.click();
  }
  // Tirar foto: no celular, a câmera do aparelho; no app do Home Assistant (Android), a câmera do próprio app
  function camera(cb, { max = 1, title = "Tirar foto" } = {}) {
    if (!ANDROID_APP) { pickFiles(cb, { camera: true }); return; }
    takePhotos({ max, title }).then((r) => {
      if (r === "pick") pickFiles(cb, { multiple: max > 1 });
      else if (r.length) cb(r);
    });
  }
  // Câmera em tela cheia: fotografa até `max` fotos e devolve os arquivos (ou "pick" para escolher da galeria)
  function takePhotos({ max = 1, title = "Tirar foto" } = {}) {
    return new Promise((resolve) => {
      let stream = null, track = null, torch = false, out = [], shots = [];
      const stop = () => { if (stream) stream.getTracks().forEach((t) => t.stop()); stream = null; };
      const entry = openDialog({
        cls: "camera", label: title,
        html: `<div class="cam">
          <video playsinline muted autoplay></video>
          <div class="cam-top"><button type="button" class="cam-btn" data-cam="close" aria-label="Fechar">${ic("close")}</button>
            <span class="cam-title">${esc(title)}</span><button type="button" class="cam-btn" data-cam="torch" aria-label="Lanterna" aria-pressed="false" hidden>${ic("flash")}</button></div>
          <div class="cam-mid"><p class="cam-hint" data-cam-hint>Abrindo a câmera…</p></div>
          <div class="cam-bottom"><div class="cam-shots" data-cam-shots></div>
            <button type="button" class="cam-shutter" data-cam="shoot" aria-label="Fotografar" disabled><span></span></button>
            ${max > 1 ? `<button type="button" class="cam-done" data-cam="done" disabled>${ic("check", "sm")}Pronto</button>` : `<span></span>`}</div>
        </div>`,
        onClose: () => { stop(); shots.forEach((u) => URL.revokeObjectURL(u)); resolve(out); },
      });
      const dlg = entry.dlg, video = $("video", dlg), hint = $("[data-cam-hint]", dlg), shoot = $('[data-cam="shoot"]', dlg), done = $('[data-cam="done"]', dlg);
      const finish = (r) => { out = r; requestClose(entry, { force: true }); };
      const fail = (msg) => {
        stop();
        $(".cam-mid", dlg).innerHTML = `<div class="cam-msg">${ic("camera", "lg")}<p>${esc(msg)}</p><button type="button" class="btn primary" data-cam="pick">${ic("image")}Escolher fotos</button></div>`;
        shoot.disabled = true;
      };
      const md = navigator.mediaDevices;
      if (!md || !md.getUserMedia) {
        fail(window.isSecureContext === false ? "A câmera não abre aqui. Escolha uma foto." : "Este aparelho não deixa o app usar a câmera.");
      } else {
        md.getUserMedia({ audio: false, video: { facingMode: { ideal: "environment" }, width: { ideal: 1920 }, height: { ideal: 1440 } } }).then((st) => {
          if (!document.contains(dlg)) { st.getTracks().forEach((t) => t.stop()); return; }
          stream = st; track = st.getVideoTracks()[0];
          video.srcObject = st; video.play().catch(() => {});
          const caps = track && track.getCapabilities ? track.getCapabilities() : {};
          $('[data-cam="torch"]', dlg).hidden = !caps.torch;
          // 1.216.0: o Fotografar só liga com a primeira imagem na tela: antes dela, o toque se perdia
          const liga = () => { hint.textContent = ""; shoot.disabled = false; };
          if (video.videoWidth) liga(); else video.addEventListener("loadedmetadata", liga, { once: true });
        }).catch((err) => {
          if (!document.contains(dlg)) return;
          const n = (err && err.name) || "";
          fail(n === "NotAllowedError" || n === "SecurityError" ? "Sem permissão para a câmera. Libere a câmera para o app do Home Assistant nas configurações do celular ou escolha uma foto." : n === "NotReadableError" ? "A câmera está sendo usada por outro app. Você pode escolher uma foto." : "Não consegui abrir a câmera. Você pode escolher uma foto.");
        });
      }
      async function snap() {
        if (!video.videoWidth || shoot.disabled) return;
        shoot.disabled = true;
        const scale = Math.min(1, 2000 / Math.max(video.videoWidth, video.videoHeight));
        const c = document.createElement("canvas");
        c.width = Math.round(video.videoWidth * scale); c.height = Math.round(video.videoHeight * scale);
        c.getContext("2d").drawImage(video, 0, 0, c.width, c.height);
        const blob = await new Promise((r) => c.toBlob(r, "image/jpeg", 0.9));
        if (!blob || !document.contains(dlg)) return;
        try { navigator.vibrate && navigator.vibrate(12); } catch { /* sem vibração */ }
        const file = new File([blob], `camera-${Date.now()}.jpg`, { type: "image/jpeg" });
        if (max <= 1) { finish([file]); return; }
        out.push(file);
        const url = URL.createObjectURL(blob); shots.push(url);
        const flash = document.createElement("div"); flash.className = "cam-flash"; $(".cam", dlg).append(flash); setTimeout(() => flash.remove(), 400);
        const n = out.length;
        $("[data-cam-shots]", dlg).innerHTML = shots.slice(-3).map((u) => `<img src="${u}" alt="" loading="lazy" decoding="async">`).join("") + (n > 3 ? `<span>+${n - 3}</span>` : "");
        done.disabled = false; done.innerHTML = `${ic("check", "sm")}Pronto (${n})`; // 1.216.0: o ícone de certo fica depois da primeira foto
        shoot.disabled = n >= max;
        hint.textContent = n >= max ? "Limite de fotos deste item." : "";
      }
      dlg.addEventListener("click", async (e) => {
        const b = e.target.closest("[data-cam]");
        if (!b) return;
        const a = b.dataset.cam;
        if (a === "close") { out = []; requestClose(entry, { force: true }); }
        else if (a === "shoot") snap();
        else if (a === "done") finish(out);
        else if (a === "pick") finish("pick");
        else if (a === "torch" && track) {
          try { await track.applyConstraints({ advanced: [{ torch: !torch }] }); torch = !torch; b.setAttribute("aria-pressed", String(torch)); }
          catch { b.hidden = true; }
        }
      });
    });
  }
  ["#pick-files", "#pick-camera"].forEach((s) => $(s).addEventListener("change", (e) => {
    const files = [...e.target.files];
    e.target.value = "";
    if (files.length && pickCb) pickCb(files);
  }));
  // Alguns seletores do Android devolvem a foto sem tipo: aceita e deixa a leitura da imagem decidir.
  const IMG_EXT = /\.(jpe?g|png|webp|gif|bmp|heic|heif|avif)$/i;
  function imageFiles(list) { return [...(list || [])].filter((f) => /^image\//.test(f.type || "") || (!f.type && (IMG_EXT.test(f.name || "") || !/\.[a-z0-9]{2,5}$/i.test(f.name || "")))); }
  function wireDrop(entry, el, onFiles) {
    entry.onFiles = onFiles;
    el.addEventListener("dragover", (e) => { if ([...e.dataTransfer.types].includes("Files")) { e.preventDefault(); el.classList.add("over"); } });
    el.addEventListener("dragleave", (e) => { if (!el.contains(e.relatedTarget)) el.classList.remove("over"); });
    el.addEventListener("drop", (e) => { e.preventDefault(); el.classList.remove("over"); const f = [...(e.dataTransfer.files || [])]; if (f.length) onFiles(f); });
  }
  document.addEventListener("paste", (e) => {
    const top = topEntry();
    if (!top || !top.onFiles) return;
    const todos = [...((e.clipboardData && e.clipboardData.files) || [])];
    const f = imageFiles(todos).concat(top.pdfs ? todos.filter((x) => x.type === "application/pdf") : []);
    if (f.length) { e.preventDefault(); top.onFiles(f); }
  });

  function roomPhotoPicker(roomId, already = []) {
    const r = D.roomById.get(roomId);
    const photos = (r?.photos || []).filter((p) => !already.includes(p.file));
    return new Promise((resolve) => {
      let chosen = [];
      const entry = openDialog({
        cls: "modal wide", label: "Fotos do cômodo",
        html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("images", `Fotos de ${esc(r?.name || "cômodo")}`)}</h2><button class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
          <div class="dlg-b">${photos.length ? `<div class="pick">${photos.map((p, k) => `<label><span class="nfce-ck"><input type="checkbox" class="nfce-chk" value="${esc(p.file)}" aria-label="${esc(p.label || `Foto ${k + 1}`)}"><span class="pk" aria-hidden="true">${ic("check", "sm")}</span></span><img src="${esc(src(p.file))}" alt="" width="72" height="72" loading="lazy" decoding="async">${p.label ? `<span>${esc(p.label)}</span>` : ""}</label>`).join("")}</div>`
            : `<p class="muted" style="margin:0">Este cômodo ainda não tem outras fotos.</p>`}</div>
          <div class="dlg-f"><button class="btn primary" data-ok disabled>${ic("check")}<span>Usar fotos</span></button></div></div>`,
        onClose: () => resolve(chosen),
      });
      const okBtn = $("[data-ok]", entry.dlg);
      entry.dlg.addEventListener("change", () => {
        const n = $$("input:checked", entry.dlg).length;
        okBtn.disabled = !n;
        // 1.190.0: só o nome muda; o ícone fica (o textContent no botão apagava o check)
        $("span", okBtn).textContent = n > 1 ? `Usar ${n} fotos` : "Usar foto";
      });
      entry.dlg.addEventListener("click", (e) => {
        if (e.target.closest("[data-x]")) requestClose(entry, { force: true });
        if (e.target.closest("[data-ok]")) { chosen = $$("input:checked", entry.dlg).map((i) => i.value); requestClose(entry, { force: true }); }
      });
    });
  }

  // ------------------------------------------------------------------ fotos da internet
  // A IA do Home Assistant (com a busca na web) acha páginas do produto e o servidor separa as fotos.
  // Na mesma chamada, a IA devolve os dados do produto (nome, detalhes, categoria e valor): `fills(produto)` diz
  // o que dá para preencher no item, e a janela mostra isso para a pessoa decidir, sem outra chamada de IA.
  // Devolve { file, src, product } (product só se ela quiser preencher; file null se ela usar só os dados) ou null.
  const siteOf = (u) => { try { return new URL(u).hostname.replace(/^(www\d?|m)\./, ""); } catch { return ""; } };
  const WEB_FIELDS = { name: "Nome", details: "Detalhes", cat: "Categoria", value: "Valor" };
  // o que os dados da IA preenchem: só campos vazios (e o nome, num item novo, que ainda é o que a pessoa buscou)
  function webFills(cur, p, withName, cons = false) {
    const out = {};
    if (!p) return out;
    if (cons) { // 1.84.0: um consumível não tem valor, e a categoria é uma das dele
      if (withName && p.name && p.name.trim().toLowerCase() !== String(cur.name || "").trim().toLowerCase()) out.name = p.name;
      if (p.details && !String(cur.details || "").trim()) out.details = p.details;
      if (p.cat && CCAT[p.cat] && (!cur.cat || !CCAT[cur.cat] || (cur.cat === "c-outros" && p.cat !== "c-outros"))) out.cat = p.cat;
      return out;
    }
    if (withName && p.name && p.name.trim().toLowerCase() !== String(cur.name || "").trim().toLowerCase()) out.name = p.name;
    if (p.details && !String(cur.details || "").trim()) out.details = p.details;
    if (p.cat && CAT[p.cat] && (!cur.cat || (cur.cat === "outros" && p.cat !== "outros"))) out.cat = p.cat;
    if (p.value > 0 && !(+cur.value > 0)) out.value = p.value;
    return out;
  }
  // 1.86.0: a mesma foto com outro endereço e outro tamanho (o servidor só vê os bytes e o nome do arquivo): a tela compara
  // o desenho. Cada foto vira 64 bits (9 × 8 tons de cinza: cada ponto é mais claro que o da direita?); duas com até 4 bits
  // de diferença são a mesma, e fica a maior. Uma foto lisa (todos os bits iguais) ou que não abriu não é comparada.
  function fotoBits(src) {
    return new Promise((resolve) => {
      const img = new Image();
      const fim = setTimeout(() => resolve(null), 6000);
      img.onload = () => {
        clearTimeout(fim);
        try {
          const c = document.createElement("canvas");
          c.width = 9; c.height = 8;
          const g = c.getContext("2d", { willReadFrequently: true });
          g.fillStyle = "#fff"; g.fillRect(0, 0, 9, 8); // o fundo transparente vira branco
          g.drawImage(img, 0, 0, 9, 8);
          const d = g.getImageData(0, 0, 9, 8).data, cinza = (i) => d[i * 4] * 0.299 + d[i * 4 + 1] * 0.587 + d[i * 4 + 2] * 0.114;
          const bits = [];
          for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) bits.push(cinza(y * 9 + x) > cinza(y * 9 + x + 1) + 6 ? 1 : 0); // a folga: um fundo liso não vira ruído
          const uns = bits.reduce((a, b) => a + b, 0);
          resolve(uns === 0 || uns === 64 ? null : bits);
        } catch { resolve(null); }
      };
      img.onerror = () => { clearTimeout(fim); resolve(null); };
      img.src = src;
    });
  }
  async function semRepetidas(lista, srcDe) {
    const bits = await Promise.all(lista.map((x) => fotoBits(srcDe(x))));
    const fica = [];
    lista.forEach((x, i) => {
      const b = bits[i], area = (x.w || 0) * (x.h || 0);
      const igual = b && fica.find((f) => f.b && f.b.reduce((n, v, k) => n + (v !== b[k] ? 1 : 0), 0) <= 4);
      if (!igual) fica.push({ x, b, area });
      else if (area > igual.area) Object.assign(igual, { x, area });
    });
    return fica.map((f) => f.x);
  }
  const webImg = (job, n) => (window.INV_WEB_IMG ? window.INV_WEB_IMG(job, n) : `api/web-photos/${job}/${n}`);
  function webPhotoSearch({ name, details = "", qty = "1", fills = null, cons = false }) {
    if (!aiOn()) { toast("A IA está desligada. Para usar, ligue em Mais › Configurações › Integrações."); return Promise.resolve(null); }
    return new Promise((resolve) => {
      let job = null, timer = null, chosen = null, results = [], got = null, gen = 0, product = null;
      const entry = openDialog({
        cls: "modal", label: "Buscar foto na internet",
        html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("search", `Buscar foto na internet`)}</h2><button type="button" class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
          <div class="dlg-b"><form class="wq" data-wq><label class="wq-campo">${ic("search", "sm")}
            <input id="wq" class="input" type="search" name="q" value="${esc(name)}" maxlength="200" autocomplete="off" enterkeyhint="search" placeholder="Procurar" aria-label="Procurar foto na internet"></label>
            <button type="submit" class="btn" data-go>${ic("search")}<span class="lbl">Buscar</span></button></form>
            <div data-slot="web" aria-live="polite"></div></div>
          <div class="dlg-f">
            <button type="button" class="btn primary" data-ok disabled>${ic("check")}<span>Usar foto</span></button></div></div>`,
        onClose: () => { gen++; clearTimeout(timer); if (job) API.del(`api/web-photos/${job}`).catch(() => {}); resolve(got); },
      });
      const dlg = entry.dlg, form = $("[data-wq]", dlg), slot = $('[data-slot="web"]', dlg), ok = $("[data-ok]", dlg);
      const show = (html) => { slot.innerHTML = html; };
      const busy = (msg) => show(`<div class="wbusy"><span class="spin lg"></span><p><b>${esc(msg)}</b><span>Pode levar até um minuto.</span></p></div>`);
      async function start() {
        const q = form.q.value.trim();
        if (!q) { form.q.focus(); return; }
        const my = ++gen;
        clearTimeout(timer);
        if (job) { API.del(`api/web-photos/${job}`).catch(() => {}); job = null; }
        chosen = null; results = []; product = null; ok.disabled = true;
        busy("Procurando o produto na internet…");
        try {
          const r = await API.post("api/web-photos", { name: q, details: q === name ? details : "", qty, ...(cons ? { consumivel: true } : {}) });
          if (my !== gen) return;
          job = r.id;
          poll(my);
        } catch (e) { if (my === gen) show(`<p class="formerr">${esc(e.message)}</p>`); }
      }
      async function poll(my) {
        let st;
        try { st = await API.get(`api/web-photos/${job}`); }
        catch (e) { if (my === gen) show(`<p class="formerr">${esc(e.message)}</p>`); return; }
        if (my !== gen) return;
        if (st.stage === "busy") { busy(st.msg); timer = setTimeout(() => poll(my), 1200); return; }
        product = st.product || null;
        if (st.stage === "error") {
          // sem fotos, os dados que a IA achou ainda servem
          show(`<p class="formerr">${esc(st.msg)}</p>${prodCard(false)}`);
          return;
        }
        results = await semRepetidas(st.results || [], (x) => webImg(job, x.n));
        if (my !== gen) return;
        show(`${prodCard(true)}<p class="wsum">${results.length === 1 ? "1 foto encontrada" : `${results.length} fotos encontradas`}.</p>
          <div class="wgrid" role="radiogroup" aria-label="Fotos encontradas">${results.map((x) => `<button type="button" class="wimg" role="radio" aria-checked="false" data-n="${x.n}">
            <img src="${esc(webImg(job, x.n))}" alt="Foto de ${esc(x.site)}" loading="lazy" decoding="async"><span>${esc(x.site)}</span></button>`).join("")}</div>
          <p class="muted wtip">${st.example ? "Exemplo simulado da prévia, com fotos do próprio inventário. " : ""}A foto fica marcada como ilustrativa, com o site de origem.</p>`);
      }
      // o que a IA achou do produto, com o que vai para o item; com foto, dá para desmarcar
      function prodCard(withPhotos) {
        const f = fills ? fills(product) : {};
        const keys = Object.keys(f);
        if (!keys.length) return "";
        const what = keys.map((k) => WEB_FIELDS[k].toLowerCase());
        const list = what.length > 1 ? `${what.slice(0, -1).join(", ")} e ${what[what.length - 1]}` : what[0];
        return `<div class="wprod">
            ${withPhotos ? `<label class="check sw-linha"><span>Preencher também ${esc(list)}</span><span class="switch"><input type="checkbox" role="switch" switch data-fill checked><span class="track" aria-hidden="true"></span></span></label>` : `<p class="wprod-h">A IA achou estes dados do produto</p>`}
            <dl>${keys.map((k) => `<div><dt>${WEB_FIELDS[k]}</dt><dd>${esc(k === "cat" ? (CCAT[f[k]] || CAT[f[k]]) : k === "value" ? money(f[k]) : f[k])}</dd></div>`).join("")}</dl>
            <button type="button" class="btn sm" data-only>${ic("check", "sm")}${withPhotos ? "Usar só os dados, sem foto" : "Usar estes dados"}</button></div>`;
      }
      const wantsFill = () => { const c = $("[data-fill]", dlg); return !!product && (!c || c.checked); };
      async function use() {
        const r = results.find((x) => x.n === chosen);
        if (!r || !job) return;
        ok.disabled = true; ok.innerHTML = `<span class="spin"></span>Salvando`;
        try {
          const res = await fetch(webImg(job, r.n), { cache: "no-store", credentials: "same-origin" });
          if (!res.ok) throw new Error("Esta busca terminou. Busque de novo.");
          const blob = await res.blob();
          const file = await uploadPhoto(new File([blob], `internet.${(blob.type.split("/")[1] || "jpg")}`, { type: blob.type || "image/jpeg" }));
          got = { file, src: r.page || r.image, product: wantsFill() ? product : null };
          requestClose(entry, { force: true });
        } catch (e) { fail(e); ok.disabled = false; ok.innerHTML = `${ic("check")}<span>Usar foto</span>`; }
      }
      form.addEventListener("submit", (e) => { e.preventDefault(); start(); });
      dlg.addEventListener("click", (e) => {
        if (e.target.closest("[data-x]")) { requestClose(entry, { force: true }); return; }
        if (e.target.closest("[data-ok]")) { use(); return; }
        if (e.target.closest("[data-only]") && product) { got = { file: null, src: null, product }; requestClose(entry, { force: true }); return; }
        const t = e.target.closest(".wimg");
        if (t) {
          chosen = +t.dataset.n;
          $$(".wimg", dlg).forEach((b) => b.setAttribute("aria-checked", String(b === t)));
          ok.disabled = false;
        }
      });
      dlg.addEventListener("dblclick", (e) => { if (e.target.closest(".wimg")) use(); });
      start();
    });
  }
  // Novidades do produto: a IA com busca na web traz as 3 mais recentes (atualizações, lançamentos, modelo novo, recalls e
  // fim de suporte), cada uma com a fonte. O resultado fica guardado no servidor: a ficha mostra direto, sem chamar a IA.
  const NEWS_KIND = { atualizacao: "Atualização", lancamento: "Lançamento", sucessor: "Modelo novo", recall: "Recall", suporte: "Fim de suporte", outro: "Novidade" };
  const MES = ["jan.", "fev.", "mar.", "abr.", "maio", "jun.", "jul.", "ago.", "set.", "out.", "nov.", "dez."];
  const newsDate = (d) => {
    const [y, m, day] = String(d || "").split("-");
    if (!y) return "";
    return day ? `${+day} ${MES[+m - 1]} ${y}` : m ? `${MES[+m - 1]} ${y}` : y;
  };
  function newsListHtml(r, it) {
    const list = (r.news && r.news.novidades) || [], prod = (r.news && r.news.produto) || "";
    return `${list.length ? `<ul class="news">${list.map((x) => `<li>
        <div class="news-meta">${x.nova ? `<span class="pill nova">Nova</span>` : ""}<span class="pill${x.tipo === "recall" ? " warn" : ""}">${esc(NEWS_KIND[x.tipo] || "Novidade")}</span>${x.boato ? `<span class="pill">Boato</span>` : ""}${x.data ? `<span class="news-date">${esc(newsDate(x.data))}</span>` : ""}</div>
        <b>${esc(x.titulo)}</b>${x.resumo ? `<p>${esc(x.resumo)}</p>` : ""}
        <a href="${esc(x.fonte)}" target="_blank" rel="noopener noreferrer">${esc(x.site || siteOf(x.fonte))}</a></li>`).join("")}</ul>`
      : `<p class="muted news-none">${r.news && r.news.apagadas ? "Nada novo além do que você apagou." : "Nada novo nos últimos 12 meses."}</p>`}
      <p class="muted news-foot">${r.example ? "Exemplo simulado da prévia. " : ""}Buscado ${esc(whenShort(r.at))}${prod && norm(prod) !== norm(it.name) ? `, como ${esc(prod)}` : ""}.</p>`;
  }
  // na ficha: o que já foi conferido aparece direto; Novidades (ou Buscar de novo) procura ali mesmo. A busca segue no
  // servidor se a ficha fechar, e o resultado fica guardado.
  // -- Recursos (1.54.0): a IA diz o que o equipamento tem (funções, modos, conexões), em Eletrônicos, Utilidades e Veículos,
  // só com a IA ligada. Fica guardado no servidor até o item mudar; Ver de novo pergunta outra vez.
  // -- Manual e recall (1.183.0): a busca com fonte (o Gemini com a busca do Google; 1.188.0, ou o Claude com a busca na web,
  // st.ia) acha o manual oficial e os recalls no Brasil de um item da casa ou de um bem com a marca e o modelo, com as fontes.
  // A resposta fica 30 dias no servidor (por marca e modelo); «Guardar o link do manual» grava na ficha só com o toque (nada é
  // guardado sozinho).
  const buscaOn = () => aiOn() && !!S.busca && S.busca.modo !== "desligado";
  const manualOn = (it) => buscaOn() && !isCons(it.room);
  const IMAN = { id: null, st: null, gen: 0 };
  // as fontes de uma pesquisa da IA, sempre assim: uma lista, no fim da resposta (cada uma {url, titulo ou site})
  const fontesHtml = (fs) => (fs && fs.length ? `<p class="man-fontes-h">${fs.length === 1 ? "Fonte" : "Fontes"}</p><ul class="man-fontes">${fs.map((f) => `<li>${linkFora(f.url, f.titulo || f.site)}</li>`).join("")}</ul>` : "");
  const linkFora = (url, txt, icone = "") => `<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${icone ? ic(icone, "sm") : ""}${esc(txt || siteOf(url))}</a>`;
  function itemManualHtml(it) {
    const head = `<h3 class="inews-h">${ic("book")}Manual e recall</h3>`;
    if (!(it.brand && it.model)) return `${head}<p class="muted">Escreva a marca e o modelo no Editar para achar o manual oficial e os recalls no Brasil.</p>`;
    const btn = (icone, rot, novo) => `<button type="button" class="btn" data-act="item-manual"${novo ? ' data-novo="1"' : ""} data-id="${esc(it.id)}">${ic(icone)}${rot}</button>`;
    const tirar = it.manual ? `<button type="button" class="btn" data-act="item-manual-tirar" data-id="${esc(it.id)}">${ic("close")}Tirar o link</button>` : "";
    const st = IMAN.id === it.id ? IMAN.st : null;
    if (!st) return `${head}<p class="muted">O manual oficial e os recalls no Brasil, com as fontes.</p><div class="inews-acts">${btn("search", "Manual e recall")}${tirar}</div>`;
    if (st.busy) return `${head}<div class="wbusy"><span class="spin"></span><p><b>Procurando o manual e os recalls…</b><span>Pode levar até um minuto.</span></p></div>`;
    if (st.error) return `${head}<p class="formerr">${esc(st.error)}</p><div class="inews-acts">${btn("refresh", "Buscar de novo", true)}${tirar}</div>`;
    return `${head}${manualCorpo(it, st)}
      <div class="inews-acts">${btn("refresh", "Buscar de novo", true)}${tirar}</div>`;
  }
  // a resposta (o resumo, o recall, o manual, as fontes e quem buscou): na ficha e, 1.189.0, na janela dos Recalls e Manuais
  function manualCorpo(it, st) {
    const r = st.r || {}, rec = r.recall || {}, man = r.manual;
    const guardado = !!(man && it.manual && it.manual.url === man.url);
    const recTxt = rec.ha ? `<b>Recall:</b> ${esc(rec.resumo || "há um aviso de recall deste modelo.")}${rec.url ? ` ${linkFora(rec.url, "Ver o aviso")}` : ""}`
      : rec.ha === false ? "Nenhum recall deste modelo no Brasil." : "A busca não disse se há recall deste modelo.";
    return `${r.resumo ? `<p class="man-resumo">${esc(r.resumo)}</p>` : ""}
      <p class="man-rec${rec.ha ? " ruim" : ""}">${ic(rec.ha ? "alert" : "check", "sm")}<span>${recTxt}</span></p>
      ${man ? `<div class="man-link">${linkFora(man.url, man.titulo, "file")}${guardado ? `<span class="pill">Guardado na ficha</span>`
        : `<button type="button" class="btn sm" data-act="item-manual-guardar" data-id="${esc(it.id)}">${ic("check", "sm")}Guardar o link do manual</button>`}</div>`
        : `<p class="muted">Nenhum manual oficial apareceu na busca.</p>`}
      ${fontesHtml(r.fontes)}
      <p class="muted news-foot">${st.ia === "correria.claude" ? "Pelo Claude com a busca na web" : "Pelo Gemini com a busca do Google"}, ${esc(whenShort(st.em))}${st.cache ? " (guardado)" : ""}.</p>`;
  }
  function paintItemManual() {
    const slot = sheet && sheet.itemId === IMAN.id && $('[data-slot="item-manual"]', sheet.dlg);
    const it = IMAN.id && D.itemById.get(IMAN.id);
    if (slot && it) slot.innerHTML = itemManualHtml(it);
  }
  function loadItemManual(it) {
    if (IMAN.id === it.id) { paintItemManual(); return; } // a ficha foi redesenhada: fica como estava
    const my = ++IMAN.gen;
    Object.assign(IMAN, { id: it.id, st: null });
    paintItemManual();
    if (!(it.brand && it.model)) return;
    API.get(`api/manual?item=${encodeURIComponent(it.id)}`).then((r) => {
      if (my !== IMAN.gen || !r || !r.r) return;
      IMAN.st = r;
      paintItemManual();
    }).catch(() => {});
  }
  async function searchItemManual(it, novo) {
    const my = ++IMAN.gen;
    Object.assign(IMAN, { id: it.id, st: { busy: true } });
    paintItemManual();
    let st;
    try { st = await API.post("api/manual", { item: it.id, de_novo: !!novo }); }
    catch (e) { st = { error: e.message }; }
    if (my !== IMAN.gen) return;
    IMAN.st = st;
    paintItemManual();
  }
  async function guardarManual(it, tirar, man = null) {
    const m = man || (IMAN.id === it.id && IMAN.st && IMAN.st.r && IMAN.st.r.manual); // man: o da janela dos Manuais (1.189.0)
    if (!tirar && !m) return false;
    try {
      const res = await API.post("api/manual/guardar", tirar ? { item: it.id, url: "" } : { item: it.id, url: m.url, titulo: m.titulo });
      setRev(res.rev); upsertItem(res.item); derive();
      refreshAll();
      toast(tirar ? "Link do manual tirado da ficha." : "Link do manual guardado na ficha.");
      return true;
    } catch (e) { fail(e); return false; }
  }
  const REC_CATS = "eletronicos utilidades veiculos".split(" ");
  const FIXED_CATS = REC_CATS;
  const recOn = (it) => aiOn() && REC_CATS.includes(it.cat);
  const IREC = { id: null, st: null, gen: 0, timer: null };
  function itemRecHtml(it) {
    const st = IREC.id === it.id ? IREC.st : null;
    const btn = (icon, label) => `<button type="button" class="btn" data-act="item-rec" data-id="${esc(it.id)}">${ic(icon)}${label}</button>`;
    // 1.55.0: uma seção com título, como Tarefas no ResolvIA e Novidades (antes, só o botão)
    const head = `<h3 class="inews-h">${ic("sliders")}Recursos</h3>`;
    if (!st) return `${head}<p class="muted">Funções, modos e conexões deste modelo.</p>${btn("spark", "Ver recursos")}`;
    if (st.busy) return `${head}<div class="wbusy"><span class="spin"></span><p><b>Procurando os recursos…</b><span>Pode levar até um minuto.</span></p></div>`;
    if (st.error) return `${head}<p class="formerr">${esc(st.error)}</p>${btn("refresh", "Buscar de novo")}`;
    const r = st.r || {};
    const list = (r.recursos || []).map((x) => `<li><b>${esc(x.nome)}</b>${x.detalhe ? `<span>${esc(x.detalhe)}</span>` : ""}</li>`).join("");
    return `${head}<ul class="rec-list">${list}</ul>${fontesHtml(r.fonte ? [{ url: r.fonte, site: r.site }] : [])}<div class="inews-acts">${btn("refresh", "Buscar de novo")}<button type="button" class="btn danger" data-act="item-rec-del" data-id="${esc(it.id)}">${ic("trash")}Apagar</button></div>`;
  }
  function paintItemRec() {
    const slot = sheet && sheet.itemId === IREC.id && $('[data-slot="item-rec"]', sheet.dlg);
    const it = IREC.id && D.itemById.get(IREC.id);
    if (slot && it) slot.innerHTML = itemRecHtml(it);
  }
  function stopItemRec() { IREC.gen++; clearTimeout(IREC.timer); }
  function loadItemRec(it) {
    if (IREC.id === it.id) { paintItemRec(); return; } // a ficha foi redesenhada: fica como estava
    stopItemRec();
    const my = IREC.gen;
    Object.assign(IREC, { id: it.id, st: null });
    paintItemRec();
    API.get(`api/recursos?item=${encodeURIComponent(it.id)}`).then((r) => {
      if (my !== IREC.gen) return;
      IREC.st = r && r.recursos && r.recursos.length ? { r } : null;
      paintItemRec();
    }).catch(() => {});
  }
  async function searchItemRec(it) {
    if (!aiOn()) { toast("A IA está desligada. Para usar, ligue em Mais › Configurações › Integrações."); return; }
    stopItemRec();
    const my = IREC.gen;
    Object.assign(IREC, { id: it.id, st: { busy: true } });
    paintItemRec();
    const done = (st) => { if (my === IREC.gen) { IREC.st = st; paintItemRec(); } };
    let id;
    try { id = (await API.post("api/recursos", { item: it.id })).id; }
    catch (e) { done({ error: e.message }); return; }
    const poll = async () => {
      if (my !== IREC.gen) return;
      let st;
      try { st = await API.get(`api/recursos/${id}`); }
      catch (e) { done({ error: e.message }); return; }
      if (st.stage === "busy") { if (my === IREC.gen) IREC.timer = setTimeout(poll, 1200); return; }
      API.del(`api/recursos/${id}`).catch(() => {});
      if (st.stage === "error") { done({ error: st.msg }); return; }
      done({ r: st.rec });
    };
    poll();
  }
  // 1.103.0 (o dono: "criar botão para avaliar com a IA, para que a IA traga um parecer do consumível, qualidade, etc."):
  // Avaliar com IA, na ficha de um consumível: a nota, se vale a pena, os pontos fortes e fracos, como render mais, outras
  // opções e o preço de hoje, pela busca na web; fica guardado até o item mudar, como os Recursos
  const parOn = (it) => aiOn() && isCons(it.room);
  const IPAR = { id: null, st: null, gen: 0, timer: null };
  const estrelas = (n) => `<span class="par-nota" aria-label="Nota ${String(n).replace(".", ",")} de 5">${[1, 2, 3, 4, 5].map((k) => `<span class="${n >= k ? "on" : n >= k - 0.5 ? "meia" : ""}">${ic("star", "sm")}</span>`).join("")}<b>${String(n).replace(".", ",")}</b></span>`;
  function itemParHtml(it) {
    const st = IPAR.id === it.id ? IPAR.st : null;
    const btn = (icon, label) => `<button type="button" class="btn" data-act="item-par" data-id="${esc(it.id)}">${ic(icon)}${label}</button>`;
    const head = `<h3 class="inews-h">${ic("star")}Parecer da IA</h3>`;
    if (!st) return `${head}<p class="muted">Qualidade, pontos fortes e fracos, dicas e outras opções, pelas avaliações na internet.</p>${btn("spark", "Avaliar com IA")}`;
    if (st.busy) return `${head}<div class="wbusy"><span class="spin"></span><p><b>Avaliando…</b><span>Pode levar até um minuto.</span></p></div>`;
    if (st.error) return `${head}<p class="formerr">${esc(st.error)}</p>${btn("refresh", "Buscar de novo")}`;
    return `${head}${parBody(st.p || {})}<div class="inews-acts">${btn("refresh", "Buscar de novo")}<button type="button" class="btn danger" data-act="item-par-del" data-id="${esc(it.id)}">${ic("trash")}Apagar</button></div>`;
  }
  // o parecer (na ficha e na janela das Pesquisas da IA): a nota, o resumo, o preço, os pontos fortes e fracos, as dicas e as fontes
  function parBody(p) {
    const lista = (icon, titulo, xs) => xs && xs.length ? `<div class="par-bloco"><b>${ic(icon, "sm")}${titulo}</b><ul>${xs.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>` : "";
    const alts = (p.alternativas || []).length ? `<div class="par-bloco"><b>${ic("layers", "sm")}Outras opções</b><ul>${p.alternativas.map((a) => `<li><span class="par-alt">${esc(a.nome)}</span>${a.porque ? ` · ${esc(a.porque)}` : ""}</li>`).join("")}</ul></div>` : "";
    return `<div class="par">
        ${p.nota ? estrelas(p.nota) : ""}
        ${p.resumo ? `<p class="par-resumo">${esc(p.resumo)}</p>` : ""}
        ${p.preco ? `<p class="par-preco">${ic("receipt", "sm")}<span>Preço hoje: <b>${esc(p.preco)}</b></span></p>` : ""}
        ${lista("check", "Pontos fortes", p.fortes)}${lista("alert", "Pontos fracos", p.fracos)}${lista("info", "Dicas", p.dicas)}${alts}
        ${p.at ? `<p class="par-em">Avaliado em ${esc(dataCurta(p.at.slice(0, 10)))}</p>` : ""}${fontesHtml(p.fontes)}</div>`;
  }
  function paintItemPar() {
    const slot = sheet && sheet.itemId === IPAR.id && $('[data-slot="item-par"]', sheet.dlg);
    const it = IPAR.id && D.itemById.get(IPAR.id);
    if (slot && it) slot.innerHTML = itemParHtml(it);
  }
  function stopItemPar() { IPAR.gen++; clearTimeout(IPAR.timer); }
  // 1.114.0: a Tabela FIPE de um veículo (o valor do mês pela BrasilAPI, guardado no servidor por uma semana): na ficha,
  // o valor e de quando é a tabela, e o Usar este valor (o valor do bem só muda por esse botão, com o Desfazer)
  const IFIPE = {};
  function loadItemFipe(it) {
    const paint = () => {
      const dd = $('[data-slot="fipe"]', sheet ? sheet.dlg : document), r = IFIPE[it.id];
      if (!dd || !r || (sheet && sheet.itemId !== it.id)) return;
      const cur = D.itemById.get(it.id) || it;
      if (r.erro) { dd.textContent = `${it.fipe} · ${it.fipeYear || ""} · ${r.erro}`; return; }
      if (!r.valor) { dd.textContent = `${it.fipe} · sem o ano ${it.fipeYear || ""} na tabela`; return; }
      dd.innerHTML = `<b data-slot="fipe-valor">${esc(money(r.valor))}</b> · ${esc(r.mes || "")}${Math.abs((+cur.value || 0) - r.valor) >= 0.005 ? `<button type="button" class="btn fipe-usar" data-act="fipe-usar" data-id="${esc(it.id)}">${ic("check", "sm")}Usar este valor</button>` : ""}`;
    };
    if (IFIPE[it.id] && IFIPE[it.id].de === `${it.fipe} ${it.fipeYear}`) { paint(); return; }
    API.get(`api/fipe?item=${encodeURIComponent(it.id)}`).then((r) => { IFIPE[it.id] = { ...r, de: `${it.fipe} ${it.fipeYear}` }; paint(); })
      .catch((e) => { IFIPE[it.id] = { erro: (e && e.message) || "sem resposta agora", de: "" }; paint(); });
  }
  async function usarFipe(it) {
    const r = IFIPE[it.id];
    if (!r || !r.valor) return;
    const antes = it.value;
    try {
      const res = await API.put(`api/items/${encodeURIComponent(it.id)}`, { value: r.valor, _base: it.updatedAt });
      setRev(res.rev); upsertItem(res.item); derive(); refreshAll();
      toast(`Valor: ${money(r.valor)}`, { action: "Desfazer", onAction: async () => {
        try {
          const now = D.itemById.get(it.id);
          const back = await API.put(`api/items/${encodeURIComponent(it.id)}`, { value: antes, _base: now?.updatedAt });
          setRev(back.rev); upsertItem(back.item); derive(); refreshAll();
        } catch (e) { fail(e); }
      } });
    } catch (e) { fail(e); }
  }
  function loadItemPar(it) {
    if (IPAR.id === it.id) { paintItemPar(); return; } // a ficha foi redesenhada: fica como estava
    stopItemPar();
    const my = IPAR.gen;
    Object.assign(IPAR, { id: it.id, st: null });
    paintItemPar();
    API.get(`api/parecer?item=${encodeURIComponent(it.id)}`).then((r) => {
      if (my !== IPAR.gen) return;
      IPAR.st = r && (r.resumo || (r.fortes || []).length) ? { p: r } : null;
      paintItemPar();
    }).catch(() => {});
  }
  async function avaliarItem(it) {
    if (!aiOn()) { toast("A IA está desligada. Para usar, ligue em Mais › Configurações › Integrações."); return; }
    stopItemPar();
    const my = IPAR.gen;
    Object.assign(IPAR, { id: it.id, st: { busy: true } });
    paintItemPar();
    const done = (st) => { if (my === IPAR.gen) { IPAR.st = st; paintItemPar(); } };
    let id;
    try { id = (await API.post("api/parecer", { item: it.id })).id; }
    catch (e) { done({ error: e.message }); return; }
    const poll = async () => {
      if (my !== IPAR.gen) return;
      let st;
      try { st = await API.get(`api/parecer/${id}`); }
      catch (e) { done({ error: e.message }); return; }
      if (st.stage === "busy") { if (my === IPAR.gen) IPAR.timer = setTimeout(poll, 1200); return; }
      API.del(`api/parecer/${id}`).catch(() => {});
      if (st.stage === "error") { done({ error: st.msg }); return; }
      done({ p: st.parecer });
    };
    poll();
  }
  // 1.165.0: Preço de mercado (usado no Brasil), na ficha de qualquer item da casa ou bem, só com a IA ligada; fica guardado
  // até o item mudar. Usar este valor muda o valor gravado só quando a pessoa toca, com Desfazer (como a Tabela FIPE).
  const mercOn = (it) => (aiOn() || serpMercOn()) && !isCons(it.room);
  const IMERC = { id: null, st: null, gen: 0, timer: null };
  function parseMercValor(raw) {
    const s = String(raw ?? "").trim().replace(/R\$\s*/gi, "").replace(/\s+/g, "");
    if (!s) return NaN;
    const norm = s.includes(",") ? s.replace(/\./g, "").replace(",", ".") : s;
    const n = Number(norm);
    return Number.isFinite(n) && n > 0 ? Math.round(n * 100) / 100 : NaN;
  }
  // 1.226.0, EC-R45: os anúncios do preço, cada um com a condição (Usado ou Novo), o valor e a loja; a fonte da IA, só o nome
  const mercFontes = (fs) => ((fs || []).some((f) => f.cond) ? `<p class="man-fontes-h">Anúncios</p><ul class="man-fontes">${fs.map((f) => `<li>${linkFora(f.url, f.titulo || f.site)}
      <span class="merc-cond"><b>${f.cond === "usado" ? "Usado" : "Novo"}</b>${esc([f.preco ? money(f.preco) : "", f.loja].filter(Boolean).map((x) => ` · ${x}`).join(""))}</span></li>`).join("")}</ul>` : fontesHtml(fs));
  const mercDe = () => (serpMercOn() ? "Preço médio de um usado no Brasil, pelos anúncios do Mercado Livre e do Google Shopping." : "Preço médio de um usado no Brasil, pesquisado pela IA na internet.");
  function mercBody(m, it) {
    const cur = (it && D.itemById.get(it.id)) || it;
    const faixa = m.preco_min && m.preco_max ? `<p class="par-preco">${ic("tag", "sm")}<span>Faixa encontrada: <b>${esc(money(m.preco_min))} a ${esc(money(m.preco_max))}</b></span></p>` : "";
    const valPadrao = m.preco_medio ? (+m.preco_medio).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : "";
    const usar = cur && m.preco_medio
      ? `<div class="merc-usar-row">
          <div class="merc-inp-wrap"><span class="merc-rs" aria-hidden="true">R$</span><input type="text" inputmode="decimal" class="input merc-inp" data-merc-val value="${esc(valPadrao)}" placeholder="${esc(valPadrao)}" aria-label="Valor para aplicar no item"></div>
          <button type="button" class="btn merc-usar-btn" data-act="merc-usar" data-id="${esc(cur.id)}" data-v="${esc(String(m.preco_medio))}">${ic("check", "sm")}Usar este valor</button>
        </div>` : "";
    return `<div class="par">
      ${m.preco_medio ? `<div class="merc-val"><b>${esc(money(m.preco_medio))}</b><span>preço médio de um usado no Brasil</span></div>` : ""}
      ${faixa}${usar}
      ${m.resumo ? `<p class="par-resumo">${esc(m.resumo).replace(/R\$ (?=\d)/g, RS)}</p>` : ""}
      ${m.at ? `<p class="par-em">Pesquisado em ${esc(dataCurta(m.at.slice(0, 10)))}</p>` : ""}${mercFontes(m.fontes)}</div>`;
  }
  function itemMercHtml(it) {
    const st = IMERC.id === it.id ? IMERC.st : null;
    const btn = (icon, label) => `<button type="button" class="btn" data-act="item-merc" data-id="${esc(it.id)}">${ic(icon)}${label}</button>`;
    const head = `<h3 class="inews-h">${ic("wallet")}Preço de mercado</h3>`;
    if (!st) return `${head}<p class="muted">${mercDe()}</p>${btn(serpMercOn() ? "search" : "spark", "Buscar preço de mercado")}`;
    if (st.busy) return `${head}<div class="wbusy"><span class="spin"></span><p><b>Pesquisando preço de mercado…</b><span>Pode levar até um minuto.</span></p></div>`;
    if (st.error) return `${head}<p class="formerr">${esc(st.error)}</p>${btn("refresh", "Buscar de novo")}`;
    return `${head}${mercBody(st.m || {}, it)}<div class="inews-acts">${btn("refresh", "Buscar de novo")}<button type="button" class="btn danger" data-act="item-merc-del" data-id="${esc(it.id)}">${ic("trash")}Apagar</button></div>`;
  }
  function paintItemMerc() {
    const slot = sheet && sheet.itemId === IMERC.id && $('[data-slot="item-merc"]', sheet.dlg);
    const it = IMERC.id && D.itemById.get(IMERC.id);
    if (slot && it) slot.innerHTML = itemMercHtml(it);
  }
  function stopItemMerc() { IMERC.gen++; clearTimeout(IMERC.timer); }
  function loadItemMerc(it) {
    if (IMERC.id === it.id) { paintItemMerc(); return; }
    stopItemMerc();
    const my = IMERC.gen;
    Object.assign(IMERC, { id: it.id, st: null });
    paintItemMerc();
    API.get(`api/mercado?item=${encodeURIComponent(it.id)}`).then((r) => {
      if (my !== IMERC.gen) return;
      IMERC.st = r && r.preco_medio ? { m: r } : null;
      paintItemMerc();
    }).catch(() => {});
  }
  async function searchItemMerc(it) {
    if (!(aiOn() || serpMercOn())) { toast("Ligue a IA ou o SerpApi em Mais › Configurações › Integrações."); return; }
    stopItemMerc();
    const my = IMERC.gen;
    Object.assign(IMERC, { id: it.id, st: { busy: true } });
    paintItemMerc();
    const done = (st) => { if (my === IMERC.gen) { IMERC.st = st; paintItemMerc(); } };
    let id;
    try { id = (await API.post("api/mercado", { item: it.id })).id; }
    catch (e) { done({ error: e.message }); return; }
    const poll = async () => {
      if (my !== IMERC.gen) return;
      let st;
      try { st = await API.get(`api/mercado/${id}`); }
      catch (e) { done({ error: e.message }); return; }
      if (st.stage === "busy") { if (my === IMERC.gen) IMERC.timer = setTimeout(poll, 1200); return; }
      API.del(`api/mercado/${id}`).catch(() => {});
      if (st.stage === "error") { done({ error: st.msg }); return; }
      done({ m: st.mercado });
    };
    poll();
  }
  async function usarMerc(it, valor) {
    if (!it || !valor || !(valor > 0)) return;
    const antes = it.value;
    try {
      const res = await API.put(`api/items/${encodeURIComponent(it.id)}`, { value: valor, _base: it.updatedAt });
      setRev(res.rev); upsertItem(res.item); derive(); refreshAll();
      toast(`Valor: ${money(valor)}`, { action: "Desfazer", onAction: async () => {
        try {
          const now = D.itemById.get(it.id);
          const back = await API.put(`api/items/${encodeURIComponent(it.id)}`, { value: antes, _base: now?.updatedAt });
          setRev(back.rev); upsertItem(back.item); derive(); refreshAll();
        } catch (e) { fail(e); }
      } });
    } catch (e) { fail(e); }
  }
  const INEWS = { id: null, st: null, gen: 0, timer: null };
  function itemNewsHtml(it) {
    const st = INEWS.id === it.id ? INEWS.st : null;
    const btn = (icon, label) => `<button type="button" class="btn" data-act="item-news" data-id="${esc(it.id)}">${ic(icon)}${label}</button>`;
    const head = `<h3 class="inews-h">${ic("spark")}Novidades</h3>`;
    if (!st) return `${head}<p class="muted">Atualizações, recalls e modelos novos.</p>${btn("search", "Buscar novidades")}`;
    if (st.busy) return `${head}<div class="wbusy"><span class="spin"></span><p><b>Procurando novidades…</b><span>Pode levar até um minuto.</span></p></div>`;
    const del = !st.error && newsCount(st.r) ? `<button type="button" class="btn danger" data-act="item-news-del" data-id="${esc(it.id)}">${ic("trash")}Apagar</button>` : "";
    return `${head}${st.error ? `<p class="formerr">${esc(st.error)}</p>` : newsListHtml(st.r, it)}${del ? `<div class="inews-acts">${btn("refresh", "Buscar de novo")}${del}</div>` : btn("refresh", "Buscar de novo")}`;
  }
  // 1.63.0: Apagar as novidades de um equipamento (na ficha e na janela das Novidades): somem dele e dos outros cômodos
  // com o mesmo, e não voltam nas próximas conferências; o que sair de novo aparece
  async function dismissNews(it) {
    const ok = await confirmBox({ title: "Apagar as novidades?", body: "As novidades apagadas não voltam quando a IA conferir de novo.", ok: "Apagar", danger: true });
    if (!ok) return null;
    try {
      const r = await API.del(`api/news?item=${encodeURIComponent(it.id)}`);
      if (newsOv) { try { poeNews(await API.get("api/news")); } catch { /* fica a lista de antes */ } renderNews(); }
      if (INEWS.id === it.id) { INEWS.st = r && r.news ? { r } : null; paintItemNews(); }
      toast("Novidades apagadas.");
      return r;
    } catch (e) { fail(e); return null; }
  }
  // 1.217.6 (o dono, no OdisseIA: "tem que mostrar as novidades de jogos pendentes de leitura"; vale para todos os apps): na
  // ficha, a novidade conta como lida quando a lista aparece na tela. Antes, abrir a ficha já contava, também com ela lá
  // embaixo, e a linha saía do Agora sem ninguém ver
  let inewsOlho = null;
  function paintItemNews() {
    if (inewsOlho) inewsOlho.disconnect();
    const slot = sheet && sheet.itemId === INEWS.id && $('[data-slot="item-news"]', sheet.dlg);
    const it = INEWS.id && D.itemById.get(INEWS.id);
    if (!slot || !it) return;
    slot.innerHTML = itemNewsHtml(it);
    const r = INEWS.st && INEWS.st.r, li = newsNew(r) && $(".news > li", slot);
    if (!li) return;
    const olho = inewsOlho = new IntersectionObserver((xs) => {
      if (!xs.some((x) => x.intersectionRatio >= .5)) return;
      olho.disconnect();
      seenNews({ item: it.id }, r);
      if (INEWS.st && INEWS.st.r === r) INEWS.st = { ...INEWS.st, r: semNova(r), visto: true };
    }, { threshold: .5 });
    olho.observe(li);
  }
  function stopItemNews() { INEWS.gen++; clearTimeout(INEWS.timer); }
  function loadItemNews(it) {
    if (INEWS.id === it.id) { paintItemNews(); return; } // a ficha foi redesenhada: fica como estava
    stopItemNews();
    const my = INEWS.gen;
    const saved = newsOv && newsOv.itens && newsOv.itens[it.id];
    Object.assign(INEWS, { id: it.id, st: saved ? { r: saved } : null });
    paintItemNews();
    API.get(`api/news?item=${encodeURIComponent(it.id)}`).then((r) => {
      if (my !== INEWS.gen) return;
      INEWS.st = r && r.news ? { r } : null;
      paintItemNews();
    }).catch(() => {});
  }
  async function searchItemNews(it) {
    if (!aiOn()) { toast("A IA está desligada. Para usar, ligue em Mais › Configurações › Integrações."); return; }
    stopItemNews();
    const my = INEWS.gen;
    Object.assign(INEWS, { id: it.id, st: { busy: true } });
    paintItemNews();
    const done = (st) => { if (my === INEWS.gen) { INEWS.st = st; paintItemNews(); } };
    let id;
    try { id = (await API.post("api/news", { item: it.id })).id; }
    catch (e) { done({ error: e.message }); return; }
    const poll = async () => {
      if (my !== INEWS.gen) return;
      let st;
      try { st = await API.get(`api/news/${id}`); }
      catch (e) { done({ error: e.message }); return; }
      if (st.stage === "busy") { if (my === INEWS.gen) INEWS.timer = setTimeout(poll, 1200); return; }
      API.del(`api/news/${id}`).catch(() => {});
      if (st.stage === "error") { done({ error: st.msg }); return; }
      const r = { news: st.news, at: new Date().toISOString(), example: !!st.example };
      if (newsOv) { newsOv.itens = { ...(newsOv.itens || {}), [it.id]: r }; renderNews(); }
      done({ r });
    };
    poll();
  }
  // 1.215.0: guardada, da linha do Agora: o que o servidor tem agora (a lista daqui pode ser de antes), sem chamar a IA
  const novasGuardadas = (de) => API.get(`api/news?${de}`).then((r) => { if (!r.news) throw new Error("Estas novidades não estão mais guardadas."); return r; });
  function openNews(it, guardada = false) {
    if (!aiOn()) { toast("A IA está desligada. Para usar, ligue em Mais › Configurações › Integrações."); return; }
    let job = null, timer = null, gen = 0;
    const entry = openDialog({
      cls: "modal", label: "Novidades",
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("spark", `Novidades`)}</h2><button type="button" class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <div class="dlg-b"><p class="news-of">${esc(it.name)}</p><div data-slot="news" aria-live="polite"></div></div>
        ${pePesq()}</div>`,
      onClose: () => { gen++; clearTimeout(timer); if (job) API.del(`api/news/${job}`).catch(() => {}); job = null; },
    });
    const dlg = entry.dlg, slot = $('[data-slot="news"]', dlg), again = $("[data-again]", dlg), apagar = $("[data-apagar]", dlg);
    const show = (html, done, n = 0) => { slot.innerHTML = html; again.hidden = !done; apagar.hidden = !(done && n); };
    const error = (m) => show(`<p class="formerr">${esc(m)}</p>`, true);
    const render = (r) => { show(newsListHtml(r, it), true, newsCount(r)); seenNews({ item: it.id }, r); };
    async function poll(my) {
      let st;
      try { st = await API.get(`api/news/${job}`); }
      catch (e) { if (my === gen) error(e.message); return; }
      if (my !== gen) return;
      if (st.stage === "busy") { timer = setTimeout(() => poll(my), 1200); return; }
      API.del(`api/news/${job}`).catch(() => {});
      job = null;
      if (st.stage === "error") { error(st.msg); return; }
      const r = { news: st.news, at: new Date().toISOString(), example: !!st.example };
      if (newsOv) { newsOv.itens = { ...(newsOv.itens || {}), [it.id]: r }; renderNews(); }
      render(r);
    }
    async function start() {
      const my = ++gen;
      clearTimeout(timer);
      if (job) { API.del(`api/news/${job}`).catch(() => {}); job = null; }
      show(`<div class="wbusy"><span class="spin lg"></span><p><b>Procurando novidades…</b><span>Pode levar até um minuto.</span></p></div>`, false);
      try {
        const r = await API.post("api/news", { item: it.id });
        if (my !== gen) return;
        job = r.id;
        poll(my);
      } catch (e) { if (my === gen) error(e.message); }
    }
    dlg.addEventListener("click", (e) => {
      if (e.target.closest("[data-x]")) { requestClose(entry, { force: true }); return; }
      if (e.target.closest("[data-item]")) { finalizeThen(entry, () => nav(`#/i/${encodeURIComponent(it.id)}`)); return; } // a ficha do item; o Voltar volta para as Novidades
      if (e.target.closest("[data-again]")) start();
      if (e.target.closest("[data-apagar]")) dismissNews(it).then((r) => { if (r) render(r); });
    });
    dlg.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && e.target && e.target.matches("[data-merc-val]")) {
        e.preventDefault();
        const btn = $("[data-act='merc-usar']", slot);
        if (btn) btn.click();
      }
    });
    const my0 = gen;
    // o que já foi conferido fica guardado no servidor: abre na hora, sem chamar a IA
    const saved = !guardada && newsOv && newsOv.itens && newsOv.itens[it.id];
    if (saved) render(saved);
    else if (guardada) {
      show(`<p class="muted">Carregando…</p>`, false);
      novasGuardadas(`item=${encodeURIComponent(it.id)}`).then((r) => { if (my0 === gen) render(r); }).catch((e) => { if (my0 === gen) error(e.message); });
    }
    else API.get("api/news").then((ov) => { poeNews(ov); const r = (ov.itens || {})[it.id]; if (my0 === gen) { if (r) render(r); else start(); } }).catch(() => { if (my0 === gen) start(); });
  }
  // a janela de um app do celular (1.56.0): as novidades guardadas (ou a busca, se ainda não foi conferido), Buscar de novo
  // e Deixar de fora; um deixado de fora mostra só o Acompanhar, que volta a conferir
  function openAppNews(a0, guardada = false) {
    if (a0.pc ? !pcOn() : !appsOn()) return;
    let job = null, timer = null, gen = 0, a = a0;
    const entry = openDialog({
      cls: "modal", label: "Novidades",
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("spark", `Novidades`)}</h2><button type="button" class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <div class="dlg-b"><p class="news-of">${esc(a.nome)}</p><div data-slot="news" aria-live="polite"></div></div>
        ${pePesq(`<button type="button" class="btn" data-fora hidden>${ic("archive")}Deixar de fora</button><button type="button" class="btn primary" data-dentro hidden>${ic("plus")}Acompanhar</button>`)}</div>`,
      onClose: () => { gen++; clearTimeout(timer); if (job) API.del(`api/news/${job}`).catch(() => {}); job = null; },
    });
    const dlg = entry.dlg, slot = $('[data-slot="news"]', dlg), again = $("[data-again]", dlg), apagar = $("[data-apagar]", dlg), fora = $("[data-fora]", dlg), dentro = $("[data-dentro]", dlg);
    const show = (html, done, n = 0) => { slot.innerHTML = html; again.hidden = !done; apagar.hidden = !(done && n); fora.hidden = !done || !!a.pc; dentro.hidden = true; };
    const error = (m) => show(`<p class="formerr">${esc(m)}</p>`, true);
    // 1.70.0: Apagar as novidades do app (como as de um equipamento): não voltam nas próximas conferências
    const render = (r) => {
      show(newsListHtml(r, { name: a.nome }), true, newsCount(r));
      seenNews({ pacote: a.pacote }, r);
    };
    async function dismissApp() {
      const ok = await confirmBox({ title: "Apagar as novidades?", body: "As novidades apagadas não voltam quando a IA conferir de novo.", ok: "Apagar", danger: true });
      if (!ok) return;
      try {
        const r = await API.del(`api/news?pacote=${encodeURIComponent(a.pacote)}`);
        update((x) => ({ ...x, res: r }));
        if (document.contains(dlg)) render(r);
        toast("Novidades apagadas.");
      } catch (e) { fail(e); }
    }
    const update = (fn) => { // o app na lista das Novidades, sem ler tudo de novo
      const L = (a.pc ? newsOv && newsOv.pc && newsOv.pc.lista : newsOv && newsOv.apps && newsOv.apps.lista) || [];
      const k = L.findIndex((x) => x.pacote === a.pacote);
      if (k >= 0) { L[k] = a = fn(L[k]); renderNews(); paintAppsDet(); }
    };
    async function poll(my) {
      let st;
      try { st = await API.get(`api/news/${job}`); }
      catch (e) { if (my === gen) error(e.message); return; }
      if (my !== gen) return;
      if (st.stage === "busy") { timer = setTimeout(() => poll(my), 1200); return; }
      API.del(`api/news/${job}`).catch(() => {});
      job = null;
      if (st.stage === "error") { error(st.msg); return; }
      const r = { news: st.news, at: new Date().toISOString(), example: !!st.example };
      update((x) => ({ ...x, res: r }));
      render(r);
    }
    async function start() {
      const my = ++gen;
      clearTimeout(timer);
      if (job) { API.del(`api/news/${job}`).catch(() => {}); job = null; }
      show(`<div class="wbusy"><span class="spin lg"></span><p><b>Procurando novidades…</b><span>Pode levar até um minuto.</span></p></div>`, false);
      try {
        const r = await API.post("api/news/app", { pacote: a.pacote });
        if (my !== gen) return;
        job = r.id;
        poll(my);
      } catch (e) { if (my === gen) error(e.message); }
    }
    async function choose(acompanhar) {
      try { poeNews(await API.put("api/news/app", { pacote: a.pacote, acompanhar })); }
      catch (e) { fail(e); return; }
      renderNews();
      paintAppsDet();
      if (acompanhar) { a = { ...a, conferir: true, manual: true }; start(); return; }
      requestClose(entry, { force: true });
      toast(`${a.nome}: deixado de fora`);
    }
    dlg.addEventListener("click", (e) => {
      if (e.target.closest("[data-x]")) { requestClose(entry, { force: true }); return; }
      if (e.target.closest("[data-again]")) start();
      if (e.target.closest("[data-apagar]")) dismissApp();
      if (e.target.closest("[data-fora]")) choose(false);
      if (e.target.closest("[data-dentro]")) choose(true);
    });
    const my0 = gen;
    if (a.res) render(a.res);
    else if (guardada) { // 1.215.0: da linha do Agora
      show(`<p class="muted">Carregando…</p>`, false);
      novasGuardadas(`pacote=${encodeURIComponent(a.pacote)}`).then((r) => { if (my0 === gen) render(r); }).catch((e) => { if (my0 === gen) error(e.message); });
    }
    else if (a.conferir === false) { slot.innerHTML = `<p class="muted">Deixado de fora das novidades.</p>`; dentro.hidden = false; }
    else start();
  }
  async function addWebPhoto(it) {
    // na ficha, o item já existe: os dados da IA só completam o que está vazio (nunca o nome nem um valor já dado)
    const got = await webPhotoSearch({ name: it.name, details: it.details, qty: it.qty, fills: (p) => webFills(D.itemById.get(it.id) || it, p, false, isCons(it.room)), cons: isCons(it.room) });
    const cur = got && D.itemById.get(it.id);
    if (!cur) return;
    const add = webFills(cur, got.product, false, isCons(it.room));
    const keys = Object.keys(add);
    if (!got.file && !keys.length) return;
    const before = { photos: [...(cur.photos || [])], photoSrc: { ...(cur.photoSrc || {}) } };
    keys.forEach((k) => { before[k] = cur[k]; });
    const body = { ...add };
    if (got.file) Object.assign(body, { photos: [...before.photos, got.file], photoSrc: { ...before.photoSrc, [got.file]: got.src } });
    try {
      const res = await API.put(`api/items/${encodeURIComponent(cur.id)}`, { ...body, _base: cur.updatedAt });
      setRev(res.rev); upsertItem(res.item); derive(); refreshAll();
      const msg = got.file ? `Foto de ${siteOf(got.src)} adicionada${keys.length ? ", com os dados do produto" : ""}` : "Dados do produto preenchidos";
      toast(msg, { action: "Desfazer", onAction: async () => {
        try {
          const now = D.itemById.get(cur.id);
          const back = await API.put(`api/items/${encodeURIComponent(cur.id)}`, { ...before, _base: now?.updatedAt });
          setRev(back.rev); upsertItem(back.item); derive(); refreshAll();
        } catch (e) { fail(e); }
      } });
    } catch (e) { fail(e); }
  }

  // ------------------------------------------------------------------ detalhe do item
  // 1.215.0: a ficha aberta já numa parte dela (o data-slot), com o foco no botão marcado de lá
  let fichaEm = "";
  function abrirFichaEm(it, slot) { fichaEm = slot; nav(`#/i/${encodeURIComponent(it.id)}`); }
  function showItemSheet(it) {
    const html = itemSheetHtml(it);
    if (sheet) {
      // 1.178.0: o mesmo item desenhado de novo (o Amei, o Arquivar) fica onde estava, e não volta para o alto
      const corpo = sheet.itemId === it.id && rolaDaJanela(sheet.dlg), y = corpo ? corpo.scrollTop : 0;
      const box = sheet.dlg.querySelector("#toasts");
      sheet.dlg.innerHTML = html;
      if (box) sheet.dlg.append(box);
      if (y) { const c = rolaDaJanela(sheet.dlg); if (c) c.scrollTop = y; }
      sheet.dlg.setAttribute("aria-label", it.name); sheet.itemId = it.id; sheet.closing = false;
    } else {
      sheet = openDialog({ cls: "sheet", html, routed: true, label: it.name });
      sheet.itemId = it.id;
      sheet.onRouteClose = leaveItem;
      sheet.onClose = () => { sheet = null; stopItemNews(); INEWS.id = null; stopItemRec(); IREC.id = null; stopItemPar(); IPAR.id = null; stopItemMerc(); IMERC.id = null; IMAN.gen++; IMAN.id = null; };
    }
    if (manualOn(it)) loadItemManual(it);
    if (recOn(it)) loadItemRec(it);
    if (mercOn(it)) loadItemMerc(it);
    if (it.fipe && isBens(it.room)) loadItemFipe(it);
    if (parOn(it)) loadItemPar(it);
    if (newsOn() && it.cat === "eletronicos") loadItemNews(it); // as novidades são só dos eletrônicos
    if (S.resolvia) loadTarefas(it);
    if (memoriaOn() && !isCons(it.room)) loadAnotacoes(it); // 1.172.2: também nos bens (o dono: "nos bens não aparece as anotações igual os itens")
    if (S.economia && isCons(it.room)) loadCompras(it);
    if (anxOn() && (S.notebook || {}).conectado && (it.anexos || []).some((a) => a.nb)) loadNotebook(it.id); // 1.180.0
    const parte = fichaEm && $(`[data-slot="${fichaEm}"]`, sheet.dlg);
    fichaEm = "";
    if (parte) {
      parte.scrollIntoView({ block: "center" });
      ($('[aria-pressed="true"]', parte) || $("button", parte)).focus({ preventScroll: true });
    }
  }
  // -- Tarefas no ResolvIA (com Usar equipamentos ligado lá): as abertas ligadas ao item e a Nova tarefa, que entra numa
  // lista do Home Assistant e fica ligada ao item (e ao cômodo) no ResolvIA. O servidor faz as duas coisas.
  const TAREFAS = { id: null, st: null }; // st: {lista: [...]} | {erro} | null (carregando)
  const prazoCurto = (d) => { const x = diaLocal(d); if (!x) return ""; const h = new Date(); h.setHours(0, 0, 0, 0);
    const n = Math.round((x - h) / 864e5); return n === 0 ? "hoje" : n === 1 ? "amanhã" : n < 0 ? `atrasada desde ${dataCurta(d).slice(0, 5)}` : `até ${dataCurta(d).slice(0, 5)}`; };
  function tarefasHtml(it) {
    const st = TAREFAS.id === it.id ? TAREFAS.st : null;
    if (!st) return `<p class="muted">Carregando…</p>`;
    if (st.erro) return naoVeio(st.erro, 'data-act="de-novo" data-de="tarefas"');
    if (!st.lista.length) return `<p class="muted">Nenhuma tarefa aberta.</p>`;
    // 1.156.0 (o dono: "eu poder clicar ali na tarefa e abrir as alterações dela. e também poder ao lado da tarefa marcar
    // como concluida"): o ✓ à esquerda conclui; o toque no nome abre a janela da tarefa no próprio ResolvIA
    // 1.174.0: uma manutenção ou rotina do CronologIA (o cal e o ev) abre o Editar de lá, também sem a tela do ResolvIA
    return `<ul class="tlist">${st.lista.map((t, k) => { const abre = podeAbrir(t); return `<li class="trow"><button type="button" class="tchk" data-act="tarefa-concluir" data-id="${esc(it.id)}" data-k="${k}" aria-label="Concluir: ${esc(t.tarefa)}" title="Concluir">${ic("check")}</button><${abre ? `button type="button" class="tabre" data-act="tarefa-abrir" data-id="${esc(it.id)}" data-k="${k}"` : `div class="tabre"`}><span class="ttx"><b>${esc(t.tarefa)}</b><span>${esc(t.nome_lista)}${t.prazo ? ` · ${esc(prazoCurto(t.prazo))}` : ""}${t.iguais > 1 ? ` · ${int(t.iguais)} iguais na lista` : ""}</span></span>${abre ? `${ic("chev")}</button>` : "</div>"}</li>`; }).join("")}</ul>`;
  }
  const daCronologia = (t) => !!(t && t.cal && t.ev && S.cronologiaTela);
  const podeAbrir = (t) => !!S.resolviaTela || daCronologia(t);
  /** 1.156.0: o ✓ de uma tarefa: some na hora, o servidor marca no Home Assistant e a lista vem de novo. */
  async function concluirTarefa(it, k) {
    const st = TAREFAS.id === it.id ? TAREFAS.st : null;
    const t = st && st.lista ? st.lista[k] : null;
    if (!t) return;
    st.lista = st.lista.filter((x) => x !== t);
    paintTarefas(it);
    try {
      await API.post("api/resolvia/concluir", { item: it.id, lista: t.lista, uid: t.uid || "", tarefa: t.tarefa });
      toast(`Tarefa concluída: ${t.tarefa}`);
    } catch (e) { toast(e.message); }
    loadTarefas(it, true);
  }
  function paintTarefas(it) {
    const el = sheet && sheet.itemId === it.id ? $('[data-slot="tarefas-lista"]', sheet.dlg) : null;
    if (el) el.innerHTML = tarefasHtml(it);
  }
  function loadTarefas(it, again = false) {
    if (TAREFAS.id === it.id && TAREFAS.st && !again) { paintTarefas(it); return; }
    Object.assign(TAREFAS, { id: it.id, st: again ? TAREFAS.st : null });
    paintTarefas(it);
    API.get(`api/resolvia/tarefas?item=${encodeURIComponent(it.id)}`)
      .then((r) => { if (TAREFAS.id === it.id) { TAREFAS.st = { lista: r.tarefas || [] }; paintTarefas(it); } })
      .catch((e) => { if (TAREFAS.id === it.id) { TAREFAS.st = { erro: e }; paintTarefas(it); } });
  }
  // -- Anotações no MemorIA (1.153.0; o dono: "E com opção de ativar no inventaria eu poder ver anotações associadas ao
  // equipamento direto por aqui"): os blocos do MemorIA ligados ao item (MemorIA 1.86.0, Usar equipamentos), com a última
  // folha de cada um; o toque abre o bloco no MemorIA (o painel dele, pelo Home Assistant em volta).
  const ANOTA = { id: null, st: null }; // st: {lista} | {erro} | null (carregando)
  const PAPEIS = ["pautado", "quadriculado", "pontilhado", "liso"];
  function anotacoesHtml(it) {
    const st = ANOTA.id === it.id ? ANOTA.st : null;
    if (!st) return `<p class="muted">Carregando…</p>`;
    if (st.erro) return naoVeio(st.erro, 'data-act="de-novo" data-de="anotacoes"');
    // 1.169.0: com a Nova folha (a tela do MemorIA), ela mesma liga um bloco ao item
    if (!st.lista.length) return `<p class="muted">${S.memoriaTela ? "Nenhuma anotação deste item ainda." : "Nenhum bloco ligado a este item. No MemorIA, escolha o equipamento no Ajustes do bloco."}</p>`;
    // 1.156.0 (o dono: "mostrar no padrão de caderno aqui bonitinho para poder efetuar a leitura"): embaixo do bloco, a
    // última folha como uma folha de caderno (as pautas, a margem na cor do bloco, o título e o texto com as linhas); uma
    // folha longa mostra o começo e o Ler tudo (folha-toda) abre o resto
    return `<ul class="alist">${st.lista.map((a, k) => {
      const texto = a.texto || a.trecho || "";
      const longa = texto.length > 420 || texto.split("\n").length > 9;
      // 1.157.0 (o dono: "respeitar a config. da folha, se a folha é lisa, com essas linhas, etc... isso é tudo configurado
      // no bloco"): o papel (pautado, quadriculado, pontilhado ou liso) e a letra (à mão ou normal) do bloco no MemorIA
      const papel = PAPEIS.includes(a.papel) ? a.papel : "pautado";
      return `<li class="anota"${a.cor ? ` data-accent="${esc(a.cor)}"` : ""}><button type="button" class="arow" data-act="anotacao-abrir" data-bloco="${esc(a.bloco_id)}">
        <span class="zone-ic"${a.cor ? ` data-accent="${esc(a.cor)}"` : ""}>${ic("book")}</span>
        <span class="atx"><b>${esc(a.bloco)}${a.arquivado ? ` <span class="muted">· arquivado</span>` : ""}</b>
          <span>${esc([!a.folhas ? "Sem folhas" : a.folhas > 1 ? `${int(a.folhas)} folhas` : "1 folha", a.atualizada ? dataCurta(a.atualizada) : ""].filter(Boolean).join(" · "))}</span></span>
        ${S.memoriaPainel ? ic("chev") : ""}</button>
        ${a.titulo || texto ? `<div class="folha papel-${papel}${a.letra === "normal" ? " normal" : ""}${longa ? " longa" : ""}" id="folha-${k}">${a.titulo ? `<b class="folha-t">${esc(a.titulo)}</b>` : ""}${texto ? `<p class="folha-x">${esc(texto)}</p>` : ""}</div>
        ${longa ? `<button type="button" class="link folha-toda" data-act="folha-toda" aria-expanded="false" aria-controls="folha-${k}">${ic("chev")}<span>Ler tudo</span></button>` : ""}` : ""}</li>`;
    }).join("")}</ul>`;
  }
  /** O Ler tudo de uma folha longa: abre e fecha o resto do texto. */
  function folhaToda(b) {
    const f = b.closest(".anota") && $(".folha", b.closest(".anota"));
    if (!f) return;
    const toda = f.classList.toggle("toda");
    b.setAttribute("aria-expanded", toda ? "true" : "false");
    $("span", b).textContent = toda ? "Ler menos" : "Ler tudo";
  }
  function paintAnotacoes(it) {
    const el = sheet && sheet.itemId === it.id ? $('[data-slot="anotacoes-lista"]', sheet.dlg) : null;
    if (el) el.innerHTML = anotacoesHtml(it);
  }
  function loadAnotacoes(it) {
    Object.assign(ANOTA, { id: it.id, st: null });
    paintAnotacoes(it);
    API.get(`api/memoria/anotacoes?item=${encodeURIComponent(it.id)}`)
      .then((r) => { if (ANOTA.id === it.id) { ANOTA.st = { lista: r.anotacoes || [] }; paintAnotacoes(it); } })
      .catch((e) => { if (ANOTA.id === it.id) { ANOTA.st = { erro: e }; paintAnotacoes(it); } });
  }
  /** O bloco no MemorIA: o caminho /app/<slug>/bloco/<id> no Home Assistant em volta (como os links das rondas). */
  function abrirAnotacao(bloco) {
    if (!S.memoriaPainel) return;
    const href = `${S.memoriaPainel}/bloco/${encodeURIComponent(bloco)}`;
    try {
      const p = window.parent;
      if (p !== window && p.document) {
        p.history.pushState(null, "", href);
        p.dispatchEvent(new p.CustomEvent("location-changed", { detail: { replace: false } }));
        return;
      }
    } catch (e) { /* outra origem em volta */ }
    window.open(href, "_blank", "noopener");
  }
  // -- Compras no EconomIA (1.85.0; com Consumíveis do InventarIA ligado lá): na ficha de um consumível, se ele está na
  // lista de compras, as últimas compras e a Reposição, e os botões Pôr na lista e Repor (a cada duração dele).
  const COMPRAS = { id: null, st: null }; // st: {c} | {erro} | null (carregando)
  // 1.169.0 (o dono: "botao de adicionar na lista de compras top, mas dai não deixa tirar pelo mesmo botão"): o carrinho da
  // linha liga e desliga; a tela lembra os que estão na lista (o que o EconomIA disse por último) e pinta o botão de cada um
  const NA_LISTA = new Set(), LISTA_EM = new Map(); // LISTA_EM: quando a tela soube de cada um por último
  function marcaCompra(id, on, pinta = true) {
    const mudou = NA_LISTA.has(id) !== on;
    LISTA_EM.set(id, Date.now());
    if (on) NA_LISTA.add(id); else NA_LISTA.delete(id);
    const txt = on ? "Tirar da lista de compras" : "Pôr na lista de compras";
    for (const x of $$(`[data-act="linha-compra"][data-id="${CSS.escape(id)}"]`)) {
      x.classList.toggle("na-lista", on);
      x.setAttribute("aria-pressed", String(on));
      x.setAttribute("aria-label", txt);
      x.title = txt;
      const t = x.querySelector(".ia-t");
      if (t) t.textContent = txt;
    }
    if (mudou && pinta) pintaAgora(); // 1.215.0: sai do cartão e do número do Agora, ou volta
  }
  const diaBr = (d) => (/^\d{4}-\d{2}-\d{2}$/.test(d || "") ? `${d.slice(8)}/${d.slice(5, 7)}/${d.slice(0, 4)}` : "");
  // 1.189.2 (o dono, com o print da seção: «Revisar espaçamentos»): o Em qual lista? como um campo (o título a 7 px das
  // escolhas) e as listas em botões do padrão (a borda, 50 px, o raio e a cor dos outros botões da ficha), duas por linha
  function comprasHtml(it) {
    const st = COMPRAS.id === it.id ? COMPRAS.st : null;
    if (!st) return `<p class="muted">Carregando…</p>`;
    if (st.erro) return naoVeio(st.erro, 'data-act="de-novo" data-de="compras"');
    const c = st.c, rep = c.reposicao;
    // 1.86.0: o item de lá que casou pelo nome parecido aparece com o nome dele ("Creme de mãos Nivea 50 g")
    const outro = c.item && c.item.trim().toLowerCase() !== it.name.trim().toLowerCase() ? ` · ${c.item}` : "";
    const linhas = [
      ["Lista de compras", c.na_lista ? `Está na lista${outro}` : `Fora da lista${c.vezes ? outro : ""}`],
      ["Última compra", c.ultima ? `${diaBr(c.ultima)}${c.vezes > 1 ? ` · ${int(c.vezes)} compras` : ""}` : "Nenhuma"],
      ["Reposição", rep ? `${rep.texto}${rep.na_hora ? " · na hora de repor" : rep.proxima ? ` · volta em ${diaBr(rep.proxima)}` : ""}` : "Não"],
    ];
    return `<ul class="tlist clist">${linhas.map(([t, v]) => `<li><b>${esc(t)}</b><span>${esc(v)}</span></li>`).join("")}</ul>
      <div class="cbtns">${c.na_lista
        ? `<button type="button" class="btn" data-act="compra-fazer" data-acao="tirar_lista" data-id="${esc(it.id)}">${ic("close")}Tirar da lista</button>`
        : `<button type="button" class="btn" data-act="compra-fazer" data-acao="lista" data-id="${esc(it.id)}">${ic("plus")}Pôr na lista</button>`}
        ${rep
          ? `<button type="button" class="btn" data-act="compra-fazer" data-acao="tirar_repor" data-id="${esc(it.id)}">${ic("close")}Tirar reposição</button>`
          : durNum(it.dur) ? `<button type="button" class="btn" data-act="compra-fazer" data-acao="repor" data-id="${esc(it.id)}">${ic("clock")}Repor a cada ${esc(durText(it.dur))}</button>` : ""}</div>
      ${st.escolher && c.na_lista && (c.listas || []).length > 1 ? `<div class="sub-box clistas"><div class="field"><span class="lbl" id="clistas-t">${oti("checks")}Em qual lista?</span>
        <div class="clistas-b" role="group" aria-labelledby="clistas-t">${c.listas.map((n) => { const on = !!(st.nas && st.nas.has(n)); return `<button type="button" class="btn${on ? " on" : ""}" aria-pressed="${on}" data-act="compra-fazer" data-acao="lista" data-lista="${esc(n)}" data-id="${esc(it.id)}">${ic(on ? "check" : "cart")}${esc(n)}</button>`; }).join("")}</div></div></div>` : ""}`;
  }
  function paintCompras(it) {
    const el = sheet && sheet.itemId === it.id ? $('[data-slot="compras-lista"]', sheet.dlg) : null;
    if (el) el.innerHTML = comprasHtml(it);
  }
  function loadCompras(it) {
    if (COMPRAS.id === it.id && COMPRAS.st && COMPRAS.nome === it.name) { paintCompras(it); return; }
    Object.assign(COMPRAS, { id: it.id, nome: it.name, st: null });
    paintCompras(it);
    API.get(`api/economia/compras?item=${encodeURIComponent(it.id)}`)
      .then((r) => { marcaCompra(it.id, !!(r.compras && r.compras.na_lista)); if (COMPRAS.id === it.id) { COMPRAS.st = { c: r.compras }; paintCompras(it); } })
      .catch((e) => { if (COMPRAS.id === it.id) { COMPRAS.st = { erro: e }; paintCompras(it); } });
  }
  async function compraFazer(b) {
    const it = D.itemById.get(b.dataset.id);
    if (!it || b.disabled) return;
    const st = COMPRAS.id === it.id ? COMPRAS.st : null;
    // 1.86.0: com várias listas prontas no EconomIA, o Pôr na lista pergunta em qual (os nomes vêm de lá). 1.203.0 (o dono,
    // com o print: "ao adicionar por na lista, deixa abrir o em qual lista, mas já marca a lista padrão e já deixa adicionado
    // nela"): já põe na lista padrão do EconomIA e abre o Em qual lista com ela marcada; outra lista põe lá também
    const varias = !!(st && st.c && (st.c.listas || []).length > 1);
    if (varias && st.nas && b.dataset.lista && st.nas.has(b.dataset.lista)) return;  // já está nessa
    const lista = b.dataset.lista || (b.dataset.acao === "lista" && varias ? st.c.lista_padrao || "" : "");
    b.disabled = true;
    try {
      const r = await API.post("api/economia/compras", { item: it.id, acao: b.dataset.acao, ...(lista ? { lista } : {}) });
      const nas = b.dataset.acao === "lista" && varias ? new Set([...(b.dataset.lista && st.nas ? st.nas : []), ...(lista ? [lista] : [])]) : null;
      Object.assign(COMPRAS, { id: it.id, nome: it.name, st: { c: r.compras, ...(nas && r.compras.na_lista ? { escolher: true, nas } : {}) } });
      paintCompras(it);
      marcaCompra(it.id, !!r.compras.na_lista);
      const texto = r.compras.texto || ({ lista: "Na lista de compras do EconomIA.", repor: "Na Reposição do EconomIA.", tirar_lista: "Tirado da lista de compras.", tirar_repor: "Tirado da Reposição." }[b.dataset.acao] || "Atualizado no EconomIA.");
      toast(texto, b.dataset.acao !== "tirar_lista" ? {} : { action: "Desfazer", onAction: async () => { // 1.226.1: como no carrinho da linha
        try {
          const v = await API.post("api/economia/compras", { item: it.id, acao: "lista", desfazer: true });
          Object.assign(COMPRAS, { id: it.id, nome: it.name, st: { c: v.compras } });
          paintCompras(it);
          marcaCompra(it.id, !!v.compras.na_lista);
          toast(v.compras.texto || "Na lista de compras do EconomIA.");
        } catch (err) { fail(err); }
      } });
    } catch (e) { b.disabled = false; fail(e); }
  }
  // 1.167.0 (o dono: "criar botão ali do lado para adicionar na lista de compra, ao lado do substituir"): atalho direto na linha do consumível
  async function linhaCompra(it, b) {
    if (!it || !S.economia || (b && b.disabled)) return;
    // 1.215.0: o botão desligado perde o foco do teclado; a resposta o devolve antes de pintar (no Agora, a linha sai e o foco
    // passa para a seguinte)
    const noFoco = b && document.activeElement === b;
    const solta = () => { if (b && b.disabled && document.contains(b)) { b.disabled = false; if (noFoco && document.activeElement === document.body) b.focus({ preventScroll: true }); } };
    if (b) b.disabled = true;
    // 1.211.0 (o dono, com o print do aviso por cima do «em qual lista?»: "Tirar fora essa notificação"): com a janela das
    // listas aberta, sem o aviso (a lista marcada já diz); com uma lista só, o aviso com o Desfazer, como antes
    const ficou = (c) => { Object.assign(COMPRAS, { id: it.id, nome: it.name, st: { c } }); paintCompras(it); solta(); marcaCompra(it.id, !!c.na_lista); return c; };
    const fazer = async (mais) => ficou((await API.post("api/economia/compras", { item: it.id, ...mais })).compras);
    const naLista = (texto) => toast(texto || "Na lista de compras do EconomIA.", {
      action: "Desfazer",
      onAction: async () => { try { await fazer({ acao: "tirar_lista" }); toast("Tirado da lista de compras."); } catch (err) { fail(err); } },
    });
    const por = async (lista = "", aviso = true) => {
      const c = await fazer({ acao: "lista", ...(lista ? { lista } : {}) });
      if (aviso) naLista(c.texto);
    };
    try {
      const r = await API.get(`api/economia/compras?item=${encodeURIComponent(it.id)}`);
      const c = r.compras || {};
      // 1.226.1: o botão dizia Pôr e alguém já tinha posto: fica na lista (antes, o toque tirava)
      if (c.na_lista && !NA_LISTA.has(it.id)) { ficou(c); naLista(); return; }
      // 1.226.2: e o contrário: o botão dizia Tirar, e já tinham comprado ou tirado lá (o toque punha de volta)
      if (!c.na_lista && NA_LISTA.has(it.id)) { ficou(c); toast(`${it.name} já não estava na lista de compras.`); return; }
      Object.assign(COMPRAS, { id: it.id, nome: it.name, st: { c } });
      // 1.169.0: já na lista, o mesmo botão tira. 1.226.1: o Desfazer devolve como era (a quantidade, o setor e as listas)
      if (c.na_lista) {
        await fazer({ acao: "tirar_lista" });
        toast(`${it.name} saiu da lista de compras.`, {
          action: "Desfazer",
          onAction: async () => { try { toast((await fazer({ acao: "lista", desfazer: true })).texto || "Na lista de compras do EconomIA."); } catch (err) { fail(err); } },
        });
        return;
      }
      if ((c.listas || []).length > 1) {
        // 1.203.0: já na lista padrão (o dono: "já marca a lista padrão e já deixa adicionado nela"); a janela continua para
        // pôr também em outra
        const padrao = c.listas.includes(c.lista_padrao) ? c.lista_padrao : "";
        await por(padrao, false);
        const nas = new Set(padrao ? [padrao] : []);
        const chip = (n) => `<button type="button" class="chip${nas.has(n) ? " on" : ""}" aria-pressed="${nas.has(n)}" data-lc-lista="${esc(n)}">${icTxt(nas.has(n) ? "check" : "cart", esc(n))}</button>`;
        const entry = openDialog({
          cls: "modal narrow", label: "Pôr na lista de compras",
          html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("cart", "Pôr na lista de compras")}</h2><button type="button" class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
            <div class="dlg-b"><p class="muted dlg-intro">${esc(it.name)} — em qual lista?</p>
              <div class="chips grid" data-lc-chips>${c.listas.map(chip).join("")}</div></div></div>`,
        });
        let indo = false;
        entry.dlg.addEventListener("click", async (e) => {
          if (e.target.closest("[data-x]")) { requestClose(entry, { force: true }); return; }
          const ch = e.target.closest("[data-lc-lista]");
          if (!ch || indo || nas.has(ch.dataset.lcLista)) return;
          indo = true;
          try {
            await por(ch.dataset.lcLista, false);
            nas.add(ch.dataset.lcLista);
            $("[data-lc-chips]", entry.dlg).innerHTML = c.listas.map(chip).join("");
          } catch (err) { fail(err); }
          indo = false;
        });
        return;
      }
      await por("");
    } catch (e) { fail(e); } finally { solta(); }
  }
  const PRAZOS = [["", "Sem prazo"], [0, "Hoje"], [1, "Amanhã"], [7, "Em 7 dias"], [30, "Em 30 dias"], ["outra", "Outra data"]];
  // 1.135.0: a Garantia até (o valor: os meses a partir de hoje)
  const GARANTIAS = [["", "Sem garantia", "close"], ["12", "Em 1 ano", "calendar"], ["24", "Em 2 anos", "calendar"], ["outra", "Outra data", "calendar"]];
  // 1.226.0, IN-R46: a Validade de um consumível (o valor: os meses a partir de hoje)
  const VALIDADES = [["", "Sem validade", "close"], ["1", "Em 1 mês", "calendar"], ["6", "Em 6 meses", "calendar"], ["12", "Em 1 ano", "calendar"],
    ["24", "Em 2 anos", "calendar"], ["outra", "Outra data", "calendar"]];
  const PRAZO_IC = { "": "close", 0: "sun", 1: "clock", 7: "calendar", 30: "calendar" };
  const diaMais = (n) => { const d = new Date(); d.setDate(d.getDate() + n); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; };
  // Outra data (1.49.1): o mês no visual do app (nunca a janela de data do celular), como no ResolvIA; o domingo primeiro
  const mesMais = (ym, n) => { const [y, m] = ym.split("-").map(Number); const d = new Date(y, m - 1 + n, 1); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`; };
  // ate (1.134.0): o último dia que dá para escolher (os depois ficam inativos; o Vendido: até amanhã, a folga do fuso)
  // meses (1.135.0, o dono: "campos de data deve ser no padrão"; como no ResolvIA): tocar no nome do mês mostra os meses do
  // ano, com as setas do ano; um toque no mês volta aos dias dele
  const MESES_CURTOS = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];
  function calHtml(ym, valor, ate = "", meses = false) {
    const [y, m] = ym.split("-").map(Number);
    const hoje = diaMais(0), n = new Date(y, m, 0).getDate(), antes = new Date(y, m - 1, 1).getDay();
    if (meses) {
      const mes = (k) => `${y}-${String(k + 1).padStart(2, "0")}`;
      return `<div class="tcal" role="group" aria-label="Escolher o mês"><div class="tcal-h">
        <button type="button" class="btn ghost icon" data-cal="-12" aria-label="Ano anterior">${ic("back", "sm")}</button>
        <button type="button" class="tcal-t" data-cal-meses aria-live="polite" aria-label="${y}: voltar aos dias">${y}</button>
        <button type="button" class="btn ghost icon tcal-next" data-cal="12" aria-label="Próximo ano">${ic("chev", "sm")}</button></div>
        <div class="tcal-m">${MESES_CURTOS.map((nome, k) => `<button type="button" class="tcal-mes${mes(k) === String(valor).slice(0, 7) ? " on" : ""}${mes(k) === hoje.slice(0, 7) ? " hoje" : ""}" data-mes="${mes(k)}"${ate && mes(k) > ate.slice(0, 7) ? " disabled" : ""}>${nome}</button>`).join("")}</div></div>`;
    }
    const titulo = new Date(y, m - 1, 1).toLocaleDateString("pt-BR", { month: "long", year: "numeric" });
    const nomeMes = titulo.charAt(0).toUpperCase() + titulo.slice(1);
    const dia = (k) => `${ym}-${String(k).padStart(2, "0")}`;
    return `<div class="tcal" role="group" aria-label="Escolher a data"><div class="tcal-h">
        <button type="button" class="btn ghost icon" data-cal="-1" aria-label="Mês anterior">${ic("back", "sm")}</button>
        <button type="button" class="tcal-t" data-cal-meses aria-live="polite" aria-label="${esc(nomeMes)}: escolher o mês e o ano">${esc(nomeMes)}</button>
        <button type="button" class="btn ghost icon tcal-next" data-cal="1" aria-label="Próximo mês">${ic("chev", "sm")}</button></div>
      <div class="tcal-g">${["D", "S", "T", "Q", "Q", "S", "S"].map((w) => `<span class="tcal-w" aria-hidden="true">${w}</span>`).join("")}${"<span></span>".repeat(antes)}${Array.from({ length: n }, (_, k) => dia(k + 1)).map((d) =>
        `<button type="button" class="tcal-d${d === valor ? " on" : ""}${d === hoje ? " hoje" : ""}" data-day="${d}" aria-pressed="${d === valor}" aria-label="${esc(dataCurta(d))}"${ate && d > ate ? " disabled" : ""}>${+d.slice(8)}</button>`).join("")}</div></div>`;
  }
  // 1.135.0: o mês de uma Outra data, num lugar só (a Nova tarefa, o Vendido e a Garantia até): as setas trocam o mês (ou o
  // ano, nos meses), o nome do mês mostra os meses do ano, e o toque no dia escolhe e fecha o mês (aoEscolher(AAAA-MM-DD))
  function calendario(cal, { ate = "", aoEscolher = () => {} } = {}) {
    const st = { mes: diaMais(0).slice(0, 7), valor: "", meses: false };
    const pinta = (aberto) => { cal.hidden = !aberto; cal.innerHTML = aberto ? calHtml(st.mes, st.valor, ate, st.meses) : ""; if (aberto) cal.scrollIntoView({ block: "nearest" }); };
    cal.addEventListener("click", (e) => {
      const nav = e.target.closest("[data-cal]"), troca = e.target.closest("[data-cal-meses]"), mes = e.target.closest("[data-mes]"), dia = e.target.closest("[data-day]");
      if (nav) { st.mes = mesMais(st.mes, +nav.dataset.cal); pinta(true); }
      else if (troca) { st.meses = !st.meses; pinta(true); }
      else if (mes && !mes.disabled) { st.mes = mes.dataset.mes; st.meses = false; pinta(true); }
      else if (dia && !dia.disabled) { st.valor = dia.dataset.day; st.mes = st.valor.slice(0, 7); st.meses = false; pinta(false); aoEscolher(st.valor); }
    });
    return {
      abrir() { st.meses = false; pinta(true); },
      fechar() { pinta(false); },
      get aberto() { return !cal.hidden; },
      get valor() { return st.valor; },
      set valor(v) { st.valor = v || ""; if (v) st.mes = v.slice(0, 7); },
    };
  }
  // daqui a N meses, AAAA-MM-DD (num mês mais curto, o último dia dele: 31/01 + 1 mês = 28/02)
  const emMeses = (n) => {
    const h = new Date(), fim = new Date(h.getFullYear(), h.getMonth() + n + 1, 0).getDate();
    const d = new Date(h.getFullYear(), h.getMonth() + n, Math.min(h.getDate(), fim));
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  };
  /* 1.152.0 (o dono: "No inventaria o adicionar do Resolvia deve abrir o próprio novo item do resolvia"): a Nova tarefa é a
     janela Novo item do próprio ResolvIA, num quadro (iframe) da mesma origem: <tela>/?novo=item&janela=1&equipamento=<id>
     (o contrato do Adicionar pelo CorrerIA, ResolvIA 2.139.0, que já abre com este item escolhido). Ela avisa pronto, salvo
     e fechou; o X dela, o Voltar, o Esc e o toque fora daqui mandam o fechar (com uma mudança, ela pergunta se salva). Sem
     a tela, ou sem o pronto em 10 s, a janela daqui (openTarefaNova). */
  /* 1.156.0: com a tarefa (t), a janela dela no ResolvIA 2.140.0: <tela>/?novo=item&janela=1&editar=<uid ou nome>&lista=<todo.x>;
     o salvo vem depois de mudar, resolver ou apagar, e a lista daqui vem de novo. */
  function openNovoResolvia(it, t = null) {
    const url = t ? `${S.resolviaTela}/?novo=item&janela=1&editar=${encodeURIComponent(t.uid || t.tarefa)}&lista=${encodeURIComponent(t.lista)}`
      : `${S.resolviaTela}/?novo=item&janela=1&equipamento=${encodeURIComponent(it.id)}`;
    janelaDoApp({
      url, app: "ResolvIA", rotulo: t ? "Tarefa no ResolvIA" : "Nova tarefa no ResolvIA",
      fim: (salvo, nome) => {
        if (!salvo) return;
        toast(t ? `Tarefa salva no ResolvIA: ${nome || t.tarefa}` : nome ? `Tarefa criada no ResolvIA: ${nome}` : "Tarefa criada no ResolvIA");
        loadTarefas(it, true);
      },
      semResposta: () => { if (t) toast("O ResolvIA não abriu. Tente de novo."); else openTarefaNova(it); },
    });
  }
  /* 1.174.0 (o dono, com a janela de uma tarefa do CronologIA: "ele poderia abrir o editar lá do cronologia quando é isso
     aqui, tanto no resolvia quanto no inventaria"): a manutenção ou a rotina que o CronologIA leva ao ResolvIA abre o Editar
     dela, num quadro da mesma origem: <tela>/?editar=<cal>|<ev>&janela=1 (CronologIA 1.183.0). O evento que ela não acha
     (fechou com o erro) ou sem o pronto em 10 s: a janela da tarefa no ResolvIA, ou o aviso. */
  function abrirTarefa(it, t) {
    if (!daCronologia(t)) { openNovoResolvia(it, t); return; }
    const noResolvia = () => { if (S.resolviaTela) openNovoResolvia(it, t); else toast("O CronologIA não abriu. Tente de novo."); };
    janelaDoApp({
      url: `${S.cronologiaTela}/?editar=${encodeURIComponent(`${t.cal}|${t.ev}`)}&janela=1`,
      app: "CronologIA", rotulo: "Tarefa no CronologIA",
      fim: (salvo, nome, erro) => {
        if (erro) { noResolvia(); return; }
        if (!salvo) return;
        toast(`Salvo no CronologIA: ${nome || t.tarefa}`);
        loadTarefas(it, true);
      },
      semResposta: noResolvia,
    });
  }
  /* 1.169.0 (o dono, nas Anotações no MemorIA da ficha: "opção de nova folha aqui"): a janela Nova folha do próprio MemorIA,
     num quadro da mesma origem: <tela>/?novo=folha&janela=1&equipamento=<id>&nome=<nome> (MemorIA 1.98.0: a folha vai para o
     bloco ligado ao item; sem nenhum, ele cria antes o bloco com o nome do item, ligado a ele). Salva ou fechada, a lista
     daqui vem de novo (um bloco novo pode ter ficado mesmo sem a folha). */
  function openNovaFolha(it) {
    janelaDoApp({
      url: `${S.memoriaTela}/?novo=folha&janela=1&equipamento=${encodeURIComponent(it.id)}&nome=${encodeURIComponent(it.name)}`,
      app: "MemorIA", rotulo: "Nova folha no MemorIA",
      fim: (salvo, nome) => { if (salvo) toast(nome ? `Folha criada no MemorIA: ${nome}` : "Folha criada no MemorIA"); loadAnotacoes(it); },
      semResposta: () => toast("O MemorIA não abriu. Tente de novo."),
    });
  }
  /* a janela de cadastro de outro app da família num quadro (o contrato do Adicionar pelo CorrerIA): ela avisa pronto, salvo
     e fechou; o X dela, o Voltar, o Esc e o toque fora daqui mandam o fechar (com uma mudança, ela pergunta se salva). Sem
     o pronto em 10 s, o semResposta. */
  // 1.173.0 (o dono, com a janela de uma tarefa do ResolvIA: "pq esse espaço gigante aqui?"): a altura do que a janela do
  // outro app tem dentro (a .sheet dos apps em Lit, que ocupa a página toda): rolando, a altura toda; senão, até o fim do
  // último filho. 0 quando não dá para medir (outra origem, outra tela): a janela fica como o CSS diz
  function alturaDentro(quadro) {
    let doc = null;
    try { doc = quadro.contentDocument; } catch { /* outra origem */ }
    if (!doc || !doc.body) return 0;
    const host = [...doc.body.children].find((e) => e.shadowRoot);
    const folhas = [...(host ? host.shadowRoot : doc).querySelectorAll(".sheet, .janela-vazia")].filter((e) => e.getClientRects().length);
    const s = folhas[folhas.length - 1];
    if (!s) return 0;
    if (s.scrollHeight > s.clientHeight + 1) return s.scrollHeight;
    const r = s.getBoundingClientRect(), cs = getComputedStyle(s);
    let fundo = r.top;
    for (const k of s.children) { const b = k.getBoundingClientRect(); if (b.height) fundo = Math.max(fundo, b.bottom); }
    return Math.ceil(fundo - r.top + (parseFloat(cs.paddingBottom) || 0) + (parseFloat(cs.borderBottomWidth) || 0));
  }
  function janelaDoApp({ url, app, rotulo, fim: aoFim, semResposta }) {
    const est = { pronto: false, fim: false };
    let entry = null, mede = null;
    const fim = (salvo, nome, erro = "") => {
      if (est.fim) return;
      est.fim = true;
      // 1.174.0: o que vem depois (a janela do ResolvIA quando o CronologIA não acha o evento) só depois de esta sair do
      // histórico: aberta antes, o Voltar desta fechava a nova
      finalizeThen(entry, () => aoFim(salvo, nome, erro));
    };
    entry = openDialog({
      cls: "modal rv-quadro", label: rotulo,
      html: `<div class="rv-espera" aria-hidden="true">${ic("hourglass")}<span>Abrindo o ${app}…</span></div><iframe title="${rotulo}" src="${esc(url)}"></iframe>`,
      // fechar por aqui é pedir à janela do outro app (ela fecha e avisa); antes do pronto, fecha direto
      guard: () => { if (!est.pronto || est.fim) return true; quadro.contentWindow.postMessage({ novo: "fechar" }, location.origin); return false; },
      onClose: () => { est.fim = true; window.removeEventListener("message", ouvir); clearTimeout(tempo); clearInterval(mede); },
    });
    const quadro = $("iframe", entry.dlg);
    const medir = () => { const h = alturaDentro(quadro); if (h > 0) entry.dlg.style.height = `${h}px`; };
    const ouvir = (e) => {
      if (e.source !== quadro.contentWindow || e.origin !== location.origin || !e.data || typeof e.data.novo !== "string") return;
      if (e.data.novo === "pronto") {
        est.pronto = true;
        entry.dlg.classList.add("pronto");
        try { quadro.focus(); } catch { /* ok */ }
        medir();
        clearInterval(mede);
        mede = setInterval(medir, 250); // o que muda lá dentro (um campo que abre) muda a altura daqui
      }
      else if (e.data.novo === "salvo") fim(true, typeof e.data.nome === "string" ? e.data.nome.slice(0, 120) : "");
      // 1.174.0: o fechou com o erro (o CronologIA não achou o evento) vai junto
      else if (e.data.novo === "fechou") fim(false, "", typeof e.data.erro === "string" ? e.data.erro.slice(0, 40) : "");
    };
    window.addEventListener("message", ouvir);
    const tempo = setTimeout(() => {
      if (est.pronto || est.fim) return;
      fim(false);
      semResposta();
    }, 10000);
  }
  function openTarefaNova(it) {
    const entry = openDialog({
      cls: "modal narrow", label: "Nova tarefa no ResolvIA",
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("checks", `Nova tarefa`)}</h2><button class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <form class="dlg-b" data-tn><div class="form">
          <p class="muted" style="margin:0">${esc(it.name)}</p>
          <div class="field"><label for="tn-nome">${oti("edit")}Tarefa</label><textarea id="tn-nome" class="input grow" rows="1" name="tarefa" aria-required="true" maxlength="255" placeholder="Ex.: Trocar o filtro" autocomplete="off"></textarea></div>
          <div class="field dobravel"><span class="lbl" id="tn-l-lista">${oti("checks")}Lista</span>
            <div class="chips grid" role="radiogroup" aria-labelledby="tn-l-lista" data-slot="tn-listas"><p class="muted">Carregando…</p></div></div>
          <div class="field dobravel" data-tn-prazo hidden><span class="lbl" id="tn-l-prazo">${oti("calendar")}Prazo</span>
            <div class="chips grid" role="radiogroup" aria-labelledby="tn-l-prazo">${PRAZOS.map(([v, t], k) => `<label class="chip"${v === "outra" ? " data-outra" : ""}><input type="radio" name="prazo" value="${v}"${k === 0 ? " checked" : ""}>${v === "outra" ? `${ic("calendar", "sm")}<span data-outra-l>${t}</span>` : `${ic(PRAZO_IC[v] || "calendar", "sm")}<span>${t}</span>`}</label>`).join("")}</div>
            <div data-tn-cal hidden></div>
</div>
          <div class="formerr" data-err hidden></div>
        </div></form>
        <div class="dlg-f"><button type="button" class="btn outro" data-outro disabled>${ic("plus")}Adicionar e abrir outro</button><button class="btn primary" data-ok disabled>${ic("plus")}Adicionar</button></div></div>`,
    });
    // 1.179.1 (o dono: "Já falei 200x que vale pra tudo"): o Adicionar e abrir outro também aqui
    const form = $("[data-tn]", entry.dlg), err = $("[data-err]", entry.dlg), ok = $("[data-ok]", entry.dlg), outroBt = $("[data-outro]", entry.dlg);
    // as listas como no Nova tarefa do ResolvIA: todas à vista, cada uma com a cor de lá; o prazo só numa lista que aceita
    // prazo, com Controlar prazos ligado lá (o servidor já diz isso em "prazo")
    let listas = [];
    const slot = $('[data-slot="tn-listas"]', entry.dlg);
    const escolhida = () => (form.querySelector('input[name="lista"]:checked') || {}).value || "";
    const prazoOk = () => { const l = listas.find((x) => x.id === escolhida()); $("[data-tn-prazo]", entry.dlg).hidden = !(l && l.prazo); };  // 1.186.0 (T12): sem o «Guardado no ResolvIA»
    API.get("api/resolvia/listas").then((r) => {
      listas = r.listas || [];
      if (!listas.length) { err.hidden = false; err.textContent = "Nenhuma lista do ResolvIA aceita tarefa nova."; slot.replaceChildren(); return; }
      const last = listas.some((l) => l.id === LS.get("resolviaLista", "")) ? LS.get("resolviaLista", "") : listas[0].id;
      slot.innerHTML = listas.map((l) => `<label class="chip lchip"${l.cor ? ` style="--c:${esc(l.cor)}"` : ""}><input type="radio" name="lista" value="${esc(l.id)}"${l.id === last ? " checked" : ""}><span class="dot"></span><span>${esc(l.nome)}</span></label>`).join("");
      ok.disabled = false; outroBt.disabled = false; prazoOk();
    }).catch((e) => { err.hidden = false; err.textContent = e.message; slot.replaceChildren(); });
    slot.addEventListener("change", prazoOk);
    // Outra data: o mês abre embaixo; escolhido o dia, ele fica no botão e o mês fecha (tocar de novo reabre)
    const cal = calendario($("[data-tn-cal]", entry.dlg), { aoEscolher: (d) => { $("[data-outra-l]", entry.dlg).textContent = dataCurta(d); err.hidden = true; } });
    $("[data-tn-prazo] .chips", entry.dlg).addEventListener("change", (e) => { if (e.target.name === "prazo") { if (e.target.value === "outra") cal.abrir(); else cal.fechar(); } err.hidden = true; });
    $("[data-outra]", entry.dlg).addEventListener("click", (e) => { if (e.target.matches("input") && e.target.checked && !cal.aberto && cal.valor) cal.abrir(); });
    form.tarefa.addEventListener("input", () => { err.hidden = true; });
    cursorNo(form.tarefa);
    // o outro adiciona e deixa a janela aberta, limpa, com a mesma lista e o mesmo prazo
    const go = async (outro = false) => {
      const tarefa = form.tarefa.value.trim();
      if (!tarefa) { err.hidden = false; err.textContent = "Dê um nome à tarefa."; recusar(form.tarefa); return; }
      if (ok.disabled) return;
      const pv = (form.querySelector('input[name="prazo"]:checked') || {}).value || "";
      const lista = escolhida(), l = listas.find((x) => x.id === lista);
      const comPrazo = pv !== "" && l && l.prazo;
      if (comPrazo && pv === "outra" && !cal.valor) { err.hidden = false; err.textContent = "Escolha a data."; cal.abrir(); return; }
      ok.disabled = true; outroBt.disabled = true;
      try {
        const r = await API.post("api/resolvia/tarefa", { item: it.id, lista, tarefa, prazo: comPrazo ? (pv === "outra" ? cal.valor : diaMais(+pv)) : "" });
        LS.set("resolviaLista", lista);
        // 1.226.1: com o ResolvIA fechado, o item (e o prazo que ele guarda) vai quando ele voltar
        const depois = r.ligada === false ? `. O ResolvIA não respondeu: a ligação com o item ${r.prazo_depois ? "e o prazo vão" : "vai"} depois.` : "";
        const msg = (r.ja_existia ? `${r.tarefa} já estava em ${r.nome_lista}${depois ? "" : ": agora ligada a este item também"}` : `Tarefa criada em ${r.nome_lista}`) + depois;
        if (outro) {
          form.tarefa.value = ""; err.hidden = true; ok.disabled = false; outroBt.disabled = false;
          loadTarefas(it, true);
          toast(r.ja_existia || depois ? msg : "Adicionado. Pode adicionar o próximo.");
          return;
        }
        finalizeThen(entry, () => { toast(msg); loadTarefas(it, true); });
      } catch (e) { err.hidden = false; err.textContent = e.message; ok.disabled = false; outroBt.disabled = false; }
    };
    form.addEventListener("submit", (e) => { e.preventDefault(); go(); });
    form.addEventListener("keydown", (e) => { if (e.key === "Enter" && e.target.matches("input[type=text], input:not([type])") && !e.isComposing) { e.preventDefault(); go(); } });
    entry.dlg.addEventListener("click", (e) => { if (e.target.closest("[data-x]")) requestClose(entry, { force: true }); if (e.target.closest("[data-ok]")) go(); if (e.target.closest("[data-outro]")) go(true); });
  }
  function leaveItem() {
    if (inAppNavs > 0) history.back();
    else location.replace(hashOf(base));
  }
  function galleryHtml(it, i = 0) {
    const ph = it.photos || [];
    const web = (it.photoSrc || {})[ph[i]];
    return `<div class="gal"><button type="button" class="gal-main" data-act="viewer-item" data-id="${esc(it.id)}" data-i="${i}" aria-label="Ampliar foto">
        <img src="${esc(src(ph[i], "photos"))}" alt="Foto de ${esc(it.name)}" decoding="async" fetchpriority="high"></button></div>
      ${web ? `<p class="gal-src">${ic("info", "sm")}<span>Foto ilustrativa de <a href="${esc(web)}" target="_blank" rel="noopener noreferrer">${esc(siteOf(web))}</a></span></p>` : ""}
      ${ph.length > 1 ? `<div class="gal-thumbs">${ph.map((p, k) => `<button type="button" data-act="gal" data-id="${esc(it.id)}" data-i="${k}" aria-current="${k === i}" aria-label="Foto ${k + 1}"><img src="${esc(src(p))}" alt="" width="64" height="64" loading="lazy" decoding="async"></button>`).join("")}</div>` : ""}`;
  }
  function itemSheetHtml(it) {
    const room = D.roomById.get(it.room) || { id: it.room, code: "?", name: it.room };
    const n = qtyNum(it.qty);
      return `<div class="dlg">
      <div class="dlg-h"><span class="mt">${esc(tagOf(it))}</span><h2 class="sr">${esc(it.name)}</h2><span style="flex:1"></span>
        ${/* 1.138.0 (o dono: "tirar a opção de conversa lá de cima"): sem o Conversar no alto da janela do item */ ""}
        <button type="button" class="btn ghost icon" data-act="sheet-close" tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
      <div class="dlg-b">
        <div data-slot="gallery">${(it.photos || []).length ? galleryHtml(it, 0)
          : `<div class="gal"><div class="gal-none">${ic("image", "lg")}<span>Sem foto</span><div class="gal-acts">
              <button type="button" class="btn sm" data-act="item-edit" data-id="${esc(it.id)}">${ic("plus", "sm")}Adicionar foto</button>
              ${aiOn() || serpFotosOn() ? `<button type="button" class="btn sm" data-act="web-photo" data-id="${esc(it.id)}">${ic("search", "sm")}Buscar na internet</button>` : ""}</div></div></div>`}</div>
        ${(it.photos || []).length && (aiOn() || visionOn()) ? `<div class="gal-id"><button type="button" class="btn" data-act="item-identificar" data-id="${esc(it.id)}">${ic("scan")}${aiOn() ? "Identificar com IA" : "Identificar pela foto"}</button></div>` : ""}
        <div class="ihead"><h1>${esc(it.name)}</h1>
          <div class="ival">${room.kind === "consumiveis" // 1.82.0: um consumível: quanto dura (estimado); sem quantidade e sem valor
            ? (durNum(it.dur) ? `<span class="big">${esc(durText(it.dur))}</span><span class="unit">duração estimada</span>` : "")
            : `<span class="big">${money(vl(it))}</span>${n && n > 1 ? `<span class="unit">${int(n)} unidades, ${money(vl(it) / n)} cada</span>` : qtyClean(it.qty) !== "1" ? `<span class="unit">${esc(qtyLabel(it.qty))}</span>` : ""}`}
            ${deprecOn() && room.kind !== "consumiveis" && +it.value && Math.abs(vl(it) - it.value) >= 0.005 ? `<span class="unit" data-slot="valor-gravado">${esc(`${money(+it.value)} em ${dataCurta(it.valueAt || it.createdAt)}, ${taxaTxt(taxaDe(it))} ao ano`)}</span>` : ""}</div></div>
        ${it.details ? `<p class="idet">${esc(it.details)}</p>` : ""}
        ${it.flag ? `<p class="inote">${ic("info")}<span>${esc(it.flag)}</span></p>` : ""}
        <dl class="props">
          <dt>${room.kind ? "Onde" : "Cômodo"}</dt><dd><a tabindex="-1" href="${room.kind === "bens" ? "#/bens" : room.kind === "consumiveis" ? "#/consumiveis" : `#/c/${encodeURIComponent(room.id)}`}"><span class="mt soft">${esc(room.code)}</span><span class="rnm">${esc(room.name)}</span></a></dd>
          ${zonesOn() && it.zone && room.kind !== "consumiveis" ? `<dt>Zona</dt><dd>${esc(it.zone)}</dd>` : ""}
          ${room.kind === "consumiveis"
            ? `<dt>Categoria</dt><dd><a tabindex="-1" href="#/buscar?tipo=consumiveis&amp;cat=${esc(CCAT[it.cat] ? it.cat : "c-outros")}"><span class="rnm">${esc(CCAT[it.cat] || "Outros")}</span></a></dd>
          ${consComodoOn() ? `<dt>Usado em</dt><dd data-slot="usado-em">${usadoEm(it).length ? usadoEm(it).map((r) => `<a tabindex="-1" href="#/c/${encodeURIComponent(r.id)}"><span class="rnm">${esc(r.name)}</span></a>`).join(", ") : "Nenhum cômodo"}</dd>` : ""}
          ${durAte(it) ? `<dt>Dura até</dt><dd data-slot="dura-ate"${durTom(it) ? ` class="${durTom(it)}"` : ""}>${esc(durAte(it))}${durFim(it) ? " · acabou" : ""}</dd>` : `<dt>Duração estimada</dt><dd>Sem duração</dd>`}
          ${valData(it) ? `<dt>Validade</dt><dd data-slot="validade"${tomDaData(valData(it)) ? ` class="${tomDaData(valData(it))}"` : ""}>${esc([garBr(it.validade), faltam(valData(it)) < 0 ? "venceu" : valFalta(it)].filter(Boolean).join(" · "))}</dd>` : ""}
          ${it.lote ? `<dt>Lote</dt><dd data-slot="lote">${esc(it.lote)}</dd>` : ""}`
            : room.kind === "bens" // 1.105.3: um bem não tem categoria, tem o tipo (como no editor)
              ? `<dt>Tipo</dt><dd><a tabindex="-1" href="#/buscar?tipo=${bensGroup(it) || "outros"}&amp;ord=val"><span class="rnm">${{ imoveis: "Imóvel", veiculos: "Veículo" }[bensGroup(it)] || "Outro bem"}</span></a></dd>
          <dt>Quantidade</dt><dd>${esc(qtyLabel(it.qty))}</dd>`
              : `<dt>Categoria</dt><dd><a tabindex="-1" href="#/buscar?cat=${esc(CAT[it.cat] ? it.cat : "outros")}&amp;ord=val"><span class="rnm">${esc(CAT[it.cat] || "Outros")}</span></a></dd>
          <dt>Quantidade</dt><dd>${esc(qtyLabel(it.qty))}</dd>`}
          ${room.kind !== "consumiveis" && garTxt(it) ? `<dt>Garantia até</dt><dd data-slot="garantia"${garDias(it) < 0 ? ' class="fim"' : ""}>${esc(garTxt(it))}</dd>` : ""}
${manualOn(it) && (it.brand || it.model) ? `<dt>Marca e modelo</dt><dd data-slot="marca-modelo">${esc([it.brand, it.model].filter(Boolean).join(" · "))}</dd>` : ""}
${manualOn(it) && it.manual ? `<dt>Manual</dt><dd data-slot="manual">${linkFora(it.manual.url, it.manual.titulo, "file")}</dd>` : ""}
${room.kind === "bens" && it.fipe ? `<dt>Tabela FIPE</dt><dd data-slot="fipe">${esc(it.fipe)} · ${esc(String(it.fipeYear || ""))}</dd>` : ""}
          ${nomesDeAntes(it).length ? `<dt>Juntado com</dt><dd data-slot="juntado">${esc(nomesDeAntes(it).join(" · "))}</dd>` : ""}
          <dt>Origem</dt><dd>${esc(SOURCES[it.source] || "Cadastro manual")}</dd>
        </dl>
        ${it.lentTo && room.kind !== "consumiveis" ? `<div class="inews iemp" data-slot="item-emp">${emprestadoHtml(it)}</div>` : ""}
        ${anxOn() && room.kind !== "consumiveis" ? `<div class="inews ianx" data-slot="item-anexos">${anexosHtml(it)}</div>` : ""}
        ${room.kind === "consumiveis" ? `<div class="inews igosto" data-slot="item-gosto">${gostoHtml(it)}</div>` : ""}
        ${room.kind === "consumiveis" ? `<div class="inews iarq" data-slot="item-arq">${arqHtml(it)}</div>` : ""}
        ${room.kind !== "consumiveis" ? `<div class="inews ivenda" data-slot="item-venda">${vendaHtml(it)}</div>` : ""}
        ${S.resolvia && room.kind !== "consumiveis" ? `<div class="inews itasks" data-slot="item-tarefas">
          <h3 class="inews-h">${ic("checks")}Tarefas no ResolvIA</h3>
          <div data-slot="tarefas-lista" aria-live="polite">${tarefasHtml(it)}</div>
          <button type="button" class="btn" data-act="tarefa-nova" data-id="${esc(it.id)}">${ic("plus")}Nova tarefa</button></div>` : ""}
        ${memoriaOn() && room.kind !== "consumiveis" ? `<div class="inews itasks imemo" data-slot="item-anotacoes">
          <h3 class="inews-h">${ic("book")}Anotações no MemorIA</h3>
          <div data-slot="anotacoes-lista" aria-live="polite">${anotacoesHtml(it)}</div>
          ${S.memoriaTela ? `<button type="button" class="btn" data-act="folha-nova" data-id="${esc(it.id)}">${ic("plus")}Nova folha</button>` : ""}</div>` : ""}
        ${S.economia && room.kind === "consumiveis" ? `<div class="inews itasks icompras" data-slot="item-compras">
          <h3 class="inews-h">${ic("receipt")}Compras no EconomIA</h3>
          <div data-slot="compras-lista" aria-live="polite">${comprasHtml(it)}</div></div>`
          : room.kind === "consumiveis" && (S.motivos || {}).compras ? `<div class="inews itasks icompras" data-slot="item-compras">
          <h3 class="inews-h">${ic("receipt")}Compras no EconomIA</h3><p class="help motivo">${esc(S.motivos.compras)}</p></div>` : ""}
        ${parOn(it) ? `<div class="inews ipar" data-slot="item-par" aria-live="polite">${itemParHtml(it)}</div>` : ""}
        ${mercOn(it) ? `<div class="inews imerc" data-slot="item-merc" aria-live="polite">${itemMercHtml(it)}</div>` : ""}
        ${manualOn(it) ? `<div class="inews iman" data-slot="item-manual" aria-live="polite">${itemManualHtml(it)}</div>` : ""}
        ${recOn(it) ? `<div class="inews irec" data-slot="item-rec" aria-live="polite">${itemRecHtml(it)}</div>` : ""}
        ${newsOn() && it.cat === "eletronicos" ? `<div class="inews" data-slot="item-news" aria-live="polite">${itemNewsHtml(it)}</div>` : ""}
      </div>
      <div class="dlg-f">
        <button type="button" class="btn" data-act="item-move" data-id="${esc(it.id)}">${ic("move")}Mover</button>
        <button type="button" class="btn" data-act="item-dup" data-id="${esc(it.id)}">${ic("copy")}Duplicar</button>
        <button type="button" class="btn primary" data-act="item-edit" data-id="${esc(it.id)}">${ic("edit")}Editar</button>
      </div></div>`;
  }

  // 1.166.0 (o dono: "dentro do item ter a opção Identificar com IA para através da imagem ele identificar o que se refere e
  // preencher daí atualizado"): analisa a(s) foto(s) do item com a IA, mostra a explicação completa e os campos atualizados
  // para conferir/editar antes de salvar (com Desfazer)
  function openIdentificar(it0) {
    if (!(aiOn() || visionOn()) || !(it0.photos || []).length) return;
    const room = D.roomById.get(it0.room) || { id: it0.room, kind: "" };
    const cons = room.kind === "consumiveis", bem = room.kind === "bens";
    let gen = 0, busy = false, last = null;
    const entry = openDialog({
      cls: "modal", label: "Identificar com IA",
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("scan", "Identificar com IA")}</h2><button type="button" class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <div class="dlg-b">
          <div class="field"><label for="id-dica">${oti("spark")}Dica para a IA</label><div class="id-refino">
            <input type="text" id="id-dica" class="input" data-id-hint maxlength="400" autocomplete="off" placeholder="Ex.: qual modelo é esse?">
            <button type="button" class="btn" data-id-again>${ic("refresh")}Identificar</button>
          </div></div>
          <div data-slot="id-body" aria-live="polite"></div>
          <div class="formerr" data-id-err hidden></div>
        </div>
        <div class="dlg-f"><button type="button" class="btn primary" data-id-save disabled>${ic("check")}Salvar</button></div></div>`,
      onClose: () => { gen++; },
    });
    const dlg = entry.dlg, slot = $('[data-slot="id-body"]', dlg), err = $("[data-id-err]", dlg);
    ligarEscolhas(slot);
    const hintIn = $("[data-id-hint]", dlg), againBtn = $("[data-id-again]", dlg), saveBtn = $("[data-id-save]", dlg);
    const catOpts = (sel) => {
      const list = cons ? CCATS : bem ? [["imoveis", "Imóvel"], ["veiculos", "Veículo"], ["outros", "Outro"]] : catsCasa(sel);
      return list.map(([k, v]) => `<option value="${esc(k)}"${k === sel ? " selected" : ""}>${esc(v)}</option>`).join("");
    };
    const renderRes = (r, example) => {
      const it = D.itemById.get(it0.id) || it0;
      const showVal = !cons && +r.value > 0;
      const useValDefault = showVal && !(+it.value > 0);
      const showDur = cons && durNum(r.dur) > 0;
      const useDurDefault = showDur && !durNum(it.dur);
      const paras = String(r.resumo || "").split(/\n{2,}/).filter(Boolean).map((p) => `<p>${esc(p).replace(/\n/g, "<br>")}</p>`).join("");
      slot.innerHTML = `
        ${example ? `<p class="help">Exemplo simulado da prévia: no Home Assistant, a IA analisa as fotos reais do item.</p>` : ""}
        ${paras ? `<div class="id-resumo">${paras}</div>` : ""}
        <form class="form id-form" data-id-form novalidate>
          <div class="field"><label for="id-name">${oti("edit")}Nome atualizado</label><textarea id="id-name" class="input grow" rows="1" name="name" maxlength="200">${esc(r.name || it.name)}</textarea></div>
          ${cons ? "" : `<div class="row2">
            <div class="field"><label for="id-brand">${oti("tag")}Marca</label><input id="id-brand" class="input" name="brand" maxlength="60" autocomplete="off" value="${esc(r.brand || it.brand || "")}" placeholder="Ex.: WAP"></div>
            <div class="field"><label for="id-model">${oti("tag")}Modelo</label><input id="id-model" class="input" name="model" maxlength="60" autocomplete="off" value="${esc(r.model || it.model || "")}" placeholder="Ex.: SF100"></div>
          </div>`}
          <div class="field"><label for="id-details">${oti("report")}${cons ? "O que é e para que serve" : "Detalhes atualizados"}</label><textarea id="id-details" class="textarea" rows="5" name="details" maxlength="4000">${esc(r.details || it.details || "")}</textarea></div>
          ${bem ? campoEscolha("id-cat", "cat", `${oti("grid")}Tipo`, catOpts(r.cat || it.cat), "seg tipo") : campoEscolha("id-cat", "cat", `${oti("grid")}Categoria`, catOpts(r.cat || it.cat))}
          ${campoOpcoes(showVal ? `<label class="id-opt"><span><b>Atualizar valor estimado</b><small>Sugerido: ${money(r.value)}${+it.value > 0 ? ` · atual: ${money(it.value)}` : ""}</small></span><span class="switch"><input type="checkbox" role="switch" switch name="useVal"${useValDefault ? " checked" : ""}><span class="track"></span></span></label>` : "",
          showDur ? `<label class="id-opt"><span><b>Atualizar duração estimada</b><small>Sugerida: ${esc(durText(r.dur))}${durNum(it.dur) ? ` · atual: ${esc(durText(it.dur))}` : ""}</small></span><span class="switch"><input type="checkbox" role="switch" switch name="useDur"${useDurDefault ? " checked" : ""}><span class="track"></span></span></label>` : "")}
        </form>`;
      pintaEscolhas($("[data-id-form]", slot));
      iconesCampos(slot); dobrarCampos(dlg); // 1.215.0: os campos chegam depois de a janela abrir: fecham pelo título, menos o nome
      saveBtn.disabled = false;
    };
    async function run() {
      if (busy) return;
      const my = ++gen;
      busy = true; err.hidden = true; saveBtn.disabled = true; againBtn.disabled = true;
      slot.innerHTML = `<div class="wbusy"><span class="spin lg"></span><p><b>Identificando pela foto…</b><span>Analisando a foto para identificar o item…</span></p></div>`;
      try {
        const res = await API.post("api/ai/item", { item: it0.id, hint: hintIn.value.trim() });
        if (my !== gen || !document.contains(dlg)) return;
        last = res.item;
        renderRes(res.item, !!res.example);
      } catch (e) {
        if (my !== gen || !document.contains(dlg)) return;
        slot.replaceChildren();
        err.hidden = false; err.textContent = e.message;
      } finally {
        if (my === gen && document.contains(dlg)) { busy = false; againBtn.disabled = false; againBtn.innerHTML = `${ic("refresh")}Identificar de novo`; }
      }
    }
    async function aplicar() {
      const form = $("[data-id-form]", dlg), it = D.itemById.get(it0.id);
      if (!form || !it || !last || busy) return;
      const name = form.name.value.trim();
      if (!name) { err.hidden = false; err.textContent = "Dê um nome ao item."; recusar(form.name); return; }
      const prev = { ...it };
      const body = {
        name,
        details: form.details.value.trim(),
        room: it.room,
        zone: it.zone || "",
        cat: form.cat ? form.cat.value : it.cat,
        photos: it.photos || [],
        photoSrc: it.photoSrc || {},
        flag: it.flag || "",
        source: it.source || "manual",
        _base: it.updatedAt,
      };
      if (cons) {
        body.dur = form.useDur && form.useDur.checked ? durNum(last.dur) : durNum(it.dur);
        if (consComodoOn()) body.usedIn = it.usedIn || [];
      } else {
        body.qty = it.qty || "1";
        body.value = form.useVal && form.useVal.checked ? +last.value : (+it.value || 0);
        body.brand = form.brand ? form.brand.value.trim() : (it.brand || "");
        body.model = form.model ? form.model.value.trim() : (it.model || "");
        if (garOn()) body.warranty = it.warranty || "";
        if (bem && it.fipe) body.fipe = it.fipe;
      }
      saveBtn.disabled = true; err.hidden = true;
      try {
        const res = await API.put(`api/items/${encodeURIComponent(it.id)}`, body);
        setRev(res.rev); upsertItem(res.item); derive();
        finalizeThen(entry, () => {
          if (sheet && sheet.itemId === it.id) showItemSheet(res.item);
          refreshAll();
          toast("Item atualizado pela IA", {
            action: "Desfazer",
            onAction: async () => {
              try {
                const back = await API.put(`api/items/${encodeURIComponent(it.id)}`, {
                  name: prev.name, details: prev.details || "", room: prev.room, zone: prev.zone || "", cat: prev.cat,
                  photos: prev.photos || [], photoSrc: prev.photoSrc || {}, flag: prev.flag || "", source: prev.source || "manual",
                  ...(cons ? { dur: durNum(prev.dur), ...(consComodoOn() ? { usedIn: prev.usedIn || [] } : {}) }
                    : { qty: prev.qty || "1", value: +prev.value || 0, brand: prev.brand || "", model: prev.model || "", ...(garOn() ? { warranty: prev.warranty || "" } : {}), ...(bem && prev.fipe ? { fipe: prev.fipe } : {}) }),
                });
                setRev(back.rev); upsertItem(back.item); derive();
                if (sheet && sheet.itemId === it.id) showItemSheet(back.item);
                refreshAll();
              } catch (er) { fail(er); }
            },
          });
        });
      } catch (e) { err.hidden = false; err.textContent = e.message; saveBtn.disabled = false; }
    }
    hintIn.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.isComposing) { e.preventDefault(); run(); } });
    dlg.addEventListener("click", (e) => {
      if (e.target.closest("[data-x]")) { requestClose(entry, { force: true }); return; }
      if (e.target.closest("[data-id-again]")) { run(); return; }
      if (e.target.closest("[data-id-save]")) { aplicar(); return; }
    });
    run();
  }

  async function deleteItem(it) {
    const ok = await confirmBox({ title: "Apagar este item?", body: `<b>${esc(it.name)}</b> sai do inventário. Dá para trazer de volta por 30 dias, em Configurações › Dados.`, ok: "Apagar", danger: true });
    if (!ok) return;
    try {
      const res = await API.del(`api/items/${encodeURIComponent(it.id)}`);
      setRev(res.rev);
      removeItem(it.id);
      derive();
      if (sheet && sheet.itemId === it.id) requestClose(sheet, { force: true });
      refreshAll();
      toast("Item apagado", {
        action: "Desfazer",
        onAction: async () => {
          try {
            const r = await API.post("api/items", { ...res.item, _restore: true });
            setRev(r.rev); upsertItem(r.item); derive(); refreshAll();
            toast("Item restaurado");
          } catch (e) { fail(e); }
        },
      });
    } catch (e) { fail(e); }
  }

  // 1.97.0 (o dono: "faz as opções de cômodo e categoria igual os outros apps, direto na tela"): o Cômodo e a Categoria de uma
  // janela são um botão por opção, em duas colunas. A caixa de seleção continua no formulário (quem guarda o valor é ela), fora
  // da vista. 1.216.0: também no Mover e no Identificar com IA.
  const campoEscolha = (id, name, rot, ops, grade = "pick-grid") => `<div class="field"><span class="lbl" id="${id}-l">${rot}</span><select id="${id}" class="select fora" name="${name}" tabindex="-1" aria-hidden="true" aria-labelledby="${id}-l">${ops}</select><div class="${grade}" id="${id}-g" role="group" aria-labelledby="${id}-l"></div></div>`;
  const escolhas = (sel, qual) => [...sel.options].filter((o) => o.value).map((o) => {
    const area = o.value === BENS_NEW || (D.bens && o.value === D.bens.id) ? "home" : o.value === CONS_NEW || (D.cons && o.value === D.cons.id) ? "drop" : "";
    // 1.209.0: o cômodo também, com a cor dele (corRoom); a área Bens e a Consumíveis, com o ícone
    const cor = qual === "cat" ? corCat(o.value) : area ? "" : corRoom(o.value), icone = cor ? "" : area || "rooms";
    const on = o.value === sel.value;
    // 1.206.0 (o dono: "em alguns apps mesmo com cores, o botão fica sempre na cor do tema"): a categoria marcada no fundo da
    // cor dela (data-accent no botão dá o --a da categoria), como as listas do ResolvIA; o resto da tela, na cor do app
    const acc = icone ? "" : ` data-accent="${esc(cor)}"`;
    return `<button type="button" class="pk${on ? " on" : ""}${icone ? "" : " pk-acc"}" data-escolha="${qual}" data-v="${esc(o.value)}" aria-pressed="${on}"${acc}>${icone ? ic(icone, "sm") : qual === "cat" ? pontoCat(o.value) : pontoRoom(o.value)}<span>${esc(o.textContent)}</span></button>`;
  }).join("");
  // o Tipo de um bem: três botões numa fileira, com o ícone de cada um
  const botaoTipo = (k, on, attr) => `<button type="button" ${attr} data-v="${k}" aria-pressed="${on}">${ic({ imoveis: "home", veiculos: "car" }[k] || "gem", "sm")}${{ imoveis: "Imóvel", veiculos: "Veículo" }[k] || "Outro"}</button>`;
  const pintaEscolhas = (form) => {
    for (const q of ["room", "cat"]) {
      const sel = form[q], g = sel && $(`#${sel.id}-g`, form);
      if (g) g.innerHTML = g.matches(".tipo") ? [...sel.options].map((o) => botaoTipo(o.value, o.value === sel.value, `data-escolha="${q}"`)).join("") : escolhas(sel, q);
    }
  };
  // o toque num botão muda a caixa de seleção (e avisa, como se ela tivesse mudado); a caixa que muda pinta os botões
  function ligarEscolhas(raiz) {
    raiz.addEventListener("click", (e) => {
      const p = e.target.closest("[data-escolha]");
      if (!p) return;
      const sel = p.closest("form")[p.dataset.escolha];
      if (sel.value !== p.dataset.v) { sel.value = p.dataset.v; for (const ev of ["input", "change"]) sel.dispatchEvent(new Event(ev, { bubbles: true })); }
    });
    raiz.addEventListener("change", (e) => { if (e.target.matches("select.fora")) pintaEscolhas(e.target.form); });
  }
  function moveItem(it) {
    const zones = zonesOn();
    const zonesFor = (rid) => zonesOf(rid).map((z) => `<option value="${esc(z)}">`).join("");
    const entry = openDialog({
      cls: "modal narrow", label: "Mover item",
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("move", `Mover item`)}</h2><button class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <form class="dlg-b" data-mv><div class="form">
          <p class="muted" style="margin:0">${esc(it.name)}</p>
          ${campoEscolha("mv-room", "room", `${oti("rooms")}Para o cômodo`, roomOptions(it.room))}
          ${zones ? `<div class="field"><label for="mv-zone">Zona</label><input id="mv-zone" class="input" name="zone" data-sug="mv-zones" value="${esc(it.zone || "")}" autocomplete="off"><datalist id="mv-zones">${zonesFor(it.room)}</datalist></div>` : ""}
          <p class="help">Em outro cômodo, o item ganha um código novo.</p>
        </div></form>
        <div class="dlg-f"><button class="btn primary" data-ok>${ic("move")}Mover</button></div></div>`,
    });
    const form = $("[data-mv]", entry.dlg);
    ligarEscolhas(form); pintaEscolhas(form); valoresCampos(entry.dlg);
    if (zones) form.room.addEventListener("change", () => { $("#mv-zones", entry.dlg).innerHTML = zonesFor(form.room.value); if (form.room.value !== it.room) form.zone.value = ""; });
    const go = async () => {
      const moved = form.room.value !== it.room;
      if (!zones && !moved) { requestClose(entry, { force: true }); toast(`O item já está em ${D.roomById.get(it.room)?.name || "este cômodo"}.`); return; }
      // sem zonas, a zona do cômodo antigo não vai junto (ela não faria sentido no cômodo novo)
      const zone = zones ? form.zone.value : "";
      try {
        const res = await API.put(`api/items/${encodeURIComponent(it.id)}`, { room: await realRoom(form.room.value), zone, _base: it.updatedAt });
        setRev(res.rev); upsertItem(res.item); derive(); requestClose(entry, { force: true }); refreshAll();
        const before = { room: it.room, zone: it.zone || "", seq: it.seq };
        toast(res.item.room !== it.room ? `Movido para ${D.roomById.get(res.item.room)?.name}` : "Zona atualizada", { action: "Desfazer", onAction: async () => {
          try {
            const back = await API.put(`api/items/${encodeURIComponent(it.id)}`, { ...before, _base: res.item.updatedAt });
            setRev(back.rev); upsertItem(back.item); derive(); refreshAll();
          } catch (er) { fail(er); }
        } });
      } catch (e) { fail(e); }
    };
    form.addEventListener("submit", (e) => { e.preventDefault(); go(); });
    entry.dlg.addEventListener("click", (e) => { if (e.target.closest("[data-x]")) requestClose(entry, { force: true }); if (e.target.closest("[data-ok]")) go(); });
  }

  // ------------------------------------------------------------------ editor de item
  // lido (1.226.0, IN-R46): o código de barras já lido, {ean, validade, lote}; foco "validade": abre com o campo à vista
  function openEditor({ item = null, dup = null, room = null, zone = null, photos = null, cat = "", lido = null, foco = "" } = {}) {
    const from = item || dup || {};
    // sem os itens da casa, o que se adiciona é um bem (ou um consumível)
    const rid = from.room || (room && (D.roomById.has(room) || room === BENS_NEW || room === CONS_NEW) ? room : itensOn() ? lastRoom() : bensOn() ? bensId() : consId());
    if (!rid) { toast("Crie um cômodo antes de adicionar itens."); openRoomNew(); return; }
    const usadoBotoes = () => {
      const bt = (v, icone, nome, on) => { const p = icone === "rooms" ? roomPk(v) : { cls: "", attr: "", ico: ic(icone, "sm") }; return `<button type="button" class="pk${on ? " on" : ""}${p.cls}" data-usado="${esc(v)}" aria-pressed="${on}"${p.attr}>${p.ico}<span>${esc(nome)}</span></button>`; };
      return bt("", "close", "Nenhum", !F.usedIn.length) + (D.rooms.length > 1 ? bt("*", "home", "Todos", D.rooms.every((r) => F.usedIn.includes(r.id))) : "")
        + D.rooms.map((r) => bt(r.id, "rooms", r.name, F.usedIn.includes(r.id))).join("");
    };
    const F = {
      id: item ? item.id : null, base: item ? item.updatedAt : null,
      name: from.name || "", details: from.details || "", room: rid,
      // sem zonas, item novo nasce sem zona; um item existente guarda a dele, escondida
      zone: item ? item.zone || "" : !zonesOn() ? "" : from.zone != null ? from.zone : zone != null ? zone : LS.get("lastZone:" + rid, "") || "",
      cat: from.cat || cat || "", qty: from.qty ? qtyClean(from.qty) : "1", value: from.value ? moneyInput(from.value) : "", // 1.132.0: `cat`, a do filtro da tela
      dur: durNum(from.dur) ? String(durNum(from.dur)) : "", // 1.82.0: só num consumível
      usedIn: usadoIds(from), // 1.88.0: onde se usa (Consumíveis por cômodo); 1.91.0: um ou vários
      flag: from.flag || "", photos: [...(from.photos || photos || [])], photoSrc: { ...(from.photoSrc || {}) },
      warranty: garBr(from.warranty), // 1.113.0: a Garantia até, DD/MM/AAAA
      validade: item ? garBr(item.validade) : "", lote: (item && item.lote) || "", // 1.226.0: os da embalagem (o Duplicar não leva)
      brand: from.brand || "", model: from.model || "", // 1.183.0: a marca e o modelo (o Manual e recall)
      lentTo: (item && item.lentTo) || "", lentAt: (item && item.lentAt) || "", // 1.224.0: Emprestado (a cópia nasce em casa)
      fipe: from.fipe ? `${from.fipe} ${from.fipeYear || ""}`.trim() : "", // 1.114.0: o código da Tabela FIPE e o ano (um veículo)
      source: item ? item.source || "manual" : dup ? dup.source || "manual" : "manual",
      dirty: !!(dup || (photos && photos.length)), busy: false, uploading: 0, aiBusy: false, hint: "",
      anxNovos: [], // 1.180.0: os anexos de um item novo, que vão depois de ele ser salvo
    };
    // um bem (casa, terreno, carro) não tem cômodo, zona nem a lista de categorias da casa: só o tipo (Imóvel, Veículo
    // ou Outro, os grupos de Mais > Bens). Para levar um bem a um cômodo, Mover.
    // 1.78.0: um consumível (pasta térmica, creme de massagem) também não tem cômodo nem zona: tem a categoria, a
    // quantidade e, no lugar dos detalhes, o que é e para que serve (é por aí que se acha depois)
    const bem = isBens(rid), cons = isCons(rid), what = bem ? "bem" : cons ? "consumível" : "item";
    const anxNovosHtml = () => `${F.anxNovos.length ? `<ul class="anx-l">${F.anxNovos.map((f, i) => `<li class="anx"><div class="anx-t">${ic(f.type === "application/pdf" ? "file" : "image")}<span class="anx-n"><b>${esc(f.name || "arquivo")}</b>
        <span>${anxTam(f.size)} · vai junto ao salvar</span></span></div><div class="anx-b" data-sc-grade><button type="button" class="btn sm" data-ed="anx-tirar" data-i="${i}">${ic("close", "sm")}Tirar</button></div></li>`).join("")}</ul>`
        : `<p class="muted anx-vazio">${bem ? "A escritura, o IPVA, o seguro, o CRLV: em PDF ou foto." : "A nota fiscal, a garantia, o manual: em PDF ou foto."}</p>`}
      ${F.anxNovos.length < ANX_MAX ? `<div class="anx-add"><button type="button" class="btn" data-ed="anx-add">${ic("plus")}Adicionar arquivo</button>
        ${CAMERA ? `<button type="button" class="btn" data-ed="anx-cam">${ic("camera")}Tirar foto</button>` : ""}</div>` : ""}`;
    const title = item ? `Editar ${what}` : dup ? `Duplicar ${what}` : `Novo ${what}`;
    // 1.157.1 (o dono: "os botões verdes de gravar, devem mostrar Adicionar, se de fato estou adicionando, se não deve mostrar
    // SALVAR"): o novo e o duplicado com o Adicionar; o que já existe, com o Salvar (o ícone volta junto depois do Salvando)
    const saveLbl = F.id ? `${ic("check")}Salvar` : `${ic("plus")}Adicionar`;
    // 1.177.0 (o dono, com o Adicionar e abrir outro do GerencIA: "Esse adicionar e abrir outro é muito legal, faz para todos os
    // apps"; o «Salvar e adicionar outro» da 1.129.0 tinha saído): no item novo (não no Duplicar nem na janela de outro app, que
    // fecha ao salvar), o botão com contorno ao lado do Adicionar; o save(true) adiciona e deixa a janela limpa, no mesmo cômodo,
    // na mesma zona e na mesma categoria
    // 1.179.0 (o dono: "Cadê os adicionar e abrir outra? Tem um monte de lugar faltando"): também na janela do CorrerIA, que
    // fica aberta e recebe o adicionado (o janelaAdicionou)
    const outro = !item && !dup;
    // 1.226.0, IN-R46: no novo, embaixo do nome (o código preenche o produto); nos outros, na Validade
    const lerBt = `<button type="button" class="btn f-man-btn" data-ed="codigo">${ic("scan")}Ler código de barras</button>`;
    const otherCat = BENS_GROUPS.some(([k]) => k && k === F.cat) ? "outros" : F.cat || "outros"; // Outro guarda a categoria de um item que veio de um cômodo
    const tipoBtns = () => BENS_GROUPS.map(([k]) => botaoTipo(k, (k || "") === bensGroup(F), `data-ed="tipo"`)).join("");
    // 1.82.0: a duração estimada de um consumível: os atalhos (e a de agora, se for outra, como a que veio do CorrerIA)
    // 1.83.0: e a Outra, com o número e a unidade num quadro logo abaixo (a duração que não é um atalho abre nela)
    if (F.durOutra === undefined) F.durOutra = !!durNum(F.dur) && !DURS.some(([k]) => k === durNum(F.dur));
    const durChips = () => [["", "Sem duração"], ...DURS, ["outra", "Outra"]]
      .map(([k, t]) => `<label class="chip"><input type="radio" name="dur" value="${k}"${(F.durOutra ? k === "outra" : String(k) === String(F.dur || "")) ? " checked" : ""}>${icTxt(k === "" ? "close" : k === "outra" ? "edit" : "calendar", esc(t))}</label>`).join("");
    const durOutra = () => {
      if (!F.durOutra) return "";
      const [n, un] = durPartes(F.dur);
      return `<div class="sub-box dur-outra"><div class="row2">
        <div class="field"><label for="f-dur-n">Quanto</label><input id="f-dur-n" class="input" name="durN" inputmode="numeric" maxlength="4" value="${esc(F.durN ?? n)}" placeholder="Ex.: 2"></div>
        <div class="field"><label for="f-dur-u">Unidade</label><select id="f-dur-u" class="select" name="durU">${[[1, "dias"], [7, "semanas"], [30, "meses"], [365, "anos"]]
          .map(([k, t]) => `<option value="${k}"${k === +(F.durU ?? un) ? " selected" : ""}>${t}</option>`).join("")}</select></div></div>
        <p class="err" data-err="dur" hidden></p></div>`;
    };
    const durConta = () => { const n = Math.trunc(+String(F.durN ?? "").replace(",", ".")), un = +(F.durU ?? 30); F.dur = n > 0 ? String(n * un) : ""; };
    const roomField = campoEscolha("f-room", "room", "Cômodo", roomOptions(F.room));
    const zoneField = `<div class="field"><label for="f-zone">Zona</label><input id="f-zone" class="input" name="zone" data-sug="f-zones" maxlength="120" autocomplete="off" value="${esc(F.zone)}" placeholder="Ex.: Estante, Bancada"><datalist id="f-zones"></datalist></div>`;
    const entry = openDialog({
      cls: "modal", label: title,
      html: `<div class="dlg">
        <div class="dlg-h"><h2>${dlgT(bem ? "home" : cons ? "drop" : "package", `${title}`)}</h2><button type="button" class="btn ghost icon" data-ed="cancel" tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <form class="dlg-b drop" data-ed-form novalidate autocomplete="off">
          <div class="form">
            ${/* 1.215.0 (o dono: "deixar o nome por primeiro"): o Nome e, logo depois, as Fotos e IA */ ""}
            <div class="field"><label for="f-name">Nome</label><textarea id="f-name" class="input grow" rows="1" name="name" aria-required="true" maxlength="200" placeholder="${bem ? "Ex.: Apartamento na praia" : cons ? "Ex.: Pasta térmica" : "Ex.: Cafeteira Nespresso Inissia"}" enterkeyhint="next">${esc(F.name)}</textarea>
              <p id="err-f-name" class="err" data-err="name" hidden></p>${cons && outro ? lerBt : ""}</div>
            <div class="field"><span class="lbl">${aiOn() ? "Fotos e IA" : "Fotos"}</span><div class="phs" data-slot="photos"></div>
              ${aiOn() && !F.id ? `<div class="aibox" data-slot="ai"></div>` : ""}</div>
            <div class="field"><label for="f-details">${cons ? "O que é e para que serve" : "Detalhes"}</label><textarea id="f-details" class="textarea" name="details" rows="3" maxlength="4000" placeholder="${bem ? "Endereço, modelo, ano e estado" : cons ? "Ex.: Pasta para o processador, ao trocar o cooler" : "Marca, modelo, cor, tamanho e estado"}">${esc(F.details)}</textarea></div>
            ${bem ? `<div class="field"><span class="lbl" id="f-tipo-l">Tipo</span><div class="seg tipo" role="group" aria-labelledby="f-tipo-l" data-slot="tipo">${tipoBtns()}</div></div>`
              : `${cons ? "" : zonesOn() ? `${roomField}${zoneField}` : roomField}
            ${campoEscolha("f-cat", "cat", "Categoria", `<option value="">Escolha a categoria</option>${(cons ? CCATS : catsCasa(F.cat)).map(([k, v]) => `<option value="${k}"${k === F.cat ? " selected" : ""}>${esc(v)}</option>`).join("")}`)}`}
            ${cons && consComodoOn() ? `<div class="field"><span class="lbl" id="f-usado-l">Cômodos onde é usado</span><div class="pick-grid" id="f-usado" role="group" aria-labelledby="f-usado-l">${usadoBotoes()}</div></div>` : ""}
            ${cons ? `<div class="field" id="f-dur"><span class="lbl" id="f-dur-l">Duração estimada</span>
              <div class="chips grid durs" role="radiogroup" aria-labelledby="f-dur-l" data-slot="durs">${durChips()}</div>
              <div data-slot="dur-outra">${durOutra()}</div></div>
            <div class="field dobravel${F.validade || foco === "validade" ? "" : " shut"}" data-lembra="nao" data-f="validade" id="f-val-f"><span class="lbl" id="f-val-l">Validade</span>
              <div class="chips grid durs" role="radiogroup" aria-labelledby="f-val-l">${VALIDADES.map(([v, t, i]) => `<label class="chip"${v === "outra" ? " data-val-outra" : ""}><input type="radio" name="valEsc" value="${v}">${ic(i, "sm")}<span${v === "outra" ? " data-val-l" : ""}>${t}</span></label>`).join("")}</div>
              <div data-val-cal hidden></div><input type="hidden" id="f-val" name="validade" value="">${outro ? "" : lerBt}</div>
            <div class="field dobravel" data-lembra="nao" data-f="lote" id="f-lote-f" hidden><label class="lbl" for="f-lote">${oti("tag")}Lote</label><input id="f-lote" class="input" name="lote" maxlength="40" autocomplete="off" value=""></div>` : ""}
            <div class="field" id="f-qv"${cons ? " hidden" : ""}><span class="lbl" id="f-qv-l">Valores</span>
              <div class="row3">
                <div class="field"><label for="f-qty">Quantidade</label><input id="f-qty" class="input" name="qty" maxlength="30" value="${esc(F.qty)}" inputmode="text"></div>
                <div class="field"><label for="f-value">Valor total</label><div class="money"><input id="f-value" class="input" name="value" inputmode="decimal" value="${esc(F.value)}" placeholder="0"></div>
                  <p class="unit-hint" data-slot="unit"></p><p class="err" data-err="value" hidden></p></div>
              </div>
            </div>
            ${bem ? `<div class="field dobravel${F.fipe ? "" : " shut"}" data-lembra="nao" data-f="fipe" id="f-fipe-f"${F.cat === "veiculos" ? "" : " hidden"}><span class="lbl" id="f-fipe-l">Tabela FIPE</span><input id="f-fipe" class="input" name="fipe" inputmode="text" maxlength="20" autocomplete="off" aria-labelledby="f-fipe-l" placeholder="Código e ano: 005340-6 2014" value="${esc(F.fipe)}"><p class="err" data-err="fipe" hidden></p></div>` : ""}
            ${cons || !garOn() ? "" : `<div class="field dobravel${F.warranty ? "" : " shut"}" data-lembra="nao" data-f="warranty" id="f-gar-f"><span class="lbl" id="f-gar-l">Garantia até</span>
              <div class="chips grid" role="radiogroup" aria-labelledby="f-gar-l">${GARANTIAS.map(([v, t, i]) => `<label class="chip"${v === "outra" ? " data-gar-outra" : ""}><input type="radio" name="garEsc" value="${v}">${ic(i, "sm")}<span${v === "outra" ? " data-gar-l" : ""}>${t}</span></label>`).join("")}</div>
              <div data-gar-cal hidden></div><input type="hidden" id="f-gar" name="warranty" value="${esc(F.warranty)}"><p class="err" data-err="warranty" hidden></p></div>`}
            ${cons || !buscaOn() ? "" : `<div class="field dobravel${F.brand || F.model ? "" : " shut"}" data-lembra="nao" data-f="marca" id="f-marca-f"><span class="lbl" id="f-marca-l">Marca e modelo</span>
              <div class="row2"><div class="field"><label for="f-brand">Marca</label><input id="f-brand" class="input" name="brand" maxlength="60" autocomplete="off" value="${esc(F.brand)}" placeholder="Ex.: Marca X"></div>
                <div class="field"><label for="f-model">Modelo</label><input id="f-model" class="input" name="model" maxlength="60" autocomplete="off" value="${esc(F.model)}" placeholder="Ex.: AB123"></div></div>
              <p class="help">Para o Manual e recall. Nunca o número de série ou o IMEI.</p><p class="err" data-err="brand" hidden></p>
              ${F.id ? `<button type="button" class="btn f-man-btn" data-ed="manual">${ic("search")}Buscar manual e recall</button>` : ""}</div>`}
            ${cons || !anxOn() ? "" : `<div class="field dobravel anx-form${(item && (item.anexos || []).length) ? "" : " shut"}" data-lembra="nao" data-f="anexos"><span class="lbl" id="f-anx-l">${oti("clip")}Anexos</span>
              ${F.id ? `<div data-anexos="${esc(F.id)}">${anexosMiolo(D.itemById.get(F.id) || item)}</div>` : `<div data-slot="anx-novos">${anxNovosHtml()}</div>`}</div>`}
            ${cons || !F.id ? "" : `<div class="field dobravel${F.lentTo ? "" : " shut"}" data-lembra="nao" data-f="lent" data-vazio="Ninguém" id="f-emp-f"><span class="lbl" id="f-emp-l">Emprestado para</span>
              <input id="f-emp" class="input" name="lentTo" data-sug="f-emp-nomes" maxlength="60" autocomplete="off" aria-labelledby="f-emp-l" value="${esc(F.lentTo)}" placeholder="Ex.: Beto"><datalist id="f-emp-nomes">${(S.lentNames || []).map((n) => `<option value="${esc(n)}">`).join("")}</datalist>
              <div class="field emp-dia" data-emp-dia hidden><span class="lbl" id="f-emp-d">Desde</span>
                <div><div class="chips grid" role="radiogroup" aria-labelledby="f-emp-d">${[["hoje", "Hoje", "sun"], ["ontem", "Ontem", "history"], ["outra", "Outro", "calendar"]].map(([v, t, i]) => `<label class="chip"${v === "outra" ? " data-emp-outra" : ""}><input type="radio" name="empDia" value="${v}">${ic(i, "sm")}<span${v === "outra" ? " data-emp-l" : ""}>${t}</span></label>`).join("")}</div></div>
                <div data-emp-cal hidden></div></div></div>`}
            <div class="field dobravel${F.flag ? "" : " shut"}" data-lembra="nao" data-f="flag"><span class="lbl" id="f-flag-l">Observação</span><textarea id="f-flag" class="input grow" rows="1" name="flag" maxlength="200" aria-labelledby="f-flag-l" placeholder="Algo para lembrar sobre este item">${esc(F.flag)}</textarea></div>
            <div class="formerr" data-slot="formerr" hidden></div>
          </div>
        </form>
        <div class="dlg-f">
          ${F.id ? `<button type="button" class="btn danger so-ic" data-ed="delete" aria-label="Apagar" title="Apagar">${ic("trash")}</button>`
            : ""}${outro ? `<button type="button" class="btn outro" data-ed="again">${ic("plus")}Adicionar e abrir outro</button>` : ""}
          <button type="button" class="btn primary" data-ed="save">${saveLbl}</button>
        </div></div>`,
      guard: guardaPor(() => F.dirty, () => save(false)),
    });
    const dlg = entry.dlg;
    const form = $("[data-ed-form]", dlg);
    const slot = (n) => $(`[data-slot="${n}"]`, dlg);
    entry.onSubmit = () => save(false);

    const renderZones = () => { const dl = $("#f-zones", dlg); if (dl) dl.innerHTML = zonesOf(F.room).map((z) => `<option value="${esc(z)}">`).join(""); };
    const renderUnit = () => {
      const n = qtyNum(F.qty), v = parseMoney(F.value);
      slot("unit").textContent = n && n > 1 && v > 0 ? `${money(v / n)} cada` : "";
    };
    const renderPhotos = () => {
      const hasRoomPhotos = (D.roomById.get(F.room)?.photos || []).some((p) => !F.photos.includes(p.file));
      slot("photos").innerHTML = F.photos.map((f, i) => `<div class="ph"><img src="${esc(src(f))}" alt="Foto ${i + 1}" width="96" height="96" loading="lazy" decoding="async">
          ${F.photoSrc[f] ? `<span class="web" title="Foto ilustrativa de ${esc(siteOf(F.photoSrc[f]))}">Internet</span>` : ""}
          ${i === 0 ? `<span class="cover">Capa</span>` : `<button type="button" class="mkcover" data-ed="cover" data-i="${i}">${ic("image", "sm")}Usar como capa</button>`}
          <button type="button" class="x" data-ed="rmphoto" data-i="${i}" aria-label="Remover foto ${i + 1}">${ic("close")}</button></div>`).join("")
        + Array.from({ length: F.uploading }, () => `<div class="ph loading"><span class="spin lg"></span></div>`).join("")
        + (CAMERA ? `<button type="button" class="add" data-ed="camera">${ic("camera")}Tirar foto</button>` : "")
        + `<button type="button" class="add" data-ed="upload">${ic(COARSE ? "image" : "upload")}Escolher fotos</button>`
        + (hasRoomPhotos ? `<button type="button" class="add" data-ed="roomphotos">${ic("images")}Fotos do cômodo</button>` : "")
        + (F.photos.length < 12 && (aiOn() || serpFotosOn()) ? `<button type="button" class="add" data-ed="web">${ic("search")}Buscar na internet</button>` : "");
      renderAi();
    };
    // 1.186.0 (o dono: "essas opções de digitalizar ali só deve aparecer ao adicionar um novo."): o Digitalizar com IA e a Dica
    // para a IA só no item novo (também o Duplicar); editando, a caixa nem existe. O Buscar na internet das fotos fica (usa a IA:
    // o título continua Fotos e IA)
    const renderAi = async () => {
      const box = slot("ai");
      if (!box || F.id) return;
      if (F.aiBusy) {
        box.innerHTML = `<div class="aih"><p><b>Lendo a foto…</b> Pode levar até um minuto.</p><button type="button" class="btn" disabled><span class="spin"></span>Lendo</button></div>`;
        return;
      }
      box.hidden = !F.photos.length;  // sem foto, sem a caixa
      if (!F.photos.length) { box.replaceChildren(); return; }
      box.innerHTML = `<div class="aih"><p>A IA lê a primeira foto e preenche os campos.</p>
          <button type="button" class="btn" data-ed="ai">${ic("scan")}Digitalizar com IA</button></div>
        <textarea class="input grow" rows="1" data-ed-hint placeholder="Dica para a IA, ex.: é uma cafeteira Oster" maxlength="300" aria-label="Dica para a IA">${esc(F.hint)}</textarea>`;
    };
    const showErr = (msg) => { const el = slot("formerr"); el.hidden = !msg; el.innerHTML = msg || ""; if (msg) el.scrollIntoView({ block: "nearest", behavior: "smooth" }); };
    const fieldErr = (name, msg) => {
      const p = $(`[data-err="${name}"]`, dlg), inp = form[name];
      if (!p) return;
      p.hidden = !msg; p.textContent = msg || "";
      // um erro num campo fechado abre o campo, para se ver
      const fechado = msg && p.closest(".field.dobravel.shut");
      if (fechado) alternarCampo(fechado.querySelector(":scope > .lbl"));
      if (inp && inp.setAttribute) {
        inp.setAttribute("aria-invalid", msg ? "true" : "false");
        // o leitor de tela lê a mensagem junto com o campo
        if (p.id) { if (msg) inp.setAttribute("aria-describedby", p.id); else inp.removeAttribute("aria-describedby"); }
      }
    };
    const setBusy = (on) => {
      F.busy = on;
      $$('[data-ed="save"], [data-ed="again"]', dlg).forEach((b) => { b.disabled = on; });
      const b = $('[data-ed="save"]', dlg);
      b.innerHTML = on ? `<span class="spin"></span>Salvando` : saveLbl;
    };

    renderZones(); renderPhotos(); renderUnit(); pintaEscolhas(form);
    // 1.135.0 (o dono: "campos de data deve ser no padrão"): a Garantia até em botões e, na Outra data, o mês no visual do app;
    // a data fica no campo escondido, DD/MM/AAAA, como quando era escrita (o salvar e o fill seguem iguais)
    const garF = $("#f-gar-f", dlg);
    const garCal = garF ? calendario($("[data-gar-cal]", garF), { aoEscolher: (d) => { F.warranty = garBr(d); F.dirty = true; pintaGar("outra"); fieldErr("warranty", ""); } }) : null;
    function pintaGar(marcar) {
      if (!garF) return;
      const atual = (garF.querySelector('input[name="garEsc"]:checked') || {}).value;
      const rapido = (n) => atual === n && F.warranty === garBr(emMeses(+n));
      const v = marcar != null ? marcar : !F.warranty ? "" : rapido("12") ? "12" : rapido("24") ? "24" : "outra";
      garF.querySelector(`input[name="garEsc"][value="${v}"]`).checked = true;
      $("[data-gar-l]", garF).textContent = v === "outra" && F.warranty ? F.warranty : "Outra data";
      form.warranty.value = F.warranty;
      garCal.valor = garIso(F.warranty) || "";
      valoresCampos(dlg);
    }
    pintaGar();
    if (garF) $("[data-gar-outra]", garF).addEventListener("click", (e) => { if (e.target.matches("input") && e.target.checked && !garCal.aberto) garCal.abrir(); });
    // 1.224.0, IN-R04: Emprestado para: com um nome, o Desde embaixo (Hoje, Ontem ou, no Outro, o mês até hoje)
    const empF = $("#f-emp-f", dlg);
    const empCal = empF ? calendario($("[data-emp-cal]", empF), { ate: diaMais(0), aoEscolher: (d) => { F.lentAt = d; F.dirty = true; pintaEmp("outra"); } }) : null;
    function pintaEmp(marcar) {
      if (!empF) return;
      const quem = F.lentTo.trim(), at = F.lentAt || diaMais(0), v = marcar || (at === diaMais(0) ? "hoje" : at === diaMais(-1) ? "ontem" : "outra");
      $("[data-emp-dia]", empF).hidden = !quem;
      empF.querySelector(`input[name="empDia"][value="${v}"]`).checked = true;
      $("[data-emp-l]", empF).textContent = v === "outra" ? garBr(at) : "Outro";
      empCal.valor = at;
      empF.dataset.valFixo = quem ? `${quem} desde ${semAno(garBr(at))}` : "";
      valoresCampos(dlg);
    }
    pintaEmp();
    if (empF) $("[data-emp-outra]", empF).addEventListener("click", (e) => { if (e.target.matches("input") && !empCal.aberto) empCal.abrir(); });
    // 1.226.0, IN-R46: a Validade, do mesmo jeito; o Lote só aparece quando há um (o que o código de barras trouxe)
    const valF = $("#f-val-f", dlg);
    const valCal = valF ? calendario($("[data-val-cal]", valF), { aoEscolher: (d) => { F.validade = garBr(d); F.dirty = true; pintaVal("outra"); } }) : null;
    function pintaVal(marcar) {
      if (!valF) return;
      const atual = (valF.querySelector('input[name="valEsc"]:checked') || {}).value;
      const v = marcar != null ? marcar : !F.validade ? "" : atual && atual !== "outra" && F.validade === garBr(emMeses(+atual)) ? atual : "outra";
      valF.querySelector(`input[name="valEsc"][value="${v}"]`).checked = true;
      $("[data-val-l]", valF).textContent = v === "outra" && F.validade ? F.validade : "Outra data";
      form.validade.value = F.validade; form.lote.value = F.lote;
      valCal.valor = garIso(F.validade) || "";
      $("#f-lote-f", dlg).hidden = !F.lote;
      valoresCampos(dlg);
    }
    pintaVal();
    if (valF) $("[data-val-outra]", valF).addEventListener("click", (e) => { if (e.target.matches("input") && e.target.checked && !valCal.aberto) valCal.abrir(); });
    const verValidade = () => { if (valF.classList.contains("shut")) alternarCampo($(".lbl", valF)); valF.scrollIntoView({ block: "center" }); };
    if (!COARSE && !foco && !lido) cursorNo(form.name);

    form.addEventListener("input", (e) => {
      const t = e.target;
      if (t.matches("[data-ed-hint]")) { F.hint = t.value; return; }
      if (!t.name) return;
      if (t.name === "dur") { // 1.83.0: um atalho, ou a Outra (o número e a unidade logo abaixo)
        F.durOutra = t.value === "outra";
        if (F.durOutra) { [F.durN, F.durU] = durPartes(F.dur); durConta(); } else { F.dur = t.value; F.durN = F.durU = undefined; }
        F.dirty = true;
        slot("dur-outra").innerHTML = durOutra();
        iconesCampos(dlg);
        if (F.durOutra) form.durN.focus();
        return;
      }
      if (t.name === "garEsc") { // 1.135.0: Sem garantia, Em 1 ano, Em 2 anos (a partir de hoje) ou a Outra data (o mês abre)
        if (t.value === "outra") { garCal.abrir(); return; }
        F.warranty = t.value ? garBr(emMeses(+t.value)) : "";
        F.dirty = true; garCal.fechar(); pintaGar(t.value); fieldErr("warranty", "");
        return;
      }
      if (t.name === "empDia") { // 1.224.0: o Outro só abre o mês; o dia marcado nele é o que fica
        if (t.value === "outra") return;
        F.lentAt = diaMais(t.value === "hoje" ? 0 : -1); F.dirty = true; empCal.fechar(); pintaEmp(t.value);
        return;
      }
      if (t.name === "valEsc") { // 1.226.0: Sem validade, um atalho ou a Outra data (o mês abre)
        if (t.value === "outra") { valCal.abrir(); return; }
        F.validade = t.value ? garBr(emMeses(+t.value)) : "";
        F.dirty = true; valCal.fechar(); pintaVal(t.value);
        return;
      }
      if (t.name === "fipe") fieldErr("fipe", "");
      F[t.name] = t.value;
      F.dirty = true;
      if (t.name === "lentTo") pintaEmp();
      if (t.name === "durN" || t.name === "durU") { durConta(); fieldErr("dur", ""); }
      if (t.name === "qty" || t.name === "value") renderUnit();
      if (t.name === "name" && t.value.trim()) fieldErr("name", "");
      if (t.name === "value") fieldErr("value", "");
    });
    // 1.91.1 (o dono: "no mesmo padrão de seleção do resto dos apps"): Nenhum e Todos em cima, depois um botão por cômodo, em duas colunas
    ligarEscolhas(form);
    form.addEventListener("click", (e) => {
      const b = e.target.closest("[data-usado]");
      if (!b) return;
      const v = b.dataset.usado, todos = D.rooms.map((r) => r.id);
      if (v === "") F.usedIn = [];
      else if (v === "*") F.usedIn = todos.every((id) => F.usedIn.includes(id)) ? [] : todos;
      else F.usedIn = todos.filter((id) => (id === v) !== F.usedIn.includes(id));
      F.dirty = true;
      $("#f-usado", form).innerHTML = usadoBotoes();
    });
    form.addEventListener("change", (e) => {
      if (e.target.name === "room") {
        F.room = e.target.value;
        if (form.zone && !item) { F.zone = LS.get("lastZone:" + F.room, "") || ""; form.zone.value = F.zone; } // a zona lembrada é a deste cômodo
        renderZones(); renderPhotos();
      }
      if (e.target.name === "value" && !Number.isNaN(parseMoney(F.value))) { F.value = moneyInput(parseMoney(F.value)); e.target.value = F.value; }
    });
    form.addEventListener("submit", (e) => { e.preventDefault(); save(false); });
    form.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.isComposing && e.keyCode !== 229 && e.target.matches("[data-ed-hint]")) { e.preventDefault(); runAi(); } });

    const addFiles = async (files) => {
      const all = [...(files || [])], imgs = imageFiles(all);
      if (imgs.length < all.length) toast(all.length - imgs.length === 1 && all.length === 1 ? "Escolha uma foto em JPG ou PNG." : `${plural(all.length - imgs.length, "arquivo não é imagem e ficou", "arquivos não são imagens e ficaram")} de fora.`, { error: true });
      const room = 12 - F.photos.length - F.uploading;
      if (imgs.length > room) toast(room > 0 ? `Até 12 fotos por item: ${plural(imgs.length - room, "ficou de fora", "ficaram de fora")}.` : "O item já tem 12 fotos, o máximo.", { error: true });
      files = imgs.slice(0, Math.max(0, room));
      if (!files.length) return;
      F.uploading += files.length; F.dirty = true; renderPhotos();
      for (const file of files) {
        try { const name = await uploadPhoto(file); F.photos.push(name); }
        catch (e) { fail(e); }
        finally { F.uploading -= 1; if (document.contains(dlg)) renderPhotos(); }
      }
    };
    wireDrop(entry, form, addFiles);

    async function runAi() {
      if (!F.photos.length || F.aiBusy || F.id) return;
      if (!(await needAi())) return;
      F.aiBusy = true; renderAi();
      try {
        const res = await API.post("api/ai/identify", { file: F.photos[0], mode: "single", room: F.room, hint: F.hint, ...(cons ? { consumivel: true } : {}) });
        const r = (res.items || [])[0];
        if (!r) throw new Error("A IA não reconheceu um item nesta foto. Tente outra foto ou escreva uma dica.");
        const prev = { name: F.name, details: F.details, cat: F.cat, qty: F.qty, value: F.value, zone: F.zone, source: F.source, dur: F.dur };
        const emptyVal = !String(F.value || "").trim() || parseMoney(F.value) === 0;
        Object.assign(F, { name: r.name || F.name, details: F.details.trim() ? F.details : r.details || "", cat: F.cat && F.cat !== "outros" && F.cat !== "c-outros" ? F.cat : r.cat || F.cat,
          dur: cons ? F.dur || (durNum(r.dur) ? String(durNum(r.dur)) : "") : F.dur,
          qty: qtyClean(F.qty) !== "1" ? F.qty : r.qty || F.qty, value: emptyVal && r.value ? moneyInput(r.value) : F.value, zone: zonesOn() ? F.zone || r.zone || "" : F.zone, source: "ia", dirty: true });
        fill();
        toast(res.example ? "Exemplo simulado da prévia: no Home Assistant, a IA lê a foto de verdade." : "Campos preenchidos pela IA. Confira antes de salvar.", { action: "Desfazer", onAction: () => { Object.assign(F, prev); if (document.contains(dlg)) fill(); } });
      } catch (e) { fail(e); }
      finally { F.aiBusy = false; if (document.contains(dlg)) renderAi(); }
    }
    function fill() {
      form.name.value = F.name; form.details.value = F.details;
      if (form.cat) form.cat.value = (cons ? CCAT : CAT)[F.cat] ? F.cat : "";
      pintaEscolhas(form);
      if (bem) slot("tipo").innerHTML = tipoBtns();
      if (cons) { F.durOutra = undefined; F.durN = F.durU = undefined; slot("durs").innerHTML = durChips(); slot("dur-outra").innerHTML = durOutra(); iconesCampos(dlg); }
      form.qty.value = F.qty; form.value.value = F.value; form.flag.value = F.flag; if (form.warranty) { form.warranty.value = F.warranty; pintaGar(); }
      pintaVal();
      if (form.zone) form.zone.value = F.zone;
      // 1.224.0: e estes, que ficavam com o de antes no Carregar a versão atual e no Adicionar e abrir outro
      for (const k of ["brand", "model", "fipe", "lentTo"]) if (form[k]) form[k].value = F[k];
      const usado = $("#f-usado", form); if (usado) usado.innerHTML = usadoBotoes();
      pintaEmp(); valoresCampos(dlg);
      renderUnit(); fieldErr("name", ""); fieldErr("value", "");
    }
    function procurando(on) {
      const bt = $('[data-ed="codigo"]', dlg);
      if (!bt || bt.disabled === on) return;
      if (on) F.codBt = bt.innerHTML;
      bt.disabled = on; bt.innerHTML = on ? `<span class="spin"></span>Procurando o produto` : F.codBt;
    }
    /* 1.226.0, IN-R46: o código de barras lido: a validade e o lote da embalagem e, no novo, o nome, a categoria e a foto do
       produto. O «EAN …» fica nos detalhes, como na Nota fiscal: é por ele que o app acha o consumível na próxima leitura. O de um
       consumível que a casa já tem abre o Editar dele. */
    async function usarCodigo(c) {
      const dono = !outro && eansDe(F.details).includes(semZeros(c.ean)) ? null : consDoEan(c.ean); // o código é também deste (o duplicado)
      if (dono && dono.id !== F.id) {
        const abrir = !outro ? false : !F.dirty || await confirmBox({ title: `Você já tem ${dono.name}`, body: "O que você preencheu aqui não vai junto.", ok: "Abrir" });
        if (abrir && document.contains(dlg)) finalizeTroca(entry, () => openEditor({ item: dono, lido: c }));
        else if (!outro) toast(`Este código é de ${dono.name}.`);
        return;
      }
      const pelo = (...o) => { const l = [...o, c.validade && "validade", c.lote && "lote"].filter(Boolean), t = l.length > 1 ? `${l.slice(0, -1).join(", ")} e ${l.at(-1)}` : l[0] || "produto"; return `${t[0].toUpperCase()}${t.slice(1)} pelo código. Confira antes de salvar.`; };
      // a validade e o lote são da mesma embalagem: trocou um, o outro da antiga sai
      const val = c.validade ? garBr(c.validade) : "";
      if (val && !c.lote && F.validade !== val) F.lote = "";
      if (c.lote && !val && F.lote && F.lote !== c.lote) F.validade = "";
      if (val) F.validade = val;
      if (c.lote) F.lote = c.lote;
      if (!eansDe(F.details).includes(semZeros(c.ean))) F.details = [F.details.trim(), `EAN ${c.ean}`].filter(Boolean).join(" · ");
      F.dirty = true;
      fill();
      if (!outro) {
        verValidade();
        toast(c.validade ? pelo() : "Este código não traz a validade. Escolha a data.");
        return;
      }
      const vez = F.procura = {}; // a resposta vale só para o consumível em que o código foi lido
      procurando(true);
      const p = await API.get(`api/ean/${encodeURIComponent(c.ean)}`).catch(() => ({}));
      if (!document.contains(dlg) || F.procura !== vez) return;
      if (p.nome && !F.name.trim()) F.name = p.nome;
      if (CCAT[p.categoria] && !CCAT[F.cat]) F.cat = p.categoria;
      if (p.foto && !F.photos.length) {
        F.uploading += 1; renderPhotos(); // o Adicionar espera a foto, como a que a pessoa envia
        try { const r = await fetch(`api/nfce/foto?ean=${encodeURIComponent(c.ean)}`, { credentials: "same-origin" }); if (r.ok) F.photos.push(await uploadPhoto(await r.blob())); } catch { /* sem a foto */ }
        F.uploading -= 1;
        if (!document.contains(dlg)) return;
      }
      procurando(false);
      fill(); renderPhotos();
      toast(F.name.trim() ? pelo(p.nome && "produto") : "Não achei o nome deste produto. Escreva o nome.");
      if (!F.name.trim() && !COARSE) form.name.focus();
    }

    async function save(again) {
      if (F.busy) return;
      if (F.uploading) { toast("Espere as fotos terminarem de enviar."); return; }
      showErr("");
      const name = F.name.trim();
      const value = parseMoney(F.value);
      let bad = false;
      if (!name) { fieldErr("name", "Dê um nome ao item."); bad = true; }
      if (Number.isNaN(value)) { fieldErr("value", "Use só números, como 1200 ou 1.200,50."); bad = true; }
      if (cons && F.durOutra && !durNum(F.dur)) { // 1.83.0: a Outra pede o número (até 10 anos)
        $("#f-dur", dlg).classList.remove("shut");
        fieldErr("dur", "Diga quanto dura, até 10 anos."); bad = true;
      }
      const gar = cons || !garOn() ? "" : garIso(F.warranty);
      if (gar === null) { fieldErr("warranty", "Uma data, como 31/12/2027."); form.warranty.focus(); return; }
      if (bad) { recusar(name ? form.value : form.name); return; }
      // sem zonas, a zona escondida só fica se o item continuar no mesmo cômodo
      const zone = cons ? "" : zonesOn() ? F.zone.trim() : item && F.room === item.room ? item.zone || "" : "";
      const body = { name, details: F.details.trim(), room: F.room, zone, cat: F.cat || "outros", qty: F.qty.trim() || "1", value, photos: F.photos, photoSrc: F.photoSrc, flag: F.flag.trim(), source: F.source };
      if (!cons && garOn()) body.warranty = gar; // 1.124.0: desligada, a data gravada fica como está
      if (!cons && buscaOn()) { body.brand = F.brand.trim(); body.model = F.model.trim(); } // 1.183.0: desligada, as gravadas ficam
      if (!cons && F.id) { body.lentTo = F.lentTo.trim(); body.lentAt = body.lentTo ? F.lentAt || diaMais(0) : ""; } // 1.224.0
      if (bem) {
        const fp = F.cat === "veiculos" ? String(F.fipe || "").trim() : "";
        if (fp && !/\d{6}\s*-?\s*\d(?!\d).*(19[5-9]\d|20\d\d)/.test(fp)) { $("#f-fipe-f", dlg).classList.remove("shut"); fieldErr("fipe", "O código e o ano, como 005340-6 2014."); form.fipe.focus(); return; }
        body.fipe = fp;
      }
      if (cons) { delete body.qty; delete body.value; body.cat = CCAT[F.cat] ? F.cat : "c-outros"; body.dur = durNum(F.dur); if (consComodoOn()) body.usedIn = F.usedIn || []; body.validade = garIso(F.validade) || ""; body.lote = F.lote.trim(); } // 1.82.0: sem quantidade e sem valor
      setBusy(true);
      try {
        body.room = F.room = await realRoom(F.room); // o primeiro bem (ou consumível) cria a área
        const res = F.id
          ? await API.put(`api/items/${encodeURIComponent(F.id)}`, { ...body, _base: F.base })
          : await API.post("api/items", body);
        setRev(res.rev); upsertItem(res.item); derive();
        if (res.item.lentTo) S.lentNames = [res.item.lentTo, ...S.lentNames.filter((n) => norm(n) !== norm(res.item.lentTo))].slice(0, 8);
        LS.set("lastRoom", res.item.room); if (zonesOn()) LS.set("lastZone:" + res.item.room, res.item.zone || "");
        refreshAll();
        if (!F.id && F.anxNovos.length) { // 1.180.0: os anexos do item novo vão depois de ele existir
          anexoEnviar(res.item.id, F.anxNovos.splice(0));
          const s = slot("anx-novos"); if (s) s.innerHTML = anxNovosHtml();
        }
        if (again) {
          Object.assign(F, { name: "", details: "", qty: "1", value: "", flag: "", warranty: "", validade: "", lote: "", fipe: "", brand: "", model: "", photos: [], photoSrc: {}, source: "manual", hint: "", procura: null, dirty: false });
          procurando(false); fill(); renderPhotos();
          const corpo = rolaDaJanela(dlg); if (corpo) corpo.scrollTop = 0;
          form.name.focus();
          janelaAdicionou(res.item.name, res.item.id);
          toast("Adicionado. Pode adicionar o próximo.");
        } else {
          F.dirty = false;
          requestClose(entry, { force: true });
          if (F.id) toast("Alterações salvas");
          else toast(isBens(res.item.room) ? "Bem adicionado" : isCons(res.item.room) ? "Consumível adicionado" : "Item adicionado", { action: "Ver", onAction: () => nav(`#/i/${encodeURIComponent(res.item.id)}`) });
        }
      } catch (e) {
        if (e.status === 409 && e.data && e.data.item) {
          const cur = e.data.item;
          showErr(`${esc(e.message)}<div class="err-acoes">
            <button type="button" class="btn sm" data-ed="theirs">${ic("refresh", "sm")}Carregar a versão atual</button>
            <button type="button" class="btn sm" data-ed="mine">${ic("check", "sm")}Salvar a minha mesmo assim</button></div>`);
          entry.conflict = cur;
        } else showErr(esc(e.message));
      } finally { if (document.contains(dlg)) setBusy(false); }
    }

    dlg.addEventListener("click", async (e) => {
      const b = e.target.closest("[data-ed]");
      if (!b) return;
      const act = b.dataset.ed;
      if (act === "cancel") requestClose(entry);
      else if (act === "delete") { // 1.85.1: Apagar também na janela de editar (antes, só na ficha)
        const it = D.itemById.get(F.id);
        if (!it) return;
        await deleteItem(it);
        if (!D.itemById.get(F.id)) requestClose(entry, { force: true });
      }
      else if (act === "tipo") { F.cat = b.dataset.v || otherCat; F.dirty = true; slot("tipo").innerHTML = tipoBtns(); const ff = $("#f-fipe-f", dlg); if (ff) ff.hidden = F.cat !== "veiculos"; }
      else if (act === "save") save(false);
      else if (act === "again") save(true);
      else if (act === "manual") {
        const br = F.brand.trim(), md = F.model.trim();
        fieldErr("brand", "");
        if (!br || !md) {
          fieldErr("brand", "Escreva a marca e o modelo para buscar o manual e os recalls.");
          recusar(!br ? form.brand : form.model);
          return;
        }
        let cur = D.itemById.get(F.id);
        if (!cur) return;
        if (br !== (cur.brand || "") || md !== (cur.model || "")) {
          b.disabled = true;
          try {
            const res = await API.put(`api/items/${encodeURIComponent(F.id)}`, { brand: br, model: md, _base: F.base });
            setRev(res.rev); upsertItem(res.item); derive(); refreshAll();
            F.base = res.item.updatedAt;
            cur = res.item;
          } catch (err) {
            fieldErr("brand", err.message || "Não consegui salvar a marca e o modelo.");
            return;
          } finally {
            if (document.contains(b)) b.disabled = false;
          }
        }
        openManual(cur);
      }
      else if (act === "codigo") { const c = await lerCodigo(); if (c && document.contains(dlg)) usarCodigo(c); }
      else if (act === "upload") pickFiles(addFiles);
      else if (act === "camera") camera(addFiles, { max: 12 - F.photos.length, title: "Fotos do item" });
      else if (act === "anx-add" || act === "anx-cam") { // 1.180.0: os anexos de um item novo, guardados aqui até salvar
        const pega = (fs) => {
          for (const f of fs) {
            if (F.anxNovos.length >= ANX_MAX) { toast(`Até ${ANX_MAX} anexos por item.`); break; }
            if (f.size > ANX_MB * 1048576) { toast(`${f.name || "O arquivo"} passa de ${ANX_MB} MB.`, { error: true }); continue; }
            F.anxNovos.push(f);
          }
          F.dirty = true; const s = slot("anx-novos"); if (s) s.innerHTML = anxNovosHtml();
        };
        if (act === "anx-cam") camera(pega, { max: 1, title: "Foto do documento" });
        else {
          const inp = document.createElement("input");
          inp.type = "file"; inp.accept = "application/pdf,image/jpeg,image/png,image/webp"; inp.multiple = MULTI_PICK; inp.hidden = true;
          inp.addEventListener("change", () => { const fs = [...(inp.files || [])]; inp.remove(); if (fs.length) pega(fs); });
          inp.addEventListener("cancel", () => inp.remove());
          document.body.appendChild(inp); inp.click();
        }
      }
      else if (act === "anx-tirar") { F.anxNovos.splice(+b.dataset.i, 1); const s = slot("anx-novos"); if (s) s.innerHTML = anxNovosHtml(); }
      else if (act === "roomphotos") { const chosen = await roomPhotoPicker(F.room, F.photos); if (chosen.length) { F.photos.push(...chosen.slice(0, 12 - F.photos.length)); F.dirty = true; renderPhotos(); } }
      else if (act === "web") {
        const q = F.name.trim();
        if (!q) { fieldErr("name", "Escreva o nome do item para buscar a foto."); form.name.focus(); return; }
        // num item novo, o nome também vem da IA (com marca e modelo); o resto, só o que está vazio
        const cur = () => ({ name: F.name, details: F.details, cat: F.cat, value: parseMoney(F.value) || 0 });
        const got = await webPhotoSearch({ name: q, details: F.details.trim(), qty: F.qty.trim() || "1", fills: (p) => webFills(cur(), p, !F.id, cons), cons });
        if (!got || !document.contains(dlg)) return;
        if (got.file && F.photos.length < 12) { F.photos.push(got.file); F.photoSrc = { ...F.photoSrc, [got.file]: got.src }; F.dirty = true; renderPhotos(); }
        const add = webFills(cur(), got.product, !F.id, cons);
        if (Object.keys(add).length) {
          const prev = { name: F.name, details: F.details, cat: F.cat, value: F.value, source: F.source };
          Object.assign(F, add, add.value ? { value: moneyInput(add.value), source: "ia" } : {}, { dirty: true });
          fill();
          toast(got.file ? "Foto e dados do produto preenchidos. Confira antes de salvar." : "Dados do produto preenchidos. Confira antes de salvar.",
            { action: "Desfazer", onAction: () => { Object.assign(F, prev); if (document.contains(dlg)) fill(); } });
        }
      }
      else if (act === "rmphoto") { F.photos.splice(+b.dataset.i, 1); F.dirty = true; renderPhotos(); }
      else if (act === "cover") { const [p] = F.photos.splice(+b.dataset.i, 1); F.photos.unshift(p); F.dirty = true; renderPhotos(); }
      else if (act === "ai") runAi();
      else if (act === "theirs" && entry.conflict) {
        const c = entry.conflict;
        Object.assign(F, { base: c.updatedAt, name: c.name, details: c.details || "", room: c.room, zone: c.zone || "", cat: c.cat, qty: qtyClean(c.qty), value: moneyInput(c.value), flag: c.flag || "", warranty: garBr(c.warranty), photos: [...(c.photos || [])], dirty: false,
          photoSrc: { ...(c.photoSrc || {}) }, dur: durNum(c.dur) ? String(durNum(c.dur)) : "", usedIn: usadoIds(c), brand: c.brand || "", model: c.model || "", lentTo: c.lentTo || "", lentAt: c.lentAt || "", validade: garBr(c.validade), lote: c.lote || "", // 1.224.0: tudo o que o Editar grava
          fipe: c.fipe ? `${c.fipe} ${c.fipeYear || ""}`.trim() : "" });
        if (form.room) form.room.value = F.room;
        fill(); renderPhotos(); renderZones(); showErr("");
      } else if (act === "mine" && entry.conflict) { F.base = entry.conflict.updatedAt; showErr(""); save(false); }
    });
    if (lido) usarCodigo(lido); else if (foco === "validade" && valF) requestAnimationFrame(verValidade);
  }

  // ------------------------------------------------------------------ 1.226.0, IN-R46: ler o código de barras de um produto
  const semZeros = (e) => String(e || "").replace(/^0+/, "");
  const eansDe = (t) => [...String(t || "").matchAll(/\bEAN (\d{8,14})\b/g)].map((m) => semZeros(m[1]));
  // o consumível em uso com este código nos detalhes ou, depois, no de um que o Juntar pôs nele; ou null
  function consDoEan(ean) {
    const e = semZeros(ean), usa = S.items.filter((x) => isCons(x.room) && !x.archived);
    return usa.find((x) => eansDe(x.details).includes(e)) || usa.find((x) => (x.joined || []).some((j) => (j.ean || []).some((y) => semZeros(y) === e))) || null;
  }
  // o código lido fora do Editar (na Nota fiscal): o consumível que a casa tem ou um novo
  function abrirPeloCodigo(c) {
    const dono = consDoEan(c.ean);
    openEditor(dono ? { item: dono, lido: c } : { room: consId(), lido: c });
  }
  const leCodigos = () => typeof window.BarcodeDetector === "function" && !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia);
  // o leitor do navegador com os formatos pedidos que ele tem
  async function leitorDe(formatos) {
    const tem = window.BarcodeDetector.getSupportedFormats ? await window.BarcodeDetector.getSupportedFormats() : formatos;
    return new window.BarcodeDetector({ formats: formatos.filter((f) => tem.includes(f)) });
  }
  const abrirCamera = () => navigator.mediaDevices.getUserMedia({ video: { facingMode: { ideal: "environment" } }, audio: false });
  /* A janela do Ler código de barras: a câmera, onde o navegador lê códigos, e o campo para os números ou o link do QR Code. O
     gs1.js entende o código de sempre e os novos, com a validade e o lote. Devolve {ean, validade, lote, serie} ou null. */
  function lerCodigo() {
    return new Promise((resolve) => {
      let out = null, stream = null, timer = 0, achado = null, vezes = 0;
      const parar = () => { clearTimeout(timer); if (stream) stream.getTracks().forEach((t) => t.stop()); stream = null; };
      const entry = openDialog({
        cls: "modal narrow", label: "Ler código de barras",
        html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("scan", "Ler código de barras")}</h2><button type="button" class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
          <form class="dlg-b nfce-corpo" data-cod novalidate autocomplete="off">
            <div class="cod-alto" data-cod-alto hidden><div class="nfce-qr-box" data-cod-cam hidden><video playsinline muted autoplay></video></div>
              <p class="help" data-cod-msg role="status"></p></div>
            <div class="field"><label for="cod-txt">${oti("scan")}Números do código ou link do QR Code</label><input id="cod-txt" class="input" maxlength="400" spellcheck="false" enterkeyhint="done" aria-describedby="err-cod-txt">
              <p id="err-cod-txt" class="err" hidden></p></div>
          </form>
          <div class="dlg-f"><button type="button" class="btn primary" data-ok>${ic("check")}Usar código</button></div></div>`,
        onClose: () => { parar(); resolve(out); },
      });
      const dlg = entry.dlg, txt = $("#cod-txt", dlg), err = $("#err-cod-txt", dlg), cam = $("[data-cod-cam]", dlg), video = $("video", dlg);
      const diz = (t) => { $("[data-cod-msg]", dlg).textContent = t; $("[data-cod-alto]", dlg).hidden = false; };
      const usar = (c) => { out = c; requestClose(entry, { force: true }); };
      const usarTxt = () => {
        const c = window.gs1.ler(txt.value);
        if (c) { usar(c); return; }
        err.textContent = txt.value.trim() ? "Este código não é de um produto. Confira os números." : "Escreva os números ou cole o link do QR Code.";
        err.hidden = false;
        recusar(txt);
      };
      txt.addEventListener("input", () => { err.hidden = true; });
      $("[data-cod]", dlg).addEventListener("submit", (e) => { e.preventDefault(); usarTxt(); });
      dlg.addEventListener("click", (e) => { if (e.target.closest("[data-x]")) requestClose(entry, { force: true }); else if (e.target.closest("[data-ok]")) usarTxt(); });
      if (!COARSE) cursorNo(txt);
      if (!leCodigos()) { if (COARSE) diz("Este navegador não lê códigos pela câmera."); return; }
      diz("Abrindo a câmera…");
      const olhar = async (leitor) => {
        if (!stream) return;
        if (video.readyState >= 2) {
          try {
            const vi = (await leitor.detect(video)).map((x) => x.rawValue), c = window.gs1.melhor(vi);
            if (!stream) return; // fechou enquanto lia
            if (c && (!achado || (c.validade && !achado.validade))) achado = c;
            if (!achado && vi.length) diz("Este código não é de um produto.");
          } catch { /* um quadro ruim: o próximo lê */ }
          // só com o número do produto, mais três olhadas: a embalagem pode ter também o código com a validade
          if (achado && (achado.validade || ++vezes > 3)) { try { navigator.vibrate && navigator.vibrate(12); } catch { /* sem vibração */ } usar(achado); return; }
        }
        timer = setTimeout(() => olhar(leitor), 300);
      };
      (async () => {
        try {
          const leitor = await leitorDe(window.gs1.FORMATOS), st = await abrirCamera();
          if (!document.contains(dlg)) { st.getTracks().forEach((t) => t.stop()); return; }
          stream = st; video.srcObject = st; video.play().catch(() => {}); cam.hidden = false;
          diz("Aponte para o código de barras ou o QR Code da embalagem.");
          olhar(leitor);
        } catch (e) {
          diz(e && e.name === "NotAllowedError" ? "A câmera está bloqueada. Libere nas permissões do app ou escreva os números." : "Não consegui abrir a câmera. Escreva os números.");
        }
      })();
    });
  }

  // ------------------------------------------------------------------ Falar (como no ResolvIA e no CronologIA)
  // Grava o microfone como PCM cru, 16 kHz, 16 bits, mono (o que a fala para texto do Home Assistant recebe,
  // igual ao Assist), com o volume para a tela. O servidor manda para a fala para texto e a IA separa os itens.
  const VOICE_RATE = 16000, VOICE_MAX_S = 120;
  class Recorder {
    constructor(onLevel) { this.onLevel = onLevel; this.chunks = []; this.length = 0; this.rate = VOICE_RATE; }
    async start() {
      const md = navigator.mediaDevices;
      if (!md || !md.getUserMedia) throw Object.assign(new Error("no_api"), { name: "NoApi" });
      this.stream = await md.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
      const AC = window.AudioContext || window.webkitAudioContext;
      try { this.ctx = new AC({ sampleRate: VOICE_RATE }); } catch { this.ctx = new AC(); } // alguns só gravam na taxa deles: ajusta no fim
      if (this.ctx.state === "suspended") await this.ctx.resume().catch(() => {});
      this.rate = this.ctx.sampleRate;
      this.src = this.ctx.createMediaStreamSource(this.stream);
      this.node = this.ctx.createScriptProcessor(4096, 1, 1);
      this.node.onaudioprocess = (e) => {
        const data = e.inputBuffer.getChannelData(0);
        this.chunks.push(new Float32Array(data));
        this.length += data.length;
        let sum = 0;
        for (let i = 0; i < data.length; i += 4) sum += data[i] * data[i];
        if (this.onLevel) this.onLevel(Math.min(1, Math.sqrt(sum / (data.length / 4)) * 5));
      };
      this.src.connect(this.node);
      this.node.connect(this.ctx.destination); // a saída fica muda; só mantém o nó rodando
    }
    seconds() { return this.length / this.rate; }
    stop() { // para e devolve o áudio: PCM Int16 a 16 kHz
      this.close();
      const all = new Float32Array(this.length);
      let o = 0;
      for (const c of this.chunks) { all.set(c, o); o += c.length; }
      this.chunks = [];
      const ratio = this.rate / VOICE_RATE, n = Math.floor(all.length / ratio), out = new Int16Array(n);
      for (let i = 0; i < n; i++) { // média de cada janela: um filtro simples quando o navegador gravou a 44,1/48 kHz
        const a = Math.floor(i * ratio), b = Math.max(a + 1, Math.min(all.length, Math.floor((i + 1) * ratio)));
        let sum = 0;
        for (let j = a; j < b; j++) sum += all[j];
        const v = Math.max(-1, Math.min(1, sum / (b - a)));
        out[i] = v < 0 ? v * 0x8000 : v * 0x7fff;
      }
      return out;
    }
    cancel() { this.close(); this.chunks = []; this.length = 0; }
    close() {
      try { if (this.node) this.node.onaudioprocess = null; if (this.src) this.src.disconnect(); if (this.node) this.node.disconnect(); } catch { /* já fechado */ }
      if (this.stream) for (const t of this.stream.getTracks()) t.stop();
      if (this.ctx && this.ctx.state !== "closed") this.ctx.close().catch(() => {});
      this.stream = null; this.node = null; this.src = null;
    }
  }
  function micError(err) {
    const n = (err && err.name) || "";
    // 1.186.0 (os textos da família, «sim, pode seguir»): os mesmos dos 8 apps
    if (n === "NotAllowedError" || n === "SecurityError") return "O microfone está bloqueado para o Home Assistant. Libere no cadeado ao lado do endereço ou, no celular, nas permissões do app.";
    if (n === "NotFoundError" || n === "OverconstrainedError") return "Não achei um microfone neste aparelho.";
    if (n === "NotReadableError") return "O microfone está sendo usado por outro app. Feche o outro e tente de novo.";
    if (n === "NoApi") return window.isSecureContext === false
      ? "O microfone só funciona com o Home Assistant num endereço seguro (https), como o do Home Assistant Cloud."
      : "Este navegador não deixa usar o microfone aqui.";
    console.warn("microfone:", err); // 1.216.0: o texto do navegador, em inglês, só no registro
    return "Não consegui abrir o microfone. Tente de novo.";
  }
  async function loadVoice(fresh = false) {
    try { S.voice = await API.get(`api/voice/status${fresh ? "?fresh=1" : ""}`); } catch (e) { S.voice = { ready: false, fora: true, reason: e.message }; }
    renderTop();
    const slot = $('#view [data-slot="voice-panel"]'); // Integrações aberta antes da resposta: não fica em "Verificando…"
    if (slot) renderVoicePanel(slot);
  }
  // 1.221.0 (o dono, com a lista de ideias: "Os 8 juntos / Pode fazer essa sessão inteira"): o Gemini do CorrerIA na Fala para
  // texto; a tela diz para onde o áudio vai
  const FALA_GOOGLE = "O áudio vai para o Google. No nível grátis, o Google usa o áudio para melhorar os produtos dele.";
  function renderVoicePanel(slot) {
    const v = S.voice, engines = (v && v.engines) || [], sel = (v && v.selected) || "";
    // 1.80.0: os mesmos textos dos outros apps da família: quem transcreve, a Fala para texto (com Automático, que diz
    // qual é), Verificar de novo e, sem fala para texto, Como configurar. Só aqui: sem uma IA que responda, o app separa
    // os itens sozinho, e a linha diz
    const split = v && v.ready && aiCache.data && !aiCache.data.ready ? " Sem a IA, o app separa os itens pelas vírgulas." : "";
    const using = v && v.ready ? `Transcreve com ${esc(v.name || v.engine)}.${v.missing ? " O escolhido não foi encontrado: usando o automático." : ""}${split}` : "";
    slot.innerHTML = `<ul class="opts"><li><div class="ot"><b><span class="status ${v && v.ready ? "ok" : "bad"}"><i></i>${v && v.ready ? "Pronto para ouvir" : v ? "Sem fala para texto" : "Verificando…"}</span></b>
        <span>${v && v.ready ? using : esc((v && v.reason) || "")}</span></div></li>
      ${engines.length ? /* 1.186.0 (o dono: "campo fala para texto deve estar na largura inteira"): o nome em cima, a caixa embaixo */ `<li class="campo-li"><div class="field"><label for="voice-stt" id="voice-stt-l">${oti("mic")}Fala para texto</label><select id="voice-stt" class="select" data-input="voice-stt">
          <option value="">Automático${!sel && v.ready && innerWidth >= 384 ? `: ${esc(v.name || v.engine)}` : "" /* num celular estreito o nome não cabe na caixa: a linha de cima já diz quem transcreve */}</option>
          ${engines.map((e) => `<option value="${esc(e.id)}"${e.id === sel ? " selected" : ""}>${esc(e.name)}</option>`).join("")}
        </select>${sel === "correria.gemini" && !v.missing ? `<p class="help">${FALA_GOOGLE}</p>` : ""}</div></li>` : ""}
      <li class="oa-fim"><div class="oa"><button class="btn" data-act="voice-refresh">${ic("refresh")}Verificar de novo</button></div></li></ul>
      ${v && !v.ready && !v.fora ? `<div class="steps-box"><b>Como configurar</b><ol class="steps">
        <li>Com o <a class="site" href="https://www.nabucasa.com/" target="_blank" rel="noopener noreferrer">Home Assistant Cloud</a>, a fala para texto já vem pronta.</li>
        <li>Sem ele, instale o app Whisper e aceite a integração que o Home Assistant oferecer. Ele é de graça e roda em casa.</li>
        <li>Volte aqui, toque em Verificar de novo e escolha o motor na lista.</li></ol></div>` : ""}`;
  }
  const voiceReady = () => aiOn() && !!(S.voice && S.voice.ready); // com Usar IA desligada, o Falar some junto
  const clock = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
  // sem uma IA que responda (ligada, mas sem entidade): separa o que foi dito pelas vírgulas, pontos e "e". Um pedaço que é só valor ("2.000 reais", "500")
  // vira o valor do item anterior; "TV Samsung R$ 3.000" fica TV Samsung com 3.000. Valor por extenso
  // ("dois mil reais", "três mil", "mil e duzentos reais") vira número antes; "duas luminárias" fica como está.
  const VALUE_WORDS = new Set(("uns umas um uma cerca de por vale valor custou paguei mais ou menos aproximadamente uns e r$ reais real mil centavos " +
    "dois duas três tres quatro cinco seis sete oito nove dez onze doze treze quatorze catorze quinze dezesseis dezessete dezoito dezenove vinte trinta " +
    "quarenta cinquenta sessenta setenta oitenta noventa cem cento duzentos duzentas trezentos trezentas quatrocentos quinhentos seiscentos setecentos oitocentos novecentos").split(" "));
  const isValueBit = (x) => /\d|\b(?:reais|real|mil)\b/i.test(x) && x.toLowerCase().replace(/r\$/g, " r$ ").split(/\s+/).filter(Boolean).every((w) => /^[\d.,]+$/.test(w) || VALUE_WORDS.has(w));
  const TAIL_VALUE = /\s*(?:r\$\s*\d[\d.]*(?:,\d+)?(?:\s*mil)?|\d[\d.]*(?:,\d+)?(?:\s*mil)?\s*(?:reais|real))\s*$/i;
  const NUM_WORDS = { um: 1, uma: 1, dois: 2, duas: 2, "três": 3, tres: 3, quatro: 4, cinco: 5, seis: 6, sete: 7, oito: 8, nove: 9, dez: 10, onze: 11, doze: 12,
    treze: 13, quatorze: 14, catorze: 14, quinze: 15, dezesseis: 16, dezessete: 17, dezoito: 18, dezenove: 19, vinte: 20, trinta: 30, quarenta: 40,
    cinquenta: 50, sessenta: 60, setenta: 70, oitenta: 80, noventa: 90, cem: 100, cento: 100, duzentos: 200, duzentas: 200, trezentos: 300,
    trezentas: 300, quatrocentos: 400, quatrocentas: 400, quinhentos: 500, quinhentas: 500, seiscentos: 600, seiscentas: 600, setecentos: 700,
    setecentas: 700, oitocentos: 800, oitocentas: 800, novecentos: 900, novecentas: 900, mil: 1000 };
  const NUM_W = Object.keys(NUM_WORDS).sort((a, b) => b.length - a.length).join("|");
  const NUM_RUN = new RegExp(`(?<!\\p{L})(?<!\\d[.,]?\\s*)(?:${NUM_W})(?:\\s+(?:e\\s+)?(?:${NUM_W}))*(?!\\p{L})(?=(\\s*(?:reais|real)(?!\\p{L}))?)`, "giu");
  const wordsToNumbers = (t) => String(t).replace(NUM_RUN, (run, money) => {
    const toks = run.split(/\s+/);
    let end = toks.length; // "três mil e duas luminárias": o "e duas" já é outro item
    if (!money) for (let i = 1; i < toks.length - 1; i++) if (toks[i].toLowerCase() === "e" && NUM_WORDS[toks[i + 1].toLowerCase()] < 10) { end = i; break; }
    const ws = toks.slice(0, end).map((w) => w.toLowerCase()).filter((w) => w !== "e");
    if (!money && !ws.some((w) => NUM_WORDS[w] >= 100)) return run; // "duas luminárias", "um sofá": quantidade, não valor
    let total = 0, cur = 0;
    for (const w of ws) { if (w === "mil") { total += (cur || 1) * 1000; cur = 0; } else cur += NUM_WORDS[w]; }
    return [String(total + cur), ...toks.slice(end)].join(" ");
  });
  const valueOf = (t) => {
    const m = String(t).match(/\d[\d.]*(?:,\d+)?/);
    if (!m) return 0;
    let v = parseFloat(m[0].replace(/\.(?=\d{3}\b)/g, "").replace(",", ".")) || 0;
    if (/\bmil\b/i.test(t) && v < 1000) v *= 1000;
    return v;
  };
  function splitSpoken(t) {
    const out = [];
    for (const raw of wordsToNumbers(t || "").split(/\s*(?:[;\n]|(?<!\d),|,(?!\d)|\.(?:\s|$)|\s+e\s+)\s*/i)) { // a vírgula do "2.499,90" fica
      let x = raw.trim().replace(/\.$/, "").replace(/^e\s+/i, "").trim();
      if (x.length < 2) continue;
      const prev = out[out.length - 1];
      if (prev && isValueBit(x)) {
        const v = valueOf(x);
        if (v) prev.value = v; else prev.details = prev.details ? `${prev.details}; ${x}` : x;
        continue;
      }
      let value = 0;
      const tail = x.match(TAIL_VALUE);
      if (tail && tail.index > 0) {
        value = valueOf(tail[0]);
        // "cafeteira por 499 reais", "tapete de uns 300 reais": a ligação antes do valor não faz parte do nome
        x = x.slice(0, tail.index).trim().replace(/(?:\s+(?:que|por|de|uns|umas|um|uma|cerca|vale|valor|custou|paguei|mais ou menos|aproximadamente))+$/i, "").trim();
      }
      if (out.length < 25) out.push({ name: x.charAt(0).toUpperCase() + x.slice(1), details: "", cat: "outros", qty: "1", value, zone: "", existing: "", confidence: "media", on: true });
    }
    return out;
  }

  // ------------------------------------------------------------------ conversar com a IA (ao lado do microfone, em qualquer tela)
  // A conversa fica até fechar o app. Cada pergunta leva onde a pessoa está (o item, o cômodo, a busca) e o servidor junta os dados.
  const CHAT = { msgs: [], busy: false };
  function chatScreen() {
    const sc = { view: base.name };
    if (sheet && sheet.itemId && D.itemById.has(sheet.itemId)) { sc.view = "item"; sc.item = sheet.itemId; }
    else if (base.name === "room") sc.room = base.id;
    else if (eBusca(base.name)) {
      // 1.75.0: what the screen found (its filters, fields and order), not a search of its own on the server
      const q = base.q || {};
      sc.q = q.q || "";
      const { list } = searchItems(q);
      sc.ids = list.slice(0, 40).map((i) => i.id);
      sc.total = list.length;
      const TIPOS = tipos(), tipo = tipoDaBusca(q), F = filtrosDe(tipo), f = [];
      if (tipo && TIPOS.length) f.push((TIPOS.find(([k]) => k === tipo) || ["", ""])[1]);
      const r = F.room && D.rooms.find((x) => x.id === q.room);
      if (r) f.push(r.name);
      const c = F.cats.find(([k]) => k === q.cat);
      if (c) f.push(c[1]);
      if (F.falta) f.push(...faltasDe(q).map((x) => x[1]));
      if (F.emp && q.emp) f.push("Emprestados");
      if (f.filter(Boolean).length) sc.filtros = f.filter(Boolean).join(" · ");
    }
    else if (base.name === "data") sc.tab = moreTab(base.tab);
    return sc;
  }
  function chatAbout(sc) {
    if (sc.item) return D.itemById.get(sc.item)?.name || "este item";
    if (sc.room) return D.roomById.get(sc.room)?.name || "este cômodo";
    if (sc.view === "search") return sc.q ? `a busca “${sc.q}”` : "a busca";
    if (sc.view === "news") return "as pesquisas da IA";
    return ""; // 1.60.0: fora de um item, de um cômodo, da busca ou das novidades, nada (já se sabe que é o inventário)
  }
  // 1.76.0: 6 perguntas à vista (as da tela primeiro) e, em Editar perguntas, mais 20 modelos (um toque põe); as dos
  // bens, das zonas e das novidades só com elas ligadas
  function chatPool() {
    const q = (t, ok = true) => (ok ? [t] : []);
    return [
      // 1.105.2 (o dono: "tem algumas muito específicas"): só perguntas que valem em qualquer casa, sem cômodos ou itens inventados
      "Quais cômodos valem mais?", "Quantos itens tem cada categoria?", "O que eu devia pôr no seguro?", "Quanto vale a casa toda?",
      "Quais são os 10 itens mais caros?", "Quanto vale cada cômodo?", "Quanto vale cada categoria?", "Quais itens estão sem valor?",
      "Quais itens estão sem foto?", "O que eu cadastrei por último?", "Quantos itens tem cada cômodo?", "Qual categoria vale mais?",
      ...q("Quanto valem os bens?", bensOn()), ...q("Quais imóveis e veículos eu tenho?", bensOn()), ...q("Quais zonas tem cada cômodo?", zonesOn()),
      ...q("Quais consumíveis nós temos?", consOn()), ...q("Quais consumíveis estão acabando?", consOn()),
      ...q("Alguma novidade importante nos meus itens?", newsOn()), "Quais eletrodomésticos eu tenho?", "Qual é o item mais caro de cada cômodo?",
      "Tem algum item repetido?", "Quais cômodos têm menos itens cadastrados?", "Quais itens têm mais de uma unidade?", "O que eu cadastrei este mês?",
      "Quais itens têm observação?", "Qual é o item mais antigo?", "Faz um resumo do inventário", "Qual cômodo eu devia revisar primeiro?",
      "Faz uma lista do que levar numa mudança", "Quais itens eu devia fotografar para o seguro?", "Separa os itens por categoria", "Quantos itens eu tenho ao todo?",
    ];
  }
  function chatIdeas(sc) {
    const first = sc.item ? ["Vale a pena pôr no seguro?", "Como conservar melhor?", "Quanto vale hoje, mais ou menos?"]
      : sc.room ? ["Qual o item mais caro daqui?", "O que falta cadastrar num cômodo assim?"]
        : sc.view === "news" ? [...(newsOn() ? ["Alguma novidade importante?", "Tem algum recall?"] : []), ...(consOn() ? ["Qual consumível tem a melhor nota?"] : [])] : [];
    return [...new Set([...first, ...chatPool()])].slice(0, 6);
  }
  function chatModels(sc) {
    const at = chatIdeas(sc);
    return chatPool().filter((t) => !at.includes(t)).slice(0, 20);
  }
  function chatHtml(t) { // texto simples da IA: negrito, listas, links e quebras de linha
    return esc(t).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/(https?:\/\/[^\s<]+[^\s<.,;:)!?])/g, '<a href="$1" target="_blank" rel="noopener noreferrer">$1</a>')
      .split(/\n/).map((l) => (/^\s*[-*•]\s+/.test(l) ? `<span class="li">${l.replace(/^\s*[-*•]\s+/, "")}</span>` : l)).join("<br>").replace(/<br>(<span class="li">)/g, "$1").replace(/(<\/span>)<br>/g, "$1");
  }
  // 1.69.0: Perguntas prontas: as da tela até a pessoa editar (Editar perguntas, guardadas no aparelho em inv.perguntas);
  // na conversa vazia ficam à vista, e o ✨ ao lado da caixa abre as mesmas a qualquer momento
  const PERG_KEY = "inv.perguntas";
  function chatQuestions(sc) {
    try {
      const v = JSON.parse(localStorage.getItem(PERG_KEY) || "null");
      if (Array.isArray(v)) return v.filter((x) => typeof x === "string" && x.trim());
    } catch { /* sem o armazenamento do aparelho: as da tela */ }
    return chatIdeas(sc);
  }
  function saveQuestions(list) {
    try { if (list == null) localStorage.removeItem(PERG_KEY); else localStorage.setItem(PERG_KEY, JSON.stringify(list)); } catch { /* modo privado */ }
  }
  // 1.77.0: em Editar perguntas, Perguntas prontas e Mais perguntas fecham num toque no título, com a seta no canto (o
  // aparelho lembra, em inv.perguntas-fechadas); de início, as duas abertas. Um toque numa pergunta muda o texto dela.
  const PERG_SHUT = "inv.perguntas-fechadas";
  function edShut() {
    try { const v = JSON.parse(localStorage.getItem(PERG_SHUT) || "[]"); return new Set(Array.isArray(v) ? v : []); } catch { return new Set(); }
  }
  function edToggle(k) {
    const s = edShut();
    if (s.has(k)) s.delete(k); else s.add(k);
    try { localStorage.setItem(PERG_SHUT, JSON.stringify([...s])); } catch { /* modo privado */ }
  }
  const edHead = (k, icon, title, shut, cls = "") => `<button type="button" class="chat-ed-h chat-ed-dobra${cls}" data-ed-fold="${k}" aria-expanded="${!shut}">${ic(icon, "sm")}<span>${title}</span><span class="chat-ed-seta" aria-hidden="true">${ic("chev", "sm")}</span></button>`;
  // 1.159.0 (o dono: "Não tem como no chat mandar várias fotos de uma vez?"; "pode enviar vários arquivos de uma vez"): até 6
  // fotos e PDFs juntos; o Adicionar mais abre o mesmo de antes; com arquivo, o Falar ao lado do Enviar
  const CHAT_MAX_ARQ = 6;
  function openChat() {
    if (!aiOn()) return;
    const sc = chatScreen();
    let rec = null;
    // a parte de baixo: o menu do clipe, as perguntas prontas (ou a edição delas) e os arquivos escolhidos
    const U = { menu: false, quick: false, ed: null, files: [], fonte: "" };
    const entry = openDialog({
      cls: "modal chat", label: "Conversa",
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("chat", "Conversa")}</h2>
          <button type="button" class="btn ghost sm" data-new${CHAT.msgs.length ? "" : " hidden"}>${ic("plus", "sm")}Nova conversa</button>
          <button type="button" class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <div class="dlg-b chat-b" data-slot="msgs" aria-live="polite"></div>
        <form class="chat-f" data-chat>
          ${chatAbout(sc) ? `<p class="chat-ctx">Sobre ${esc(chatAbout(sc))}</p>` : ""}
          <div class="chat-extra" data-slot="extra"></div>
          <div class="chat-in"><button type="button" class="btn icon chat-clip" data-clip aria-label="Anexar" title="Anexar" aria-expanded="false">${ic("clip")}<span class="cb-n">Anexar</span></button>
            <button type="button" class="btn icon chat-cancel" data-mic-x aria-label="Cancelar: não enviar o que falei" title="Cancelar" hidden>${ic("close")}<span class="cb-n">Cancelar</span></button>
            <textarea class="input" name="t" rows="1" data-size="off" maxlength="2000" placeholder="Pergunte o que quiser" aria-label="Mensagem" enterkeyhint="send"></textarea>
            <button type="button" class="btn icon chat-q" data-quick aria-label="Perguntas prontas" title="Perguntas prontas" aria-expanded="false" hidden>${ic("spark")}<span class="cb-n">Perguntas prontas</span></button>
            <span data-slot="pri"></span></div>
        </form></div>`,
      onClose: () => { if (rec) { rec.cancel(); rec = null; } document.removeEventListener("keydown", f3); },
      // ouvindo, ou com o menu do clipe (ou as perguntas prontas) aberto, o Voltar só para o microfone ou fecha o menu ("se
      // cliquei no botão anexos e clico em voltar, ele deve fechar a parte de anexos e não sair da tela"); ovSync
      over: () => !!rec || U.menu || !!(CHAT.msgs.length && (U.quick || U.ed)),
      backOver: () => {
        if (rec) { rec.cancel(); rec = null; }
        Object.assign(U, { menu: false, quick: false, ed: null });
        redraw();
      },
    });
    // 1.186.0 (o dono: "se eu aperto f3 ele abre o conversa, mas quando aperto f3 de novo ele não fecha a conversa, ajustar,
    // para todos os apps"): o teclas.js (igual em todos os apps) abre pelo Conversar e, com uma janela aberta, deixa a tecla
    // passar; aqui, com a Conversa por cima, o F3 fecha pelo mesmo caminho do X dela
    function f3(e) {
      if (e.key !== "F3" || e.shiftKey || e.ctrlKey || e.altKey || e.metaKey || e.repeat || e.defaultPrevented) return;
      if (stack[stack.length - 1] !== entry || (window.__selectSheet && window.__selectSheet.isOpen())) return;
      e.preventDefault();
      requestClose(entry, { force: true });
    }
    document.addEventListener("keydown", f3);
    const dlg = entry.dlg, box = $('[data-slot="msgs"]', dlg), form = $("[data-chat]", dlg), ta = form.t, extra = $('[data-slot="extra"]', dlg);
    const quickBlock = () => {
      const ed = U.ed;
      const shut = edShut();
      if (ed) return `<div class="chat-ed">${edHead("prontas", "edit", `Perguntas prontas (${ed.list.length})`, shut.has("prontas"))}
          ${shut.has("prontas") ? "" : `${ed.list.map((q, i) => `<div class="chat-ed-row"><textarea class="chat-ed-txt" data-ed-q="${i}" rows="${Math.min(4, Math.max(1, Math.ceil(q.length / 32)))}" maxlength="120" enterkeyhint="done" data-size="off" aria-label="Mudar “${esc(q)}”">${esc(q)}</textarea><button type="button" class="btn ghost icon" data-ed-rm="${i}" aria-label="Tirar “${esc(q)}”" title="Tirar">${ic("close", "sm")}</button></div>`).join("")}
          <div class="chat-ed-new"><input class="input" data-ed-in maxlength="120" placeholder="Nova pergunta" aria-label="Nova pergunta" enterkeyhint="done" value="${esc(ed.draft || "")}">
            <button type="button" class="btn nova" data-ed-add>${ic("plus")}Adicionar</button></div>`}
          ${((more) => (more.length ? `${edHead("mais", "spark", `Mais perguntas (${more.length})`, shut.has("mais"), " chat-ed-mais")}
            ${shut.has("mais") ? "" : more.map((q) => `<button type="button" class="chat-ed-row chat-ed-modelo" data-ed-put="${esc(q)}" aria-label="Pôr “${esc(q)}”"><span>${esc(q)}</span><span class="chat-ed-mais-ic">${ic("plus", "sm")}</span></button>`).join("")}` : ""))(
            chatModels(sc).filter((q) => !ed.list.includes(q)))}
          <div class="chat-ed-acts"><button type="button" class="btn" data-ed-def>${ic("refresh")}Padrão</button><button type="button" class="btn primary" data-ed-ok>${ic("check")}Pronto</button></div></div>`;
      const qs = chatQuestions(sc);
      return `${qs.length ? `<div class="chat-ideas">${qs.map((t) => `<button type="button" class="chip" data-idea>${ic("spark", "sm")}${esc(t)}</button>`).join("")}</div>` : ""}
        <button type="button" class="btn ghost sm chat-ed-open" data-ed-open>${ic("edit", "sm")}Editar perguntas</button>`;
    };
    // o botão redondo da direita: com a caixa vazia, o microfone (ouvindo, o visto); com texto ou arquivo, o Enviar
    const priHtml = () => (voiceReady() && (rec || (!ta.value.trim() && !U.files.length))
      ? `<button type="button" class="btn icon${rec ? " on" : ""}" data-mic aria-label="${rec ? "Pronto: enviar o que falei" : "Falar a pergunta"}">${ic(rec ? "check" : "mic")}<span class="cb-n">${rec ? "Pronto" : "Falar"}</span></button>`
      : `${voiceReady() && U.files.length && !ta.value.trim() ? `<button type="button" class="btn icon chat-falar2" data-mic aria-label="Falar: junto com os arquivos" title="Falar">${ic("mic")}<span class="cb-n">Falar</span></button>` : ""}<button type="submit" class="btn primary icon" aria-label="Enviar">${ic("send")}<span class="cb-n">Enviar</span></button>`);
    // 1.78.0: ouvindo, o clipe dá lugar ao Cancelar (para o microfone sem mandar nada) e a caixa diz Ouvindo…
    const pri = () => {
      const slot = $('[data-slot="pri"]', dlg), html = priHtml(); if (slot.innerHTML.trim() !== html) slot.innerHTML = html;
      $("[data-mic-x]", dlg).hidden = !rec; $("[data-clip]", dlg).hidden = !!rec;
      $("[data-quick]", dlg).hidden = !CHAT.msgs.length || !!rec || !!U.files.length;
      ta.disabled = !!rec; ta.placeholder = rec ? "Ouvindo…" : "Pergunte o que quiser";
      ovSync();
    };
    const drawExtra = () => {
      const open = CHAT.msgs.length && !U.files.length && (U.quick || U.ed);
      extra.innerHTML = (open ? `<div class="chat-quick">${quickBlock()}</div>` : "")
        + (U.menu ? `<div class="chat-menu" role="menu">
            <button type="button" class="chat-op" role="menuitem" data-op="camera">${ic("camera")}Tirar foto</button>
            <button type="button" class="chat-op" role="menuitem" data-op="fotos">${ic("image")}Escolher fotos</button>
            <button type="button" class="chat-op" role="menuitem" data-op="arquivo">${ic("file")}Escolher arquivo</button></div>` : "")
        + (U.files.length ? `<div class="chat-prevs">${U.files.map((f, i) => `<div class="chat-prev">${f.pdf ? `<span class="chat-pdf">${ic("file")}</span>` : `<img src="${f.b64}" alt="" width="40" height="40" decoding="async">`}<span>${esc(f.nome)}</span><button type="button" class="btn ghost icon" data-file-rm="${i}" aria-label="Tirar ${esc(f.nome)}" tabindex="-1">${ic("close", "sm")}</button></div>`).join("")}${U.files.length < CHAT_MAX_ARQ && !rec ? `<button type="button" class="chat-mais" data-mais>${ic("plus", "sm")}<span>Adicionar mais</span></button>` : ""}</div>` : "");
      const q = $("[data-quick]", dlg), clip = $("[data-clip]", dlg);
      q.hidden = !CHAT.msgs.length || !!U.files.length; q.classList.toggle("on", !!open); q.setAttribute("aria-expanded", open ? "true" : "false");
      clip.classList.toggle("on", U.menu); clip.setAttribute("aria-expanded", U.menu ? "true" : "false");
      pri();
    };
    const render = () => {
      box.innerHTML = CHAT.msgs.length ? CHAT.msgs.map((m) => `<div class="msg ${m.role === "user" ? "me" : m.error ? "ai err" : "ai"}">${(m.anexos || []).map((n) => `<span class="msg-arq">${ic("file", "sm")}${esc(n)}</span>`).join("")}${m.role === "user" ? esc(m.text) : chatHtml(m.text)}${m.error ? `<button type="button" class="btn sm" data-retry>${ic("refresh", "sm")}Tentar de novo</button>` : ""}</div>`).join("")
          + (CHAT.busy ? `<div class="msg ai typing" aria-label="A IA está escrevendo"><i></i><i></i><i></i></div>` : "")
        : `<div class="chat-empty">${quickBlock()}</div>`;
      $("[data-new]", dlg).hidden = !CHAT.msgs.length;
      drawExtra();
      box.scrollTop = box.scrollHeight;
    };
    const grow = () => { ta.style.height = "auto"; ta.style.height = `${Math.min(140, ta.scrollHeight + 2)}px`; };
    async function ask(files = []) {
      CHAT.busy = true; render();
      try {
        const body = { messages: CHAT.msgs.filter((m) => !m.error).slice(-12).map(({ role, text, anexos }) => (anexos ? { role, text, anexos } : { role, text })), screen: sc };
        if (files.length) body.anexos = files.map((f) => ({ nome: f.nome, b64: f.b64 }));
        const res = await API.post("api/chat", body);
        CHAT.msgs.push({ role: "assistant", text: res.reply || "" });
      } catch (e) {
        CHAT.msgs.push({ role: "assistant", text: e.message, error: true });
        if (files.length && !U.files.length) U.files = files; // o arquivo volta, para mandar de novo
      }
      CHAT.busy = false;
      if (document.contains(dlg)) { render(); ta.focus(); }
    }
    function send(text) {
      const t = String(text || "").trim(), files = U.files;
      if ((!t && !files.length) || CHAT.busy) return;
      CHAT.msgs = CHAT.msgs.filter((m) => !m.error);
      CHAT.msgs.push(files.length ? { role: "user", text: t, anexos: files.map((f) => f.nome) } : { role: "user", text: t });
      Object.assign(U, { files: [], menu: false, quick: false, ed: null });
      ta.value = ""; grow();
      ask(files);
    }
    async function addFiles(list) {
      for (const f of list) {
        if (U.files.length >= CHAT_MAX_ARQ) { toast(`Até ${CHAT_MAX_ARQ} arquivos por mensagem.`); break; }
        const pdf = f.type === "application/pdf" || /\.pdf$/i.test(f.name || "");
        try {
          if (pdf) {
            if (f.size > 15 * 1024 * 1024) throw new Error("O arquivo passa de 15 MB, o máximo para anexar.");
            U.files.push({ nome: f.name || "arquivo.pdf", pdf: true, b64: "data:application/pdf;base64," + await b64(f) });
            continue;
          }
          if (!imageFiles([f]).length) throw new Error("Escolha uma foto ou um PDF.");
          let img, url;
          try {
            try { img = await createImageBitmap(f, { imageOrientation: "from-image" }); } catch { url = URL.createObjectURL(f); img = await loadImg(url); }
            U.files.push({ nome: f.name || `Foto ${U.files.length + 1}.jpg`, pdf: false, b64: "data:image/jpeg;base64," + await b64(await toJpeg(img, 1600, 0.85)) });
          } finally { if (url) URL.revokeObjectURL(url); if (img && img.close) img.close(); }
        } catch (e) { fail(e); }
      }
      if (document.contains(dlg)) drawExtra();
    }
    // 1.163.0 (o dono: "nas conversas não tem como o CTRL V anexar a foto que está no clipboard?"): as fotos e os PDFs colados
    // vão junto da próxima mensagem, como o clipe (o paste do documento chama o onFiles da janela de cima); o texto vai para a caixa
    entry.pdfs = true;
    entry.onFiles = (list) => { if (rec || CHAT.busy) return; if (!U.fonte) U.fonte = "arquivo"; addFiles(list); };
    function chooseFile(accept, multiple) {
      const inp = document.createElement("input");
      inp.type = "file"; inp.accept = accept; inp.multiple = multiple && MULTI_PICK; inp.hidden = true;
      inp.addEventListener("change", () => { const fs = [...(inp.files || [])]; inp.remove(); if (fs.length) addFiles(fs); });
      document.body.appendChild(inp); inp.click();
    }
    function addQuestion() {
      const ed = U.ed, t = ed && (ed.draft || "").trim();
      if (!t) return;
      ed.list.push(t); ed.draft = "";
      redraw(); const inp = $("[data-ed-in]", dlg); if (inp) inp.focus();
    }
    const redraw = () => (CHAT.msgs.length ? drawExtra() : render());
    async function dictate() {
      if (rec) { // segunda vez: para, transcreve e manda
        const r = rec; rec = null;
        const pcm = r.stop();
        pri();
        if (pcm.length < VOICE_RATE * 0.4) { toast("Não ouvi nada. Toque no microfone e fale."); return; }
        const mic = $("[data-mic]", dlg); if (mic) mic.disabled = true;
        try { const res = await API.raw("POST", "api/voice", pcm); send(res.text || ""); }
        catch (e) { fail(e); }
        finally { const m = $("[data-mic]", dlg); if (m) m.disabled = false; }
        return;
      }
      const r = new (window.INV_RECORDER || Recorder)(() => {});
      try { await r.start(); } catch (err) { r.cancel(); toast(micError(err), { error: true }); return; }
      rec = r;
      Object.assign(U, { menu: false, quick: false, ed: null });
      redraw();
    }
    form.addEventListener("submit", (e) => { e.preventDefault(); send(ta.value); });
    ta.addEventListener("input", () => { grow(); pri(); });
    // 1.86.1: no celular (o teclado da tela), o Enter vai para a próxima linha e quem envia é o botão; com teclado de verdade, envia
    const noCelular = () => matchMedia("(hover: none) and (pointer: coarse)").matches;
    ta.setAttribute("enterkeyhint", noCelular() ? "enter" : "send");
    ta.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing && !noCelular()) { e.preventDefault(); send(ta.value); } });
    dlg.addEventListener("input", (e) => {
      if (e.target.matches("[data-ed-in]") && U.ed) U.ed.draft = e.target.value;
      if (e.target.matches("[data-ed-q]") && U.ed) U.ed.list[Number(e.target.dataset.edQ)] = e.target.value; // mudar uma pergunta
    });
    dlg.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.isComposing && e.target.matches("[data-ed-in]")) { e.preventDefault(); addQuestion(); }
      if (e.key === "Enter" && !e.isComposing && e.target.matches("[data-ed-q]")) { e.preventDefault(); e.target.blur(); }
    });
    dlg.addEventListener("click", (e) => {
      const t = e.target;
      if (t.closest("[data-x]")) { requestClose(entry, { force: true }); return; }
      if (t.closest("[data-new]")) { CHAT.msgs = []; Object.assign(U, { quick: false, menu: false }); render(); if (!COARSE) ta.focus(); return; }  // 1.120.1: no celular, sem o teclado
      const idea = t.closest("[data-idea]");
      if (idea) { send(idea.textContent); return; }
      if (t.closest("[data-retry]")) { CHAT.msgs = CHAT.msgs.filter((m) => !m.error); const fs = U.files; U.files = []; render(); ask(fs); return; }
      if (t.closest("[data-mic-x]")) { if (rec) { rec.cancel(); rec = null; } pri(); ta.focus(); return; } // Cancelar: nada é enviado
      if (t.closest("[data-mic]")) { dictate(); return; }
      if (t.closest("[data-quick]")) { Object.assign(U, { quick: !(U.quick || U.ed), ed: null, menu: false }); drawExtra(); return; }
      if (t.closest("[data-clip]")) { U.menu = !U.menu; if (U.menu) U.quick = false; drawExtra(); return; }
      const op = t.closest("[data-op]");
      const fonte = op ? op.dataset.op : t.closest("[data-mais]") ? U.fonte || "fotos" : "";
      if (fonte) {
        U.menu = false; U.fonte = fonte; drawExtra();
        if (fonte === "camera") camera(addFiles, { max: Math.max(1, CHAT_MAX_ARQ - U.files.length), title: "Tirar foto" });
        else chooseFile(fonte === "fotos" ? "image/*" : "image/*,application/pdf", true);
        return;
      }
      const rm = t.closest("[data-file-rm]");
      if (rm) { U.files.splice(Number(rm.dataset.fileRm), 1); drawExtra(); return; }
      if (t.closest("[data-ed-open]")) { Object.assign(U, { ed: { list: chatQuestions(sc).slice(), draft: "" }, menu: false }); redraw(); return; }
      const put = t.closest("[data-ed-put]");
      if (put && U.ed) { if (!U.ed.list.includes(put.dataset.edPut)) U.ed.list.push(put.dataset.edPut); redraw(); return; }
      const edrm = t.closest("[data-ed-rm]");
      if (edrm && U.ed) { U.ed.list.splice(Number(edrm.dataset.edRm), 1); redraw(); return; }
      if (t.closest("[data-ed-add]")) { addQuestion(); return; }
      const fold = t.closest("[data-ed-fold]");
      if (fold && U.ed) { edToggle(fold.dataset.edFold); redraw(); return; }
      if (t.closest("[data-ed-def]")) { saveQuestions(null); U.ed = { list: chatIdeas(sc).slice(), draft: "" }; redraw(); return; }
      if (t.closest("[data-ed-ok]") && U.ed) {
        // uma pergunta mudada vale como ficou; uma apagada até ficar vazia sai
        const d = (U.ed.draft || "").trim(), list = U.ed.list.map((q) => String(q || "").trim()).filter(Boolean).concat(d ? [d] : []);
        saveQuestions(list.join("\n") === chatIdeas(sc).join("\n") ? null : list); // as da tela: seguem a tela
        U.ed = null; redraw();
      }
    });
    render();
    if (!COARSE) setTimeout(() => ta.focus(), 60);
  }

  // ------------------------------------------------------------------ catalogar foto com IA (vários itens); também a revisão do Falar
  async function openCatalog({ room = null, zone = "", file = null, voice = false } = {}) {
    if (!D.rooms.length) { toast("Crie um cômodo antes."); openRoomNew(); return; }
    if (!aiOn()) { toast("A IA está desligada. Para usar, ligue em Mais › Configurações › Integrações."); return; }
    if (!voice && !(await needAi())) return;
    const zonesUse = zonesOn();
    const useAi = voice ? !!(await aiStatus()).ready : true; // IA ligada mas sem entidade que responda: o app separa sozinho
    const house = (rid) => D.rooms.some((r) => r.id === rid); // a área Bens não é cômodo
    // o cômodo de onde abriu; sem ele, a IA escolhe (e, se não souber, a pessoa escolhe na revisão)
    const C = { step: voice ? "voice" : file ? "ready" : "photo", room: room && house(room) ? room : "", zone: room && house(room) ? zone || "" : "", hint: "", file, uploading: false, results: [], keep: true, entity: "", error: null, raw: "", busy: false, token: 0,
      voice, heard: "", rec: "off", secs: 0, level: 0, note: "" };
    let rec = null, recTimer = null;
    const stopRec = () => { clearInterval(recTimer); if (rec) rec.cancel(); rec = null; };
    const title = voice ? "Falar" : "Catalogar itens com IA";
    const entry = openDialog({
      cls: "modal wide", label: title,
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT(voice ? "mic" : "scan", `${title}`)}</h2><button type="button" class="btn ghost icon" data-ct="cancel" tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <div class="dlg-b drop" data-slot="body"></div><div class="dlg-f" data-slot="foot"></div></div>`,
      over: () => !!rec, // ouvindo, o Voltar só para o microfone (ovSync)
      backOver: () => { stopRec(); C.rec = "off"; render(); },
      guard: async () => C.step !== "review" || !C.results.some((r) => r.on) || confirmBox({ title: "Descartar os itens encontrados?", body: voice ? "Os itens do que você falou ainda não foram adicionados." : "Os itens lidos pela IA ainda não foram adicionados.", ok: "Descartar", cancel: "Voltar", danger: true }),
      onClose: () => { C.token++; stopRec(); },
    });
    const dlg = entry.dlg;
    const body = $('[data-slot="body"]', dlg), foot = $('[data-slot="foot"]', dlg);
    const roomName = (rid = C.room) => D.roomById.get(rid)?.name || "";
    const roomOpts = (sel, first) => (first ? `<option value="${first[0]}"${sel === first[0] ? " selected" : ""}>${first[1]}</option>` : "")
      + D.rooms.map((r) => `<option value="${esc(r.id)}"${r.id === sel ? " selected" : ""}>${esc(r.name)}</option>`).join("");
    // 1.110.3 (o dono: "seleção de cômodo fora do padrão"): um botão por cômodo, como no Novo item; a caixa de seleção fica no
    // formulário, fora da vista, e é quem guarda o valor (o botão muda e avisa, como se ela tivesse mudado)
    const roomField = (sel, first, need = false) => `<div class="field"><span class="lbl" id="c-room-l">Cômodo</span>
      <select id="c-room" class="select fora${need ? " need" : ""}" data-ct-in="room" tabindex="-1" aria-hidden="true" aria-label="Cômodo">${roomOpts(sel, first)}</select>
      <div class="pick-grid" role="group" aria-labelledby="c-room-l">${[...(first && first[0] !== "" || (first && first[1] === "A IA escolhe") ? [[first[0], first[1], first[0] === "*" ? "layers" : "spark"]] : []), ...D.rooms.map((r) => [r.id, r.name, "rooms"])]
        .map(([v, t, i]) => { const p = i === "rooms" ? roomPk(v) : { cls: "", attr: "", ico: ic(i, "sm") }; return `<button type="button" class="pk${v === sel ? " on" : ""}${p.cls}" data-ct-pick="${esc(v)}" aria-pressed="${v === sel}"${p.attr}>${p.ico}<span>${esc(t)}</span></button>`; }).join("")}</div></div>`;
    // na revisão, o cômodo de todos (com "Cada item no seu" quando a IA pôs em cômodos diferentes)
    const shared = () => { const set = new Set(C.results.map((r) => r.room || "")); return set.size === 1 ? [...set][0] : "*"; };
    const reviewRoom = () => {
      const sel = shared();
      return roomField(sel, sel === "*" ? ["*", "Cada item no seu"] : sel === "" ? ["", "Escolha o cômodo"] : null, sel === "");
    };
    const perItem = () => C.voice && C.results.length > 1; // quem fala pode citar um cômodo para cada item
    const heardBox = () => (C.heard ? `<p class="heard">${ic("mic", "sm")}<span>“${esc(C.heard)}”</span></p>` : "");

    function render() {
      // 1.186.0 (o dono: "a tela do falar pode ficar bem menor, para todos os apps"): o Falar e o Transcrevendo… depois
      // dele, passos da janela larga de catalogar, até 440 px no computador (o .falar); nos outros passos, a largura de sempre
      dlg.classList.toggle("falar", C.voice && (C.step === "voice" || C.step === "transcribing"));
      if (C.step === "voice") {
        const on = C.rec === "on";
        body.innerHTML = `<div class="voice${on ? " on" : ""}">
            <button type="button" class="voice-mic" data-ct="mic" style="--lvl:${on ? C.level.toFixed(2) : 0}" aria-label="${on ? "Pronto: enviar o que falei" : "Começar a falar"}"><span class="voice-ring"></span>${ic(on ? "check" : "mic")}</button>
            <div class="voice-state" aria-live="polite">${on ? `<b>Ouvindo…</b> <span class="voice-time">${clock(C.secs)}</span>` : C.rec === "starting" ? "Abrindo o microfone…" : "Toque no microfone e fale"}</div>
            <p class="voice-hint">${on ? "Toque de novo quando terminar." : "Ex.: “Sofá cinza, dois mil reais. TV Samsung de 55 polegadas, três mil.”"}</p>
          </div>
          ${C.error ? `<div class="formerr cat-err">${esc(C.error)}</div>` : ""}
          <p class="voice-note">${useAi ? "" : "Sem IA, o app separa pelas vírgulas. "}Até 2 minutos.${PREVIEW ? " Na prévia, o microfone não grava: entra um exemplo." : ""}</p>`;
        // 1.120.2 (o dono: "tirar o botão cancelar dessa parte em todos os apps"): só o Pronto; o X e o Voltar fecham
        foot.innerHTML = `<button type="button" class="btn primary" data-ct="done"${on ? "" : " disabled"}>${ic("check")}Pronto</button>`;
      } else if (C.step === "transcribing") {
        body.innerHTML = `<div class="ai-wait voice-wait"><span class="spin lg"></span><b>Transcrevendo…</b></div>`;
        foot.innerHTML = `<button type="button" class="btn" data-ct="stop">${ic("close")}Cancelar</button>`;
      } else if (C.step === "photo" || C.step === "ready") {
        const hasRoomPhotos = (D.roomById.get(C.room)?.photos || []).length > 0;
        body.innerHTML = `<div class="form">
          <p class="muted" style="margin:0">A IA lista os objetos da foto.</p>
          ${C.file ? `<div class="cat-photo"><img src="${esc(src(C.file, "photos"))}" alt="Foto escolhida" decoding="async" fetchpriority="high"></div>
              <div class="ct-acoes"><button type="button" class="btn sm" data-ct="change">${ic("image", "sm")}Trocar foto</button></div>`
            : `<div class="phs phs-grande">
                ${C.uploading ? `<div class="ph loading" style="aspect-ratio:4/3"><span class="spin lg"></span></div>` : `
                ${CAMERA ? `<button type="button" class="add" style="aspect-ratio:4/3" data-ct="camera">${ic("camera", "lg")}Tirar foto</button>` : ""}
                <button type="button" class="add" style="aspect-ratio:4/3" data-ct="upload">${ic(COARSE ? "image" : "upload", "lg")}Escolher fotos</button>
                ${hasRoomPhotos ? `<button type="button" class="add" style="aspect-ratio:4/3" data-ct="roomphoto">${ic("images", "lg")}Foto do cômodo</button>` : ""}`}
              </div>`}
          ${/* 1.138.0 (o dono: a Zona embaixo do Cômodo, "e claro, deve ter opção de retrair"): um campo embaixo do outro; a Zona,
            filho do .form, fecha pelo título como os outros (o iconesCampos) */ ""}
          ${roomField(C.room, ["", "A IA escolhe"])}
          ${zonesUse ? `<div class="field"><label for="c-zone">Zona</label><input id="c-zone" class="input" data-ct-in="zone" data-sug="c-zones" value="${esc(C.zone)}" placeholder="Deixe vazio para a IA sugerir" autocomplete="off">
            <datalist id="c-zones">${zonesOf(C.room).map((z) => `<option value="${esc(z)}">`).join("")}</datalist></div>` : ""}
          <div class="field"><label for="c-hint">Dica para a IA</label><textarea id="c-hint" class="input grow" rows="1" data-ct-in="hint" maxlength="300" placeholder="Ex.: são taças de cristal; o vaso é de cerâmica" autocomplete="off">${esc(C.hint)}</textarea></div>
        </div>`;
        foot.innerHTML = `<button type="button" class="btn primary" data-ct="read"${C.file ? "" : " disabled"}>${ic("scan")}Catalogar</button>`;
      } else if (C.step === "reading") {
        body.innerHTML = C.voice ? `${heardBox()}<div class="ai-wait voice-wait"><span class="spin lg"></span><b>Separando os itens…</b></div>`
          : `<div class="cat-photo"><img src="${esc(src(C.file, "photos"))}" alt="" decoding="async" fetchpriority="high"><div class="scan"></div></div>
          <div class="ai-wait"><b>Lendo a foto…</b><span>Pode levar até um minuto.</span></div>`;
        foot.innerHTML = `<button type="button" class="btn" data-ct="stop">${ic("close")}${C.voice ? "Cancelar" : "Cancelar leitura"}</button>`;
      } else if (C.step === "error") {
        body.innerHTML = `${C.voice ? heardBox() : `<div class="cat-photo"><img src="${esc(src(C.file, "thumbs"))}" alt="" class="cat-prev" loading="lazy" decoding="async"></div>`}
          <div class="formerr cat-err">${esc(C.error)}</div>
          ${C.raw ? `<details class="ia-cru"><summary class="muted">Ver resposta da IA</summary><pre>${esc(C.raw)}</pre></details>` : ""}`;
        foot.innerHTML = `<button type="button" class="btn" data-ct="back">${ic(C.voice ? "mic" : "back", "sm")}${C.voice ? "Falar de novo" : "Voltar"}</button><button type="button" class="btn primary" data-ct="read">${ic("refresh")}Tentar de novo</button>`;
      } else if (C.step === "review") {
        const on = C.results.filter((r) => r.on).length;
        const all = shared(), each = perItem();
        const zl = [...new Set(C.results.map((r) => r.room).filter(Boolean))]; // uma lista de zonas para cada cômodo
        body.innerHTML = `${C.voice ? heardBox() : ""}<div class="cat-topo">
            ${C.file ? `<img src="${esc(src(C.file))}" alt="" width="72" height="72" loading="lazy" decoding="async">` : ""}
            <b>${C.results.length ? plural(C.results.length, "item encontrado", "itens encontrados") : "Nenhum item encontrado"}</b></div>
          ${C.results.length ? `<div class="form cat-form">${reviewRoom()}</div>` : ""}
          ${C.note ? `<p class="inote no-topo">${ic("info")}<span>${esc(C.note)}</span></p>` : ""}
          ${C.example ? `<p class="inote no-topo">${ic("info")}<span>Exemplo simulado da prévia.</span></p>` : ""}
          ${C.results.length ? `${zonesUse ? zl.map((rid, k) => `<datalist id="cr-zones-${k}">${zonesOf(rid).map((z) => `<option value="${esc(z)}">`).join("")}</datalist>`).join("") : ""}<ul class="found">${C.results.map((r, i) => `<li class="${r.on ? "" : "off"}">
            <label class="nfce-ck"><input type="checkbox" class="fcheck nfce-chk" data-ri="${i}" data-rf="on"${r.on ? " checked" : ""} aria-label="Adicionar ${esc(r.name)}"><span class="pk" aria-hidden="true">${ic("check", "sm")}</span></label>
            <div class="fbody">
              <div class="frow"><textarea class="input grow fname" rows="1" data-ri="${i}" data-rf="name" aria-label="Nome" data-size="cat-nome">${esc(r.name)}</textarea>
                <input class="input" data-ri="${i}" data-rf="qty" value="${esc(r.qty)}" aria-label="Quantidade">
                <div class="money"><input class="input" data-ri="${i}" data-rf="value" value="${esc(moneyInput(r.value))}" inputmode="decimal" aria-label="Valor total"></div></div>
              <div class="frow2">${each ? `<select class="select${r.room ? "" : " need"}" data-ri="${i}" data-rf="room" aria-label="Cômodo">${roomOpts(r.room || "", r.room ? null : ["", "Qual cômodo?"])}</select>` : ""}
                <select class="select" data-ri="${i}" data-rf="cat" aria-label="Categoria">${catsCasa(r.cat).map(([k, v]) => `<option value="${k}"${k === r.cat ? " selected" : ""}>${esc(v)}</option>`).join("")}</select>
                ${zonesUse ? `<input class="input" data-ri="${i}" data-rf="zone" value="${esc(r.zone)}"${r.room ? ` data-sug="cr-zones-${zl.indexOf(r.room)}"` : ""} placeholder="Zona" aria-label="Zona" autocomplete="off">` : ""}</div>
              ${r.details ? `<p class="fdet">${esc(r.details)}</p>` : ""}
              ${r.existing || r.confidence === "baixa" ? `<div class="fflag">${r.existing ? `<span class="pill warn">Parece já cadastrado: ${esc(r.existing)}</span>` : ""}${r.confidence === "baixa" ? `<span class="pill">IA pouco segura, confira</span>` : ""}</div>` : ""}
            </div></li>`).join("")}</ul>
          ${!C.file || !house(all) || (D.roomById.get(all)?.photos || []).some((p) => p.file === C.file) ? "" : `<div class="form cat-opcoes">${campoOpcoes(`<label class="id-opt"><span><b>Guardar esta foto</b><small>Nas fotos de ${esc(roomName(all))}.</small></span><span class="switch"><input type="checkbox" role="switch" switch data-ct-in="keep"${C.keep ? " checked" : ""}><span class="track" aria-hidden="true"></span></span></label>`)}</div>`}`
          : `<p class="muted">${C.voice ? "Não achei itens no que você falou." : "Nenhum objeto encontrado. Tente uma foto mais próxima ou uma dica."}</p>`}`;
        // 1.195.0 (o dono: "tirar esse botão de dentro do catalogar itens com IA"): na revisão do Catalogar com itens, só Adicionar e abrir outro e Adicionar
        // 1.216.0: sem nada para adicionar, só o que resolve: falar de novo ou escolher outra foto
        foot.innerHTML = !C.results.length ? `<button type="button" class="btn primary" data-ct="back">${C.voice ? `${ic("mic")}Falar de novo` : `${ic("image")}Outra foto`}</button>`
          : `${C.voice ? `<button type="button" class="btn so-ic" data-ct="back" aria-label="Falar de novo" title="Falar de novo">${ic("mic", "sm")}</button>` : ""}
          <button type="button" class="btn outro" data-ct="outro"${on ? "" : " disabled"}>${ic("plus")}Adicionar e abrir outro</button>
          <button type="button" class="btn primary" data-ct="add"${on ? "" : " disabled"}>${ic("plus")}${on > 1 ? `Adicionar ${on} itens` : on === 1 ? "Adicionar 1 item" : "Adicionar"}</button>`;
      }
      // 1.134.0 (o dono, com o print do Catalogar itens com IA: "opção para abrir tudo e fechar tudo"): o corpo é desenhado
      // depois de a janela abrir, então os campos ganham aqui o ícone e o fecha-e-abre (e, com dois ou mais, o Abrir tudo)
      iconesCampos(body);
      dobrarCampos(dlg);
      ovSync();
    }
    const setFile = async (files) => {
      const f = imageFiles(files)[0];
      if (!f) { if ((files || []).length) toast("Escolha uma foto em JPG ou PNG.", { error: true }); return; }
      C.uploading = true; C.file = null; C.step = "photo"; render();
      try { C.file = await uploadPhoto(f); C.step = "ready"; } catch (e) { fail(e); }
      finally { C.uploading = false; if (document.contains(dlg)) render(); }
    };
    if (!voice) wireDrop(entry, body, setFile);
    async function startRec() {
      if (rec) return;
      C.error = null; C.rec = "starting"; C.secs = 0; C.level = 0; render();
      const r = new (window.INV_RECORDER || Recorder)((lvl) => { C.level = lvl; });
      rec = r;
      try { await r.start(); }
      catch (err) { r.cancel(); if (rec === r) rec = null; C.rec = "off"; C.error = micError(err); if (document.contains(dlg)) render(); return; }
      if (rec !== r || !document.contains(dlg) || C.step !== "voice") { r.cancel(); return; }
      C.rec = "on"; render();
      clearInterval(recTimer);
      recTimer = setInterval(() => { // só o anel e o relógio mudam: a tela não é redesenhada a cada volta
        if (rec !== r) { clearInterval(recTimer); return; }
        C.secs = r.seconds();
        $(".voice-mic", dlg)?.style.setProperty("--lvl", C.level.toFixed(2));
        const t = $(".voice-time", dlg);
        if (t) t.textContent = clock(C.secs);
        if (C.secs >= VOICE_MAX_S) finishRec();
      }, 120);
    }
    async function finishRec() {
      const r = rec;
      if (!r) return;
      clearInterval(recTimer); rec = null;
      const pcm = r.stop();
      C.rec = "off";
      if (pcm.length < VOICE_RATE * 0.4) { C.error = "Não ouvi nada. Toque no microfone e fale."; render(); return; }
      const my = ++C.token;
      C.step = "transcribing"; C.error = null; render();
      try {
        const res = await API.raw("POST", "api/voice", pcm);
        if (my !== C.token) return;
        C.heard = res.text || "";
        await readSpoken(my);
      } catch (e) {
        if (my !== C.token) return;
        C.step = "voice"; C.error = e.message;
        if (document.contains(dlg)) render();
      }
    }
    const pickRoom = (r, res) => [r.room, res.room, C.room].find((x) => x && house(x)) || "";
    // 1.226.0: a zona da tela de onde o Falar abriu é só do item que fica no cômodo dela
    const falado = (r, room) => ({ ...r, room, zone: zonesUse ? r.zone || (room && room === C.room ? C.zone : "") : "" });
    async function readSpoken(my = ++C.token) {
      C.note = "";
      if (!useAi) {
        C.results = splitSpoken(C.heard).map((r) => falado(r, C.room));
        C.note = "Sem IA: separado pelas vírgulas. Confira nomes e valores.";
        C.step = "review"; render();
        return;
      }
      C.step = "reading"; C.error = null; C.raw = ""; render();
      try {
        const res = await API.post("api/ai/text", { text: C.heard, room: C.room });
        if (my !== C.token) return;
        C.results = (res.items || []).map((r) => ({ ...falado(r, pickRoom(r, res)), on: !r.existing }));
        C.step = "review";
      } catch (e) {
        if (my !== C.token) return;
        C.step = "error"; C.error = e.message; C.raw = (e.data && e.data.raw) || "";
      }
      if (document.contains(dlg)) render();
    }
    async function read() {
      if (C.voice) { if (C.heard) readSpoken(); return; }
      if (!C.file) return;
      const my = ++C.token;
      C.step = "reading"; C.error = null; C.raw = ""; render();
      try {
        const res = await API.post("api/ai/identify", { file: C.file, mode: "multi", room: C.room, hint: C.hint });
        if (my !== C.token) return;
        C.entity = res.entity || "";
        C.example = !!res.example;
        C.results = (res.items || []).map((r) => ({ ...r, room: pickRoom(r, res), zone: zonesUse ? C.zone || r.zone || "" : "", on: !r.existing }));
        C.step = "review";
      } catch (e) {
        if (my !== C.token) return;
        C.step = "error"; C.error = e.message; C.raw = (e.data && e.data.raw) || "";
      }
      if (document.contains(dlg)) render();
    }
    async function add(outro = false) {
      const chosen = C.results.filter((r) => r.on);
      if (!chosen.length || C.busy) return;
      const bad = chosen.find((r) => !String(r.name).trim() || Number.isNaN(parseMoney(r.value)));
      if (bad) { toast(!String(bad.name).trim() ? "Um dos itens está sem nome." : `Valor inválido em ${bad.name}.`, { error: true }); return; }
      const lost = chosen.find((r) => !house(r.room));
      if (lost) {
        toast(perItem() ? `Escolha o cômodo de ${String(lost.name).trim()}.` : "Escolha o cômodo.", { error: true });
        $(perItem() ? `[data-ri="${C.results.indexOf(lost)}"][data-rf="room"]` : "#c-room", dlg)?.focus();
        return;
      }
      const one = new Set(chosen.map((r) => r.room)).size === 1 ? chosen[0].room : "";
      C.busy = true;
      const btn = $(outro ? '[data-ct="outro"]' : '[data-ct="add"]', dlg);
      btn.disabled = true; btn.innerHTML = `<span class="spin"></span>Adicionando`;
      try {
        const res = await API.post("api/items/batch", {
          items: chosen.map((r) => ({ room: r.room, zone: zonesUse ? (r.zone || "").trim() : "", name: String(r.name).trim(), details: r.details || "", cat: r.cat, qty: String(r.qty || "1").trim() || "1", value: parseMoney(r.value), photos: C.file ? [C.file] : [], source: C.voice ? "voz" : "ia" })),
          roomPhoto: C.file && C.keep && one ? { room: one, file: C.file, label: (C.hint || chosen.slice(0, 3).map((r) => String(r.name).trim()).join(", ")).slice(0, 160) } : null,
        });
        setRev(res.rev);
        res.items.forEach(upsertItem);
        if (res.rooms) S.rooms = res.rooms;
        derive();
        C.results = [];
        if (outro) {
          // a janela fica, de novo na foto (ou no Falar), com o mesmo cômodo e a mesma zona
          C.busy = false; C.file = null; C.hint = ""; C.heard = ""; C.raw = ""; C.error = null; C.note = ""; C.keep = true;
          C.step = C.voice ? "voice" : "photo"; C.rec = "off";
          refreshAll();
          if (document.contains(dlg)) render();
          toast("Adicionado. Pode adicionar o próximo.");
          return;
        }
        requestClose(entry, { force: true });
        refreshAll();
        const n = plural(res.items.length, "item adicionado", "itens adicionados");
        if (one) toast(`${n} em ${roomName(one)}`, { action: "Ver", onAction: () => nav(`#/c/${encodeURIComponent(one)}`) });
        else toast(`${n} em ${new Set(chosen.map((r) => r.room)).size} cômodos`);
      } catch (e) { fail(e); C.busy = false; if (document.contains(dlg)) render(); }
    }
    dlg.addEventListener("click", async (e) => {
      const pk = e.target.closest("[data-ct-pick]");
      if (pk) {
        const s = $("#c-room", dlg);
        if (s && s.value !== pk.dataset.ctPick) { s.value = pk.dataset.ctPick; s.dispatchEvent(new Event("change", { bubbles: true })); }
        return;
      }
      const b = e.target.closest("[data-ct]");
      if (!b) return;
      const act = b.dataset.ct;
      if (act === "cancel") requestClose(entry);
      else if (act === "mic") { if (C.rec === "on") finishRec(); else if (C.rec === "off") startRec(); }
      else if (act === "done") finishRec();
      else if (act === "upload") pickFiles(setFile, { multiple: false });
      else if (act === "camera") camera(setFile, { title: "Catalogar itens" });
      else if (act === "change") { C.file = null; C.step = "photo"; render(); }
      else if (act === "roomphoto") { const [f] = await roomPhotoPicker(C.room); if (f) { C.file = f; C.keep = false; C.step = "ready"; render(); } }
      else if (act === "read") read();
      else if (act === "stop" || act === "back") {
        C.token++;
        if (C.voice) { stopRec(); C.step = "voice"; C.rec = "off"; C.results = []; C.error = null; render(); if (act === "back") startRec(); }
        else { C.step = C.file ? "ready" : "photo"; render(); }
      }
      else if (act === "add") add();
      else if (act === "outro") add(true);
    });
    dlg.addEventListener("input", (e) => {
      const t = e.target;
      if (t.dataset.ctIn === "zone") C.zone = t.value;
      else if (t.dataset.ctIn === "hint") C.hint = t.value;
      else if (t.dataset.ri != null && t.dataset.rf !== "on") C.results[+t.dataset.ri][t.dataset.rf] = t.value;
    });
    dlg.addEventListener("change", (e) => {
      const t = e.target;
      if (t.dataset.ctIn === "room") {
        if (C.step === "review") { if (house(t.value)) C.results.forEach((r) => { r.room = t.value; }); } // o de todos
        else C.room = t.value;
        render();
      }
      else if (t.dataset.rf === "room") { C.results[+t.dataset.ri].room = t.value; render(); }
      else if (t.dataset.ctIn === "keep") C.keep = t.checked;
      else if (t.dataset.rf === "on") { C.results[+t.dataset.ri].on = t.checked; render(); }
      else if (t.dataset.rf === "cat") C.results[+t.dataset.ri].cat = t.value;
    });
    dlg.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.isComposing && e.keyCode !== 229 && e.target.dataset.ctIn === "hint" && C.file) { e.preventDefault(); read(); } });
    render();
    if (voice) startRec();
  }

  // ------------------------------------------------------------------ visualizador de fotos
  function openViewer({ photos, index = 0, roomId = null }) {
    let i = Math.max(0, Math.min(index, photos.length - 1));
    const entry = openDialog({ cls: "viewer", label: "Foto", html: `<div class="vwrap"></div>` });
    const wrap = $(".vwrap", entry.dlg);
    const render = () => {
      const p = photos[i];
      const its = D.photoItems.get(p.file) || [];
      const room = roomId ? D.roomById.get(roomId) : null;
      const isCover = room && (room.cover || 0) === i;
      wrap.innerHTML = `
        <div class="vtop"><span class="cap">${esc(p.label || (room ? room.name : "Foto"))}</span>${photos.length > 1 ? `<span class="pos">${i + 1} de ${photos.length}</span>` : ""}
          ${PREVIEW ? "" : `<a class="btn icon" href="${esc(src(p.file, "photos"))}" target="_blank" rel="noopener" aria-label="Abrir em tamanho original">${ic("download")}</a>`}
          <button type="button" class="btn icon" data-v="close" tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <div class="vimg"><img src="${esc(src(p.file, "photos"))}" alt="${esc(p.label || "")}" decoding="async" fetchpriority="high" draggable="false">
          ${photos.length > 1 ? `<button type="button" class="btn icon vnav prev" data-v="prev" aria-label="Foto anterior">${ic("back")}</button><button type="button" class="btn icon vnav next" data-v="next" aria-label="Próxima foto">${ic("chev")}</button>` : ""}</div>
        <div class="vside">
          ${room ? `<div class="field"><label for="v-label">Legenda</label><input id="v-label" class="input" data-v-label value="${esc(p.label || "")}" placeholder="Ex.: Estante do lado da janela"></div>` : ""}
          <div><h3>${its.length ? plural(its.length, "item nesta foto", "itens nesta foto") : "Nenhum item usa esta foto"}</h3>
            ${its.length ? `<ul class="vlist">${its.map((it) => `<li><a href="#/i/${encodeURIComponent(it.id)}" data-v="item"><span>${esc(it.name)}</span><span class="v">${money(vl(it))}</span></a></li>`).join("")}</ul>` : ""}</div>
          ${room ? `<div class="vacts">
            <button type="button" class="btn primary" data-v="additem">${ic("plus")}Adicionar item com esta foto</button>
            ${aiOn() ? `<button type="button" class="btn" data-v="catalog">${ic("scan")}Catalogar esta foto com IA</button>` : ""}
            <button type="button" class="btn" data-v="cover"${isCover ? " disabled" : ""}>${ic("image")}${isCover ? "Capa do cômodo" : "Usar como capa do cômodo"}</button>
            <button type="button" class="btn danger" data-v="remove">${ic("trash")}Tirar do cômodo</button></div>` : ""}
        </div>`;
    };
    const step = (d) => { if (photos.length > 1) { i = (i + d + photos.length) % photos.length; render(); } };
    // 1.216.0: base, o updatedAt das fotos que estão na tela: se o cômodo mudou em outro aparelho, o servidor recusa e aparecem as de agora
    let base = (D.roomById.get(roomId) || {}).updatedAt || "";
    const usar = (room) => { upsertRoom(room); derive(); refreshAll(); base = room.updatedAt || ""; return room; };
    const saveRoomPhotos = async (patch) => {
      try { const res = await API.put(`api/rooms/${encodeURIComponent(roomId)}`, { ...patch, _base: base }); setRev(res.rev); return usar(res.room); }
      catch (e) {
        const atual = e.status === 409 && e.data && e.data.room;
        if (atual) { photos = usar(atual).photos || []; i = Math.max(0, Math.min(i, photos.length - 1)); if (photos.length) render(); else requestClose(entry, { force: true }); }
        fail(atual ? "Este cômodo foi alterado em outro aparelho. Confira as fotos e tente de novo." : e);
        return null;
      }
    };
    entry.dlg.addEventListener("click", async (e) => {
      const b = e.target.closest("[data-v]");
      if (!b) return;
      const act = b.dataset.v;
      const p = photos[i];
      if (act === "close") requestClose(entry, { force: true });
      else if (act === "prev") step(-1);
      else if (act === "next") step(1);
      else if (act === "item") { e.preventDefault(); const href = b.getAttribute("href"); finalizeThen(entry, () => nav(href)); }
      else if (act === "additem") finalizeThen(entry, () => openEditor({ room: roomId, photos: [p.file] }));
      else if (act === "catalog") finalizeThen(entry, () => openCatalog({ room: roomId, file: p.file }));
      else if (act === "cover") { const r = await saveRoomPhotos({ cover: i }); if (r) { render(); toast("Capa do cômodo atualizada"); } }
      else if (act === "remove") {
        const ok = await confirmBox({ title: "Tirar a foto do cômodo?", body: "Os itens que usam esta foto continuam com ela.", ok: "Tirar do cômodo", danger: true });
        if (!ok) return;
        const room = D.roomById.get(roomId);
        const list = (room.photos || []).filter((_, k) => k !== i);
        const cover = room.cover || 0;
        const r = await saveRoomPhotos({ photos: list, cover: Math.min(i < cover ? cover - 1 : i === cover ? 0 : cover, Math.max(0, list.length - 1)) });
        if (r) { photos = r.photos; if (!photos.length) { requestClose(entry, { force: true }); return; } i = Math.min(i, photos.length - 1); render(); toast("Foto retirada do cômodo"); }
      }
    });
    entry.dlg.addEventListener("change", async (e) => {
      if (!e.target.matches("[data-v-label]")) return;
      const room = D.roomById.get(roomId);
      const list = (room.photos || []).map((p, k) => (k === i ? { ...p, label: e.target.value.trim() } : p));
      const r = await saveRoomPhotos({ photos: list });
      if (r) { photos = r.photos; toast("Legenda salva"); }
    });
    entry.dlg.addEventListener("keydown", (e) => {
      if (e.target.matches("input")) return;
      if (e.key === "ArrowLeft") step(-1);
      if (e.key === "ArrowRight") step(1);
    });
    let sx = null;
    entry.dlg.addEventListener("pointerdown", (e) => { if (e.target.closest(".vimg")) sx = e.clientX; });
    entry.dlg.addEventListener("pointerup", (e) => { if (sx != null) { const dx = e.clientX - sx; if (Math.abs(dx) > 50) step(dx < 0 ? 1 : -1); sx = null; } });
    render();
  }
  /* 1.211.0 (o dono, com o print da Nota fiscal: "Voltar aqui não deve sair da aplicação e sim voltar no app"): a janela
     que o Adicionar abre ficava com uma entrada nova no histórico, posta depois do voltar do Adicionar, sem um toque; o
     Chrome pula essa entrada, e o Voltar saía do app. Aqui a janela de baixo sai sem voltar no histórico, e a nova herda a
     entrada dela (o openDialog troca em vez de pôr). Se fn não abrir uma janela, a entrada que sobrou sai. */
  function finalizeTroca(entry, fn) {
    if (!(entry.pushed && !entry.jaSaiu && stack[stack.length - 1] === entry && history.state && history.state.invModal === stack.length)) { finalizeThen(entry, fn); return; }
    entry.closing = true;
    entry.pushed = false;
    finalize(entry);
    herdar = true;
    try { fn(); } finally {
      if (herdar) { herdar = false; ignorePops++; history.back(); }
    }
  }
  function finalizeThen(entry, fn) {
    // fecha a janela já (sem esperar o voltar do histórico) e segue
    entry.closing = true;
    if (entry.pushed && !entry.jaSaiu && history.state && history.state.invModal) {
      entry.awaitingPop = true;
      let ran = false;
      const done = () => { if (ran) return; ran = true; window.removeEventListener("popstate", done); setTimeout(fn, 0); };
      window.addEventListener("popstate", done);
      history.back();
      setTimeout(() => { if (stack.includes(entry)) finalize(entry); done(); }, 700);
    } else { finalize(entry); fn(); }
  }

  // ------------------------------------------------------------------ cômodos
  const suggestCode = (name) => norm(name).replace(/[^a-z0-9]/g, "").slice(0, 3).toUpperCase();
  function openRoomNew() {
    const entry = openDialog({
      cls: "modal narrow", label: "Novo cômodo",
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("rooms", `Novo cômodo`)}</h2><button class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <form class="dlg-b" data-rn><div class="form">
          <div class="field"><label for="rn-name">Nome</label><textarea id="rn-name" class="input grow" rows="1" name="name" aria-required="true" maxlength="60" placeholder="Ex.: Garagem" autocomplete="off"></textarea></div>
          <div class="field"><label for="rn-code">Código</label><input id="rn-code" class="input" name="code" maxlength="4" style="text-transform:uppercase" autocomplete="off">
            <p class="help">De 1 a 4 letras. Vira o começo do código dos itens, como GAR-001.</p></div>
          ${campoCor("rn-cor", corLivreRoom())}
          <div class="formerr" data-err hidden></div>
        </div></form>
        <div class="dlg-f"><button type="button" class="btn outro" data-outro>${ic("plus")}Adicionar e abrir outro</button><button class="btn primary" data-ok>${ic("plus")}Adicionar</button></div></div>`,
    });
    const form = $("[data-rn]", entry.dlg);
    let touched = false;
    form.name.addEventListener("input", () => { if (!touched) form.code.value = suggestCode(form.name.value); });
    form.code.addEventListener("input", () => { touched = true; });
    form.addEventListener("keydown", (e) => { if (e.key === "Enter" && e.target.matches("input") && !e.isComposing) { e.preventDefault(); go(); } }); // Enter cria, em qualquer campo
    cursorNo(form.name);
    // 1.179.0: o outro cria o cômodo e deixa a janela limpa para o próximo (sem entrada nova no histórico)
    const go = async (outro = false) => {
      const name = form.name.value.trim();
      const err = $("[data-err]", entry.dlg);
      if (!name) { err.hidden = false; err.textContent = "Dê um nome ao cômodo."; recusar(form.name); return; }
      try {
        const cor = (form.querySelector("input[name=cor]:checked") || {}).value || "";
        const res = await API.post("api/rooms", { name, code: form.code.value.trim() || suggestCode(name), ...(cor ? { cor } : {}) });
        setRev(res.rev); S.rooms = res.rooms; derive();
        if (outro) {
          refreshAll();
          form.name.value = ""; form.code.value = ""; touched = false; err.hidden = true;
          const livre = form.querySelector(`input[name=cor][value="${corLivreRoom()}"]`); // o próximo com a próxima cor livre
          if (livre) livre.checked = true;
          guardaCampos(entry); // a janela limpa, com a cor nova, é o começo do próximo
          janelaAdicionou(res.room.name, res.room.id);
          toast("Adicionado. Pode adicionar o próximo.");
          return;
        }
        finalizeThen(entry, () => { nav(`#/c/${encodeURIComponent(res.room.id)}`); toast(`${res.room.name} criado`); });
      } catch (e) { err.hidden = false; err.textContent = e.message; }
    };
    form.addEventListener("submit", (e) => { e.preventDefault(); go(); });
    guardaCampos(entry); // 1.226.4: «Salvar as mudanças?»
    entry.dlg.addEventListener("click", (e) => { if (e.target.closest("[data-x]")) requestClose(entry); if (e.target.closest("[data-ok]")) go(); if (e.target.closest("[data-outro]")) go(true); });
  }

  function openRoomEdit(id) {
    const r = D.roomById.get(id);
    if (!r) return;
    // base e fotos (1.216.0): o updatedAt de quando abriu (o servidor recusa se o cômodo mudou em outro aparelho) e se a pessoa
    // mexeu nas fotos: sem mexer, elas não vão no pedido
    const R = { name: r.name, code: r.code, cor: corRoom(id), photos: (r.photos || []).map((p) => ({ ...p })), cover: r.cover || 0, dirty: false, uploading: 0, base: r.updatedAt || "", fotos: false };
    const mexeu = () => { R.dirty = R.fotos = true; };
    const count = (D.byRoom.get(id) || []).length;
    const entry = openDialog({
      cls: "modal", label: "Editar cômodo",
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("rooms", `Editar cômodo`)}</h2><button class="btn ghost icon" data-re="cancel" tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <form class="dlg-b drop" data-re-form><div class="form">
          ${/* 1.191.0 (o dono: "botão escolher fotos daqui deixa do lado do campo código"): o Escolher fotos (e o Tirar foto) na
            linha do Nome e do Código */ ""}
          <div class="row2 re-linha">
            <div class="field"><label for="re-name">Nome</label><textarea id="re-name" class="input grow" rows="1" name="name" aria-required="true" maxlength="60">${esc(R.name)}</textarea></div>
            <div class="field"><label for="re-code">Código</label><input id="re-code" class="input" name="code" maxlength="4" value="${esc(R.code)}" style="text-transform:uppercase"></div>
            <div class="re-fotos">${CAMERA ? `<button type="button" class="btn" data-re="camera">${ic("camera")}Tirar foto</button>` : ""}<button type="button" class="btn" data-re="upload">${ic(COARSE ? "image" : "upload")}Escolher fotos</button></div>
          </div>
          ${campoCor("re-cor", R.cor)}
          <div class="field"><span class="lbl">Fotos do cômodo</span><div data-slot="rphotos"></div></div>
          <div class="formerr" data-err hidden></div>
        </div></form>
        <div class="dlg-f"><button type="button" class="btn danger so-ic" data-re="delete" aria-label="Apagar cômodo" title="${count ? `Mova ou apague os ${count} itens antes` : "Apagar cômodo"}">${ic("trash")}</button><button type="button" class="btn primary" data-re="save">${ic("check")}Salvar</button></div></div>`,
      guard: guardaPor(() => R.dirty, () => save()),
    });
    const dlg = entry.dlg;
    const form = $("[data-re-form]", dlg);
    cursorNo(form.name); // 1.215.0
    const renderPhotos = () => {
      $('[data-slot="rphotos"]', dlg).innerHTML = `<ul class="opts">${R.photos.map((p, i) => `<li class="rph" data-ordem="${i}">
          <img src="${esc(src(p.file))}" alt="" loading="lazy" decoding="async">
          <textarea class="input grow" rows="1" data-re-label="${i}" placeholder="Legenda" aria-label="Legenda da foto" data-size="legenda">${esc(p.label || "")}</textarea>
          <button type="button" class="chip" data-re="cover" data-i="${i}" aria-pressed="${R.cover === i}">${ic("image", "sm")}${R.cover === i ? "Capa" : "Usar como capa"}</button>
          ${R.photos.length > 1 ? alca("foto", p.label || `foto ${i + 1}`) : `<span class="grip-vazio"></span>`}
          <button type="button" class="btn sm icon danger" data-re="rm" data-i="${i}" tabindex="-1" aria-label="Apagar foto">${ic("trash", "sm")}</button></li>`).join("")}</ul>
        ${R.uploading ? `<p class="rph-add muted rph-env"><span class="spin sm"></span> Enviando ${R.uploading} foto(s)…</p>` : ""}`;
    };
    const addFiles = async (files) => {
      const all = [...(files || [])];
      files = imageFiles(all);
      if (files.length < all.length) toast(all.length === 1 ? "Escolha uma foto em JPG ou PNG." : `${plural(all.length - files.length, "arquivo não é imagem e ficou", "arquivos não são imagens e ficaram")} de fora.`, { error: true });
      if (!files.length) return;
      R.uploading += files.length; mexeu(); renderPhotos();
      for (const f of files) {
        try { R.photos.push({ file: await uploadPhoto(f), label: "" }); } catch (e) { fail(e); }
        finally { R.uploading -= 1; if (document.contains(dlg)) renderPhotos(); }
      }
    };
    wireDrop(entry, form, addFiles);
    renderPhotos();
    form.addEventListener("input", (e) => {
      R.dirty = true;
      if (e.target.dataset.reLabel != null) { R.photos[+e.target.dataset.reLabel].label = e.target.value; R.fotos = true; }
      else if (e.target.name) R[e.target.name] = e.target.value;
    });
    const save = async () => {
      const err = $("[data-err]", dlg);
      if (!R.name.trim()) { err.hidden = false; err.textContent = "Dê um nome ao cômodo."; recusar($("#re-name", dlg)); return; }
      if (R.uploading) { toast("Espere as fotos terminarem de enviar."); return; }
      try {
        const res = await API.put(`api/rooms/${encodeURIComponent(id)}`, { name: R.name.trim(), code: R.code.trim().toUpperCase(), ...(R.cor ? { cor: R.cor } : {}), ...(R.fotos ? { photos: R.photos, cover: R.cover } : {}), _base: R.base });
        setRev(res.rev); upsertRoom(res.room); derive(); R.dirty = false;
        requestClose(entry, { force: true }); refreshAll(); toast("Cômodo salvo");
      } catch (e) {
        err.hidden = false; err.textContent = e.message;
        const atual = e.status === 409 && e.data && e.data.room;
        if (!atual) return;
        entry.conflict = atual;
        err.insertAdjacentHTML("beforeend", `<div class="err-acoes">
          <button type="button" class="btn sm" data-re="theirs">${ic("refresh", "sm")}Carregar a versão atual</button>
          <button type="button" class="btn sm" data-re="mine">${ic("check", "sm")}Salvar a minha mesmo assim</button></div>`);
        err.scrollIntoView({ block: "nearest" });
      }
    };
    form.addEventListener("submit", (e) => { e.preventDefault(); save(); });
    // 1.132.0: a ordem das fotos pela alça (o evento `arrastou` do `arrastar`); a capa vai junto com a foto dela
    dlg.addEventListener("arrastou", (e) => {
      const { grupo, de, para, teclado } = e.detail;
      if (grupo !== "foto" || !R.photos[de] || !R.photos[para]) return;
      const capa = R.photos[R.cover];
      moverEm(R.photos, de, para);
      R.cover = Math.max(0, R.photos.indexOf(capa)); mexeu(); renderPhotos();
      if (teclado) $(`.rph[data-ordem="${para}"] .grip`, dlg)?.focus();
    });
    dlg.addEventListener("click", async (e) => {
      const b = e.target.closest("[data-re]");
      if (!b) return;
      const act = b.dataset.re, i = +b.dataset.i;
      if (act === "cancel") requestClose(entry);
      else if (act === "save") save();
      else if (act === "upload") pickFiles(addFiles);
      else if (act === "camera") camera(addFiles, { max: 12, title: "Fotos do cômodo" });
      else if (act === "cover") { R.cover = i; mexeu(); renderPhotos(); }
      else if (act === "rm") { R.photos.splice(i, 1); if (R.cover >= R.photos.length) R.cover = 0; else if (R.cover > i) R.cover -= 1; mexeu(); renderPhotos(); }
      // 1.216.0: o cômodo mudou em outro aparelho enquanto a janela estava aberta
      else if (act === "theirs" || act === "mine") {
        const atual = entry.conflict;
        upsertRoom(atual); derive(); refreshAll();
        R.base = atual.updatedAt || "";
        $("[data-err]", dlg).hidden = true;
        if (act === "mine") { save(); return; }
        finalizeTroca(entry, () => openRoomEdit(id));
      }
      else if (act === "delete") {
        if (count) { toast(`Mova ou apague os ${count} itens de ${r.name} antes de apagar o cômodo.`, { error: true }); return; }
        const ok = await confirmBox({ title: `Apagar ${r.name}?`, ok: "Apagar cômodo", danger: true });
        if (!ok) return;
        try {
          const res = await API.del(`api/rooms/${encodeURIComponent(id)}`);
          setRev(res.rev); S.rooms = res.rooms; derive(); R.dirty = false;
          finalizeThen(entry, () => { nav("#/comodos"); toast("Cômodo apagado"); });
        } catch (er) { fail(er); }
      }
    });
  }

  // 1.132.0 (PADROES.md, «Mudar a ordem é arrastar e soltar»; o dono: "essa opção de subir e descer é muito ruim, nossos apps
  // tem o padrão de arrastar e soltar para que eu possa rapidamente trocar as ordens"): a alça (`alca`, o `.grip` com o
  // `data-arrasta` do grupo); a linha é o pai mais perto com o `data-ordem` (o índice na lista que se grava); as linhas do mesmo
  // grupo e do mesmo pai abrem espaço e, solta noutro lugar, a alça avisa pelo evento `arrastou` ({grupo, de, para, id}), que
  // sobe até quem grava. Pelo ponteiro (o dedo e o mouse), como o `_dragStart` do ResolvIA; com o foco na alça, as setas para
  // cima e para baixo andam uma posição (`teclado: true`).
  function alca(grupo, nome) {
    return `<button type="button" class="btn ghost icon sm grip" data-arrasta="${grupo}" tabindex="-1" aria-label="Arrastar ${esc(nome)}" title="Arrastar para mudar a ordem">${ic("grip", "sm")}</button>`;
  }
  const moverEm = (arr, de, para) => { const [x] = arr.splice(de, 1); arr.splice(para, 0, x); return arr; };
  const linhasDe = (linha, g) => [...linha.parentElement.children].filter((x) => x.hasAttribute("data-ordem") && x.querySelector(`.grip[data-arrasta="${g}"]`));
  const avisaArrastou = (grip, linha, alvo, teclado = false) => grip.dispatchEvent(new CustomEvent("arrastou", {
    bubbles: true, detail: { grupo: grip.dataset.arrasta, de: +linha.dataset.ordem, para: +alvo.dataset.ordem, id: linha.dataset.id || "", teclado } }));
  function rolante(el) {
    for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
      const o = getComputedStyle(p).overflowY;
      if ((o === "auto" || o === "scroll") && p.scrollHeight > p.clientHeight) return p;
    }
    return document.scrollingElement || document.documentElement;
  }
  function arrastar(ev, grip) {
    const linha = grip.closest("[data-ordem]");
    if (!linha || ev.button > 0) return;
    const linhas = linhasDe(linha, grip.dataset.arrasta), de = linhas.indexOf(linha);
    if (de < 0 || linhas.length < 2) return;
    ev.preventDefault();
    const sc = rolante(linha), doc = sc === (document.scrollingElement || document.documentElement), sc0 = sc.scrollTop;
    const rects = linhas.map((r) => r.getBoundingClientRect()), meios = rects.map((r) => r.top + r.height / 2 + sc0), cima = Math.min(...rects.map((r) => r.top)) - rects[de].top, baixo = Math.max(...rects.map((r) => r.bottom)) - rects[de].bottom;
    const passo = de + 1 < rects.length ? rects[de + 1].top - rects[de].top : rects[de].bottom - rects[de - 1].bottom; // o lugar da linha levada, que os outros abrem
    const st = { y: ev.clientY, ly: ev.clientY, alvo: de, raf: 0 };
    try { grip.setPointerCapture(ev.pointerId); } catch { /* sem captura */ }
    linha.classList.add("arrastando");
    linhas.forEach((r, i) => i !== de && r.classList.add("abrindo"));
    const pos = () => {
      const d = st.ly - st.y + (sc.scrollTop - sc0);
      linha.style.transform = `translateY(${Math.max(cima, Math.min(baixo, d))}px)`; // 1.223.0: não passa das pontas da lista: na borda, a janela crescia com ela e rolava sem parar
      let t = 0;
      for (let i = 0; i < linhas.length; i++) if (i !== de && meios[i] < meios[de] + d) t += 1;
      st.alvo = t;
      linhas.forEach((r, i) => {
        if (i === de) return;
        const vai = de < t && i > de && i <= t ? -1 : t < de && i >= t && i < de ? 1 : 0;
        r.style.transform = vai ? `translateY(${vai * passo}px)` : "";
      });
    };
    const rolar = () => { // perto da borda de cima ou de baixo, a tela (ou a janela) rola sozinha; 1.223.0: só para o lado em que a linha foi (pegar a que já está na borda não rola nada)
      const box = doc ? { top: 0, bottom: innerHeight } : sc.getBoundingClientRect(), alto = box.top + 70, fundo = box.bottom - 70;
      const dy = st.ly < Math.min(st.y, alto) ? -Math.ceil((alto - st.ly) / 6) : st.ly > Math.max(st.y, fundo) ? Math.ceil((st.ly - fundo) / 6) : 0;
      if (dy) { sc.scrollTop += dy; pos(); }
      st.raf = requestAnimationFrame(rolar);
    };
    st.raf = requestAnimationFrame(rolar);
    const mover = (e) => { st.ly = e.clientY; pos(); };
    const fim = () => {
      cancelAnimationFrame(st.raf);
      grip.removeEventListener("pointermove", mover); grip.removeEventListener("pointerup", fim); grip.removeEventListener("pointercancel", fim);
      linhas.forEach((r) => { r.style.transform = ""; r.classList.remove("arrastando", "abrindo"); });
      if (st.alvo !== de) avisaArrastou(grip, linha, linhas[st.alvo]);
    };
    grip.addEventListener("pointermove", mover); grip.addEventListener("pointerup", fim); grip.addEventListener("pointercancel", fim);
  }
  document.addEventListener("pointerdown", (ev) => {
    const g = ev.target && ev.target.closest && ev.target.closest(".grip[data-arrasta]");
    if (g) arrastar(ev, g);
  });
  // 1.216.0: na janela do navegador, antes do teclas.js: na alça, as setas mudam a ordem (nas linhas, elas andam pela lista)
  window.addEventListener("keydown", (ev) => {
    const g = ev.target && ev.target.closest && ev.target.closest(".grip[data-arrasta]");
    if (!g || (ev.key !== "ArrowUp" && ev.key !== "ArrowDown")) return;
    const linha = g.closest("[data-ordem]");
    if (!linha) return;
    const linhas = linhasDe(linha, g.dataset.arrasta), alvo = linhas[linhas.indexOf(linha) + (ev.key === "ArrowUp" ? -1 : 1)];
    ev.preventDefault(); ev.stopPropagation();
    if (alvo) avisaArrastou(g, linha, alvo, true);
  }, true);
  // os cômodos (Cômodos › Organizar): um movimento por vez (os seguidos entram na fila), pelo id da linha, e a linha movida fica
  // no mesmo lugar da tela
  let roomMoves = Promise.resolve();
  document.addEventListener("arrastou", (e) => {
    if (e.detail.grupo !== "comodo") return;
    const { id, de, para, teclado } = e.detail, passo = teclado ? Math.sign(para - de) : null;
    roomMoves = roomMoves.then(() => moveRoomNow(id, passo, para));
  });
  async function moveRoomNow(id, passo, para) {
    const ids = D.rooms.map((r) => r.id);
    const i = ids.indexOf(id), j = passo != null ? i + passo : para;
    if (i < 0 || j < 0 || j >= ids.length || i === j) return;
    moverEm(ids, i, j);
    const rowOf = () => $(`#view [data-room-row="${CSS.escape(id)}"]`);
    const before = rowOf()?.getBoundingClientRect().top;
    try {
      const res = await API.post("api/rooms/order", { ids }); setRev(res.rev); S.rooms = res.rooms; derive(); refreshAll();
      const row = rowOf();
      if (!row) return;
      if (passo != null && before != null) window.scrollBy(0, row.getBoundingClientRect().top - before);
      row.classList.add("moved");
      if (passo != null) $(".grip", row)?.focus({ preventScroll: true });
    } catch (e) { fail(e); }
  }

  let addMenuOpening = false;
  // 1.132.0 (PADROES.md, «O Adicionar sabe onde está»; o dono: "se eu clico em adicionar dentro da lista de compras ele deve já
  // sugerir por padrão a lista de compras… vale para todos os apps"): no Buscar, o que os filtros dizem (o tipo, o cômodo e a
  // categoria); a pessoa ainda pode trocar na janela
  function addContexto() {
    const q = (base && base.q) || {}, tipo = tipoDaBusca(q), F = filtrosDe(tipo);
    return {
      tipo,
      room: F.room && !tipoCons(tipo) && D.rooms.some((r) => r.id === q.room) ? q.room : "",
      cat: F.cats.some(([k]) => k === q.cat) ? q.cat : "",
    };
  }
  async function openAddMenu() {
    const ctx = eBusca(base.name) ? addContexto() : null;
    if (ctx && tipoCons(ctx.tipo) && consOn()) { openEditor({ room: consId(), cat: ctx.cat }); return; }
    if (ctx && tipoBens(ctx.tipo) && bensOn()) { openEditor({ room: bensId(), cat: ctx.tipo === "outros" ? "" : ctx.tipo }); return; }
    const rid = base.name === "room" ? base.id : (ctx && ctx.room) || null, zone = zonaAqui() || null; // 1.226.0: numa zona, já nela
    const cat = ctx && ctx.tipo === "casa" ? ctx.cat : "";
    if (base.name === "bens") { openEditor({ room: bensId() }); return; } // em Bens, Adicionar é um bem (sem foto do cômodo nem Falar)
    if (base.name === "cons") { openEditor({ room: consId() }); return; } // em Consumíveis, um consumível
    // 1.119.0 (o PADROES.md: "o Adicionar do meio sabe onde está"): em Cômodos, um cômodo; em Categorias, uma categoria
    if (base.name === "rooms" && itensOn()) { openRoomNew(); return; }
    if (base.name === "cats") { openCatName(null, itensOn() || bensOn() ? "" : "consumiveis"); return; }
    if (base.name === "vendas") { openVendaEscolher(); return; } // 1.123.0: em Vendas, pôr um item à venda
    if (base.name === "amados") { openOdiar(amadosVer() === "odiei" ? "odiados" : "amados"); return; } // 1.178.0; 1.186.0: nos Amados, o Amar
    if (addMenuOpening) return;
    // com o Falar, a linha diz quem separa os itens: a IA, se houver uma pronta, ou o app (o mesmo teste do openCatalog)
    let st = null;
    if (voiceReady() && itensOn()) { addMenuOpening = true; try { st = await aiStatus(); } finally { addMenuOpening = false; } }
    // Novo cômodo fica na aba Cômodos; aqui só o que entra no inventário
    const opts = [
      itensOn() && ["item", "plus", "Adicionar item", "Com foto e valor, preenchendo os campos"],
      itensOn() && aiOn() && ["catalog", "scan", "Catalogar itens com IA", "A IA lista vários itens de uma foto"],
      itensOn() && voiceReady() && ["voice", "mic", "Falar os itens", `Diga o que tem e quanto vale; ${voiceSplit(st)}`],
      bensOn() && base.name !== "rooms" && !rid && ["bem", "home", "Adicionar bem", "Casa, terreno, carro: o que fica fora de casa"], // por último: o que não é item da casa; nos cômodos, só itens
      consOn() && base.name !== "rooms" && !rid && ["cons", "drop", "Adicionar consumível", "Pasta térmica, creme, pilhas: o que se gasta"],
      (consOn() || (itensOn() && (aiOn() || bensOn()))) && base.name !== "rooms" && !rid && ["cupom", "receipt", "Nota fiscal", "A câmera lê o cupom e os itens entram sozinhos"],
    ].filter(Boolean);
    if (opts.length === 1) { openEditor({ room: { item: rid, bem: bensId(), cons: consId() }[opts[0][0]], zone, cat: opts[0][0] === "item" ? cat : "" }); return; } // uma opção só: direto nela, sem um menu de uma linha
    const entry = openDialog({
      cls: "modal narrow", label: "Adicionar",
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("plus", `Adicionar`)}</h2><button class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <div class="dlg-b dlg-opcoes"><ul class="opts" style="border-top:0">
          ${opts.map(([go, icon, title, sub], i) => `<li style="padding:0;border:0"><button class="rrow nocode rrow-op${i === opts.length - 1 ? " fim" : ""}" data-go="${go}">${ic(icon, "lg")}<span class="rn">${title}<small>${sub}</small></span></button></li>`).join("")}
        </ul></div></div>`,
    });
    entry.dlg.addEventListener("click", (e) => {
      if (e.target.closest("[data-x]")) { requestClose(entry, { force: true }); return; }
      const b = e.target.closest("[data-go]");
      if (!b) return;
      const go = b.dataset.go;
      // 1.211.0: as janelas que abrem na hora herdam a entrada do Adicionar (finalizeTroca); o Catalogar espera a IA antes
      if (go === "catalog" || go === "voice") { finalizeThen(entry, () => openCatalog({ room: rid, zone, voice: go === "voice" })); return; }
      finalizeTroca(entry, () => { if (go === "item") openEditor({ room: rid, zone, cat }); else if (go === "bem") openEditor({ room: bensId() }); else if (go === "cons") openEditor({ room: consId() }); else if (go === "cupom") openCupomFiscal({ room: rid }); });
    });
  }

  // ------------------------------------------------------------------ Imprimir etiqueta (1.226.0, IN-R05)
  // o nome grande, o código e o QR Code que abre a lista do cômodo ou da zona no Home Assistant (o endereço do Atalho no celular),
  // em folhas A4 (o etiqueta.py). Com as zonas ligadas, uma etiqueta de cada uma das marcadas
  const ETQ = [["pequena", "Pequena", "6 × 4 cm", 21], ["media", "Média", "10 × 7 cm", 8], ["grande", "Grande", "20 × 14 cm", 2]], ETQ_MAX = 200;
  const semProtocolo = (u) => u.replace(/^https?:\/\//, "");
  function openEtiqueta(id, zona = "") {
    const r = D.roomById.get(id);
    if (!r) return;
    const zonas = zonesOn() || zona ? zonesOf(id) : [], guardado = LS.get("etiqueta", {});
    const F = { de: new Set([zona]), tam: ETQ.some(([k]) => k === guardado.tam) ? guardado.tam : "media", n: "1", ends: null, base: "", erro: null };
    const chip = (name, v, rot, on, icone) => `<label class="chip"><input type="radio" name="${name}" value="${esc(v)}"${on ? " checked" : ""}>${icTxt(icone, rot)}</label>`;
    const entry = openDialog({
      cls: "modal narrow", label: "Imprimir etiqueta",
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("printer", "Imprimir etiqueta")}</h2><button class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <form class="dlg-b" data-etq><div class="form">
          ${zonas.length ? `<div class="field"><span class="lbl" id="etq-l-de">${oti("tag")}Etiqueta de</span><div class="pick-grid" role="group" aria-labelledby="etq-l-de" data-etq-de></div></div>` : ""}
          <div class="field"><span class="lbl" id="etq-l-tam">${oti("image")}Tamanho</span>
            <div class="chips grid durs" role="radiogroup" aria-labelledby="etq-l-tam">${ETQ.map(([k, t, m]) => `<label class="chip etq-tam"><input type="radio" name="etq-tam" value="${k}"${k === F.tam ? " checked" : ""}>${icTxt("tag", `${t}<small>${m}</small>`)}</label>`).join("")}</div></div>
          <div class="field"><span class="lbl" id="etq-l-n">${oti("layers")}Quantas</span>
            <div class="chips grid etq-n" role="radiogroup" aria-labelledby="etq-l-n">${["1", "2", "4"].map((n) => chip("etq-n", n, n, n === F.n, "tag")).join("")}${chip("etq-n", "outra", "Outro", false, "edit")}</div>
            <div class="vp-outro" data-etq-outro hidden><input id="etq-n-n" class="input" inputmode="numeric" maxlength="3" autocomplete="off" enterkeyhint="done" placeholder="Ex.: 6" aria-label="Quantas etiquetas"></div>
            <p class="help" data-etq-conta></p></div>
          <div class="field dobravel" data-etq-campo><span class="lbl" id="etq-l-end">${oti("external")}Endereço no QR Code</span><div class="etq-f" data-etq-end></div></div>
        </div></form>
        <div class="dlg-f" data-etq-f></div></div>`,
    });
    const dlg = entry.dlg, outroN = $("#etq-n-n", dlg), de = $("[data-etq-de]", dlg);
    const pintaDe = () => {
      if (!de) return;
      const bt = (v, nome, on, p) => `<button type="button" class="pk${on ? " on" : ""}${p.cls}" data-etq-z="${esc(v)}" aria-pressed="${on}"${p.attr}>${p.ico}<span>${esc(nome)}</span></button>`;
      const de1 = (icone) => ({ cls: "", attr: "", ico: ic(icone, "sm") });
      de.innerHTML = bt("", "O cômodo todo", F.de.has(""), de1("rooms")) + zonas.map((z) => bt(z, z, F.de.has(z), de1("pin"))).join("")
        + (zonas.length > 1 ? bt("*", "Todas", F.de.size === zonas.length + 1, de1("checks")) : "");
    };
    const cada = () => (F.n === "outra" ? (/^\d{1,3}$/.test(outroN.value.trim()) ? +outroN.value : 0) : +F.n);
    const total = () => cada() * F.de.size;
    const href = () => {
      const cs = [...F.de].filter(Boolean), q = new URLSearchParams({ comodo: id, tamanho: F.tam, quantas: String(cada()), endereco: F.base });
      for (const z of cs) q.append("zona", z);
      if (cs.length && F.de.has("")) q.set("inteiro", "1");
      return `api/etiqueta.pdf?${q}`;
    };
    const endHtml = () => {
      if (F.erro) return naoVeio(F.erro, "data-etq-de-novo");
      if (!F.ends) return `<p class="help" role="status">Procurando o endereço do Home Assistant…</p>`;
      if (!F.ends.length) return `<p>Falta o endereço do Home Assistant, que o QR Code abre.</p>
        <p class="help" style="margin:0">No Home Assistant, preencha a URL em <b>Configurações › Sistema › Rede</b> e abra esta janela de novo.</p>`;
      const um = F.ends.find((e) => e.url === F.base), dica = um.casa ? "O QR Code só abre no Wi-Fi de casa." : "O QR Code abre em casa e fora.";
      return F.ends.length === 1 ? `<p class="etq-end">${esc(semProtocolo(um.url))}</p><p class="help">${dica}</p>`
        : `<div class="chips grid etq-ends" role="radiogroup" aria-labelledby="etq-l-end">${F.ends.map((e) => chip("etq-end", e.url, semProtocolo(e.url), e.url === F.base, e.casa ? "home" : "external")).join("")}</div><p class="help">${dica}</p>`;
    };
    // sem o endereço não há QR Code: no lugar das escolhas, só o que fazer
    const semEnd = () => !!F.ends && !F.ends.length;
    const pintaEnd = () => {
      if (semEnd()) { $(".form", dlg).innerHTML = endHtml(); return; }
      const campo = $("[data-etq-campo]", dlg);
      $("[data-etq-end]", dlg).innerHTML = endHtml();
      campo.dataset.valFixo = F.base ? semProtocolo(F.base) : "";
      if (F.erro) { campo.classList.remove("shut"); $(".lbl", campo).setAttribute("aria-expanded", "true"); } // fechado, o erro e o Tentar de novo não apareceriam
    };
    const pinta = () => {
      if (semEnd()) { $("[data-etq-f]", dlg).innerHTML = `<button type="button" class="btn primary" data-x>${ic("check")}Entendi</button>`; return; }
      const n = total(), porFolha = ETQ.find(([k]) => k === F.tam)[3], ok = n >= 1 && n <= ETQ_MAX, livre = F.n === "outra";
      $("[data-etq-outro]", dlg).hidden = !livre;
      if (livre && outroN.value.trim() && !ok && F.de.size) outroN.setAttribute("aria-invalid", "true"); else outroN.removeAttribute("aria-invalid");
      $("[data-etq-conta]", dlg).textContent = ok ? `${plural(n, "etiqueta", "etiquetas")} em ${plural(Math.ceil(n / porFolha), "folha A4", "folhas A4")}.${F.de.size > 1 && cada() > 1 ? ` São ${int(cada())} de cada.` : ""}`
        : !F.de.size ? "Marque de onde é a etiqueta." : n > ETQ_MAX ? `No máximo ${ETQ_MAX} etiquetas por vez.` : "Quantas etiquetas?";
      $("[data-etq-f]", dlg).innerHTML = ok && F.base ? `<a class="btn primary" data-act="rep-pdf" data-etq-ok href="${esc(href())}" download="etiqueta.pdf">${ic("download")}Baixar PDF</a>`
        : `<button type="button" class="btn primary" disabled>${ic("download")}Baixar PDF</button>`;
      valoresCampos(dlg);
    };
    const busca = async () => {
      F.erro = F.ends = null; pintaEnd(); pinta();
      try {
        const res = await API.get(`api/etiqueta?aqui=${encodeURIComponent(location.origin)}`);
        F.ends = res.enderecos || [];
        F.base = ((F.ends.find((e) => e.url === guardado.base) || F.ends[0]) || {}).url || "";
      } catch (e) { F.erro = e; }
      if (!dlg.isConnected) return;
      pintaEnd(); pinta();
    };
    dlg.addEventListener("change", (e) => {
      const t = e.target;
      if (t.name === "etq-tam") F.tam = t.value;
      else if (t.name === "etq-n") { F.n = t.value; if (F.n === "outra") { pinta(); if (!COARSE) outroN.focus(); } } // no celular, o teclado só abre no toque no campo
      else if (t.name === "etq-end") { F.base = t.value; pintaEnd(); $("input[name='etq-end']:checked", dlg)?.focus({ preventScroll: true }); }
      pinta();
    });
    dlg.addEventListener("input", (e) => { if (e.target === outroN) pinta(); });
    $("[data-etq]", dlg).addEventListener("submit", (e) => { e.preventDefault(); $("[data-etq-ok]", dlg)?.click(); });
    dlg.addEventListener("click", (e) => {
      if (e.target.closest("[data-x]")) { requestClose(entry, { force: true }); return; }
      if (e.target.closest("[data-etq-de-novo]")) { busca(); return; }
      const z = e.target.closest("[data-etq-z]");
      if (z) {
        const v = z.dataset.etqZ, tudo = ["", ...zonas];
        if (v === "*") F.de = new Set(F.de.size === tudo.length ? [zona] : tudo);
        else if (!F.de.delete(v)) F.de.add(v);
        pintaDe(); pinta();
        $(`[data-etq-z="${CSS.escape(v)}"]`, dlg)?.focus({ preventScroll: true });
        return;
      }
      if (e.target.closest("[data-etq-ok]")) { LS.set("etiqueta", { tam: F.tam, base: F.base }); setTimeout(() => requestClose(entry, { force: true }), 0); } // o toque no link baixa (o rep-pdf)
    });
    pintaDe(); busca();
  }

  // ------------------------------------------------------------------ exportar, backup, histórico, importar
  function download(kind) {
    if (window.INV_EXPORT) { toast(window.INV_EXPORT(kind)); return; }
    const a = document.createElement("a");
    a.href = `api/export.${kind}`;
    a.download = "";
    document.body.append(a);
    a.click();
    a.remove();
    toast(kind === "zip" ? "Preparando o ZIP com as fotos. O download começa em instantes." : "Download iniciado");
  }
  async function createBackup(btn) {
    btn.disabled = true; btn.innerHTML = `<span class="spin"></span>Criando`;
    try { const res = await API.post("api/backups"); toast(`Backup salvo: ${res.backup.name}`); loadDataPanels(); }
    catch (e) { fail(e); btn.disabled = false; btn.innerHTML = `${ic("archive")}Criar backup`; }
  }
  // 1.216.0: importar ou restaurar liga a opção do que veio e estava desligado aqui (os consumíveis, a garantia…), e o aviso diz
  const toastLigou = (msg, ligou) => toast(ligou ? `${msg}. ${ligou}` : msg, ligou ? { ms: 9000 } : {});
  async function restoreBackup(name) {
    // PADROES.md: na confirmação, só o Apagar é vermelho
    const ok = await confirmBox({ title: "Restaurar este backup?", body: `O inventário atual vira o de <b>${esc(name)}</b>. Antes, o app guarda uma cópia do atual.`, ok: "Restaurar" });
    if (!ok) return false;
    try { const res = await API.post("api/backups/restore", { name }); await loadData(); refreshAll(); toastLigou("Backup restaurado", res.ligou); return true; }
    catch (e) { fail(e); return false; }
  }
  const VERSION_WHY = { auto: "automática", restore: "antes de restaurar", import: "antes de importar", erase: "antes de apagar tudo" };
  async function restoreHistory(v) {
    const ok = await confirmBox({ title: "Restaurar esta versão?", body: `O inventário volta a ser o de <b>${esc(shortDateTime(v.date))}</b>${v.items != null ? `, com ${esc(plural(v.items, "item", "itens"))} em ${esc(plural(v.rooms || 0, "cômodo", "cômodos"))}` : ""}. Antes, o app guarda uma cópia do atual.`, ok: "Restaurar" });
    if (!ok) return false;
    try { const res = await API.post("api/history/restore", { name: v.name }); await loadData(); refreshAll(); toastLigou("Versão restaurada", res.ligou); return true; }
    catch (e) { fail(e); return false; }
  }
  // 1.118.0: Ver backups, como o Ver versões: a lista na janela, cada um com a data, o tamanho e o Restaurar
  async function openBackups() {
    const entry = openDialog({
      cls: "modal narrow", label: "Backups",
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("archive", "Backups")}</h2><button type="button" class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <div class="dlg-b" data-slot="bks"><p class="muted" style="margin:0">Carregando…</p></div></div>`,
    });
    const slot = $('[data-slot="bks"]', entry.dlg);
    let list = [];
    const carregar = async () => { try { // 1.216.0: também pelo Tentar de novo
      const b = await API.get("api/backups");
      list = (b.backups || []).slice(0, 10);
      slot.innerHTML = b.available === false ? `<p class="muted" style="margin:0">${esc(SEM_SHARE)}</p>`
        : list.length ? `<ul class="opts bk-lista">${list.map((x, i) => `<li><div class="ot"><b>${esc(shortDateTime(x.date))}</b><span title="${esc(x.name)}">${esc(fmtSize(x.size))} · ${esc(x.name)}</span></div>
          <div class="oa"><button type="button" class="btn sm" data-bk="${i}">${ic("history", "sm")}Restaurar</button></div></li>`).join("")}</ul>`
          : `<p class="muted" style="margin:0">Nenhum backup. ${S.naoAbriu ? "Importe um arquivo em Mais › Configurações › Dados." : "Toque em Criar backup."}</p>`;
    } catch (e) { slot.innerHTML = naoVeio(e, "data-de-novo"); } };
    entry.dlg.addEventListener("click", async (e) => {
      if (e.target.closest("[data-x]")) { requestClose(entry, { force: true }); return; }
      const dn = e.target.closest("[data-de-novo]");
      if (dn) { deNovo(dn); carregar(); return; }
      const b = e.target.closest("[data-bk]");
      if (b && list[+b.dataset.bk] && (await restoreBackup(list[+b.dataset.bk].name))) requestClose(entry, { force: true });
    });
    await carregar();
  }
  // Versões anteriores, como no ResolvIA: o botão abre a lista, e cada versão tem o Restaurar
  async function openVersions() {
    const entry = openDialog({
      cls: "modal narrow", label: "Versões anteriores",
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("archive-restore", `Versões anteriores`)}</h2><button type="button" class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <div class="dlg-b" data-slot="versions"><p class="muted" style="margin:0">Carregando…</p></div></div>`,
    });
    const slot = $('[data-slot="versions"]', entry.dlg);
    let list = [];
    const carregar = async () => { try {
      list = (await API.get("api/history")).history || [];
      slot.innerHTML = list.length ? `<ul class="opts bk-lista versions">${list.map((v, i) => `<li><div class="ot"><b>${esc(shortDateTime(v.date))}</b>
          <span>${esc([Date.now() - parseDate(v.date) < 7 * 864e5 && ago(v.date), v.items != null && plural(v.items, "item", "itens"), VERSION_WHY[v.reason] || "automática"].filter(Boolean).join(" · "))}</span></div>
          <div class="oa"><button type="button" class="btn sm" data-ver="${i}">${ic("history", "sm")}Restaurar</button></div></li>`).join("")}</ul>`
        : `<p class="muted" style="margin:0">Nenhuma versão anterior. A primeira aparece depois que você mudar alguma coisa.</p>`;
    } catch (e) { slot.innerHTML = naoVeio(e, "data-de-novo"); } };
    entry.dlg.addEventListener("click", async (e) => {
      if (e.target.closest("[data-x]")) { requestClose(entry, { force: true }); return; }
      const dn = e.target.closest("[data-de-novo]");
      if (dn) { deNovo(dn); carregar(); return; }
      const b = e.target.closest("[data-ver]");
      if (b && list[+b.dataset.ver] && (await restoreHistory(list[+b.dataset.ver]))) requestClose(entry, { force: true });
    });
    await carregar();
  }
  // 1.224.0 (IN-R42): Ver apagados, como no ResolvIA e no MemorIA: o que saiu nos últimos 30 dias, cada um com o Trazer de volta
  // (o servidor devolve como era, com as fotos, os anexos, o gosto e as datas)
  const APAGADO_IC = { vendido: "tag", comodo: "rooms", bens: "home", consumiveis: "drop" };
  async function openApagados() {
    const entry = openDialog({
      cls: "modal narrow", label: "Apagados",
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("rotate-ccw", "Apagados")}</h2><button type="button" class="btn ghost icon" data-x tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <div class="dlg-b" data-slot="apagados"><p class="muted" style="margin:0">Carregando…</p></div></div>`,
    });
    const slot = $('[data-slot="apagados"]', entry.dlg);
    let list = [];
    const de = (x) => [{ comodo: "Cômodo", vendido: "Vendidos" }[x.tipo] || x.comodo, `${x.junto ? "juntado" : "apagado"} em ${semAno(garBr(x.em))}`].filter(Boolean).join(" · ");
    const carregar = async () => { try {
      list = (await API.get("api/apagados")).apagados || [];
      slot.innerHTML = list.length ? `<ul class="opts bk-lista apagados">${list.map((x, i) => `<li><div class="ot"><b>${oti(APAGADO_IC[x.tipo] || APAGADO_IC[x.area] || "package")}<span>${esc(x.nome)}</span></b><span>${esc(de(x))}</span></div>
          <div class="oa"><button type="button" class="btn sm" data-volta="${i}" aria-label="Trazer de volta: ${esc(x.nome)}">${ic("rotate-ccw", "sm")}Trazer de volta</button></div></li>`).join("")}</ul>`
        : `<p class="muted" style="margin:0">Nada apagado nos últimos 30 dias.</p>`;
    } catch (e) { slot.innerHTML = naoVeio(e, "data-de-novo"); } };
    entry.dlg.addEventListener("click", async (e) => {
      if (e.target.closest("[data-x]")) { requestClose(entry, { force: true }); return; }
      const dn = e.target.closest("[data-de-novo]");
      if (dn) { deNovo(dn); carregar(); return; }
      const b = e.target.closest("[data-volta]"), x = b && list[+b.dataset.volta];
      if (!x) return;
      $$("[data-volta]", slot).forEach((o) => { o.disabled = true; });
      b.innerHTML = `<span class="spin"></span>Trazendo`;
      try {
        const r = await API.post("api/apagados/volta", { id: x.id });
        await loadData(); refreshAll();
        toastLigou(`De volta em ${r.onde}`, r.ligou);
      } catch (er) { fail(er); }
      await carregar();
    });
    await carregar();
  }
  $("#pick-import").addEventListener("change", (e) => {
    const files = [...e.target.files];
    e.target.value = "";
    if (files.length) importFiles(files);
  });
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const mb = (n) => (n / 1048576).toLocaleString("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  // Importa um backup (.zip ou .json). Aceita vários arquivos de uma vez: um backup dividido em partes,
  // em que só uma parte tem o inventario.json e as outras trazem fotos.
  async function importFiles(files) {
    files = files.filter(Boolean).sort((a, b) => (a.name || "").localeCompare(b.name || "", "pt-BR", { numeric: true }));
    const bad = files.find((f) => !(/\.(zip|json)$/i.test(f.name || "") || /zip|json/.test(f.type || "")));
    // 1.186.0: o texto da família; com vários arquivos, o nome do que não serve no lugar do «Este arquivo»
    if (bad) { fail(new Error(files.length > 1 ? NAO_E_BACKUP.replace("Este arquivo", bad.name || "Um dos arquivos") : NAO_E_BACKUP)); return; }
    const many = files.length > 1;
    const total = files.reduce((n, f) => n + f.size, 0) || 1;
    let cancelled = false, done = false, uid = null, lock = null;
    let confirmed = !(S.items.length || S.rooms.length);
    const result = { replaced: false, items: 0, rooms: 0, photos: 0 };
    const stop = () => Object.assign(new Error("cancelado"), { cancelled: true });
    const entry = openDialog({
      cls: "modal narrow", label: "Importando inventário",
      html: `<div class="dlg"><div class="dlg-h"><h2>${dlgT("upload", `Importando inventário`)}</h2></div>
        <div class="dlg-b"><p class="env-nome"><b data-name>${esc(many ? plural(files.length, "arquivo", "arquivos") : files[0].name)}</b></p>
          <div class="prog" role="progressbar" aria-label="Progresso do envio" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><i></i></div>
          <p class="muted env-st" data-st>Preparando o envio…</p>
          <p class="muted env-dica">Deixe esta tela aberta até terminar.</p></div>
        <div class="dlg-f"><button type="button" class="btn" data-x>${ic("close")}Cancelar</button></div></div>`,
      guard: async () => {
        if (done) return true;
        const ok = await confirmBox({
          title: "Cancelar a importação?",
          body: many ? "O envio para no ponto em que está. Os arquivos que já terminaram continuam importados." : "O envio para no ponto em que está e nada muda no inventário.",
          ok: "Cancelar importação", cancel: "Continuar", danger: true,
        });
        if (ok) cancelled = true;
        return ok;
      },
    });
    const dlg = entry.dlg;
    const st = $("[data-st]", dlg), bar = $(".prog", dlg), xbtn = $("[data-x]", dlg), nameEl = $("[data-name]", dlg);
    const setProg = (p) => { bar.firstElementChild.style.width = `${Math.min(100, p * 100).toFixed(1)}%`; bar.setAttribute("aria-valuenow", String(Math.round(p * 100))); };
    xbtn.addEventListener("click", () => requestClose(entry));
    try { lock = navigator.wakeLock ? await navigator.wakeLock.request("screen") : null; } catch { lock = null; }
    try {
      let sent = 0;
      for (const [k, file] of files.entries()) {
        const label = many ? `Arquivo ${k + 1} de ${files.length}: ` : "";
        nameEl.textContent = file.name;
        const start = await API.post("api/upload", { name: file.name, size: file.size });
        uid = start.id;
        let off = 0;
        while (off < file.size) {
          if (cancelled) throw stop();
          const part = file.slice(off, Math.min(file.size, off + start.chunk));
          for (let tries = 0; ; tries++) {
            try { const r = await API.raw("PUT", `api/upload/${uid}?offset=${off}`, part); off = r.received; break; }
            catch (e) {
              if (e.status === 409 && e.data && e.data.received != null) { off = e.data.received; break; }
              if (tries >= 3 || (e.status >= 400 && e.status < 500)) throw e;
              st.textContent = "A conexão oscilou. Tentando de novo…";
              await sleep(1500 * (tries + 1));
            }
          }
          setProg((sent + off) / total);
          st.textContent = `${label}enviando ${mb(off)} de ${mb(file.size)} MB`;
        }
        sent += file.size;
        if (cancelled) throw stop();
        const info = await API.get(`api/upload/${uid}`);
        if (info.hasData && !confirmed) {
          const ok = await confirmBox({
            title: "Trocar o inventário atual?",
            body: `O inventário de agora (${plural(S.items.length, "item", "itens")}) vira o de <b>${esc(file.name)}</b> (${plural(info.items, "item", "itens")} em ${plural(info.rooms, "cômodo", "cômodos")}). Antes, o app guarda uma cópia do atual.`,
            ok: "Trocar inventário", cancel: "Cancelar", danger: true,
          });
          if (!ok) { cancelled = true; throw stop(); }
          confirmed = true;
        }
        st.textContent = `${label}${info.hasData ? "restaurando itens e fotos…" : "guardando as fotos…"}`;
        xbtn.disabled = true;
        const res = await API.post(`api/upload/${uid}/restore`);
        uid = null;
        xbtn.disabled = false;
        result.photos += res.photosAdded || 0;
        if (res.replaced) result.replaced = true;
        if (res.ligou) result.ligou = res.ligou;
        result.items = res.items;
        result.rooms = res.rooms;
      }
      done = true;
      await loadData();
      // fecha e só depois vai para o Início: o voltar do histórico da janela desfazia a ida
      finalizeThen(entry, () => { if (base.name !== "home") nav("#/"); else refreshAll(); });
      if (result.replaced) toastLigou(`Inventário importado: ${plural(result.items, "item", "itens")} em ${plural(result.rooms, "cômodo", "cômodos")}${result.photos ? `, ${plural(result.photos, "foto", "fotos")}` : ""}`, result.ligou);
      else toast(result.photos ? `${plural(result.photos, "foto adicionada", "fotos adicionadas")} ao inventário` : "As fotos desse arquivo já estavam no inventário.");
    } catch (e) {
      done = true;
      if (uid) API.del(`api/upload/${uid}`).catch(() => {});
      if (stack.includes(entry)) requestClose(entry, { force: true });
      const partial = result.replaced || result.photos > 0;
      if (partial) { try { await loadData(); refreshAll(); } catch { /* ok */ } }
      if (e.cancelled || cancelled) toast(partial ? "Importação interrompida. O que já tinha chegado ficou salvo." : "Importação cancelada. Nada mudou no inventário.");
      else fail(e);
    } finally {
      try { if (lock) await lock.release(); } catch { /* ok */ }
    }
  }
  // Configurações > Dados > Começar do zero: apaga os cômodos, os bens e os itens, só depois de confirmar; o servidor guarda
  // antes uma versão (Versões anteriores). As categorias e as opções continuam.
  async function eraseAll() {
    // tudo o que está gravado, inclusive os bens com Usar bens desligado
    const bensIds = new Set(S.rooms.filter((r) => r.kind === "bens").map((r) => r.id)), consIds = new Set(S.rooms.filter((r) => r.kind === "consumiveis").map((r) => r.id));
    const nb = S.items.filter((i) => bensIds.has(i.room)).length, nc = S.items.filter((i) => consIds.has(i.room)).length, ni = S.items.length - nb - nc, nr = S.rooms.length - bensIds.size - consIds.size;
    const parts = [nr && plural(nr, "cômodo", "cômodos"), ni && plural(ni, "item", "itens"), nb && plural(nb, "bem", "bens"), nc && plural(nc, "consumível", "consumíveis")].filter(Boolean);
    const ok = await confirmBox({ title: "Apagar tudo?",
      body: `${parts.length ? `Saem ${parts.length > 1 ? `${parts.slice(0, -1).join(", ")} e ${parts[parts.length - 1]}` : parts[0]}. ` : ""}As categorias e as opções continuam, e uma cópia fica em Versões anteriores.`,
      ok: "Apagar tudo", danger: true });
    if (!ok) return;
    try {
      const r = await API.post("api/erase", { confirm: true });
      setRev(r.rev);
      await loadData();
      refreshAll();
      toast("Tudo apagado. Uma cópia ficou em Versões anteriores.");
    } catch (e) { fail(e); }
  }
  function setTheme(t) {
    LS.set("theme", t);
    if (t === "light" || t === "dark") document.documentElement.dataset.theme = t;
    else delete document.documentElement.dataset.theme;
    $$('[data-act="theme"]').forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.theme === t)));
  }
  // a cor do app vale para a casa toda: grava no servidor e guarda a cópia do aparelho (para pintar antes de carregar)
  function keepLook() {
    LS.set("accent", pickedAccent());
    LS.set("accentDaily", accentDaily());
  }
  async function saveLook(patch) {
    const before = { ...HOUSE_LOOK };
    HOUSE_LOOK = { ...HOUSE_LOOK, ...patch };
    Object.assign(S.settings, patch);
    keepLook();
    const sw = $('[data-input="accent-daily"]');
    if (sw) sw.checked = accentDaily();
    applyAccent(accentOf());
    try { await API.put("api/settings", patch); }
    catch (e) { HOUSE_LOOK = before; Object.assign(S.settings, before); keepLook(); if (sw) sw.checked = accentDaily(); applyAccent(accentOf()); fail(e); }
  }
  // escolher uma cor desliga a Cor do dia e fica com ela
  const setAccent = (a) => saveLook({ accent: nearestAccent(a), accent_daily: false });
  // ligada, a cor do dia; desligada, a última cor escolhida (ou o Ouro)
  const setAccentDaily = (on) => saveLook({ accent_daily: !!on, accent: pickedAccent() });
  // depois de carregar: vale a da casa. Na primeira vez (a casa ainda sem cor), a escolhida neste aparelho passa para a casa.
  function syncLook() {
    const st = S.settings || {};
    HOUSE_LOOK = { accent: st.accent ?? null, accent_daily: st.accent_daily ?? null };
    if (HOUSE_LOOK.accent == null && HOUSE_LOOK.accent_daily == null && !PREVIEW) {
      const a = LS.get("accent", null), d = LS.get("accentDaily", null);
      if (a != null || d != null) {
        const patch = { accent: nearestAccent(a || ACCENT0), accent_daily: d !== false };
        HOUSE_LOOK = patch;
        Object.assign(S.settings, patch);
        API.put("api/settings", patch).catch(() => {});
      }
    }
    if (houseSet("accent") || houseSet("accent_daily")) keepLook();
    applyAccent(accentOf());
  }

  // ------------------------------------------------------------------ eventos globais
  const SO_COM_DADOS = ["add-menu", "room-new", "cat-new", "venda-escolher", "odiar-nova", "amar-nova", "voice", "chat", "apagados"]; // 1.216.0: com os dados sem abrir, a frase no lugar da janela
  document.addEventListener("click", async (e) => {
    const a = e.target.closest("a[href^='#']");
    if (a && !e.defaultPrevented && !e.metaKey && !e.ctrlKey) inAppNavs++;
    // 1.206.0: o Agrupar por do custo, no lugar (só o cartão do Uso da IA é desenhado de novo)
    const usoPor = e.target.closest("[data-uso-por], [data-uso-dobra]");
    if (usoPor) {
      if (usoPor.dataset.usoPor) LS.set("inv-uso-por", usoPor.dataset.usoPor);
      else LS.set("inv-uso-por-fechado", !(LS.get("inv-uso-por-fechado", false) === true));
      const slot = usoPor.closest('[data-slot="usage"]');
      if (slot) {
        // 1.206.0 (o dono, no CorrerIA: "quando clico no agrupar por ele fica mudando o scroll da tela e sobe pra cima"): o
        // Agrupar por fica no mesmo lugar da tela ao trocar, e o botão tocado continua com o foco
        const antes = usoPor.closest(".uso-agrupar")?.getBoundingClientRect().top, chave = usoPor.dataset.usoPor ? `[data-uso-por="${usoPor.dataset.usoPor}"]` : "[data-uso-dobra]";
        renderUsage(slot);
        const depois = slot.querySelector(".uso-agrupar");
        if (antes != null && depois) {
          const d = depois.getBoundingClientRect().top - antes;
          let rol = depois.parentElement;
          while (rol && !(rol.scrollHeight > rol.clientHeight && /auto|scroll/.test(getComputedStyle(rol).overflowY))) rol = rol.parentElement;
          if (Math.abs(d) > 0.5) (rol || document.scrollingElement || document.documentElement).scrollBy(0, d);
        }
        slot.querySelector(chave)?.focus({ preventScroll: true });
      }
      return;
    }
    const bar = e.target.closest("[data-usage-day]");
    if (bar) {
      usageSel = bar.dataset.usageDay;
      const slot = bar.closest('[data-slot="usage"]');
      if (slot) { renderUsage(slot); $(`[data-usage-day="${usageSel}"]`, slot)?.focus({ preventScroll: true }); }
      return;
    }
    const b = e.target.closest("[data-act]");
    if (!b) return;
    const act = b.dataset.act;
    const item = b.dataset.id ? D.itemById.get(b.dataset.id) : null;
    if (S.naoAbriu && SO_COM_DADOS.includes(act)) { fail(new Error(naoAbriu())); return; }
    switch (act) {
      case "add-menu": openAddMenu(); break;
      case "graf-ordem": abrirOrdemGraficos(); break; // 1.187.0: Gráficos › Ordem dos cartões
      case "nfce-ign-add": nfceIgnorarAdd(); break; // 1.212.0: Nota fiscal › Nunca controlar
      case "nfce-ign-x": { const l = (S.settings.nfce_ignorar || []).slice(), r = l.splice(Number(b.dataset.v), 1)[0]; if (r != null) nfceIgnorar(l, `Tirado: ${ncmTxt(r)}`); break; }
      case "agora-ordem": abrirOrdemGraficos("agora"); break; // 1.193.0: Agora › Ordem dos cartões
      case "rel-ordem": abrirOrdemGraficos("relatorio"); break; // 1.223.0: Relatório › Ordem dos cartões
      case "mem-add": memoriaAcao({ acao: "nova", texto: ($("#mem-texto") || {}).value || "" }, "A IA vai lembrar"); break;
      case "mem-del": memoriaAcao({ acao: "apagar", id: b.dataset.mid }, "Apagado da memória"); break;
      case "item-new": openEditor({ room: b.dataset.room || (base.name === "room" ? base.id : base.name === "bens" ? bensId() : base.name === "cons" ? consId() : null) }); break;
      case "catalog": openCatalog({ room: b.dataset.room || (base.name === "room" ? base.id : null), zone: zonaAqui() }); break;
      case "room-new": openRoomNew(); break;
      case "lado-dobrar": dobrarLado(); break;
      case "cat-new": openCatName(null, b.dataset.kind || ""); break;
      case "cat-open": case "cat-edit": openCatName(b.dataset.cat); break;
      case "cat-del": deleteCat(b.dataset.cat); break;
      case "room-edit": openRoomEdit(b.dataset.room); break;
      case "busca-x": { // 1.121.0: o X limpa o campo e a lista volta inteira; 1.216.0: um só para toda busca, e o Limpar também
        const inp = b.dataset.campo ? $(`[data-input="${b.dataset.campo}"]`, b.closest("dialog") || document) : $("input", b.parentNode);
        inp.value = ""; inp.focus();
        inp.dispatchEvent(new Event("input", { bubbles: true }));
        break;
      }
      case "room-photo-add": {
        const rid = b.dataset.room;
        pickFiles(async (files) => {
          let n = 0;
          for (const f of imageFiles(files)) {
            try {
              const file = await uploadPhoto(f);
              const res = await API.post(`api/rooms/${encodeURIComponent(rid)}/photos`, { file, label: "" });
              setRev(res.rev); upsertRoom(res.room); n++;
            } catch (er) { fail(er); }
          }
          if (n) { derive(); refreshAll(); toast(n > 1 ? `${n} fotos adicionadas` : "Foto adicionada"); }
        }, { camera: false });
        break;
      }
      case "viewer-room": { const r = D.roomById.get(b.dataset.room); if (r) openViewer({ photos: r.photos, index: +b.dataset.i, roomId: r.id }); break; }
      case "viewer-item": if (item) openViewer({ photos: item.photos.map((f) => ({ file: f, label: item.name })), index: +b.dataset.i }); break;
      case "gal": if (item) { const g = $('[data-slot="gallery"]', sheet ? sheet.dlg : document); if (g) g.innerHTML = galleryHtml(item, +b.dataset.i); } break;
      case "item-edit": if (item) openEditor({ item }); break;
      case "item-identificar": if (item) openIdentificar(item); break;
      case "web-photo": if (item) addWebPhoto(item); break;
      case "item-news": if (item) searchItemNews(item); break;
      case "item-news-del": if (item) dismissNews(item); break;
      case "item-rec": if (item) searchItemRec(item); break;
      case "item-manual": if (item) searchItemManual(item, b.dataset.novo === "1"); break;
      case "item-manual-guardar": if (item && !b.closest("dialog.modal")) guardarManual(item, false); break; // na janela dos Manuais, a janela guarda
      case "item-manual-tirar": if (item) guardarManual(item, true); break;
      case "recall-pessoa": toggleRecallPessoa(b.dataset.id); break;
      case "item-par": if (item) avaliarItem(item); break;
      case "item-merc": if (item) searchItemMerc(item); break;
      case "item-rec-del": if (item) dismissRec(item); break;
      case "item-par-del": if (item) dismissPar(item); break;
      case "item-merc-del": if (item) dismissMerc(item); break;
      case "merc-usar":
        if (item && !b.closest("dialog.modal")) {
          const box = b.closest(".merc-usar-row"), inp = box && $("[data-merc-val]", box);
          const v = inp ? parseMercValor(inp.value) : +b.dataset.v;
          if (!v) { toast("Digite um valor maior que zero."); if (inp) inp.focus(); break; }
          usarMerc(item, v);
        }
        break;
      case "fipe-usar": if (item) usarFipe(item); break;
      case "venda-por": if (item) openVendaPor(item); break; // 1.115.0: Vendas
      case "venda-escolher": openVendaEscolher(); break; // 1.123.0
      case "venda-tirar": if (item) tirarDaVenda(item); break;
      case "venda-vendido": if (item) openVendido(item); break;
      case "linha-dur": if (item) openLinhaDur(item.id); break;
      case "linha-val": if (item) openEditor({ item, foco: "validade" }); break; // 1.226.0
      case "dur-mais": case "dur-menos": if (item) durPasso(item, act === "dur-mais" ? 1 : -1); break;
      case "vendido-desfazer": desfazerVenda(b.dataset.id); break;
      case "vendido-receber": receberVenda(b.dataset.id); break;
      case "vendido-apagar": apagarVendido(b.dataset.id); break;
      case "vendido-anexos": openAnexosVendido(b.dataset.id); break; // 1.180.0: Anexos
      case "anexo-add": anexoEscolher(b.dataset.id); break;
      case "anexo-cam": anexoEscolher(b.dataset.id, true); break;
      case "anexo-apagar": anexoApagar(b.dataset.id, b.dataset.file); break;
      case "anexo-ler": anexoLer(b.dataset.id, b.dataset.file); break;
      case "anexo-nb": anexoNotebook(b.dataset.id, b.dataset.file); break;
      case "vendas-agrupar": LS.set("vendas-agrupar", b.dataset.v); renderView(false); break;
      case "bens-agrupar": LS.set("bens-agrupar", b.dataset.v); renderView(false); break;
      case "item-dup": if (item) openEditor({ dup: item }); break;
      case "anotacao-abrir": abrirAnotacao(b.dataset.bloco); break;
      case "folha-toda": folhaToda(b); break;
      case "tarefa-nova": if (item) { if (S.resolviaTela) openNovoResolvia(item); else openTarefaNova(item); } break;
      case "folha-nova": if (item && S.memoriaTela) openNovaFolha(item); break; // 1.169.0
      case "tarefa-concluir": if (item) concluirTarefa(item, +b.dataset.k); break;
      case "tarefa-abrir": { const t = item && TAREFAS.id === item.id && TAREFAS.st && TAREFAS.st.lista ? TAREFAS.st.lista[+b.dataset.k] : null; if (t && podeAbrir(t)) abrirTarefa(item, t); break; }
      case "copy-field": copyField(b.dataset.target); break;
      case "item-move": if (item) moveItem(item); break;
      case "item-substituir": if (item) openSubstituir(item); break; // 1.157.0
      case "linha-compra": if (item) linhaCompra(item, b); break; // 1.167.0
      case "linha-comprei": if (item) compreiHoje(item); break; // 1.223.0
      case "item-arquivar": if (item) arquivarItem(item, true); break;
      case "item-reativar": if (item) arquivarItem(item, false); break;
      case "item-devolvido": if (item) devolvido(item); break; // 1.224.0
      case "item-apagar": if (item) deleteItem(item); break; // 1.225.0: Conferir, um que não achou
      case "conf-marca": if (item) confMarca(base.id, item.id, b.dataset.v); break;
      case "conf-terminar": confTerminar(base.id, b); break;
      case "conf-achei": if (item) confAchei(item); break;
      case "conf-nova": confNova(base.id); break;
      case "sheet-close": if (sheet) requestClose(sheet); break;
      case "search-filtros": { // 1.80.0: Buscar › Filtros fecha e abre num toque no título (o aparelho lembra), como nos outros apps
        const shut = dobraAlto("busca-filtros");
        b.setAttribute("aria-expanded", String(!shut));
        const f = $("#view .sfilters"); if (f) f.hidden = shut;
        // 1.110.0: fechado, o que está escolhido ao lado do nome
        const q = (base && base.q) || {}, TIPOS = base.name === "itens" ? [] : tipos(), tipo = tipoDaBusca(q), sp = $("span", b);
        if (sp) sp.innerHTML = `Filtros${shut ? filtrosVal(q, TIPOS, tipo, filtrosDe(tipo)) : ""}`;
        break;
      }
      case "cons-agrupar": LS.set("cons-agrupar", b.dataset.v); renderView(false); break;
      case "cons-filtro": LS.set("cons-filtro", b.dataset.v); renderView(false); break; // 1.155.0
      case "cons-per": { // 1.215.0: o De ou o Até do Outro período: o mês abre embaixo; o dia escolhido filtra na hora
        const slot = $('#view [data-slot="cons-cal"]'), qual = b.dataset.v, aberto = b.getAttribute("aria-expanded") === "true";
        slot.innerHTML = aberto ? "" : "<div></div>";
        $$('#view [data-act="cons-per"]').forEach((x) => x.setAttribute("aria-expanded", String(x === b && !aberto)));
        if (aberto) break;
        const cal = calendario(slot.firstElementChild, { aoEscolher: (dia) => {
          const p = consPeriodo();
          p[qual] = dia;
          if (p.de > p.ate) p[qual === "de" ? "ate" : "de"] = dia; // o outro lado acompanha
          LS.set("cons-periodo", p);
          renderView(false);
          $(`#cons-per-${qual}`)?.focus({ preventScroll: true });
        } });
        cal.valor = consPeriodo()[qual];
        cal.abrir();
        break;
      }
      case "cada": { // 1.215.0: o A cada das Novidades e dos recalls, e o Itens por mês
        const k = b.dataset.k, livre = b.dataset.v === "outro";
        cadaOutro = livre ? k : "";
        if (!livre && +b.dataset.v !== CADA[k].agora()) { CADA[k].salvar(+b.dataset.v); break; }
        CADA[k].pinta();
        if (livre) $(`#${k}`)?.focus({ preventScroll: true });
        break;
      }
      case "amados-ver": setAmadosVer(b.dataset.v); break; // 1.178.0; 1.179.0: as abas
      case "odiar-nova": openOdiar(); break;
      case "amar-nova": openOdiar("amados"); break; // 1.186.0
      case "gosto-tirar": if (item && gostoDe(item)) mudarGosto(item, "", { aviso: `${item.name} saiu dos ${gostoDe(item).v === "amei" ? "amados" : "odiados"}` }); break; // 1.186.0
      case "gosto-editar": if (item) abrirFichaEm(item, "item-gosto"); break; // 1.215.0: o lápis dos Gostos
      case "odiado-editar": { const o = (S[b.dataset.lista] || []).find((x) => x.id === b.dataset.id); if (o) openOdiar(b.dataset.lista, o); break; }
      case "odiado-tirar": tirarOdiado(b.dataset.id, b.dataset.lista === "amados" ? "amados" : "odiados"); break; // 1.179.3: e os amados
      case "linha-amei": if (item) mudarGosto(item, (gostoDe(item) || {}).v === "amei" ? "" : "amei"); break; // 1.178.0
      case "item-gosto": if (item) mudarGosto(item, (gostoDe(item) || {}).v === b.dataset.v ? "" : b.dataset.v, { perguntar: true }); break;
      case "gosto-por": if (item) abrirPorque(item); break;
      case "rep-filtros": { dobraAlto("rep-filtros"); renderView(false); break; } // 1.217.6: o Filtros do Relatório
      case "cons-filtros": { // 1.155.0: os Filtros dos Consumíveis fecham pelo título (o aparelho lembra), com o escolhido ao lado
        dobraAlto("cons-filtros");
        renderView(false);
        break;
      }
      case "grupo-dobra": { // 1.91.0 (Consumíveis); 1.108.0, em todo grupo: fecha e abre pelo título (o aparelho lembra)
        const sec = b.closest(".zone"), ls = sec.dataset.ls, shut = new Set(LS.get(ls, []));
        const fechar = !sec.classList.contains("fechada");
        if (fechar) shut.add(sec.dataset.zk); else shut.delete(sec.dataset.zk);
        LS.set(ls, [...shut]);
        sec.classList.toggle("fechada", fechar);
        b.setAttribute("aria-expanded", String(!fechar));
        if (!fechar) maisLinhas(); // 1.216.0: as linhas do grupo que estava fechado
        break;
      }
      case "agrupar-dobra": dobraAlto(b.dataset.k); renderView(false); break;
      case "nov-antes": novAntes = !novAntes; b.parentElement.classList.toggle("fechado", !novAntes); b.setAttribute("aria-expanded", String(novAntes)); break;
      case "busca-agrupar": LS.set("busca-agrupar", b.dataset.v); renderView(false); break;
      case "busca-ordem": updateSearch({ ord: b.dataset.v }); break; // 1.207.0: o Ordenar por
      case "comodo-agrupar": LS.set("comodo-agrupar", b.dataset.v); renderView(false); break;
      case "search-falta": { // 1.223.0, IN-R03: marca e desmarca uma falta (o updateSearch só redesenha os resultados)
        const on = !b.classList.contains("on"), ks = faltasDe(base.q).map(([k]) => k).filter((k) => k !== b.dataset.v);
        b.classList.toggle("on", on); b.setAttribute("aria-pressed", String(on));
        updateSearch({ falta: [...ks, ...(on ? [b.dataset.v] : [])].join(",") });
        break;
      }
      case "search-reset": base.q = { q: base.q.q || "", ...(base.name === "itens" ? { tipo: "casa" } : {}) }; renderView(false); try { history.replaceState(history.state, "", hashOf(base)); } catch { /* ok */ } break;
      case "sel-start": selStart(); break;
      case "sel-end": selEnd(); break;
      case "sel-toggle": { const id = b.dataset.id; if (SEL) { if (SEL.has(id)) SEL.delete(id); else SEL.add(id); selRender(); } break; }
      case "compra-fazer": compraFazer(b); break;
      case "sel-change": if (SEL && SEL.size) selEdit(); break;
      case "sel-juntar": if (juntaveis().length) openJuntar(juntaveis(), b); break; // 1.224.0
      case "sel-tirar-venda": if (SEL && SEL.size) tirarDaVendaLote([...SEL].map((id) => D.itemById.get(id)).filter((i) => i && i.sale && !isCons(i.room))); break; // 1.174.0
      case "sel-arquivar": if (SEL && SEL.size) arquivarLote([...SEL].map((id) => D.itemById.get(id)).filter((i) => i && isCons(i.room) && !i.archived)); break; // 1.174.0
      case "sel-venda": if (SEL && SEL.size) openVendaPor([...SEL].map((id) => D.itemById.get(id)).filter((i) => i && !isCons(i.room))); break; // 1.129.0
      case "sel-all": if (SEL && base.name === "room") { // 1.142.0: os do cômodo que aparecem (com a busca, os que casam), ou nenhum
        const ids = [...new Set($$("#zones .ilist > li [data-id]").map((x) => x.dataset.id))];
        SEL = new Set(ids.length && ids.every((id) => SEL.has(id)) ? [] : ids); selRender();
      } else if (SEL && base.name === "vendas") { // 1.140.0
        const ids = [...new Set($$("#view .mscreen.vendas .ilist > li:not([hidden]) [data-id]").filter((x) => !x.closest(".zone[hidden]")).map((x) => x.dataset.id))];
        SEL = new Set(ids.length && ids.every((id) => SEL.has(id)) ? [] : ids); selRender();
      } else if (SEL && (base.name === "cons" || base.name === "bens")) { // 1.125.0: nos Consumíveis (1.139.0: e nos Bens), os que aparecem (com a busca, os que casam), ou nenhum
        const ids = [...new Set($$(`#view .mscreen.${base.name} .zone:not([hidden]) .ilist > li:not([hidden]) [data-id]`).map((x) => x.dataset.id))];
        SEL = new Set(ids.length && ids.every((id) => SEL.has(id)) ? [] : ids); selRender();
      } else if (SEL) { // todos os da lista (os que já apareceram e os que vêm com Mostrar mais), ou nenhum
        const pd = searchItems(base.q).list.filter((i) => !isArea(i.room) || isCons(i.room)); // 1.89.0: de um lado só (a casa ou os consumíveis)
        const ld = SEL.size ? isCons(D.itemById.get([...SEL][0]).room) : pd.length ? isCons(pd[0].room) : false;
        const ids = pd.filter((i) => isCons(i.room) === ld).map((i) => i.id);
        SEL = new Set(ids.length && ids.every((id) => SEL.has(id)) ? [] : ids); selRender();
      } break;
      case "export": download(b.dataset.kind); break;
      case "backup-create": createBackup(b); break;
      case "backup-restore": restoreBackup(b.dataset.name); break;
      case "versions": openVersions(); break;
      case "dados-entendi": dadosEntendi(); break; // 1.216.0
      case "backups": openBackups(); break;
      case "news-all": if (b.dataset.todos) newsTodos(b.dataset.so || ""); else startNewsAll(b.dataset.so || ""); break;
      case "par-todos": parTodos(); break;
      case "merc-todos": mercTodos(); break;
      case "man-todos": manTodos(); break;
      case "news-cancel": cancelNewsAll(); break;
      case "news-clear": clearNews(b.dataset.so || ""); break;
      case "erase-all": eraseAll(); break;
      case "apagados": openApagados(); break; // 1.224.0
      case "news-pessoa": toggleNewsPessoa(b.dataset.id); break;
      case "garantia-pessoa": toggleNewsPessoa(b.dataset.id, "garantia"); break; // 1.224.0
      case "news-notify-test": case "recall-notify-test": case "garantia-notify-test":
        b.disabled = true;
        API.post(`api/${{ "recall-notify-test": "recall", "garantia-notify-test": "garantias" }[act] || "news"}/notify-test`, { who: "eu" }).then(() => toast("Aviso enviado para o seu celular."), fail).finally(() => { b.disabled = !!newsTestWhy(); });
        break;
      case "nova-ver": abrirNova(b.dataset.id); break; // 1.215.0: Novidades para ler, no Agora
      case "nota-ver": openCupomFiscal({ pend: b.dataset.id }); break; // e as notas Pendentes de lançamento
      case "nota-dispensar": dispensarNota(b.dataset.id); break;
      case "news-open": { const it = D.itemById.get(b.dataset.id); if (it) openNews(it); break; }
      case "rec-open": { const it = D.itemById.get(b.dataset.id); if (it) openRec(it); break; }
      case "par-open": { const it = D.itemById.get(b.dataset.id); if (it) openPar(it); break; }
      case "merc-open": { const it = D.itemById.get(b.dataset.id); if (it) openMerc(it); break; }
      case "par-faltam": startParLote(null); break;
      case "merc-faltam": startMercLote(null); break;
      case "man-open": { const it = D.itemById.get(b.dataset.id); if (it) openManual(it); break; } // 1.189.0: Recalls e Manuais
      case "man-faltam": startManLote(null); break;
      case "man-clear": clearManuais("manual"); break;
      case "recall-clear": clearManuais("recall"); break;
      case "man-cancel": cancelManLote(); break;
      case "rec-clear": clearPesquisa("recursos"); break;
      case "par-clear": clearPesquisa("pareceres"); break;
      case "merc-clear": clearPesquisa("mercado"); break;
      case "par-cancel": cancelParLote(); break;
      case "merc-cancel": cancelMercLote(); break;
      case "pesq-tab": setPesqTab(b.dataset.tab); break;
      case "apps-ia": openAppsFinder(); break;
      case "apps-novo": openPcNovo(true); break;
      case "pc-ia": openAppsFinder(true); break;
      case "pc-novo": openPcNovo(); break;
      case "app-del": { const a = appDe(b.dataset.id); if (a) removeApp(a); break; }
      case "app-rename": { const a = appDe(b.dataset.id); if (a) openAppName(a); break; }
      case "app-open": { const a = appDe(b.dataset.id); if (a) openAppNews(a); break; }
      case "import-file": { $$("#view .bk-dica").forEach((x) => { x.hidden = false; }); const inp = $("#pick-import"); inp.multiple = MULTI_PICK; inp.click(); break; }
      case "ai-refresh": { const slot = $('#view [data-slot="ai-panel"]'); if (slot) { slot.innerHTML = `<p class="muted">Verificando…</p>`; renderAiPanel(slot, await aiStatus(true)); paintVoiceLead(); } break; }
      case "theme": setTheme(b.dataset.theme); break;
      case "more-tab": setMoreTab(b.dataset.tab); break;
      case "voice": openCatalog({ room: base.name === "room" ? base.id : null, zone: zonaAqui(), voice: true }); break;
      case "chat": openChat(); break;
      case "voice-refresh": { const slot = $('#view [data-slot="voice-panel"]'); if (slot) slot.innerHTML = `<p class="muted">Verificando…</p>`; await loadVoice(true); if (slot && document.contains(slot)) renderVoicePanel(slot); break; }
      case "etiqueta": openEtiqueta(b.dataset.room, b.dataset.zona || ""); break; // 1.226.0, IN-R05
      case "print": if (window.INV_PRINT) toast(window.INV_PRINT); else window.print(); break;
      case "rep-pdf":
        if (window.INV_PRINT) { e.preventDefault(); toast(window.INV_PRINT); }
        else if (base.name === "report" && repSeguro()) { e.preventDefault(); segBaixar(b.getAttribute("download") || ""); } // 1.225.0; a etiqueta também passa por aqui
        else if (baixarNoTopo(b.href, b.getAttribute("download") || "")) { e.preventDefault(); toast("Baixando o PDF…"); }
        break;
      case "rep-tipo": LS.set("reportTipo", b.dataset.v); renderView(false); $(`#rep-tipo-${b.dataset.v}`)?.focus({ preventScroll: true }); break; // 1.225.0
      case "anexo-baixar":
        if (window.INV_EXPORT) { e.preventDefault(); toast(window.INV_EXPORT("anexo")); }
        else if (baixarNoTopo(b.href, b.getAttribute("download") || "")) { e.preventDefault(); toast("Baixando…"); }
        break;
      case "retry": case "de-novo": { // 1.216.0: o que não carregou, de novo: a tela inteira, um cartão da ficha ou os da tela
        const it = sheet && D.itemById.get(sheet.itemId), de = b.dataset.de;
        deNovo(b);
        if (act === "retry") boot();
        else if (de === "tarefas") { TAREFAS.st = null; loadTarefas(it); }
        else if (de === "anotacoes") loadAnotacoes(it);
        else if (de === "compras") { COMPRAS.st = null; loadCompras(it); }
        else if (base.name === "news") loadPesq();
        else loadDataPanels();
        break;
      }
      default: break;
    }
  });
  document.addEventListener("submit", (e) => {
    const f = e.target.closest("[data-form]");
    if (!f) return;
    e.preventDefault();
    if (f.dataset.form === "homesearch") { const q = f.q.value.trim(); focusSearch = true; nav(hashOf({ name: "search", q: q ? { q } : {} })); }
    if (f.dataset.form === "search") { const inp = f.q; if (COARSE) inp.blur(); }
  });
  const onSearchInput = debounce((v) => updateSearch({ q: v }), 120);
  const onRoomFilter = debounce((rid, v) => { roomFilter[rid] = v; const z = $("#zones"); if (z) z.innerHTML = zonesHtml(rid); }, 100);
  document.addEventListener("input", (e) => {
    const t = e.target;
    const k = t.dataset && t.dataset.input;
    if (!k) return;
    if (t.matches(".busca-rapida > input")) $(".busca-x", t.parentNode).hidden = !t.value; // 1.216.0: o X de toda busca
    if (k === "search-q") onSearchInput(t.value);
    else if (k === "room-filter") onRoomFilter(t.dataset.room, t.value);
    else if (k === "apps-busca") { appsDetBusca = t.value; filtraAppsDet(); }
    else if (CADA[k]) { // 1.215.0: o número do Outro (dia ou dias)
      const limpo = t.value.replace(CADA[k].un ? /\D+/g : /[^\d.,]+/g, "");
      if (limpo !== t.value) t.value = limpo;
      if (CADA[k].un) $("[data-cada-un]", t.parentElement).textContent = CADA[k].un[+t.value === 1 ? 0 : 1];
      $(`#${k}-err`).hidden = true;
    }
    else if (k === "home-q" && t.value.trim()) {
      focusSearch = true;
      nav(hashOf({ name: "search", q: { q: t.value } }));
      onRoute(); // já troca de tela aqui, para o teclado do celular continuar aberto
    }
  });
  document.addEventListener("change", async (e) => {
    const t = e.target;
    const k = t.dataset && t.dataset.input;
    if (!k) return;
    if (k === "search-tipo") { // cada tipo tem as suas categorias: a escolhida sai; o cômodo fica se o tipo novo filtra por ele
      base.q = { ...base.q, tipo: t.value, cat: "", ...(filtrosDe(t.value).room ? {} : { room: "" }) };
      try { history.replaceState(history.state, "", hashOf(base)); } catch { /* sem histórico */ }
      renderView(false);
    }
    else if (k === "search-room") updateSearch({ room: t.value });
    else if (k === "search-cat") updateSearch({ cat: t.value });
    else if (k === "search-emp") updateSearch({ emp: t.value });
    else if (k === "rep-photos") { LS.set("reportPhotos", t.checked); renderView(false); }
    else if (k === "rep-items") { LS.set("reportItems", t.checked); renderView(false); }
    else if (k === "rep-cons") { LS.set("reportCons", t.checked); renderView(false); }
    else if (k === "accent" && t.checked) setAccent(t.value);
    else if (k === "accent-daily") setAccentDaily(t.checked);
    else if (k === "ai-entity") {
      try { await API.put("api/settings", { ai_entity: t.value }); S.settings.ai_entity = t.value; const slot = $('#view [data-slot="ai-panel"]'); if (slot) { renderAiPanel(slot, await aiStatus(true)); paintVoiceLead(); } toast("IA para ler fotos e PDFs atualizada"); }
      catch (er) { fail(er); }
    }
    else if (k === "ai-chat") {  // 1.72.0: a IA para conversar
      try { await API.put("api/settings", { ai_chat: t.value }); S.settings.ai_chat = t.value; const slot = $('#view [data-slot="ai-panel"]'); if (slot) { renderAiPanel(slot, await aiStatus(true)); paintVoiceLead(); } toast("IA para conversar atualizada"); }
      catch (er) { fail(er); }
    }
    else if (k === "voice-stt") {
      t.disabled = true;
      try {
        await API.put("api/settings", { voice_stt: t.value });
        await loadVoice(true);
        const slot = $('#view [data-slot="voice-panel"]');
        if (slot) renderVoicePanel(slot);
        toast(S.voice && S.voice.ready ? `Falar agora transcreve com ${S.voice.name || S.voice.engine}` : "Fala para texto atualizada");
      } catch (er) { fail(er); t.disabled = false; }
    }
    else if (k === "ai-search") {
      try { await API.put("api/settings", { ai_search: t.value }); S.settings.ai_search = t.value; aiCache.at = 0; const slot = $('#view [data-slot="ai-panel"]'); if (slot) renderAiPanel(slot, await aiStatus(true)); toast("IA para pesquisar na internet atualizada"); }
      catch (er) { fail(er); }
    }
    else if (CADA[k]) cadaMudou(t); // 1.215.0: o número do Outro
    else if (k === "busca-on") saveBusca(() => API.put("api/settings", { busca: t.checked ? "correria" : "desligado" }), (x) => (x.modo === "correria" ? "Busca com fonte ligada" : "Busca com fonte desligada"));
    // 1.186.0: a conferência de recall, como o Conferir sozinho das Novidades (ligada, a cada 30 dias)
    else if (k === "recall-on") saveBusca(() => API.put("api/settings", { recall_every: t.checked ? 30 : 0 }), (x) => (x.recall_every ? `Conferir recalls sozinho: a cada ${x.recall_every} dias, às ${x.recall_hora}` : "Conferir recalls sozinho desligado"));
    else if (k === "recall-hora") saveBusca(() => API.put("api/settings", { recall_hora: t.value }), (x) => `Conferir recalls às ${x.recall_hora}`);
    else if (k === "recall-aviso") {
      // ligou o aviso sem ninguém escolhido: começa com quem está usando o app (como o das Novidades)
      if (t.checked) await loadPeople();
      const me = (newsPeople || []).find((x) => x.eu), patch = { recall_aviso: t.checked };
      if (t.checked && !((S.busca && S.busca.recall_para) || []).length && me) patch.recall_para = [me.id];
      saveBusca(() => API.put("api/settings", patch), (x) => (x.recall_aviso ? "Aviso no celular ligado" : "Aviso no celular desligado"));
    }
    else if (k === "news-hora") saveNews({ news_hora: t.value }, `Conferir às ${t.value}`);
    else if (k === "app-considerar") considerarApp(t);
    else if (k === "news-pc") { if (await saveNews({ news_pc: t.checked }, t.checked ? "Apps do computador ligados" : "Apps do computador desligados") && t.checked) loadAppsDet(); }
    else if (k === "news-apps") { if (await saveNews({ news_apps: t.checked }, t.checked ? "Apps do celular ligados" : "Apps do celular desligados") && t.checked) loadAppsDet(); }
    else if (k === "news-auto") saveNews({ news_every: t.checked ? 7 : 0 }, t.checked ? `Conferir sozinho: a cada 7 dias, às ${S.settings.news_hora || "10:00"}` : "Conferir sozinho desligado");
    else if (k === "news-aviso") {
      // ligou o aviso sem ninguém escolhido: começa com quem está usando o app (como no GerencIA)
      const me = (newsPeople || []).find((x) => x.eu), patch = { news_aviso: t.checked };
      if (t.checked && !newsPara().length && me) patch.news_para = [me.id];
      saveNews(patch, t.checked ? "Aviso no celular ligado" : "Aviso no celular desligado");
    }
    // 1.224.0: o aviso da garantia que vence, como o das Novidades
    else if (k === "gar-hora") saveNews({ garantia_hora: t.value }, `Avisar às ${t.value}`);
    else if (k === "gar-aviso") {
      if (t.checked) await loadPeople();
      const me = (newsPeople || []).find((x) => x.eu), patch = { garantia_aviso: t.checked };
      if (t.checked && !avisoPara("garantia").length && me) patch.garantia_para = [me.id];
      saveNews(patch, t.checked ? "Aviso da garantia ligado" : "Aviso da garantia desligado");
    }
    else if (k === "ai-on" || k === "zones-on" || k === "sensors-on" || k === "news-on" || k === "bens-on" || k === "itens-on" || k === "cons-on" || k === "consc-on" || k === "correria-on" || k === "deprec-on" || k === "gar-on" || k === "memoria-on" || k === "anx-on" || k === "bk-auto") {
      const key = { "ai-on": "ai", "zones-on": "zones", "news-on": "news", "bens-on": "bens", "itens-on": "itens", "cons-on": "consumiveis", "consc-on": "cons_comodo", "correria-on": "correria", "deprec-on": "deprec", "gar-on": "garantia", "memoria-on": "memoria", "anx-on": "anexos", "bk-auto": "backup_auto" }[k] || "ha_sensors", on = t.checked;
      t.disabled = true;
      try {
        await API.put("api/settings", { [key]: on });
        S.settings[key] = on;
        aiCache.at = 0;
        if (key === "ai" || key === "correria") S.busca = await API.get("api/busca").catch(() => S.busca); // 1.183.0: a busca com fonte depende das duas
        if (key === "correria") loadVoice(true); // 1.221.0: o Gemini do CorrerIA vem e vai na Fala para texto
        if (key === "bens" || key === "deprec" || key === "itens" || key === "consumiveis") derive(); // os bens (ou o valor de hoje) entram ou saem de tudo (patrimônio, busca, gráficos, relatório)
        renderView(false);
        if (on && ["ai", "news", "itens", "bens"].includes(key)) checkRev(); // 1.215.0: as novidades por ler do que voltou
        toast(key === "ai" ? (on ? "IA ligada" : "IA desligada")
          : key === "ha_sensors" ? (on ? "Sensores criados no Home Assistant" : "Sensores desligados: saíram do Home Assistant")
          : key === "news" ? (on ? "Novidades ligadas" : "Novidades desligadas")
          : key === "bens" ? (on ? "Bens ligados" : "Bens desligados")
          : key === "itens" ? (on ? "Itens da casa ligados" : "Itens da casa desligados")
          : key === "consumiveis" ? (on ? "Consumíveis ligados" : "Consumíveis desligados")
          : key === "cons_comodo" ? (on ? "Consumíveis por cômodo ligados" : "Consumíveis por cômodo desligados")
          : key === "correria" ? (on ? "CorrerIA ligado" : "CorrerIA desligado")
          : key === "deprec" ? (on ? "Valor de hoje ligado" : "Valor de hoje desligado")
          : key === "garantia" ? (on ? "Garantia ligada" : "Garantia desligada")
          : key === "memoria" ? (on ? "Anotações na ficha ligadas" : "Anotações na ficha desligadas")
          : key === "anexos" ? (on ? "Anexos ligados" : "Anexos desligados")
          : key === "backup_auto" ? (on ? "Backup sozinho ligado" : "Backup sozinho desligado")
          : on ? "Zonas ligadas" : "Zonas desligadas");
      } catch (er) { t.checked = !on; fail(er); }
      finally { t.disabled = false; }
    }
  });
  // 1.53.0: a text of one line in a box that shows all of it (textarea.grow): Enter doesn't break the line; inside a form
  // it sends the form, as the field of one line did (a field with its own Enter, like the hint for the AI, goes first)
  document.addEventListener("keydown", (e) => {
    const t = e.target;
    if (e.key !== "Enter" || e.shiftKey || e.isComposing || e.defaultPrevented || !(t instanceof HTMLTextAreaElement) || !t.classList.contains("grow")) return;
    e.preventDefault();
    if (t.form && t.form.requestSubmit) t.form.requestSubmit();
  });
  // 1.215.0: o número do Outro vem marcado (escrever troca o de agora), e o Enter grava
  document.addEventListener("focusin", (e) => { const t = e.target; if (t.dataset && CADA[t.dataset.input]) t.setSelectionRange(0, t.value.length); });
  document.addEventListener("error", (e) => { const f = e.target.closest && e.target.closest(".rsg-nota"); if (f) f.remove(); }, true); // 1.225.0: a nota que não abre fica só com o nome, como no PDF
  document.addEventListener("keydown", (e) => { if (e.key === "Enter" && e.target.dataset && CADA[e.target.dataset.input]) { e.preventDefault(); e.target.blur(); } });
  document.addEventListener("keydown", (e) => {
    const tabBtn = e.target.closest && e.target.closest('.more-tabs [role="tab"]');
    if (tabBtn && ["ArrowLeft", "ArrowRight", "Home", "End"].includes(e.key)) {
      e.preventDefault();
      const pesq = tabBtn.dataset.act === "pesq-tab", amados = tabBtn.dataset.act === "amados-ver";
      const keys = (amados ? AMADOS_ABAS : pesq ? pesqTabs() : moreTabs()).map(([k]) => k), i = keys.indexOf(tabBtn.dataset.tab);
      const j = e.key === "Home" ? 0 : e.key === "End" ? keys.length - 1 : (i + (e.key === "ArrowRight" ? 1 : -1) + keys.length) % keys.length;
      (amados ? setAmadosVer : pesq ? setPesqTab : setMoreTab)(keys[j]);
      return;
    }
    if (stack.length) {
      const top = topEntry();
      if ((e.ctrlKey || e.metaKey) && e.key === "Enter" && top.onSubmit) { e.preventDefault(); top.onSubmit(); }
      return;
    }
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    // a busca do Início pode estar com o cursor: "/" nela vazia continua sendo o atalho do Buscar
    if (e.key === "/" && e.target.matches && e.target.matches('[data-input="home-q"]') && !e.target.value) { e.preventDefault(); focusSearch = true; nav("#/buscar"); return; }
    if (e.target.closest && e.target.closest("input, textarea, select, [contenteditable]")) return;
    if (e.key === "/") {
      e.preventDefault();
      // 1.219.0 (a tecla / nos 8 apps): o Procurar da tela em que a pessoa está; sem ele (e no Agora, que leva até lá), o Buscar
      const campo = base.name === "home" ? null : [...$$('#view input[type="search"]')].find((i) => i.offsetWidth);
      if (campo) campo.focus();
      else { focusSearch = true; nav("#/buscar"); }
    } else if (e.key === "n" || e.key === "N") { e.preventDefault(); openEditor({ room: base.name === "room" ? base.id : null, zone: zonaAqui() || null }); }
  });
  // Arrastar para o lado troca de aba no celular, como no ResolvIA e no CronologIA: Agora ⇄ Buscar ⇄ Cômodos ⇄ Mais.
  // Dentro de um cômodo, arrastar para a direita volta para Cômodos; no relatório, para Mais. Não vale começando na
  // borda da tela (é o Voltar do celular), num campo, numa fileira que rola para o lado ou com uma janela aberta.
  const SWIPE_TABS = () => [["home", "#/"], ["search", "#/buscar"], [mainTab(), TIPO[mainTab()][0]], ["menu", "#/mais"]]; // 1.155.0: a 3ª aba é a do tipo
  let swipe = null, slideFrom = 0;
  document.addEventListener("touchstart", (e) => {
    swipe = null;
    if (!e.touches || e.touches.length !== 1 || window.matchMedia("(min-width: 1000px)").matches || document.querySelector("dialog[open]")) return;
    const t = e.touches[0];
    if (t.clientX < 24 || t.clientX > window.innerWidth - 24) return;
    for (let el = e.target instanceof Element ? e.target : e.target.parentElement; el && el !== document.body; el = el.parentElement) {
      if (el.matches("input, textarea, select, [contenteditable], [data-noswipe], .tabbar, .side")) return;
      const st = getComputedStyle(el);
      if ((st.overflowX === "auto" || st.overflowX === "scroll") && el.scrollWidth > el.clientWidth + 2) return;
    }
    swipe = { x: t.clientX, y: t.clientY, at: Date.now() };
  }, { passive: true });
  document.addEventListener("touchend", (e) => {
    const s = swipe;
    swipe = null;
    if (!s || !e.changedTouches || !e.changedTouches.length || document.querySelector("dialog[open]")) return;
    const t = e.changedTouches[0], dx = t.clientX - s.x, dy = t.clientY - s.y;
    if (Math.abs(dx) < 70 || Math.abs(dx) < Math.abs(dy) * 2 || Date.now() - s.at > 800) return;
    const d = dx < 0 ? 1 : -1; // dedo para a esquerda: a próxima aba
    let to = null;
    if (base.name === "room") to = d < 0 ? (base.conferir ? hashOf({ ...base, conferir: false }) : zonaAqui() ? `#/c/${encodeURIComponent(base.id)}` : "#/comodos") : null;
    else if (inMore(base.name) && base.name !== "menu") to = d < 0 ? "#/mais" : null; // Relatório, Novidades, Configurações, Sobre: volta ao menu
    else {
      const tabs = SWIPE_TABS(), i = tabs.findIndex(([n]) => n === base.name), j = i + d;
      if (i >= 0 && j >= 0 && j < tabs.length) to = tabs[j][1];
    }
    if (!to) return;
    slideFrom = d;
    nav(to);
  }, { passive: true });
  document.addEventListener("touchcancel", () => { swipe = null; }, { passive: true });
  window.addEventListener("hashchange", () => { onRoute(); });
  // No Home Assistant, o painel do app (/app/<app>/novidades, o link do aviso) passa o resto do endereço por mensagem:
  // o aviso das novidades abre direto nelas. Cada endereço conta uma vez (a mesma mensagem volta quando a largura muda).
  // 1.90.0: /consumiveis e /comodo/<nome ou id> (o link de uma ronda do CorrerIA): a tela dos consumíveis ou a do cômodo.
  // Antes de os dados chegarem, espera por eles (até 15 s).
  function haOpen(p, vez = 0) {
    if (!S.loaded) { if (vez < 50) setTimeout(() => haOpen(p, vez + 1), 300); return; }
    const nv = /^\/novo\/([a-z_]+)$/.exec(p);
    // 1.141.0: o Adicionar do CorrerIA sem o endereço da janela: a tela do tipo atrás e a janela aberta, com a entrada de sempre
    if (nv) {
      const n = novoDe(nv[1]);
      if (!n) return;
      // a janela abre depois que a tela de trás mudou (o onRoute do hashchange), para a entrada dela ficar por cima
      if (location.hash === n[0]) n[2]();
      else { window.addEventListener("hashchange", () => setTimeout(n[2], 0), { once: true }); nav(n[0]); }
      return;
    }
    const z = /^(\/comodo\/.+?)\/zona\/(.+)$/.exec(p), m = /^\/comodo\/(.+)$/.exec(z ? z[1] : p); // 1.226.0: e a zona (a etiqueta)
    if (p === "/agora") { nav("#/"); return; } // 1.224.0: o aviso de mais de uma garantia
    // 1.138.1: com os consumíveis desligados, o link deles fica onde estava (desde a 1.128.0 caía na rota geral e abria o Mais)
    if (p === "/consumiveis") { if (consOn()) nav("#/consumiveis"); }
    else if (m) {
      let alvo = m[1];
      try { alvo = decodeURIComponent(alvo); } catch { /* fica como veio */ }
      const r = D.rooms.find((x) => x.id === alvo) || D.rooms.find((x) => norm(x.name).trim() === norm(alvo).trim());
      if (r) {
        let nome = z ? z[2] : "";
        try { nome = decodeURIComponent(nome); } catch { /* fica como veio */ }
        const zona = zonaDe(r.id, nome);
        nav(hashOf({ name: "room", id: r.id, q: zona ? { zona } : {} }));
        if (z && !zona) toast(`A zona «${nome}» não tem itens. Este é o cômodo todo.`);
      } else toast("Este cômodo não existe mais.", { error: true });
    }
    // 1.128.0: as telas da barra lateral (a aba nova do botão do meio do mouse): o resto do endereço é a rota da tela
    // 1.186.0: a página de um item (/i/<id>, o aviso de um recall)
    else if (/^\/([ci]\/[^/]+|[a-z]+(\/[a-z]+)?)$/.test(p)) nav(`#${p}`);
  }
  if (window.INV_TESTE === true) window.__haOpen = haOpen; // só nos testes
  if (window.parent !== window && !PREVIEW && !JANELA) { // 1.141.0: na janela do CorrerIA, o caminho é dele
    let haPath = null;
    window.addEventListener("message", (e) => {
      if (e.source !== window.parent || (e.origin && e.origin !== location.origin) || !e.data || e.data.type !== "home-assistant/properties") return;
      const p = String((e.data.route && e.data.route.path) || "").replace(/\/+$/, "");
      if (p === haPath) return;
      haPath = p;
      if (p === "/novidades" || p === "/pesquisas") nav(`#${p}`);
      else haOpen(p);
    });
    try { window.parent.postMessage({ type: "home-assistant/subscribe-properties" }, "*"); } catch { /* fora do Home Assistant */ }
  }

  // atualização quando outro aparelho mexer no inventário
  async function checkRev() {
    if (document.hidden || !S.loaded || PREVIEW) return;
    if (contaDia && contaDia !== new Date().toDateString()) pintaAgora(); // 1.215.0: virou o dia com a tela aberta
    conferirLista();
    try {
      const desde = Date.now(), r = await API.get("api/rev");
      if (r && usaPend("novas", r.novas, desde)) pintaAgora(); // 1.215.0: a conferência sozinha achou uma, ou outro aparelho leu
      if (r) poeNotas(r.notas, desde); // outro aparelho leu, lançou ou dispensou uma nota
      if (r && "correria_uso" in r) { // o CorrerIA leu algo (uma leitura não muda a rev): a linha de Integrações diz quando
        S.correriaUso = r.correria_uso || null;
        const el = $('#view [data-slot="correria-uso"]');
        if (el) el.textContent = correriaUsoTxt();
      }
      if (r && (r.rev !== S.rev || (r.nao_abriu === true) !== S.naoAbriu || (r.voltou || "") !== S.voltou)) { // 1.216.0: e o aviso dos dados
        if (stack.some((m) => !m.routed)) { S.stale = true; return; }
        await loadData();
        refreshAll();
      }
    } catch { /* tenta de novo depois */ }
  }
  setInterval(checkRev, 30000);
  document.addEventListener("visibilitychange", checkRev);
  // 1.216.0: o que não carregou por falta de conexão carrega sozinho na volta: a cada 5 segundos, com a tela à vista, e quando o
  // aparelho diz que a rede voltou. É o toque no Tentar de novo (na tela, um só: ele refaz todos os cartões). Se o app responde e
  // o cartão não carrega mesmo assim, a espera dobra a cada vez, até um minuto. Com algo escrito num campo da tela e ainda não
  // salvo (uma chave das Integrações), espera o toque: refazer os cartões apagaria o que a pessoa escreveu
  const VOLTA = { passo: 5, quando: 0 };
  const porSalvar = () => $$("#view :is(input[type=text], input[type=password], input[type=number], textarea)").some((c) => c.value !== c.defaultValue);
  async function conferirVolta(e) {
    const quais = () => [!porSalvar() && $("#view [data-volta] .btn"), ...$$("dialog [data-volta] .btn")].filter((b) => b && !b.disabled);
    if (document.hidden || !quais().length || (!e && Date.now() < VOLTA.quando)) return;
    try { await API.get("api/rev"); } catch { VOLTA.passo = 5; return; }
    VOLTA.passo = Math.min(VOLTA.passo * 2, 60);
    VOLTA.quando = Date.now() + VOLTA.passo * 1000;
    quais().forEach((b) => b.click());
  }
  setInterval(conferirVolta, 5000);
  window.addEventListener("online", conferirVolta);

  // ------------------------------------------------------------------ início
  async function boot() {
    const view = $("#view");
    try {
      await loadData();
    } catch (e) {
      view.innerHTML = `<div class="empty"${e.semRede ? " data-volta" : ""}>${emptyMark()}<h2>${e.semRede ? esc(e.curto) : "Não consegui abrir o inventário"}</h2>${e.semRede ? "" : `<p>${esc(e.message)}</p>`}<div class="acts"><button type="button" class="btn" data-act="retry">${ic("refresh")}Tentar de novo</button></div></div>`;
      return;
    }
    if (JANELA) { abrirJanelaNovo(); return; } // 1.141.0: só a janela de cadastro, sem a tela atrás
    confVolta();
    onRoute();
    loadVoice();
  }

  // ------------------------------------------------------------------ 1.196.0: Cupom fiscal (NFC-e / NF-e)
  function openCupomFiscal(opts = {}) {
    const st = {
      passo: "inicio", url: String(opts.url || "").trim(), chave: "", modelo: "", ocupado: "", erro: "", info: "",
      chrome: { disponivel: false, ligado: false, pronto: false, tela: "" },
      gerencia: { ligado: false, contas: [], categorias: [] }, estadoOk: false,
      soGasto: false, // 1.215.0: uma nota que já entrou aqui e cujo gasto não entrou no GerencIA: só o passo do gasto
      ger: { ativo: false, descricao: "", valor: "", conta: "", categoria: "", cartao: false, parcelas: 1 },
      iaOn: aiOn(), comodos: D.rooms.map((r) => ({ id: r.id, name: r.name })),
      nota: null, itens: [], room: opts.room || (D.rooms[0] ? D.rooms[0].id : ""),
      resultado: null, qrAtivo: false, qrStream: null, qrTimer: null,
      chromeTimer: null, chromeObs: null, pendenteUrl: "", chromeAberto: false,
    };
    const pararQr = () => {
      st.qrAtivo = false;
      if (st.qrTimer) { clearTimeout(st.qrTimer); st.qrTimer = null; }
      if (st.qrStream) { st.qrStream.getTracks().forEach((t) => t.stop()); st.qrStream = null; }
    };
    const pararChrome = () => {
      if (st.chromeTimer) { clearInterval(st.chromeTimer); st.chromeTimer = null; }
      if (st.chromeObs) { st.chromeObs.disconnect(); st.chromeObs = null; }
      if (st.chromeAberto) { st.chromeAberto = false; API.post("api/nfce/restaurar", {}).catch(() => {}); }
    };
    const voltarInicio = () => {
      pararQr(); pararChrome();
      st.passo = "inicio"; st.erro = ""; st.info = ""; st.ocupado = ""; st.soGasto = false;
      pintar();
    };
    const voltarPasso = () => {
      if (st.passo === "financeiro" && !st.soGasto) {
        st.passo = "revisar"; st.erro = ""; st.info = ""; st.ocupado = "";
        pintar();
        return;
      }
      voltarInicio();
    };
    const entry = openDialog({
      // 1.205.0 (o dono, com o print da Nota fiscal: "pode aumentar a largura da tela"): a janela larga das de adicionar
      // (PADROES.md, «Janelas largas»: até 1280 px no computador), já ao abrir: o corpo daqui é desenhado depois, sem os campos
      // que o openDialog conta, e a janela fica com a mesma largura em todos os passos
      cls: "modal nfce-modal larga", label: "Nota fiscal",
      html: `<div class="dlg"><div class="dlg-h"><button type="button" class="btn ghost icon nfce-voltar-h" data-nfce="voltar-passo" aria-label="Voltar" title="Voltar" hidden>${ic("back")}</button><h2>${dlgT("receipt", "Nota fiscal")}</h2><button type="button" class="btn ghost icon" data-nfce="fechar" tabindex="-1" aria-label="Fechar">${ic("close")}</button></div>
        <div class="dlg-b nfce-corpo"></div><div class="dlg-f nfce-pe"></div></div>`,
      onClose: () => { pararQr(); pararChrome(); notasJanela = null; },
      over: () => st.passo !== "inicio",
      backOver: () => voltarPasso(),
      // 1.226.4: o que a pessoa mudou na conferência ou no gasto não some sem perguntar (a nota já está guardada)
      guard: async () => !st.mexeu || !["revisar", "financeiro"].includes(st.passo)
        || confirmBox({ title: "Descartar as mudanças?", body: "O que você mudou nesta nota não foi salvo.", ok: "Descartar", cancel: "Continuar" }),
    });
    const corpo = $(".nfce-corpo", entry.dlg);
    const pe = $(".nfce-pe", entry.dlg); // 1.223.0: os botões da revisão, do gasto e do fim, sempre à vista no fim da janela
    const btVoltarH = $(".nfce-voltar-h", entry.dlg);

    const parseValorGer = (txt) => {
      const limpo = String(txt || "").replace(/[^\d.,]/g, "");
      if (!limpo) return 0;
      const num = limpo.includes(",") ? limpo.replace(/\./g, "").replace(",", ".") : limpo;
      const v = Number(num);
      return Number.isFinite(v) && v > 0 ? Math.round(v * 100) / 100 : 0;
    };
    // 1.206.0 (o dono: "se eu seleciono cartão de crédito não deveria trazer somente os bancos com cartão de crédito?"): no
    // Cartão de crédito, só as contas com cartão; no À vista / PIX / Débito, as que aceitam débito (como o cartoes_da_conta
    // do GerencIA: o crédito com o «cartao», o débito sem o «debito: false»)
    const contasDaForma = (contas, cred) => (contas || []).filter((c) => (cred ? !!c.cartao : c.debito !== false));
    const iniciarGerForm = () => {
      const n = st.nota || {}, g = st.gerencia || {};
      const contas = Array.isArray(g.contas) ? g.contas : [];
      const cats = Array.isArray(g.categorias) ? g.categorias : [];
      const ehCred = !!(n.pagamento && n.pagamento.meio === "credito");
      const contaPad = (contasDaForma(contas, ehCred)[0] || {}).id || "";
      const rxCat = (n.modelo || st.modelo) === "55" ? /casa|moradia|compras|eletr|util/i : /supermercado|mercado|alimenta/i;
      const catPad = (cats.find((c) => rxCat.test(c.nome)) || cats[0] || {}).id || "";
      st.ger = {
        ativo: !!(g.ligado && (st.soGasto || (!n.lancado_gerencia && Number(n.total) > 0))),
        descricao: n.emitente || "Compra",
        valor: Number(n.total) > 0 ? Number(n.total).toFixed(2).replace(".", ",") : "",
        conta: contaPad,
        categoria: catPad,
        cartao: ehCred,
        parcelas: 1,
      };
    };
    const carregarEstado = async () => {
      try {
        const desde = Date.now(), d = await API.get("api/nfce/estado");
        st.chrome = d.chrome || st.chrome;
        if (d.gerencia && typeof d.gerencia === "object") {
          st.gerencia = d.gerencia;
          if (st.nota) iniciarGerForm();
        }
        poeNotas(d.pendentes, desde);
        st.iaOn = !!d.ia_on;
        if (Array.isArray(d.comodos) && d.comodos.length) {
          st.comodos = d.comodos;
          if (!st.room || !st.comodos.some((c) => c.id === st.room)) st.room = st.comodos[0].id;
        }
      } catch (_) {}
      st.estadoOk = true;
      pintar();
    };

    const ligarChrome = async () => {
      try {
        const r = await API.post("api/nfce/ligar", {});
        st.chrome = { ...st.chrome, ...r };
        if (r.pronto) {
          if (st.pendenteUrl) {
            const u = st.pendenteUrl; st.pendenteUrl = "";
            await API.post("api/nfce/abrir", { url: u }).catch((e) => { st.erro = e.message; });
          }
          pintar(); return;
        }
        if (st.chromeTimer) clearInterval(st.chromeTimer);
        st.chromeTimer = setInterval(async () => {
          try {
            const e2 = await API.get("api/nfce/estado");
            st.chrome = e2.chrome || st.chrome;
            if (st.chrome.pronto) {
              clearInterval(st.chromeTimer); st.chromeTimer = null;
              if (st.pendenteUrl) {
                const u = st.pendenteUrl; st.pendenteUrl = "";
                await API.post("api/nfce/abrir", { url: u }).catch((e) => { st.erro = e.message; });
              }
              pintar();
            }
          } catch (_) {}
        }, 1200);
      } catch (e) {
        st.erro = e.message || "Não consegui ligar o Chrome virtual.";
        st.passo = "inicio";
      }
      pintar();
    };

    // 1.226.0, IN-R46: o código lido é o de um produto, e não o da nota: o consumível dele, com a validade e o lote
    const doProduto = (c) => {
      pararQr();
      if (consOn()) { finalizeTroca(entry, () => abrirPeloCodigo(c)); return; }
      st.erro = "Este código é de um produto, e não de uma nota fiscal."; pintar();
    };
    // guardada: uma das Pendentes de lançamento, que já está no servidor
    const abrirNoChrome = async (raw, guardada = false) => {
      const txt = String(raw != null ? raw : st.url || "").trim(), prod = guardada ? null : window.gs1.ler(txt);
      st.url = txt; st.erro = ""; st.info = "";
      if (prod) { doProduto(prod); return; }
      if (!txt) { st.erro = "Cole o link do QR Code ou os 44 números da nota."; pintar(); return; }
      pararQr();
      st.ocupado = guardada ? "Abrindo a nota…" : "Abrindo no Chrome virtual…"; pintar();
      try {
        const r = await API.post("api/nfce/abrir", { url: txt });
        st.ocupado = "";
        st.chave = r.chave || st.chave;
        st.modelo = r.modelo || st.modelo;
        if (r.em_cache && r.nota) {
          aplicarNota(r.nota, guardada ? "" : "Esta nota já estava guardada.");
          return;
        }
        st.chrome = { ...st.chrome, ...(r.chrome || {}), tela: r.tela || st.chrome.tela };
        st.passo = "chrome";
        st.chromeAberto = true;
        if (r.aguardando) { st.pendenteUrl = r.url || txt; ligarChrome(); }
        else { st.chrome.pronto = true; }
      } catch (e) { st.ocupado = ""; st.erro = e.message || "Não consegui abrir a nota."; }
      pintar();
    };

    const iniciarQr = async () => {
      st.erro = ""; st.info = "";
      if (!leCodigos()) {
        st.erro = "Este navegador não lê QR Code. Leia com a câmera do celular e cole o link aqui.";
        pintar(); return;
      }
      try {
        const det = await leitorDe([...window.gs1.FORMATOS, "itf"]);
        st.qrStream = await abrirCamera();
        if (!document.contains(entry.dlg)) { pararQr(); return; } // fechou a janela enquanto a câmera abria
        st.qrAtivo = true; pintar();
        const ler = async () => {
          if (!st.qrAtivo) return;
          const vid = $("#nfce-qr-vid", entry.dlg);
          if (vid && vid.readyState >= 2) {
            try {
              const cods = (await det.detect(vid)).map((c) => String(c.rawValue || "").trim()).filter(Boolean);
              if (!st.qrAtivo) return;
              if (cods.length) {
                const val = cods.find((t) => !window.gs1.ler(t)); // a nota antes; só com códigos de produto, o consumível
                if (!val) { doProduto(window.gs1.melhor(cods)); return; }
                pararQr(); st.url = val;
                if (st.chrome.disponivel && st.chrome.ligado && st.chrome.tela) abrirNoChrome(val);
                else pintar();
                return;
              }
            } catch (_) {}
          }
          st.qrTimer = setTimeout(ler, 350);
        };
        st.qrTimer = setTimeout(ler, 400);
      } catch (_) {
        pararQr();
        st.erro = "Não consegui abrir a câmera. Permita o acesso ou cole o link do QR Code.";
        pintar();
      }
    };

    // 1.212.0 (o dono: "Ler NFce já com opção de colocar quando repor em um botão ao lado"): o Quando repor de cada consumível
    // já vem com a duração do consumível de mesmo nome, se a casa tem um
    const durDe = (nome) => { const n = norm(nome).trim(); const c = n && (S.items || []).find((x) => isCons(x.room) && norm(x.name).trim() === n && Number(x.dur) > 0); return c ? Number(c.dur) : 0; };
    /* 1.216.0 (a revisão da primeira versão: cada compra de café virava mais um consumível com o mesmo nome): o consumível que a
       casa já tem, pelo código de barras (a nota o deixa nos detalhes) ou pelo mesmo nome; CASA é montado a cada desenho */
    const semZero = (e) => String(e || "").replace(/^0+/, "");
    let CASA = { ean: new Map(), nome: new Map() };
    const verCasa = () => {
      CASA = { ean: new Map(), nome: new Map() };
      const uso = S.items.filter((x) => isCons(x.room) && !x.archived);
      const por = (x, nome, eans) => {
        for (const e of eans) if (!CASA.ean.has(semZero(e))) CASA.ean.set(semZero(e), x);
        const n = norm(nome).trim();
        if (n && !CASA.nome.has(n)) CASA.nome.set(n, x);
      };
      for (const x of uso) por(x, x.name, [...String(x.details || "").matchAll(/\bEAN (\d{8,14})\b/g)].map((m) => m[1]));
      for (const x of uso) for (const y of x.joined || []) por(x, y.name, y.ean || []); // 1.224.0: quem o Juntar pôs nele, depois de quem tem o nome
    };
    const naCasa = (it) => (it.ean && CASA.ean.get(semZero(it.ean))) || CASA.nome.get(norm(it.nome).trim()) || null;
    const temDe = (it) => (it.destino === "consumivel" && consOn() && !it.ignorado && naCasa(it)) || null;
    const renovaDe = (it) => (it.renovar !== false ? temDe(it) : null);
    const temTxt = (it, tem) => `Você já tem: renovar${tem && norm(tem.name).trim() !== norm(it.nome).trim() ? ` ${tem.name}` : ""}`;
    const textoAdicionar = () => {
      const sel = st.itens.filter((i) => i.ok && i.nome.trim()), cons = sel.filter((i) => i.destino === "consumivel");
      const nRen = cons.filter(renovaDe).length, nCons = cons.length - nRen, nIt = sel.length - cons.length;
      return !sel.length ? "Marque os itens"
        : nRen ? (nCons + nIt ? `Adicionar ${nCons + nIt} e renovar ${nRen}` : `Renovar ${plural(nRen, "consumível", "consumíveis")}`)
        : `Adicionar ${[nCons && plural(nCons, "consumível", "consumíveis"), nIt && plural(nIt, "item", "itens")].filter(Boolean).join(" e ")}`;
    };
    // o nome mudou: a linha diz na hora se a casa já tem, sem redesenhar (o cursor fica no campo)
    const conferirTem = (idx) => {
      const li = $(`[data-nfce-li="${idx}"]`, corpo), it = st.itens[idx], c = $(".nfce-tem", li), add = $('[data-nfce="salvar"] span', pe);
      if (c) {
        const tem = temDe(it), dur = $(".nfce-dur", li);
        c.hidden = !tem; $("span", c).textContent = temTxt(it, tem);
        dur.hidden = !!durNum((renovaDe(it) || {}).dur);
        if (dur.hidden && st.durAberto === idx) { st.durAberto = -1; const o = $(".nfce-dur-ops", li); if (o) o.remove(); }
      }
      if (add) add.textContent = textoAdicionar();
    };
    const aplicarNota = (nota, infoExtra = "") => {
      st.nota = nota; st.mexeu = false;
      // 1.216.0: a nota que já entrou aqui diz quando, e nada vem marcado; o que entrou leva o selo
      const ja = nota.lancado_inventario, jaNomes = new Set((ja && ja.linhas) || []);
      verCasa();
      // 1.212.0 (o dono: "deixar fora alguns ncms e tipos por padrão, tipo alface… já deveria trazer desmarcado"): o que casa
      // com o Nunca controlar (Configurações › Opções › Nota fiscal) vem desmarcado, com o selo
      st.itens = (nota.itens || []).map((it) => ({
        ok: !it.ignorado && !ja, ignorado: it.ignorado || "", nome: it.nome || "", nome_original: it.nome_original || it.nome || "",
        entrou: jaNomes.has(it.nome_original || it.nome || ""),
        qtd: it.qtd || 1, un: it.un || "UN", valor: it.preco_total || 0,
        ean: it.ean || "", ean_achado: !!it.ean_achado, ean_fonte: it.ean_fonte || "",
        ia_achado: !!it.ia_achado, cat: it.cat || "", ncm: it.ncm || "", foto: !!it.foto, dur: durDe(it.nome),
        destino: !consOn() ? "item" : !itensOn() ? "consumivel" : (it.destino === "item" && !naCasa(it) ? "item" : "consumivel"),
      }));
      st.soGasto = !!nota.falta_gasto;
      st.durAberto = st.ignOps = -1;  // as escolhas abertas eram de uma linha da outra nota
      st.passo = st.soGasto ? "financeiro" : "revisar"; st.erro = ""; st.ocupado = "";
      st.info = st.soGasto || ja ? "" : infoExtra || (nota.ean_achados ? `${nota.ean_achados} ${nota.ean_achados === 1 ? "produto identificado" : "produtos identificados"} pelo código de barras.` : "");
      iniciarGerForm();
      pintar();
    };

    const lerArquivo = async (arq) => {
      if (!arq) return;
      st.erro = ""; st.info = ""; st.ocupado = "Lendo o arquivo…"; pintar();
      try {
        const txt = await arq.text();
        const r = await API.post("api/nfce/ler", { conteudo: txt });
        poeNotas(r.pendentes);
        aplicarNota(r.nota);
      } catch (e) { st.ocupado = ""; st.erro = e.message || "Não consegui ler este arquivo."; pintar(); }
    };

    const lerChrome = async () => {
      st.erro = ""; st.info = ""; st.ocupado = "Lendo a nota…"; pintar();
      try {
        const r = await API.post("api/nfce/ler", { url: st.url });
        poeNotas(r.pendentes);
        aplicarNota(r.nota);
      } catch (e) { st.ocupado = ""; st.erro = e.message || "Não consegui ler a nota aberta."; pintar(); }
    };

    const completarNomes = async () => {
      const idxs = st.itens.reduce((acc, it, i) => { if (it.ok && !it.ean_achado && !it.ia_achado) acc.push(i); return acc; }, []);
      if (!idxs.length) { st.erro = "Marque pelo menos um item pendente para completar."; pintar(); return; }
      st.erro = ""; st.info = ""; st.ocupado = "Identificando nomes completos…"; pintar();
      try {
        const r = await API.post("api/nfce/identificar", {
          chave: (st.nota && st.nota.chave) || st.chave || "",
          indices: idxs,
          itens: idxs.map((i) => st.itens[i]),
        });
        if (Array.isArray(r.itens)) {
          idxs.forEach((origIdx, pos) => {
            const ret = r.itens[pos], it = st.itens[origIdx];
            if (!ret || !it) return;
            st.itens[origIdx] = {
              ...it,
              nome: ret.nome || it.nome,
              ean: ret.ean || it.ean,
              ean_achado: !!ret.ean_achado,
              ean_fonte: ret.ean_fonte || it.ean_fonte,
              ia_achado: !!ret.ia_achado,
              cat: ret.cat || it.cat,
              foto: !!ret.foto || it.foto, ncm: ret.ncm || it.ncm,
              ignorado: ret.ignorado || "", ok: ret.ignorado && !it.ignorado ? false : it.ok,
              dur: it.dur || durDe(ret.nome || it.nome),
              destino: !consOn() ? "item" : !itensOn() ? "consumivel" : (ret.destino === "item" ? "item" : ret.destino === "consumivel" ? "consumivel" : it.destino),
            };
          });
        }
        const partes = [];
        if (r.ean_achados) partes.push(`${r.ean_achados} pelo código de barras`);
        if (r.ia_achados) partes.push(`${r.ia_achados} pela IA`);
        st.info = partes.length ? `Nomes completos identificados: ${partes.join(" e ")}.` : "Nenhum nome novo encontrado para completar.";
        st.ocupado = "";
      } catch (e) { st.ocupado = ""; st.erro = e.message || "Não consegui completar os nomes."; }
      pintar();
    };

    // 1.215.0: o Quando repor de um item: o nome do botão, o Outro (também o de um consumível da casa que não é um dos prontos) e o
    // número escrito vezes a unidade (fora de 1 dia a 10 anos, nada)
    const durNome = (it) => (durNum(it.dur) ? `Em ${durText(it.dur)}` : "Quando repor");
    const durRotulo = (it) => `Quando repor ${it.nome}${durNum(it.dur) ? `: em ${durText(it.dur)}` : ""}`;
    const durLivre = (it) => !!it.durOutro || (!!durNum(it.dur) && !DURS.some(([k]) => k === durNum(it.dur)));
    const durConta = (it) => { it.dur = durNum((+it.durN || 0) * (+it.durU || 30)); };
    // um número fora da faixa não passa em silêncio: a linha abre no campo dele, com a faixa
    const durErrada = () => {
      const idx = st.itens.findIndex((i) => i.ok && i.nome.trim() && i.destino === "consumivel" && !i.ignorado && i.durOutro && String(i.durN || "") && !i.dur);
      if (idx < 0) return false;
      st.durAberto = idx; st.ignOps = -1; pintar();
      const c = $(`[data-nfce-durn="${idx}"]`, corpo);
      $(".err", c.closest(".sub-box")).hidden = false;
      recusar(c);
      return true;
    };

    const prosseguirFinanceiro = () => {
      const sel = st.itens.filter((i) => i.ok && i.nome.trim());
      if (!sel.length) { st.erro = "Marque pelo menos um item para continuar."; pintar(); return; }
      const temItem = sel.some((i) => i.destino === "item");
      if (temItem && !st.room) { st.erro = "Escolha o cômodo para os itens da casa."; pintar(); return; }
      st.erro = "";
      if (durErrada()) return;
      st.info = ""; st.passo = "financeiro";
      pintar();
    };

    const gastoCorpo = (valor) => ({
      ativo: true,
      descricao: String(st.ger.descricao || (st.nota && st.nota.emitente) || "Compra").trim(),
      valor,
      conta: st.ger.conta || "",
      categoria: st.ger.categoria || "",
      cartao: !!st.ger.cartao,
      parcelas: st.ger.cartao ? Math.max(1, Number(st.ger.parcelas) || 1) : 1,
    });
    // 1.215.0: os itens já entraram e o gasto não: só ele, de novo
    const lancarGasto = async () => {
      const valor = parseValorGer(st.ger.valor);
      if (valor <= 0) { st.erro = "Informe o valor da compra para lançar no GerencIA."; pintar(); return; }
      st.erro = ""; st.ocupado = "Lançando no GerencIA…"; pintar();
      try {
        const r = await API.post("api/nfce/gasto", { chave: st.nota.chave || st.chave, gerencia: gastoCorpo(valor) });
        poeNotas(r.pendentes);
        if (r.gerencia_ok) { st.resultado = r; st.passo = "feito"; toast("Gasto lançado no GerencIA"); }
        else st.erro = r.gerencia_duvida ? r.gerencia_erro : `O gasto não entrou. ${r.gerencia_erro}`;
      } catch (e) { st.erro = e.message || "Não consegui lançar o gasto."; }
      st.ocupado = "";
      pintar();
    };

    const salvar = async () => {
      if (st.soGasto) { lancarGasto(); return; }
      const sel = st.itens.filter((i) => i.ok && i.nome.trim());
      if (!sel.length) { st.erro = "Marque pelo menos um item para adicionar."; pintar(); return; }
      const temItem = sel.some((i) => i.destino === "item");
      if (temItem && !st.room) { st.erro = "Escolha o cômodo para os itens da casa."; pintar(); return; }
      if (durErrada()) return;
      const gerAtivo = !!(st.gerencia.ligado && st.ger.ativo);
      const valGer = gerAtivo ? parseValorGer(st.ger.valor) : 0;
      if (gerAtivo && valGer <= 0) { st.erro = "Informe o valor da compra para lançar no GerencIA (ou desligue o lançamento)."; pintar(); return; }
      st.erro = ""; st.info = ""; st.ocupado = gerAtivo ? "Adicionando no InventarIA e lançando no GerencIA…" : "Adicionando no InventarIA…"; pintar();
      // 1.212.0: a foto do produto achado pelo código de barras vai junto (uma que não baixar fica de fora, sem parar o resto)
      verCasa();
      const renova = sel.map(renovaDe);  // 1.216.0: o que a casa já tem recomeça a contar, em vez de entrar repetido
      const fotos = await Promise.all(sel.map(async (i, k) => {
        if (!i.foto || !i.ean || renova[k]) return "";
        try { const r = await fetch(`api/nfce/foto?ean=${encodeURIComponent(i.ean)}`, { credentials: "same-origin" }); if (!r.ok) return ""; return await uploadPhoto(await r.blob()); } catch (_) { return ""; }
      }));
      try {
        const r = await API.post("api/nfce/salvar", {
          emitente: (st.nota && st.nota.emitente) || "",
          data: (st.nota && st.nota.data) || "",
          modelo: (st.nota && st.nota.modelo) || st.modelo || "",
          chave: (st.nota && st.nota.chave) || st.chave || "",
          ja: ((st.nota && st.nota.lancado_inventario) || {}).em || 0,
          room: st.room,
          itens: sel.map((i, k) => ({ nome: i.nome.trim(), nome_original: i.nome_original, qtd: i.qtd, un: i.un, valor: i.valor, destino: i.destino, ean: i.ean, cat: i.cat,
            ...(i.destino === "consumivel" && i.dur ? { dur: i.dur } : {}), ...(renova[k] ? { renovar: renova[k].id } : fotos[k] ? { foto: fotos[k] } : {}) })),
          gerencia: gerAtivo ? gastoCorpo(valGer) : null,
        });
        setRev(r.rev);
        if (Array.isArray(r.rooms)) S.rooms = r.rooms;
        if (Array.isArray(r.items)) r.items.forEach((it) => { S.items.push(it); if (JANELA) janelaAdicionou(it.name, it.id); });
        if (Array.isArray(r.mudados)) r.mudados.forEach((it) => { upsertItem(it); if (JANELA) janelaAdicionou(it.name, it.id); });
        poeNotas(r.pendentes);
        derive(); refreshAll();
        st.ocupado = ""; st.resultado = r; st.passo = "feito";
        const novos = [], msg = [];
        if (r.consumiveis) novos.push(plural(r.consumiveis, "consumível", "consumíveis"));
        if (r.itens) novos.push(plural(r.itens, "item", "itens"));
        if (novos.length) msg.push(`Adicionados: ${novos.join(" e ")}`);
        if (r.renovados) msg.push(`Renovados: ${novos.length ? r.renovados : plural(r.renovados, "consumível", "consumíveis")}`);
        if (r.gerencia_ok) msg.push("Gasto no GerencIA");
        toast(msg.join(". "));
      } catch (e) { st.ocupado = ""; st.erro = e.message || "Não consegui adicionar os itens."; }
      pintar();
    };

    // 1.214.0: a rolagem da janela fica onde estava, com o elemento do seletor no mesmo lugar da tela
    function pintarParado(sel) {
      const a = $(sel, corpo), y0 = a ? a.getBoundingClientRect().top : null;
      pintar();
      const b = $(sel, corpo);
      if (y0 == null || !b) return;
      let sc = corpo;
      while (sc && sc !== document.body && !(/(auto|scroll)/.test(getComputedStyle(sc).overflowY) && sc.scrollHeight > sc.clientHeight)) sc = sc.parentElement;
      const d = b.getBoundingClientRect().top - y0;
      if (Math.abs(d) < 1) return;
      if (sc && sc !== document.body) sc.scrollTop += d; else window.scrollBy(0, d);
    }
    // 1.214.0: o Ignorar põe o EAN (ou o nome, sem ele) no Nunca controlar e o item vai para os Ignorados; Consumível ou Item
    // num ignorado tira a regra dele. O mesmo casamento do servidor (nfce.ignorado), para marcar na hora os outros da nota
    const saN = (x) => norm(x).replace(/[^a-z0-9]+/g, " ").trim();
    function regraNf(it, regras) {
      const ncm = String(it.ncm || "").replace(/\D/g, ""), ean = String(it.ean || "").replace(/\D/g, "").replace(/^0+/, "");
      const nomes = ` ${saN(it.nome)} | ${saN(it.nome_original)}`;
      for (const r of regras) {
        if (/^\d{12,14}$/.test(r)) { if (ean && ean === r.replace(/^0+/, "")) return r; }
        else if (/^\d+$/.test(r)) { if (ncm && ncm.startsWith(r)) return r; }
        else if (saN(r) && nomes.includes(` ${saN(r)}`)) return r;
      }
      return "";
    }
    // 1.223.0 (o dono: "dai posso querer direto da tela NFCe tirar a NCM inteira (ignorar)"): com o NCM (8 números; só zeros ou só
    // noves é a loja que não tem), o Ignorar pergunta: só este produto ou todo o NCM. O ignorado por um NCM diz qual, na linha dele
    const ncmDe = (it) => { const n = String(it.ncm || "").replace(/\D/g, ""); return /^\d{8}$/.test(n) && !/^(0+|9+)$/.test(n) ? n : ""; };
    const regraNcm = (it) => (it.ignorado ? regraNf(it, (S.settings.nfce_ignorar || []).filter(ehNcm)) || (ehNcm(it.ignorado) ? it.ignorado : "") : "");
    const doNcm = (r) => st.itens.filter((i) => regraNf(i, [r])).length;
    const ncmQtd = (r, n) => `NCM ${ncmTxt(r)} · ${plural(n, "item", "itens")}`;
    async function gravarIgnorar(lista) {
      const out = await API.put("api/settings", { nfce_ignorar: lista });
      S.settings.nfce_ignorar = (out && out.nfce_ignorar) || lista;
      const regras = S.settings.nfce_ignorar;
      st.itens.forEach((i) => { const r = regraNf(i, regras); if (r && !i.ignorado) i.ok = false; else if (!r && i.ignorado) i.ok = true; i.ignorado = r; });
    }
    async function nfceIgnorarItem(idx, ncm = "") {
      const it = st.itens[idx];
      if (!it || it.ignorado) return;
      const ean = String(it.ean || "").replace(/\D/g, ""), regra = ncm || (/^\d{12,14}$/.test(ean) ? ean : it.nome.replace(/\s+/g, " ").trim().slice(0, 60));
      if (!regra) return;
      const l = S.settings.nfce_ignorar || [];
      // a linha de baixo fica onde estava (a ignorada vai para o fim, fechada; com ela, as outras que a regra pega)
      const viz = st.itens.map((x, i) => i).filter((i) => i !== idx && !st.itens[i].ignorado && !regraNf(st.itens[i], [regra])), prox = viz.find((i) => i > idx) ?? viz.reverse().find((i) => i < idx);
      try {
        await gravarIgnorar(l.some((r) => norm(r) === norm(regra)) ? l : [...l, regra]);
        if (!it.ignorado) { it.ignorado = regra; it.ok = false; }
      } catch (er) { toast(er.message || "Não consegui gravar."); return; }
      st.ignOps = -1;
      if (prox != null) pintarParado(`[data-nfce-li="${prox}"]`); else pintar();
      toast(`Nunca controlar: ${ncm ? ncmQtd(ncm, doNcm(ncm)) : it.nome}`);
    }
    async function nfceControlar(idx) {
      const it = st.itens[idx], r = it && it.ignorado;
      if (!r) return;
      const ncm = regraNcm(it), antes = st.itens.filter((i) => i.ignorado);
      // 1.223.0: saem todas as regras que pegam o item (a do produto e a do NCM): com uma sobrando, ele voltava ignorado
      try { await gravarIgnorar((S.settings.nfce_ignorar || []).filter((x) => x !== r && !regraNf(it, [x]))); } catch (er) { toast(er.message || "Não consegui gravar."); return; }
      it.ignorado = ""; it.ok = true;
      pintar();
      const li = $(`[data-nfce-li="${idx}"]`, corpo);
      if (li) li.scrollIntoView({ block: "nearest" });
      toast(`Voltou a controlar: ${ncm ? ncmQtd(ncm, antes.filter((i) => !i.ignorado).length) : it.nome}`);
    }
    // as Pendentes de lançamento, no começo; quando mudam, só elas são redesenhadas (o campo do link fica como está) e o grupo
    // aberto continua aberto
    const pendHtml = () => {
      const ns = notasLancar();
      return ns.length ? `<details class="aviso-det nfce-pend">
            <summary>${ic("alert", "sm")}<span class="av-t">Pendentes de lançamento</span><span class="av-n">${plural(ns.length, "nota", "notas")}</span><svg class="av-ch" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></summary>
            <ul class="nfce-pend-l">${ns.map((p) => `<li class="nfce-pend-i">
              <button type="button" class="nfce-pend-go" data-nfce="abrir-pend" data-v="${esc(p.chave)}"${st.ocupado ? " disabled" : ""}>
                <span class="nfce-pend-t"><b>${esc(p.emitente)}</b><small>${[p.data, notaQtd(p), p.falta_gasto && notaGasto(p).replace(/^./, (c) => c.toLowerCase())].filter(Boolean).map(esc).join(" · ")}</small></span>
                <strong class="nfce-pend-v">${esc(money(p.total))}</strong>
              </button>
              <button type="button" class="btn ghost icon nfce-pend-x" data-nfce="disp-pend" data-v="${esc(p.chave)}" tabindex="-1" aria-label="Dispensar ${esc(p.emitente)}" title="Dispensar">${ic("close", "sm")}</button>
            </li>`).join("")}</ul>
          </details>` : "";
    };
    notasJanela = () => {
      if (st.passo !== "inicio") return;
      const velho = $(".nfce-pend", corpo), aberto = !!velho && velho.open;
      if (velho) velho.remove();
      corpo.insertAdjacentHTML("beforeend", pendHtml());
      const novo = $(".nfce-pend", corpo);
      if (novo) novo.open = aberto;
    };
    function pintar() {
      const errH = st.erro ? `<div class="nfce-alert erro">${ic("alert", "sm")}<span>${esc(st.erro)}</span></div>` : "";
      const infoH = st.info ? `<div class="nfce-alert ok">${ic("check", "sm")}<span>${esc(st.info)}</span></div>` : "";
      const podeChrome = !!(st.chrome.disponivel && st.chrome.ligado && st.chrome.tela);
      entry.dlg.classList.toggle("wide", st.passo === "chrome" || st.passo === "revisar");
      if (btVoltarH) btVoltarH.hidden = st.passo === "inicio";
      pe.innerHTML = "";
      ovSync();

      if (st.passo === "chrome") {
        let wrap = $(".nfce-chrome-wrap", corpo);
        const ehNfe = st.modelo === "55";
        if (!wrap) {
          corpo.innerHTML = `<div class="nfce-chrome-topo">
              <p class="nfce-help">${ehNfe
                ? "Cole a chave no portal, confirme que não é robô, abra <b>Produtos e Serviços</b> e toque em <b>Ler nota aberta</b>."
                : "Confirme a tela no Chrome virtual se pedir. Quando os itens aparecerem, toque em <b>Ler nota aberta</b>."}</p>
              ${st.chave ? `<div class="nfce-chave-row"><input class="input nfce-chave" type="text" readonly value="${esc(st.chave)}" aria-label="Chave de acesso da nota"><button type="button" class="btn" data-nfce="copiar-chave">${ic("copy", "sm")}Copiar chave</button></div>` : ""}
              <div class="nfce-acoes-topo">
                <button type="button" class="btn primary" data-nfce="ler-chrome">${ic("check", "sm")}Ler nota aberta</button>
              </div>
              <div class="nfce-msg"></div>
            </div>
            <div class="nfce-chrome-wrap"></div>`;
          wrap = $(".nfce-chrome-wrap", corpo);
        }
        $(".nfce-msg", corpo).innerHTML = errH + (st.ocupado ? `<p class="nfce-busy">${esc(st.ocupado)}</p>` : "");
        const btLer = $('[data-nfce="ler-chrome"]', corpo);
        if (btLer) btLer.disabled = !st.chrome.pronto || !!st.ocupado;
        let ifr = $("iframe", wrap);
        if (st.chrome.pronto && st.chrome.tela) {
          if (!ifr) {
            wrap.innerHTML = "";
            ifr = document.createElement("iframe");
            ifr.src = `${st.chrome.tela}/chrome/?embed=1`;
            ifr.title = "Chrome virtual: nota fiscal";
            ifr.setAttribute("allow", "autoplay; fullscreen; clipboard-read; clipboard-write");
            wrap.appendChild(ifr);
            if (typeof ResizeObserver === "function") {
              let ult = "", esp = null;
              st.chromeObs = new ResizeObserver(() => {
                clearTimeout(esp);
                esp = setTimeout(() => {
                  const l = Math.round(ifr.clientWidth), a = Math.round(ifr.clientHeight), k = `${l}x${a}`;
                  if (!ifr.isConnected || l < 100 || a < 100 || k === ult) return;
                  ult = k;
                  API.post("api/nfce/tela", { largura: l, altura: a }).catch(() => { ult = ""; });
                }, 350);
              });
              st.chromeObs.observe(ifr);
            }
          }
        } else if (!$(".nfce-carrega", wrap)) {
          wrap.innerHTML = `<div class="nfce-carrega"><span class="spin"></span><div><b>Ligando o Chrome virtual…</b><small>Leva alguns segundos na primeira vez.</small></div></div>`;
        }
        return;
      }

      pararChrome();
      if (st.passo === "inicio") {
        corpo.innerHTML = `${errH}${infoH}
          ${st.qrAtivo ? `<div class="nfce-qr-box"><video id="nfce-qr-vid" playsinline muted autoplay></video>
            <button type="button" class="btn" data-nfce="qr-parar">${ic("close", "sm")}Fechar câmera</button></div>` : ""}
          <div class="field"><label for="nfce-url">Link do QR Code ou os 44 números da nota</label>
            <input id="nfce-url" class="input" type="text" autocomplete="off" spellcheck="false" placeholder="Cole aqui" value="${esc(st.url)}"></div>
          <div class="nfce-bts" data-sc-grade>
            ${podeChrome ? `<button type="button" class="btn primary nfce-bt-pri" data-nfce="ir-chrome"${st.ocupado ? " disabled" : ""}>${ic("external", "sm")}Abrir a nota</button>` : ""}
            <button type="button" class="btn" data-nfce="qr"${st.ocupado ? " disabled" : ""}>${ic("scan", "sm")}Ler QR / código de barras</button>
            <label class="btn nfce-arq-lbl">${ic("upload", "sm")}Importar XML / HTML<input type="file" id="nfce-arq" accept=".xml,.html,.htm,text/xml,application/xml,text/html" hidden></label>
          </div>
          ${podeChrome ? "" : `<p class="nfce-help">Para abrir a nota direto aqui, ligue o <b>CorrerIA</b> em Configurações › Integrações e o <b>Chrome virtual</b> no CorrerIA.</p>`}
          ${st.ocupado ? `<p class="nfce-busy"><span class="spin"></span>${esc(st.ocupado)}</p>` : ""}
          ${pendHtml()}`;
        iconesCampos(corpo);
        if (st.qrAtivo && st.qrStream) {
          const vid = $("#nfce-qr-vid", entry.dlg);
          if (vid && vid.srcObject !== st.qrStream) { vid.srcObject = st.qrStream; vid.play().catch(() => {}); }
        }
        return;
      }

      if (st.passo === "revisar" && st.nota) {
        const n = st.nota, sel = st.itens.filter((i) => i.ok && i.nome.trim()), nIt = sel.filter((i) => i.destino === "item").length;
        const jaEntrou = n.lancado_inventario && !st.soGasto ? new Date(n.lancado_inventario.em * 1000).toLocaleDateString("pt-BR") : "";
        verCasa();
        const g0 = $(".nfce-ign-grupo", corpo);  // 1.214.0: o Ignorados como a pessoa deixou
        if (g0) st.ignAberto = !g0.classList.contains("shut");
        const nIgn = st.itens.filter((i) => i.ignorado).length;
        // 1.215.0 (o dono: "todos esses casos deve ter uma opção 'Outros'"): o Quando repor era uma caixa de seleção; o botão, no
        // mesmo lugar, abre as escolhas embaixo da linha (uma de cada vez), com o Outro no fim: o número e a unidade
        const durOps = (it, idx) => {
          const outro = durLivre(it), [n, un] = outro && it.durOutro ? [it.durN, it.durU] : durPartes(it.dur);
          const bt = (a, v, on, icone, t) => `<button type="button" class="chip" data-nfce="${a}" data-v="${idx}" data-d="${v}" aria-pressed="${on}">${icTxt(icone, t)}</button>`;
          return `<div class="nfce-dur-ops"><div class="chips colunas" role="group" aria-label="${esc(`Quando repor ${it.nome}`)}">${bt("dur-pronta", "", !outro && !it.dur, "close", "Sem duração")}${DURS.map(([d, t]) => bt("dur-pronta", d, !outro && Number(it.dur) === d, "calendar", t)).join("")}${bt("dur-pronta", "outro", outro, "edit", "Outro")}</div>
            ${outro ? `<div class="sub-box dur-outra"><div class="vp-outro"><span aria-hidden="true">Em</span><input type="text" class="input" inputmode="numeric" maxlength="4" autocomplete="off" enterkeyhint="done" data-nfce-durn="${idx}" value="${esc(n)}" placeholder="Ex.: 45" aria-label="Em quanto tempo repor"></div>
              <div class="chips colunas" role="group" aria-label="Unidade">${[[1, "dias"], [7, "semanas"], [30, "meses"], [365, "anos"]].map(([k, t]) => bt("dur-un", k, k === +un, "calendar", t)).join("")}</div>
              <p class="err" role="alert" hidden>De 1 dia a 10 anos.</p></div>` : ""}</div>`;
        };
        // 1.223.0: as duas escolhas do Ignorar de um item com o NCM, embaixo dos três botões
        const ignOps = (it, idx, ncm) => { const n = doNcm(ncm);
          return `<div class="nfce-dur-ops nfce-ign-ops"><div class="pick-grid" role="group" aria-label="${esc(`Ignorar ${it.nome}`)}"><button type="button" class="pk" data-nfce="ign-so" data-v="${idx}">${ic("tag", "sm")}<span>Só&nbsp;este&nbsp;produto</span></button><button type="button" class="pk" data-nfce="ign-ncm" data-v="${idx}">${ic("receipt", "sm")}<span>Todo&nbsp;o&nbsp;NCM ${ncmTxt(ncm)}</span></button></div>
            <p class="help">NCM é o código do tipo de produto. Nesta nota, ${n > 1 ? `${n} itens têm esse` : "só este item tem esse"}.</p></div>`; };
        const linhaNf = (it, idx) => {
          const repor = it.destino === "consumivel" && consOn() && !it.ignorado, tem = temDe(it), ren = renovaDe(it), semRepor = !!durNum((ren || {}).dur);
          const ncm = it.ignorado ? "" : ncmDe(it), pego = regraNcm(it);
          return `<li class="nfce-li${it.ok ? "" : " off"}${consOn() && itensOn() ? " tres" : ""}" data-nfce-li="${idx}">
            <label class="nfce-ck"><input type="checkbox" class="nfce-chk" data-nfce-chk="${idx}"${it.ok ? " checked" : ""} aria-label="Selecionar ${esc(it.nome)}"><span class="pk" aria-hidden="true">${ic("check", "sm")}</span></label>
            <textarea class="input grow nfce-nome" rows="1" maxlength="200" enterkeyhint="done" data-nfce-nome="${idx}" aria-label="Nome do item">${esc(it.nome)}</textarea>
            ${/* 1.217.4 (o dono, com o print da nota: a imagem e os detalhes "deve ficar acima dos botões ali"): logo embaixo do nome */ ""}
            <span class="nfce-info">${it.foto && it.ean ? `<img class="nfce-foto" src="api/nfce/foto?ean=${esc(it.ean)}" alt="" width="40" height="40" loading="lazy" decoding="async">` : ""}
            <small class="nfce-meta">${esc(String(it.qtd).replace(".", ","))} ${esc(it.un)}${it.valor ? ` · ${esc(money(it.valor))}` : ""}${it.ean_achado ? ` · <span class="nfce-tag ean">Código de barras ✓</span>` : it.ia_achado ? ` · <span class="nfce-tag ia">IA ✓</span>` : it.ean ? ` · Código ${esc(it.ean)}` : ""}${it.entrou ? ` · <span class="nfce-tag fora">Já entrou</span>` : ""}${pego ? ` · <span class="nfce-tag fora">NCM ${esc(ncmTxt(pego))}</span>` : ""}</small></span>
            ${/* 1.206.0 (o dono: "não ficou claro que se clicar em consumível ele muda para item"; escolheu a ideia A): as duas
              opções lado a lado, a do item marcada */ ""}
            ${/* 1.214.0 (o dono: "ter opção de adicionar aqui para ignorar na adição dos consumiveis, que dai ele vai lá para as
              configurações o EAN ou item"): o Ignorar ao lado, do mesmo tamanho; marcado, o item está no Nunca controlar */ ""}
            <span class="pick-grid nfce-dest-seg" role="group" aria-label="${esc(`Destino de ${it.nome}`)}">${[...(consOn() ? [["consumivel", "drop", "Consumível"]] : []), ...(itensOn() ? [["item", "package", "Item"]] : []), ["ignorar", "ban", "Ignorar"]]
              .map(([d, i2, t]) => { const on = it.ignorado ? d === "ignorar" : d !== "ignorar" && (it.destino === "item" ? "item" : "consumivel") === d;
                return `<button type="button" class="pk nfce-dest${on ? " on" : ""}" data-nfce="${d === "ignorar" ? "ignorar" : "dest"}" data-v="${idx}" data-d="${d}" aria-pressed="${on}"${d === "ignorar" && ncm ? ` aria-expanded="${st.ignOps === idx}"` : ""}>${ic(i2, "sm")}<span>${t}</span></button>`; }).join("")}</span>
            ${ncm && st.ignOps === idx ? ignOps(it, idx, ncm) : ""}
            ${/* o Quando repor é um botão de escolha como os três de cima ("devem ficar no mesmo padrão"), na largura toda deles */
            repor ? `<div class="pick-grid nfce-sub"><label class="check sw-linha nfce-tem"${tem ? "" : " hidden"}><span>${esc(temTxt(it, tem))}</span><span class="switch"><input type="checkbox" role="switch" switch data-nfce-renovar="${idx}"${it.renovar !== false ? " checked" : ""}><span class="track" aria-hidden="true"></span></span></label>
            <button type="button" class="pk nfce-dur" data-nfce="dur" data-v="${idx}" aria-expanded="${st.durAberto === idx}" aria-label="${esc(durRotulo(it))}"${semRepor ? " hidden" : ""}>${ic("clock", "sm")}<span>${esc(durNome(it))}</span>${ic("chev", "sm seta")}</button></div>` : ""}
            ${st.durAberto === idx && repor && !semRepor ? durOps(it, idx) : ""}
          </li>`;
        };
        const temPendente = st.itens.some((i) => !i.ean_achado && !i.ia_achado);
        const podeIdentificar = temPendente && (st.iaOn || st.itens.some((i) => i.ean && !i.ean_achado));
        corpo.innerHTML = `${errH}${infoH}
          ${jaEntrou ? `<div class="nfce-alert">${ic("alert", "sm")}<span>Esta nota já entrou em ${jaEntrou}. Marque só o que faltou.</span></div>` : ""}
          <div class="nfce-resumo">
            <div><b>${esc(n.emitente)}</b><small>${[n.data, `${st.itens.length} ${st.itens.length === 1 ? "item" : "itens"}`, n.cnpj].filter(Boolean).map(esc).join(" · ")}</small></div>
            <strong class="nfce-tot">${esc(money(n.total))}</strong>
          </div>
          ${/* 1.204.0 (o dono, com o print da Nota fiscal: "a tela deve ter o recurso padrão de abrir e fechar, e o comodo deixa no
             modelo padrão de selecionar os comodos e os comodos em vários botões igual o resto do app"): o Cômodo em botões (o
             pick-grid do Catalogar) e ele e os Itens da nota fecham pelo título, com o Abrir tudo e o Fechar tudo no alto */
          nIt > 0 ? `<div class="field nfce-comodo"><span class="lbl" id="nfce-room-l">Cômodo para os itens da casa</span>${st.comodos.length
            ? `<div class="pick-grid" role="group" aria-labelledby="nfce-room-l">${st.comodos.map((c) => { const p = roomPk(c.id); return `<button type="button" class="pk${c.id === st.room ? " on" : ""}${p.cls}" data-nfce="room" data-v="${esc(c.id)}" aria-pressed="${c.id === st.room}"${p.attr}>${p.ico}<span>${esc(c.name)}</span></button>`; }).join("")}</div>`
            : '<p class="muted">Nenhum cômodo</p>'}</div>` : ""}
          <div class="field dobravel nfce-itens" data-val-fixo="${plural(sel.length, "marcado", "marcados")}"><span class="lbl">${oti("package")}Itens da nota</span>
          <div class="nfce-barra">
            <button type="button" class="btn" data-nfce="marcar" data-v="1">${ic("check", "sm")}Marcar todos</button>
            <button type="button" class="btn" data-nfce="marcar" data-v="0">${ic("close", "sm")}Desmarcar todos</button>
            ${consOn() ? `<button type="button" class="btn" data-nfce="dest-todos" data-v="consumivel">${ic("drop", "sm")}Todos consumíveis</button>` : ""}
            ${itensOn() ? `<button type="button" class="btn" data-nfce="dest-todos" data-v="item">${ic("package", "sm")}Todos itens</button>` : ""}
            ${podeIdentificar ? `<button type="button" class="btn nfce-id-bt" data-nfce="identificar"${st.ocupado ? " disabled" : ""}>${ic("spark", "sm")}Completar nomes</button>` : ""}
          </div>
          ${st.ocupado ? `<p class="nfce-busy"><span class="spin"></span>${esc(st.ocupado)}</p>` : ""}
          <ul class="nfce-lista">${st.itens.map((it, idx) => (it.ignorado ? "" : linhaNf(it, idx))).join("")}</ul>
          ${/* 1.214.0 (o dono: "esses aqui ignorados deixar por ultimo ocultos dentro de alguma coisa retraivel chamada
            'Ignorados'"): os do Nunca controlar no fim, num grupo fechado de início; fechado, quantos */
          nIgn ? `<div class="field dobravel nfce-ign-grupo${st.ignAberto ? "" : " shut"}" data-lembra="nao" data-val-fixo="${nIgn} ${nIgn === 1 ? "item" : "itens"}"><span class="lbl">${oti("ban")}Ignorados</span>
            <ul class="nfce-lista">${st.itens.map((it, idx) => (it.ignorado ? linhaNf(it, idx) : "")).join("")}</ul></div>` : ""}</div>`;
        pe.innerHTML = `<button type="button" class="btn" data-nfce="voltar">${ic("receipt", "sm")}Ler outra nota</button>
            ${st.gerencia.ligado
              ? `<button type="button" class="btn primary" data-nfce="ir-fin"${!sel.length || st.ocupado ? " disabled" : ""}>${ic("chev", "sm")}Prosseguir</button>`
              : `<button type="button" class="btn primary" data-nfce="salvar"${!sel.length || st.ocupado ? " disabled" : ""}>${ic("check", "sm")}<span>${esc(st.ocupado || textoAdicionar())}</span></button>`}`;
        iconesCampos(corpo);
        dobrarCampos(entry.dlg);
        // 1.212.0: a foto que não baixou some (nada de imagem quebrada); sem ela, o Adicionar também não leva
        corpo.querySelectorAll("img.nfce-foto").forEach((im) => {
          const tira = () => { const it = st.itens.find((x) => x.ean && im.src.endsWith(`ean=${encodeURIComponent(x.ean)}`)); if (it) it.foto = false; im.remove(); };
          if (im.complete && !im.naturalWidth) tira(); else im.addEventListener("error", tira, { once: true });
        });
        return;
      }

      if (st.passo === "financeiro" && st.nota) {
        const n = st.nota, g = st.ger, sel = st.itens.filter((i) => i.ok && i.nome.trim());
        const nCons = sel.filter((i) => i.destino === "consumivel").length, nIt = sel.filter((i) => i.destino === "item").length;
        const partesSel = [];
        if (nCons) partesSel.push(`${nCons} ${nCons === 1 ? "consumível" : "consumíveis"}`);
        if (nIt) partesSel.push(`${nIt} ${nIt === 1 ? "item" : "itens"}`);
        const contas = st.gerencia.contas || [], cats = st.gerencia.categorias || [];
        const valNum = parseValorGer(g.valor);
        const pagNota = (n.pagamento && n.pagamento.rotulo) || "";
        const jaLanc = n.lancado_gerencia && n.lancado_gerencia.resumo;
        // 1.203.0 (o dono, com o print da Conta / banco e da Categoria: "não trazer desse jeito, trazer em forma de botões mesmo,
        // igual os outros padrões"): a Conta, a Categoria e as Parcelas em botões (o pick-grid do Cômodo), não em caixa de seleção
        // 1.205.0 (o dono: "as categorias (e acho que até os bancos tem cores) porque não usar elas aqui igual fizemos nos
        // outros apps?"; "vale para todos os APPS"): com a cor do GerencIA, o pontinho na cor no lugar do ícone e, marcado, o
        // fundo na cor (como as listas do ResolvIA); sem cor, como antes
        const pk = (a, v, on, icone, txt, cor = "") => {
          const c = /^#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?$/.test(String(cor || "")) ? cor : "";
          return `<button type="button" class="pk${on ? " on" : ""}${c ? " pk-cor" : ""}" data-nfce="${a}" data-v="${esc(v)}" aria-pressed="${on}"${c ? ` style="--c:${c}"` : ""}>${c ? '<span class="dot" aria-hidden="true"></span>' : ic(icone, "sm")}<span>${esc(txt)}</span></button>`;
        };
        const grade = (id, rot, botoes, vazio) => `<div class="field"><span class="lbl" id="${id}-l">${rot}</span>${botoes.length
          ? `<div class="pick-grid" role="group" aria-labelledby="${id}-l">${botoes.join("")}</div>` : `<p class="muted">${vazio}</p>`}</div>`;
        // 1.206.0 (o dono: "ter a opção Outro aqui para eu poder indicar outros parcelamentos"): o Outro, com a quantidade
        // num campo (de 1 a 120, como o servidor guarda) e quanto fica cada parcela embaixo
        const parcOutro = !!g.parcOutro || Number(g.parcelas) > 12;
        const parcTxt = (p) => (valNum > 0 && p > 0 ? `${p}x de ${money(valNum / p)}` : "");
        const parcBts = [...Array.from({ length: 12 }, (_, k) => k + 1).map((p) =>
          pk("ger-parc", p, !parcOutro && Number(g.parcelas) === p, "receipt", p === 1 ? "1x (à vista)" : (parcTxt(p) || `${p}x`))),
          pk("ger-parc", "outro", parcOutro, "edit", "Outro")];
        // 1.207.0 (o dono, com o print do Outro: "campo de parcelas totalmente fora do padrão dos apps (feito com o CU), e deixa
        // ele do lado do Outro, já que tem espaço"): o campo dos outros (.input, 50 px), sem as setas do navegador, na casa da
        // grade ao lado do Outro (o nome vem do aria-label: o Outro já diz o que é), com o «18x de R$ …» logo embaixo
        const parcCampo = parcOutro ? `<div class="nfce-parc-n"><input id="nfce-ger-parc-n" class="input" type="text" inputmode="numeric" pattern="[0-9]*" maxlength="3" autocomplete="off" enterkeyhint="done" aria-label="Quantas parcelas" value="${esc(String(Number(g.parcelas) || 1))}">
          <small class="muted" id="nfce-ger-parc-v" aria-live="polite">${esc(parcTxt(Number(g.parcelas) || 1))}</small></div>` : "";
        const txtConfirmar = st.soGasto ? "Lançar no GerencIA" : g.ativo ? "Adicionar e lançar no GerencIA" : "Adicionar só no InventarIA";
        corpo.innerHTML = `${errH}${infoH}
          ${st.soGasto ? `<div class="nfce-alert">${ic("alert", "sm")}<span>Os itens desta nota já entraram no InventarIA. ${n.gasto_duvida ? "Confira no GerencIA se o gasto entrou antes de lançar de novo." : "Falta o gasto no GerencIA."}</span></div>` : ""}
          <div class="nfce-resumo">
            <div><b>${esc(n.emitente)}</b><small>${[n.data, st.soGasto ? plural(st.itens.length, "item", "itens") : partesSel.join(" e ")].filter(Boolean).map(esc).join(" · ")}</small></div>
            <strong class="nfce-tot">${esc(money(n.total))}</strong>
          </div>
          <div class="nfce-ger${g.ativo ? " on" : ""}">
            <label class="nfce-ger-h" for="nfce-ger-on">
              <span class="nfce-ger-t">${ic("wallet", "sm")}<b>Lançar gasto no GerencIA</b>${jaLanc ? `<span class="nfce-tag ean">Já lançado</span>` : pagNota ? `<span class="nfce-ger-sub">${esc(pagNota)}</span>` : ""}</span>
              <span class="switch"${st.soGasto ? " hidden" : ""}><input type="checkbox" role="switch" switch id="nfce-ger-on"${g.ativo ? " checked" : ""}><span class="track" aria-hidden="true"></span></span>
            </label>
            ${st.soGasto && !g.ativo ? (st.estadoOk ? `<p class="nfce-help">O GerencIA não respondeu. Veja se ele e o CorrerIA estão ligados e abra a nota de novo.</p>`
              : `<p class="nfce-busy"><span class="spin"></span>Buscando as contas do GerencIA…</p>`) : ""}
            ${jaLanc && !g.ativo ? `<p class="nfce-help">Esta nota já foi lançada no GerencIA (${esc(jaLanc)}). Ligue acima só se quiser lançar de novo.</p>` : ""}
            ${g.ativo ? `<div class="nfce-ger-body">
              <div class="nfce-ger-row">
                <div class="field"><label for="nfce-ger-desc">Descrição</label><input id="nfce-ger-desc" class="input" type="text" maxlength="120" value="${esc(g.descricao)}"></div>
                <div class="field"><label for="nfce-ger-val">Valor (R$)</label><input id="nfce-ger-val" class="input" type="text" inputmode="decimal" value="${esc(g.valor)}"></div>
              </div>
              <div class="pick-grid nfce-ger-forma" role="group" aria-label="Forma de pagamento">
                ${pk("ger-forma", "vista", !g.cartao, "wallet", "À vista / PIX / Débito")}
                ${pk("ger-forma", "credito", g.cartao, "receipt", "Cartão de crédito")}
              </div>
              ${grade("nfce-ger-conta", g.cartao ? "Cartão" : "Conta / banco", contasDaForma(contas, g.cartao).map((c) => pk("ger-conta", c.id, c.id === g.conta, g.cartao ? "receipt" : "wallet", c.nome, c.cor)),
                g.cartao ? "Nenhum cartão de crédito no GerencIA." : "Nenhuma conta para à vista, PIX ou débito no GerencIA.")}
              ${grade("nfce-ger-cat", "Categoria", cats.map((c) => pk("ger-cat", c.id, c.id === g.categoria, "tag", c.nome, c.cor)), "Sem categoria no GerencIA")}
              ${g.cartao ? grade("nfce-ger-parc", "Parcelas", parcCampo ? [...parcBts, parcCampo] : parcBts, "") : ""}
            </div>` : ""}
          </div>
          ${st.ocupado ? `<p class="nfce-busy"><span class="spin"></span>${esc(st.ocupado)}</p>` : ""}`;
        pe.innerHTML = `${st.soGasto ? `<button type="button" class="btn" data-nfce="disp-gasto"${st.ocupado ? " disabled" : ""}>${ic("close", "sm")}Dispensar</button>`
              : `<button type="button" class="btn" data-nfce="voltar-passo"${st.ocupado ? " disabled" : ""}>${ic("back", "sm")}Voltar aos itens</button>`}
            <button type="button" class="btn primary" data-nfce="salvar"${st.ocupado || (st.soGasto && !g.ativo) ? " disabled" : ""}>${ic("check", "sm")}${esc(st.ocupado || txtConfirmar)}</button>`;
        iconesCampos(corpo);
        dobrarCampos(entry.dlg);  // 1.204.0: a Conta, a Categoria e as Parcelas fecham pelo título
        return;
      }

      if (st.passo === "feito" && st.resultado) {
        const r = st.resultado, partes = [];
        const nomeCom = (st.comodos.find((c) => c.id === st.room) || {}).name || "";
        if (r.consumiveis) partes.push(`${r.consumiveis} ${r.consumiveis === 1 ? "consumível" : "consumíveis"}`);
        if (r.itens) partes.push(`${r.itens} ${r.itens === 1 ? "item" : "itens"}${nomeCom ? ` em ${nomeCom}` : ""}`);
        const ren = r.renovados ? plural(r.renovados, "consumível", "consumíveis") : "";  // 1.216.0
        corpo.innerHTML = `${partes.length || ren ? `<div class="nfce-alert ok">${ic("check", "sm")}<span>${partes.length ? `Adicionados no InventarIA: <b>${esc(partes.join(" e "))}</b>.` : ""}${ren ? ` Renovados: <b>${ren}</b>.` : ""}</span></div>` : ""}
          ${r.gerencia_ok ? `<div class="nfce-alert ok">${ic("wallet", "sm")}<span>Gasto lançado no GerencIA: <b>${esc(r.gerencia_resumo || "Lançado")}</b>.</span></div>` : ""}
          ${r.gerencia_erro ? `<div class="nfce-alert erro">${ic("alert", "sm")}<span>${r.gerencia_duvida ? "Os itens entraram." : "Os itens entraram, mas o gasto não."} ${esc(r.gerencia_erro)}${
            notasLancar().some((p) => p.falta_gasto && p.chave === st.nota.chave) ? " A nota continua em Pendentes de lançamento." : ""}</span></div>` : ""}`;
        pe.innerHTML = `<button type="button" class="btn" data-nfce="voltar">${ic("receipt", "sm")}Ler outra nota</button>
            <button type="button" class="btn primary" data-nfce="fechar">${ic("check", "sm")}Concluir</button>`;
      }
    }

    entry.dlg.addEventListener("click", (e) => {
      const b = e.target.closest("[data-nfce]");
      if (!b) return;
      const a = b.dataset.nfce;
      if (a === "fechar") { requestClose(entry); return; }
      if (/^(marcar|dest|dest-todos|dur-pronta|dur-un|room|ger-.+)$/.test(a)) st.mexeu = true;
      if (a === "ir-chrome") { abrirNoChrome(($("#nfce-url", entry.dlg) || {}).value); return; }
      if (a === "abrir-pend") { abrirNoChrome(b.dataset.v, true); return; }
      if (a === "disp-pend") { dispensarNota(b.dataset.v); return; }
      if (a === "disp-gasto") { const ch = st.nota.chave || st.chave; finalizeThen(entry, () => dispensarNota(ch)); return; }
      if (a === "qr") { iniciarQr(); return; }
      if (a === "qr-parar") { pararQr(); pintar(); return; }
      if (a === "ler-chrome") { lerChrome(); return; }
      if (a === "copiar-chave" && st.chave) {
        if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(st.chave).then(() => toast("Chave copiada")).catch(() => toast("Não consegui copiar"));
        return;
      }
      if (a === "identificar") { completarNomes(); return; }
      if (a === "ir-fin") { prosseguirFinanceiro(); return; }
      if (a === "salvar") { salvar(); return; }
      if (a === "voltar-passo") { voltarPasso(); return; }
      if (a === "voltar") { voltarInicio(); return; }
      // 1.214.0 (o dono: "quando vai clicando nos botões de consumivel ou item o scroll vai se mexendo sozinho"): o que foi
      // tocado fica no mesmo lugar da tela (o Cômodo do alto aparece e some com os itens da casa, e o Quando repor também)
      if (a === "marcar") { const v = b.dataset.v === "1"; st.itens.forEach((i) => { i.ok = v && !i.ignorado; }); pintarParado(".nfce-barra"); return; }
      if (a === "dest-todos") { const v = b.dataset.v === "item" ? "item" : "consumivel"; st.itens.forEach((i) => { i.destino = v; }); pintarParado(".nfce-barra"); return; }
      if (a === "dest") {
        const idx = Number(b.dataset.v), it = st.itens[idx];
        if (!it) return;
        it.destino = b.dataset.d === "item" ? "item" : "consumivel";
        if (st.ignOps === idx) st.ignOps = -1;
        if (it.ignorado) { nfceControlar(idx); return; }  // 1.214.0: o botão que põe também tira
        pintarParado(`[data-nfce-li="${idx}"]`);
        return;
      }
      if (a === "dur" || a === "dur-pronta" || a === "dur-un") {  // 1.215.0: o Quando repor
        const idx = Number(b.dataset.v), it = st.itens[idx], d = b.dataset.d;
        if (!it) return;
        let foco = ".nfce-dur";
        if (a === "dur") { st.durAberto = st.durAberto === idx ? -1 : idx; st.ignOps = -1; }
        else if (a === "dur-un") { if (!it.durOutro) { it.durOutro = true; it.durN = durPartes(it.dur)[0]; } it.durU = Number(d); durConta(it); foco = `[data-nfce="dur-un"][data-d="${d}"]`; }
        else if (d === "outro") { if (!it.durOutro) { [it.durN, it.durU] = durPartes(it.dur); it.durOutro = true; } foco = "[data-nfce-durn]"; }
        else { it.dur = Number(d) || 0; it.durOutro = false; st.durAberto = -1; }
        pintarParado(`[data-nfce-li="${idx}"]`);
        $(`[data-nfce-li="${idx}"] ${foco}`, corpo)?.focus({ preventScroll: true });
        return;
      }
      if (a === "ignorar") {  // 1.223.0: com o NCM, abre as duas escolhas (uma linha aberta de cada vez); sem ele, um toque só
        const idx = Number(b.dataset.v), it = st.itens[idx];
        if (!it || it.ignorado) return;
        if (!ncmDe(it)) { nfceIgnorarItem(idx); return; }
        st.ignOps = st.ignOps === idx ? -1 : idx;
        st.durAberto = -1;
        pintarParado(`[data-nfce-li="${idx}"]`);
        $(`[data-nfce-li="${idx}"] .nfce-dest[data-d="ignorar"]`, corpo)?.focus({ preventScroll: true });
        return;
      }
      if (a === "ign-so" || a === "ign-ncm") { const idx = Number(b.dataset.v); nfceIgnorarItem(idx, a === "ign-ncm" ? ncmDe(st.itens[idx]) : ""); return; }
      if (a === "ger-conta") { st.ger.conta = b.dataset.v; pintar(); return; }
      if (a === "ger-cat") { st.ger.categoria = b.dataset.v; pintar(); return; }
      if (a === "ger-parc") {
        if (b.dataset.v === "outro") st.ger.parcOutro = true;  // 1.206.0: a quantidade de agora fica no campo, para mudar
        else { st.ger.parcOutro = false; st.ger.parcelas = Math.max(1, Number(b.dataset.v) || 1); }
        pintar(); return;
      }
      if (a === "room") { st.room = b.dataset.v; pintar(); return; }  // 1.204.0: o Cômodo em botões
      if (a === "ger-forma") {
        const cred = b.dataset.v === "credito";
        st.ger.cartao = cred;
        if (!cred) { st.ger.parcelas = 1; st.ger.parcOutro = false; }
        const daForma = contasDaForma(st.gerencia.contas, cred);
        if (!daForma.some((c) => c.id === st.ger.conta)) st.ger.conta = (daForma[0] || {}).id || "";
        pintar();
      }
    });
    entry.dlg.addEventListener("input", (e) => {
      if (e.target.id === "nfce-url") { st.url = e.target.value; return; }
      st.mexeu = true;
      if (e.target.id === "nfce-ger-desc") { st.ger.descricao = e.target.value; return; }
      if (e.target.id === "nfce-ger-val") { st.ger.valor = e.target.value; return; }
      if (e.target.id === "nfce-ger-parc-n") {  // 1.206.0: o Outro das Parcelas, sem redesenhar (o cursor fica no campo)
        if (/\D/.test(e.target.value)) e.target.value = e.target.value.replace(/\D+/g, "");  // 1.207.0: só os números
        const n = Math.min(120, Math.max(1, Math.round(Number(e.target.value) || 0)));
        if (!e.target.value.trim() || !Number(e.target.value)) return;
        st.ger.parcelas = n;
        const v = parseValorGer(st.ger.valor), out = entry.dlg.querySelector("#nfce-ger-parc-v");
        if (out) out.textContent = v > 0 ? `${n}x de ${money(v / n)}` : "";
        return;
      }
      if (e.target.dataset.nfceNome != null) { const i = Number(e.target.dataset.nfceNome), it = st.itens[i]; if (it) { it.nome = e.target.value; conferirTem(i); } }
      if (e.target.dataset.nfceDurn != null) {  // 1.215.0: o número do Outro, sem redesenhar (o cursor fica no campo)
        const t = e.target, it = st.itens[Number(t.dataset.nfceDurn)], b = $(".nfce-dur", t.closest(".nfce-li"));
        if (/\D/.test(t.value)) t.value = t.value.replace(/\D+/g, "");
        if (!it) return;
        if (!it.durOutro) { it.durOutro = true; it.durU = durPartes(it.dur)[1]; }
        it.durN = t.value; durConta(it);
        $("span", b).textContent = durNome(it); b.setAttribute("aria-label", durRotulo(it));
        $(".err", t.closest(".sub-box")).hidden = true;
      }
    });
    entry.dlg.addEventListener("change", (e) => {
      if (e.target.id === "nfce-arq") { const f = e.target.files && e.target.files[0]; e.target.value = ""; if (f) lerArquivo(f); return; }
      if (e.target.id !== "nfce-url") st.mexeu = true;
      if (e.target.id === "nfce-ger-on") { st.ger.ativo = e.target.checked; pintar(); return; }
      if (e.target.dataset.nfceChk != null) { const it = st.itens[Number(e.target.dataset.nfceChk)]; if (it) { it.ok = e.target.checked; pintar(); } }
      if (e.target.dataset.nfceRenovar != null) { const i = Number(e.target.dataset.nfceRenovar), it = st.itens[i]; if (it) { it.renovar = e.target.checked; conferirTem(i); } }
      if (e.target.dataset.nfceDurn != null) {  // 1.215.0: fora da faixa, diz qual é
        const it = st.itens[Number(e.target.dataset.nfceDurn)];
        if (it && e.target.value && !it.dur) { $(".err", e.target.closest(".sub-box")).hidden = false; e.target.setAttribute("aria-invalid", "true"); }
      }
    });
    entry.dlg.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && e.target.id === "nfce-url") { e.preventDefault(); abrirNoChrome(e.target.value); }
    });

    pintar();
    carregarEstado();
    if (opts.pend) abrirNoChrome(opts.pend, true);
    else if (st.url) abrirNoChrome(st.url);
  }

  // 1.141.0: o Adicionar pelo CorrerIA (o contrato no AGENTS.md do CorrerIA). NOVOS_JANELA: cada tipo do correria.json
  // (NOVOS no server.py), com a tela que fica atrás no /novo/<tipo> e o que abre; um tipo desligado não abre.
  const NOVOS_JANELA = {
    item: ["#/", itensOn, () => openEditor()],
    bem: ["#/bens", bensOn, () => openEditor({ room: bensId() })],
    consumivel: ["#/consumiveis", consOn, () => openEditor({ room: consId() })],
    comodo: ["#/comodos", itensOn, () => openRoomNew()],
    // 1.203.0: a Nova categoria (a lista de início como a da tela Categorias) e o Catalogar itens com IA
    categoria: ["#/categorias", () => itensOn() || bensOn() || consOn(), () => openCatName(null, itensOn() || bensOn() ? "" : "consumiveis")],
    catalog: ["#/", () => itensOn() && aiOn(), () => openCatalog()],
    // 1.142.0 (o dono: "no correria no adicionar da parte de inventario, opção para adicionar item a venda"): o Pôr à venda de
    // Mais › Vendas (a escolha do item, depois o preço)
    venda: ["#/vendas", () => itensOn() || bensOn(), () => openVendaEscolher()],
    // 1.179.1 (o dono: "Tirar app do computador aqui do menu"): sem o app_pc da 1.176.0
    // 1.186.0 (o dono: "no correria no adicionar do inventaria ter a opção de adicionar amados e adicionar odiados"): o Amar e o
    // Odiar marca ou produto, com a mesma condição da tela Amados e odiados (os consumíveis ligados)
    amado: ["#/amados", consOn, () => { abaAmados("amei"); openOdiar("amados"); }],
    odiado: ["#/amados", consOn, () => { abaAmados("odiei"); openOdiar("odiados"); }],
    // 1.203.0: os Gostos do CorrerIA (um só no menu): a janela escolhe Amei ou Odiei, de início Amei (o amado e o odiado ficam
    // para os endereços de antes)
    gosto: ["#/amados", consOn, () => { abaAmados("amei"); openOdiar("amados"); }],
    cupom: ["#/consumiveis", () => itensOn() || consOn(), () => openCupomFiscal({ url: new URLSearchParams(location.search).get("nfce") || "" })],
  };
  // a tela de trás (o /novo/amado sem a janela) na aba certa
  function abaAmados(k) { if (amadosVer() !== k) { LS.set("amados-ver", k); if (base.name === "amados") renderView(false); } }
  const novoDe = (t) => (Object.prototype.hasOwnProperty.call(NOVOS_JANELA, t) && NOVOS_JANELA[t][1]() ? NOVOS_JANELA[t] : null);
  const JAN = { tipo: JANELA ? new URLSearchParams(location.search).get("novo") || "" : "", aberta: false, salvo: null, vistos: new Set() };
  // 1.179.0: o Adicionar e abrir outro na janela do CorrerIA: cada um gravado avisa o adicionado (a janela fica); o que já
  // foi avisado não vira o salvo quando ela fecha
  function janelaAdicionou(nome, id) {
    if (!JANELA || !JAN.aberta) return;
    if (id) JAN.vistos.add(id);
    avisarFora({ novo: "adicionado", tipo: JAN.tipo, ...(nome ? { nome: String(nome).slice(0, 80) } : {}) });
  }
  function avisarFora(msg) {
    if (window.parent === window) return;
    try { window.parent.postMessage(msg, location.origin); } catch { /* outra origem em volta */ }
  }
  async function abrirJanelaNovo() {
    const t = JAN.tipo, n = novoDe(t);
    if (!n) { avisarFora({ novo: "fechou", tipo: t, erro: "tipo" }); return; }
    const antes = new Set([...S.items.map((i) => "i" + i.id), ...S.rooms.map((r) => "r" + r.id)]);
    const aVenda = new Set(S.items.filter((i) => i.sale).map((i) => i.id));
    await n[2](); // 1.226.1: o Catalogar pergunta da IA antes de abrir: sem esperar, a moldura achava que ele tinha fechado
    if (!stack.length) { avisarFora({ novo: "fechou", tipo: t }); return; }
    JAN.aberta = true;
    const acompanhar = (entry) => {
      entry.dlg.classList.add("janela-pagina");
      entry.janelaNovo = true;
      const fechou = entry.onClose;
      // fechada (salva ou não): o que apareceu de novo nos itens ou nos cômodos é o salvo, com o nome (1.142.0: na venda, o
      // item que passou a estar à venda); uma janela que abriu outra no lugar (a escolha do item e depois o preço) segue nela
      entry.onClose = () => {
        if (fechou) fechou();
        setTimeout(() => {
          if (!JAN.aberta) return;
          const top = stack[stack.length - 1];
          if (top && !top.janelaNovo) { acompanhar(top); return; }
          JAN.aberta = false;
          const it = t === "venda" ? S.items.find((i) => i.sale && !aVenda.has(i.id)) : S.items.find((i) => !antes.has("i" + i.id) && !JAN.vistos.has(i.id));
          const novo = JAN.salvo != null ? { name: JAN.salvo } : t === "comodo" ? S.rooms.find((x) => !antes.has("r" + x.id) && !JAN.vistos.has(x.id)) : it;
          avisarFora(novo ? { novo: "salvo", tipo: t, ...(novo.name ? { nome: String(novo.name) } : {}) } : { novo: "fechou", tipo: t });
        }, 0);
      };
    };
    acompanhar(stack[stack.length - 1]);
    requestAnimationFrame(() => avisarFora({ novo: "pronto", tipo: t }));
  }
  // a ordem da página em volta (só dela e da mesma origem): a caixa de seleção aberta fecha; com a pergunta «Salvar as
  // mudanças?» aberta, fecha sem salvar; senão fecha a janela de cima, como o X (com a pergunta se mudou algo)
  if (JANELA) window.addEventListener("message", (e) => {
    if (e.source !== window.parent || e.origin !== location.origin || !e.data || e.data.novo !== "fechar") return;
    if (window.__selectSheet && window.__selectSheet.isOpen()) { history.back(); return; }
    const top = stack[stack.length - 1];
    if (!top) { if (JAN.aberta) { JAN.aberta = false; avisarFora({ novo: "fechou", tipo: JAN.tipo }); } return; }
    if (top.pergunta) top.responder("descartar");
    else requestClose(top);
  });
  // os testes da tela (tests/e2e) pedem as funções puras para conferir as contas e as regras
  if (typeof window.INV_TEST === "function") {
    window.INV_TEST({ esc, norm, numTxt, money, moneyR, plural, pct, pctFmt, ago, parseMoney, moneyInput, qtyClean, qtyNum, qtyLabel, qtyShort,
      splitSpoken, wordsToNumbers, newsDate, moneyK, pctTxt, chatHtml, webFills, siteOf, suggestCode, hl, applyCats, cats: () => CATS,
      colorOfDay, nearestAccent, dayAccents: () => DAY_ACCENTS, accents: () => ACCENTS.map(([k]) => k), venceGrupo, venceNo, durTom, vence: () => VENCE, valTxt, valFalta, pelaValidade });
  }
  // 1.122.0 (o dono: "fui tentando usar tab… a seta para o lado não mexe", no computador): as setas nas escolhas e o Tab com
  // uma parada por campo, na janela aberta (o teclas.js, o mesmo em todos os apps)
  if (window.abaNova) window.abaNova.ligar(document); // 1.128.0: a tela numa aba nova pelo botão do meio do mouse
  // 1.127.0 (o dono: "algum atalho para expandir e retrair TUDO"): o Abrir tudo e o Fechar tudo; 1.131.0, nas janelas também,
  // numa linha no alto (o dono: "faltou o abrir tudo e fechar tudo dentro das telas de cadastro")
  // 1.164.0 (o dono: "os textos nunca devem cortar nos botões, em todos os apps"): sem o ícone, a linha de baixo, a letra menor
  if (window.semCorte) window.semCorte.observar(document, { botoes: ".seg > button, .btn, .chip, .pk, .ia-lg" });
  if (window.dobrarTudo) window.dobrarTudo.observar(document, { janelas: [{ janela: ".dlg-b", topo: ".dlg-h", cabecas: ".field.dobravel > [aria-expanded]" }] }); // 1.174.1: o botão no .dlg-h, antes do X
  // 1.131.0 (o dono: "nas telas de configurações o abrir tudo e fechar vale para todas as abas"): por um instante, as
  // Configurações desenham os cartões de todas as abas, e o Abrir tudo e o Fechar tudo tocam em todos
  document.addEventListener("input", (e) => { if (e.target && e.target.id === "side-busca") { SIDE_Q = e.target.value; filtraSide(); } });
  document.addEventListener("dobrartudo-todas", (e) => {
    if (base.name === "data") { CFG_TODAS = !!e.detail.liga; renderView(false); }
    else if (base.name === "news") { PESQ_TODAS = !!e.detail.liga; renderView(false); } // 1.136.0: as abas das Pesquisas da IA
  });
  if (window.tecladoComputador) window.tecladoComputador({ raiz: () => document, janelas: "dialog[open]:not(.ss-wrap)", grupos: ".pick-grid, .seg, .chips, .swatches, [role=radiogroup], [role=group]", adicionar: ".tabbar .tab-add", abas: "#side a, .tabbar a, [role=tab]" });
  if (!PREVIEW || window.INV_BACKEND) boot();
  else window.INV_BOOT = boot;
})();

// O teclado do celular: ao abrir uma janela, o campo recebe o foco enquanto ela ainda sobe, e o navegador rola as páginas
// em volta do app (a do Home Assistant) para "mostrar" o campo: a barra de cima some e a janela fica fora do lugar, até
// um toque. Aqui, quando um campo de texto recebe o foco (e quando o teclado muda a altura da tela), as páginas em volta
// voltam para o começo. A página do próprio app não é tocada. O mesmo código em todos os apps da família (teclado.js).
(function (win) {
  if (!win || win.__tecladoCalmo) return;
  win.__tecladoCalmo = true;
  // Nada abre o teclado sozinho (o dono: "tira de todos os apps essa merda de recurso de abrir automático o teclado"):
  // no celular, o foco num campo de texto só vem do toque da pessoa nele. O foco que o app põe (ao abrir uma janela, a
  // Conversa, um formulário) só vale se a pessoa já estava escrevendo: um campo com o foco agora ou há menos de 1 s.
  const fino = win.matchMedia && win.matchMedia("(hover: none) and (pointer: coarse)");
  const P = win.HTMLElement && win.HTMLElement.prototype;
  if (fino && fino.matches && P && P.focus) {
    let escrevendo = null, saiu = 0, toque = null, toqueEm = 0;
    const texto = (t) => {
      if (!t || !t.tagName || t.disabled || t.readOnly) return false;
      if (t.isContentEditable || t.tagName === "TEXTAREA") return true;
      return t.tagName === "INPUT" && /^(text|search|email|number|tel|url|password|)$/.test((t.getAttribute("type") || "").toLowerCase());
    };
    const alvo = (e) => (e.composedPath && e.composedPath()[0]) || e.target;
    const pode = () => !!escrevendo || Date.now() - saiu < 1000;
    // o toque foi no campo, no rótulo dele ou numa área de escrever (data-escrever: a folha do MemorIA, que põe o cursor ali)
    const tocou = (t) => {
      if (!toque || Date.now() - toqueEm > 1500) return false;
      if (toque === t || (t.contains && t.contains(toque))) return true;
      const r = toque.closest && toque.closest("label");
      return !!(r && (r.contains(t) || (r.htmlFor && r.htmlFor === t.id))) || !!(toque.closest && toque.closest("[data-escrever]"));
    };
    win.addEventListener("pointerdown", (e) => { toque = alvo(e); toqueEm = Date.now(); }, true);
    win.addEventListener("focusin", (e) => {
      const t = alvo(e);
      if (!texto(t)) { escrevendo = null; return; }
      // o foco que o navegador põe sozinho (a primeira caixa de uma janela que abre) também sai
      if (!pode() && !tocou(t)) { t.blur(); return; }
      escrevendo = t;
    }, true);
    // só a saída do campo em que a pessoa escrevia abre o prazo de 1 s: o foco que o navegador pôs e saiu (acima) não abre
    win.addEventListener("focusout", (e) => { const t = alvo(e); if (texto(t)) { if (t === escrevendo) saiu = Date.now(); escrevendo = null; } }, true);
    const focar = P.focus;
    P.focus = function () {
      if (texto(this) && !pode() && !tocou(this)) return;
      return focar.apply(this, arguments);
    };
  }
  const voltar = () => {
    for (const w of [win.parent, win.top]) {
      try {
        if (!w || w === win) continue;
        const el = w.document && w.document.scrollingElement;
        if (w.scrollY || (el && el.scrollTop)) w.scrollTo(0, 0);
      } catch (e) { /* outra origem: não dá para mexer */ }
    }
  };
  let ate = 0;
  const ciclo = () => { voltar(); if (Date.now() < ate) win.setTimeout(ciclo, 60); };
  win.addEventListener("focusin", (e) => {
    const t = (e.composedPath && e.composedPath()[0]) || e.target;
    if (!t || !/^(INPUT|TEXTAREA)$/.test(t.tagName || "")) return;
    const parado = Date.now() >= ate;
    ate = Date.now() + 900; // a janela sobe em 0,3 s e o teclado, logo depois
    if (parado) ciclo();
  }, true);
  if (win.visualViewport) win.visualViewport.addEventListener("resize", voltar);
})(window);
