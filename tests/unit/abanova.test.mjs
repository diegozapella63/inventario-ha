// A tela numa aba nova pelo botão do meio do mouse (frontend/src/abanova.js, igual em todos os apps): o endereço vem do
// painel do app na página em volta. O dono ("fizemos o recurso de com o clique do scroll abrir nova janela, não está
// funcionando"): pela barra lateral do Home Assistant o painel é /<slug>, e só o /app/<slug> valia.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const FONTE = readFileSync(new URL("../../inventario/app/web/abanova.js", import.meta.url), "utf8");

// o app num quadro dentro de `paginas` (de cima para baixo: a página do Home Assistant, ...); null = outra origem
function noQuadro(...paginas) {
  const janelas = paginas.map((p) => {
    if (p === null) return { get location() { throw new Error("outra origem"); } };
    const u = new URL(p);
    return { location: { origin: u.origin, pathname: u.pathname } };
  });
  const win = { location: { origin: "http://casa:8123", pathname: "/api/hassio_ingress/tok/" } };
  win.top = janelas[0] || win;
  win.parent = janelas[janelas.length - 1] || win;
  const abertas = [];
  win.open = (u, alvo, extra) => { abertas.push([u, alvo, extra]); return null; };
  vm.runInNewContext(FONTE, { window: win });
  return { abaNova: win.abaNova, abertas };
}

test("pela barra lateral do Home Assistant (/<slug>): o mesmo painel, com o caminho", () => {
  const { abaNova } = noQuadro("http://casa:8123/a1b2c3d4_inventario");
  assert.equal(abaNova.endereco("/buscar"), "http://casa:8123/a1b2c3d4_inventario/buscar");
  assert.equal(abaNova.endereco("/"), "http://casa:8123/a1b2c3d4_inventario");
  assert.equal(abaNova.endereco(""), "http://casa:8123/a1b2c3d4_inventario");
  assert.equal(noQuadro("http://casa:8123/a1b2c3d4_inventario/buscar/comodo/Sala").abaNova.endereco("mais"),
    "http://casa:8123/a1b2c3d4_inventario/mais", "o caminho de agora não vai junto");
  assert.equal(noQuadro("https://x.ui.nabu.casa/local_inventario").abaNova.endereco("/mais"), "https://x.ui.nabu.casa/local_inventario/mais");
});

test("pelo painel geral (/app/<slug>) e pelo de antes (/hassio/ingress/<slug>)", () => {
  assert.equal(noQuadro("http://casa:8123/app/a1b2c3d4_inventario/prazos").abaNova.endereco("/buscar"), "http://casa:8123/app/a1b2c3d4_inventario/buscar");
  assert.equal(noQuadro("http://casa:8123/hassio/ingress/a1b2c3d4_inventario").abaNova.endereco("/buscar"), "http://casa:8123/hassio/ingress/a1b2c3d4_inventario/buscar");
});

test("fora de um painel de app: nada abre", () => {
  assert.equal(noQuadro().abaNova.endereco("/buscar"), null, "o app sozinho, fora do Home Assistant");
  assert.equal(noQuadro("http://casa:8123/lovelace/0").abaNova.endereco("/buscar"), null, "num painel do Home Assistant");
  assert.equal(noQuadro("http://casa:8123/config/dashboard").abaNova.endereco("/buscar"), null);
  assert.equal(noQuadro(null).abaNova.endereco("/buscar"), null, "outra origem");
});

test("dentro de outro app (a Tela cheia do CorrerIA): não abre o outro app", () => {
  const { abaNova } = noQuadro("http://casa:8123/a1b2c3d4_correria", "http://casa:8123/api/hassio_ingress/outro/");
  assert.equal(abaNova.endereco("/buscar"), null);
});

test("um quadro a mais em volta (a página de cima tem o painel)", () => {
  const { abaNova } = noQuadro("http://casa:8123/a1b2c3d4_inventario", "http://casa:8123/");
  assert.equal(abaNova.endereco("/buscar"), "http://casa:8123/a1b2c3d4_inventario/buscar");
});

// os eventos: o botão do meio e o Ctrl + clique numa linha com data-caminho abrem a aba; o clique comum, não
function raiz() {
  const ouvintes = {};
  return { ouvintes, addEventListener: (tipo, fn, captura) => { assert.equal(captura, true); ouvintes[tipo] = fn; } };
}
function evento(extra, caminho = "/buscar") {
  const linha = { nodeType: 1, hasAttribute: (a) => a === "data-caminho" && caminho != null, getAttribute: () => caminho };
  const e = { button: 0, ctrlKey: false, metaKey: false, parado: false, semPadrao: false, ...extra };
  e.composedPath = () => [{ nodeType: 3 }, linha, { nodeType: 1, hasAttribute: () => false }];
  e.preventDefault = () => { e.semPadrao = true; };
  e.stopPropagation = e.stopImmediatePropagation = () => { e.parado = true; };
  return e;
}

test("o botão do meio e o Ctrl + clique abrem a aba; o clique comum fica no app", () => {
  const { abaNova, abertas } = noQuadro("http://casa:8123/a1b2c3d4_inventario");
  const r = raiz();
  abaNova.ligar(r);
  abaNova.ligar(r); // uma vez só
  const baixo = evento({ button: 1 });
  r.ouvintes.mousedown(baixo);
  assert.ok(baixo.semPadrao, "sem a rolagem automática");
  const meio = evento({ button: 1 });
  r.ouvintes.auxclick(meio);
  assert.deepEqual(abertas, [["http://casa:8123/a1b2c3d4_inventario/buscar", "_blank", "noopener"]]);
  assert.ok(meio.semPadrao && meio.parado);
  r.ouvintes.auxclick(evento({ button: 2 }));
  const comum = evento({});
  r.ouvintes.click(comum);
  assert.ok(!comum.semPadrao && !comum.parado, "o clique comum continua no app");
  const ctrl = evento({ ctrlKey: true });
  r.ouvintes.click(ctrl);
  assert.ok(ctrl.semPadrao && ctrl.parado);
  r.ouvintes.click(evento({ metaKey: true }, null)); // fora de uma linha: nada
  assert.equal(abertas.length, 2);
});

test("fora do Home Assistant, o botão do meio fica com o navegador", () => {
  const { abaNova, abertas } = noQuadro();
  const r = raiz();
  abaNova.ligar(r);
  const baixo = evento({ button: 1 });
  r.ouvintes.mousedown(baixo);
  r.ouvintes.auxclick(evento({ button: 1 }));
  assert.ok(!baixo.semPadrao);
  assert.equal(abertas.length, 0);
});
