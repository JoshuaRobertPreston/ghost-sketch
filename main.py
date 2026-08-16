# main.py
import time
import machine
import uasyncio as asyncio
#import lvgl as lv
from ili9341 import Display, color565
from xpt2046 import Touch

# ili9341 display is spi1:
spi1 = machine.SPI(1, baudrate=40000000, sck=machine.Pin(14), mosi=machine.Pin(13))
display = Display(spi1, dc=machine.Pin(2), cs=machine.Pin(15), rst=machine.Pin(12)) # 240x320
display.backlight = machine.Pin(21, machine.Pin.OUT)
display.backlight.value(1) # on

#lv.init()

# constants
display.CYAN = color565(0, 255, 255)
display.PURPLE = color565(255, 0, 255)
display.WHITE = color565(255, 255, 255)
display.YELLOW = color565(255, 255, 0)
display.GREEN = color565(0, 255, 0)
display.BLACK = color565(0, 0, 0)
display.RED = color565(255, 0, 0)

# xpt2046 touch digitizer is spi2:
spi2 = machine.SPI(2, baudrate=1000000, sck=machine.Pin(25), mosi=machine.Pin(32), miso=machine.Pin(39))
touch = Touch(spi2, cs=machine.Pin(33), int_pin=machine.Pin(36))
touch.calibrate(xmin=100, xmax=1950, ymin=70, ymax=2000, width=display.height, height=display.width, orientation=0)

print(f"display is h{display.height} x w{display.width}, touch is h{touch.height} x w{touch.width}")

int_locked = False
x = 0
y = 0
def pen_down(pin):
    global x, y, int_locked
    if not int_locked:
        int_locked = True
        while machine.Pin(36).value() == 0:
            #x, y = touch.get_touch()
            #display.draw_pixel(x, display.height - y, display.RED)
            x, y = touch.raw_touch()
            x = 240*(x-100)//1850
            y = 320*(y-70)//1930
            #print(x, y)
            if 0 < x <= 240 and 0 < y <= 320:
                display.draw_pixel(x, 320 - y, display.RED)
                #time.sleep(.1)
        int_locked = False

machine.Pin(36).irq(trigger=machine.Pin.IRQ_FALLING, handler=pen_down)

print("w00t")

#try:
#    while True:
#        time.sleep(5)
#except:
#    print("EOF")

#async def main():
#    return True
#
#    while True:
#        await asyncio.sleep(5)
#
#try:
#    asyncio.run(main())
#except KeyboardInterrupt:
#    print("\n[System] Halted manually via REPL.")
