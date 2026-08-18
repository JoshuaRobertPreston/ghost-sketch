# main.py
import time
import machine
import network
import espnow
import uasyncio as asyncio
#import lvgl as lv
from ili9341 import Display, color565
from xpt2046 import Touch
import struct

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
display.BLUE = color565(0, 0, 255)

# xpt2046 touch digitizer is spi2:
spi2 = machine.SPI(2, baudrate=1000000, sck=machine.Pin(25), mosi=machine.Pin(32), miso=machine.Pin(39))
touch = Touch(spi2, cs=machine.Pin(33), int_pin=machine.Pin(36))
touch.calibrate(xmin=100, xmax=1950, ymin=70, ymax=2000, width=display.height, height=display.width, orientation=0)

print(f"display is h{display.height} x w{display.width}, touch is h{touch.height} x w{touch.width}")

to_send = []

pen_locked = False
def pen_down(pin):
    global pen_locked, to_send
    if not pen_locked:
        pen_locked = True
        while machine.Pin(36).value() == 0:
            #x, y = touch.get_touch()
            #display.draw_pixel(x, display.height - y, display.RED)
            x, y = touch.raw_touch()
            x = 240*(x-100)//1850
            y = 320 - ( 320*(y-70)//1930 ) # invert y axis
            #print(x, y)
            if 0 < x <= 240 and 0 < y <= 320:
                display.draw_pixel(x, y, display.RED)
                to_send.append((x,y))
                #time.sleep(.1)
        pen_locked = False

machine.Pin(36).irq(trigger=machine.Pin.IRQ_FALLING, handler=pen_down)

# esp-now wlan
wlan=network.WLAN(network.WLAN.IF_STA)
wlan.active(True)
wlan.disconnect()
wlan.config(channel=6, protocol=network.WLAN.PROTOCOL_LR)
e=espnow.ESPNow()
e.config(rate=espnow.RATE_LORA_250K)
e.active(True)
broadcast=b'\xff\xff\xff\xff\xff\xff'
e.add_peer(broadcast)

packet_label = "ghost-sketch".encode()
send_locked = False
timer = machine.Timer(1)
send_pause = False
def send_cb(timer):
    global send_locked, to_send, packet_label, send_pause
    msg = bytearray(espnow.MAX_DATA_LEN)

    if recv_locked:
        # do not interrupt, adjust timer by 100ms
        send_pause = True
        timer.init(machine.Timer.ONESHOT, pediod=100, callback=send_cb)
        return False

    if send_pause:
        timer.init(period=500, mode=machine.Timer.PERIODIC, callback=send_cb)


    if not send_locked:
        send_locked = True

        while len(to_send) > 0:

            # add the label to the msg so reciver can ignore unrelated broadcast messages
            if msg.find(b'\x00\x00') == 0:
                i = len(packet_label)
                msg[0:i] = packet_label

            while len(to_send) > 0 and 1 < i < espnow.MAX_DATA_LEN - 6:
                x, y = to_send.pop(0)
                msg[i:i+2] = x.to_bytes(2)
                msg[i+2:i+4] = y.to_bytes(2)
                i+=4

            # send packet:
            e.send(broadcast,msg[0:msg.find(b'\x00\x00')])
            print(f"sent packet {msg.find(b'\x00\x00')} long: {msg[0:20]}")
            msg[0:] = bytes(len(msg)) # zero out old data

        send_locked = False

# send every half a second (if new data)
timer.init(period=500, mode=machine.Timer.PERIODIC, callback=send_cb)

recv_locked = False
def recv_cb(e):
    global recv_locked, packet_label
    if not recv_locked:
        recv_locked = True
        while True:  # Read out all messages waiting in the buffer
            mac, msg = e.irecv(0)  # Don't wait if no messages left
            if mac is None:
                break

            i = len(packet_label)
            if msg[0:i] == packet_label:
                while i <= len(msg) - 4:
                    x = int.from_bytes(msg[i:i+2])
                    y = int.from_bytes(msg[i+2:i+4])
                    i+=4
                    #asyncio.create_task(
                    display.draw_pixel(x, y, display.BLUE)
            else:
                print(f"dodgey packet: {msg[0:20]}")

        recv_locked = False

# receive on interrupt
e.irq(recv_cb)


print("w00t")
