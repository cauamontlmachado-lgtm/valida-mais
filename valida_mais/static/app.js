const $ = (selector) => document.querySelector(selector);
const todayISO = new Intl.DateTimeFormat('sv-SE', {timeZone:'America/Sao_Paulo'}).format(new Date());
const money = (n) => Number(n).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
const dateBR = (s) => new Date(s + "T12:00:00").toLocaleDateString("pt-BR");
const daysUntil = (s) => Math.round((Date.parse(s + 'T00:00:00Z') - Date.parse(todayISO + 'T00:00:00Z')) / 86400000);
let registeredItems = [];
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
function itemRow(item, mode = "expiry") {
  item = {...item, name: escapeHTML(item.name), lot: escapeHTML(item.lot), category: escapeHTML(item.category), barcode: escapeHTML(item.barcode)};
  const s = statusFor(item);
  const value = item.quantity * Number(item.cost);
  const thumb = '<span class="product-thumb">📦</span>';
  if (mode === "dashboard")
    return `<tr><td><div class="product-cell">${thumb}<a href="/lote/${item.id}">${item.name}<small class="product-sub">${item.lot}</small></a></div></td><td>${item.quantity} un.</td><td>${dateBR(item.expiry)}</td><td><span class="status-tag ${s.cls}">${s.label}</span></td></tr>`;
  if (mode === "products")
    return `
  <tr>
      <td>
        <div class="product-cell">
          ${thumb}
          <a href="/lote/${item.id}">
            ${item.name}
            <small class="product-sub">
              ${item.lot}
            </small>
          </a>
        </div>
      </td>

      <td>${item.category}</td>

      <td>${item.quantity} un.</td>

      <td>${dateBR(item.expiry)}</td>

      <td>
        <div class="inventory-actions">

          <button
            type="button"
            class="btn btn-primary lot-action add-lot-btn"
            data-product-id="${item.product_id}"
            aria-label="Adicionar lote ao produto ${item.name}"
          >
            + Lote
          </button>

          ${
            Number(item.quantity) > 0
              ? `
                <a
                  class="btn btn-outline lot-action"
                  href="/baixa/${item.id}"
                  aria-label="Registrar baixa do lote ${item.lot}"
                >
                  Dar baixa
                </a>
              `
              : `<span class="no-stock">Sem estoque</span>`
          }

        </div>
      </td>
    </tr>`;

  const prazo =
    s.days < 0 ? `há ${Math.abs(s.days)} dia(s)` : s.days === 0 ? "Hoje" : `em ${s.days} dia(s)`;
  return `<tr><td><div class="product-cell">${thumb}<a href="/lote/${item.id}">${item.name}<small class="product-sub">${item.lot}</small></a></div></td><td>${item.quantity} un.</td><td>${dateBR(item.expiry)}</td><td>${prazo}</td><td>${money(value)}</td><td><span class="status-tag ${s.cls}">${s.label}</span></td></tr>`;
}
function initDashboard() {
  const items = getItems().filter(i => i.quantity > 0);
  const exp = items.filter((i) => daysUntil(i.expiry) >= 0 && daysUntil(i.expiry) <= 15);
  const expired = items.filter((i) => daysUntil(i.expiry) < 0);
  const risk = exp.reduce((sum, i) => sum + i.quantity * Number(i.cost), 0);
  $("#stat-products").textContent = new Set(getItems().map((i) => i.product_id)).size;
  $("#stat-expiring").textContent = exp.length;
  $("#stat-expired").textContent = expired.length;
  $("#stat-risk").textContent = money(risk);
  const rows = [...expired, ...exp].sort((a, b) => a.expiry.localeCompare(b.expiry)).slice(0, 5);
  $("#dashboard-expiring").innerHTML =
    rows.map((i) => itemRow(i, "dashboard")).join("") ||
    '<tr><td colspan="4">Nenhum lote requer atenção.</td></tr>';
}
function initProducts() {
  const render = () => {
    const items = getItems();
    const q = $("#product-search").value.toLowerCase();
    const cat = $("#category-filter").value;
    const filtered = items.filter(
      (i) =>
        (i.name.toLowerCase().includes(q) ||
          (i.barcode || "").includes(q) ||
          (i.lot || "").toLowerCase().includes(q)) &&
        (!cat || i.category === cat),
    );
    $("#products-table").innerHTML = filtered.map((i) => itemRow(i, "products")).join("");
    $("#products-empty").classList.toggle("hidden", filtered.length > 0);
    $("#product-count").textContent = new Set(items.map((i) => i.product_id)).size;
    $("#lot-count").textContent = items.length;
    $("#unit-count").textContent = items.reduce((s, i) => s + Number(i.quantity), 0);
  };
  $("#product-search").addEventListener("input", render);
  $("#category-filter").addEventListener("change", render);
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
  $("#product-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const f = new FormData(e.target);
    const button = e.target.querySelector('button[type="submit"]');
    const errorBox = $('#product-form-error');
    errorBox.textContent = '';
    errorBox.classList.add('hidden');
    $('#product-barcode').removeAttribute('aria-invalid');
    button.disabled = true;
    try {
    await api('/api/produtos', {method: 'POST', body: JSON.stringify({
      name: f.get("name").trim(),
      barcode: f.get("barcode").trim(),
      category: f.get("category"),
      lot: f.get("lot").trim(),
      quantity: Number(f.get("quantity")),
      expiry: f.get("expiry"),
      cost: Number(f.get("cost")),
    })});
    e.target.reset();
    close();
    try { registeredItems = await api('/api/produtos'); }
    catch { showToast('Cadastro salvo. Atualize a página para recarregar o estoque.'); return; }
    render();
    showToast("Produto e lote cadastrados com sucesso!", "sucesso");
    } catch (error) {
      errorBox.textContent = error.message;
      errorBox.classList.remove('hidden');
      if (error.field === 'barcode') { $('#product-barcode').setAttribute('aria-invalid', 'true'); $('#product-barcode').focus(); }
    }
    finally { button.disabled = false; }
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
    const product = getItems().find(
      (item) => Number(item.product_id) === productId
    );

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

  lotForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const button = lotForm.querySelector('button[type="submit"]');
    const productId = $("#add-lot-product-id").value;
    const formData = new FormData(lotForm);

    lotError.textContent = "";
    lotError.classList.add("hidden");
    button.disabled = true;

    try {
      const result = await api(
        `/api/produtos/${productId}/lotes`,
        {
          method: "POST",
          body: JSON.stringify({
            lot: formData.get("lot").trim(),
            quantity: Number(formData.get("quantity")),
            expiry: formData.get("expiry"),
            cost: formData.get("cost")
          })
        }
      );

      registeredItems = await api("/api/produtos");
      render();
      closeLotModal();

      showToast(
        result.mensagem || "Lote adicionado com sucesso!",
        "sucesso"
      );

    } catch (error) {
      lotError.textContent = error.message;
      lotError.classList.remove("hidden");
    } finally {
      button.disabled = false;
    }
  });

  render();
}
function initExpiry() {
  const params = new URLSearchParams(location.search);
  if (params.get("filtro") === "vencidos") $("#expiry-filter").value = "vencidos";
  const render = () => {
    const items = getItems().filter(i => i.quantity > 0);
    const q = $("#expiry-search").value.toLowerCase();
    const filter = $("#expiry-filter").value;
    const filtered = items
      .filter((i) => {
        const d = daysUntil(i.expiry);
        const matchesQ = i.name.toLowerCase().includes(q) || i.lot.toLowerCase().includes(q);
        let matches = true;
        if (filter === "vencidos") matches = d < 0;
        else if (filter === "7") matches = d >= 0 && d <= 7;
        else if (filter === "15") matches = d >= 0 && d <= 15;
        else if (filter === "30") matches = d >= 0 && d <= 30;
        return matchesQ && matches;
      })
      .sort((a, b) => a.expiry.localeCompare(b.expiry));
    $("#expiry-table").innerHTML = filtered.map((i) => itemRow(i, "expiry")).join("");
    $("#expiry-empty").classList.toggle("hidden", filtered.length > 0);
    const all = getItems().filter(i => i.quantity > 0);
    const exp = all.filter((i) => daysUntil(i.expiry) < 0);
    const week = all.filter((i) => daysUntil(i.expiry) >= 0 && daysUntil(i.expiry) <= 7);
    const fortnight = all.filter((i) => daysUntil(i.expiry) > 7 && daysUntil(i.expiry) <= 15);
    const risk = all
      .filter((i) => daysUntil(i.expiry) >= 0 && daysUntil(i.expiry) <= 15)
      .reduce((s, i) => s + i.quantity * Number(i.cost), 0);
    $("#expired-count").textContent = exp.length;
    $("#week-count").textContent = week.length;
    $("#fortnight-count").textContent = fortnight.length;
    $("#expiry-value").textContent = money(risk);
  };
  $("#expiry-search").addEventListener("input", render);
  $("#expiry-filter").addEventListener("change", render);
  render();
}

let toastTimer;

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
  if (['dashboard','produtos','validade'].includes(page)) {
    const state = document.querySelector('.status-pill');
    if (state) state.textContent = 'Carregando registros…';
    registeredItems = await api('/api/produtos');
    if (state) state.textContent = registeredItems.length ? 'Registros carregados' : 'Nenhum lote cadastrado';
    if (page === 'dashboard' && registeredItems.length) {
      document.querySelector('.welcome-card h2').textContent = 'Acompanhe seu estoque.';
      document.querySelector('.welcome-card p').textContent = 'Consulte os lotes e priorize os próximos vencimentos.';
    }
  }
  if (page === "dashboard") initDashboard();
  if (page === "produtos") initProducts();
  if (page === "validade") initExpiry();
  if (page === 'confirmacao-baixa') {
    const form = document.querySelector('.confirmation-form');
    const quantity = $('#discard-quantity');
    const cost = Number(form.dataset.cost);
    const operationKey = crypto.randomUUID();
    quantity.addEventListener('input', () => { $('#discard-value').textContent = quantity.checkValidity() ? money(Number(quantity.value) * cost) : '—'; });
    form.addEventListener('submit', async e => {
      e.preventDefault();
      const button = form.querySelector('button[type="submit"]');
      button.disabled = true;
      try {
        const body = Object.fromEntries(new FormData(form)); body.operation_key = operationKey;
        await api(`/api/lotes/${form.dataset.lot}/baixas`, {method:'POST', body:JSON.stringify(body)});
        location.href = `/lote/${form.dataset.lot}`;
      } catch (error) { showToast(error.message, "erro"); button.disabled = false; }
    });
  }
  } catch (error) {
    const state = document.querySelector('.status-pill');
    if (state) state.textContent = 'Não foi possível carregar';
    showToast(error.message, "erro");
    const target = $('#products-empty') || $('#expiry-empty');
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
