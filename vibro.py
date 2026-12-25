from time import sleep, sleep_ms, ticks_diff, ticks_ms
from binascii import unhexlify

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


# 8x8 Cyrillic glyphs derived from DejaVu Sans Mono; see FONT-LICENSE.txt.
CYRILLIC_FONT = unhexlify(
    "3030304848784800"  # А
    "7840407048487800"  # Б
    "7048487048487800"  # В
    "7840404040404000"  # Г
    "784848484848fc84"  # Д
    "7840407840407800"  # Е
    "5060e0e0e0505000"  # Ж
    "3048083008087000"  # З
    "4858586868684800"  # И
    "5030485868684800"  # Й
    "4850606050504800"  # К
    "7848484848488800"  # Л
    "4878787878484800"  # М
    "4848487848484800"  # Н
    "3048484848483000"  # О
    "7848484848484800"  # П
    "7048487040404000"  # Р
    "3840404040403800"  # С
    "f820202020202000"  # Т
    "88d050706060c000"  # У
    "2070a8a8a8702000"  # Ф
    "4848303030484800"  # Х
    "909090909090f808"  # Ц
    "4848484878080800"  # Ч
    "5454545454547c00"  # Ш
    "a8a8a8a8a8a8fc04"  # Щ
    "c040704848487000"  # Ъ
    "8484e4949494e400"  # Ы
    "4040407048487000"  # Ь
    "e01010f01010e000"  # Э
    "5068686868685000"  # Ю
    "7090907050509000"  # Я
    "0000700878487800"  # а
    "3840704848483000"  # б
    "0000784870487800"  # в
    "0000704040404000"  # г
    "000070505050f888"  # д
    "0000304878403800"  # е
    "000050e0e0f05000"  # ж
    "0000384830087800"  # з
    "0000485858684800"  # и
    "5070485858684800"  # й
    "0000485060504800"  # к
    "000070505050d000"  # л
    "0000484878784800"  # м
    "0000484878484800"  # н
    "0000304848483000"  # о
    "0000784848484800"  # п
    "0000704848487040"  # р
    "0000384040403800"  # с
    "0000702020202000"  # т
    "0000484830302020"  # у
    "202070a8a8a87020"  # ф
    "0000483030304800"  # х
    "0000484848487c04"  # ц
    "0000484848780800"  # ч
    "0000545454547c00"  # ш
    "0000545454547e02"  # щ
    "0000c04078487800"  # ъ
    "00008484f494f400"  # ы
    "0000404078487800"  # ь
    "0000700838087000"  # э
    "0000586464645800"  # ю
    "0000705070305000"  # я
    "5078407840407800"  # Ё
    "5000304878403800"  # ё
)


def draw_text_line(line, y):
    for column, char in enumerate(line):
        code = ord(char)
        if 0x410 <= code <= 0x44f:
            index = code - 0x410
        elif char == "Ё":
            index = 64
        elif char == "ё":
            index = 65
        else:
            oled.text(char if 32 <= code <= 126 else "?", column * 8, y)
            continue

        for row in range(8):
            bits = CYRILLIC_FONT[index * 8 + row]
            for pixel in range(8):
                if bits & (0x80 >> pixel):
                    oled.pixel(column * 8 + pixel, y + row, 1)


def wrapped_lines(text):
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split():
            if line and len(line) + len(word) + 1 > 16:
                yield line
                line = ""
            while len(word) > 16:
                yield word[:16]
                word = word[16:]
            line = line + " " + word if line else word
        yield line


def show_page(page):
    oled.fill(0)
    for row, line in enumerate(page):
        draw_text_line(line, row * 8)
    oled.show()


def read_clicks():
    # Ждём отпускания после первого нажатия.
    while button.value() == 0:
        sleep_ms(10)

    start = ticks_ms()

    # Даём 400 мс на второе нажатие.
    while ticks_diff(ticks_ms(), start) < 400:
        if button.value() == 0:
            sleep_ms(30)
            if button.value() == 0:
                while button.value() == 0:
                    sleep_ms(10)
                return 2
        sleep_ms(10)

    return 1


pages = []
page_index = 0

while True:
    if button.value() == 0:
        sleep_ms(30)

        if button.value() == 0:
            clicks_pressed = read_clicks()

            if clicks_pressed == 2:
                if pages:
                    page_index = (page_index + 1) % len(pages)
                    show_page(pages[page_index])

            else:
                try:
                    response = requests.post(
                        "http://192.168.0.245:8000",
                        data=b"",
                    )
                    try:
                        if response.status_code == 200:
                            text = response.text
                            print("Ответ:", text)

                            lines = list(wrapped_lines(text))
                            pages = [
                                lines[i:i + 8]
                                for i in range(0, len(lines), 8)
                            ]
                            page_index = 0
                            show_page(pages[page_index])

                            motor.on()
                            sleep(1)
                            motor.off()
                        else:
                            print("Ошибка сервера:", response.status_code)
                    finally:
                        response.close()
                except OSError as error:
                    print("Ошибка соединения:", error)

    sleep_ms(20)