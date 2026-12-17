"""O que o gerente acompanha ao vivo: avisos da câmera e painel de pedidos.

A câmera só informa {mesa, pessoas, mao}; nenhuma imagem chega aqui. Ela avisa, nunca age: não abre mesa, não fecha conta.
"""
from datetime import timedelta
import json

PADRAO = {'chegou_seg': 15, 'vazia_min': 5, 'mao_seg': 2, 'sem_sinal_seg': 30}
MAO = 'Mão levantada (visto pela câmera)'
PISCADA = timedelta(seconds=3)    # o detector perde a pessoa por um instante; na chegada isso não zera a contagem
CHEGADA_VISIVEL = 5        # minutos que a chegada normal fica no painel
ESPERA_PRONTO = 5          # minutos com o prato pronto parado antes de marcar atraso


def reais(centavos):
    return f'R$ {centavos / 100:,.2f}'.replace(',', '_').replace('.', ',').replace('_', '.')


class AoVivo:
    def _cam(self, chave):
        return self.config.get('camera', {}).get(chave, PADRAO[chave])

    # ---------- câmera ----------
    def leitura_camera(self, mesas):
        """Uma leitura por segundo, mais ou menos. Mesa que a câmera não enxergou simplesmente não vem na lista."""
        from .base import Erro, inteiro
        if not isinstance(mesas, list) or len(mesas) > 200:
            raise Erro(422, 'valor_invalido', campo='mesas')
        limpas = []
        for m in mesas:
            if not isinstance(m, dict) or not isinstance(m.get('mesa'), str) or not isinstance(m.get('mao', False), bool):
                raise Erro(422, 'valor_invalido', campo='mesas')
            limpas.append((m['mesa'], inteiro(m.get('pessoas'), 0, 99, 'pessoas'), m.get('mao', False)))
        with self.tx():
            agora = self.agora()
            self.ultimo_olhar = agora
            for mesa_id, pessoas, mao in limpas:
                mesa = self.um('SELECT * FROM mesas WHERE id=?', mesa_id)
                if not mesa:
                    raise Erro(404, 'mesa_inexistente', mesa=mesa_id)
                self._olhar_mesa(mesa, pessoas, mao, agora)
        return {'ok': True}

    def _olhar_mesa(self, mesa, pessoas, mao, agora):
        # ao ligar o sistema, vale o que ele já sabe da mesa: assim não dispara "chegou" para quem já estava sentado
        o = self.olhar.setdefault(mesa['id'], {'gente': mesa['status'] == 'ocupada', 'mudou': None, 'mao': None, 'avisou_mao': False, 'visto': agora})
        if agora - o['visto'] > timedelta(seconds=self._cam('sem_sinal_seg')):
            o['mudou'] = o['mao'] = None               # ficou sem ver: o tempo cego não conta
        o['visto'], o['pessoas'] = agora, pessoas
        tem = pessoas > 0
        if tem == o['gente']:
            if o['gente'] or not o['mudou'] or agora - o['diferente'] > PISCADA:
                o['mudou'] = None
        else:
            o['mudou'], o['diferente'] = o['mudou'] or agora, agora
            espera = timedelta(seconds=self._cam('chegou_seg')) if tem else timedelta(minutes=self._cam('vazia_min'))
            if agora - o['mudou'] >= espera:
                o['gente'], o['mudou'] = tem, None
                self._chegou(mesa, pessoas) if tem else self._sairam(mesa)
        if not mao:
            o['mao'], o['avisou_mao'] = None, False
            return
        o['mao'] = o['mao'] or agora
        if not o['avisou_mao'] and agora - o['mao'] >= timedelta(seconds=self._cam('mao_seg')):
            o['avisou_mao'] = True                     # só avisa de novo depois que a mão baixar
            self._mao(mesa)

    def _estadia_da_mesa(self, mesa_id):
        return self.um('SELECT * FROM estadias WHERE mesa_id=? AND fechada_em IS NULL', mesa_id)

    def _avisar(self, mesa_id, tipo, texto, grave=False):
        if not self.um('SELECT id FROM avisos WHERE mesa_id=? AND tipo=? AND resolvido_em IS NULL', mesa_id, tipo):
            self.exe('INSERT INTO avisos(mesa_id,tipo,texto,grave,criado_em) VALUES(?,?,?,?,?)', mesa_id, tipo, texto, int(grave), self.hora())

    def _baixar_avisos(self, mesa_id, *tipos):
        for t in tipos or ('chegou', 'saiu', 'chama'):
            self.exe('UPDATE avisos SET resolvido_em=? WHERE mesa_id=? AND tipo=? AND resolvido_em IS NULL', self.hora(), mesa_id, t)

    def _chegou(self, mesa, pessoas):
        if mesa['status'] == 'limpeza':                # quase sempre é quem veio limpar; a câmera não distingue equipe de cliente
            return
        self._baixar_avisos(mesa['id'], 'saiu')        # voltaram: o aviso de mesa vazia perde o sentido
        n = f'{pessoas} pessoa' + ('s' if pessoas > 1 else '')
        texto, grave = {
            'ocupada': (f'Chegaram à mesa: {n}', False),
            'livre': (f'Sentaram sem fazer a entrada: {n}', True),
            'chamando': (f'Sentaram em mesa guardada para a fila: {n}', True)}[mesa['status']]
        self._avisar(mesa['id'], 'chegou', texto, grave)

    def _sairam(self, mesa):
        self._baixar_avisos(mesa['id'], 'chegou', 'chama')
        e = self._estadia_da_mesa(mesa['id'])
        falta = self.conta(e)['falta'] if e else 0
        if falta:
            self._avisar(mesa['id'], 'saiu', f'Todos saíram e a conta tem {reais(falta)} em aberto', True)
        elif e:
            self._avisar(mesa['id'], 'saiu', 'Todos saíram, nada a pagar: encerre no caixa')

    def _mao(self, mesa):
        e = self._estadia_da_mesa(mesa['id'])
        if e:                                          # entra na mesma lista de chamados que a equipe já atende no Salão
            self.chamar(e['chave'], MAO)
        else:
            self._avisar(mesa['id'], 'chama', 'Mão levantada em mesa sem entrada', True)

    def _recomecar_olhar(self, mesa_id):
        """Mesa liberada: o que a câmera sabia era do grupo anterior. Se houver gente agora, conta de novo."""
        self.olhar.pop(mesa_id, None)
        self._baixar_avisos(mesa_id)

    def resolver_aviso(self, aviso_id):
        from .base import Erro
        with self.tx():
            if not self.exe('UPDATE avisos SET resolvido_em=? WHERE id=? AND resolvido_em IS NULL', self.hora(), aviso_id).rowcount:
                raise Erro(404, 'aviso_inexistente')
        return {'ok': True}

    # ---------- onde fica cada mesa na imagem ----------
    def ver_zonas(self):
        arq = self.pasta / 'zonas.json'
        return {'mesas': json.loads(arq.read_text('utf-8')) if arq.exists() else {},
                'nomes': self.todos('SELECT id, nome, lugares FROM mesas ORDER BY rowid')}

    def guardar_zonas(self, mesas):
        from .base import Erro
        validas = {m['id'] for m in self.todos('SELECT id FROM mesas')}
        ponto = lambda p: isinstance(p, list) and len(p) == 2 and all(
            isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 1 for v in p)
        if not isinstance(mesas, dict) or not all(
                k in validas and isinstance(z, list) and 3 <= len(z) <= 12 and all(ponto(p) for p in z) for k, z in mesas.items()):
            raise Erro(422, 'valor_invalido', campo='mesas')
        with self.trava:
            temp = self.pasta / 'zonas.json.novo'
            temp.write_text(json.dumps(mesas), 'utf-8')
            temp.replace(self.pasta / 'zonas.json')
        return {'ok': True}

    # ---------- painel do gerente ----------
    def painel(self):
        corte = (self.agora() - timedelta(minutes=60)).isoformat(timespec='seconds')
        itens = self.todos("SELECT i.*, m.nome mesa, e.nome cliente FROM itens i JOIN estadias e ON e.id=i.estadia_id JOIN mesas m ON m.id=e.mesa_id "
                           "WHERE i.status IN ('novo','preparando','pronto') OR (i.status='entregue' AND (i.entregue_em>=? OR i.pedido IN "
                           "(SELECT pedido FROM itens WHERE status IN ('novo','preparando','pronto')))) ORDER BY i.id", corte)
        ordem, pedidos = ['novo', 'preparando', 'pronto', 'entregue'], {}
        for i in itens:
            passou = self._minutos(i['criado_em'])
            parado = self._minutos(i['pronto_em']) if i['status'] == 'pronto' else 0
            p = pedidos.setdefault(i['pedido'], {'pedido': i['pedido'], 'mesa': i['mesa'], 'cliente': i['cliente'], 'minutos': passou,
                                                 'atrasado': False, 'etapa': 'entregue', 'itens': []})
            atraso = (i['status'] in ('novo', 'preparando') and passou > i['minutos']) or parado > ESPERA_PRONTO
            p['itens'].append({'nome': i['nome'], 'qtd': i['qtd'], 'obs': i['obs'], 'status': i['status'], 'previsto': i['minutos'], 'atrasado': atraso})
            p['atrasado'] = p['atrasado'] or atraso
            p['etapa'] = min(p['etapa'], i['status'], key=ordem.index)      # o pedido está onde está o item mais atrás
        for p in pedidos.values():
            if p['etapa'] == 'entregue':
                p['minutos'] = None
        s = self.salao()
        avisos = self.todos('SELECT a.*, m.nome mesa FROM avisos a JOIN mesas m ON m.id=a.mesa_id WHERE resolvido_em IS NULL ORDER BY grave DESC, a.id DESC')
        for a in avisos:
            a['minutos'] = self._minutos(a['criado_em'])
        avisos = [a for a in avisos if a['tipo'] != 'chegou' or a['grave'] or a['minutos'] < CHEGADA_VISIVEL]
        limite = timedelta(seconds=self._cam('sem_sinal_seg'))
        for m in s['mesas']:
            o = self.olhar.get(m['id'])
            m['vistas'] = o['pessoas'] if o and self.agora() - o['visto'] <= limite else None
        camera = ('desligada' if not self.config.get('camera') else 'nunca' if not self.ultimo_olhar
                  else 'ok' if self.agora() - self.ultimo_olhar <= limite else 'sem_sinal')
        vivos = [p for p in pedidos.values() if p['etapa'] != 'entregue']
        return {'pedidos': list(pedidos.values()), 'avisos': avisos, 'chamados': s['chamados'], 'mesas': s['mesas'], 'fila': len(s['fila']),
                'camera': camera, 'camera_min': self._minutos(self.ultimo_olhar.isoformat()) if self.ultimo_olhar else None,
                'numeros': {'abertos': len(vivos), 'atrasados': sum(p['atrasado'] for p in vivos),
                            'ocupadas': sum(m['status'] == 'ocupada' for m in s['mesas']), 'mesas': len(s['mesas'])}}
