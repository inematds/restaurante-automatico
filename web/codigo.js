import { $, trocar, h, api, recado, guardar, lembrar } from './app.js';
const token = location.pathname.split('/')[2] || '';
const campo = h('input', { inputmode: 'numeric', maxlength: 4, pattern: '[0-9]{4}', required: '', autocomplete: 'off' });
trocar($('#tela'), h('h1', {}, 'Entrar na mesa'), h('p', {}, 'Digite os 4 números que aparecem no celular de quem fez a entrada.'),
  h('form', { onsubmit: async ev => { ev.preventDefault(); try { const d = await api('/api/mesa/codigo', { token, codigo: campo.value }); guardar('mesa', d.chave); location.href = '/mesa'; } catch (e) { recado(e.message, true); } } },
    h('label', {}, 'Código da mesa', campo), h('button.cheio', {}, 'Ver o cardápio')),
  h('p.mut', {}, 'Ainda não fez a entrada? Leia o QR da tela na porta ou fale com a equipe.'), lembrar('mesa') && h('a', { href: '/mesa' }, 'Voltar para a minha conta'));
