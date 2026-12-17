import { $, trocar, h, api, botao, repetir, menu, guardar, lembrar, recado } from './app.js';
menu('/painel'); const tela = $('#tela'); tela.classList.add('largo');
const ETAPAS = [['novo', 'Na fila da cozinha'], ['preparando', 'Preparando'], ['pronto', 'Pronto, falta levar'], ['entregue', 'Entregue na última hora']];
const ITEM = { novo: 'na fila', preparando: 'no fogo', pronto: 'pronto', entregue: 'entregue' };
const MESA = { livre: ['Livre', '.ok'], ocupada: ['Ocupada', '.amb'], limpeza: ['Limpar', '.ruim'], chamando: ['Guardada', ''] };
let audio = null, vistos = null;
const apito = () => { if (!audio) return; for (const t of [0, .25]) { const o = audio.createOscillator(), g = audio.createGain(); o.frequency.value = 880; g.gain.value = .2; o.connect(g).connect(audio.destination); o.start(audio.currentTime + t); o.stop(audio.currentTime + t + .15); } };
async function ligar() {
  audio = new AudioContext(); await audio.resume(); apito();
  if ('Notification' in window && Notification.permission === 'default') await Notification.requestPermission();
  guardar('painel-som', '1'); recado('Som ligado neste aparelho'); atualizar();
}
function notificar(lista) {
  const novos = vistos ? lista.filter(a => !vistos.has(a.chave)) : []; vistos = new Set(lista.map(a => a.chave));
  if (!novos.length) return; apito();
  if ('Notification' in window && Notification.permission === 'granted') for (const a of novos) try { new Notification('Mesa ' + a.mesa, { body: a.texto, tag: a.chave }); } catch { /* celular sem esse recurso: fica o som e a tela */ }
}
const CAMERA = { ok: ['Câmera vendo', '.ok'], nunca: ['Câmera ainda não ligada', ''], desligada: ['Câmera não configurada', ''] };
const tempo = m => m ? `há ${m} min` : 'agora';
const atualizar = repetir(() => api('/api/painel'), d => {
  const lista = [...d.avisos.map(a => ({ ...a, chave: 'a' + a.id, acao: () => api('/api/gestao/aviso', { aviso: a.id }) })),
    ...d.chamados.map(c => ({ ...c, texto: c.motivo, grave: 0, chave: 'c' + c.id, acao: () => api('/api/equipe/atender', { chamado: c.id }) }))];
  notificar(lista);
  const [cam, cor] = CAMERA[d.camera] || [`Câmera sem sinal ${tempo(d.camera_min)}`, '.ruim'], n = d.numeros;
  trocar(tela, h('div.linha', {}, h('h1.cresce', {}, 'Painel do gerente'), h('span.selo' + cor, {}, cam), audio ? null : botao(lembrar('painel-som') ? 'Religar o som' : 'Ligar som e avisos', '.mini', ligar)),
    h('div.numeros', {}, [['Pedidos em aberto', n.abertos], ['Atrasados', n.atrasados], ['Mesas ocupadas', `${n.ocupadas} de ${n.mesas}`], ['Grupos na fila', d.fila]].map(([t, v]) => h('div.card' + (t === 'Atrasados' && v ? '.atrasado' : ''), {}, h('div.num', {}, String(v)), h('div.mut.peq', {}, t)))),
    h('h2', {}, 'Precisa de alguém'), lista.length ? h('div.grade', { id: 'avisos' }, lista.map(a => h('div.card' + (a.grave ? '.atrasado' : ''), {}, h('h3', {}, 'Mesa ' + a.mesa), h('p', {}, a.texto), h('div.linha', {}, h('span.mut.peq', {}, tempo(a.minutos)), botao('Resolvido', '.sec.mini', async () => { await a.acao(); atualizar(); }))))) : h('p.mut', {}, 'Nenhum aviso.'),
    h('h2', {}, 'Pedidos'), h('div.etapas', {}, ETAPAS.map(([e, nome]) => { const ps = d.pedidos.filter(p => p.etapa === e).sort((a, b) => b.atrasado - a.atrasado || b.minutos - a.minutos); return h('section', {}, h('h3', {}, `${nome} (${ps.length})`), ps.length ? ps.map(p => h('article.card' + (p.atrasado ? '.atrasado' : ''), {}, h('div.linha', {}, h('b', {}, 'Mesa ' + p.mesa), p.minutos === null ? null : h('span.selo' + (p.atrasado ? '.ruim' : ''), {}, (p.atrasado ? 'atrasado, ' : '') + p.minutos + ' min')), p.itens.map(i => h('div.linha.peq', {}, h('span.cresce', {}, `${i.qtd}× ${i.nome}`, i.obs ? h('span.mut', {}, ' · ' + i.obs) : null), h('span.mut', {}, ITEM[i.status]))))) : h('p.mut.peq', {}, 'Vazio')); })),
    h('h2', {}, 'Mesas'), h('div.mesinhas', {}, d.mesas.map(m => h('div.card', {}, h('div.linha', {}, h('b', {}, m.nome), h('span.selo' + MESA[m.status][1], {}, MESA[m.status][0])), h('div.mut.peq', {}, m.vistas === null ? (m.cliente || `${m.lugares} lugares`) : `câmera vê ${m.vistas}`)))),
    h('p.mut.peq', {}, 'Os avisos tocam com esta página aberta. ', h('a', { href: '/zonas' }, 'Marcar as mesas na câmera')));
});
