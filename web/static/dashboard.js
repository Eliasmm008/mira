/**
 * MIRA Dashboard — Real-time WebSocket client
 * Handles: CO₂ chart, voting display, voice assistant, camera feed
 */

// ============ WebSocket Connection ============

let ws = null;
let reconnectTimer = null;

function connectWebSocket() {
    const protocol = location.protocol === "https:" ? "wss:" : "ws:";
    ws = new WebSocket(`${protocol}//${location.host}/ws`);

    ws.onopen = () => {
        console.log("[WS] Connected");
        setStatus("● Connected", "connected");
        if (reconnectTimer) {
            clearInterval(reconnectTimer);
            reconnectTimer = null;
        }
    };

    ws.onmessage = (event) => {
        const msg = JSON.parse(event.data);
        handleMessage(msg);
    };

    ws.onclose = () => {
        console.log("[WS] Disconnected");
        setStatus("● Reconnecting...", "error");
        if (!reconnectTimer) {
            reconnectTimer = setInterval(connectWebSocket, 3000);
        }
    };

    ws.onerror = (err) => {
        console.error("[WS] Error:", err);
        ws.close();
    };
}

function sendCommand(command, data = {}) {
    if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ command, ...data }));
    }
}

function setStatus(text, cls) {
    const el = document.getElementById("connectionStatus");
    el.textContent = text;
    el.className = `status ${cls}`;
}

// ============ Message Router ============

function handleMessage(msg) {
    switch (msg.type) {
        case "sensor":
            updateSensorPanel(msg.data);
            break;
        case "vote":
            updateVotePanel(msg.data.results || msg.data);
            break;
        case "alert":
            showAlert(msg.data);
            break;
        case "voice_status":
            updateVoiceStatus(msg.data.status);
            break;
        case "voice_result":
            showVoiceResult(msg.data);
            break;
        case "voice_error":
            showVoiceError(msg.data.error);
            break;
        case "poll_status":
            updatePollStatus(msg.data);
            break;
        case "camera":
            updateCamera(msg.data);
            break;
    }
}

// ============ CO₂ Chart ============

const co2Data = {
    labels: [],
    datasets: [{
        label: "CO₂ (ppm)",
        data: [],
        borderColor: "#4a9eff",
        backgroundColor: "rgba(74, 158, 255, 0.1)",
        borderWidth: 2,
        fill: true,
        tension: 0.3,
        pointRadius: 0,
    }]
};

const co2Chart = new Chart(document.getElementById("co2Chart"), {
    type: "line",
    data: co2Data,
    options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: { duration: 300 },
        scales: {
            x: {
                display: false,
            },
            y: {
                beginAtZero: false,
                suggestedMin: 350,
                suggestedMax: 1200,
                grid: { color: "rgba(255,255,255,0.05)" },
                ticks: { color: "#8b8fa3", font: { size: 12 } },
            }
        },
        plugins: {
            legend: { display: false },
            annotation: {
                annotations: {
                    warningLine: {
                        type: "line",
                        yMin: 1000, yMax: 1000,
                        borderColor: "#fbbf24",
                        borderDash: [6, 4],
                        borderWidth: 1,
                    },
                    criticalLine: {
                        type: "line",
                        yMin: 1500, yMax: 1500,
                        borderColor: "#f87171",
                        borderDash: [6, 4],
                        borderWidth: 1,
                    }
                }
            }
        }
    }
});

function updateSensorPanel(data) {
    // Update values
    const co2El = document.getElementById("co2Value");
    co2El.textContent = `${data.co2} ppm`;
    co2El.className = `co2-value ${data.status === "good" ? "" : data.status}`;

    document.getElementById("tempValue").textContent = `${data.temp}°C`;
    document.getElementById("humValue").textContent = `${data.hum}%`;

    // Update panel border
    const panel = document.getElementById("panelCO2");
    panel.className = "panel" + (data.status !== "good" ? ` alert-${data.status}` : "");

    // Update chart
    const now = new Date().toLocaleTimeString();
    co2Data.labels.push(now);
    co2Data.datasets[0].data.push(data.co2);

    // Keep last 60 points
    if (co2Data.labels.length > 60) {
        co2Data.labels.shift();
        co2Data.datasets[0].data.shift();
    }

    // Dynamic chart color based on status
    const color = data.status === "critical" ? "#f87171" :
                  data.status === "warning" ? "#fbbf24" : "#4a9eff";
    co2Data.datasets[0].borderColor = color;
    co2Data.datasets[0].backgroundColor = color.replace(")", ", 0.1)").replace("rgb", "rgba");

    co2Chart.update("none"); // No animation for performance
}

// ============ Voting ============

function updateVotePanel(results) {
    document.getElementById("voteCount").textContent = `${results.total} votes`;
    document.getElementById("barA").style.width = `${results.percent_a}%`;
    document.getElementById("barB").style.width = `${results.percent_b}%`;
    document.getElementById("percentA").textContent = `${results.percent_a}%`;
    document.getElementById("percentB").textContent = `${results.percent_b}%`;

    if (results.voters && results.voters.length > 0) {
        document.getElementById("votersList").textContent =
            `Students voted: ${results.voters.join(", ")}`;
    }
}

function updatePollStatus(data) {
    const badge = document.getElementById("voteCount");
    badge.textContent = data.active ? "● LIVE" : "0 votes";
    badge.style.background = data.active ? "#2dd4a0" : "";
}

// ============ Voice Assistant ============

function updateVoiceStatus(status) {
    const el = document.getElementById("voiceStatus");
    const labels = {
        listening: "🎤 Listening...",
        thinking: "🧠 Thinking...",
        speaking: "🔊 Speaking...",
        ready: "Ready",
    };
    el.textContent = labels[status] || status;
    el.className = `voice-status ${status}`;
}

function showVoiceResult(data) {
    document.getElementById("voiceQuestion").textContent = `"${data.question}"`;
    document.getElementById("voiceAnswer").textContent = data.answer;
    updateVoiceStatus("ready");
}

function showVoiceError(error) {
    document.getElementById("voiceAnswer").textContent = `Error: ${error}`;
    updateVoiceStatus("ready");
}

// ============ Camera ============

function updateCamera(data) {
    if (data.frame) {
        document.getElementById("cameraImage").src = `data:image/jpeg;base64,${data.frame}`;
    }
    const handAlert = document.getElementById("handAlert");
    handAlert.style.display = data.hand_raised ? "block" : "none";
}

// ============ Alerts ============

function showAlert(data) {
    const banner = document.getElementById("alertBanner");
    const message = document.getElementById("alertMessage");
    banner.className = `alert-banner ${data.level}`;
    message.textContent = data.message;
    banner.style.display = "block";

    // Auto-hide after 10 seconds
    setTimeout(() => {
        banner.style.display = "none";
    }, 10000);
}

// ============ Button Handlers ============

document.getElementById("btnAsk").addEventListener("click", () => {
    sendCommand("ask_voice");
    updateVoiceStatus("listening");
});

document.getElementById("btnStartPoll").addEventListener("click", () => {
    sendCommand("start_poll");
    // Reset bars
    updateVotePanel({ total: 0, percent_a: 0, percent_b: 0, a: 0, b: 0, voters: [] });
});

document.getElementById("btnStopPoll").addEventListener("click", () => {
    sendCommand("stop_poll");
});

document.getElementById("btnBreathe").addEventListener("click", () => {
    sendCommand("trigger_breathe");
});

// ============ Init ============

connectWebSocket();
console.log("[MIRA] Dashboard initialized");
