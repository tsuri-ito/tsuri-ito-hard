#!/usr/bin/env python3
"""Record BenchTest output for N seconds and print a PASS/FAIL summary.

usage:
  python3 tools/bench_log.py <port> <seconds> <label> [command ...]
  e.g. python3 tools/bench_log.py /dev/cu.usbmodem101 60 step2_imu
       python3 tools/bench_log.py /dev/cu.usbmodem101 60 step2_radio_off r     (sends 'r' first)

The full log is saved to docs/bench_logs/<label>.log
PASS when: no re-boot, no gap in output (USB stayed connected), I2C 100% OK (only if expect_i2c).
"""
import os, re, sys, time, termios, tty

port, seconds, label = sys.argv[1], int(sys.argv[2]), sys.argv[3]
cmds = sys.argv[4:]
outdir = os.path.join(os.path.dirname(__file__), "..", "docs", "bench_logs")
os.makedirs(outdir, exist_ok=True)
logpath = os.path.join(outdir, label + ".log")

fd = os.open(port, os.O_RDWR | os.O_NONBLOCK)
tty.setraw(fd)
for c in cmds:
    time.sleep(0.3)
    os.write(fd, c.encode())

buf, line, lines = b"", b"", []
start = last_rx = time.time()
max_gap, port_lost = 0.0, False
while time.time() - start < seconds:
    try:
        data = os.read(fd, 4096)
    except BlockingIOError:
        data = b""
    except OSError:
        port_lost = True
        break
    now = time.time()
    if data:
        max_gap = max(max_gap, now - last_rx)
        last_rx = now
        buf += data
        while b"\n" in buf:
            l, buf = buf.split(b"\n", 1)
            lines.append((now - start, l.decode(errors="replace").strip()))
    time.sleep(0.02)
max_gap = max(max_gap, time.time() - last_rx)

with open(logpath, "w") as f:
    for t, l in lines:
        f.write(f"{t:7.2f} {l}\n")

stats = [l for _, l in lines if l.startswith("STAT")]
boots = [l for _, l in lines if l.startswith("BOOT")]
ok = sum(int(m.group(1)) for l in stats for m in [re.search(r"i2c_ok=(\d+)", l)] if m)
ng = sum(int(m.group(1)) for l in stats for m in [re.search(r"i2c_ng=(\d+)", l)] if m)
ng_secs = sum(1 for l in stats if not re.search(r"i2c_ng=0\b", l))
resets = sorted({m.group(1) for l in stats + boots for m in [re.search(r"reset=(\w+)", l)] if m})
btn = sorted({m.group(1) for l in stats for m in [re.search(r"btn=(\d\d)", l)] if m})

print(f"=== {label}  ({seconds}s, {port})")
print(f"STAT lines      : {len(stats)} (expected about {seconds})")
print(f"re-boots seen   : {len(boots)}   reset reason(s): {', '.join(resets) or '-'}")
print(f"max output gap  : {max_gap:.1f}s   port lost: {port_lost}")
print(f"I2C ok / ng     : {ok} / {ng}   seconds with any ng: {ng_secs}")
print(f"buttons seen    : {', '.join(btn) or '-'}   (10 = trigger, 01 = calib)")
healthy = (not port_lost) and len(boots) == 0 and max_gap < 2.5 and len(stats) >= seconds - 3
print("power/USB       :", "PASS" if healthy else "FAIL")
print("I2C (GY-521)    :", "PASS" if ok > 0 and ng == 0 else ("NOT CONNECTED" if ok == 0 else "FAIL (drops)"))
print(f"log saved       : {os.path.normpath(logpath)}")
