"use strict";

const API_URL = window.TASKFLOW_API_URL || "";

const STATUS_OPTIONS = [
  { value: "todo", label: "To do" },
  { value: "in_progress", label: "In progress" },
  { value: "done", label: "Done" },
];

// What the page is currently showing. The database stays the source of truth.
const state = { boards: [], board: null };

const byId = (id) => document.getElementById(id);

// ---------- Helpers ----------

async function api(path, method = "GET", body) {
  const response = await fetch(`${API_URL}/api${path}`, {
    method,
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!response.ok) {
    throw new Error(`Request failed (${response.status}). Please try again.`);
  }
  return response.status === 204 ? null : response.json();
}

// textContent (never innerHTML) means user text cannot run as code.
function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function button(label, className, onClick) {
  const node = element("button", className, label);
  node.type = "button";
  node.addEventListener("click", onClick);
  return node;
}

function showError(error) {
  const message = byId("message");
  message.textContent =
    error instanceof TypeError ? "Cannot reach the server. Check your connection." : error.message;
  message.hidden = false;
}

// Every user action goes through here so loading and errors behave the same way.
async function run(action) {
  byId("message").hidden = true;
  byId("loading").hidden = false;
  try {
    await action();
  } catch (error) {
    showError(error);
  } finally {
    byId("loading").hidden = true;
  }
}

// ---------- Loading data ----------

async function loadBoards(selectedId) {
  state.boards = await api("/boards");
  const wanted = state.boards.find((board) => board.id === selectedId) || state.boards[0];
  state.board = wanted ? await api(`/boards/${wanted.id}`) : null;
  byId("summary").hidden = true;
  render();
}

async function reloadBoard() {
  state.board = await api(`/boards/${state.board.id}`);
  byId("summary").hidden = true; // the old summary no longer matches the board
  render();
}

// ---------- Rendering ----------

function render() {
  renderSidebar();
  byId("empty").hidden = state.boards.length > 0;
  byId("board").hidden = !state.board;
  if (!state.board) return;

  byId("board-name").textContent = state.board.name;
  byId("board-description").textContent = state.board.description;
  byId("lists").replaceChildren(...state.board.lists.map(createListElement));
  renderProgress();
}

function renderSidebar() {
  const links = state.boards.map((board) => {
    const active = state.board && board.id === state.board.id ? " active" : "";
    return button(board.name, `board-link${active}`, () => run(() => loadBoards(board.id)));
  });
  byId("board-nav").replaceChildren(...links);
}

function renderProgress() {
  const lists = state.board.lists;
  const total = lists.reduce((sum, list) => sum + list.cards.length, 0);
  const done = lists
    .filter((list) => list.status === "done")
    .reduce((sum, list) => sum + list.cards.length, 0);
  byId("progress-bar").value = total ? (100 * done) / total : 0;
  byId("progress-text").textContent = `${done} of ${total} tasks done`;
}

function createListElement(list) {
  const section = element("section", "list");

  const header = element("div", "list-header");
  header.append(
    element("h3", "", list.name),
    element("span", "count", list.cards.length),
    button("Edit", "link-button", () => editList(list)),
    button("Delete", "link-button", () => deleteList(list)),
  );

  const cards = element("div", "cards");
  cards.dataset.listId = list.id;
  cards.append(...list.cards.map(createCardElement));
  enableDrop(cards);

  section.append(header, cards, button("+ Add card", "button add-card", () => addCard(list)));
  return section;
}

function createCardElement(card) {
  const node = element("article", "card");
  node.draggable = true;
  node.dataset.cardId = card.id;

  const actions = element("div", "actions");
  actions.append(
    button("Edit", "link-button", () => editCard(card)),
    button("Delete", "link-button", () => deleteCard(card)),
  );
  node.append(element("h4", "", card.title), element("p", "", card.description), actions);

  node.addEventListener("dragstart", (event) => {
    event.dataTransfer.setData("text/plain", card.id);
    event.dataTransfer.effectAllowed = "move";
    node.classList.add("dragging");
  });
  node.addEventListener("dragend", () => node.classList.remove("dragging"));
  return node;
}

// ---------- Drag and drop ----------

function enableDrop(container) {
  container.addEventListener("dragover", (event) => event.preventDefault());
  container.addEventListener("drop", (event) => {
    event.preventDefault();
    const cardId = Number(event.dataTransfer.getData("text/plain"));
    if (!cardId) return;
    const position = dropPosition(container, event.clientY, cardId);
    moveCard(cardId, Number(container.dataset.listId), position);
  });
}

// The new position is the number of other cards whose middle is above the pointer.
function dropPosition(container, pointerY, draggedId) {
  return [...container.children].filter((node) => {
    const box = node.getBoundingClientRect();
    return Number(node.dataset.cardId) !== draggedId && pointerY > box.top + box.height / 2;
  }).length;
}

// Optimistic update: change the screen first, then save. Reload if saving fails.
async function moveCard(cardId, listId, position) {
  const source = state.board.lists.find((list) => list.cards.some((card) => card.id === cardId));
  const target = state.board.lists.find((list) => list.id === listId);
  if (!source || !target) return;

  const index = source.cards.findIndex((card) => card.id === cardId);
  const [card] = source.cards.splice(index, 1);
  target.cards.splice(position, 0, card);
  card.list_id = listId;
  byId("message").hidden = true;
  byId("summary").hidden = true;
  render();

  try {
    await api(`/cards/${cardId}/move`, "PUT", { list_id: listId, position });
  } catch (error) {
    await run(reloadBoard); // put the screen back to what is really saved
    showError(error);
  }
}

// ---------- Dialog ----------

// One dialog serves every create and edit form. `onSave` receives the values.
function openForm(title, fields, onSave) {
  byId("dialog-title").textContent = title;
  byId("dialog-fields").replaceChildren(...fields.map(createField));
  byId("dialog-form").onsubmit = (event) => {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(event.target));
    byId("dialog").close();
    run(() => onSave(values));
  };
  byId("dialog").showModal();
}

function createField({ name, label, type = "text", value = "", options, maxLength }) {
  const wrapper = element("label", "", label);
  const tags = { textarea: "textarea", select: "select" };
  const input = element(tags[type] || "input");
  input.name = name;

  if (type === "select") {
    input.append(...options.map((option) => new Option(option.label, option.value)));
  } else if (type === "textarea") {
    input.rows = 4;
    input.maxLength = maxLength;
  } else {
    input.required = true;
    input.pattern = ".*\\S.*"; // reject names made only of spaces
    input.maxLength = maxLength;
  }
  input.value = value;
  wrapper.append(input);
  return wrapper;
}

const boardFields = (board = {}) => [
  { name: "name", label: "Name", value: board.name, maxLength: 100 },
  { name: "description", label: "Description", type: "textarea", value: board.description, maxLength: 2000 },
];

const listFields = (list = {}) => [
  { name: "name", label: "Name", value: list.name, maxLength: 100 },
  { name: "status", label: "Cards in this list count as", type: "select", value: list.status || "todo", options: STATUS_OPTIONS },
];

const cardFields = (card = {}) => [
  { name: "title", label: "Title", value: card.title, maxLength: 200 },
  { name: "description", label: "Description", type: "textarea", value: card.description, maxLength: 2000 },
];

// ---------- Actions ----------

function addBoard() {
  openForm("New board", boardFields(), async (values) => {
    const board = await api("/boards", "POST", values);
    await loadBoards(board.id);
  });
}

function editBoard() {
  openForm("Edit board", boardFields(state.board), async (values) => {
    await api(`/boards/${state.board.id}`, "PUT", values);
    await loadBoards(state.board.id);
  });
}

function deleteBoard() {
  if (!confirm(`Delete the board "${state.board.name}" and all its tasks?`)) return;
  run(async () => {
    await api(`/boards/${state.board.id}`, "DELETE");
    await loadBoards();
  });
}

function addList() {
  openForm("New list", listFields(), async (values) => {
    await api(`/boards/${state.board.id}/lists`, "POST", values);
    await reloadBoard();
  });
}

function editList(list) {
  openForm("Edit list", listFields(list), async (values) => {
    await api(`/lists/${list.id}`, "PUT", values);
    await reloadBoard();
  });
}

function deleteList(list) {
  if (!confirm(`Delete the list "${list.name}" and its ${list.cards.length} cards?`)) return;
  run(async () => {
    await api(`/lists/${list.id}`, "DELETE");
    await reloadBoard();
  });
}

function addCard(list) {
  openForm("New card", cardFields(), async (values) => {
    await api(`/lists/${list.id}/cards`, "POST", values);
    await reloadBoard();
  });
}

// The "List" dropdown moves cards on touch screens, where native drag and drop is unreliable.
function editCard(card) {
  const listOptions = state.board.lists.map((list) => ({ value: list.id, label: list.name }));
  const listField = { name: "list_id", label: "List", type: "select", value: card.list_id, options: listOptions };

  openForm("Edit card", [...cardFields(card), listField], async ({ list_id, ...values }) => {
    await api(`/cards/${card.id}`, "PUT", values);
    if (Number(list_id) !== card.list_id) {
      const target = state.board.lists.find((list) => list.id === Number(list_id));
      await api(`/cards/${card.id}/move`, "PUT", { list_id: target.id, position: target.cards.length });
    }
    await reloadBoard();
  });
}

function deleteCard(card) {
  if (!confirm(`Delete the card "${card.title}"?`)) return;
  run(async () => {
    await api(`/cards/${card.id}`, "DELETE");
    await reloadBoard();
  });
}

// ---------- AI summary ----------

function bulletList(items) {
  const list = element("ul");
  list.append(...items.map((item) => element("li", "", item)));
  return list;
}

function renderSummary(summary) {
  const source = summary.source === "ai" ? "Written by AI" : "Basic summary (AI not used)";
  const { total, completed, pending, in_progress } = summary.counts;
  byId("summary").replaceChildren(
    element("h3", "", "Board summary"),
    element("p", "muted", `${source} · ${total} total, ${completed} completed, ${pending} pending, ${in_progress} in progress`),
    element("h4", "", "Progress"),
    element("p", "", summary.progress_summary),
    element("h4", "", "Current status"),
    element("p", "", summary.current_status),
    element("h4", "", "Potential blockers"),
    summary.blockers.length ? bulletList(summary.blockers) : element("p", "", "None found in the task data."),
    element("h4", "", "Recommendations"),
    bulletList(summary.recommendations),
  );
  byId("summary").hidden = false;
}

function summarise() {
  const trigger = byId("summarise");
  const boardId = state.board.id;
  trigger.disabled = true;
  run(async () => {
    const summary = await api(`/boards/${boardId}/summary`, "POST");
    // Ignore the answer if the user has switched boards while waiting.
    if (state.board?.id === boardId) renderSummary(summary);
  }).finally(() => (trigger.disabled = false));
}

// ---------- Start ----------

byId("new-board").addEventListener("click", addBoard);
byId("edit-board").addEventListener("click", editBoard);
byId("delete-board").addEventListener("click", deleteBoard);
byId("new-list").addEventListener("click", addList);
byId("summarise").addEventListener("click", summarise);
byId("dialog-cancel").addEventListener("click", () => byId("dialog").close());

run(loadBoards);
