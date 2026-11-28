#!/usr/bin/env python3
"""Log the gun's serial output with timestamps until Ctrl+C (or for N seconds).

usage:
  python3 tools/gun_log.py <MAC> <logfile> [seconds]
  e.g. python3 tools/gun_log.py 80:F1:B2:61:86:C8 docs/bench_logs/gun_stall.log

- The port is found from the board's USB serial number (= its MAC), every time it is (re)opened.
  Port names like /dev/cu.usbmodem101 are reused when boards are re-plugged, so a fixed port name
  could end up reading the dongle (and steal its data from Unity). This never opens another board.
- Each line is written as "HH:MM:SS.mmm  <line>" and flushed at once.
- If the board disappears (USB unplugged / reset) it waits and reopens it.
- STALL lines are also printed to the terminal, so they are easy to spot.
"""
import os, subprocess, sys, time, tty
from datetime import datetime

mac, logpath = sys.argv[1].upper(), sys.argv[2]
seconds = float(sys.argv[3]) if len(sys.argv) > 3 else float("inf")
os.makedirs(os.path.dirname(os.path.abspath(logpath)), exist_ok=True)


def stamp():
    return datetime.now().strftime("%H:%M:%S.%f")[:-3]


def find_port(mac):
    """Return the /dev/cu.* port of the USB device whose serial number is mac, or None."""
    out = subprocess.run(["ioreg", "-r", "-c", "IOUSBHostDevice", "-l", "-w0"],
                         capture_output=True, text=True).stdout
    serial = None
    for line in out.splitlines():
        if '"USB Serial Number"' in line:
            serial = line.split("=", 1)[1].strip().strip('"').upper()
        elif '"IOCalloutDevice"' in line and serial == mac:
            return line.split("=", 1)[1].strip().strip('"')
    return None


start = time.time()
with open(logpath, "a", buffering=1) as log:
    log.write(f"{stamp()}  ---- gun_log start ({mac}) ----\n")
    fd, buf, waiting = None, b"", False
    while time.time() - start < seconds:
        if fd is None:
            port = find_port(mac)
            if port is None:
                if not waiting:
                    log.write(f"{stamp()}  ---- {mac} not connected, waiting ----\n")
                    print(f"{stamp()}  {mac} not connected, waiting...", flush=True)
                    waiting = True
                time.sleep(1)
                continue
            try:
                fd = os.open(port, os.O_RDWR | os.O_NONBLOCK)
                tty.setraw(fd)
            except OSError:
                time.sleep(1)
                continue
            waiting = False
            log.write(f"{stamp()}  ---- port opened: {port} ----\n")
            print(f"{stamp()}  opened {port}", flush=True)
        try:
            data = os.read(fd, 4096)
        except BlockingIOError:
            data = b""
        except OSError:
            log.write(f"{stamp()}  ---- port lost ----\n")
            print(f"{stamp()}  port lost", flush=True)
            os.close(fd)
            fd = None
            continue
        if data:
            buf += data
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                text = line.decode(errors="replace").rstrip()
                log.write(f"{stamp()}  {text}\n")
                if text.startswith("STALL"):
                    print(f"{stamp()}  {text}", flush=True)
        else:
            time.sleep(0.02)
