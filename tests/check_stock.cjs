/* Dashboard e inventário: fixtures em memória, sem PostgreSQL ou gravação real. */
const assert = require('node:assert/strict');
const {spawn} = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {chromium} = require('playwright');

(async () => {
  const root = path.resolve(__dirname, '..');
  const server = spawn(path.join(root, 'venv', 'Scripts', 'python.exe'),
    [path.join(__dirname, 'preview_pages.py')], {stdio: ['ignore', 'pipe', 'pipe']});
  let browser;
  try {
    const port = await new Promise((resolve, reject) => {
      let output = '';
      const timeout = setTimeout(() => reject(Error('Preview não iniciou')), 15000);
      server.stdout.on('data', chunk => {
        output += chunk;
        const match = output.match(/PORT=(\d+)/);
        if (match) { clearTimeout(timeout); resolve(match[1]); }
      });
      server.on('error', error => { clearTimeout(timeout); reject(error); });
      server.on('exit', code => { clearTimeout(timeout); reject(Error(`Preview encerrou: ${code}`)); });
    });
    browser = await chromium.launch({channel: 'msedge', headless: true});
    const page = await browser.newPage({viewport: {width: 1440, height: 1000}});
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.route('https://fonts.googleapis.com/**', route => route.abort());
    await page.route('https://fonts.gstatic.com/**', route => route.abort());
    const base = `http://127.0.0.1:${port}`;
    const today = new Intl.DateTimeFormat('sv-SE', {timeZone: 'America/Sao_Paulo'}).format(new Date());
    const date = offset => new Date(Date.parse(`${today}T12:00:00Z`) + offset * 86400000).toISOString().slice(0, 10);
    const days = [-1, 0, 7, 8, 15, 16, 30, 31, -2];
    const fixtures = days.map((d, index) => ({id: index + 1,
      product_id: index < 5 ? 1 : index < 8 ? 2 : 3,
      name: index < 5 ? 'Leite de teste' : index < 8 ? 'Arroz de teste' : 'Produto sem saldo',
      barcode: index < 5 ? '0012345678901' : '', category: index < 5 ? 'Laticínios' : 'Mercearia',
      lot: `L${index + 1}`, quantity: index === 8 ? 0 : index + 2, cost: '2.00', expiry: date(d)}));
    let stock = fixtures;
    let fail = false;
    await page.route('**/api/produtos', route => route.fulfill({status: fail ? 503 : 200,
      contentType: 'application/json', body: JSON.stringify(fail ? {erro: 'Falha simulada de leitura.'} : stock)}));
    await page.route('**/api/catalogo', route => route.fulfill({status: fail ? 503 : 200,
      contentType: 'application/json', body: JSON.stringify(fail ? {erro: 'Falha simulada de leitura.'} :
        [...new Map(stock.map(item => [item.product_id, {id: item.product_id, name: item.name,
          category: item.category, barcode: item.barcode, active: true}])).values()])}));
    const open = async route => {
      await page.goto(base + route);
      await page.locator('.status-pill').filter({hasText: /Registros carregados|Nenhum produto cadastrado|Não foi possível carregar/}).waitFor({state: 'attached'});
    };
    const rowCount = async expected => assert.equal(await page.locator('#products-table tr').count(), expected);
    await open('/painel');
    assert.equal(await page.locator('#stat-products').textContent(), '3');
    assert.equal(await page.locator('#stat-expiring').textContent(), '4');
    assert.equal(await page.locator('#stat-expired').textContent(), '1');
    assert.match(await page.locator('#stat-risk').textContent(), /36,00/);
    assert.equal(await page.locator('#distribution-total').textContent(), '8');
    assert.deepEqual(await page.locator('.legend-count').allTextContents(), ['1 (12,5%)', '2 (25%)', '2 (25%)', '3 (37,5%)']);
    assert.equal(await page.locator('#dashboard-expiring tr').count(), 5);
    assert.equal(await page.locator('#dashboard-expiring a').filter({hasText: 'Registrar baixa'}).count(), 5);
    assert.equal(await page.locator('.recent-history tbody tr').count(), 5);
    assert.deepEqual((await page.locator('.nav a').allTextContents()).map(value => value.trim().replace(/^[▦▤]\s*/, '')), ['Visão geral', 'Inventário']);
    const layout = await page.evaluate(() => {
      const box = selector => document.querySelector(selector).getBoundingClientRect().toJSON();
      return {banner: box('.operational-banner'), chart: box('.expiry-distribution'),
        top: box('.dashboard-overview'), stats: box('.stats-grid'),
        priorities: box('.expiring-panel'), history: box('.recent-history')};
    });
    assert.ok(layout.banner.right < layout.chart.left, 'Coroa ao lado do banner');
    assert.ok(Math.abs(layout.banner.height - 230) < 1, 'Banner com altura aprovada de 230 px no desktop');
    assert.ok(layout.banner.width / layout.top.width > .5 && layout.banner.width / layout.top.width < .65);
    assert.ok(layout.stats.top >= layout.top.bottom);
    assert.ok(Math.abs(layout.priorities.width - layout.history.width) < 1);
    assert.ok(Math.abs(layout.priorities.width - layout.top.width) < 1);
    await page.getByRole('link', {name: /Próximos.*8 a 15/}).click();
    await page.locator('#inventory-filter-summary').filter({hasText: '2 de 9'}).waitFor();
    await rowCount(2);
    assert.equal(await page.locator('#inventory-expiry-filter').inputValue(), '8-15');
    assert.equal(await page.locator('#inventory-stock-filter').inputValue(), 'com-saldo');
    await page.reload();
    await page.locator('#inventory-filter-summary').filter({hasText: '2 de 9'}).waitFor();
    const expiry = page.getByRole('combobox', {name: 'Validade', exact: true});
    for (const [filter, count] of [['vencidos', 1], ['7', 2], ['8-15', 2], ['15', 4], ['30', 6], ['mais15', 3], ['atencao', 5]]) {
      await expiry.selectOption(filter);
      await rowCount(count);
    }
    await page.getByRole('button', {name: 'Limpar filtros'}).click();
    await rowCount(9);
    assert.ok(await page.locator('#product-search').evaluate(el => el === document.activeElement));
    await page.getByRole('searchbox').fill('001234');
    await rowCount(5);
    await page.getByRole('combobox', {name: 'Categoria', exact: true}).selectOption('Mercearia');
    await rowCount(0);
    assert.ok(await page.locator('#products-empty').isVisible());
    await page.getByRole('button', {name: 'Limpar filtros'}).click();
    await page.getByRole('searchbox').fill('L4');
    await rowCount(1);
    await page.getByRole('button', {name: 'Limpar filtros'}).click();
    await page.getByRole('combobox', {name: 'Saldo', exact: true}).selectOption('zerado');
    await rowCount(1);
    assert.equal(await page.locator('#products-table a').filter({hasText: 'Registrar baixa'}).count(), 0);
    for (const legacy of ['/validade?filtro=vencidos', '/validade.html?filtro=vencidos']) {
      await open(legacy);
      assert.equal(new URL(page.url()).pathname, '/produtos');
      assert.equal(await expiry.inputValue(), 'vencidos');
      await rowCount(1);
    }
    const consultation = page.url();
    await page.getByRole('link', {name: 'Registrar baixa do lote L1 de Leite de teste', exact: true}).click();
    await page.locator('.discard-lot-data').waitFor();
    await page.getByRole('spinbutton').fill('2');
    await page.getByRole('combobox', {name: 'Motivo da baixa'}).selectOption('avaria');
    await page.route('**/api/lotes/1/baixas', route => route.fulfill({status: 200, contentType: 'application/json', body: '{}'}));
    await page.getByRole('button', {name: 'Confirmar baixa', exact: true}).click();
    await page.getByRole('link', {name: 'Voltar ao inventário'}).click();
    await page.locator('#inventory-filter-summary').filter({hasText: '1 de 9'}).waitFor();
    assert.equal(page.url(), consultation);
    // Os dois modais mantêm foco no diálogo e devolvem ao acionador.
    await page.getByRole('button', {name: 'Cadastrar produto', exact: true}).click();
    await page.locator('#product-modal input[name="name"]').waitFor();
    await page.keyboard.press('Shift+Tab');
    assert.ok(await page.getByRole('button', {name: 'Fechar', exact: true}).first().evaluate(el => el === document.activeElement));
    await page.keyboard.press('Shift+Tab');
    assert.ok(await page.getByRole('button', {name: 'Salvar cadastro'}).evaluate(el => el === document.activeElement));
    await page.keyboard.press('Escape');
    assert.ok(await page.locator('#open-form').evaluate(el => el === document.activeElement));
    await page.getByRole('button', {name: 'Adicionar lote ao produto Leite de teste'}).click();
    await page.keyboard.press('Shift+Tab');
    await page.keyboard.press('Shift+Tab');
    assert.ok(await page.getByRole('button', {name: 'Confirmar entrada'}).evaluate(el => el === document.activeElement));
    await page.keyboard.press('Escape');
    assert.ok(await page.locator('.add-lot-btn').evaluate(el => el === document.activeElement));
    const screenshots = fs.mkdtempSync(path.join(os.tmpdir(), 'valida-estoque-'));
    for (const route of ['/painel', '/produtos']) {
      for (const width of [1440, 1366, 1024, 768, 390, 320]) {
        await page.setViewportSize({width, height: 1000});
        await open(route);
        assert.equal(await page.getByRole('table').count(), route === '/painel' ? 2 : 1, `Semântica das tabelas: ${route}/${width}`);
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `Transbordamento: ${route}/${width}`);
        if (width < 761 && route === '/painel') {
          const ordered = await page.evaluate(() => document.querySelector('.expiry-distribution').getBoundingClientRect().top >= document.querySelector('.operational-banner').getBoundingClientRect().bottom);
          assert.ok(ordered, 'Componentes empilhados no celular');
        }
        if ([1440, 390, 320].includes(width)) await page.screenshot({path: path.join(screenshots, `${route.slice(1)}-${width}.png`), fullPage: true});
      }
      await page.evaluate(() => {
        const sizes = [...document.querySelectorAll('.main-content, .main-content *')].map(el => [el, parseFloat(getComputedStyle(el).fontSize)]);
        sizes.forEach(([el, size]) => { el.style.fontSize = `${size * 2}px`; });
      });
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `Texto ampliado: ${route}`);
    }
    stock = fixtures.map(item => ({...item, name: 'Produto de verificação com nome muito longo para leitura no celular '.repeat(3), lot: 'LOTE'.repeat(20)}));
    for (const route of ['/painel', '/produtos']) {
      await open(route);
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `Nomes longos: ${route}`);
      assert.ok(await page.getByRole('link', {name: /^Registrar baixa/}).first().isVisible());
    }
    stock = [];
    await open('/painel?cenario=sem-baixas');
    assert.equal(await page.locator('#distribution-total').textContent(), '0');
    assert.equal(await page.locator('#donut-segments circle').count(), 0);
    assert.match(await page.locator('#distribution-message').textContent(), /Nenhum lote/);
    assert.match(await page.locator('.recent-history tbody').textContent(), /Nenhuma baixa/);
    stock = fixtures.map(item => ({...item, quantity: 0}));
    await open('/painel');
    assert.equal(await page.locator('#stat-expired').textContent(), '0');
    assert.equal(await page.locator('#stat-expiring').textContent(), '0');
    assert.equal(await page.locator('#stat-products').textContent(), '3');
    fail = true;
    for (const route of ['/painel', '/produtos']) {
      await open(route);
      assert.equal(await page.locator('#stat-products, #product-count').textContent(), '—');
      assert.match(await page.locator('.main-content').textContent(), /indisponível|Não foi possível carregar os lotes/);
    }
    assert.deepEqual(errors, []);
    console.log(JSON.stringify({result: 'APROVADO', scenarios: 'faixas, fórmulas, coroa, composição 60/40, filtros combinados, links antigos, contexto da baixa, modais, estados vazio/erro, refluxo e texto ampliado', screenshots}, null, 2));
  } finally {
    if (browser) await browser.close();
    server.kill();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
