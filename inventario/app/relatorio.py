"""Relatório do inventário em PDF (Mais > Relatório > Baixar PDF): o app do Home Assistant no Android não imprime a página,
então o arquivo é feito aqui e baixado. O mesmo relatório da tela: o cabeçalho dos relatórios dos apps (o do ResolvIA e do
GerencIA), os números, os gráficos da tela Gráficos (cômodos, categorias, faixas de valor, os mais valiosos e os bens) e um
cômodo depois do outro, com a foto, o código, o item, a zona (com as zonas ligadas), a quantidade e o valor (sem o Mostrar
itens da tela, sem os cômodos); no pé de cada página, a marca da CorrerIA Code (como no Mais > Sobre) e o número da página.
Os gráficos em duas colunas, no mosaico (cada um na coluna mais curta, nenhum cortado entre as páginas). Sempre claro, A4
em pé.

dados() só monta os números (sem tocar em arquivo); gerar_pdf() desenha, lendo as miniaturas pela função que recebe."""
import math
import re
from datetime import datetime

import pdf

BANDS = [(0, 100, "até 100"), (100, 500, "100–500"), (500, 1000, "500–1 mil"), (1000, 5000, "1–5 mil"), (5000, math.inf, "5 mil+")]
BENS_GROUPS = [("imoveis", "Imóveis"), ("veiculos", "Veículos"), ("", "Outros")]
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
TOP = 10  # os mais valiosos, como na tela Gráficos
# o raio da CorrerIA Code (o zap do Lucide, numa caixa de 24), o mesmo do Mais > Sobre
RAIO = [(13, 2), (3, 14), (12, 14), (11, 22), (21, 10), (12, 10)]


def _num(v):
    try:
        return float(v or 0)
    except (TypeError, ValueError):
        return 0.0


def _milhar(n):
    return f"{n:,}".replace(",", ".")


def brl(v, centavos=True):
    """R$ 1.234 (inteiro) ou R$ 1.234,50; centavos=False arredonda (os gráficos)."""
    v = _num(v)
    if not centavos or float(v).is_integer():
        return "R$ " + _milhar(int(round(v)))
    s = f"{v:,.2f}"
    return "R$ " + s.replace(",", "X").replace(".", ",").replace("X", ".")


def brl_k(v):
    """Nas colunas: R$ 900, R$ 1,2 mil, R$ 12 mil, R$ 1,2 mi."""
    v = round(_num(v))
    um = lambda x: f"{x:.1f}".rstrip("0").rstrip(".").replace(".", ",")  # noqa: E731
    if v >= 1e6:
        return f"R$ {um(v / 1e6)} mi"
    if v >= 1e4:
        return f"R$ {_milhar(round(v / 1000))} mil"
    if v >= 1000:
        return f"R$ {um(v / 1000)} mil"
    return f"R$ {_milhar(int(v))}"


def parte(v, t):
    """A parte do total como na tela: 37%, 4,5%, <1% não (uma casa decimal abaixo de 10)."""
    p = (v / t * 100) if t > 0 else 0
    if p >= 10 or p == 0:
        return f"{round(p)}%"
    return f"{p:.1f}".rstrip("0").rstrip(".").replace(".", ",") + "%"


def plural(n, um, varios):
    return f"{_milhar(n)} {um if n == 1 else varios}"


def qtd(q):
    return re.sub(r"^~\s*", "", str(q if q is not None else "1")).strip() or "1"


def _dur_txt(d):
    try:
        n = int(d or 0)
    except (TypeError, ValueError):
        return ""
    if n <= 0 or n > 3650:
        return ""
    prontos = {7: "1 semana", 15: "15 dias", 30: "1 mês", 90: "3 meses", 180: "6 meses", 365: "1 ano"}
    if n in prontos:
        return prontos[n]
    for tam, um, varios in ((365, "ano", "anos"), (30, "mês", "meses"), (7, "semana", "semanas"), (1, "dia", "dias")):
        if n % tam == 0:
            q = n // tam
            return f"{q} {um if q == 1 else varios}"
    return f"{n} dias"


def dados(rooms, items, cats, zonas=False, fotos=True, agora=None, hoje=False, cores=None, itens=True, consumiveis=None, cons_room=None, cons_cats=None, mostrar_cons=True,
          novos=None):
    """Os números do relatório. rooms e items: os que contam (sem os bens com Usar bens desligado); cats: {id: nome};
    hoje: os valores já são os de hoje, com a depreciação do GerencIA (a contagem diz); itens=False: o Mostrar itens da
    tela desligado, sem as tabelas de cada cômodo (ficam o cabeçalho, os números e os gráficos); consumiveis: lista de
    consumíveis ativos quando Mostrar consumíveis está ligado; novos: os gráficos que levam a uma ação (1.181.0, o
    graficos.para_pdf), no começo.
    Devolve o cabeçalho, os números, os gráficos e as seções (os cômodos na ordem da casa; os bens e consumíveis por último)."""
    agora = agora or datetime.now()
    ordem = sorted(rooms, key=lambda r: r.get("order") or 0)
    area = next((r for r in ordem if r.get("kind") == "bens"), None)
    comodos = [r for r in ordem if r is not area]
    por = {r["id"]: [] for r in ordem}
    for it in items:
        por.setdefault(it.get("room"), []).append(it)
    for lista in por.values():
        lista.sort(key=lambda i: i.get("seq") or 0)
    tot = {rid: sum(_num(i.get("value")) for i in lista) for rid, lista in por.items()}
    code = {r["id"]: r.get("code") or "ITM" for r in ordem}
    bens = por.get(area["id"], []) if area else []
    bens_total = tot.get(area["id"], 0) if area else 0
    casa = [i for i in items if not (area and i.get("room") == area["id"])]
    casa_total = sum(_num(i.get("value")) for i in casa)
    cons_lista = sorted(list(consumiveis or []), key=lambda i: i.get("seq") or 0)
    ccats = cons_cats or {}

    # os gráficos, como na tela Gráficos
    g_comodos = sorted(({"nome": r["name"], "tag": r.get("code") or "", "sub": plural(len(por.get(r["id"], [])), "item", "itens"),
                         "v": tot.get(r["id"], 0), "n": len(por.get(r["id"], []))} for r in comodos if por.get(r["id"])),
                       key=lambda x: (-x["v"], -x["n"]))
    ct = {}
    for i in casa:
        k = i.get("cat") if i.get("cat") in cats else "outros"
        t = ct.setdefault(k, [0.0, 0])
        t[0] += _num(i.get("value"))
        t[1] += 1
    # cores: {id: #rrggbb}, a barra de cada categoria na cor dela (o PADROES.md: "Categorias com cor")
    g_cats = sorted(({"nome": cats.get(k, "Outros"), "sub": plural(n, "item", "itens"), "v": v, "n": n, **({"cor": cores[k]} if (cores or {}).get(k) else {})}
                     for k, (v, n) in ct.items()),
                    key=lambda x: (-x["v"], -x["n"]))
    valor = sorted(casa, key=lambda i: -_num(i.get("value")))
    com_valor = [i for i in valor if _num(i.get("value")) > 0]
    faixas = [{"rotulo": rot, "n": len(fx), "v": sum(_num(i.get("value")) for i in fx)}
              for lo, hi, rot in BANDS for fx in [[i for i in com_valor if lo <= _num(i.get("value")) < hi]]]
    nomes = {r["id"]: r["name"] for r in ordem}
    g_top = [{"nome": i.get("name", ""), "sub": nomes.get(i.get("room"), ""), "v": _num(i.get("value"))} for i in com_valor[:TOP]]
    g_bens = [{"nome": i.get("name", ""), "sub": {"imoveis": "Imóvel", "veiculos": "Veículo"}.get(i.get("cat")) or cats.get(i.get("cat")) or "Outro",
               "v": _num(i.get("value"))} for i in sorted(bens, key=lambda i: -_num(i.get("value")))[:TOP]]

    secoes = []
    for r in comodos + ([area] if area and bens else []):
        lista = por.get(r["id"], [])
        if not lista:
            continue
        eh_bens = r is area
        secoes.append({
            "codigo": r.get("code") or "", "nome": r["name"], "bens": eh_bens, "cons": False, "zonas": zonas and not eh_bens, "total": tot.get(r["id"], 0),
            "resumo": (f"{plural(len(lista), 'bem', 'bens')} fora de casa" if eh_bens else plural(len(lista), "item", "itens")) + f", {brl(tot.get(r['id'], 0))}",
            "itens": [{"codigo": f"{code.get(i.get('room'), 'ITM')}-{int(i.get('seq') or 0):03d}", "nome": i.get("name", ""),
                       "detalhes": (i.get("details") or "").strip(), "zona": i.get("zone") or "", "qtd": qtd(i.get("qty")),
                       "valor": _num(i.get("value")), "foto": ((i.get("photos") or [None])[0] if fotos else None)} for i in lista],
        })
    secao_cons = None
    if cons_lista:
        ccod = (cons_room or {}).get("code") or "CON"
        secao_cons = {
            "codigo": ccod, "nome": (cons_room or {}).get("name") or "Consumíveis", "bens": False, "cons": True, "zonas": False, "total": len(cons_lista),
            "resumo": plural(len(cons_lista), "consumível", "consumíveis"),
            "itens": [{"codigo": f"{ccod}-{int(i.get('seq') or 0):03d}", "nome": i.get("name", ""),
                       "detalhes": (i.get("details") or "").strip(), "cat": ccats.get(i.get("cat"), "Outros"),
                       "dur": _dur_txt(i.get("dur")) or "–", "foto": ((i.get("photos") or [None])[0] if fotos else None)} for i in cons_lista],
        }
    out_secoes = (secoes if itens else []) + ([secao_cons] if secao_cons and mostrar_cons else [])
    return {
        "quando": f"{agora.day:02d}/{agora.month:02d}/{agora.year} às {agora.hour:02d}:{agora.minute:02d}",
        "dia": agora.strftime("%Y-%m-%d"),
        "contagem": f"{plural(len(casa), 'item', 'itens')} em {plural(len(comodos), 'cômodo', 'cômodos')}" + (" · valor de hoje" if hoje else ""),
        "numeros": [("Na casa" if bens else "Patrimônio", brl(casa_total, False)), ("Itens", _milhar(len(casa))),
                    ("Cômodos", _milhar(len(comodos)))] + ([("Bens", brl(bens_total, False))] if bens else []) + ([("Consumíveis", _milhar(len(cons_lista)))] if cons_lista else []),
        "casa_total": casa_total, "bens_total": bens_total, "fotos": fotos, "vazio": not secoes and not secao_cons,
        "graficos": list(novos or []) + [g for g in [
            {"titulo": "Cômodos", "linhas": g_comodos, "total": casa_total} if g_comodos else None,
            {"titulo": "Categorias", "linhas": g_cats, "total": casa_total} if g_cats else None,
            {"titulo": "Faixas de valor", "faixas": faixas, "sem_valor": len(casa) - len(com_valor)} if com_valor else None,
            {"titulo": "Itens mais valiosos", "linhas": g_top, "total": casa_total} if g_top else None,
            {"titulo": "Bens", "linhas": g_bens, "total": bens_total} if g_bens else None,
        ] if g],
        "secoes": out_secoes,
    }


def nome_arquivo(d):
    return f"inventario-{d['dia']}.pdf"


def _tom(cor, k):
    """A cor misturada com o branco (k = quanto da cor fica)."""
    return tuple(1 - (1 - c) * k for c in cor)


LIN_G = 24  # a altura de cada linha de um gráfico de barras

# os ícones da tela do relatório (os do index.html), para o PDF ficar igual à tela (o dono: "nos relatórios pdf não tem os
# icones, igual da tela mesmo, pq? isso vale para todos os apps")
ICONES = {
    "wallet": '<path d="M17.5 7.5V5a1 1 0 0 0-1-1h-11A1.5 1.5 0 0 0 4 5.5v13A1.5 1.5 0 0 0 5.5 20h13a1 1 0 0 0 1-1V8.5a1 1 0 0 0-1-1h-13A1.5 1.5 0 0 1 4 6"/><path d="M19.5 11.5H16a2 2 0 0 0 0 4h3.5"/>',
    "package": '<path d="M12 3.8 4 8v8l8 4.2 8-4.2V8z"/><path d="m4 8 8 4.2L20 8M12 12.2v8M8 5.9l8 4.2"/>',
    "rooms": '<rect x="3.5" y="4" width="17" height="16" rx="1.6"/><path d="M10.5 4v8.5M10.5 16v4M10.5 11h3M17 11h3.5"/>',
    "home": '<path d="M4 10.5 12 4l8 6.5V19.5a1 1 0 0 1-1 1h-4.5v-6h-5v6H5a1 1 0 0 1-1-1z"/>',
    "hourglass": '<path d="M5.5 3.5h13M5.5 20.5h13"/><path d="M7.5 3.5V7a2 2 0 0 0 .6 1.4L12 12l3.9-3.6a2 2 0 0 0 .6-1.4V3.5M7.5 20.5V17a2 2 0 0 1 .6-1.4L12 12l3.9 3.6a2 2 0 0 1 .6 1.4v3.5"/>',
    "receipt": '<path d="M5.5 3.5v17l2-1.3 2.2 1.3 2.3-1.3 2.3 1.3 2.2-1.3 2 1.3v-17l-2 1.3-2.2-1.3L12 4.8 9.7 3.5 7.5 4.8z"/><path d="M9 9h6M9 12.5h6M9 16h3.5"/>',
    "heart": '<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/>',
    "clock": '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
    "drop": '<path d="M12 3.6c3.4 4 5.6 6.9 5.6 10a5.6 5.6 0 0 1-11.2 0c0-3.1 2.2-6 5.6-10z"/><path d="M9.4 14.2a2.7 2.7 0 0 0 2.2 2.6"/>',
    "grid": '<rect x="4" y="4" width="7" height="7" rx="1.6"/><rect x="13" y="4" width="7" height="7" rx="1.6"/><rect x="4" y="13" width="7" height="7" rx="1.6"/><rect x="13" y="13" width="7" height="7" rx="1.6"/>',
    "bars": '<path d="M4 20.5h16"/><rect x="5.6" y="12" width="3.2" height="5.5" rx="1"/><rect x="10.4" y="5.5" width="3.2" height="12" rx="1"/><rect x="15.2" y="9" width="3.2" height="8.5" rx="1"/>',
    "gem": '<path d="M6.8 4.5h10.4l3.3 4.8L12 19.8 3.5 9.3z"/><path d="M3.5 9.3h17M9.6 4.5 8.4 9.3 12 19.8l3.6-10.5-1.2-4.8"/>',
}
# o ícone de cada número e de cada gráfico, como no viewReport do app.js (o kpiCard e o graf)
IC_NUMERO = {"Na casa": "wallet", "Patrimônio": "wallet", "Itens": "package", "Cômodos": "rooms", "Bens": "home", "Consumíveis": "drop"}
IC_GRAFICO = {"Cômodos": "rooms", "Categorias": "grid", "Faixas de valor": "bars", "Itens mais valiosos": "gem", "Bens": "home", "Consumíveis": "drop",
              "O que acaba e quando": "hourglass", "Garantias vencendo": "receipt", "Amados × odiados": "heart", "Depreciação dos bens": "clock"}


def icone_de(titulo, mapa):
    """O ícone de um número ou de um gráfico pelo título (sem o «(continuação)»); um título de fora, o pacote."""
    return ICONES[mapa.get(re.sub(r"\s*\(continuação\)$", "", titulo), "package")]


FRASE_W = 226  # a largura da frase de um gráfico (o miolo do cartão, nas duas colunas)
FRASE_T = 9
SERIE_H = 112  # a área da depreciação


def frase_linhas(g) -> list:
    """1.181.0: a frase que diz se a notícia é boa ou ruim, em até 3 linhas."""
    return pdf.quebrar(g["frase"], FRASE_W, FRASE_T, g.get("sinal") in ("bom", "ruim"))[:3] if g.get("frase") else []


def altura(g):
    """A altura do cartão de um gráfico no PDF: o título, a frase e as linhas (ou as colunas das faixas, ou a série)."""
    f = len(frase_linhas(g)) * 12 + (4 if g.get("frase") else 0)
    if "faixas" in g:
        return 34 + f + 104 + (14 if g["sem_valor"] else 0) + 6
    if "serie" in g:
        return 34 + f + SERIE_H + 6
    if "duplas" in g:
        return 34 + f + len(g["duplas"]) * LIN_G + 4
    return 34 + f + len(g["linhas"]) * LIN_G + 4


def partes(g, cabe):
    """Um gráfico de linhas mais alto que uma página inteira (cabe) vai em partes, cada uma num cartão que cabe numa página;
    as seguintes com «(continuação)» no título e as barras na escala do gráfico todo."""
    if "linhas" not in g or altura(g) <= cabe:
        return [g]
    por = max(1, int((cabe - 38) // LIN_G))
    mx = max([l["v"] for l in g["linhas"]] + [1])
    return [dict(g, linhas=g["linhas"][k:k + por], mx=mx, **({"titulo": g["titulo"] + " (continuação)"} if k else {}))
            for k in range(0, len(g["linhas"]), por)]


def mosaico(alturas, topo, fim, inicio, vao=12):
    """Onde vai cada cartão dos gráficos, em duas colunas, como o mosaico() dos Gráficos do CorrerIA 1.79.0 (o dono: "os bens
    cabiam abaixo ali no lado esquerdo, pq ele foi para o final?"): na ordem, cada um entra na coluna mais curta (no empate,
    a da esquerda). O que não cabe no resto da página vai para a página seguinte: nenhum cartão cortado (o partes() deixa
    cada um do tamanho de uma página). No fim de cada página, o último de cada coluna estica até o fim do mais comprido (as
    bordas de baixo alinhadas). topo: onde começam na primeira página; inicio: numa página nova; fim: o pé.
    Devolve [(página, coluna, y, altura)], a página contada a partir da dos gráficos (0)."""
    pos, ys, pag = [], [topo, topo], [0]

    def fecha():
        ult = {}
        for k, (p, c, _y, _h) in enumerate(pos):
            if p == pag[0]:
                ult[c] = k
        if len(ult) == 2:
            fundo = max(pos[k][2] + pos[k][3] for k in ult.values())
            for k in ult.values():
                p, c, y, _h = pos[k]
                pos[k] = (p, c, y, fundo - y)
    for h in alturas:
        c = 0 if ys[0] <= ys[1] else 1  # a mais curta: se lá não cabe, na outra também não
        if ys[c] + h > fim and ys[c] > inicio:  # numa página nova há mais lugar
            fecha()
            pag[0] += 1
            ys, c = [inicio, inicio], 0
        pos.append((pag[0], c, ys[c], h))
        ys[c] += h + vao
    fecha()
    return pos


def gerar_pdf(d, cor="#f5c400", tinta=None, ler_foto=lambda nome: None):
    """O PDF do relatório. cor: a cor do app (#rrggbb); tinta: a cor do texto em destaque (a cor do app escurecida, que
    se lê no branco); ler_foto(nome): os bytes da miniatura (JPG) ou None."""
    A = pdf.cor_rgb(cor if re.fullmatch(r"#[0-9a-fA-F]{6}", cor or "") else "#f5c400")
    T = pdf.cor_rgb(tinta) if re.fullmatch(r"#[0-9a-fA-F]{6}", tinta or "") else tuple(c * 0.62 for c in A)
    FG, MUT, LIN, LIN2, CARD = pdf.cor_rgb("#141a22"), pdf.cor_rgb("#5b6573"), pdf.cor_rgb("#e3e7ec"), pdf.cor_rgb("#eef1f4"), pdf.cor_rgb("#f6f7f9")
    doc = pdf.Documento("Relatório do inventário · InventarIA", "InventarIA")
    M = 40
    W = doc.largura_pagina - 2 * M
    FIM = doc.altura_pagina - 64  # o pé: uma linha e a marca da CorrerIA Code
    y = [M]

    def icone(x, top, s):
        """O ícone do app: a etiqueta com R$, na cor do app (em pé: o texto do PDF não gira)."""
        u = s / 32

        def P(px, py):
            return (x + px * u, top + py * u)
        doc.poligono([P(10, 8), P(28, 8), P(30.5, 10.5), P(30.5, 23.5), P(28, 26), P(10, 26), P(3, 19), P(3, 15)], A)
        doc.poligono([P(7 + 2.3 * math.cos(t / 10 * math.tau), 17 + 2.3 * math.sin(t / 10 * math.tau)) for t in range(10)], (1, 1, 1))
        rx, ry = P(20.5, 21.2)
        doc.texto(rx, ry, "R$", 10.5 * u * 0.92, True, FG, "centro")

    def novo():
        doc.nova_pagina()
        y[0] = M
        doc.texto(M, y[0] + 10, "Relatório do inventário · InventarIA", 9, False, MUT)
        y[0] += 26

    def cabe(h):
        if y[0] + h > FIM:
            novo()

    # o cabeçalho dos relatórios dos apps: a faixa na cor do app, o ícone, o app, o título, a contagem e quando
    h = 88
    doc.retangulo(M, y[0], W, h, borda=LIN, fundo=CARD, raio=10)
    doc.retangulo(M, y[0], 5, h, fundo=A)
    icone(M + 18, y[0] + 18, 52)
    tx = M + 84
    w1 = pdf.largura("Inventar", 15, True)
    doc.texto(tx, y[0] + 24, "Inventar", 15, True, FG)
    doc.texto(tx + w1, y[0] + 24, "IA", 15, True, T)
    doc.texto(tx + w1 + pdf.largura("IA", 15, True) + 6, y[0] + 24, "· inventário da casa", 10, False, MUT)
    doc.texto(tx, y[0] + 52, "Relatório do inventário", 22, True, FG)
    doc.texto(tx, y[0] + 72, f"{d['contagem']} · {d['quando']}", 10, False, MUT)
    y[0] += h + 14

    # os números
    n = len(d["numeros"])
    gap = 10
    tw = (W - gap * (n - 1)) / n
    claro = _tom(A, 0.16)
    for k, (rot, val) in enumerate(d["numeros"]):
        x = M + k * (tw + gap)
        # como na tela: o ícone num quadrado na cor do app e o nome em cima, o número embaixo
        doc.retangulo(x, y[0], tw, 60, borda=LIN, raio=8)
        doc.icone_quadro(x + 10, y[0] + 9, 17, icone_de(rot, IC_NUMERO), T, claro)
        doc.texto(x + 33, y[0] + 21, pdf.cortar(rot, tw - 43, 9), 9, False, MUT)
        doc.texto(x + 12, y[0] + 47, pdf.cortar(val, tw - 24, 17, True), 17, True, FG)
    y[0] += 74

    # os gráficos em duas colunas, cada um num cartão (como na tela Gráficos), no mosaico: cada um na coluna mais curta
    def grafico(g, x, top, w, h):
        doc.retangulo(x, top, w, h, borda=LIN, raio=8)
        ix, iw = x + 12, w - 24
        doc.icone_quadro(ix, top + 7, 17, icone_de(g["titulo"], IC_GRAFICO), T, claro)
        doc.texto(ix + 24, top + 20, pdf.cortar(g["titulo"], iw - 24, 12.5, True), 12.5, True, FG)
        cy = top + 32
        cor_f = {"ruim": pdf.cor_rgb("#b3261e"), "bom": pdf.cor_rgb("#1f6b45")}.get(g.get("sinal"), MUT)
        for t in frase_linhas(g):
            doc.texto(ix, cy + 9, t, FRASE_T, g.get("sinal") in ("bom", "ruim"), cor_f)
            cy += 12
        if g.get("frase"):
            cy += 4
        if "serie" in g:
            s = g["serie"]
            mx = max([p["v"] for p in s] + [1])
            x0, larg, base = ix + 4, iw - 8, cy + SERIE_H - 30
            px = lambda k: x0 + k * larg / max(1, len(s) - 1)  # noqa: E731
            py = lambda v: base - (v / mx) * (SERIE_H - 44)  # noqa: E731
            doc.linha(ix, base, ix + iw, base, LIN, 0.8)
            for k in range(1, len(s)):
                doc.linha(px(k - 1), py(s[k - 1]["v"]), px(k), py(s[k]["v"]), MUT if s[k].get("previsao") else T, 1.2 if s[k].get("previsao") else 1.8)
            kh = next((k - 1 for k, p in enumerate(s) if p.get("previsao")), len(s) - 1)
            for k, alinhar in ((0, "esquerda"), (kh, "centro"), (len(s) - 1, "direita")):
                doc.poligono([(px(k) + 2.6 * math.cos(t / 8 * math.tau), py(s[k]["v"]) + 2.6 * math.sin(t / 8 * math.tau)) for t in range(8)], T if k <= kh else MUT)
                doc.texto(px(k), py(s[k]["v"]) - 6, brl_k(s[k]["v"]), 7.5, True, FG, alinhar)
                doc.texto(px(k), base + 11, "hoje" if k == kh else s[k]["rotulo"], 7.5, False, MUT, alinhar)
            doc.texto(ix, base + 24, "Depois de hoje, a previsão (a linha cinza).", 7.5, False, MUT)
            return
        if "duplas" in g:
            mxd = max([x["a"] + x["o"] for x in g["duplas"]] + [1])
            AM, OD = pdf.cor_rgb("#c2255c"), pdf.cor_rgb("#b3261e")
            for x in g["duplas"]:
                val = f"{plural(x['a'], 'amado', 'amados')} · {plural(x['o'], 'odiado', 'odiados')}"
                vw = pdf.largura(val, 8.5, True) + 10
                doc.texto(ix, cy + 9, pdf.cortar(x["nome"], iw - vw - 4, 9.5, True), 9.5, True, FG)
                doc.texto(ix + iw, cy + 9, val, 8.5, True, FG, "direita")
                doc.retangulo(ix, cy + 13.5, iw, 4, fundo=LIN2, raio=2)
                wa, wo = iw * x["a"] / mxd, iw * x["o"] / mxd
                if wa:
                    doc.retangulo(ix, cy + 13.5, max(2, wa), 4, fundo=AM, raio=2)
                if wo:
                    doc.retangulo(ix + wa + (1.5 if wa else 0), cy + 13.5, max(2, wo), 4, fundo=_tom(OD, 0.75), raio=2)
                cy += LIN_G
            return
        if "faixas" in g:
            fx = g["faixas"]
            mx = max([f["n"] for f in fx] + [1])
            cw = iw / len(fx)
            base = cy + 70
            for k, f in enumerate(fx):
                bx = ix + k * cw + cw * 0.2
                bw = cw * 0.6
                bh = (f["n"] / mx) * 56 if f["n"] else 0
                doc.retangulo(bx, cy + 14, bw, 56, fundo=LIN2, raio=3)
                if bh:
                    doc.retangulo(bx, base - bh, bw, bh, fundo=A, raio=3)
                doc.texto(bx + bw / 2, cy + 9, _milhar(f["n"]), 9.5, True, FG, "centro")
                doc.texto(bx + bw / 2, base + 12, f["rotulo"], 7.5, False, MUT, "centro")
                doc.texto(bx + bw / 2, base + 23, brl_k(f["v"]) if f["n"] else "–", 7.5, True, FG, "centro")
            if g["sem_valor"]:
                doc.texto(ix, base + 38, f"{plural(g['sem_valor'], 'item está', 'itens estão')} sem valor.", 8.5, False, MUT)
            return
        mx = g.get("mx") or max([l["v"] for l in g["linhas"]] + [1])
        for l in g["linhas"]:
            val = l["txt"] if "txt" in l else _milhar(int(l["v"])) if g.get("conta") else brl(l["v"], False)
            pv = l["pv"] if "pv" in l else parte(l["v"], g["total"])
            vw = max(pdf.largura(val, 10, True), pdf.largura(pv, 7.5)) + 10
            nome = (l.get("tag") + "  " if l.get("tag") else "") + l["nome"]
            nome = pdf.cortar(nome, iw - vw - 4, 9.5, True)
            doc.texto(ix, cy + 9, nome, 9.5, True, FG)
            if l.get("sub"):
                sx = ix + pdf.largura(nome, 9.5, True) + 6
                if sx + pdf.largura(l["sub"], 8) < ix + iw - vw:
                    doc.texto(sx, cy + 9, l["sub"], 8, False, MUT)
            doc.texto(ix + iw, cy + 9, val, 10, True, FG, "direita")
            doc.texto(ix + iw, cy + 18.5, pv, 7, False, MUT, "direita")
            bw = iw - vw
            doc.retangulo(ix, cy + 13.5, bw, 4, fundo=LIN2, raio=2)
            doc.retangulo(ix, cy + 13.5, max(2, bw * l["v"] / mx), 4, fundo=pdf.cor_rgb(l["cor"]) if l.get("cor") else A, raio=2)
            cy += LIN_G

    INICIO = M + 26  # numa página nova, depois do título do alto (o novo())
    gs = [p for g in d["graficos"] for p in partes(g, FIM - INICIO)]
    cw = (W - 12) / 2
    pag, fundo = 0, y[0]
    for g, (p, c, top, h) in zip(gs, mosaico([altura(g) for g in gs], y[0], FIM, INICIO)):
        while pag < p:
            novo()
            pag, fundo = pag + 1, y[0]
        grafico(g, M + c * (cw + 12), top, cw, h)
        fundo = max(fundo, top + h + 12)
    if gs:
        y[0] = fundo + 6

    # os cômodos, um depois do outro
    FOTO = 30
    for s in d["secoes"]:
        cabe(80)

        def cabeca(cont=False):
            cw_ = pdf.largura(s["codigo"], 9, True) + 10
            doc.retangulo(M, y[0] + 2, cw_, 15, borda=LIN, fundo=CARD, raio=3)
            doc.texto(M + 5, y[0] + 13, s["codigo"], 9, True, MUT)
            doc.texto(M + cw_ + 7, y[0] + 14, s["nome"] + (" (continuação)" if cont else ""), 14, True, FG)
            doc.texto(M + W, y[0] + 14, s["resumo"], 9, False, MUT, "direita")
            doc.linha(M, y[0] + 22, M + W, y[0] + 22, A, 1.5)
            y[0] += 30
            # os títulos das colunas
            cols = ([(x_cod, "CÓDIGO", "esquerda"), (x_nome, "CONSUMÍVEL", "esquerda"), (x_qtd, "CATEGORIA", "direita"), (x_val, "DURAÇÃO", "direita")]
                    if s.get("cons") else
                    [(x_cod, "CÓDIGO", "esquerda"), (x_nome, "ITEM", "esquerda")] + ([(x_zona, "ZONA", "esquerda")] if s["zonas"] else [])
                    + [(x_qtd, "QTD.", "direita"), (x_val, "VALOR", "direita")])
            for xx, t, al in cols:
                doc.texto(xx, y[0] + 6, t, 7, True, MUT, al, espaco=0.6)
            y[0] += 10
        com_foto = d["fotos"]
        x_cod = M + (FOTO + 10 if com_foto else 0)
        x_nome = x_cod + 56
        x_val = M + W
        x_qtd = x_val - 92
        x_zona = x_qtd - 86
        larg_nome = (x_zona if s["zonas"] else x_qtd - (64 if s.get("cons") else 0)) - x_nome - 22
        cabeca()
        for k, it in enumerate(s["itens"]):
            linhas = pdf.quebrar(it["nome"], larg_nome, 10.5)[:3]
            det = pdf.quebrar(it["detalhes"], larg_nome, 8.5)[:2] if it["detalhes"] else []
            h = max(FOTO + 8 if com_foto else 0, 8 + len(linhas) * 13 + len(det) * 10.5 + 6)
            if y[0] + h > FIM:
                novo()
                cabeca(True)
            if com_foto:
                jpg = ler_foto(it["foto"]) if it["foto"] else None
                if not (jpg and doc.imagem(M, y[0] + 4, FOTO, FOTO, jpg, raio=4)):
                    doc.retangulo(M, y[0] + 4, FOTO, FOTO, fundo=LIN2, raio=4)
            doc.texto(x_cod, y[0] + 15, it["codigo"], 8.5, True, MUT)
            for j, t in enumerate(linhas):
                doc.texto(x_nome, y[0] + 15 + j * 13, t, 10.5, False, FG)
            for j, t in enumerate(det):
                doc.texto(x_nome, y[0] + 13 + len(linhas) * 13 + j * 10.5, t, 8.5, False, MUT)
            if s.get("cons"):
                doc.texto(x_qtd, y[0] + 15, pdf.cortar(it["cat"], 110, 9), 9, False, MUT, "direita")
                doc.texto(x_val, y[0] + 15, it["dur"], 9.5, True, FG, "direita")
            else:
                if s["zonas"]:
                    doc.texto(x_zona, y[0] + 15, pdf.cortar(it["zona"], 80, 9), 9, False, FG)
                doc.texto(x_qtd, y[0] + 15, it["qtd"], 9.5, False, FG, "direita")
                doc.texto(x_val, y[0] + 15, brl(it["valor"]), 10, True, FG, "direita")
            y[0] += h
            doc.linha(x_cod if com_foto else M, y[0], M + W, y[0], LIN2, 0.6)
        cabe(26)
        doc.texto(M, y[0] + 16, "Total dos consumíveis" if s.get("cons") else ("Total dos bens" if s["bens"] else "Subtotal"), 10, True, FG)
        doc.texto(M + W, y[0] + 16, s["resumo"] if s.get("cons") else brl(s["total"]), 10.5, True, FG, "direita")
        y[0] += 36
    if d.get("vazio", not d["secoes"]):  # a casa sem nenhum item (sem o Mostrar itens, as seções não vêm e a frase não aparece)
        doc.texto(M, y[0] + 12, "Nenhum item cadastrado.", 11, False, MUT)

    # no pé de cada página: a marca da CorrerIA Code (como no Mais > Sobre) e, com mais de uma, o número da página
    n = len(doc.paginas)
    oque = "DESENVOLVIMENTO DE SOFTWARES"
    nome_w = pdf.largura("CorrerIA Code", 10.5, True)
    bloco = 16 + 8 + max(nome_w, pdf.largura(oque, 6, True) + 0.9 * (len(oque) - 1))
    ang = math.radians(-8)
    for k in range(n):
        doc.ir_para(k)
        fy = doc.altura_pagina - 34
        doc.linha(M, fy - 16, M + W, fy - 16, LIN, 0.8)
        bx = doc.largura_pagina / 2 - bloco / 2
        cx, cy = bx + 8, fy + 1

        def gira(px, py):
            return (cx + px * math.cos(ang) - py * math.sin(ang), cy + px * math.sin(ang) + py * math.cos(ang))
        quad = []
        for ox, oy, ini in ((4, 4, 0), (-4, 4, 90), (-4, -4, 180), (4, -4, 270)):
            for j in range(7):
                t = math.radians(ini + j * 15)
                quad.append(gira(ox + 4 * math.cos(t), oy + 4 * math.sin(t)))
        doc.poligono(quad, A)
        doc.poligono([gira((px - 12) * 0.46, (py - 12) * 0.46) for px, py in RAIO], pdf.cor_rgb("#1a1210"))
        tx = bx + 24
        doc.texto(tx, fy, "Correr", 10.5, True, FG)
        doc.texto(tx + pdf.largura("Correr", 10.5, True), fy, "IA", 10.5, True, T)
        doc.texto(tx + pdf.largura("CorrerIA", 10.5, True), fy, " Code", 10.5, True, FG)
        doc.texto(tx, fy + 9, oque, 6, True, MUT, espaco=0.9)
        if n > 1:
            doc.texto(M + W, fy + 4, f"página {k + 1} de {n}", 8, False, MUT, "direita")
    return doc.bytes()
