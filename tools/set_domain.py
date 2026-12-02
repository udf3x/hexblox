#!/usr/bin/env python3
"""
Point HexBlox's RCCService / client binaries and their config files at a new domain.

The compiled RCCService.exe / Roblox.exe files contain the domain as fixed-length ASCII
(e.g. "www.bbblox.org", "%sapi.bbblox.org"), so the new domain must be EXACTLY as long as
the current one (10 characters for bbblox.org). Text config files are rewritten too.

Usage (from the repo root):
    python tools/set_domain.py yourdomain.xyz            # dry run: shows what would change
    python tools/set_domain.py yourdomain.xyz --apply    # patch binaries + text files

The current domain is tracked in tools/current-domain.txt, so you can run this again later
to switch to a different (same-length) domain. Original binaries are kept as *.orig the first
time each one is patched; restore with --restore.
"""
import argparse
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = Path(__file__).resolve().parent / "current-domain.txt"

# Folders holding RCC / client builds. Old copies (RCCOld/, *.bak) are left alone.
RCC_DIRS = ["RCCService", "RCCService2015", "RCCService2017", "RCCService2018", "RCCService2020"]
BINARY_SUFFIXES = {".exe", ".dll"}
SKIP_PARTS = {"RCCOld"}
TEXT_SUFFIXES = {".xml", ".json", ".lua", ".txt", ".rbxmx"}
# Extra text files outside the RCC folders that reference the RCC-facing domain.
EXTRA_TEXT = [
    "Roblox/Roblox.Libraries/Json",
    "Roblox/Roblox.Services/Games/internalscripts",
]
DOMAIN_RE = re.compile(r"^(?=.{4,253}$)([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}$")


def current_domain() -> str:
    return STATE.read_text().strip() if STATE.exists() else "bbblox.org"


def iter_files(dirs, suffixes):
    for d in dirs:
        base = ROOT / d
        if not base.exists():
            continue
        for p in base.rglob("*"):
            if not p.is_file() or p.suffix.lower() not in suffixes:
                continue
            if SKIP_PARTS.intersection(p.relative_to(ROOT).parts):
                continue
            yield p


def subdomains_in(data: bytes, domain: str) -> set:
    found = set()
    pat = re.compile(rb"([a-z0-9-]+(?:\.[a-z0-9-]+)*)\." + re.escape(domain.encode()))
    for m in pat.finditer(data):
        sub = m.group(1).decode("ascii", "ignore")
        # "%s://%sapi.domain" format strings: the leading "s" belongs to "%s" -> "api"
        if m.start() > 0 and data[m.start() - 1:m.start()] == b"%" and sub.startswith("s"):
            sub = sub[1:]
        sub = sub.lstrip(".")
        if sub and not sub.startswith("-") and len(sub) < 40:
            found.add(sub)
    return found


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("domain", nargs="?", help="new domain, same length as the current one")
    ap.add_argument("--apply", action="store_true", help="write changes (default is a dry run)")
    ap.add_argument("--restore", action="store_true", help="restore *.orig binaries and reset state to bbblox.org")
    args = ap.parse_args()

    if args.restore:
        n = 0
        for orig in ROOT.rglob("*.orig"):
            target = orig.with_suffix("")
            shutil.copy2(orig, target)
            n += 1
            print(f"restored {target.relative_to(ROOT)}")
        if STATE.exists():
            STATE.unlink()
        print(f"{n} binaries restored. Text files are not reverted (use git checkout for those).")
        return 0

    if not args.domain:
        ap.error("domain is required")

    old = current_domain()
    new = args.domain.strip().lower()
    if not DOMAIN_RE.match(new):
        print(f"error: '{new}' is not a valid domain name")
        return 1
    if len(new) != len(old):
        print(f"error: '{new}' is {len(new)} characters but the binaries currently contain '{old}' "
              f"({len(old)} characters). Binary patching needs the same length.")
        return 1
    if new == old:
        print(f"already using {old}; nothing to do")
        return 0

    old_b, new_b = old.encode("ascii"), new.encode("ascii")
    mode = "APPLY" if args.apply else "DRY RUN"
    print(f"[{mode}] {old} -> {new}\n")

    subs = set()
    print("Binaries:")
    for p in iter_files(RCC_DIRS, BINARY_SUFFIXES):
        data = p.read_bytes()
        count = data.count(old_b)
        if not count:
            continue
        subs |= subdomains_in(data, old)
        print(f"  {p.relative_to(ROOT)}: {count} occurrence(s)")
        if args.apply:
            orig = p.with_name(p.name + ".orig")
            if not orig.exists():
                shutil.copy2(p, orig)
            patched = data.replace(old_b, new_b)
            assert len(patched) == len(data)
            p.write_bytes(patched)

    print("\nText files:")
    for p in iter_files(RCC_DIRS + EXTRA_TEXT, TEXT_SUFFIXES):
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        count = text.count(old)
        if not count:
            continue
        subs |= subdomains_in(text.encode("utf-8", "ignore"), old)
        print(f"  {p.relative_to(ROOT)}: {count} occurrence(s)")
        if args.apply:
            p.write_text(text.replace(old, new), encoding="utf-8", newline="")

    if args.apply:
        STATE.write_text(new + "\n")

    hosts = sorted({new} | {f"{s}.{new}" for s in subs})
    print("\nNext steps:")
    print(f"  1. In Roblox/Roblox.Website/appsettings.json set \"BaseUrl\": \"http://www.{new}\"")
    print( "     (and the Discord redirect URLs if you use Discord login).")
    print( "  2. For same-machine testing, add these lines to C:\\Windows\\System32\\drivers\\etc\\hosts")
    print( "     (as Administrator) so the patched binaries reach your local site:")
    for h in hosts:
        print(f"       127.0.0.1 {h}")
    print( "     On the VPS, create DNS A records for the same names instead (or a wildcard *. record).")
    if not args.apply:
        print("\nDry run only. Re-run with --apply to write these changes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
