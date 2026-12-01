#!/usr/bin/env python3
"""Robot demo for Basilisk II on the Metro ESP32-P4 (System 7.5.3 disk).

Drives the Mac over the firmware's serial control protocol (CP2102 on UART0),
using MacControl from the upstream tree's tools/mac_control.py.

  M5TAB_SRC=path/to/M5Tab-Macintosh PORT=/dev/ttyUSB0 python3 mac_demo.py run
  HUB_LOC=1-1 HUB_PORT=1 python3 mac_demo.py reset   # needs uhubctl

  python3 mac_demo.py reset   # quit apps, close windows (known start state)
  python3 mac_demo.py run     # the demo itself (~90 s)

Coordinates are Mac screen pixels (640x360). Double-clicks are unreliable over
serial, so icons are opened with click + cmd-O. SimCity polls the button, so
its clicks are held presses.
"""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.environ.get("M5TAB_SRC", "M5Tab-Macintosh"), "tools"))
from mac_control import MacControl  # noqa: E402

PORT = os.environ.get("PORT", "/dev/ttyUSB0")  # UART0 (GPIO37/38) via a USB serial adapter
HUB_LOC = os.environ.get("HUB_LOC", "")         # uhubctl hub location, for reset
HUB_PORT = os.environ.get("HUB_PORT", "1")
CMD, OPT, KEY_O, KEY_W, KEY_Q, KEY_D = 0x37, 0x3A, 0x1F, 0x0D, 0x0C, 0x02

c = MacControl(PORT, reset_on_failure=False)


def say(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def chord(key, *mods):
    for m in mods:
        c.key_code(m, "down")
    c.key_code(key, "tap")
    for m in reversed(mods):
        c.key_code(m, "up")


def press(x, y, hold=0.3):
    c.move(x, y)
    time.sleep(0.15)
    c.mouse_button(0, True)
    time.sleep(hold)
    c.mouse_button(0, False)


def open_icon(x, y):
    c.click(x, y)
    time.sleep(0.4)
    chord(KEY_O, CMD)


def open_named(name):
    """Finder type-to-select in the front window, then cmd-O."""
    c.type_text(name)
    time.sleep(0.6)
    chord(KEY_O, CMD)


def glide(points, step_s=0.05):
    for x, y in points:
        c.move(x, y)
        time.sleep(step_s)


def drag_window(x0, y0, x1, y1, steps=25):
    c.move(x0, y0)
    c.mouse_button(0, True)
    glide([(round(x0 + (x1 - x0) * i / steps), round(y0 + (y1 - y0) * i / steps))
           for i in range(1, steps + 1)])
    c.mouse_button(0, False)


def reset():
    """Power-cycle the Metro (uhubctl, HUB_LOC/HUB_PORT) and wait for a clean desktop.
    Clicking through app quit/save dialogs blind proved unreliable."""
    global c
    import subprocess
    say("reset: power-cycle Metro")
    c.close()
    subprocess.run(["uhubctl", "-l", HUB_LOC, "-p", HUB_PORT, "-a", "cycle"],
                   check=True, stdout=subprocess.DEVNULL)
    time.sleep(8)
    c = MacControl(PORT, reset_on_failure=False)
    for _ in range(60):
        try:
            if c.boot_status().get("phase") == "emulator":
                break
        except Exception:
            pass
        time.sleep(2)
    time.sleep(45)               # System 7.5 boot to Finder
    c.click(320, 330)
    time.sleep(0.5)
    chord(KEY_W, CMD, OPT)       # close all Finder windows
    time.sleep(1.5)
    c.move(320, 200)
    say("reset done")


def run():
    say("desktop")
    c.move(320, 200)
    time.sleep(3)

    say("About This Macintosh")
    glide([(320 - i * 30, 200 - i * 19) for i in range(1, 11)])
    c.move(18, 9)
    c.mouse_button(0, True)
    time.sleep(0.8)
    glide([(20, 9 + i * 3) for i in range(1, 7)])    # straight down into the menu
    glide([(20 + i * 7, 27) for i in range(1, 11)])  # then across the item
    c.move(90, 27)               # settle on "About This Macintosh..."
    time.sleep(0.8)
    c.mouse_button(0, False)
    time.sleep(6)
    chord(KEY_W, CMD)
    time.sleep(1)

    say("open hard disk and Games")
    glide([(400 + i * 20, 60 + i * 10) for i in range(1, 10)])
    open_icon(599, 157)          # startup disk icon (top right of the desktop)
    time.sleep(2.5)
    open_named("Games")
    time.sleep(4)

    say("launch SimCity Classic")
    open_named("SimCity")        # folder
    time.sleep(3)
    open_named("Sim City Classic")  # app (note the space; "SimCity Classic Media Doc" is a different file)
    time.sleep(30)               # Maxis splash ~15 s, title screen ~30 s at 6 MIPS
    say("Select Scenario: San Francisco 1906")
    press(445, 135)
    time.sleep(4)
    press(392, 217)
    time.sleep(24)               # scenario load ~20 s
    press(318, 263)              # [Click to Continue]
    time.sleep(2)
    press(318, 263)              # again in case the first landed mid-load
    say("city running")
    for _ in range(4):           # SimCity pops up news boxes (Metropolis, Crime Alert)
        time.sleep(4)
        press(318, 263)
    say("done")


if __name__ == "__main__":
    {"reset": reset, "run": run}[sys.argv[1] if len(sys.argv) > 1 else "run"]()
