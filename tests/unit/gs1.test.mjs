// O código novo das embalagens (gs1.js, igual no InventarIA e no EconomIA): o endereço (GS1 Digital Link), o texto do DataMatrix e
// o EAN de sempre. Os números são os de exemplo da GS1; nenhum produto de verdade.
import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import vm from "node:vm";

// o lugar do arquivo em cada app
const ONDE = ["./gs1.js", "../../inventario/app/web/gs1.js", "../economia/pagina/gs1.js"].map((p) => new URL(p, import.meta.url)).find((u) => existsSync(u));
const win = {};
vm.runInNewContext(readFileSync(ONDE, "utf8"), { window: win });
const { ler, melhor, FORMATOS } = win.gs1;
const HOJE = new Date(2026, 11, 25);
const le = (t) => JSON.parse(JSON.stringify(ler(t, HOJE)));
const so = (ean) => ({ ean, validade: "", lote: "", serie: "" });
const GS = "\x1d";

test("o endereço: o EAN, a validade, o lote e a série, em qualquer domínio", () => {
  assert.deepEqual(le("https://id.gs1.org/01/09520123456788/10/ABC1/21/12345?17=270426"), { ean: "9520123456788", validade: "2027-04-26", lote: "ABC1", serie: "12345" });
  assert.deepEqual(le("https://example.com/01/09520123456788?3103=000195&3922=0299&17=270131"), { ...so("9520123456788"), validade: "2027-01-31" });
  assert.deepEqual(le("HTTPS://exemplo.com.br/produtos/molho/01/9520123456788?utm_source=embalagem"), so("9520123456788"));
  assert.deepEqual(le("https://id.gs1.org/01/09520123456788/22/2A/10/L%2F7+B?15=270500#topo"), { ...so("9520123456788"), validade: "2027-05-31", lote: "L/7 B" });
  assert.deepEqual(le("https://id.gs1.org/01/09520123456788?17=270131;10=A1"), { ...so("9520123456788"), validade: "2027-01-31", lote: "A1" });
});

test("um endereço qualquer, um número que não confere ou o /01/ sem número: não é produto", () => {
  for (const t of ["https://exemplo.com.br/promocao?17=270131", "https://exemplo.com.br/01/", "https://exemplo.com.br/01/setembro", "https://id.gs1.org/01/09520123456789", "https://exemplo.com.br/2026/01/noticia", "", "   ", null, undefined, "Leite", "0123", "00000000", "%%%"])
    assert.equal(le(t), null, String(t));
});

test("o endereço com um % quebrado não derruba a leitura", () => {
  assert.deepEqual(le("https://id.gs1.org/01/09520123456788/10/50%?17=270131"), { ...so("9520123456788"), validade: "2027-01-31", lote: "50%" });
});

test("o texto do DataMatrix e do GS1-128: com o separador, com o sinal do leitor na frente e com parênteses", () => {
  const tudo = { ean: "9520123456788", validade: "2027-04-26", lote: "ABC1", serie: "12345" };
  assert.deepEqual(le(`01095201234567881727042610ABC1${GS}2112345`), tudo);
  assert.deepEqual(le(`]d2010952012345678810ABC1${GS}17270426${GS}2112345`), tudo);
  assert.deepEqual(le(`${GS}010952012345678810ABC1${GS}2112345${GS}17270426`), tudo);
  assert.deepEqual(le("(01)09520123456788(17)270426(10)ABC1(21)12345"), tudo);
  assert.deepEqual(le("(01) 09520123456788 (10) ABC1"), { ...so("9520123456788"), lote: "ABC1" });
  // os campos que não interessam são pulados: o peso (3103, fixo), a quantidade (30, livre) e o preço (3922, livre)
  assert.deepEqual(le(`0109520123456788310300019530${12}${GS}3922${299}${GS}15270600`), { ...so("9520123456788"), validade: "2027-06-30" });
  assert.deepEqual(le("0109520123456788700327042612001095"), { ...so("9520123456788"), validade: "2027-04-26" }, "a validade com hora vai até o separador: sem ele, leva o lote junto, e a data vale");
  assert.deepEqual(le(`010952012345678870032704261200${GS}10L1`), { ...so("9520123456788"), validade: "2027-04-26", lote: "L1" });
});

test("um texto cortado ou com um identificador que não existe: não inventa", () => {
  for (const t of ["010952012345678817", "01095201234567881727", "0109520123456788051", "0109520123456788" + "10", "0109520123456789", "(01)0952012345678X", "(17)270426(10)ABC1"]) assert.equal(le(t), null, t);
});

test("o EAN de sempre: 13, 8, UPC de 12 e a caixa fechada de 14, com o dígito conferido", () => {
  assert.deepEqual(le("9520123456788"), so("9520123456788"));
  assert.deepEqual(le(" 9 520123 456788 "), so("9520123456788"));
  assert.deepEqual(le("96385074"), so("96385074"));
  assert.deepEqual(le("00000096385074"), so("96385074"), "o de 8 dentro do de 14");
  assert.deepEqual(le("036000291452"), so("0036000291452"), "o de 12 ganha o zero, como nos apps");
  assert.deepEqual(le("19520123456785"), so("19520123456785"), "a caixa fechada continua com 14");
  for (const t of ["9520123456789", "95201234567", "952012345678x"]) assert.equal(le(t), null, t);
});

test("as datas: o dia 00 é o fim do mês, a que não existe não vale, e o século é o mais perto", () => {
  const v = (d) => le(`(01)09520123456788(17)${d}`).validade;
  assert.deepEqual(["280200", "270200", "270431", "271301", "270001", "abc", "760101", "770101", "990101"].map(v), ["2028-02-29", "2027-02-28", "", "", "", "", "2076-01-01", "1977-01-01", "1999-01-01"]);
  assert.match(JSON.parse(JSON.stringify(ler("(01)09520123456788(17)270426"))).validade, /^20\d\d-04-26$/, "sem dizer o dia de hoje, vale o do aparelho");
});

test("vários códigos na mesma imagem: o que diz a validade ganha do EAN, e o de propaganda não conta", () => {
  assert.deepEqual(JSON.parse(JSON.stringify(melhor(["https://exemplo.com.br/promo", "9520123456788", "https://id.gs1.org/01/09520123456788?17=270131"], HOJE))), { ...so("9520123456788"), validade: "2027-01-31" });
  assert.equal(melhor(["https://exemplo.com.br/promo"], HOJE), null);
  assert.equal(melhor([], HOJE), null);
  assert.equal(melhor(null), null);
  assert.ok(["ean_13", "qr_code", "data_matrix"].every((f) => FORMATOS.includes(f)));
});
