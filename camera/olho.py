#!/usr/bin/env python3
"""Olho do salão: lê a câmera, conta pessoas por mesa e vê mão levantada. A imagem não é gravada nem enviada.

  python3 camera/olho.py foto  --fonte rtsp://... --saida salao.jpg     tira uma foto para marcar as mesas em /zonas
  python3 camera/olho.py olhar --fonte rtsp://... --servidor http://127.0.0.1:8090 --modelo pose_landmarker.task

O token vai em CAMERA_TOKEN (o mesmo do restaurante.json). Precisa de opencv-python e mediapipe, e do arquivo do modelo de pose.
Não reconhece rosto: só usa pontos do corpo, e descarta tudo a cada quadro.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parent))
import regras  # noqa: E402

PONTOS = {'nariz': 0, 'ombro_e': 11, 'ombro_d': 12, 'pulso_e': 15, 'pulso_d': 16, 'quadril_e': 23, 'quadril_d': 24}


def falar(servidor, rota, token, corpo=None):
    pedido = urllib.request.Request(servidor.rstrip('/') + rota, json.dumps(corpo).encode() if corpo is not None else None,
                                    {'X-Camera': token, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(pedido, timeout=5) as r:
        return json.load(r)


def carregar(modelo, pessoas):
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision
    pose = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(modelo)), num_poses=pessoas))

    def ver(rgb):
        achado = pose.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
        return [{nome: (c[i].x, c[i].y, c[i].visibility) for nome, i in PONTOS.items()} for c in achado.pose_landmarks]
    return ver


def ler_quadro(quadro, zonas, ver):
    """Olha um recorte por mesa: no salão inteiro as pessoas ficam pequenas demais para o detector."""
    import cv2
    alt, larg = quadro.shape[:2]
    leituras = []
    for mesa, zona in zonas.items():
        caixa = regras.recorte(zona)
        x1, y1, x2, y2 = int(caixa[0] * larg), int(caixa[1] * alt), int(caixa[2] * larg), int(caixa[3] * alt)
        rgb = cv2.cvtColor(quadro[y1:y2, x1:x2], cv2.COLOR_BGR2RGB)
        pessoas = [{k: regras.voltar(p, caixa) for k, p in pessoa.items()} for pessoa in ver(rgb)]
        leituras.append(regras.ler_mesa(mesa, zona, pessoas))
    return leituras


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='comando', required=True)
    f, o = sub.add_parser('foto'), sub.add_parser('olhar')
    for c in (f, o):
        c.add_argument('--fonte', required=True, help='endereço rtsp://, arquivo de vídeo ou número da webcam')
    f.add_argument('--saida', type=Path, required=True)
    o.add_argument('--servidor', default='http://127.0.0.1:8090')
    o.add_argument('--modelo', type=Path, required=True)
    o.add_argument('--intervalo', type=float, default=1.0, help='segundos entre leituras')
    a = p.parse_args()
    import cv2
    fonte = int(a.fonte) if a.fonte.isdigit() else a.fonte
    video = cv2.VideoCapture(fonte)
    if a.comando == 'foto':
        ok, quadro = video.read()
        if not ok:
            sys.exit('A câmera não respondeu.')
        cv2.imwrite(str(a.saida), quadro)
        return print(f'Foto em {a.saida}. Abra /zonas, marque as mesas e apague a foto.')
    token = os.environ.get('CAMERA_TOKEN') or sys.exit('Falta CAMERA_TOKEN.')
    dados = falar(a.servidor, '/api/camera/zonas', token)
    if not dados['mesas']:
        sys.exit('Nenhuma mesa marcada. Marque em /zonas antes.')
    ver = carregar(a.modelo, max(m['lugares'] for m in dados['nomes']) + 2)
    proxima = 0
    while True:
        if not video.grab():                     # descarta quadros velhos da fila e reabre se a câmera cair
            video.release()
            time.sleep(3)
            video = cv2.VideoCapture(fonte)
            continue
        if time.monotonic() < proxima:
            continue
        proxima = time.monotonic() + a.intervalo
        ok, quadro = video.retrieve()
        if not ok:
            continue
        try:
            falar(a.servidor, '/api/camera/leitura', token, {'mesas': ler_quadro(quadro, dados['mesas'], ver)})
        except (urllib.error.URLError, TimeoutError) as e:
            print(f'Servidor não respondeu: {e}', file=sys.stderr)


if __name__ == '__main__':
    main()
