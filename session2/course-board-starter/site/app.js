var STORAGE_KEY = 'course-board-v1';
var TYPES = ['Lecture', 'Lab', 'Assignment', 'Quiz'];

var state = load();
var addingTo = null;   // id of the column whose "add card" form is open
var draggedId = null;

function sampleBoard() {
  function col(id, name, cards) { return { id: id, name: name, cards: cards }; }
  function card(id, title, type, notes) { return { id: id, title: title, type: type, notes: notes }; }
  return {
    title: 'Web Technologies (CS-301)',
    columns: [
      col('planned', 'Planned', [
        card('s1', 'Node.js and Express basics', 'Lecture', 'Routing, middleware and a small REST API demo.'),
        card('s2', 'Quiz 3: JavaScript and the DOM', 'Quiz', '15 MCQs, 20 minutes, on the LMS.')
      ]),
      col('preparing', 'Preparing', [
        card('s3', 'Lab 5: Form validation', 'Lab', 'Starter files and rubric. Test in Chrome and Firefox.'),
        card('s4', 'Assignment 2: Responsive portfolio', 'Assignment', 'Flexbox and Grid. Due two weeks after release.')
      ]),
      col('ready', 'Ready', [
        card('s5', 'CSS Flexbox and Grid', 'Lecture', 'Slides done. Live demo of a card layout.'),
        card('s6', 'Lab 4: Fetch API and JSON', 'Lab', 'Uses a local JSON file. Students work in pairs.')
      ]),
      col('delivered', 'Delivered', [
        card('s7', 'HTTP and the request-response cycle', 'Lecture', 'Covered status codes and the DevTools Network tab.'),
        card('s8', 'Quiz 2: HTML5 and CSS selectors', 'Quiz', 'Average score 14 of 20.')
      ]),
      col('reviewed', 'Reviewed', [
        card('s9', 'Lab 1: Semantic HTML page', 'Lab', 'Many missed alt text. Recap in next class.'),
        card('s10', 'Assignment 1: Static college website', 'Assignment', 'Graded. Feedback shared on the LMS.')
      ])
    ]
  };
}

function load() {
  try {
    var saved = JSON.parse(localStorage.getItem(STORAGE_KEY));
    if (saved && saved.columns) return saved;
  } catch (e) { /* fall back to sample data */ }
  return sampleBoard();
}

function save() {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
}

function el(tag, className, text) {
  var node = document.createElement(tag);
  if (className) node.className = className;
  if (text) node.textContent = text;
  return node;
}

function findCard(id) {
  for (var i = 0; i < state.columns.length; i++) {
    var cards = state.columns[i].cards;
    for (var j = 0; j < cards.length; j++) {
      if (cards[j].id === id) return { cards: cards, index: j };
    }
  }
  return null;
}

function render() {
  var board = document.getElementById('board');
  board.textContent = '';
  state.columns.forEach(function (column) {
    board.appendChild(renderColumn(column));
  });
}

function renderColumn(column) {
  var section = el('section', 'column');

  var header = el('div', 'column-header');
  var name = el('input', 'column-name');
  name.type = 'text';
  name.value = column.name;
  name.setAttribute('aria-label', 'Column name');
  name.addEventListener('change', function () {
    column.name = name.value.trim() || column.name;
    name.value = column.name;
    save();
  });
  header.appendChild(name);
  header.appendChild(el('span', 'column-count', String(column.cards.length)));
  section.appendChild(header);

  var list = el('div', 'card-list');
  list.dataset.columnId = column.id;
  column.cards.forEach(function (card) { list.appendChild(renderCard(card)); });
  list.addEventListener('dragover', onDragOver);
  list.addEventListener('drop', onDrop);
  section.appendChild(list);

  section.appendChild(addingTo === column.id ? renderAddForm(column) : renderAddButton(column));
  return section;
}

function renderCard(card) {
  var node = el('article', 'card');
  node.draggable = true;
  node.dataset.cardId = card.id;

  var top = el('div', 'card-top');
  top.appendChild(el('span', 'card-type', card.type));
  var del = el('button', 'card-delete', 'Delete');
  del.type = 'button';
  del.setAttribute('aria-label', 'Delete card: ' + card.title);
  del.addEventListener('click', function () {
    var found = findCard(card.id);
    found.cards.splice(found.index, 1);
    save();
    render();
  });
  top.appendChild(del);
  node.appendChild(top);

  node.appendChild(el('h3', 'card-title', card.title));
  if (card.notes) node.appendChild(el('p', 'card-notes', card.notes));

  node.addEventListener('dragstart', function (e) {
    draggedId = card.id;
    e.dataTransfer.effectAllowed = 'move';
    e.dataTransfer.setData('text/plain', card.id);
    node.classList.add('dragging');
  });
  node.addEventListener('dragend', function () {
    draggedId = null;
    node.classList.remove('dragging');
    removeIndicator();
  });
  return node;
}

function renderAddButton(column) {
  var button = el('button', 'add-button', '+ Add card');
  button.type = 'button';
  button.addEventListener('click', function () {
    addingTo = column.id;
    render();
    document.querySelector('.add-form input').focus();
  });
  return button;
}

function renderAddForm(column) {
  var form = el('form', 'add-form');

  var title = el('input');
  title.type = 'text';
  title.placeholder = 'Card title';
  title.required = true;
  title.setAttribute('aria-label', 'Card title');

  var type = el('select');
  type.setAttribute('aria-label', 'Card type');
  TYPES.forEach(function (t) { type.appendChild(el('option', '', t)); });

  var notes = el('textarea');
  notes.rows = 2;
  notes.placeholder = 'Short notes';
  notes.setAttribute('aria-label', 'Notes');

  var actions = el('div', 'form-actions');
  var add = el('button', 'primary', 'Add');
  add.type = 'submit';
  var cancel = el('button', 'secondary', 'Cancel');
  cancel.type = 'button';
  cancel.addEventListener('click', function () { addingTo = null; render(); });
  actions.appendChild(add);
  actions.appendChild(cancel);

  form.appendChild(title);
  form.appendChild(type);
  form.appendChild(notes);
  form.appendChild(actions);

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var text = title.value.trim();
    if (!text) return;
    column.cards.push({
      id: 'c' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6),
      title: text,
      type: type.value,
      notes: notes.value.trim()
    });
    addingTo = null;
    save();
    render();
  });
  form.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') { addingTo = null; render(); }
  });
  return form;
}

function removeIndicator() {
  var old = document.querySelector('.drop-indicator');
  if (old) old.remove();
}

// Index among the column's cards (ignoring the dragged one) where the drop would land.
function dropIndex(list, y) {
  var cards = list.querySelectorAll('.card:not(.dragging)');
  for (var i = 0; i < cards.length; i++) {
    var box = cards[i].getBoundingClientRect();
    if (y < box.top + box.height / 2) return i;
  }
  return cards.length;
}

function onDragOver(e) {
  if (!draggedId) return;
  e.preventDefault();
  e.dataTransfer.dropEffect = 'move';
  var list = e.currentTarget;
  var index = dropIndex(list, e.clientY);
  var before = list.querySelectorAll('.card:not(.dragging)')[index] || null;
  var indicator = document.querySelector('.drop-indicator') || el('div', 'drop-indicator');
  if (indicator.parentNode !== list || indicator.nextSibling !== before) {
    list.insertBefore(indicator, before);
  }
}

function onDrop(e) {
  if (!draggedId) return;
  e.preventDefault();
  var list = e.currentTarget;
  var index = dropIndex(list, e.clientY);
  var found = findCard(draggedId);
  var card = found.cards.splice(found.index, 1)[0];
  var target = state.columns.filter(function (c) { return c.id === list.dataset.columnId; })[0];
  target.cards.splice(index, 0, card);
  draggedId = null;
  save();
  render();
}

var titleInput = document.getElementById('course-title');
titleInput.value = state.title;
titleInput.addEventListener('change', function () {
  state.title = titleInput.value.trim() || state.title;
  titleInput.value = state.title;
  document.title = state.title + ' - Course Planner';
  save();
});
document.title = state.title + ' - Course Planner';
render();
