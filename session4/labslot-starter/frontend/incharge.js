const dateSelect = document.getElementById("date");
const message = document.getElementById("message");
const labsTable = document.getElementById("labs");
const bookingsTable = document.getElementById("bookings");

let periods = [];

async function api(url) {
  const res = await fetch(url);
  let data = null;
  try { data = await res.json(); } catch (e) { data = null; }
  if (!res.ok) throw new Error((data && data.error) || "Request failed (" + res.status + ")");
  return data;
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

function row(tag, values) {
  const tr = document.createElement("tr");
  values.forEach((v) => tr.appendChild(cell(tag, v)));
  return tr;
}

function periodLabel(p) {
  const found = periods.find((x) => x.period === p);
  return found ? "P" + p + " " + found.start + "-" + found.end : "P" + p;
}

async function load() {
  message.textContent = "";
  labsTable.replaceChildren();
  bookingsTable.replaceChildren();
  let data;
  try {
    data = await api("/api/summary?date=" + encodeURIComponent(dateSelect.value));
  } catch (e) {
    message.textContent = e.message;
    message.className = "message error";
    return;
  }

  const names = {};
  labsTable.appendChild(row("th", ["Lab", "Seats", "Booked", "Utilisation"]));
  data.labs.forEach((l) => {
    names[l.lab_id] = l.name;
    labsTable.appendChild(row("td", [l.name, String(l.seats), String(l.booked_total), l.utilisation_percent + "%"]));
  });

  if (data.bookings.length === 0) {
    bookingsTable.appendChild(row("td", ["No bookings for this date."]));
    return;
  }
  bookingsTable.appendChild(row("th", ["Roll number", "Lab", "Period", "Booked at"]));
  data.bookings.forEach((b) => {
    bookingsTable.appendChild(row("td", [b.roll_no, names[b.lab_id] || b.lab_id, periodLabel(b.period), b.created_at]));
  });
}

async function init() {
  fillDates(dateSelect);
  try {
    periods = await api("/api/periods");
  } catch (e) {
    message.textContent = e.message;
    message.className = "message error";
  }
  dateSelect.addEventListener("change", load);
  load();
}

init();
