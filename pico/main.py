import time
import json
import dht
from machine import Pin, PWM, I2C
from config import *
from wifi_connect import conectar_wifi
from umqtt.simple import MQTTClient
from machine_i2c_lcd import I2cLcd

# ================= Configuração de Hardware =================
# Sensores
dht_int = dht.DHT22(Pin(PIN_DHT_INT))
dht_ext = dht.DHT22(Pin(PIN_DHT_EXT))
pir = Pin(PIN_PIR, Pin.IN)
botao = Pin(PIN_BOTAO, Pin.IN, Pin.PULL_UP)

# Atuadores
servo = PWM(Pin(PIN_SERVO))
servo.freq(50)

buzzer = PWM(Pin(PIN_BUZZER))
buzzer.duty_u16(0)

led_r = Pin(PIN_LED_R, Pin.OUT)
led_g = Pin(PIN_LED_G, Pin.OUT)
led_b = Pin(PIN_LED_B, Pin.OUT)

# Configuração do LCD
import time
time.sleep(1) # Tempo para os dispositivos ligarem no simulador
try:
    i2c = I2C(0, sda=Pin(PIN_SDA), scl=Pin(PIN_SCL), freq=400000)
    print("Dispositivos I2C encontrados:", i2c.scan())
    lcd = I2cLcd(i2c, 0x27, 2, 16)
    lcd.clear()
    lcd.putstr("Iniciando...")
    print("LCD Inicializado com sucesso!")
except Exception as e:
    print("Erro LCD:", e)
    lcd = None

# ================= Variáveis de Estado =================
timer_val = 0
porta_aberta = False
ultimo_publish = 0
ultimo_clique = 0

def set_servo(angulo):
    # Converte ângulo (0-180) para duty cycle do servo (Pico)
    # 0 grau = ~1.0ms, 180 graus = ~2.0ms -> adaptado para duty_u16
    min_duty = 1638  # ~1ms
    max_duty = 8192  # ~2ms
    duty = int(min_duty + (angulo / 180.0) * (max_duty - min_duty))
    servo.duty_u16(duty)

def cor_led(r, g, b):
    led_r.value(r)
    led_g.value(g)
    led_b.value(b)

def callback_mqtt(topic, msg):
    global timer_val, porta_aberta
    cmd = msg.decode('utf-8')
    print(f"[MQTT] Comando recebido: {cmd}")
    if cmd == "ABRIR":
        porta_aberta = True
        timer_val = 60
    elif cmd == "FECHAR":
        timer_val = 0
    elif cmd == "RESET_TIMER":
        timer_val = 0

# ================= Setup de Conexão =================
if not conectar_wifi(WIFI_SSID, WIFI_PASS):
    print("Falha no WiFi. Travando execução.")
    while True: time.sleep(1)

print("Conectando ao broker MQTT...")
client = MQTTClient(CLIENT_ID, BROKER_IP, port=BROKER_PORT)
client.set_callback(callback_mqtt)
try:
    client.connect()
    client.subscribe(TOPIC_SUB)
    print(f"Inscrito no tópico: {TOPIC_SUB}")
except Exception as e:
    print(f"Erro no MQTT: {e}")

# Iniciar com porta fechada
set_servo(0)
cor_led(0, 0, 1) # Azul = Pronto

# ================= Loop Principal =================
while True:
    try:
        client.check_msg() # Checa comandos MQTT
    except Exception as e:
        print(e)
    
    agora = time.ticks_ms()
    
    # 1. Leitura do Botão
    if botao.value() == 0 and time.ticks_diff(agora, ultimo_clique) > 300: # Debounce 300ms
        timer_val += 30
        if timer_val > 180: timer_val = 180
        porta_aberta = True
        ultimo_clique = agora
        print(f"Botão pressionado! Timer: {timer_val}s")

    # 2. Leitura do PIR
    movimento = pir.value()
    if movimento == 1 and porta_aberta:
        # Se tem movimento e a porta tá aberta, segura o timer em pelo menos 10s
        if timer_val < 10:
            timer_val = 10
            
    # 3. Lógica do Timer (Decrementar a cada ~1s, simplificado)
    # (Para melhor precisão usar ticks_ms, mas o sleep do loop lida com a aproximação)
    if timer_val > 0:
        porta_aberta = True
        set_servo(90) # Abre porta
        
        # Alerta visual e sonoro progressivo
        if timer_val <= 10:
            cor_led(1, 0, 0) # Vermelho (Fechando!)
            buzzer.freq(1000)
            buzzer.duty_u16(32768 if timer_val % 2 == 0 else 0) # Bipa
        elif timer_val <= 30:
            cor_led(1, 1, 0) # Amarelo/Laranja (Atenção)
            buzzer.duty_u16(0)
        else:
            cor_led(0, 1, 0) # Verde (Tranquilo)
            buzzer.duty_u16(0)
            
    else:
        # Timer zerou
        if movimento == 0:
            porta_aberta = False
            set_servo(0) # Fecha porta
            cor_led(0, 0, 1) # Azul (Pronto)
        buzzer.duty_u16(0)

    # 4. Publicação MQTT a cada 2 segundos
    if time.ticks_diff(agora, ultimo_publish) >= 2000:
        try:
            dht_int.measure()
            dht_ext.measure()
            t_in = dht_int.temperature()
            t_out = dht_ext.temperature()
            if lcd:
                lcd.clear()
                lcd.putstr(f"In:{t_in} Out:{t_out}")
        except Exception as e:
            print("Erro DHT:", e)
            t_in, t_out = 0.0, 0.0
            if lcd:
                lcd.clear()
                lcd.putstr("Erro Sensor DHT")

        # Alerta Crítico (Temp Interna alta)
        dif = abs(t_in - t_out)
        if t_in > TEMP_LIMITE or dif > 5.0:
            cor_led(1, 0, 0)
            buzzer.freq(2000)
            buzzer.duty_u16(32768) # Apito contínuo
        
        payload = json.dumps({
            "temp_in": t_in,
            "temp_out": t_out,
            "pir": movimento,
            "timer": timer_val,
            "porta_aberta": porta_aberta
        })
        
        try:
            client.publish(TOPIC_PUB, payload)
            print(f"Publicado: {payload}")
        except Exception as e:
            print("Erro no publish:", e)
            
        # Diminui o timer a cada 2s de forma ajustada
        if timer_val > 0:
            timer_val -= 2
            if timer_val < 0: timer_val = 0
            
        ultimo_publish = agora

    time.sleep(0.1) # Pausa curta do loop
