import { $, trocar, h, api, recado, botao, guardar, lembrar } from './app.js';
const porta = new URLSearchParams(location.search).get('p') || '', tela = $('#tela');
const sentar = d => { guardar('fila', null); guardar('mesa', d.chave); location.href = '/mesa'; };
let vigia;
async function fila(chave) {
  let d;
  try { d = await api('/api/fila?chave=' + encodeURIComponent(chave)); } catch (e) { if (e.codigo === 'fila_inexistente') { guardar('fila', null); return formulario(); } return recado(e.message, true); }
  if (d.status === 'chamada') {
    clearInterval(vigia); if (navigator.vibrate) navigator.vibrate([300, 150, 300]);
    vigia = setInterval(() => fila(chave), 15000);
    return trocar(tela, h('div.centro', {}, h('p', {}, 'Sua mesa está pronta'), h('p.grande', {}, 'Mesa ' + d.mesa), h('p.mut', {}, `Guardamos por ${d.minutos_para_sentar} minutos.`),
      botao('Já estou indo', '.cheio', async () => sentar(await api('/api/fila/responder', { chave, vem: true })))), h('p'), botao('Desistir', '.sec.cheio', () => sair(chave)));
  }
  if (d.status !== 'aguardando') { clearInterval(vigia); guardar('fila', null); return trocar(tela, h('h1', {}, d.status === 'perdeu' ? 'A mesa passou para o próximo' : 'Você saiu da fila'), h('p', {}, 'Leia o QR da porta para entrar de novo.')); }
  trocar(tela, h('div.centro', {}, h('p', {}, 'Você está na fila'), h('p.grande', {}, d.na_frente ? `${d.na_frente} na frente` : 'Você é o próximo'), h('p.mut', {}, 'Deixe esta página aberta. Ela avisa quando a mesa ficar pronta.')), botao('Sair da fila', '.sec.cheio', () => sair(chave)));
}
async function sair(chave) { await api('/api/fila/responder', { chave, vem: false }); await fila(chave); }
function acompanhar(chave) { guardar('fila', chave); fila(chave); vigia = setInterval(() => fila(chave), 5000); }
function formulario() {
  const nome = h('input', { autocomplete: 'given-name', maxlength: 60, required: '' }), fone = h('input', { type: 'tel', autocomplete: 'tel', maxlength: 20 }), n = h('input', { type: 'number', min: 1, max: 99, value: 2, required: '' });
  trocar(tela, h('h1', {}, 'Boas-vindas'), h('form', { onsubmit: async ev => {
    ev.preventDefault(); const b = $('button', ev.target); b.disabled = true;
    try { const d = await api('/api/entrada', { porta, nome: nome.value, telefone: fone.value, pessoas: +n.value }); d.tipo === 'mesa' ? sentar(d) : acompanhar(d.chave); } catch (e) { recado(e.message, true); b.disabled = false; }
  } }, h('label', {}, 'Seu nome', nome), h('label', {}, 'Quantas pessoas?', n), h('label', {}, 'Tem reserva? Digite o celular da reserva', fone),
  h('p.mut.peq', {}, 'O celular serve só para achar a reserva. Este sistema não guarda o número.'), h('button.cheio', {}, 'Quero a minha mesa')));
}
lembrar('fila') ? acompanhar(lembrar('fila')) : formulario();
