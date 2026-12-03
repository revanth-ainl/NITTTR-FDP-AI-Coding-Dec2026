const STORAGE_KEY = "course-board";

const SAMPLE_BOARD = {
  title: "Web Technologies (CS-301)",
  columns: [
    { id: "planned", name: "Planned", cards: [
      { id: "c1", title: "Introduction to React", type: "Lecture", notes: "Components, props and state with a to-do list example." },
      { id: "c2", title: "Mini project brief", type: "Assignment", notes: "Teams of three build a responsive department website." }
    ] },
    { id: "preparing", name: "Preparing", cards: [
      { id: "c3", title: "JavaScript and the DOM", type: "Lecture", notes: "Selectors, events and event delegation, with live coding." },
      { id: "c4", title: "Lab 4: Form validation", type: "Lab", notes: "HTML5 validation attributes plus custom JavaScript checks." }
    ] },
    { id: "ready", name: "Ready", cards: [
      { id: "c5", title: "Quiz 2: CSS layout", type: "Quiz", notes: "15 MCQs on Flexbox and Grid, 20 minutes." },
      { id: "c6", title: "Lab 3: Responsive layouts", type: "Lab", notes: "Three-column page that collapses on mobile screens." }
    ] },
    { id: "delivered", name: "Delivered", cards: [
      { id: "c7", title: "HTTP request and response", type: "Lecture", notes: "Methods, status codes and headers, shown in DevTools." },
      { id: "c8", title: "Assignment 1: Portfolio page", type: "Assignment", notes: "Semantic HTML5 and CSS only. Due end of week 3." }
    ] },
    { id: "reviewed", name: "Reviewed", cards: [
      { id: "c9", title: "Quiz 1: HTML basics", type: "Quiz", notes: "Class average 7.4 out of 10. Revisit tables and forms." }
    ] }
  ]
};

let board = loadBoard();
let addTargetColumnId = null;

const boardEl = document.getElementById("board");
const titleInput = document.getElementById("course-title");
const dialog = document.getElementById("card-dialog");
const form = document.getElementById("card-form");

const dropMarker = document.createElement("div");
dropMarker.className = "drop-marker";

function loadBoard() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY));
    if (saved && Array.isArray(saved.columns)) return saved;
  } catch (error) {
    // Corrupt or missing data: fall back to the sample board.
  }
  return structuredClone(SAMPLE_BOARD);
}

function saveBoard() {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(board));
}

function findColumn(columnId) {
  return board.columns.find((column) => column.id === columnId);
}

function addCard(columnId, title, type, notes) {
  const id = "c" + Date.now() + Math.random().toString(36).slice(2, 6);
  findColumn(columnId).cards.push({ id, title, type, notes });
  saveBoard();
  render();
}

function deleteCard(cardId) {
  for (const column of board.columns) {
    column.cards = column.cards.filter((card) => card.id !== cardId);
  }
  saveBoard();
  render();
}

// toIndex is the position among the target column's cards, not counting the moved card.
function moveCard(cardId, toColumnId, toIndex) {
  let moved;
  for (const column of board.columns) {
    const index = column.cards.findIndex((card) => card.id === cardId);
    if (index !== -1) moved = column.cards.splice(index, 1)[0];
  }
  if (!moved) return;
  findColumn(toColumnId).cards.splice(toIndex, 0, moved);
  saveBoard();
  render();
}

function renameColumn(columnId, name) {
  findColumn(columnId).name = name;
  saveBoard();
}

function setTitle(title) {
  board.title = title;
  saveBoard();
}

function createElement(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}

function renderCard(card) {
  const cardEl = createElement("article", "card");
  cardEl.draggable = true;
  cardEl.dataset.id = card.id;

  const top = createElement("div", "card-top");
  top.append(createElement("span", "card-type", card.type));
  const deleteButton = createElement("button", "delete-button", "Delete");
  deleteButton.type = "button";
  deleteButton.setAttribute("aria-label", "Delete card " + card.title);
  deleteButton.addEventListener("click", () => deleteCard(card.id));
  top.append(deleteButton);

  cardEl.append(top, createElement("h3", "card-title", card.title));
  if (card.notes) cardEl.append(createElement("p", "card-notes", card.notes));

  cardEl.addEventListener("dragstart", (event) => {
    event.dataTransfer.setData("text/plain", card.id);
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
  nameInput.setAttribute("aria-label", "Column name");
  nameInput.addEventListener("change", () => {
    renameColumn(column.id, nameInput.value.trim() || column.name);
    nameInput.value = column.name;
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
    moveCard(event.dataTransfer.getData("text/plain"), column.id, index);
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

function openAddDialog(columnId) {
  addTargetColumnId = columnId;
  form.reset();
  dialog.showModal();
}

form.addEventListener("submit", () => {
  const title = document.getElementById("card-title").value.trim();
  const type = document.getElementById("card-type").value;
  const notes = document.getElementById("card-notes").value.trim();
  if (title) addCard(addTargetColumnId, title, type, notes);
});

document.getElementById("cancel-button").addEventListener("click", () => dialog.close());

titleInput.addEventListener("change", () => {
  setTitle(titleInput.value.trim() || board.title);
  titleInput.value = board.title;
});

render();
