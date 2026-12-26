/* Prévia do app: imita o servidor do Home Assistant em memória, com os dados reais (data.json).
   Nada é salvo; recarregar a página volta ao inventário original. */
(() => {
  "use strict";
  window.INV_PREVIEW = true;
  const DEF_CATS = [["eletronicos", "Eletrônicos"], ["moveis", "Móveis"], ["decoracao", "Decoração e arte"], ["colecao", "Colecionáveis"], ["cozinha", "Cozinha e bar"],
    ["texteis", "Tapetes e têxteis"], ["plantas", "Plantas"], ["livros", "Livros e jogos"], ["pets", "Pets"], ["saude", "Saúde"], ["vestuario", "Roupas e calçados"],
    ["utilidades", "Utilidades"], ["imoveis", "Imóveis"], ["veiculos", "Veículos"], ["outros", "Outros"]].map(([id, name]) => ({ id, name }));
  // 1.100.0: cada categoria com uma cor da paleta (o com_cores do server.py)
  const CORES = ["vermelho", "coral", "laranja", "ouro", "verde", "menta", "turquesa", "azul", "indigo", "lilas", "rosa", "grafite"];
  const comCores = (cats, cinza = (c) => c.id === "outros" || c.id === "c-outros") => {
    const livres = CORES.slice(0, -1).filter((k) => !cats.some((c) => c.cor === k));
    let volta = 0;
    for (const c of cats) if (!CORES.includes(c.cor)) c.cor = cinza(c) ? "grafite" : livres.shift() || CORES[volta++ % 11];
    return cats;
  };
  // 1.209.0: os cômodos também (o comodos_com_cor do server.py): as áreas no Grafite
  const comodosComCor = (rooms) => comCores(rooms, (r) => !!r.kind);
  const corDe = (body) => { if (body.cor == null || body.cor === "") return null; if (!CORES.includes(body.cor)) fail("Escolha uma cor da paleta."); return body.cor; };
  const catsOf = (d) => { if (!Array.isArray(d.cats) || !d.cats.length) d.cats = clone(DEF_CATS); return comCores(d.cats); };
  const CATS = { has: (k) => ST.data && catsOf(ST.data).some((c) => c.id === k) };
  // 1.82.0: as categorias dos consumíveis (à parte) e a duração estimada, como no server.py
  const DEF_CCATS = [["c-limpeza", "Limpeza"], ["c-higiene", "Higiene e cuidados"], ["c-despensa", "Cozinha e despensa"], ["c-farmacia", "Farmácia"], ["c-pets", "Pets"],
    ["c-papelaria", "Escritório e papelaria"], ["c-manutencao", "Manutenção e reparos"], ["c-eletronicos", "Pilhas e eletrônicos"], ["c-carro", "Carro"], ["c-jardim", "Jardim"],
    ["c-outros", "Outros"]].map(([id, name]) => ({ id, name }));
  const ccatsOf = (d) => { if (!Array.isArray(d.consCats) || !d.consCats.length) d.consCats = clone(DEF_CCATS); return comCores(d.consCats); };
  const isCons = (d, rid) => (d.rooms.find((r) => r.id === rid) || {}).kind === "consumiveis";
  // 1.115.0: à venda: true, false ou { price, note } → { at, price?, note? } (ou null), como o clean_sale do servidor
  const vendaDe = (v, antes) => {
    if (!v) return null;
    const o = typeof v === "object" ? v : {}, p = money(o.price), n = String(o.note || "").trim().slice(0, 200);
    if (typeof v !== "object" && antes) return antes;
    return { at: (antes && antes.at) || (typeof o.at === "string" && o.at) || new Date().toISOString(), ...(p > 0 ? { price: p } : {}), ...(n ? { note: n } : {}) };
  };
  // 1.224.0: emprestado: { lentTo, lentAt } (ou nada), como o _empresta do servidor
  const empDe = (b, antes = {}) => { const q = String(("lentTo" in b ? b.lentTo : antes.lentTo) || "").trim(); return q ? { lentTo: q, lentAt: b.lentAt || antes.lentAt || now().slice(0, 10) } : {}; };
  // 1.114.0: «005340-6 2014» → { fipe, fipeYear } (ou null), como o clean_fipe do servidor
  const fipeDe = (t) => { const m = /(\d{6})\s*-?\s*(\d)(?!\d)(.*)$/.exec(String(t || "")), a = m && /(19[5-9]\d|20\d\d)/.exec(m[3]); return m && a ? { fipe: `${m[1]}-${m[2]}`, fipeYear: +a[1] } : null; };
  // 1.91.0: os cômodos onde um consumível é usado: um id (o jeito de antes) ou uma lista; só os cômodos da casa
  const usados = (d, v) => [...new Set([].concat(v || []))].filter((id) => d.rooms.some((x) => x.id === id && !x.kind)).slice(0, 40);
  const consCat = (d, k) => (ccatsOf(d).some((c) => c.id === k) ? k : "c-outros");
  const dur = (v) => { const n = Math.trunc(+v); return n > 0 && n <= 3650 ? n : 0; };
  // 1.227.0: os aparelhos do Home Assistant (de exemplo) e, num item, a pilha e os aparelhos associados
  const APARELHOS = [["d1", "Sensor da porta", "Marca X", "PX-1", "Sala", { tipo: "CR2032", n: 1 }], ["d2", "TV da sala", "Marca Y", "TV-55", "Sala", null], ["d3", "Lâmpada do teto", "Marca X", "LZ-9", "Quarto", null],
    ["d4", "Controle da garagem", "Marca Z", "", "Garagem", { tipo: "AA", n: 2 }], ["d5", "Aspirador", "Marca Z", "R-2", "", null]];
  const doAparelho = (it, b) => {
    if ("pilha" in b) { delete it.pilha; if (b.pilha && b.pilha.tipo) it.pilha = { tipo: String(b.pilha.tipo).trim(), n: +b.pilha.n || 1 }; }
    if ("ha" in b) { delete it.ha; if ((b.ha || []).length) it.ha = [...b.ha]; }
    return it;
  };
  // 1.226.0, IN-R46: a validade (DD/MM/AAAA ou AAAA-MM-DD) e o lote da embalagem de um consumível, como o servidor
  const valDe = (v) => {
    const t = String(v || "").trim(), m = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(t), iso = m ? `${m[3]}-${m[2]}-${m[1]}` : t;
    if (t && !/^\d{4}-\d{2}-\d{2}$/.test(iso)) fail("Validade: uma data, como 31/12/2027.");
    return iso;
  };
  const embalagem = (it, nova, quando) => {
    const de = { ...("validade" in nova ? { validade: valDe(nova.validade) } : {}), ...("lote" in nova ? { lote: String(nova.lote || "").trim() } : {}) };
    if (Object.entries(de).some(([k, v]) => v !== (it[k] || ""))) it.valAt = quando || now();
    Object.assign(it, de);
    for (const k of ["validade", "lote"]) if (!it[k]) delete it[k];
    if (!it.validade && !it.lote) delete it.valAt;
    return it;
  };
  const foldName = (t) => String(t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();
  const kindRank = (r) => ({ bens: 1, consumiveis: 2 })[r.kind] || 0; // as áreas do sistema depois dos cômodos: Bens, Consumíveis
  const ST = { data: null, rev: 1, blobs: new Map(), jobs: new Map(), settings: { ai_entity: "", ai_search: "", ai_chat: "", ai: true, zones: false, ha_sensors: false, voice_stt: "", news: true, news_every: 0, news_notify: "", bens: true, itens: true, consumiveis: false, correria: false },
    news: { itens: {}, triagem: {}, ultima: null, apps: {}, apps_triagem: {}, apagadas: {} } };
  const now = () => new Date().toISOString();
  const clone = (o) => JSON.parse(JSON.stringify(o));
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));
  const fail = (msg, status = 400, extra = {}) => { throw Object.assign(new Error(msg), { status, data: { error: msg, ...extra } }); };
  const OFF = "Na prévia isso fica desligado. No Home Assistant, ";

  async function data() {
    if (!ST.data) {
      const r = await fetch("data.json", { cache: "no-store" });
      if (!r.ok) fail("Não consegui carregar os dados da prévia.", 500);
      ST.data = await r.json();
    }
    return ST.data;
  }
  function money(v) {
    if (v === "" || v == null) return 0;
    if (typeof v === "number") return Math.round(v * 100) / 100;
    let s = String(v).replace(/R\$|\s| /g, "");
    if (s.includes(",")) s = s.replace(/\./g, "").replace(",", ".");
    else if (/^\d{1,3}(\.\d{3})+$/.test(s)) s = s.replace(/\./g, "");
    const n = Number(s);
    if (!Number.isFinite(n) || n < 0) fail("Valor inválido. Use só números, como 1200 ou 1.200,50.");
    return Math.round(n * 100) / 100;
  }
  const nextSeq = (d, rid) => Math.max(0, ...d.items.filter((i) => i.room === rid).map((i) => i.seq || 0)) + 1;
  const room = (d, id) => d.rooms.find((r) => r.id === id);
  function build(d, b, restore) {
    const r = room(d, b.room);
    if (!r) fail("Escolha um cômodo que exista.");
    const name = String(b.name || "").trim();
    if (!name) fail("Preencha o campo nome.");
    const t = now();
    const seqs = new Set(d.items.filter((i) => i.room === r.id).map((i) => i.seq));
    const seq = restore && b.seq && !seqs.has(b.seq) ? b.seq : nextSeq(d, r.id);
    const ids = new Set(d.items.map((i) => i.id));
    let id = restore && b.id && !ids.has(b.id) ? b.id : `${r.code.toLowerCase()}-${String(seq).padStart(3, "0")}`;
    if (ids.has(id)) id += "-" + Math.random().toString(16).slice(2, 6);
    const emb = r.kind === "consumiveis" ? embalagem({}, { validade: b.validade, lote: b.lote }, restore ? b.valAt : "") : {};
    return {
      id, room: r.id, seq, zone: String(b.zone || "").trim(), name, details: String(b.details || "").trim(), ...emb,
      ...(r.kind === "consumiveis" ? { cat: consCat(d, b.cat), qty: "1", value: 0, dur: dur(b.dur), ...(dur(b.dur) ? { durAt: restore && b.durAt ? b.durAt : t } : {}), ...(usados(d, b.usedIn).length ? { usedIn: usados(d, b.usedIn) } : {}) }
        : { cat: CATS.has(b.cat) ? b.cat : "outros", qty: String(b.qty || "1").trim() || "1", value: money(b.value) }),
      photos: Array.isArray(b.photos) ? [...b.photos] : [], ...(b.photoSrc && Object.keys(b.photoSrc).length ? { photoSrc: { ...b.photoSrc } } : {}),
      checked: !!b.checked, flag: (b.flag || "").trim() || null,
      ...(r.kind !== "consumiveis" && /^\d{4}-\d{2}-\d{2}$/.test(b.warranty || "") ? { warranty: b.warranty } : {}), // 1.113.0: a Garantia até
      ...(r.kind !== "consumiveis" && b.cat === "veiculos" && fipeDe(b.fipe) ? fipeDe(b.fipe) : {}), // 1.114.0: a Tabela FIPE de um veículo
      ...(r.kind !== "consumiveis" ? { ...empDe(b), ...doAparelho({}, b), ...(b.brand ? { brand: b.brand } : {}), ...(b.model ? { model: b.model } : {}) } : {}),
      approx: true, source: b.source || "manual", createdAt: restore && b.createdAt ? b.createdAt : t, updatedAt: t,
    };
  }
  const bump = () => { ST.rev += 1; return ST.rev; };
  // 1.224.0: Dados › Apagados (o apagados.py): o que saiu, para o Trazer de volta
  ST.apagados = [];
  const apagou = (d, tipo, dado) => {
    const r = tipo === "item" ? room(d, dado.room) : null;
    ST.apagados.unshift({ id: `ap${ST.rev}-${dado.id}`, tipo, item: dado.id, nome: dado.name, comodo: (r && r.name) || "", area: (r && r.kind) || "", em: now(), junto: false, dado: clone(dado) });
  };
  const ordenaComodos = (d) => { d.rooms.sort((a, b) => kindRank(a) - kindRank(b) || a.order - b.order).forEach((x, i) => { x.order = i; }); comodosComCor(d.rooms); };

  // fotos enviadas na prévia ficam só na memória do navegador
  window.INV_PHOTO_STORE = (name, full, thumb) => { ST.blobs.set(name, { photos: URL.createObjectURL(full), thumbs: URL.createObjectURL(thumb) }); };
  window.INV_PHOTO_URL = (f, kind) => { const b = ST.blobs.get(f); return b ? b[kind] || b.photos : null; };
  window.INV_ANEXO_URL = (f) => window.INV_PHOTO_URL(f, "photos"); // 1.225.0: a nota em imagem, no Relatório para o seguro
  window.INV_EXPORT = () => OFF + "este botão baixa o arquivo para o seu computador.";
  window.INV_PRINT = OFF + "este botão baixa o PDF.";

  // Falar na prévia: sem microfone, um "gravador" de mentira e um exemplo do que alguém falou
  const SPEECH = "Cafeteira Nespresso vermelha, uns quinhentos reais. Liquidificador Philips Walita, duzentos reais. E duas almofadas cinzas de veludo.";
  const SPOKEN = [
    { name: "Cafeteira Nespresso vermelha", details: "Cafeteira de cápsulas Nespresso, vermelha.", cat: "cozinha", qty: "1", value: 500, zone: "", existing: "", confidence: "alta" },
    { name: "Liquidificador Philips Walita", details: "Liquidificador Philips Walita com jarra de plástico.", cat: "cozinha", qty: "1", value: 200, zone: "", existing: "", confidence: "alta" },
    { name: "Almofadas cinzas de veludo", details: "Duas almofadas decorativas de veludo cinza.", cat: "texteis", qty: "2", value: 80, zone: "", existing: "", confidence: "media" },
  ];
  window.INV_RECORDER = class {
    constructor(onLevel) { this.onLevel = onLevel; this.t0 = 0; this.timer = null; }
    async start() { await wait(250); this.t0 = Date.now(); this.timer = setInterval(() => { if (this.onLevel) this.onLevel(0.2 + Math.random() * 0.6); }, 120); }
    seconds() { return this.t0 ? (Date.now() - this.t0) / 1000 : 0; }
    stop() { const n = Math.max(16000, Math.round(this.seconds() * 16000)); this.cancel(); return new Int16Array(n); }
    cancel() { clearInterval(this.timer); this.timer = null; }
  };
  const STT = [{ id: "stt.exemplo", name: "Fala simulada da prévia" }, { id: "stt.home_assistant_cloud", name: "Home Assistant Cloud" }];

  // Buscar na internet na prévia: as "lojas" são o próprio inventário (itens com foto parecidos com o que foi buscado)
  const norm = (t) => String(t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  function webFind(d, q) {
    const words = norm(q).split(/[^a-z0-9]+/).filter((w) => w.length >= 3);
    const withPh = d.items.filter((i) => (i.photos || []).length && !(i.photoSrc || {})[i.photos[0]]);
    const score = (i) => words.filter((w) => norm(`${i.name} ${i.details}`).includes(w)).length;
    let hits = withPh.map((i) => [score(i), i]).filter((x) => x[0] > 0).sort((a, b) => b[0] - a[0]).map((x) => x[1]);
    const best = hits[0] || null;
    if (hits.length < 8) hits = hits.concat(withPh.filter((i) => !hits.includes(i) && (!best || i.cat === best.cat)).slice(0, 12));
    const seen = new Set();
    hits = hits.filter((i) => !seen.has(i.photos[0]) && seen.add(i.photos[0])); // a mesma foto de cômodo vale para vários itens
    const results = hits.slice(0, 6).map((i, n) => ({ n, kind: "jpeg", file: i.photos[0], image: "", page: `https://previa.inventaria/produto/${encodeURIComponent(i.id)}`, site: "exemplo da prévia", w: null, h: null }));
    const product = best ? { name: best.name, details: best.details || "", cat: best.cat || "", value: best.value || 0 } : null;
    return { results, product };
  }
  window.INV_WEB_IMG = (job, n) => { const j = ST.jobs.get(job); const r = j && j.results.find((x) => x.n === +n); return r ? `photos/${r.file}` : ""; };

  const EXAMPLES = [
    { name: "Luminária de mesa articulada preta", details: "Luminária de braço articulado em metal preto com cúpula cônica.", cat: "decoracao", qty: "1", value: 90, zone: "", existing: "", confidence: "alta" },
    { name: "Caneca de cerâmica branca", details: "Caneca lisa de cerâmica branca, cerca de 300 ml.", cat: "cozinha", qty: "2", value: 30, zone: "", existing: "", confidence: "media" },
    { name: "Fone de ouvido Bluetooth", details: "Fone over-ear preto dobrável.", cat: "eletronicos", qty: "1", value: 180, zone: "Eletrônicos", existing: "", confidence: "baixa" },
  ];

  async function handle(method, path, body = {}) {
    const d = await data();
    let m;
    if (method === "GET" && path === "api/data") {
      const st = ST.settings;
      comodosComCor(d.rooms);
      return { ...clone(d), rev: ST.rev, version: "%%V%%", user: null, features: { ai: true, share: false },
        settings: { ai_entity: st.ai_entity, ai_search: st.ai_search, ai_chat: st.ai_chat || "", voice_stt: st.voice_stt, ai: st.ai !== false, zones: st.zones === true, ha_sensors: st.ha_sensors === true, news: st.news !== false, news_every: st.news_every || 0, news_notify: st.news_notify || "", bens: st.bens !== false, itens: st.itens !== false, consumiveis: st.consumiveis === true, cons_comodo: st.cons_comodo === true, correria: st.correria === true, accent: st.accent ?? null, accent_daily: st.accent_daily ?? null, news_hora: st.news_hora || "10:00", news_aviso: st.news_aviso === true, news_para: st.news_para || [], news_apps: st.news_apps === true, anexos: st.anexos === true, graficos_ordem: st.graficos_ordem || [], graficos_ocultos: st.graficos_ocultos || [],
          ...Object.fromEntries(["agora_ordem", "agora_ocultos", "relatorio_ordem", "relatorio_ocultos"].map((k) => [k, st[k] || []])), backup_auto: st.backup_auto !== false,
          garantia_aviso: st.garantia_aviso === true, garantia_hora: st.garantia_hora || "10:00", garantia_para: st.garantia_para || [] }, correria_uso: null,
        notebook: { conectado: false, envios: {} }, // 1.180.0: sem o CorrerIA na prévia, o Mandar ao Gemini Notebook não aparece
        // 1.179.5: sem o GerencIA e o EconomIA na prévia, o porquê no lugar do que depende deles (como no servidor)
        motivos: { valor_hoje: "O GerencIA não está compartilhando: ligue em GerencIA › Integrações com outros apps.", receber: "O GerencIA não está compartilhando: ligue em GerencIA › Integrações com outros apps.",
          ...(st.consumiveis === true ? { compras: "O EconomIA não está compartilhando: ligue em EconomIA › Opções › Reposição › Consumíveis do InventarIA." } : {}),
          memoria: "O MemorIA não está compartilhando: ligue em MemorIA › Integrações › InventarIA › Equipamentos do InventarIA." } };
    }
    if (method === "GET" && path === "api/rev") return { rev: ST.rev, correria_uso: null };
    if (method === "GET" && path === "api/novidades") return { versoes: "%%NOVIDADES%%" }; // 1.223.0: a lista, posta pelo build_preview.py
    if (method === "POST" && path === "api/items") {
      const restore = !!body._restore;
      const it = build(d, body, restore);
      d.items.push(it);
      if (restore) ST.apagados = ST.apagados.filter((x) => x.item !== it.id);
      return { item: clone(it), rev: bump() };
    }
    if (method === "POST" && path === "api/items/batch") {
      const created = (body.items || []).map((b) => { const it = build(d, b, false); d.items.push(it); return it; });
      const rp = body.roomPhoto;
      if (rp && room(d, rp.room) && !room(d, rp.room).photos.some((p) => p.file === rp.file)) room(d, rp.room).photos.push({ file: rp.file, label: rp.label || "" });
      return { items: clone(created), rooms: clone(d.rooms), rev: bump() };
    }
    // 1.115.0: Vendas (pôr à venda fica no PUT do item; aqui o Vendido, o Desfazer e o Apagar dos vendidos)
    if ((m = path.match(/^api\/items\/([^/]+)\/sell$/)) && method === "POST") {
      const it = d.items.find((i) => i.id === decodeURIComponent(m[1]));
      if (!it) fail("Este item não existe mais.", 404);
      if (isCons(d, it.room)) fail("Um consumível não vai à venda.");
      const valor = money(body.value);
      if (!(valor >= 0) || String(body.value == null ? "" : body.value).trim() === "") fail("Coloque o valor da venda.");
      d.items.splice(d.items.indexOf(it), 1);
      const v = { ...it, soldValue: valor, soldAt: body.date || now().slice(0, 10), soldTs: now(), soldRoom: (room(d, it.room) || {}).name || "" };
      delete v.sale;
      d.sold = (d.sold || []).filter((x) => x.id !== v.id).concat([v]);
      return { sold: clone(v), recebido: false, erro_gerencia: "", rev: bump() };
    }
    // 1.178.0: o Amei e o Odiei de um consumível, e as marcas e os produtos odiados, como o servidor
    if ((m = path.match(/^api\/items\/([^/]+)\/gosto$/)) && method === "POST") {
      const it = d.items.find((i) => i.id === decodeURIComponent(m[1]));
      if (!it) fail("Este item não existe mais.", 404);
      if (!isCons(d, it.room)) fail("Só um consumível tem o Amei e o Odiei.");
      const v = body.gosto, antes = it.gosto || {};
      if (!v) delete it.gosto;
      else if (v !== "amei" && v !== "odiei") fail('gosto vale "amei", "odiei" ou "" (tira).');
      else {
        const por = "porque" in body ? String(body.porque || "").trim() : antes.v === v ? antes.por || "" : "";
        it.gosto = { v, at: body.at || (antes.v === v && antes.at) || now(), ...(por ? { por } : {}), ...(body.by ? { by: body.by } : {}) };
      }
      it.updatedAt = now();
      return { item: clone(it), rev: bump() };
    }
    // 1.179.3: e os amados de fora do inventário (marcados no EconomIA), o mesmo jeito
    if ((m = path.match(/^api\/(odiados|amados)$/)) && method === "POST") {
      const k = m[1], um = k === "amados" ? "amado" : "odiado";
      if (body.tipo !== "marca" && body.tipo !== "produto") fail('tipo vale "marca" ou "produto".');
      const nome = String(body.nome || "").replace(/\s+/g, " ").trim();
      if (!nome) fail("Preencha o campo nome.");
      d[k] = d[k] || [];
      let o = d[k].find((x) => x.tipo === body.tipo && foldName(x.nome) === foldName(nome));
      if (!o) { o = { id: body.id || `${k.slice(0, 2)}-${Math.random().toString(16).slice(2, 10)}`, tipo: body.tipo, nome, at: body.at || now(), ...(body.by ? { by: body.by } : {}) }; d[k].push(o); }
      if ("porque" in body) { if (String(body.porque || "").trim()) o.por = String(body.porque).trim(); else delete o.por; }
      return { [um]: clone(o), rev: bump() };
    }
    // 1.215.0: o lápis dos Gostos: o mesmo registro, com o nome, o tipo e o porquê novos, na mesma lista ou na outra
    if ((m = path.match(/^api\/(odiados|amados)\/([^/]+)$/)) && method === "PUT") {
      const k = m[1], para = body.lista || k, o = (d[k] || []).find((x) => x.id === decodeURIComponent(m[2]));
      if (!o) fail(`Esta marca ou produto não está mais nos ${k}.`, 404);
      const nome = "nome" in body ? String(body.nome || "").replace(/\s+/g, " ").trim() : o.nome, tipo = body.tipo || o.tipo;
      if (!nome) fail("Preencha o campo nome.");
      d[para] = d[para] || [];
      const igual = d[para].find((x) => x !== o && x.tipo === tipo && foldName(x.nome) === foldName(nome));
      if (igual) fail(`${igual.nome} já está nos ${para}.`, 409);
      Object.assign(o, { tipo, nome });
      if ("porque" in body) { if (String(body.porque || "").trim()) o.por = String(body.porque).trim(); else delete o.por; }
      if (para !== k) { d[k] = d[k].filter((x) => x !== o); d[para].push(o); }
      return { [para === "amados" ? "amado" : "odiado"]: clone(o), rev: bump() };
    }
    if ((m = path.match(/^api\/(odiados|amados)\/([^/]+)$/)) && method === "DELETE") {
      const k = m[1], um = k === "amados" ? "amado" : "odiado";
      const o = (d[k] || []).find((x) => x.id === decodeURIComponent(m[2]));
      if (!o) fail(`Esta marca ou produto não está mais nos ${k}.`, 404);
      d[k] = d[k].filter((x) => x !== o);
      return { [um]: clone(o), rev: bump() };
    }
    // 1.157.0: Arquivar e Substituir (os consumíveis), como o servidor
    if ((m = path.match(/^api\/items\/([^/]+)\/(archive|substitute)$/)) && method === "POST") {
      const consDe = (id) => { const x = d.items.find((i) => i.id === id); if (!x) fail("Este item não existe mais.", 404); if (!isCons(d, x.room)) fail("Só os consumíveis vão para os arquivados."); return x; };
      const it = consDe(decodeURIComponent(m[1])), ts = now();
      if (m[2] === "archive") {
        if (body.on === false) { delete it.archived; delete it.replacedBy; } else if (!it.archived) it.archived = ts;
        it.updatedAt = ts;
        return { item: clone(it), rev: bump() };
      }
      if (it.archived) fail(`${it.name} já está nos arquivados.`, 409);
      const dur = +body.dur || 0;
      let nv, criado = false, reativado = false;
      if (body.id) {
        nv = consDe(String(body.id));
        if (nv === it) fail("Escolha outro consumível para entrar no lugar.");
        reativado = !!nv.archived; delete nv.archived; delete nv.replacedBy;
        if (dur) nv.dur = dur;
        if (nv.dur) nv.durAt = ts;
        if (String(nv.valAt || "").slice(0, 10) !== ts.slice(0, 10)) embalagem(nv, { validade: "", lote: "" }); // 1.226.0: comprado agora
        nv.updatedAt = ts;
      } else {
        const cat = ccatsOf(d).some((c) => c.id === body.cat) ? body.cat : it.cat; // 1.161.0: o que a IA leu
        nv = build(d, { room: it.room, name: body.name, details: body.details || "", cat, dur: dur || it.dur, usedIn: it.usedIn || [], photos: body.photos || [], source: body.source || "manual" }, false);
        d.items.push(nv); criado = true;
      }
      it.archived = ts; it.replacedBy = nv.id; it.updatedAt = ts;
      return { antigo: clone(it), novo: clone(nv), criado, reativado, rev: bump() };
    }
    if ((m = path.match(/^api\/sold\/([^/]+)\/restore$/)) && method === "POST") {
      const v = (d.sold || []).find((x) => x.id === decodeURIComponent(m[1]));
      if (!v) fail("Essa venda não existe mais.", 404);
      d.sold = d.sold.filter((x) => x !== v);
      const it = { ...v }; for (const k of Object.keys(it)) if (k.startsWith("sold")) delete it[k];
      if (!room(d, it.room)) it.room = d.rooms[0].id;
      it.updatedAt = now(); d.items.push(it);
      return { item: clone(it), rev: bump() };
    }
    if ((m = path.match(/^api\/sold\/([^/]+)$/)) && method === "DELETE") {
      const v = (d.sold || []).find((x) => x.id === decodeURIComponent(m[1]));
      if (v) apagou(d, "vendido", v);
      d.sold = (d.sold || []).filter((x) => x !== v);
      return { ok: true, rev: bump() };
    }
    // 1.226.0, IN-R46: o produto de um código de barras lido no Novo consumível: um exemplo
    if (method === "GET" && (m = path.match(/^api\/ean\/(\d{8,14})$/))) return { ean: m[1], nome: "Produto de exemplo", categoria: "c-despensa", foto: false };
    if (method === "POST" && path === "api/items/bulk") { // Buscar › Selecionar: vários de uma vez, tudo ou nada
      const plan = (body.items || []).map((ch) => {
        const it = d.items.find((i) => i.id === ch.id);
        if (!it) fail("Um dos itens não existe mais. Atualize a página.", 404);
        if ("room" in ch && ch.room !== it.room && !room(d, ch.room)) fail("Escolha um cômodo que exista.");
        if ("cat" in ch && !CATS.has(ch.cat) && !ccatsOf(d).some((c) => (c.id || c[0]) === ch.cat)) fail("Escolha uma categoria que exista.");
        return [it, ch];
      });
      if (!plan.length) fail("Escolha os itens.");
      const t = now();
      for (const [it, ch] of plan) {
        if ("room" in ch && ch.room !== it.room) {
          const used = new Set(d.items.filter((i) => i.room === ch.room).map((i) => i.seq));
          it.seq = ch.seq && !used.has(ch.seq) ? ch.seq : nextSeq(d, ch.room);
          it.room = ch.room;
        }
        if ("cat" in ch) it.cat = ch.cat;
        if ("zone" in ch) it.zone = String(ch.zone || "").trim();
        // o − e o + da linha (durMais) e o Desfazer deles e do Comprei hoje (dur e durAt), só num consumível
        if (isCons(d, it.room) && ch.durMais && dur(it.dur)) it.dur = Math.min(3650, Math.max(1, dur(it.dur) + ch.durMais));
        else if (isCons(d, it.room) && "dur" in ch) { if ("durAt" in ch) it.durAt = ch.durAt || ""; else if (dur(ch.dur) !== dur(it.dur)) it.durAt = t; it.dur = dur(ch.dur); }
        if (isCons(d, it.room) && ("validade" in ch || "lote" in ch)) embalagem(it, { validade: ch.validade, lote: ch.lote }, ch.valAt); // o Desfazer do Comprei hoje
        else if (!isCons(d, it.room)) embalagem(it, { validade: "", lote: "" });
        if ("usedIn" in ch) { if (usados(d, ch.usedIn).length) it.usedIn = usados(d, ch.usedIn); else delete it.usedIn; }
        if ("sale" in ch && !isCons(d, it.room)) { const s = vendaDe(ch.sale, it.sale); if (s) it.sale = s; else delete it.sale; }
        // 1.174.0: o Arquivar do Selecionar dos Consumíveis (false volta a usar)
        if ("archived" in ch && isCons(d, it.room)) { if (ch.archived) it.archived = it.archived || t; else { delete it.archived; delete it.replacedBy; } }
        it.updatedAt = t;
      }
      return { items: clone(plan.map(([it]) => it)), rev: bump() };
    }
    // 1.224.0: o Juntar do Selecionar (as contas do juntar.py, encurtadas)
    const junta = (fica, ids, soma = true) => {
      const its = [...new Set(ids || [])].map((id) => d.items.find((i) => i.id === id));
      if (its.length < 2 || its.length > 6) fail("Escolha de 2 a 6 itens para juntar.");
      if (its.includes(undefined)) fail("Um dos itens não existe mais. Atualize a página.", 404);
      const cheio = (i) => ["details", "zone", "flag", "value", "warranty", "brand", "model", "sale", "lentTo", "dur", "usedIn", "gosto"].filter((k) => i[k]).length * 100 + (i.photos || []).length + (i.anexos || []).length;
      const it = its.find((i) => i.id === fica) || [...its].sort((a, b) => cheio(b) - cheio(a))[0], outros = its.filter((i) => i !== it), novo = clone(it), campos = [];
      const cons = isCons(d, it.room);
      for (const [k, nome] of [["details", "os detalhes"], ["flag", "a observação"], ...(cons ? [["dur", "a duração"], ["gosto", "o gosto"]] : [["warranty", "a garantia"], ["sale", "o À venda"], ["lentTo", "o emprestado"]])]) {
        const o = !novo[k] && outros.find((x) => x[k]);
        if (o) { novo[k] = clone(o[k]); campos.push(nome); if (k === "lentTo") novo.lentAt = o.lentAt; }
      }
      const traz = (k, max, ch) => {
        const tem = new Set((it[k] || []).map(ch)), mais = outros.flatMap((o) => o[k] || []).filter((x) => !tem.has(ch(x)) && tem.add(ch(x)));
        const cabe = mais.slice(0, Math.max(0, max - (it[k] || []).length));
        if (cabe.length) novo[k] = [...(it[k] || []), ...clone(cabe)];
        return cabe.length;
      };
      const f = traz("photos", 12, (x) => x), a = cons ? 0 : traz("anexos", 6, (x) => x.file);
      const dono = [it, ...outros].find((i) => +i.value);
      if (!cons && dono && dono !== it) novo.valueAt = dono.valueAt || dono.createdAt;
      if (!cons && !soma && dono) novo.value = dono.value; // 1.225.0: É o mesmo item
      else if (!cons && soma) {
        const q = its.map((i) => String(i.qty || "1").replace(/^~\s*/, ""));
        novo.qty = q.every((x) => /^\d+$/.test(x)) ? String(q.reduce((t, x) => t + +x, 0)) : [it, ...outros].map((i) => i.qty || "1").join(" + ").slice(0, 30);
        novo.value = Math.round(its.reduce((t, i) => t + (+i.value || 0), 0) * 100) / 100;
      }
      novo.joined = [...(it.joined || []), ...outros.flatMap((o) => [{ id: o.id, name: o.name }, ...(o.joined || [])])];
      const vem = [f && `${f} foto${f > 1 ? "s" : ""}`, a && `${a} anexo${a > 1 ? "s" : ""}`, ...campos, cons && "as compras"].filter(Boolean);
      return { it, outros, novo, vem: vem.length > 1 ? `${vem.slice(0, -1).join(", ")} e ${vem[vem.length - 1]}` : vem.join(""), qtd: cons ? null : novo.qty || "1", valor: cons ? null : novo.value || 0 };
    };
    if (method === "GET" && (m = path.match(/^api\/items\/juntar[?]ids=(.*)$/))) {
      const ids = m[1].split(",").map(decodeURIComponent);
      return { fica: junta("", ids).it.id, opcoes: Object.fromEntries(ids.map((id) => { const r = junta(id, ids), m = junta(id, ids, false); return [id, { vem: r.vem, qtd: r.qtd, valor: r.valor, fora: "", mesmo: m.qtd ? { qtd: m.qtd, valor: m.valor } : null }]; })) };
    }
    if (method === "POST" && path === "api/items/juntar") {
      const antes = clone(d.items), fora = clone(ST.apagados), r = junta(body.fica, body.ids, body.mesmo !== true);
      Object.keys(r.it).forEach((k) => delete r.it[k]);
      Object.assign(r.it, r.novo, { updatedAt: now() });
      d.items = d.items.filter((i) => !r.outros.includes(i));
      for (const o of r.outros) { apagou(d, "item", o); ST.apagados[0].junto = true; }
      ST.juntou = { codigo: String(Date.now()), antes, fora };
      return { item: clone(r.it), sairam: r.outros.map((o) => o.id), codigo: ST.juntou.codigo, rev: bump() };
    }
    if (method === "POST" && path === "api/items/juntar/desfazer") {
      if (!ST.juntou || ST.juntou.codigo !== body.codigo) fail("Não dá mais para desfazer. O que saiu está em Mais › Configurações › Dados › Apagados.", 404);
      d.items = ST.juntou.antes; ST.apagados = ST.juntou.fora; ST.juntou = null;
      return { items: clone(d.items), rev: bump() };
    }
    if ((m = path.match(/^api\/items\/([^/?]+)([?]desfazer=1)?$/))) {
      const it = d.items.find((i) => i.id === decodeURIComponent(m[1]));
      if (!it) fail("Este item não existe mais.", 404);
      if (method === "DELETE") { d.items.splice(d.items.indexOf(it), 1); if (!m[2]) apagou(d, "item", it); return { item: clone(it), rev: bump() }; }
      if (method === "PUT") {
        if (body._base && body._base !== it.updatedAt) fail("Este item foi alterado em outro aparelho.", 409, { item: clone(it) });
        if (body.room && body.room !== it.room) { if (!room(d, body.room)) fail("Escolha um cômodo que exista."); it.room = body.room; it.seq = nextSeq(d, body.room); }
        for (const k of ["zone", "details", "flag", "source"]) if (k in body) it[k] = typeof body[k] === "string" ? body[k].trim() : body[k];
        if (isCons(d, it.room)) delete it.warranty;
        else if ("warranty" in body) { if (/^\d{4}-\d{2}-\d{2}$/.test(body.warranty || "")) it.warranty = body.warranty; else delete it.warranty; }
        if (isCons(d, it.room) || "lentTo" in body) { // 1.224.0: Emprestado para
          const e = isCons(d, it.room) ? {} : empDe(body, it);
          delete it.lentTo; delete it.lentAt; Object.assign(it, e);
          if (e.lentTo) d.lentNames = [e.lentTo, ...(d.lentNames || []).filter((n) => foldName(n) !== foldName(e.lentTo))].slice(0, 8);
        }
        if (isCons(d, it.room)) { delete it.pilha; delete it.ha; } else doAparelho(it, body); // 1.227.0
        if (isCons(d, it.room)) delete it.sale; // 1.115.0: à venda
        else if ("sale" in body) { const s = vendaDe(body.sale, it.sale); if (s) it.sale = s; else delete it.sale; }
        if (isCons(d, it.room) || it.cat !== "veiculos") { delete it.fipe; delete it.fipeYear; }
        else if ("fipe" in body) { delete it.fipe; delete it.fipeYear; Object.assign(it, fipeDe(body.fipe) || {}); }
        if ("name" in body) { const n = String(body.name || "").trim(); if (!n) fail("Preencha o campo nome."); it.name = n; }
        if (isCons(d, it.room)) { it.cat = consCat(d, "cat" in body ? body.cat : it.cat); if ("dur" in body) { if (dur(body.dur) !== dur(it.dur)) it.durAt = now(); it.dur = dur(body.dur); }
          if (body._comprado === true && dur(it.dur)) it.durAt = now(); // o Comprei hoje
          // 1.226.0: e a validade e o lote da embalagem antiga saem; os gravados hoje ficam
          embalagem(it, { ...(body._comprado === true && String(it.valAt || "").slice(0, 10) !== now().slice(0, 10) ? { validade: "", lote: "" } : {}), ...("validade" in body ? { validade: body.validade } : {}), ...("lote" in body ? { lote: body.lote } : {}) });
          if ("usedIn" in body) { if (usados(d, body.usedIn).length) it.usedIn = usados(d, body.usedIn); else delete it.usedIn; } }
        else {
          embalagem(it, { validade: "", lote: "" });
          it.cat = CATS.has("cat" in body ? body.cat : it.cat) ? ("cat" in body ? body.cat : it.cat) : "outros";
          if ("qty" in body) it.qty = String(body.qty || "1").trim() || "1";
          if ("value" in body) { const v = money(body.value); if (v !== it.value) it.valueAt = now(); it.value = v; }
          if (body.valueAt) it.valueAt = /T/.test(body.valueAt) ? body.valueAt : `${body.valueAt}T00:00:00-03:00`; // a data da compra (o Ler com a IA)
        }
        if ("photos" in body) it.photos = [...(body.photos || [])];
        if ("photos" in body || "photoSrc" in body) {
          const src = Object.fromEntries(Object.entries(body.photoSrc || it.photoSrc || {}).filter(([f]) => it.photos.includes(f)));
          if (Object.keys(src).length) it.photoSrc = src; else delete it.photoSrc;
        }
        it.updatedAt = now();
        return { item: clone(it), rev: bump() };
      }
    }
    if (method === "POST" && path === "api/cats" && body.kind === "consumiveis") {
      const cats = ccatsOf(d), name = String(body.name || "").trim().replace(/\s+/g, " ");
      if (!name) fail("Preencha o campo nome da categoria.");
      if (cats.some((c) => foldName(c.name) === foldName(name))) fail(`Já existe a categoria ${name}.`);
      const base = "c-" + (foldName(name).replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 34) || "categoria");
      let id = base, n = 2;
      while (cats.some((c) => c.id === id)) id = `${base}-${n++}`;
      const cat = { id, name, ...(corDe(body) ? { cor: corDe(body) } : {}) };
      const at = cats.findIndex((c) => c.id === "c-outros");
      cats.splice(at < 0 ? cats.length : at, 0, cat);
      return { cat: clone(cat), cats: clone(catsOf(d)), consCats: clone(comCores(cats)), rev: bump() };
    }
    if ((m = path.match(/^api\/cats\/(c-[a-z0-9_-]+)$/)) && ccatsOf(d).some((c) => c.id === m[1])) {
      const cats = ccatsOf(d), cat = cats.find((c) => c.id === m[1]);
      if (method === "PUT") {
        const cor = corDe(body);
        if ("name" in body || !cor) {
          const name = String(body.name || "").trim().replace(/\s+/g, " ");
          if (!name) fail("Preencha o campo nome da categoria.");
          if (cats.some((c) => c.id !== cat.id && foldName(c.name) === foldName(name))) fail(`Já existe a categoria ${name}.`);
          cat.name = name;
        }
        if (cor) cat.cor = cor;
        return { cat: clone(cat), cats: clone(catsOf(d)), consCats: clone(comCores(cats)), rev: bump() };
      }
      if (method === "DELETE") {
        if (cat.id === "c-outros") fail("A categoria Outros não pode ser apagada.");
        let moved = 0;
        d.items.forEach((i) => { if (i.cat === cat.id) { i.cat = "c-outros"; moved++; } });
        cats.splice(cats.indexOf(cat), 1);
        return { moved, cats: clone(catsOf(d)), consCats: clone(cats), rev: bump() };
      }
    }
    if (method === "POST" && path === "api/cats") {
      const cats = catsOf(d), name = String(body.name || "").trim().replace(/\s+/g, " ");
      if (!name) fail("Preencha o campo nome da categoria.");
      if (cats.some((c) => foldName(c.name) === foldName(name))) fail(`Já existe a categoria ${name}.`);
      const base = foldName(name).replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 36) || "categoria";
      let id = base, n = 2;
      while (cats.some((c) => c.id === id)) id = `${base}-${n++}`;
      const cat = { id, name, ...(corDe(body) ? { cor: corDe(body) } : {}) };
      const at = cats.findIndex((c) => c.id === "outros");
      cats.splice(at < 0 ? cats.length : at, 0, cat);
      return { cat: clone(cat), cats: clone(comCores(cats)), rev: bump() };
    }
    if ((m = path.match(/^api\/cats\/([a-z0-9_-]+)$/))) {
      const cats = catsOf(d), cat = cats.find((c) => c.id === m[1]);
      if (!cat) fail("Esta categoria não existe mais.", 404);
      const fixa = ["eletronicos", "utilidades", "veiculos"].includes(cat.id);
      if (fixa && method !== "PUT") fail(`${cat.name} é uma categoria fixa (as novidades e os recursos): não dá para apagar.`);
      if (method === "PUT") {
        const cor = corDe(body);
        if ("name" in body || !cor) {
          const name = String(body.name || "").trim().replace(/\s+/g, " ");
          if (!name) fail("Preencha o campo nome da categoria.");
          if (cats.some((c) => c.id !== cat.id && foldName(c.name) === foldName(name))) fail(`Já existe a categoria ${name}.`);
          if (fixa && name !== cat.name) fail(`${cat.name} é uma categoria fixa (as novidades e os recursos): não dá para renomear.`);
          cat.name = name;
        }
        if (cor) cat.cor = cor;
        return { cat: clone(cat), cats: clone(comCores(cats)), rev: bump() };
      }
      if (method === "DELETE") {
        if (cat.id === "outros") fail("A categoria Outros não pode ser apagada.");
        let moved = 0;
        d.items.forEach((i) => { if (i.cat === cat.id) { i.cat = "outros"; moved++; } });
        cats.splice(cats.indexOf(cat), 1);
        return { moved, cats: clone(cats), rev: bump() };
      }
    }
    if (method === "POST" && path === "api/rooms" && body.kind === "bens") { // a área Bens (fora de casa): criada uma vez
      if (ST.settings.bens === false) fail("Os bens estão desligados. Para usar, ligue em Mais › Configurações › Opções.", 409);
      let r = d.rooms.find((x) => x.kind === "bens");
      if (!r) {
        r = { id: room(d, "bens") ? "bens-2" : "bens", code: d.rooms.some((x) => x.code === "BEN") ? "BEN2" : "BEN", name: "Bens", kind: "bens", order: d.rooms.length, cover: 0, photos: [], updatedAt: now() };
        d.rooms.push(r);
        const cats = catsOf(d), at = cats.findIndex((c) => c.id === "outros");
        for (const [id, name] of [["imoveis", "Imóveis"], ["veiculos", "Veículos"]]) if (!cats.some((c) => c.id === id)) cats.splice(at < 0 ? cats.length : at, 0, { id, name });
      }
      return { room: clone(r), rooms: clone(d.rooms), cats: clone(catsOf(d)), rev: bump() };
    }
    if (method === "POST" && path === "api/rooms" && body.kind === "consumiveis") { // 1.78.0: a área Consumíveis (o que se gasta): criada uma vez
      if (ST.settings.consumiveis !== true) fail("Os consumíveis estão desligados. Para usar, ligue em Mais › Configurações › Opções.", 409);
      let r = d.rooms.find((x) => x.kind === "consumiveis");
      if (!r) {
        r = { id: room(d, "consumiveis") ? "consumiveis-2" : "consumiveis", code: d.rooms.some((x) => x.code === "CON") ? "CON2" : "CON", name: "Consumíveis", kind: "consumiveis", order: d.rooms.length, cover: 0, photos: [], updatedAt: now() };
        d.rooms.push(r);
        d.rooms.sort((a, b) => kindRank(a) - kindRank(b) || a.order - b.order).forEach((x, i) => { x.order = i; });
      }
      return { room: clone(r), rooms: clone(d.rooms), cats: clone(catsOf(d)), rev: bump() };
    }
    if (method === "POST" && path === "api/rooms") {
      const name = String(body.name || "").trim();
      if (!name) fail("Dê um nome ao cômodo.");
      let id = name.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "comodo";
      while (room(d, id)) id += "-2";
      let code = String(body.code || name).normalize("NFD").replace(/[^A-Za-z0-9]/g, "").toUpperCase().slice(0, 4) || "CMD";
      if (d.rooms.some((r) => r.code === code)) code = code.slice(0, 3) + "2";
      const geral = room(d, "geral");
      const cor = corDe(body);
      const r = { id, code, name, order: geral ? geral.order - 0.5 : d.rooms.length, cover: 0, photos: [], updatedAt: now(), ...(cor ? { cor } : {}) };
      d.rooms.push(r);
      d.rooms.sort((a, b) => kindRank(a) - kindRank(b) || a.order - b.order).forEach((x, i) => { x.order = i; });
      comodosComCor(d.rooms);
      return { room: clone(r), rooms: clone(d.rooms), rev: bump() };
    }
    if (method === "POST" && path === "api/rooms/order") {
      const pos = new Map((body.ids || []).map((id, i) => [id, i]));
      d.rooms.forEach((r) => { r.order = pos.has(r.id) ? pos.get(r.id) : 999; });
      d.rooms.sort((a, b) => kindRank(a) - kindRank(b) || a.order - b.order).forEach((x, i) => { x.order = i; });
      return { rooms: clone(d.rooms), rev: bump() };
    }
    // 1.225.0: o Conferir de um cômodo (as contas do conferencia.py, encurtadas)
    if ((m = path.match(/^api\/rooms\/([^/]+)\/conferir$/)) && method === "POST") {
      const r = room(d, decodeURIComponent(m[1]));
      if (!r) fail("Este cômodo não existe mais.", 404);
      const ids = d.items.filter((i) => i.room === r.id && !i.lentTo).map((i) => i.id), antes = (r.conf || {}).fim || (r.conf || {}).antes;
      let c = r.conf && !body.de_novo ? r.conf : { desde: now(), aqui: [], nao: [], ...(antes ? { antes } : {}) };
      for (const [i, v] of Object.entries(body.marcas || {}).filter(([k]) => ids.includes(k))) {
        const poe = (l, sim) => [...l.filter((x) => x !== i), ...(sim ? [i] : [])], tinha = c.nao.includes(i);
        c = c.fim ? { ...c, n: c.n + (v === "aqui" && tinha ? 1 : v === "nao" && !tinha ? -1 : 0), nao: poe(c.nao, v === "nao") }
          : { ...c, aqui: poe(c.aqui, v === "aqui"), nao: poe(c.nao, v === "nao") };
      }
      if (body.terminar && !c.fim) {
        const nao = ids.filter((i) => c.nao.includes(i) || (body.resto === "nao" && !c.aqui.includes(i)));
        c = { fim: now(), n: ids.length - nao.length, nao };
      }
      r.conf = c;
      return { room: clone(r), rev: bump() };
    }
    if ((m = path.match(/^api\/rooms\/([^/]+)\/photos$/)) && method === "POST") {
      const r = room(d, decodeURIComponent(m[1]));
      if (!r) fail("Este cômodo não existe mais.", 404);
      if (!r.photos.some((p) => p.file === body.file)) r.photos.push({ file: body.file, label: body.label || "" });
      return { room: clone(r), rev: bump() };
    }
    if ((m = path.match(/^api\/rooms\/([^/]+)$/))) {
      const r = room(d, decodeURIComponent(m[1]));
      if (!r) fail("Este cômodo não existe mais.", 404);
      if (method === "DELETE") {
        if (d.items.some((i) => i.room === r.id)) fail("Mova ou apague os itens deste cômodo antes de apagá-lo.");
        d.rooms.splice(d.rooms.indexOf(r), 1);
        apagou(d, "comodo", r);
        return { room: clone(r), rooms: clone(d.rooms), rev: bump() };
      }
      if (method === "PUT") {
        if ("name" in body) { const n = String(body.name || "").trim(); if (!n) fail("Dê um nome ao cômodo."); r.name = n; }
        if ("code" in body) {
          const c = String(body.code || "").toUpperCase().replace(/[^A-Z0-9]/g, "").slice(0, 4);
          if (!c) fail("O código precisa ter de 1 a 4 letras ou números.");
          if (d.rooms.some((x) => x.code === c && x.id !== r.id)) fail(`O código ${c} já é usado por outro cômodo.`);
          r.code = c;
        }
        if (corDe(body)) r.cor = body.cor;
        if ("photos" in body) r.photos = clone(body.photos || []);
        if ("cover" in body) r.cover = Number.isInteger(body.cover) && body.cover < Math.max(1, r.photos.length) ? body.cover : 0;
        if (r.cover >= Math.max(1, r.photos.length)) r.cover = 0;
        r.updatedAt = now();
        return { room: clone(r), rev: bump() };
      }
    }
    if (method === "POST" && path === "api/photos") {
      return { file: `previa-${Date.now()}-${Math.random().toString(16).slice(2, 8)}.jpg` };
    }
    if (method === "GET" && path === "api/ai/status") {
      return { ready: true, preview: true, reason: null, entities: [{ id: "ai_task.exemplo", name: "Exemplo simulado", attachments: true }],
        agents: [{ id: "conversation.exemplo", name: "Assistente de exemplo" }], selected: ST.settings.ai_entity || "", chat: ST.settings.ai_chat || "", search: ST.settings.ai_search || "" };
    }
    const aiOff = () => { if (ST.settings.ai === false) fail("A IA está desligada. Para usar, ligue em Mais › Configurações › Integrações.", 409); };
    // a Memória da IA (uma lista só, de todos os apps): na prévia, fica na memória da página
    if (path === "api/memoria-ia") {
      ST.memoriaIa = ST.memoriaIa || [{ id: "m1", texto: "Creme é sempre da categoria Higiene", em: "2026-11-02T09:30:00-03:00", app: "InventarIA", quem: "Ana" }];
      if (method === "POST") {
        if (body && body.acao === "apagar") ST.memoriaIa = ST.memoriaIa.filter((x) => x.id !== body.id);
        else {
          const t = String((body && body.texto) || "").replace(/\s+/g, " ").trim().slice(0, 240);
          if (t.length < 3) fail("Escreva o que é para lembrar.", 400);
          if (!ST.memoriaIa.some((x) => x.texto.toLowerCase() === t.toLowerCase())) ST.memoriaIa.push({ id: "m" + Date.now(), texto: t, em: new Date().toISOString(), app: "InventarIA", quem: "Ana" });
        }
      }
      return { lista: clone(ST.memoriaIa), max: 60 };
    }
    if (method === "GET" && path.startsWith("api/voice/status")) {
      const sel = STT.find((e) => e.id === ST.settings.voice_stt);
      return { ready: true, engine: (sel || STT[0]).id, language: "pt-BR", name: (sel || STT[0]).name, assistant: sel ? "" : "Assistente de exemplo",
        engines: clone(STT), selected: ST.settings.voice_stt || "", missing: false };
    }
    if (method === "POST" && path === "api/voice") { aiOff(); await wait(900); return { text: SPEECH, engine: "stt.exemplo", name: STT[0].name }; }
    // a IA escolhe o cômodo de cada item pelo nome dos cômodos da casa (o que não der para saber fica para a pessoa)
    const guessRoom = (re) => { const r = d.rooms.find((x) => !x.kind && re.test(x.name.normalize("NFD").replace(/[\u0300-\u036f]/g, ""))); return r ? r.id : ""; };
    const fixedRoom = () => (d.rooms.some((x) => x.id === body.room && !x.kind) ? body.room : "");
    if (method === "POST" && path === "api/ai/text") {
      aiOff(); await wait(1600);
      const items = clone(SPOKEN).map((it, i) => ({ ...it, room: (i < 2 ? guessRoom(/cozinha/i) : "") || fixedRoom() }));
      const one = new Set(items.map((it) => it.room)).size === 1 ? items[0].room : "";
      return { items, room: one, example: true };
    }
    if (method === "POST" && path === "api/web-photos") {
      aiOff();
      const id = Math.random().toString(16).slice(2, 10).padEnd(8, "0") + Math.random().toString(16).slice(2, 10).padEnd(8, "0");
      ST.jobs.set(id, { at: Date.now(), ...webFind(d, body.name) });
      return { id };
    }
    if ((m = path.match(/^api\/web-photos\/([a-f0-9]+)$/))) {
      const j = ST.jobs.get(m[1]);
      if (method === "DELETE") { ST.jobs.delete(m[1]); return { ok: true }; }
      if (!j) fail("Esta busca terminou. Busque de novo.", 404);
      aiOff();
      const t = Date.now() - j.at;
      if (t < 1600) return { stage: "busy", msg: t < 800 ? "Procurando o produto na internet…" : "Conferindo as fotos das páginas…", results: [] };
      if (!j.results.length) return { stage: "error", msg: "Não achei fotos desse produto nas páginas que a IA encontrou. Tente buscar só pela marca e o modelo.", results: [], product: j.product };
      return { stage: "done", msg: "", results: j.results.map(({ file, ...r }) => r), product: j.product, example: true };
    }
    // Novidades de todos: a "IA" da prévia escolhe os eletrônicos e aparelhos, e cada um ganha as novidades de exemplo
    const newsCats = () => ["eletronicos"].filter((c) => CATS.has(c)); // só Eletrônicos, como o servidor
    const PICK = /\b(tv|televis|notebook|computador|celular|tablet|geladeira|micro-?ondas|maquina|lavadora|lampada|fone|soundbar|cafeteira|ar.condicionado|aspirador|roteador|impressora|monitor|console|camera|forno)/i;
    const plain = (t) => String(t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
    const exampleNews = (name) => {
      const y = new Date().getFullYear();
      return { produto: name, novidades: [
        { tipo: "atualizacao", titulo: "Atualização de software com correções", resumo: "O fabricante liberou uma versão nova, com correções de estabilidade.", data: `${y}-09`, fonte: "https://exemplo.com/atualizacao", site: "exemplo.com", boato: false },
        { tipo: "sucessor", titulo: "Modelo novo da mesma linha anunciado", resumo: "A geração seguinte chega com melhorias de consumo e conexão.", data: `${y}-10`, fonte: "https://exemplo.com/lancamento", site: "exemplo.com", boato: false },
        { tipo: "lancamento", titulo: "Versão nova pode chegar no próximo ano", resumo: "Sites de tecnologia falam de uma versão nova; o fabricante não confirmou.", data: "", fonte: "https://exemplo.com/rumor", site: "exemplo.com", boato: true },
      ].sort((a, b) => (b.data || "0").localeCompare(a.data || "0")).slice(0, 3) }; // só as 3 mais recentes, como o servidor
    };
    // o mesmo equipamento em vários cômodos (no plural, noutra cor ou noutra ordem) é um só (como news_group_key do servidor)
    const NOISE = new Set(("de da do das dos com sem e em para pra a o as os na no nas nos and with the of cor preto preta branco branca cinza prata " +
      "prateado prateada dourado dourada azul azui vermelho vermelha verde rosa roxo roxa lila amarelo amarela laranja bege marrom grafite chumbo " +
      "vinho creme nude champagne titanio black white silver gray grey gold blue red green pink purple graphite").split(" "));
    const groupKey = (it) => {
      const words = (plain(it.name).match(/[a-z0-9]+(?:-[a-z0-9]+)*/g) || []).map((w) => (w.length > 3 && w.endsWith("s") && !/\d/.test(w) ? w.slice(0, -1) : w));
      const codes = [...new Set(words.filter((w) => w.length >= 3 && /\d/.test(w) && /[a-z]/.test(w)))].sort();
      if (codes.length && words.length) return `${words[0]}|${codes.join(" ")}`;
      return [...new Set(words.filter((w) => !NOISE.has(w)))].sort().join(" ") || words.join(" ");
    };
    const sameGroup = (it) => d.items.filter((x) => groupKey(x) === groupKey(it));
    const newsJobOf = () => [...ST.jobs.entries()].find(([, j]) => j.lote && !j.done);
    // Apps do celular (1.56.0): os apps de exemplo de dois celulares (no Home Assistant, vêm do sensor Último app usado)
    const APPS = [["com.exemplo.casaconectada", "Casa Conectada", ["Ana"]], ["com.exemplo.musicaja", "Música Já", ["Ana", "Beto"]],
      ["com.exemplo.mercadinho", "Mercadinho", ["Beto"]], ["com.android.launcher3", "Tela inicial", ["Ana", "Beto"]]];
    const appsOn = () => ST.settings.news_apps === true && ST.settings.news !== false;
    const exampleAppNews = (name) => ({ produto: name, novidades: [
      { tipo: "atualizacao", titulo: "Novo modo de economia de bateria", resumo: "Exemplo da prévia: no Home Assistant, a IA busca as novidades deste app.", data: `${new Date().getFullYear()}-10`, fonte: "https://exemplo.com/blog", site: "exemplo.com", boato: false }] });
    // 1.62.0: a que não estava na conferência anterior ganha nova: true (como news_mark do servidor); 1.171.0: a que ainda não
    // foi aberta continua nova, e novas_agora conta só as novas desta vez (o resumo do Conferir)
    const markNews = (before, found, fora = []) => {
      const tira = new Set(fora), todas = found.novidades;
      found = { ...found, novidades: todas.filter((x) => !tira.has(x.fonte) && !tira.has(plain(x.titulo))) };
      found.apagadas = todas.length - found.novidades.length;
      const at = new Date().toISOString();
      let agora = 0;
      const novidades = found.novidades.map((x) => {
        const old = ((before && before.novidades) || []).find((o) => o.fonte === x.fonte || plain(o.titulo) === plain(x.titulo));
        if (!old) { agora++; return { ...x, desde: at, nova: true }; }
        return { ...x, ...(old.desde ? { desde: old.desde } : {}), ...(old.nova ? { nova: true } : {}) };
      });
      return { ...found, novidades, novas_agora: agora };
    };
    // 1.66.0: Renomear (apps_nomes); 1.68.0: Apagar (apps_fora)
    const appsList = () => ({ sensores: 2, celulares: ["Ana", "Beto"], lista: APPS.filter(([pacote]) => !(ST.news.apps_fora || []).includes(pacote)).map(([pacote, nome, pessoas]) => {
      const t = ST.news.apps_triagem[pacote], novo = (ST.news.apps_nomes || {})[pacote];
      return { pacote, nome: novo || nome, ...(novo ? { renomeado: true } : {}), pessoas, ultimo: new Date().toISOString(), conferir: t ? t.conferir : null, manual: !!(t && t.manual), res: ST.news.apps[pacote] || null };
    }) });
    // 1.215.0: o que ninguém leu, uma linha por equipamento ou app (como novas_por_ler do servidor)
    const novasPorLer = () => {
      const out = [], vistos = new Set();
      const linha = (v, k) => {
        const novas = ((v && v.news && v.news.novidades) || []).filter((n) => n.nova).sort((a, b) => String(b.data || "").localeCompare(String(a.data || "")));
        if (novas.length) out.push({ ...k, titulo: novas[0].titulo });
      };
      for (const it of d.items) {
        if (!ST.news.itens[it.id] || vistos.has(groupKey(it))) continue;
        vistos.add(groupKey(it));
        linha(ST.news.itens[it.id], { tipo: "item", id: it.id, itens: sameGroup(it).map((x) => x.id), nome: it.name, onde: (room(d, it.room) || {}).name || "" });
      }
      if (appsOn()) for (const a of appsList().lista) linha(a.res, { tipo: "app", id: a.pacote, nome: a.nome, onde: a.pessoas.join(", ") });
      return out;
    };
    const newsTick = (j) => { // a conferência anda com o relógio: um item a cada 0,7 s
      const n = Math.min(j.todo.length, Math.floor((Date.now() - j.at) / 700));
      for (const it of j.todo.slice(j.saved, n)) {
        if (it.rec) { // 1.68.0: Só eletrônicos (e Todas): os recursos dos que ainda não têm
          for (const x of sameGroup(it)) if (it.de_novo || !(ST.rec || {})[x.id]) ST.rec = { ...(ST.rec || {}), [x.id]: { recursos: [{ nome: "Wi-Fi", detalhe: "Exemplo da prévia: no Home Assistant, a IA diz os recursos deste modelo." }, { nome: "Timer", detalhe: "Programa a hora de ligar e desligar." }], fonte: "", at: new Date().toISOString() } };
          j.recs = (j.recs || 0) + 1;
          continue;
        }
        const news = it.app ? markNews((ST.news.apps[it.app] || {}).news, exampleAppNews(it.name), (ST.news.apps_apagadas || {})[it.app]) : markNews((ST.news.itens[it.id] || {}).news, exampleNews(it.name), (ST.news.apagadas || {})[it.id]);
        if (news.novas_agora) j.novos = (j.novos || 0) + 1;
        if (it.app) ST.news.apps[it.app] = { at: new Date().toISOString(), news };
        else for (const x of sameGroup(it)) ST.news.itens[x.id] = { at: new Date().toISOString(), news };
      }
      j.saved = n;
      if (n >= j.todo.length && !j.done) {
        j.done = true;
        const conf = n - (j.recs || 0);
        j.summary = { conferidos: conf, com_novidades: conf, novos: j.novos || 0, selecionados: conf, em_dia: 0, erros: 0, recursos: j.recs || 0 };
        if (j.so !== "recursos") ST.news.ultima = { at: new Date().toISOString(), ...j.summary };
      }
      return n;
    };
    if (method === "GET" && path.startsWith("api/news?item=")) {
      aiOff();
      return ST.news.itens[decodeURIComponent(path.slice("api/news?item=".length))] || {};
    }
    if (method === "GET" && path.startsWith("api/news?pacote=")) return ST.news.apps[decodeURIComponent(path.slice("api/news?pacote=".length))] || {}; // 1.215.0
    if (method === "GET" && path === "api/news") {
      aiOff();
      const cats = newsCats(), tri = ST.news.triagem;
      const live = newsJobOf();
      if (live) newsTick(live[1]);
      const lj = newsJobOf();
      const grupos = Object.fromEntries(d.items.filter((i) => cats.includes(i.cat) || i.id in ST.news.itens).map((i) => [i.id, groupKey(i)]));
      return { cats, triagem: { ...tri }, grupos, pendentes: d.items.filter((i) => cats.includes(i.cat) && !(i.id in tri)).length,
        itens: { ...ST.news.itens }, ultima: ST.news.ultima, job: lj ? { id: lj[0], stage: "busy", msg: "Conferindo…", progress: null, summary: null } : null,
        apps: appsOn() ? appsList() : null, novas: novasPorLer() };
    }
    if (method === "DELETE" && path.startsWith("api/news?item=")) { // 1.63.0: Apagar as de um equipamento (e dos outros cômodos com o mesmo)
      const it = d.items.find((i) => i.id === decodeURIComponent(path.slice("api/news?item=".length)));
      if (!it) fail("Item não encontrado.", 404);
      ST.news.apagadas = ST.news.apagadas || {};
      for (const x of sameGroup(it)) {
        const v = ST.news.itens[x.id];
        if (!v) continue;
        ST.news.apagadas[x.id] = [...(ST.news.apagadas[x.id] || []), ...v.news.novidades.flatMap((n) => [n.fonte, plain(n.titulo)])];
        v.news = { ...v.news, novidades: [], apagadas: v.news.novidades.length + (v.news.apagadas || 0) };
      }
      return ST.news.itens[it.id] || {};
    }
    if (method === "DELETE" && path.startsWith("api/news?pacote=")) { // 1.70.0: Apagar as de um app
      const pkg = decodeURIComponent(path.slice("api/news?pacote=".length));
      const v = ST.news.apps[pkg];
      if (!v || !v.news) fail("Este app não tem novidades.", 404);
      ST.news.apps_apagadas = ST.news.apps_apagadas || {};
      ST.news.apps_apagadas[pkg] = [...(ST.news.apps_apagadas[pkg] || []), ...v.news.novidades.flatMap((n) => [n.fonte, plain(n.titulo)])];
      v.news = { ...v.news, novidades: [], apagadas: v.news.novidades.length + (v.news.apagadas || 0) };
      return v;
    }
    if (method === "DELETE" && path === "api/news") {
      for (const [id, j] of ST.jobs) if (j.lote) { j.done = true; ST.jobs.delete(id); }
      const manual = Object.fromEntries(Object.entries(ST.news.apps_triagem).filter(([, v]) => v.manual)); // a escolha da pessoa fica
      ST.news = { itens: {}, triagem: {}, ultima: null, apps: {}, apps_triagem: manual, apagadas: {} };
      return handle("GET", "api/news", {});
    }
    if (method === "PUT" && path === "api/news/app/nome") {
      aiOff();
      const nome = String(body.nome || "").split(/\s+/).filter(Boolean).join(" ");
      ST.news.apps_nomes = { ...(ST.news.apps_nomes || {}) };
      if (nome) ST.news.apps_nomes[body.pacote] = nome; else delete ST.news.apps_nomes[body.pacote];
      return handle("GET", "api/news", {});
    }
    if (method === "DELETE" && path.startsWith("api/news/app?pacote=")) {
      aiOff();
      const p = decodeURIComponent(path.slice("api/news/app?pacote=".length));
      ST.news.apps_fora = [...(ST.news.apps_fora || []), p];
      delete ST.news.apps[p]; delete ST.news.apps_triagem[p];
      return handle("GET", "api/news", {});
    }
    if (method === "POST" && path === "api/news/visto") { // 1.68.0: abriu: deixam de ser novas
      aiOff();
      const alvos = body.item ? sameGroup(d.items.find((i) => i.id === body.item) || { name: "" }).map((x) => ST.news.itens[x.id]) : [ST.news.apps[body.pacote]];
      let n = 0;
      for (const v of alvos) for (const x of ((v && v.news && v.news.novidades) || [])) if (x.nova) { delete x.nova; n++; }
      return { vistas: n };
    }
    if (method === "PUT" && path === "api/news/app") {
      const a = APPS.find((x) => x[0] === body.pacote);
      if (!a) fail("App não encontrado.", 404);
      ST.news.apps_triagem[a[0]] = { conferir: body.acompanhar === true, manual: true };
      if (body.acompanhar !== true) delete ST.news.apps[a[0]];
      return handle("GET", "api/news", {});
    }
    // Encontrar apps com IA (1.59.0): na prévia, a "IA" acha sempre os mesmos apps
    if (method === "POST" && path === "api/news/apps/ler") {
      aiOff();
      if (!(body.fotos || []).length && !String(body.texto || "").trim()) fail("Escolha os prints ou cole os nomes dos apps.");
      const ja = new Set(APPS.map((x) => x[1]));
      return { apps: [["com.exemplo.casaconectada", "Casa Conectada", false], ["com.exemplo.bancolua", "Banco Lua", false], ["", "Mapa Fácil", false], ["com.android.settings", "Configurações", true]]
        .map(([pacote, nome, sistema]) => ({ id: pacote || "ia." + plain(nome).replace(/[^a-z0-9]+/g, "_"), nome, pacote, sistema, ja: ja.has(nome) })) };
    }
    if (method === "POST" && path === "api/news/apps/adicionar") {
      let n = 0;
      for (const x of body.apps || []) {
        const id = x.pacote || x.id;
        if (APPS.some((a) => a[0] === id || a[1] === x.nome)) continue;
        APPS.push([id, x.nome, ["Ana"]]); ST.news.apps_triagem[id] = { conferir: true, manual: true }; n++;
      }
      return { ...handle("GET", "api/news", {}), adicionados: n };
    }
    if (method === "POST" && path === "api/news/app") {
      aiOff();
      const a = APPS.find((x) => x[0] === body.pacote);
      if (!a) fail("App não encontrado.", 404);
      const id = Math.random().toString(16).slice(2, 10).padEnd(8, "0") + Math.random().toString(16).slice(2, 10).padEnd(8, "0");
      ST.jobs.set(id, { at: Date.now(), news: true, name: a[1], app: a[0] });
      return { id };
    }
    if (method === "POST" && path === "api/news/all") {
      aiOff();
      const live = newsJobOf();
      if (live) return { id: live[0] };
      const so = (body && body.so) || ""; // as Novidades (Todos ou Os que faltam), Só equipamentos (itens), Só apps (apps) ou Só eletrônicos (recursos)
      const cats = so === "apps" || so === "recursos" ? [] : newsCats();
      for (const i of d.items) if (cats.includes(i.cat) && !(i.id in ST.news.triagem)) ST.news.triagem[i.id] = PICK.test(plain(i.name));
      const week = body && body.todos === true ? Date.now() + 1 : Date.now() - 7 * 864e5; // 1.191.0: o Todos confere de novo até os da semana
      const seen = new Set();
      const todo = d.items.filter((i) => cats.includes(i.cat) && (ST.news.triagem[i.id] || ST.news.itens[i.id]) && !(ST.news.itens[i.id] && Date.parse(ST.news.itens[i.id].at) > week))
        .filter((i) => !seen.has(groupKey(i)) && seen.add(groupKey(i))); // uma busca por equipamento
      if (appsOn() && (so === "" || so === "apps")) { // e os apps: a "IA" deixa a tela inicial de fora
        for (const [p] of APPS) if (!ST.news.apps_triagem[p]) ST.news.apps_triagem[p] = { conferir: !/launcher/.test(p) };
        for (const [p, name] of APPS) if ((ST.news.apps_triagem[p].conferir || ST.news.apps[p]) && !(ST.news.apps[p] && Date.parse(ST.news.apps[p].at) > week)) todo.push({ name, app: p });
      }
      const id = Math.random().toString(16).slice(2, 10).padEnd(8, "0") + Math.random().toString(16).slice(2, 10).padEnd(8, "0");
      if (so === "" || so === "recursos") { // os recursos dos eletrônicos que ainda não têm, um por equipamento
        const vistos = new Set();
        for (const i of d.items.filter((x) => x.cat === "eletronicos")) {
          if (vistos.has(groupKey(i))) continue;
          vistos.add(groupKey(i));
          const escolhido = so === "recursos" && Array.isArray(body.itens) ? sameGroup(i).some((x) => body.itens.includes(x.id)) : null; // o Todos dos Recursos (1.191.0)
          if (escolhido === null ? !sameGroup(i).some((x) => (ST.rec || {})[x.id]) : escolhido) todo.push({ rec: true, id: i.id, name: i.name, de_novo: escolhido === true });
        }
      }
      ST.jobs.set(id, { lote: true, so, at: Date.now(), todo, saved: 0, done: false });
      return { id };
    }
    if ((m = path.match(/^api\/news\/([a-f0-9]+)$/)) && ST.jobs.get(m[1]) && ST.jobs.get(m[1]).lote) {
      const j = ST.jobs.get(m[1]);
      if (method === "DELETE") { j.done = true; ST.jobs.delete(m[1]); return { ok: true }; }
      aiOff();
      const n = newsTick(j);
      if (!j.done) return { stage: "busy", msg: `Conferindo ${n + 1} de ${j.todo.length}: ${j.todo[n].name}`, progress: { feitos: n, total: j.todo.length, atual: j.todo[n].name } };
      return { stage: "done", msg: "", summary: { ...(j.summary || ST.news.ultima) }, example: true };
    }
    if (method === "POST" && path === "api/chat") {
      aiOff();
      await wait(900);
      const last = [...(body.messages || [])].reverse().find((m) => m.role === "user");
      if ((body.anexos || []).length) return { reply: `Exemplo da prévia: no Home Assistant, a IA olha ${body.anexos.length > 1 ? `os ${body.anexos.length} arquivos` : "o arquivo"} e responde de verdade.`, entity: "ai_task.exemplo" };
      return { reply: `Exemplo da prévia: no Home Assistant, a IA responde de verdade, com os dados desta tela.\n- Você perguntou: “${String(last ? last.text : "").slice(0, 120)}”`, entity: "ai_task.exemplo" };
    }
    // Tabela FIPE (1.114.0): aqui, um valor de exemplo (nada é consultado)
    if (method === "GET" && path.startsWith("api/fipe?item=")) {
      const it = d.items.find((i) => i.id === decodeURIComponent(path.slice("api/fipe?item=".length)));
      if (!it || !it.fipe) throw Object.assign(new Error("Esse item não tem o código da Tabela FIPE."), { status: 400 });
      return { codigo: it.fipe, ano: it.fipeYear, valor: 85608, marca: "Marca Exemplo", modelo: "Modelo Exemplo 2.0", combustivel: "Gasolina", mes: "novembro de 2026", anos: [it.fipeYear] };
    }
    // Avaliar com IA (1.103.0): o parecer de um consumível (aqui, um exemplo)
    if (method === "GET" && path.startsWith("api/parecer?item=")) {
      aiOff();
      return (ST.par || {})[decodeURIComponent(path.slice("api/parecer?item=".length))] || {};
    }
    if (method === "POST" && path === "api/parecer") {
      aiOff();
      const it = d.items.find((i) => i.id === body.item);
      if (!it) fail("Item não encontrado.", 404);
      const id = Math.random().toString(16).slice(2, 10).padEnd(8, "0") + Math.random().toString(16).slice(2, 10).padEnd(8, "0");
      ST.jobs.set(id, { at: Date.now(), item: it.id });
      return { id };
    }
    // Pesquisas da IA › Pareceres (1.107.0): os consumíveis com a nota, Avaliar vários e Apagar
    const parEx = (it) => ({ nota: 4, resumo: `Exemplo da prévia: no Home Assistant, a IA pesquisa as avaliações de ${it.name} e diz se vale a pena.`,
      fortes: ["Rende bastante"], fracos: ["A embalagem vaza se ficar deitada"], dicas: ["Guarde em pé."], alternativas: [], preco: "R$ 20 a R$ 30", fontes: [], at: new Date().toISOString() });
    const consDe = () => d.items.filter((i) => { const r = d.rooms.find((x) => x.id === i.room); return r && r.kind === "consumiveis"; });
    if (method === "GET" && path === "api/parecer/todos") {
      aiOff();
      const lj = [...ST.jobs.entries()].find(([, j]) => j.lote && j.feitos < j.lote.length);
      return { itens: Object.fromEntries(consDe().map((i) => { const p = (ST.par || {})[i.id]; return [i.id, p ? { nota: p.nota, at: p.at } : null]; })),
        job: lj ? { id: lj[0], stage: "busy", msg: "Avaliando…", progress: null } : null };
    }
    if (method === "POST" && path === "api/parecer/lote") {
      aiOff();
      const cons = consDe();
      const ids = body.itens ? cons.filter((i) => body.itens.includes(i.id)).map((i) => i.id) : cons.filter((i) => !(ST.par || {})[i.id]).map((i) => i.id);
      if (!ids.length) fail(body.itens ? "Escolha pelo menos um consumível." : "Todos os consumíveis já têm parecer.");
      const id = Math.random().toString(16).slice(2, 10).padEnd(8, "0") + Math.random().toString(16).slice(2, 10).padEnd(8, "0");
      ST.jobs.set(id, { at: Date.now(), lote: ids, feitos: 0 });
      return { id };
    }
    // 1.109.0: o Limpar dos Recursos e dos Pareceres (todos)
    if (method === "DELETE" && path === "api/parecer?todos=1") { ST.par = {}; return {}; }
    if (method === "DELETE" && path === "api/recursos?todos=1") { ST.rec = {}; return {}; }
    if (method === "DELETE" && path.startsWith("api/parecer?item=")) {
      const { [decodeURIComponent(path.slice("api/parecer?item=".length))]: _fora, ...resto } = ST.par || {};
      ST.par = resto;
      return {};
    }
    if (method === "DELETE" && path.startsWith("api/recursos?item=")) {
      const { [decodeURIComponent(path.slice("api/recursos?item=".length))]: _fora, ...resto } = ST.rec || {};
      ST.rec = resto;
      return {};
    }
    if ((m = path.match(/^api\/parecer\/([a-f0-9]+)$/)) && (ST.jobs.get(m[1]) || {}).lote) {
      const j = ST.jobs.get(m[1]);
      if (method === "DELETE") { ST.jobs.delete(m[1]); return { ok: true }; }
      const n = Math.min(j.lote.length, Math.floor((Date.now() - j.at) / 900));
      for (const iid of j.lote.slice(j.feitos, n)) { const it = d.items.find((i) => i.id === iid); if (it) ST.par = { ...(ST.par || {}), [iid]: parEx(it) }; }
      j.feitos = n;
      if (n < j.lote.length) {
        const it = d.items.find((i) => i.id === j.lote[n]);
        return { stage: "busy", msg: `Avaliando ${n + 1} de ${j.lote.length}: ${it ? it.name : ""}`, progress: { feitos: n, total: j.lote.length, atual: it ? it.name : "" } };
      }
      return { stage: "done", msg: "", summary: { avaliados: n, erros: 0, total: n }, progress: { feitos: n, total: n, atual: "" } };
    }
    if ((m = path.match(/^api\/parecer\/([a-f0-9]+)$/))) {
      const j = ST.jobs.get(m[1]);
      if (method === "DELETE") { ST.jobs.delete(m[1]); return { ok: true }; }
      if (!j) fail("Esta avaliação terminou. Avalie de novo.", 404);
      if (Date.now() - j.at < 1200) return { stage: "busy", msg: "Avaliando…" };
      const parecer = { nota: 4, resumo: "Exemplo da prévia: no Home Assistant, a IA pesquisa as avaliações deste produto e diz se vale a pena.",
        fortes: ["Rende bastante"], fracos: ["A embalagem vaza se ficar deitada"], dicas: ["Guarde em pé."], alternativas: [], preco: "R$ 20 a R$ 30", fontes: [], at: new Date().toISOString() };
      ST.par = { ...(ST.par || {}), [j.item]: parecer };
      return { stage: "done", msg: "", parecer };
    }
    // Recursos (1.54.0): o que o equipamento tem, ditos pela IA (aqui, um exemplo)
    if (method === "GET" && path.startsWith("api/recursos?item=")) {
      aiOff();
      return (ST.rec || {})[decodeURIComponent(path.slice("api/recursos?item=".length))] || {};
    }
    // Novidades › Eletrônicos (1.65.0): os recursos de todos os eletrônicos; a busca de todos completa os que faltam
    const recDe = (id) => { const r = (ST.rec || {})[id]; return r ? { n: r.recursos.length, at: r.at } : null; };
    if (method === "GET" && path === "api/recursos/todos") {
      aiOff();
      const els = d.items.filter((i) => i.cat === "eletronicos");
      return { itens: Object.fromEntries(els.map((i) => [i.id, recDe(i.id)])), grupos: Object.fromEntries(els.map((i) => [i.id, groupKey(i)])) };
    }
    if (method === "POST" && path === "api/recursos") {
      aiOff();
      const it = d.items.find((i) => i.id === body.item);
      if (!it) fail("Item não encontrado.", 404);
      const id = Math.random().toString(16).slice(2, 10).padEnd(8, "0") + Math.random().toString(16).slice(2, 10).padEnd(8, "0");
      ST.jobs.set(id, { at: Date.now(), rec: true, item: it.id });
      return { id };
    }
    if ((m = path.match(/^api\/recursos\/([a-f0-9]+)$/))) {
      const j = ST.jobs.get(m[1]);
      if (method === "DELETE") { ST.jobs.delete(m[1]); return { ok: true }; }
      if (!j) fail("Esta busca terminou. Veja de novo.", 404);
      if (Date.now() - j.at < 1200) return { stage: "busy", msg: "Procurando os recursos…" };
      const rec = { recursos: [{ nome: "Wi-Fi", detalhe: "Exemplo da prévia: no Home Assistant, a IA diz os recursos deste modelo." }, { nome: "Timer", detalhe: "Programa a hora de ligar e desligar." }], fonte: "", at: new Date().toISOString() };
      ST.rec = { ...(ST.rec || {}), [j.item]: rec };
      return { stage: "done", msg: "", rec };
    }
    // 1.165.0: Preços de mercado (venda de usados no Brasil)
    const MERC_CATS = ["eletronicos", "utilidades", "veiculos"];
    const mercEx = (it) => {
      const base = Math.max(50, Math.round((+it.value || 450) * 0.65));
      return { produto: it.name, preco_medio: base, preco_min: Math.round(base * 0.8), preco_max: Math.round(base * 1.25),
        resumo: `Exemplo da prévia: no Home Assistant, a IA pesquisa anúncios de ${it.name} usado no Brasil.`, fontes: [], at: new Date().toISOString() };
    };
    const mercDe = () => d.items.filter((i) => { const r = d.rooms.find((x) => x.id === i.room); return (!r || r.kind !== "consumiveis") && MERC_CATS.includes(i.cat); });
    if (method === "GET" && path.startsWith("api/mercado?item=")) {
      aiOff();
      return (ST.merc || {})[decodeURIComponent(path.slice("api/mercado?item=".length))] || {};
    }
    if (method === "POST" && path === "api/mercado") {
      aiOff();
      const it = d.items.find((i) => i.id === body.item);
      if (!it) fail("Item não encontrado.", 404);
      const id = Math.random().toString(16).slice(2, 10).padEnd(8, "0") + Math.random().toString(16).slice(2, 10).padEnd(8, "0");
      ST.jobs.set(id, { at: Date.now(), item: it.id, merc: true });
      return { id };
    }
    if (method === "GET" && path === "api/mercado/todos") {
      aiOff();
      const lj = [...ST.jobs.entries()].find(([, j]) => j.mercLote && j.feitos < j.mercLote.length);
      const itens = {}, grupos = {};
      for (const i of mercDe()) {
        const x = (ST.merc || {})[i.id];
        itens[i.id] = x ? { preco_medio: x.preco_medio, preco_min: x.preco_min, preco_max: x.preco_max, at: x.at } : null;
        grupos[i.id] = groupKey(i);
      }
      return { itens, grupos, job: lj ? { id: lj[0], stage: "busy", msg: "Pesquisando…", progress: null } : null };
    }
    if (method === "POST" && path === "api/mercado/lote") {
      aiOff();
      const list = mercDe();
      const ids = body.itens ? list.filter((i) => body.itens.includes(i.id)).map((i) => i.id) : list.filter((i) => !(ST.merc || {})[i.id]).map((i) => i.id);
      if (!ids.length) fail(body.itens ? "Escolha pelo menos um item." : "Todos os itens já têm preço de mercado.");
      const id = Math.random().toString(16).slice(2, 10).padEnd(8, "0") + Math.random().toString(16).slice(2, 10).padEnd(8, "0");
      ST.jobs.set(id, { at: Date.now(), mercLote: ids, feitos: 0 });
      return { id };
    }
    if (method === "DELETE" && path === "api/mercado?todos=1") { ST.merc = {}; return {}; }
    if (method === "DELETE" && path.startsWith("api/mercado?item=")) {
      const { [decodeURIComponent(path.slice("api/mercado?item=".length))]: _fora, ...resto } = ST.merc || {};
      ST.merc = resto;
      return {};
    }
    if ((m = path.match(/^api\/mercado\/([a-f0-9]+)$/)) && (ST.jobs.get(m[1]) || {}).mercLote) {
      const j = ST.jobs.get(m[1]);
      if (method === "DELETE") { ST.jobs.delete(m[1]); return { ok: true }; }
      const n = Math.min(j.mercLote.length, Math.floor((Date.now() - j.at) / 900));
      for (const iid of j.mercLote.slice(j.feitos, n)) { const it = d.items.find((i) => i.id === iid); if (it) ST.merc = { ...(ST.merc || {}), [iid]: mercEx(it) }; }
      j.feitos = n;
      if (n < j.mercLote.length) {
        const it = d.items.find((i) => i.id === j.mercLote[n]);
        return { stage: "busy", msg: `Pesquisando ${n + 1} de ${j.mercLote.length}: ${it ? it.name : ""}`, progress: { feitos: n, total: j.mercLote.length, atual: it ? it.name : "" } };
      }
      return { stage: "done", msg: "", summary: { pesquisados: n, erros: 0, total: n }, progress: { feitos: n, total: n, atual: "" } };
    }
    if ((m = path.match(/^api\/mercado\/([a-f0-9]+)$/))) {
      const j = ST.jobs.get(m[1]);
      if (method === "DELETE") { ST.jobs.delete(m[1]); return { ok: true }; }
      if (!j) fail("Esta pesquisa terminou. Pesquise de novo.", 404);
      if (Date.now() - j.at < 1200) return { stage: "busy", msg: "Pesquisando preço de mercado…" };
      const it = d.items.find((i) => i.id === j.item) || { name: "Item", value: 450 };
      const mercado = mercEx(it);
      ST.merc = { ...(ST.merc || {}), [j.item]: mercado };
      return { stage: "done", msg: "", mercado };
    }
    if (method === "POST" && path === "api/news") {
      aiOff();
      const it = d.items.find((i) => i.id === body.item);
      if (!it) fail("Item não encontrado.", 404);
      const id = Math.random().toString(16).slice(2, 10).padEnd(8, "0") + Math.random().toString(16).slice(2, 10).padEnd(8, "0");
      ST.jobs.set(id, { at: Date.now(), news: true, name: it.name, item: it.id });
      return { id };
    }
    if ((m = path.match(/^api\/news\/([a-f0-9]+)$/))) {
      const j = ST.jobs.get(m[1]);
      if (method === "DELETE") { ST.jobs.delete(m[1]); return { ok: true }; }
      if (!j) fail("Esta busca terminou. Busque de novo.", 404);
      aiOff();
      if (Date.now() - j.at < 1600) return { stage: "busy", msg: "Procurando novidades…" };
      if (j.app) { const news = markNews((ST.news.apps[j.app] || {}).news, exampleAppNews(j.name), (ST.news.apps_apagadas || {})[j.app]); ST.news.apps[j.app] = { at: new Date().toISOString(), news }; return { stage: "done", msg: "", example: true, news }; }
      const news = markNews((ST.news.itens[j.item] || {}).news, exampleNews(j.name), (ST.news.apagadas || {})[j.item]);
      const it = d.items.find((i) => i.id === j.item);
      for (const x of it ? sameGroup(it) : [{ id: j.item }]) ST.news.itens[x.id] = { at: new Date().toISOString(), news };
      return { stage: "done", msg: "", example: true, news };
    }
    // 1.166.0: Identificar com IA dentro da ficha do item (a IA de exemplo)
    if (method === "POST" && path === "api/ai/item") {
      aiOff();
      const it = d.items.find((i) => i.id === body.item);
      if (!it) fail("Item não encontrado.");
      if (!(it.photos || []).length) fail("Adicione uma foto ao item antes de identificar com IA.");
      await wait(1200);
      return {
        item: {
          name: `${it.name} (identificado)`,
          details: `${it.details ? `${it.details}\n\n` : ""}Identificação pela foto: produto padrão de uso doméstico, com acabamento reforçado e uso prático no dia a dia.`,
          cat: it.cat || "outros",
          value: it.value || 120,
          dur: it.dur || 180,
          resumo: `Pela foto, este item corresponde a ${it.name}.\n\nCaracterísticas principais:\n1. Modelo amplamente vendido no Brasil.\n2. Acabamento e formato compatíveis com a categoria cadastrada.\n\nDica: confira o nome e os detalhes abaixo antes de tocar em Atualizar item.`,
        },
        example: true,
      };
    }
    // 1.161.0: o Substituir pela foto, pelo PDF ou pela mensagem colada (a IA de exemplo)
    if (method === "POST" && path === "api/ai/consumivel") {
      aiOff();
      if (!String(body.texto || "").trim() && !(body.anexos || []).length) fail("Cole a mensagem ou escolha uma foto ou um PDF.");
      await wait(1400);
      return { item: { name: "Pasta térmica prateada 4 g", details: "Pasta que vai entre o processador e o cooler, para o calor passar. Seringa de 4 g.", cat: "c-manutencao", dur: 365 }, example: true };
    }
    if (method === "POST" && path === "api/ai/identify") {
      await wait(2400);
      const linked = d.items.filter((i) => (i.photos || []).includes(body.file));
      let items;
      if (linked.length) {
        items = linked.slice(0, 25).map((i) => ({ name: i.name, details: i.details, cat: i.cat, qty: String(i.qty).replace(/^~/, ""), value: i.value, zone: i.zone, existing: i.name, confidence: "alta" }));
        if (body.mode === "single") items = [{ ...items[0], existing: "" }];
      } else {
        items = body.mode === "single" ? EXAMPLES.slice(0, 1) : clone(EXAMPLES);
        if (body.mode === "single" && body.consumivel) items = [{ name: "Pasta térmica", details: "Pasta que vai entre o processador e o cooler, para o calor passar. Seringa de 4 g.", cat: "c-manutencao", qty: "1", value: 0, dur: 365, zone: "", existing: "", confidence: "alta" }];
      }
      const room = fixedRoom() || (linked.length ? linked[0].room : guessRoom(/escrit|quarto/i));
      items = items.map((it) => ({ ...it, room }));
      return { items, room, entity: "ai_task.exemplo", example: true };
    }
    if (method === "GET" && path === "api/news/people") return { people: [{ id: "person.ana", name: "Ana", phone: true, eu: true }, { id: "person.beto", name: "Beto", phone: true, eu: false }] };
    if (method === "POST" && /^api\/(news|garantias)\/notify-test$/.test(path)) return { ok: true, sent: body.who === "todos" ? 2 : 1, example: true };
    // 1.180.0: os anexos, na memória (o arquivo não sai da prévia); o tipo pelos primeiros bytes, como no servidor
    if (method === "POST" && (m = /^api\/items\/([^/?]+)\/anexos(?:\?nome=(.*))?$/.exec(path))) {
      const id = decodeURIComponent(m[1]), it = d.items.find((x) => x.id === id) || (d.sold || []).find((x) => x.id === id);
      if (!it) fail("Este item não existe mais. Atualize a página.", 404);
      if (ST.settings.anexos !== true) fail("Os anexos estão desligados. Para usar, ligue Anexos em Mais › Configurações › Opções.", 409);
      if ((it.anexos || []).length >= 6) fail("Cada item tem até 6 anexos. Apague um antes.");
      const blob = body instanceof Blob ? body : null;
      const h = blob ? new Uint8Array(await blob.slice(0, 12).arrayBuffer()) : new Uint8Array(0);
      const tipo = h[0] === 0x25 && h[1] === 0x50 && h[2] === 0x44 && h[3] === 0x46 ? "application/pdf" : h[0] === 0xff && h[1] === 0xd8 && h[2] === 0xff ? "image/jpeg"
        : h[0] === 0x89 && h[1] === 0x50 && h[2] === 0x4e ? "image/png" : h[0] === 0x52 && h[8] === 0x57 && h[9] === 0x45 ? "image/webp" : "";
      if (!tipo) fail("Use um PDF ou uma foto (JPG, PNG ou WebP).");
      if (blob.size > 15 * 1048576) fail("Cada anexo vai até 15 MB.", 413);
      const file = [...crypto.getRandomValues(new Uint8Array(12))].map((x) => x.toString(16).padStart(2, "0")).join("") + "." + { "application/pdf": "pdf", "image/jpeg": "jpg", "image/png": "png", "image/webp": "webp" }[tipo];
      ST.blobs.set(file, { photos: URL.createObjectURL(blob) });
      it.anexos = (it.anexos || []).concat([{ file, nome: String(decodeURIComponent(m[2] || "")).replace(/[\x00-\x1f/\\]+/g, " ").trim().slice(0, 80) || "documento", tipo, tam: blob.size, em: now() }]);
      return { item: clone(it), rev: bump() };
    }
    if ((m = /^api\/items\/([^/]+)\/anexos\/([a-f0-9]{24}\.[a-z]{3,4})(\/ler|\/notebook)?$/.exec(path))) {
      const id = decodeURIComponent(m[1]), it = d.items.find((x) => x.id === id) || (d.sold || []).find((x) => x.id === id);
      const a = it && (it.anexos || []).find((x) => x.file === m[2]);
      if (!a) fail("Este anexo não existe mais. Atualize a página.", 404);
      if (method === "DELETE" && !m[3]) {
        it.anexos = it.anexos.filter((x) => x !== a);
        if (!it.anexos.length) delete it.anexos;
        return { item: clone(it), rev: bump() };
      }
      if (method === "POST" && m[3] === "/ler") {
        await wait(500);
        return { sugestoes: { comprado_em: "2026-03-14", valor: 1899.9, loja: "Loja Exemplo", garantia_ate: "2027-03-14" }, entity: "ai_task.exemplo", example: true };
      }
      if (m[3] === "/notebook") fail(OFF + "o arquivo vai ao Gemini Notebook pelo CorrerIA, quando ele está conectado.");
    }
    if (method === "GET" && path === "api/notebook") return { conectado: false, envios: {} };
    if (method === "GET" && path.startsWith("api/etiqueta?")) return { enderecos: [{ url: "https://casa.exemplo.com", casa: false }] }; // 1.226.0, IN-R05
    if (method === "GET" && path === "api/aparelhos") return { aparelhos: APARELHOS.map(([id, nome, marca, modelo, area, pilha]) => ({ ids: [id], nome, marca, modelo, area, pilha, // 1.227.0
      comodo: area ? (d.rooms.find((r) => foldName(r.name) === foldName(area)) || {}).id || "" : "", item: (d.items.find((i) => (i.ha || []).includes(id)) || {}).id || "" })) };
    if (method === "GET" && path === "api/pilhas") return { pilhas: d.items.filter((i) => (i.ha || []).includes("d1") && (i.pilha || {}).tipo).map((i) => ({ id: i.id, valor: "12%",
      pilha: i.pilha.n > 1 ? `${i.pilha.n} ${i.pilha.tipo}` : i.pilha.tipo, compra: { id: `pilha:${foldName(i.pilha.tipo)}`, name: `Pilha ${i.pilha.tipo}` } })) };
    if (path === "api/integracoes") return { vision: { tem_chave: false }, serpapi: { tem_chave: false, fotos: true, mercado: true } };
    if (method === "POST" && path === "api/integracoes/testar") return { ok: false, msg: OFF + "o teste confere a chave." };
    if (path === "api/settings") {
      if (method === "PUT") {
        const t = { itens: ST.settings.itens !== false, bens: ST.settings.bens !== false, consumiveis: ST.settings.consumiveis === true, ...body };
        if (!t.itens && !t.bens && !t.consumiveis) fail("Pelo menos um fica ligado: itens da casa, bens ou consumíveis.", 409);
        Object.assign(ST.settings, body);
      }
      return { ...ST.settings };
    }
    if (path === "api/backups") fail(OFF + "os backups vão para a pasta share/inventario.");
    if (path === "api/history") {
      const t = Date.now(), n = d.items.length, at = (min) => new Date(t - min * 60000).toISOString();
      return { history: [{ name: "a", date: at(12), items: n, rooms: d.rooms.length, reason: "auto" },
        { name: "b", date: at(190), items: Math.max(0, n - 3), rooms: d.rooms.length, reason: "import" },
        { name: "c", date: at(1500), items: Math.max(0, n - 7), rooms: d.rooms.length, reason: "auto" }] };
    }
    if (method === "GET" && path === "api/apagados") return { apagados: ST.apagados.map(({ dado, ...x }) => x) };
    if (method === "POST" && path === "api/apagados/volta") {
      const x = ST.apagados.find((y) => y.id === body.id);
      if (!x) fail("Este item não está mais nos Apagados. Atualize a página.", 404);
      ST.apagados = ST.apagados.filter((y) => y !== x);
      if (x.tipo === "vendido") { d.sold = [...(d.sold || []), x.dado]; return { tipo: x.tipo, onde: "Vendidos", rev: bump() }; }
      if (x.tipo === "comodo") { d.rooms.push({ ...x.dado, order: x.dado.order - 0.5 }); ordenaComodos(d); return { tipo: x.tipo, onde: "Cômodos", rev: bump() }; }
      if (!room(d, x.dado.room)) { // o cômodo saiu depois: o Sem cômodo
        if (!room(d, "sem-comodo")) { d.rooms.push({ id: "sem-comodo", code: "SEM", name: "Sem cômodo", order: 900, cover: 0, photos: [], updatedAt: now() }); ordenaComodos(d); }
        Object.assign(x.dado, { room: "sem-comodo", seq: nextSeq(d, "sem-comodo") });
      }
      d.items.push(x.dado);
      return { tipo: x.tipo, item: clone(x.dado), onde: room(d, x.dado.room).name, rev: bump() };
    }
    if (method === "POST" && path === "api/erase") { d.rooms = []; d.items = []; delete d.lentNames; ST.apagados = []; return { ok: true, rev: bump() }; } // Começar do zero
    if (path === "api/history/restore") fail(OFF + "a versão escolhida volta, e o app guarda antes uma cópia do que existe hoje.");
    if (path === "api/upload" || path.startsWith("api/upload/")) fail(OFF + "a importação traz o backup com fotos para dentro do app.");
    if (method === "POST" && path === "api/import") {
      if (!body.data || !Array.isArray(body.data.rooms) || !Array.isArray(body.data.items)) fail("Este arquivo não é um backup do InventarIA. Escolha o arquivo de um Exportar ou de um backup.");
      ST.data = clone(body.data);
      return { ok: true, rev: bump() };
    }
    fail(OFF + "esta função funciona normalmente.");
  }

  window.INV_BACKEND = async (method, path, body) => {
    await wait(40);
    return handle(method, path, body);
  };
})();
