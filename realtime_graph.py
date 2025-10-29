import serial
from collections import deque
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

PORT = "/dev/ttyACM0"
BAUD = 115200

ser = serial.Serial(PORT, BAUD, timeout=0.1)

def read_samples():
    max_lines = 10
    out = []
    for _ in range(max_lines):
        raw = ser.readline()
        if not raw:
            break
        line = raw.decode(errors="ignore").strip()
        if not line:
            continue
        parts = line.split(",")
        if len(parts) != 4:
            continue
        try:
            t_ms = int(parts[0])
            ax = float(parts[1]); ay = float(parts[2]); az = float(parts[3])
            out.append((t_ms, ax, ay, az))
        except ValueError:
            continue
    return out

# Buffer

WINDOW_SEC = 10
SAMPLE_HZ_EST = 100
CAP = int(WINDOW_SEC * SAMPLE_HZ_EST * 1.5)

t_s = deque(maxlen=CAP)
ax_b = deque(maxlen=CAP)
ay_b = deque(maxlen=CAP)
az_b = deque(maxlen=CAP)

t0 = None
def push(t_ms, ax, ay, az):
    global t0
    if t0 is None:
        t0 = t_ms
    t = (t_ms - t0) / 1000
    t_s.append(t); ax_b.append(ax); ay_b.append(ay); az_b.append(az)

# Graph
fig, axs = plt.subplots(3, 1, sharex=True, figsize=(10, 7))
ax_x, ax_y, ax_z = axs

for a in axs: a.grid(True)
ax_x.set_ylabel("ax [g]")
ax_y.set_ylabel("ay [g]")
ax_z.set_ylabel("az [g]")
ax_z.set_xlabel("time [s]")

line_x, = ax_x.plot([], [], lw=1.0)
line_y, = ax_y.plot([], [], lw=1.0)
line_z, = ax_z.plot([], [], lw=1.0)

def update(_frame):
    for t_ms, ax, ay, az in read_samples():
        push(t_ms, ax, ay, az)

    if not t_s:
        return line_x, line_y, line_z

    # visible x window
    xmax = t_s[-1]
    xmin = max(0.0, xmax - WINDOW_SEC)
    ax_z.set_xlim(xmin, xmin + WINDOW_SEC)

    # update data
    line_x.set_data(t_s, ax_b)
    line_y.set_data(t_s, ay_b)
    line_z.set_data(t_s, az_b)

    # autoscale y for each axis with padding

    for axis, buf in ((ax_x, ax_b), (ax_y, ay_b), (ax_z, az_b)): # Assign axis and buf variables for each axis and the corresponding buffer

        # Checks if buffer is empty, if it is 
        if buf:
            lo = min(buf); hi = max(buf)
            if lo == hi:
                lo -= 0.05; hi += 0.05
            pad = 0.1 * max(abs(lo), abs(hi), 1.0)
            axis.set_ylim(lo - pad, hi + pad)

    return line_x, line_y, line_z

ani = FuncAnimation(fig, update, interval=1, blit=False)
plt.tight_layout()
plt.show()

try:
    plt.show()
finally:
    ser.close()
