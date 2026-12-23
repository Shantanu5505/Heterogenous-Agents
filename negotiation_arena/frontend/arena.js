import { ArenaRobots3D } from "/static/robots3d.js";

const stage = new ArenaRobots3D(document.getElementById("arenaCanvas"));
const startBtn = document.getElementById("startArenaBtn");
const uploadBtn = document.getElementById("uploadPdfsBtn");
const resetBtn = document.getElementById("loadDefaultPdfsBtn");
const errorBanner = document.getElementById("arenaError");
const outcomeBanner = document.getElementById("finalOutcomeBanner");
const transcriptList = document.getElementById("transcriptList");
const logList = document.getElementById("arenaLogList");

function renderConstraints(constraints) {
  for (const id of ["ALPHA", "BETA", "GAMMA"]) {
    const el = document.getElementById(`constraints-${id}`);
    const c = constraints?.[id] || {};
    const parts = [];
    if (c.min_amount !== undefined) parts.push(`Min: ${c.min_amount}`);
    if (c.max_amount !== undefined) parts.push(`Max: ${c.max_amount}`);
    if (c.supported_currencies) parts.push(c.supported_currencies.join("/"));
    el.textContent = parts.length ? parts.join(" | ") : "Loaded";
  }
}

function setState(id, state, text) {
  const card = document.getElementById(`card-${id}`);
  const dot = document.getElementById(`dot-${id}`);
  const lbl = document.getElementById(`state-${id}`);
  card.classList.remove("active-sender", "active-receiver", "state-success", "state-error");
  dot.classList.remove("busy", "error");
  if (state === "sending") { card.classList.add("active-sender"); dot.classList.add("busy"); }
  else if (state === "receiving") { card.classList.add("active-receiver"); dot.classList.add("busy"); }
  else if (state === "success") { card.classList.add("state-success"); }
  else if (state === "error") { card.classList.add("state-error"); dot.classList.add("error"); }
  lbl.textContent = text;
  stage.setAgentState(id, state);
}

function addLog(text, iso) {
  if (logList.querySelector(".empty")) logList.innerHTML = "";
  const time = new Date(iso || Date.now()).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
  const row = document.createElement("div");
  row.className = "log-row";
  row.innerHTML = `<span class="log-dot"></span><span class="log-time">${time}</span><span></span>`;
  row.lastElementChild.textContent = text;
  logList.appendChild(row);
  logList.scrollTop = logList.scrollHeight;
}

async function fileToBase64(file) {
  const buf = await file.arrayBuffer();
  let bin = "";
  const bytes = new Uint8Array(buf);
  for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
  return btoa(bin);
}

uploadBtn.addEventListener("click", async () => {
  errorBanner.classList.add("hidden");
  const payload = {};
  for (const id of ["ALPHA", "BETA", "GAMMA"]) {
    const f = document.getElementById(`pdf-${id}`).files[0];
    if (f) payload[id] = await fileToBase64(f);
  }
  try {
    const res = await fetch("/api/arena/upload-pdfs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
    renderConstraints(data.constraints);
    addLog(`Updated PDF constraints for: ${data.updated.join(", ")}`);
  } catch (err) {
    errorBanner.textContent = err.message;
    errorBanner.classList.remove("hidden");
  }
});

resetBtn.addEventListener("click", async () => {
  const res = await fetch("/api/arena/default-pdfs");
  const data = await res.json();
  renderConstraints(data.constraints);
  addLog("Reset to sample organization PDFs");
});

startBtn.addEventListener("click", async () => {
  errorBanner.classList.add("hidden");
  outcomeBanner.classList.add("hidden");
  startBtn.disabled = true;
  transcriptList.innerHTML = '<div class="empty">Running autonomous 3-robot negotiation...</div>';

  const amount = Number(document.getElementById("amountInput").value || 30000);
  const currency = document.getElementById("currencySelect").value;

  try {
    const res = await fetch("/api/arena/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ amount, currency, max_rounds: 6 }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);

    renderConstraints(data.constraints);
    transcriptList.innerHTML = "";

    for (const msg of data.transcript) {
      setState(msg.sender_id, "sending", "Sending...");
      setState(msg.receiver_id, "receiving", "Evaluating...");
      stage.animateTransfer(msg.sender_id, msg.receiver_id);

      const card = document.createElement("div");
      card.className = `turn-card ${msg.sender_id.toLowerCase()}`;
      const summary = msg.content?.summary || msg.content?.text || msg.content?.reason || "";
      card.innerHTML = `
        <div class="turn-top"><span>${msg.sender_id} &rarr; ${msg.receiver_id}</span><span>${msg.message_type}</span></div>
        <div class="turn-body"></div>
        <div class="turn-meta"><span>Amount: ${msg.content?.amount ?? "-"} ${msg.content?.currency ?? ""}</span><span>Verified: ${msg.content?.verified ?? "-"}</span></div>
      `;
      card.querySelector(".turn-body").textContent = String(summary).replace(/\*\*/g, "");
      transcriptList.appendChild(card);
      addLog(`${msg.sender_id} → ${msg.receiver_id} [${msg.message_type}]`, msg.timestamp);
      await new Promise((r) => setTimeout(r, 650));
    }

    outcomeBanner.textContent = `Final Outcome: ${data.final_status.toUpperCase()} (${data.transcript.length} messages, ${data.model_mode})`;
    outcomeBanner.classList.remove("hidden");
    for (const id of ["ALPHA", "BETA", "GAMMA"]) setState(id, "success", "Complete");
    setTimeout(() => { for (const id of ["ALPHA", "BETA", "GAMMA"]) setState(id, "idle", "Ready"); }, 2200);
  } catch (err) {
    errorBanner.textContent = err.message;
    errorBanner.classList.remove("hidden");
    for (const id of ["ALPHA", "BETA", "GAMMA"]) setState(id, "error", "Error");
  } finally {
    startBtn.disabled = false;
  }
});

(async function init() {
  const res = await fetch("/api/arena/status");
  const data = await res.json();
  renderConstraints(data.constraints);
})();
