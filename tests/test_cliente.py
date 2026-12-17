from tests.apoio import Caso


class Entrada(Caso):
    def test_menor_mesa_que_serve(self):
        self.assertEqual(self.entrar(2)['mesa'], '1')
        self.assertEqual(self.entrar(3)['mesa'], '3')
        self.assertEqual(self.entrar(5)['mesa'], '5')

    def test_qr_da_porta_vence(self):
        velho = self.casa.chave_porta()
        self.passar(9)
        self.casa.entrar(velho, 'Ana', 2)
        self.passar(20)
        self.erro('porta_vencida', self.casa.entrar, velho, 'Ana', 2)
        self.erro('porta_vencida', self.casa.entrar, None, 'Ana', 2)
        self.erro('porta_vencida', self.casa.entrar, 'ção', 'Ana', 2)

    def test_grupo_maior_que_a_maior_mesa_vai_para_gente(self):
        self.erro('grupo_grande', self.entrar, 7)

    def test_fila_chama_sozinha_quando_a_mesa_fica_limpa(self):
        a = self.entrar(6)
        f = self.entrar(6, 'Beto')
        self.assertEqual(f['tipo'], 'fila')
        self.assertEqual(self.casa.ver_fila(f['chave'])['status'], 'aguardando')
        self.casa.encerrar(a['chave'])
        self.assertEqual(self.casa.ver_fila(f['chave'])['status'], 'aguardando')   # ainda suja
        self.casa.mesa_limpa('m5')
        self.assertEqual(self.casa.ver_fila(f['chave'])['mesa'], '5')
        self.assertEqual(self.entrar(6, 'Caio')['tipo'], 'fila')                   # não fura
        self.assertEqual(self.casa.responder_fila(f['chave'], True)['mesa'], '5')

    def test_quem_nao_vem_perde_a_vez(self):
        a = self.entrar(6)
        f, g = self.entrar(6, 'Beto'), self.entrar(6, 'Caio')
        self.casa.encerrar(a['chave'])
        self.casa.mesa_limpa('m5')
        self.passar(11)
        self.assertEqual(self.casa.ver_fila(g['chave'])['status'], 'chamada')
        self.erro('mesa_nao_liberada', self.casa.responder_fila, f['chave'], True)

    def test_desistir_passa_a_vez(self):
        a = self.entrar(6)
        f, g = self.entrar(6, 'Beto'), self.entrar(6, 'Caio')
        self.casa.encerrar(a['chave'])
        self.casa.mesa_limpa('m5')
        self.casa.responder_fila(f['chave'], False)
        self.assertEqual(self.casa.ver_fila(g['chave'])['status'], 'chamada')

    def test_codigo_da_mesa(self):
        a = self.entrar(2)
        token = self.casa.um("SELECT token FROM mesas WHERE id='m1'")['token']
        self.assertEqual(self.casa.sentar_na_mesa(token, a['codigo'])['chave'], a['chave'])
        for _ in range(5):
            self.erro('codigo_errado', self.casa.sentar_na_mesa, token, '0000')
        self.erro('muitas_tentativas', self.casa.sentar_na_mesa, token, a['codigo'])
        self.passar(11)
        self.casa.sentar_na_mesa(token, a['codigo'])
        livre = self.casa.um("SELECT token FROM mesas WHERE id='m2'")['token']
        self.erro('mesa_fechada', self.casa.sentar_na_mesa, livre, '1234')


class Pedido(Caso):
    def test_pedido_vai_para_a_cozinha_e_baixa_o_estoque(self):
        a = self.entrar()
        antes = self.estoque('file')
        self.casa.pedir(a['chave'], [{'prato': 'file-parm', 'qtd': 2, 'obs': 'sem queijo'}, {'prato': 'limonada', 'qtd': 1}])
        self.assertEqual(self.estoque('file'), antes - 400)
        self.assertEqual(len(self.casa.cozinha('quente')['pedidos'][0]['itens']), 1)
        self.assertEqual(len(self.casa.cozinha()['pedidos'][0]['itens']), 2)

    def test_acabou_nao_vende_e_desfaz_tudo(self):
        a = self.entrar()
        agua = self.estoque('agua')
        e = self.erro('esgotado', self.casa.pedir, a['chave'], [{'prato': 'agua', 'qtd': 1}, {'prato': 'file-parm', 'qtd': 31}])
        self.assertEqual(e.extra['prato'], 'Filé à parmegiana')
        self.assertEqual(self.estoque('agua'), agua)
        self.casa.contar('file', 100)
        self.assertEqual({p['id']: p['disponivel'] for p in self.casa.cardapio()}['file-parm'], 0)

    def test_desistir_so_antes_de_comecar(self):
        a, b = self.entrar(), self.entrar()
        antes = self.estoque('agua')
        self.casa.pedir(a['chave'], [{'prato': 'agua', 'qtd': 2}, {'prato': 'agua', 'qtd': 1}])
        self.erro('item_inexistente', self.casa.cancelar_item, 1, b['chave'])      # item de outra mesa
        self.casa.cancelar_item(1, a['chave'])
        self.assertEqual(self.estoque('agua'), antes - 1)
        self.casa.avancar(2)
        self.erro('cozinha_ja_comecou', self.casa.cancelar_item, 2, a['chave'])

    def test_entrada_ruim(self):
        a = self.entrar()
        for itens in ([], None, [{'prato': 'agua', 'qtd': 0}], [{'prato': 'agua', 'qtd': True}], [{'prato': 'agua', 'qtd': 1.5}], ['x']):
            with self.assertRaises(Exception) as c:
                self.casa.pedir(a['chave'], itens)
            self.assertEqual(c.exception.status, 422)

    def test_chamar_gente_nao_repete(self):
        a = self.entrar()
        for _ in range(3):
            self.casa.chamar(a['chave'], 'Cardápio de papel')
        self.assertEqual(len(self.casa.salao()['chamados']), 1)


class Conta(Caso):
    def test_padrao_sem_taxa_e_sem_desconto_com_cupom_na_volta(self):
        a = self.entrar()
        self.casa.pedir(a['chave'], [{'prato': 'file-parm', 'qtd': 1}])
        c = self.casa.ver_mesa(a['chave'])['conta']
        self.assertEqual((c['total'], c['taxa'], c['desconto_qr']), (7900, 0, 0))
        self.erro('conta_em_aberto', self.casa.encerrar, a['chave'])
        self.pagar(a['chave'])
        self.erro('pedido_em_andamento', self.casa.encerrar, a['chave'])
        self.servir()
        cupom = self.casa.encerrar(a['chave'])['cupom']
        self.assertEqual(self.casa.um('SELECT valor FROM cupons')['valor'], 395)
        b = self.entrar()
        self.casa.pedir(b['chave'], [{'prato': 'agua', 'qtd': 1}])
        self.assertEqual(self.casa.usar_cupom(b['chave'], cupom.lower())['conta']['falta'], 305)
        d = self.entrar()
        self.erro('cupom_invalido', self.casa.usar_cupom, d['chave'], cupom)       # só uma vez

    def test_dividir_com_pix_e_aviso_repetido(self):
        a = self.entrar()
        self.casa.pedir(a['chave'], [{'prato': 'mousse', 'qtd': 1}])
        p, q = self.casa.gerar_pix(a['chave'], 1200), self.casa.gerar_pix(a['chave'], 1200)
        self.assertNotEqual(p['txid'], q['txid'])
        for _ in range(3):
            self.casa.confirmar_pix(p['txid'], 1200)
        self.assertEqual(self.casa.ver_mesa(a['chave'])['conta']['falta'], 1200)
        self.erro('valor_diferente', self.casa.confirmar_pix, q['txid'], 1)
        self.casa.confirmar_pix(q['txid'], 1200)
        self.assertEqual(self.casa.ver_mesa(a['chave'])['conta']['falta'], 0)

    def test_dinheiro_a_mais_aparece_para_devolver(self):
        a = self.entrar()
        self.casa.pedir(a['chave'], [{'prato': 'agua', 'qtd': 1}])
        p, q = self.casa.gerar_pix(a['chave']), self.casa.gerar_pix(a['chave'])
        self.casa.confirmar_pix(p['txid'], 700)
        self.casa.confirmar_pix(q['txid'], 700)
        self.servir()
        self.erro('tem_valor_a_devolver', self.casa.encerrar, a['chave'])
        self.casa.devolver(estadia_id=a['estadia'])
        self.casa.encerrar(a['chave'])

    def test_pix_depois_de_fechar(self):
        a = self.entrar()
        self.casa.pedir(a['chave'], [{'prato': 'agua', 'qtd': 1}])
        p = self.casa.gerar_pix(a['chave'])
        self.casa.receber(a['estadia'], 700, 'dinheiro')
        self.servir()
        self.casa.encerrar(a['chave'])
        self.assertEqual(self.casa.confirmar_pix(p['txid'], 700)['status'], 'devolver')
        self.assertEqual(len(self.casa.caixa()['devolver']), 1)
        self.casa.devolver(p['txid'])
        self.assertEqual(self.casa.caixa()['devolver'], [])


class DezPorCento(Caso):
    ajuste = {'desconto_qr_pct': 10, 'taxa_servico_pct': 10}

    def test_desconto_so_no_celular_e_taxa_so_no_garcom(self):
        a = self.entrar()
        self.casa.pedir(a['chave'], [{'prato': 'file-parm', 'qtd': 1}])
        self.casa.pedir(None, [{'prato': 'limonada', 'qtd': 1}], 'equipe', a['estadia'])
        c = self.casa.ver_mesa(a['chave'])['conta']
        self.assertEqual((c['desconto_qr'], c['taxa'], c['total']), (790, 140, 8650))
        self.assertEqual(self.casa.tirar_taxa(a['chave'], False)['conta']['total'], 8510)   # o cliente pode recusar
