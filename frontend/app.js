const API = "/api";
let sessionId = null;
const story = document.getElementById("story");
const feedback = document.getElementById("feedback");
const debug = document.getElementById("debug");
const sendButton = document.getElementById("send");

function logMessage(message, className = "") {
  const p = document.createElement("p");
  p.textContent = message;
  if (className) p.className = className;
  story.appendChild(p);
  story.scrollTop = story.scrollHeight;
}

function renderSession(session) {
  const player = session.player;
  document.getElementById("health").textContent = `${player.health}/10`;
  document.getElementById("coins").textContent = player.coins;
  document.getElementById("room").textContent = player.current_room;
  document.getElementById("status").textContent = player.status;
  document.getElementById("inventory").textContent = player.inventory.length
    ? player.inventory.join(", ") : "No items carried";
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
    renderSession(data.session);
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
    renderSession(data.session);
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
