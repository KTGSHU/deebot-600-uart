#!/usr/bin/env python3
"""
deebot_proto.py - build and parse frames on the UART link between the main
board and the Wi-Fi module of an Ecovacs Deebot 600-series (DO3G) robot.

Frame layout (decoded from captures, see PROTOCOL.md):

    ` F <type> <command> 00 <sender> 00 <q|p><request id> 00 <x|j><payload> <crc> 0A

    type      P = request/reply, R = one-way report
    q / p     query / reply
    x / j     XML / JSON payload
    crc       CRC-8/SMBUS over <command> .. end of payload, before escaping.
              Frames from the main board carry 00 here instead.

Escaping (body and crc): 5C -> 5C 01, 60 (`) -> 5C 02, 0A -> 5C 03.

Usage:
    python3 deebot_proto.py build Clean "<ctl><clean type='auto' act='s' speed='standard'/></ctl>"
    python3 deebot_proto.py parse "60 46 50 ..."      (hex bytes from the sniffer)
    python3 deebot_proto.py selftest
"""

import re
import secrets
import string
import sys

START = b"`F"
END = 0x0A
ESC = {0x5C: b"\x5c\x01", 0x60: b"\x5c\x02", 0x0A: b"\x5c\x03"}
UNESC = {1: 0x5C, 2: 0x60, 3: 0x0A}


def crc8_smbus(data: bytes) -> int:
    """CRC-8/SMBUS: poly 0x07, init 0, no reflection, no final XOR."""
    crc = 0
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = ((crc << 1) ^ 0x07) & 0xFF if crc & 0x80 else (crc << 1) & 0xFF
    return crc


def escape(data: bytes) -> bytes:
    return b"".join(ESC.get(b, bytes([b])) for b in data)


def unescape(data: bytes) -> bytes:
    out = bytearray()
    i = 0
    while i < len(data):
        if data[i] == 0x5C and i + 1 < len(data) and data[i + 1] in UNESC:
            out.append(UNESC[data[i + 1]])
            i += 2
        else:
            out.append(data[i])
            i += 1
    return bytes(out)


def new_request_id() -> str:
    return "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(5))


def build(command: str, payload: str, *, sender: str = "", kind: str = "P",
          qp: str = "q", request_id: str = None, fmt: str = "x", with_crc: bool = True) -> bytes:
    """Build one escaped frame, ready to write to the line."""
    request_id = request_id or new_request_id()
    body = b"\x00".join([
        command.encode(),
        sender.encode(),
        (qp + request_id).encode(),
        (fmt + payload).encode(),
    ])
    crc = crc8_smbus(body) if with_crc else 0
    return START + kind.encode() + escape(body + bytes([crc])) + bytes([END])


def parse(frame: bytes) -> dict:
    """Parse one frame (with or without the trailing 0A)."""
    if frame.endswith(bytes([END])):
        frame = frame[:-1]
    if not frame.startswith(START) or len(frame) < 4:
        raise ValueError("not a Deebot frame (should start with `F)")
    kind = chr(frame[2])
    raw = unescape(frame[3:])
    body, crc = raw[:-1], raw[-1]
    fields = body.split(b"\x00", 3)
    while len(fields) < 4:
        fields.append(b"")
    command, sender, qp_id, data = fields
    qp_id = qp_id.decode(errors="replace")
    data = data.decode(errors="replace")
    return {
        "type": {"P": "request/reply", "R": "report"}.get(kind, kind),
        "command": command.decode(errors="replace"),
        "sender": sender.decode(errors="replace"),
        "qp": qp_id[:1],
        "request_id": qp_id[1:],
        "format": {"x": "xml", "j": "json"}.get(data[:1], data[:1]),
        "payload": data[1:],
        "crc": crc,
        "crc_ok": crc == 0 or crc == crc8_smbus(body),  # main board frames send 00
    }


def hex_to_bytes(text: str) -> bytes:
    return bytes(int(h, 16) for h in re.findall(r"[0-9A-Fa-f]{2}", text))


def selftest():
    assert crc8_smbus(b"123456789") == 0xF4, "CRC-8/SMBUS check value"
    for b in (0x5C, 0x60, 0x0A, 0x41):
        assert unescape(escape(bytes([b]))) == bytes([b])
    f = build("Clean", "<ctl><clean type='auto' act='s' speed='standard'/></ctl>", request_id="AB123")
    assert b"\x0a" not in f[:-1] and b"`" not in f[1:]
    p = parse(f)
    assert p["command"] == "Clean" and p["request_id"] == "AB123" and p["crc_ok"], p
    print("selftest passed")


def main(argv):
    if len(argv) < 2 or argv[1] == "selftest":
        selftest()
    elif argv[1] == "build" and len(argv) >= 4:
        frame = build(argv[2], argv[3])
        print(" ".join(f"{b:02X}" for b in frame))
    elif argv[1] == "parse" and len(argv) >= 3:
        for k, v in parse(hex_to_bytes(" ".join(argv[2:]))).items():
            print(f"{k:11} {v}")
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv)
