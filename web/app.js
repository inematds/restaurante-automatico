// Peças comuns. Todo texto entra por textContent: nada do cliente vira HTML.
export const $ = (s, base = document) => base.querySelector(s);
export const dinheiro = c => (c / 100).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
export function h(tag, atrib = {}, ...filhos) {
  const [nome, ...classes] = tag.split('.');
  const el = document.createElement(nome || 'div');
  if (classes.length) el.className = classes.join(' ');
  for (const [k, v] of Object.entries(atrib)) {
    if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (k === 'disabled' || k === 'checked' || k === 'value') el[k] = v;
    else if (v !== null && v !== false) el.setAttribute(k, v);
  }
  el.append(...filhos.flat(Infinity).filter(f => f !== null && f !== undefined && f !== false));
  return el;
}
// replaceChildren escreve "null" na tela quando um pedaço é opcional; aqui o vazio é pulado
export const trocar = (el, ...filhos) => el.replaceChildren(...filhos.flat(Infinity).filter(f => f !== null && f !== undefined && f !== false));
const FRASES = {
  porta_vencida: 'Este código venceu. Leia de novo o QR da tela na porta.', grupo_grande: 'Grupo grande: fale com a equipe para juntarmos mesas.',
  esgotado: 'Acabou agora há pouco', codigo_errado: 'Código errado. Veja os 4 números no celular de quem entrou primeiro.',
  muitas_tentativas: 'Muitas tentativas. Espere 10 minutos ou chame a equipe.', mesa_fechada: 'Esta mesa ainda não foi aberta. Faça a entrada pelo QR da porta.',
  cozinha_ja_comecou: 'A cozinha já começou este prato.', conta_em_aberto: 'Ainda falta pagar uma parte da conta.', pedido_em_andamento: 'Ainda tem prato a caminho da mesa.',
  cupom_invalido: 'Cupom vencido, usado ou digitado errado.', ja_tem_cupom: 'Esta conta já tem um cupom.', conta_ja_tem_pagamento: 'A conta já tem pagamento. Chame a equipe.',
  conta_encerrada: 'Esta conta já foi encerrada.', nada_a_pagar: 'A conta já está paga.', tem_valor_a_devolver: 'Entrou dinheiro a mais. Chame a equipe para devolver.',
  valor_invalido: 'Confira o que foi digitado', sem_acesso: 'Senha errada ou vencida.', so_gestao: 'Só a gestão abre esta parte.', nota_ja_lancada: 'Esta nota já foi lançada.',
  xml_invalido: 'Este arquivo não é o XML de uma NF-e.', valor_diferente: 'O valor não bate com o esperado.', maior_que_o_estoque: 'Não há tudo isso no estoque.', mesa_nao_liberada: 'A mesa passou para o próximo da fila.',
};
export async function api(rota, corpo) {
  let r, d;
  try {
    r = await fetch(rota, corpo === undefined ? {} : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corpo) });
    d = await r.json();
  } catch { throw Object.assign(new Error('Sem conexão com o restaurante.'), { codigo: 'rede' }); }
  if (!r.ok) throw Object.assign(new Error((FRASES[d.erro] || 'Não deu certo (' + d.erro + ')') + (d.prato ? ': ' + d.prato : '') + (d.campo ? ': ' + d.campo : '')), { codigo: d.erro, dados: d });
  return d;
}
let tempo;
export function recado(texto, ruim) {
  const r = $('#recado') || document.body.appendChild(h('div', { id: 'recado', role: 'status' }));
  r.className = ruim ? 'ruim' : ''; r.textContent = texto;
  clearTimeout(tempo); tempo = setTimeout(() => { r.textContent = ''; }, ruim ? 6000 : 3000);
}
// Botão que faz uma ação: trava enquanto envia, para toque duplo não pedir duas vezes
export function botao(texto, classe, acao, extra = {}) {
  return h('button' + classe, { type: 'button', ...extra, onclick: async ev => {
    const b = ev.currentTarget; b.disabled = true;
    try { await acao(); } catch (e) { recado(e.message, true); } finally { b.disabled = false; }
  } }, texto);
}
// Só redesenha quando os dados mudam e ninguém está digitando
export function repetir(buscar, desenhar, ms = 3000) {
  let antes;
  const rodar = async (forcar) => {
    try {
      const d = await buscar(), s = JSON.stringify(d), foco = document.activeElement;
      if (forcar === true || (s !== antes && !(foco && /INPUT|TEXTAREA|SELECT/.test(foco.tagName)))) { antes = s; desenhar(d); }
    } catch (e) { if (e.codigo === 'sem_acesso') location.href = '/entrar?volta=' + location.pathname; else recado(e.message, true); }
  };
  rodar(true); setInterval(rodar, ms);
  return () => rodar(true);
}
export function menu(atual) {
  const links = [['Painel', '/painel'], ['Porta', '/porta'], ['Salão', '/salao'], ['Cozinha', '/cozinha'], ['Caixa', '/caixa'], ['Gestão', '/gestao']];
  document.body.prepend(h('header.topo', {}, h('b', {}, 'Restaurante automático'), links.map(([n, u]) => h('a' + (u === atual ? '.on' : ''), { href: u }, n))));
}
export const guardar = (k, v) => { try { v === null ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch { /* navegador sem memória: segue só nesta tela */ } };
export const lembrar = k => { try { return localStorage.getItem(k); } catch { return null; } };
