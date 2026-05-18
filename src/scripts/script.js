// Configuração MQTT
const BROKER = "ws://broker.hivemq.com:8000/mqtt"; // HiveMQ Público (WebSocket)
const TOPIC_SUB = "senai/lucassola/dados";
const TOPIC_PUB = "senai/lucassola/cmd";
const CLIENT_ID = "dash_" + Math.random().toString(16).substr(2, 8);

const mqttClient = mqtt.connect(BROKER, { clientId: CLIENT_ID });

// Elementos da UI
const statusEl = document.getElementById('mqtt-status');
const tempInEl = document.getElementById('val-temp-in');
const tempOutEl = document.getElementById('val-temp-out');
const pirEl = document.getElementById('val-pir');
const portaEl = document.getElementById('val-porta');
const timerEl = document.getElementById('val-timer');
const alertTempEl = document.getElementById('alert-temp');

// Configuração do Gráfico (Chart.js)
const ctx = document.getElementById('tempChart').getContext('2d');
const tempChart = new Chart(ctx, {
    type: 'line',
    data: {
        labels: [],
        datasets: [
            {
                label: 'Temp. Interna (°C)',
                borderColor: '#3b82f6',
                backgroundColor: 'rgba(59, 130, 246, 0.1)',
                data: [],
                fill: true,
                tension: 0.3
            },
            {
                label: 'Temp. Externa (°C)',
                borderColor: '#ef4444',
                backgroundColor: 'rgba(239, 68, 68, 0.1)',
                data: [],
                fill: true,
                tension: 0.3
            }
        ]
    },
    options: {
        responsive: true,
        scales: {
            x: { display: false }, // Oculta os rótulos do eixo X
            y: {
                title: { display: true, text: 'Temperatura (°C)', color: '#94a3b8' },
                ticks: { color: '#94a3b8' }
            }
        },
        plugins: {
            legend: { labels: { color: '#f8fafc' } }
        }
    }
});

// Atualiza Gráfico
function updateChart(tIn, tOut) {
    const timeLabel = new Date().toLocaleTimeString();
    tempChart.data.labels.push(timeLabel);
    tempChart.data.datasets[0].data.push(tIn);
    tempChart.data.datasets[1].data.push(tOut);

    // Mantém apenas os últimos 20 pontos
    if (tempChart.data.labels.length > 20) {
        tempChart.data.labels.shift();
        tempChart.data.datasets[0].data.shift();
        tempChart.data.datasets[1].data.shift();
    }
    tempChart.update();
}

// Eventos MQTT
mqttClient.on('connect', () => {
    statusEl.textContent = "🟢 Conectado ao Broker MQTT";
    statusEl.className = "status-bar status-connected";
    mqttClient.subscribe(TOPIC_SUB);
    console.log("Inscrito em:", TOPIC_SUB);
});

mqttClient.on('error', (err) => {
    console.error('Erro MQTT:', err);
});

mqttClient.on('message', (topic, message) => {
    try {
        const data = JSON.parse(message.toString());
        
        // Atualiza Valores
        tempInEl.textContent = `${data.temp_in.toFixed(1)} °C`;
        tempOutEl.textContent = `${data.temp_out.toFixed(1)} °C`;
        pirEl.textContent = data.pir ? "🚶 Movimento Detectado" : "✅ Sem Movimento";
        portaEl.textContent = data.porta_aberta ? "🔓 Aberta" : "🔒 Fechada";
        timerEl.textContent = `${data.timer}s`;
        
        // Cores Dinâmicas
        pirEl.style.color = data.pir ? "var(--danger)" : "var(--success)";
        portaEl.style.color = data.porta_aberta ? "var(--warning)" : "var(--primary)";

        // Alerta Crítico
        const diff = Math.abs(data.temp_in - data.temp_out);
        if (data.temp_in > -10.0 || diff > 5.0) {
            alertTempEl.style.display = "block";
            tempInEl.style.color = "var(--danger)";
        } else {
            alertTempEl.style.display = "none";
            tempInEl.style.color = "var(--text-main)";
        }

        // Atualiza Gráfico
        updateChart(data.temp_in, data.temp_out);

    } catch (e) {
        console.error("Erro ao parsear JSON:", e);
    }
});

// Envia comandos MQTT
function enviarComando(cmd) {
    if (mqttClient.connected) {
        mqttClient.publish(TOPIC_PUB, cmd);
        console.log("Comando enviado:", cmd);
    } else {
        alert("Desconectado do Broker MQTT!");
    }
}