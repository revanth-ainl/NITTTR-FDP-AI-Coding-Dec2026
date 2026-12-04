const rollInput = document.getElementById("roll");
const dateSelect = document.getElementById("date");
const message = document.getElementById("message");
const grid = document.getElementById("grid");
const mine = document.getElementById("mine");
const mineHeading = document.getElementById("mine-heading");

let labs = [];
let periods = [];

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
  if (!res.ok) throw new Error((data && data.error) || "Request failed (" + res.status + ")");
  return data;
}

function show(text, isError) {
  message.textContent = text;
  message.className = "message " + (isError ? "error" : "ok");
}

function isoDate(d) {
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return d.getFullYear() + "-" + m + "-" + day;
}

function fillDates(select) {
  const d = new Date();
  for (let i = 0; i < 7; i++) {
    const opt = document.createElement("option");
    opt.value = isoDate(d);
    opt.textContent = isoDate(d) + (i === 0 ? " (today)" : "");
    select.appendChild(opt);
    d.setDate(d.getDate() + 1);
  }
}

function cell(tag, text) {
  const el = document.createElement(tag);
  el.textContent = text;
  return el;
}

function periodLabel(p) {
  const found = periods.find((x) => x.period === p);
  return found ? "P" + p + " " + found.start + "-" + found.end : "P" + p;
}

function labName(id) {
  const found = labs.find((x) => x.id === id);
  return found ? found.name : id;
}

function colHeader(text) {
  const th = cell("th", text);
  th.scope = "col";
  return th;
}

function roll() {
  return rollInput.value.trim().toUpperCase();
}

async function loadGrid() {
  const date = dateSelect.value;
  const data = await api("GET", "/api/availability?date=" + encodeURIComponent(date));
  grid.replaceChildren();

  const head = document.createElement("tr");
  head.appendChild(colHeader("Lab"));
  periods.forEach((p) => head.appendChild(colHeader(periodLabel(p.period))));
  grid.appendChild(head);

  data.labs.forEach((lab) => {
    const row = document.createElement("tr");
    const rowHeader = cell("th", labName(lab.lab_id));
    rowHeader.scope = "row";
    row.appendChild(rowHeader);
    lab.periods.forEach((p) => {
      const td = document.createElement("td");
      td.appendChild(cell("span", p.free + " free")).className = "free";
      const btn = cell("button", "Book");
      btn.type = "button";
      btn.disabled = p.free <= 0;
      btn.dataset.lab = lab.lab_id;
      btn.dataset.period = p.period;
      btn.setAttribute("aria-label", "Book " + labName(lab.lab_id) + ", " + periodLabel(p.period));
      btn.addEventListener("click", () => book(lab.lab_id, date, p.period));
      td.appendChild(btn);
      row.appendChild(td);
    });
    grid.appendChild(row);
  });
  grid.hidden = false;
}

async function loadMine() {
  mine.replaceChildren();
  mine.hidden = true;
  const r = roll();
  if (!r) return;
  const list = await api("GET", "/api/bookings?roll_no=" + encodeURIComponent(r));
  mine.hidden = false;
  if (list.length === 0) {
    const row = document.createElement("tr");
    row.appendChild(cell("td", "No bookings."));
    mine.appendChild(row);
    return;
  }
  const head = document.createElement("tr");
  ["Date", "Period", "Lab", "Action"].forEach((h) => head.appendChild(colHeader(h)));
  mine.appendChild(head);
  list.forEach((b) => {
    const row = document.createElement("tr");
    row.appendChild(cell("td", b.date));
    row.appendChild(cell("td", periodLabel(b.period)));
    row.appendChild(cell("td", labName(b.lab_id)));
    const td = document.createElement("td");
    const btn = cell("button", "Cancel");
    btn.type = "button";
    btn.className = "secondary";
    btn.setAttribute("aria-label", "Cancel booking " + labName(b.lab_id) + ", " + periodLabel(b.period) + " on " + b.date);
    btn.addEventListener("click", () => cancel(b.id));
    td.appendChild(btn);
    row.appendChild(td);
    mine.appendChild(row);
  });
}

async function refresh() {
  try {
    await loadGrid();
    await loadMine();
  } catch (e) {
    show(e.message, true);
  }
}

async function book(labId, date, period) {
  const r = roll();
  if (!r) {
    show("Enter your roll number first.", true);
    return;
  }
  try {
    await api("POST", "/api/bookings", { roll_no: r, lab_id: labId, date: date, period: period });
    show("Booked " + labName(labId) + ", " + periodLabel(period) + " on " + date + ".", false);
  } catch (e) {
    show(e.message, true);
  }
  await refresh();
  // refresh() rebuilt the grid, so find the new button for the same slot.
  const btn = Array.from(grid.querySelectorAll("button")).find(
    (b) => b.dataset.lab === String(labId) && b.dataset.period === String(period)
  );
  if (btn && !btn.disabled) btn.focus();
  else mineHeading.focus();
}

async function cancel(id) {
  try {
    await api("DELETE", "/api/bookings/" + encodeURIComponent(id) + "?roll_no=" + encodeURIComponent(roll()));
    show("Booking cancelled.", false);
  } catch (e) {
    show(e.message, true);
  }
  await refresh();
  mineHeading.focus();
}

async function init() {
  fillDates(dateSelect);
  try {
    [labs, periods] = await Promise.all([api("GET", "/api/labs"), api("GET", "/api/periods")]);
  } catch (e) {
    show(e.message, true);
    return;
  }
  dateSelect.addEventListener("change", () => { show("", false); refresh(); });
  document.getElementById("load").addEventListener("click", () => { show("", false); refresh(); });
  rollInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") { show("", false); refresh(); }
  });
  refresh();
}

init();
