import network
import time

def conectar_wifi(ssid, password):
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        print("Conectando ao WiFi...")
        wlan.connect(ssid, password)
        timeout = 10
        while not wlan.isconnected() and timeout > 0:
            timeout -= 1
            time.sleep(1)
            
    if wlan.isconnected():
        print("WiFi Conectado! IP:", wlan.ifconfig()[0])
        return True
    else:
        print("Falha na conexão WiFi")
        return False
