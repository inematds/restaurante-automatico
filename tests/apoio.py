from datetime import datetime, timedelta
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from src.base import Erro, Restaurante

RAIZ = Path(__file__).resolve().parent.parent


class Caso(unittest.TestCase):
    ajuste = {}

    def setUp(self):
        self.pasta = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.pasta)
        c = json.loads((RAIZ / 'exemplos/restaurante.json').read_text('utf-8'))
        c['atendimento'].update(self.ajuste)
        (self.pasta / 'restaurante.json').write_text(json.dumps(c), 'utf-8')
        self.relogio = datetime(2026, 12, 16, 20, 0)
        self.casa = Restaurante(self.pasta, relogio=lambda: self.relogio)
        self.addCleanup(self.casa.fechar)

    def passar(self, minutos):
        self.relogio += timedelta(minutes=minutos)

    def erro(self, codigo, f, *a, **k):
        with self.assertRaises(Erro) as c:
            f(*a, **k)
        self.assertEqual(c.exception.codigo, codigo)
        return c.exception

    def entrar(self, pessoas=2, nome='Ana', telefone=''):
        return self.casa.entrar(self.casa.chave_porta(), nome, pessoas, telefone)

    def estoque(self, insumo):
        return self.casa.um('SELECT estoque FROM insumos WHERE id=?', insumo)['estoque']

    def servir(self):
        for i in self.casa.todos("SELECT id,status FROM itens WHERE status NOT IN ('entregue','cancelado')"):
            while self.casa.avancar(i['id'])['status'] != 'entregue':
                pass

    def pagar(self, chave):
        p = self.casa.gerar_pix(chave)
        self.casa.confirmar_pix(p['txid'], p['valor'])
        return p
