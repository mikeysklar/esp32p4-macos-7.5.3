# Color Mac on the Adafruit Metro ESP32-P4

Patches and setup to run System 7.5.3 in color on an Adafruit Metro ESP32-P4 with a Raspberry Pi Touch Display 2. The patches apply to [amcchord/M5Tab-Macintosh](https://github.com/amcchord/M5Tab-Macintosh) v5.5, which runs Basilisk II on the ESP32-P4. This repo holds only the Metro changes, not the emulator source.

## Hardware

- Adafruit Metro ESP32-P4 (tested: chip rev v0.1, 16 MB PSRAM, 360 MHz)
- Raspberry Pi Touch Display 2: 7", 720x1280, MIPI DSI, ILI9881C. Mac screen is 640x360, doubled to 1280x720.
- USB 2.0 hub in the Metro's USB-A host port, with a USB keyboard and mouse
- MAX98357A I2S amp and a speaker:

  | MAX98357A | Metro |
  |---|---|
  | BCLK | A0 (GPIO49) |
  | LRC / WS | A1 (GPIO50) |
  | DIN | A2 (GPIO51) |
  | Vin | 3V |
  | GND | GND |

- microSD card, FAT32 (not exFAT)
- Optional: USB serial adapter on UART0 (GPIO37/38) for the log and `scripts/mac_demo.py`

## Status

| Feature | Status |
|---|---|
| Display | works |
| Touch | works |
| Audio (MAX98357A) | works |
| USB keyboard through hub | works |
| USB mouse through hub | works |
| System 7.5.3 boots to Finder | works |
| Mac RAM | 6 MB |
| Window drags | about 20 FPS |
| CPU speed | about 6 MIPS |
| Wi-Fi | untested |
| Mac OS 8.1 | does not fit in 6 MB RAM |

## Emulated Mac

A 68040 color Mac:

| | |
|---|---|
| Emulator | Basilisk II (UAE 68k core) |
| CPU | 68040 with FPU |
| ROM | Quadra 650 |
| Reported model | Quadra 900 (model id 14) |
| System | System 7.5.3 |
| RAM | 6 MB (limited by the 16 MB PSRAM) |
| Video | 640x360, up to 256 colors (8-bit) |
| Audio | 22050 Hz, 16-bit stereo |

## Build

Needs git, PlatformIO Core and Python 3.

```sh
git clone https://github.com/amcchord/M5Tab-Macintosh.git
cd M5Tab-Macintosh
git checkout 2a1b7a870cf04d1f1dfd3acfcfc543c512b783d0   # tag v5.5
git am --keep-cr ../esp32p4-macos-7.5.3/patches/*.patch
pio run -e metro_p4
# output: release/M5Tab-Macintosh-Metro-P4-PiTouch2.bin (merged image)
```

- `--keep-cr` is needed: two upstream BSP files use CRLF line endings. `git apply patches/*.patch` also works.
- Optional louder start volume (80% instead of 20%): `git am ../esp32p4-macos-7.5.3/patches/optional/*.patch`
- Default build is interpreter only.
- AOT (optional, faster): generate `src/basilisk/aot/aot_rom_generated.cpp` from your own ROM with `tools/aot` (see `tools/aot/README.md` upstream), then rebuild. It is derived from the ROM, so it is not shipped.

## Flash

```sh
python -m esptool --chip esp32p4 --port PORT write-flash 0x0 release/M5Tab-Macintosh-Metro-P4-PiTouch2.bin
```

- Use the Metro's USB-C port. It stays on USB-Serial-JTAG, so no BOOT button is needed.
- Or: `PORT=... UART_PORT=... scripts/flash.sh release/M5Tab-Macintosh-Metro-P4-PiTouch2.bin` (flashes, then logs UART0; set `HUB_LOC`/`HUB_PORT` to power-cycle with uhubctl).

## SD card

1. Format the card FAT32.
2. Copy to the card root:

   | File | What |
   |---|---|
   | `Q650.ROM` | Quadra 650 ROM (1 MB) |
   | `Macintosh7.dsk` | System 7.5.3 hard disk image |
   | `System753.iso` | System 7.5.3 install CD (optional) |
   | `basilisk_settings.txt` | settings, below |

3. `basilisk_settings.txt`:

   ```
   disk=/Macintosh7.dsk
   cdrom=
   ramsize=16
   skip_gui=no
   ```

   `ramsize` is clamped to what fits (6 MB on the Metro).
4. Insert the card, plug in the hub, keyboard and mouse, power on.
5. Basilisk II creates `BasiliskII_XPRAM` on first boot.
6. Tap the Happy Mac splash during startup to change disk, RAM or rotation.

## Where to get images

This repo never includes Apple ROMs or disk images.

- ROM and System 7.5.3 disk image: see the SD card section of the [M5Tab-Macintosh README](https://github.com/amcchord/M5Tab-Macintosh/tree/v5.5#sd-card-setup) and [Using your own images](https://github.com/amcchord/M5Tab-Macintosh/blob/v5.5/USER_GUIDE.md#macintosh-media).
- [M5Tab-Macintosh v5.5 release](https://github.com/amcchord/M5Tab-Macintosh/releases/tag/v5.5)
- [Basilisk II](https://basilisk.cebix.net/) ([source](https://github.com/cebix/macemu))

## What the patches change

`patches/0001` vendors libraries:

- `lib/esp_lcd_ili9881c`: Espressif ILI9881C panel driver (Apache-2.0)
- `lib/tinyusb_host`: TinyUSB host stack with the DoPing fix from tinyusb#4621 (MIT). This makes the patch about 4.5 MB.

`patches/0002` adds the board, all behind `BOARD_METRO_P4` on top of the Waveshare P4 backend:

- Board: `metro_p4` env in `platformio.ini`, `sdkconfig.metro`, `idf_component_metro.yml`, `src/board/board_config.h`
- Display: Pi Touch Display 2 in the BSP, 2 DSI lanes at 1 Gbps, init and timings from the Raspberry Pi Linux driver, display MCU at I2C 0x45 for power, reset and backlight
- Display and touch sizes from the BSP instead of fixed 800x1280
- I2C on GPIO32/33 (GT911 touch and display MCU)
- Mac RAM: `AllocateRAM` steps down in 2 MB steps to a 4 MB floor, ends at 6 MB
- Audio: plain I2S to a MAX98357A on GPIO49/50/51, no codec, no MCLK, software volume
- USB host: TinyUSB DWC2 high-speed controller, UTMI PHY, rhport 1, split transactions through the hub. ESP-IDF 5.5 `usb_host` has no transaction translator support, so it rejects full and low speed devices behind a USB 2.0 hub. USB-A VBUS on GPIO14.
- HID: boot protocol keyboard and mouse reports feed the Mac input queue (`src/basilisk/input_esp32.cpp`)
- SD: SDMMC slot 0, LDO4 held at 3.3 V
- Wi-Fi: ESP32-C6 SDIO pins for the Metro; no automatic C6 firmware update
- Build scripts: component file, C6 firmware blob and release image name for `metro_p4`

Known: the first 200 keyboard reports are logged on UART0 as `[USB] kbd ...`.

## Scripts

- `scripts/flash.sh`: flash a merged image, optionally power-cycle and capture the UART0 log
- `scripts/caplog.py`: UART0 log capture (pyserial)
- `scripts/mac_demo.py`: drives the Mac over UART0 with upstream `tools/mac_control.py` (About This Macintosh, Games, SimCity Classic in `Games/SimCity`)

## License

- This repo (patches, docs, scripts): MIT, see [LICENSE](LICENSE).
- The upstream code the patches apply to (M5Tab-Macintosh, Basilisk II) is GPL-2.0, so a built firmware is GPL-2.0.
- Vendored TinyUSB is MIT ([hathach/tinyusb](https://github.com/hathach/tinyusb)). Vendored ILI9881C driver is Apache-2.0.

Credits: [amcchord/M5Tab-Macintosh](https://github.com/amcchord/M5Tab-Macintosh), Basilisk II by Christian Bauer and contributors, TinyUSB by Ha Thach and contributors.
