import json
from pathlib import Path
import sys
import threading
import unittest
import urllib.error
import urllib.request

from src.servidor import criar
from tests.apoio import Caso

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'camera'))
import regras  # noqa: E402


class TesteAvisos(Caso):
    def ver(self, segundos, mesa='m1', pessoas=2, mao=False):
        """Uma leitura por segundo, do segundo 0 ao pedido."""
        for _ in range(segundos + 1):
            self.casa.leitura_camera([{'mesa': mesa, 'pessoas': pessoas, 'mao': mao}])
            self.passar(1 / 60)

    def avisos(self):
        return [(a['tipo'], a['texto'], a['grave']) for a in self.casa.painel()['avisos']]

    def test_passar_perto_nao_avisa_e_sentar_avisa_uma_vez(self):
        self.ver(10); self.ver(5, pessoas=0); self.ver(10)
        self.assertEqual(self.avisos(), [])
        self.ver(40)
        self.assertEqual(self.avisos(), [('chegou', 'Sentaram sem fazer a entrada: 2 pessoas', 1)])
        self.assertEqual(self.casa.um("SELECT status FROM mesas WHERE id='m1'")['status'], 'livre')   # avisa, não age

    def test_todos_sairam_com_conta_aberta(self):
        s = self.casa.abrir_pela_equipe('m1', 'Ana', 2)
        self.casa.pedir(s['chave'], [{'prato': 'agua', 'qtd': 2}])
        self.ver(20)
        self.assertEqual(self.avisos(), [])                       # já estavam na mesa
        self.ver(400, pessoas=1)
        self.assertEqual(self.avisos(), [])                       # um ainda ficou
        self.ver(290, pessoas=0)
        self.assertEqual(self.avisos(), [])
        self.ver(15, pessoas=0)
        self.assertEqual(self.avisos(), [('saiu', 'Todos saíram e a conta tem R$ 14,00 em aberto', 1)])
        self.ver(20)                                              # voltaram
        self.assertEqual([a[0] for a in self.avisos()], ['chegou'])

    def test_todos_sairam_com_conta_paga(self):
        s = self.casa.abrir_pela_equipe('m1', 'Ana', 2)
        self.casa.pedir(s['chave'], [{'prato': 'agua', 'qtd': 2}])
        self.pagar(s['chave'])
        self.ver(301, pessoas=0)
        self.assertEqual(self.avisos(), [('saiu', 'Todos saíram, nada a pagar: encerre no caixa', 0)])
        self.servir()
        self.casa.encerrar(s['chave'])
        self.casa.mesa_limpa('m1')
        self.assertEqual(self.avisos(), [])

    def test_mao_vira_chamado_e_so_repete_depois_de_baixar(self):
        self.casa.abrir_pela_equipe('m1', 'Ana', 2)
        self.ver(1, mao=True); self.ver(0)
        self.assertEqual(self.casa.salao()['chamados'], [])       # gesto rápido
        self.ver(5, mao=True)
        c = self.casa.salao()['chamados']
        self.assertEqual([x['motivo'] for x in c], ['Mão levantada (visto pela câmera)'])
        self.casa.atender(c[0]['id'])
        self.ver(5, mao=True)
        self.assertEqual(self.casa.salao()['chamados'], [])
        self.ver(1); self.ver(3, mao=True)
        self.assertEqual(len(self.casa.salao()['chamados']), 1)

    def test_mao_sem_estadia_avisa_o_gerente(self):
        self.ver(3, mao=True)
        self.assertEqual([a[0] for a in self.avisos()], ['chama'])

    def test_camera_cega_nao_conta_tempo(self):
        self.casa.abrir_pela_equipe('m1', 'Ana', 2)
        self.ver(5, pessoas=0)
        self.passar(30)
        self.assertEqual(self.casa.painel()['camera'], 'sem_sinal')
        self.ver(5, pessoas=0)
        self.assertEqual(self.avisos(), [])
        self.assertEqual(self.casa.painel()['camera'], 'ok')

    def test_troca_de_mesa_normal_nao_da_alarme(self):
        for vazio_antes_de_limpar in (30, 400):
            s = self.casa.abrir_pela_equipe('m1', 'Ana', 2)
            self.ver(60)
            self.casa.encerrar(s['chave'])
            self.ver(vazio_antes_de_limpar, pessoas=0)
            self.ver(40, pessoas=1)                              # alguém limpando
            self.assertEqual(self.avisos(), [])
            self.casa.mesa_limpa('m1')
            self.ver(8, pessoas=1); self.ver(400, pessoas=0)
            self.assertEqual(self.avisos(), [])

    def test_chegada_normal_some_sozinha(self):
        self.casa.leitura_camera([{'mesa': 'm1', 'pessoas': 0}])
        self.casa.abrir_pela_equipe('m1', 'Ana', 2)
        self.ver(20)
        self.assertEqual(self.avisos(), [('chegou', 'Chegaram à mesa: 2 pessoas', 0)])
        self.ver(300)
        self.assertEqual(self.avisos(), [])

    def test_detector_piscando(self):
        for _ in range(12):                                      # vê 2 s, perde 1 s: ainda assim percebe a chegada
            self.ver(1); self.ver(0, pessoas=0)
        self.assertEqual([a[0] for a in self.avisos()], ['chegou'])
        self.casa.abrir_pela_equipe('m1', 'Ana', 2)
        for _ in range(150):                                     # um quadro com gente a cada 3 s já impede o "todos saíram"
            self.ver(1, pessoas=0); self.ver(0)
        self.assertNotIn('saiu', [a[0] for a in self.avisos()])

    def test_leitura_errada(self):
        for ruim in (None, {}, [1], [{'mesa': 'm1'}], [{'mesa': 'm1', 'pessoas': -1}], [{'mesa': 'm1', 'pessoas': 1, 'mao': 'sim'}], [{'mesa': 3, 'pessoas': 1}]):
            self.erro('valor_invalido', self.casa.leitura_camera, ruim)
        self.erro('mesa_inexistente', self.casa.leitura_camera, [{'mesa': 'x', 'pessoas': 1}])

    def test_painel_etapas_e_atraso(self):
        s = self.casa.abrir_pela_equipe('m1', 'Ana', 2)
        self.casa.pedir(s['chave'], [{'prato': 'agua', 'qtd': 1}, {'prato': 'file-parm', 'qtd': 1}])
        agua, file = self.casa.todos('SELECT id,nome FROM itens ORDER BY id')
        for _ in range(3):
            self.casa.avancar(agua['id'])
        p = self.casa.painel()['pedidos'][0]
        self.assertEqual((p['etapa'], p['atrasado'], len(p['itens'])), ('novo', False, 2))   # vale o item mais atrás
        self.passar(23)
        self.assertTrue(self.casa.painel()['pedidos'][0]['atrasado'])
        self.casa.avancar(file['id']); self.casa.avancar(file['id'])
        p = self.casa.painel()['pedidos'][0]
        self.assertEqual((p['etapa'], p['atrasado']), ('pronto', False))
        self.passar(6)
        self.assertTrue(self.casa.painel()['pedidos'][0]['atrasado'])                        # pronto e parado
        self.casa.avancar(file['id'])
        d = self.casa.painel()
        self.assertEqual((d['pedidos'][0]['etapa'], d['numeros']['abertos']), ('entregue', 0))
        self.passar(61)
        self.assertEqual(self.casa.painel()['pedidos'], [])

    def test_zonas(self):
        z = {'m1': [[0, 0], [.5, 0], [.5, .5]]}
        self.casa.guardar_zonas(z)
        self.assertEqual(self.casa.ver_zonas()['mesas'], z)
        for ruim in ([], {'x': z['m1']}, {'m1': [[0, 0]]}, {'m1': [[0, 0], [2, 0], [0, 1]]}):
            self.erro('valor_invalido', self.casa.guardar_zonas, ruim)


class TesteAcesso(Caso):
    def test_cada_chave_so_abre_a_sua_parte(self):
        s = criar(self.casa, '127.0.0.1', 0)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        self.addCleanup(s.server_close); self.addCleanup(s.shutdown)

        def ir(rota, corpo=None, **cab):
            r = urllib.request.Request(f'http://127.0.0.1:{s.server_port}{rota}', json.dumps(corpo).encode() if corpo is not None else None,
                                       {k.replace('_', '-'): v for k, v in cab.items()})
            try:
                return urllib.request.urlopen(r).status
            except urllib.error.HTTPError as e:
                return e.code
        leitura = {'mesas': [{'mesa': 'm1', 'pessoas': 1}]}
        self.assertEqual(ir('/api/camera/leitura', leitura, X_Camera='TROQUE-camera'), 200)
        self.assertEqual(ir('/api/camera/leitura', leitura, X_Token='TROQUE-gestao'), 401)
        self.assertEqual(ir('/api/painel', X_Camera='TROQUE-camera'), 401)
        self.assertEqual(ir('/api/painel', X_Token='TROQUE-equipe'), 403)
        self.assertEqual(ir('/api/painel', X_Token='TROQUE-gestao'), 200)
        del self.casa.config['camera']
        self.assertEqual(ir('/api/camera/leitura', leitura, X_Camera=''), 401)
        self.assertEqual(self.casa.painel()['camera'], 'desligada')


def pessoa(x=.5, y=.5, pulso=.6, quadril=1.0):
    return {'nariz': (x, y - .3, 1), 'ombro_e': (x - .05, y - .2, 1), 'ombro_d': (x + .05, y - .2, 1), 'pulso_e': (x, y, 1),
            'pulso_d': (x, pulso, 1), 'quadril_e': (x - .03, y, quadril), 'quadril_d': (x + .03, y, quadril)}


class TesteRegras(unittest.TestCase):
    zona = [[.2, .2], [.8, .2], [.8, .8], [.2, .8]]

    def test_quem_e_da_mesa(self):
        ver = lambda *p: regras.ler_mesa('m1', self.zona, list(p))
        self.assertEqual(ver(), {'mesa': 'm1', 'pessoas': 0, 'mao': False})
        self.assertEqual(ver(pessoa(), pessoa(x=.95))['pessoas'], 1)
        self.assertEqual(ver(pessoa(quadril=.1))['pessoas'], 1)            # quadril escondido pela mesa
        self.assertTrue(ver(pessoa(pulso=.1))['mao'])
        self.assertFalse(ver(pessoa(pulso=.25))['mao'])                    # mão no queixo
        self.assertFalse(ver(pessoa(), pessoa(x=.95, pulso=.1))['mao'])    # mão do vizinho

    def test_recorte_vai_e_volta(self):
        c = regras.recorte(self.zona)
        self.assertTrue(all(0 <= v <= 1 for v in c))
        self.assertEqual(regras.voltar((0, 0, 1), c)[:2], c[:2])
        self.assertEqual(regras.voltar((1, 1, 1), c)[:2], c[2:])


class TesteOlho(unittest.TestCase):
    def test_recorta_cada_mesa_e_devolve_a_posicao(self):
        try:
            import cv2  # noqa: F401
            import numpy as np
        except ImportError:
            self.skipTest('sem opencv')
        import olho
        tamanhos = []

        def ver(rgb):                                # detector de mentira: sempre uma pessoa no meio do recorte, de mão levantada
            tamanhos.append(rgb.shape)
            return [pessoa(pulso=.05)]
        quadro = np.zeros((1080, 1920, 3), np.uint8)
        zonas = {'m1': [[0, 0], [.2, 0], [.2, .3], [0, .3]], 'm2': [[.4, .4], [.6, .4], [.6, .7], [.4, .7]]}
        self.assertEqual(olho.ler_quadro(quadro, zonas, ver), [{'mesa': m, 'pessoas': 1, 'mao': True} for m in zonas])
        self.assertTrue(all(0 < a <= 1080 and 0 < b <= 1920 for a, b, _ in tamanhos))
