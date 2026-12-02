"use strict";
// Aucun innerHTML : tout contenu reçu est affiché comme texte.
const $ = (s) => document.querySelector(s);
const store = {
  get() { try { return localStorage.getItem("token") || ""; } catch { return ""; } },
  set(v) { try { v ? localStorage.setItem("token", v) : localStorage.removeItem("token"); } catch {} },
};
let token = store.get();

function show(id, text, isError = false) {
  const out = $(id);
  out.textContent = text;
  out.classList.toggle("error", isError);
}

function logout(message) {
  token = "";
  store.set("");
  location.hash = "";
  // Recharge pour effacer toutes les données affichées.
  if (message) { try { sessionStorage.setItem("message", message); } catch {} }
  location.reload();
}

async function api(path, options = {}) {
  let response;
  try {
    response = await fetch(path, { ...options, headers: { Authorization: "Bearer " + token, ...options.headers } });
  } catch {
    throw new Error("Serveur injoignable.");
  }
  const data = await response.json().catch(() => ({}));
  if (response.status === 401) { logout("Jeton refusé."); }
  if (!response.ok) throw new Error([].concat(data.error || "Erreur " + response.status).join("\n"));
  return data;
}

const json = (method, body) => ({ method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
const number = (v) => Number(String(v).replace(/\s/g, "").replace(",", "."));

function enter() { $("#login").hidden = true; $("#app").hidden = false; }

$("#login").addEventListener("submit", async (e) => {
  e.preventDefault();
  token = $("#token").value.trim();
  const response = await fetch("/memory", { headers: { Authorization: "Bearer " + token } }).catch(() => null);
  if (!response || !response.ok) {
    $("#token").setCustomValidity(response && response.status === 429 ? "Trop d'essais, attends une minute." : "Jeton refusé ou serveur injoignable.");
    $("#token").reportValidity();
    return;
  }
  if ($("#remember").checked) store.set(token);
  $("#token").value = "";
  enter();
});
$("#token").addEventListener("input", (e) => e.target.setCustomValidity(""));

function form(id, out, handler) {
  $(id).addEventListener("submit", async (e) => {
    e.preventDefault();
    show(out, "…");
    try { show(out, await handler(Object.fromEntries(new FormData(e.target)), e.target)); }
    catch (err) { show(out, err.message, true); }
  });
}

form("#risk-form", "#risk-out", async (f) => {
  const body = {};
  for (const [k, v] of Object.entries(f)) body[k] = number(v);
  const r = await api("/risk", json("POST", body));
  if (!r.allowed) return "Trade refusé : " + r.reason;
  return `Taille : ${r.lots} lot\nRisque : ${r.risk_amount}\nR:R : ${r.risk_reward}\n(${r.note})`;
});

form("#structure-form", "#structure-out", async (f) => {
  const candles = f.csv.trim().split("\n").map((line, i) => {
    const p = line.split(",").map((x) => x.trim());
    if (p.length !== 5) throw new Error(`Ligne ${i + 1} : 5 colonnes attendues.`);
    return { time: p[0], open: Number(p[1]), high: Number(p[2]), low: Number(p[3]), close: Number(p[4]) };
  });
  const r = await api("/analyze", json("POST", { symbol: f.symbol, timeframe: f.timeframe, source: f.source, candles }));
  const events = r.events.map((x) => `${x.type} ${x.side} ${x.level} (${x.time})`).join("\n") || "aucun";
  const gaps = r.open_fvgs.map((x) => `${x.side} ${x.low} – ${x.high}`).join("\n") || "aucun";
  return `DONNÉES SAISIES PAR TOI, NON VÉRIFIÉES\nSource déclarée : ${r.data.source} (non vérifiée)\nDernière bougie : ${r.data.last_candle_time}\nStructure : ${r.structure}\n\nÉvénements\n${events}\n\nLiquidité haute : ${r.liquidity.buy_side.join(", ") || "aucune"}\nLiquidité basse : ${r.liquidity.sell_side.join(", ") || "aucune"}\n\nFVG ouverts\n${gaps}\n\n${r.limits}`;
});

async function loadMemory() {
  const { items } = await api("/memory");
  $("#memory-list").replaceChildren(...items.map((item) => {
    const li = document.createElement("li");
    const text = document.createElement("div");
    text.textContent = `${item.category} · ${item.key}\n${item.value}`;
    text.style.whiteSpace = "pre-wrap";
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = "Supprimer";
    button.addEventListener("click", async () => {
      if (!confirm(`Supprimer « ${item.key} » ?`)) return;
      try { await api("/memory", json("DELETE", { category: item.category, key: item.key })); await loadMemory(); }
      catch (err) { show("#memory-out", err.message, true); }
    });
    li.append(text, button);
    return li;
  }));
}

form("#memory-form", "#memory-out", async (f, element) => {
  await api("/memory", json("PUT", f));
  element.reset();
  await loadMemory();
  return "Enregistré.";
});

$("#file").addEventListener("change", async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  show("#docs-out", "Lecture…");
  try {
    const r = await api("/documents/" + encodeURIComponent(file.name.replaceAll("/", "_")), { method: "POST", body: file });
    show("#docs-out", r.text || "Aucun texte trouvé.");
  } catch (err) { show("#docs-out", err.message, true); }
});

async function loadJournal() {
  const { entries } = await api("/audit");
  show("#journal-out", entries.map((x) => `${new Date(x.at).toLocaleString("fr-FR")}  ${x.method} ${x.path}  ${x.status}`).join("\n"));
}

for (const button of document.querySelectorAll("nav button")) {
  button.addEventListener("click", async () => {
    for (const other of document.querySelectorAll("nav button")) {
      other.removeAttribute("aria-current");
      $("#" + other.dataset.tab).hidden = other !== button;
    }
    button.setAttribute("aria-current", "page");
    try {
      if (button.dataset.tab === "memory") await loadMemory();
      if (button.dataset.tab === "journal") await loadJournal();
    } catch (err) { show("#" + button.dataset.tab + "-out", err.message, true); }
  });
}

$("#logout").addEventListener("click", () => logout());
try {
  const message = sessionStorage.getItem("message");
  if (message) { sessionStorage.removeItem("message"); alert(message); }
} catch {}
if (token) enter();
