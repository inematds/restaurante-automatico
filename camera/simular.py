#!/usr/bin/env python3
"""Câmera de mentira, para ver os avisos sem câmera nem modelo.

  CAMERA_TOKEN=... python3 camera/simular.py http://127.0.0.1:8090 m2:2 m3:0 m5:4:mao --segundos 20
Cada parte é mesa:pessoas, com :mao para a mão levantada. Repete a leitura a cada meio segundo.
"""
import argparse
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from olho import falar  # noqa: E402

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument('servidor')
p.add_argument('cena', nargs='+')
p.add_argument('--segundos', type=float, default=20)
a = p.parse_args()
partes = [c.split(':') for c in a.cena]
leitura = [{'mesa': c[0], 'pessoas': int(c[1]), 'mao': c[2:] == ['mao']} for c in partes]
fim = time.monotonic() + a.segundos
while time.monotonic() < fim:
    falar(a.servidor, '/api/camera/leitura', os.environ['CAMERA_TOKEN'], {'mesas': leitura})
    time.sleep(0.5)
