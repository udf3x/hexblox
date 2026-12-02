#!/usr/bin/env python3
"""
Put YOUR script-signing public keys into the RCCService / client binaries.

Join scripts and game-server scripts are RSA-signed by the website (Roblox/Roblox.Website/RSA/*.pem).
The clients and RCC only run scripts signed by the key whose PUBLIC half is compiled into them.
The original author's private key is not in this repo, so after generating your own keys you
must replace the public keys embedded in the binaries, or nothing signed by your site will run.

Steps (from the repo root):
    cd Roblox/Roblox.Website/RSA && python Generate.py && cd ../../..   # creates PrivateKey.pem + PrivateKey2020.pem
    python tools/set_rsa_key.py            # dry run
    python tools/set_rsa_key.py --apply    # patch binaries (originals kept as *.orig)

Keep the .pem files private and backed up: anyone holding them can make your clients run any Lua.
Needs:  pip install cryptography
"""
import argparse
import base64
import re
import shutil
import sys
from pathlib import Path

from cryptography.hazmat.primitives import serialization

ROOT = Path(__file__).resolve().parent.parent
RSA_DIR = ROOT / "Roblox" / "Roblox.Website" / "RSA"
BINARIES = [
    "RCCService/RCCService.exe",
    "RCCService2015/RCCService.exe",
    "RCCService2015/Client/Roblox.exe",
    "RCCService2017/RCCService.exe",
    "RCCService2018/RCCService.exe",
    "RCCService2020/RCCService.exe",
]
# base64 of a CryptoAPI PUBLICKEYBLOB header: 06 02 00 00 <ALG_ID> 'RSA1'
CAPI_RE = re.compile(rb"BgIAAA[A-Za-z0-9+/]kAABSU0Ex[A-Za-z0-9+/]+={0,2}")
PEM_RE = re.compile(rb"-----BEGIN PUBLIC KEY-----\n[A-Za-z0-9+/=\n]+?\n-----END PUBLIC KEY-----")


def load_private(name):
    p = RSA_DIR / name
    if not p.exists():
        sys.exit(f"error: {p.relative_to(ROOT)} not found. Run Generate.py in {RSA_DIR.relative_to(ROOT)} first.")
    return serialization.load_pem_private_key(p.read_bytes(), password=None)


def capi_blob(pub, alg_id: bytes) -> bytes:
    n = pub.public_numbers()
    size = (n.n.bit_length() + 7) // 8
    blob = bytes([0x06, 0x02, 0x00, 0x00]) + alg_id + b"RSA1"
    blob += n.n.bit_length().to_bytes(4, "little") + n.e.to_bytes(4, "little")
    blob += n.n.to_bytes(size, "little")
    return base64.b64encode(blob)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--apply", action="store_true", help="write changes (default is a dry run)")
    args = ap.parse_args()

    keys = {1024: load_private("PrivateKey.pem").public_key(),
            2048: load_private("PrivateKey2020.pem").public_key()}
    pem2048 = keys[2048].public_bytes(serialization.Encoding.PEM,
                                      serialization.PublicFormat.SubjectPublicKeyInfo).rstrip(b"\n")

    total = 0
    for rel in BINARIES:
        path = ROOT / rel
        if not path.exists():
            continue
        data = path.read_bytes()
        out = bytearray(data)
        changes = []

        for m in CAPI_RE.finditer(data):
            old = m.group(0)
            raw = base64.b64decode(old)
            bits = int.from_bytes(raw[12:16], "little")
            if bits not in keys:
                continue
            new = capi_blob(keys[bits], alg_id=raw[4:8])  # keep the ALG_ID the binary expects
            if len(new) != len(old):
                print(f"  skip {rel} @{m.start()}: length {len(new)} != {len(old)}")
                continue
            out[m.start():m.end()] = new
            changes.append(f"CAPI {bits}-bit @{m.start()}")

        for m in PEM_RE.finditer(data):
            old = m.group(0)
            if len(pem2048) != len(old):
                print(f"  skip {rel} PEM @{m.start()}: length {len(pem2048)} != {len(old)}")
                continue
            out[m.start():m.end()] = pem2048
            changes.append(f"PEM 2048-bit @{m.start()}")

        if not changes:
            continue
        total += len(changes)
        print(f"{rel}: " + ", ".join(changes))
        if args.apply:
            orig = path.with_name(path.name + ".orig")
            if not orig.exists():
                shutil.copy2(path, orig)
            assert len(out) == len(data)
            path.write_bytes(bytes(out))

    print(f"\n{total} key(s) {'replaced' if args.apply else 'would be replaced'}.")
    if not args.apply:
        print("Dry run only. Re-run with --apply to write these changes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
