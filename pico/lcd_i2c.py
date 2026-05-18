# lcd_i2c.py — Driver LCD 16x2 via I2C (PCF8574)
# ─────────────────────────────────────────────────────────────────
# Driver leve para MicroPython. Compatível com módulos PCF8574.
# Uso:
#   from machine import I2C, Pin
#   from lcd_i2c import LCD
#   i2c = I2C(0, sda=Pin(0), scl=Pin(1), freq=400000)
#   lcd = LCD(i2c, addr=0x27)
#   lcd.escrever("Linha 1", 0)
#   lcd.escrever("Linha 2", 1)

from utime import sleep_ms

# Bits do PCF8574 → pinos do HD44780
RS  = 0x01
EN  = 0x04
BL  = 0x08   # Backlight

def _nibble(i2c, addr, data, ctrl):
    byte = (data & 0xF0) | ctrl | BL
    i2c.writeto(addr, bytes([byte | EN]))
    sleep_ms(1)
    i2c.writeto(addr, bytes([byte & ~EN]))
    sleep_ms(1)

def _enviar(i2c, addr, data, modo):
    _nibble(i2c, addr, data,        modo)
    _nibble(i2c, addr, data << 4,   modo)

class LCD:
    def __init__(self, i2c, addr=0x27, cols=16, rows=2):
        self.i2c   = i2c
        self.addr  = addr
        self.cols  = cols
        self.rows  = rows
        self._init()

    def _init(self):
        sleep_ms(50)
        for _ in range(3):
            _nibble(self.i2c, self.addr, 0x30, 0)
            sleep_ms(5)
        _nibble(self.i2c, self.addr, 0x20, 0)  # modo 4-bits
        sleep_ms(1)
        self._cmd(0x28)  # 2 linhas, 5x8
        self._cmd(0x0C)  # display on, cursor off
        self._cmd(0x06)  # incrementa cursor
        self.limpar()

    def _cmd(self, v):
        _enviar(self.i2c, self.addr, v, 0)

    def _char(self, v):
        _enviar(self.i2c, self.addr, v, RS)

    def limpar(self):
        self._cmd(0x01)
        sleep_ms(2)

    def cursor(self, col, linha):
        offsets = [0x00, 0x40]
        self._cmd(0x80 | (offsets[linha] + col))

    def escrever(self, texto, linha=0, col=0):
        self.cursor(col, linha)
        for ch in texto[:self.cols]:
            self._char(ord(ch))

    def escrever_duas_linhas(self, l1, l2):
        self.limpar()
        self.escrever(l1[:self.cols].ljust(self.cols), 0)
        self.escrever(l2[:self.cols].ljust(self.cols), 1)