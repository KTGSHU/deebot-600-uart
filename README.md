# Deebot 600-series UART tools

Tools for local, app-free control of an older Ecovacs Deebot (600/601/605, model DO3G) by listening to the serial link between its main board and its Wi-Fi module.

## Status

Work in progress. The sniffer works and the frame format is decoded, including the checksum. Sending my own commands into the robot isn't built yet: the plan is an ESP32 sitting inline on the green wire.

## What's here

| File | What it does |
|---|---|
| `deebot_sniffer/deebot_sniffer.ino` | ESP32 sketch that listens to both data lines at once and prints hex plus text, with markers you can drop in the log |
| `deebot_proto.py` | Builds and parses frames: CRC-8, escaping, build and parse. Run `python3 deebot_proto.py selftest` |
| `PROTOCOL.md` | Wiring, line settings, frame format and every command seen so far |

`deebot_proto.py` was rewritten from the notes in `PROTOCOL.md` and passes its self-test, but it hasn't been checked against a real capture since the rewrite.

## Sniffer wiring (ESP32 DevKit V1)

| Robot J1 wire | ESP32 |
|---|---|
| black (GND) | GND |
| yellow (main board to Wi-Fi) | GPIO16 |
| green (Wi-Fi to main board) | GPIO4 |
| red (3.3 V) | not connected |

Open the Serial Monitor at 921600 baud. Type `n` to try the next baud rate, or any other key to drop a marker before you press something in the app.

## Example

```bash
python3 deebot_proto.py build Charge "<ctl><charge type='go'/></ctl>"
python3 deebot_proto.py parse 60 46 50 43 68 61 72 67 65 ...
```

## Warning

Captures from this line include your Wi-Fi password and the robot's serial number. Don't commit raw logs.

## Related projects

- [robot-vacuum-lift](https://github.com/KTGSHU/robot-vacuum-lift): lifts that carry a robot vacuum between floor levels.
- [stray-scan-to-mesh](https://github.com/KTGSHU/stray-scan-to-mesh): turns phone LiDAR scans into a mesh and a robot vacuum floor plan.

## License

MIT. Not affiliated with Ecovacs.
