/* ===== Рабочий стол — клиентская логика (vanilla JS) ===== */

// FastAPI отдаёт и фронт, и API с одного origin — путь относительный.
const API = "";

const state = {
  clients: [],
  byId: {},
  view: "today",
  weekStart: mondayOf(new Date()),
  active: null,      // активная запись time_log
  tick: null,        // setInterval для часов
  editId: null,      // редактируемая задача (или null = новая)
};

// ---------- утилиты ----------
const $ = (sel, root = document) => root.querySelector(sel);
const el = (tag, cls, html) => { const n = document.createElement(tag); if (cls) n.className = cls; if (html != null) n.innerHTML = html; return n; };
const fmtDate = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const esc = (s) => (s || "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

function mondayOf(d) { const x = new Date(d); const k = (x.getDay() + 6) % 7; x.setDate(x.getDate() - k); x.setHours(0, 0, 0, 0); return x; }
function timeOf(iso) { if (!iso) return ""; const d = new Date(iso); return `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`; }

async function api(path, opts = {}) {
  const res = await fetch(API + path, { headers: { "Content-Type": "application/json" }, ...opts });
  if (!res.ok) throw new Error(`${res.status} ${await res.text()}`);
  if (res.status === 204) return null;
  return res.json();
}

// ---------- загрузка справочников ----------
async function loadClients() {
  state.clients = await api("/api/clients");
  state.byId = {};
  state.clients.forEach((c) => (state.byId[c.id] = c));
}

// ---------- переключение видов ----------
function switchView(view) {
  state.view = view;
  document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("is-active", t.dataset.view === view));
  render();
}

function render() {
  if (state.view === "today") return renderToday();
  if (state.view === "week") return renderWeek();
  if (state.view === "clients") return renderClients();
}

// ---------- элемент задачи ----------
function taskRow(t) {
  const row = el("div", "task" + (t.status === "done" ? " is-done" : ""));
  const client = state.byId[t.client_id];

  const check = el("input", "task__check");
  check.type = "checkbox";
  check.checked = t.status === "done";
  check.onchange = () => toggleDone(t.id, check.checked);

  const body = el("div", "task__body");
  body.append(el("div", "task__title", esc(t.title)));
  const meta = el("div", "task__meta");
  if (client) {
    const chip = el("span", "chip chip--client", esc(client.name));
    chip.style.background = client.color;
    meta.append(chip);
  }
  if (t.deadline) meta.append(el("span", "chip chip--deadline", "⏱ " + timeOf(t.deadline)));
  if (t.repeat && t.repeat !== "none") meta.append(el("span", "chip", repeatLabel(t.repeat)));
  if (meta.children.length) body.append(meta);

  const play = el("button", "task__play" + (state.active && state.active.task_id === t.id ? " is-running" : ""), state.active && state.active.task_id === t.id ? "■" : "▶");
  play.title = "Таймер по задаче";
  play.onclick = () => (state.active && state.active.task_id === t.id ? stopTimer() : startTimer(t));

  const del = el("button", "task__del", "✕");
  del.title = "Удалить";
  del.onclick = () => deleteTask(t.id);

  row.append(check, body, play, del);
  return row;
}

const repeatLabel = (r) => ({ daily: "↻ каждый день", weekdays: "↻ по будням", weekly: "↻ еженедельно" }[r] || r);

// ---------- вид «Сегодня» ----------
async function renderToday() {
  const stage = $("#stage");
  stage.innerHTML = "";
  const today = fmtDate(new Date());
  const tasks = await api(`/api/tasks?date=${today}`);

  const head = el("div", "section-head");
  const open = tasks.filter((t) => t.status !== "done").length;
  head.append(el("h2", null, "Сегодня"), el("span", "count", `${open} в работе · ${tasks.length} всего`));
  stage.append(head);

  if (!tasks.length) { stage.append(el("p", "empty", "На сегодня пусто. Нажмите + и добавьте первую задачу.")); return; }
  const list = el("div", "tasklist");
  tasks.forEach((t, i) => { const r = taskRow(t); r.style.animationDelay = i * 0.03 + "s"; list.append(r); });
  stage.append(list);
}

// ---------- вид «Неделя» ----------
async function renderWeek() {
  const stage = $("#stage");
  stage.innerHTML = "";
  const start = state.weekStart;
  const end = new Date(start); end.setDate(end.getDate() + 6);

  const head = el("div", "section-head");
  const nav = el("div", null, "");
  const prev = el("button", "btn btn--ghost", "←"); prev.onclick = () => { state.weekStart.setDate(state.weekStart.getDate() - 7); state.weekStart = new Date(state.weekStart); render(); };
  const next = el("button", "btn btn--ghost", "→"); next.onclick = () => { state.weekStart.setDate(state.weekStart.getDate() + 7); state.weekStart = new Date(state.weekStart); render(); };
  head.append(el("h2", null, "Неделя"), el("span", "count", `${start.toLocaleDateString("ru-RU", { day: "numeric", month: "short" })} — ${end.toLocaleDateString("ru-RU", { day: "numeric", month: "short" })}`), prev, next);
  stage.append(head);

  const tasks = await api(`/api/tasks?date_from=${fmtDate(start)}&date_to=${fmtDate(end)}`);
  const byDay = {};
  tasks.forEach((t) => { (byDay[t.date] = byDay[t.date] || []).push(t); });

  const names = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"];
  const todayStr = fmtDate(new Date());
  const grid = el("div", "week");
  for (let i = 0; i < 7; i++) {
    const d = new Date(start); d.setDate(d.getDate() + i);
    const ds = fmtDate(d);
    const day = el("div", "day" + (ds === todayStr ? " is-today" : ""));
    day.style.animationDelay = i * 0.03 + "s";
    const h = el("div", "day__head");
    h.append(el("span", "day__name", names[i]), el("span", "day__num", String(d.getDate())));
    day.append(h);
    (byDay[ds] || []).forEach((t) => {
      const c = state.byId[t.client_id];
      const item = el("div", "day__task" + (t.status === "done" ? " is-done" : ""), esc(t.title));
      if (c) item.style.borderLeftColor = c.color;
      item.onclick = () => toggleDone(t.id, t.status !== "done");
      day.append(item);
    });
    const add = el("div", "day__task", "+ добавить"); add.style.opacity = ".5";
    add.onclick = () => openSheet(null, ds);
    day.append(add);
    grid.append(day);
  }
  stage.append(grid);
}

// ---------- вид «Клиенты» ----------
async function renderClients() {
  const stage = $("#stage");
  stage.innerHTML = "";
  const head = el("div", "section-head");
  head.append(el("h2", null, "Клиенты"), el("span", "count", "время за эту неделю"));
  stage.append(head);

  const since = fmtDate(state.weekStart);
  const [summary, tasks] = await Promise.all([
    api(`/api/time-log/summary?date_from=${since}`),
    api(`/api/tasks?status=todo`),
  ]);
  const hours = {}; summary.forEach((s) => (hours[s.client_id] = s.hours));
  const openCnt = {}; tasks.forEach((t) => { if (t.client_id) openCnt[t.client_id] = (openCnt[t.client_id] || 0) + 1; });

  if (!state.clients.length) { stage.append(el("p", "empty", "Клиентов пока нет. Добавьте их при создании задачи или ниже.")); }

  const grid = el("div", "clients");
  state.clients.forEach((c, i) => {
    const card = el("div", "client"); card.style.animationDelay = i * 0.04 + "s";
    const bar = el("div", "client__bar"); bar.style.background = c.color; card.append(bar);
    card.append(el("h3", "client__name", esc(c.name)));
    if (c.platform) card.append(el("div", "client__platform", esc(c.platform)));
    const h = hours[c.id] || 0;
    card.append(el("div", "client__hours", `${h}<small>ч</small>`));
    card.append(el("div", "client__sub", `${openCnt[c.id] || 0} задач в работе`));
    grid.append(card);
  });
  // карточка добавления клиента
  const add = el("div", "client"); add.style.cursor = "pointer"; add.style.display = "grid"; add.style.placeItems = "center"; add.style.minHeight = "120px";
  add.innerHTML = `<span style="font-family:var(--serif);font-size:18px;color:var(--ink-soft)">+ новый клиент</span>`;
  add.onclick = addClientPrompt;
  grid.append(add);
  stage.append(grid);
}

async function addClientPrompt() {
  const name = prompt("Имя клиента:");
  if (!name) return;
  const palette = ["#c0492a", "#7d6a3a", "#4a6d7c", "#8a5a78", "#5a7d5a", "#a06a2a"];
  const color = palette[state.clients.length % palette.length];
  await api("/api/clients", { method: "POST", body: JSON.stringify({ name, color }) });
  await loadClients();
  render();
}

// ---------- действия с задачами ----------
async function toggleDone(id, done) {
  await api(`/api/tasks/${id}`, { method: "PATCH", body: JSON.stringify({ status: done ? "done" : "todo" }) });
  render();
}
async function deleteTask(id) {
  await api(`/api/tasks/${id}`, { method: "DELETE" });
  render();
}

// ---------- таймер ----------
async function startTimer(task) {
  state.active = await api("/api/time-log/start", { method: "POST", body: JSON.stringify({ task_id: task.id, client_id: task.client_id }) });
  renderTimerbar();
  render();
}
async function stopTimer() {
  if (!state.active) return;
  await api(`/api/time-log/${state.active.id}/stop`, { method: "POST" });
  state.active = null;
  renderTimerbar();
  render();
}
async function refreshActive() {
  try { state.active = await api("/api/time-log/active"); } catch { state.active = null; }
  renderTimerbar();
}
function renderTimerbar() {
  const bar = $("#timerbar");
  if (state.tick) { clearInterval(state.tick); state.tick = null; }
  if (!state.active) { bar.hidden = true; return; }
  bar.hidden = false;
  const t = state.active;
  const c = state.byId[t.client_id];
  $("#timerLabel").textContent = (c ? c.name + " · " : "") + "идёт учёт времени";
  const started = new Date(t.started_at);
  const upd = () => {
    const s = Math.max(0, Math.floor((Date.now() - started) / 1000));
    const hh = String(Math.floor(s / 3600)).padStart(2, "0");
    const mm = String(Math.floor((s % 3600) / 60)).padStart(2, "0");
    const ss = String(s % 60).padStart(2, "0");
    $("#timerClock").textContent = `${hh}:${mm}:${ss}`;
  };
  upd();
  state.tick = setInterval(upd, 1000);
}

// ---------- лист добавления/редактирования ----------
function openSheet(task = null, dateDefault = null) {
  state.editId = task ? task.id : null;
  $("#sheetTitle").textContent = task ? "Задача" : "Новая задача";
  $("#f_title").value = task ? task.title : "";
  $("#f_date").value = task?.date || dateDefault || fmtDate(new Date());
  $("#f_deadline").value = task?.deadline ? timeOf(task.deadline) : "";
  $("#f_repeat").value = task?.repeat || "none";
  // селект клиентов
  const sel = $("#f_client");
  sel.innerHTML = `<option value="">— без клиента —</option>` +
    state.clients.map((c) => `<option value="${c.id}" ${task && task.client_id === c.id ? "selected" : ""}>${esc(c.name)}</option>`).join("");
  $("#sheet").hidden = false;
  setTimeout(() => $("#f_title").focus(), 50);
}
function closeSheet() { $("#sheet").hidden = true; }

async function submitTask(e) {
  e.preventDefault();
  const date = $("#f_date").value || null;
  const time = $("#f_deadline").value;
  const payload = {
    title: $("#f_title").value.trim(),
    client_id: $("#f_client").value ? Number($("#f_client").value) : null,
    date,
    deadline: time && date ? `${date}T${time}:00` : null,
    repeat: $("#f_repeat").value,
  };
  if (!payload.title) return;
  if (state.editId) await api(`/api/tasks/${state.editId}`, { method: "PATCH", body: JSON.stringify(payload) });
  else await api("/api/tasks", { method: "POST", body: JSON.stringify(payload) });
  closeSheet();
  render();
}

// ---------- голосовой ввод (Web Speech API) ----------
function setupVoice() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  const btn = $("#micBtn");
  if (!SR) { btn.style.display = "none"; return; }
  const rec = new SR();
  rec.lang = "ru-RU"; rec.interimResults = false; rec.maxAlternatives = 1;
  btn.onclick = () => { try { rec.start(); btn.classList.add("is-listening"); } catch {} };
  rec.onresult = (ev) => {
    const text = ev.results[0][0].transcript;
    const input = $("#f_title");
    input.value = (input.value ? input.value + " " : "") + text;
  };
  rec.onend = () => btn.classList.remove("is-listening");
  rec.onerror = () => btn.classList.remove("is-listening");
}

// ---------- старт ----------
async function boot() {
  $("#todayLabel").textContent = new Date().toLocaleDateString("ru-RU", { weekday: "long", day: "numeric", month: "long" });
  $("#tabs").addEventListener("click", (e) => { const b = e.target.closest(".tab"); if (b) switchView(b.dataset.view); });
  $("#fab").onclick = () => openSheet(null, state.view === "week" ? fmtDate(state.weekStart) : null);
  $("#sheetCancel").onclick = closeSheet;
  $("#sheet").addEventListener("click", (e) => { if (e.target.id === "sheet") closeSheet(); });
  $("#taskForm").addEventListener("submit", submitTask);
  $("#timerStop").onclick = stopTimer;
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeSheet(); });
  setupVoice();

  try {
    await loadClients();
    await refreshActive();
    render();
  } catch (err) {
    $("#stage").innerHTML = `<p class="empty">Не удалось связаться с API (${esc(String(err.message))}).<br>Запущен ли бэкенд на :8077?</p>`;
  }
}
boot();
