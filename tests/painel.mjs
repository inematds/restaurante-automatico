// Painel do gerente com a câmera simulada: chegada, saída com conta aberta, mão levantada e marcação das mesas.
// Uso: PLAYWRIGHT=<pasta> node tests/painel.mjs <demo com tempos curtos de câmera> <senha da gestão> <token da câmera> <pasta dos prints>
const { chromium } = await import((process.env.PLAYWRIGHT || 'playwright') + (process.env.PLAYWRIGHT ? '/index.mjs' : ''));
const [, , base, senha, token, pasta] = process.argv, erros = [];
const nav = await chromium.launch(), p = await (await nav.newContext({ viewport: { width: 1366, height: 900 } })).newPage();
p.on('pageerror', e => erros.push(e.message));
p.on('console', m => m.type() === 'error' && erros.push(m.text()));
const ver = async n => {
  const s = await p.evaluate(() => [document.documentElement.scrollWidth - innerWidth, /\b(null|undefined|NaN)\b/.test(document.body.innerText)]);
  if (s[0] > 0 || s[1]) erros.push(`${n}: rolagem ${s[0]}, vazio ${s[1]}`);
  await p.screenshot({ path: `${pasta}/${n}.png`, fullPage: true });
};
const camera = async (seg, mesas) => {
  for (let i = 0; i < seg * 2; i++) {
    const r = await fetch(base + '/api/camera/leitura', { method: 'POST', headers: { 'X-Camera': token }, body: JSON.stringify({ mesas }) });
    if (!r.ok) throw Error('leitura ' + r.status);
    await new Promise(f => setTimeout(f, 500));
  }
};
try {
  await p.goto(base + '/painel'); await p.fill('input', senha); await p.click('button');
  await p.waitForSelector('.etapas'); await p.click('text=Ligar som e avisos');
  await camera(8, [{ mesa: 'm2', pessoas: 2, mao: false }, { mesa: 'm3', pessoas: 0, mao: false }, { mesa: 'm5', pessoas: 4, mao: true }, { mesa: 'm1', pessoas: 2, mao: false }]);
  for (const t of ['Sentaram sem fazer a entrada: 2 pessoas', 'Todos saíram e a conta tem', 'Mão levantada', 'Câmera vendo', 'câmera vê 4']) await p.waitForSelector(`text=${t}`, { timeout: 6000 });
  await ver('12-painel');
  const q = await p.locator('#avisos .card').count();
  await p.locator('#avisos button').first().click();
  await p.waitForFunction(q => document.querySelectorAll('#avisos .card').length === q - 1, q);
  await p.goto(base + '/salao'); await p.waitForSelector('text=Mão levantada');
  await p.goto(base + '/zonas'); await p.setInputFiles('input[type=file]', pasta + '/7-salao.png');
  await p.waitForFunction(() => document.querySelector('canvas').width === 1120);
  const c = await p.locator('canvas').boundingBox();
  for (const [x, y] of [[.1, .1], [.3, .1], [.3, .3], [.1, .3]]) await p.locator('canvas').click({ position: { x: x * c.width, y: y * c.height } });
  await p.waitForSelector('text=1 de 7 mesas marcadas'); await p.click('text=Guardar'); await p.waitForSelector('text=Guardado.');
  await ver('13-zonas');
  const z = await (await fetch(base + '/api/camera/zonas', { headers: { 'X-Camera': token } })).json();
  if (z.mesas.m1?.length !== 4) erros.push('zona não guardada');
  await p.setViewportSize({ width: 390, height: 800 });
  for (const r of ['painel', 'zonas']) { await p.goto(`${base}/${r}`); await p.waitForSelector('h2, canvas'); await ver('14-cel-' + r); }
} catch (e) { erros.push(e.message); }
console.log(erros.length ? erros : 'PAINEL OK');
await nav.close();
process.exit(erros.length ? 1 : 0);
