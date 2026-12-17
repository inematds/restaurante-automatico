import { $, trocar, h, repetir } from './app.js';
import { api } from './app.js';
repetir(() => api('/api/porta'), d => trocar($('#tela'), h('h1', {}, d.nome), h('p.grande', {}, 'Leia e sente'),
  h('div.qr', {}, h('img', { src: '/api/qr.svg?texto=' + encodeURIComponent(d.url), alt: 'QR Code da entrada' })),
  h('p', {}, 'Com reserva ou sem. A sua mesa aparece no celular.'), h('p.mut', {}, 'Prefere falar com alguém? Estamos aqui.'),
  h('a.mut.peq', { href: d.url }, 'abrir neste aparelho')), 20000);
