#!/usr/bin/env python3
"""Capture the Metro's UART0 log for SECS seconds, power-cycling it first if
HUB_LOC is set (uhubctl). Writes to stdout and to LOG (default m5tab_boot.log).

  UART_PORT=/dev/ttyUSB0 SECS=45 HUB_LOC=1-1 HUB_PORT=1 python3 caplog.py
"""
import os
import subprocess
import sys
import threading
import time

import serial

UART_PORT = os.environ.get("UART_PORT", "/dev/ttyUSB0")
SECS = int(os.environ.get("SECS", "45"))
HUB_LOC = os.environ.get("HUB_LOC", "")
HUB_PORT = os.environ.get("HUB_PORT", "1")
LOG = os.environ.get("LOG", "m5tab_boot.log")


def capture(out):
    s = serial.Serial(UART_PORT, 115200, timeout=0.2)
    t = time.time()
    while time.time() - t < SECS:
        d = s.read(4096)
        if d:
            text = d.decode(errors="replace")
            out.write(text)
            out.flush()
            sys.stdout.write(text)
            sys.stdout.flush()


with open(LOG, "w") as out:
    th = threading.Thread(target=capture, args=(out,))
    th.start()
    time.sleep(1)
    if HUB_LOC:
        subprocess.run(["uhubctl", "-l", HUB_LOC, "-p", HUB_PORT, "-a", "cycle", "-d", "2"],
                       capture_output=True)
    th.join()
