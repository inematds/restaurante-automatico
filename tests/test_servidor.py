from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import threading
import urllib.error
import urllib.request

from src import pix, qr
from src.reservas import Reservas
from src.servidor import criar
from tests.apoio import Caso


def ligar(caso, servidor):
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    caso.addCleanup(servidor.server_close)
    caso.addCleanup(servidor.shutdown)
    return f'http://127.0.0.1:{servidor.server_port}'


def chamar(url, corpo=None, **cab):
    req = urllib.request.Request(url, data=None if corpo is None else json.dumps(corpo).encode() if not isinstance(corpo, bytes) else corpo,
                                 headers={k.replace('_', '-'): v for k, v in cab.items()})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, r.read().decode(), r.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(), e.headers


class Http(Caso):
    def setUp(self):
        super().setUp()
        self.url = ligar(self, criar(self.casa, '127.0.0.1', 0, segredo_pix='segredo'))

    def test_do_qr_da_porta_ate_a_saida(self):
        eq = {'X_Token': 'TROQUE-equipe'}
        porta = json.loads(chamar(self.url + '/api/porta', **eq)[1])['url'].split('p=')[1]
        a = json.loads(chamar(self.url + '/api/entrada', {'porta': porta, 'nome': 'Ana', 'pessoas': 2})[1])
        k = {'chave': a['chave']}
        self.assertEqual(chamar(self.url + '/api/pedir', {**k, 'itens': [{'prato': 'agua', 'qtd': 2}]})[0], 200)
        item = json.loads(chamar(self.url + '/api/cozinha', **eq)[1])['pedidos'][0]['itens'][0]['id']
        for esperado in ('preparando', 'pronto', 'entregue'):
            self.assertIn(esperado, chamar(self.url + '/api/equipe/avancar', {'item': item}, **eq)[1])
        p = json.loads(chamar(self.url + '/api/pix', k)[1])
        self.assertEqual(chamar(self.url + '/api/pix/aviso', {'txid': p['txid'], 'valor': p['valor']})[0], 401)
        self.assertEqual(chamar(self.url + '/api/pix/aviso', {'txid': p['txid'], 'valor': p['valor']}, X_Segredo='segredo')[0], 200)
        self.assertIn('encerrada', chamar(self.url + '/api/sair', k)[1])

    def test_portas_da_equipe(self):
        for rota in ('/api/salao', '/api/caixa', '/api/cozinha', '/api/porta', '/api/gestao'):
            self.assertEqual(chamar(self.url + rota)[0], 401, rota)
        self.assertEqual(chamar(self.url + '/api/gestao', X_Token='TROQUE-equipe')[0], 403)
        self.assertEqual(chamar(self.url + '/api/equipe/encerrar', {'estadia': 1})[0], 401)
        self.assertEqual(chamar(self.url + '/api/gestao/contar', {'insumo': 'file', 'contado': 1}, X_Token='TROQUE-equipe')[0], 403)
        s, _, cab = chamar(self.url + '/api/entrar', {'token': 'TROQUE-equipe'})
        self.assertIn('HttpOnly; SameSite=Strict', cab['Set-Cookie'])
        self.assertEqual(chamar(self.url + '/api/salao', Cookie=cab['Set-Cookie'].split(';')[0])[0], 200)

    def test_entrada_ruim_nao_derruba(self):
        self.assertEqual(chamar(self.url + '/api/pedir', b'{{')[0], 400)
        self.assertEqual(chamar(self.url + '/api/pedir', b'[]')[0], 400)
        self.assertEqual(chamar(self.url + '/api/pix/aviso', {'txid': [1]}, X_Segredo='segredo')[0], 422)
        a = self.entrar()['chave']
        self.assertEqual(chamar(self.url + '/api/pedir', {'chave': a, 'itens': [{'prato': ['agua'], 'qtd': 1}]})[0], 422)
        self.assertEqual(chamar(self.url + '/api/equipe/avancar', {'item': 10 ** 30}, X_Token='TROQUE-equipe')[0], 422)
        self.assertEqual(chamar(self.url + '/api/pedir', {'chave': a, 'itens': [{'prato': 'agua', 'qtd': 1}]})[0], 200)
        for rota in ('/static/../VERSION', '/static/%2e%2e/VERSION', '/nada', '/static/app.py'):
            self.assertEqual(chamar(self.url + rota)[0], 404, rota)

    def test_paginas(self):
        for rota in ('/', '/entrada', '/mesa', '/m/abc', '/entrar'):
            self.assertEqual(chamar(self.url + rota)[0], 200, rota)
        self.assertIn('Aqui não tem taxa de serviço', chamar(self.url + '/qrcodes', X_Token='TROQUE-gestao')[1])

    def test_dois_celulares_no_ultimo_prato(self):
        self.casa.contar('agua', 1)
        mesas = [self.entrar()['chave'] for _ in range(2)]
        saidas = []
        ts = [threading.Thread(target=lambda c=c: saidas.append(chamar(self.url + '/api/pedir', {'chave': c, 'itens': [{'prato': 'agua', 'qtd': 1}]})[0])) for c in mesas]
        [t.start() for t in ts], [t.join() for t in ts]
        self.assertEqual(sorted(saidas), [200, 409])


class ComReservas(Caso):
    def test_reserva_senta_na_mesa_dela_e_segura_a_dos_outros(self):
        chegadas = []
        base = {'status': 'confirmada', 'inicio': '2026-12-16T20:30', 'pessoas': 2}
        lista = [{**base, 'id': 7, 'telefone': '+5541999990001', 'mesas': ['m4']}, {**base, 'id': 8, 'telefone': '+5541999990002', 'mesas': ['m1']}]

        class Falso(BaseHTTPRequestHandler):
            def log_message(self, *_): pass
            def responder(self, d):
                b = json.dumps(d).encode()
                self.send_response(200); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
            def do_GET(self): self.responder({'reservas': lista})
            def do_POST(self): chegadas.append(self.path); self.responder({'status': 'chegou'})
        self.casa.reservas = Reservas(ligar(self, HTTPServer(('127.0.0.1', 0), Falso)), 'x')
        r = self.entrar(2, 'Rita', '(41) 99999-0001')
        self.assertEqual((r['mesa'], r['reserva'], chegadas), ('4', True, ['/api/reservas/7/chegada']))
        self.assertEqual(self.entrar(2)['mesa'], '2')                               # a 1 está prometida

    def test_reservas_fora_do_ar_nao_param_a_casa(self):
        self.casa.reservas = Reservas('http://127.0.0.1:9', 'x', espera=1)
        self.assertEqual(self.entrar(2)['tipo'], 'mesa')


class Codigos(Caso):
    def test_crc_do_pix(self):
        self.assertEqual(pix.crc16('123456789'), '29B1')
        c = pix.copia_e_cola('a@b.com', 'Cantina Ção', 'São Paulo', 5, 'AB1')
        self.assertIn('54040.05', c)
        self.assertIn('Cantina Cao', c)
        self.assertEqual(c[-4:], pix.crc16(c[:-4]))

    def test_qr_le_de_volta(self):
        try:
            import cv2
            import numpy
        except ImportError:
            self.skipTest('opencv não instalado: leitura do QR não conferida')
        for t in ('a', 'https://exemplo.com/entrada?p=0123456789', 'x' * 130, 'p' * 210):
            m = numpy.array([[0 if v else 255 for v in l] for l in qr.matriz(t)], numpy.uint8)
            m = cv2.resize(numpy.pad(m, 4, constant_values=255), None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST)
            self.assertEqual(cv2.QRCodeDetector().detectAndDecode(m)[0], t)
        self.assertRaises(ValueError, qr.matriz, 'x' * 300)
