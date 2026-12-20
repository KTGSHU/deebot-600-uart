# Deebot 600-series (DO3G) main board to Wi-Fi module protocol

Notes from sniffing one robot (Deebot 600/601/605 family, 14.4 V Li-ion, 2018 build). Treat everything here as observed behavior, not documentation.

## Hardware

- Main board: V708_V04_04_20180410. Main MCU markings are scratched off.
- Wi-Fi board: "WIFI_ESP8266 V1.2 20160922" with an ESP-WROOM-02 (ESP8266), 4-pin connector J1.
- J1 wires: black = GND, red = 3.3 V, yellow = main board to Wi-Fi module, green = Wi-Fi module to main board.
- A grid of gold pads under the battery-bay window is probably a factory programming or debug port. Not probed yet.

## Line settings

- 115200 baud, 8N1, 3.3 V logic.
- At power-on the ESP8266 prints its boot ROM output at 74880 baud on green.
- Tap with GND plus the data lines only. A USB-serial adapter whose RX line idles low will pull the robot's line down and stop the robot joining Wi-Fi, which is why the sniffer here uses an ESP32 with two receive-only pins.

## Frame format

```
` F <type> <command> 00 <sender> 00 <q|p><request id> 00 <x|j><payload> <crc> 0A
```

- `type`: `P` = request/reply pair, `R` = one-way report.
- `q` / `p`: query / reply. The request ID is 5 characters.
- `x` / `j`: XML or JSON payload. The main board speaks Ecovacs XML (the same style as the old `sucks` library). The Wi-Fi module sends JSON for its own status messages.
- `crc`: CRC-8/SMBUS (poly 0x07, init 0, no reflection) over everything from the command name to the end of the payload, before escaping. Frames from the main board send `00` here instead.
- Escaping (body and CRC): `5C` becomes `5C 01`, `60` (backtick) becomes `5C 02`, `0A` becomes `5C 03`.

All 55 Wi-Fi-side frames in one capture passed this CRC, and a frame built from scratch matched a captured Clean command byte for byte.

## Commands seen from the app (green, Wi-Fi module to main board)

| Action | Command | Payload |
|---|---|---|
| Auto clean | `Clean` | `<ctl><clean type='auto' act='s' speed='standard'/></ctl>` |
| Spot clean | `Clean` | `type='spot'` |
| Edge clean | `Clean` | `type='border'` |
| Return to dock | `Charge` | `<ctl><charge type='go'/></ctl>` |

Queries: `GetCleanState`, `GetChargeState`, `GetBatteryInfo`, `GetLifeSpan` (type `SideBrush` / `Brush` / `DustCaseHeap`), `GetError`, `GetSched`, `GetWaterBoxInfo`, `GetCleanStatistics`, `GetSleepStatus`, `SetTime`. The main board ignores the newer JSON `getInfo`.

The main board answers with `<ctl ret='ok'/>` plus the data. Each press in the app sends exactly one frame.

Not captured yet: a Stop command.

## Reports (yellow, main board to Wi-Fi module)

- `CleanReport` with `st='s'` (started), then `st='h'` (halted).
- Error `errs='102' error='HostHang'` means the wheels are off the floor.
- `ChargeState` (Idle / Going), `BatteryInfo` (for example `power='097'`).
- `LifeSpan` for side brush, main brush and dust bin.

The main board polls `GetIOTConnStatus` every 5 seconds.

## Privacy warning

The Wi-Fi module's `GetWIFIStat` reply contains your Wi-Fi name and password in plain text, and `GetDeviceCap` contains the robot's serial number from its barcode sticker. Redact both before sharing any capture.
