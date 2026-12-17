import { $, trocar, h, api } from './app.js';
const d = await api('/api/saude');
trocar($('#tela'), h('h1', {}, d.nome), h('p.mut', {}, 'Cliente: leia o QR da porta para entrar. Equipe: abra a sua tela.'),
  h('div.grade', {}, [['Porta', '/porta', 'O QR que o cliente lê ao chegar'], ['Salão', '/salao', 'Mesas, fila, pratos prontos e chamados'],
    ['Cozinha', '/cozinha', 'Pedidos por estação, do mais antigo ao mais novo'], ['Caixa', '/caixa', 'Contas, Pix e notas a emitir'],
    ['Gestão', '/gestao', 'Estoque, compras, contas e resultado'], ['QR das mesas', '/qrcodes', 'Folha para imprimir']]
    .map(([n, u, t]) => h('div.card', {}, h('h3', {}, n), h('p.mut', {}, t), h('a.bot', { href: u }, 'Abrir')))));
