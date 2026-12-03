/* Jornadas comerciais em Edge com fixtures. Nenhum acesso ao PostgreSQL. */
const assert = require('node:assert/strict');
const {spawn} = require('node:child_process');
const path = require('node:path');
const {chromium} = require('playwright');

const raiz = path.resolve(__dirname, '..');
const produtoA = '9007199254740993';
const produtoB = '22';
const data = '2026-11-27';
const instante = data + 'T14:05:00-03:00';
const vendaId = '77';

function aguardarPorta(servidor) {
  return new Promise((resolve, reject) => {
    let saida = '';
    const prazo = setTimeout(() => reject(new Error('Tempo excedido ao iniciar preview.')), 20000);
    servidor.stdout.on('data', trecho => {
      saida += trecho;
      const porta = saida.match(/PORT=(\d+)/);
      if (porta) {
        clearTimeout(prazo);
        resolve(Number(porta[1]));
      }
    });
    servidor.once('exit', codigo => {
      clearTimeout(prazo);
      reject(new Error('Preview encerrou: ' + codigo));
    });
    servidor.once('error', erro => {
      clearTimeout(prazo);
      reject(erro);
    });
  });
}

async function instalarFixtures(page, base, estado) {
  await page.route('**/*', route => route.request().url().startsWith(base + '/') ? route.continue() : route.abort());
  const responder = (rota, json, status = 200) => rota.fulfill({status, json});
  await page.route('**/api/catalogo', rota => responder(rota, [
    {produto_id: produtoA, name: 'Café', active: true, preco_base: '12.00', barcode: '0001'},
    {produto_id: produtoB, name: 'Pão', active: true, preco_base: '2.50'},
  ]));
  await page.route(/\/api\/produtos\/\d+\/lotes-vendaveis\?/, rota => {
    const url = new URL(rota.request().url());
    const id = url.pathname.split('/')[3];
    const quantidade = Number(url.searchParams.get('quantidade'));
    assert.ok([produtoA, produtoB].includes(id));
    const primeiro = id === produtoA;
    return responder(rota, {
      produto_id: id, quantidade, cotacao: (primeiro ? 'a' : 'b').repeat(64),
      preco_base: primeiro ? '12.00' : '2.50', desconto_unitario: primeiro ? '2.00' : '0.00',
      preco_unitario: primeiro ? '10.00' : '2.50', total: primeiro ? '30.00' : '5.00',
      sugestao: primeiro ? [{lote_id: '1', quantidade: 2}, {lote_id: '2', quantidade: 1}] : [{lote_id: '3', quantidade: 2}],
      lotes: primeiro ? [
        {lote_id: '1', numero_lote: 'CAF-A', validade: data, saldo: 2},
        {lote_id: '2', numero_lote: 'CAF-B', validade: '2026-12-10', saldo: 5},
      ] : [{lote_id: '3', numero_lote: 'PAO-A', validade: '2026-12-01', saldo: 3}],
    });
  });
  function cabecalho() {
    return {venda_id: vendaId, operador_id: '3', registrada_em: instante,
      estornada: estado.estornada, estornada_em: estado.estornada ? instante : null,
      ...(estado.funcionario ? {} : {total: '35.00'})};
  }
  function consolidar(rota, financeiro) {
    const params = new URL(rota.request().url()).searchParams;
    const opcoes = estado.venda ? [
      {produto_id: produtoA, produto_nome: 'Café', lote_id: '1', numero_lote: 'CAF-A'},
      {produto_id: produtoA, produto_nome: 'Café', lote_id: '2', numero_lote: 'CAF-B'},
      {produto_id: produtoB, produto_nome: 'Pão', lote_id: '3', numero_lote: 'PAO-A'},
    ] : [];
    const selecionados = opcoes.filter(item => (!params.get('produto_id') || item.produto_id === params.get('produto_id'))
      && (!params.get('lote_id') || item.lote_id === params.get('lote_id')));
    function valores(linhas) {
      const unidades = linhas.reduce((total, item) => total + (item.lote_id === '1' ? 1 : 2), 0);
      const bruto = linhas.reduce((total, item) => total + ({1: 10, 2: 20, 3: 5})[item.lote_id], 0);
      return {unidades_vendidas: String(unidades), unidades_estornadas: String(estado.estornada ? unidades : 0),
        ...(financeiro ? {
          vendas_brutas: bruto.toFixed(2), estornos: (estado.estornada ? bruto : 0).toFixed(2),
          receita_liquida: (estado.estornada ? 0 : bruto).toFixed(2),
        } : {})};
    }
    const produtos = [...new Set(selecionados.map(item => item.produto_id))];
    return {opcoes, total: valores(selecionados),
      dias: selecionados.length ? [{dia: data, ...valores(selecionados)}] : [],
      por_lote: selecionados.map(item => ({...item, ...valores([item])})),
      por_produto: produtos.map(produto_id => {
        const lotes = selecionados.filter(item => item.produto_id === produto_id);
        return {produto_id, produto_nome: lotes[0].produto_nome, ...valores(lotes)};
      })};
  }
  await page.route(/\/api\/vendas(?:\?.*)?$/, rota => {
    if (rota.request().method() === 'GET') {
      const consolidado = consolidar(rota, false);
      return responder(rota, {vendas: consolidado.por_lote.length ? [cabecalho()] : [],
        proximo_antes_id: null, consolidado});
    }
    const corpo = rota.request().postDataJSON();
    assert.equal(rota.request().headers()['x-csrf-token'], 'preview-only');
    estado.posts.push(corpo);
    if (estado.posts.length === 1) {
      return responder(rota, {erro: 'Cotação alterada.', operacao_rejeitada: true}, 409);
    }
    if (!estado.venda) {
      estado.venda = {venda_id: vendaId, total: '35.00', registrada_em: instante};
      return rota.abort('failed');
    }
    assert.deepEqual(corpo, estado.posts[1]);
    return responder(rota, estado.venda, 201);
  });
  await page.route('**/api/vendas/77', rota => responder(rota, {
    ...cabecalho(), estornada_em: estado.estornada ? instante : null,
    itens: [{
      produto_id: produtoA, produto_nome: 'Café', quantidade: 3,
      ...(estado.funcionario ? {} : {preco_base: '12.00', desconto_unitario: '2.00',
        preco_efetivo_unitario: '10.00', subtotal: '30.00'}),
      lotes: [{lote_id: '1', numero_lote: 'CAF-A', validade: data, quantidade: 1,
        quantidade_devolvida: estado.estornada ? 1 : 0, quantidade_reposta: estado.estornada ? 1 : 0}],
    }],
  }));
  await page.route('**/api/vendas/77/estornos', rota => {
    const corpo = rota.request().postDataJSON();
    assert.equal(corpo.motivo, 'Devolução de teste');
    const devolucoes = [{lote_id: '1', quantidade: 1, retorno_fisico: true, quantidade_em_condicao_revenda: 1}];
    assert.deepEqual(corpo.devolucoes, devolucoes);
    estado.estornada = true;
    return responder(rota, {venda_id: vendaId, valor_estornado: '35.00', estornada_em: instante,
      devolucoes: [{lote_id: '1', quantidade_devolvida: 1, quantidade_reposta: 1}]}, 201);
  });
  await page.route('**/api/receita-diaria?*', rota => {
    return responder(rota, consolidar(rota, true));
  });
}

async function checarRefluxo(page) {
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), true);
}

async function medirContraste(page, seletor) {
  return page.locator(seletor).evaluate(no => {
    function luminancia(cor) {
      const canais = cor.match(/\d+(?:\.\d+)?/g).slice(0, 3).map(n => {
        const valor = Number(n) / 255;
        return valor <= .04045 ? valor / 12.92 : ((valor + .055) / 1.055) ** 2.4;
      });
      return .2126 * canais[0] + .7152 * canais[1] + .0722 * canais[2];
    }
    const estilo = getComputedStyle(no);
    const cores = [luminancia(estilo.color), luminancia(estilo.backgroundColor)].sort((a, b) => b - a);
    return (cores[0] + .05) / (cores[1] + .05);
  });
}

async function jornada(browser, base, width) {
  const pagina = await browser.newPage({viewport: {width, height: 900}});
  pagina.setDefaultTimeout(12000);
  pagina.setDefaultNavigationTimeout(20000);
  const erros = [];
  pagina.on('pageerror', erro => erros.push(erro.message));
  const estado = {posts: [], venda: null, estornada: false, funcionario: false};
  await instalarFixtures(pagina, base, estado);
  await pagina.goto(base + '/vendas');
  const produto = pagina.getByLabel('Produto', {exact: true});
  const qtd = pagina.getByLabel('Quantidade', {exact: true});
  const sugerir = pagina.getByRole('button', {name: 'Sugerir lotes'});
  const salvar = pagina.getByRole('button', {name: 'Salvar no carrinho'});
  await produto.selectOption(produtoA);
  await qtd.fill('3');
  if (width === 1366) {
    await qtd.focus();
    await pagina.keyboard.press('Tab');
    assert.equal(await sugerir.evaluate(no => document.activeElement === no), true);
    const foco = await sugerir.evaluate(no => getComputedStyle(no).outlineStyle);
    assert.equal(foco, 'solid');
    await pagina.keyboard.press('Enter');
  } else {
    await sugerir.click();
  }
  await pagina.getByText('Validade: 27/11/2026 · Saldo: 2 · Sugerido: 2').waitFor();
  await checarRefluxo(pagina);
  assert.ok(await medirContraste(pagina, '#sugerir-lotes') >= 4.5);

  const cafeA = pagina.getByLabel('Quantidade do lote CAF-A');
  const cafeB = pagina.getByLabel('Quantidade do lote CAF-B');
  assert.equal(await cafeA.inputValue(), '2');
  await cafeA.fill('1');
  await salvar.click();
  await pagina.getByRole('alert').filter({hasText: 'Distribua exatamente 3'}).waitFor();
  assert.ok(await medirContraste(pagina, '#vendas-erro') >= 4.5);
  await cafeB.fill('2');
  await salvar.click();
  await produto.selectOption(produtoB);
  await qtd.fill('2');
  await sugerir.click();
  await pagina.getByLabel('Quantidade do lote PAO-A').waitFor();
  await salvar.click();
  await pagina.getByText('R$ 35,00', {exact: true}).waitFor();
  const confirmar = pagina.getByRole('button', {name: 'Confirmar venda'});
  await confirmar.click();
  await pagina.getByRole('alert').filter({hasText: 'Cotação alterada'}).waitFor();
  assert.equal(await confirmar.isDisabled(), true);
  assert.equal(estado.posts[0].itens[0].produto_id, produtoA);
  assert.deepEqual(estado.posts[0].itens[0].lotes, [{lote_id: '1', quantidade: 1}, {lote_id: '2', quantidade: 2}]);
  for (const nome of ['Café', 'Pão']) {
    await pagina.getByRole('button', {name: 'Editar lotes e cotação de ' + nome}).click();
    await salvar.click();
  }
  await confirmar.click();
  await pagina.getByRole('button', {name: 'Reenviar confirmação'}).waitFor();
  await pagina.reload({waitUntil: 'commit'});
  await pagina.getByRole('button', {name: 'Reenviar confirmação'}).click();
  await pagina.getByRole('status').filter({hasText: 'Venda nº 77 confirmada'}).waitFor();
  assert.equal(estado.posts.length, 3);
  assert.notEqual(estado.posts[0].chave_operacao, estado.posts[1].chave_operacao);
  await pagina.getByRole('link', {name: 'Ver venda confirmada'}).click();
  await pagina.getByRole('heading', {name: 'Venda nº 77'}).last().waitFor();
  await pagina.locator('#detalhe-conteudo').getByText('Validade na venda: 27/11/2026', {exact: false}).waitFor();
  await checarRefluxo(pagina);
  await pagina.getByText('Preparar estorno integral', {exact: true}).click();
  await pagina.getByLabel('Motivo (opcional)').fill('Devolução de teste');
  await pagina.getByLabel('Unidades devolvidas fisicamente').fill('1');
  await pagina.getByLabel('Unidades em condição de revenda').fill('1');
  await pagina.getByRole('button', {name: 'Confirmar estorno integral'}).click();
  await pagina.getByRole('status').filter({hasText: 'Unidades repostas: 1'}).waitFor();
  await pagina.getByRole('link', {name: 'Indicadores'}).click();
  await pagina.getByText('Receita líquida', {exact: true}).first().waitFor();
  await pagina.getByText('R$ 0,00', {exact: true}).first().waitFor();
  const produtoFiltro = pagina.getByLabel('Produto', {exact: true});
  const loteFiltro = pagina.getByLabel('Lote', {exact: true});
  await produtoFiltro.selectOption(produtoA);
  await loteFiltro.selectOption('1');
  const requisicaoFiltrada = pagina.waitForRequest(req => {
    const url = new URL(req.url());
    return url.pathname === '/api/receita-diaria' && url.searchParams.get('lote_id') === '1';
  });
  await pagina.getByRole('button', {name: 'Consultar período'}).click();
  assert.equal(new URL((await requisicaoFiltrada).url()).searchParams.get('produto_id'), produtoA);
  await pagina.locator('#resumo-lotes').getByRole('heading', {name: /Lote CAF-A/}).waitFor();
  assert.equal(await pagina.locator('#resumo-lotes li').count(), 1);
  await pagina.locator('#resumo-lotes').getByText('Unidades estornadas', {exact: true}).waitFor();
  await pagina.locator('#indicadores-totais').getByText('R$ 10,00', {exact: true}).first().waitFor();
  assert.ok(await medirContraste(pagina, '#indicadores-totais > div:first-child') >= 4.5);
  await checarRefluxo(pagina);
  if (width === 1366) {
    await pagina.addStyleTag({content: 'html { font-size: 200% !important; }'});
    await checarRefluxo(pagina);
    estado.funcionario = true;
    await pagina.goto(base + '/vendas/historico?perfil=funcionario&venda=77');
    await pagina.getByText('Validade na venda: 27/11/2026', {exact: false}).waitFor();
    assert.equal(await pagina.getByRole('link', {name: 'Indicadores'}).count(), 0);
    assert.equal(await pagina.getByText('Preparar estorno integral').count(), 0);
    assert.equal(await pagina.getByText('Total original:', {exact: false}).count(), 0);
    await pagina.locator('#resumo-produtos').getByText('Unidades vendidas', {exact: true}).first().waitFor();
    assert.equal(await pagina.locator('#resumo-produtos').getByText('Receita bruta').count(), 0);
    const acessoDireto = await pagina.goto(base + '/vendas/indicadores?perfil=funcionario', {waitUntil: 'commit'});
    assert.equal(acessoDireto.status(), 403);
  }
  assert.deepEqual(erros, []);
  await pagina.close();
}

(async () => {
  const servidor = spawn(path.join(raiz, 'venv', 'Scripts', 'python.exe'),
    ['-E', '-B', path.join(__dirname, 'preview_pages.py')], {stdio: ['ignore', 'pipe', 'pipe']});
  let browser;
  try {
    const porta = await aguardarPorta(servidor);
    browser = await chromium.launch({channel: 'msedge', headless: true});
    for (const largura of [1366, 390, 320]) {
      await jornada(browser, 'http://127.0.0.1:' + porta, largura);
      console.log('Jornada comercial aprovada em ' + largura + ' px.');
    }
  } finally {
    if (browser) await browser.close();
    servidor.kill();
  }
})().catch(erro => {
  console.error(erro);
  process.exitCode = 1;
});
