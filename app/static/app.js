// RecetIA — cliente web (vanilla JS, sin dependencias)
const state = { sessionId: null, ingredients: [], recipes: [], selectedId: null, busy: false };

const $ = (sel) => document.querySelector(sel);
const el = (tag, cls, text) => {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined) node.textContent = text;
  return node;
};

async function api(path, options = {}) {
  const resp = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
    body: options.body ? JSON.stringify(options.body) : undefined,
  });
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    const detail = Array.isArray(data.detail)
      ? data.detail.map((d) => d.msg.replace("Value error, ", "")).join(". ")
      : data.detail;
    throw new Error(detail || `Error ${resp.status}`);
  }
  return data;
}

// ---------------------------------------------------------------- ingredientes
function renderChips() {
  const list = $("#chips");
  list.innerHTML = "";
  state.ingredients.forEach((name, idx) => {
    const li = el("li", "", name);
    const rm = el("button", "", "×");
    rm.type = "button";
    rm.setAttribute("aria-label", `Quitar ${name}`);
    rm.onclick = () => { state.ingredients.splice(idx, 1); renderChips(); };
    li.appendChild(rm);
    list.appendChild(li);
  });
  $("#suggest-btn").disabled = state.ingredients.length === 0 || state.busy;
}

function addIngredients(text) {
  text.split(/,|\sy\s/).map((t) => t.trim()).filter(Boolean).forEach((t) => {
    const exists = state.ingredients.some((i) => i.toLowerCase() === t.toLowerCase());
    if (!exists && state.ingredients.length < 20) state.ingredients.push(t);
  });
  renderChips();
}

let searchTimer;
$("#ing-input").addEventListener("input", (e) => {
  clearTimeout(searchTimer);
  const q = e.target.value.split(",").pop().trim();
  if (q.length < 2) return;
  searchTimer = setTimeout(async () => {
    const { items } = await api(`/api/ingredients?q=${encodeURIComponent(q)}`);
    $("#ing-suggestions").innerHTML = items.map((i) => `<option value="${i}">`).join("");
  }, 200);
});

$("#ing-form").addEventListener("submit", (e) => {
  e.preventDefault();
  addIngredients($("#ing-input").value);
  $("#ing-input").value = "";
});

// --------------------------------------------------------------------- recetas
function renderRecipes() {
  const grid = $("#recipes");
  grid.innerHTML = "";
  if (!state.recipes.length) {
    grid.innerHTML = '<div class="empty"><p>Agrega al menos un ingrediente y presiona <strong>Sugerir recetas</strong>.</p></div>';
    return;
  }
  const tpl = $("#recipe-tpl");
  state.recipes.forEach((r) => {
    const card = tpl.content.firstElementChild.cloneNode(true);
    card.dataset.id = r.id;
    card.classList.toggle("selected", r.id === state.selectedId);
    card.querySelector("h3").textContent = r.title;
    card.querySelector(".meta").textContent =
      `⏱ ${r.time_minutes} min · 🍽 ${r.servings} porciones · ${r.difficulty}`;
    card.querySelector(".desc").textContent = r.description;
    const tags = card.querySelector(".tags");
    if (r.adjustment) tags.appendChild(el("span", "tag adj", `ajuste: ${r.adjustment}`));
    r.tags.forEach((t) => tags.appendChild(el("span", "tag", t)));
    const ings = card.querySelector(".ing-list");
    r.ingredients.forEach((i) => {
      ings.appendChild(el("li", i.available ? "" : "missing", `${i.quantity ? i.quantity + " · " : ""}${i.name}`));
    });
    const steps = card.querySelector(".steps");
    r.steps.forEach((s) => steps.appendChild(el("li", "", s)));
    const warns = card.querySelector(".warnings");
    r.warnings.forEach((w) => warns.appendChild(el("li", "", `⚠️ ${w}`)));
    const select = () => { state.selectedId = r.id; renderRecipes(); updateTarget(); };
    card.onclick = select;
    card.onkeydown = (e) => { if (e.key === "Enter") select(); };
    grid.appendChild(card);
  });
}

function updateTarget() {
  const r = state.recipes.find((x) => x.id === state.selectedId);
  $("#chat-target").textContent = r
    ? `Ajustando: «${r.title}»`
    : "Selecciona una receta para ajustarla.";
}

function mergeRecipes(newOnes, { replace }) {
  if (replace) state.recipes = newOnes;
  else state.recipes = [...newOnes, ...state.recipes];
  if (newOnes.length) state.selectedId = newOnes[0].id;
  renderRecipes();
  updateTarget();
}

// ----------------------------------------------------------------------- traza
function renderTrace(steps) {
  const list = $("#trace");
  list.innerHTML = "";
  steps.forEach((s) => {
    const li = el("li", s.status);
    li.innerHTML = `<b></b> — <span class="a"></span><span class="ms">${s.duration_ms} ms</span><span class="d"></span>`;
    li.querySelector("b").textContent = s.agent;
    li.querySelector(".a").textContent = s.action;
    li.querySelector(".d").textContent = s.detail;
    list.appendChild(li);
  });
}

// ------------------------------------------------------------------------ chat
function addMessage(role, text, extra = "") {
  const box = $("#messages");
  const msg = el("div", `msg ${role} ${extra}`, text);
  box.appendChild(msg);
  box.scrollTop = box.scrollHeight;
  return msg;
}

function setBusy(busy) {
  state.busy = busy;
  document.querySelectorAll("button").forEach((b) => (b.disabled = busy));
  if (!busy) renderChips();
}

function showNotice(text) {
  const n = $("#notice");
  n.hidden = !text;
  n.textContent = text || "";
}

$("#suggest-btn").addEventListener("click", async () => {
  if (!state.ingredients.length) return;
  setBusy(true);
  showNotice("");
  const thinking = addMessage("assistant", "Los agentes están preparando tus recetas…", "thinking");
  try {
    const data = await api(`/api/sessions/${state.sessionId}/suggestions`, {
      method: "POST",
      body: { ingredients: state.ingredients, max_recipes: Number($("#count").value) },
    });
    thinking.remove();
    renderTrace(data.trace);
    mergeRecipes(data.recipes, { replace: true });
    if (data.warnings.length) showNotice(data.warnings.join(" "));
    addMessage("assistant", `Te propongo ${data.recipes.length} receta(s). Elige una y pídeme ajustes.`);
  } catch (err) {
    thinking.remove();
    showNotice(err.message);
  } finally {
    setBusy(false);
  }
});

async function sendChat(message) {
  if (!message.trim()) return;
  addMessage("user", message);
  setBusy(true);
  const thinking = addMessage("assistant", "Pensando…", "thinking");
  try {
    const data = await api(`/api/sessions/${state.sessionId}/chat`, {
      method: "POST",
      body: { message, recipe_id: state.selectedId },
    });
    thinking.remove();
    addMessage("assistant", data.reply);
    renderTrace(data.trace);
    if (data.recipes.length) mergeRecipes(data.recipes, { replace: data.intent === "new_ingredients" });
  } catch (err) {
    thinking.remove();
    addMessage("assistant", `⚠️ ${err.message}`);
  } finally {
    setBusy(false);
  }
}

$("#chat-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const input = $("#chat-input");
  sendChat(input.value);
  input.value = "";
});
document.querySelectorAll(".chip-btn").forEach((b) => b.addEventListener("click", () => sendChat(b.dataset.msg)));

// ------------------------------------------------------------------------ init
(async function init() {
  try {
    const health = await api("/api/health");
    const status = $("#status");
    status.textContent = `IA: ${health.llm} · KB: ${health.knowledge_base}`;
    status.classList.add("ok");
    const stored = sessionStorage.getItem("recetia.session");
    if (stored) {
      try {
        const s = await api(`/api/sessions/${stored}`);
        state.sessionId = stored;
        state.ingredients = s.ingredients;
        state.recipes = s.recipes.slice().reverse();
        state.selectedId = state.recipes[0]?.id ?? null;
        s.messages.forEach((m) => addMessage(m.role, m.content));
      } catch { /* sesión expirada */ }
    }
    if (!state.sessionId) {
      const { session_id } = await api("/api/sessions", { method: "POST" });
      state.sessionId = session_id;
      sessionStorage.setItem("recetia.session", session_id);
      addMessage("assistant", "¡Hola! Dime qué ingredientes tienes y te sugiero recetas.");
    }
    renderChips();
    renderRecipes();
    updateTarget();
  } catch (err) {
    $("#status").textContent = "sin conexión con el servidor";
    showNotice(err.message);
  }
})();
