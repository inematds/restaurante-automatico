import { $, trocar, h, api, botao, repetir, menu, recado } from './app.js';
menu('/salao'); const tela = $('#tela'); const NOMES = { livre: ['Livre', '.ok'], ocupada: ['Ocupada', '.amb'], limpeza: ['Limpar', '.ruim'], chamando: ['Guardada para a fila', ''] };
const atualizar = repetir(() => api('/api/salao'), d => trocar(tela, h('h1', {}, 'Salão'),
  h('h2', {}, 'Levar para a mesa'), d.levar.length ? h('div.grade', {}, d.levar.map(i => h('div.card', {}, h('h3', {}, 'Mesa ' + i.mesa), h('p', {}, `${i.qtd}× ${i.nome}`), h('p.mut.peq', {}, `pronto há ${i.minutos} min`), botao('Entreguei', '.mini', async () => { await api('/api/equipe/avancar', { item: i.id }); atualizar(); })))) : h('p.mut', {}, 'Nada pronto agora.'),
  h('h2', {}, 'Mesa chamando'), d.chamados.length ? h('div.grade', {}, d.chamados.map(c => h('div.card', {}, h('h3', {}, 'Mesa ' + c.mesa), h('p', {}, c.motivo), h('p.mut.peq', {}, `há ${c.minutos} min`), botao('Atendi', '.mini', async () => { await api('/api/equipe/atender', { chamado: c.id }); atualizar(); })))) : h('p.mut', {}, 'Ninguém chamando.'),
  h('h2', {}, 'Fila na porta'), d.fila.length ? h('div.card.lista', {}, d.fila.map(f => h('div.linha', {}, h('span', {}, `${f.nome}, ${f.pessoas} pessoa(s)`), h('span.selo', {}, f.status === 'chamada' ? 'chamada' : `${f.minutos} min`)))) : h('p.mut', {}, 'Sem fila.'),
  h('h2', {}, 'Mesas'), h('div.grade', {}, d.mesas.map(m => h('div.card', {}, h('div.linha', {}, h('h3', {}, 'Mesa ' + m.nome), h('span.selo' + NOMES[m.status][1], {}, NOMES[m.status][0])), h('p.mut', {}, m.cliente ? `${m.cliente}, ${m.pessoas} pessoa(s)` : `${m.lugares} lugares`),
    m.status === 'limpeza' ? botao('Está limpa', '.mini', async () => { await api('/api/equipe/limpa', { mesa: m.id }); atualizar(); }) : m.status === 'livre' ? botao('Abrir sem celular', '.sec.mini', async () => abrir(m)) : m.status === 'ocupada' ? botao('Lançar pedido', '.sec.mini', async () => lancar(m)) : null)))));
function abrir(m) {
  const nome = h('input', { maxlength: 60 }), n = h('input', { type: 'number', min: 1, max: 99, value: m.lugares });
  trocar(tela, h('h1', {}, 'Abrir a mesa ' + m.nome), h('label', {}, 'Nome', nome), h('label', {}, 'Pessoas', n), botao('Abrir', '', async () => { await api('/api/equipe/abrir', { mesa: m.id, nome: nome.value, pessoas: +n.value }); nome.blur(); atualizar(); }), ' ', botao('Voltar', '.sec', async () => atualizar())); nome.focus();
}
async function lancar(m) {
  const { pratos } = await api('/api/cardapio'), linhas = pratos.map(p => ({ p, n: h('input', { type: 'number', min: 0, max: p.disponivel, value: 0, style: 'width:90px' }), o: h('input', { maxlength: 140, placeholder: 'observação' }) }));
  trocar(tela, h('h1', {}, 'Pedido da mesa ' + m.nome), h('div.card.lista', {}, linhas.map(l => h('div.linha', {}, h('span.cresce', {}, l.p.nome + (l.p.disponivel ? '' : ' (acabou)')), l.n, l.o))), h('p', {}, botao('Mandar para a cozinha', '', async () => { const itens = linhas.filter(l => +l.n.value > 0).map(l => ({ prato: l.p.id, qtd: +l.n.value, obs: l.o.value })); await api('/api/equipe/pedir', { estadia: m.estadia, itens }); recado('Pedido na cozinha'); document.activeElement.blur(); atualizar(); }), ' ', botao('Voltar', '.sec', async () => { document.activeElement.blur(); atualizar(); })));
  linhas[0].n.focus();
}
