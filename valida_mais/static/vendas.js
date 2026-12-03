(() => {
  'use strict';

  const tela = document.querySelector('.vendas');
  const porId = id => document.getElementById(id);
  const area = tela.dataset.area;
  const responsavel = tela.dataset.responsavel === 'sim';
  const armazenamento = 'valida-vendas-pendente:' + tela.dataset.escopo;
  const inteiroBR = new Intl.NumberFormat('pt-BR');
  const horarioBR = new Intl.DateTimeFormat('pt-BR', {
    dateStyle: 'short', timeStyle: 'short', timeZone: 'America/Sao_Paulo',
  });

  function elemento(tag, texto, classe) {
    const no = document.createElement(tag);
    if (texto != null) no.textContent = texto;
    if (classe) no.className = classe;
    return no;
  }

  function botao(texto, aoClicar) {
    const no = elemento('button', texto, 'btn btn-light');
    no.type = 'button';
    no.addEventListener('click', aoClicar);
    return no;
  }

  function centavos(valor) {
    const texto = String(valor);
    const [inteiro, fracao = ''] = texto.replace(/^-/, '').split('.');
    const total = BigInt(inteiro) * 100n + BigInt(fracao.padEnd(2, '0'));
    return texto.startsWith('-') ? -total : total;
  }

  function moedaCentavos(valor) {
    const absoluto = valor < 0n ? -valor : valor;
    return (valor < 0n ? '−' : '') + 'R$ ' + inteiroBR.format(absoluto / 100n) + ','
      + String(absoluto % 100n).padStart(2, '0');
  }

  const moeda = valor => moedaCentavos(centavos(valor));
  const data = valor => valor.split('-').reverse().join('/');
  const horario = valor => horarioBR.format(new Date(valor));

  async function api(url, corpo) {
    const controle = new AbortController();
    const prazo = setTimeout(() => controle.abort(), 20000);
    const opcoes = {signal: controle.signal};
    if (corpo !== undefined) {
      opcoes.method = 'POST';
      opcoes.headers = {'Content-Type': 'application/json', 'X-CSRF-Token': tela.dataset.csrf};
      opcoes.body = JSON.stringify(corpo);
    }
    try {
      const resposta = await fetch(url, opcoes);
      const dados = await resposta.json();
      if (!resposta.ok) {
        const erro = new Error(dados.erro || 'Não foi possível concluir a solicitação.');
        erro.status = resposta.status;
        erro.rejeitada = dados.operacao_rejeitada === true;
        throw erro;
      }
      return dados;
    } catch (erro) {
      if (erro.name === 'AbortError') throw new Error('Tempo de resposta excedido.');
      if (erro instanceof TypeError || erro instanceof SyntaxError) {
        throw new Error('Não foi possível obter uma resposta do sistema.');
      }
      throw erro;
    } finally {
      clearTimeout(prazo);
    }
  }

  function avisar(texto, erro = false, focar = false) {
    const alvo = porId(erro ? 'vendas-erro' : 'vendas-status');
    porId(erro ? 'vendas-status' : 'vendas-erro').textContent = '';
    alvo.textContent = texto;
    if (focar) alvo.focus();
  }

  function campoNumerico(rotulo, valor, maximo) {
    const label = elemento('label', rotulo);
    const entrada = elemento('input');
    entrada.type = 'number';
    entrada.inputMode = 'numeric';
    entrada.min = '0';
    entrada.step = '1';
    entrada.max = String(maximo);
    entrada.required = true;
    entrada.value = String(valor);
    label.append(entrada);
    return {label, entrada};
  }

  let pendente;
  let enviando = false;
  let erroArmazenamento = false;
  try {
    pendente = JSON.parse(sessionStorage.getItem(armazenamento));
  } catch {
    erroArmazenamento = true;
  }

  function exibirPendencia() {
    porId('operacao-pendente').hidden = !pendente || enviando;
    porId('reenviar-operacao').disabled = pendente?.tipo === 'estorno' && !responsavel;
    const bloquear = Boolean(pendente) || enviando || erroArmazenamento;
    const venda = porId('confirmar-venda');
    if (venda) venda.disabled = bloquear || cotando || Boolean(cotacao)
      || [...carrinho.values()].some(item => item.recotar);
    const estorno = porId('confirmar-estorno');
    if (estorno) estorno.disabled = bloquear;
    const sugerir = porId('sugerir-lotes');
    if (sugerir) sugerir.disabled = bloquear || cotando || !produtos.size;
  }

  function prepararEnvio(tipo, corpo, vendaId) {
    if (pendente || enviando || erroArmazenamento) return;
    try {
      const operacao = {tipo, vendaId, corpo: {...corpo, chave_operacao: crypto.randomUUID()}};
      // Persistir antes do POST permite repetir a mesma operação após falha ou recarga.
      sessionStorage.setItem(armazenamento, JSON.stringify(operacao));
      pendente = operacao;
    } catch {
      avisar('O navegador não conseguiu guardar a chave da operação. Nenhuma confirmação foi enviada.', true, true);
      return;
    }
    enviar();
  }

  async function enviar() {
    if (!pendente || enviando || (pendente.tipo === 'estorno' && !responsavel)) return;
    enviando = true;
    exibirPendencia();
    const {tipo, vendaId, corpo} = pendente;
    const url = tipo === 'venda' ? '/api/vendas' : '/api/vendas/' + encodeURIComponent(vendaId) + '/estornos';
    avisar('Confirmando a operação…');
    try {
      const resposta = await api(url, corpo);
      sessionStorage.removeItem(armazenamento);
      pendente = null;
      if (tipo === 'venda') {
        carrinho.clear();
        if (area === 'nova') {
          porId('form-lotes').hidden = true;
          renderizarCarrinho();
          const link = porId('ver-venda-confirmada');
          link.href = tela.dataset.historico + '?venda=' + encodeURIComponent(resposta.venda_id);
          link.hidden = false;
        }
        avisar('Venda nº ' + resposta.venda_id + ' confirmada. Total: ' + moeda(resposta.total) + '.', false, true);
      } else {
        const repostas = resposta.devolucoes.reduce((total, lote) => total + lote.quantidade_reposta, 0);
        const mensagem = 'Estorno da venda nº ' + resposta.venda_id + ' confirmado. Valor: '
          + moeda(resposta.valor_estornado) + '. Unidades repostas: ' + repostas + '.';
        avisar(mensagem, false, true);
        if (area === 'historico') {
          if (detalheAtual?.venda_id === resposta.venda_id) {
            detalheAtual.estornada = true;
            porId('estorno-painel').hidden = true;
          }
          const detalheCarregado = await carregarDetalhe(resposta.venda_id, true);
          const periodoCarregado = await carregarPeriodo(false, true);
          if (!detalheCarregado || !periodoCarregado) {
            avisar(mensagem + ' Não foi possível atualizar o histórico. Consulte novamente.');
          }
        }
      }
    } catch (erro) {
      if (erro.rejeitada) {
        sessionStorage.removeItem(armazenamento);
        pendente = null;
        if (tipo === 'venda' && erro.status === 409) {
          for (const item of carrinho.values()) item.recotar = true;
          if (area === 'nova') renderizarCarrinho();
        }
        avisar(erro.message + (tipo === 'venda' && erro.status === 409
          ? ' Revise os lotes e atualize a cotação de cada item antes de confirmar.' : ''), true, true);
      } else {
        avisar('A confirmação ainda não pôde ser verificada. Use “Reenviar confirmação” com a chave original.', true, true);
      }
    } finally {
      enviando = false;
      exibirPendencia();
    }
  }

  const produtos = new Map();
  const carrinho = new Map();
  let cotacao;
  let cotando = false;
  let detalheAtual;
  let detalheVersao = 0;
  let periodoVersao = 0;
  let proximaPagina;
  let consultaAtiva;
  let opcoesConsulta = [];

  async function carregarProdutos() {
    const seletor = porId('venda-produto');
    const dados = await api('/api/catalogo');
    seletor.replaceChildren(new Option('Selecione um produto', ''));
    for (const produto of dados) {
      if (!produto.active || produto.preco_base == null) continue;
      const id = String(produto.produto_id ?? produto.id);
      const rotulo = [produto.name, produto.category, produto.barcode].filter(Boolean).join(' · ');
      produtos.set(id, {nome: produto.name});
      seletor.add(new Option(rotulo, id));
    }
    seletor.disabled = !produtos.size;
    if (!produtos.size) avisar('Nenhum produto ativo com preço de venda. Confira o inventário.');
    exibirPendencia();
  }

  async function abrirCotacao(id, quantidade) {
    if (pendente || enviando || cotando) return;
    cotando = true;
    cotacao = null;
    const form = porId('form-lotes');
    form.hidden = true;
    exibirPendencia();
    avisar('Consultando cotação e lotes…');
    try {
      const dados = await api('/api/produtos/' + encodeURIComponent(id) + '/lotes-vendaveis?quantidade=' + quantidade);
      const sugestoes = new Map(dados.sugestao.map(lote => [lote.lote_id, lote.quantidade]));
      const anterior = carrinho.get(id);
      const podeManter = anterior?.quantidade === dados.quantidade && anterior.lotes.every(lote =>
        dados.lotes.some(atual => atual.lote_id === lote.lote_id && atual.saldo >= lote.quantidade));
      const selecionados = podeManter
        ? new Map(anterior.lotes.map(lote => [lote.lote_id, lote.quantidade])) : sugestoes;
      const lista = porId('cotacao-lotes');
      lista.replaceChildren();
      const campos = dados.lotes.map(lote => {
        const linha = elemento('div', null, 'vendas-linha');
        const sugerida = sugestoes.get(lote.lote_id) || 0;
        const titulo = 'Lote ' + lote.numero_lote;
        linha.append(
          elemento('strong', titulo),
          elemento('p', 'Validade: ' + data(lote.validade) + ' · Saldo: ' + lote.saldo
            + ' · Sugerido: ' + sugerida),
        );
        const campo = campoNumerico('Quantidade do lote ' + lote.numero_lote,
          selecionados.get(lote.lote_id) || 0, lote.saldo);
        linha.append(campo.label);
        lista.append(linha);
        return {...lote, entrada: campo.entrada};
      });
      cotacao = {id, nome: produtos.get(id).nome, dados, campos};
      porId('cotacao-titulo').textContent = cotacao.nome + ' · ' + dados.quantidade + ' un.';
      porId('cotacao-preco').textContent = 'Preço-base: ' + moeda(dados.preco_base)
        + ' · Desconto por unidade: ' + moeda(dados.desconto_unitario)
        + ' · Preço final por unidade: ' + moeda(dados.preco_unitario)
        + ' · Subtotal: ' + moeda(dados.total);
      form.hidden = false;
      avisar('Cotação pronta para revisão.');
      porId('cotacao-titulo').focus();
    } catch (erro) {
      avisar(erro.message, true, true);
    } finally {
      cotando = false;
      exibirPendencia();
    }
  }

  function renderizarCarrinho() {
    const lista = porId('carrinho-itens');
    lista.replaceChildren();
    let total = 0n;
    for (const item of carrinho.values()) {
      const linha = elemento('li', null, 'vendas-linha');
      linha.append(elemento('h3', item.nome + ' · ' + item.quantidade + ' un.'),
        elemento('p', 'Desconto por unidade: ' + moeda(item.desconto) + ' · Preço final por unidade: '
          + moeda(item.preco) + ' · Subtotal: ' + moeda(item.total)));
      const lotes = elemento('ul', null, 'vendas-lista');
      for (const lote of item.lotes) {
        lotes.append(elemento('li', 'Lote ' + lote.numero_lote + ' · Validade: '
          + data(lote.validade) + ' · ' + lote.quantidade + ' un.'));
      }
      linha.append(lotes);
      if (item.recotar) linha.append(elemento('p', 'Cotação precisa ser atualizada.'));
      const acoes = elemento('div', null, 'vendas-acoes');
      acoes.append(botao('Editar lotes e cotação de ' + item.nome, () => {
        porId('venda-produto').value = item.produto_id;
        porId('venda-quantidade').value = item.quantidade;
        abrirCotacao(item.produto_id, item.quantidade);
      }), botao('Remover ' + item.nome, () => {
        if (pendente || enviando) return;
        carrinho.delete(item.produto_id);
        renderizarCarrinho();
        porId('carrinho-titulo').focus();
      }));
      linha.append(acoes);
      lista.append(linha);
      total += centavos(item.total);
    }
    porId('carrinho-vazio').hidden = Boolean(carrinho.size);
    porId('carrinho-acoes').hidden = !carrinho.size;
    porId('carrinho-total').textContent = moedaCentavos(total);
    exibirPendencia();
  }

  function inicializarNovaVenda() {
    porId('form-cotacao').addEventListener('submit', evento => {
      evento.preventDefault();
      abrirCotacao(porId('venda-produto').value, porId('venda-quantidade').valueAsNumber);
    });
    porId('form-lotes').addEventListener('submit', evento => {
      evento.preventDefault();
      if (!cotacao || pendente || enviando) return;
      const {id, nome, dados, campos} = cotacao;
      const lotes = campos.map(({entrada, lote_id, numero_lote, validade}) => ({
        lote_id, numero_lote, validade, quantidade: entrada.valueAsNumber,
      })).filter(lote => lote.quantidade > 0);
      if (lotes.reduce((soma, lote) => soma + lote.quantidade, 0) !== dados.quantidade) {
        avisar('Distribua exatamente ' + dados.quantidade + ' unidade(s) entre os lotes.', true, true);
        return;
      }
      carrinho.set(id, {produto_id: id, nome, quantidade: dados.quantidade, cotacao: dados.cotacao, lotes,
        total: dados.total, desconto: dados.desconto_unitario, preco: dados.preco_unitario});
      cotacao = null;
      evento.currentTarget.hidden = true;
      renderizarCarrinho();
      avisar(nome + ' salvo no carrinho.');
      porId('carrinho-titulo').focus();
    });
    porId('cancelar-cotacao').addEventListener('click', () => {
      cotacao = null;
      porId('form-lotes').hidden = true;
      exibirPendencia();
      porId('venda-produto').focus();
    });
    porId('confirmar-venda').addEventListener('click', () => {
      const itens = [...carrinho.values()].map(({produto_id, quantidade, cotacao, lotes}) => ({
        produto_id, quantidade, cotacao,
        lotes: lotes.map(({lote_id, quantidade}) => ({lote_id, quantidade})),
      }));
      if (itens.length && ![...carrinho.values()].some(item => item.recotar)) prepararEnvio('venda', {itens});
    });
    carregarProdutos().catch(erro => avisar(erro.message + ' Atualize a página para tentar novamente.', true, true));
  }

  function exibirDetalhe(venda) {
    detalheAtual = venda;
    const conteudo = porId('detalhe-conteudo');
    const titulo = porId('detalhe-titulo');
    titulo.textContent = 'Venda nº ' + venda.venda_id;
    conteudo.replaceChildren(elemento('p', horario(venda.registrada_em) + ' · Operador nº ' + venda.operador_id
      + ' · ' + (venda.estornada ? 'Estornada em ' + horario(venda.estornada_em) : 'Confirmada')));
    if (venda.total != null) conteudo.append(elemento('p', 'Total original: ' + moeda(venda.total)));
    const lista = elemento('ul', null, 'vendas-lista');
    for (const item of venda.itens) {
      const linha = elemento('li', null, 'vendas-linha');
      linha.append(elemento('h3', (item.produto_nome || 'Produto nº ' + item.produto_id) + ' · ' + item.quantidade + ' un.'));
      if (item.subtotal != null) linha.append(elemento('p', 'Preço-base: ' + moeda(item.preco_base)
        + ' · Desconto por unidade: ' + moeda(item.desconto_unitario)
        + ' · Preço final por unidade: ' + moeda(item.preco_efetivo_unitario) + ' · Subtotal: ' + moeda(item.subtotal)));
      for (const lote of item.lotes) {
        linha.append(elemento('p', 'Lote ' + lote.numero_lote + ' · Validade na venda: ' + data(lote.validade)
          + ' · Vendidas: ' + lote.quantidade + (venda.estornada
            ? ' · Devolvidas: ' + lote.quantidade_devolvida + ' · Repostas: ' + lote.quantidade_reposta : '')));
      }
      lista.append(linha);
    }
    conteudo.append(lista);
    porId('venda-detalhe').hidden = false;
    if (responsavel) {
      const painel = porId('estorno-painel');
      painel.open = false;
      painel.hidden = venda.estornada;
      porId('form-estorno').reset();
      prepararCamposEstorno(venda);
    }
  }

  let camposEstorno = [];
  function prepararCamposEstorno(venda) {
    const destino = porId('estorno-lotes');
    destino.replaceChildren();
    camposEstorno = [];
    if (venda.estornada) return;
    for (const item of venda.itens) {
      for (const lote of item.lotes) {
        const grupo = elemento('fieldset', null, 'vendas-linha');
        const nome = (item.produto_nome || 'Produto nº ' + item.produto_id) + ' · Lote ' + lote.numero_lote;
        const fisicas = campoNumerico('Unidades devolvidas fisicamente', 0, lote.quantidade);
        const aptas = campoNumerico('Unidades em condição de revenda', 0, 0);
        fisicas.entrada.addEventListener('input', () => {
          aptas.entrada.max = String(fisicas.entrada.valueAsNumber || 0);
        });
        grupo.append(elemento('legend', nome), elemento('p', 'Unidades vendidas: ' + lote.quantidade
          + ' · Validade na venda: ' + data(lote.validade)), fisicas.label, aptas.label);
        destino.append(grupo);
        camposEstorno.push({loteId: lote.lote_id, fisicas: fisicas.entrada, aptas: aptas.entrada});
      }
    }
  }

  async function carregarDetalhe(id, silencioso = false) {
    const versao = ++detalheVersao;
    if (!silencioso) avisar('Carregando detalhe…');
    try {
      const venda = await api('/api/vendas/' + encodeURIComponent(id));
      if (versao !== detalheVersao) return;
      exibirDetalhe(venda);
      if (!silencioso) {
        avisar('Detalhe carregado.');
        porId('detalhe-titulo').focus();
      }
      return true;
    } catch (erro) {
      if (versao !== detalheVersao) return;
      if (silencioso) porId('venda-detalhe').hidden = true;
      else avisar(erro.message, true, true);
      return false;
    }
  }

  function indicadores(destino, valores, financeiro) {
    destino.replaceChildren();
    const campos = financeiro ? [
      ['Receita bruta', moeda(valores.vendas_brutas)],
      ['Total de estornos', moeda(valores.estornos)],
      ['Receita líquida', moeda(valores.receita_liquida)],
    ] : [];
    campos.push(['Unidades vendidas', inteiroBR.format(BigInt(valores.unidades_vendidas))],
      ['Unidades estornadas', inteiroBR.format(BigInt(valores.unidades_estornadas))]);
    for (const [rotulo, valor] of campos) {
      const grupo = elemento('div');
      grupo.append(elemento('dt', rotulo), elemento('dd', valor));
      destino.append(grupo);
    }
  }

  function nomeProduto(item) {
    return (item.produto_nome || 'Produto') + ' · nº ' + item.produto_id;
  }

  function preencherSelecao(seletor, opcoes, rotuloInicial, preservar) {
    const anterior = seletor.selectedOptions[0];
    seletor.replaceChildren(new Option(rotuloInicial, ''));
    for (const [valor, rotulo] of opcoes) seletor.add(new Option(rotulo, valor));
    if (preservar && anterior?.value) {
      // Um filtro ativo continua explícito se não houver movimento no novo período.
      if (!opcoes.has(anterior.value)) seletor.add(anterior);
      seletor.value = anterior.value;
    }
  }

  function atualizarLotes(preservar) {
    const id = porId('filtro-produto').value;
    const lotes = new Map(opcoesConsulta.filter(item => !id || item.produto_id === id)
      .map(item => [item.lote_id, item.numero_lote + ' · ' + nomeProduto(item) + ' · lote nº ' + item.lote_id]));
    preencherSelecao(porId('filtro-lote'), lotes, 'Todos os lotes', preservar);
  }

  function exibirConsolidado(resumo) {
    const financeiro = area === 'indicadores';
    opcoesConsulta = resumo.opcoes;
    preencherSelecao(porId('filtro-produto'),
      new Map(opcoesConsulta.map(item => [item.produto_id, nomeProduto(item)])), 'Todos os produtos', true);
    atualizarLotes(true);
    indicadores(porId('indicadores-totais'), resumo.total, financeiro);
    for (const [id, linhas] of [['resumo-produtos', resumo.por_produto], ['resumo-lotes', resumo.por_lote]]) {
      const lista = porId(id);
      lista.replaceChildren();
      for (const linha of linhas) {
        const titulo = linha.lote_id ? 'Lote ' + linha.numero_lote + ' · ' + nomeProduto(linha) : nomeProduto(linha);
        const item = elemento('li', null, 'vendas-linha');
        const totais = elemento('dl', null, 'vendas-indicadores');
        indicadores(totais, linha, financeiro);
        item.append(elemento('h3', titulo), totais);
        lista.append(item);
      }
      porId(id + '-vazio').hidden = Boolean(linhas.length);
    }
  }

  async function carregarPeriodo(mais = false, silencioso = false) {
    const versao = ++periodoVersao;
    if (!mais || !consultaAtiva) consultaAtiva = new URLSearchParams(new FormData(porId('form-periodo')));
    const consulta = new URLSearchParams(consultaAtiva);
    const carregarMais = porId('historico-mais');
    if (mais && proximaPagina) consulta.set('antes_id', proximaPagina);
    if (!mais) {
      for (const id of ['indicadores-totais', 'resumo-produtos', 'resumo-lotes']) porId(id).replaceChildren();
      for (const id of ['resumo-produtos-vazio', 'resumo-lotes-vazio']) porId(id).hidden = true;
      if (area === 'historico') {
        porId('historico-lista').replaceChildren();
        porId('historico-vazio').hidden = true;
        proximaPagina = null;
        carregarMais.hidden = true;
      } else {
        porId('indicadores-dias').replaceChildren();
        porId('indicadores-vazio').hidden = true;
      }
    }
    if (carregarMais) carregarMais.disabled = true;
    if (!silencioso) avisar('Consultando período…');
    try {
      const dados = await api((area === 'historico' ? '/api/vendas?' : '/api/receita-diaria?') + consulta);
      if (versao !== periodoVersao) return;
      if (area === 'historico') {
        const lista = porId('historico-lista');
        for (const venda of dados.vendas) {
          const linha = elemento('li', null, 'vendas-linha');
          linha.append(elemento('h3', 'Venda nº ' + venda.venda_id),
            elemento('p', 'Venda: ' + horario(venda.registrada_em)
              + (venda.estornada_em ? ' · Estorno: ' + horario(venda.estornada_em) : ' · Confirmada')),
            botao('Ver venda nº ' + venda.venda_id, () => carregarDetalhe(venda.venda_id)));
          if (venda.total != null) linha.append(elemento('p', 'Total original: ' + moeda(venda.total)));
          lista.append(linha);
        }
        porId('historico-vazio').hidden = lista.childElementCount > 0;
        proximaPagina = dados.proximo_antes_id;
        carregarMais.hidden = !proximaPagina;
        if (!mais) exibirConsolidado(dados.consolidado);
      } else {
        exibirConsolidado(dados);
        const lista = porId('indicadores-dias');
        for (const dia of dados.dias) {
          const item = elemento('li', null, 'vendas-linha');
          const resumo = elemento('dl', null, 'vendas-indicadores');
          indicadores(resumo, dia, true);
          item.append(elemento('h3', data(dia.dia)), resumo);
          lista.append(item);
        }
        porId('indicadores-vazio').hidden = Boolean(dados.dias.length);
      }
      if (!silencioso) avisar('Consulta concluída.');
      return true;
    } catch (erro) {
      if (versao === periodoVersao && !silencioso) avisar(erro.message, true, true);
      return false;
    } finally {
      if (versao === periodoVersao && carregarMais) carregarMais.disabled = false;
    }
  }

  function inicializarConsulta() {
    porId('filtro-produto').addEventListener('change', () => atualizarLotes(false));
    porId('form-periodo').addEventListener('submit', evento => {
      evento.preventDefault();
      if (area === 'historico') {
        detalheVersao++;
        detalheAtual = null;
        porId('venda-detalhe').hidden = true;
      }
      carregarPeriodo();
    });
    if (area === 'historico') {
      porId('historico-mais').addEventListener('click', () => carregarPeriodo(true));
      const venda = new URLSearchParams(location.search).get('venda');
      if (venda) carregarDetalhe(venda);
      if (responsavel) porId('form-estorno').addEventListener('submit', evento => {
        evento.preventDefault();
        if (pendente || enviando || !detalheAtual || detalheAtual.estornada) return;
        const devolucoes = camposEstorno.filter(campo => campo.fisicas.valueAsNumber > 0).map(campo => ({
          lote_id: campo.loteId, quantidade: campo.fisicas.valueAsNumber, retorno_fisico: true,
          quantidade_em_condicao_revenda: campo.aptas.valueAsNumber,
        }));
        const motivo = new FormData(evento.currentTarget).get('motivo');
        prepararEnvio('estorno', {motivo, devolucoes}, detalheAtual.venda_id);
      });
    }
    carregarPeriodo(false, Boolean(new URLSearchParams(location.search).get('venda')));
  }

  porId('reenviar-operacao').addEventListener('click', enviar);
  exibirPendencia();
  if (erroArmazenamento) avisar('Não foi possível recuperar a operação pendente neste navegador.', true);
  if (area === 'nova') inicializarNovaVenda();
  else inicializarConsulta();
})();
