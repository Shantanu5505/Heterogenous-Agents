import { RobotStage3D } from "/static/robots3d.js";

const stage = new RobotStage3D(document.getElementById("robotCanvas"));

const fromSelect = document.getElementById("fromSelect");
const toSelect = document.getElementById("toSelect");
const messageInput = document.getElementById("messageInput");
const sendBtn = document.getElementById("sendBtn");
const clearBtn = document.getElementById("clearBtn");
const sendErrorBanner = document.getElementById("sendErrorBanner");
const flowList = document.getElementById("communicationFlowList");
const activityLogList = document.getElementById("activityLogList");

const arrowAlphaBeta = document.getElementById("arrowAlphaBeta");
const arrowBetaGamma = document.getElementById("arrowBetaGamma");
const packetAlphaBeta = document.getElementById("packetAlphaBeta");
const packetBetaGamma = document.getElementById("packetBetaGamma");

let flowHasItems = false;
let logHasItems = false;

function formatTime(isoStr) {
  const d = isoStr ? new Date(isoStr) : new Date();
  return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

function setAgentVisualState(agentId, visualState, labelText) {
  const card = document.getElementById(`card-${agentId}`);
  const dot = document.getElementById(`dot-${agentId}`);
  const stateLabel = document.getElementById(`state-${agentId}`);
  if (!card || !dot || !stateLabel) return;

  card.classList.remove("active-sender", "active-receiver", "state-success", "state-error");
  dot.classList.remove("online", "busy", "error");

  if (visualState === "sending") {
    card.classList.add("active-sender");
    dot.classList.add("busy");
  } else if (visualState === "receiving") {
    card.classList.add("active-receiver");
    dot.classList.add("busy");
  } else if (visualState === "success") {
    card.classList.add("state-success");
    dot.classList.add("online");
  } else if (visualState === "error") {
    card.classList.add("state-error");
    dot.classList.add("error");
  } else {
    dot.classList.add("online");
  }

  stateLabel.textContent = labelText || "Online";
  stage.setAgentState(agentId, visualState);
}

function resetAgentStates() {
  for (const id of ["ALPHA", "BETA", "GAMMA"]) {
    setAgentVisualState(id, "idle", "Online");
  }
  arrowAlphaBeta.classList.remove("active");
  arrowBetaGamma.classList.remove("active");
}

function animateArrowBridge(fromId, toId) {
  stage.animateTransfer(fromId, toId);
  const pairs = [
    { from: "ALPHA", to: "BETA", box: arrowAlphaBeta, pkt: packetAlphaBeta, dir: "travel-right" },
    { from: "BETA", to: "ALPHA", box: arrowAlphaBeta, pkt: packetAlphaBeta, dir: "travel-left" },
    { from: "BETA", to: "GAMMA", box: arrowBetaGamma, pkt: packetBetaGamma, dir: "travel-right" },
    { from: "GAMMA", to: "BETA", box: arrowBetaGamma, pkt: packetBetaGamma, dir: "travel-left" },
  ];

  if ((fromId === "ALPHA" && toId === "GAMMA") || (fromId === "GAMMA" && toId === "ALPHA")) {
    const dir = fromId === "ALPHA" ? "travel-right" : "travel-left";
    for (const [box, pkt] of [[arrowAlphaBeta, packetAlphaBeta], [arrowBetaGamma, packetBetaGamma]]) {
      box.classList.add("active");
      pkt.classList.remove("travel-right", "travel-left");
      void pkt.offsetWidth;
      pkt.classList.add(dir);
    }
    return;
  }

  const match = pairs.find((p) => p.from === fromId && p.to === toId);
  if (match) {
    match.box.classList.add("active");
    match.pkt.classList.remove("travel-right", "travel-left");
    void match.pkt.offsetWidth;
    match.pkt.classList.add(match.dir);
  }
}

function appendFlowEvent({ sender, receiver, text, timestamp, status, isError = false }) {
  if (!flowHasItems) {
    flowList.innerHTML = "";
    flowHasItems = true;
  } else {
    const arrow = document.createElement("div");
    arrow.className = "flow-connector";
    arrow.textContent = "↓";
    flowList.appendChild(arrow);
  }

  const card = document.createElement("div");
  const cls = isError ? "error" : sender.toLowerCase();
  card.className = `flow-event ${cls}`;
  card.innerHTML = `
    <div class="flow-event-top">
      <span class="flow-route">${sender} → ${receiver}</span>
      <span class="flow-time">${formatTime(timestamp)}</span>
    </div>
    <div class="flow-body"></div>
    <div class="flow-meta">
      <span>Status: <strong>${status}</strong></span>
    </div>
  `;
  card.querySelector(".flow-body").textContent = text;
  flowList.appendChild(card);
  flowList.scrollTop = flowList.scrollHeight;
}

function appendActivityLog({ agent, timestamp, label, isError = false }) {
  if (!logHasItems) {
    activityLogList.innerHTML = "";
    logHasItems = true;
  }
  const row = document.createElement("div");
  row.className = "log-row";
  const dotCls = isError ? "error" : (agent || "alpha").toLowerCase();
  row.innerHTML = `
    <span class="log-dot ${dotCls}"></span>
    <span class="log-time">${formatTime(timestamp)}</span>
    <span class="log-text"></span>
  `;
  row.querySelector(".log-text").textContent = label;
  activityLogList.appendChild(row);
  activityLogList.scrollTop = activityLogList.scrollHeight;
}

function formatMessageSummary(msg) {
  const c = msg.content || {};
  const parts = [];
  if (c.decision && c.amount !== undefined) {
    parts.push(`${c.decision}: ${c.amount} ${c.currency || ""}`.trim());
  } else if (c.verified !== undefined) {
    parts.push(`Verified: ${c.verified ? "Transaction valid" : "Rejected"}`);
  }
  if (c.summary) {
    parts.push(String(c.summary).replace(/\*\*/g, ""));
  } else if (c.text) {
    parts.push(c.text);
  }
  return parts.length ? parts.join(" — ") : JSON.stringify(c);
}

// Prevent selecting same agent in From / To
function syncDropdownGuard(changed) {
  if (fromSelect.value === toSelect.value) {
    const options = ["ALPHA", "BETA", "GAMMA"];
    const next = options.find((o) => o !== changed.value);
    if (changed === fromSelect) toSelect.value = next;
    else fromSelect.value = next;
  }
}

fromSelect.addEventListener("change", () => syncDropdownGuard(fromSelect));
toSelect.addEventListener("change", () => syncDropdownGuard(toSelect));

clearBtn.addEventListener("click", () => {
  messageInput.value = "";
  sendErrorBanner.classList.add("hidden");
  flowList.innerHTML = '<div class="empty-state">Send a message or run Negotiation Flow to observe live structured agent events.</div>';
  activityLogList.innerHTML = '<div class="empty-state dark">Waiting for agent communication events...</div>';
  flowHasItems = false;
  logHasItems = false;
  resetAgentStates();
});

sendBtn.addEventListener("click", async () => {
  const sender = fromSelect.value;
  const receiver = toSelect.value;
  const text = messageInput.value.trim();

  sendErrorBanner.classList.add("hidden");

  if (sender === receiver) {
    sendErrorBanner.textContent = "Sender and receiver must be different agents.";
    sendErrorBanner.classList.remove("hidden");
    return;
  }
  if (!text) {
    sendErrorBanner.textContent = "Please enter a message to send.";
    sendErrorBanner.classList.remove("hidden");
    return;
  }

  sendBtn.disabled = true;
  setAgentVisualState(sender, "sending", "Sending...");
  setAgentVisualState(receiver, "receiving", "Receiving...");
  animateArrowBridge(sender, receiver);

  try {
    const res = await fetch("/simulate/send", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ sender_id: sender, receiver_id: receiver, text }),
    });
    const data = await res.json();

    if (!res.ok) {
      throw new Error(data.error || `HTTP ${res.status}`);
    }

    const sent = data.sent_message;
    const reply = data.response_message;

    appendFlowEvent({
      sender: sent.sender_id,
      receiver: sent.receiver_id,
      text: formatMessageSummary(sent),
      timestamp: sent.timestamp,
      status: `${sent.message_type} (delivered)`,
    });

    animateArrowBridge(reply.sender_id, reply.receiver_id);
    appendFlowEvent({
      sender: reply.sender_id,
      receiver: reply.receiver_id,
      text: formatMessageSummary(reply),
      timestamp: reply.timestamp,
      status: `${reply.message_type} (${reply.metadata?.framework || "Adapter"})`,
    });

    for (const ev of data.trace || []) {
      appendActivityLog({
        agent: ev.agent,
        timestamp: ev.timestamp,
        label: ev.label,
      });
    }

    setAgentVisualState(sender, "success", "Delivered");
    setAgentVisualState(receiver, "success", "Processed");
    setTimeout(resetAgentStates, 2200);
  } catch (err) {
    sendErrorBanner.textContent = `Communication failed: ${err.message}`;
    sendErrorBanner.classList.remove("hidden");
    setAgentVisualState(sender, "error", "Error");
    setAgentVisualState(receiver, "error", "Failed");
    appendFlowEvent({
      sender,
      receiver,
      text: `Error: ${err.message}`,
      status: "failed",
      isError: true,
    });
    appendActivityLog({
      agent: receiver,
      label: `Delivery failed (${sender} → ${receiver}): ${err.message}`,
      isError: true,
    });
    setTimeout(resetAgentStates, 2800);
  } finally {
    sendBtn.disabled = false;
  }
});

// Navigation switching
const pageTitles = {
  simulator: ["Agent Communication Simulator", "Watch our heterogeneous agents communicate in real-time"],
  negotiation: ["Three-Agent Negotiation Flow", "Live ALPHA ↔ BETA negotiation with independent GAMMA verification"],
  status: ["System Status", "AgentRegistry, AgentBridge, LifecycleManager, and GeminiModel status"],
  logs: ["System Logs", "Backend LoggingMiddleware events and tracked conversation contexts"],
  about: ["About HETEROGENEOUS-AGENTS", "Universal Adapter architecture for multi-framework agent interoperability"],
};

document.querySelectorAll(".nav-item").forEach((btn) => {
  btn.addEventListener("click", () => {
    const page = btn.dataset.page;
    document.querySelectorAll(".nav-item").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");

    document.querySelectorAll(".page-view").forEach((v) => v.classList.add("hidden"));
    document.getElementById(`page-${page}`).classList.remove("hidden");

    const showStage = page === "simulator" || page === "negotiation";
    document.getElementById("robotStageCard").classList.toggle("hidden", !showStage);

    const [t, s] = pageTitles[page];
    document.getElementById("pageTitle").textContent = t;
    document.getElementById("pageSubtitle").textContent = s;

    if (page === "status") loadSystemStatus();
    if (page === "logs") loadLogs();
  });
});

// Negotiation Flow Page
const runNegotiationBtn = document.getElementById("runNegotiationBtn");
runNegotiationBtn.addEventListener("click", async () => {
  const amount = Number(document.getElementById("negAmountInput").value || 30000);
  const currency = document.getElementById("negCurrencySelect").value;
  const banner = document.getElementById("negStatusBanner");
  const grid = document.getElementById("negTranscriptList");

  runNegotiationBtn.disabled = true;
  banner.classList.add("hidden");
  grid.innerHTML = '<div class="empty-state">Running live 3-agent negotiation via CommunicationManager...</div>';

  try {
    const res = await fetch("/negotiate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ amount, currency, max_rounds: 6 }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);

    grid.innerHTML = "";
    for (const msg of data.transcript) {
      setAgentVisualState(msg.sender_id, "sending", "Sending...");
      setAgentVisualState(msg.receiver_id, "receiving", "Processing...");
      animateArrowBridge(msg.sender_id, msg.receiver_id);

      const card = document.createElement("div");
      card.className = `flow-event ${msg.sender_id.toLowerCase()}`;
      card.innerHTML = `
        <div class="flow-event-top">
          <span class="flow-route">${msg.sender_id} → ${msg.receiver_id}</span>
          <span class="flow-time">${msg.message_type}</span>
        </div>
        <div class="flow-body"></div>
        <div class="flow-meta">
          <span>Amount: ${msg.content?.amount ?? "-"} ${msg.content?.currency ?? ""}</span>
          <span>Verified: ${msg.content?.verified ?? "-"}</span>
        </div>
      `;
      card.querySelector(".flow-body").textContent = formatMessageSummary(msg);
      grid.appendChild(card);

      await new Promise((r) => setTimeout(r, 650));
    }

    banner.textContent = `Negotiation completed — Final Status: ${data.final_status.toUpperCase()} (${data.transcript.length} messages recorded)`;
    banner.classList.remove("hidden");
    for (const id of ["ALPHA", "BETA", "GAMMA"]) setAgentVisualState(id, "success", "Verified");
    setTimeout(resetAgentStates, 2400);
  } catch (err) {
    grid.innerHTML = `<div class="error-banner">Negotiation failed: ${err.message}</div>`;
    for (const id of ["ALPHA", "BETA", "GAMMA"]) setAgentVisualState(id, "error", "Error");
    setTimeout(resetAgentStates, 2400);
  } finally {
    runNegotiationBtn.disabled = false;
  }
});

// System Status Page
async function loadSystemStatus() {
  const grid = document.getElementById("systemStatusGrid");
  try {
    const [healthRes, agentsRes] = await Promise.all([fetch("/health"), fetch("/agents")]);
    const health = await healthRes.json();
    const agents = await agentsRes.json();

    grid.innerHTML = (agents.agents || [])
      .map((card) => {
        const h = health.agents?.[card.agent_id] || {};
        return `
          <div class="status-box">
            <h3>${card.agent_id} — ${card.institution_name}</h3>
            <p><strong>Framework:</strong> ${card.framework}</p>
            <p><strong>Bridge Status:</strong> ${h.status || "unknown"}</p>
            <p><strong>Capabilities:</strong> ${(card.capabilities || []).join(", ")}</p>
            <p><strong>Protocols:</strong> ${(card.supported_protocols || []).join(", ")}</p>
          </div>
        `;
      })
      .join("");
  } catch (err) {
    grid.innerHTML = `<div class="error-banner">Failed to load system status: ${err.message}</div>`;
  }
}
document.getElementById("refreshStatusBtn").addEventListener("click", loadSystemStatus);

// Logs Page
async function loadLogs() {
  const wrap = document.getElementById("fullLogsTableWrap");
  try {
    const res = await fetch("/logs");
    const data = await res.json();
    const events = data.events || [];
    if (!events.length) {
      wrap.innerHTML = '<div class="empty-state">No backend events logged yet.</div>';
      return;
    }
    wrap.innerHTML = `
      <table class="logs-table">
        <thead>
          <tr><th>Time</th><th>Direction</th><th>Sender → Receiver</th><th>Type</th><th>Framework</th><th>Conversation</th></tr>
        </thead>
        <tbody>
          ${events
            .slice()
            .reverse()
            .map(
              (ev) => `
            <tr>
              <td>${formatTime(ev.timestamp)}</td>
              <td>${ev.direction}</td>
              <td>${ev.sender_id} → ${ev.receiver_id}</td>
              <td>${ev.message_type}</td>
              <td>${ev.framework || "-"}</td>
              <td>${ev.conversation_id}</td>
            </tr>`
            )
            .join("")}
        </tbody>
      </table>
    `;
  } catch (err) {
    wrap.innerHTML = `<div class="error-banner">Failed to load logs: ${err.message}</div>`;
  }
}
document.getElementById("refreshLogsBtn").addEventListener("click", loadLogs);

// Initial health check
(async function checkHealth() {
  try {
    const res = await fetch("/health");
    if (res.ok) {
      document.getElementById("serverDot").classList.remove("offline");
      document.getElementById("serverStatusText").textContent = "Localhost";
    }
  } catch {
    document.getElementById("serverDot").classList.add("offline");
    document.getElementById("serverStatusText").textContent = "Offline";
  }
})();
