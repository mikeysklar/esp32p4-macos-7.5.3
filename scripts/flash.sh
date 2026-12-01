#!/bin/bash
# Flash a merged metro_p4 image at 0x0 over the Metro's USB-C (USB-Serial-JTAG),
# then optionally power-cycle it with uhubctl and capture the boot log.
#
#   scripts/flash.sh IMAGE [SECONDS]
#
# Settings (environment):
#   PORT       USB-C serial port (default: first Espressif USB JTAG port found)
#   UART_PORT  UART0 (GPIO37/38) via a USB serial adapter, for the log (optional)
#   HUB_LOC    uhubctl hub location, HUB_PORT its port (optional, for power-cycle)
#   PYTHON     python with esptool and pyserial (default: python3)
set -e
IMG=${1:?usage: flash.sh IMAGE [SECONDS]}
SECS=${2:-45}
PYTHON=${PYTHON:-python3}
if [ -z "$PORT" ]; then
    PORT=$(ls /dev/serial/by-id/*Espressif_USB_JTAG* /dev/cu.usbmodem* 2>/dev/null | head -1)
fi
[ -n "$PORT" ] || { echo "no USB-C port found, set PORT"; exit 1; }

"$PYTHON" -m esptool --chip esp32p4 --port "$PORT" write-flash 0x0 "$IMG"

if [ -n "$UART_PORT" ]; then
    SECS=$SECS UART_PORT=$UART_PORT HUB_LOC=$HUB_LOC HUB_PORT=${HUB_PORT:-1} \
        "$PYTHON" "$(dirname "$0")/caplog.py"
fi
