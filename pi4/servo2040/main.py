"""À copier sur la Servo 2040 sous le MicroPython de Pimoroni."""
import sys
import select
import time
from servo import Calibration, ServoCluster

calibration = Calibration()
calibration.apply_two_pairs(500, 2500, -90, 90)
cluster = ServoCluster(0, 0, list(range(18)), calibration=calibration)
channels = (12, 0, 2, 4, 6, 8, 10, 16, 14)
cluster.disable_all()
poll = select.poll()
poll.register(sys.stdin, select.POLLIN)
line = ""
deadline = None
while True:
    if deadline is not None and time.ticks_diff(time.ticks_ms(), deadline) >= 0:
        cluster.disable_all()
        deadline = None
    if not poll.poll(10):
        continue
    ch = sys.stdin.read(1)
    if ch != "\n":
        if ch != "\r": line = (line + ch)[:96]
        continue
    parts = line.split()
    line = ""
    if parts == ["ID"]:
        print("REACHY-9/1")
    elif parts == ["OFF"]:
        cluster.disable_all()
        deadline = None
        print("OK")
    elif len(parts) == 10 and parts[0] == "P" and all(p.isdigit() for p in parts[1:]):
        widths = [int(p) for p in parts[1:]]
        if all(500 <= p <= 2500 for p in widths):
            for i, (channel, width) in enumerate(zip(channels, widths)):
                cluster.pulse(channel, width, i == 8)
            deadline = time.ticks_add(time.ticks_ms(), 1200)
            print("OK")
        else:
            print("ERR")
    else:
        print("ERR")
