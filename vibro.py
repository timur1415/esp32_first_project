from time import sleep, sleep_ms

import network
from machine import Pin, SoftI2C
from ssd1315 import SSD1315

import requests

SSID = "TP-Link_7130"
PASSWORD = "9258490007"

i2c = SoftI2C(scl=Pin(4), sda=Pin(5))
oled = SSD1315(128, 64, i2c)


button = Pin(26, Pin.IN)
motor = Pin(16, Pin.OUT, value=0)

clicks = 0



wlan = network.WLAN(network.STA_IF)
wlan.active(True)

if not wlan.isconnected():
    wlan.connect(SSID, PASSWORD)

    for _ in range(20):  # ждём до 10 секунд
        if wlan.isconnected():
            break
        sleep(0.5)

if wlan.isconnected():
    print("Подключено. IP:", wlan.ifconfig()[0])
else:
    raise RuntimeError("Не удалось подключиться к Wi-Fi")

while True:
    if button.value() == 0:
        sleep_ms(30)

        if button.value() == 0:
            clicks += 1
            oled.fill(0)

            try:
                response = requests.post(
                    "http://192.168.1.100:8000",
                    data=b"",
                )
                try:
                    if response.status_code == 200:
                        print("Ответ:", response.text)
                        motor.on()                        
                        sleep(1)
                        motor.off()
                        oled.text(f"output {response.text}", 0, 26)
                        oled.text(f"count output {clicks}", 0, 36)
                        oled.show()
                    else:
                        print("Ошибка сервера:", response.status_code)
                finally:
                    response.close()
            except OSError as error:
                print("Ошибка соединения:", error)

           
                

            while button.value() == 0:
                sleep_ms(10)

            sleep_ms(30)

    sleep_ms(20)