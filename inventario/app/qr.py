"""O QR Code da etiqueta (IN-R05), sem biblioteca de fora: matriz(texto) devolve os quadradinhos (True = escuro), sem a margem.

O texto vai em bytes (UTF-8), com a correção de nível M (lê com até 15% da etiqueta riscada), no menor tamanho que cabe, da versão 1
(21 x 21) à 40. Quem desenha deixa 4 quadradinhos de margem clara em volta. O desenho segue a ISO/IEC 18004."""

# a correção de erro do nível M, por versão: os bytes de correção de cada bloco e quantos blocos
_CORRECAO = (10, 16, 26, 18, 24, 16, 18, 22, 22, 26, 30, 22, 22, 24, 24, 28, 28, 26, 26, 26, 26, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28, 28)
_BLOCOS = (1, 1, 1, 2, 2, 4, 4, 4, 5, 5, 5, 8, 9, 9, 10, 10, 11, 13, 14, 16, 17, 17, 18, 20, 21, 23, 25, 26, 28, 29, 31, 33, 35, 37, 38, 40, 43, 45, 47, 49)
_MASCARAS = (lambda x, y: (x + y) % 2 == 0, lambda x, y: y % 2 == 0, lambda x, y: x % 3 == 0, lambda x, y: (x + y) % 3 == 0,
             lambda x, y: (x // 3 + y // 2) % 2 == 0, lambda x, y: x * y % 2 + x * y % 3 == 0, lambda x, y: (x * y % 2 + x * y % 3) % 2 == 0,
             lambda x, y: ((x + y) % 2 + x * y % 3) % 2 == 0)

_EXP, _LOG = [1] * 255, [0] * 256
for _i in range(1, 255):
    _EXP[_i] = _EXP[_i - 1] * 2 ^ (0x11D if _EXP[_i - 1] & 0x80 else 0)
    _LOG[_EXP[_i]] = _i


def _vezes(a, b):
    return _EXP[(_LOG[a] + _LOG[b]) % 255] if a and b else 0


def correcao(dados, quantos):
    """Os bytes de correção (Reed-Solomon) de um bloco."""
    gerador = [1]
    for i in range(quantos):  # (x - 1)(x - 2)(x - 4)…, do maior grau para o menor
        gerador = [a ^ _vezes(b, _EXP[i]) for a, b in zip(gerador + [0], [0] + gerador)]
    resto = [0] * quantos
    for d in dados:
        f = d ^ resto[0]
        resto = [a ^ _vezes(g, f) for a, g in zip(resto[1:] + [0], gerador[1:])]
    return resto


def alinhamentos(versao):
    """Onde ficam os quadros pequenos de alinhamento (o centro, nas linhas e nas colunas)."""
    if versao == 1:
        return []
    n = versao // 7 + 2
    passo = 26 if versao == 32 else (versao * 4 + n * 2 + 1) // (n * 2 - 2) * 2
    return [6] + [versao * 4 + 10 - i * passo for i in range(n - 1)][::-1]


def _bytes_da(versao):
    """Quantos bytes cabem na versão, os dados e a correção."""
    livres = (16 * versao + 128) * versao + 64
    if versao >= 2:
        n = versao // 7 + 2
        livres -= (25 * n - 10) * n - 55 + (36 if versao >= 7 else 0)
    return livres // 8


def _dados_da(versao):
    return _bytes_da(versao) - _CORRECAO[versao - 1] * _BLOCOS[versao - 1]


def _codifica(texto):
    """(versão, os bytes na ordem em que entram no desenho)."""
    b = texto.encode("utf-8")
    for versao in range(1, 41):
        conta = 8 if versao < 10 else 16
        if 4 + conta + 8 * len(b) <= 8 * _dados_da(versao):
            break
    else:
        raise ValueError("o texto não cabe num QR Code")
    cabe = 8 * _dados_da(versao)
    bits = "0100" + format(len(b), f"0{conta}b") + "".join(format(c, "08b") for c in b)
    bits += "0" * min(4, cabe - len(bits))
    bits += "0" * (-len(bits) % 8)
    dados = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    dados += [0xEC, 0x11] * ((cabe // 8 - len(dados) + 1) // 2)
    dados = dados[:cabe // 8]
    # os blocos, os mais curtos primeiro; entram no desenho um byte de cada
    n, c = _BLOCOS[versao - 1], _CORRECAO[versao - 1]
    curto, longos = divmod(len(dados), n)
    blocos, i = [], 0
    for k in range(n):
        t = curto + (k >= n - longos)
        blocos.append(dados[i:i + t])
        i += t
    final = [x[j] for j in range(curto + 1) for x in blocos if j < len(x)]
    corr = [correcao(x, c) for x in blocos]
    return versao, final + [x[j] for j in range(c) for x in corr]


def _bch(valor, gerador, bits):
    r = valor << bits
    while r.bit_length() > bits:
        r ^= gerador << (r.bit_length() - gerador.bit_length())
    return valor << bits | r


def formato(mascara):
    """Os 15 bits do formato (o nível M é 00), já com a máscara fixa da norma."""
    return _bch(mascara, 0x537, 10) ^ 0x5412


def _moldura(versao):
    """O desenho fixo: os três cantos, os alinhamentos, as linhas de contagem e a versão. None = lugar dos dados."""
    t = versao * 4 + 17
    m = [[None] * t for _ in range(t)]
    for cx, cy in ((3, 3), (t - 4, 3), (3, t - 4)):
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                if 0 <= cx + dx < t and 0 <= cy + dy < t:
                    m[cy + dy][cx + dx] = max(abs(dx), abs(dy)) not in (2, 4)
    for i in range(8, t - 8):
        m[6][i] = m[i][6] = i % 2 == 0
    pos = alinhamentos(versao)
    for cy in pos:
        for cx in pos:
            if (cx, cy) in ((6, 6), (6, t - 7), (t - 7, 6)):
                continue
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    m[cy + dy][cx + dx] = max(abs(dx), abs(dy)) != 1
    if versao >= 7:
        v = _bch(versao, 0x1F25, 12)
        for i in range(18):
            m[i // 3][t - 11 + i % 3] = m[t - 11 + i % 3][i // 3] = bool(v >> i & 1)
    _poe_formato(m, 0)  # guarda o lugar
    return m


def _poe_formato(m, mascara):
    t, f = len(m), formato(mascara)
    for i in range(15):
        b = bool(f >> i & 1)
        # em volta do canto de cima, pulando a linha de contagem; e de novo, metade em cada um dos outros cantos
        x, y = (8, i + (i > 5)) if i < 8 else (15 - i - (i > 8), 8)
        m[y][x] = b
        if i < 8:
            m[8][t - 1 - i] = b
        else:
            m[t - 15 + i][8] = b
    m[t - 8][8] = True


def lugares(moldura):
    """Os (x, y) dos dados, na ordem: duas colunas por vez, da direita para a esquerda, subindo e descendo."""
    t = len(moldura)
    for n, direita in enumerate(x - (x <= 6) for x in range(t - 1, 0, -2)):
        for v in range(t):
            y = v if n % 2 else t - 1 - v
            for x in (direita, direita - 1):
                if moldura[y][x] is None:
                    yield x, y


def _castigo(m):
    """Quanto o desenho atrapalha a leitura (as quatro regras da norma): fica a máscara de menor castigo."""
    t, total = len(m), 0
    for linhas in (m, list(zip(*m))):
        for lin in linhas:
            s = "".join("1" if c else "0" for c in lin)
            for igual in s.replace("01", "0 1").replace("10", "1 0").split(" "):
                total += len(igual) - 2 if len(igual) >= 5 else 0
            borda = "0000" + s + "0000"
            total += 40 * sum(borda.startswith(p, i) for p in ("00001011101", "10111010000") for i in range(t - 2))
    total += 3 * sum(m[y][x] == m[y][x + 1] == m[y + 1][x] == m[y + 1][x + 1] for y in range(t - 1) for x in range(t - 1))
    escuros = sum(map(sum, m))
    return total + 10 * (abs(escuros * 20 - t * t * 10) // (t * t))


def matriz(texto):
    """Os quadradinhos do QR Code do texto: uma lista de linhas, True = escuro."""
    versao, dados = _codifica(texto)
    moldura = _moldura(versao)
    onde = list(lugares(moldura))
    bits = [c >> k & 1 for c in dados for k in range(7, -1, -1)]
    bits += [0] * (len(onde) - len(bits))
    melhor = None
    for n, mascara in enumerate(_MASCARAS):
        m = [list(lin) for lin in moldura]
        for (x, y), b in zip(onde, bits):
            m[y][x] = bool(b) != mascara(x, y)
        _poe_formato(m, n)
        c = _castigo(m)
        if melhor is None or c < melhor[0]:
            melhor = (c, m)
    return melhor[1]


def faixas(m):
    """[(x, y, largura)] das tiras escuras, linha por linha: menos retângulos para desenhar no PDF."""
    out = []
    for y, lin in enumerate(m):
        x = 0
        while x < len(lin):
            ate = x
            while ate < len(lin) and lin[ate]:
                ate += 1
            if ate > x:
                out.append((x, y, ate - x))
            x = ate + 1
    return out
