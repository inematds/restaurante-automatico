"""Servidor HTTP (biblioteca padrão). Rotas do cliente usam a chave da mesa; as da equipe, o token."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hmac
import html
import json
from pathlib import Path
import sqlite3
import sys
import threading
import traceback
from urllib.parse import parse_qs, quote, unquote, urlsplit

from . import qr
from .base import Erro

WEB = Path(__file__).resolve().parent.parent / 'web'
VERSAO = (WEB.parent / 'VERSION').read_text().strip()
PAGINAS = {'/': 'inicio.html', '/entrada': 'entrada.html', '/mesa': 'mesa.html', '/porta': 'porta.html', '/cozinha': 'cozinha.html',
           '/salao': 'salao.html', '/caixa': 'caixa.html', '/gestao': 'gestao.html', '/painel': 'painel.html', '/zonas': 'zonas.html', '/entrar': 'entrar.html'}
DA_EQUIPE = {'/porta': 'equipe', '/cozinha': 'equipe', '/salao': 'equipe', '/caixa': 'equipe', '/gestao': 'gestao', '/painel': 'gestao', '/zonas': 'gestao', '/qrcodes': 'gestao'}
TIPOS = {'.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml'}
LIMITE = 2_500_000


def criar(casa, host, porta, publico=None, segredo_pix=''):
    class Pedido(BaseHTTPRequestHandler):
        server_version, sys_version = 'restaurante', ''

        def log_message(self, *_):
            pass

        # ----- saída -----
        def mandar(self, status, corpo, tipo='application/json', extra=()):
            dados = corpo if isinstance(corpo, bytes) else json.dumps(corpo, ensure_ascii=False).encode() if tipo == 'application/json' else corpo.encode()
            self.send_response(status)
            self.send_header('Content-Type', f'{tipo}; charset=utf-8')
            self.send_header('Content-Length', str(len(dados)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('X-Frame-Options', 'DENY')
            self.send_header('Referrer-Policy', 'same-origin')
            self.send_header('Content-Security-Policy', "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:")
            for k, v in extra:
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(dados)

        # ----- quem é -----
        def papel(self):
            biscoito = dict(p.strip().partition('=')[::2] for p in self.headers.get('Cookie', '').split(';'))
            dado = (self.headers.get('X-Token') or unquote(biscoito.get('token', ''))).encode()
            for papel in ('gestao', 'equipe'):
                if hmac.compare_digest(dado, casa.config[f'token_{papel}'].encode()):
                    return papel
            return None

        def exigir(self, nivel):
            papel = self.papel()
            if papel is None:
                raise Erro(401, 'sem_acesso')
            if nivel == 'gestao' and papel != 'gestao':
                raise Erro(403, 'so_gestao')

        def exigir_camera(self):
            token = casa.config.get('camera', {}).get('token', '')
            if not token or not hmac.compare_digest(self.headers.get('X-Camera', '').encode(), token.encode()):
                raise Erro(401, 'sem_acesso')

        def endereco(self):
            return publico or f"http://{self.headers.get('Host', '127.0.0.1')}"

        def corpo(self):
            try:
                n = int(self.headers.get('Content-Length') or 0)
            except ValueError:
                raise Erro(400, 'corpo_invalido')
            if not 0 <= n <= LIMITE:
                self.close_connection = True
                raise Erro(413, 'corpo_grande')
            try:
                dados = json.loads(self.rfile.read(n) or b'{}')
            except ValueError:
                raise Erro(400, 'corpo_invalido')
            if not isinstance(dados, dict):
                raise Erro(400, 'corpo_invalido')
            return dados

        # ----- despacho -----
        def tratar(self, acao):
            try:
                acao()
            except Erro as e:
                self.mandar(e.status, {'erro': e.codigo, **e.extra})
            except (sqlite3.ProgrammingError, sqlite3.InterfaceError, OverflowError):   # lista ou número gigante no lugar de um id
                self.mandar(422, {'erro': 'valor_invalido'})
            except (BrokenPipeError, ConnectionResetError):
                pass
            except Exception:
                traceback.print_exc(file=sys.stderr)
                self.mandar(500, {'erro': 'falha_interna'})

        def do_GET(self):
            self.tratar(self.ler)

        def do_POST(self):
            self.tratar(self.gravar)

        def ler(self):
            url = urlsplit(self.path)
            rota, q = url.path, {k: v[0] for k, v in parse_qs(url.query).items()}
            if rota in DA_EQUIPE and self.papel() not in ('gestao', DA_EQUIPE[rota]):
                return self.mandar(302, b'', 'text/html', [('Location', f'/entrar?volta={rota}')])
            if rota in PAGINAS:
                return self.mandar(200, (WEB / PAGINAS[rota]).read_bytes(), 'text/html')
            if rota.startswith('/m/'):
                return self.mandar(200, (WEB / 'codigo.html').read_bytes(), 'text/html')
            if rota == '/qrcodes':
                return self.mandar(200, self.folha_qr(), 'text/html')
            if rota.startswith('/static/'):
                arq = (WEB / rota[8:]).resolve()
                if arq.parent != WEB or arq.suffix not in TIPOS or not arq.is_file():
                    raise Erro(404, 'nao_existe')
                return self.mandar(200, arq.read_bytes(), TIPOS[arq.suffix])
            if rota == '/api/saude':
                return self.mandar(200, {'ok': True, 'versao': VERSAO, 'nome': casa.config['nome']})
            if rota == '/api/cardapio':
                return self.mandar(200, {'pratos': casa.cardapio()})
            if rota == '/api/mesa':
                return self.mandar(200, casa.ver_mesa(q.get('chave', '')))
            if rota == '/api/fila':
                return self.mandar(200, casa.ver_fila(q.get('chave', '')))
            if rota == '/api/qr.svg':
                try:
                    return self.mandar(200, qr.svg(q.get('texto', '')), 'image/svg+xml')
                except ValueError:
                    raise Erro(422, 'texto_longo')
            equipe = {'/api/salao': casa.salao, '/api/caixa': casa.caixa, '/api/cozinha': lambda: casa.cozinha(q.get('estacao'))}
            if rota in equipe:
                self.exigir('equipe')
                return self.mandar(200, equipe[rota]())
            if rota == '/api/porta':
                self.exigir('equipe')
                return self.mandar(200, {'url': f'{self.endereco()}/entrada?p={casa.chave_porta()}', 'nome': casa.config['nome']})
            if rota == '/api/gestao':
                self.exigir('gestao')
                return self.mandar(200, casa.gestao(q.get('dia')))
            if rota == '/api/painel':
                self.exigir('gestao')
                return self.mandar(200, casa.painel())
            if rota == '/api/gestao/zonas':
                self.exigir('gestao')
                return self.mandar(200, casa.ver_zonas())
            if rota == '/api/camera/zonas':
                self.exigir_camera()
                return self.mandar(200, casa.ver_zonas())
            raise Erro(404, 'nao_existe')

        def gravar(self):
            rota = urlsplit(self.path).path
            d = self.corpo()
            if rota == '/api/entrar':
                for papel in ('gestao', 'equipe'):
                    if hmac.compare_digest(str(d.get('token', '')).encode(), casa.config[f'token_{papel}'].encode()):
                        seguro = '; Secure' if self.endereco().startswith('https') else ''
                        return self.mandar(200, {'papel': papel}, extra=[(
                            'Set-Cookie', f"token={quote(casa.config[f'token_{papel}'], safe='')}; HttpOnly; SameSite=Strict; Path=/; Max-Age=43200{seguro}")])
                raise Erro(401, 'sem_acesso')
            if rota == '/api/camera/leitura':
                self.exigir_camera()
                return self.mandar(200, casa.leitura_camera(d.get('mesas')))
            if rota == '/api/pix/aviso':             # aviso do banco ou do provedor de Pix
                if not segredo_pix or not hmac.compare_digest(self.headers.get('X-Segredo', '').encode(), segredo_pix.encode()):
                    raise Erro(401, 'sem_acesso')
                return self.mandar(200, casa.confirmar_pix(d.get('txid'), d.get('valor')))
            k = d.get('chave') if isinstance(d.get('chave'), str) else '-'
            cliente = {
                '/api/entrada': lambda: casa.entrar(d.get('porta'), d.get('nome'), d.get('pessoas'), d.get('telefone')),
                '/api/fila/responder': lambda: casa.responder_fila(k, d.get('vem') is True),
                '/api/mesa/codigo': lambda: casa.sentar_na_mesa(d.get('token'), d.get('codigo')),
                '/api/pedir': lambda: casa.pedir(k, d.get('itens')),
                '/api/item/desistir': lambda: casa.cancelar_item(d.get('item'), k),
                '/api/chamar': lambda: casa.chamar(k, d.get('motivo')),
                '/api/taxa': lambda: casa.tirar_taxa(k, d.get('com_taxa') is True),
                '/api/cupom': lambda: casa.usar_cupom(k, d.get('codigo')),
                '/api/pix': lambda: casa.gerar_pix(k, d.get('valor')),
                '/api/sair': lambda: casa.encerrar(k),
            }
            equipe = {
                '/api/equipe/abrir': lambda: casa.abrir_pela_equipe(d.get('mesa'), d.get('nome'), d.get('pessoas')),
                '/api/equipe/pedir': lambda: casa.pedir(None, d.get('itens'), 'equipe', d.get('estadia')),
                '/api/equipe/avancar': lambda: casa.avancar(d.get('item')),
                '/api/equipe/cancelar': lambda: casa.cancelar_item(d.get('item')),
                '/api/equipe/atender': lambda: casa.atender(d.get('chamado')),
                '/api/equipe/limpa': lambda: casa.mesa_limpa(d.get('mesa')),
                '/api/equipe/receber': lambda: casa.receber(d.get('estadia'), d.get('valor'), d.get('forma')),
                '/api/equipe/pix': lambda: casa.confirmar_pix(d.get('txid'), d.get('valor')),
                '/api/equipe/devolver': lambda: casa.devolver(d.get('txid'), d.get('estadia')),
                '/api/equipe/encerrar': lambda: casa.encerrar(estadia_id=d.get('estadia')),
                '/api/equipe/nota': lambda: casa.nota_emitida(d.get('estadia'), d.get('numero')),
                '/api/equipe/perda': lambda: casa.perda(d.get('insumo'), d.get('qtd'), d.get('motivo')),
            }
            gestao = {
                '/api/gestao/aviso': lambda: casa.resolver_aviso(d.get('aviso')),
                '/api/gestao/zonas': lambda: casa.guardar_zonas(d.get('mesas')),
                '/api/gestao/contar': lambda: casa.contar(d.get('insumo'), d.get('contado')),
                '/api/gestao/nota': lambda: casa.entrada_nota(d.get('xml'), d.get('de_para')),
                '/api/gestao/conta': lambda: casa.nova_conta(d.get('descricao'), d.get('valor'), d.get('vencimento')),
                '/api/gestao/pagar': lambda: casa.pagar_conta(d.get('conta')),
                '/api/gestao/prato': lambda: casa.ligar_prato(d.get('prato'), d.get('ativo') is True),
            }
            for nivel, rotas in ((None, cliente), ('equipe', equipe), ('gestao', gestao)):
                if rota in rotas:
                    if nivel:
                        self.exigir(nivel)
                    return self.mandar(200, rotas[rota]())
            raise Erro(404, 'nao_existe')

        def folha_qr(self):
            sem_taxa = casa.config['atendimento']['taxa_servico_pct'] == 0
            desconto = casa.config['atendimento']['desconto_qr_pct']
            frase = f'Peça pelo celular e ganhe {desconto}% de desconto' if desconto else (
                'Aqui não tem taxa de serviço: você economiza os 10%' if sem_taxa else 'Peça e pague pelo celular')
            cartoes = ''.join(
                f'<article><h2>Mesa {html.escape(m["nome"])}</h2>{qr.svg(self.endereco() + "/m/" + m["token"])}'
                f'<b>{html.escape(frase)}</b><p>Prefere falar com alguém ou ver o cardápio de papel? É só chamar.</p></article>'
                for m in casa.todos('SELECT * FROM mesas ORDER BY rowid'))
            return ('<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>QR das mesas</title><link rel="stylesheet" '
                    f'href="/static/app.css"><body class="folha"><p class="nao-imprime">Imprima esta página (Ctrl+P) e cole um cartão em cada mesa.</p>{cartoes}')

    servidor = ThreadingHTTPServer((host, porta), Pedido)
    servidor.daemon_threads = True
    if casa.reservas:
        def vigiar():
            while not parar.wait(60):
                casa.atualizar_reservas()
        parar = threading.Event()
        servidor.parar_reservas = parar
        casa.atualizar_reservas()
        threading.Thread(target=vigiar, daemon=True).start()
    return servidor
