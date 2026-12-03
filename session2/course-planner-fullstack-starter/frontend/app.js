// The board lives on the server. Every change is an API call that returns the
// whole board, which is then rendered again.

let board = { title: "", columns: [] };
let dialogMode = null; // { kind: "add", columnId } or { kind: "edit", cardId }
const chatHistory = []; // kept in this page only

const boardEl = document.getElementById("board");
const titleInput = document.getElementById("course-title");
const statusEl = document.getElementById("status");
const dialog = document.getElementById("card-dialog");
const form = document.getElementById("card-form");
const chatForm = document.getElementById("chat-form");
const chatInput = document.getElementById("chat-input");
const chatLog = document.getElementById("chat-log");
const chatSend = document.getElementById("chat-send");

const dropMarker = document.createElement("div");
dropMarker.className = "drop-marker";

class ApiError extends Error {}

async function api(method, url, body) {
  const options = { method, headers: {} };
  if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  let response;
  try {
    response = await fetch(url, options);
  } catch (error) {
    throw new ApiError("Cannot reach the server.");
  }
  if (response.status === 401) {
    location.replace("/login.html");
    throw new ApiError("Not signed in.");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = typeof data.detail === "string" ? data.detail : "The change was not accepted.";
    throw new ApiError(detail);
  }
  return data;
}

// Run a board change; on success show the returned board, on failure show why and reload.
async function change(method, url, body) {
  statusEl.textContent = "";
  try {
    board = await api(method, url, body);
  } catch (error) {
    statusEl.textContent = error.message;
    board = await api("GET", "/api/board").catch(() => board);
  }
  render();
}

function findCard(cardId) {
  for (const column of board.columns) {
    const card = column.cards.find((c) => c.id === cardId);
    if (card) return card;
  }
  return null;
}

const addCard = (columnId, title, type, notes) =>
  change("POST", "/api/cards", { column_id: columnId, title, type, notes });
const editCard = (cardId, title, type, notes) =>
  change("PATCH", "/api/cards/" + cardId, { title, type, notes });
const deleteCard = (cardId) => change("DELETE", "/api/cards/" + cardId);
// toIndex is the position among the target column's cards, not counting the moved card.
const moveCard = (cardId, toColumnId, toIndex) =>
  change("POST", "/api/cards/" + cardId + "/move", { column_id: toColumnId, position: toIndex });
const renameColumn = (columnId, name) => change("PATCH", "/api/columns/" + columnId, { name });
const setTitle = (title) => change("PATCH", "/api/board", { title });

function createElement(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}

function smallButton(label, ariaLabel, onClick) {
  const button = createElement("button", "delete-button", label);
  button.type = "button";
  button.setAttribute("aria-label", ariaLabel);
  button.addEventListener("click", onClick);
  return button;
}

function renderCard(card) {
  const cardEl = createElement("article", "card");
  cardEl.draggable = true;
  cardEl.dataset.id = card.id;

  const top = createElement("div", "card-top");
  top.append(createElement("span", "card-type", card.type));
  const buttons = createElement("div", "card-buttons");
  buttons.append(
    smallButton("Edit", "Edit card " + card.title, () => openEditDialog(card.id)),
    smallButton("Delete", "Delete card " + card.title, () => deleteCard(card.id)),
  );
  top.append(buttons);

  cardEl.append(top, createElement("h3", "card-title", card.title));
  if (card.notes) cardEl.append(createElement("p", "card-notes", card.notes));

  cardEl.addEventListener("dragstart", (event) => {
    event.dataTransfer.setData("text/plain", String(card.id));
    event.dataTransfer.effectAllowed = "move";
    cardEl.classList.add("dragging");
  });
  cardEl.addEventListener("dragend", () => {
    cardEl.classList.remove("dragging");
    dropMarker.remove();
  });
  return cardEl;
}

// Index where a card dropped at height y should go, ignoring the card being dragged.
function getDropIndex(list, y) {
  const cards = [...list.querySelectorAll(".card:not(.dragging)")];
  const index = cards.findIndex((cardEl) => {
    const box = cardEl.getBoundingClientRect();
    return y < box.top + box.height / 2;
  });
  return index === -1 ? cards.length : index;
}

function renderColumn(column) {
  const columnEl = createElement("section", "column");

  const nameInput = createElement("input", "column-name");
  nameInput.value = column.name;
  nameInput.maxLength = 40;
  nameInput.setAttribute("aria-label", "Column name");
  nameInput.addEventListener("change", () => {
    const name = nameInput.value.trim();
    if (name && name !== column.name) renameColumn(column.id, name);
    else nameInput.value = column.name;
  });

  const list = createElement("div", "card-list");
  column.cards.forEach((card) => list.append(renderCard(card)));

  list.addEventListener("dragover", (event) => {
    event.preventDefault();
    columnEl.classList.add("drag-over");
    const cards = list.querySelectorAll(".card:not(.dragging)");
    list.insertBefore(dropMarker, cards[getDropIndex(list, event.clientY)] || null);
  });
  list.addEventListener("dragleave", (event) => {
    if (!list.contains(event.relatedTarget)) {
      columnEl.classList.remove("drag-over");
      dropMarker.remove();
    }
  });
  list.addEventListener("drop", (event) => {
    event.preventDefault();
    const index = getDropIndex(list, event.clientY);
    columnEl.classList.remove("drag-over");
    dropMarker.remove();
    const cardId = Number(event.dataTransfer.getData("text/plain"));
    if (cardId) moveCard(cardId, column.id, index);
  });

  const addButton = createElement("button", "add-button", "Add card");
  addButton.type = "button";
  addButton.addEventListener("click", () => openAddDialog(column.id));

  columnEl.append(nameInput, list, addButton);
  return columnEl;
}

function render() {
  titleInput.value = board.title;
  boardEl.replaceChildren(...board.columns.map(renderColumn));
}

function openDialog(heading, title, type, notes) {
  document.getElementById("dialog-heading").textContent = heading;
  document.getElementById("dialog-submit").textContent = heading;
  document.getElementById("card-title").value = title;
  document.getElementById("card-type").value = type;
  document.getElementById("card-notes").value = notes;
  dialog.showModal();
}

function openAddDialog(columnId) {
  dialogMode = { kind: "add", columnId };
  openDialog("Add card", "", "Lecture", "");
}

function openEditDialog(cardId) {
  const card = findCard(cardId);
  if (!card) return;
  dialogMode = { kind: "edit", cardId };
  openDialog("Save card", card.title, card.type, card.notes);
}

form.addEventListener("submit", () => {
  const title = document.getElementById("card-title").value.trim();
  const type = document.getElementById("card-type").value;
  const notes = document.getElementById("card-notes").value.trim();
  if (!title || !dialogMode) return;
  if (dialogMode.kind === "add") addCard(dialogMode.columnId, title, type, notes);
  else editCard(dialogMode.cardId, title, type, notes);
});

document.getElementById("cancel-button").addEventListener("click", () => dialog.close());

titleInput.addEventListener("change", () => {
  const title = titleInput.value.trim();
  if (title && title !== board.title) setTitle(title);
  else titleInput.value = board.title;
});

document.getElementById("signout-button").addEventListener("click", async () => {
  await api("POST", "/api/logout").catch(() => {});
  location.replace("/login.html");
});

// ---------- chat sidebar ----------

function addChatMessage(kind, text, note) {
  const messageEl = createElement("p", "chat-message " + kind, text);
  if (note) messageEl.append(createElement("span", "chat-note", note));
  chatLog.append(messageEl);
  chatLog.scrollTop = chatLog.scrollHeight;
}

function describeRejected(rejected) {
  if (!rejected.length) return "";
  const reasons = rejected.map((item) => item.reason).join("; ");
  return rejected.length + " change(s) were not applied: " + reasons;
}

chatForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = chatInput.value.trim();
  if (!message) return;
  chatInput.value = "";
  addChatMessage("user", message);
  chatSend.disabled = true;
  try {
    const result = await api("POST", "/api/chat", { message, history: chatHistory.slice(-20) });
    chatHistory.push({ role: "user", content: message }, { role: "assistant", content: result.reply });
    addChatMessage("assistant", result.reply, describeRejected(result.rejected));
    board = result.board;
    render();
  } catch (error) {
    addChatMessage("error", error.message);
  } finally {
    chatSend.disabled = false;
    chatInput.focus();
  }
});

chatInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    chatForm.requestSubmit();
  }
});

// ---------- start ----------

async function start() {
  const me = await api("GET", "/api/me");
  document.getElementById("username").textContent = me.username;
  board = await api("GET", "/api/board");
  render();
}

start().catch((error) => {
  statusEl.textContent = error.message;
});
