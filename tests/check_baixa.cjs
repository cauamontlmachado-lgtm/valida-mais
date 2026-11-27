/* Regressão da confirmação de baixa com fixtures, sem PostgreSQL.
 * Execute: node tests/check_baixa.cjs (Playwright e Edge existentes).
 */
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
    const page = await browser.newPage({viewport: {width: 1366, height: 900}});
    await page.route('https://fonts.googleapis.com/**', route => route.abort());
    await page.route('https://fonts.gstatic.com/**', route => route.abort());
    const base = `http://127.0.0.1:${port}`;
    const open = async (scenario = '') => {
      await page.goto(`${base}/baixa/1?cenario=${scenario}`);
      // Flashes artificiais do preview não fazem parte desta jornada.
      await page.locator('.flash-container').evaluateAll(elements => elements.forEach(el => el.remove()));
    };
    for (const [scenario, status] of [['', 'Vencido'], ['hoje', 'Vence hoje'], ['amanha', 'Urgente'],
      ['7dias', 'Urgente'], ['8dias', 'Próximo'], ['15dias', 'Próximo'], ['no-prazo', 'No prazo']]) {
      await open(scenario);
      assert.equal(await page.locator('.discard-expiry .status-tag').textContent(), status);
      assert.equal(await page.getByRole('heading', {name: 'Produto de verificação', exact: true}).count(), 1);
      assert.equal(await page.locator('.discard-stock dd').textContent(), '10 unidades');
      assert.match(await page.locator('time').textContent(), /^\d{2}\/\d{2}\/\d{4}$/);
    }

    await open();
    const quantity = page.getByRole('spinbutton', {name: 'Quantidade que será retirada'});
    const reason = page.getByRole('combobox', {name: 'Motivo da baixa'});
    const submit = page.getByRole('button', {name: 'Confirmar baixa', exact: true});
    // Ordem de teclado, foco visível e retorno pelo link sem executar uma baixa.
    for (const target of [page.getByRole('link', {name: 'Voltar aos detalhes'}), quantity,
      reason, page.getByRole('textbox', {name: 'Observação (opcional)'}), submit]) {
      await page.keyboard.press('Tab');
      assert.equal(await target.evaluate(el => el === document.activeElement), true);
      assert.equal(await target.evaluate(el => getComputedStyle(el).outlineStyle), 'solid');
    }
    await page.keyboard.press('Shift+Tab');
    assert.equal(await page.getByRole('textbox', {name: 'Observação (opcional)'}).evaluate(el => el === document.activeElement), true);

    let requests = [];
    let release;
    await page.route('**/api/lotes/1/baixas', async route => {
      requests.push(route.request().postDataJSON());
      assert.equal(route.request().headers()['x-csrf-token'], 'preview-only');
      await new Promise(resolve => { release = resolve; });
      await route.fulfill({status: 400, contentType: 'application/json',
        body: JSON.stringify({erro: 'A quantidade excede o saldo disponível.'})});
    });
    await reason.selectOption('avaria');
    for (const value of ['', '0', '-1', '1.5', '11']) {
      await quantity.fill(value);
      await submit.click();
      assert.equal(await quantity.evaluate(el => el.validity.valid), false);
      assert.equal(await page.locator('#discard-value').textContent(), '—');
    }
    assert.equal(requests.length, 0);
    await quantity.fill('1');
    assert.equal(await page.locator('#discard-summary').textContent(), 'Você vai retirar 1 unidade deste lote.');
    await quantity.fill('3');
    assert.equal(await page.locator('#discard-summary').textContent(), 'Você vai retirar 3 unidades deste lote.');
    assert.match(await page.locator('#discard-value').textContent(), /13,50/);
    await Promise.all([page.waitForRequest('**/api/lotes/1/baixas'), submit.click()]);
    assert.equal(await page.getByRole('button', {name: 'Registrando baixa…'}).isDisabled(), true);
    // Simula um segundo evento enquanto a primeira solicitação está pendente.
    await page.locator('.confirmation-form').evaluate(form => form.dispatchEvent(new Event('submit', {cancelable: true})));
    assert.equal(requests.length, 1);
    release();
    await page.getByRole('alert').filter({hasText: 'A quantidade excede'}).waitFor();
    assert.equal(await submit.isEnabled(), true);
    assert.equal(await quantity.inputValue(), '3');
    const firstKey = requests[0].operation_key;
    assert.equal(requests[0].quantity, '3');
    assert.equal(requests[0].reason, 'avaria');
    await page.unroute('**/api/lotes/1/baixas');
    await page.route('**/api/lotes/1/baixas', async route => {
      const body = route.request().postDataJSON();
      assert.equal(body.operation_key, firstKey);
      await route.fulfill({status: 200, contentType: 'application/json', body: '{}'});
    });
    await submit.click();
    await page.waitForURL(`${base}/lote/1`);

    await open('zerado');
    assert.equal(await quantity.isDisabled(), true);
    assert.equal(await submit.isDisabled(), true);
    assert.match(await page.locator('.discard-empty').textContent(), /sem estoque/);

    const screenshots = fs.mkdtempSync(path.join(os.tmpdir(), 'valida-baixa-'));
    for (const scenario of ['', 'nome-longo']) {
      await open(scenario);
      for (const width of [1366, 390, 320]) {
        await page.setViewportSize({width, height: 900});
        assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true,
          `Transbordamento em ${scenario || 'normal'} / ${width}px`);
        await quantity.fill('3');
        await page.screenshot({path: path.join(screenshots, `${scenario || 'normal'}-${width}.png`), fullPage: true});
      }
    }
    // Ampliação de texto, além do refluxo em 320 px.
    await page.evaluate(() => {
      const sizes = [...document.querySelectorAll('.confirmation-card, .confirmation-card *')]
        .map(el => [el, parseFloat(getComputedStyle(el).fontSize)]);
      sizes.forEach(([el, size]) => el.style.fontSize = `${size * 2}px`);
    });
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
    assert.equal(await submit.isVisible(), true);
    console.log(JSON.stringify({result: 'APROVADO', scenarios: 'validade, identificação, teclado, limites, resumo, erro, reenvio, sucesso, saldo zero, refluxo e texto ampliado', screenshots}, null, 2));
  } finally {
    if (browser) await browser.close();
    server.kill();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
