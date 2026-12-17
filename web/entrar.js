import { $, trocar, h, api, recado } from './app.js';
const volta = new URLSearchParams(location.search).get('volta') || '';
const campo = h('input', { type: 'password', autocomplete: 'current-password', required: '' });
trocar($('#tela'), h('h1', {}, 'Acesso da equipe'), h('form', { onsubmit: async ev => {
  ev.preventDefault();
  try { await api('/api/entrar', { token: campo.value }); location.href = /^\/[a-z]+$/.test(volta) ? volta : '/'; } catch (e) { recado(e.message, true); }
} }, h('label', {}, 'Senha da equipe ou da gestão', campo), h('button.cheio', {}, 'Entrar')));
campo.focus();
