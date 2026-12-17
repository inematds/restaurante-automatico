// Marca na foto do salão onde fica cada mesa. A foto fica só neste navegador; vão para o servidor apenas os cantos.
import { $, trocar, h, api, botao, menu, recado } from './app.js';
menu('/painel'); const tela = $('#tela'), { mesas, nomes } = await api('/api/gestao/zonas'), zonas = structuredClone(mesas);
const quadro = h('canvas', { 'aria-label': 'Foto do salão' }), ctx = quadro.getContext('2d'), foto = new Image(); let pontos = [];
const escolha = h('select', { onchange: () => { pontos = []; pintar(); } }, nomes.map(m => h('option', { value: m.id }, 'Mesa ' + m.nome)));
const resumo = h('p.mut');
function pintar() {
  const { width: w, height: a } = quadro; ctx.clearRect(0, 0, w, a); if (foto.width) ctx.drawImage(foto, 0, 0, w, a);
  const forma = (z, cor, nome) => { if (!z.length) return; ctx.beginPath(); z.forEach(([x, y], i) => ctx[i ? 'lineTo' : 'moveTo'](x * w, y * a)); ctx.closePath(); ctx.strokeStyle = cor; ctx.lineWidth = 4; ctx.stroke(); for (const [x, y] of z) { ctx.fillStyle = cor; ctx.fillRect(x * w - 5, y * a - 5, 10, 10); } if (nome) { ctx.font = 'bold 22px sans-serif'; ctx.fillText(nome, z[0][0] * w + 8, z[0][1] * a - 10); } };
  for (const [id, z] of Object.entries(zonas)) forma(z, '#4ade80', nomes.find(m => m.id === id)?.nome); forma(pontos, '#FACC15');
  resumo.textContent = `${Object.keys(zonas).length} de ${nomes.length} mesas marcadas.`;
}
foto.onload = () => { quadro.width = 1120; quadro.height = Math.round(1120 * foto.height / foto.width); pintar(); };
quadro.addEventListener('click', e => { if (!foto.width) return; const r = quadro.getBoundingClientRect(); pontos.push([(e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height].map(v => Math.min(1, Math.max(0, +v.toFixed(4))))); if (pontos.length === 4) { zonas[escolha.value] = pontos; pontos = []; const i = escolha.selectedIndex; if (i < nomes.length - 1) escolha.selectedIndex = i + 1; } pintar(); });
const arquivo = h('input', { type: 'file', accept: 'image/*', onchange: () => { const f = arquivo.files[0]; if (!f) return; const l = new FileReader(); l.onload = () => { foto.src = l.result; }; l.readAsDataURL(f); } });
trocar(tela, h('h1', {}, 'Mesas na câmera'), h('p', {}, 'Escolha a foto do salão e toque nos 4 cantos da área de cada mesa, incluindo as cadeiras.'), h('p.mut.peq', {}, 'A foto não sai deste aparelho. Só os cantos são guardados.'),
  h('label', {}, 'Foto do salão', arquivo), h('label', {}, 'Mesa que vou marcar', escolha), quadro, resumo,
  botao('Guardar', '', async () => { await api('/api/gestao/zonas', { mesas: zonas }); recado('Guardado. Reinicie o programa da câmera.'); }), ' ', botao('Apagar esta mesa', '.sec', async () => { delete zonas[escolha.value]; pontos = []; pintar(); }));
pintar();
