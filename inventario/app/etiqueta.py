"""A etiqueta de um cômodo ou de uma zona (IN-R05, 1.226.0): folhas A4 com o nome grande, o código do cômodo e o QR Code que abre a
lista no Home Assistant. Os tamanhos e o lugar de cada uma são os das folhas de etiqueta A4 de 21, 8 e 2 por folha; na folha
comum, o contorno claro mostra onde recortar."""
import ipaddress
import re
import urllib.parse

import pdf
import qr

MM = 72 / 25.4  # um milímetro, em pontos
VAO = 2.5       # entre uma coluna e a outra
MAX = 200       # etiquetas de uma vez
# (largura, altura, colunas, linhas, o quadro do QR Code com a margem clara dele, a beirada), em milímetros; e as letras (em pontos):
# a maior e a menor do nome, o código, o cômodo de uma zona
TAMANHOS = {
    "pequena": ((63.5, 38.1, 3, 7, 33, 3), (15, 7, 8, 7.5)),
    "media": ((99.1, 67.7, 2, 4, 55, 5), (25, 10, 11, 10.5)),
    "grande": ((199.6, 143.5, 1, 2, 108, 12), (54, 18, 20, 18)),
}
ENDERECO_RE = re.compile(r"https?://(?:[A-Za-z0-9_](?:[A-Za-z0-9_.-]{0,250}[A-Za-z0-9])?|\[[0-9A-Fa-f:.]{2,45}\])(?::\d{1,5})?")
DE_CASA = (".local", ".lan", ".home", ".internal", ".localdomain", ".home.arpa", ".fritz.box")


def endereco_limpo(v):
    """«https://casa.exemplo.com/» → sem a barra do fim; "" se não for só o protocolo, o nome e a porta."""
    v = str(v or "").strip().rstrip("/")
    return v if ENDERECO_RE.fullmatch(v) else ""


def _ip(url):
    try:
        return ipaddress.ip_address(urllib.parse.urlsplit(url).hostname or "")
    except ValueError:
        return None


def so_aqui(url):
    """O endereço que só vale no próprio aparelho (localhost): num celular, abriria o celular."""
    ip, nome = _ip(url), urllib.parse.urlsplit(url).hostname or ""
    return nome == "localhost" or nome.endswith(".localhost") or bool(ip and (ip.is_loopback or ip.is_unspecified))


def so_em_casa(url):
    """O endereço que só abre na rede da casa: um IP de dentro, um nome sem ponto ou um .local."""
    ip, nome = _ip(url), (urllib.parse.urlsplit(url).hostname or "").lower()
    return not ip.is_global if ip else "." not in nome or nome.endswith(DE_CASA)


def enderecos(*achados):
    """[{url, casa}] sem repetidos e sem os que não servem, na ordem recebida, os que abrem fora de casa primeiro."""
    out = []
    for v in achados:
        u = endereco_limpo(v)
        if u and not so_aqui(u) and u.lower() not in [e["url"].lower() for e in out]:
            out.append({"url": u, "casa": so_em_casa(u)})
    return sorted(out, key=lambda e: e["casa"])


def link(base, caminho, comodo, zona=""):
    """O endereço de uma lista: o do app no Home Assistant (o do Atalho no celular) com o cômodo e a zona."""
    return f"{base}{caminho}/comodo/{comodo}" + (f"/zona/{urllib.parse.quote(zona, safe='')}" if zona else "")


def por_folha(tamanho):
    (_, _, cols, lins, _, _), _ = TAMANHOS[tamanho]
    return cols * lins


def cabe(texto, larg, alt, maior, menor):
    """(tamanho, linhas) da maior letra em que o nome cabe sem partir palavra, em até 3 linhas enquanto a letra é grande; na menor,
    o que sobra sai com «…»."""
    t = maior
    while t > menor:
        linhas = pdf.quebrar(texto, larg, t, True)
        if (len(linhas) <= 3 or t <= maior * 0.6) and len(linhas) * t * 1.14 <= alt and max(pdf.largura(x, t, True) for x in linhas) <= larg:
            return t, linhas
        t = round(t - 0.5, 1)
    linhas, n = pdf.quebrar(texto, larg, menor, True), max(1, int(alt / (menor * 1.14)))
    if len(linhas) > n:
        linhas = linhas[:n - 1] + [" ".join(linhas[n - 1:])]
    return menor, [pdf.cortar(x, larg, menor, True) for x in linhas]


def gerar_pdf(etiquetas, tamanho="media", quantas=1):
    """etiquetas: [{nome, comodo (só na de uma zona), codigo, url}]; quantas de cada uma, uma depois da outra."""
    (lw, lh, cols, lins, lado, beira), (maior, menor, t_cod, t_sub) = TAMANHOS[tamanho]
    doc = pdf.Documento("Etiqueta · InventarIA", "InventarIA")
    tinta, cinza, borda, fundo = (pdf.cor_rgb(c) for c in ("#141a22", "#5b6573", "#d5dae1", "#f6f7f9"))
    w, h, q, b = lw * MM, lh * MM, lado * MM, beira * MM
    x0 = (doc.largura_pagina - (cols * lw + (cols - 1) * VAO) * MM) / 2
    y0 = (doc.altura_pagina - lins * h) / 2
    prontas = [(e, qr.faixas(m), len(m)) for e in etiquetas for m in [qr.matriz(e["url"])]]
    for n, (e, faixas, modulos) in enumerate(p for p in prontas for _ in range(quantas)):
        k = n % (cols * lins)
        if n and not k:
            doc.nova_pagina()
        x, y = x0 + (k % cols) * (lw + VAO) * MM, y0 + (k // cols) * h
        doc.retangulo(x, y, w, h, borda=borda, esp=0.4, raio=2 * MM)
        # o QR Code à direita, com 4 quadradinhos de margem clara em volta
        u, qx, qy = q / (modulos + 8), x + w - q - (b - 3 * MM) / 2, y + (h - q) / 2
        for fx, fy, fw in faixas:
            doc.retangulo(qx + (fx + 4) * u, qy + (fy + 4) * u, fw * u, u * 1.02, fundo=tinta)
        # à esquerda, o código, o nome na maior letra que cabe e, numa zona, o cômodo
        tx, tw = x + b, qx - (x + b)
        alt_cod, alt_sub = t_cod * 1.75, t_sub * 1.5 if e.get("comodo") else 0
        vao = t_cod * 0.75
        t, linhas = cabe(e["nome"], tw, h - 2 * b - alt_cod - vao - alt_sub, maior, menor)
        ty = y + (h - (alt_cod + vao + len(linhas) * t * 1.14 + alt_sub)) / 2
        doc.retangulo(tx, ty, pdf.largura(e["codigo"], t_cod, True) + t_cod * 1.1, alt_cod, borda=borda, fundo=fundo, raio=t_cod * 0.4)
        doc.texto(tx + t_cod * 0.55, ty + t_cod * 1.23, e["codigo"], t_cod, True, cinza)
        ty += alt_cod + vao
        for linha in linhas:
            doc.texto(tx, ty + t * 0.86, linha, t, True, tinta)
            ty += t * 1.14
        if e.get("comodo"):
            doc.texto(tx, ty + t_sub * 1.15, pdf.cortar(e["comodo"], tw, t_sub), t_sub, False, cinza)
    return doc.bytes()
