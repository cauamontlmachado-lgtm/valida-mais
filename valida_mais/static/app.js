const $ = (selector) => document.querySelector(selector);
const todayISO = document.body.dataset.today || new Intl.DateTimeFormat('sv-SE', {timeZone:'America/Sao_Paulo'}).format(new Date());
const money = (n) => Number(n).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
const dateBR = (s) => new Date(s + "T12:00:00").toLocaleDateString("pt-BR");
const daysUntil = (s) => Math.round((Date.parse(s + 'T00:00:00Z') - Date.parse(todayISO + 'T00:00:00Z')) / 86400000);
let registeredItems = [];
let registeredProducts = [];
let pricesByProduct = new Map();
function inventoryPrice(productId) {
  const product = pricesByProduct.get(String(productId));
  if (product?.preco_base == null) return '<small class="inventory-price">Sem preço cadastrado</small>';
  const base = money(product.preco_base);
  if (product.preco_promocional == null) return '<small class="inventory-price">Preço por unidade: ' + base + '</small>';
  return '<small class="inventory-price">Preço-base: ' + base +
    '<br><strong>Promoção por unidade: ' + money(product.preco_promocional) + '</strong></small>';
}
async function loadStock() {
  const [lots, products] = await Promise.all([api('/api/produtos'), api('/api/catalogo')]);
  registeredItems = lots;
  registeredProducts = products;
  pricesByProduct = new Map(products.map(product => [String(product.id), product]));
}
function productWithoutLotsRow(product) {
  const name = escapeHTML(product.name);
  return `<tr data-product-without-lots="${product.id}">
    <td data-label="Produto / lote"><strong>${name}</strong><small class="product-sub">Sem lotes</small>${inventoryPrice(product.id)}</td>
    <td data-label="Categoria">${escapeHTML(product.category)}</td>
    <td data-label="Validade">Não se aplica</td>
    <td data-label="Saldo">0 un.</td>
    <td data-label="Situação / prazo"><span class="no-stock">Sem lotes cadastrados</span></td>
    <td data-label="Valor em estoque">${money(0)}</td>
    <td data-label="Ações">${product.active === false ? '<span class="no-stock">Produto inativo</span>' :
      `<button type="button" class="btn btn-primary lot-action add-lot-btn" data-product-id="${product.id}" aria-label="Adicionar lote ao produto ${name}">+ Lote</button>`}</td></tr>`;
}
async function api(url, options = {}) {
  const response = await fetch(url, {...options, headers: {'Content-Type': 'application/json', 'X-CSRF-Token': document.querySelector('meta[name="csrf-token"]').content, ...options.headers}});
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(data.erro || 'Não foi possível completar a operação.');
    error.field = data.campo;
    throw error;
  }
  return data;
}
const escapeHTML = (value) => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
function getItems() {
  return registeredItems;
}
function statusFor(item) {
  const d = daysUntil(item.expiry);
  if (d < 0) return { label: "Vencido", cls: "expired", days: d };
  if (d <= 7) return { label: "Urgente", cls: "soon", days: d };
  if (d <= 15) return { label: "Próximo", cls: "soon", days: d };
  return { label: "No prazo", cls: "ok", days: d };
}
const expiryBands = [
  {key: 'vencidos', label: 'Vencidos', interval: 'Antes de hoje', filter: 'vencidos'},
  {key: 'urgentes', label: 'Urgentes', interval: 'Hoje a 7 dias', filter: '7'},
  {key: 'proximos', label: 'Próximos', interval: '8 a 15 dias', filter: '8-15'},
  {key: 'no-prazo', label: 'No prazo', interval: 'Acima de 15 dias', filter: 'mais15'},
];
function bandFor(item) {
  const days = daysUntil(item.expiry);
  return days < 0 ? 'vencidos' : days <= 7 ? 'urgentes' : days <= 15 ? 'proximos' : 'no-prazo';
}
function matchesExpiry(item, filter) {
  const d = daysUntil(item.expiry);
  if (filter === 'vencidos') return d < 0;
  if (filter === '7') return d >= 0 && d <= 7;
  if (filter === '8-15') return d >= 8 && d <= 15;
  if (filter === '15') return d >= 0 && d <= 15;
  if (filter === '30') return d >= 0 && d <= 30;
  if (filter === 'mais15') return d > 15;
  if (filter === 'atencao') return d <= 15;
  return true;
}
function lotLink(item, path = 'lote') {
  const context = document.body.dataset.page === 'produtos' ? location.pathname + location.search : '';
  return `/${path}/${item.id}` + (context ? `?${new URLSearchParams({retorno: context})}` : '');
}
function itemRow(item, mode = 'products') {
  const name = escapeHTML(item.name), lot = escapeHTML(item.lot);
  const status = statusFor(item);
  const days = status.days;
  const unit = Math.abs(days) === 1 ? 'dia' : 'dias';
  const prazo = days < 0 ? `Venceu há ${Math.abs(days)} ${unit}` : days === 0 ? 'Vence hoje' : `Vence em ${days} ${unit}`;
  const detail = `<a href="${escapeHTML(lotLink(item))}">${name}</a><small class="product-sub">Lote ${lot}</small>`;
  const expiry = `<time datetime="${item.expiry}">${dateBR(item.expiry)}</time>`;
  const tag = `<span class="status-tag ${status.cls}">${days === 0 ? 'Vence hoje' : status.label}</span>`;
  const discard = Number(item.quantity) > 0
    ? `<a class="btn btn-outline lot-action" href="${escapeHTML(lotLink(item, 'baixa'))}" aria-label="Registrar baixa do lote ${lot} de ${name}">Registrar baixa</a>`
    : '<span class="no-stock">Sem saldo</span>';
  if (mode === 'dashboard') return `<tr>
    <td data-label="Produto / lote">${detail}</td>
    <td data-label="Validade">${expiry}<small class="product-sub">${prazo}</small></td>
    <td data-label="Saldo">${item.quantity} un.</td>
    <td data-label="Status">${tag}</td>
    <td data-label="Ação">${discard}</td></tr>`;
  return `<tr>
    <td data-label="Produto / lote">${detail}${inventoryPrice(item.product_id)}</td>
    <td data-label="Categoria">${escapeHTML(item.category)}</td>
    <td data-label="Validade">${expiry}</td>
    <td data-label="Saldo">${item.quantity} un.</td>
    <td data-label="Situação / prazo">${Number(item.quantity) === 0 ? '<span class="no-stock">Sem saldo</span>' : tag}<small class="product-sub">${prazo}</small></td>
    <td data-label="Valor em estoque">${money(item.quantity * Number(item.cost))}</td>
    <td data-label="Ações"><div class="inventory-actions">${discard}
      <button type="button" class="btn btn-primary lot-action add-lot-btn"
        data-product-id="${item.product_id}" aria-label="Adicionar lote ao produto ${name}">+ Lote</button>
    </div></td></tr>`;
}
function renderDistribution(items) {
  const total = items.length;
  $('#distribution-total').textContent = total;
  let offset = 0;
  $('#donut-segments').innerHTML = expiryBands.map(band => {
    const count = items.filter(item => bandFor(item) === band.key).length;
    if (!count) return '';
    const percent = count / total * 100;
    const segment = `<circle class="donut-segment band-${band.key}" cx="60" cy="60" r="46" pathLength="100" stroke-dasharray="${percent} ${100 - percent}" stroke-dashoffset="${-offset}" />`;
    offset += percent;
    return segment;
  }).join('');
  $('#distribution-legend').innerHTML = expiryBands.map(band => {
    const count = items.filter(item => bandFor(item) === band.key).length;
    const percent = total ? count / total * 100 : 0;
    const formatted = percent.toLocaleString('pt-BR', {maximumFractionDigits: 1});
    return `<li><a class="legend-link band-${band.key}" href="/produtos?filtro=${band.filter}&amp;saldo=com-saldo&amp;ordenar=validade">
      <span class="legend-swatch" aria-hidden="true"></span><span>${band.label}<small>${band.interval}</small></span>
      <span class="legend-count">${count} <small>(${formatted}%)</small></span></a></li>`;
  }).join('');
  $('#distribution-content').setAttribute('aria-busy', 'false');
  $('#distribution-message').textContent = total ? '' : 'Nenhum lote com saldo positivo.';
}
function initDashboard() {
  const items = getItems().filter(i => i.quantity > 0);
  const exp = items.filter(i => matchesExpiry(i, '15'));
  const expired = items.filter(i => matchesExpiry(i, 'vencidos'));
  $('#stat-products').textContent = registeredProducts.length;
  $('#stat-expiring').textContent = exp.length;
  $('#stat-expired').textContent = expired.length;
  $('#stat-risk').textContent = money(exp.reduce((sum, i) => sum + i.quantity * Number(i.cost), 0));
  const rows = [...expired, ...exp].sort((a, b) => a.expiry.localeCompare(b.expiry) || a.id - b.id).slice(0, 5);
  $('#dashboard-expiring').innerHTML = rows.map(i => itemRow(i, 'dashboard')).join('') ||
    '<tr><td colspan="5">Nenhum lote requer atenção. Consulte os demais lotes no inventário.</td></tr>';
  renderDistribution(items);
}
function initProducts() {
  const controls = {q: $('#product-search'), categoria: $('#category-filter'),
    filtro: $('#inventory-expiry-filter'), saldo: $('#inventory-stock-filter')};
  // Categorias já presentes nos registros também devem poder ser consultadas.
  for (const category of [...new Set(registeredProducts.map(i => i.category))].sort()) {
    if (![...controls.categoria.options].some(option => option.value === category)) {
      controls.categoria.add(new Option(category, category));
    }
  }
  const readFilters = () => {
    const params = new URLSearchParams(location.search);
    for (const [key, control] of Object.entries(controls)) {
      const value = params.get(key) || '';
      if (control.tagName === 'SELECT') {
        control.value = [...control.options].some(option => option.value === value) ? value : '';
      } else control.value = value.slice(0, 150);
    }
  };
  const render = () => {
    const params = new URLSearchParams();
    for (const [key, control] of Object.entries(controls)) {
      if (control.value.trim()) params.set(key, control.value.trim());
    }
    params.set('ordenar', 'validade');
    history.replaceState(null, '', `/produtos?${params}`);
    const items = getItems();
    const q = controls.q.value.trim().toLowerCase();
    const filtered = items.filter(i =>
      (i.name.toLowerCase().includes(q) || (i.barcode || '').toLowerCase().includes(q) || (i.lot || '').toLowerCase().includes(q)) &&
      (!controls.categoria.value || i.category === controls.categoria.value) &&
      matchesExpiry(i, controls.filtro.value) &&
      (!controls.saldo.value || (controls.saldo.value === 'com-saldo' ? i.quantity > 0 : controls.saldo.value === 'zerado' && Number(i.quantity) === 0))
    ).sort((a, b) => a.expiry.localeCompare(b.expiry) || a.id - b.id);
    const productsWithLots = new Set(items.map(i => Number(i.product_id)));
    const withoutLots = registeredProducts.filter(p => !productsWithLots.has(Number(p.id)) &&
      (!q || p.name.toLowerCase().includes(q) || (p.barcode || '').toLowerCase().includes(q)) &&
      (!controls.categoria.value || p.category === controls.categoria.value) &&
      !controls.filtro.value && (!controls.saldo.value || controls.saldo.value === 'sem-lotes'));
    $('#products-table').innerHTML = filtered.map(i => itemRow(i)).join('') + withoutLots.map(productWithoutLotsRow).join('');
    $('#products-empty').classList.toggle('hidden', filtered.length + withoutLots.length > 0);
    $('#product-count').textContent = registeredProducts.length;
    $('#lot-count').textContent = items.length;
    $('#unit-count').textContent = items.reduce((sum, i) => sum + Number(i.quantity), 0);
    const labels = [];
    if (controls.q.value.trim()) labels.push(`Busca: “${controls.q.value.trim()}”`);
    for (const key of ['categoria', 'filtro', 'saldo']) {
      const control = controls[key];
      if (control.value) labels.push(control.selectedOptions[0].textContent);
    }
    $('#inventory-filter-summary').textContent = `${filtered.length} de ${items.length} lotes encontrados. ` +
      `Produtos sem lotes exibidos: ${withoutLots.length}. ` +
      (labels.length ? `Filtros: ${labels.join('; ')}.` : 'Inclui lotes zerados e produtos sem lotes.');
    $('#clear-filters').disabled = !labels.length;
  };
  readFilters();
  controls.q.addEventListener('input', render);
  for (const key of ['categoria', 'filtro', 'saldo']) controls[key].addEventListener('change', render);
  $('#clear-filters').addEventListener('click', () => {
    Object.values(controls).forEach(control => { control.value = ''; });
    render();
    controls.q.focus();
  });
  window.addEventListener('popstate', () => { readFilters(); render(); });
  const modal = $("#product-modal");
  const open = () => { modal.classList.remove("hidden"); $('#product-form input:not([type="hidden"])').focus(); };
  const close = () => { modal.classList.add("hidden"); $('#open-form').focus(); };
  $("#open-form").addEventListener("click", open);
  $("#close-form").addEventListener("click", close);
  $("#cancel-form").addEventListener("click", close);
  modal.addEventListener("click", (e) => {
    if (e.target === modal) close();
  });
  document.addEventListener('keydown', e => { if (e.key === 'Escape') close(); });
  const entryFeedback = $('#entry-feedback');
  async function refreshAfterEntry(message) {
    entryFeedback.textContent = message;
    entryFeedback.classList.remove('hidden');
    try {
      await loadStock();
      render();
      document.querySelector('.status-pill').textContent = 'Registros carregados';
    } catch {
      entryFeedback.textContent = message + ' Não foi possível atualizar a listagem. Recarregue a página; não repita esta entrada.';
      document.querySelector('.status-pill').textContent = 'Listagem desatualizada';
    }
  }
  $("#product-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const button = e.target.querySelector('button[type="submit"]');
    if (button.disabled) return;
    entryFeedback.textContent = '';
    entryFeedback.classList.add('hidden');
    const f = new FormData(e.target);
    const errorBox = $('#product-form-error');
    errorBox.textContent = '';
    errorBox.classList.add('hidden');
    $('#product-barcode').removeAttribute('aria-invalid');
    e.target.elements.expiry.removeAttribute('aria-invalid');
    button.disabled = true;
    let result;
    try {
      result = await api('/api/produtos', {method: 'POST', body: JSON.stringify({
        name: f.get('name').trim(), barcode: f.get('barcode').trim(), category: f.get('category'),
        lot: f.get('lot').trim(), quantity: Number(f.get('quantity')), expiry: f.get('expiry'), cost: Number(f.get('cost')),
      })});
    } catch (error) {
      errorBox.textContent = error.message;
      errorBox.classList.remove('hidden');
      const field = error.field === 'barcode' ? $('#product-barcode') : error.field === 'expiry' ? e.target.elements.expiry : null;
      if (field) { field.setAttribute('aria-invalid', 'true'); field.focus(); }
      button.disabled = false;
      return;
    }
    e.target.reset();
    close();
    await refreshAfterEntry(result.mensagem || 'Entrada de estoque registrada com sucesso!');
    button.disabled = false;
  });

  // Entrada de lotes em produtos existentes
  const lotModal = $("#add-lot-modal");
  const lotForm = $("#add-lot-form");
  const lotError = $("#add-lot-error");
  let lastLotTrigger = null;

  function closeLotModal() {
    lotModal.classList.add("hidden");
    lotForm.reset();
    lotError.classList.add("hidden");
    lotError.textContent = "";
    lastLotTrigger?.focus();
  }

  $("#products-table").addEventListener("click", (event) => {
    const button = event.target.closest(".add-lot-btn");

    if (!button) return;

    const productId = Number(button.dataset.productId);
    const product = registeredProducts.find(item => Number(item.id) === productId);

    if (!product) {
      showToast("Produto não encontrado.");
      return;
    }

    lastLotTrigger = button;
    $("#add-lot-product-id").value = productId;
    $("#add-lot-product-name").textContent = product.name;

    lotModal.classList.remove("hidden");
    lotForm.elements.namedItem("lot").focus();
  });

  $("#close-add-lot").addEventListener("click", closeLotModal);
  $("#cancel-add-lot").addEventListener("click", closeLotModal);

  lotModal.addEventListener("click", (event) => {
    if (event.target === lotModal) closeLotModal();
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" &&
        !lotModal.classList.contains("hidden")) {
      closeLotModal();
    }
  });

  lotForm.addEventListener('submit', async event => {
    event.preventDefault();
    const button = lotForm.querySelector('button[type="submit"]');
    if (button.disabled) return;
    entryFeedback.textContent = '';
    entryFeedback.classList.add('hidden');
    const productId = $('#add-lot-product-id').value;
    const data = new FormData(lotForm);
    lotError.textContent = '';
    lotError.classList.add('hidden');
    lotForm.elements.expiry.removeAttribute('aria-invalid');
    button.disabled = true;
    let result;
    try {
      result = await api(`/api/produtos/${productId}/lotes`, {method: 'POST', body: JSON.stringify({
        lot: data.get('lot').trim(), quantity: Number(data.get('quantity')),
        expiry: data.get('expiry'), cost: data.get('cost'),
      })});
    } catch (error) {
      lotError.textContent = error.message;
      lotError.classList.remove('hidden');
      if (error.field === 'expiry') {
        lotForm.elements.expiry.setAttribute('aria-invalid', 'true');
        lotForm.elements.expiry.focus();
      }
      button.disabled = false;
      return;
    }
    closeLotModal();
    await refreshAfterEntry(result.mensagem || 'Entrada de estoque registrada com sucesso!');
    // A recarga substitui as linhas e pode retirar o produto do filtro "sem lotes".
    (document.querySelector(`.add-lot-btn[data-product-id="${Number(productId)}"]`) || $('#product-search')).focus();
    button.disabled = false;
  });

  render();
}
let toastTimer;

// Mantém a navegação por Tab no diálogo aberto, inclusive nos extremos.
document.addEventListener('keydown', event => {
  if (event.key !== 'Tab') return;
  const modal = document.querySelector('.modal-backdrop:not(.hidden)');
  if (!modal) return;
  const controls = [...modal.querySelectorAll('a[href], button:not([disabled]), input:not([disabled]):not([type="hidden"]), select:not([disabled]), textarea:not([disabled])')]
    .filter(control => control.getClientRects().length);
  const first = controls[0], last = controls[controls.length - 1];
  if (!first) return;
  if (event.shiftKey && (document.activeElement === first || !modal.contains(document.activeElement))) {
    event.preventDefault(); last.focus();
  } else if (!event.shiftKey && (document.activeElement === last || !modal.contains(document.activeElement))) {
    event.preventDefault(); first.focus();
  }
});

function showToast(msg, tipo = "sucesso") {
  let el = document.querySelector("#toast");

  if (!el) {
    el = document.createElement("div");
    el.id = "toast";
    document.body.appendChild(el);
  }

  clearTimeout(toastTimer);

  el.className = `toast toast-${tipo}`;
  el.setAttribute("role", tipo === "erro" ? "alert" : "status");

  el.textContent = msg;
  el.classList.remove("hidden");

  toastTimer = setTimeout(() => {
    el.classList.add("hidden");
  }, 3500);
}

document.addEventListener("DOMContentLoaded", async () => {
  const page = document.body.dataset.page;
  try {
  if (['dashboard','produtos'].includes(page)) {
    const state = document.querySelector('.status-pill');
    if (state) state.textContent = 'Carregando registros…';
    await loadStock();
    if (state) state.textContent = registeredProducts.length ? 'Registros carregados' : 'Nenhum produto cadastrado';
  }
  if (page === "dashboard") initDashboard();
  if (page === "produtos") initProducts();
  if (page === 'confirmacao-baixa') {
    const form = document.querySelector('.confirmation-form');
    const quantity = $('#discard-quantity');
    const cost = Number(form.dataset.cost);
    const operationKey = crypto.randomUUID();
    const summary = $('#discard-summary');
    const errorMessage = $('#discard-error');
    let submitting = false;
    const updateSummary = () => {
      const valid = !quantity.disabled && quantity.checkValidity();
      const amount = Number(quantity.value);
      $('#discard-value').textContent = valid ? money(amount * cost) : '—';
      summary.textContent = valid
        ? `Você vai retirar ${amount} ${amount === 1 ? 'unidade' : 'unidades'} deste lote.`
        : quantity.disabled ? 'Este lote não possui unidades disponíveis para retirada.'
        : 'Informe uma quantidade válida para conferir a retirada.';
    };
    quantity.addEventListener('input', updateSummary);
    // Atualiza também valores restaurados pelo navegador ao voltar à página.
    window.addEventListener('pageshow', updateSummary);
    form.addEventListener('submit', async e => {
      e.preventDefault();
      if (submitting || quantity.disabled || !form.reportValidity()) return;
      const button = form.querySelector('button[type="submit"]');
      submitting = true;
      errorMessage.textContent = '';
      button.disabled = true;
      button.textContent = 'Registrando baixa…';
      form.setAttribute('aria-busy', 'true');
      let result;
      try {
        const body = Object.fromEntries(new FormData(form)); body.operation_key = operationKey;
        result = await api(`/api/lotes/${form.dataset.lot}/baixas`, {method:'POST', body:JSON.stringify(body)});
      } catch (error) {
        errorMessage.textContent = error.message;
        submitting = false;
        button.disabled = false;
        button.textContent = 'Confirmar baixa';
        form.removeAttribute('aria-busy');
        return;
      }
      summary.textContent = result.mensagem || 'Baixa registrada com sucesso.';
      button.textContent = 'Baixa registrada';
      form.removeAttribute('aria-busy');
      location.href = `/lote/${form.dataset.lot}` + (form.dataset.return ? `?${new URLSearchParams({retorno: form.dataset.return})}` : '');
    });
  }
  } catch (error) {
    const state = document.querySelector('.status-pill');
    if (state) state.textContent = 'Não foi possível carregar';
    showToast(error.message, "erro");
    if (page === 'dashboard') {
      $('#dashboard-expiring').innerHTML = '<tr><td colspan="5">Não foi possível carregar os lotes. Atualize a página para tentar novamente.</td></tr>';
      $('#distribution-content').setAttribute('aria-busy', 'false');
      $('#distribution-message').textContent = 'Distribuição indisponível. Atualize a página para tentar novamente.';
    }
    if (page === 'produtos') $('#inventory-filter-summary').textContent = 'Consulta indisponível.';
    const target = $('#products-empty');
    if (target) { target.textContent = 'Não foi possível carregar os registros. Atualize a página para tentar novamente.'; target.classList.remove('hidden'); }
  }
});


document.querySelectorAll(".toggle-senha").forEach(botao => {
    botao.addEventListener("click", function () {
        const idCampo = this.getAttribute("aria-controls");
        const input = document.getElementById(idCampo);

        if (!input) return;

        const mostrar = input.type === "password";

        input.type = mostrar ? "text" : "password";

        this.setAttribute(
            "aria-label",
            mostrar ? "Ocultar senha" : "Mostrar senha"
        );

        this.setAttribute(
            "aria-pressed",
            String(mostrar)
        );
    });
});

window.addEventListener('pageshow', event => {
  if (event.persisted && ['dashboard', 'produtos'].includes(document.body.dataset.page)) location.reload();
});
