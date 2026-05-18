# config.py — Configurações do projeto Smart Cold Chain
# ─────────────────────────────────────────────────────────────────
# Arquivo central de configurações.
# Altere APENAS aqui quando precisar mudar rede, broker ou pinos.

# ── WiFi ──────────────────────────────────────────────────────────
WIFI_SSID = "WIFI_IOT"
WIFI_PASS = "Ac1ce2ss5@IOT"

# ── Broker MQTT ───────────────────────────────────────────────────
BROKER_IP   = "10.132.112.5"
BROKER_PORT = 1883

# ── Identificação do dispositivo ──────────────────────────────────
MEU_NOME  = "LucasSola"
CLIENT_ID = f"pico_{MEU_NOME.lower()}"   # pico_lucassola

# ── Tópicos MQTT ──────────────────────────────────────────────────
TOPIC_PUB = f"senai/{MEU_NOME.lower()}/dados"   # publica sensores
TOPIC_SUB = f"senai/{MEU_NOME.lower()}/cmd"     # recebe comandos

# ── Pinos de Hardware ─────────────────────────────────────────────
PIN_DHT_INT  = 15    # DHT22 Interno  (câmara fria)
PIN_DHT_EXT  = 14    # DHT22 Externo  (ambiente)
PIN_PIR      = 16    # HC-SR501 PIR
PIN_BOTAO    = 17    # Botão timer    (pull-up interno)
PIN_SERVO    = 18    # Servo Motor    (PWM)
PIN_BUZZER   = 19    # Buzzer ativo
PIN_LED_R    = 20    # LED RGB — Vermelho
PIN_LED_G    = 21    # LED RGB — Verde
PIN_LED_B    = 22    # LED RGB — Azul
PIN_LCD_SDA  = 0     # I2C SDA (LCD 16x2)
PIN_LCD_SCL  = 1     # I2C SCL (LCD 16x2)

# ── Parâmetros do Sistema ─────────────────────────────────────────
TEMP_ALVO        = -18.0   # Temperatura ideal (°C)
TEMP_LIMITE      = -10.0   # Acima disso → alerta crítico
TIMER_INCREMENTO = 30      # Segundos por clique do botão
MAX_CLIQUES      = 4       # Máximo de incrementos (= 120s)
TEMPO_EXTRA_PIR  = 10      # Segundos extras se PIR ativo no timeout
INTERVALO_PUB    = 2       # Publicar MQTT a cada N segundos
LCD_I2C_ADDR     = 0x27    # Endereço I2C do módulo LCD (padrão PCF8574)