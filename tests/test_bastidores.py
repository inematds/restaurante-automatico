import json

from src.base import Restaurante
from tests.apoio import Caso

CHAVE = '4126121111111100011155001000000123100000123' + '0'


def nota(chave=CHAVE, itens=(('F1', 'FILE MIGNON', 'KG', 4, 320),), dup=(('001', '2026-12-30', 160), ('002', '2027-01-15', 160)), total=320):
    det = ''.join(f'<det nItem="{n}"><prod><cProd>{c}</cProd><xProd>{x}</xProd><uCom>{u}</uCom><qCom>{q}</qCom><vProd>{v}</vProd></prod></det>'
                  for n, (c, x, u, q, v) in enumerate(itens, 1))
    cobr = ''.join(f'<dup><nDup>{n}</nDup><dVenc>{d}</dVenc><vDup>{v}</vDup></dup>' for n, d, v in dup)
    return ('<?xml version="1.0" encoding="UTF-8"?><nfeProc xmlns="http://www.portalfiscal.inf.br/nfe"><NFe>'
            f'<infNFe Id="NFe{chave}"><ide><dhEmi>2026-12-16T10:00:00-03:00</dhEmi></ide><emit><CNPJ>11111111000111</CNPJ><xNome>Açougue</xNome></emit>'
            f'{det}<total><ICMSTot><vNF>{total}</vNF></ICMSTot></total><cobr>{cobr}</cobr></infNFe></NFe></nfeProc>')


LIGA = [{'codigo': 'F1', 'insumo': 'file', 'fator': 1000}]


class Estoque(Caso):
    def test_nota_soma_estoque_custo_medio_e_contas(self):
        e = self.erro('falta_ligar_itens', self.casa.entrada_nota, nota())
        self.assertEqual(e.extra['itens'][0]['codigo'], 'F1')
        self.assertEqual(self.estoque('file'), 6000)
        self.casa.entrada_nota(nota(), LIGA)
        self.assertEqual(self.estoque('file'), 10000)
        # 6 kg a R$ 72 + 4 kg a R$ 80 = R$ 75,20 o quilo
        self.assertAlmostEqual(self.casa.um("SELECT custo FROM insumos WHERE id='file'")['custo'] * 1000, 7520)
        self.assertEqual([c['valor'] for c in self.casa.gestao()['contas_a_pagar']], [16000, 16000])
        self.erro('nota_ja_lancada', self.casa.entrada_nota, nota())
        self.casa.entrada_nota(nota(CHAVE[:-1] + '9'))                              # segunda nota: já sabe ligar
        self.assertEqual(self.estoque('file'), 14000)

    def test_xml_ruim(self):
        for ruim in ('', None, '<a/>', '<!DOCTYPE a [<!ENTITY b "c">]><a>&b;</a>', nota(itens=()), nota(total=-1), nota('1' * 43),
                     nota().replace('<qCom>4<', '<qCom>nan<'), nota().replace('<vNF>320<', '<vNF>inf<')):
            with self.subTest(str(ruim)[:40]):
                self.erro('xml_invalido', self.casa.entrada_nota, ruim, LIGA)
        self.assertEqual(self.estoque('file'), 6000)

    def test_compras_agrupa_por_fornecedor(self):
        self.assertEqual(self.casa.compras(), [])
        self.casa.contar('limao', 20)
        self.casa.contar('folhas', 500)
        c, = self.casa.compras()
        self.assertEqual(c['fornecedor'], 'Hortifruti do Vale')
        self.assertIn('Mix de folhas: 2 kg', c['mensagem'])
        self.assertIn('Limão: 80 un', c['mensagem'])

    def test_contagem_mostra_o_furo(self):
        self.assertEqual(self.casa.contar('queijo', 1900), {'diferenca': -100, 'valor': -890})
        self.casa.perda('queijo', 100, 'venceu')
        g = self.casa.gestao()
        self.assertEqual((g['furo_contagem'], g['perdas']), (890, 890))
        self.erro('maior_que_o_estoque', self.casa.perda, 'queijo', 99999, 'x')

    def test_religar_nao_zera_estoque(self):
        from src.base import Restaurante
        self.casa.contar('file', 1234)
        outra = Restaurante(self.pasta, relogio=lambda: self.relogio)
        self.assertEqual(outra.um("SELECT estoque FROM insumos WHERE id='file'")['estoque'], 1234)
        outra.fechar()


class Resultado(Caso):
    def test_o_que_sai_do_cadastro_sai_da_casa(self):
        s = self.casa.abrir_pela_equipe('m1', 'Ana', 2)
        arq = self.pasta / 'restaurante.json'
        c = json.loads(arq.read_text('utf-8'))
        c['mesas'], c['pratos'] = c['mesas'][1:2], c['pratos'][-1:]
        c['insumos'] = [i for i in c['insumos'] if i['id'] == 'agua']
        arq.write_text(json.dumps(c), 'utf-8')
        religar = lambda: Restaurante(self.pasta, relogio=lambda: self.relogio)
        aberta = religar()
        self.assertEqual(len(aberta.salao()['mesas']), 7)          # com mesa aberta, nada some
        aberta.encerrar(s['chave'])
        aberta.fechar()
        nova = religar()
        self.addCleanup(nova.fechar)
        self.assertEqual([m['id'] for m in nova.salao()['mesas']], ['m2'])
        self.assertEqual([p['id'] for p in nova.cardapio()], ['agua'])
        self.assertEqual([i['id'] for i in nova.gestao()['insumos']], ['agua'])
        self.assertEqual(nova.gestao()['contas'], 1)               # a história do dia fica

    def test_nota_de_insumo_que_saiu_do_cadastro(self):
        self.casa.entrada_nota(nota(), LIGA)
        arq = self.pasta / 'restaurante.json'
        c = json.loads(arq.read_text('utf-8'))
        c['insumos'] = [i for i in c['insumos'] if i['id'] != 'file']
        arq.write_text(json.dumps(c), 'utf-8')
        with self.assertRaisesRegex(ValueError, 'file'):            # um prato ainda usa o filé
            Restaurante(self.pasta)
        c['pratos'] = [p for p in c['pratos'] if 'file' not in p['ficha']]
        arq.write_text(json.dumps(c), 'utf-8')
        nova = Restaurante(self.pasta, relogio=lambda: self.relogio)
        self.addCleanup(nova.fechar)
        self.erro('falta_ligar_itens', nova.entrada_nota, nota(CHAVE[:-1] + '9'))   # volta a perguntar

    def test_fechamento_do_dia(self):
        a = self.entrar()
        self.casa.pedir(a['chave'], [{'prato': 'frango-limao', 'qtd': 1}])
        self.passar(15)
        self.servir()
        self.pagar(a['chave'])
        self.casa.encerrar(a['chave'])
        g = self.casa.gestao()
        # 220 g frango (4,62) + 120 g arroz (0,744) + 40 g folhas (1,28) + 1 limão (0,60) = 7,244
        self.assertEqual((g['receita'], g['cmv'], g['margem'], g['preparo_medio_min']), (5400, 724, 4676, 15))
        self.assertEqual(self.casa.caixa()['fiscal'][0]['valor'], 5400)
        self.casa.nota_emitida(a['estadia'], '123')
        self.assertEqual(self.casa.caixa()['fiscal'], [])

    def test_simulacao_dos_dez_por_cento(self):
        s = self.casa.simular(10000)['casos']
        self.assertEqual([c['cliente_paga'] for c in s], [11000, 10000, 9000])
        self.assertEqual([c['casa_recebe'] for c in s], [10000, 10000, 9000])
        self.assertEqual(s[1]['sobra'] - s[2]['sobra'], 1000)

    def test_conta_a_pagar(self):
        i = self.casa.nova_conta('Luz', 1000, '2026-12-01')['id']
        self.assertTrue(self.casa.gestao()['contas_a_pagar'][0]['atrasada'])
        self.casa.pagar_conta(i)
        self.erro('conta_inexistente', self.casa.pagar_conta, i)
        self.erro('valor_invalido', self.casa.nova_conta, 'Luz', 1000, '31/12')
