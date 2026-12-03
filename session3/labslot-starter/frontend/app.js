const rollInput = document.getElementById("roll");
const dateSelect = document.getElementById("date");
const messageEl = document.getElementById("message");
const gridEl = document.getElementById("grid");
const bookingsEl = document.getElementById("bookings");

let labs = [];
let periods = [];

// Calls the API; throws an Error carrying the server's error message.
async function api(method, url, body) {
  const options = { method, headers: {} };
  if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  const res = await fetch(url, options);
  if (res.status === 204) return null;
  let data = null;
  try { data = await res.json(); } catch (e) { data = null; }
  if (!res.ok) {
    throw new Error((data && data.error) || "Request failed (HTTP " + res.status + ")");
  }
  return data;
}

function showMessage(text, isError) {
  messageEl.textContent = text;
  messageEl.className = isError ? "error" : "ok";
}

function localDate(d) {
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return d.getFullYear() + "-" + m + "-" + day;
}

function fillDates(select) {
  const today = new Date();
  for (let i = 0; i < 7; i++) {
    const d = new Date(today.getFullYear(), today.getMonth(), today.getDate() + i);
    const opt = document.createElement("option");
    opt.value = localDate(d);
    opt.textContent = localDate(d) + (i === 0 ? " (today)" : "");
    select.appendChild(opt);
  }
}

function el(tag, text) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
}

function roll() {
  return rollInput.value.trim().toUpperCase();
}

function periodLabel(n) {
  const p = periods.find(x => x.period === n);
  return p ? "Period " + n + " (" + p.start + "-" + p.end + ")" : "Period " + n;
}

function labName(id) {
  const lab = labs.find(x => x.id === id);
  return lab ? lab.name : id;
}

async function loadGrid() {
  const data = await api("GET", "/api/availability?date=" + encodeURIComponent(dateSelect.value));
  gridEl.replaceChildren();

  const head = el("tr");
  head.appendChild(el("th", "Lab"));
  for (const p of periods) {
    const th = el("th", "Period " + p.period);
    th.appendChild(el("small", p.start + "-" + p.end));
    head.appendChild(th);
  }
  gridEl.appendChild(head);

  for (const lab of data.labs) {
    const row = el("tr");
    row.appendChild(el("th", labName(lab.lab_id)));
    for (const p of lab.periods) {
      const td = el("td");
      const cell = el("div");
      cell.className = "cell";
      cell.appendChild(el("span", p.free + " free"));
      const btn = el("button", "Book");
      btn.type = "button";
      btn.disabled = p.free <= 0;
      btn.addEventListener("click", () => book(lab.lab_id, p.period));
      cell.appendChild(btn);
      td.appendChild(cell);
      row.appendChild(td);
    }
    gridEl.appendChild(row);
  }
}

async function loadBookings() {
  bookingsEl.replaceChildren();
  if (!roll()) {
    const row = el("tr");
    const td = el("td", "Enter your roll number to see your bookings.");
    td.className = "empty";
    row.appendChild(td);
    bookingsEl.appendChild(row);
    return;
  }
  const list = await api("GET", "/api/bookings?roll_no=" + encodeURIComponent(roll()));
  if (list.length === 0) {
    const row = el("tr");
    const td = el("td", "No bookings.");
    td.className = "empty";
    row.appendChild(td);
    bookingsEl.appendChild(row);
    return;
  }
  const head = el("tr");
  for (const h of ["Date", "Lab", "Period", ""]) head.appendChild(el("th", h));
  bookingsEl.appendChild(head);
  for (const b of list) {
    const row = el("tr");
    row.appendChild(el("td", b.date));
    row.appendChild(el("td", labName(b.lab_id)));
    row.appendChild(el("td", periodLabel(b.period)));
    const td = el("td");
    const btn = el("button", "Cancel");
    btn.type = "button";
    btn.className = "secondary";
    btn.addEventListener("click", () => cancel(b.id));
    td.appendChild(btn);
    row.appendChild(td);
    bookingsEl.appendChild(row);
  }
}

async function book(labId, period) {
  try {
    await api("POST", "/api/bookings", {
      roll_no: roll(), lab_id: labId, date: dateSelect.value, period: period
    });
    showMessage("Booked " + labName(labId) + ", " + periodLabel(period) + " on " + dateSelect.value + ".", false);
  } catch (e) {
    showMessage(e.message, true);
  }
  await refresh(false);
}

async function cancel(id) {
  try {
    await api("DELETE", "/api/bookings/" + encodeURIComponent(id) + "?roll_no=" + encodeURIComponent(roll()));
    showMessage("Booking cancelled.", false);
  } catch (e) {
    showMessage(e.message, true);
  }
  await refresh(false);
}

// Reloads grid and bookings; clearMessage hides any previous status.
async function refresh(clearMessage) {
  if (clearMessage) showMessage("", false);
  try {
    await loadGrid();
    await loadBookings();
  } catch (e) {
    showMessage(e.message, true);
  }
}

async function init() {
  fillDates(dateSelect);
  try {
    labs = await api("GET", "/api/labs");
    periods = await api("GET", "/api/periods");
  } catch (e) {
    showMessage(e.message, true);
  }
  dateSelect.addEventListener("change", () => refresh(true));
  document.getElementById("show").addEventListener("click", () => refresh(true));
  rollInput.addEventListener("keydown", e => { if (e.key === "Enter") refresh(true); });
  await refresh(false);
}

init();
