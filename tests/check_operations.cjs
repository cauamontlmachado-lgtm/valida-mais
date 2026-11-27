/* Regressão focada: produtos sem lotes e confirmação de entradas, sem PostgreSQL. */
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
      let output = '', errors = '';
      const timeout = setTimeout(() => reject(Error('Preview não iniciou: ' + errors)), 60000);
      server.stderr.on('data', chunk => { errors += chunk; });
      server.stdout.on('data', chunk => {
        output += chunk;
        const match = output.match(/PORT=(\d+)/);
        if (match) { clearTimeout(timeout); resolve(match[1]); }
      });
      server.on('error', e => { clearTimeout(timeout); reject(e); });
      server.on('exit', code => { clearTimeout(timeout); reject(Error(`Preview encerrou: ${code}`)); });
    });
    browser = await chromium.launch({channel: 'msedge', headless: true});
    const page = await browser.newPage({viewport: {width: 1366, height: 900}});
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.route('https://fonts.googleapis.com/**', r => r.abort());
    await page.route('https://fonts.gstatic.com/**', r => r.abort());
    const base = `http://127.0.0.1:${port}`;
    const today = new Intl.DateTimeFormat('sv-SE', {timeZone: 'America/Sao_Paulo'}).format(new Date());
    const date = offset => new Date(Date.parse(today + 'T12:00:00Z') + offset * 86400000).toISOString().slice(0, 10);
    let catalog = [
      {id: 1, name: 'Produto com saldo', category: 'Mercearia', barcode: '0001', active: true},
      {id: 2, name: 'Produto sem lotes', category: 'Bebidas', barcode: '0002', active: true},
      {id: 3, name: 'Produto com lote zerado', category: 'Mercearia', barcode: '0003', active: true},
    ];
    let lots = [
      {...catalog[0], id: 1, product_id: 1, lot: 'COM-SALDO', quantity: 10, expiry: today, cost: '1.50'},
      {...catalog[2], id: 3, product_id: 3, lot: 'ZERADO', quantity: 0, expiry: date(-1), cost: '1.50'},
    ];
    let failReload = '', failWrite = false, failAfterEntry = true, posts = [];
    const fulfill = (route, body, status = 200) => route.fulfill({status, contentType: 'application/json', body: JSON.stringify(body)});
    await page.route('**/api/catalogo', route => fulfill(route,
      failReload === 'catalog' ? {erro: 'Falha simulada de recarga.'} : catalog, failReload === 'catalog' ? 503 : 200));
    await page.route('**/api/produtos', route => {
      if (route.request().method() === 'GET') return fulfill(route,
        failReload === 'lots' ? {erro: 'Falha simulada de recarga.'} : lots, failReload === 'lots' ? 503 : 200);
      const data = route.request().postDataJSON(); posts.push(data);
      if (failWrite) return fulfill(route, {erro: 'Entrada não registrada.'}, 503);
      const product = {id: 4, name: data.name, barcode: data.barcode, category: data.category, active: true};
      catalog.push(product);
      lots.push({...product, id: 4, product_id: 4, ...data});
      failReload = 'lots';
      return fulfill(route, {id: 4, mensagem: 'Entrada de estoque registrada com sucesso!'}, 201);
    });
    await page.route('**/api/produtos/2/lotes', route => {
      const data = route.request().postDataJSON(); posts.push(data);
      lots.push({...catalog[1], id: lots.some(item => item.id === 2) ? 5 : 2, product_id: 2, ...data});
      if (failAfterEntry) failReload = 'catalog';
      return fulfill(route, {lote_id: 2, mensagem: 'Entrada de estoque registrada com sucesso!'}, 201);
    });
    await page.goto(base + '/painel'); // Só a contagem operacional, sem auditoria de composição visual.
    await page.locator('#stat-products').filter({hasText: '3'}).waitFor();
    assert.equal(await page.locator('#distribution-total').textContent(), '1');
    await page.goto(base + '/produtos');
    await page.locator('#product-count').filter({hasText: '3'}).waitFor();
    const orphan = page.locator('[data-product-without-lots="2"]');
    assert.equal(await orphan.count(), 1);
    assert.equal(await orphan.locator('time, a').count(), 0);
    assert.match(await orphan.textContent(), /Sem lotes cadastrados/);
    await page.getByRole('combobox', {name: 'Saldo', exact: true}).selectOption('zerado');
    assert.equal(await page.locator('#products-table tr').count(), 1);
    assert.match(await page.locator('#products-table').textContent(), /ZERADO/);
    assert.equal(await orphan.count(), 0);
    await page.getByRole('combobox', {name: 'Saldo', exact: true}).selectOption('sem-lotes');
    assert.equal(await orphan.count(), 1);
    await page.getByRole('searchbox').fill('0002');
    assert.equal(await page.locator('#products-table tr').count(), 1);
    const screenshots = fs.mkdtempSync(path.join(os.tmpdir(), 'valida-operacoes-'));
    await page.screenshot({path: path.join(screenshots, 'produto-sem-lotes.png'), fullPage: true});
    await orphan.getByRole('button', {name: 'Adicionar lote ao produto Produto sem lotes'}).click();
    const lotForm = page.locator('#add-lot-form');
    assert.equal(await page.locator('#add-lot-product-id').inputValue(), '2');
    await lotForm.locator('[name="lot"]').fill('PRIMEIRO');
    await lotForm.locator('[name="quantity"]').fill('3');
    await lotForm.locator('[name="cost"]').fill('2.00');
    await lotForm.locator('[name="expiry"]').fill(date(-1));
    await page.getByRole('button', {name: 'Confirmar entrada'}).click();
    assert.equal(posts.length, 0);
    assert.equal(await lotForm.locator('[name="expiry"]').evaluate(el => el.validity.rangeUnderflow), true);
    await lotForm.locator('[name="expiry"]').fill(today);
    await page.getByRole('button', {name: 'Confirmar entrada'}).click();
    await page.locator('#entry-feedback').filter({hasText: 'não repita esta entrada'}).waitFor();
    assert.equal(posts.length, 1);
    assert.equal(await page.locator('#add-lot-modal').isVisible(), false);
    assert.match(await page.locator('#entry-feedback').textContent(), /registrada com sucesso/);
    assert.equal(await page.locator('#add-lot-error').isVisible(), false);
    failReload = '';
    await page.goto(base + '/produtos');
    await page.locator('#product-count').filter({hasText: '3'}).waitFor();
    assert.equal(await orphan.count(), 0);
    assert.match(await page.locator('#products-table').textContent(), /PRIMEIRO/);
    // Nova entrada com recarga normal: lista e foco atualizados sem duplicar o produto.
    failAfterEntry = false;
    await page.getByRole('button', {name: 'Adicionar lote ao produto Produto sem lotes'}).click();
    for (const [name, value] of Object.entries({lot: 'SEGUNDO', quantity: '1', cost: '2.00', expiry: today})) {
      await lotForm.locator(`[name="${name}"]`).fill(value);
    }
    await page.getByRole('button', {name: 'Confirmar entrada'}).click();
    await page.locator('#lot-count').filter({hasText: '4'}).waitFor();
    assert.equal(await page.locator('#product-count').textContent(), '3');
    assert.match(await page.locator('#entry-feedback').textContent(), /registrada com sucesso/);
    assert.doesNotMatch(await page.locator('#entry-feedback').textContent(), /não repita/);
    assert.ok(await page.locator('.add-lot-btn[data-product-id="2"]').first().evaluate(el => el === document.activeElement));
    await page.getByRole('button', {name: 'Cadastrar produto', exact: true}).click();
    const form = page.locator('#product-form');
    for (const [name, value] of Object.entries({name: 'Novo produto fictício', barcode: '0004', lot: 'NOVO', quantity: '2', cost: '1.50', expiry: date(-1)})) {
      await form.locator(`[name="${name}"]`).fill(value);
    }
    await form.locator('[name="category"]').selectOption('Mercearia');
    await page.getByRole('button', {name: 'Salvar cadastro'}).click();
    assert.equal(posts.length, 2);
    await form.locator('[name="expiry"]').fill(date(1));
    failWrite = true;
    await page.getByRole('button', {name: 'Salvar cadastro'}).click();
    await page.locator('#product-form-error').filter({hasText: 'Entrada não registrada.'}).waitFor();
    assert.equal(await page.locator('#product-modal').isVisible(), true);
    assert.equal(await form.locator('[name="lot"]').inputValue(), 'NOVO');
    failWrite = false;
    await page.getByRole('button', {name: 'Salvar cadastro'}).click();
    await page.locator('#entry-feedback').filter({hasText: 'não repita esta entrada'}).waitFor();
    assert.equal(posts.length, 4); // Duas entradas por ID, uma falha e uma entrada geral confirmada.
    assert.equal(await page.locator('#product-modal').isVisible(), false);
    failReload = '';
    await page.reload();
    await page.locator('#product-count').filter({hasText: '4'}).waitFor();
    assert.equal(await page.locator('#lot-count').textContent(), '5');
    assert.equal(await page.locator('#products-table tr').count(), 5);
    await page.setViewportSize({width: 390, height: 900});
    await page.getByRole('button', {name: 'Adicionar lote ao produto Novo produto fictício'}).click();
    assert.ok(await page.getByRole('button', {name: 'Confirmar entrada'}).isVisible());
    await page.screenshot({path: path.join(screenshots, 'entrada-celular.png'), fullPage: true});
    assert.deepEqual(errors, []);
    console.log(JSON.stringify({result: 'APROVADO', scenarios: 'catálogo, contagem, sem lotes versus saldo zero, busca/filtros, primeira entrada, validade, erro de gravação e sucesso com falha de recarga nas duas entradas', screenshots}, null, 2));
  } finally {
    if (browser) await browser.close();
    server.kill();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
