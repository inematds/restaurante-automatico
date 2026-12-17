"""Gera QR Code (modo byte, correção M, versões 1 a 10) em SVG, só com a biblioteca padrão."""

# versão: (bytes de correção por bloco, [tamanho de dados de cada bloco])
BLOCOS = {1: (10, [16]), 2: (16, [28]), 3: (26, [44]), 4: (18, [32] * 2), 5: (24, [43] * 2),
          6: (16, [27] * 4), 7: (18, [31] * 4), 8: (22, [38] * 2 + [39] * 2),
          9: (22, [36] * 3 + [37] * 2), 10: (26, [43] * 4 + [44])}
ALINHAMENTO = {1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34],
               7: [6, 22, 38], 8: [6, 24, 42], 9: [6, 26, 46], 10: [6, 28, 50]}
EXP, LOG = [0] * 512, [0] * 256
_x = 1
for _i in range(255):
    EXP[_i], LOG[_x] = _x, _i
    _x = (_x << 1) ^ (0x11D if _x & 0x80 else 0)
for _i in range(255, 512):
    EXP[_i] = EXP[_i - 255]


def _mul(a, b):
    return EXP[LOG[a] + LOG[b]] if a and b else 0


def _correcao(dados, n):
    gerador = [1]
    for i in range(n):
        novo = gerador + [0]
        for j, g in enumerate(gerador):
            novo[j + 1] ^= _mul(g, EXP[i])
        gerador = novo
    resto = list(dados) + [0] * n
    for i in range(len(dados)):
        fator = resto[i]
        for j, g in enumerate(gerador):
            resto[i + j] ^= _mul(g, fator)
    return resto[-n:]


def _bch(valor, gerador, bits):
    r = valor << bits
    while r.bit_length() > bits:
        r ^= gerador << (r.bit_length() - gerador.bit_length())
    return (valor << bits) | r


def _codigos(texto):
    dados = texto.encode('utf-8')
    for versao, (ec, blocos) in BLOCOS.items():
        conta = 16 if versao >= 10 else 8
        if 4 + conta + 8 * len(dados) <= 8 * sum(blocos):
            break
    else:
        raise ValueError('texto longo demais para o QR Code')
    bits = '0100' + format(len(dados), f'0{conta}b') + ''.join(format(b, '08b') for b in dados)
    total = sum(blocos)
    bits += '0' * min(4, total * 8 - len(bits))
    bits += '0' * (-len(bits) % 8)
    saida = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    while len(saida) < total:
        saida.append(0xEC)
        if len(saida) < total:
            saida.append(0x11)
    partes, pos = [], 0
    for tamanho in blocos:
        partes.append(saida[pos:pos + tamanho])
        pos += tamanho
    ecs = [_correcao(p, ec) for p in partes]
    final = [p[i] for i in range(max(blocos)) for p in partes if i < len(p)]
    final += [e[i] for i in range(ec) for e in ecs]
    return versao, final


MASCARAS = [lambda l, c: (l + c) % 2 == 0, lambda l, c: l % 2 == 0, lambda l, c: c % 3 == 0,
            lambda l, c: (l + c) % 3 == 0, lambda l, c: (l // 2 + c // 3) % 2 == 0,
            lambda l, c: l * c % 2 + l * c % 3 == 0, lambda l, c: (l * c % 2 + l * c % 3) % 2 == 0,
            lambda l, c: ((l + c) % 2 + l * c % 3) % 2 == 0]


def _penalidade(m):
    n, p = len(m), 0
    for linhas in (m, list(zip(*m))):
        for linha in linhas:
            seq, atual = 0, None
            for v in linha:
                if v == atual:
                    seq += 1
                else:
                    p += seq - 2 if seq >= 5 else 0
                    seq, atual = 1, v
            p += seq - 2 if seq >= 5 else 0
            s = ''.join('1' if v else '0' for v in linha)
            p += 40 * sum(s[i:i + 11] in ('10111010000', '00001011101') for i in range(n - 10))
    p += 3 * sum(m[l][c] == m[l][c + 1] == m[l + 1][c] == m[l + 1][c + 1] for l in range(n - 1) for c in range(n - 1))
    escuros = sum(map(sum, m)) * 100 / (n * n)
    return p + 10 * int(abs(escuros - 50) / 5)


def matriz(texto):
    versao, codigos = _codigos(texto)
    n = 17 + 4 * versao
    m = [[None] * n for _ in range(n)]

    def localizador(l0, c0):
        for l in range(-1, 8):
            for c in range(-1, 8):
                if 0 <= l0 + l < n and 0 <= c0 + c < n:
                    dentro = 0 <= l <= 6 and 0 <= c <= 6
                    m[l0 + l][c0 + c] = dentro and (l in (0, 6) or c in (0, 6) or (2 <= l <= 4 and 2 <= c <= 4))
    localizador(0, 0), localizador(0, n - 7), localizador(n - 7, 0)
    for l in ALINHAMENTO[versao]:
        for c in ALINHAMENTO[versao]:
            if m[l][c] is None:
                for dl in range(-2, 3):
                    for dc in range(-2, 3):
                        m[l + dl][c + dc] = max(abs(dl), abs(dc)) != 1
    for i in range(8, n - 8):
        if m[6][i] is None:
            m[6][i] = i % 2 == 0
        if m[i][6] is None:
            m[i][6] = i % 2 == 0
    formato = [(8, i) for i in (0, 1, 2, 3, 4, 5, 7, 8)] + [(i, 8) for i in (7, 5, 4, 3, 2, 1, 0)]
    copia = [(n - 1 - i, 8) for i in range(7)] + [(8, n - 8 + i) for i in range(8)]
    for l, c in formato + copia:
        m[l][c] = False
    m[n - 8][8] = True
    if versao >= 7:
        info = _bch(versao, 0x1F25, 12)
        for i in range(18):
            bit = bool(info >> i & 1)
            m[i // 3][n - 11 + i % 3] = m[n - 11 + i % 3][i // 3] = bit
    livres, sobe = [], True
    coluna = n - 1
    while coluna > 0:
        if coluna == 6:
            coluna -= 1
        for l in (range(n - 1, -1, -1) if sobe else range(n)):
            for c in (coluna, coluna - 1):
                if m[l][c] is None:
                    livres.append((l, c))
        sobe, coluna = not sobe, coluna - 2
    bits = [bool(b >> i & 1) for b in codigos for i in range(7, -1, -1)]
    bits += [False] * (len(livres) - len(bits))
    melhor = None
    for indice, mascara in enumerate(MASCARAS):
        t = [linha[:] for linha in m]
        for (l, c), bit in zip(livres, bits):
            t[l][c] = bit ^ mascara(l, c)
        fmt = _bch(indice, 0x537, 10) ^ 0x5412   # nível M = 00
        for i in range(15):
            bit = bool(fmt >> (14 - i) & 1)
            for l, c in (formato[i], copia[i]):
                t[l][c] = bit
        nota = _penalidade(t)
        if melhor is None or nota < melhor[0]:
            melhor = (nota, t)
    return melhor[1]


def svg(texto, borda=4):
    m = matriz(texto)
    lado = len(m) + 2 * borda
    caminho = ''.join(f'M{c + borda} {l + borda}h1v1h-1z' for l, linha in enumerate(m) for c, v in enumerate(linha) if v)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {lado} {lado}" shape-rendering="crispEdges" role="img" '
            f'aria-label="QR Code"><rect width="{lado}" height="{lado}" fill="#fff"/><path d="{caminho}" fill="#000"/></svg>')
