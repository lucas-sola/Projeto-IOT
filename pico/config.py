# config.py — Configurações do projeto Smart Cold Chain
# ─────────────────────────────────────────────────────────────────

# ── WiFi ──────────────────────────────────────────────────────────
WIFI_SSID = "Wokwi-GUEST"
WIFI_PASS = ""

# ── Broker MQTT ───────────────────────────────────────────────────
BROKER_IP   = "broker.hivemq.com" # Usando HiveMQ público para Wokwi
BROKER_PORT = 1883

# ── Identificação ─────────────────────────────────────────────────
MEU_NOME  = "LucasSola"
CLIENT_ID = "pico_lucassola_wokwi_123"

# ── Tópicos MQTT ──────────────────────────────────────────────────
TOPIC_PUB = "senai/lucassola/dados"
TOPIC_SUB = "senai/lucassola/cmd"

# ── Pinos GPIO (Conforme Solicitado) ──────────────────────────────
PIN_DHT_INT = 15
PIN_DHT_EXT = 14
PIN_PIR     = 16
PIN_BOTAO   = 17
PIN_SERVO   = 18
PIN_BUZZER  = 19
PIN_LED_R   = 20
PIN_LED_G   = 21
PIN_LED_B   = 22
PIN_SDA     = 0
PIN_SCL     = 1

# ── Configurações de Lógica ───────────────────────────────────────
TEMP_LIMITE = -10.0
TEMP_ALVO = -18.0
