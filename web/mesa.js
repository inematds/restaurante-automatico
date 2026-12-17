import { $, trocar, h, api, dinheiro, recado, botao, repetir, lembrar } from './app.js';
const chave = lembrar('mesa'), tela = $('#tela'), cesta = new Map(), obs = new Map();
let aba = 'cardapio', dados, pratos = [], pix = null, partes = null;
const ESTADO = { novo: ['Na fila da cozinha', ''], preparando: ['Preparando', '.amb'], pronto: ['Saindo para a mesa', '.ok'], entregue: ['Entregue', ''] };
if (!chave) trocar(tela, h('h1', {}, 'Nenhuma mesa aberta'), h('p', {}, 'Leia o QR da porta para fazer a entrada.'));
else {
  const atualizar = repetir(async () => { const [m, c] = await Promise.all([api('/api/mesa?chave=' + encodeURIComponent(chave)), api('/api/cardapio')]); return { m, c: c.pratos }; }, d => { if (dados && d.m.conta.pago !== dados.conta.pago) pix = null; dados = d.m; pratos = d.c; desenhar(); });
  const total = () => [...cesta].reduce((s, [id, n]) => s + n * (pratos.find(p => p.id === id)?.preco || 0), 0);
  const ir = a => () => { aba = a; desenhar(); scrollTo(0, 0); };
  function somar(id, n) { const v = Math.max(0, (cesta.get(id) || 0) + n); v ? cesta.set(id, v) : cesta.delete(id); desenhar(); }
  async function pedir() {
    const itens = [...cesta].map(([prato, qtd]) => ({ prato, qtd, obs: obs.get(prato) || '' }));
    await api('/api/pedir', { chave, itens }); cesta.clear(); obs.clear(); aba = 'conta'; recado('Pedido na cozinha'); await atualizar();
  }
  const frase = p => p.desconto_qr_pct ? `Pedindo pelo celular, você ganha ${p.desconto_qr_pct}% de desconto.` : p.taxa_servico_pct ? `Pedido pelo celular não paga a taxa de ${p.taxa_servico_pct}%.` : 'Aqui não tem taxa de serviço. O preço do cardápio é o preço final.';
  function desenhar() {
    const c = dados.conta, topo = h('div', {}, h('div.linha', {}, h('h1', {}, 'Mesa ' + dados.mesa), h('span.selo', {}, 'código ' + dados.codigo)), h('p.mut.peq', {}, 'Mais gente na mesa? Leiam o QR da mesa e digitem este código.'));
    if (dados.encerrada) return trocar(tela, h('h1', {}, 'Obrigado pela visita!'), dados.cupom_ganho ? h('div.card.centro', {}, h('p', {}, 'Na próxima, você tem'), h('p.grande', {}, dinheiro(dados.cupom_ganho.valor)), h('p', {}, 'Cupom ', h('b', {}, dados.cupom_ganho.codigo)), h('p.mut', {}, 'Vale até ' + dados.cupom_ganho.valido_ate.split('-').reverse().join('/') + '. Tire uma foto desta tela.')) : null);
    const corpo = aba === 'cardapio' ? cardapio() : aba === 'cesta' ? verCesta() : conta(c);
    trocar(tela, topo, ...corpo, h('div.barra', {}, h('div', {}, aba === 'cardapio' ? h('button.sec', { onclick: ir('conta') }, 'Conta ' + dinheiro(c.falta)) : h('button.sec', { onclick: ir('cardapio') }, 'Cardápio'),
      aba === 'cesta' ? botao('Mandar para a cozinha', '', pedir, { disabled: !cesta.size }) : cesta.size ? h('button', { onclick: ir('cesta') }, 'Ver pedido ' + dinheiro(total())) : h('button.sec', { onclick: ir('ajuda') }, 'Chamar alguém'))));
  }
  function cardapio() {
    const cats = [...new Set(pratos.map(p => p.categoria))];
    return [h('p.aviso', {}, frase(dados.politica)), ...cats.map(cat => h('section', {}, h('h2', {}, cat), pratos.filter(p => p.categoria === cat).map(p => h('div.prato', {}, h('span.emo', { 'aria-hidden': 'true' }, p.emoji),
      h('div', {}, h('h3', {}, p.nome), h('div.mut.peq', {}, p.descricao), h('div', {}, dinheiro(p.preco), h('span.mut.peq', {}, p.disponivel ? ` · cerca de ${p.minutos} min` : ' · acabou hoje'))),
      h('div.qtd', {}, cesta.get(p.id) ? [h('button.sec', { onclick: () => somar(p.id, -1), 'aria-label': 'Tirar ' + p.nome }, '−'), h('b', {}, String(cesta.get(p.id)))] : null,
        h('button', { onclick: () => somar(p.id, 1), disabled: (cesta.get(p.id) || 0) >= p.disponivel, 'aria-label': 'Pôr ' + p.nome }, '+'))))))];
  }
  function verCesta() {
    return [h('h2', {}, 'Seu pedido'), ...[...cesta].map(([id, n]) => { const p = pratos.find(x => x.id === id); return h('div.card', { style: 'margin-bottom:10px' }, h('div.linha', {}, h('b', {}, `${n}× ${p.nome}`), dinheiro(n * p.preco)), h('label.peq', {}, 'Observação ou alergia', h('input', { id: 'obs-' + id, maxlength: 140, placeholder: 'ex.: sem queijo', value: obs.get(id) || '', oninput: ev => obs.set(id, ev.target.value) })), botao('Tirar', '.sec.mini', async () => { cesta.delete(id); if (!cesta.size) aba = 'cardapio'; desenhar(); })); }), h('div.linha', {}, h('b', {}, 'Total deste pedido'), h('b', {}, dinheiro(total())))];
  }
  function conta(c) {
    if (aba === 'ajuda') return [h('h2', {}, 'Chamar alguém da equipe'), h('p.mut', {}, 'Uma pessoa vem até a mesa. Não custa nada.'), ...['Quero pedir com uma pessoa', 'Cardápio de papel', 'Talheres ou guardanapo', 'Tirar uma dúvida', 'Pagar no cartão ou em dinheiro'].map(m => h('p', {}, botao(dados.chamados.includes(m) ? m + ' (já avisamos)' : m, '.sec.cheio', async () => { await api('/api/chamar', { chave, motivo: m }); recado('Alguém já vem'); await atualizar(); })))];
    const r = (n, v) => h('div.linha', {}, h('span', {}, n), h('span', {}, v)), dividir = h('input', { type: 'number', min: 1, max: 30, value: partes || dados.pessoas, oninput: ev => { partes = ev.target.value; } }), cupom = h('input', { maxlength: 20 });
    return [h('h2', {}, 'Conta'), h('div.card.lista', {}, c.itens.length ? c.itens.map(i => h('div.linha', {}, h('div.cresce', {}, `${i.qtd}× ${i.nome}`, h('div', {}, h('span.selo' + ESTADO[i.status][1], {}, ESTADO[i.status][0]), ' ', i.status === 'novo' && !c.pago ? botao('Desistir', '.sec.mini', async () => { await api('/api/item/desistir', { chave, item: i.id }); await atualizar(); }) : null)), h('span', {}, dinheiro(i.preco * i.qtd)))) : h('p.mut', {}, 'Nada pedido ainda.')),
      h('div.card', { style: 'margin-top:12px' }, r('Itens', dinheiro(c.subtotal)), c.desconto_qr ? r('Desconto do celular', '− ' + dinheiro(c.desconto_qr)) : null, c.cupom ? r('Cupom', '− ' + dinheiro(c.cupom)) : null,
        c.taxa_oferecida ? h('div.linha', {}, h('span', {}, 'Serviço (opcional)'), h('span', {}, dinheiro(c.taxa), ' ', botao(c.taxa ? 'Tirar' : 'Pôr', '.sec.mini', async () => { await api('/api/taxa', { chave, com_taxa: !c.taxa }); await atualizar(); }))) : null,
        c.pago ? r('Já pago', dinheiro(c.pago)) : null, h('div.linha', {}, h('b', {}, c.falta || !c.total ? 'Falta pagar' : 'Conta paga'), h('span.num', {}, dinheiro(c.falta)))),
      c.falta ? h('div.card', { style: 'margin-top:12px' }, h('h3', {}, 'Pagar com Pix'), pix ? mostraPix() : [h('label', {}, 'Dividir em quantas pessoas?', dividir), botao('Gerar a minha parte', '.cheio', async () => { pix = await api('/api/pix', { chave, valor: Math.min(c.falta, Math.ceil(c.total / Math.max(1, Math.min(30, +dividir.value || 1)))) }); desenhar(); })], h('p.mut.peq', {}, 'Cartão ou dinheiro: use "Chamar alguém".')) : null,
      !c.pago && c.falta && !c.cupom ? h('div.card', { style: 'margin-top:12px' }, h('label', {}, 'Tem cupom da última visita?', cupom), botao('Usar cupom', '.sec', async () => { await api('/api/cupom', { chave, codigo: cupom.value }); cupom.blur(); await atualizar(); })) : null,
      c.total && !c.falta ? h('p', {}, botao('Estamos saindo', '.cheio', async () => { await api('/api/sair', { chave }); await atualizar(); })) : null, h('p', {}, h('button.sec.cheio', { onclick: ir('ajuda') }, 'Chamar alguém'))];
  }
  function mostraPix() {
    return [h('p.centro', {}, h('b', {}, dinheiro(pix.valor))), h('div.qr.centro', {}, h('img', { alt: 'QR do Pix', src: '/api/qr.svg?texto=' + encodeURIComponent(pix.copia_e_cola) })), h('p.copia', {}, pix.copia_e_cola),
      botao('Copiar o código Pix', '.cheio', async () => { try { await navigator.clipboard.writeText(pix.copia_e_cola); recado('Copiado. Cole no app do banco.'); } catch { recado('Segure o código acima para copiar.', true); } }), h('p.mut.peq', {}, 'A conta muda sozinha quando o pagamento for confirmado.'), botao('Gerar outro', '.sec.cheio', async () => { pix = null; desenhar(); })];
  }
}
