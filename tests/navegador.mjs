// Percurso completo no navegador: porta → mesa → pedido → cozinha → salão → Pix → caixa → limpeza → gestão.
// Uso: PLAYWRIGHT=<pasta do playwright> node tests/navegador.mjs http://127.0.0.1:8090 <senha da gestão> <pasta dos prints>
const { chromium } = await import((process.env.PLAYWRIGHT || 'playwright') + (process.env.PLAYWRIGHT ? '/index.mjs' : ''));
const [, , base, senha, pasta] = process.argv;
const nav = await chromium.launch(), erros = [];
const abrir = async (w, h, o = {}) => { const c = await nav.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 2, ...o }); const p = await c.newPage(); p.on('pageerror', e => erros.push(e.message)); p.on('console', m => m.type() === 'error' && erros.push(m.text())); return p; };
const foto = (p, n, full) => p.screenshot({ path: `${pasta}/${n}.png`, fullPage: !!full });
const larg = async (p, n) => { if (await p.evaluate(() => /\b(null|undefined|NaN)\b/.test(document.body.innerText))) erros.push(n + ': valor vazio escrito na tela'); const s = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth); if (s > 0) erros.push(`${n}: rolagem lateral de ${s}px`); };
const eq = await abrir(1366, 820), cel = await abrir(390, 800, { isMobile: true, hasTouch: true }), amigo = await abrir(360, 760, { isMobile: true });
await eq.goto(base + '/porta'); await eq.fill('input', senha); await eq.click('button'); await eq.waitForSelector('.qr img'); await eq.waitForLoadState('networkidle'); await foto(eq, '1-porta');
await cel.goto(await eq.getAttribute('a.mut.peq', 'href')); await cel.fill('input[autocomplete=given-name]', 'Helena'); await foto(cel, '2-entrada'); await larg(cel, 'entrada'); await cel.click('button');
await cel.waitForSelector('.prato'); await larg(cel, 'cardapio'); await foto(cel, '3-cardapio');
const mesa = (await cel.textContent('h1')).trim(), codigo = (await cel.textContent('.selo')).replace(/\D/g, '');
await cel.click('[aria-label="Pôr Massa ao creme"]'); await cel.click('[aria-label="Pôr Limonada"]'); await cel.click('[aria-label="Pôr Limonada"]');
await cel.click('text=/Ver pedido/'); await cel.fill('#obs-massa-creme', 'sem pimenta'); await foto(cel, '4-pedido'); await cel.click('text=Mandar para a cozinha'); await cel.waitForSelector('text=Na fila da cozinha');
await eq.goto(base + '/qrcodes'); await foto(eq, '5-qrcodes');
await eq.goto(base + '/cozinha'); const t = eq.locator('article', { has: eq.locator(`h3:text-is("${mesa}")`) }); await t.waitFor(); await foto(eq, '6-cozinha');
for (const n of ['Começar', 'Pronto']) for (let i = 0; i < 2; i++) { const b = t.locator(`button:text-is("${n}")`); const q = await b.count(); await b.first().click(); await eq.waitForFunction(([m, n, q]) => { const a = [...document.querySelectorAll('article')].find(x => x.querySelector('h3').textContent === m); return !a || [...a.querySelectorAll('button')].filter(b => b.textContent === n).length < q; }, [mesa, n, q]); }
await eq.goto(base + '/salao'); await eq.waitForSelector('text=Entreguei'); await foto(eq, '7-salao', true); await larg(eq, 'salao');
for (let i = 0; i < 2; i++) { const b = eq.locator('.card', { has: eq.locator(`h3:text-is("${mesa}")`) }).locator('text=Entreguei'); const q = await b.count(); await b.first().click(); await eq.waitForFunction(([m, q]) => [...document.querySelectorAll('.card')].filter(c => c.querySelector('h3')?.textContent === m && /Entreguei/.test(c.textContent)).length < q, [mesa, q]); }
await cel.waitForFunction(() => (document.body.textContent.match(/Entregue/g) || []).length === 2); await cel.fill('input[type=number]', '1'); await cel.click('text=Gerar a minha parte'); await cel.waitForSelector('.copia'); await cel.waitForLoadState('networkidle'); await foto(cel, '8-pix', true); await larg(cel, 'conta');
await eq.goto(base + '/caixa'); await eq.waitForSelector('text=Caiu na conta'); await foto(eq, '9-caixa', true); await eq.click('text=Caiu na conta');
await cel.waitForSelector('text=Estamos saindo'); await cel.click('text=Estamos saindo'); await cel.waitForSelector('text=Obrigado pela visita'); await larg(cel, 'saída'); await foto(cel, '10-cupom');
await eq.goto(base + '/salao'); const m = eq.locator('.card', { has: eq.locator(`h3:text-is("${mesa}")`) }).locator('text=Está limpa'); await m.click();
await eq.goto(base + '/gestao'); await eq.waitForSelector('table'); await foto(eq, '11-gestao', true); await larg(eq, 'gestao');
await eq.setViewportSize({ width: 390, height: 800 }); for (const r of ['gestao', 'caixa', 'salao', 'cozinha']) { await eq.goto(base + '/' + r); await eq.waitForSelector('h1'); await larg(eq, r + ' no celular'); }
await amigo.goto(base + '/m/errado'); await amigo.fill('input', '1234'); await amigo.click('button'); await amigo.waitForSelector('#recado.ruim');
console.log(erros.filter(e => !/404|403|409/.test(e)).length ? erros : `PERCURSO OK (${mesa}, código ${codigo.length} números)`); await nav.close(); process.exit(erros.filter(e => !/404|403|409/.test(e)).length ? 1 : 0);
