"""Contas da câmera, sem imagem nem modelo: de quais pessoas é cada mesa e quem levantou a mão.

Uma pessoa é {'nariz','ombro_e','ombro_d','pulso_e','pulso_d','quadril_e','quadril_d': (x, y, certeza)}, com x e y de 0 a 1.
O y cresce para baixo.
"""
CERTEZA = 0.5


def dentro(ponto, zona):
    x, y, sim = ponto[0], ponto[1], False
    for (x1, y1), (x2, y2) in zip(zona, zona[1:] + zona[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            sim = not sim
    return sim


def lugar(p):
    """Meio do quadril; se a mesa esconde o quadril, meio dos ombros."""
    for a, b in (('quadril_e', 'quadril_d'), ('ombro_e', 'ombro_d')):
        if p[a][2] >= CERTEZA and p[b][2] >= CERTEZA:
            return (p[a][0] + p[b][0]) / 2, (p[a][1] + p[b][1]) / 2
    return None


def mao_levantada(p):
    """Pulso acima do nariz. Coçar o rosto ou beber deixa o pulso abaixo dele; o servidor ainda exige alguns segundos."""
    if p['nariz'][2] < CERTEZA:
        return False
    return any(p[k][2] >= CERTEZA and p[k][1] < p['nariz'][1] for k in ('pulso_e', 'pulso_d'))


def ler_mesa(mesa, zona, pessoas):
    daqui = [p for p in pessoas if (onde := lugar(p)) and dentro(onde, zona)]
    return {'mesa': mesa, 'pessoas': len(daqui), 'mao': any(mao_levantada(p) for p in daqui)}


def recorte(zona, folga=0.35):
    """Retângulo em volta da mesa, com folga para caber a cabeça e o braço levantado."""
    xs, ys = [p[0] for p in zona], [p[1] for p in zona]
    fx, fy = (max(xs) - min(xs)) * folga, (max(ys) - min(ys)) * folga
    return max(0, min(xs) - fx), max(0, min(ys) - 2 * fy), min(1, max(xs) + fx), min(1, max(ys) + fy)


def voltar(ponto, caixa):
    """Do recorte para a imagem inteira."""
    x1, y1, x2, y2 = caixa
    return x1 + ponto[0] * (x2 - x1), y1 + ponto[1] * (y2 - y1), ponto[2]
