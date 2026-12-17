"""Regras do restaurante: entrada, mesa, pedido, cozinha, caixa e bastidores. Dinheiro em centavos; estoque na unidade base."""
from contextlib import contextmanager
from datetime import date, datetime, timedelta
import hashlib
import hmac
import json
from pathlib import Path
import secrets
import sqlite3
import threading
import xml.etree.ElementTree as ET

from . import pix
from .salao_ao_vivo import AoVivo

ESQUEMA = """
CREATE TABLE IF NOT EXISTS mesas(id TEXT PRIMARY KEY, nome TEXT, lugares INTEGER, token TEXT UNIQUE,
  status TEXT DEFAULT 'livre');
CREATE TABLE IF NOT EXISTS estadias(id INTEGER PRIMARY KEY, mesa_id TEXT, nome TEXT, pessoas INTEGER, codigo TEXT,
  chave TEXT, reserva_id TEXT, aberta_em TEXT, fechada_em TEXT, taxa INTEGER DEFAULT 1, cupom TEXT, desconto_cupom INTEGER DEFAULT 0,
  cupom_gerado TEXT);
CREATE TABLE IF NOT EXISTS fila(id INTEGER PRIMARY KEY, nome TEXT, pessoas INTEGER, chave TEXT UNIQUE, criada_em TEXT,
  status TEXT DEFAULT 'aguardando', mesa_id TEXT, chamada_em TEXT);
CREATE TABLE IF NOT EXISTS fornecedores(id TEXT PRIMARY KEY, nome TEXT, telefone TEXT, cnpj TEXT);
CREATE TABLE IF NOT EXISTS insumos(id TEXT PRIMARY KEY, nome TEXT, unidade TEXT, estoque REAL, minimo REAL, ideal REAL,
  custo REAL, fornecedor_id TEXT);
CREATE TABLE IF NOT EXISTS pratos(id TEXT PRIMARY KEY, nome TEXT, descricao TEXT, categoria TEXT, preco INTEGER,
  estacao TEXT, minutos INTEGER, emoji TEXT, ativo INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS ficha(prato_id TEXT, insumo_id TEXT, qtd REAL, PRIMARY KEY(prato_id, insumo_id));
CREATE TABLE IF NOT EXISTS itens(id INTEGER PRIMARY KEY, pedido INTEGER, estadia_id INTEGER, prato_id TEXT, nome TEXT,
  preco INTEGER, qtd INTEGER, obs TEXT, estacao TEXT, minutos INTEGER, origem TEXT, custo REAL, status TEXT DEFAULT 'novo',
  criado_em TEXT, pronto_em TEXT, entregue_em TEXT);
CREATE TABLE IF NOT EXISTS baixas(item_id INTEGER, insumo_id TEXT, qtd REAL);
CREATE TABLE IF NOT EXISTS chamados(id INTEGER PRIMARY KEY, estadia_id INTEGER, motivo TEXT, criado_em TEXT, atendido_em TEXT);
CREATE TABLE IF NOT EXISTS pagamentos(id INTEGER PRIMARY KEY, estadia_id INTEGER, valor INTEGER, forma TEXT, status TEXT,
  txid TEXT UNIQUE, criado_em TEXT, confirmado_em TEXT);
CREATE TABLE IF NOT EXISTS cupons(codigo TEXT PRIMARY KEY, valor INTEGER, valido_ate TEXT, usado_em TEXT);
CREATE TABLE IF NOT EXISTS movimentos(id INTEGER PRIMARY KEY, insumo_id TEXT, qtd REAL, tipo TEXT, custo REAL, ref TEXT, quando TEXT);
CREATE TABLE IF NOT EXISTS notas(chave TEXT PRIMARY KEY, fornecedor TEXT, valor INTEGER, entrada_em TEXT);
CREATE TABLE IF NOT EXISTS de_para(cnpj TEXT, codigo TEXT, insumo_id TEXT, fator REAL, PRIMARY KEY(cnpj, codigo));
CREATE TABLE IF NOT EXISTS contas(id INTEGER PRIMARY KEY, descricao TEXT, valor INTEGER, vencimento TEXT,
  paga_em TEXT, nota TEXT);
CREATE TABLE IF NOT EXISTS fiscal(estadia_id INTEGER PRIMARY KEY, valor INTEGER, status TEXT DEFAULT 'pendente', numero TEXT, criado_em TEXT);
CREATE TABLE IF NOT EXISTS avisos(id INTEGER PRIMARY KEY, mesa_id TEXT, tipo TEXT, texto TEXT, grave INTEGER DEFAULT 0, criado_em TEXT,
  resolvido_em TEXT);
"""
UNIDADES = {'g': ('kg', 1000), 'ml': ('litro', 1000), 'un': ('un', 1)}


class Erro(Exception):
    def __init__(self, status, codigo, **extra):
        super().__init__(codigo)
        self.status, self.codigo, self.extra = status, codigo, extra


def inteiro(valor, minimo, maximo, campo):
    if isinstance(valor, bool) or not isinstance(valor, int) or not minimo <= valor <= maximo:
        raise Erro(422, 'valor_invalido', campo=campo)
    return valor


def texto(valor, maximo, campo, vazio=False):
    if not isinstance(valor, str) or len(valor) > maximo or (not vazio and not valor.strip()):
        raise Erro(422, 'valor_invalido', campo=campo)
    return valor.strip()


def numero(valor, campo, positivo=False):
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not 0 <= valor < 1e9 or (positivo and valor == 0):
        raise Erro(422, 'valor_invalido', campo=campo)
    return float(valor)


def pct(centavos, percentual):
    return int(centavos * percentual / 100 + 0.5)


class Restaurante(AoVivo):
    def __init__(self, pasta, relogio=datetime.now, reservas=None):
        self.pasta = Path(pasta)
        self.config = json.loads((self.pasta / 'restaurante.json').read_text('utf-8'))
        self.agora, self.reservas = relogio, reservas
        self.prometidas = set()                  # mesas reservadas para as próximas 2 horas
        self.erros_codigo = {}
        self.olhar, self.ultimo_olhar = {}, None  # o que a câmera viu em cada mesa
        self.trava = threading.RLock()
        self.db = sqlite3.connect(self.pasta / 'restaurante.sqlite3', check_same_thread=False, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.executescript(ESQUEMA)
        self._semear()

    def fechar(self):
        self.db.close()

    # ---------- base ----------
    @contextmanager
    def tx(self):
        with self.trava:
            if self.db.in_transaction:
                yield
                return
            self.db.execute('BEGIN IMMEDIATE')
            try:
                yield
            except BaseException:
                self.db.execute('ROLLBACK')
                raise
            self.db.execute('COMMIT')

    def todos(self, sql, *args):
        with self.trava:
            return [dict(r) for r in self.db.execute(sql, args)]

    def um(self, sql, *args):
        with self.trava:
            r = self.db.execute(sql, args).fetchone()
        return dict(r) if r else None

    def exe(self, sql, *args):
        return self.db.execute(sql, args)

    def hora(self):
        return self.agora().isoformat(timespec='seconds')

    def _semear(self):
        """Cadastro do JSON entra uma vez; depois, só mesa e prato novos e preço/ficha atualizados. Estoque nunca é sobrescrito."""
        c = self.config
        conhecidos = {i['id'] for i in c['insumos']}
        for p in c['pratos']:
            if faltam := set(p['ficha']) - conhecidos:
                raise ValueError(f"O prato {p['nome']} usa {', '.join(sorted(faltam))}, que não está em insumos.")
        with self.tx():
            for m in c['mesas']:
                self.exe('INSERT INTO mesas(id,nome,lugares,token) VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET nome=excluded.nome, '
                         'lugares=excluded.lugares', m['id'], m['nome'], m['lugares'], secrets.token_urlsafe(9))
            for f in c['fornecedores']:
                self.exe('INSERT OR REPLACE INTO fornecedores VALUES(?,?,?,?)', f['id'], f['nome'], f['telefone'], f['cnpj'])
            for i in c['insumos']:
                # no JSON o custo é por kg, litro ou unidade; aqui vira centavos por unidade base
                self.exe('INSERT INTO insumos VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET nome=excluded.nome, minimo=excluded.minimo, '
                         'ideal=excluded.ideal, fornecedor_id=excluded.fornecedor_id', i['id'], i['nome'], i['unidade'], i['estoque'],
                         i['minimo'], i['ideal'], i['custo_centavos'] / UNIDADES[i['unidade']][1], i['fornecedor'])
            for p in c['pratos']:
                self.exe('INSERT INTO pratos(id,nome,descricao,categoria,preco,estacao,minutos,emoji) VALUES(?,?,?,?,?,?,?,?) '
                         'ON CONFLICT(id) DO UPDATE SET nome=excluded.nome, descricao=excluded.descricao, categoria=excluded.categoria, '
                         'preco=excluded.preco, estacao=excluded.estacao, minutos=excluded.minutos, emoji=excluded.emoji',
                         p['id'], p['nome'], p['descricao'], p['categoria'], p['preco_centavos'], p['estacao'], p['minutos'], p.get('emoji', ''))
                self.exe('DELETE FROM ficha WHERE prato_id=?', p['id'])
                for insumo, qtd in p['ficha'].items():
                    self.exe('INSERT INTO ficha VALUES(?,?,?)', p['id'], insumo, qtd)
            # o que saiu do JSON sai da casa; com mesa aberta, espera a próxima vez que ligar
            if not self.um('SELECT id FROM estadias WHERE fechada_em IS NULL'):
                for tabela, campo in (('mesas', 'id'), ('pratos', 'id'), ('ficha', 'prato_id'), ('insumos', 'id'), ('fornecedores', 'id')):
                    ids = [x['id'] for x in c['pratos' if tabela == 'ficha' else tabela]]
                    self.exe(f"DELETE FROM {tabela} WHERE {campo} NOT IN ({','.join('?' * len(ids))})", *ids)
                self.exe('DELETE FROM de_para WHERE insumo_id NOT IN (SELECT id FROM insumos)')   # a próxima nota pergunta de novo

    # ---------- fase 1: entrada ----------
    def chave_porta(self, desvio=0):
        """Código do QR da porta. Muda a cada janela, para foto antiga do QR não abrir mesa de longe."""
        janela = self.config['entrada']['porta_gira_min'] * 60
        passo = int(self.agora().timestamp() // janela) - desvio
        return hmac.new(self.config['token_gestao'].encode(), f'porta:{passo}'.encode(), hashlib.sha256).hexdigest()[:10]

    def _porta_vale(self, chave):
        return isinstance(chave, str) and any(hmac.compare_digest(chave.encode(), self.chave_porta(d).encode()) for d in (0, 1))

    def _abrir(self, mesa_id, nome, pessoas, reserva=None):
        chave, codigo = secrets.token_urlsafe(16), f'{secrets.randbelow(9000) + 1000}'
        cur = self.exe('INSERT INTO estadias(mesa_id,nome,pessoas,codigo,chave,reserva_id,aberta_em) VALUES(?,?,?,?,?,?,?)',
                       mesa_id, nome, pessoas, codigo, chave, reserva, self.hora())
        self.exe("UPDATE mesas SET status='ocupada' WHERE id=?", mesa_id)
        return {'tipo': 'mesa', 'mesa': self.um('SELECT nome FROM mesas WHERE id=?', mesa_id)['nome'], 'chave': chave,
                'codigo': codigo, 'estadia': cur.lastrowid}

    def atualizar_reservas(self, telefone=''):
        if not self.reservas:
            return None
        reserva, self.prometidas = self.reservas.procurar(telefone, self.agora())
        return reserva

    def _mesa_livre(self, pessoas):
        for m in self.todos("SELECT id FROM mesas WHERE status='livre' AND lugares>=? ORDER BY lugares, id", pessoas):
            if m['id'] not in self.prometidas:
                return m['id']
        return None

    def entrar(self, porta, nome, pessoas, telefone=''):
        if not self._porta_vale(porta):
            raise Erro(403, 'porta_vencida')
        nome = texto(nome, 60, 'nome')
        maior = max(m['lugares'] for m in self.config['mesas'])
        inteiro(pessoas, 1, 99, 'pessoas')
        if pessoas > maior:
            raise Erro(409, 'grupo_grande', maior=maior)
        telefone = texto(telefone or '', 20, 'telefone', vazio=True)
        # a rede fica fora da trava: reserva fora do ar não para a casa
        reserva, saida = self.atualizar_reservas(telefone), None
        with self.tx():
            self._expirar_chamadas()
            if reserva:
                ja = self.um('SELECT id FROM estadias WHERE reserva_id=?', str(reserva['id']))
                livres = {m['id'] for m in self.todos("SELECT id FROM mesas WHERE status='livre'")}
                # reserva com mais de uma mesa (grupo) precisa de alguém da equipe para juntar as mesas
                if not ja and len(reserva['mesas']) == 1 and reserva['mesas'][0] in livres:
                    saida = self._abrir(reserva['mesas'][0], nome, pessoas, str(reserva['id']))
                    saida['reserva'] = True
            if not saida:
                # quem já espera passa na frente de quem chega agora e cabe na mesma mesa
                espera = self.todos("SELECT pessoas FROM fila WHERE status='aguardando'")
                mesa = self._mesa_livre(pessoas)
                if mesa and not any(self._cabe(mesa, f['pessoas']) for f in espera):
                    saida = self._abrir(mesa, nome, pessoas)
                else:
                    chave = secrets.token_urlsafe(16)
                    self.exe('INSERT INTO fila(nome,pessoas,chave,criada_em) VALUES(?,?,?,?)', nome, pessoas, chave, self.hora())
                    saida = {'tipo': 'fila', 'chave': chave}
        if saida.get('reserva'):
            self.reservas.chegou(reserva['id'])
        return saida

    def _cabe(self, mesa, pessoas):
        return self.um('SELECT lugares FROM mesas WHERE id=?', mesa)['lugares'] >= pessoas

    def _expirar_chamadas(self):
        limite = (self.agora() - timedelta(minutes=self.config['entrada']['espera_chamada_min'])).isoformat(timespec='seconds')
        for f in self.todos("SELECT * FROM fila WHERE status='chamada' AND chamada_em<?", limite):
            self.exe("UPDATE fila SET status='perdeu' WHERE id=?", f['id'])
            self.exe("UPDATE mesas SET status='livre' WHERE id=? AND status='chamando'", f['mesa_id'])
        self._chamar_fila()

    def _chamar_fila(self):
        for f in self.todos("SELECT * FROM fila WHERE status='aguardando' ORDER BY id"):
            mesa = self._mesa_livre(f['pessoas'])
            if mesa:
                self.exe("UPDATE mesas SET status='chamando' WHERE id=?", mesa)
                self.exe("UPDATE fila SET status='chamada', mesa_id=?, chamada_em=? WHERE id=?", mesa, self.hora(), f['id'])

    def ver_fila(self, chave):
        with self.tx():
            self._expirar_chamadas()
            f = self.um('SELECT * FROM fila WHERE chave=?', chave)
            if not f:
                raise Erro(404, 'fila_inexistente')
            na_frente = self.um("SELECT count(*) n FROM fila WHERE status='aguardando' AND id<?", f['id'])['n']
            mesa = self.um('SELECT nome FROM mesas WHERE id=?', f['mesa_id']) if f['status'] == 'chamada' else None
        return {'status': f['status'], 'na_frente': na_frente, 'mesa': mesa and mesa['nome'],
                'minutos_para_sentar': self.config['entrada']['espera_chamada_min']}

    def responder_fila(self, chave, vem):
        with self.tx():
            self._expirar_chamadas()
            f = self.um('SELECT * FROM fila WHERE chave=?', chave)
            if not f:
                raise Erro(404, 'fila_inexistente')
            if vem:
                if f['status'] != 'chamada':
                    raise Erro(409, 'mesa_nao_liberada')
                self.exe("UPDATE fila SET status='sentada' WHERE id=?", f['id'])
                return self._abrir(f['mesa_id'], f['nome'], f['pessoas'])
            if f['status'] in ('aguardando', 'chamada'):
                self.exe("UPDATE fila SET status='desistiu' WHERE id=?", f['id'])
                self.exe("UPDATE mesas SET status='livre' WHERE id=? AND status='chamando'", f['mesa_id'])
                self._chamar_fila()
            return {'status': 'desistiu'}

    def sentar_na_mesa(self, token, codigo):
        """Outra pessoa da mesa lê o QR da mesa e digita o código de 4 números que está no primeiro celular."""
        m = self.um('SELECT * FROM mesas WHERE token=?', token)
        if not m:
            raise Erro(404, 'mesa_inexistente')
        e = self.um('SELECT * FROM estadias WHERE mesa_id=? AND fechada_em IS NULL', m['id'])
        if not e:
            raise Erro(409, 'mesa_fechada', mesa=m['nome'])
        agora = self.agora().timestamp()
        erros = [x for x in self.erros_codigo.get(e['id'], []) if agora - x < 600]
        if len(erros) >= 5:                      # 5 erros em 10 minutos: ninguém adivinha o código na tentativa
            raise Erro(429, 'muitas_tentativas')
        if not isinstance(codigo, str) or not hmac.compare_digest(codigo.encode(), e['codigo'].encode()):
            self.erros_codigo[e['id']] = erros + [agora]
            raise Erro(403, 'codigo_errado', mesa=m['nome'])
        return {'tipo': 'mesa', 'mesa': m['nome'], 'chave': e['chave'], 'codigo': e['codigo']}

    def abrir_pela_equipe(self, mesa_id, nome, pessoas):
        nome = texto(nome, 60, 'nome')
        inteiro(pessoas, 1, 99, 'pessoas')
        with self.tx():
            m = self.um('SELECT * FROM mesas WHERE id=?', mesa_id)
            if not m:
                raise Erro(404, 'mesa_inexistente')
            if m['status'] != 'livre':
                raise Erro(409, 'mesa_ocupada')
            return self._abrir(mesa_id, nome, pessoas)

    # ---------- fase 1: mesa e pedido ----------
    def _estadia(self, chave):
        e = self.um('SELECT * FROM estadias WHERE chave=?', chave)
        if not e:
            raise Erro(404, 'mesa_inexistente')
        return e

    def _aberta(self, chave):
        e = self._estadia(chave)
        if e['fechada_em']:
            raise Erro(409, 'conta_encerrada')
        return e

    def cardapio(self):
        pratos = self.todos('SELECT * FROM pratos WHERE ativo=1 ORDER BY rowid')
        for p in pratos:
            partes = self.todos('SELECT f.qtd, i.estoque FROM ficha f JOIN insumos i ON i.id=f.insumo_id WHERE prato_id=?', p['id'])
            p['disponivel'] = int(min([50] + [x['estoque'] / x['qtd'] + 1e-9 for x in partes]))
        return [{k: p[k] for k in ('id', 'nome', 'descricao', 'categoria', 'preco', 'minutos', 'emoji', 'disponivel')} for p in pratos]

    def pedir(self, chave, itens, origem='qr', estadia_id=None):
        if not isinstance(itens, list) or not 1 <= len(itens) <= 40:
            raise Erro(422, 'pedido_vazio')
        with self.tx():
            e = self._aberta(chave) if chave else self.um('SELECT * FROM estadias WHERE id=? AND fechada_em IS NULL', estadia_id)
            if not e:
                raise Erro(404, 'mesa_inexistente')
            pedido = self.um('SELECT coalesce(max(pedido),0)+1 n FROM itens')['n']
            for it in itens:
                if not isinstance(it, dict):
                    raise Erro(422, 'valor_invalido', campo='itens')
                qtd = inteiro(it.get('qtd'), 1, 50, 'qtd')
                obs = texto(it.get('obs') or '', 140, 'obs', vazio=True)
                p = self.um('SELECT * FROM pratos WHERE id=? AND ativo=1', it.get('prato'))
                if not p:
                    raise Erro(404, 'prato_inexistente')
                ficha = self.todos('SELECT f.insumo_id, f.qtd, i.estoque, i.custo FROM ficha f JOIN insumos i ON i.id=f.insumo_id WHERE prato_id=?', p['id'])
                if any(x['estoque'] + 1e-6 < x['qtd'] * qtd for x in ficha):
                    raise Erro(409, 'esgotado', prato=p['nome'])
                custo = sum(x['qtd'] * x['custo'] for x in ficha) * qtd
                cur = self.exe('INSERT INTO itens(pedido,estadia_id,prato_id,nome,preco,qtd,obs,estacao,minutos,origem,custo,criado_em) '
                               'VALUES(?,?,?,?,?,?,?,?,?,?,?,?)', pedido, e['id'], p['id'], p['nome'], p['preco'], qtd, obs,
                               p['estacao'], p['minutos'], origem, custo, self.hora())
                for x in ficha:
                    self.exe('INSERT INTO baixas VALUES(?,?,?)', cur.lastrowid, x['insumo_id'], x['qtd'] * qtd)
                    self._mover(x['insumo_id'], -x['qtd'] * qtd, 'venda', f"item {cur.lastrowid}")
            return {'pedido': pedido}

    def cancelar_item(self, item_id, chave=None):
        """Só enquanto a cozinha não começou. O estoque volta."""
        with self.tx():
            it = self.um('SELECT * FROM itens WHERE id=?', item_id)
            if not it or (chave and it['estadia_id'] != self._aberta(chave)['id']):
                raise Erro(404, 'item_inexistente')
            if it['status'] != 'novo':
                raise Erro(409, 'cozinha_ja_comecou')
            if self._pago(it['estadia_id']) > 0:
                raise Erro(409, 'conta_ja_tem_pagamento')
            self.exe("UPDATE itens SET status='cancelado' WHERE id=?", item_id)
            for b in self.todos('SELECT * FROM baixas WHERE item_id=?', item_id):
                self._mover(b['insumo_id'], b['qtd'], 'estorno', f'item {item_id}')
            return {'status': 'cancelado'}

    def chamar(self, chave, motivo):
        motivo = texto(motivo, 80, 'motivo')
        with self.tx():
            e = self._aberta(chave)
            if not self.um('SELECT id FROM chamados WHERE estadia_id=? AND motivo=? AND atendido_em IS NULL', e['id'], motivo):
                self.exe('INSERT INTO chamados(estadia_id,motivo,criado_em) VALUES(?,?,?)', e['id'], motivo, self.hora())
        return {'ok': True}

    # ---------- conta e pagamento ----------
    def _pago(self, estadia_id):
        return self.um("SELECT coalesce(sum(valor),0) v FROM pagamentos WHERE estadia_id=? AND status='confirmado'", estadia_id)['v']

    def conta(self, e):
        a = self.config['atendimento']
        itens = self.todos("SELECT id,nome,preco,qtd,obs,status,origem FROM itens WHERE estadia_id=? AND status<>'cancelado' ORDER BY id", e['id'])
        qr = sum(i['preco'] * i['qtd'] for i in itens if i['origem'] == 'qr')
        equipe = sum(i['preco'] * i['qtd'] for i in itens if i['origem'] != 'qr')
        desconto = pct(qr, a['desconto_qr_pct'])
        taxa = pct(equipe, a['taxa_servico_pct']) if e['taxa'] else 0
        cupom = min(e['desconto_cupom'], qr + equipe - desconto)
        total = qr + equipe - desconto - cupom + taxa
        pago = self._pago(e['id'])
        return {'itens': itens, 'subtotal': qr + equipe, 'desconto_qr': desconto, 'cupom': cupom, 'taxa': taxa,
                'taxa_oferecida': bool(a['taxa_servico_pct'] and equipe), 'total': total, 'pago': pago, 'falta': max(0, total - pago),
                'a_devolver': max(0, pago - total)}

    def ver_mesa(self, chave):
        e = self._estadia(chave)
        m = self.um('SELECT nome,token FROM mesas WHERE id=?', e['mesa_id'])
        a = self.config['atendimento']
        cupom = self.um('SELECT codigo,valor,valido_ate FROM cupons WHERE codigo=?', e['cupom_gerado']) if e['cupom_gerado'] else None
        return {'restaurante': self.config['nome'], 'mesa': m['nome'], 'nome': e['nome'], 'pessoas': e['pessoas'],
                'codigo': e['codigo'], 'encerrada': bool(e['fechada_em']), 'conta': self.conta(e), 'cupom_ganho': cupom,
                'politica': {k: a[k] for k in ('desconto_qr_pct', 'taxa_servico_pct', 'cupom_volta_pct')},
                'pix_pendente': self.um("SELECT count(*) n FROM pagamentos WHERE estadia_id=? AND status='pendente'", e['id'])['n'],
                'chamados': [c['motivo'] for c in self.todos('SELECT motivo FROM chamados WHERE estadia_id=? AND atendido_em IS NULL', e['id'])]}

    def tirar_taxa(self, chave, com_taxa):
        with self.tx():
            e = self._aberta(chave)
            if self._pago(e['id']):
                raise Erro(409, 'conta_ja_tem_pagamento')
            self.exe('UPDATE estadias SET taxa=? WHERE id=?', 1 if com_taxa else 0, e['id'])
        return self.ver_mesa(chave)

    def usar_cupom(self, chave, codigo):
        codigo = texto(codigo, 20, 'codigo').upper()
        with self.tx():
            e = self._aberta(chave)
            if e['cupom']:
                raise Erro(409, 'ja_tem_cupom')
            c = self.um('SELECT * FROM cupons WHERE codigo=?', codigo)
            if not c or c['usado_em'] or c['valido_ate'] < self.agora().date().isoformat():
                raise Erro(404, 'cupom_invalido')
            if self._pago(e['id']):
                raise Erro(409, 'conta_ja_tem_pagamento')
            self.exe('UPDATE cupons SET usado_em=? WHERE codigo=?', self.hora(), codigo)
            self.exe('UPDATE estadias SET cupom=?, desconto_cupom=? WHERE id=?', codigo, c['valor'], e['id'])
        return self.ver_mesa(chave)

    def gerar_pix(self, chave, valor=None):
        with self.tx():
            e = self._aberta(chave)
            falta = self.conta(e)['falta']
            if falta == 0:
                raise Erro(409, 'nada_a_pagar')
            valor = falta if valor is None else inteiro(valor, 1, falta, 'valor')
            txid = f"M{e['id']}X{secrets.token_hex(5)}".upper()
            self.exe("INSERT INTO pagamentos(estadia_id,valor,forma,status,txid,criado_em) VALUES(?,?,'pix','pendente',?,?)",
                     e['id'], valor, txid, self.hora())
        p = self.config['pix']
        return {'txid': txid, 'valor': valor, 'copia_e_cola': pix.copia_e_cola(p['chave'], p['nome'], p['cidade'], valor, txid)}

    def confirmar_pix(self, txid, valor):
        """Chamado pelo caixa ou pelo aviso do banco. Repetir o mesmo aviso não paga duas vezes."""
        with self.tx():
            p = self.um('SELECT * FROM pagamentos WHERE txid=?', txid)
            if not p:
                raise Erro(404, 'pagamento_inexistente')
            if p['valor'] != valor:
                raise Erro(409, 'valor_diferente', esperado=p['valor'])
            if p['status'] in ('pendente', 'vencido'):
                # Pix que cai depois da conta fechada não some: vira valor a devolver na tela do caixa
                novo = 'confirmado' if p['status'] == 'pendente' else 'devolver'
                self.exe('UPDATE pagamentos SET status=?, confirmado_em=? WHERE id=?', novo, self.hora(), p['id'])
                return {'status': novo}
            return {'status': p['status']}

    def devolver(self, txid=None, estadia_id=None):
        """Registra que o caixa já devolveu o que veio a mais. A devolução em si é feita no banco ou em dinheiro."""
        with self.tx():
            if txid:
                if not self.exe("UPDATE pagamentos SET status='devolvido' WHERE txid=? AND status='devolver'", txid).rowcount:
                    raise Erro(404, 'pagamento_inexistente')
            else:
                e = self.um('SELECT * FROM estadias WHERE id=? AND fechada_em IS NULL', estadia_id)
                sobra = self.conta(e)['a_devolver'] if e else 0
                if not sobra:
                    raise Erro(409, 'nada_a_devolver')
                self.exe("INSERT INTO pagamentos(estadia_id,valor,forma,status,txid,criado_em,confirmado_em) "
                         "VALUES(?,?,'devolucao','confirmado',?,?,?)", estadia_id, -sobra, secrets.token_hex(8), self.hora(), self.hora())
        return {'ok': True}

    def receber(self, estadia_id, valor, forma):
        if forma not in ('dinheiro', 'cartao', 'pix'):
            raise Erro(422, 'valor_invalido', campo='forma')
        with self.tx():
            e = self.um('SELECT * FROM estadias WHERE id=? AND fechada_em IS NULL', estadia_id)
            if not e:
                raise Erro(404, 'mesa_inexistente')
            falta = self.conta(e)['falta']
            if falta == 0:
                raise Erro(409, 'nada_a_pagar')
            inteiro(valor, 1, falta, 'valor')
            self.exe("INSERT INTO pagamentos(estadia_id,valor,forma,status,txid,criado_em,confirmado_em) VALUES(?,?,?,'confirmado',?,?,?)",
                     estadia_id, valor, forma, secrets.token_hex(8), self.hora(), self.hora())
            return self.conta(e)

    def encerrar(self, chave=None, estadia_id=None):
        with self.tx():
            e = self._aberta(chave) if chave else self.um('SELECT * FROM estadias WHERE id=? AND fechada_em IS NULL', estadia_id)
            if not e:
                raise Erro(404, 'mesa_inexistente')
            c = self.conta(e)
            if c['falta']:
                raise Erro(409, 'conta_em_aberto', falta=c['falta'])
            if c['a_devolver']:
                raise Erro(409, 'tem_valor_a_devolver', valor=c['a_devolver'])
            if any(i['status'] != 'entregue' for i in c['itens']):
                raise Erro(409, 'pedido_em_andamento')
            a, cupom = self.config['atendimento'], None
            liquido = c['total'] - c['taxa']
            if pct(liquido, a['cupom_volta_pct']):
                cupom = secrets.token_hex(4).upper()
                ate = (self.agora().date() + timedelta(days=a['cupom_validade_dias'])).isoformat()
                self.exe('INSERT INTO cupons VALUES(?,?,?,NULL)', cupom, pct(liquido, a['cupom_volta_pct']), ate)
            if c['total']:
                self.exe('INSERT INTO fiscal(estadia_id,valor,criado_em) VALUES(?,?,?)', e['id'], c['total'], self.hora())
            self.exe('UPDATE estadias SET fechada_em=?, cupom_gerado=? WHERE id=?', self.hora(), cupom, e['id'])
            self.exe("UPDATE pagamentos SET status='vencido' WHERE estadia_id=? AND status='pendente'", e['id'])
            self.exe('UPDATE chamados SET atendido_em=? WHERE estadia_id=? AND atendido_em IS NULL', self.hora(), e['id'])
            self.exe("UPDATE mesas SET status='limpeza' WHERE id=?", e['mesa_id'])
            self._baixar_avisos(e['mesa_id'])
            return {'status': 'encerrada', 'cupom': cupom}

    # ---------- fase 2: cozinha, salão e caixa ----------
    def _minutos(self, desde):
        return int((self.agora() - datetime.fromisoformat(desde)).total_seconds() // 60)

    def cozinha(self, estacao=None):
        itens = self.todos("SELECT i.*, m.nome mesa FROM itens i JOIN estadias e ON e.id=i.estadia_id JOIN mesas m ON m.id=e.mesa_id "
                           "WHERE i.status IN ('novo','preparando') ORDER BY i.id")
        pedidos = {}
        for i in itens:
            if estacao and i['estacao'] != estacao:
                continue
            passou = self._minutos(i['criado_em'])
            p = pedidos.setdefault(i['pedido'], {'pedido': i['pedido'], 'mesa': i['mesa'], 'minutos': passou, 'itens': []})
            p['itens'].append({'id': i['id'], 'nome': i['nome'], 'qtd': i['qtd'], 'obs': i['obs'], 'status': i['status'],
                               'estacao': i['estacao'], 'atrasado': passou > i['minutos']})
        return {'pedidos': list(pedidos.values()), 'estacoes': sorted({p['estacao'] for p in self.config['pratos']})}

    def avancar(self, item_id):
        proximo = {'novo': 'preparando', 'preparando': 'pronto', 'pronto': 'entregue'}
        with self.tx():
            it = self.um('SELECT * FROM itens WHERE id=?', item_id)
            if not it:
                raise Erro(404, 'item_inexistente')
            if it['status'] not in proximo:
                raise Erro(409, 'item_finalizado')
            novo = proximo[it['status']]
            self.exe('UPDATE itens SET status=? WHERE id=?', novo, item_id)
            if novo in ('pronto', 'entregue'):
                self.exe(f'UPDATE itens SET {novo}_em=? WHERE id=?', self.hora(), item_id)
            return {'status': novo}

    def salao(self):
        with self.tx():
            self._expirar_chamadas()
            mesas = self.todos('SELECT m.id, m.nome, m.lugares, m.status, e.id estadia, e.nome cliente, e.pessoas, e.aberta_em FROM mesas m '
                               'LEFT JOIN estadias e ON e.mesa_id=m.id AND e.fechada_em IS NULL ORDER BY m.rowid')
            levar = self.todos("SELECT i.id, i.nome, i.qtd, i.pronto_em, m.nome mesa FROM itens i JOIN estadias e ON e.id=i.estadia_id "
                               "JOIN mesas m ON m.id=e.mesa_id WHERE i.status='pronto' ORDER BY i.pronto_em")
            chamados = self.todos('SELECT c.id, c.motivo, c.criado_em, m.nome mesa FROM chamados c JOIN estadias e ON e.id=c.estadia_id '
                                  'JOIN mesas m ON m.id=e.mesa_id WHERE c.atendido_em IS NULL ORDER BY c.id')
            fila = self.todos("SELECT nome, pessoas, status, criada_em FROM fila WHERE status IN ('aguardando','chamada') ORDER BY id")
        for lista, campo in ((levar, 'pronto_em'), (chamados, 'criado_em'), (fila, 'criada_em')):
            for x in lista:
                x['minutos'] = self._minutos(x.pop(campo))
        return {'mesas': mesas, 'levar': levar, 'chamados': chamados, 'fila': fila}

    def atender(self, chamado_id):
        with self.tx():
            if not self.exe('UPDATE chamados SET atendido_em=? WHERE id=? AND atendido_em IS NULL', self.hora(), chamado_id).rowcount:
                raise Erro(404, 'chamado_inexistente')
        return {'ok': True}

    def mesa_limpa(self, mesa_id):
        with self.tx():
            if not self.exe("UPDATE mesas SET status='livre' WHERE id=? AND status='limpeza'", mesa_id).rowcount:
                raise Erro(409, 'mesa_nao_esta_em_limpeza')
            self._recomecar_olhar(mesa_id)
            self._chamar_fila()
        return {'ok': True}

    def caixa(self):
        abertas = []
        for e in self.todos('SELECT e.*, m.nome mesa FROM estadias e JOIN mesas m ON m.id=e.mesa_id WHERE fechada_em IS NULL ORDER BY e.id'):
            abertas.append({'id': e['id'], 'mesa': e['mesa'], 'cliente': e['nome'], **self.conta(e)})
        pix_p = self.todos("SELECT p.txid, p.valor, p.criado_em, m.nome mesa FROM pagamentos p JOIN estadias e ON e.id=p.estadia_id "
                           "JOIN mesas m ON m.id=e.mesa_id WHERE p.status='pendente' ORDER BY p.id")
        hoje = self.agora().date().isoformat()
        formas = self.todos("SELECT forma, sum(valor) valor, count(*) n FROM pagamentos WHERE status='confirmado' AND confirmado_em LIKE ? "
                            'GROUP BY forma', hoje + '%')
        devolver = self.todos("SELECT txid, valor FROM pagamentos WHERE status='devolver' ORDER BY id")
        return {'abertas': abertas, 'pix_pendentes': pix_p, 'devolver': devolver, 'recebido_hoje': formas,
                'fiscal': self.todos("SELECT * FROM fiscal WHERE status='pendente' ORDER BY estadia_id")}

    def nota_emitida(self, estadia_id, numero_nota):
        numero_nota = texto(numero_nota, 60, 'numero')
        with self.tx():
            if not self.exe("UPDATE fiscal SET status='emitida', numero=? WHERE estadia_id=? AND status='pendente'", numero_nota, estadia_id).rowcount:
                raise Erro(404, 'nota_inexistente')
        return {'ok': True}

    # ---------- fase 3: bastidores ----------
    def _mover(self, insumo, qtd, tipo, ref):
        custo = self.um('SELECT custo FROM insumos WHERE id=?', insumo)['custo']
        self.exe('UPDATE insumos SET estoque=estoque+? WHERE id=?', qtd, insumo)
        self.exe('INSERT INTO movimentos(insumo_id,qtd,tipo,custo,ref,quando) VALUES(?,?,?,?,?,?)', insumo, qtd, tipo, custo, ref, self.hora())

    def perda(self, insumo, qtd, motivo):
        qtd, motivo = numero(qtd, 'qtd', True), texto(motivo, 80, 'motivo')
        with self.tx():
            i = self.um('SELECT * FROM insumos WHERE id=?', insumo)
            if not i:
                raise Erro(404, 'insumo_inexistente')
            if qtd > i['estoque']:
                raise Erro(409, 'maior_que_o_estoque')
            self._mover(insumo, -qtd, 'perda', motivo)
        return {'ok': True}

    def contar(self, insumo, contado):
        """Contagem da prateleira. A diferença para o sistema é o furo que ninguém explicou."""
        contado = numero(contado, 'contado')
        with self.tx():
            i = self.um('SELECT * FROM insumos WHERE id=?', insumo)
            if not i:
                raise Erro(404, 'insumo_inexistente')
            dif = contado - i['estoque']
            if abs(dif) > 1e-6:
                self._mover(insumo, dif, 'contagem', 'inventário')
        return {'diferenca': round(dif, 3), 'valor': round(dif * i['custo'])}

    def compras(self):
        saida = {}
        for i in self.todos('SELECT i.*, f.nome fornecedor, f.telefone FROM insumos i JOIN fornecedores f ON f.id=i.fornecedor_id '
                            'WHERE i.estoque<=i.minimo ORDER BY f.nome, i.nome'):
            falta, (grande, fator) = i['ideal'] - i['estoque'], UNIDADES[i['unidade']]
            s = saida.setdefault(i['fornecedor_id'], {'fornecedor': i['fornecedor'], 'telefone': i['telefone'], 'itens': [], 'estimado': 0})
            s['itens'].append({'insumo': i['nome'], 'qtd': round(falta / fator, 2), 'unidade': grande})
            s['estimado'] += round(falta * i['custo'])
        for s in saida.values():
            linhas = '\n'.join(f"- {x['insumo']}: {x['qtd']:g} {x['unidade']}".replace('.', ',') for x in s['itens'])
            s['mensagem'] = f"Olá, {s['fornecedor']}! Aqui é do {self.config['nome']}. Pode cotar, por favor:\n{linhas}"
        return list(saida.values())

    def entrada_nota(self, xml, de_para=None):
        """XML da NF-e do fornecedor: soma estoque, recalcula custo médio e cria as contas a pagar. Tudo ou nada."""
        if not isinstance(xml, str) or len(xml) > 2_000_000 or '<!DOCTYPE' in xml.upper() or '<!ENTITY' in xml.upper():
            raise Erro(422, 'xml_invalido')
        try:
            raiz = ET.fromstring(xml.encode('utf-8'))
        except (ET.ParseError, ValueError, LookupError):
            raise Erro(422, 'xml_invalido')
        ns = '{http://www.portalfiscal.inf.br/nfe}'
        inf = raiz if raiz.tag == ns + 'infNFe' else raiz.find(f'.//{ns}infNFe')
        if inf is None:
            raise Erro(422, 'xml_invalido')
        busca = lambda no, caminho: (no.findtext('/'.join(ns + p for p in caminho.split('/'))) or '').strip()
        try:
            chave, cnpj, nome = inf.get('Id', '').removeprefix('NFe'), busca(inf, 'emit/CNPJ'), busca(inf, 'emit/xNome')
            emissao = (busca(inf, 'ide/dhEmi') or self.hora())[:10]
            date.fromisoformat(emissao)
            total = round(float(busca(inf, 'total/ICMSTot/vNF')) * 100)
            itens = [{'codigo': busca(d, 'prod/cProd'), 'nome': busca(d, 'prod/xProd'), 'unidade': busca(d, 'prod/uCom'),
                      'qtd': float(busca(d, 'prod/qCom')), 'valor': float(busca(d, 'prod/vProd')) * 100} for d in inf.findall(ns + 'det')]
            parcelas = [(busca(d, 'nDup') or '1', date.fromisoformat(busca(d, 'dVenc')).isoformat(), round(float(busca(d, 'vDup')) * 100))
                        for d in inf.findall(f'{ns}cobr/{ns}dup')]
        except (ValueError, OverflowError):
            raise Erro(422, 'xml_invalido')
        numeros = [total, *(x['qtd'] for x in itens), *(x['valor'] for x in itens), *(p[2] for p in parcelas)]
        if len(chave) != 44 or not chave.isdigit() or not cnpj or not itens or not all(0 < n < 1e12 for n in numeros):
            raise Erro(422, 'xml_invalido')
        with self.tx():
            if self.um('SELECT chave FROM notas WHERE chave=?', chave):
                raise Erro(409, 'nota_ja_lancada')
            for d in de_para if isinstance(de_para, list) else []:
                if not isinstance(d, dict) or not self.um('SELECT id FROM insumos WHERE id=?', d.get('insumo')):
                    raise Erro(404, 'insumo_inexistente')
                self.exe('INSERT OR REPLACE INTO de_para VALUES(?,?,?,?)', cnpj, texto(d.get('codigo'), 60, 'codigo'), d['insumo'],
                         numero(d.get('fator'), 'fator', True))
            faltam = []
            for it in itens:
                it['mapa'] = self.um('SELECT insumo_id,fator FROM de_para WHERE cnpj=? AND codigo=?', cnpj, it['codigo'])
                if not it['mapa']:
                    faltam.append({k: it[k] for k in ('codigo', 'nome', 'unidade', 'qtd')})
            if faltam:
                raise Erro(409, 'falta_ligar_itens', fornecedor=nome, itens=faltam)
            for it in itens:
                ins, qtd = it['mapa']['insumo_id'], it['qtd'] * it['mapa']['fator']
                atual = self.um('SELECT estoque,custo FROM insumos WHERE id=?', ins)
                tem = max(0, atual['estoque'])
                self.exe('UPDATE insumos SET custo=? WHERE id=?', (tem * atual['custo'] + it['valor']) / (tem + qtd), ins)
                self._mover(ins, qtd, 'entrada', chave)
            self.exe('INSERT INTO notas VALUES(?,?,?,?)', chave, nome, total, self.hora())
            for n, venc, valor in parcelas or [('1', emissao, total)]:
                self.exe('INSERT INTO contas(descricao,valor,vencimento,nota) VALUES(?,?,?,?)', f'{nome} (parcela {n})', valor, venc, chave)
        return {'fornecedor': nome, 'itens': len(itens), 'contas': len(parcelas) or 1, 'total': total}

    def nova_conta(self, descricao, valor, vencimento):
        descricao = texto(descricao, 100, 'descricao')
        inteiro(valor, 1, 10 ** 10, 'valor')
        try:
            vencimento = date.fromisoformat(vencimento).isoformat()
        except (TypeError, ValueError):
            raise Erro(422, 'valor_invalido', campo='vencimento')
        with self.tx():
            return {'id': self.exe('INSERT INTO contas(descricao,valor,vencimento) VALUES(?,?,?)', descricao, valor, vencimento).lastrowid}

    def pagar_conta(self, conta_id):
        with self.tx():
            if not self.exe('UPDATE contas SET paga_em=? WHERE id=? AND paga_em IS NULL', self.hora(), conta_id).rowcount:
                raise Erro(404, 'conta_inexistente')
        return {'ok': True}

    def simular(self, c=10000):
        """Compara três políticas para a mesma conta de comida, com o CMV médio do cardápio."""
        pratos = self.pratos_custo()
        cmv = sum(p['custo'] for p in pratos) / max(1, sum(p['preco'] for p in pratos))
        custo = round(c * cmv)
        casos = [('Garçom com 10%', pct(c, 110), c, 'os 10% são da equipe'), ('QR sem taxa', c, c, 'o cliente economiza a taxa'),
                 ('QR sem taxa + 10% de desconto', c - pct(c, 10), c - pct(c, 10), 'o desconto sai da margem')]
        return {'conta': c, 'cmv_pct': round(cmv * 100, 1),
                'casos': [{'nome': n, 'cliente_paga': p, 'casa_recebe': r, 'sobra': r - custo, 'nota': t} for n, p, r, t in casos]}

    def pratos_custo(self):
        return self.todos('SELECT p.id, p.nome, p.preco, p.ativo, sum(f.qtd*i.custo) custo FROM pratos p JOIN ficha f ON f.prato_id=p.id '
                          'JOIN insumos i ON i.id=f.insumo_id GROUP BY p.id ORDER BY p.rowid')

    def gestao(self, dia=None):
        try:
            dia = date.fromisoformat(dia).isoformat() if dia else self.agora().date().isoformat()
        except ValueError:
            raise Erro(422, 'valor_invalido', campo='dia')
        fechadas = self.todos('SELECT * FROM estadias WHERE fechada_em LIKE ?', dia + '%')
        contas = [(self.conta(e), e) for e in fechadas]
        ids = [e['id'] for e in fechadas] or [0]
        marcas = ','.join('?' * len(ids))
        cmv = self.um(f"SELECT coalesce(sum(custo),0) c FROM itens WHERE status<>'cancelado' AND estadia_id IN ({marcas})", *ids)['c']
        soma = lambda k: sum(c[k] for c, _ in contas)
        tipo = lambda t: -round(self.um('SELECT coalesce(sum(qtd*custo),0) v FROM movimentos WHERE tipo=? AND quando LIKE ?', t, dia + '%')['v'])
        tempos = [(datetime.fromisoformat(i['pronto_em']) - datetime.fromisoformat(i['criado_em'])).total_seconds() / 60
                  for i in self.todos('SELECT criado_em,pronto_em FROM itens WHERE pronto_em LIKE ?', dia + '%')]
        receita = soma('subtotal') - soma('desconto_qr') - soma('cupom')
        mais = self.todos(f"SELECT nome, sum(qtd) qtd FROM itens WHERE status<>'cancelado' AND estadia_id IN ({marcas}) GROUP BY prato_id "
                          'ORDER BY 2 DESC LIMIT 5', *ids)
        hoje = self.agora().date().isoformat()
        perdas, furo = tipo('perda'), tipo('contagem')
        return {'dia': dia, 'contas': len(contas), 'pessoas': sum(e['pessoas'] for _, e in contas), 'vendas': soma('subtotal'),
                'desconto_qr': soma('desconto_qr'), 'cupons': soma('cupom'), 'taxa_da_equipe': soma('taxa'), 'receita': receita,
                'cmv': round(cmv), 'cmv_pct': round(100 * cmv / receita, 1) if receita else 0, 'perdas': perdas, 'furo_contagem': furo,
                'margem': receita - round(cmv) - perdas - furo, 'preparo_medio_min': round(sum(tempos) / len(tempos), 1) if tempos else 0,
                'mais_vendidos': mais, 'compras': self.compras(), 'pratos': self.pratos_custo(), 'simulacao': self.simular(),
                'insumos': self.todos('SELECT id,nome,unidade,estoque,minimo,ideal,custo FROM insumos ORDER BY nome'),
                'contas_a_pagar': [{**c, 'atrasada': c['vencimento'] < hoje} for c in
                                   self.todos('SELECT * FROM contas WHERE paga_em IS NULL ORDER BY vencimento')]}

    def ligar_prato(self, prato, ativo):
        with self.tx():
            if not self.exe('UPDATE pratos SET ativo=? WHERE id=?', 1 if ativo else 0, prato).rowcount:
                raise Erro(404, 'prato_inexistente')
        return {'ok': True}
