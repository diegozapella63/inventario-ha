"""Um PDF simples, feito à mão (só biblioteca padrão): páginas A4 com texto (Helvetica e Helvetica-Bold, que todo leitor
de PDF tem), linhas, retângulos, figuras e fotos JPG. Serve para os relatórios (o de patrimônio do GerencIA, o para
seguro do InventarIA), que precisam ser um arquivo para baixar: o app do Home Assistant no Android não imprime nem salva
PDF pela página. O mesmo arquivo nos cinco apps em Python (tools/iguais.py): ao mudar um, copie para os outros.

Acentos do português entram pela codificação WinAnsi (cp1252). As setas e os sinais de conta que a Helvetica não tem saem
com a Symbol, e o emoji, que nenhuma das duas tem, sai do texto (legivel)."""
import hashlib
import itertools
import math
import re
import unicodedata
import zlib

A4 = (595.28, 841.89)

# larguras (em milésimos do tamanho da letra) dos caracteres de 32 a 126, das métricas oficiais da Adobe
_W = {
    False: [278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278, 556, 556, 556, 556, 556, 556, 556, 556,
            556, 556, 278, 278, 584, 584, 584, 556, 1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778,
            667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556, 333, 556, 556, 500, 556, 556, 278, 556,
            556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333, 500, 278, 556, 500, 722, 500, 500, 500, 334, 260, 334, 584],
    True: [278, 333, 474, 556, 556, 889, 722, 238, 333, 333, 389, 584, 278, 333, 278, 278, 556, 556, 556, 556, 556, 556, 556, 556,
           556, 556, 333, 333, 584, 584, 584, 611, 975, 722, 722, 722, 722, 667, 611, 778, 722, 278, 556, 722, 611, 833, 722, 778,
           667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 333, 278, 333, 584, 556, 333, 556, 611, 556, 611, 556, 333, 611,
           611, 278, 278, 556, 278, 889, 611, 611, 611, 611, 389, 556, 333, 611, 556, 778, 556, 556, 500, 389, 280, 389, 584],
}
_EXTRA = {"·": 278, "…": 1000, "—": 1000, "–": 556, "º": 365, "ª": 370, "°": 400, "€": 556, "“": 333, "”": 333, "‘": 222, "’": 222,
          "•": 350, "‹": 333, "›": 333, "™": 1000, "×": 584, "\xa0": 278}
# os sinais que a Helvetica não tem e a Symbol tem (outra letra que todo leitor de PDF traz): o código e a largura
_SYMBOL = {"→": (174, 987), "←": (172, 987), "↑": (173, 603), "↓": (175, 603), "↔": (171, 1042), "≥": (179, 549), "≤": (163, 549),
           "≠": (185, 549), "∞": (165, 713)}
# o que nenhuma das duas tem, trocado por um parecido (o sinal de menos e o "aproximadamente" dos rótulos do app)
_TROCAS = str.maketrans({**{i: " " for i in range(32)}, "−": "–", "≈": "~", "‐": "-", "‑": "-", "⁄": "/", "′": "'", "″": '"',
                         "⋯": "…", "‣": "•", "◦": "•", "▪": "•", "●": "•", "\xad": None})
_TEM = frozenset(bytes([*range(32, 127), *range(128, 256)]).decode("cp1252", "ignore")) | set(_SYMBOL)
_SEM_LETRA = {"So", "Sk", "Mn", "Me", "Cf", "Cc", "Cs", "Co", "Cn"}  # o emoji, os desenhos e as marcas que não aparecem


def legivel(texto):
    """O texto como o PDF consegue escrever: o sinal sem letra vira um parecido, a letra de fora perde o enfeite («ș» vira
    «s») e o emoji sai com o espaço dele. O "?" fica só para a letra que não tem parecido (a de outro alfabeto)."""
    t = unicodedata.normalize("NFC", str(texto)).translate(_TROCAS)
    if _TEM.issuperset(t):
        return t
    letras = []
    for c in t:
        if c not in _TEM:
            b = "".join(x for x in unicodedata.normalize("NFKD", c).translate(_TROCAS) if not unicodedata.combining(x))
            if b and _TEM.issuperset(b):
                c = b
            else:
                c = "\0" if unicodedata.category(c) in _SEM_LETRA else "?"  # "\0": o lugar do que sai
        letras.append(c)

    def espaco(m):  # entre duas palavras fica um espaço; no começo e no fim do texto, nenhum
        meio = 0 < m.start() and m.end() < len(m.string)
        return " " if m[1] and m[2] or meio and (m[1] or m[2]) else ""
    return re.sub(r"( ?)\0(?:[\0 ]*\0)?( ?)", espaco, "".join(letras))


def largura(texto, tam, negrito=False):
    """Largura do texto em pontos."""
    t = 0
    for c in legivel(texto):
        o = ord(c)
        if 32 <= o <= 126:
            t += _W[negrito][o - 32]
        elif c in _EXTRA:
            t += _EXTRA[c]
        elif c in _SYMBOL:
            t += _SYMBOL[c][1]
        else:  # letra acentuada: a largura da letra sem acento
            b = unicodedata.normalize("NFD", c)[:1]
            t += _W[negrito][ord(b) - 32] if b and 32 <= ord(b) <= 126 else 556
    return t * tam / 1000


def cortar(texto, larg, tam, negrito=False):
    """O texto inteiro se couber; senão, cortado com "…"."""
    texto = str(texto)
    if largura(texto, tam, negrito) <= larg:
        return texto
    while texto and largura(texto + "…", tam, negrito) > larg:
        texto = texto[:-1]
    return texto.rstrip() + "…"


def quebrar(texto, larg, tam, negrito=False):
    """O texto em linhas que cabem na largura (quebra nos espaços)."""
    linhas = []
    for par in str(texto).split("\n"):
        atual = ""
        for p in par.split(" "):
            tenta = (atual + " " + p).strip()
            if atual and largura(tenta, tam, negrito) > larg:
                linhas.append(atual)
                atual = p
            else:
                atual = tenta
        linhas.append(atual)
    return linhas


def jpeg_info(dados):
    """(largura, altura, componentes) de um JPG, ou None se não for um."""
    if not dados or dados[:2] != b"\xff\xd8":
        return None
    i, n = 2, len(dados)
    while i + 9 < n:
        if dados[i] != 0xFF:
            i += 1
            continue
        m = dados[i + 1]
        if m in (0xD8, 0x01) or 0xD0 <= m <= 0xD7 or m == 0xFF:
            i += 1 if m == 0xFF else 2
            continue
        tam = int.from_bytes(dados[i + 2:i + 4], "big")
        if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
            alt, larg, comp = int.from_bytes(dados[i + 5:i + 7], "big"), int.from_bytes(dados[i + 7:i + 9], "big"), dados[i + 9]
            return (larg, alt, comp) if larg and alt and comp in (1, 3, 4) else None
        i += 2 + tam
    return None


def cor_rgb(hexa):
    h = str(hexa or "").lstrip("#")
    if len(h) != 6:
        return (0, 0, 0)
    try:
        return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    except ValueError:
        return (0, 0, 0)


def _texto_pdf(s):
    b = legivel(s).encode("cp1252", "replace")
    return b.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


# ---------- os ícones da tela no PDF (o dono: "nos relatórios pdf não tem os icones, igual da tela mesmo,
# pq? isso vale para todos os apps"): um ícone de traço de 24 x 24 (os mesmos do app) em curvas do PDF. Vale path (com os
# arcos), circle, ellipse, rect (com os cantos), line, polyline e polygon; a forma com fill fica cheia, com stroke="none" sem
# o traço.
_SVG_NUM = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
_SVG_CMD = re.compile(r"([MmLlHhVvCcSsQqTtAaZz])([^MmLlHhVvCcSsQqTtAaZz]*)")
_SVG_ATR = re.compile(r'([a-zA-Z][\w-]*)\s*=\s*"([^"]*)"')
_SVG_TAG = re.compile(r"<(path|circle|rect|line|polyline|polygon|ellipse)\b([^>]*)/?>")


def _arco_svg(x1, y1, rx, ry, rot, grande, horario, x2, y2):
    """Um arco elíptico do SVG em curvas de Bézier cúbicas: [(c1x, c1y, c2x, c2y, x, y)]."""
    if (x1, y1) == (x2, y2):
        return []
    if rx == 0 or ry == 0:
        return [(x1, y1, x2, y2, x2, y2)]
    rx, ry = abs(rx), abs(ry)
    fi = math.radians(rot % 360)
    cf, sf = math.cos(fi), math.sin(fi)
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    x1p, y1p = cf * dx + sf * dy, -sf * dx + cf * dy
    lam = x1p * x1p / (rx * rx) + y1p * y1p / (ry * ry)
    if lam > 1:
        k = math.sqrt(lam)
        rx, ry = rx * k, ry * k
    num = rx * rx * ry * ry - rx * rx * y1p * y1p - ry * ry * x1p * x1p
    den = rx * rx * y1p * y1p + ry * ry * x1p * x1p
    co = math.sqrt(max(0.0, num / den)) if den else 0.0
    if grande == horario:
        co = -co
    cxp, cyp = co * rx * y1p / ry, -co * ry * x1p / rx
    cx, cy = cf * cxp - sf * cyp + (x1 + x2) / 2, sf * cxp + cf * cyp + (y1 + y2) / 2

    def ang(ux, uy, vx, vy):
        a = math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)
        return a

    t1 = ang(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry)
    dt = ang((x1p - cxp) / rx, (y1p - cyp) / ry, (-x1p - cxp) / rx, (-y1p - cyp) / ry)
    if not horario and dt > 0:
        dt -= 2 * math.pi
    elif horario and dt < 0:
        dt += 2 * math.pi
    n = max(1, math.ceil(abs(dt) / (math.pi / 2) - 1e-9))
    passo = dt / n
    k = 4 / 3 * math.tan(passo / 4)
    out = []
    t = t1
    for _ in range(n):
        c1, s1 = math.cos(t), math.sin(t)
        c2, s2 = math.cos(t + passo), math.sin(t + passo)
        p = [(c1 - k * s1, s1 + k * c1), (c2 + k * s2, s2 - k * c2), (c2, s2)]
        pts = []
        for ex, ey in p:
            ex, ey = ex * rx, ey * ry
            pts += [cf * ex - sf * ey + cx, sf * ex + cf * ey + cy]
        out.append(tuple(pts))
        t += passo
    return out


def caminho_svg(d):
    """O d de um path do SVG em [('m'|'l'|'c'|'h', números)], tudo absoluto (Q, T, S, H, V e A viram C e L)."""
    ops, x, y, sx, sy = [], 0.0, 0.0, 0.0, 0.0
    lc = None  # o último ponto de controle (para o S e o T) e de que tipo
    for cmd, resto in _SVG_CMD.findall(d):
        nums = [float(n) for n in _SVG_NUM.findall(resto)]
        rel = cmd.islower()
        C = cmd.upper()
        if C == "Z":
            ops.append(("h", ()))
            x, y, lc = sx, sy, None
            continue
        tam = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7}[C]
        prim = True
        while len(nums) >= tam:
            a, nums = nums[:tam], nums[tam:]
            if C == "M":
                nx, ny = (x + a[0], y + a[1]) if rel else (a[0], a[1])
                if prim:
                    ops.append(("m", (nx, ny)))
                    sx, sy = nx, ny
                else:
                    ops.append(("l", (nx, ny)))
                x, y, lc = nx, ny, None
            elif C in ("L", "H", "V"):
                if C == "L":
                    nx, ny = (x + a[0], y + a[1]) if rel else (a[0], a[1])
                elif C == "H":
                    nx, ny = (x + a[0] if rel else a[0]), y
                else:
                    nx, ny = x, (y + a[0] if rel else a[0])
                ops.append(("l", (nx, ny)))
                x, y, lc = nx, ny, None
            elif C in ("C", "S"):
                if C == "C":
                    p = [a[i] + (x if i % 2 == 0 else y) if rel else a[i] for i in range(6)]
                    c1 = (p[0], p[1])
                else:
                    p = [a[i] + (x if i % 2 == 0 else y) if rel else a[i] for i in range(4)]
                    c1 = (2 * x - lc[1][0], 2 * y - lc[1][1]) if lc and lc[0] == "c" else (x, y)
                    p = [c1[0], c1[1]] + p
                ops.append(("c", (p[0], p[1], p[2], p[3], p[4], p[5])))
                lc = ("c", (p[2], p[3]))
                x, y = p[4], p[5]
            elif C in ("Q", "T"):
                if C == "Q":
                    q = [a[i] + (x if i % 2 == 0 else y) if rel else a[i] for i in range(4)]
                    qc, fim = (q[0], q[1]), (q[2], q[3])
                else:
                    fim = (x + a[0], y + a[1]) if rel else (a[0], a[1])
                    qc = (2 * x - lc[1][0], 2 * y - lc[1][1]) if lc and lc[0] == "q" else (x, y)
                c1 = (x + 2 / 3 * (qc[0] - x), y + 2 / 3 * (qc[1] - y))
                c2 = (fim[0] + 2 / 3 * (qc[0] - fim[0]), fim[1] + 2 / 3 * (qc[1] - fim[1]))
                ops.append(("c", (c1[0], c1[1], c2[0], c2[1], fim[0], fim[1])))
                lc = ("q", qc)
                x, y = fim
            else:  # A
                fx, fy = (x + a[5], y + a[6]) if rel else (a[5], a[6])
                for seg in _arco_svg(x, y, a[0], a[1], a[2], bool(a[3]), bool(a[4]), fx, fy):
                    ops.append(("c", seg))
                x, y, lc = fx, fy, None
            prim = False
            if C == "M":
                C = "L"  # os pares depois do primeiro de um M são linhas
                tam = 2
    return ops


def _circulo_svg(cx, cy, rx, ry):
    k = 0.5523
    return [("m", (cx + rx, cy)), ("c", (cx + rx, cy + k * ry, cx + k * rx, cy + ry, cx, cy + ry)),
            ("c", (cx - k * rx, cy + ry, cx - rx, cy + k * ry, cx - rx, cy)), ("c", (cx - rx, cy - k * ry, cx - k * rx, cy - ry, cx, cy - ry)),
            ("c", (cx + k * rx, cy - ry, cx + rx, cy - k * ry, cx + rx, cy)), ("h", ())]


def formas_svg(svg):
    """As formas de dentro de um ícone (o miolo do <svg>, ou o <svg> inteiro), na ordem: [(operações, cheia, com traço)]."""
    lista = []
    for tag, atrs in _SVG_TAG.findall(svg):
        a = {k: v for k, v in _SVG_ATR.findall(atrs)}
        f = lambda k, p=0.0: float(a.get(k, p))
        out = []
        if tag == "path":
            out += caminho_svg(a.get("d", ""))
        elif tag == "circle":
            out += _circulo_svg(f("cx"), f("cy"), f("r"), f("r"))
        elif tag == "ellipse":
            out += _circulo_svg(f("cx"), f("cy"), f("rx"), f("ry"))
        elif tag == "line":
            out += [("m", (f("x1"), f("y1"))), ("l", (f("x2"), f("y2")))]
        elif tag in ("polyline", "polygon"):
            p = [float(n) for n in _SVG_NUM.findall(a.get("points", ""))]
            pts = list(zip(p[0::2], p[1::2]))
            if pts:
                out += [("m", pts[0])] + [("l", q) for q in pts[1:]] + ([("h", ())] if tag == "polygon" else [])
        else:  # rect
            x, y, w, h = f("x"), f("y"), f("width"), f("height")
            r = f("rx", f("ry", 0))
            if r:
                d = (f"M{x + r} {y}H{x + w - r}A{r} {r} 0 0 1 {x + w} {y + r}V{y + h - r}A{r} {r} 0 0 1 {x + w - r} {y + h}"
                     f"H{x + r}A{r} {r} 0 0 1 {x} {y + h - r}V{y + r}A{r} {r} 0 0 1 {x + r} {y}Z")
                out += caminho_svg(d)
            else:
                out += [("m", (x, y)), ("l", (x + w, y)), ("l", (x + w, y + h)), ("l", (x, y + h)), ("h", ())]
        cheia = a.get("fill", "none") not in ("none", "")
        lista.append((out, cheia, a.get("stroke", "") != "none"))
    return lista


class Documento:
    """Páginas A4 (em pé ou deitadas). As posições são em pontos, com y contado de cima para baixo (como numa tela)."""

    def __init__(self, titulo="", autor="GerencIA", deitada=False):
        self.titulo, self.autor = titulo, autor
        self.tamanho = (A4[1], A4[0]) if deitada else A4
        self.paginas = []
        self.imagens = []  # (bytes do JPG, (largura, altura, componentes)), na ordem: /Im1, /Im2...
        self._img_k = {}
        self.atual = 0  # a página em que se desenha
        self.nova_pagina()

    @property
    def largura_pagina(self):
        return self.tamanho[0]

    @property
    def altura_pagina(self):
        return self.tamanho[1]

    def nova_pagina(self):
        self.paginas.append([])
        self.atual = len(self.paginas) - 1

    def ir_para(self, k):
        """Volta a desenhar numa página já criada (k a partir de 0), para o rodapé com "Página k de n"."""
        self.atual = k

    def _op(self, s):
        self.paginas[self.atual].append(s if isinstance(s, bytes) else s.encode("ascii"))

    def texto(self, x, y, s, tam=10, negrito=False, cor=(0, 0, 0), alinhar="esquerda", espaco=0):
        """y é a linha de base do texto. alinhar: esquerda, direita (x é a ponta direita) ou centro. espaco: pontos entre
        as letras (como o letter-spacing)."""
        s = "" if s is None else legivel(s)
        if not s:
            return
        w = largura(s, tam, negrito) + espaco * max(0, len(s) - 1)
        if alinhar == "direita":
            x -= w
        elif alinhar == "centro":
            x -= w / 2
        r, g, b = cor
        tc = f"{espaco:.2f} Tc " if espaco else ""
        letra = f"/{'F2' if negrito else 'F1'} {tam:.2f} Tf"
        partes = []
        for sinal, cs in itertools.groupby(s, _SYMBOL.__contains__):
            if sinal:  # a letra troca para a Symbol e volta
                partes.append(f"/F3 {tam:.2f} Tf (".encode("ascii") + bytes(_SYMBOL[c][0] for c in cs) + f") Tj {letra}".encode("ascii"))
            else:
                partes.append(b"(" + _texto_pdf("".join(cs)) + b") Tj")
        op = (f"BT {letra} {tc}{r:.3f} {g:.3f} {b:.3f} rg {x:.2f} {self.tamanho[1] - y:.2f} Td ".encode("ascii") + b" ".join(partes) + b" ET")
        # o espaço entre as letras fica no estado gráfico: q … Q o devolve para os próximos textos
        self._op(b"q " + op + b" Q" if espaco else op)

    def linha(self, x1, y1, x2, y2, cor=(0, 0, 0), esp=0.5):
        r, g, b = cor
        self._op(f"{r:.3f} {g:.3f} {b:.3f} RG {esp:.2f} w {x1:.2f} {self.tamanho[1] - y1:.2f} m {x2:.2f} {self.tamanho[1] - y2:.2f} l S")

    def retangulo(self, x, y, w, h, borda=None, fundo=None, esp=0.6, raio=0):
        """Retângulo com o canto de cima à esquerda em (x, y); raio arredonda os cantos."""
        ops = []
        if fundo:
            ops.append("{:.3f} {:.3f} {:.3f} rg".format(*fundo))
        if borda:
            ops.append("{:.3f} {:.3f} {:.3f} RG {:.2f} w".format(*borda, esp))
        b = self.tamanho[1] - y - h  # a base, contada de baixo (como o PDF conta)
        r = max(0, min(raio, w / 2, h / 2))
        if r:
            k = r * 0.5523  # o arco de um quarto de círculo em curva de Bézier
            ops.append(" ".join([
                f"{x + r:.2f} {b:.2f} m", f"{x + w - r:.2f} {b:.2f} l",
                f"{x + w - r + k:.2f} {b:.2f} {x + w:.2f} {b + r - k:.2f} {x + w:.2f} {b + r:.2f} c", f"{x + w:.2f} {b + h - r:.2f} l",
                f"{x + w:.2f} {b + h - r + k:.2f} {x + w - r + k:.2f} {b + h:.2f} {x + w - r:.2f} {b + h:.2f} c", f"{x + r:.2f} {b + h:.2f} l",
                f"{x + r - k:.2f} {b + h:.2f} {x:.2f} {b + h - r + k:.2f} {x:.2f} {b + h - r:.2f} c", f"{x:.2f} {b + r:.2f} l",
                f"{x:.2f} {b + r - k:.2f} {x + r - k:.2f} {b:.2f} {x + r:.2f} {b:.2f} c", "h"]))
        else:
            ops.append(f"{x:.2f} {b:.2f} {w:.2f} {h:.2f} re")
        ops.append("B" if fundo and borda else "f" if fundo else "S")
        self._op(" ".join(ops))

    def _caminho_ret(self, x, y, w, h, raio):
        b = self.tamanho[1] - y - h
        r = max(0, min(raio, w / 2, h / 2))
        if not r:
            return f"{x:.2f} {b:.2f} {w:.2f} {h:.2f} re"
        k = r * 0.5523
        return " ".join([
            f"{x + r:.2f} {b:.2f} m", f"{x + w - r:.2f} {b:.2f} l",
            f"{x + w - r + k:.2f} {b:.2f} {x + w:.2f} {b + r - k:.2f} {x + w:.2f} {b + r:.2f} c", f"{x + w:.2f} {b + h - r:.2f} l",
            f"{x + w:.2f} {b + h - r + k:.2f} {x + w - r + k:.2f} {b + h:.2f} {x + w - r:.2f} {b + h:.2f} c", f"{x + r:.2f} {b + h:.2f} l",
            f"{x + r - k:.2f} {b + h:.2f} {x:.2f} {b + h - r + k:.2f} {x:.2f} {b + h - r:.2f} c", f"{x:.2f} {b + r:.2f} l",
            f"{x:.2f} {b + r - k:.2f} {x + r - k:.2f} {b:.2f} {x + r:.2f} {b:.2f} c", "h"])

    def imagem(self, x, y, w, h, jpg, raio=0):
        """Uma foto JPG na caixa (x, y, w, h), cobrindo a caixa toda (cortada no meio, como object-fit: cover), com os
        cantos arredondados por raio. Devolve False se não for um JPG."""
        info = jpeg_info(jpg)
        if not info:
            return False
        chave = hashlib.sha1(jpg).hexdigest()
        if chave not in self._img_k:
            self.imagens.append((jpg, info))
            self._img_k[chave] = len(self.imagens)
        k = self._img_k[chave]
        iw, ih = info[0], info[1]
        esc = max(w / iw, h / ih)
        dw, dh = iw * esc, ih * esc
        dx, dy = x + (w - dw) / 2, y + (h - dh) / 2
        self._op(f"q {self._caminho_ret(x, y, w, h, raio)} W n {dw:.2f} 0 0 {dh:.2f} {dx:.2f} {self.tamanho[1] - dy - dh:.2f} cm /Im{k} Do Q")
        return True

    def poligono(self, pontos, fundo=(0, 0, 0)):
        """Uma figura cheia pelos pontos [(x, y), ...] (y de cima para baixo), como o raio da CorrerIA Code."""
        if len(pontos) < 3:
            return
        alt = self.tamanho[1]
        caminho = " ".join(f"{x:.2f} {alt - y:.2f} {'m' if k == 0 else 'l'}" for k, (x, y) in enumerate(pontos))
        self._op("{:.3f} {:.3f} {:.3f} rg ".format(*fundo) + caminho + " h f")

    def icone(self, x, y, tam, svg, cor=(0, 0, 0), esp=2.0):
        """Um ícone de 24 x 24 (o miolo do <svg>, como o da tela) na caixa (x, y, tam, tam), com o traço de esp (na escala
        do ícone, como o stroke-width), as pontas e as juntas redondas."""
        s, (r, g, b) = tam / 24, cor
        partes = [f"q {s:.4f} 0 0 {-s:.4f} {x:.2f} {self.tamanho[1] - y:.2f} cm {r:.3f} {g:.3f} {b:.3f} RG {r:.3f} {g:.3f} {b:.3f} rg {esp:.2f} w 1 J 1 j"]
        for ops, cheia, traco in formas_svg(svg):
            if not ops or not (cheia or traco):
                continue
            for op, v in ops:
                partes.append("h" if op == "h" else " ".join(f"{n:.3f}".rstrip("0").rstrip(".") for n in v) + " " + op)
            partes.append("B" if cheia and traco else "f" if cheia else "S")
        self._op(" ".join(partes + ["Q"]))

    def icone_quadro(self, x, y, lado, svg, cor, fundo):
        """O ícone num quadrado de cantos redondos (o dos cartões e das seções da tela): o fundo claro e o ícone na cor."""
        self.retangulo(x, y, lado, lado, fundo=fundo, raio=lado * 0.27)
        self.icone(x + lado * 0.2, y + lado * 0.2, lado * 0.6, svg, cor, 2.2)

    def bytes(self):
        objs = []  # objetos na ordem: 1 catálogo, 2 páginas, 3 a 5 fontes, depois (página, conteúdo) de cada página

        def obj(conteudo):
            objs.append(conteudo)
            return len(objs)

        obj(b"<< /Type /Catalog /Pages 2 0 R >>")
        obj(b"")  # as páginas, preenchido depois
        f1 = obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
        f2 = obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
        f3 = obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Symbol >>")
        imgs = []
        for jpg, (iw, ih, comp) in self.imagens:
            cs = {1: "/DeviceGray", 3: "/DeviceRGB", 4: "/DeviceCMYK /Decode [1 0 1 0 1 0 1 0]"}[comp]
            imgs.append(obj(("<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace %s /BitsPerComponent 8 /Filter /DCTDecode /Length %d >>\nstream\n"
                             % (iw, ih, cs, len(jpg))).encode("ascii") + jpg + b"\nendstream"))
        xobj = (" /XObject << " + " ".join(f"/Im{k + 1} {n} 0 R" for k, n in enumerate(imgs)) + " >>") if imgs else ""
        kids = []
        for ops in self.paginas:
            dados = zlib.compress(b"\n".join(ops))
            c = obj(b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(dados) + dados + b"\nendstream")
            p = obj(("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %.2f %.2f] /Resources << /Font << /F1 %d 0 R /F2 %d 0 R /F3 %d 0 R >>%s >> /Contents %d 0 R >>"
                     % (self.tamanho[0], self.tamanho[1], f1, f2, f3, xobj, c)).encode("ascii"))
            kids.append(p)
        objs[1] = ("<< /Type /Pages /Kids [%s] /Count %d >>" % (" ".join(f"{k} 0 R" for k in kids), len(kids))).encode("ascii")
        info = obj(b"<< /Title (" + _texto_pdf(self.titulo) + b") /Producer (" + _texto_pdf(self.autor) + b") >>")

        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        pos = []
        for i, o in enumerate(objs, 1):
            pos.append(len(out))
            out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
        xref = len(out)
        out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
        out += b"".join(b"%010d 00000 n \n" % p for p in pos)
        out += b"trailer\n<< /Size %d /Root 1 0 R /Info %d 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, info, xref)
        return bytes(out)
