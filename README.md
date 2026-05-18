# Projeto Smart Cold Chain - IoT
Projeto de monitoramento e controle térmico usando Raspberry Pi Pico W, simulado no Wokwi, conectado a um Dashboard Web via MQTT.

## 🛠️ Tecnologias Utilizadas
- **Hardware/Simulação**: Wokwi (Raspberry Pi Pico W, DHT22, PIR, Servo, Buzzer, LED RGB)
- **Linguagem**: MicroPython (`main.py`, `config.py`, `wifi_connect.py`)
- **Dashboard Web**: HTML, CSS, JavaScript (MQTT.js, Chart.js)
- **Comunicação**: MQTT (Broker HiveMQ Público)

## 📁 Estrutura de Arquivos
- `/pico/` -> Arquivos para colar no Wokwi (`main.py`, `config.py`, `wifi_connect.py`, `diagram.json`).
- `index.html` -> Dashboard do projeto.
- `/src/styles/style.css` -> Estilo visual do dashboard.
- `/src/scripts/script.js` -> Lógica MQTT WebSocket e Gráficos.

## 🚀 Como Simular no Wokwi
1. Abra [Wokwi MicroPython Pico W](https://wokwi.com/projects/new/micropython-pi-pico-w).
2. Cole o conteúdo do arquivo `pico/diagram.json` na aba `diagram.json` do Wokwi.
3. Crie as abas e cole os códigos de `main.py`, `config.py` e `wifi_connect.py`.
4. Clique em **Play** (Rodar).
5. O Pico irá conectar no WiFi virtual do Wokwi e iniciar comunicação MQTT.

## 🌐 Como Usar o Dashboard
1. Abra o arquivo `index.html` em qualquer navegador (pode ser com Live Server ou 2 cliques no arquivo).
2. O dashboard irá se conectar ao broker HiveMQ público na porta WebSocket (8000).
3. Ao simular mudanças nos sensores no Wokwi, os dados vão aparecer no dashboard.
4. Utilize os botões para controlar a porta simulada no Wokwi remotamente.
