const API_URL = ["localhost", "127.0.0.1"].includes(location.hostname)
  ? "http://127.0.0.1:8000"
  : "https://api.anastasiia-hodiak.politechlinux.webuniverseua.com";

const $ = (id) => document.getElementById(id);
const today = () => new Date().toLocaleDateString("sv-SE");
let categories = [];

async function api(method, path, body) {
  const res = await fetch(API_URL + path, {
    method,
    headers: {
      "X-API-Key": localStorage.getItem("apiKey") || "",
      ...(body ? { "Content-Type": "application/json" } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (res.status === 204) return null;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = Array.isArray(data.detail) ? data.detail.map((d) => d.msg).join("; ") : data.detail;
    const error = new Error(`${res.status}: ${detail || res.statusText}`);
    error.status = res.status;
    throw error;
  }
  return data;
}

function esc(text) {
  const div = document.createElement("div");
  div.textContent = text ?? "";
  return div.innerHTML;
}

const money = (n) => n.toLocaleString("uk-UA", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

function showError(e) {
  $("error").textContent = e ? e.message : "";
  if (e && e.status === 401) logout("Ключ недійсний або вимкнений");
}

async function run(action) {
  try {
    showError(null);
    await action();
  } catch (e) {
    showError(e);
  }
}

async function login(key) {
  localStorage.setItem("apiKey", key);
  try {
    const logs = await api("GET", "/logs?limit=1");
    $("key-name").textContent = "Ключ: " + logs.key_name;
    $("login").hidden = true;
    $("app").hidden = false;
    $("exp-date").value = today();
    await Promise.all([loadRates(), loadCategories()]);
    await Promise.all([loadExpenses(), loadStats()]);
  } catch (e) {
    logout(e.status === 401 ? "Неправильний ключ" : e.message);
  }
}

function logout(message = "") {
  localStorage.removeItem("apiKey");
  $("app").hidden = true;
  $("login").hidden = false;
  $("key-error").textContent = message;
}

async function loadVersion() {
  try {
    const v = await (await fetch(API_URL + "/version")).json();
    $("version").textContent = `API v${v.version} (${v.git_commit})`;
  } catch {
    $("version").textContent = "API недоступне";
  }
}

async function loadRates() {
  try {
    const data = await api("GET", "/rates?currencies=USD,EUR,PLN");
    $("rates-date").textContent = "на " + data.date + (data.stale ? " (збережені, НБУ недоступний)" : "");
    $("rates").innerHTML = Object.entries(data.rates)
      .map(([code, rate]) => `<div class="rate">${code}<b>${rate.toFixed(2)} ₴</b></div>`)
      .join("");
  } catch (e) {
    $("rates").innerHTML = `<p class="error">${esc(e.message)}</p>`;
  }
}

async function loadCategories() {
  categories = await api("GET", "/categories");
  $("categories").innerHTML = categories.length
    ? categories.map((c) => `
        <li><span>${esc(c.name)}</span>
          <button class="small secondary" onclick="renameCategory(${c.id})">Змінити</button>
          <button class="small danger" onclick="deleteCategory(${c.id})">✕</button></li>`).join("")
    : '<li class="muted">Категорій ще немає</li>';
  const options = categories.map((c) => `<option value="${c.id}">${esc(c.name)}</option>`).join("");
  const selected = $("f-category").value;
  $("exp-category").innerHTML = options;
  $("f-category").innerHTML = '<option value="">Усі категорії</option>' + options;
  $("f-category").value = selected;
}

async function loadExpenses() {
  const params = new URLSearchParams();
  if ($("f-category").value) params.set("category_id", $("f-category").value);
  if ($("f-from").value) params.set("date_from", $("f-from").value);
  if ($("f-to").value) params.set("date_to", $("f-to").value);
  const items = await api("GET", "/expenses?" + params);
  $("expenses").innerHTML = items.length
    ? items.map((e) => `
        <tr><td>${e.spent_on}</td><td>${esc(e.category_name)}</td><td>${esc(e.description)}</td>
          <td class="num">${money(e.amount)}</td>
          <td class="actions">
            <button class="small secondary" onclick="editExpense(${e.id})">Змінити</button>
            <button class="small danger" onclick="deleteExpense(${e.id})">✕</button></td></tr>`).join("")
    : '<tr><td colspan="5" class="muted">Витрат немає</td></tr>';
}

async function loadStats() {
  const currency = $("s-currency").value;
  const [summary, monthly] = await Promise.all([
    api("GET", "/stats/summary?currency=" + currency),
    api("GET", "/stats/monthly?currency=" + currency),
  ]);
  const row = (name, count, total) =>
    `<tr><td>${esc(name)}</td><td class="num">${count}</td><td class="num">${money(total)} ${currency}</td></tr>`;
  $("summary").innerHTML =
    summary.by_category.map((r) => row(r.category, r.count, r.total)).join("") +
    `<tr><td><b>Разом</b></td><td></td><td class="num"><b>${money(summary.total)} ${currency}</b></td></tr>`;
  $("monthly").innerHTML = monthly.months.map((m) => row(m.month, m.count, m.total)).join("") ||
    '<tr><td colspan="3" class="muted">Немає даних</td></tr>';
}

async function refreshData() {
  await loadCategories();
  await Promise.all([loadExpenses(), loadStats()]);
}

function resetExpenseForm() {
  $("expense-form").reset();
  $("exp-id").value = "";
  $("exp-date").value = today();
  $("exp-submit").textContent = "Додати";
  $("exp-cancel").hidden = true;
}

window.editExpense = (id) => run(async () => {
  const e = await api("GET", "/expenses/" + id);
  $("exp-id").value = e.id;
  $("exp-amount").value = e.amount;
  $("exp-category").value = e.category_id;
  $("exp-date").value = e.spent_on;
  $("exp-desc").value = e.description || "";
  $("exp-submit").textContent = "Зберегти";
  $("exp-cancel").hidden = false;
  $("exp-amount").focus();
});

window.deleteExpense = (id) => run(async () => {
  if (!confirm("Видалити витрату?")) return;
  await api("DELETE", "/expenses/" + id);
  await refreshData();
});

window.renameCategory = (id) => run(async () => {
  const category = categories.find((c) => c.id === id);
  const name = prompt("Нова назва категорії", category.name);
  if (!name) return;
  await api("PUT", "/categories/" + id, { name, description: category.description });
  await refreshData();
});

window.deleteCategory = (id) => run(async () => {
  if (!confirm("Видалити категорію?")) return;
  await api("DELETE", "/categories/" + id);
  await refreshData();
});

$("key-form").addEventListener("submit", (e) => {
  e.preventDefault();
  login($("key-input").value.trim());
});

$("logout").addEventListener("click", () => logout());

$("category-form").addEventListener("submit", (e) => {
  e.preventDefault();
  run(async () => {
    await api("POST", "/categories", { name: $("cat-name").value });
    $("cat-name").value = "";
    await refreshData();
  });
});

$("expense-form").addEventListener("submit", (e) => {
  e.preventDefault();
  run(async () => {
    const body = {
      amount: parseFloat($("exp-amount").value),
      category_id: parseInt($("exp-category").value),
      spent_on: $("exp-date").value,
      description: $("exp-desc").value || null,
    };
    const id = $("exp-id").value;
    await api(id ? "PUT" : "POST", id ? "/expenses/" + id : "/expenses", body);
    resetExpenseForm();
    await refreshData();
  });
});

$("exp-cancel").addEventListener("click", resetExpenseForm);
["f-category", "f-from", "f-to"].forEach((id) => $(id).addEventListener("change", () => run(loadExpenses)));
$("f-reset").addEventListener("click", () => {
  $("f-category").value = $("f-from").value = $("f-to").value = "";
  run(loadExpenses);
});
$("s-currency").addEventListener("change", () => run(loadStats));

loadVersion();
if (localStorage.getItem("apiKey")) login(localStorage.getItem("apiKey"));
