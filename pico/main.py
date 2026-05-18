# main.py — Smart Cold Chain System
# ─────────────────────────────────────────────────────────────────
# Arquivo principal. Executado automaticamente ao ligar o Pico 2W.
#
# Responsabilidades:
#   • Conectar WiFi e MQTT
#   • Ler DHT22 interno e externo
#   • Ler PIR e botão
#   • Controlar servo, buzzer, LED RGB e LCD
#   • Publicar estado via MQTT a cada 2 s
#   • Receber comandos via MQTT (subscribe)
#
# Lógica do temporizador:
#   - Botão adiciona +30s (máx 4 cliques = 120s)
#   - Servo abre quando botão pressionado
#   - Timer chega a 0 + PIR inativo → servo fecha
#   - Timer chega a 0 + PIR ativo  → +10s segurança, buzzer urgente
#   - Temperatura > -10°C → alerta crítico contínuo

import json
import machine
import utime
import dht

from config import *
from wifi_connect import conectar_wifi
from lcd_i2c import LCD
from umqtt.simple import MQTTClient

# ══════════════════════════════════════════════════════════════════
# 1. INICIALIZAÇÃO DO HARDWARE
# ══════════════════════════════════════════════════════════════════

# ── Sensores DHT22 ────────────────────────────────────────────────
dht_int = dht.DHT22(machine.Pin(PIN_DHT_INT))
dht_ext = dht.DHT22(machine.Pin(PIN_DHT_EXT))

# ── PIR ───────────────────────────────────────────────────────────
pir = machine.Pin(PIN_PIR, machine.Pin.IN)

# ── Botão (pull-up interno → LOW quando pressionado) ──────────────
botao = machine.Pin(PIN_BOTAO, machine.Pin.IN, machine.Pin.PULL_UP)

# ── Servo (PWM 50 Hz) ─────────────────────────────────────────────
servo_pwm = machine.PWM(machine.Pin(PIN_SERVO))
servo_pwm.freq(50)

def servo_mover(angulo):
    """Converte ângulo (0–180°) para duty cycle do servo."""
    # Fórmula: 1ms (0°) a 2ms (180°) dentro de um período de 20ms
    min_us = 500
    max_us = 2500
    us = min_us + (max_us - min_us) * angulo // 180
    duty = int(us * 65535 // 20000)
    servo_pwm.duty_u16(duty)

# ── Buzzer (PWM) ──────────────────────────────────────────────────
buzzer = machine.PWM(machine.Pin(PIN_BUZZER))
buzzer.freq(1000)
buzzer.duty_u16(0)   # começa desligado

def buzzer_bip(freq=1500, dur_ms=100):
    buzzer.freq(freq)
    buzzer.duty_u16(32768)
    utime.sleep_ms(dur_ms)
    buzzer.duty_u16(0)

def buzzer_continuo(freq=2000):
    buzzer.freq(freq)
    buzzer.duty_u16(32768)

def buzzer_off():
    buzzer.duty_u16(0)

# ── LED RGB (anodo comum ou catodo — ajuste conforme seu LED) ──────
# Catodo comum: HIGH = aceso
led_r = machine.Pin(PIN_LED_R, machine.Pin.OUT)
led_g = machine.Pin(PIN_LED_G, machine.Pin.OUT)
led_b = machine.Pin(PIN_LED_B, machine.Pin.OUT)

def led_cor(r, g, b):
    led_r.value(r)
    led_g.value(g)
    led_b.value(b)

# ── LCD 16x2 I2C ──────────────────────────────────────────────────
i2c = machine.I2C(0,
                  sda=machine.Pin(PIN_LCD_SDA),
                  scl=machine.Pin(PIN_LCD_SCL),
                  freq=400_000)
lcd = LCD(i2c, addr=LCD_I2C_ADDR)

# ══════════════════════════════════════════════════════════════════
# 2. ESTADO GLOBAL
# ══════════════════════════════════════════════════════════════════

estado = {
    "temp_int":   TEMP_ALVO,
    "temp_ext":   25.0,
    "umidade_int": 60.0,
    "umidade_ext": 50.0,
    "pir":        0,
    "timer":      0,
    "cliques":    0,
    "porta":      False,   # False = fechada
    "angulo":     0,
    "pir_bloq":   False,
}

_ultimo_pub   = utime.time()
_ultimo_timer = utime.time()
_ultimo_botao = utime.time()   # debounce
_bip_ts       = utime.time()
_bip_ligado   = False

# ══════════════════════════════════════════════════════════════════
# 3. FUNÇÕES AUXILIARES
# ══════════════════════════════════════════════════════════════════

def ler_sensores():
    """Tenta ler ambos os DHT22. Mantém último valor em caso de falha."""
    global estado
    try:
        dht_int.measure()
        estado["temp_int"]    = dht_int.temperature()
        estado["umidade_int"] = dht_int.humidity()
    except Exception as e:
        print(f"[DHT-INT] Falha: {e}")

    utime.sleep_ms(100)   # espera obrigatória entre leituras DHT

    try:
        dht_ext.measure()
        estado["temp_ext"]    = dht_ext.temperature()
        estado["umidade_ext"] = dht_ext.humidity()
    except Exception as e:
        print(f"[DHT-EXT] Falha: {e}")


def atualizar_pir():
    estado["pir"] = pir.value()


def verificar_botao():
    """Detecta pressionamento com debounce de 300ms."""
    global _ultimo_botao
    agora = utime.time()
    if botao.value() == 0 and (agora - _ultimo_botao) >= 1:
        _ultimo_botao = agora
        if estado["cliques"] < MAX_CLIQUES:
            estado["cliques"] += 1
            estado["timer"]   += TIMER_INCREMENTO
            estado["porta"]    = True
            estado["angulo"]   = 90
            servo_mover(90)
            print(f"[BTN] Timer += 30s  → {estado['timer']}s  (clique {estado['cliques']}/{MAX_CLIQUES})")


def contar_timer():
    """Decrementa o timer a cada segundo."""
    global _ultimo_timer
    agora = utime.time()
    if agora - _ultimo_timer >= 1:
        _ultimo_timer = agora
        if estado["timer"] > 0:
            estado["timer"] -= 1
            if estado["timer"] == 0:
                _ao_zerar_timer()


def _ao_zerar_timer():
    estado["cliques"] = 0
    if not estado["porta"]:
        return
    if estado["pir"] == 1:
        # Segurança anti-aprisionamento
        estado["timer"]    = TEMPO_EXTRA_PIR
        estado["pir_bloq"] = True
        print("[TIMER] PIR ativo! +10s de segurança.")
        buzzer_bip(2500, 200)
    else:
        # Fecha a porta
        estado["porta"]    = False
        estado["angulo"]   = 0
        estado["pir_bloq"] = False
        servo_mover(0)
        print("[TIMER] Timer zerado. Servo fechando.")


def atualizar_led():
    """LED RGB: azul=ok, verde=porta aberta, laranja=aviso, vermelho=crítico."""
    temp_critica = estado["temp_int"] > TEMP_LIMITE
    if temp_critica:
        led_cor(1, 0, 0)   # vermelho
    elif estado["pir_bloq"] and estado["pir"] == 1:
        led_cor(1, 0, 0)   # vermelho (anti-aprisionamento)
    elif estado["porta"] and estado["timer"] <= 30:
        led_cor(1, 1, 0)   # amarelo (urgência)
    elif estado["porta"]:
        led_cor(0, 1, 0)   # verde (porta aberta, tempo ok)
    else:
        led_cor(0, 0, 1)   # azul (sistema normal)


def atualizar_buzzer():
    """Buzzer progressivo ou contínuo conforme o estado."""
    global _bip_ts, _bip_ligado
    temp_critica = estado["temp_int"] > TEMP_LIMITE
    agora_ms = utime.ticks_ms()

    if temp_critica:
        buzzer_continuo(2500)
        return

    if estado["pir_bloq"] and estado["pir"] == 1:
        buzzer_continuo(3000)
        return

    buzzer_off()

    if estado["porta"] and 0 < estado["timer"] <= 30:
        # Intervalo de bip diminui conforme timer se aproxima de 0
        t = estado["timer"]
        if t <= 5:
            intervalo_ms = 200
        else:
            intervalo_ms = int(200 + (t - 5) * 800 / 25)

        if utime.ticks_diff(agora_ms, _bip_ts) >= intervalo_ms:
            _bip_ts = agora_ms
            buzzer_bip(1800, 80)


def atualizar_lcd():
    """Atualiza as duas linhas do LCD."""
    t_int = estado["temp_int"]
    t_ext = estado["temp_ext"]
    timer = estado["timer"]
    temp_critica = t_int > TEMP_LIMITE

    l1 = f"I:{t_int:+.1f} E:{t_ext:+.1f}"[:16]

    if temp_critica:
        # Alterna mensagem de alerta
        if (utime.ticks_ms() // 500) % 2 == 0:
            l2 = "ALERTA: TEMP CR!"
        else:
            l2 = "!! TEMP CRITICA !!"[:16]
    elif estado["pir_bloq"] and estado["pir"] == 1:
        l2 = "PIR: NAO FECHAR "
    elif timer > 0:
        mins = timer // 60
        secs = timer % 60
        l2 = f"Timer:{mins:02d}:{secs:02d}    "[:16]
    elif estado["porta"]:
        l2 = "Porta Aberta    "
    else:
        l2 = "Sistema Pronto  "

    lcd.escrever_duas_linhas(l1, l2)


# ══════════════════════════════════════════════════════════════════
# 4. MQTT
# ══════════════════════════════════════════════════════════════════

def montar_payload():
    return json.dumps({
        "temp_int":    round(estado["temp_int"], 1),
        "temp_ext":    round(estado["temp_ext"], 1),
        "umid_int":    round(estado["umidade_int"], 1),
        "umid_ext":    round(estado["umidade_ext"], 1),
        "pir":         estado["pir"],
        "timer":       estado["timer"],
        "cliques":     estado["cliques"],
        "porta":       estado["porta"],
        "angulo":      estado["angulo"],
        "pir_bloq":    estado["pir_bloq"],
    })


def ao_receber_cmd(topico, mensagem):
    """Callback chamado quando chega mensagem no TOPIC_SUB."""
    topico = topico.decode()
    msg    = mensagem.decode().strip().lower()
    print(f"[SUB] {topico} → {msg}")

    if msg == "abrir":
        if estado["cliques"] < MAX_CLIQUES:
            estado["cliques"] += 1
            estado["timer"]   += TIMER_INCREMENTO
            estado["porta"]    = True
            estado["angulo"]   = 90
            servo_mover(90)
            print("[CMD] Porta aberta via dashboard.")

    elif msg == "fechar":
        if estado["pir"] == 1:
            print("[CMD] Bloqueado: PIR ativo. Não é seguro fechar.")
        else:
            estado["porta"]    = False
            estado["angulo"]   = 0
            estado["timer"]    = 0
            estado["cliques"]  = 0
            estado["pir_bloq"] = False
            servo_mover(0)
            print("[CMD] Porta fechada via dashboard.")

    elif msg == "reset_timer":
        estado["timer"]   = 0
        estado["cliques"] = 0
        print("[CMD] Timer resetado via dashboard.")

    elif msg.startswith("servo:"):
        try:
            ang = int(msg.split(":")[1])
            ang = max(0, min(180, ang))
            estado["angulo"] = ang
            servo_mover(ang)
            print(f"[CMD] Servo → {ang}°")
        except:
            pass


# ══════════════════════════════════════════════════════════════════
# 5. PROGRAMA PRINCIPAL
# ══════════════════════════════════════════════════════════════════

print("=" * 50)
print(" Smart Cold Chain System — iniciando...")
print("=" * 50)

lcd.escrever_duas_linhas("Cold Chain Sys  ", "Iniciando...    ")
led_cor(0, 0, 1)
servo_mover(0)

# ── Conectar WiFi ─────────────────────────────────────────────────
if not conectar_wifi(WIFI_SSID, WIFI_PASS):
    lcd.escrever_duas_linhas("ERRO: WiFi      ", "Sem conexao!    ")
    led_cor(1, 0, 0)
    raise SystemExit("Sem WiFi. Reinicie.")

# ── Conectar MQTT ─────────────────────────────────────────────────
cliente = MQTTClient(CLIENT_ID, BROKER_IP, port=BROKER_PORT)
cliente.set_callback(ao_receber_cmd)

try:
    cliente.connect()
    cliente.subscribe(TOPIC_SUB)
    print(f"[MQTT] Conectado | pub: {TOPIC_PUB} | sub: {TOPIC_SUB}")
    lcd.escrever_duas_linhas("MQTT: Conectado ", BROKER_IP[:16])
    utime.sleep(1)
except Exception as e:
    lcd.escrever_duas_linhas("ERRO: MQTT      ", str(e)[:16])
    led_cor(1, 0, 0)
    raise SystemExit(f"MQTT falhou: {e}")

# ── Loop principal ────────────────────────────────────────────────
print("[MAIN] Loop iniciado.")
while True:
    try:
        # Verifica se chegou mensagem MQTT (não bloqueante)
        cliente.check_msg()

        # Leituras
        ler_sensores()
        atualizar_pir()
        verificar_botao()
        contar_timer()

        # Atuadores
        atualizar_led()
        atualizar_buzzer()
        atualizar_lcd()

        # Publicação periódica
        agora = utime.time()
        if agora - _ultimo_pub >= INTERVALO_PUB:
            _ultimo_pub = agora
            payload = montar_payload()
            cliente.publish(TOPIC_PUB, payload.encode())
            print(f"[PUB] {payload}")

        utime.sleep_ms(100)   # pequeno delay para estabilidade

    except OSError as e:
        print(f"[ERRO] Conexão perdida: {e}")
        buzzer_bip(500, 500)
        utime.sleep(5)
        # Tenta reconectar
        try:
            cliente.connect()
            cliente.subscribe(TOPIC_SUB)
            print("[MQTT] Reconectado.")
        except:
            print("[MQTT] Falha na reconexão.")