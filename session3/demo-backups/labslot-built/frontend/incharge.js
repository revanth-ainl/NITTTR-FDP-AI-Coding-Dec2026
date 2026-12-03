const dateSelect = document.getElementById("date");
const messageEl = document.getElementById("message");
const labsEl = document.getElementById("labs");
const bookingsEl = document.getElementById("bookings");

async function getJson(url) {
  const res = await fetch(url);
  let data = null;
  try { data = await res.json(); } catch (e) { data = null; }
  if (!res.ok) {
    throw new Error((data && data.error) || "Request failed (HTTP " + res.status + ")");
  }
  return data;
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

function addRow(table, cells, tag) {
  const row = el("tr");
  for (const c of cells) row.appendChild(el(tag || "td", String(c)));
  table.appendChild(row);
}

async function load() {
  messageEl.textContent = "";
  messageEl.className = "";
  labsEl.replaceChildren();
  bookingsEl.replaceChildren();
  let data;
  try {
    data = await getJson("/api/summary?date=" + encodeURIComponent(dateSelect.value));
  } catch (e) {
    messageEl.textContent = e.message;
    messageEl.className = "error";
    return;
  }

  const names = {};
  addRow(labsEl, ["Lab", "Seats", "Booked", "Utilisation"], "th");
  for (const lab of data.labs) {
    names[lab.lab_id] = lab.name;
    addRow(labsEl, [lab.name, lab.seats, lab.booked_total, lab.utilisation_percent + "%"]);
  }

  if (data.bookings.length === 0) {
    const row = el("tr");
    const td = el("td", "No bookings for this date.");
    td.className = "empty";
    row.appendChild(td);
    bookingsEl.appendChild(row);
    return;
  }
  addRow(bookingsEl, ["ID", "Roll number", "Lab", "Period", "Booked at"], "th");
  for (const b of data.bookings) {
    addRow(bookingsEl, [b.id, b.roll_no, names[b.lab_id] || b.lab_id, b.period, b.created_at]);
  }
}

fillDates(dateSelect);
dateSelect.addEventListener("change", load);
load();
