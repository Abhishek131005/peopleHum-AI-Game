const API = "/api";
let sessionId = null;
const story = document.getElementById("story");
const feedback = document.getElementById("feedback");
const debug = document.getElementById("debug");
const sendButton = document.getElementById("send");

const MAP_LAYOUT = {
  cliff: {column: 1, row: 1},
  lantern: {column: 2, row: 1},
  cottage: {column: 3, row: 1},
  archive: {column: 4, row: 1},
  generator: {column: 1, row: 2},
  courtyard: {column: 3, row: 2},
  harbor: {column: 3, row: 3},
  shop: {column: 4, row: 3}
};
const EXIT_MARKERS = {north: "↑", east: "→", south: "↓", west: "←"};

function logMessage(message, className = "") {
  const p = document.createElement("p");
  p.textContent = message;
  if (className) p.className = className;
  story.appendChild(p);
  story.scrollTop = story.scrollHeight;
}

function itemLabel(itemId, itemNames) {
  return itemNames[itemId] || itemId.replaceAll("_", " ");
}

function renderMap(map, session) {
  const mapElement = document.getElementById("island-map");
  const roomsById = Object.fromEntries(map.rooms.map(room => [room.id, room]));
  const currentRoom = session.player.current_room;
  document.getElementById("map-location").textContent =
    `You are in ${roomsById[currentRoom]?.name || currentRoom}`;
  mapElement.replaceChildren();

  for (const room of map.rooms) {
    const node = document.createElement("article");
    const layout = MAP_LAYOUT[room.id];
    node.className = `map-room${room.id === currentRoom ? " is-current" : ""}`;
    node.setAttribute("role", "listitem");
    if (room.id === currentRoom) node.setAttribute("aria-current", "location");
    if (layout) {
      node.style.gridColumn = layout.column;
      node.style.gridRow = layout.row;
    }

    const heading = document.createElement("h3");
    heading.textContent = room.name;
    node.appendChild(heading);

    if (room.id === currentRoom) {
      const marker = document.createElement("span");
      marker.className = "map-current-marker";
      marker.textContent = "YOU ARE HERE";
      node.appendChild(marker);
    }

    const items = session.room_items?.[room.id] || [];
    const itemsSection = document.createElement("div");
    itemsSection.className = "map-items";
    if (items.length) {
      const itemList = document.createElement("ul");
      for (const itemId of items) {
        const item = document.createElement("li");
        item.textContent = itemLabel(itemId, map.item_names);
        itemList.appendChild(item);
      }
      itemsSection.appendChild(itemList);
    } else {
      const empty = document.createElement("span");
      empty.className = "map-empty";
      empty.textContent = "No items on ground";
      itemsSection.appendChild(empty);
    }
    node.appendChild(itemsSection);

    const exits = document.createElement("div");
    exits.className = "map-exits";
    for (const [direction, exitData] of Object.entries(room.exits)) {
      const exit = document.createElement("span");
      const destinationId = typeof exitData === "string"
        ? exitData : exitData.destination;
      const locked = typeof exitData === "object" && exitData.locked;
      const destinationName = roomsById[destinationId]?.name || destinationId;
      exit.className = `map-exit${locked ? " is-locked" : ""}`;
      exit.textContent = `${EXIT_MARKERS[direction] || ""} ${direction}: ${destinationName}${locked ? " (locked)" : ""}`;
      exits.appendChild(exit);
    }
    node.appendChild(exits);
    mapElement.appendChild(node);
  }
}

function renderSession(session, map) {
  const player = session.player;
  const roomsById = Object.fromEntries(map.rooms.map(room => [room.id, room]));
  document.getElementById("health").textContent = `${player.health}/10`;
  document.getElementById("coins").textContent = player.coins;
  document.getElementById("room").textContent =
    roomsById[player.current_room]?.name || player.current_room;
  document.getElementById("status").textContent = player.status;
  document.getElementById("inventory").textContent = player.inventory.length
    ? player.inventory.map(itemId => itemLabel(itemId, map.item_names)).join(", ")
    : "No items carried";
  renderMap(map, session);
}

async function requestJson(url, options = {}) {
  const response = await fetch(url, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = typeof data.detail === "string" ? data.detail : data.error || "Request failed";
    throw new Error(`${response.status}: ${detail}`);
  }
  return data;
}

async function startGame() {
  const button = document.getElementById("new-game");
  button.disabled = true;
  feedback.textContent = "Creating game...";
  try {
    const data = await requestJson(`${API}/new`, {method: "POST"});
    sessionId = data.session_id;
    story.textContent = "";
    logMessage(data.message);
    renderSession(data.session, data.map);
    debug.textContent = JSON.stringify(data, null, 2);
    document.getElementById("connection").textContent = "Connected";
    feedback.textContent = "Your adventure has begun.";
    document.getElementById("command").focus();
  } catch (error) {
    feedback.textContent = error.message;
  } finally {
    button.disabled = false;
  }
}

async function submitCommand(event) {
  event.preventDefault();
  const input = document.getElementById("command");
  const playerText = input.value.trim();
  if (!sessionId || !playerText) {
    feedback.textContent = "Start a game and enter an instruction.";
    return;
  }
  sendButton.disabled = true;
  logMessage(`> ${playerText}`, "player");
  try {
    const data = await requestJson(`${API}/turn`, {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({session_id: sessionId, player_text: playerText})
    });
    renderSession(data.session, data.map);
    logMessage(data.message);
    debug.textContent = JSON.stringify(data, null, 2);
    feedback.textContent = data.needs_clarification ? "Please clarify your instruction." : "Turn processed.";
    input.value = "";
  } catch (error) {
    feedback.textContent = error.message;
    logMessage(`Error: ${error.message}`, "error");
  } finally {
    sendButton.disabled = false;
    input.focus();
  }
}

document.getElementById("new-game").addEventListener("click", startGame);
document.getElementById("command-form").addEventListener("submit", submitCommand);
