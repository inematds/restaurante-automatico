"""Ligação opcional com o projeto reserva-restaurante (RESERVAS_URL e RESERVAS_TOKEN). Fora do ar, a casa continua sem ela."""
from datetime import datetime, timedelta
import json
import re
import sys
import urllib.request


class Reservas:
    def __init__(self, url, token, espera=3):
        self.url, self.token, self.espera = url.rstrip('/'), token, espera

    def _chamar(self, caminho, corpo=None):
        req = urllib.request.Request(self.url + caminho, headers={'X-Token': self.token, 'Content-Type': 'application/json'},
                                     data=None if corpo is None else json.dumps(corpo).encode())
        with urllib.request.urlopen(req, timeout=self.espera) as r:
            return json.load(r)

    def procurar(self, telefone, agora):
        """Devolve (reserva do telefone perto de agora, mesas prometidas a outros nas próximas 2 horas)."""
        try:
            lista = self._chamar(f'/api/reservas?data={agora.date().isoformat()}')['reservas']
        except (OSError, ValueError, KeyError) as erro:
            print(f'reservas fora do ar: {erro}', file=sys.stderr)
            return None, set()
        numero, minha, evitar = re.sub(r'\D', '', telefone)[-11:], None, set()
        for r in lista:
            if r['status'] not in ('reservada', 'confirmada'):
                continue
            inicio = datetime.fromisoformat(r['inicio'])
            if len(numero) >= 10 and re.sub(r'\D', '', r['telefone']).endswith(numero) and abs(inicio - agora) <= timedelta(minutes=60):
                if not minha:
                    minha = r
                    continue
            if agora - timedelta(minutes=30) <= inicio <= agora + timedelta(minutes=120):
                evitar.update(r['mesas'])
        return minha, evitar

    def chegou(self, reserva_id):
        try:
            self._chamar(f'/api/reservas/{reserva_id}/chegada', {'compareceu': True})
        except (OSError, ValueError) as erro:
            print(f'não consegui marcar a chegada na reserva: {erro}', file=sys.stderr)
