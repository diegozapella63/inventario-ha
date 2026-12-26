/* gs1.js: igual no InventarIA e no EconomIA (tools/iguais.py). O código novo das embalagens: um QR Code ou um quadradinho (DataMatrix)
   que leva o EAN, a validade e o lote. window.gs1:

     gs1.ler(texto)      {ean, validade, lote, serie}, ou null quando o texto não é um código de produto. Entende o endereço
                         (GS1 Digital Link, https://…/01/{GTIN}/10/{lote}?17=AAMMDD), o texto corrido do DataMatrix e do GS1-128
                         (com o separador), o escrito com parênteses, (01)…(17)…(10)…, e o EAN de sempre.
     gs1.melhor(textos)  de vários códigos na mesma imagem, o que diz mais (com a validade, antes); null se nenhum é de produto.
     gs1.FORMATOS        os formatos para pedir ao leitor do navegador (BarcodeDetector).

   ean: 13 ou 8 dígitos (14 numa caixa fechada), com o dígito verificador conferido. validade: AAAA-MM-DD, ou "". */
(function(){
  var GS = String.fromCharCode(29);  // o separador dos campos de tamanho livre
  // os campos de tamanho fixo, pelos dois primeiros números: o tamanho, com o próprio identificador
  var FIXOS = {'00': 20, '01': 16, '02': 16, '03': 16, '04': 18, '11': 8, '12': 8, '13': 8, '14': 8, '15': 8, '16': 8, '17': 8, '18': 8, '19': 8, '20': 4,
    '31': 10, '32': 10, '33': 10, '34': 10, '35': 10, '36': 10, '41': 16};

  // quantos números tem o identificador que começa com estes dois
  function tamanhoDoId(p){
    if (/^(0[0-4]|1[0-9]|2[0-2]|30|37|9[0-9])$/.test(p)) return 2;
    if (/^(23|24|25|40|41|42|71)$/.test(p)) return 3;
    return /^(3[1-69]|43|7[0-7]|8[0-2])$/.test(p) ? 4 : 0;
  }
  function confere(e){
    var s = 0, i, k;
    for (i = e.length - 2, k = 0; i >= 0; i--, k++) s += Number(e[i]) * (k % 2 === 0 ? 3 : 1);
    return (10 - s % 10) % 10 === Number(e[e.length - 1]);
  }
  /* o GTIN de 14 como os apps guardam: o EAN de 13 sem o zero da frente, o de 8 sem os seis; o de 12 (UPC-A) com um zero */
  function eanDe(g){
    g = String(g || '');
    if (!/^(\d{8}|\d{12,14})$/.test(g) || /^0+$/.test(g) || !confere(g)) return '';
    if (g.length === 12) g = '0' + g;
    if (g.length === 14 && g.slice(0, 6) === '000000') return g.slice(6);
    return g.length === 14 && g[0] === '0' ? g.slice(1) : g;
  }
  /* AAMMDD → AAAA-MM-DD; o dia 00 é o último do mês. O século é o que deixa a data a menos de 50 anos de hoje */
  function dataDe(v, hoje){
    var m = /^(\d\d)(\d\d)(\d\d)/.exec(v || '');
    if (!m || +m[2] < 1 || +m[2] > 12) return '';
    var este = (hoje || new Date()).getFullYear(), ano = este - este % 100 + +m[1];
    if (ano - este > 50) ano -= 100; else if (ano - este < -49) ano += 100;
    var ultimo = new Date(ano, +m[2], 0).getDate(), dia = +m[3] || ultimo;
    return dia > ultimo ? '' : ano + '-' + m[2] + '-' + ('0' + dia).slice(-2);
  }
  function monta(ids, hoje){
    var ean = eanDe(ids['01'] || ids['02']);
    if (!ean) return null;
    // a validade; sem ela, o consumir de preferência até
    return {ean: ean, validade: dataDe(ids['17'], hoje) || dataDe(ids['7003'], hoje) || dataDe(ids['15'], hoje), lote: ids['10'] || '', serie: ids['21'] || ''};
  }
  function solto(t){ try { return decodeURIComponent(t.replace(/\+/g, '%20')); } catch (e) { return t; } }
  function doEndereco(t, hoje){
    var partes = t.split('#')[0].split('?'), caminho = partes[0].replace(/^https?:\/\/[^/]*/i, '').split('/').filter(Boolean).map(solto), ids = {}, i;
    // o /01/ pode vir depois de outros pedaços do endereço
    for (i = 0; i < caminho.length - 1 && !(caminho[i] === '01' && /^\d{8,14}$/.test(caminho[i + 1])); i++);
    if (i >= caminho.length - 1) return null;
    for (; i < caminho.length - 1; i += 2) ids[caminho[i]] = caminho[i + 1];
    partes.slice(1).join('?').split(/[&;]/).forEach(function(q){ var c = q.indexOf('='); if (c > 0) ids[solto(q.slice(0, c))] = solto(q.slice(c + 1)); });
    return monta(ids, hoje);
  }
  function doTexto(t, hoje){
    var ids = {}, m, re = /\((\d{2,4})\)([^(]*)/g;
    if (t[0] === '('){
      while ((m = re.exec(t))) ids[m[1]] = m[2].trim();
      return monta(ids, hoje);
    }
    while (t){
      if (t[0] === GS){ t = t.slice(1); continue; }
      var n = tamanhoDoId(t.slice(0, 2)), fixo = FIXOS[t.slice(0, 2)], sep = t.indexOf(GS), fim = fixo || (sep < 0 ? t.length : sep);
      if (!n || t.length < fim || fim <= n) return null;  // não é GS1, ou veio cortado
      ids[t.slice(0, n)] = t.slice(n, fim);
      t = t.slice(fim);
    }
    return monta(ids, hoje);
  }
  function ler(texto, hoje){
    var t = String(texto == null ? '' : texto).trim().replace(/^\](d2|C1|Q3|e0|J1)/, '');
    if (!t) return null;
    if (/^https?:\/\//i.test(t)) return doEndereco(t, hoje);
    var ean = eanDe(t.replace(/[\s.-]/g, ''));
    if (ean) return {ean: ean, validade: '', lote: '', serie: ''};
    return /^\(01\)|^\(02\)|^\x1d?0[12]\d{14}/.test(t) ? doTexto(t, hoje) : null;
  }
  function melhor(textos, hoje){
    var peso = function(c){ return (c.validade ? 2 : 0) + (c.lote ? 1 : 0); };
    return (textos || []).map(function(t){ return ler(t, hoje); }).filter(Boolean).sort(function(a, b){ return peso(b) - peso(a); })[0] || null;
  }
  window.gs1 = {ler: ler, melhor: melhor, FORMATOS: ['ean_13', 'ean_8', 'upc_a', 'qr_code', 'data_matrix', 'code_128']};
})();
