import time
from machine import I2C, Pin

i2c = I2C(0, scl=Pin(1), sda=Pin(0), freq=400_000)

ADDRS = [0x18, 0x19]
addr = None

for a in ADDRS:
    try:
        # WHO_AM_I register 0x0F should be 0x33
        if i2c.readfrom_mem(a, 0x0F, 1)[0] == 0x33:
            addr = a
            break
    except OSError:
        pass
if addr is None:
    raise RuntimeError("LIS3DH not found at 0x18/0x19. Check wiring and address pin (SA0).")

CTRL_REG1 = 0x20
CTRL_REG4 = 0x23
OUT_X_L = 0x28

# CTRL_REG1: ODR=100Hz (0b0101 << 4 = 0x50), enable X/Y/Z (0x07) => 0x57
i2c.writeto_mem(addr, CTRL_REG1, bytes([0x57]))

# CTRL_REG4: BDU=1 (bit7), HR=1 (bit3), FS=±4g (00) => 0x98
i2c.writeto_mem(addr, CTRL_REG4, bytes([0x98]))

time.sleep_ms(10)

def read_axes_g():
    # Read 6 bytes starting at OUT_X_L with auto-increment bit (set MSB of reg)
    raw = i2c.readfrom_mem(addr, OUT_X_L | 0x80, 6)
    def to_i16(lo, hi):
        v = (hi << 8) | lo
        return v - 0x10000 if v & 0x8000 else v
    x = to_i16(raw[0], raw[1]) >> 4
    y = to_i16(raw[2], raw[3]) >> 4
    z = to_i16(raw[4], raw[5]) >> 4
    return (x*0.002, y*0.002, z*0.002)

t0 = time.ticks_ms()
while True:
    ax, ay, az = read_axes_g()
    t = time.ticks_diff(time.ticks_ms(), t0)
    # CSV line to host
    acc_vector_mod = abs((ax ** 2 + ay ** 2 + az ** 2) ** 0.5)
    print(f"{t},{ax:.5f},{ay:.5f},{az:.5f},{acc_vector_mod:.5f}")
    time.sleep_ms(10)  # ~100 samples/s
